"""The five item types added on 2026-12-15 (data/new_items.json, scripts/new_items.py)."""
import json
import re
import subprocess
import unittest
from datetime import date

import app
import county_plan as cp
import rules as rl

NEW = ("bottles_cans", "light_bulbs", "tires", "metal_appliances", "propane_tank")
RECORDS = json.loads((rl.DATA / "new_items.json").read_text(encoding="utf-8"))
TODAY = date(2026, 12, 15)
ALL_NEW = [{"item": "bottles_cans", "text": "cans"}, {"item": "tires", "text": "tires"},
           {"item": "light_bulbs", "detail": "Fluorescent tube", "text": "tubes"},
           {"item": "light_bulbs", "detail": "Not sure", "text": "bulbs"},
           {"item": "metal_appliances", "detail": "Fridge, freezer, AC, or dehumidifier", "text": "old fridge"},
           {"item": "metal_appliances", "detail": "Pipes, pots, tools, or other metal", "text": "pipes"},
           {"item": "propane_tank", "detail": "Grill tank (about 20 pounds)", "text": "grill tank"}]


def routes(info):
    return info["options"].items() if "options" in info else [(None, info["route"])]


def by_name(name):
    return next(r for r in app.RULESETS.values() if r["town"]["name"] == name)


class NewItemTests(unittest.TestCase):
    def test_every_town_has_every_new_item(self):
        self.assertEqual(set(RECORDS["towns"]), set(app.RULESETS))
        for rules in app.RULESETS.values():
            self.assertEqual(len(rules["items"]), 17, rules["town"]["name"])   # 16 item types + "not supported"
            for item in NEW:
                self.assertIn(item, rules["items"], rules["town"]["name"])

    def test_every_stop_and_source_exists(self):
        for rules in app.RULESETS.values():
            for item in NEW:
                for option, route in routes(rules["items"][item]):
                    for r in [route, *route.get("alternatives", [])]:
                        where = (rules["town"]["name"], item, option)
                        if r["type"] == "facility":
                            self.assertIn(r["facility"], rules["facilities"], where)
                        for s in r["sources"]:
                            self.assertIn(s, rules["sources"], where)
                        self.assertTrue(r["why"].strip(), where)

    def test_not_sure_always_asks_and_never_routes(self):
        for rules in app.RULESETS.values():
            for item in ("light_bulbs", "metal_appliances", "propane_tank"):
                self.assertEqual(rules["items"][item]["options"]["Not sure"]["type"], "verify", rules["town"]["name"])

    def test_app_wording(self):
        for rules in app.RULESETS.values():
            for item in NEW:
                for _, route in routes(rules["items"][item]):
                    self.assertNotRegex(route["why"], r"\bverified\b|\brules\b|\bnull\b|SPEC|checked file", rules["town"]["name"])

    def test_every_town_plans_the_new_items(self):
        for rules in app.RULESETS.values():
            for day in (None, date(2026, 12, 19), date(2026, 12, 25)):
                plan = rl.build_plan(rules, ALL_NEW, day, today=TODAY)
                placed = (sum(len(s["items"]) for s in plan["stops"]) + len(plan["home"]) + len(plan["check_first"])
                          + sum(len(s["items"]) for s in plan["not_this_day"]))
                self.assertEqual(placed, len(ALL_NEW), (rules["town"]["name"], day))
                app.format_plan(plan, rules)

    def test_records_use_known_modes_and_sites(self):
        modes = {"curbside", "pickup", "dropoff", "trash", "county", "elsewhere", "ask"}
        for geoid, kinds in RECORDS["towns"].items():
            self.assertEqual(len(kinds), 8, geoid)
            for kind, rec in kinds.items():
                self.assertIn(rec["mode"], modes, (geoid, kind))
                self.assertEqual(rec["site"] is not None, rec["mode"] == "dropoff", (geoid, kind))
                if rec["url"]:
                    self.assertRegex(rec["url"], r"^https?://", (geoid, kind))   # a few towns' official sites are http only

    def test_chesterfield(self):
        rules = app.RULES
        self.assertEqual(rules["items"]["bottles_cans"]["route"]["type"], "home")
        tube = rules["items"]["light_bulbs"]["options"]["Fluorescent tube"]
        self.assertEqual(tube["facility"], "county_hhw")
        self.assertEqual(rules["items"]["tires"]["route"]["facility"], "county_complex")
        self.assertIn("22000 Burlington-Columbus Rd", rules["facilities"]["county_complex"]["address"])
        self.assertEqual(rules["items"]["metal_appliances"]["options"]["Pipes, pots, tools, or other metal"]["facility"],
                         "chesterfield_depot")

    def test_county_complex_is_closed_on_christmas(self):
        plan = rl.build_plan(app.RULES, [{"item": "tires", "text": "tires"}], date(2026, 12, 25), today=TODAY)
        self.assertFalse(plan["stops"])

    def test_old_bridge_only_uses_what_its_page_said(self):
        rules = by_name("Old Bridge Township")
        self.assertEqual(rules["items"]["tires"]["route"]["type"], "verify")
        self.assertEqual(rules["items"]["metal_appliances"]["options"]["Washer, dryer, stove, or dishwasher"]["facility"],
                         "old_bridge_rc")

    def test_towns_that_plan_no_stop_at_their_yard_still_plan_none(self):
        for name in ("Highlands Borough", "Lake Como Borough"):
            rules = by_name(name)
            self.assertTrue(all(f.startswith("county_") for f in rules["facilities"]), name)
            why = rules["items"]["metal_appliances"]["options"]["Pipes, pots, tools, or other metal"]["why"]
            self.assertIn("couldn't confirm", why)

    def test_county_level_plan_doesnt_call_new_items_hazardous_waste_questions(self):
        for item in NEW:
            self.assertEqual(cp.keys_for(item, None), [])
        program = {"accepts": {}, "accept_notes": {}, "kind": "facility", "sites": []}
        route = cp._route("tires", None, program, "Burlington County", [], [])
        self.assertEqual(route["type"], "verify")
        self.assertIn("town by town", route["why"])
        self.assertNotRegex(route["why"], "hazardous waste item")


