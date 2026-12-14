"""DropDay v6 run: the v5 runner with one policy change, the "not supported" close-call rule.

Run from the project folder:   .venv/bin/python experiments/v6/run_v6.py

1. Reproduce v3 (grouped CV on its own data) and run the test suite with v3 installed.
2. Compare variants with grouped 5-fold CV (seeds 42/43/44) on one shared frame: v3 phrases + the v4,
   v5 and v6 batches, near-duplicate families kept together.
     W0  shipped v3
     W1  the frozen v5 candidate (v3 + v4 + v5 batches, split prompt, split guard, spray-can question)
     W2-W4  W1 + the close-call rule (unsupported_margin 0.4 / 0.5 / 0.6): when "not supported" and a
            supported item are the top two and their scores are closer than the margin, ask instead
            of pre-filling either one
     W5-W6  W1 data + the small v6 batch (experiments/v6/batch_v6.csv) + the close-call rule (0.5 / 0.6)
     W7  v3 data + v5 fixes + the close-call rule (0.5)
   Development checks: v4's dev clarify lines (fold models) and data/dev_regression_v6.csv (the v5
   suite plus the v5 failures and close variants) run through the app (full model per variant).
3. Eligibility and ranking exactly as in v5. The best eligible variant is frozen (hashes) before any
   v6 holdout is read. If W0 ranks best, there is no candidate.
4. Score the locked v6 holdout once (fresh) plus every earlier set, v5 included (regression), for
   keyword, v3 and the candidate. Apply the gate (GATE). Pass -> install and run the test suite; keep
   only if it passes. Otherwise v3 stays installed.
5. Write results/v6_report.md, results/v6_evaluation.md and experiments/v6/experiment_log.md.
"""

import csv
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import devcheck  # noqa: E402
import evaluate as ev  # noqa: E402
import model as ml  # noqa: E402
import rules as rl  # noqa: E402
import train as tr  # noqa: E402

EXP = ROOT / "experiments" / "v6"
RUNS, LOGS, CAND = EXP / "runs", EXP / "logs", EXP / "candidate"
V3 = ROOT / "baseline" / "v3-2026-11-09"
MARKER = EXP / "PROMOTION_IN_PROGRESS"
MAX_CONFIGS, MAX_SECONDS, COVERAGE_SLACK = 24, 4 * 3600, 0.05
for d in (RUNS, LOGS, CAND):
    d.mkdir(parents=True, exist_ok=True)

log = logging.getLogger("v6")
log.setLevel(logging.INFO)
for handler in (logging.FileHandler(LOGS / "run.log"), logging.StreamHandler(sys.stdout)):
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))
    log.addHandler(handler)

GATE = """Promote the frozen candidate over v3 only if ALL hold (fixed before scoring v6):
G1 demonstrated improvement on the fresh v6 holdout: more top choices correct than v3, or more
   tricky lines handled safely than v3.
G2 zero newly risky outcomes, on fresh v6 AND every regression set (all earlier holdouts, v5
   included, and the dev regression suite through the app): no wrong pre-fill v3 didn't make, and
   nothing v3 handles safely becomes unsafe.
G3 pre-fill coverage within 5 points of v3 on every labeled set.
G4 demo lines (Chromebook, plastic bags, paint, "bags") behave exactly as with v3 in the app.
G5 the test suite passes with the candidate installed."""

