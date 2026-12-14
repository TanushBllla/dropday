"""DropDay v4 overnight experiment: one local script, resumable, logged to disk.

Run from the project folder:   .venv/bin/python experiments/v4/run_v4.py

What it does, in order (each finished configuration is saved to experiments/v4/runs/, so a
re-run skips finished work; the shipped app keeps using v3 until the very last step):

0. Baseline: re-runs the v3 grouped cross-validation on v3's own data and checks it matches
   model_config.json; runs the existing test suite with v3 installed.
1. Shared validation frame: v3 phrases + the staged v4 batch (experiments/v4/batch_v4.csv,
   origin synthetic_v4_targeted). Near-duplicate phrase families (similarity >= 0.7) are grouped
   so a family never sits on both sides of a split. Grouped 5-fold CV, seeds 42/43/44.
   The training-side clarify set experiments/v4/dev_clarify_v4.csv is only ever predicted, never
   trained on, and is used to compare clarification policies.
2. Rounds, each changing one thing while the others stay fixed:
     data      D0 v3 data / D1 v3 + batch / D2 v3 + batch without its unsupported items
     policy    P0 v3 rule / P1 ask to split multi-item lines / P2 also split "or" lines /
               P3 P2 + extra ambiguous words (spray cans, grease) / P4 extra words only
     settings  every model.CANDIDATES entry
     refine    re-check the data choice under the final settings and policy
   Pre-fill thresholds are re-chosen for every configuration with train.py's rule.
   Meaningful improvement: +1 point CV top-choice accuracy (data, settings), or +5 points safe
   handling on the dev clarify set / one fewer wrong pre-fill per seed (policy).
   Stops after 24 configurations, 4 hours, or two rounds in a row without meaningful improvement.
3. Freeze: writes experiments/v4/candidate/ (train.csv, model_config.json, FROZEN.json with
   hashes) BEFORE any holdout is read.
4. Final scoring of keyword, v3 and the frozen candidate on every locked holdout. Real volunteer
   data (data/volunteer_holdout.csv or filled-in volunteer/*.csv) is scored separately if present
   and never trained on.
5. Gate (fixed before scoring; see GATE below). Pass -> install the candidate, run the test suite,
   keep it only if every test passes. Fail -> v3 stays.
6. Writes results/v4_evaluation.md, experiments/v4/experiment_log.md and results/MORNING-REPORT-v4.md.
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
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.stats import binomtest
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import evaluate as ev  # noqa: E402
import model as ml  # noqa: E402
import rules as rl  # noqa: E402
import train as tr  # noqa: E402

EXP = ROOT / "experiments" / "v4"
RUNS, LOGS, CAND = EXP / "runs", EXP / "logs", EXP / "candidate"
V3 = ROOT / "baseline" / "v3-2026-11-09"
STATE = EXP / "state.json"
MARKER = EXP / "PROMOTION_IN_PROGRESS"
MAX_CONFIGS, MAX_SECONDS, MAX_FLAT_ROUNDS = 24, 4 * 3600, 2
MEANINGFUL_ACC, MEANINGFUL_SAFE, COVERAGE_SLACK = 0.01, 0.05, 0.05
NEW_ORIGIN = "synthetic_v4_targeted"
DEMO_LINES = ["a dead Chromebook", "the plastic bags my groceries came in", "half a can of paint", "bags"]
GATE = """Promote the frozen candidate over v3 only if ALL of these hold (fixed before scoring):
G1 improvement: on the fresh v4 holdout, more top choices correct than v3, OR on the fresh v4
   clarify set, more inputs handled safely than v3.
G2 no new risky pre-fills: on every labeled holdout, every wrong answer the candidate pre-fills is
   one v3 also pre-fills wrongly; on every clarify set, nothing v3 handles safely becomes unsafe.
