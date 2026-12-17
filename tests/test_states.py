"""Towns outside New Jersey (added 2026-12-15): the lookup, the state directory, and the plans built from a state layer."""
import json
import unittest
from datetime import date
from pathlib import Path

import app
import places as pl
import rules as rl

DATA = Path(__file__).resolve().parent.parent / "data"
WARWICK, SMITHFIELD = "4400374300", "4400766200"


class LookupTests(unittest.TestCase):
    def test_state_hint_and_zip_find_the_right_town(self):
        self.assertEqual(pl.search("Warwick, RI")["candidates"], [WARWICK])
        self.assertEqual(pl.search("02886")["candidates"], [WARWICK])

    def test_same_name_in_two_states_asks(self):
        found = pl.search("Dover")
        self.assertEqual(found["status"], "ambiguous")
        self.assertLessEqual({"NJ", "DE"}, {pl.state_of(g) for g in found["candidates"]})

    def test_new_is_part_of_a_name(self):
        canaan = pl.search("New Canaan")["candidates"]
        self.assertEqual([pl.town_name(g) for g in canaan], ["New Canaan"])
        self.assertEqual(pl.search("Chesterfield Twp, NJ")["status"], "found")
        self.assertEqual(pl.search("Paramus, New Jersey")["status"], "found")

    def test_a_city_and_town_with_one_name_stay_apart(self):
        barre = [pl.town_name(g) for g in pl.search("Barre, VT")["candidates"]]
        self.assertEqual(sorted(barre), ["Barre City", "Barre Town"])
        agawam = next(g for g, row in pl.TOWNS.items() if row["town"] == "Agawam Town city")
        self.assertEqual(pl.town_name(agawam), "Agawam")

    def test_display_names(self):
        self.assertEqual(pl.town_name(WARWICK), "Warwick")
        dover = next(g for g in pl.search("Dover")["candidates"] if pl.state_of(g) == "DE")
        self.assertEqual(pl.town_name(dover), "Dover area")
        self.assertTrue(pl.is_area(dover))
        self.assertFalse(pl.is_area(WARWICK))

    def test_only_states_with_an_official_directory_are_loaded(self):
        states = json.loads((DATA / "us" / "states.json").read_text(encoding="utf-8"))["states"]
        self.assertEqual({row["state"] for row in pl.TOWNS.values()}, set(states) | {"NJ"})
        for st, info in states.items():
            self.assertTrue(info["directory"]["url"].startswith("http"), st)


class PlanTests(unittest.TestCase):
    def plan(self, geoid, items, day):
        r = json.loads((DATA / pl.STATEWIDE["verified_towns"][geoid]).read_text(encoding="utf-8"))
        p = rl.build_plan(r, [{"item": i, "detail": None} for i in items], day, date(2026, 12, 15))
        return r, [r["facilities"][s["facility_id"]]["name"] for s in p["stops"]]

    def test_region_and_address_name_the_state(self):
        r, stops = self.plan(WARWICK, ["electronics"], date(2026, 12, 18))
        self.assertEqual(r["region"], "Warwick, Kent County, RI")
        self.assertTrue(all(", RI" in f["address"] for f in r["facilities"].values()), [f["address"] for f in r["facilities"].values()])
        self.assertNotIn("Recycle Coach", r["fallback_contact"])

    def test_delaware_areas_use_their_own_countys_sites(self):
        for geoid in (g for g, row in pl.TOWNS.items() if row["state"] == "DE"):
            r = json.loads((DATA / "de" / f"{geoid}.json").read_text(encoding="utf-8"))
            county = r["town"]["county"]
            if county.startswith("New Castle"):
                continue
            # a Kent or Sussex resident is never sent to the New Castle sites for electronics
            self.assertNotIn(r["items"]["electronics"]["route"]["facility"], {"de_drc", "de_newark"}, r["town"]["name"])

    def areas(self, folder):
        return {json.loads(f.read_text(encoding="utf-8"))["town"]["name"]: json.loads(f.read_text(encoding="utf-8"))
                for f in (DATA / folder).glob("[0-9]*.json")}

    def test_islands_use_their_own_sites(self):
        maui = self.areas("hi_maui_county")
        rech = lambda name: maui[name]["items"]["battery"]["options"]["Rechargeable (phone, laptop, tool)"] \
            if "Rechargeable (phone, laptop, tool)" in maui[name]["items"]["battery"]["options"] else \
            next(v for k, v in maui[name]["items"]["battery"]["options"].items() if k.startswith("Rechargeable"))
        self.assertEqual(rech("West Molokai area")["facility"], "naiwa_molokai")
        self.assertEqual(rech("Lanai area")["type"], "verify")          # the Kahului site is on another island
        self.assertEqual(rech("Kahului area")["facility"], "home_depot_kahului")

    def test_east_hawaii_isnt_sent_to_kona_for_yard_waste(self):
        big = self.areas("hi_hawaii_county")
        self.assertEqual(big["Hilo area"]["items"]["yard_waste"]["route"]["type"], "verify")
        self.assertEqual(big["North Kona area"]["items"]["yard_waste"]["route"]["facility"], "hi_kealakehe_ts")
        self.assertEqual(big["Hilo area"]["items"]["electronics"]["route"]["facility"], "hi_mrks_hilo")

    def test_unreadable_county_layers_are_not_built(self):
        for folder in ("md_baltimore_county", "md_charles_county", "md_prince_george_s_county"):
            self.assertFalse(list((DATA / folder).glob("[0-9]*.json")), folder)

    def test_audit_fix_applied(self):
        r = json.loads((DATA / "ri" / f"{SMITHFIELD}.json").read_text(encoding="utf-8"))
        self.assertEqual(r["items"]["propane_tank"]["options"]["Grill tank (about 20 pounds)"]["type"], "verify")


class PageTests(unittest.TestCase):
    def test_statewide_only_places_say_so_and_plan_no_stop(self):
        """A place planned from a statewide (light) layer is never shown as ready for a full local trip."""
        g = next(g for g in app.LIGHT if pl.state_of(g) == "TX")
        self.assertIn("Statewide guidance", app.town_status(g))
        self.assertNotIn("Ready to plan", app.town_status(g))
        rules = app.RULESETS[g]
        plan = rl.build_plan(rules, [{"item": "electronics"}], date(2027, 1, 9), today=date(2026, 12, 17))
        self.assertFalse(plan["stops"])
        self.assertIn("Statewide guidance only", app.summary_block(plan, rules))
        self.assertIn("Ready to plan", app.town_status(app.CHESTERFIELD))

    def test_masthead_counts_towns_and_areas(self):
        self.assertIn("areas", app.coverage_count())
        self.assertIn("Rhode Island", app.hook_sign())

    def test_uncovered_page_says_where_to_look(self):
        # With every state in the lookup the box says "the US" instead of listing 50 names.
        self.assertEqual(app.WHERE, "the US")
        self.assertLess(len(app.WHERE), 40)


if __name__ == "__main__":
    unittest.main()
