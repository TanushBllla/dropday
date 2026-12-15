"""Several items in one photo (detect.py). The detector itself is stubbed, so these run without the model."""
import unittest
from unittest import mock

import detect as dt


def box(name, score, b):
    return {"name": name, "score": score, "box": b}


def classifier(answers):
    """A stand-in for photo.suggest: answers in order, one per call (whole photo first, then each crop)."""
    calls = iter(answers)

    def classify(_img):
        item, p = next(calls)
        if item == "spray_can":
            return {"status": "spray_can", "ranked": [("spray_can", p)], "preselect": None, "choices": ["aerosol_can"]}
        sure = p >= 0.6
        return {"status": "sure" if sure else "unsure", "ranked": [(item, p)], "preselect": item if sure else None,
                "choices": [] if sure else [item]}
    return classify


class FakeImage:
    size = (100, 100)

    def crop(self, _box):
        return self


def suggest(raw, answers):
    with mock.patch.object(dt, "available", return_value=True), mock.patch.object(dt, "boxes", return_value=raw):
        return dt.suggest(FakeImage(), classifier(answers))


class PickTests(unittest.TestCase):
    def test_a_part_inside_a_bigger_thing_is_the_same_thing(self):
        raw = [box("a laptop", 0.7, (0.1, 0.1, 0.9, 0.9)), box("a computer monitor", 0.5, (0.2, 0.1, 0.8, 0.4))]
        self.assertEqual([f["item"] for f in dt.pick(raw)], ["laptop"])

    def test_separate_things_stay_separate(self):
        raw = [box("a laptop", 0.7, (0.0, 0.0, 0.45, 0.5)), box("a car tire", 0.6, (0.55, 0.5, 1.0, 1.0)),
               box("a paint can", 0.5, (0.0, 0.6, 0.3, 1.0))]
        self.assertEqual([f["item"] for f in dt.pick(raw)], ["laptop", "tires", "paint"])

    def test_two_of_the_same_are_counted(self):
        raw = [box("a car tire", 0.6, (0.0, 0.0, 0.4, 0.4)), box("a car tire", 0.5, (0.6, 0.6, 1.0, 1.0))]
        self.assertEqual([(f["item"], f["count"]) for f in dt.pick(raw)], [("tires", 2)])

    def test_weak_and_uncovered_things_make_no_row(self):
        raw = [box("a chair", 0.8, (0.0, 0.0, 0.4, 0.4)), box("a battery", 0.2, (0.6, 0.6, 1.0, 1.0))]
        self.assertEqual(dt.pick(raw), [])

    def test_an_uncovered_thing_still_claims_its_spot(self):
        raw = [box("a frying pan", 0.8, (0.0, 0.0, 0.5, 0.5)), box("a paint can", 0.4, (0.05, 0.05, 0.45, 0.45))]
        self.assertEqual(dt.pick(raw), [])


class SuggestTests(unittest.TestCase):
    def test_without_the_detector_it_is_the_classifier_alone(self):
        with mock.patch.object(dt, "available", return_value=False):
            rows = dt.suggest(FakeImage(), classifier([("paint", 0.8)]))
        self.assertEqual([r["preselect"] for r in rows], ["paint"])

    def test_one_thing_both_agree_on_is_prefilled(self):
        rows = suggest([box("a paint can", 0.5, (0.1, 0.1, 0.9, 0.9))], [("paint", 0.8)])
        self.assertEqual([(r["status"], r["preselect"]) for r in rows], [("sure", "paint")])

    def test_one_thing_they_disagree_on_is_asked_about(self):
        rows = suggest([box("a light bulb", 0.4, (0.1, 0.1, 0.9, 0.9))], [("battery", 0.8)])
        self.assertEqual(rows[0]["status"], "unsure")
        self.assertIsNone(rows[0]["preselect"])
        self.assertEqual(rows[0]["choices"][:2], ["battery", "light_bulbs"])

    def test_a_newer_kind_is_offered_when_the_classifier_isnt_sure(self):
        rows = suggest([box("a car tire", 0.9, (0.1, 0.1, 0.9, 0.9))], [("textiles", 0.5)])
        self.assertEqual([(r["status"], r["preselect"], r["choices"]) for r in rows],
                         [("unsure", None, ["tires", "not_supported"])])

    def test_a_sure_classifier_the_detector_disagrees_with_is_asked_about(self):
        rows = suggest([box("a car tire", 0.9, (0.1, 0.1, 0.9, 0.9))], [("textiles", 0.8)])
        self.assertEqual([(r["status"], r["choices"][:2]) for r in rows], [("unsure", ["textiles", "tires"])])

    def test_nothing_found_needs_a_very_sure_classifier(self):
        self.assertEqual(suggest([], [("cardboard_paper", 0.95)])[0]["preselect"], "cardboard_paper")
        self.assertIsNone(suggest([], [("cardboard_paper", 0.7)])[0]["preselect"])

    def test_several_kinds_each_get_a_row(self):
        raw = [box("a laptop", 0.7, (0.0, 0.0, 0.45, 0.5)), box("a car tire", 0.65, (0.55, 0.5, 1.0, 1.0)),
               box("a paint can", 0.5, (0.0, 0.6, 0.3, 1.0)), box("a light bulb", 0.4, (0.6, 0.0, 0.8, 0.3))]
        # whole photo, then the laptop crop, then the paint crop (the classifier doesn't know tires or bulbs)
        rows = suggest(raw, [("laptop", 0.5), ("laptop", 0.9), ("textiles", 0.7)])
        self.assertEqual([r["item"] for r in rows], ["laptop", "tires", "paint", "light_bulbs"])
        self.assertEqual([r["preselect"] for r in rows], ["laptop", None, None, None])   # the detector alone never fills one in
        self.assertEqual(rows[2]["choices"][:2], ["paint", "textiles"])

    def test_a_much_weaker_second_kind_is_dropped(self):
        raw = [box("a laptop", 0.9, (0.0, 0.0, 0.45, 0.5)), box("a battery", 0.32, (0.55, 0.5, 1.0, 1.0))]
        rows = suggest(raw, [("laptop", 0.9)])
        self.assertEqual([r["item"] if "item" in r else r["preselect"] for r in rows], ["laptop"])

    def test_a_spray_can_is_never_prefilled(self):
        raw = [box("a spray can", 0.7, (0.0, 0.0, 0.45, 0.5)), box("a car tire", 0.65, (0.55, 0.5, 1.0, 1.0))]
        rows = suggest(raw, [("spray_can", 0.9), ("spray_can", 0.9)])
        self.assertEqual(rows[0]["status"], "spray_can")
        self.assertIsNone(rows[0]["preselect"])


if __name__ == "__main__":
    unittest.main()