class DemoPlansUnchanged(unittest.TestCase):
    """The demo towns' older items go to the same stops as in the last commit (skipped outside a git checkout)."""
    OLD = [{"item": "laptop", "text": "laptop"}, {"item": "paint", "detail": "Latex or water-based", "text": "paint"},
           {"item": "plastic_bags", "text": "bags"}, {"item": "motor_oil", "text": "oil"},
           {"item": "battery", "detail": "Car, truck, or other lead-acid", "text": "car battery"},
           {"item": "textiles", "text": "clothes"}, {"item": "yard_waste", "text": "branches"}]

    def same_as_last_commit(self, name):
        rules = by_name(name)
        path = next(p for g, p in app.pl.STATEWIDE["verified_towns"].items() if app.RULESETS[g] is rules)
        try:
            old = json.loads(subprocess.run(["git", "show", f"HEAD:data/{path}"], capture_output=True, text=True,
                                            check=True, cwd=rl.DATA.parent).stdout)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("no git history here")
        where = lambda r, plan: sorted((s["facility"]["name"] if isinstance(s["facility"], dict) else s["facility"],
                                        sorted(i["text"] for i in s["items"])) for s in plan["stops"])
        for day in (None, date(2026, 12, 19)):
            self.assertEqual(where(rules, rl.build_plan(rules, self.OLD, day, today=TODAY)),
                             where(old, rl.build_plan(old, self.OLD, day, today=TODAY)), (name, day))

    def test_chesterfield(self):
        self.same_as_last_commit("Chesterfield Township")

    def test_toms_river(self):
        self.same_as_last_commit("Toms River Township")


if __name__ == "__main__":
    unittest.main()
