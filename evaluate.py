"""Reproducible evaluation of OneTrip's item suggester.

Run:  python evaluate.py      (after python train.py)

Compares these systems on exactly the same examples:
  keyword                  the keyword lookup baseline
  v1 original              275 phrases; pre-fill if score >= 0.5
  v2 shipped before        371 phrases; v2 rule (score >= 0.55, ambiguous words ask)
  v2 model + v3 rule       v2 model with the look-alike rule chosen the v3 way on v2 data
  v3 model + v2 rule       441 phrases with the v2 rule
  v3 shipped               441 phrases + v3 rule (settings and rule from model_config.json)
"v2 shipped -> v3 model + v2 rule" shows what new training changed.
"v2 shipped -> v2 model + v3 rule" shows what the new look-alike rule changed.

Benchmarks:
  holdout_v3.csv, holdout_clarify_v3.csv   authored and locked before v3 training (fresh)
  test.csv, holdout_v2.csv, clarify_cases.csv, holdout_clarify_v2.csv
                                           seen earlier: regression checks only
  volunteer_holdout.csv                    added automatically if it exists (real phrases)
All authored files were written by the same author as the training data.

Decision rule, fixed before this version first ran (2026-11-09): ship v3 if, on the fresh v3
holdout, the v3 model's top choice >= the v2 model's, v3 shipped makes no more wrong pre-fills
than v2 shipped, v3 shipped is safe on at least as many fresh clarify inputs, and on each
regression set the v3 model's top choice is no more than 2 below the v2 model's. Otherwise
revert data/train.csv and model_config.json to baseline/v2-2026-11-08/.

Prints a report and saves it to results/evaluation.md.
"""

import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from scipy.stats import binomtest

import model as ml
import rules as rl
import train as tr

ROOT = Path(__file__).parent
DATA = ROOT / "data"
BASELINE = ROOT / "baseline" / "v1-2026-11-08"
BASELINE_V2 = ROOT / "baseline" / "v2-2026-11-08"
RESULTS = ROOT / "results" / "evaluation.md"
VOLUNTEER_HOLDOUT = DATA / "volunteer_holdout.csv"  # optional: see VOLUNTEER-PROTOCOL.md
NEAR_DUPLICATE = 0.8  # SequenceMatcher ratio at or above this counts as a near-duplicate

V2_OLD, V2_NEW_RULE, V3_OLD_RULE, V3 = ("v2 shipped before", "v2 model + v3 rule",
                                        "v3 model + v2 rule", "v3 shipped")


