"""OneTrip's item suggester: a TF-IDF + logistic regression text classifier.

The model only suggests WHAT an item is ("a dead Chromebook" -> laptop).
It never decides where an item goes. The user confirms the suggestion first,
then rules.py looks up the official disposal rule.

Settings are chosen by train.py (grouped cross-validation on data/train.csv only)
and saved in model_config.json. The model itself is re-fit from data/train.csv
when the app starts; it takes under a second and gives the same model every time.
"""

import csv
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, make_pipeline

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
TRAIN_CSV = DATA_DIR / "train.csv"
CONFIG_JSON = ROOT / "model_config.json"

# The candidate settings train.py compares. "v1" is the original model.
V1 = {"word_ngrams": [1, 2], "char_ngrams": [2, 4], "char_weight": 1.0, "C": 10}
CANDIDATES = {
    "v1": V1,
    "v1_C3": {**V1, "C": 3},  # stronger regularization
    "v1_C30": {**V1, "C": 30},  # weaker regularization
    "char_2to5": {**V1, "char_ngrams": [2, 5]},  # longer character pieces
    "char_half_weight": {**V1, "char_weight": 0.5},  # whole words count more than spelling pieces
    "words_1gram": {**V1, "word_ngrams": [1, 1]},  # single words only
    "balanced": {**V1, "class_weight": "balanced"},  # rarer labels count more while fitting (added for v4)
}

# The original pre-selection rule: pre-fill the dropdown when the top score is at least 0.5.
V1_POLICY = {"min_score": 0.5, "min_margin": 0.0, "ambiguous_terms": False}

# Words that name two different things OneTrip handles differently. When a line is only
# this word (plus filler or words that don't settle it), the app always asks.
AMBIGUOUS_TERMS = {
    "bag": {"choices": ["plastic_bags", "cardboard_paper"],
            "neutral": {"grocery", "shopping", "store", "supermarket", "empty", "takeout", "retail"}},
    "sack": {"choices": ["plastic_bags", "cardboard_paper"],  # same meaning as "bag"
             "neutral": {"grocery", "shopping", "store", "supermarket", "empty", "takeout", "retail"}},
    "notebook": {"choices": ["laptop", "cardboard_paper"], "neutral": {"school", "spare", "work"}},
    "oil": {"choices": ["motor_oil", "not_supported"], "neutral": {"leftover"}},
}
# Item pairs that people's words often blur together (the confusion pairs named in the brief,
# plus oil from the ambiguous-word list). When the model's top two guesses are one of these
# pairs and close enough (policy "pair_margin"), the app shows both as one-tap choices instead
# of pre-filling.
LOOKALIKE_PAIRS = [
    {"plastic_bags", "cardboard_paper"},
    {"laptop", "cardboard_paper"},
    {"paint", "household_chemicals"},
    {"motor_oil", "not_supported"},
]
FILLER = {
    "a", "an", "the", "some", "my", "our", "his", "her", "their", "this", "that", "these", "those",
    "old", "used", "few", "couple", "bunch", "lot", "of", "pile", "stack", "box", "set", "pair",
    "from", "in", "for", "with", "full", "extra", "random",
}
# Optional (policy "extra_terms"): more words that don't say what's inside. "spray cans" could be
# paint, a chemical or an empty can; "grease" could be cooking or automotive.
EXTRA_TERMS = {
    "can": {"choices": ["bottles_cans", "paint", "household_chemicals"],
            "neutral": {"spray", "aerosol", "empty", "metal", "tin", "rusty"}},
    "aerosol": {"choices": ["household_chemicals"], "neutral": {"spray", "empty", "can"}},
    "grease": {"choices": ["motor_oil"], "neutral": {"tub", "jar", "tube", "leftover"}},
}
# Optional (policy "split_multi"): words that join two items on one line.
JOINERS = r",|&|\+|\band\b|\bplus\b|\balong with\b"


