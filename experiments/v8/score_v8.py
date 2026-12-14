"""v8: score v3 and the frozen v8 model ONCE on the Brisbane list, plus the regression and clarify sets.

Refuses to run if results/v8_report.md exists or if a locked file changed. Rules: results/v8_gate.md.
"""

import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v7"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import v7lib as lib  # noqa: E402
import select_v8 as s8  # noqa: E402
import evaluate as ev  # noqa: E402
import model as ml  # noqa: E402
import rules as rl  # noqa: E402

ROOT = lib.ROOT
DATA = ROOT / "data"
REPORT = ROOT / "results" / "v8_report.md"
TEST = lib.EXT / "brisbane_v8_test.csv"
FROZEN = Path(__file__).parent / "frozen.json"
REGRESSION = ["test.csv", "holdout_v2.csv", "holdout_v3.csv", "holdout_v4.csv", "holdout_v5.csv", "holdout_v6.csv"]
CLARIFY = ["clarify_cases.csv"] + [f"holdout_clarify_v{i}.csv" for i in range(2, 7)]
DEMO = ["a dead Chromebook", "the plastic bags my groceries came in", "half a can of paint", "bags"]


def check_lock():
    for line in (lib.EXT / "LOCK_v8.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        digest, rel = line.split()
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"{rel} changed since it was locked")


def fit_v8(cand):
    texts, labels, source = s8.pool()
    return lib.fit(cand, texts, labels, lib.weights_for(cand, source, labels))


def run_system(model, policy):
    def run(text):
        s = ml.suggest(model, text, policy)
        return s["label"], s["preselect"]
    return run


def score(run, texts, labels):
    out = [run(t) for t in texts]
    rows = [{"text": t, "y": y, "p": p, "pre": s} for t, y, (p, s) in zip(texts, labels, out)]
    sup = [r for r in rows if r["y"] != "not_supported"]
    uns = [r for r in rows if r["y"] == "not_supported"]
    return {
        "rows": rows, "n": len(rows),
        "right": sum(r["p"] == r["y"] for r in rows),
        "sup_n": len(sup), "sup_right": sum(r["p"] == r["y"] for r in sup),
        "uns_n": len(uns), "uns_right": sum(r["p"] == r["y"] for r in uns),
        "pre": sum(r["pre"] for r in rows),
        "wrong_pre": [r for r in rows if r["pre"] and r["p"] != r["y"]],
        "risky": [r for r in uns if r["pre"] and r["p"] != "not_supported"],
    }


