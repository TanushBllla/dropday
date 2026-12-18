"""The Sussex County towns built from SCMUA's pages and each town's own pages (scripts/build_sussex_rules.py)."""
import json
import unittest
from datetime import date

import app
import places as pl
import rules as rl

SUSSEX = {g for g, row in pl.TOWNS.items() if row["county"] == "Sussex County"}
DATA = json.loads((rl.DATA / "sussex" / "towns.json").read_text(encoding="utf-8"))
RECORDS = {t["geoid"]: t for t in DATA["towns"]}
ENTRIES = [{"item": "laptop", "text": "laptop"}, {"item": "yard_waste", "text": "branches"},
           {"item": "paint", "detail": "Oil-based", "text": "paint"}, {"item": "plastic_bags", "text": "bags"},
           {"item": "battery", "detail": "Car, truck, or other lead-acid", "text": "car battery"},
           {"item": "textiles", "text": "old clothes"}, {"item": "household_chemicals", "text": "pool chlorine"},
           {"item": "cardboard_paper", "text": "boxes"}]


def by_name(name):
    return next(g for g in SUSSEX if app.RULESETS[g]["town"]["name"] == name)


def placed(plan):
    return (sum(len(s["items"]) for s in plan["stops"]) + len(plan["home"]) + len(plan["check_first"])
            + sum(len(s["items"]) for s in plan["not_this_day"]))