def load_examples(path):
    """Read a CSV with `text` and `label` columns. Returns (texts, labels)."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["text"] for r in rows], [r["label"] for r in rows]


class Embed:
    """Optional (settings "features": "hybrid", the staged v8 candidate): a sentence vector from small
    pretrained static word embeddings (model2vec), so words never seen in training still land near
    related words. Needs `pip install model2vec`; the weights (about 30 MB) download once."""

    _models = {}

    def __init__(self, name="minishlab/potion-base-8M"):
        self.name = name

    def get_params(self, deep=True):
        return {"name": self.name}

    def set_params(self, **params):
        self.name = params.get("name", self.name)
        return self

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        import numpy as np
        if self.name not in Embed._models:
            from model2vec import StaticModel
            Embed._models[self.name] = StaticModel.from_pretrained(self.name)
        vecs = Embed._models[self.name].encode([str(t) for t in X])
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.where(norms == 0, 1, norms)

    def fit_transform(self, X, y=None):
        return self.transform(X)


def build_pipeline(settings=V1):
    """Word features catch whole words; character features catch typos like 'chromebok'."""
    parts = [
        ("word", TfidfVectorizer(analyzer="word", ngram_range=tuple(settings["word_ngrams"]))),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=tuple(settings["char_ngrams"]))),
    ]
    if settings.get("features") == "hybrid":
        parts.append(("emb", Embed(settings.get("embedding", "minishlab/potion-base-8M"))))
    weights = {"word": 1.0, "char": settings["char_weight"], "emb": 1.0}
    features = FeatureUnion(parts, transformer_weights={name: weights[name] for name, _ in parts})
    return make_pipeline(features, LogisticRegression(C=settings["C"], max_iter=5000,
                                                      class_weight=settings.get("class_weight")))


def load_config(path=CONFIG_JSON):
    """The settings and pre-selection policy chosen by train.py. Falls back to v1."""
    if not Path(path).exists():
        return {"name": "v1", "settings": V1, "policy": V1_POLICY}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def train(path=TRAIN_CSV, settings=None):
    """Fit on data/train.csv. Optional settings "extra_training" (staged v8): more labeled files, each
    with a weight for supported rows and one for "not supported" rows (data/train.csv rows weigh 1)."""
    settings = settings or load_config()["settings"]
    texts, labels = load_examples(path)
    weights = [1.0] * len(texts)
    for extra in settings.get("extra_training", []):
        more_texts, more_labels = load_examples(ROOT / extra["path"])
        texts, labels = texts + more_texts, labels + more_labels
        weights += [extra["weight_not_supported"] if y == "not_supported" else extra["weight_supported"]
                    for y in more_labels]
    model = build_pipeline(settings)
    if settings.get("extra_training"):
        model.fit(texts, labels, logisticregression__sample_weight=weights)
    else:
        model.fit(texts, labels)
    return model


def term_info(term):
    return AMBIGUOUS_TERMS.get(term) or EXTRA_TERMS[term]


def ambiguous_term(text, extra=False):
    """The ambiguous word this line is only about (e.g. 'bags' -> 'bag'), or None.
    With extra=True, the EXTRA_TERMS words ('spray cans', 'some grease') count too."""
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
             for w in re.findall(r"[a-z]+", text.lower())]
    words = {w for w in words if w not in FILLER}
    terms = {**AMBIGUOUS_TERMS, **(EXTRA_TERMS if extra else {})}
    for term, info in terms.items():
        if term in words and words <= {term} | info["neutral"]:
            return term
    return None


def line_parts(text, include_or=False):
    """The pieces of a line that may list several items, or [] for a single item.
    A one-word piece also gets the last piece's final word, so 'cooking and motor oil' gives
    ('cooking', 'cooking oil') and ('motor oil',). Each piece is a tuple of readings to try in order."""
    joiners = JOINERS + (r"|\bor\b" if include_or else "")
    pieces = [p.strip() for p in re.split(rf"\s*(?:{joiners})\s*", text.lower())]
    pieces = [p for p in pieces if set(re.findall(r"[a-z0-9]+", p)) - FILLER]
    if len(pieces) < 2:
        return []
    last = pieces[-1].split()
    head = last[-1] if len(last) > 1 else None
    return [(p, f"{p} {head}") if head and i < len(pieces) - 1 and len(p.split()) == 1 else (p,)
            for i, p in enumerate(pieces)]


def ranked_labels(model, text):
    probs = model.predict_proba([text])[0]
    return sorted(zip(model.classes_, probs), key=lambda pair: pair[1], reverse=True)


def split_choices(model, text, policy):
    """When a line seems to name two or more different items, their labels (up to 3); else [].
    With policy "split_guard", a one-word piece that is an ambiguous word ('oil' in 'oil and vinegar
    bottle') isn't trusted on its own; only its reading with the shared noun counts."""
    min_score = policy.get("split_min_score", policy["min_score"])
    labels = []
    for readings in line_parts(text, policy.get("split_or", False)):
        if policy.get("split_guard") and len(readings) > 1 and ambiguous_term(readings[0], extra=True):
            readings = readings[1:]
        for reading in readings:
            ranked = ranked_labels(model, reading)
            if ranked[0][1] >= min_score and ranked[0][1] - ranked[1][1] >= policy["min_margin"]:
                labels.append(str(ranked[0][0]))
                break
    distinct = list(dict.fromkeys(labels))
    return distinct[:3] if len(distinct) >= 2 else []


AEROSOL_WORDS = {"aerosol", "aerosols"}
SPRAY_WORDS = {"spray", "sprays"}
CAN_WORDS = {"can", "cans", "tin", "tins", "canister", "canisters"}
AEROSOL_CHOICES = ["paint", "household_chemicals", "not_supported"]


def aerosol_parts(text):
    """(is this a spray or aerosol can line, does it say empty, the words naming its contents)."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    rest = [w for w in words if w not in AEROSOL_WORDS | SPRAY_WORDS | CAN_WORDS | FILLER]
    spray = bool(SPRAY_WORDS & set(words))
    is_can = bool(AEROSOL_WORDS & set(words)) or (spray and bool(CAN_WORDS & set(words))) or (spray and not rest)
    return is_can, "empty" in words, " ".join(rest)


def aerosol_question(model, text, policy):
    """Policy "aerosol_check": should the app ask what's in a spray can, and whether it's empty?
    Asks when the line is a spray or aerosol can and either says it's empty or doesn't name its
    contents well enough for the model (the words left after removing the can words)."""
    is_can, empty, rest = aerosol_parts(text)
    if not is_can:
        return False
    if empty or not rest:
        return True
    ranked = ranked_labels(model, rest)
    return ranked[0][1] < policy["min_score"] or ranked[0][1] - ranked[1][1] < policy["min_margin"]


def decide(ranked, text, policy):
    """Should the app pre-fill the top guess? Returns (preselect, reason)."""
    if policy["ambiguous_terms"] and ambiguous_term(text, policy.get("extra_terms", False)):
        return False, "ambiguous_term"
    (top_label, top), (second_label, second) = ranked[0], ranked[1]
    if top < policy["min_score"]:
        return False, "low_score"
    if top - second < policy["min_margin"]:
        return False, "small_margin"
    pairs = LOOKALIKE_PAIRS + [set(p) for p in policy.get("extra_pairs", [])]  # v8: battery vs its device
    if {top_label, second_label} in pairs and top - second < policy.get("pair_margin", 0.0):
        return False, "lookalike_pair"
    # v6 (off unless the policy sets it): a close call between "not supported" and a supported item
    # asks instead of pre-filling either one. Wrong in one direction sends an unsupported item (a
    # fridge) to a real drop-off; wrong in the other leaves a recyclable out of the trip.
    if "not_supported" in (top_label, second_label) and top - second < policy.get("unsupported_margin", 0.0):
        return False, "unsupported_close"
    return True, None


def suggest(model, text, policy=None, top_n=3):
    """Suggest an item label for one line of user text.

    Returns label, score (the model's top score, 0-1; NOT a guaranteed chance of being
    right), margin (top score minus second), alternatives, preselect (whether the app
    should pre-fill the answer), reason (why not, if it shouldn't), and choices (the items to
    offer as one-tap buttons when the app asks: the meanings of an ambiguous word, the two
    look-alike guesses, the items a multi-item line seems to name, or the top three guesses
    when the score is low).
    """
    policy = policy or load_config()["policy"]
    ranked = ranked_labels(model, text)
    preselect, reason = decide(ranked, text, policy)
    parts = split_choices(model, text, policy) if policy.get("split_multi") and reason != "ambiguous_term" else []
    if parts:
        preselect, reason = False, "multi_item"
    elif policy.get("aerosol_check") and reason != "ambiguous_term" and aerosol_question(model, text, policy):
        preselect, reason = False, "aerosol"
    if reason == "ambiguous_term":
        choices = term_info(ambiguous_term(text, policy.get("extra_terms", False)))["choices"]
    elif reason == "multi_item":
        choices = parts
    elif reason == "aerosol":
        choices = AEROSOL_CHOICES
    elif reason in ("lookalike_pair", "small_margin", "unsupported_close"):
        choices = [str(lbl) for lbl, _ in ranked[:2]]
    elif reason == "low_score":
        choices = [str(lbl) for lbl, _ in ranked[:3]]
    else:
        choices = []
    return {
        "label": str(ranked[0][0]),
        "score": float(ranked[0][1]),
        "margin": float(ranked[0][1] - ranked[1][1]),
        "alternatives": [str(lbl) for lbl, _ in ranked[1:top_n]],
        "preselect": preselect,
        "reason": reason,
        "choices": choices,
    }


# Baseline for the evaluation: the first keyword found wins. Most specific keywords come first.
KEYWORDS = [
    ("light bulb", "light_bulbs"),
    ("lightbulb", "light_bulbs"),
    ("propane", "propane_tank"),
    ("tire", "tires"),
    ("soda can", "bottles_cans"),
    ("beer can", "bottles_cans"),
    ("water bottle", "bottles_cans"),
    ("glass bottle", "bottles_cans"),
    ("glass jar", "bottles_cans"),
    ("fridge", "metal_appliances"),
    ("refrigerator", "metal_appliances"),
    ("washing machine", "metal_appliances"),
    ("scrap metal", "metal_appliances"),
    ("paint thinner", "household_chemicals"),
    ("plastic bag", "plastic_bags"),
    ("grocery bag", "plastic_bags"),
    ("shopping bag", "plastic_bags"),
    ("batter", "battery"),
    ("motor oil", "motor_oil"),
    ("engine oil", "motor_oil"),
    ("antifreeze", "motor_oil"),
    ("coolant", "motor_oil"),
    ("weed killer", "household_chemicals"),
    ("pesticide", "household_chemicals"),
    ("pool", "household_chemicals"),
    ("cleaner", "household_chemicals"),
    ("thinner", "household_chemicals"),
    ("poison", "household_chemicals"),
    ("varnish", "household_chemicals"),
    ("paint", "paint"),
    ("laptop", "laptop"),
    ("chromebook", "laptop"),
    ("macbook", "laptop"),
    ("notebook", "laptop"),
    ("tv", "electronics"),
    ("television", "electronics"),
    ("monitor", "electronics"),
    ("computer", "electronics"),
    ("printer", "electronics"),
    ("xbox", "electronics"),
    ("playstation", "electronics"),
    ("dvd", "electronics"),
    ("router", "electronics"),
    ("stereo", "electronics"),
    ("cloth", "textiles"),
    ("shirt", "textiles"),
    ("jeans", "textiles"),
    ("towel", "textiles"),
    ("sheet", "textiles"),
    ("blanket", "textiles"),
    ("coat", "textiles"),
    ("leaves", "yard_waste"),
    ("leaf", "yard_waste"),
    ("branch", "yard_waste"),
    ("brush", "yard_waste"),
    ("twig", "yard_waste"),
    ("hedge", "yard_waste"),
    ("cardboard", "cardboard_paper"),
    ("box", "cardboard_paper"),
    ("newspaper", "cardboard_paper"),
    ("paper", "cardboard_paper"),
    ("magazine", "cardboard_paper"),
    ("mail", "cardboard_paper"),
    ("medicine", "not_supported"),
    ("pill", "not_supported"),
    ("mattress", "not_supported"),
    ("couch", "not_supported"),
    ("food", "not_supported"),
    ("needle", "not_supported"),
    ("syringe", "not_supported"),
    ("styrofoam", "not_supported"),
    ("tire", "not_supported"),
    ("oil", "motor_oil"),
]


def keyword_baseline(text):
    """Return the label of the first keyword that starts a word in `text`, or None."""
    text = text.lower()
    for keyword, label in KEYWORDS:
        if re.search(r"\b" + re.escape(keyword), text):
            return label
    return None
