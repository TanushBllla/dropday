"""Find several items in one photo. A suggestion only: every item found becomes a row the person confirms.

OWLv2 (google/owlv2-base-patch16-ensemble, Apache 2.0) looks for the things in PROMPTS and returns boxes. It is
used as published, not trained by OneTrip. `pick` turns the raw boxes into one entry per item type: overlapping
boxes of the same thing are merged, and when two different items claim the same spot the stronger one stays.

It runs on this computer, in memory. The model (about 620 MB) is never downloaded by the app: without it,
or without the transformers package, OneTrip reads one item per photo as before.
"""
from functools import lru_cache

MODEL = "google/owlv2-base-patch16-ensemble"
# What to look for -> OneTrip item. None = something OneTrip doesn't cover; it is there so that a pan or a chair
# doesn't get called the nearest covered item.
PROMPTS = {
    "a laptop": "laptop",
    "a television": "electronics", "a computer monitor": "electronics", "a printer": "electronics",
    "a mobile phone": "electronics", "a tangle of cables": "electronics",
    "a plastic shopping bag": "plastic_bags",
    "a cardboard box": "cardboard_paper", "a newspaper": "cardboard_paper", "a stack of paper": "cardboard_paper",
    "a paint can": "paint",
    "a battery": "battery", "a car battery": "battery",
    "a spray can": "aerosol_can",
    "a pile of clothes": "textiles", "a shirt": "textiles", "a pair of shoes": "textiles", "a towel": "textiles",
    "a motor oil bottle": "motor_oil",
    "a spray bottle of cleaner": "household_chemicals", "a jug of bleach": "household_chemicals",
    "a pile of leaves": "yard_waste", "a bundle of branches": "yard_waste",
    "a plastic bottle": "bottles_cans", "a glass bottle": "bottles_cans", "a soda can": "bottles_cans",
    "a food can": "bottles_cans", "a glass jar": "bottles_cans",
    "a light bulb": "light_bulbs", "a fluorescent tube": "light_bulbs",
    "a car tire": "tires",
    "a refrigerator": "metal_appliances", "a washing machine": "metal_appliances", "a stove": "metal_appliances",
    "an air conditioner": "metal_appliances", "a metal pipe": "metal_appliances",
    "a propane tank": "propane_tank",
    "a chair": None, "a mattress": None, "a frying pan": None, "a cup": None, "a toy": None, "a book": None,
    "food": None, "a toothbrush": None, "a face mask": None, "a car": None, "a backpack": None,
}
NAMES = list(PROMPTS)
FLOOR = 0.1        # raw boxes below this are ignored
SHOW = 0.30        # an item needs this score to become a row


@lru_cache(maxsize=1)
def _load():
    """(processor, model), or None when the package or the local model files are missing."""
    try:
        from transformers import Owlv2ForObjectDetection, Owlv2Processor
        return (Owlv2Processor.from_pretrained(MODEL, local_files_only=True),
                Owlv2ForObjectDetection.from_pretrained(MODEL, local_files_only=True).eval())
    except Exception:   # not installed, not downloaded, or a broken copy: the app carries on without it
        return None


def available():
    return _load() is not None


def boxes(img):
    """Every raw box at FLOOR or above: {"name", "score", "box": (left, top, right, bottom) as fractions of the photo}."""
    loaded = _load()
    if loaded is None:
        return []
    import torch
    processor, model = loaded
    inputs = processor(text=[[f"a photo of {n}" for n in NAMES]], images=img, return_tensors="pt")
    with torch.inference_mode():
        out = model(**inputs)
    side = max(img.size)   # OWLv2 pads the photo to a square
    found = processor.post_process_grounded_object_detection(
        out, threshold=FLOOR, target_sizes=torch.tensor([[side, side]]))[0]
    w, h = img.size
    result = []
    for score, lab, (x0, y0, x1, y1) in zip(found["scores"].tolist(), found["labels"].tolist(), found["boxes"].tolist()):
        box = (max(0, x0) / w, max(0, y0) / h, min(w, x1) / w, min(h, y1) / h)
        if box[2] > box[0] and box[3] > box[1]:
            result.append({"name": NAMES[lab], "score": round(score, 4), "box": tuple(round(v, 4) for v in box)})
    return result


