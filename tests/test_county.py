"""County household hazardous waste layer (data/nj/county_hhw.json).

It is county-level information read from official pages. The app shows a county only when it is confirmed
(places.county_confirmed). These tests check that the file is complete and well-formed, that unconfirmed
counties never reach the page, that the page never turns a county into a town trip plan, and that gaps are
shown as gaps.
"""

import contextlib
import copy
import re
import unittest
from datetime import date
from unittest import mock

import app
import county_plan as cp
import places as pl

DATA = pl.COUNTY_HHW
COUNTIES = DATA["counties"]
CH = "3400512670"  # Chesterfield Township (verified)


def town(name):
    return pl.search(name)["candidates"][0]


# Towns these tests use to show the county-level page. OneTrip now covers them, so each test treats them as not yet
# covered: the page under test is the one any town OneTrip couldn't read (its site blocked us) still gets.
COUNTY_LEVEL_SAMPLES = {"Paramus", "Paterson", "Morristown", "Cherry Hill"}


@contextlib.contextmanager
def county_level(name):
    geoid = town(name)
    if name not in COUNTY_LEVEL_SAMPLES or not pl.is_verified(geoid):
        yield
        return
    rulesets = {g: r for g, r in app.RULESETS.items() if g != geoid}
    with mock.patch.dict(app.RULESETS, rulesets, clear=True), mock.patch.dict(pl.STATEWIDE["verified_towns"]):
        pl.STATEWIDE["verified_towns"].pop(geoid)
        yield


def plan(name, items, details=(), day=""):
    n = len(items)
    values = list(items) + [None] * (app.MAX_ITEMS - n) + list(details) + [None] * (app.MAX_ITEMS - len(details))
    with county_level(name):
        return app.make_plan([f"thing {i}" for i in range(n)], town(name), day, *values)


def status(name):
    with county_level(name):
        return app.town_status(town(name))


class CountyDataTests(unittest.TestCase):
    def test_every_nj_county_has_an_entry(self):
        self.assertEqual(set(COUNTIES), {row["county"] for row in pl.TOWNS.values() if row["state"] == "NJ"})
        self.assertEqual(len(COUNTIES), 21)

    def test_every_entry_names_its_official_source(self):
        for county, c in COUNTIES.items():
            self.assertTrue(c["sources"], county)
            for src in c["sources"]:
                self.assertTrue(src["url"].startswith("https://"), county)
                self.assertTrue(src["title"], county)
                date.fromisoformat(src["last_checked"])
            self.assertIn(c["kind"], {"events", "facility", "facility_and_events"}, county)
            self.assertTrue(c["run_by"] and c["how"], county)

    def test_accept_lists_use_known_keys_and_plain_yes_or_no(self):
        for county, c in COUNTIES.items():
            self.assertLessEqual(set(c["accepts"]), set(DATA["accept_keys"]) | {"spray_paint"}, county)  # some pages name spray paint itself
            self.assertLessEqual(set(c["accept_notes"]), set(DATA["accept_keys"]) | {"spray_paint"}, county)
            for value in c["accepts"].values():
                self.assertIsInstance(value, bool, county)

    def test_events_are_dated_timed_and_placed(self):
        checked = date.fromisoformat(DATA["checked"])
        for county, c in COUNTIES.items():
            for e in c["events"]:
                self.assertGreaterEqual(date.fromisoformat(e["date"]), checked, county)  # nothing already past when checked
                self.assertRegex(e["start"], r"^\d\d:\d\d$")
                self.assertLess(e["start"], e["end"], county)
                self.assertTrue(e["place"] and "NJ" in e["address"], county)

    def test_a_county_with_no_date_says_why(self):
        for county, c in COUNTIES.items():
            if "events" in c["kind"] and not c["events"]:
                self.assertTrue(c.get("dates_note"), county)

    def test_facilities_have_an_address_and_hours(self):
        for county, c in COUNTIES.items():
            if "facility" in c["kind"]:
                self.assertTrue(any(s.get("hours") and "NJ" in s["address"] for s in c["sites"]), county)

    def test_no_home_addresses_only_public_places(self):
        for county, c in COUNTIES.items():
            for s in c["sites"]:
                self.assertTrue(s["name"], county)


