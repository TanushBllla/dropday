"""v8 selection: grouped CV on data/train.csv + all labeled Toronto rows. Brisbane is never read here.
Rules: results/v8_gate.md. Writes results/v8_selection.md and experiments/v8/frozen.json."""

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v7"))
import v7lib as lib  # noqa: E402
import select_v7 as sv  # noqa: E402
import model as ml  # noqa: E402
import train as tr  # noqa: E402

FROZEN, REPORT = HERE / "frozen.json", lib.ROOT / "results" / "v8_selection.md"
EXTRA_PAIRS = [["battery", "electronics"], ["battery", "laptop"]]
SAFETY = {"split_multi": True, "split_guard": True, "aerosol_check": True, "extra_terms": True}


def pool():
    dt, dl = ml.load_examples(ml.TRAIN_CSV)
    tt, tl = lib.load_csv(lib.T_TRAIN)
    ut, ul = lib.load_csv(lib.T_TEST)
    return dt + tt + ut, dl + tl + ul, ["dd"] * len(dt) + ["tor"] * (len(tt) + len(ut))


def candidates():
    out = {"v3": {"features": "tfidf", "C": 10, "ws": 0.0, "wu": 0.0}}
    for ws in (0.5, 1.0):
        for wu in (0.03, 0.05):
            out[f"hybrid+T C10 ws{ws} wu{wu}"] = {"features": "hybrid", "C": 10, "ws": ws, "wu": wu}
    return out


def stats(classes, runs, texts, labels, pol):
    chosen = right = total = 0
    for proba in runs:
        for row, text, label in zip(proba, texts, labels):
            ranked = sorted(zip(classes, row), key=lambda p: p[1], reverse=True)
            pre, _ = ml.decide(ranked, text, pol)
            total += 1
            if pre:
                chosen += 1
                right += ranked[0][0] == label
    return {"rate": chosen / total, "precision": right / chosen if chosen else 0.0, "wrong": chosen - right}


def main():
    texts, labels, source = pool()
    groups = sv.groups_for(texts, source)
    dd = [i for i, s in enumerate(source) if s == "dd"]
    to = [i for i, s in enumerate(source) if s == "tor"]
    sub = lambda runs, idx: ([r[idx] for r in runs], [texts[i] for i in idx], [labels[i] for i in idx])
    lines = [f"# v8 selection ({datetime.now().isoformat(timespec='minutes')})", "",
             f"Pool: {len(dd)} train.csv rows + {len(to)} Toronto rows. Grouped {tr.FOLDS}-fold CV, seeds {tr.SEEDS}. "
             "Brisbane not read.", "", "| Candidate | train.csv rows | Toronto supported | Toronto not supported | Score |",
             "|---|---|---|---|---|"]
    res = {}
    for name, cand in candidates().items():
        classes, runs = sv.oof(cand, texts, labels, source, groups)
        a = sv.accs(classes, runs, labels, source)
        a["score"] = (a["dd"] + a["tor_sup"] + a["tor_uns"]) / 3
        res[name] = (a, classes, runs)
        lines.append(f"| {name} | {a['dd']:.1%} | {a['tor_sup']:.1%} | {a['tor_uns']:.1%} | {a['score']:.1%} |")
        print(lines[-1], flush=True)
    v3a, v3c, v3r = res["v3"]
    v3_rate = stats(v3c, *sub(v3r, dd), ml.load_config()["policy"])["rate"]
    eligible = {n: r for n, r in res.items() if n != "v3" and r[0]["dd"] >= v3a["dd"] - 0.01}
    best = max(eligible, key=lambda n: eligible[n][0]["score"])
    a, classes, runs = res[best]
    rows = []
    for score in tr.SCORE_GRID:
        for margin in tr.MARGIN_GRID:
            for pair in tr.PAIR_GRID:
                for um in (0.0, 0.2, 0.4):
                    pol = {"min_score": score, "min_margin": margin, "pair_margin": pair, "ambiguous_terms": True,
                           "extra_pairs": EXTRA_PAIRS, "unsupported_margin": um, **SAFETY}
                    d, t = stats(classes, *sub(runs, dd), pol), stats(classes, *sub(runs, to), pol)
                    rows.append((pol, d, t))
    ok = [r for r in rows if r[1]["precision"] >= 0.95 and r[2]["precision"] >= 0.92 and r[1]["rate"] >= v3_rate]
    lines += ["", f"Winner: **{best}** (score {a['score']:.1%}). v3 pre-fills {v3_rate:.1%} of train.csv rows in this CV.", ""]
    if not ok:
        lines.append("No pre-fill rule met 95% / 92% while pre-filling at least as much as v3. Round stops; v3 stays.")
    else:
        pol, d, t = min(ok, key=lambda r: (r[1]["wrong"], -r[1]["rate"]))
        lines.append(f"Rule: {json.dumps(pol)}. CV: train.csv rows pre-filled {d['rate']:.1%} ({d['precision']:.1%} right, "
                     f"{d['wrong']} wrong over 3 seeds); Toronto rows {t['rate']:.1%} ({t['precision']:.1%} right).")
        FROZEN.write_text(json.dumps({"name": best, "candidate": candidates()[best], "policy": pol, "cv": a,
                                      "frozen_at": datetime.now().isoformat(timespec="seconds")}, indent=2) + "\n")
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[-3:]))


if __name__ == "__main__":
    main()
