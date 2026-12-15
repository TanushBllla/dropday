"""Train OneTrip's photo suggester from consented or licensed photos, and report honestly.

    python train_photos.py                     # photos/manifest.csv -> models/photo_model.joblib
    python train_photos.py --group item        # only if you can't get 3+ sources yet (reported)

Rules this script enforces (see PHOTO-DATA.md):
- every photo row needs a permission (own_photo, consented, cc0, cc_by, cc_by_sa, public_domain, cc_by_nc_sa) and a note
  (cc_by_nc_sa: the Kaggle "Custom Waste" battery and paper photos the owner chose to use; non-commercial only.
  kaggle_web: the Kaggle "Garbage Classification 12 ENHANCED" clothes, shoes and battery photos the owner chose
  to use; collected from the web by the uploaders, original photographers unknown, copyright stays with them)
  saying who consented or the license/author;
- the volunteer reference photos (photos/reference/) never enter training, validation or test, matched
  by file fingerprint, not just by name;
- train, validation and test never share a physical item, and by default never share a source
  (a person/phone/collection), so the test shows how it does on new items from new cameras;
- if any class is short of data, it trains nothing and says what's missing.
Writes results/photo_report.md either way. Exit code 0 = trained, 2 = not enough data.
"""
import argparse
import csv
import hashlib
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np

import photo

ROOT = Path(__file__).parent
PHOTOS = ROOT / "photos"
PERMISSIONS = {"own_photo", "consented", "cc0", "cc_by", "cc_by_sa", "public_domain", "cc_by_nc_sa", "kaggle_web"}
COLUMNS = ["file", "label", "item_id", "source", "permission", "permission_note",
           "camera", "lighting", "background", "notes"]
MIN_IMAGES_PER_CLASS = 12
SPLITS = ("train", "val", "test")
TARGET = {"test": 0.2, "val": 0.2, "train": 0.6}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_manifest(manifest, reference_dir):
    """Usable rows, plus every rejected row with the reason."""
    base = Path(manifest).parent
    ref_dir = Path(reference_dir).resolve()
    ref_hashes = {sha256(p) for p in ref_dir.rglob("*") if p.is_file() and not p.name.startswith(".")} \
        if ref_dir.exists() else set()
    rows, rejected = [], []
    with open(manifest, newline="", encoding="utf-8") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            row = {k: (row.get(k) or "").strip() for k in COLUMNS}
            path = (base / row["file"]).resolve()
            why = None
            if not row["file"] or not path.is_file():
                why = "file not found"
            elif row["label"] not in photo.PHOTO_CLASSES:
                why = f"unknown label {row['label']!r}"
            elif not row["item_id"] or not row["source"]:
                why = "item_id and source are required"
            elif row["permission"] not in PERMISSIONS:
                why = f"permission must be one of {sorted(PERMISSIONS)}"
            elif not row["permission_note"]:
                why = "permission_note is required (who consented, or license + author + link)"
            elif ref_dir in path.parents or "reference" in row["source"].lower():
                why = "volunteer reference photo: never used"
            elif sha256(path) in ref_hashes:
                why = "same file as a volunteer reference photo: never used"
            if why:
                rejected.append((n, row["file"], why))
            else:
                rows.append({**row, "path": path})
    return rows, rejected


def groups_for(rows, mode):
    """Group photos so a physical item (and, by default, a source) sits in exactly one split."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for r in rows:
        item = ("item", r["label"], r["item_id"])
        find(item)
        if mode == "item+source":
            parent[find(item)] = find(("source", r["source"]))
    return [find(("item", r["label"], r["item_id"])) for r in rows]


def assign_splits(rows, mode):
    """Keep whole groups together and look for an allocation with every class in each split."""
    keys = groups_for(rows, mode)
    sizes = Counter(keys)
    classes = {r["label"] for r in rows}
    total = len(rows)
    best, best_coverage = {}, -1
    for attempt in range(32):
        salt = "" if attempt == 0 else f"{attempt}:"
        order = sorted(sizes, key=lambda g: hashlib.sha256((salt + repr(g)).encode()).hexdigest())
        filled, split_of = Counter(), {}
        for group in order:
            split = next((s for s in ("test", "val", "train") if not filled[s]), None)
            if split is None:
                split = max(SPLITS, key=lambda s: TARGET[s] * total - filled[s])
            split_of[group] = split
            filled[split] += sizes[group]
        coverage = len({(r["label"], split_of[k]) for r, k in zip(rows, keys)})
        if coverage > best_coverage:
            best, best_coverage = split_of, coverage
        if coverage == len(classes) * len(SPLITS):
            break
    for r, k in zip(rows, keys):
        r["split"] = best[k]
    return rows


def shortfalls(rows):
    """Plain-English list of what's missing before a model is worth training."""
    missing = []
    by_class = defaultdict(list)
    for r in rows:
        by_class[r["label"]].append(r)
    for cls in photo.PHOTO_CLASSES:
        rs = by_class.get(cls, [])
        items = {r["item_id"] for r in rs}
        if len(rs) < MIN_IMAGES_PER_CLASS:
            missing.append(f"{cls}: {len(rs)} usable photos (need at least {MIN_IMAGES_PER_CLASS})")
        if len(items) < 3:
            missing.append(f"{cls}: {len(items)} different physical items (need at least 3)")
        for s in SPLITS:
            if rs and not any(r["split"] == s for r in rs):
                missing.append(f"{cls}: nothing in {s} (needs more items or sources)")
    return missing


