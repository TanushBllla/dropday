"""Train candidate v2: frozen MobileNetV3 Small features + logistic regression, seven classes. Run from the
project root. Writes models/photo_model_mobilenet_v2.joblib and results/photo_mobilenet_v2.md.

Differences from the November pilot (which stays frozen and untouched):
- trained on the merged, reviewed photo set (photos/manifest.csv), including the textiles class;
- photos are split by item (each gathered photo is its own item). Test photos therefore come from the
  same datasets as training photos, so the held-out score is optimistic. The phone-photo test
  (results/phone_batch_gate.md) is the real check.
- image features are cached by file hash in models/.feature_cache_v2.npz, so a re-run after new photos
  only encodes the new ones.
"""
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

import joblib
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.preprocessing import normalize
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import photo  # noqa: E402
import train_photos  # noqa: E402

CACHE = ROOT / "models" / ".feature_cache_v2.npz"
MODEL = ROOT / "models" / "photo_model_mobilenet_v2.joblib"
REPORT = ROOT / "results" / "photo_mobilenet_v2.md"


def embed(rows):
    cache = dict(np.load(CACHE)) if CACHE.exists() else {}
    keys = [hashlib.sha256(r["path"].read_bytes()).hexdigest() for r in rows]
    todo = [(k, r) for k, r in zip(keys, rows) if k not in cache]
    if todo:
        weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
        transform, encoder = weights.transforms(), mobilenet_v3_small(weights=weights).eval()
        with torch.inference_mode():
            for i in range(0, len(todo), 32):
                part = todo[i:i + 32]
                batch = torch.stack([transform(photo.load_image(r["path"])) for _, r in part])
                feats = encoder.avgpool(encoder.features(batch)).flatten(1).numpy()
                cache.update({k: f for (k, _), f in zip(part, feats)})
                print(f"  encoded {min(i + 32, len(todo))}/{len(todo)}", end="\r")
        CACHE.parent.mkdir(exist_ok=True)
        np.savez(CACHE, **cache)
    return normalize(np.stack([cache[k] for k in keys]))


def main():
    rows, rejected = train_photos.read_manifest(ROOT / "photos" / "manifest.csv", ROOT / "photos" / "reference")
    train_photos.assign_splits(rows, "item")
    missing = train_photos.shortfalls(rows)
    if missing:
        raise SystemExit("\n".join(missing))
    X = embed(rows)
    y = np.array([r["label"] for r in rows])
    split = np.array([r["split"] for r in rows])
    tr, va, te = (split == s for s in train_photos.SPLITS)

    best = None
    for c in (0.3, 1.0, 3.0, 10.0, 30.0):
        m = LogisticRegression(C=c, max_iter=5000, class_weight="balanced").fit(X[tr], y[tr])
        score = balanced_accuracy_score(y[va], m.predict(X[va]))
        print(f"  C={c}: validation balanced accuracy {score:.3f}")
        if best is None or score > best[0]:
            best = (score, c, m)
    val_score, c, model = best

    probs = model.predict_proba(X[te])
    order = np.argsort(-probs, axis=1)
    pred = model.classes_[order[:, 0]]
    top, second = probs[np.arange(len(probs)), order[:, 0]], probs[np.arange(len(probs)), order[:, 1]]
    prefill = (top >= photo.MIN_SCORE) & (top - second >= photo.MIN_MARGIN) & (pred != "spray_can")
    right = pred == y[te]
    test_rows = [r for r in rows if r["split"] == "test"]

    count = Counter(y)
    perms = Counter(r["permission"] for r in rows)
    lines = ["# DropDay photo candidate v2 (MobileNetV3 Small features + logistic regression)", "",
             f"Trained {len(rows)} photos in 7 classes (rejected manifest rows: {len(rejected)}). "
             f"Split by item: train {tr.sum()}, validation {va.sum()}, test {te.sum()}. C={c} picked on "
             f"validation balanced accuracy ({val_score:.3f}).", "",
             "**Read this first:** the held-out test photos come from the same datasets as the training photos "
             "(web product shots, stock photos, Kaggle and Roboflow sets), so this score is optimistic. It is "
             "not the phone-photo test. Suggestions stay off until a model passes "
             "[phone_batch_gate.md](phone_batch_gate.md).", "",
             f"- Top choice right: **{right.sum()} of {te.sum()}** ({right.mean():.1%}); "
             f"balanced accuracy {balanced_accuracy_score(y[te], pred):.3f}.",
             f"- Pre-filled {prefill.sum()} of {te.sum()}; wrong pre-fills **{(prefill & ~right).sum()}**.", "",
             "| Class | Photos | Test | Right | Pre-filled | Wrong pre-fills |", "|---|---:|---:|---:|---:|---:|"]
    for cls in photo.PHOTO_CLASSES:
        k = y[te] == cls
        lines.append(f"| {cls} | {count[cls]} | {k.sum()} | {(right & k).sum()} | {(prefill & k).sum()} | "
                     f"{(prefill & k & ~right).sum()} |")
    conf = defaultdict(Counter)
    for t, p in zip(y[te], pred):
        if t != p:
            conf[t][p] += 1
    lines += ["", "**Most common mix-ups (true → guessed):** " + "; ".join(
        f"{t} → {p} ({n})" for t in conf for p, n in conf[t].most_common(2)) or "none", "",
        "## Right by source (test photos)", "", "| Source | Right | Test |", "|---|---:|---:|"]
    by_src = defaultdict(lambda: [0, 0])
    for r, ok in zip(test_rows, right):
        s = r["source"].split(":")[0]
        by_src[s][0] += int(ok)
        by_src[s][1] += 1
    lines += [f"| {s} | {a} | {b} |" for s, (a, b) in sorted(by_src.items(), key=lambda kv: -kv[1][1])]
    lines += ["", "## Photo licenses in the training data", "",
              "| Permission | Photos |", "|---|---:|"] + [f"| {p} | {n} |" for p, n in perms.most_common()]
    lines += ["", "`kaggle_web` = photos collected from the web by the Kaggle, Hugging Face or Roboflow uploaders "
              "(original photographers unknown; copyright stays with them), used by the owner's choice for this "
              "non-commercial project. `cc_by_nc_sa` = the Kaggle Custom Waste set. Images and the model stay "
              "on this computer (gitignored)."]

    joblib.dump({"model": model, "feature_version": "mobilenet-v3-small-imagenet1k-v1-l2"}, MODEL)
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:9]))
    print(f"SHA-256 {hashlib.sha256(MODEL.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
