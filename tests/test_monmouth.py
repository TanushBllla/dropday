"""The Monmouth County towns built from the county's 2026 guide and each town's own pages (scripts/build_monmouth_rules.py)."""
import json
import re
import unittest
from datetime import date

import app
import places as pl
import rules as rl

MONMOUTH = {g for g, row in pl.TOWNS.items() if row["county"] == "Monmouth County"}
RECORDS = {t["geoid"]: t for t in json.loads((rl.DATA / "monmouth" / "towns.json").read_text(encoding="utf-8"))["towns"]}
ENTRIES = [{"item": "laptop", "text": "laptop"}, {"item": "yard_waste", "text": "branches"},
           {"item": "paint", "detail": "Oil-based", "text": "paint"}, {"item": "plastic_bags", "text": "bags"},
           {"item": "battery", "detail": "Car, truck, or other lead-acid", "text": "car battery"},
           {"item": "textiles", "text": "old clothes"}, {"item": "household_chemicals", "text": "pool chlorine"}]
TODAY = date(2026, 12, 15)


def by_name(name):
    return app.RULESETS[next(g for g in MONMOUTH if app.RULESETS[g]["town"]["name"] == name)]


def routes(rules):
    for info in rules["items"].values():
        yield from info["options"].values() if "options" in info else [info["route"]]


class MonmouthTownTests(unittest.TestCase):
    def test_all_53_towns_have_rules(self):
        self.assertEqual(len(MONMOUTH), 53)
        self.assertEqual(MONMOUTH, set(RECORDS))
        self.assertTrue(MONMOUTH <= set(app.RULESETS))
        self.assertIn("all 53 Monmouth County towns", app.masthead())

    def test_same_items_and_questions_as_every_other_town(self):
        for geoid in MONMOUTH:
            for item_id, info in app.RULES["items"].items():
                other = app.RULESETS[geoid]["items"][item_id]
                self.assertEqual((info["label"], info.get("question"), list(info.get("options", {}))),
                                 (other["label"], other.get("question"), list(other.get("options", {}))))

    def test_every_route_is_sourced_and_every_stop_has_weekly_hours_and_an_address(self):
        for geoid in MONMOUTH:
            rules = app.RULESETS[geoid]
            for route in routes(rules):
                self.assertTrue(route["sources"], geoid)
                self.assertFalse(set(route["sources"]) - set(rules["sources"]), geoid)
                self.assertNotIn("verified", route["why"], geoid)
                if route["type"] == "facility":
                    facility = rules["facilities"][route["facility"]]
                    self.assertTrue(any(facility["regular_hours"].values()), geoid)
                    self.assertIn("NJ", facility["address"], geoid)

    def test_town_stops_only_where_the_checked_record_lists_the_item(self):
        keys = {"laptop": "electronics", "electronics": "electronics", "plastic_bags": "plastic_bags", "textiles": "textiles",
                "yard_waste": "yard_waste", "motor_oil": "motor_oil"}
        for geoid in MONMOUTH:
            for item_id, key in keys.items():
                route = app.RULESETS[geoid]["items"][item_id]["route"]
                town_stop = route["type"] == "facility" and not route["facility"].startswith("county_")
                listed = any(s["regular_hours"] and s.get("address") and (s.get("accepts") or {}).get(key) is True
                             for s in RECORDS[geoid]["sites"])
                self.assertEqual(town_stop, listed, (RECORDS[geoid]["name"], item_id))

    def test_latex_paint_and_alkaline_batteries_stay_home(self):
        for geoid in MONMOUTH:
            items = app.RULESETS[geoid]["items"]
            self.assertEqual(items["paint"]["options"]["Latex or water-based"]["type"], "home")
            self.assertEqual(items["paint"]["options"]["Oil-based"]["facility"], "county_hhw")
            self.assertEqual(items["battery"]["options"]["Alkaline (AA, AAA, C, D)"]["type"], "home")

    def test_one_kind_of_yard_waste_is_named(self):
        self.assertIn("takes brush. No leaves", by_name("Belmar Borough")["items"]["yard_waste"]["route"]["why"])
        self.assertIn("takes leaves.", by_name("Manasquan Borough")["items"]["yard_waste"]["route"]["why"])

    def test_closed_or_unclear_town_yards_are_not_planned(self):
        for name in ("Eatontown Borough", "Farmingdale Borough", "Highlands Borough", "Lake Como Borough", "Monmouth Beach Borough",
                     "Spring Lake Heights Borough"):
            self.assertTrue(all(f.startswith("county_") for f in by_name(name)["facilities"]), name)

    def test_county_sites_on_christmas_and_on_a_normal_day(self):
        rules = by_name("Deal Borough")
        items = [{"item": "motor_oil", "text": "oil"}, {"item": "laptop", "text": "laptop"}]
        self.assertFalse(rl.build_plan(rules, items, date(2026, 12, 25), today=TODAY)["stops"])
        html = app.format_plan(rl.build_plan(rules, items, date(2026, 12, 18), today=TODAY), rules)
        self.assertIn("3211 Shafto Road", html)
        self.assertIn("6000 Asbury Ave", html)
        self.assertIn("hasn't checked this site's holiday closures", html)   # "all Major Holidays" isn't a list of dates

    def test_every_town_plans_every_kind_of_day(self):
        for geoid in MONMOUTH:
            for day in (None, date(2026, 12, 24), date(2027, 1, 1), date(2027, 1, 9), date(2027, 1, 10), date(2027, 1, 18)):
                plan = rl.build_plan(app.RULESETS[geoid], ENTRIES, day, today=TODAY)
                placed = (sum(len(s["items"]) for s in plan["stops"]) + len(plan["home"]) + len(plan["check_first"])
                          + sum(len(s["items"]) for s in plan["not_this_day"]))
                self.assertEqual(placed, len(ENTRIES), (geoid, day))
                app.format_plan(plan, app.RULESETS[geoid])
                app.plan_text(plan, app.RULESETS[geoid])


