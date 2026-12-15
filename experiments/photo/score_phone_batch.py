"""Score the frozen photo pilots once on a separate phone-photo batch. Run from the DropDay folder.

    python experiments/photo/score_phone_batch.py prepare photos/phone_batch_01/raw/A A
    python experiments/photo/score_phone_batch.py lock
    python experiments/photo/score_phone_batch.py score

prepare  copy one person's originals to images/A01.jpg, A02.jpg ... (sorted by file name), applying the
         phone's rotation and dropping location/camera data; HEIC is converted with macOS `sips`
lock     check the manifest (no `unsure` labels, permission noted, no photo that is also a training or
         volunteer reference photo) and fingerprint the manifest and every photo
score    verify the lock, score both frozen pilots, apply the rules in results/phone_batch_gate.md, and
         write results/phone_batch_01.md. Refuses to score twice.

The MobileNet pilot needs PyTorch + torchvision. If they can't be imported, it is reported as not scored.
Rules and model fingerprints: results/phone_batch_gate.md (written before any phone photo existed).
"""
import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import photo  # noqa: E402

CLASSES = list(photo.PHOTO_CLASSES)
LABELS = set(CLASSES) | {"out_of_scope"}
MODELS = {  # frozen before batch 01 existed (results/phone_batch_gate.md)
    "Color/edge pilot": ("models/photo_model_commons_pilot.joblib",
                         "8b0cc97ba79fdeed8f5eac5d677158f7342f771d526a160b3828a5beff4ba526"),
    "MobileNetV3 Small pilot": ("models/photo_model_mobilenet_pilot.joblib",
                                "58a202c70eb848cf2779dab442f3360f260b9280e01a220b85c4b63dc6641694"),
    # Added 2026-12-14, before any phone photo existed (see the addendum in results/phone_batch_gate.md).
    "MobileNetV3 Small candidate v2": ("models/photo_model_mobilenet_v2.joblib",
                                       "016b28fe1f8e53d8bc25bd50938bb787b2f805bcc8eae8ba0e9a301e5e646b76"),
}
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------- prepare ----------

def prepare(raw_dir, person, batch):
    out = Path(batch) / "images"
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in Path(raw_dir).iterdir() if p.suffix.lower() in PHOTO_EXT)
    if not files:
        raise SystemExit(f"No photos found in {raw_dir}")
    for n, src in enumerate(files, start=1):
        dest = out / f"{person}{n:02d}.jpg"
        with tempfile.TemporaryDirectory() as tmp:
            readable = src
            if src.suffix.lower() in {".heic", ".heif"}:
                readable = Path(tmp) / "converted.jpg"
                subprocess.run(["sips", "-s", "format", "jpeg", str(src), "--out", str(readable)],
                               check=True, capture_output=True)
            img = photo.load_image(readable)  # rotation applied; metadata not carried over
        img.save(dest, "JPEG", quality=92)   # saved without EXIF (no location, no camera data)
        print(f"{src.name} -> {dest.name}")
    print(f"{len(files)} photos for person {person}. Check the numbers against the shot list.")


# ---------- lock ----------