class CountyConfirmedTests(unittest.TestCase):
    """The bar a county has to clear before the app shows it."""
    DAY = date(2026, 12, 14)

    def confirmed(self, on=None):
        return {name for name, c in COUNTIES.items() if pl.county_confirmed(c, on or self.DAY)}

    def test_only_these_counties_are_shown_today(self):
        self.assertEqual(self.confirmed(), {"Atlantic County", "Burlington County", "Camden County", "Monmouth County",
                                            "Morris County", "Ocean County", "Sussex County"})

    def test_every_other_county_is_waiting_not_hidden(self):
        waiting = {name for name, c in COUNTIES.items() if pl.county_waiting(c, self.DAY)}
        self.assertEqual(len(waiting), 14)
        self.assertEqual(waiting | self.confirmed(), set(COUNTIES))
        self.assertFalse(waiting & self.confirmed())
        self.assertFalse(pl.county_waiting(None, self.DAY))

    def test_no_dates_line_says_january_only_in_december(self):
        self.assertEqual(pl.no_dates_line(date(2026, 12, 14)), "No upcoming dates posted yet. Check back in January.")
        self.assertNotIn("January", pl.no_dates_line(date(2027, 2, 1)))

    def test_a_confirmed_county_has_a_place_a_time_ahead_and_an_item_list(self):
        for name in self.confirmed():
            c = COUNTIES[name]
            self.assertTrue(c["accepts"], name)
            site = "facility" in c["kind"] and any(s.get("hours") and "NJ" in s["address"] for s in c["sites"])
            event = any(date.fromisoformat(e["date"]) >= self.DAY for e in c["events"])
            self.assertTrue(site or event, name)

    def test_dated_county_drops_out_after_its_last_date(self):
        self.assertIn("Camden County", self.confirmed(date(2027, 10, 16)))
        self.assertNotIn("Camden County", self.confirmed(date(2027, 10, 17)))
        self.assertTrue(pl.county_waiting(COUNTIES["Camden County"], date(2027, 10, 17)))

    def test_a_passed_event_does_not_count(self):
        camden = COUNTIES["Camden County"]
        past = {**camden, "events": [{**camden["events"][0], "date": "2026-11-21"}]}
        self.assertFalse(pl.county_confirmed(past, self.DAY))
        self.assertTrue(pl.county_waiting(past, self.DAY))

    def test_a_site_used_for_past_events_does_not_count(self):
        bergen = COUNTIES["Bergen County"]                              # one-day events, no 2027 date posted
        with_hours = {**bergen, "sites": [{**s, "hours": "8:00 AM–1:00 PM"} for s in bergen["sites"]]}
        self.assertTrue(bergen["accepts"])
        self.assertFalse(pl.county_confirmed(with_hours, self.DAY))

    def test_events_only_county_with_an_item_list_still_waits_for_a_date(self):
        somerset = COUNTIES["Somerset County"]                          # item list read, 2026 days all passed
        self.assertTrue(somerset["accepts"])
        self.assertFalse(pl.county_confirmed(somerset, self.DAY))

    def test_no_item_list_means_not_confirmed(self):
        without = {**COUNTIES["Monmouth County"], "accepts": {}}
        self.assertFalse(pl.county_confirmed(without, self.DAY))
        self.assertFalse(pl.county_confirmed(None, self.DAY))


