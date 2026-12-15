"""Choose OneTrip's model settings and pre-selection rule, using the training data only.

Run:  python train.py

What it does:
1. Groups near-identical phrases in data/train.csv into "families" (similarity >= 0.7),
   so a phrase and its paraphrase never land on opposite sides of a validation split.
2. Runs grouped 5-fold cross-validation 3 times (seeds 42, 43, 44) for each candidate
   setting in model.CANDIDATES and records out-of-fold top-choice accuracy.
3. Keeps the original "v1" settings unless a candidate beats it by at least 1 percentage point.
4. Picks the pre-selection rule (minimum score, minimum top-two margin, and the look-alike
   margin) on the same out-of-fold predictions. Rule for choosing (set 2026-11-09, before v3
   was fit): among rules whose pre-filled answers are at least 95% correct and that pre-fill
   no more than 5 points less than the best such rule, take the one with the fewest wrong
   pre-fills between look-alike items (model.LOOKALIKE_PAIRS); ties go to more pre-fills.
   Ambiguous words (bags, notebook, oil) always ask.
5. Saves the choice to model_config.json and a report to results/model_selection.md.

The test sets (data/test.csv, data/holdout_v2.csv and the clarify files) are never read here.
"""

import json
import sys
import re
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

import model as ml

SEEDS = [42, 43, 44]
FOLDS = 5
FAMILY_SIMILARITY = 0.7
MIN_GAIN = 0.01  # a candidate must beat v1 by this much to replace it
TARGET_PRECISION = 0.95
SCORE_GRID = [round(0.30 + 0.05 * i, 2) for i in range(11)]  # 0.30 ... 0.80
MARGIN_GRID = [0.0, 0.1, 0.2, 0.3]
PAIR_GRID = [0.0, 0.25, 0.5, 0.75, 1.01]  # 1.01 means: always ask when the top two are look-alikes
MAX_COVERAGE_LOSS = 0.05
REPORT = Path(__file__).parent / "results" / "model_selection.md"