V3CFG = json.loads((V3 / "model_config.json").read_text())
V3P = V3CFG["policy"]
SPLIT = {"split_multi": True, "split_or": True}
FIX = {**SPLIT, "split_guard": True, "aerosol_check": True}
CLOSE = lambda m: {"unsupported_margin": m}
VARIANTS = [
    ("W0_v3_shipped", "D0", dict(V3P)),
    ("W1_v5_candidate", "D6", {**V3P, **FIX}),
    ("W2_v5cand+close0.4", "D6", {**V3P, **FIX, **CLOSE(0.4)}),
    ("W3_v5cand+close0.5", "D6", {**V3P, **FIX, **CLOSE(0.5)}),
    ("W4_v5cand+close0.6", "D6", {**V3P, **FIX, **CLOSE(0.6)}),
    ("W5_v6batch+close0.5", "D7", {**V3P, **FIX, **CLOSE(0.5)}),
    ("W6_v6batch+close0.6", "D7", {**V3P, **FIX, **CLOSE(0.6)}),
    ("W7_v3data+fixes+close0.5", "D0", {**V3P, **FIX, **CLOSE(0.5)}),
]


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def copy_atomic(src, dst):
    tmp = Path(str(dst) + ".tmp")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


RULES = rl.load()
V3_ROWS = read_rows(V3 / "train.csv")
B4, B5 = read_rows(ROOT / "experiments/v4/batch_v4.csv"), read_rows(ROOT / "experiments/v5/batch_v5.csv")
B6 = read_rows(EXP / "batch_v6.csv")
DEV = read_rows(ROOT / "experiments/v4/dev_clarify_v4.csv")
U = V3_ROWS + B4 + B5 + B6
TEXTS, LABELS = [r["text"] for r in U], [r["label"] for r in U]
CLASSES = sorted(set(LABELS))
DATA = {"D0": {"synthetic_starter_v1", "synthetic_starter_v2_gapfill", "synthetic_starter_v3_gapfill"}}
DATA["D5"] = DATA["D0"] | {"synthetic_v5_targeted"}
DATA["D6"] = DATA["D5"] | {"synthetic_v4_targeted"}
DATA["D7"] = DATA["D6"] | {"synthetic_v6_targeted"}
START = time.time()


class Cached:
    def __init__(self, cache):
        self.classes_ = np.array(CLASSES)
        self.cache = cache

    def predict_proba(self, texts):
        return np.array([self.cache[texts[0]]])


def readings(text):
    out = {text}
    for include_or in (False, True):
        for piece in ml.line_parts(text, include_or):
            out.update(piece)
    rest = ml.aerosol_parts(text)[2]
    if rest:
        out.add(rest)
    return sorted(out)


def action(s):
    return "split" if s["reason"] == "multi_item" else ev.next_step(s["label"], s["preselect"], RULES)


def is_safe(act, safe_actions):
    allowed = safe_actions.split("|")
    return act in allowed or (act == "split" and "choose_manually" in allowed)


_OOF = {}


def oof(data):
    if data in _OOF:
        return _OOF[data]
    keep = np.array([r["origin"] in DATA[data] for r in U])
    T, Y = np.array(TEXTS), np.array(LABELS)
    dev_need = sorted({x for d in DEV for x in readings(d["text"])})
    runs = []
    for seed in tr.SEEDS:
        caches, dev_caches = [None] * len(U), []
        for train_idx, val_idx in StratifiedGroupKFold(tr.FOLDS, shuffle=True, random_state=seed).split(T, Y, GROUPS):
            fit = train_idx[keep[train_idx]]
            model = ml.build_pipeline(ml.CANDIDATES["v1"]).fit(T[fit], Y[fit])
            assert list(model.classes_) == CLASSES
            need = sorted({x for i in val_idx for x in readings(TEXTS[i])} | set(dev_need))
            probs = dict(zip(need, model.predict_proba(need)))
            for i in val_idx:
                caches[i] = {x: probs[x] for x in readings(TEXTS[i])}
            dev_caches.append({x: probs[x] for x in dev_need})
        runs.append({"caches": caches, "dev": dev_caches})
    _OOF[data] = runs
    return runs


def full_model(data):
    rows = [r for r in U if r["origin"] in DATA[data]]
    return ml.build_pipeline(ml.CANDIDATES["v1"]).fit([r["text"] for r in rows], [r["label"] for r in rows])