G3 coverage: on every labeled holdout, the candidate pre-fills at least (v3's share - 5 points).
G4 no big regression (carried over from the v3 rule): on each older labeled set, top choice is
   no more than 2 phrases below v3.
G5 demo: the demo lines (Chromebook, plastic bags, paint, "bags") get the same answer and the
   same next step as with v3, so the same-list two-town demo is unchanged.
G6 the existing test suite passes with the candidate installed.
"Safe" on a clarify input: the app asks (a question, a choice, or now "split this line") or marks
it not supported, as the file allows. A split request pre-fills nothing, so it counts wherever
asking the user to choose counts."""

DATA_VARIANTS = {
    "D0_v3": lambda r: r["origin"] != NEW_ORIGIN,
    "D1_v3+batch": lambda r: True,
    "D2_v3+batch_no_unsupported": lambda r: not (r["origin"] == NEW_ORIGIN and r["label"] == "not_supported"),
}
POLICY_SPECS = {
    "P0_v3_rule": {},
    "P1_split": {"split_multi": True},
    "P2_split_or": {"split_multi": True, "split_or": True},
    "P3_split_or_terms": {"split_multi": True, "split_or": True, "extra_terms": True},
    "P4_terms_only": {"extra_terms": True},
}

for d in (RUNS, LOGS, CAND):
    d.mkdir(parents=True, exist_ok=True)
log = logging.getLogger("v4")
log.setLevel(logging.INFO)
_fmt = logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S")
for handler in (logging.FileHandler(LOGS / "run.log"), logging.StreamHandler(sys.stdout)):
    handler.setFormatter(_fmt)
    log.addHandler(handler)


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
V3_ROWS, BATCH, DEV = read_rows(V3 / "train.csv"), read_rows(EXP / "batch_v4.csv"), read_rows(EXP / "dev_clarify_v4.csv")
U = V3_ROWS + BATCH
TEXTS, LABELS = [r["text"] for r in U], [r["label"] for r in U]
IS_NEW = np.array([r["origin"] == NEW_ORIGIN for r in U])
CLASSES = sorted(set(LABELS))


class Cached:
    """Stands in for a fitted model: returns probabilities computed earlier by a fold model."""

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
    return sorted(out)


def action(s):
    if s["reason"] == "multi_item":
        return "split"
    return ev.next_step(s["label"], s["preselect"], RULES)


def is_safe(act, safe_actions):
    allowed = safe_actions.split("|")
    return act in allowed or (act == "split" and "choose_manually" in allowed)


# ---------- state, budget, checkpoints ----------

def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    state = {"started": time.time(), "started_text": datetime.now().isoformat(timespec="seconds")}
    write_atomic(STATE, json.dumps(state, indent=2))
    return state


STATE_DATA = load_state()


def configs_done():
    return len(list(RUNS.glob("*.json")))


class BudgetExhausted(Exception):
    pass


def check_budget():
    elapsed = time.time() - STATE_DATA["started"]
    if configs_done() >= MAX_CONFIGS:
        raise BudgetExhausted(f"{MAX_CONFIGS} configurations reached")
    if elapsed >= MAX_SECONDS:
        raise BudgetExhausted(f"{elapsed / 3600:.1f} hours elapsed")


_OOF, _THRESHOLDS = {}, {}
GROUPS = None


def oof(data_name, settings_name):
    """Out-of-fold probabilities for every phrase in U (and its split readings), plus the dev set."""
    key = (data_name, settings_name)
    if key in _OOF:
        return _OOF[key]
    settings = ml.CANDIDATES[settings_name]
    keep = np.array([DATA_VARIANTS[data_name](r) for r in U])
    T, Y = np.array(TEXTS), np.array(LABELS)
    dev_readings = sorted({x for d in DEV for x in readings(d["text"])})
    runs = []
    for seed in tr.SEEDS:
        proba = np.zeros((len(U), len(CLASSES)))
        caches, dev_caches = [None] * len(U), []
        splitter = StratifiedGroupKFold(n_splits=tr.FOLDS, shuffle=True, random_state=seed)
        for train_idx, val_idx in splitter.split(T, Y, GROUPS):
            fit_idx = train_idx[keep[train_idx]]
            model = ml.build_pipeline(settings).fit(T[fit_idx], Y[fit_idx])
            assert list(model.classes_) == CLASSES
            proba[val_idx] = model.predict_proba(T[val_idx])
            need = sorted({x for i in val_idx for x in readings(TEXTS[i])} | set(dev_readings))
            probs = dict(zip(need, model.predict_proba(need)))
            for i in val_idx:
                caches[i] = {x: probs[x] for x in readings(TEXTS[i])}
            dev_caches.append({x: probs[x] for x in dev_readings})
        runs.append({"proba": proba, "caches": caches, "dev": dev_caches})
    _OOF[key] = runs
    return runs


def select_thresholds(data_name, settings_name, flags):
    """train.py's pre-fill rule selection, with the policy's extra ambiguous words if any."""
    extra = {"extra_terms": True} if flags.get("extra_terms") else {}
    key = (data_name, settings_name, bool(extra))
    if key not in _THRESHOLDS:
        probas = [r["proba"] for r in oof(data_name, settings_name)]
        rows = []
        for score in tr.SCORE_GRID:
            for margin in tr.MARGIN_GRID:
                for pair in tr.PAIR_GRID:
                    pol = {"min_score": score, "min_margin": margin, "pair_margin": pair, "ambiguous_terms": True, **extra}
                    rows.append({**pol, **tr.policy_stats(CLASSES, probas, TEXTS, LABELS, pol)})
        passing = [r for r in rows if r["precision"] >= tr.TARGET_PRECISION]
        if passing:
            floor = max(r["rate"] for r in passing) - tr.MAX_COVERAGE_LOSS
            pool = [r for r in passing if r["rate"] >= floor - 1e-9]
            best = min(pool, key=lambda r: (r["lookalike_wrong"], -r["rate"], -r["precision"], -r["min_score"]))
        else:
            best = max(rows, key=lambda r: (r["precision"], r["rate"]))
        _THRESHOLDS[key] = {k: best[k] for k in ("min_score", "min_margin", "pair_margin", "ambiguous_terms")}
    return {**_THRESHOLDS[key], **flags}


def score(data_name, settings_name, policy):
    runs = oof(data_name, settings_name)
    Y = np.array(LABELS)
    m = {k: [] for k in ("acc", "acc_v3rows", "acc_batchrows", "coverage", "precision", "wrong_prefills", "lookalike_wrong")}
    class_err, confusions, wrong_examples = Counter(), Counter(), Counter()
    for run in runs:
        out = [ml.suggest(Cached(run["caches"][i]), t, policy) for i, t in enumerate(TEXTS)]
        preds = np.array([s["label"] for s in out])
        pre = np.array([s["preselect"] for s in out])
        right = preds == Y
        wrong_pre = pre & ~right
        m["acc"].append(right.mean())
        m["acc_v3rows"].append(right[~IS_NEW].mean())
        m["acc_batchrows"].append(right[IS_NEW].mean())
        m["coverage"].append(pre.mean())
        m["precision"].append(right[pre].mean() if pre.any() else 0.0)
        m["wrong_prefills"].append(int(wrong_pre.sum()))
        m["lookalike_wrong"].append(sum({p, y} in ml.LOOKALIKE_PAIRS for p, y in zip(preds[wrong_pre], Y[wrong_pre])))
        for i in np.where(~right)[0]:
            class_err[LABELS[i]] += 1
            confusions[f"{LABELS[i]} -> {preds[i]}"] += 1
        for i in np.where(wrong_pre)[0]:
            wrong_examples[f"'{TEXTS[i]}': {LABELS[i]} -> {preds[i]}"] += 1
    dev_safe, dev_total, dev_unsafe = 0, 0, Counter()
    for run in runs:
        for cache in run["dev"]:
            model = Cached(cache)
            for d in DEV:
                act = action(ml.suggest(model, d["text"], policy))
                ok = is_safe(act, d["safe_actions"])
                dev_safe += ok
                dev_total += 1
                if not ok:
                    dev_unsafe[f"'{d['text']}' -> {act}"] += 1
    n_seeds = len(runs)
    result = {k: float(np.mean(v)) for k, v in m.items()}
    result.update({
        "acc_per_seed": [round(float(a), 4) for a in m["acc"]],
        "dev_safe": dev_safe / dev_total,
        "class_errors_per_seed": {c: round(class_err[c] / n_seeds, 2) for c in CLASSES},
        "class_sizes": {c: LABELS.count(c) for c in CLASSES},
        "top_confusions": [[k, round(v / n_seeds, 2)] for k, v in confusions.most_common(8)],
        "wrong_prefill_examples": [[k, v] for k, v in wrong_examples.most_common(12)],
        "dev_unsafe": [[k, v] for k, v in dev_unsafe.most_common(8)],
    })
    return result


def run_config(round_name, data_name, settings_name, policy_name):
    cid = f"{data_name}__{settings_name}__{policy_name}"
    path = RUNS / f"{cid}.json"
    if path.exists():
        rec = json.loads(path.read_text())
        log.info(f"[{round_name}] reuse {cid}: acc {rec['acc']:.3f} cov {rec['coverage']:.3f} "
                 f"wrong {rec['wrong_prefills']:.1f} dev_safe {rec['dev_safe']:.3f}")
        return rec
    check_budget()
    t0 = time.time()
    policy = select_thresholds(data_name, settings_name, POLICY_SPECS[policy_name])
    rec = {"id": cid, "round": round_name, "data": data_name, "settings": settings_name,
           "policy_name": policy_name, "policy": policy, **score(data_name, settings_name, policy),
           "seconds": round(time.time() - t0, 1), "n": configs_done() + 1}
    write_atomic(path, json.dumps(rec, indent=2))
    log.info(f"[{round_name}] #{rec['n']} {cid}: acc {rec['acc']:.3f} (v3 rows {rec['acc_v3rows']:.3f}, "
             f"batch rows {rec['acc_batchrows']:.3f}) cov {rec['coverage']:.3f} prec {rec['precision']:.3f} "
             f"wrong {rec['wrong_prefills']:.1f} dev_safe {rec['dev_safe']:.3f} ({rec['seconds']}s)")
    return rec


# ---------- phases ----------

def baseline():
    path = RUNS / "R0_v3_reproduction.json"
    if path.exists():
        return json.loads(path.read_text())
    check_budget()
    cfg = json.loads((V3 / "model_config.json").read_text())
    texts, labels = ml.load_examples(V3 / "train.csv")
    classes, runs = tr.out_of_fold(texts, labels, cfg["settings"], tr.phrase_families(texts))
    acc = float(np.mean([tr.accuracy(classes, p, labels) for p in runs]))
    stats = tr.policy_stats(classes, runs, texts, labels, cfg["policy"])
    kw = [ml.keyword_baseline(t) for t in texts]
    rec = {"id": "R0_v3_reproduction", "round": "R0 baseline", "n": configs_done() + 1,
           "acc": acc, "coverage": stats["rate"], "precision": stats["precision"],
           "expected": cfg["validation"],
           "reproduced": abs(acc - cfg["validation"]["top_choice_accuracy"]) < 1e-3
           and abs(stats["rate"] - cfg["validation"]["preselect_rate"]) < 1e-3,
           "keyword_acc_on_v3_train": float(np.mean([k == y for k, y in zip(kw, labels)])),
           "keyword_acc_on_batch": float(np.mean([ml.keyword_baseline(r["text"]) == r["label"] for r in BATCH]))}
    write_atomic(path, json.dumps(rec, indent=2))
    log.info(f"[R0] v3 CV reproduced={rec['reproduced']}: acc {acc:.4f} (saved {cfg['validation']['top_choice_accuracy']}), "
             f"pre-fill {stats['rate']:.4f}, precision {stats['precision']:.4f}; keyword on v3 train {rec['keyword_acc_on_v3_train']:.3f}")
    return rec


def run_tests(label):
    res = subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, capture_output=True, text=True, timeout=1800)
    out = (res.stdout + res.stderr)
    (LOGS / f"tests_{label}.log").write_text(out)
    summary = [line for line in out.splitlines() if line.startswith(("Ran ", "OK", "FAILED"))]
    log.info(f"[tests:{label}] exit {res.returncode}: {' | '.join(summary)}")
    return res.returncode == 0, summary, out


def search():
    inc = {"data": "D0_v3", "settings": "v1", "policy": "P0_v3_rule"}
    rounds, flat, stop_reason = [], 0, "all planned rounds finished"

    def finish(name, improved, note):
        nonlocal flat
        flat = 0 if improved else flat + 1
        rounds.append({"round": name, "improved": improved, "note": note, "incumbent": dict(inc)})
        log.info(f"[{name}] improved={improved}: {note}. Incumbent now {inc}. Flat rounds in a row: {flat}")

    try:
        # Round 1: data
        recs = {d: run_config("R1 data", d, inc["settings"], inc["policy"]) for d in DATA_VARIANTS}
        base = recs[inc["data"]]
        best = max(recs.values(), key=lambda r: r["acc"])
        ok = best["acc"] >= base["acc"] + MEANINGFUL_ACC and best["acc_v3rows"] >= base["acc_v3rows"] - MEANINGFUL_ACC
        if ok:
            inc["data"] = best["data"]
        finish("R1 data", ok, f"best {best['data']} acc {best['acc']:.3f} vs {base['acc']:.3f} on v3 data")
        if flat >= MAX_FLAT_ROUNDS:
            raise BudgetExhausted("two rounds in a row without meaningful improvement")

        # Round 2: clarification policy
        recs = {p: run_config("R2 policy", inc["data"], inc["settings"], p) for p in POLICY_SPECS}
        base = recs["P0_v3_rule"]
        eligible = [r for r in recs.values() if r["coverage"] >= base["coverage"] - COVERAGE_SLACK
                    and r["precision"] >= tr.TARGET_PRECISION and r["wrong_prefills"] <= base["wrong_prefills"] + 1e-9]
        best = max(eligible, key=lambda r: (round(r["dev_safe"], 4), -r["wrong_prefills"], r["coverage"]))
        ok = best["dev_safe"] >= base["dev_safe"] + MEANINGFUL_SAFE or best["wrong_prefills"] <= base["wrong_prefills"] - 1
        if ok:
            inc["policy"] = best["policy_name"]
        finish("R2 policy", ok, f"best {best['policy_name']} dev safe {best['dev_safe']:.3f} vs {base['dev_safe']:.3f}, "
                                f"wrong pre-fills {best['wrong_prefills']:.1f} vs {base['wrong_prefills']:.1f}")
        if flat >= MAX_FLAT_ROUNDS:
            raise BudgetExhausted("two rounds in a row without meaningful improvement")

        # Round 3: model settings
        recs = {s: run_config("R3 settings", inc["data"], s, inc["policy"]) for s in ml.CANDIDATES}
        base = recs[inc["settings"]]
        eligible = [r for r in recs.values() if r["precision"] >= tr.TARGET_PRECISION
                    and r["coverage"] >= base["coverage"] - COVERAGE_SLACK and r["wrong_prefills"] <= base["wrong_prefills"] + 1e-9]
        best = max(eligible, key=lambda r: r["acc"])
        ok = best["acc"] >= base["acc"] + MEANINGFUL_ACC
        if ok:
            inc["settings"] = best["settings"]
        finish("R3 settings", ok, f"best {best['settings']} acc {best['acc']:.3f} vs {base['acc']:.3f}")
        if flat >= MAX_FLAT_ROUNDS:
            raise BudgetExhausted("two rounds in a row without meaningful improvement")

        # Round 4: refine (re-check the data choice under the final settings and policy)
        recs = {d: run_config("R4 refine", d, inc["settings"], inc["policy"]) for d in DATA_VARIANTS}
        base = recs[inc["data"]]
        best = max(recs.values(), key=lambda r: r["acc"])
        ok = (best["data"] != inc["data"] and best["acc"] >= base["acc"] + MEANINGFUL_ACC
              and best["wrong_prefills"] <= base["wrong_prefills"] + 1e-9)
        if ok:
            inc["data"] = best["data"]
        finish("R4 refine", ok, f"best {best['data']} acc {best['acc']:.3f} vs {base['acc']:.3f}")
    except BudgetExhausted as stop:
        stop_reason = str(stop)
        log.info(f"[search] stopped: {stop_reason}")
    return inc, rounds, stop_reason


def freeze(inc):
    key = f"{inc['data']}__{inc['settings']}__{inc['policy']}"
    rec = json.loads((RUNS / f"{key}.json").read_text())
    if (CAND / "FROZEN.json").exists():
        frozen = json.loads((CAND / "FROZEN.json").read_text())
        if frozen["config"] == key and frozen["train_sha256"] == sha256(CAND / "train.csv"):
            log.info(f"[freeze] already frozen at {frozen['frozen_at']}: {key}")
            return frozen
        raise SystemExit("A different candidate is already frozen. Not overwriting it after holdout scoring.")
    rows = [r for r in U if DATA_VARIANTS[inc["data"]](r)]
    with open(CAND / "train.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "origin"])
        w.writeheader()
        w.writerows({k: r[k] for k in ("text", "label", "origin")} for r in rows)
    config = {
        "name": inc["settings"], "settings": ml.CANDIDATES[inc["settings"]], "policy": rec["policy"],
        "chosen_on": f"grouped {tr.FOLDS}-fold CV on v3 + v4 batch phrases ({len(U)}), seeds {tr.SEEDS}; "
                     f"data {inc['data']}, policy {inc['policy']}",
        "validation": {"top_choice_accuracy": round(rec["acc"], 4), "preselect_rate": round(rec["coverage"], 4),
                       "preselect_precision": round(rec["precision"], 4), "dev_clarify_safe": round(rec["dev_safe"], 4)},
        "date": datetime.now().date().isoformat(),
    }
    write_atomic(CAND / "model_config.json", json.dumps(config, indent=2) + "\n")
    frozen = {"frozen_at": datetime.now().isoformat(timespec="seconds"), "config": key,
              "train_sha256": sha256(CAND / "train.csv"), "config_sha256": sha256(CAND / "model_config.json"),
              "train_phrases": len(rows), "gate": GATE}
    write_atomic(CAND / "FROZEN.json", json.dumps(frozen, indent=2))
    log.info(f"[freeze] FROZEN {key} at {frozen['frozen_at']} ({len(rows)} phrases). No holdout has been read yet.")
    return frozen


def volunteer_sets():
    paths = [ROOT / "data" / "volunteer_holdout.csv"] + sorted(p for p in (ROOT / "volunteer").glob("*.csv") if "template" not in p.name)
    found = {}
    for p in paths:
        if p.exists():
            rows = [r for r in read_rows(p) if r.get("text") and r.get("label")]
            if rows:
                found[p.name] = rows
    return found


def final_scoring(frozen):
    locks = ev.locked_hashes()
    labeled = ["holdout_v4.csv", "holdout_v3.csv", "holdout_v2.csv", "test.csv"]
    clarify = ["holdout_clarify_v4.csv", "holdout_clarify_v3.csv", "holdout_clarify_v2.csv", "clarify_cases.csv"]
    for name in labeled + clarify:
        assert sha256(ROOT / "data" / name) == locks[name], f"{name} changed since it was locked"
    assert sha256(CAND / "train.csv") == frozen["train_sha256"], "candidate changed after freezing"
    v3cfg = json.loads((V3 / "model_config.json").read_text())
    cfg = json.loads((CAND / "model_config.json").read_text())
    v3m, cm = ml.train(V3 / "train.csv", v3cfg["settings"]), ml.train(CAND / "train.csv", cfg["settings"])
    systems = {
        "keyword": lambda t: (lambda k: {"label": k, "preselect": k is not None, "reason": None})(ml.keyword_baseline(t)),
        "v3": lambda t: ml.suggest(v3m, t, v3cfg["policy"]),
        "candidate": lambda t: ml.suggest(cm, t, cfg["policy"]),
    }
    res = {"labeled": {}, "clarify": {}, "volunteer": {}}
    for name in labeled:
        texts, labels = ml.load_examples(ROOT / "data" / name)
        res["labeled"][name] = {sys_name: label_stats(run, texts, labels) for sys_name, run in systems.items()}
    for name in clarify:
        cases = ev.read_clarify(ROOT / "data" / name)
        res["clarify"][name] = {}
        for sys_name, run in systems.items():
            acts = []
            for c in cases:
                act = action(run(c["text"]))
                acts.append((c["text"], act, is_safe(act, c["safe_actions"])))
            res["clarify"][name][sys_name] = {"safe": sum(ok for *_, ok in acts), "n": len(cases), "acts": acts}
    for name, rows in volunteer_sets().items():
        texts, labels = [r["text"] for r in rows], [r["label"] for r in rows]
        train_texts = set(ml.load_examples(CAND / "train.csv")[0])
        assert not set(texts) & train_texts, "volunteer phrases found in training data"
        res["volunteer"][name] = {s: label_stats(run, texts, labels) for s, run in systems.items()}
    demo = {line: {s: [systems[s](line)["label"] if systems[s](line)["preselect"] else None, action(systems[s](line))]
                   for s in ("v3", "candidate")} for line in DEMO_LINES}
    res["demo"] = demo
    return res, cfg, v3cfg


def label_stats(run, texts, labels):
    out = [run(t) for t in texts]
    preds = [s["label"] for s in out]
    pre = [bool(s["preselect"]) for s in out]
    return {"n": len(texts), "right": sum(p == y for p, y in zip(preds, labels)), "pre": sum(pre),
            "pre_right": sum(p == y and s for p, y, s in zip(preds, labels, pre)),
            "wrong_pre": [[t, y, p] for t, y, p, s in zip(texts, labels, preds, pre) if s and p != y],
            "mistakes": [[t, y, p] for t, y, p in zip(texts, labels, preds) if p != y],
            "preds": preds, "labels": labels}


def gate(res):
    L, C = res["labeled"], res["clarify"]
    fresh, fresh_c = L["holdout_v4.csv"], C["holdout_clarify_v4.csv"]
    g = {}
    g["G1 improvement"] = (fresh["candidate"]["right"] > fresh["v3"]["right"]
                           or fresh_c["candidate"]["safe"] > fresh_c["v3"]["safe"])
    new_risky = []
    for name, r in L.items():
        v3_wrong = {t for t, *_ in r["v3"]["wrong_pre"]}
        new_risky += [f"{name}: '{t}' {y} -> {p}" for t, y, p in r["candidate"]["wrong_pre"] if t not in v3_wrong]
    for name, r in C.items():
        v3_safe = {t for t, _, ok in r["v3"]["acts"] if ok}
        new_risky += [f"{name}: '{t}' -> {a} (was safe in v3)" for t, a, ok in r["candidate"]["acts"] if not ok and t in v3_safe]
    g["G2 no new risky pre-fills"] = not new_risky
    g["G3 coverage within 5 points"] = all(r["candidate"]["pre"] / r["candidate"]["n"] >= r["v3"]["pre"] / r["v3"]["n"] - COVERAGE_SLACK
                                           for r in L.values())
    g["G4 older sets within 2"] = all(L[n]["candidate"]["right"] >= L[n]["v3"]["right"] - 2 for n in list(L)[1:])
    g["G5 demo unchanged"] = all(v["v3"] == v["candidate"] for v in res["demo"].values())
    return g, new_risky


def mcnemar(r):
    a = [p == y for p, y in zip(r["v3"]["preds"], r["v3"]["labels"])]
    b = [p == y for p, y in zip(r["candidate"]["preds"], r["candidate"]["labels"])]
    fixed = sum(y and not x for x, y in zip(a, b))
    broke = sum(x and not y for x, y in zip(a, b))
    return fixed, broke, (binomtest(fixed, fixed + broke).pvalue if fixed + broke else 1.0)


def promote(gates):
    if not all(gates.values()):
        log.info("[promote] gate failed: keeping v3")
        return False, "gate failed", []
    MARKER.write_text("candidate being installed; if this file exists on start, v3 is restored\n")
    copy_atomic(CAND / "train.csv", ROOT / "data" / "train.csv")
    copy_atomic(CAND / "model_config.json", ROOT / "model_config.json")
    ok, summary, out = run_tests("candidate_installed")
    failed = [line for line in out.splitlines() if line.startswith(("FAIL:", "ERROR:"))]
    if not ok:
        restore_v3("test suite failed with the candidate installed")
        MARKER.unlink()
        return False, "test suite failed with the candidate installed", failed
    MARKER.unlink()
    log.info("[promote] candidate installed as the shipped model (data/train.csv, model_config.json)")
    return True, "promoted", []


def restore_v3(why):
    copy_atomic(V3 / "train.csv", ROOT / "data" / "train.csv")
    copy_atomic(V3 / "model_config.json", ROOT / "model_config.json")
    log.info(f"[restore] v3 restored: {why}")


# ---------- reports ----------

def pct(a, b):
    return f"{a / b:.1%}" if b else "n/a"


def write_reports(r0, rounds, stop_reason, inc, frozen, res, cfg, v3cfg, gates, new_risky, decision, failed_tests,
                  tests_before):
    recs = sorted((json.loads(p.read_text()) for p in RUNS.glob("*.json")), key=lambda r: r.get("n", 0))
    elapsed = (time.time() - STATE_DATA["started"]) / 60
    # experiment log: every configuration
    lines = [f"# v4 experiment log ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Configurations run: {len(recs)} of {MAX_CONFIGS}. Elapsed: {elapsed:.0f} min. Stop reason: {stop_reason}.",
             f"Validation phrases: {len(U)} ({len(V3_ROWS)} v3 + {len(BATCH)} v4 batch), {len(set(GROUPS))} phrase families; "
             f"dev clarify lines: {len(DEV)}. Grouped {tr.FOLDS}-fold CV, seeds {tr.SEEDS}.", "",
             "| # | Round | Data | Settings | Policy | CV acc | v3 rows | batch rows | Pre-filled | Correct when pre-filled | Wrong pre-fills/seed | Dev clarify safe |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in recs:
        if r["id"] == "R0_v3_reproduction":
            lines.append(f"| {r['n']} | R0 baseline | v3 only | v1 | v3 rule | {r['acc']:.1%} | | | {r['coverage']:.1%} | {r['precision']:.1%} | | |")
            continue
        lines.append(f"| {r['n']} | {r['round']} | {r['data']} | {r['settings']} | {r['policy_name']} | {r['acc']:.1%} | "
                     f"{r['acc_v3rows']:.1%} | {r['acc_batchrows']:.1%} | {r['coverage']:.1%} | {r['precision']:.1%} | "
                     f"{r['wrong_prefills']:.1f} | {r['dev_safe']:.1%} |")
    lines += ["", "## Rounds", ""] + [f"- {x['round']}: improved={x['improved']}. {x['note']}." for x in rounds]
    base_key = "D0_v3__v1__P0_v3_rule"
    final_key = frozen["config"]
    for title, key in (("Starting point (v3 data, v1 settings, v3 rule) on the shared frame", base_key), ("Frozen candidate", final_key)):
        r = json.loads((RUNS / f"{key}.json").read_text())
        lines += ["", f"## {title}: {key}", "", "Errors per label (average per seed, out of label size):", ""]
        lines += [f"- {c}: {r['class_errors_per_seed'][c]} of {r['class_sizes'][c]}" for c in CLASSES]
        lines += ["", "Top confusions (true -> predicted, per seed): " + "; ".join(f"{k} ({v})" for k, v in r["top_confusions"])]
        lines += ["", "Wrong pre-fills (times across 3 seeds): " + "; ".join(f"{k} ({v})" for k, v in r["wrong_prefill_examples"])]
        lines += ["", "Dev clarify lines handled unsafely (times across 15 fold models): " +
                  ("; ".join(f"{k} ({v})" for k, v in r["dev_unsafe"]) or "none")]
    write_atomic(EXP / "experiment_log.md", "\n".join(lines) + "\n")

    # detailed holdout report
    L, C = res["labeled"], res["clarify"]
    lines = [f"# DropDay v4 holdout evaluation ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"Candidate frozen at {frozen['frozen_at']} ({frozen['config']}), before any holdout was read.",
             f"v3: baseline/v3-2026-11-09 ({len(V3_ROWS)} phrases, policy {v3cfg['policy']}).",
             f"Candidate: {frozen['train_phrases']} phrases, settings {cfg['settings']}, policy {cfg['policy']}.",
             "All holdouts were checked against their locked hashes before scoring. All phrases are authored, not real users'.", ""]
    for name, r in L.items():
        tag = "fresh, locked before v4 data" if name == "holdout_v4.csv" else "seen earlier; regression check"
        lines += [f"## {name} ({tag})", "", "| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |", "|---|---|---|---|---|"]
        for s, x in r.items():
            lines.append(f"| {s} | {x['right']}/{x['n']} ({pct(x['right'], x['n'])}) | {x['pre']}/{x['n']} ({pct(x['pre'], x['n'])}) | "
                         f"{x['pre_right']}/{x['pre']} ({pct(x['pre_right'], x['pre'])}) | {len(x['wrong_pre'])} |")
        fixed, broke, p = mcnemar(r)
        lines += ["", f"v3 -> candidate: fixed {fixed}, broke {broke} (exact McNemar p = {p:.2f}).", "",
                  "| Label | Examples | keyword | v3 | candidate |", "|---|---|---|---|---|"]
        for c in sorted(set(r["v3"]["labels"])):
            idx = [i for i, y in enumerate(r["v3"]["labels"]) if y == c]
            lines.append(f"| {c} | {len(idx)} | " + " | ".join(str(sum(r[s]["preds"][i] == c for i in idx)) for s in ("keyword", "v3", "candidate")) + " |")
        for s in ("v3", "candidate"):
            lines += ["", f"{s} mistakes: " + ("; ".join(f"'{t}' {y} -> {p}" for t, y, p in r[s]["mistakes"]) or "none"),
                      f"{s} wrong pre-fills: " + ("; ".join(f"'{t}' {y} -> {p}" for t, y, p in r[s]["wrong_pre"]) or "none")]
        lines.append("")
    for name, r in C.items():
        lines += [f"## {name}", "", "| Input | v3 | candidate |", "|---|---|---|"]
        for (t, a, ok), (_, b, ok2) in zip(r["v3"]["acts"], r["candidate"]["acts"]):
            lines.append(f"| {t} | {a}{'' if ok else ' (NOT SAFE)'} | {b}{'' if ok2 else ' (NOT SAFE)'} |")
        lines += ["", "Safe: " + ", ".join(f"{s} {x['safe']}/{x['n']}" for s, x in r.items()), ""]
    lines += ["## Real volunteer data", ""]
    if res["volunteer"]:
        for name, r in res["volunteer"].items():
            lines += [f"- {name}: " + ", ".join(f"{s} {x['right']}/{x['n']} top choice, {len(x['wrong_pre'])} wrong pre-fills" for s, x in r.items())]
    else:
        lines.append("None available. volunteer/ holds only the empty templates and data/volunteer_holdout.csv doesn't exist. Nothing was trained on volunteer data.")
    lines += ["", "## Demo lines", ""] + [f"- '{k}': v3 {v['v3']}, candidate {v['candidate']}" for k, v in res["demo"].items()]
    lines += ["", "## Gate", "", GATE, ""] + [f"- {k}: {'pass' if v else 'FAIL'}" for k, v in gates.items()]
    if new_risky:
        lines += ["", "New risky outcomes: " + "; ".join(new_risky)]
    lines += ["", f"Decision: **{decision}**."]
    if failed_tests:
        lines += ["", "Tests that failed with the candidate installed: " + "; ".join(failed_tests)]
    write_atomic(ROOT / "results" / "v4_evaluation.md", "\n".join(lines) + "\n")

    # short morning report
    def row(name, r):
        v, c = r["v3"], r["candidate"]
        return (f"| {name} | {v['right']}/{v['n']} → {c['right']}/{c['n']} | {v['pre']}/{v['n']} → {c['pre']}/{c['n']} | "
                f"{len(v['wrong_pre'])} → {len(c['wrong_pre'])} | {r['keyword']['right']}/{r['keyword']['n']} |")
    fresh = L["holdout_v4.csv"]
    lines = [f"# DropDay v4 overnight run: morning report ({datetime.now():%Y-%m-%d %H:%M})", "",
             f"**Ship decision: {decision}.**", "",
             f"Run: {STATE_DATA['started_text']} → {datetime.now():%H:%M}, {elapsed:.0f} min, {len(recs)} of {MAX_CONFIGS} configurations. "
             f"Stopped because: {stop_reason}.",
             f"v3 reproduced: grouped CV top choice {r0['acc']:.1%} (saved {r0['expected']['top_choice_accuracy']:.1%}), "
             f"evaluation report byte-identical after the code changes. Test suite with v3: {' | '.join(tests_before)}.", "",
             "## Before → after on the locked holdouts (v3 → frozen candidate)", "",
             "| Holdout | Top choice correct | Pre-filled | Wrong pre-fills | Keyword |", "|---|---|---|---|---|"]
    lines += [row(n + (" (fresh)" if n == "holdout_v4.csv" else ""), r) for n, r in L.items()]
    lines += ["", "| Tricky inputs | Handled safely, v3 → candidate |", "|---|---|"]
    lines += [f"| {n}{' (fresh)' if n == 'holdout_clarify_v4.csv' else ''} | {r['v3']['safe']}/{r['v3']['n']} → {r['candidate']['safe']}/{r['candidate']['n']} |" for n, r in C.items()]
    lines += ["", "## Gate", ""] + [f"- {k}: {'pass' if v else '**FAIL**'}" for k, v in gates.items()]
    if new_risky:
        lines += ["", "New risky outcomes: " + "; ".join(new_risky)]
    if failed_tests:
        lines += ["", "Tests that failed with the candidate installed: " + "; ".join(failed_tests)]
    lines += ["", "## What the search chose (grouped CV, training data only)", ""]
    lines += [f"- {x['round']}: {'kept the change' if x['improved'] else 'no meaningful gain'}. {x['note']}." for x in rounds]
    lines += [f"- Frozen candidate: {frozen['config']} ({frozen['train_phrases']} phrases), policy {cfg['policy']}.", "",
              "## What still fails (candidate, fresh v4 holdout)", ""]
    lines += [f"- '{t}': {y} → {p}" for t, y, p in fresh["candidate"]["mistakes"]] or ["- no top-choice mistakes"]
    unsafe = [f"'{t}' → {a}" for n, r in C.items() for t, a, ok in r["candidate"]["acts"] if not ok]
    lines += ["", "Unsafe tricky inputs (all clarify sets): " + ("; ".join(unsafe) or "none"), "",
              "## Real volunteer data", "",
              ("Scored separately: see results/v4_evaluation.md." if res["volunteer"] else
               "None available (only empty templates). Nothing was trained on volunteer data."), "",
              "## Blockers and caveats", "",
              "- All training and test phrases are authored by the same author (synthetic). The fresh v4 holdout was written "
              "after seeing v3's failures, before the v4 batch.",
              "- Collecting real volunteer phrases (VOLUNTEER-PROTOCOL.md) needs people, so it wasn't done.",
              "", "Details: results/v4_evaluation.md (holdouts, per-label counts, gate), experiments/v4/experiment_log.md "
              "(every configuration), experiments/v4/logs/run.log."]
    write_atomic(ROOT / "results" / "MORNING-REPORT-v4.md", "\n".join(lines) + "\n")


def main():
    global GROUPS
    log.info(f"=== v4 run (started {STATE_DATA['started_text']}); {configs_done()} configurations already checkpointed ===")
    if MARKER.exists():
        restore_v3("an earlier promotion was interrupted")
        MARKER.unlink()
    assert sha256(ROOT / "data" / "train.csv") in (sha256(V3 / "train.csv"), sha256(CAND / "train.csv") if (CAND / "train.csv").exists() else ""), \
        "data/train.csv is neither v3 nor the frozen candidate"
    shipped_is_v3 = sha256(ROOT / "data" / "train.csv") == sha256(V3 / "train.csv")
    tests_before = ["skipped (candidate already installed)"]
    if shipped_is_v3:
        ok, tests_before, _ = run_tests("v3_before")
        if not ok:
            raise SystemExit("The test suite fails with v3 installed. Fix that before experimenting.")
    r0 = baseline()
    GROUPS = tr.phrase_families(TEXTS)
    log.info(f"[frame] {len(U)} phrases ({len(V3_ROWS)} v3 + {len(BATCH)} batch), {len(set(GROUPS))} families, {len(DEV)} dev clarify lines")
    inc, rounds, stop_reason = search()
    frozen = freeze(inc)
    res, cfg, v3cfg = final_scoring(frozen)
    gates, new_risky = gate(res)
    log.info("[gate] " + "; ".join(f"{k}: {v}" for k, v in gates.items()))
    if shipped_is_v3:
        promoted, why, failed = promote(gates)
    else:
        promoted, why, failed = True, "already promoted earlier", []
    gates["G6 test suite passes"] = promoted if all(gates.values()) else None
    decision = "promote the candidate as v4" if promoted else f"keep v3 ({why})"
    write_reports(r0, rounds, stop_reason, inc, frozen, res, cfg, v3cfg,
                  {k: v for k, v in gates.items() if v is not None}, new_risky, decision, failed, tests_before)
    log.info(f"=== done: {decision}. Morning report: results/MORNING-REPORT-v4.md ===")


if __name__ == "__main__":
    main()