class RecheckTests(unittest.TestCase):
    """Facts corrected by the 2026-12-15 re-check of the counties that were already covered."""

    def facility(self, county, town, fid):
        rules = next(app.RULESETS[g] for g in app.BY_COUNTY[county] if app.RULESETS[g]["town"]["name"] == town)
        return rules, rules["facilities"][fid]

    def test_published_closures_and_lunch_breaks(self):
        rules, _ = self.facility("Burlington County", "Mount Laurel Township", "mount_laurel_township_dropoff")
        self.assertEqual(rl.visit_status(rules, "mount_laurel_township_dropoff", date(2026, 12, 28))["status"], "closed")
        _, f = self.facility("Burlington County", "Willingboro Township", "willingboro_township_dropoff")
        self.assertEqual(f["regular_hours"]["Sat"], [["07:30", "11:30"], ["12:30", "14:30"]])

    def test_towns_that_close_on_holidays_are_closed_on_christmas(self):
        for geoid, rules in app.RULESETS.items():
            for fid, f in rules["facilities"].items():
                says = " ".join(f.get("schedule_notes") or [])
                if re.search(r"(?<!may be )closed (on )?(all )?(observed |municipal |government )?holidays|holidays closed|\(except holidays", says, re.I):
                    for day in (date(2026, 12, 25), date(2027, 1, 1)):
                        self.assertEqual(rl.visit_status(rules, fid, day)["status"], "closed", (rules["town"]["name"], fid, day))

    def test_items_the_towns_own_page_adds(self):
        for town, item in (("Evesham Township", "textiles"), ("Evesham Township", "yard_waste"), ("Florence Township", "plastic_bags"),
                           ("Maple Shade Township", "yard_waste"), ("Riverton Borough", "textiles")):
            rules = next(app.RULESETS[g] for g in app.BURLINGTON if app.RULESETS[g]["town"]["name"] == town)
            route = rules["items"][item]["route"]
            self.assertEqual(route["type"], "facility", (town, item))
            self.assertTrue(any(s.endswith("_website") for s in route["sources"]), (town, item))

    def plan(self, town, items, day):
        rules = next(r for r in app.RULESETS.values() if r["town"]["name"] == town)
        plan = rl.build_plan(rules, [{"item": i, "text": i, "detail": d} for i, d in items], day, today=date(2026, 12, 15))
        return plan, app.format_plan(plan, rules), app.plan_text(plan, rules)

    def test_odd_saturdays_and_short_days_say_what_they_are(self):
        _, html, text = self.plan("Union Beach Borough", [("motor_oil", None)], date(2026, 12, 20))
        self.assertIn("Stop 1", self.plan("Union Beach Borough", [("motor_oil", None)], date(2026, 12, 19))[1])  # county open instead
        rules = next(r for r in app.RULESETS.values() if r["town"]["name"] == "Union Beach Borough")
        self.assertIn("1st and 3rd Saturdays", rl.visit_status(rules, "union_beach_borough_dropoff", date(2026, 12, 19))["reason"])
        _, html, text = self.plan("Evesham Township", [("laptop", None)], date(2026, 12, 18))
        for out in (html, text):
            self.assertIn("short day: closes at noon", out)
            self.assertNotIn("published closure", out)

    def test_county_site_steps_in_when_the_town_is_closed(self):
        plan, _, _ = self.plan("Plumsted Township", [("laptop", None), ("motor_oil", None)], date(2026, 12, 18))
        self.assertEqual((len(plan["stops"]), plan["not_this_day"]), (1, []))

    def test_holiday_headline_says_call_first(self):
        _, html, text = self.plan("Bay Head Borough", [("motor_oil", None), ("textiles", None)], date(2027, 1, 18))
        for out in (html, text):
            self.assertIn("is a holiday, so call first", out)
            self.assertNotIn("stops are open", out)

    def test_no_working_notes_on_the_page(self):
        for rules in app.RULESETS.values():
            for f in rules["facilities"].values():
                for note in f["schedule_notes"]:
                    self.assertNotRegex(note, r"regular_hours|closures is (true|false)|curl|are false|null", rules["town"]["name"])

    def test_a_closure_list_that_has_run_out_is_not_called_checked(self):
        for rules in app.RULESETS.values():
            for fid, f in rules["facilities"].items():
                if f.get("closures_checked") and fid.endswith("_dropoff"):
                    self.assertTrue(any(d >= "2026-12-15" for d in f["closures"]), (rules["town"]["name"], fid))

    def test_leaves_or_brush_the_town_refuses_go_to_the_county(self):
        for town in ("Long Beach Township", "Berkeley Township", "Tuckerton Borough"):
            rules = next(app.RULESETS[g] for g in app.BY_COUNTY["Ocean County"] if app.RULESETS[g]["town"]["name"] == town)
            self.assertTrue(rules["items"]["yard_waste"]["route"]["facility"].startswith("county_"), town)


if __name__ == "__main__":
    unittest.main()
