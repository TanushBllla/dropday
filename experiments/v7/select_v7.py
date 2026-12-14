"""v7 selection: grouped CV on data/train.csv + Toronto-train only (Toronto-test is never read).

Writes results/v7_selection.md and experiments/v7/frozen.json (winner + pre-fill rule).
Rules: results/v7_gate.md.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v7lib as lib  # noqa: E402
import model as ml  # noqa: E402
import train as tr  # noqa: E402

FROZEN = Path(__file__).parent / "frozen.json"
REPORT = lib.ROOT / "results" / "v7_selection.md"
ROUND = 2
TOR_PRECISION = 0.92 if ROUND == 2 else 0.95
UNSUPPORTED_GRID = [0.0, 0.2, 0.4] if ROUND == 2 else [0.0]
CANDIDATES = lib.candidates_round2() if ROUND == 2 else lib.candidates()


def groups_for(texts, source):
    dd = [i for i, s in enumerate(source) if s == "dd"]
    fam = tr.phrase_families([texts[i] for i in dd])
    groups = np.zeros(len(texts), dtype=int)
    groups[dd] = fam
    nxt = fam.max() + 1
    for i, s in enumerate(source):
        if s == "tor":
            groups[i] = nxt
            nxt += 1
    return groups


def oof(cand, texts, labels, source, groups):
    texts, labels = np.array(texts), np.array(labels)
    classes = sorted(set(labels))
    runs = []
    for seed in tr.SEEDS:
        proba = np.zeros((len(texts), len(classes)))
        for tr_idx, va_idx in StratifiedGroupKFold(n_splits=tr.FOLDS, shuffle=True, random_state=seed).split(
                texts, labels, groups):
            w = lib.weights_for(cand, [source[i] for i in tr_idx], list(labels[tr_idx]))
            model = lib.fit(cand, texts[tr_idx], labels[tr_idx], w)
            cols = [classes.index(c) for c in model.classes_]
            proba[np.ix_(va_idx, cols)] = model.predict_proba(texts[va_idx])
        runs.append(proba)
    return classes, runs


def accs(classes, runs, labels, source):
    labels, source = np.array(labels), np.array(source)
    out = {"dd": [], "tor_sup": [], "tor_uns": []}
    for proba in runs:
        right = np.array(classes)[proba.argmax(1)] == labels
        out["dd"].append(right[source == "dd"].mean())
        out["tor_sup"].append(right[(source == "tor") & (labels != "not_supported")].mean())
        out["tor_uns"].append(right[(source == "tor") & (labels == "not_supported")].mean())
    return {k: float(np.mean(v)) for k, v in out.items()}


def select_policy(classes, runs, texts, labels, source):
    """train.py's grid; >= 95% pre-fill precision on train.csv rows AND on Toronto rows."""
    idx = {s: [i for i, x in enumerate(source) if x == s] for s in ("dd", "tor")}

    def sub(s):
        return [r[idx[s]] for r in runs], [texts[i] for i in idx[s]], [labels[i] for i in idx[s]]

    rows = []
    for score in tr.SCORE_GRID:
        for margin in tr.MARGIN_GRID:
            for pair in tr.PAIR_GRID:
                for um in UNSUPPORTED_GRID:
                    pol = {"min_score": score, "min_margin": margin, "pair_margin": pair, "ambiguous_terms": True}
                    if um:
                        pol["unsupported_margin"] = um
                    dd = tr.policy_stats(classes, *sub("dd"), pol)
                    to = tr.policy_stats(classes, *sub("tor"), pol)
                    rows.append({**pol, "unsupported_margin": um, "rate": dd["rate"], "precision": dd["precision"],
                                 "lookalike_wrong": dd["lookalike_wrong"] + to["lookalike_wrong"],
                                 "tor_rate": to["rate"], "tor_precision": to["precision"]})
    passing = [r for r in rows if r["precision"] >= 0.95 and r["tor_precision"] >= TOR_PRECISION]
    if not passing:
        return None, rows
    floor = max(r["rate"] for r in passing) - tr.MAX_COVERAGE_LOSS
    best = min((r for r in passing if r["rate"] >= floor - 1e-9),
               key=lambda r: (r["lookalike_wrong"], -r["rate"], -r["precision"], -r["min_score"]))
    return best, rows