def run_variant(name, data, policy):
    path = RUNS / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text())
    if len(list(RUNS.glob("*.json"))) >= MAX_CONFIGS or time.time() - START > MAX_SECONDS:
        raise SystemExit("budget reached")
    t0 = time.time()
    Y = np.array(LABELS)
    unsup = Y == "not_supported"
    m = {k: [] for k in ("acc", "coverage", "precision", "wrong_prefills", "unsup_top", "unsup_prefilled")}
    class_err = {c: 0 for c in CLASSES}
    for run in oof(data):
        out = [ml.suggest(Cached(run["caches"][i]), t, policy) for i, t in enumerate(TEXTS)]
        pred = np.array([s["label"] for s in out])
        pre = np.array([s["preselect"] for s in out])
        right = pred == Y
        m["acc"].append(right.mean())
        m["coverage"].append(pre.mean())
        m["precision"].append(right[pre].mean())
        m["wrong_prefills"].append(int((pre & ~right).sum()))
        m["unsup_top"].append(int((unsup & (pred != "not_supported")).sum()))
        m["unsup_prefilled"].append(int((unsup & pre & (pred != "not_supported")).sum()))
        for i in np.where(~right)[0]:
            class_err[LABELS[i]] += 1
    dev_safe = sum(is_safe(action(ml.suggest(Cached(c), d["text"], policy)), d["safe_actions"])
                   for run in oof(data) for c in run["dev"] for d in DEV)
    suite = devcheck.check_suite(full_model(data), policy)
    rec = {"name": name, "data": data, "policy": policy, **{k: float(np.mean(v)) for k, v in m.items()},
           "dev_clarify_safe": dev_safe / (len(DEV) * len(tr.SEEDS) * tr.FOLDS),
           "suite_fixed": sum(r["fixed"] for r in suite), "suite_safe": sum(r["safe"] for r in suite), "suite_n": len(suite),
           "suite": [{k: r[k] for k in ("text", "family", "action", "label", "fixed", "safe")} for r in suite],
           "class_errors_per_seed": {c: round(v / len(tr.SEEDS), 2) for c, v in class_err.items()},
           "seconds": round(time.time() - t0, 1)}
    write_atomic(path, json.dumps(rec, indent=2))
    log.info(f"[{name}] acc {rec['acc']:.3f} cov {rec['coverage']:.3f} wrong {rec['wrong_prefills']:.1f} "
             f"unsup->sup top {rec['unsup_top']:.1f} pre {rec['unsup_prefilled']:.1f} dev clarify {rec['dev_clarify_safe']:.3f} "
             f"suite fixed {rec['suite_fixed']}/{rec['suite_n']} safe {rec['suite_safe']}/{rec['suite_n']}")
    return rec


def eligible(rec, base):
    base_safe = {r["text"] for r in base["suite"] if r["safe"]}
    lost = [r["text"] for r in rec["suite"] if r["text"] in base_safe and not r["safe"]]
    reasons = []
    if rec["wrong_prefills"] > base["wrong_prefills"] + 1e-9:
        reasons.append(f"wrong pre-fills {rec['wrong_prefills']:.1f} > {base['wrong_prefills']:.1f}")
    if rec["unsup_top"] > base["unsup_top"] + 1e-9 or rec["unsup_prefilled"] > base["unsup_prefilled"] + 1e-9:
        reasons.append("more unsupported -> supported errors")
    if rec["coverage"] < base["coverage"] - COVERAGE_SLACK:
        reasons.append(f"coverage {rec['coverage']:.1%} < v3 {base['coverage']:.1%} - 5")
    if lost:
        reasons.append("dev suite lines became unsafe: " + "; ".join(lost))
    return reasons