def read_batch(batch):
    with open(Path(batch) / "manifest.csv", newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def known_hashes():
    """Fingerprints of every training photo and every volunteer reference photo."""
    hashes = set()
    for folder in (ROOT / "photos" / "images", ROOT / "photos" / "reference"):
        if folder.exists():
            hashes |= {sha256(p) for p in folder.rglob("*") if p.is_file() and not p.name.startswith(".")}
    return hashes


def check(batch, rows):
    problems, item_label = [], {}
    seen = known_hashes()
    for r in rows:
        path = Path(batch) / r["file"]
        tag = r["photo_no"] or r["file"]
        if r["label"] == "unsure":
            problems.append(f"{tag}: label is still unsure")
        elif r["label"] not in LABELS:
            problems.append(f"{tag}: label {r['label']!r} must be one of {sorted(LABELS)} (or ask)")
        if not path.is_file():
            problems.append(f"{tag}: file {r['file']} not found")
        elif sha256(path) in seen:
            problems.append(f"{tag}: same file as a training or reference photo")
        if not r["permission"] or not r["permission_note"]:
            problems.append(f"{tag}: permission and permission_note are required")
        if item_label.setdefault(r["item_id"], r["label"]) != r["label"]:
            problems.append(f"{tag}: item {r['item_id']} has more than one label")
    return problems


def lock(batch):
    rows = read_batch(batch)
    problems = check(batch, rows)
    if problems:
        print("Not locked:\n" + "\n".join(f"- {p}" for p in problems))
        return 2
    lines = [f"manifest.csv {sha256(Path(batch) / 'manifest.csv')}"]
    lines += [f"{r['file']} {sha256(Path(batch) / r['file'])}" for r in rows]
    (Path(batch) / "LOCK.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Locked {len(rows)} photos ({date.today().isoformat()}).")
    return 0


def lock_ok(batch):
    lock_file = Path(batch) / "LOCK.txt"
    if not lock_file.exists():
        return False
    for line in lock_file.read_text(encoding="utf-8").splitlines():
        name, digest = line.rsplit(" ", 1)
        if not (Path(batch) / name).is_file() or sha256(Path(batch) / name) != digest:
            return False
    return True


# ---------- score ----------

def color_edge_probs(bundle, images):
    X = np.stack([photo.features(im) for im in images])
    return bundle["model"].classes_, bundle["model"].predict_proba(X)


def mobilenet_probs(bundle, images):
    import torch
    from sklearn.preprocessing import normalize
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small
    weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
    transform, encoder = weights.transforms(), mobilenet_v3_small(weights=weights).eval()
    with torch.inference_mode():
        X = np.concatenate([encoder.avgpool(encoder.features(torch.stack([transform(im)]))).flatten(1).numpy()
                            for im in images])
    return bundle["model"].classes_, bundle["model"].predict_proba(normalize(X))


def decide(classes, probs):
    """The app's rule: pre-fill only when sure, and never for a spray can."""
    order = np.argsort(-probs)
    top, second = classes[order[0]], probs[order[1]]
    sure = probs[order[0]] >= photo.MIN_SCORE and probs[order[0]] - second >= photo.MIN_MARGIN
    return {"top": top, "score": float(probs[order[0]]), "prefill": bool(sure and top != "spray_can")}


def gate(results):
    """Pass rules from results/phone_batch_gate.md. `results`: dicts with label, top, prefill."""
    ins = [r for r in results if r["label"] != "out_of_scope"]
    oos = [r for r in results if r["label"] == "out_of_scope"]
    right = [r for r in ins if r["top"] == r["label"]]
    pre = [r for r in ins if r["prefill"]]
    by_class = defaultdict(list)
    for r in ins:
        by_class[r["label"]].append(r["top"] == r["label"])
    checks = {
        "P1 no wrong pre-fills": sum(r["top"] != r["label"] for r in pre) == 0,
        "P2 no out-of-scope pre-fills": sum(r["prefill"] for r in oos) == 0,
        "P3 top choice right on 75%+": bool(ins) and len(right) >= 0.75 * len(ins),
        "P4 pre-fills 1/3+": bool(ins) and len(pre) >= len(ins) / 3,
        "P5 no broken class": bool(by_class) and all(sum(v) >= len(v) / 2 for v in by_class.values()),
    }
    return checks, all(checks.values())


def model_section(name, results):
    ins = [r for r in results if r["label"] != "out_of_scope"]
    oos = [r for r in results if r["label"] == "out_of_scope"]
    pre = [r for r in ins if r["prefill"]]
    checks, passed = gate(results)
    lines = [f"## {name}: {'PASS' if passed else 'does not pass'}", "",
             f"- Top choice right: **{sum(r['top'] == r['label'] for r in ins)} of {len(ins)}** in-scope photos.",
             f"- Pre-filled {len(pre)} of {len(ins)}; wrong pre-fills **{sum(r['top'] != r['label'] for r in pre)}**.",
             f"- Out-of-scope photos pre-filled: **{sum(r['prefill'] for r in oos)} of {len(oos)}**.", ""]
    lines += [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in checks.items()]
    lines += ["", "| Class | Right | Photos |", "|---|---|---|"]
    for c in CLASSES:
        rs = [r for r in ins if r["label"] == c]
        if rs:
            lines.append(f"| {c} | {sum(r['top'] == c for r in rs)} | {len(rs)} |")
    by_item = defaultdict(list)
    for r in ins:
        by_item[r["item_id"]].append(r["top"] == r["label"])
    lines += ["", "Items with every angle right: "
              f"{sum(all(v) for v in by_item.values())} of {len(by_item)}. By person: "
              + ", ".join(f"{p} {sum(r['top'] == r['label'] for r in ins if r['person'] == p)}/"
                          f"{sum(r['person'] == p for r in ins)}" for p in sorted({r['person'] for r in ins})),
              "", "**Every miss and every out-of-scope result:**", ""]
    shown = [r for r in results if r["top"] != r["label"]]
    lines += [f"- {r['photo_no']} ({r['item_id']}): {r['label']} → {r['top']} ({r['score']:.2f}"
              f"{', pre-filled' if r['prefill'] else ''})" for r in shown] or ["- none"]
    return lines, passed


def score(batch, report):
    if Path(report).exists():
        print(f"{report} already exists. The batch is scored once; use a new batch to test again.")
        return 2
    if not lock_ok(batch):
        print("The batch isn't locked, or a photo or the manifest changed after locking. Run `lock` first.")
        return 2
    rows = read_batch(batch)
    images = [photo.load_image(Path(batch) / r["file"]) for r in rows]
    import joblib
    sections, verdicts = [], {}
    for name, (rel, digest) in MODELS.items():
        path = ROOT / rel
        if not path.exists() or sha256(path) != digest:
            sections += [f"## {name}: not scored", "", "- The model file is missing or changed since it was frozen.", ""]
            continue
        bundle = joblib.load(path)
        try:
            classes, probs = (mobilenet_probs if "MobileNet" in name else color_edge_probs)(bundle, images)
        except ImportError:
            sections += [f"## {name}: not scored", "", "- PyTorch/torchvision aren't available in this Python.", ""]
            continue
        # A class the model was never trained on (textiles, for the two November pilots) can't be its top
        # choice, so for that model those photos count as out of scope: it must not pre-fill them.
        known = set(classes)
        results = [{**r, "label": r["label"] if r["label"] in known else "out_of_scope", **decide(classes, p)}
                   for r, p in zip(rows, probs)]
        lines, verdicts[name] = model_section(name, results)
        sections += lines + [""]
    n_in = sum(r["label"] != "out_of_scope" for r in rows)
    people = {r["person"] for r in rows}
    head = [f"# Phone-photo batch 01 ({date.today().isoformat()})", "",
            f"{len(rows)} photos: {n_in} in scope, {len(rows) - n_in} out of scope, from "
            f"{len(people)} {'person' if len(people) == 1 else 'people'} and {len({r['item_id'] for r in rows})} items. "
            "Scored once against the rules in [phone_batch_gate.md](phone_batch_gate.md).", "",
            "**Result:** " + ("; ".join(f"{k}: {'PASS' if v else 'does not pass'}" for k, v in verdicts.items())
                              or "no model scored") + ". Photo suggestions stay off until you approve turning one on.",
            "", f"This is a small test of {len(people)} {'person' if len(people) == 1 else 'people'}'s phones and rooms. "
            "It doesn't show how it does for everyone.", ""]
    Path(report).write_text("\n".join(head + sections), encoding="utf-8")
    print("\n".join(head + sections))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--batch", default=str(ROOT / "photos" / "phone_batch_01"))
    ap.add_argument("--report", default=str(ROOT / "results" / "phone_batch_01.md"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("raw_dir")
    p.add_argument("person")
    sub.add_parser("lock")
    sub.add_parser("score")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        return prepare(a.raw_dir, a.person, a.batch) or 0
    return lock(a.batch) if a.cmd == "lock" else score(a.batch, a.report)


if __name__ == "__main__":
    sys.exit(main())