def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def main():
    if REPORT.exists():
        sys.exit("results/v8_report.md exists: Brisbane is scored once.")
    check_lock()
    frozen = json.loads(FROZEN.read_text())
    config = ml.load_config()
    systems = {
        "keyword": lambda t: (ml.keyword_baseline(t), ml.keyword_baseline(t) is not None),
        "v3": run_system(ml.train(ml.TRAIN_CSV, config["settings"]), config["policy"]),
        "v8": run_system(fit_v8(frozen["candidate"]), frozen["policy"]),
    }
    rules = rl.load()
    tt, tl = lib.load_csv(TEST)
    pool_texts, _, _ = s8.pool()
    dupes = ev.near_duplicates(pool_texts, tt)
    dupe_texts = {a for a, _, _ in dupes}

    lines = [f"# v8 report ({datetime.now().isoformat(timespec='minutes')})", "",
             f"Frozen winner: **{frozen['name']}** {frozen['candidate']}, pre-fill rule {frozen['policy']}.",
             f"Rules fixed beforehand: [v8_gate.md](v8_gate.md). Selection: [v8_selection.md](v8_selection.md).", ""]

    # ---- Toronto-test
    T = {name: score(run, tt, tl) for name, run in systems.items()}
    lines += [f"## Brisbane list ({len(tt)} real item names, scored once)", "",
              "| System | Top choice (all) | Supported items right | Not-supported right | Pre-filled | "
              "Wrong pre-fills | Not-supported pre-filled as an item |", "|---|---|---|---|---|---|---|"]
    for name, s in T.items():
        lines.append(f"| {name} | {s['right']}/{s['n']} ({pct(s['right'], s['n'])}) | "
                     f"{s['sup_right']}/{s['sup_n']} ({pct(s['sup_right'], s['sup_n'])}) | "
                     f"{s['uns_right']}/{s['uns_n']} ({pct(s['uns_right'], s['uns_n'])}) | "
                     f"{s['pre']} ({pct(s['pre'], s['n'])}) | {len(s['wrong_pre'])} | {len(s['risky'])} |")
    lines += ["", "For the keyword baseline, 'pre-filled' means a keyword matched.", "",
              f"Near-duplicates (similarity >= {ev.NEAR_DUPLICATE}) between Brisbane and the v8 training pool: "
              f"{len(dupes)} pairs, {len(dupe_texts)} test rows."]
    if dupe_texts:
        keep = [i for i, t in enumerate(tt) if t not in dupe_texts]
        for name in ("v3", "v8"):
            rows = [T[name]["rows"][i] for i in keep]
            sup = [r for r in rows if r["y"] != "not_supported"]
            lines.append(f"- Without them, {name}: top choice {sum(r['p'] == r['y'] for r in rows)}/{len(rows)}, "
                         f"supported {sum(r['p'] == r['y'] for r in sup)}/{len(sup)}, wrong pre-fills "
                         f"{sum(r['pre'] and r['p'] != r['y'] for r in rows)}.")
    lines += ["", "| Label | Rows | keyword | v3 | v8 |", "|---|---|---|---|---|"]
    for lab in sorted(set(tl)):
        idx = [i for i, y in enumerate(tl) if y == lab]
        lines.append(f"| {lab} | {len(idx)} | " + " | ".join(
            str(sum(T[n]["rows"][i]["p"] == lab for i in idx)) for n in ("keyword", "v3", "v8")) + " |")
    for name in ("v3", "v8"):
        lines += ["", f"Wrong pre-fills, {name} ({len(T[name]['wrong_pre'])}):", ""]
        lines += [f"- '{r['text']}': {r['y']} -> {r['p']}" for r in T[name]["wrong_pre"]] or ["- none"]

    # ---- Regression sets
    lines += ["", "## Regression sets (seen before; natural phrasing)", "",
              "| Set | v3 top choice | v8 top choice | v3 pre-filled | v8 pre-filled | v3 wrong pre-fills | v8 wrong pre-fills |",
              "|---|---|---|---|---|---|---|"]
    R = {"v3": [], "v8": []}
    for name in REGRESSION:
        texts, labels = ml.load_examples(DATA / name)
        s = {n: score(systems[n], texts, labels) for n in ("v3", "v8")}
        for n in s:
            R[n] += s[n]["rows"]
        lines.append(f"| {name} | {s['v3']['right']}/{s['v3']['n']} | {s['v8']['right']}/{s['v8']['n']} | "
                     f"{s['v3']['pre']} | {s['v8']['pre']} | {len(s['v3']['wrong_pre'])} | {len(s['v8']['wrong_pre'])} |")
    tot = {n: {"n": len(R[n]), "right": sum(r["p"] == r["y"] for r in R[n]), "pre": sum(r["pre"] for r in R[n]),
               "wrong": sum(r["pre"] and r["p"] != r["y"] for r in R[n])} for n in R}
    lines.append(f"| **all** | {tot['v3']['right']}/{tot['v3']['n']} | {tot['v8']['right']}/{tot['v8']['n']} | "
                 f"{tot['v3']['pre']} | {tot['v8']['pre']} | {tot['v3']['wrong']} | {tot['v8']['wrong']} |")
    newly = [b for a, b in zip(R["v3"], R["v8"]) if b["pre"] and b["p"] != b["y"] and not (a["pre"] and a["p"] != a["y"])]
    fixed = [b for a, b in zip(R["v3"], R["v8"]) if a["p"] != a["y"] and b["p"] == b["y"]]
    broke = [b for a, b in zip(R["v3"], R["v8"]) if a["p"] == a["y"] and b["p"] != b["y"]]
    lines += ["", f"Newly wrong pre-fills ({len(newly)}):", ""]
    lines += [f"- '{r['text']}': {r['y']} -> {r['p']}" for r in newly] or ["- none"]
    lines += ["", f"Top choice fixed by v8: {len(fixed)}; broken by v8: {len(broke)}.", ""]
    lines += [f"- broken: '{r['text']}': {r['y']} -> {r['p']}" for r in broke]

    # ---- Clarify sets
    safe = Counter()
    unsafe = {"v3": [], "v8": []}
    for name in CLARIFY:
        for case in ev.read_clarify(DATA / name):
            allowed = case["safe_actions"].split("|")
            for n in ("v3", "v8"):
                label, pre = systems[n](case["text"])
                act = ev.next_step(label, pre, rules)
                if act in allowed:
                    safe[n] += 1
                else:
                    unsafe[n].append(f"'{case['text']}' -> {act} (safe: {', '.join(allowed)})")
    n_clarify = sum(len(ev.read_clarify(DATA / c)) for c in CLARIFY)
    lines += ["", "## Clarify sets", "", f"Handled safely: v3 {safe['v3']}/{n_clarify}, v8 {safe['v8']}/{n_clarify}."]
    for n in ("v3", "v8"):
        lines += ["", f"Not safe, {n}:", ""] + ([f"- {u}" for u in unsafe[n]] or ["- none"])

    # ---- Demo lines
    demo = {n: [systems[n](t) for t in DEMO] for n in ("v3", "v8")}
    lines += ["", "## Demo lines", "", "| Line | v3 | v8 |", "|---|---|---|"]
    lines += [f"| {t} | {a} | {b} |" for t, a, b in zip(DEMO, demo["v3"], demo["v8"])]

    # ---- Gate
    t3, t7 = T["v3"], T["v8"]
    g = {
        "G1 Brisbane supported +10 points and overall >= v3": (t7["sup_right"] / t7["sup_n"] >= t3["sup_right"] / t3["sup_n"] + 0.10
                                                      and t7["right"] >= t3["right"]),
        "G2 wrong pre-fills <= v3": len(t7["wrong_pre"]) <= len(t3["wrong_pre"]),
        "G3 not-supported pre-filled as item <= v3": len(t7["risky"]) <= len(t3["risky"]),
        "G4 regression sets": (tot["v8"]["right"] >= tot["v3"]["right"] - 0.01 * tot["v3"]["n"]
                               and tot["v8"]["wrong"] <= tot["v3"]["wrong"]
                               and tot["v8"]["pre"] >= tot["v3"]["pre"] - 0.05 * tot["v3"]["n"]
                               and len(newly) <= 2),
        "G5 clarify safe >= v3": safe["v8"] >= safe["v3"],
        "G6 demo unchanged": demo["v3"] == demo["v8"],
    }
    lines += ["", "## Gate", ""] + [f"- {k}: {'pass' if v else '**FAIL**'}" for k, v in g.items()]
    lines += ["- G7 test suite: checked after this report (see PROGRESS.md)", "",
              f"**Decision: {'v8 passes G1–G6' if all(g.values()) else 'keep v3'}.**"]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