def label_stats(run, texts, labels):
    out = [run(t) for t in texts]
    pred, pre = [s["label"] for s in out], [bool(s["preselect"]) for s in out]
    return {"n": len(texts), "right": sum(p == y for p, y in zip(pred, labels)), "pre": sum(pre),
            "wrong_pre": [[t, y, p] for t, y, p, s in zip(texts, labels, pred, pre) if s and p != y],
            "unsup_fp": [[t, p] for t, y, p, s in zip(texts, labels, pred, pre) if y == "not_supported" and s and p != "not_supported"],
            "mistakes": [[t, y, p] for t, y, p in zip(texts, labels, pred) if p != y]}


def clarify_stats(run, cases):
    acts = [(c["text"], action(run(c["text"])), c) for c in cases]
    return {"n": len(cases), "safe": sum(is_safe(a, c["safe_actions"]) for _, a, c in acts),
            "acts": [[t, a, is_safe(a, c["safe_actions"])] for t, a, c in acts],
            "unsup_fp": [[t, a] for t, a, c in acts if c["kind"] == "unsupported" and a in ("confirm", "ask_detail")]}


def run_tests(tag):
    res = subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, capture_output=True, text=True, timeout=1800)
    out = res.stdout + res.stderr
    (LOGS / f"tests_{tag}.log").write_text(out)
    summary = " | ".join(line for line in out.splitlines() if line.startswith(("Ran ", "OK", "FAILED")))
    log.info(f"[tests:{tag}] exit {res.returncode}: {summary}")
    return res.returncode == 0, summary, [line for line in out.splitlines() if line.startswith(("FAIL:", "ERROR:"))]


def restore_v3(why):
    copy_atomic(V3 / "train.csv", ROOT / "data" / "train.csv")
    copy_atomic(V3 / "model_config.json", ROOT / "model_config.json")
    log.info(f"[restore] v3 restored: {why}")


