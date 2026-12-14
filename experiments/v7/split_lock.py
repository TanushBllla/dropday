"""Split the labeled Toronto rows 50/50 (stratified by label) and fingerprint every file (v7).

The test half is written once and its SHA-256 recorded in data/external/LOCK_v7.txt before any
model is scored on it. Excluded rows are never split. Run once:

    python experiments/v7/split_lock.py
"""

import csv
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "data" / "external"
LABELED = EXT / "toronto_v7_labeled.csv"
TRAIN, TEST, LOCK = EXT / "toronto_v7_train.csv", EXT / "toronto_v7_test.csv", EXT / "LOCK_v7.txt"
ORIGIN = "toronto_waste_wizard_2023"
SEED = 2026


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(raw_json):
    if TEST.exists():
        sys.exit(f"{TEST.name} already exists; the split is made once.")
    raw_copy = EXT / "raw" / "toronto_waste_wizard_2023-11-27.json"
    raw_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(raw_json, raw_copy)
    rows = [r for r in csv.DictReader(open(LABELED, newline="")) if r["label"] != "exclude"]
    singles = [r for r in rows if sum(x["label"] == r["label"] for x in rows) < 2]  # a label with one row
    rest = [r for r in rows if r not in singles]
    train, test = train_test_split(rest, test_size=0.5, random_state=SEED, stratify=[r["label"] for r in rest])
    test += singles  # a one-row label can only be tested
    for path, part in ((TRAIN, train), (TEST, test)):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["text", "label", "origin"])
            w.writerows([[r["text"], r["label"], ORIGIN] for r in sorted(part, key=lambda r: r["id"])])
    lines = [f"# Locked {datetime.now().isoformat(timespec='seconds')} before any model was scored on the test half."]
    lines += [f"{sha(p)}  {p.relative_to(ROOT)}" for p in (raw_copy, LABELED, TRAIN, TEST)]
    LOCK.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"train {len(train)}, test {len(test)}")


if __name__ == "__main__":
    main(sys.argv[1])
