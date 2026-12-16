"""The Burlington County towns built from each town's official 2026-27 brochure (scripts/build_burlington_rules.py)."""
import json
import unittest
from datetime import date

import app
import places as pl
import rules as rl

CH = "3400512670"
BURL = {g for g, row in pl.TOWNS.items() if row["county"] == "Burlington County"}
TOWNS_JSON = json.loads((rl.DATA / "burlington" / "towns.json").read_text(encoding="utf-8"))
RECORDS = {t["geoid"]: t for t in TOWNS_JSON["towns"]}


def all_routes(rules):
    for info in rules["items"].values():
        yield from (info["options"].values() if "options" in info else [info["route"]])


class BurlingtonTownTests(unittest.TestCase):
    def test_all_40_towns_are_accounted_for(self):
        self.assertEqual(len(BURL), 40)
        verified = BURL & set(pl.STATEWIDE["verified_towns"])
        county_level = set(TOWNS_JSON["county_level_only"])
        self.assertEqual(verified | county_level, BURL)
        self.assertFalse(verified & county_level)
        for geoid in county_level:  # each one says why it isn't verified
            self.assertTrue(TOWNS_JSON["county_level_only"][geoid].strip())

    def test_every_town_file_has_the_same_items_and_questions(self):
        for geoid in BURL & set(app.RULESETS):
            rules = app.RULESETS[geoid]
            self.assertEqual(rules["town"]["geoid"], geoid)
            for item_id, info in app.RULES["items"].items():
                other = rules["items"][item_id]
                self.assertEqual(info["label"], other["label"])
                self.assertEqual(info.get("question"), other.get("question"))
                self.assertEqual(list(info.get("options", {})), list(other.get("options", {})))

    def test_every_route_is_sourced_and_every_stop_has_weekly_hours(self):
        for geoid in BURL & set(app.RULESETS):
            rules = app.RULESETS[geoid]
            for route in all_routes(rules):
                self.assertTrue(route["sources"], geoid)
                for sid in route["sources"]:
                    self.assertIn(sid, rules["sources"], geoid)
                if route["type"] == "facility":
                    facility = rules["facilities"][route["facility"]]
                    self.assertTrue(facility["regular_hours"], (geoid, route["facility"]))
                    self.assertTrue(facility["address"].strip(), geoid)

    def test_town_stops_match_what_the_checked_brochure_lists(self):
        keys = {"laptop": "electronics", "electronics": "electronics", "plastic_bags": "plastic_bags",
                "textiles": "textiles", "yard_waste": "yard_waste"}
        for geoid in BURL & set(app.RULESETS) - {CH}:
            rules, record = app.RULESETS[geoid], RECORDS[geoid]
            for item_id, key in keys.items():
                route = rules["items"][item_id]["route"]
                listed = any(s.get("regular_hours") and (s.get("accepts") or {}).get(key) is True for s in record["sites"])
                self.assertEqual(route["type"] == "facility", listed, (geoid, item_id))

    def test_brochure_sources_are_the_countys_document_center(self):
        for geoid in BURL & set(app.RULESETS) - {CH}:
            own = [s for k, s in app.RULESETS[geoid]["sources"].items() if k.endswith("_brochure")]
            self.assertEqual(len(own), 1, geoid)
            self.assertTrue(own[0]["url"].startswith("https://www.burlingtoncountynj.gov/DocumentCenter/View/"), geoid)

    def test_every_town_plans_without_errors(self):
        entries = [{"item": "laptop"}, {"item": "plastic_bags"}, {"item": "paint", "detail": "Oil-based"},
                   {"item": "battery", "detail": "Car, truck, or other lead-acid"}, {"item": "textiles"}]
        for geoid in BURL & set(app.RULESETS):
            for day in (None, date(2027, 1, 9), date(2027, 1, 12)):
                plan = rl.build_plan(app.RULESETS[geoid], entries, day, today=date(2026, 12, 14))
                placed = (sum(len(s["items"]) for s in plan["stops"]) + len(plan["home"]) + len(plan["check_first"])
                          + sum(len(s["items"]) for s in plan["not_this_day"]))
                self.assertEqual(placed, len(entries), (geoid, day))

    def test_burlington_towns_compare_with_old_bridge(self):
        for geoid in BURL & set(app.RULESETS):
            self.assertEqual(app.other_town(geoid), app.OLD_BRIDGE)
        self.assertEqual(app.other_town(app.OLD_BRIDGE), CH)

    def test_masthead_counts_the_burlington_towns(self):
        n = len(BURL & set(app.RULESETS))
        self.assertGreater(n, 2)
        self.assertIn(f"{n} Burlington County towns", app.masthead())
        middlesex = len(app.BY_COUNTY["Middlesex County"])
        self.assertIn(f"{middlesex} Middlesex County towns", app.masthead())


if __name__ == "__main__":
    unittest.main()
