import csv
import json
import unittest
from pathlib import Path

import evaluate
import model as ml
import rules as rl
import train

CONFIG = ml.load_config()
ROOT = Path(__file__).resolve().parents[1]
# Older phrases whose right answer changed in v9 because OneTrip now covers the item (results/v9_report.md).
with open(ROOT / "data" / "label_changes_v9.csv", newline="", encoding="utf-8") as _f:
    RELABELLED_V9 = {r["text"]: r["label_v9"] for r in csv.DictReader(_f)}
RELABELLED_V9["a 20 lb propane tank"] = "propane_tank"   # clarify_cases.csv: was "unsupported" before propane was added
RULES = rl.load()


class TrainingDataTests(unittest.TestCase):
    def setUp(self):
        with open(ml.TRAIN_CSV, newline="", encoding="utf-8") as f:
            self.rows = list(csv.DictReader(f))

    def test_every_label_has_a_rule(self):
        for row in self.rows:
            self.assertIn(row["label"], RULES["items"])

    def test_every_training_phrase_is_marked_synthetic(self):
        origins = {row["origin"] for row in self.rows}
        self.assertTrue({"synthetic_starter_v1", "synthetic_starter_v2_gapfill",
                         "synthetic_starter_v3_gapfill"} <= origins)
        for origin in origins:
            self.assertTrue(origin.startswith("synthetic_"), origin)  # never real volunteer phrases

    def test_original_phrases_kept_as_they_were(self):
        v1_texts, v1_labels = ml.load_examples(evaluate.BASELINE / "train.csv")
        v1_rows = [(r["text"], r["label"]) for r in self.rows if r["origin"] == "synthetic_starter_v1"]
        v1_labels = [RELABELLED_V9.get(t, label) for t, label in zip(v1_texts, v1_labels)]
        self.assertEqual(v1_rows, list(zip(v1_texts, v1_labels)))

    def test_no_training_phrase_copies_an_evaluation_phrase(self):
        eval_texts = []
        for name in ("test.csv", "holdout_v2.csv", "holdout_v3.csv", "holdout_v4.csv", "holdout_v5.csv", "holdout_v6.csv"):
            eval_texts += ml.load_examples(evaluate.DATA / name)[0]
        for name in ("clarify_cases.csv", "holdout_clarify_v2.csv", "holdout_clarify_v3.csv",
                     "holdout_clarify_v4.csv", "holdout_clarify_v5.csv", "holdout_clarify_v6.csv"):
            eval_texts += [c["text"] for c in evaluate.read_clarify(evaluate.DATA / name)]
        dupes = evaluate.near_duplicates([r["text"] for r in self.rows], eval_texts)
        # Known false positive: different words that look alike as text.
        self.assertEqual([(a, b) for a, b, _ in dupes], [("paint", "pants")])


class SuggestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = ml.train(settings=CONFIG["settings"])

    def suggest(self, text):
        return ml.suggest(self.model, text, CONFIG["policy"])

    def action(self, text):
        s = self.suggest(text)
        return evaluate.next_step(s["label"], s["preselect"], RULES)

    def test_dead_chromebook_suggests_laptop(self):
        s = self.suggest("a dead Chromebook")
        self.assertEqual(s["label"], "laptop")
        self.assertTrue(s["preselect"])

    def test_suggestion_shape(self):
        s = self.suggest("half a can of paint")
        # The model only says what the item is: no facility, hours, or instructions.
        self.assertEqual(set(s), {"label", "score", "margin", "alternatives", "preselect", "reason", "choices"})
        self.assertTrue(0 <= s["score"] <= 1)
        self.assertTrue(0 <= s["margin"] <= s["score"])
        self.assertEqual(len(s["alternatives"]), 2)
        self.assertNotIn(s["label"], s["alternatives"])

    def test_nonsense_is_not_preselected(self):
        self.assertEqual(self.action("asdfgh"), "choose_manually")

    def test_paint_and_battery_still_ask_for_type(self):
        self.assertEqual(self.action("half a can of paint"), "ask_detail")
        self.assertEqual(self.action("a dead battery"), "ask_detail")

    def test_ambiguous_words_ask_instead_of_preselecting(self):
        for text in ["bags", "notebook", "oil", "old notebooks", "grocery bags", "a box of bags"]:
            s = self.suggest(text)
            self.assertFalse(s["preselect"], text)
            self.assertEqual(s["reason"], "ambiguous_term", text)
            self.assertEqual(len(s["choices"]), 2, text)
            for choice in s["choices"]:
                self.assertIn(choice, RULES["items"])

    def test_sack_is_as_ambiguous_as_bag(self):
        for text in ["a pile of sacks", "grocery sacks"]:
            self.assertEqual(ml.ambiguous_term(text), "sack", text)
        self.assertIsNone(ml.ambiguous_term("plastic sacks from the deli"))

    def test_lookalike_guesses_ask_with_both_choices(self):
        # v8 is sure "paint remover gel" is a chemical, so the look-alike check is shown with a
        # battery inside a device, which v8's extra pairs make it ask about.
        s = self.suggest("laptop battery")
        self.assertFalse(s["preselect"])
        self.assertEqual(s["reason"], "lookalike_pair")
        self.assertEqual(set(s["choices"]), {"battery", "laptop"})

    def test_low_score_offers_top_three(self):
        s = self.suggest("stuff from the garage")
        self.assertEqual(s["reason"], "low_score")
        self.assertEqual(len(s["choices"]), 3)

    def test_confident_answers_offer_no_buttons(self):
        s = self.suggest("a dead Chromebook")
        self.assertEqual(s["choices"], [])

    def test_decide_lookalike_rule(self):
        policy = {"min_score": 0.4, "min_margin": 0.0, "pair_margin": 0.75, "ambiguous_terms": False}
        close = [("plastic_bags", 0.6), ("cardboard_paper", 0.3)]
        far = [("plastic_bags", 0.95), ("cardboard_paper", 0.01)]
        unrelated = [("plastic_bags", 0.6), ("textiles", 0.3)]
        self.assertEqual(ml.decide(close, "x", policy), (False, "lookalike_pair"))
        self.assertEqual(ml.decide(far, "x", policy), (True, None))
        self.assertEqual(ml.decide(unrelated, "x", policy), (True, None))

    def test_decide_unsupported_close_call_rule(self):
        policy = {"min_score": 0.4, "min_margin": 0.3, "pair_margin": 0.75, "ambiguous_terms": False}
        fridge = [("electronics", 0.56), ("not_supported", 0.2)]
        box = [("not_supported", 0.58), ("cardboard_paper", 0.22)]
        clear = [("not_supported", 0.9), ("cardboard_paper", 0.05)]
        self.assertEqual(ml.decide(fridge, "x", policy), (True, None))  # off unless the policy sets it
        policy["unsupported_margin"] = 0.5
        self.assertEqual(ml.decide(fridge, "x", policy), (False, "unsupported_close"))
        self.assertEqual(ml.decide(box, "x", policy), (False, "unsupported_close"))
        self.assertEqual(ml.decide(clear, "x", policy), (True, None))
        self.assertEqual(ml.decide([("electronics", 0.56), ("battery", 0.2)], "x", policy), (True, None))

    def test_seen_clarify_regressions_stay_safe(self):
        for text in ["a pile of sacks", "shopping bags", "my school notebooks", "oil"]:
            self.assertEqual(self.action(text), "choose_manually", text)

    def test_specific_phrases_are_not_ambiguous(self):
        for text in ["plastic bags", "bags of leaves", "notebook computer", "spiral notebooks",
                     "used motor oil", "paper grocery bags"]:
            self.assertIsNone(ml.ambiguous_term(text), text)

    def test_original_clarify_cases_stay_safe(self):
        for case in evaluate.read_clarify(evaluate.DATA / "clarify_cases.csv"):
            if case["text"] in RELABELLED_V9:   # now a covered item: it must not be pre-filled as anything else
                s = self.suggest(case["text"])
                self.assertIn(s["label"] if s["preselect"] else None, (None, RELABELLED_V9[case["text"]]), case["text"])
                continue
            self.assertIn(self.action(case["text"]), case["safe_actions"].split("|"), case["text"])

    def test_old_rule_had_no_ambiguity_check(self):
        s = ml.suggest(self.model, "bags", ml.V1_POLICY)
        self.assertNotEqual(s["reason"], "ambiguous_term")


