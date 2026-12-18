"""Sanity checks for every town built by scripts/build_county_rules.py (the counties added on 2026-12-15).

Each county gets the same checks: every town's file is complete and points only at real stops and sources, every stop
can be planned (weekly hours or a posted future date), nothing is dated in the past, and a full trip with every item
plans without errors on a weekday and a Saturday.
"""
import csv
import json
import re
import unittest
from datetime import date
from pathlib import Path

import app
import places as pl
import rules as rl

DATA = Path(__file__).resolve().parent.parent / "data"
STATEWIDE = json.loads((DATA / "nj" / "statewide.json").read_text(encoding="utf-8"))
OLD = {"burlington", "ocean", "sussex", "monmouth"}
FOLDERS = sorted({f.split("/")[0] for f in STATEWIDE["verified_towns"].values() if "/" in f} - OLD)
TOWNS_CSV = list(csv.DictReader((DATA / "nj" / "towns.csv").open(encoding="utf-8")))
TODAY = "2026-12-15"
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def routes(info):
    for opt, r in (info["options"].items() if "options" in info else [(None, info["route"])]):
        yield opt, r
        for alt in r.get("alternatives", []):
            yield opt, alt


def built(folder):
    return {g: rl.load(DATA / f) for g, f in STATEWIDE["verified_towns"].items() if f.startswith(f"{folder}/")}


class CountyTests(unittest.TestCase):
    def test_there_are_new_counties(self):
        self.assertTrue(FOLDERS)

    def test_county_inputs_name_a_real_county(self):
        for folder in FOLDERS:
            county = json.loads((DATA / folder / "county.json").read_text(encoding="utf-8"))
            if county.get("state", "NJ") == "NJ":
                self.assertIn(county["county"], {r["county"] for r in TOWNS_CSV}, folder)
            else:                                   # a state layer names its state; a county layer, one of its counties
                counties = {row["county"].rsplit(", ", 1)[0] for row in pl.TOWNS.values() if row["state"] == county["state"]}
                self.assertIn(county["county"], counties | {pl.STATE_NAMES[county["state"]]}, folder)
            for sid, src in county["sources"].items():
                self.assertTrue(src["url"].startswith("http"), (folder, sid))

    def test_every_town_file_is_complete_and_consistent(self):
        for folder in FOLDERS:
            layer = json.loads((DATA / folder / "county.json").read_text(encoding="utf-8"))
            for geoid, r in built(folder).items():
                where = (folder, r["town"]["name"])
                self.assertEqual(r["town"]["county"], pl.TOWNS[geoid]["county"], where)
                if layer.get("state", "NJ") == "NJ":
                    self.assertEqual(r["town"]["county"], layer["county"], where)
                else:
                    self.assertEqual(pl.state_of(geoid), layer["state"], where)
                self.assertEqual(set(r["items"]), set(app.RULES["items"]), where)
                for sid, src in r["sources"].items():
                    self.assertTrue(src["url"].startswith("http"), (*where, sid))
                    self.assertRegex(src["last_checked"], r"^\d{4}-\d{2}-\d{2}$")
                for item, info in r["items"].items():
                    if "options" in info:
                        self.assertEqual(list(info["options"]), list(app.RULES["items"][item]["options"]), (*where, item))
                    for opt, rt in routes(info):
                        self.assertIn(rt["type"], {"facility", "home", "verify", "none"}, (*where, item, opt))
                        self.assertTrue(rt["why"].strip(), (*where, item, opt))
                        for s in rt["sources"]:
                            self.assertIn(s, r["sources"], (*where, item, opt))
                        if rt["type"] == "facility":
                            self.assertIn(rt["facility"], r["facilities"], (*where, item, opt))

    def test_every_stop_can_be_planned_and_nothing_is_in_the_past(self):
        for folder in FOLDERS:
            for geoid, r in built(folder).items():
                for fid, f in r["facilities"].items():
                    where = (folder, r["town"]["name"], fid)
                    self.assertTrue(f["address"], where)
                    self.assertTrue(f["sources"], where)
                    self.assertTrue(any(f["regular_hours"].values()) or f.get("event_dates"), where)
                    for day, iv in list(f["regular_hours"].items()) + [("Mon", v) for v in (f.get("event_dates") or {}).values()]:
                        for start, end in iv:
                            self.assertRegex(start, HHMM, where)
                            self.assertRegex(end, HHMM, where)
                            self.assertLess(start, end, where)
                    for d in list(f.get("closures") or []) + list(f.get("event_dates") or {}):
                        self.assertGreater(d, TODAY, where)
                    self.assertTrue(f["eligibility"], where)

    def test_a_trip_with_every_item_plans_on_a_weekday_and_a_saturday(self):
        everything = [{"text": "", "item": item, "detail": (list(info["options"])[0] if "options" in info else None)}
                      for item, info in app.RULES["items"].items()]
        for folder in FOLDERS:
            for geoid, r in built(folder).items():
                for day in (date(2027, 1, 13), date(2027, 1, 16)):
                    plan = rl.build_plan(r, everything, day, today=date(2026, 12, 15))
                    placed = sum(len(s["items"]) for s in plan["stops"])
                    self.assertLessEqual(placed, len(everything), (folder, r["town"]["name"]))
                    for stop in plan["stops"]:
                        self.assertNotEqual(rl.visit_status(r, stop["facility_id"], day)["status"], "closed",
                                            (folder, r["town"]["name"], stop["facility_id"], day))