def normalize(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def near_duplicates(train_texts, test_texts):
    """Pairs (test, train, ratio) whose normalized text is too similar."""
    train_norm = [(t, normalize(t)) for t in train_texts]
    pairs = []
    for test in test_texts:
        for train, train_n in train_norm:
            ratio = SequenceMatcher(None, normalize(test), train_n).ratio()
            if ratio >= NEAR_DUPLICATE:
                pairs.append((test, train, round(ratio, 2)))
    return pairs


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def locked_hashes():
    """{filename: hash} from data/HOLDOUT_LOCK.txt and the v1 baseline SHA256SUMS."""
    locks = {}
    for path in (DATA / "HOLDOUT_LOCK.txt", BASELINE / "SHA256SUMS"):
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and len(parts[0]) == 64:
                locks[Path(parts[1]).name] = parts[0]
    return locks


def next_step(label, preselect, rules):
    """What the app does with a suggestion before the user touches anything."""
    if not preselect:
        return "choose_manually"
    if label == "not_supported":
        return "not_supported"
    if rl.question(rules, label):
        return "ask_detail"
    return "confirm"


def read_clarify(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_systems():
    """Each system maps a text to (label or None, preselect)."""
    config = ml.load_config()
    v2_config = json.loads((BASELINE_V2 / "model_config.json").read_text())
    v1_model = ml.train(BASELINE / "train.csv", ml.V1)
    v2_model = ml.train(BASELINE_V2 / "train.csv", v2_config["settings"])
    v3_model = ml.train(ml.TRAIN_CSV, config["settings"])
    # The v3 rule-selection procedure from train.py, run on the v2 training data.
    v2_texts, v2_labels = ml.load_examples(BASELINE_V2 / "train.csv")
    classes, runs = tr.out_of_fold(v2_texts, v2_labels, v2_config["settings"], tr.phrase_families(v2_texts))
    v2_new_rule, _, _ = tr.select_policy(classes, runs, v2_texts, v2_labels)

    def ml_system(model, policy):
        def run(text):
            s = ml.suggest(model, text, policy)
            return s["label"], s["preselect"]
        return run

    def keyword(text):
        label = ml.keyword_baseline(text)
        return label, label is not None

    systems = {
        "keyword": keyword,
        "v1 original": ml_system(v1_model, ml.V1_POLICY),
        V2_OLD: ml_system(v2_model, v2_config["policy"]),
        V2_NEW_RULE: ml_system(v2_model, v2_new_rule),
        V3_OLD_RULE: ml_system(v3_model, v2_config["policy"]),
        V3: ml_system(v3_model, config["policy"]),
    }
    policies = {"v2 shipped": v2_config["policy"], "v2 model + v3 rule": v2_new_rule, "v3": config["policy"]}
    return systems, policies, config


def score_labeled(system, texts, labels):
    out = [system(t) for t in texts]
    right = [p == y for (p, _), y in zip(out, labels)]
    pre = [s for _, s in out]
    return {
        "n": len(texts),
        "right": sum(right),
        "pre": sum(pre),
        "pre_right": sum(r and s for r, s in zip(right, pre)),
        "preds": [p for p, _ in out],
        "wrong_pre": [(t, y, p) for t, y, (p, s) in zip(texts, labels, out) if s and p != y],
    }


def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def main():
    rules = rl.load()
    systems, policies, config = build_systems()
    train_texts, _ = ml.load_examples(ml.TRAIN_CSV)
    locks = locked_hashes()
    lines = [f"# OneTrip model evaluation ({date.today().isoformat()})", ""]

    labeled = {
        "holdout_v3.csv (fresh: authored, locked before v3 training)": ml.load_examples(DATA / "holdout_v3.csv"),
        "holdout_v2.csv (seen; regression check)": ml.load_examples(DATA / "holdout_v2.csv"),
        "test.csv (seen; regression check)": ml.load_examples(DATA / "test.csv"),
    }
    if VOLUNTEER_HOLDOUT.exists():
        labeled["volunteer_holdout.csv (real volunteer phrases, never trained on)"] = ml.load_examples(VOLUNTEER_HOLDOUT)
    clarify = {
        "holdout_clarify_v3.csv (fresh: authored, locked before v3 training)": read_clarify(DATA / "holdout_clarify_v3.csv"),
        "holdout_clarify_v2.csv (seen; regression check)": read_clarify(DATA / "holdout_clarify_v2.csv"),
        "clarify_cases.csv (seen; regression check)": read_clarify(DATA / "clarify_cases.csv"),
    }
    every_eval_text = [t for texts, _ in labeled.values() for t in texts] + \
                      [c["text"] for cases in clarify.values() for c in cases]
    dupes = near_duplicates(train_texts, every_eval_text)

    lines += ["## Data checks", ""]
    for name in ["test.csv", "clarify_cases.csv", "holdout_v2.csv", "holdout_clarify_v2.csv",
                 "holdout_v3.csv", "holdout_clarify_v3.csv"]:
        status = "unchanged" if sha256(DATA / name) == locks[name] else "CHANGED"
        lines.append(f"- data/{name}: {status} since it was locked")
    lines += [
        f"- Training phrases: v3 {len(train_texts)} (v2 had {len(ml.load_examples(BASELINE_V2 / 'train.csv')[0])}, "
        f"v1 had {len(ml.load_examples(BASELINE / 'train.csv')[0])}).",
        f"- Near-duplicates (similarity >= {NEAR_DUPLICATE}) between v3 training data and any evaluation set: "
        f"{len(dupes)}" + "".join(f"; '{a}' ~ '{b}' ({r})" for a, b, r in dupes),
        f"- Shipped settings: {config['name']} {config['settings']}",
        "- Rules: " + "; ".join(f"{k}: {v}" for k, v in policies.items()),
        "",
        "Model scores are logistic-regression outputs. They rank guesses; they are not calibrated "
        "chances of being right.",
    ]

    results = {}
    for bench, (texts, labels) in labeled.items():
        results[bench] = {name: score_labeled(run, texts, labels) for name, run in systems.items()}
        r = results[bench]
        lines += [
            "", f"## {bench}", "",
            "| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |",
            "|---|---|---|---|---|",
        ]
        for name, s in r.items():
            lines.append(f"| {name} | {s['right']}/{s['n']} ({pct(s['right'], s['n'])}) | "
                         f"{s['pre']}/{s['n']} ({pct(s['pre'], s['n'])}) | "
                         f"{s['pre_right']}/{s['pre']} ({pct(s['pre_right'], s['pre'])}) | {len(s['wrong_pre'])} |")
        lines.append("")
        lines.append("For the keyword baseline, 'pre-filled' means a keyword matched.")

        v2_right = [p == y for p, y in zip(r[V2_OLD]["preds"], labels)]
        v3_right = [p == y for p, y in zip(r[V3]["preds"], labels)]
        fixed = sum(b and not a for a, b in zip(v2_right, v3_right))
        broke = sum(a and not b for a, b in zip(v2_right, v3_right))
        p_value = binomtest(fixed, fixed + broke).pvalue if fixed + broke else 1.0
        lines += ["", f"v2 -> v3 model: fixed {fixed}, broke {broke} "
                      f"(exact McNemar test p = {p_value:.2f}; below 0.05 would suggest a real difference)."]

        lines += ["", "Top choice correct per label:", "",
                  "| Label | Examples | Keyword | v1 | v2 | v3 |", "|---|---|---|---|---|---|"]
        for cat in sorted(set(labels)):
            idx = [i for i, y in enumerate(labels) if y == cat]
            counts = [sum(r[s]["preds"][i] == cat for i in idx) for s in ("keyword", "v1 original", V2_OLD, V3)]
            lines.append(f"| {cat} | {len(idx)} | " + " | ".join(map(str, counts)) + " |")

        wrong = [(t, y, p) for t, y, p in zip(texts, labels, r[V3]["preds"]) if p != y]
        lines += ["", f"v3 top-choice mistakes ({len(wrong)}):", ""]
        lines += [f"- '{t}': {y} -> {p}" for t, y, p in wrong] or ["- none"]
        lines += ["", f"Wrong answers v3 shipped would pre-fill ({len(r[V3]['wrong_pre'])}):", ""]
        lines += [f"- '{t}': {y} -> {p}" for t, y, p in r[V3]["wrong_pre"]] or ["- none"]

    for bench, cases in clarify.items():
        lines += ["", f"## {bench}", "",
                  "Safe means the app asked a question, asked the user to choose, or marked the item "
                  "not supported, instead of pre-filling an item it can't stand behind.", "",
                  "| Input | Safe answers | v2 shipped | v3 shipped |", "|---|---|---|---|"]
        safe = Counter()
        for case in cases:
            allowed = case["safe_actions"].split("|")
            actions = {}
            for name, run in systems.items():
                label, pre = run(case["text"])
                actions[name] = next_step(label, pre, rules)
                safe[name] += actions[name] in allowed
            a, d = actions[V2_OLD], actions[V3]
            lines.append(f"| {case['text']} | {', '.join(allowed)} | {a}{'' if a in allowed else ' (NOT SAFE)'} | "
                         f"{d}{'' if d in allowed else ' (NOT SAFE)'} |")
        lines += ["", "Safe answers by system:", ""]
        lines += [f"- {name}: {safe[name]}/{len(cases)}" for name in systems]
        results[bench] = safe

    labeled_keys, clarify_keys = list(labeled), list(clarify)
    fresh, fresh_clarify = results[labeled_keys[0]], results[clarify_keys[0]]
    regressions_ok = all(results[k][V3]["right"] >= results[k][V2_OLD]["right"] - 2 for k in labeled_keys[1:3])
    keep = (fresh[V3]["right"] >= fresh[V2_OLD]["right"]
            and len(fresh[V3]["wrong_pre"]) <= len(fresh[V2_OLD]["wrong_pre"])
            and fresh_clarify[V3] >= fresh_clarify[V2_OLD] and regressions_ok)
    lines += [
        "", "## Decision", "",
        f"- Fresh holdout top choice: v3 {fresh[V3]['right']} vs v2 {fresh[V2_OLD]['right']}.",
        f"- Fresh holdout wrong pre-fills: v3 shipped {len(fresh[V3]['wrong_pre'])} vs v2 shipped "
        f"{len(fresh[V2_OLD]['wrong_pre'])}.",
        f"- Fresh clarify inputs handled safely: v3 shipped {fresh_clarify[V3]} vs v2 shipped {fresh_clarify[V2_OLD]}.",
        f"- Regression sets within 2 of v2: {'yes' if regressions_ok else 'no'}.",
        f"- Outcome: **{'ship v3' if keep else 'revert to v2 (baseline/v2-2026-11-08)'}**.",
    ]

    report = "\n".join(lines) + "\n"
    print(report)
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(report, encoding="utf-8")
    print(f"Saved to {RESULTS}")


if __name__ == "__main__":
    main()