def main():
    texts, labels, source = lib.training_pool()
    groups = groups_for(texts, source)
    results = {}
    lines = [f"# v7 selection, round {ROUND} ({datetime.now().isoformat(timespec='minutes')})", "",
             f"Pool: {source.count('dd')} train.csv rows + {source.count('tor')} Toronto-train rows. "
             f"Grouped {tr.FOLDS}-fold CV, seeds {tr.SEEDS}. Toronto-test not read.", "",
             "| Candidate | train.csv rows | Toronto supported | Toronto not supported | Selection score |",
             "|---|---|---|---|---|"]
    for name, cand in CANDIDATES.items():
        classes, runs = oof(cand, texts, labels, source, groups)
        a = accs(classes, runs, labels, source)
        a["score"] = (a["dd"] + a["tor_sup"] + a["tor_uns"]) / 3
        results[name] = (a, classes, runs)
        lines.append(f"| {name} | {a['dd']:.1%} | {a['tor_sup']:.1%} | {a['tor_uns']:.1%} | {a['score']:.1%} |")
        print(lines[-1], flush=True)
    v3dd = results["v3"][0]["dd"]
    eligible = {n: r for n, r in results.items() if r[0]["dd"] >= v3dd - 0.01}
    best = max(eligible, key=lambda n: eligible[n][0]["score"])
    tfidf = [n for n in eligible if CANDIDATES[n]["features"] == "tfidf"]
    best_tfidf = max(tfidf, key=lambda n: eligible[n][0]["score"])
    if eligible[best_tfidf][0]["score"] >= eligible[best][0]["score"] - 0.005:
        best = best_tfidf
    a, classes, runs = results[best]
    policy, rows = select_policy(classes, runs, texts, labels, source)
    lines += ["", f"Eligible (train.csv rows within 1 point of v3's {v3dd:.1%}): {len(eligible)} of {len(results)}.",
              f"**Winner: {best}** (score {a['score']:.1%}).", ""]
    if policy is None:
        lines.append(f"No pre-fill rule reached 95% on train.csv rows and {TOR_PRECISION:.0%} on Toronto rows; "
                     "the round stops here (v3 stays).")
    else:
        lines += [f"Pre-fill rule: score >= {policy['min_score']}, margin >= {policy['min_margin']}, "
                  f"look-alike margin {policy['pair_margin']}, not-supported close-call margin "
                  f"{policy['unsupported_margin']}, ambiguous words ask. CV: train.csv rows pre-filled "
                  f"{policy['rate']:.1%} ({policy['precision']:.1%} right); Toronto rows pre-filled "
                  f"{policy['tor_rate']:.1%} ({policy['tor_precision']:.1%} right)."]
        v3_rule = tr.policy_stats(results["v3"][1], [r[[i for i, s in enumerate(source) if s == 'dd']]
                                                      for r in results["v3"][2]],
                                  [t for t, s in zip(texts, source) if s == "dd"],
                                  [l for l, s in zip(labels, source) if s == "dd"], ml.load_config()["policy"])
        lines.append(f"For reference, v3 with its shipped rule in the same CV: train.csv rows pre-filled "
                     f"{v3_rule['rate']:.1%} ({v3_rule['precision']:.1%} right).")
        pol = {k: policy[k] for k in ("min_score", "min_margin", "pair_margin", "ambiguous_terms")}
        if policy["unsupported_margin"]:
            pol["unsupported_margin"] = policy["unsupported_margin"]
        FROZEN.write_text(json.dumps({"name": best, "candidate": CANDIDATES[best], "round": ROUND,
                                      "policy": pol,
                                      "cv": a, "frozen_at": datetime.now().isoformat(timespec="seconds")},
                                     indent=2) + "\n")
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[-6:]))


if __name__ == "__main__":
    main()