def phrase_families(texts):
    """Group ids: phrases with similarity >= FAMILY_SIMILARITY (directly or via a chain) share one."""
    norm = [re.sub(r"[^a-z0-9 ]", "", t.lower()) for t in texts]
    parent = list(range(len(texts)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if SequenceMatcher(None, norm[i], norm[j]).ratio() >= FAMILY_SIMILARITY:
                parent[root(i)] = root(j)
    return np.array([root(i) for i in range(len(texts))])


def out_of_fold(texts, labels, settings, groups):
    """One out-of-fold probability matrix per seed. Columns follow sorted(set(labels))."""
    texts, labels = np.array(texts), np.array(labels)
    classes = sorted(set(labels))
    runs = []
    for seed in SEEDS:
        proba = np.zeros((len(texts), len(classes)))
        splitter = StratifiedGroupKFold(n_splits=FOLDS, shuffle=True, random_state=seed)
        for train_idx, val_idx in splitter.split(texts, labels, groups):
            model = ml.build_pipeline(settings).fit(texts[train_idx], labels[train_idx])
            assert list(model.classes_) == classes
            proba[val_idx] = model.predict_proba(texts[val_idx])
        runs.append(proba)
    return classes, runs


def accuracy(classes, proba, labels):
    return float(np.mean(np.array(classes)[proba.argmax(1)] == np.array(labels)))


def policy_stats(classes, runs, texts, labels, policy):
    """Pre-select rate and precision of a policy, pooled over all seeds."""
    chosen = right = total = lookalike_wrong = 0
    for proba in runs:
        for row, text, label in zip(proba, texts, labels):
            ranked = sorted(zip(classes, row), key=lambda pair: pair[1], reverse=True)
            preselect, _ = ml.decide(ranked, text, policy)
            total += 1
            if preselect:
                chosen += 1
                right += ranked[0][0] == label
                lookalike_wrong += {ranked[0][0], label} in ml.LOOKALIKE_PAIRS
    return {"rate": chosen / total, "precision": right / chosen if chosen else 0.0,
            "lookalike_wrong": lookalike_wrong}


def select_policy(classes, runs, texts, labels):
    """See step 4 in the module docstring."""
    rows = []
    for score in SCORE_GRID:
        for margin in MARGIN_GRID:
            for pair_margin in PAIR_GRID:
                policy = {"min_score": score, "min_margin": margin, "pair_margin": pair_margin,
                          "ambiguous_terms": True}
                rows.append({**policy, **policy_stats(classes, runs, texts, labels, policy)})
    passing = [r for r in rows if r["precision"] >= TARGET_PRECISION]
    if passing:
        floor = max(r["rate"] for r in passing) - MAX_COVERAGE_LOSS
        pool = [r for r in passing if r["rate"] >= floor - 1e-9]
        best = min(pool, key=lambda r: (r["lookalike_wrong"], -r["rate"], -r["precision"], -r["min_score"]))
    else:
        best = max(rows, key=lambda r: (r["precision"], r["rate"]))
    policy = {k: best[k] for k in ("min_score", "min_margin", "pair_margin", "ambiguous_terms")}
    return policy, best, rows


def main():
    shipped = json.loads(ml.CONFIG_JSON.read_text(encoding="utf-8")) if ml.CONFIG_JSON.exists() else {}
    if "features" in shipped.get("settings", {}) and "--replace-shipped" not in sys.argv:
        sys.exit(f"model_config.json holds the shipped {shipped.get('name')} model, which this script can't choose. "
                 "It re-fits from data/train.csv every time the app starts, so new training rows need no extra step. "
                 "Run `python train.py --replace-shipped` only if you mean to go back to a v3-style model.")
    texts, labels = ml.load_examples(ml.TRAIN_CSV)
    groups = phrase_families(texts)
    sizes = np.bincount(np.unique(groups, return_inverse=True)[1])
    lines = [
        f"# OneTrip model selection ({date.today().isoformat()})",
        "",
        f"Training data: {len(texts)} phrases in data/train.csv, {len(set(labels))} labels.",
        f"Phrase families (similarity >= {FAMILY_SIMILARITY}): {len(sizes)} families, largest has {sizes.max()} phrases.",
        f"Validation: grouped {FOLDS}-fold cross-validation, repeated with seeds {SEEDS}. No test data is used.",
        "",
        "## Candidate settings (out-of-fold top-choice accuracy)",
        "",
        "| Candidate | Mean | " + " | ".join(f"Seed {s}" for s in SEEDS) + " |",
        "|---|---|" + "---|" * len(SEEDS),
    ]
    results = {}
    for name, settings in ml.CANDIDATES.items():
        classes, runs = out_of_fold(texts, labels, settings, groups)
        accs = [accuracy(classes, p, labels) for p in runs]
        results[name] = (float(np.mean(accs)), classes, runs)
        lines.append(f"| {name} | {np.mean(accs):.1%} | " + " | ".join(f"{a:.1%}" for a in accs) + " |")

    best_name = max(results, key=lambda n: results[n][0])
    chosen = best_name if results[best_name][0] >= results["v1"][0] + MIN_GAIN else "v1"
    lines += [
        "",
        f"Rule: keep v1 unless a candidate beats it by at least {MIN_GAIN:.0%} point. "
        f"Best candidate: **{best_name}** ({results[best_name][0]:.1%}) vs v1 ({results['v1'][0]:.1%}). "
        f"Chosen: **{chosen}**.",
    ]

    _, classes, runs = results[chosen]
    policy, best, rows = select_policy(classes, runs, texts, labels)
    v1_rule = policy_stats(classes, runs, texts, labels, ml.V1_POLICY)
    lines += [
        "",
        "## Pre-selection rule (same out-of-fold predictions)",
        "",
        f"Goal: keep pre-filled answers at least {TARGET_PRECISION:.0%} correct; within "
        f"{MAX_COVERAGE_LOSS:.0%} points of the most pre-fills, make the fewest look-alike mistakes. "
        "Ambiguous words (bags, notebook, oil) always ask.",
        "",
        f"- Old rule (score >= 0.5, no margin, no ambiguous-word check): pre-fills {v1_rule['rate']:.1%}, "
        f"{v1_rule['precision']:.1%} of those correct.",
        f"- Chosen rule (score >= {policy['min_score']}, margin >= {policy['min_margin']}, "
        f"look-alike margin {policy['pair_margin']}): pre-fills {best['rate']:.1%}, "
        f"{best['precision']:.1%} of those correct, {best['lookalike_wrong']} wrong look-alike pre-fills "
        f"(old rule: {v1_rule['lookalike_wrong']}).",
        "",
        "Rules that reached the 95% goal and stayed within 5 points of the most pre-fills, fewest look-alike mistakes first:",
        "",
        "| Min score | Min margin | Look-alike margin | Pre-filled | Correct when pre-filled | Wrong look-alike pre-fills |",
        "|---|---|---|---|---|---|",
    ]
    floor = max(r["rate"] for r in rows if r["precision"] >= TARGET_PRECISION) - MAX_COVERAGE_LOSS
    passing = sorted((r for r in rows if r["precision"] >= TARGET_PRECISION and r["rate"] >= floor - 1e-9),
                     key=lambda r: (r["lookalike_wrong"], -r["rate"]))
    lines += [f"| {r['min_score']} | {r['min_margin']} | {r['pair_margin']} | {r['rate']:.1%} | "
              f"{r['precision']:.1%} | {r['lookalike_wrong']} |" for r in passing[:10]]

    config = {
        "name": chosen,
        "settings": ml.CANDIDATES[chosen],
        "policy": policy,
        "chosen_on": f"grouped {FOLDS}-fold CV on data/train.csv ({len(texts)} phrases), seeds {SEEDS}",
        "validation": {
            "top_choice_accuracy": round(results[chosen][0], 4),
            "preselect_rate": round(best["rate"], 4),
            "preselect_precision": round(best["precision"], 4),
        },
        "date": date.today().isoformat(),
    }
    ml.CONFIG_JSON.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    report = "\n".join(lines) + "\n"
    print(report)
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(f"Saved {ml.CONFIG_JSON.name} and {REPORT}")


if __name__ == "__main__":
    main()
