"""Sayreville Borough (Middlesex County): Fort Grumpy, Mondays and Fridays only, read 2026-12-15."""
import unittest
from datetime import date

import app
import places as pl
import rules as rl

SAY = rl.load(rl.DATA / "rules_sayreville.json")
FG = "sayreville_fort_grumpy"


def item(item_id, detail=None):
    return {"text": "", "item": item_id, "detail": detail}


def plan(items, day, today=date(2026, 12, 15)):
    return rl.build_plan(SAY, items, date.fromisoformat(day), today=today)


class SayrevilleTests(unittest.TestCase):
    def test_town_is_covered_and_found(self):
        self.assertIn("3402365790", app.RULESETS)
        self.assertEqual(pl.search("sayreville")["candidates"], ["3402365790"])
        self.assertIn(f"{len(app.BY_COUNTY['Middlesex County'])} Middlesex County towns", app.verified_towns_text())

    def test_only_mondays_and_fridays_are_planned(self):
        self.assertEqual(set(SAY["facilities"][FG]["regular_hours"]), {"Mon", "Fri"})
        self.assertEqual(rl.visit_status(SAY, FG, date(2026, 12, 18))["status"], "open")       # Friday
        self.assertEqual(rl.visit_status(SAY, FG, date(2026, 12, 19))["status"], "closed")     # 3rd Saturday: not planned

    def test_one_stop_for_the_things_fort_grumpy_takes(self):
        things = [item("laptop"), item("tires"), item("textiles"), item("metal_appliances", "Washer, dryer, stove, or dishwasher"),
                  item("battery", "Car, truck, or other lead-acid")]
        p = plan(things, "2026-12-18")
        self.assertEqual([s["facility_id"] for s in p["stops"]], [FG])
        self.assertEqual(len(p["stops"][0]["items"]), len(things))

    def test_christmas_is_closed_and_other_holidays_say_call_first(self):
        self.assertEqual(rl.visit_status(SAY, FG, date(2026, 12, 25))["status"], "closed")
        self.assertEqual(rl.visit_status(SAY, FG, date(2027, 1, 18))["status"], "uncertain")   # MLK Day: no posted date

    def test_nothing_unconfirmed_is_planned(self):
        for item_id, detail in (("plastic_bags", None), ("paint", "Oil-based"), ("paint", "Latex or water-based"),
                                ("aerosol_can", "Empty"), ("light_bulbs", "LED, halogen, or old-style")):
            self.assertEqual(rl.route(SAY, item_id, detail)["type"], "verify", (item_id, detail))

    def test_no_old_bridge_wording_left(self):
        text = str(SAY)
        self.assertNotIn("Old Bridge", text)
        self.assertNotIn("old_bridge", text)


if __name__ == "__main__":
    unittest.main()