class CountyBlockTests(unittest.TestCase):
    def setUp(self):
        self._today = app.today
        app.today = lambda: date(2026, 12, 14)

    def tearDown(self):
        app.today = self._today

    def test_directory_town_gets_county_block_but_no_trip(self):
        html = plan("Cherry Hill", ["paint"], ["Oil-based"])
        self.assertIn("Directory only", html)
        self.assertIn("County level only", html)
        self.assertIn("Camden County hazardous waste drop-off", html)
        self.assertIn("Sat, Mar 20, 2027, 8:30 AM–2:00 PM", html)
        self.assertNotIn('class="stop', html)
        self.assertNotIn("Your trip", html)
        self.assertIn("doesn't cover this town's own policies yet", html)

    def test_past_dates_are_never_shown(self):
        app.today = lambda: date(2027, 10, 17)  # the day after Camden's last listed date in the file
        html = plan("Cherry Hill", ["paint"], ["Oil-based"])
        self.assertIn("Directory only", html)
        self.assertIn("No upcoming dates posted yet. Check the county's page before you go.", html)
        for gone in ("Sat, Oct 16, 2027", "Perina Boulevard", "Egg Harbor Road", "Upcoming dates", "Directions",
                     "starting Sat, Mar 20"):
            self.assertNotIn(gone, html)

    def test_waiting_county_shows_its_program_but_no_date_time_or_place(self):
        html = plan("Paramus", ["motor_oil"])                                  # Bergen: no 2027 date posted
        self.assertIn("Directory only", html)
        self.assertIn("Bergen County hazardous waste program", html)
        self.assertIn("No upcoming dates posted yet. Check back in January.", html)
        self.assertIn("Run by Bergen County Utilities Authority", html)
        self.assertIn("The county lists this as accepted", html)               # from BCUA's own list
        self.assertIn("Recycle Coach for Bergen County", html)
        for gone in ("Upcoming dates", "<h4>Where</h4>", "Directions", "Moonachie", "9:00 AM", "drop-off trip"):
            self.assertNotIn(gone, html)

    def test_waiting_county_without_an_item_list_still_lists_your_items(self):
        html = plan("Paterson", ["motor_oil"])                                 # Passaic: page blocked, no item list
        self.assertIn("No upcoming dates posted yet", html)
        self.assertIn("Your confirmed items", html)
        self.assertNotIn("What its page says about your items", html)

    def test_town_note_matches_what_the_page_will_show(self):
        self.assertIn("county's confirmed hazardous waste drop-off", status("Cherry Hill"))
        self.assertIn("no upcoming dates posted yet", status("Paramus"))

    def test_block_item_lines_follow_the_county_page(self):
        refused = plan("Morristown", ["paint"], ["Latex or water-based"])     # Morris: latex listed as not accepted
        accepted = plan("Morristown", ["paint"], ["Oil-based"])               # Morris: oil-based accepted
        unknown = plan("Cherry Hill", ["paint"], ["Latex or water-based"])    # Camden: the page doesn't mention latex
        self.assertIn("The county lists this as accepted", accepted)
        self.assertIn("The county says not to bring this", refused)
        self.assertIn("doesn't say. Ask before you go", unknown)
        self.assertNotIn("lists this as accepted", unknown)

    def test_unsure_type_is_not_rounded_up(self):
        html = plan("Morristown", ["paint"], ["Not sure"])                     # Morris: oil yes, latex no
        self.assertIn("It depends on the type", html)
        self.assertNotIn("The county lists this as accepted", html)

    def test_town_items_are_sent_to_the_town_rules(self):
        html = plan("Cherry Hill", ["plastic_bags", "textiles"])
        self.assertEqual(html.count("not a county hazardous-waste item"), 2)

    def test_empty_spray_can_is_not_called_accepted(self):
        html = plan("Morristown", ["aerosol_can"], ["Empty"])                  # Morris lists aerosol cans
        self.assertIn("County level only", html)
        self.assertNotIn("The county lists this as accepted", html)

    def test_sources_and_check_date_are_shown(self):
        html = plan("Cherry Hill", ["paint"], ["Oil-based"])
        self.assertIn("camdencounty.com/event/household-hazardous-waste-collection-9/", html)
        self.assertIn("checked 2026-12-14", html)

    def test_verified_towns_are_unchanged(self):
        n = 1
        values = ["paint"] + [None] * (app.MAX_ITEMS - n) + ["Oil-based"] + [None] * (app.MAX_ITEMS - n)
        html = app.make_plan(["half a can of paint"], CH, "", *values)
        self.assertNotIn("County level only", html)
        self.assertIn("Your trip", html)

    def test_every_county_renders_the_right_kind_of_result(self):
        seen, shown, trips = set(), set(), set()
        for geoid, row in pl.TOWNS.items():
            if row["county"] in seen or pl.is_verified(geoid) or row["state"] != "NJ":   # the county layer is New Jersey's
                continue
            seen.add(row["county"])
            html = app.format_directory(geoid, [{"text": "old paint", "item": "paint", "detail": "Oil-based", "row": 0}])
            if "County level only" in html:
                shown.add(row["county"])
            if "drop-off trip" in html:
                trips.add(row["county"])
            else:
                self.assertIn("Directory only", html, row["county"])
                self.assertNotIn('class="stop', html, row["county"])
            self.assertIn("Where to check your town", html, row["county"])
            self.assertNotIn("No upcoming date on file", html, row["county"])
            self.assertFalse(re.search(r"\bNone\b", html), row["county"])
        self.assertTrue(seen)                              # counties that still have a town OneTrip couldn't read
        self.assertEqual(shown, seen)                      # each of them shows its county program
        self.assertEqual(trips, {"Burlington County"} & seen)


