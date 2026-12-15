"""The development regression suite (data/dev_regression_v6.csv: the v5 suite plus the v5 failures), run through the app's step-2 code.

These are known failures, close variants and the demo lines. They are development checks, not fresh
evidence. The shipped model must never make a line unsafe that the v3 snapshot handles safely, and
the demo lines must behave exactly as in v3, so the same-list two-town demo keeps working.
"""

import json
import unittest

import devcheck
import evaluate
import model as ml
from tests.test_model import RELABELLED_V9, FakeModel

V3 = evaluate.ROOT / "baseline" / "v3-2026-11-09"
# v8 was shipped knowing it gets these lines wrong where v3 asked (results/v8_report.md, gate G4).
# Any other line that v3 handles safely must stay safe.
KNOWN_V8_REGRESSIONS = {"used AAAs from the game controllers",
                        "oil and vinegar bottle"}   # v9: now asks to split it into two lines (results/v9_report.md)


class DevSuiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v3_config = json.loads((V3 / "model_config.json").read_text())
        cls.v3 = devcheck.check_suite(ml.train(V3 / "train.csv", v3_config["settings"]), v3_config["policy"])
        cls.shipped = devcheck.check_suite()

    def test_nothing_v3_handles_safely_becomes_unsafe(self):
        for old, new in zip(self.v3, self.shipped):
            if new["text"] in RELABELLED_V9:   # now a covered item: fine as long as nothing else is pre-filled
                self.assertIn(new["label"], (None, "not_supported", RELABELLED_V9[new["text"]]), new["text"])
                continue
            if old["safe"] and new["text"] not in KNOWN_V8_REGRESSIONS:
                self.assertTrue(new["safe"], f"{new['text']!r}: {new['action']} {new['label']}")

    def test_demo_lines_unchanged(self):
        for old, new in zip(self.v3, self.shipped):
            if new["family"] == "demo":
                self.assertTrue(new["fixed"], new["text"])
                self.assertEqual((old["action"], old["label"]), (new["action"], new["label"]), new["text"])


class AppPromptTests(unittest.TestCase):
    POLICY = {"min_score": 0.4, "min_margin": 0.3, "pair_margin": 0.75, "ambiguous_terms": True,
              "split_multi": True, "aerosol_check": True}

    def test_mixed_line_asks_to_split_before_any_type_question(self):
        out = devcheck.app_outcomes(["cooking and motor oil", "clothes and car batteries"], FakeModel(), self.POLICY)
        for row in out:
            self.assertEqual(row["action"], "split", row["text"])
            self.assertFalse(row["question_shown"], row["text"])  # no battery or paint question yet
            self.assertIn("own line", row["hint"])

    def test_spray_can_asks_what_is_inside(self):
        out = devcheck.app_outcomes(["spray cans"], FakeModel(), self.POLICY)[0]
        self.assertEqual(out["action"], "choose_manually")
        self.assertIn("What's in the can, and is it empty?", out["hint"])
        self.assertEqual(out["choices"], ["paint", "household_chemicals", "not_supported"])


if __name__ == "__main__":
    unittest.main()