def town_named(name, county):
    g = next(r["geoid"] for r in TOWNS_CSV if r["town"] == name and r["county"] == county)
    return app.RULESETS[g]


class CountyBuilderTests(unittest.TestCase):
    def test_moving_county_event_names_the_right_site_each_day(self):
        """Camden County's hazardous waste days move between four sites: each date must plan its own address."""
        r = town_named("Gloucester township", "Camden County")
        today = date(2026, 12, 15)
        want = {date(2027, 3, 20): "1 Perina Boulevard", date(2027, 4, 17): "9600 N. River Road",
                date(2027, 5, 15): "Atco and Raritan", date(2027, 6, 5): "2311 Egg Harbor Road"}
        for day, address in want.items():
            plan = rl.build_plan(r, [{"item": "paint", "detail": "Oil-based"}], day, today=today)
            self.assertEqual(len(plan["stops"]), 1, day)
            self.assertIn(address, r["facilities"][plan["stops"][0]["facility_id"]]["address"], day)
        off = rl.build_plan(r, [{"item": "paint", "detail": "Oil-based"}], date(2027, 3, 27), today=today)
        self.assertFalse(off["stops"])                         # no event that day: nothing is planned

    def test_audit_fixes_take_the_stop_away(self):
        import sys
        sys.path.insert(0, str(DATA.parent / "scripts"))
        import build_county_rules as b
        r = town_named("Gloucester township", "Camden County")
        fid = r["items"]["motor_oil"]["route"]["facility"]
        fixed = b.apply_fixes(json.loads(json.dumps(r)), [{"facility": fid, "action": "verify_item", "items": ["motor_oil"],
                                                          "why": "Call the town first."}])
        self.assertNotEqual(fixed["items"]["motor_oil"]["route"].get("facility"), fid)
        self.assertTrue(fixed["items"]["motor_oil"]["route"]["facility"].startswith("camden_hhw_events"))  # the county stop stays
        gone = b.apply_fixes(json.loads(json.dumps(r)), [{"facility": fid, "action": "drop_site_hours", "items": [],
                                                         "why": "Call the town first."}])
        self.assertEqual(gone["facilities"].get(fid, {}).get("regular_hours", {}), {})   # emptied, or gone if nothing uses it
        for item, info in gone["items"].items():
            for _, route in routes(info):
                if not route.get("backup"):
                    self.assertNotEqual(route.get("facility"), fid, item)

    def test_fixes_files_point_at_real_towns_and_sites(self):
        for folder in FOLDERS:
            path = DATA / folder / "fixes.json"
            if not path.exists():
                continue
            towns = built(folder)
            for fx in json.loads(path.read_text(encoding="utf-8"))["fixes"]:
                if fx["geoid"] == "*":   # a county-layer fix: the site is the layer's own
                    layer = json.loads((DATA / folder / "county.json").read_text(encoding="utf-8"))
                    self.assertIn(fx["facility"], layer["facilities"], (folder, fx))
                    continue
                self.assertIn(fx["geoid"], towns, (folder, fx))
                if fx["action"] != "drop_site_hours":   # a site left with no hours and no stops is dropped from the plan
                    self.assertIn(fx["facility"], towns[fx["geoid"]]["facilities"], (folder, fx))
                self.assertNotRegex(fx["why"], r"\bverified\b|\brules\b|\bnull\b", (folder, fx))


if __name__ == "__main__":
    unittest.main()