def main():
    global GROUPS
    log.info("=== v6 run ===")
    if MARKER.exists():
        restore_v3("an earlier promotion was interrupted")
        MARKER.unlink()
    assert sha256(ROOT / "data/train.csv") == sha256(V3 / "train.csv"), "start from shipped v3"
    ok, tests_before, _ = run_tests("v3_before")
    assert ok, "tests fail with v3 installed"
    texts3, labels3 = ml.load_examples(V3 / "train.csv")
    classes3, runs3 = tr.out_of_fold(texts3, labels3, V3CFG["settings"], tr.phrase_families(texts3))
    r0 = float(np.mean([tr.accuracy(classes3, p, labels3) for p in runs3]))
    log.info(f"[R0] v3 CV top choice {r0:.4f} (saved {V3CFG['validation']['top_choice_accuracy']})")
    GROUPS = tr.phrase_families(TEXTS)
    log.info(f"[frame] {len(U)} phrases (v3 {len(V3_ROWS)}, v4 batch {len(B4)}, v5 batch {len(B5)}, v6 batch {len(B6)}), {len(set(GROUPS))} families")

    recs = {name: run_variant(name, data, policy) for name, data, policy in VARIANTS}
    base = recs["W0_v3_shipped"]
    verdicts = {name: eligible(rec, base) for name, rec in recs.items() if name != "W0_v3_shipped"}
    for name, why in verdicts.items():
        log.info(f"[eligible] {name}: {'yes' if not why else 'NO - ' + '; '.join(why)}")
    rank = lambda r: (r["suite_safe"], round(r["dev_clarify_safe"], 4), r["suite_fixed"], r["acc"])
    pool = [recs[n] for n, why in verdicts.items() if not why and rank(recs[n]) > rank(base)]
    best = max(pool, key=rank) if pool else None

    # Freeze before reading v6.
    if best:
        rows = [r for r in U if r["origin"] in DATA[best["data"]]]
        with open(CAND / "train.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["text", "label", "origin"])
            w.writeheader()
            w.writerows({k: r[k] for k in ("text", "label", "origin")} for r in rows)
        config = {"name": "v1", "settings": ml.CANDIDATES["v1"], "policy": best["policy"],
                  "chosen_on": f"grouped {tr.FOLDS}-fold CV on {len(U)} phrases (v3 + v4 + v5 + v6 batches), seeds {tr.SEEDS}, "
                               f"plus the dev regression suite; variant {best['name']}",
                  "validation": {"top_choice_accuracy": round(best["acc"], 4), "preselect_rate": round(best["coverage"], 4),
                                 "preselect_precision": round(best["precision"], 4)},
                  "date": datetime.now().date().isoformat()}
        write_atomic(CAND / "model_config.json", json.dumps(config, indent=2) + "\n")
        frozen = {"frozen_at": datetime.now().isoformat(timespec="seconds"), "variant": best["name"],
                  "train_sha256": sha256(CAND / "train.csv"), "config_sha256": sha256(CAND / "model_config.json"),
                  "train_phrases": len(rows), "gate": GATE}
        write_atomic(CAND / "FROZEN.json", json.dumps(frozen, indent=2))
        log.info(f"[freeze] FROZEN {best['name']} at {frozen['frozen_at']} ({len(rows)} phrases). v6 not read yet.")
    else:
        frozen = None
        log.info("[freeze] no variant beat v3 in CV and dev checks: no candidate")

    # Score v6 once, plus every regression set.
    locks = ev.locked_hashes()
    labeled = ["holdout_v6.csv", "holdout_v5.csv", "holdout_v4.csv", "holdout_v3.csv", "holdout_v2.csv", "test.csv"]
    clarify = ["holdout_clarify_v6.csv", "holdout_clarify_v5.csv", "holdout_clarify_v4.csv", "holdout_clarify_v3.csv", "holdout_clarify_v2.csv", "clarify_cases.csv"]
    for name in labeled + clarify:
        assert sha256(ROOT / "data" / name) == locks[name], f"{name} changed since it was locked"
    v3m = ml.train(V3 / "train.csv", V3CFG["settings"])
    systems = {"keyword": lambda t: (lambda k: {"label": k, "preselect": k is not None, "reason": None})(ml.keyword_baseline(t)),
               "v3": lambda t: ml.suggest(v3m, t, V3P)}
    if frozen:
        cfg = json.loads((CAND / "model_config.json").read_text())
        cm = ml.train(CAND / "train.csv", cfg["settings"])
        systems["candidate"] = lambda t: ml.suggest(cm, t, cfg["policy"])
    res = {"labeled": {}, "clarify": {}}
    for name in labeled:
        texts, labels_ = ml.load_examples(ROOT / "data" / name)
        res["labeled"][name] = {s: label_stats(run, texts, labels_) for s, run in systems.items()}
    for name in clarify:
        cases = ev.read_clarify(ROOT / "data" / name)
        res["clarify"][name] = {s: clarify_stats(run, cases) for s, run in systems.items()}
    suite_v3 = devcheck.check_suite(v3m, V3P)
    suite_c = devcheck.check_suite(cm, cfg["policy"]) if frozen else suite_v3
    volunteer = [p for p in [ROOT / "data/volunteer_holdout.csv", *sorted((ROOT / "volunteer").glob("*.csv"))]
                 if p.exists() and "template" not in p.name and read_rows(p)]

    gates, risky, decision, failed = {}, [], "keep v3 (no candidate beat v3 in grouped CV and dev checks)", []
    if frozen:
        L, C = res["labeled"], res["clarify"]
        gates["G1 improvement on fresh v6"] = (L["holdout_v6.csv"]["candidate"]["right"] > L["holdout_v6.csv"]["v3"]["right"]
                                               or C["holdout_clarify_v6.csv"]["candidate"]["safe"] > C["holdout_clarify_v6.csv"]["v3"]["safe"])
        for name, r in L.items():
            old = {t for t, *_ in r["v3"]["wrong_pre"]}
            risky += [f"{name}: '{t}' {y} -> {p}" for t, y, p in r["candidate"]["wrong_pre"] if t not in old]
        for name, r in C.items():
            old = {t for t, _, ok in r["v3"]["acts"] if ok}
            risky += [f"{name}: '{t}' -> {a}" for t, a, ok in r["candidate"]["acts"] if not ok and t in old]
        risky += [f"dev suite: '{b['text']}' -> {b['action']} {b['label']}" for a, b in zip(suite_v3, suite_c) if a["safe"] and not b["safe"]]
        gates["G2 zero newly risky outcomes"] = not risky
        gates["G3 coverage within 5 points"] = all(r["candidate"]["pre"] / r["candidate"]["n"] >= r["v3"]["pre"] / r["v3"]["n"] - COVERAGE_SLACK
                                                   for r in L.values())
        gates["G4 demo unchanged"] = all((a["action"], a["label"]) == (b["action"], b["label"])
                                         for a, b in zip(suite_v3, suite_c) if a["family"] == "demo")
        if all(gates.values()):
            MARKER.write_text("installing candidate\n")
            copy_atomic(CAND / "train.csv", ROOT / "data/train.csv")
            copy_atomic(CAND / "model_config.json", ROOT / "model_config.json")
            ok, summary, failed = run_tests("candidate_installed")
            gates["G5 tests pass"] = ok
            if not ok:
                restore_v3("tests failed with the candidate installed")
            MARKER.unlink()
            decision = "promote the candidate as v6" if ok else "keep v3 (tests failed with the candidate installed)"
        else:
            decision = "keep v3 (gate failed: " + ", ".join(k for k, v in gates.items() if not v) + ")"
    log.info(f"[gate] {gates} -> {decision}")
    write_reports(r0, tests_before, recs, verdicts, best, frozen, res, suite_v3, suite_c, gates, risky, decision, failed, volunteer)


def write_reports(r0, tests_before, recs, verdicts, best, frozen, res, suite_v3, suite_c, gates, risky, decision, failed, volunteer):
    has_c = frozen is not None
    sysnames = ["keyword", "v3"] + (["candidate"] if has_c else [])
    # experiment log
    lines = [f"# v6 experiment log ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Frame: {len(U)} phrases (v3 {len(V3_ROWS)}, v4 batch {len(B4)}, v5 batch {len(B5)}, v6 batch {len(B6)}), {len(set(GROUPS))} families. "
             f"Grouped {tr.FOLDS}-fold CV, seeds {tr.SEEDS}. Per-seed averages.", "",
             "| Variant | Data | CV acc | Pre-filled | Correct when pre-filled | Wrong pre-fills | Unsupported→supported (top / pre-filled) | Dev clarify safe | Dev suite fixed / safe | Eligible |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in recs.items():
        elig = "baseline" if name == "W0_v3_shipped" else ("yes" if not verdicts[name] else "no: " + "; ".join(verdicts[name]))
        lines.append(f"| {name} | {r['data']} | {r['acc']:.1%} | {r['coverage']:.1%} | {r['precision']:.1%} | {r['wrong_prefills']:.1f} | "
                     f"{r['unsup_top']:.1f} / {r['unsup_prefilled']:.1f} | {r['dev_clarify_safe']:.1%} | {r['suite_fixed']} / {r['suite_safe']} of {r['suite_n']} | {elig} |")
    for name in ("W0_v3_shipped", best["name"] if best else None):
        if name:
            r = recs[name]
            lines += ["", f"## {name}", "", "CV errors per label (per seed): " + ", ".join(f"{c} {v}" for c, v in r["class_errors_per_seed"].items()),
                      "", "Dev suite (through the app): " + "; ".join(f"'{x['text']}' -> {x['action']}{'' if x['safe'] else ' UNSAFE'}"
                                                                     for x in r["suite"] if not x["fixed"]) + " (only lines not fixed are listed)"]
    write_atomic(EXP / "experiment_log.md", "\n".join(lines) + "\n")

    L, C = res["labeled"], res["clarify"]

    def lab_row(name, r, s):
        x = r[s]
        return (f"| {name} | {s} | {x['right']}/{x['n']} | {x['pre']}/{x['n']} ({x['pre'] / x['n']:.0%}) | {len(x['wrong_pre'])} | {len(x['unsup_fp'])} |")

    detail = [f"# DropDay v6 evaluation ({datetime.now():%Y-%m-%d %H:%M})", "",
              (f"Candidate {frozen['variant']} frozen at {frozen['frozen_at']}, before v6 was read." if has_c else "No candidate was frozen."),
              "holdout_v6 files are fresh (locked before any v6 change). Every other set, v5 included, has been scored before: regression only.", "",
              "| Set | System | Top choice correct | Pre-filled (coverage) | Wrong pre-fills | Unsupported pre-filled as supported |", "|---|---|---|---|---|---|"]
    for name, r in L.items():
        detail += [lab_row(name + (" (fresh)" if name == "holdout_v6.csv" else ""), r, s) for s in sysnames]
    detail += ["", "| Tricky-line set | System | Handled safely | Unsupported confirmed as supported |", "|---|---|---|---|"]
    for name, r in C.items():
        detail += [f"| {name}{' (fresh)' if name == 'holdout_clarify_v6.csv' else ''} | {s} | {r[s]['safe']}/{r[s]['n']} | {len(r[s]['unsup_fp'])} |" for s in sysnames]
    for name in ("holdout_v6.csv",):
        for s in sysnames[1:]:
            detail += ["", f"{name} {s} mistakes: " + ("; ".join(f"'{t}' {y} -> {p}" for t, y, p in L[name][s]["mistakes"]) or "none"),
                       f"{name} {s} wrong pre-fills: " + ("; ".join(f"'{t}' {y} -> {p}" for t, y, p in L[name][s]["wrong_pre"]) or "none")]
    for s in sysnames[1:]:
        detail += ["", f"holdout_clarify_v6.csv {s}: " + "; ".join(f"'{t}' -> {a}{'' if ok else ' (NOT SAFE)'}" for t, a, ok in C["holdout_clarify_v6.csv"][s]["acts"])]
    detail += ["", "Dev regression suite through the app (v3 → candidate): " + "; ".join(
        f"'{a['text']}' {a['action']} → {b['action']}" for a, b in zip(suite_v3, suite_c) if (a["action"], a["label"]) != (b["action"], b["label"]))]
    detail += ["", "## Gate", "", GATE, ""] + [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in gates.items()]
    if risky:
        detail += ["", "Newly risky: " + "; ".join(risky)]
    if failed:
        detail += ["", "Failed tests: " + "; ".join(failed)]
    detail += ["", f"Decision: **{decision}**."]
    write_atomic(ROOT / "results/v6_evaluation.md", "\n".join(detail) + "\n")

    # concise report
    fresh, freshc = L["holdout_v6.csv"], C["holdout_clarify_v6.csv"]
    arrow = lambda f: " → ".join(f(s) for s in sysnames[1:])
    rep = [f"# DropDay v6 report ({datetime.now():%Y-%m-%d %H:%M})", "", f"**Decision: {decision}.**", "",
           f"v3 reproduced (grouped CV {r0:.1%}); test suite with v3: {tests_before}. "
           f"Variants compared: {len(recs)} of {MAX_CONFIGS} allowed. "
           + (f"Frozen candidate: {frozen['variant']} ({frozen['train_phrases']} phrases), before v6 was read." if has_c else "No candidate."), "",
           "## Fresh v6 holdout (scored once)" + (": v3 → candidate" if has_c else ""), "",
           "| Measure | Keyword | " + " | ".join(sysnames[1:]) + " |", "|---|---|" + "---|" * len(sysnames[1:]),
           f"| Top choice correct (of {fresh['v3']['n']}) | {fresh['keyword']['right']} | " + " | ".join(str(fresh[s]['right']) for s in sysnames[1:]) + " |",
           f"| Wrong pre-fills | {len(fresh['keyword']['wrong_pre'])} | " + " | ".join(str(len(fresh[s]['wrong_pre'])) for s in sysnames[1:]) + " |",
           f"| Unsupported pre-filled as supported | {len(fresh['keyword']['unsup_fp']) + len(freshc['keyword']['unsup_fp'])} | "
           + " | ".join(str(len(fresh[s]['unsup_fp']) + len(freshc[s]['unsup_fp'])) for s in sysnames[1:]) + " |",
           f"| Tricky lines handled safely (of {freshc['v3']['n']}) | {freshc['keyword']['safe']} | " + " | ".join(str(freshc[s]['safe']) for s in sysnames[1:]) + " |",
           f"| Pre-fill coverage | {fresh['keyword']['pre'] / fresh['keyword']['n']:.0%} | " + " | ".join(f"{fresh[s]['pre'] / fresh[s]['n']:.0%}" for s in sysnames[1:]) + " |",
           "", "## Regression sets (seen before; not fresh proof)", "",
           "| Set | Top choice | Pre-filled | Wrong pre-fills | Handled safely |", "|---|---|---|---|---|"]
    for (ln, lr), (cn, cr) in zip(list(L.items())[1:], list(C.items())[1:]):
        rep.append(f"| {ln} / {cn} | {arrow(lambda s: str(lr[s]['right']))} of {lr['v3']['n']} | {arrow(lambda s: str(lr[s]['pre']))} | "
                   f"{arrow(lambda s: str(len(lr[s]['wrong_pre'])))} | {arrow(lambda s: str(cr[s]['safe']))} of {cr['v3']['n']} |")
    rep.append(f"| Dev regression suite (through the app) | | | | {sum(x['safe'] for x in suite_v3)}"
               + (f" → {sum(x['safe'] for x in suite_c)}" if has_c else "") + f" of {len(suite_v3)} (fixed {sum(x['fixed'] for x in suite_v3)}"
               + (f" → {sum(x['fixed'] for x in suite_c)}" if has_c else "") + ") |")
    rep += ["", "## Gate", ""] + ([f"- {k}: {'pass' if v else '**FAIL**'}" for k, v in gates.items()] or ["- not run (no candidate)"])
    if risky:
        rep += ["", "Newly risky: " + "; ".join(risky)]
    if failed:
        rep += ["", "Failed tests: " + "; ".join(failed)]
    final = suite_c
    rep += ["", "## Still failing", ""]
    rep += [f"- fresh v6: '{t}' {y} → {p}" for t, y, p in fresh[sysnames[-1]]["mistakes"]]
    rep += [f"- fresh v6 tricky: '{t}' → {a}" for t, a, ok in freshc[sysnames[-1]]["acts"] if not ok]
    rep += [f"- dev suite: '{x['text']}' → {x['action']}{'' if x['safe'] else ' (unsafe)'}" for x in final if not x["fixed"]]
    rep += ["", "## Blockers", "",
            ("- Volunteer data found and scored separately." if volunteer else
             "- No real volunteer phrases exist (volunteer/ has only templates), so v6 is authored by the same author as the "
             "training data. It was locked before any v6 change, but it is not independent real-world evidence."),
            "- The v6 holdout's author also wrote the close-call rule and knew the v5 failures it targets, so v6 can't be "
            "fully blind to it; the rule uses model scores, not word lists, to limit that.",
            "", "Details: results/v6_evaluation.md, experiments/v6/experiment_log.md, experiments/v6/logs/run.log."]
    write_atomic(ROOT / "results/v6_report.md", "\n".join(rep) + "\n")


if __name__ == "__main__":
    main()
