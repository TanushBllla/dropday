"""DropDay's item suggester: a TF-IDF + logistic regression text classifier.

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
}

# The original pre-selection rule: pre-fill the dropdown when the top score is at least 0.5.
V1_POLICY = {"min_score": 0.5, "min_margin": 0.0, "ambiguous_terms": False}

# Words that name two different things DropDay handles differently. When a line is only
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


def load_examples(path):
    """Read a CSV with `text` and `label` columns. Returns (texts, labels)."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["text"] for r in rows], [r["label"] for r in rows]


def build_pipeline(settings=V1):
    """Word features catch whole words; character features catch typos like 'chromebok'."""
    features = FeatureUnion(
        [
            ("word", TfidfVectorizer(analyzer="word", ngram_range=tuple(settings["word_ngrams"]))),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=tuple(settings["char_ngrams"]))),
        ],
        transformer_weights={"word": 1.0, "char": settings["char_weight"]},
    )
    return make_pipeline(features, LogisticRegression(C=settings["C"], max_iter=5000))


def load_config(path=CONFIG_JSON):
    """The settings and pre-selection policy chosen by train.py. Falls back to v1."""
    if not Path(path).exists():
        return {"name": "v1", "settings": V1, "policy": V1_POLICY}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def train(path=TRAIN_CSV, settings=None):
    texts, labels = load_examples(path)
    model = build_pipeline(settings or load_config()["settings"])
    model.fit(texts, labels)
    return model


def ambiguous_term(text):
    """The ambiguous word this line is only about (e.g. 'bags' -> 'bag'), or None."""
    words = [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
             for w in re.findall(r"[a-z]+", text.lower())]
    words = {w for w in words if w not in FILLER}
    for term, info in AMBIGUOUS_TERMS.items():
        if term in words and words <= {term} | info["neutral"]:
            return term
    return None


def decide(ranked, text, policy):
    """Should the app pre-fill the top guess? Returns (preselect, reason)."""
    if policy["ambiguous_terms"] and ambiguous_term(text):
        return False, "ambiguous_term"
    (top_label, top), (second_label, second) = ranked[0], ranked[1]
    if top < policy["min_score"]:
        return False, "low_score"
    if top - second < policy["min_margin"]:
        return False, "small_margin"
    if {top_label, second_label} in LOOKALIKE_PAIRS and top - second < policy.get("pair_margin", 0.0):
        return False, "lookalike_pair"
    return True, None


def suggest(model, text, policy=None, top_n=3):
    """Suggest an item label for one line of user text.

    Returns label, score (the model's top score, 0-1; NOT a guaranteed chance of being
    right), margin (top score minus second), alternatives, preselect (whether the app
    should pre-fill the answer), reason (why not, if it shouldn't), and choices (the items to
    offer as one-tap buttons when the app asks: the meanings of an ambiguous word, the two
    look-alike guesses, or the top three guesses when the score is low).
    """
    policy = policy or load_config()["policy"]
    probs = model.predict_proba([text])[0]
    ranked = sorted(zip(model.classes_, probs), key=lambda pair: pair[1], reverse=True)
    preselect, reason = decide(ranked, text, policy)
    if reason == "ambiguous_term":
        choices = AMBIGUOUS_TERMS[ambiguous_term(text)]["choices"]
    elif reason in ("lookalike_pair", "small_margin"):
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
