"""Run lines through the app's step-2 code and report what the person would see.

Used by the tests and by the experiment runners (experiments/v5, experiments/v6) to check the development regression suite
(data/dev_regression_v6.csv: known failures, close variants and the demo lines). This suite is for
development only. It is never fresh evidence; the locked holdouts are.
"""

import csv
from pathlib import Path

DEV_SUITE = Path(__file__).parent / "data" / "dev_regression_v6.csv"  # v5 suite + the v5 failures


def read_suite(path=None):
    with open(path or DEV_SUITE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def app_outcomes(lines, model=None, policy=None):
    """For each line: the action the app takes (confirm, ask_detail, choose_manually, not_supported
    or split), the pre-filled item, whether a follow-up question shows, and the one-tap choices."""
    import app
    saved = app.MODEL, app.POLICY
    app.MODEL, app.POLICY = model or app.MODEL, policy or app.POLICY
    n = app.MAX_ITEMS
    results = []
    try:
        for start in range(0, len(lines), n):
            chunk = lines[start:start + n]
            out = app.suggest_items("\n".join(chunk))
            hints, values, radios, quicks = (out[3 + k * n: 3 + (k + 1) * n] for k in range(1, 5))
            for i, text in enumerate(chunk):
                hint, value = hints[i]["value"], values[i]["value"]
                question = bool(radios[i].get("visible"))
                if "More than one item?" in hint:
                    act = "split"
                elif value is None:
                    act = "choose_manually"
                elif value == "not_supported":
                    act = "not_supported"
                else:
                    act = "ask_detail" if question else "confirm"
                results.append({"text": text, "action": act, "label": value, "question_shown": question,
                                "choices": [c[1] for c in quicks[i].get("choices", [])], "hint": hint})
    finally:
        app.MODEL, app.POLICY = saved
    return results


def check_suite(model=None, policy=None, rows=None):
    """Adds 'fixed' (action is a target action and any pre-filled item is right) and 'safe'."""
    rows = rows or read_suite()
    outcomes = app_outcomes([r["text"] for r in rows], model, policy)
    for row, out in zip(rows, outcomes):
        right_item = out["label"] in (None, "not_supported") or out["label"] == row["label"]
        out["family"] = row["family"]
        out["fixed"] = out["action"] in row["target"].split("|") and right_item
        out["safe"] = out["action"] in row["safe"].split("|") and right_item
    return outcomes