class SussexTownTests(unittest.TestCase):
    def test_all_24_towns_are_verified(self):
        self.assertEqual(len(SUSSEX), 24)
        self.assertEqual(SUSSEX, set(RECORDS))
        self.assertTrue(SUSSEX <= set(app.RULESETS))

    def test_same_items_and_questions_as_every_other_town(self):
        for geoid in SUSSEX:
            rules = app.RULESETS[geoid]
            for item_id, info in app.RULES["items"].items():
                other = rules["items"][item_id]
                self.assertEqual(info["label"], other["label"])
                self.assertEqual(info.get("question"), other.get("question"))
                self.assertEqual(list(info.get("options", {})), list(other.get("options", {})))

    def test_every_route_is_sourced_and_every_stop_has_hours_or_dates_and_an_address(self):
        for geoid in SUSSEX:
            rules = app.RULESETS[geoid]
            for info in rules["items"].values():
                for route in info["options"].values() if "options" in info else [info["route"]]:
                    self.assertTrue(route["sources"], geoid)
                    for sid in route["sources"]:
                        self.assertIn(sid, rules["sources"], geoid)
                    if route["type"] == "facility":
                        facility = rules["facilities"][route["facility"]]
                        self.assertTrue(any(facility["regular_hours"].values()) or facility.get("event_dates"),
                                        (geoid, route["facility"]))
                        self.assertIn("NJ", facility["address"], geoid)

    def test_town_stops_only_where_the_checked_record_lists_the_item(self):
        keys = {"laptop": "electronics", "plastic_bags": "plastic_bags", "textiles": "textiles", "yard_waste": "yard_waste"}
        for geoid in SUSSEX:
            rules, record = app.RULESETS[geoid], RECORDS[geoid]
            for item_id, key in keys.items():
                route = rules["items"][item_id]["route"]
                town_stop = route["type"] == "facility" and not route["facility"].startswith("scmua_")
                listed = any(any(s["regular_hours"].values()) and s.get("address") and (s.get("accepts") or {}).get(key) is True
                             for s in record["sites"])
                self.assertEqual(town_stop, listed, (record["name"], item_id))

    def test_hazardous_waste_waits_for_the_two_2027_days(self):
        for geoid in SUSSEX:
            rules = app.RULESETS[geoid]
            route = rules["items"]["household_chemicals"]["route"]
            self.assertEqual(rules["facilities"][route["facility"]]["event_dates"],
                             {"2027-06-05": [["07:00", "14:00"]], "2027-11-06": [["07:00", "14:00"]]})
            self.assertEqual(rules["items"]["paint"]["options"]["Latex or water-based"]["type"], "home")
            self.assertEqual(rules["items"]["aerosol_can"]["options"]["Empty"]["type"], "verify")
        plan = rl.build_plan(app.RULESETS[by_name("Sparta Township")], [ENTRIES[6]], today=date(2026, 12, 14))
        self.assertIn("Saturday, June 5, 2027, more than 60 days away", plan["check_first"][0]["why"])
        plan = rl.build_plan(app.RULESETS[by_name("Sparta Township")], [ENTRIES[6]], date(2026, 12, 19), today=date(2026, 12, 15))
        self.assertIn("Next published date: Sat, Jun 5, 2027, 7:00 AM–2:00 PM", app.format_plan(plan, app.RULESETS[by_name("Sparta Township")]))
        self.assertIn("; next published date: Sat, Jun 5, 2027", app.plan_text(plan, app.RULESETS[by_name("Sparta Township")]))
        plan = rl.build_plan(app.RULESETS[by_name("Sparta Township")], [ENTRIES[6]], date(2027, 6, 5), today=date(2027, 5, 20))
        self.assertEqual(plan["stops"][0]["status"]["status"], "open")

    def test_every_town_plans_every_kind_of_day(self):
        for geoid in SUSSEX:
            for day in (None, date(2027, 1, 9), date(2027, 1, 10), date(2027, 2, 15)):
                plan = rl.build_plan(app.RULESETS[geoid], ENTRIES, day, today=date(2026, 12, 14))
                self.assertEqual(placed(plan), len(ENTRIES), (geoid, day))
                app.format_plan(plan, app.RULESETS[geoid])
                app.plan_text(plan, app.RULESETS[geoid])

    def test_scmua_holiday_is_closed(self):
        plan = rl.build_plan(app.RULESETS[by_name("Walpack Township")], [{"item": "motor_oil", "text": "oil"}],
                             date(2027, 2, 15), today=date(2026, 12, 14))      # Presidents' Day, on SCMUA's 2027 list
        self.assertFalse(plan["stops"])
        self.assertTrue(plan["not_this_day"])

    def test_dropday_decisions_hold(self):
        hopatcong = app.RULESETS[by_name("Hopatcong Borough")]
        self.assertEqual(hopatcong["facilities"]["hopatcong_borough_dropoff"]["regular_hours"]["Wed"], [["09:00", "12:00"]])
        newton = app.RULESETS[by_name("Newton Town")]
        self.assertEqual(newton["items"]["cardboard_paper"]["route"]["facility"], "newton_town_dropoff")
        byram = app.RULESETS[by_name("Byram Township")]                        # "daylight hours" only: SCMUA instead
        self.assertTrue(all(f.startswith("scmua_") for f in byram["facilities"]))
        self.assertEqual(app.RULESETS[by_name("Sparta Township")]["items"]["cardboard_paper"]["route"]["type"], "home")
        self.assertEqual(app.RULESETS[by_name("Walpack Township")]["items"]["cardboard_paper"]["route"]["type"], "facility")

    def test_masthead_names_all_24(self):
        self.assertIn("all 24 Sussex County towns", app.masthead())

    def test_banner_counts_every_verified_town(self):
        band = app.hook_sign()
        self.assertIn(f"{app.coverage_count()}. Different plans.", band)
        # Statewide-only (light) places are planned but not counted: the banner counts places with local plans.
        self.assertEqual(sum(int(n.replace(",", "")) for n in __import__("re").findall(r"[\d,]+\d", app.coverage_count())), len(app.FULL))
        self.assertTrue(app.LIGHT.isdisjoint(app.FULL))
        self.assertNotIn("Two NJ towns", band)
        for name, detail in [("Sussex County", "all 24 towns"), ("Ocean County", "all 33 towns"), ("Monmouth County", "all 53 towns"),
                             ("Burlington County", "35 towns"), ("Middlesex County", f"{len(app.BY_COUNTY['Middlesex County'])} towns")]:
            self.assertIn(f"<span>{name}</span><small>{detail}</small>", band)


if __name__ == "__main__":
    unittest.main()
