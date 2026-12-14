"""The Ocean County towns built from the county's 2026 guide and each town's own pages (scripts/build_ocean_rules.py)."""
import json
import unittest
from datetime import date

import app
import places as pl
import rules as rl

OCEAN = {g for g, row in pl.TOWNS.items() if row["county"] == "Ocean County"}
DATA = json.loads((rl.DATA / "ocean" / "towns.json").read_text(encoding="utf-8"))
RECORDS = {t["geoid"]: t for t in DATA["towns"]}
ENTRIES = [{"item": "laptop", "text": "laptop"}, {"item": "yard_waste", "text": "branches"},
           {"item": "paint", "detail": "Oil-based", "text": "paint"}, {"item": "plastic_bags", "text": "bags"},
           {"item": "battery", "detail": "Car, truck, or other lead-acid", "text": "car battery"},
           {"item": "textiles", "text": "old clothes"}, {"item": "household_chemicals", "text": "pool chlorine"}]


def by_name(name):
    return next(g for g in OCEAN if app.RULESETS[g]["town"]["name"] == name)


class OceanTownTests(unittest.TestCase):
    def test_all_33_towns_are_verified(self):
        self.assertEqual(len(OCEAN), 33)
        self.assertEqual(OCEAN, set(RECORDS))
        self.assertTrue(OCEAN <= set(app.RULESETS))

    def test_same_items_and_questions_as_every_other_town(self):
        for geoid in OCEAN:
            rules = app.RULESETS[geoid]
            for item_id, info in app.RULES["items"].items():
                other = rules["items"][item_id]
                self.assertEqual(info["label"], other["label"])
                self.assertEqual(info.get("question"), other.get("question"))
                self.assertEqual(list(info.get("options", {})), list(other.get("options", {})))

    def test_every_route_is_sourced_and_every_stop_has_weekly_hours_and_an_address(self):
        for geoid in OCEAN:
            rules = app.RULESETS[geoid]
            for info in rules["items"].values():
                for route in info["options"].values() if "options" in info else [info["route"]]:
                    self.assertTrue(route["sources"], geoid)
                    for sid in route["sources"]:
                        self.assertIn(sid, rules["sources"], geoid)
                    if route["type"] == "facility":
                        facility = rules["facilities"][route["facility"]]
                        self.assertTrue(any(facility["regular_hours"].values()), (geoid, route["facility"]))
                        self.assertIn("NJ", facility["address"], geoid)

    def test_town_stops_only_where_the_checked_record_lists_the_item(self):
        keys = {"laptop": "electronics", "plastic_bags": "plastic_bags", "textiles": "textiles", "yard_waste": "yard_waste"}
        for geoid in OCEAN:
            rules, record = app.RULESETS[geoid], RECORDS[geoid]
            for item_id, key in keys.items():
                route = rules["items"][item_id]["route"]
                town_stop = route["type"] == "facility" and not route["facility"].startswith("county_")
                listed = any(s["regular_hours"] and s.get("address") and (s.get("accepts") or {}).get(key) is True
                             for s in record["sites"])
                self.assertEqual(town_stop, listed, (record["name"], item_id))

    def test_county_center_matches_the_towns_side(self):
        for geoid in OCEAN:
            rules = app.RULESETS[geoid]
            want = "Southern" if RECORDS[geoid]["county_center"] == "south" else "Northern"
            for fid, facility in rules["facilities"].items():
                if fid.startswith("county_"):
                    self.assertIn(want, facility["name"], rules["town"]["name"])

    def test_chemicals_and_bags_are_never_guessed(self):
        for geoid in OCEAN:
            items = app.RULESETS[geoid]["items"]
            self.assertEqual(items["household_chemicals"]["route"]["type"], "verify")
            if items["plastic_bags"]["route"]["type"] == "verify":
                self.assertIn("Stop & Shop", items["plastic_bags"]["route"]["why"])

    def test_every_town_plans_every_kind_of_day(self):
        for geoid in OCEAN:
            for day in (None, date(2027, 1, 9), date(2027, 1, 10), date(2027, 1, 18)):
                plan = rl.build_plan(app.RULESETS[geoid], ENTRIES, day, today=date(2026, 12, 14))
                placed = (sum(len(s["items"]) for s in plan["stops"]) + len(plan["home"]) + len(plan["check_first"])
                          + sum(len(s["items"]) for s in plan["not_this_day"]))
                self.assertEqual(placed, len(ENTRIES), (geoid, day))
                app.format_plan(plan, app.RULESETS[geoid])
                app.plan_text(plan, app.RULESETS[geoid])

    def test_dropday_decisions_hold(self):
        seaside_park = app.RULESETS[by_name("Seaside Park Borough")]
        self.assertFalse([f for f in seaside_park["facilities"] if not f.startswith("county_")])  # seasonal hours: not planned
        lacey = app.RULESETS[by_name("Lacey Township")]
        self.assertIn("2026-12-24", lacey["facilities"]["lacey_township_dropoff"]["closures"])    # short hours: treated as closed
        jackson = app.RULESETS[by_name("Jackson Township")]
        battery = jackson["items"]["battery"]["options"]["Car, truck, or other lead-acid"]
        self.assertEqual(jackson["facilities"][battery["facility"]]["regular_hours"], {"Tue": [["09:00", "12:00"]]})

    def test_mlk_day_is_never_confirmed_at_the_county_centers(self):
        plan = rl.build_plan(app.RULESETS[by_name("Bay Head Borough")], [{"item": "motor_oil", "text": "oil"}],
                             date(2027, 1, 18), today=date(2026, 12, 14))
        self.assertFalse(plan["stops"] and plan["stops"][0].get("status") == "open")
        self.assertIn("holiday hours", app.format_plan(plan, app.RULESETS[by_name("Bay Head Borough")]))

    def test_masthead_names_all_33(self):
        self.assertIn("all 33 Ocean County towns", app.masthead())


if __name__ == "__main__":
    unittest.main()
