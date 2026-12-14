"""Fit a local photo classifier over pretrained MobileNet features. Run from the project root."""

import sys
from collections import Counter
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

import photo
import train_photos


def main():
    photo_dir = ROOT / "photos"
    rows, rejected = train_photos.read_manifest(photo_dir / "manifest.csv", photo_dir / "reference")
    train_photos.assign_splits(rows, "item+source")
    missing = train_photos.shortfalls(rows)
    if missing:
        raise SystemExit("\n".join(missing))

    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    transform = weights.transforms()
    encoder = mobilenet_v3_small(weights=weights).eval()
    embeddings = []
    with torch.inference_mode():
        for offset in range(0, len(rows), 16):
            batch = torch.stack([
                transform(photo.load_image(row["path"])) for row in rows[offset:offset + 16]
            ])
            features = encoder.avgpool(encoder.features(batch)).flatten(1)
            embeddings.append(features.numpy())
    inputs = normalize(np.concatenate(embeddings))
    labels = np.array([row["label"] for row in rows])
    splits = np.array([row["split"] for row in rows])
    training, validation, test = (splits == split for split in train_photos.SPLITS)

    best = None
    for c in (0.1, 1.0, 10.0, 100.0):
        model = LogisticRegression(C=c, max_iter=3000, class_weight="balanced")
        model.fit(inputs[training], labels[training])
        score = balanced_accuracy_score(labels[validation], model.predict(inputs[validation]))
        if best is None or score > best[0]:
            best = (score, c, model)
    val_score, c, model = best
    predicted = model.predict(inputs[test])
    probabilities = np.sort(model.predict_proba(inputs[test]), axis=1)
    expected = labels[test]
    correct = predicted == expected
    prefill = ((probabilities[:, -1] >= photo.MIN_SCORE)
               & ((probabilities[:, -1] - probabilities[:, -2]) >= photo.MIN_MARGIN)
               & (predicted != "spray_can"))
    majority = Counter(labels[training]).most_common(1)[0][0]

    report = [
        "# DropDay MobileNet photo pilot", "",
        f"Used {len(rows)} reviewed photos. Rejected manifest rows {len(rejected)}.", "",
        "A trained logistic classifier uses frozen MobileNetV3 Small image features. "
        "The held-out comparison reuses the color-and-edge pilot split and is exploratory. "
        "The split keeps each source and physical item together. Phone photos and "
        "items outside the six classes still need a separate test.", "",
        f"- Top suggestion correct **{correct.sum()} of {len(expected)}**.",
        f"- Most common class baseline {(expected == majority).sum()} of {len(expected)}.",
        f"- Incorrect pre-fills {(prefill & ~correct).sum()} of {prefill.sum()} pre-filled.",
        f"- Validation balanced accuracy {val_score:.2f}, selected C={c}.", "",
        "| Class | Correct | Test photos |", "|---|---:|---:|",
    ]
    for label in photo.PHOTO_CLASSES:
        mask = expected == label
        report.append(f"| {label} | {(correct & mask).sum()} | {mask.sum()} |")
    report.extend(["", "## Held-out errors", ""])
    test_rows = [row for row in rows if row["split"] == "test"]
    for row, guess, right, filled in zip(test_rows, predicted, correct, prefill):
        if not right:
            report.append(f"- `{row['file']}` — {row['label']} predicted as {guess}"
                          f"{' (pre-filled)' if filled else ''}.")

    output = ROOT / "models" / "photo_model_mobilenet_pilot.joblib"
    output.parent.mkdir(exist_ok=True)
    joblib.dump({"model": model, "feature_version": "mobilenet-v3-small-imagenet1k-v1-l2"}, output)
    (ROOT / "results" / "photo_mobilenet_pilot.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"MobileNet pilot trained. Test {correct.sum()}/{len(expected)}. "
          f"Wrong pre-fills {(prefill & ~correct).sum()}/{prefill.sum()}.")


if __name__ == "__main__":
    main()