def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _shared(a, b):
    return _area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def pick(raw, show=SHOW):
    """Raw boxes -> one entry per item, strongest first: {"item", "score", "box", "count"}.

    One spot holds one thing. A box that overlaps a stronger box a lot, sits mostly inside it (a laptop's keyboard,
    the label on a paint can), or wraps around it (the table under everything) is taken as part of that thing."""
    kept = []
    for b in sorted(raw, key=lambda b: -b["score"]):
        if b["score"] < FLOOR:
            continue
        a = _area(b["box"])
        def same_thing(k):
            shared, ka = _shared(b["box"], k["box"]), _area(k["box"])
            return shared > 0.5 * (a + ka - shared) or shared > 0.6 * a or shared > 0.8 * ka
        if not any(same_thing(k) for k in kept):
            kept.append({"item": PROMPTS[b["name"]], "score": b["score"], "box": b["box"]})
    out = {}
    for k in kept:
        if k["item"] is None or k["score"] < show:
            continue
        if k["item"] in out:
            out[k["item"]]["count"] += 1
        else:
            out[k["item"]] = {**k, "count": 1}
    return list(out.values())


def crop(img, box, margin=0.08):
    """The part of the photo inside a box, with a little room around it."""
    w, h = img.size
    mx, my = (box[2] - box[0]) * margin, (box[3] - box[1]) * margin
    return img.crop((int(max(0, box[0] - mx) * w), int(max(0, box[1] - my) * h),
                     int(min(1, box[2] + mx) * w), int(min(1, box[3] + my) * h)))


# Items the trained photo classifier (photo.py) knows; it double-checks those crops. The rest rest on the detector alone.
CHECKED_BY_CLASSIFIER = {"laptop", "plastic_bags", "cardboard_paper", "paint", "battery", "aerosol_can", "textiles"}
MAX_ROWS = 8
KEEP = 0.4         # a second kind of item counts only if its score is at least 0.4 of the strongest one's
VERY_SURE = 0.9   # the classifier alone may pre-fill a photo the detector found nothing in


def _row(item, check, score, count):
    """One row's suggestion, in the shape photo.suggest returns, plus how many of the item OneTrip saw."""
    base = {"ranked": [(item, score)], "count": count, "item": item}
    if item in CHECKED_BY_CLASSIFIER and check is not None:
        agreed = check["preselect"] == item or (item == "aerosol_can" and check["status"] == "spray_can")
        if agreed:
            return {**check, "count": count, "item": item}
        choices = list(dict.fromkeys([item] + [c for c in check["choices"] + [check["preselect"]] if c]))[:2]
        return {**base, "status": "unsure", "preselect": None, "choices": choices + ["not_supported"]}
    if item == "aerosol_can":   # a photo can't show what's in a spray can or whether it's empty
        return {**base, "status": "spray_can", "preselect": None, "choices": ["aerosol_can", "not_supported"]}
    # The detector alone is never sure enough to fill in a row: in the collage test it called paint cans scrap
    # metal or motor oil (results/photo_multi_items.md). It offers the item as a one-tap choice instead.
    return {**base, "status": "unsure", "preselect": None, "choices": [item, "not_supported"]}


def _unsure(s, also):
    """The same suggestion, but offered as choices instead of pre-filled."""
    choices = list(dict.fromkeys([s["preselect"]] + ([also] if also else []))) + ["not_supported"]
    return {**s, "status": "unsure", "preselect": None, "choices": choices}


def suggest(img, classify):
    """Suggestions for every kind of item in a photo, strongest first (at most MAX_ROWS).

    `classify(image)` is photo.suggest with the trained 7-class model. The detector finds the items and knows the
    newer kinds (tires, bulbs, bottles); the classifier double-checks the kinds it was trained on.
    - Several kinds found: one row each. Kinds the classifier knows are pre-filled only if it agrees on that part
      of the photo. Other kinds are offered as a one-tap choice, never pre-filled.
    - One kind or none: the classifier's answer for the whole photo, as before, but it's pre-filled only if the
      detector agrees (or, finding nothing, the classifier is very sure). When the classifier isn't sure and the
      detector sees a newer kind it can't know (a tire, a bulb), that kind is offered instead.
    Without the detector it's the classifier's answer alone."""
    whole = classify(img)
    if not available():
        return [{**whole, "count": 1}]
    found = pick(boxes(img))
    found = [f for f in found if f["score"] >= KEEP * found[0]["score"]]
    if len(found) > 1:
        rows = []
        for f in found[:MAX_ROWS]:
            check = classify(crop(img, f["box"])) if f["item"] in CHECKED_BY_CLASSIFIER else None
            rows.append(_row(f["item"], check, f["score"], f["count"]))
        return rows
    f = found[0] if found else None
    if f and f["item"] not in CHECKED_BY_CLASSIFIER and whole["status"] != "sure":
        return [_row(f["item"], None, f["score"], f["count"])]
    seen = f["item"] if f else None
    if whole["preselect"] and seen != whole["preselect"] and not (seen is None and whole["ranked"][0][1] >= VERY_SURE):
        return [{**_unsure(whole, seen), "count": 1}]
    return [{**whole, "count": f["count"] if seen and seen == whole["preselect"] else 1}]