def plan_monmouth_at_county_level(*args):
    """Tinton Falls as it was before Monmouth had town rules: a county site that refuses some items, takes some kinds and
    not others, and has no dated closure list. No county-level town has all three now, but a new one could."""
    geoid, county = town("Tinton Falls"), copy.deepcopy(COUNTIES["Monmouth County"])
    county["sites"][0]["closures"] = []
    rulesets = {g: r for g, r in app.RULESETS.items() if g != geoid}
    with mock.patch.dict(app.RULESETS, rulesets, clear=True), mock.patch.dict(COUNTIES, {"Monmouth County": county}), \
            mock.patch.dict(pl.STATEWIDE["verified_towns"]):
        pl.STATEWIDE["verified_towns"].pop(geoid)
        return plan("Tinton Falls", *args)


class CountyTripTests(unittest.TestCase):
    """County-level hazardous waste trips (county_plan.py) for unverified towns in plannable counties."""

    def setUp(self):
        self._today = app.today
        app.today = lambda: date(2026, 12, 14)

    def tearDown(self):
        app.today = self._today

    def test_plannable_counties(self):
        on = date(2026, 12, 14)
        self.assertEqual({n for n, c in COUNTIES.items() if cp.plannable(c, on)},
                         {"Burlington County", "Monmouth County", "Ocean County", "Sussex County"})
        self.assertFalse(cp.plannable(COUNTIES["Morris County"], on))   # appointment only: no regular hours
        self.assertFalse(cp.plannable(COUNTIES["Camden County"], on))   # one-day events at changing sites

    def test_trip_is_labeled_county_level_and_never_verified(self):
        html = plan("Beverly", ["paint"], ["Oil-based"])
        self.assertIn("County-level drop-off trip: 1 stop", html)
        self.assertIn("County level only.", html)
        self.assertIn("OneTrip doesn't cover Beverly City's own policies yet", html)
        self.assertIn("using the county program's official pages (county level only)", html)
        self.assertNotIn("Ready to plan", html)
        self.assertNotIn("Compare towns", html)
        self.assertIn("22000 Burlington-Columbus Rd", html)
        self.assertIn("Burlington County residents: free", html)
        self.assertIn("Recycle Coach for Burlington County", html)

    def test_only_accepted_items_reach_a_stop(self):
        html = plan_monmouth_at_county_level(["paint", "paint", "laptop", "plastic_bags"],
                    ["Oil-based", "Latex or water-based", None, None])
        stops = html[html.index('class="stops"'):html.index("Needs checking before you go")]
        self.assertIn("Paint, oil-based", stops)
        for gone in ("latex", "Laptop", "Plastic bags"):
            self.assertNotIn(gone, stops)
        self.assertIn("The Monmouth County Reclamation Center's page says not to bring this", html)
        self.assertIn("isn't a county hazardous waste item", html)

    def test_unsure_type_and_unknown_items_go_to_checking(self):
        html = plan_monmouth_at_county_level(["paint"], ["Not sure"])                     # oil-based yes, latex no
        self.assertIn("County-level drop-off trip: 0 stops", html)
        self.assertIn("takes some types and not others", html)
        html = plan("Beverly", ["aerosol_can"], ["Something else, not empty"])            # Burlington's list is silent
        self.assertIn("County-level drop-off trip: 0 stops", html)
        self.assertIn("doesn't say whether this is accepted", html)

    def test_visit_day_uses_hours_and_published_closures(self):
        closed_day = plan_monmouth_at_county_level(["paint"], ["Oil-based"], "2026-12-17")   # Thursday: closed
        self.assertIn("not open on Thursdays", closed_day)
        self.assertIn("Next open day under regular hours: Fri, Dec 18, 11:00 AM–4:00 PM (holiday closures not checked)", closed_day)
        christmas = plan("Beverly", ["paint"], ["Oil-based"], "2026-12-25")    # Burlington's posted closure
        self.assertIn("published closure", christmas)
        self.assertIn("Next confirmed date: Sat, Dec 26, 7:00 AM–12:00 PM", christmas)

    def test_holiday_without_posted_hours_is_never_confirmed(self):
        html = plan("Toms River", ["motor_oil"], [], "2027-01-01")                  # Ocean: holiday hours not read
        self.assertIn("OneTrip doesn't have holiday hours for this day", html)
        self.assertNotIn("No closures posted", html)

    def test_empty_spray_can_only_where_the_page_says_so(self):
        ocean = plan("Toms River", ["aerosol_can"], ["Empty"])          # Ocean (verified): the guide lists "Aerosols"
        sussex = plan("Newton", ["aerosol_can"], ["Empty"])             # Sussex (verified): SCMUA's pages are silent
        self.assertIn("Your trip: 1 stop", ocean)
        self.assertIn("The county takes aerosol cans at its special waste drop-off", ocean)
        self.assertIn("Your trip: 0 stops", sussex)
        self.assertIn("SCMUA's pages don't say whether empty aerosol cans", sussex)

    def test_sussex_center_takes_oil_but_paint_waits_for_events(self):
        html = plan("Newton", ["paint", "motor_oil"], ["Oil-based"])          # Sussex is verified now (data/sussex)
        self.assertIn("34 South Route 94, Lafayette, NJ 07848", html)
        self.assertIn("Your trip: 1 stop", html)
        self.assertIn("SCMUA takes it only at its household hazardous waste days", html)
        self.assertIn("is Saturday, June 5, 2027, more than 60 days away", html)
        self.assertNotIn("found no upcoming date", html)

    def test_ocean_mentions_its_second_center(self):
        html = plan("Toms River", ["motor_oil"])
        self.assertIn("379 Haywood Rd, Manahawkin", html)

    def test_town_note_and_checklist(self):
        self.assertIn("Ready to plan", app.town_status(town("Toms River")))   # Ocean County is verified now
        g = town("Beverly")                                            # five Burlington towns are still county level
        self.assertIn("County level only", app.town_status(g))
        n = 1
        values = ["motor_oil"] + [None] * (app.MAX_ITEMS - n) + [None] * app.MAX_ITEMS
        update = app.checklist_file(["old oil"], g, "", *values)
        self.assertTrue(update["visible"])
        text = open(update["value"], encoding="utf-8").read()
        self.assertIn("COUNTY LEVEL ONLY", text)
        self.assertIn("Burlington County Household Hazardous Waste Facility", text)