def table(rows):
    lines = ["| Class | Train | Val | Test | Items | Sources |", "|---|---|---|---|---|---|"]
    for cls in photo.PHOTO_CLASSES:
        rs = [r for r in rows if r["label"] == cls]
        c = Counter(r.get("split", "") for r in rs)
        lines.append(f"| {cls} | {c['train']} | {c['val']} | {c['test']} | "
                     f"{len({r['item_id'] for r in rs})} | {len({r['source'] for r in rs})} |")
    return "\n".join(lines)


def train(rows):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    feats = {id(r): photo.features(photo.load_image(r["path"])) for r in rows}
    part = {s: [r for r in rows if r["split"] == s] for s in SPLITS}
    X = {s: np.stack([feats[id(r)] for r in part[s]]) for s in SPLITS}
    y = {s: np.array([r["label"] for r in part[s]]) for s in SPLITS}

    def balanced(model, s):
        pred = model.predict(X[s])
        return np.mean([np.mean(pred[y[s] == c] == c) for c in np.unique(y[s])])

    best = None
    for C in (0.1, 1.0, 10.0):  # chosen on validation only
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=5000, class_weight="balanced"))
        m.fit(X["train"], y["train"])
        score = balanced(m, "val")
        if best is None or score > best[0]:
            best = (score, C, m)
    val_score, C, model = best
    bundle = {"model": model, "feature_version": photo.FEATURE_VERSION, "trained": date.today().isoformat(),
              "C": C, "counts": {s: len(part[s]) for s in SPLITS}}

    results = []
    for r in part["test"]:
        s = photo.suggest(bundle, photo.load_image(r["path"]))
        results.append({"file": r["file"], "true": r["label"], "pred": s["ranked"][0][0],
                        "score": float(s["ranked"][0][1]), "status": s["status"]})
    majority = Counter(y["train"]).most_common(1)[0][0]
    return bundle, results, val_score, majority


def write_report(path, rows, rejected, mode, outcome, extra):
    lines = [f"# OneTrip photo model report ({date.today().isoformat()})", "",
             f"**Outcome: {outcome}**", "",
             f"Split mode: `{mode}` (train, validation and test never share a physical item"
             + (" or a source)." if mode == "item+source" else "; sources may be shared, so test is easier than real use)."),
             f"Features: `{photo.FEATURE_VERSION}` (color + edge histograms; no pretrained network).", "",
             "## Usable photos", "", table(rows) if rows else "None.", "",
             f"Rejected rows: {len(rejected)}"]
    lines += [f"- line {n}: `{f}`: {why}" for n, f, why in rejected[:50]]
    lines += ["", *extra, ""]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default=PHOTOS / "manifest.csv")
    ap.add_argument("--reference", default=PHOTOS / "reference")
    ap.add_argument("--out-model", default=photo.MODEL_PATH)
    ap.add_argument("--report", default=ROOT / "results" / "photo_report.md")
    ap.add_argument("--group", choices=["item+source", "item"], default="item+source")
    a = ap.parse_args(argv)

    if not Path(a.manifest).exists():
        rows, rejected = [], []
        shown = Path(a.manifest).resolve()
        shown = shown.relative_to(ROOT.resolve()) if ROOT.resolve() in shown.parents else shown.name
        missing = [f"No manifest at {shown}. Copy photos/manifest_template.csv to photos/manifest.csv "
                   "and follow PHOTO-DATA.md."]
    else:
        rows, rejected = read_manifest(a.manifest, a.reference)
        assign_splits(rows, a.group) if rows else None
        missing = shortfalls(rows)
    if missing:
        write_report(a.report, rows, rejected, a.group, "not trained: not enough usable data",
                     ["## What's missing", "", *[f"- {m}" for m in missing]])
        print("Not trained: not enough usable data.")
        print("\n".join(f"- {m}" for m in missing))
        return 2

    bundle, results, val_score, majority = train(rows)
    n = len(results)
    right = sum(r["pred"] == r["true"] for r in results)
    sure = [r for r in results if r["status"] == "sure"]
    per_class = Counter(r["true"] for r in results)
    per_right = Counter(r["true"] for r in results if r["pred"] == r["true"])
    extra = ["## Results (test split, scored once)", "",
             f"- Top suggestion right: **{right} of {n}**. Always guessing `{majority}` (most common in train): "
             f"{sum(r['true'] == majority for r in results)} of {n}.",
             f"- Pre-filled (sure enough to fill the box): {len(sure)} of {n}; right when pre-filled: "
             f"{sum(r['pred'] == r['true'] for r in sure)} of {len(sure)}. The rest show choices or ask.",
             f"- Validation balanced accuracy (used to pick C={bundle['C']}): {val_score:.2f}.", "",
             "| Class | Right | Test photos |", "|---|---|---|"]
    extra += [f"| {c} | {per_right[c]} | {per_class[c]} |" for c in photo.PHOTO_CLASSES if per_class[c]]
    extra += ["", "## Every test error", ""]
    errs = [r for r in results if r["pred"] != r["true"]]
    extra += [f"- `{r['file']}`: {r['true']} → {r['pred']} ({r['score']:.2f}, {r['status']})" for r in errs] or ["- none"]
    extra += ["", "These numbers come from the photos in the manifest only. They don't show how it does on "
              "other people's phones, rooms or items until those are tested."]
    import joblib
    Path(a.out_model).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, a.out_model)
    write_report(a.report, rows, rejected, a.group, f"trained ({right} of {n} right on test)", extra)
    print(f"Trained. Test: {right} of {n} right. Report: {a.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
