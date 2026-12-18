"""v9: v8's settings and pre-fill rule, unchanged, refit with five new items. Compares v8 and v9.

v8 can't name the new items, so it is only compared on lines whose label didn't change.
Run from the project root: python experiments/v9/score_v9.py [--cv]   (--cv = training rows only, no test file read)
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import model as ml  # noqa: E402

D, HERE = ROOT / "data", Path(__file__).parent
NEW = ["bottles_cans", "light_bulbs", "tires", "metal_appliances", "propane_tank"]


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8", newline="")))


def score(model, policy, pairs):
    out = []
    for text, want in pairs:
        s = ml.suggest(model, text, policy)
        out.append((text, want, s["label"], s["preselect"]))
    return out


def line(name, out):
    right = sum(w == g for _, w, g, _ in out)
    pre = [o for o in out if o[3]]
    wrong = [o for o in pre if o[1] != o[2]]
    return f"| {name} | {len(out)} | {right} ({right / len(out):.0%}) | {len(pre)} | {len(wrong)} |", wrong


def cross_validate(cfg):
    """5-fold CV over the authored rows (train.csv + train_v9.csv); the Toronto rows always stay in training."""
    import train as tr
    from sklearn.model_selection import StratifiedGroupKFold
    texts, labels = ml.load_examples(D / "train.csv")
    t2, l2 = ml.load_examples(D / "train_v9.csv")
    texts, labels = texts + t2, labels + l2
    tt, tl = ml.load_examples(D / "external/toronto_v9_train.csv")
    groups = tr.phrase_families(texts)
    out = []
    for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=42).split(texts, labels, groups):
        m = ml.build_pipeline(cfg["settings"])
        X = [texts[i] for i in a] + tt
        y = [labels[i] for i in a] + tl
        w = [1.0] * len(a) + [0.05 if k == "not_supported" else 1.0 for k in tl]
        m.fit(X, y, logisticregression__sample_weight=w)
        out += score(m, cfg["policy"], [(texts[i], labels[i]) for i in b])
    return out


if __name__ == "__main__":
    v8, v9 = (json.loads((HERE / f"config_{v}.json").read_text()) for v in ("v8", "v9"))
    if "--cv" in sys.argv:
        out = cross_validate(v9)
        print(line("CV, authored rows", out)[0])
        for lab in sorted({o[1] for o in out}):
            print(line(lab, [o for o in out if o[1] == lab])[0])
        print("\n".join(f"  wrong pre-fill: {t!r} {w} -> {g}" for t, w, g, p in out if p and w != g))
        raise SystemExit
    v8["settings"] = {**v8["settings"]}
    m8 = ml.train(ROOT / "baseline/v8-train.csv", v8["settings"])
    m9 = ml.train(D / "train.csv", v9["settings"])
    change = {(r["file"], r["text"]): r["label_v9"] for r in rows(D / "label_changes_v9.csv")}
    report = ["| Test | Lines | Right | Pre-filled | Wrong pre-fills |", "|---|---:|---:|---:|---:|"]
    notes = []

    def add(name, model, cfg, pairs):
        text, wrong = line(name, score(model, cfg["policy"], pairs))
        report.append(text)
        notes.append((name, wrong))

    h = [(r["text"], r["label"]) for r in rows(D / "holdout_v9.csv")]
    add("New phrases, locked first (v9)", m9, v9, h)
    old = []
    for f in ["test.csv"] + [f"holdout_v{i}.csv" for i in range(2, 7)]:
        old += [(r["text"], r["label"]) for r in rows(D / f) if (f, r["text"]) not in change]
    add("Older phrase sets, unchanged labels (v8)", m8, v8, old)
    add("Older phrase sets, unchanged labels (v9)", m9, v9, old)
    b8 = {r["text"]: r["label"] for r in rows(D / "external/brisbane_v8_test.csv")}
    b9 = [(r["text"], r["label"]) for r in rows(D / "external/brisbane_v9_test.csv")]
    same = [(t, y) for t, y in b9 if b8[t] == y]
    add("Brisbane, unchanged labels (v8)", m8, v8, same)
    add("Brisbane, unchanged labels (v9)", m9, v9, same)
    add("Brisbane, new items (v9)", m9, v9, [(t, y) for t, y in b9 if b8[t] != y])
    print("\n".join(report))
    for name, wrong in notes:
        print(f"\n{name}: " + "; ".join(f"{t!r} {w}->{g}" for t, w, g, _ in wrong))