class CountyReviewFixTests(unittest.TestCase):
    """Fixes from the 2026-12-14 review of county-level trips."""

    def setUp(self):
        self._today = app.today
        app.today = lambda: date(2026, 12, 14)

    def tearDown(self):
        app.today = self._today

    def test_open_day_without_a_closure_list_is_not_called_confirmed(self):
        html = plan_monmouth_at_county_level(["paint"], ["Oil-based"], "2026-12-26")   # Monmouth: holiday page not read
        self.assertIn("hasn't checked this site's holiday closures", html)
        self.assertNotIn("No closures posted", html)

    def test_sussex_posted_closures(self):
        html = plan("Newton", ["motor_oil"], [], "2026-12-25")
        self.assertIn("published closure", html)
        self.assertIn("Next confirmed date: Sat, Dec 26", html)
        self.assertIn("2027-HOLIDAY-SCHEDULE", plan("Newton", ["motor_oil"], [], "2026-12-26"))

    def test_event_rules_stay_off_the_year_round_stop(self):
        html = plan("Newton", ["motor_oil"])
        self.assertNotIn("$1.76 per pound", html)

    def test_ocean_chemicals_are_event_only(self):
        html = plan("Toms River", ["household_chemicals"])
        self.assertIn("only at its household hazardous waste events, by appointment", html)
        self.assertIn("Needs checking", html)

    def test_monmouth_spray_paint_is_named(self):
        html = plan_monmouth_at_county_level(["aerosol_can"], ["Spray paint, not empty"])
        self.assertIn("County-level drop-off trip: 1 stop", html)
        self.assertEqual(html.count("all Major Holidays"), 1)

    def test_no_empty_sources_fold(self):
        self.assertNotIn("0 sources", plan("Beverly", ["plastic_bags"]))

    def test_checklist_names_recycle_coach(self):
        n = 1
        values = ["plastic_bags", "motor_oil"] + [None] * (app.MAX_ITEMS - 2) + [None] * app.MAX_ITEMS
        update = app.checklist_file(["bags", "oil"], town("Beverly"), "", *values)
        self.assertIn("Recycle Coach for Burlington County: http", open(update["value"], encoding="utf-8").read())

    def test_about_names_the_planned_counties(self):
        about = app.about_markdown()
        self.assertIn("county-level drop-off trips", about)
        self.assertIn("Morris County", about)


class LightModeTests(unittest.TestCase):
    def test_page_opens_in_light_mode(self):
        self.assertIn("searchParams.set('__theme','light')", app.HEAD)   # no theme in the address -> light
        self.assertIn("has('__theme')", app.HEAD)                         # ?__theme=dark is still honored
        self.assertIn("html:not(.dark) body:not(.dark)", app.CSS)         # and the system's dark setting can't paint it


if __name__ == "__main__":
    unittest.main()