class FakeModel:
    """Scores a line by keywords, so the multi-item checks can be tested without training."""
    classes_ = ["motor_oil", "not_supported", "textiles", "battery"]
    WORDS = {"motor": 0, "cooking": 1, "clothes": 2, "batteries": 3}

    def predict_proba(self, texts):
        hits = [i for w, i in self.WORDS.items() if w in texts[0]]
        row = [0.1] * 4
        if len(hits) == 1:
            row = [0.05] * 4
            row[hits[0]] = 0.85
        return [row]


class MultiItemTests(unittest.TestCase):
    POLICY = {"min_score": 0.4, "min_margin": 0.3, "pair_margin": 0.75, "ambiguous_terms": True,
              "split_multi": True}

    def test_line_parts_shares_the_last_noun(self):
        self.assertEqual(ml.line_parts("cooking and motor oil"), [("cooking", "cooking oil"), ("motor oil",)])
        self.assertEqual(ml.line_parts("tv, printer & old clothes"),
                         [("tv", "tv clothes"), ("printer", "printer clothes"), ("old clothes",)])
        self.assertEqual(ml.line_parts("a dead chromebook"), [])
        self.assertEqual(ml.line_parts("paper or plastic bags"), [])
        self.assertEqual(len(ml.line_parts("paper or plastic bags", include_or=True)), 2)

    def test_mixed_line_asks_to_split(self):
        s = ml.suggest(FakeModel(), "cooking and motor oil", self.POLICY)
        self.assertFalse(s["preselect"])
        self.assertEqual(s["reason"], "multi_item")
        self.assertEqual(set(s["choices"]), {"not_supported", "motor_oil"})
        s = ml.suggest(FakeModel(), "clothes and car batteries", self.POLICY)
        self.assertEqual(set(s["choices"]), {"textiles", "battery"})  # 'clothes' reads fine on its own

    def test_same_item_twice_is_not_split(self):
        s = ml.suggest(FakeModel(), "motor oil and more motor oil", self.POLICY)
        self.assertNotEqual(s["reason"], "multi_item")

    def test_split_is_off_unless_the_policy_turns_it_on(self):
        s = ml.suggest(FakeModel(), "cooking and motor oil", {**self.POLICY, "split_multi": False})
        self.assertNotEqual(s["reason"], "multi_item")

    def test_split_guard_ignores_a_bare_ambiguous_word(self):
        asked = []

        class Recorder(FakeModel):
            def predict_proba(self, texts):
                asked.append(texts[0])
                return super().predict_proba(texts)

        ml.split_choices(Recorder(), "oil and vinegar bottle", {**self.POLICY, "split_guard": True})
        self.assertNotIn("oil", asked)
        self.assertIn("oil bottle", asked)

    def test_vague_or_empty_spray_cans_ask(self):
        policy = {**self.POLICY, "split_multi": False, "aerosol_check": True}
        for text in ["spray cans", "aerosol cans", "a box of sprays", "empty air freshener spray cans"]:
            s = ml.suggest(FakeModel(), text, policy)
            self.assertEqual(s["reason"], "aerosol", text)
            self.assertFalse(s["preselect"], text)
            self.assertEqual(s["choices"], ["paint", "household_chemicals", "not_supported"])
        # Named contents the model recognizes: no question. Not a spray can at all: no question.
        self.assertNotEqual(ml.suggest(FakeModel(), "a spray can of motor degreaser", policy)["reason"], "aerosol")
        self.assertNotEqual(ml.suggest(FakeModel(), "bug spray", policy)["reason"], "aerosol")
        self.assertNotEqual(ml.suggest(FakeModel(), "spray cans", self.POLICY)["reason"], "aerosol")  # off by default

    def test_extra_terms_only_when_turned_on(self):
        self.assertEqual(ml.ambiguous_term("spray cans", extra=True), "can")
        self.assertEqual(ml.ambiguous_term("some grease", extra=True), "grease")
        self.assertIsNone(ml.ambiguous_term("spray cans"))
        self.assertIsNone(ml.ambiguous_term("half a can of paint", extra=True))


class ConfigTests(unittest.TestCase):
    def test_shipped_config_is_the_scored_v9(self):
        """The shipped settings and pre-fill rule are exactly the ones scored in results/v9_report.md."""
        scored = json.loads((ROOT / "experiments" / "v9" / "config_v9.json").read_text())
        self.assertEqual(CONFIG["name"], "v9")
        self.assertEqual(CONFIG["settings"], scored["settings"])
        self.assertEqual(CONFIG["policy"], scored["policy"])

    def test_shipped_rule_asks_about_ambiguous_words(self):
        policy = CONFIG["policy"]
        self.assertTrue(policy["ambiguous_terms"])
        self.assertTrue(0 < policy["min_score"] < 1)
        self.assertTrue(0 <= policy["min_margin"] < 1)
        self.assertIn("pair_margin", policy)


class StagedV8OptionsTests(unittest.TestCase):
    """Opt-in options added for the staged v8 model. The shipped v3 config uses none of them."""

    def test_extra_lookalike_pairs_only_when_asked(self):
        ranked = [("electronics", 0.55), ("battery", 0.40), ("laptop", 0.05)]
        base = {"min_score": 0.4, "min_margin": 0.1, "pair_margin": 0.75, "ambiguous_terms": True}
        self.assertEqual(ml.decide(ranked, "aaas from a controller", base), (True, None))
        extra = {**base, "extra_pairs": [["battery", "electronics"]]}
        self.assertEqual(ml.decide(ranked, "aaas from a controller", extra), (False, "lookalike_pair"))

    def test_extra_training_rows_are_weighted(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            extra = Path(tmp) / "extra.csv"
            extra.write_text("text,label\nzzqx gadget,not_supported\nzzqx widget,not_supported\n")
            settings = {**ml.V1, "extra_training": [{"path": str(extra), "weight_supported": 1.0,
                                                     "weight_not_supported": 1.0}]}
            model = ml.train(settings=settings)
            self.assertEqual(ml.ranked_labels(model, "zzqx gizmo")[0][0], "not_supported")

    def test_v3_kept_for_rollback(self):
        v3 = json.loads((ROOT / "baseline" / "v3-2026-11-09" / "model_config.json").read_text())
        self.assertEqual(v3["settings"], ml.CANDIDATES["v1"])
        self.assertNotIn("features", v3["settings"])


class TrainingProcedureTests(unittest.TestCase):
    def test_phrase_families_keep_paraphrases_together(self):
        groups = train.phrase_families(["car battery", "a car batery", "oven cleaner"])
        self.assertEqual(groups[0], groups[1])
        self.assertNotEqual(groups[0], groups[2])

    def test_policy_selection_meets_target_when_possible(self):
        texts = ["a", "b", "c", "d"]
        labels = ["x", "x", "y", "y"]
        classes = ["x", "y"]
        runs = [train.np.array([[0.9, 0.1], [0.6, 0.4], [0.45, 0.55], [0.2, 0.8]])]
        policy, best, _ = train.select_policy(classes, runs, texts, labels)
        self.assertGreaterEqual(best["precision"], train.TARGET_PRECISION)
        self.assertEqual(best["rate"], 1.0)  # all four are right, so all can be pre-filled


class KeywordBaselineTests(unittest.TestCase):
    def test_specific_keyword_wins(self):
        self.assertEqual(ml.keyword_baseline("a swollen laptop battery"), "battery")
        self.assertEqual(ml.keyword_baseline("can of paint thinner"), "household_chemicals")

    def test_no_keyword_returns_none(self):
        self.assertIsNone(ml.keyword_baseline("roach killer"))


if __name__ == "__main__":
    unittest.main()


class V9Tests(unittest.TestCase):
    def test_v9_kept_v8_settings_except_its_training_files(self):
        v8 = json.loads((ROOT / "experiments" / "v8" / "candidate" / "model_config.json").read_text())
        self.assertEqual(CONFIG["policy"], v8["policy"])
        self.assertEqual({k: v for k, v in CONFIG["settings"].items() if k != "extra_training"},
                         {k: v for k, v in v8["settings"].items() if k != "extra_training"})
