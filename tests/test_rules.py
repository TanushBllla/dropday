import calendar
import re
import unittest
from datetime import date

import rules as rl

RULES = rl.load()
OB = rl.load(rl.DATA / "rules_old_bridge.json")
TODAY = date(2026, 11, 9)


def item(item_id, detail=None, text=""):
    return {"text": text, "item": item_id, "detail": detail}


class RuleDataTests(unittest.TestCase):
    def all_routes(self):
        for info in RULES["items"].values():
            yield from info["options"].values() if "options" in info else [info["route"]]

    def test_every_route_points_to_real_facilities_and_sources(self):
        for route in self.all_routes():
            if route["type"] == "facility":
                self.assertIn(route["facility"], RULES["facilities"])
            self.assertTrue(route["sources"])
            for sid in route["sources"]:
                self.assertIn(sid, RULES["sources"])

    def test_every_source_has_a_link_and_check_date(self):
        for src in RULES["sources"].values():
            self.assertTrue(src["url"].startswith("https://"))
            self.assertRegex(src["last_checked"], r"^\d{4}-\d{2}-\d{2}$")

    def test_facility_hours_are_zero_padded(self):
        for facility in RULES["facilities"].values():
            for intervals in facility["regular_hours"].values():
                for start, end in intervals:
                    self.assertRegex(start, r"^\d{2}:\d{2}$")
                    self.assertRegex(end, r"^\d{2}:\d{2}$")
                    self.assertLess(start, end)


class RouteTests(unittest.TestCase):
    def test_laptop_goes_to_township_drop_off(self):
        self.assertEqual(rl.route(RULES, "laptop")["facility"], "chesterfield_depot")

    def test_paint_needs_type_before_routing(self):
        with self.assertRaises(ValueError):
            rl.route(RULES, "paint")
        with self.assertRaises(ValueError):
            rl.route(RULES, "paint", "Glitter")

    def test_oil_based_paint_goes_to_county_facility(self):
        self.assertEqual(rl.route(RULES, "paint", "Oil-based")["facility"], "county_hhw")

    def test_latex_and_unknown_paint_go_to_county_facility(self):
        # The county's acceptable-items PDF lists both oil-based and latex paint.
        self.assertEqual(rl.route(RULES, "paint", "Latex or water-based")["facility"], "county_hhw")
        self.assertEqual(rl.route(RULES, "paint", "Not sure")["facility"], "county_hhw")

    def test_aerosol_cans_in_chesterfield(self):
        self.assertEqual(rl.route(RULES, "aerosol_can", "Empty")["type"], "home")
        for detail in ["Spray paint, not empty", "Something else, not empty", "Not sure"]:
            route = rl.route(RULES, "aerosol_can", detail)
            self.assertEqual(route["type"], "verify", detail)
            self.assertIn("609-499-5200", route["why"])

    def test_alkaline_battery_needs_no_trip(self):
        self.assertEqual(rl.route(RULES, "battery", "Alkaline (AA, AAA, C, D)")["type"], "home")

    def test_unsupported_item_has_no_destination(self):
        route = rl.route(RULES, "not_supported")
        self.assertEqual(route["type"], "none")
        self.assertNotIn("facility", route)


class OpeningWindowTests(unittest.TestCase):
    def test_real_facilities_share_these_windows(self):
        depot = RULES["facilities"]["chesterfield_depot"]["regular_hours"]
        county = RULES["facilities"]["county_hhw"]["regular_hours"]
        self.assertEqual(
            rl.shared_windows([depot, county]),
            [("Tue", "07:30", "15:00"), ("Thu", "07:30", "15:00"), ("Sat", "08:00", "12:00")],
        )

    def test_hours_that_do_not_overlap(self):
        morning = {"Mon": [["08:00", "10:00"]]}
        afternoon = {"Mon": [["10:00", "12:00"]], "Tue": [["09:00", "11:00"]]}
        self.assertEqual(rl.shared_windows([morning, afternoon]), [])

    def test_split_hours(self):
        split = {"Wed": [["08:00", "11:00"], ["13:00", "17:00"]]}
        long_day = {"Wed": [["09:00", "14:00"]]}
        self.assertEqual(rl.shared_windows([split, long_day]),
                         [("Wed", "09:00", "11:00"), ("Wed", "13:00", "14:00")])


class VisitDayTests(unittest.TestCase):
    def status(self, facility, day):
        return rl.visit_status(RULES, facility, date.fromisoformat(day))

    def test_published_closure(self):
        self.assertEqual(self.status("chesterfield_depot", "2026-11-28")["status"], "closed")
        self.assertEqual(self.status("chesterfield_depot", "2026-11-28")["reason"], "published closure")

    def test_regular_hours_on_a_normal_day(self):
        s = self.status("chesterfield_depot", "2026-12-12")
        self.assertEqual((s["status"], s["hours"]), ("open", [["08:00", "15:00"]]))

    def test_closed_weekday(self):
        self.assertEqual(self.status("county_hhw", "2026-12-13")["reason"], "not open on Sundays")
        self.assertEqual(self.status("county_hhw", "2026-11-16")["reason"], "not open on Mondays")

    def test_holiday_without_published_hours_is_uncertain(self):
        import copy
        rules = copy.deepcopy(RULES)
        rules["facilities"]["county_hhw"]["closures"] = []  # as before the county posted its 2026/2027 holiday notice
        s = rl.visit_status(rules, "county_hhw", date(2026, 11, 26))
        self.assertEqual(s["status"], "uncertain")
        self.assertIn("Thanksgiving Day", s["reason"])

    def test_county_posted_holiday_closures(self):
        for day in ("2026-11-26", "2026-11-27", "2026-12-25", "2027-01-01"):
            self.assertEqual(self.status("county_hhw", day)["status"], "closed", day)
        self.assertEqual(self.status("county_hhw", "2026-12-24")["status"], "open")  # closes at 3 PM, its usual time

    def test_tuesday_after_monday_holiday(self):
        s = self.status("county_hhw", "2027-01-19")
        self.assertEqual(s["status"], "closed")
        self.assertIn("Martin Luther King Jr. Day", s["reason"])

    def test_next_open_day_skips_closures(self):
        day, status = rl.next_open_day(RULES, "chesterfield_depot", date(2026, 11, 26))
        self.assertEqual(day, date(2026, 12, 1))
        self.assertEqual(status["hours"], [["07:30", "19:30"]])

    def test_closure_dates_are_valid_and_sourced(self):
        for facility in RULES["facilities"].values():
            for day in facility.get("closures", []):
                date.fromisoformat(day)
            self.assertTrue(facility["sources"])

    def test_day_plan_orders_by_closing_time(self):
        plan = rl.build_plan(RULES, [item("laptop"), item("paint", "Oil-based")], date(2026, 12, 12))
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["county_hhw", "chesterfield_depot"])
        self.assertEqual(plan["day_windows"], [("08:00", "12:00")])

    def test_day_plan_moves_closed_stops_out(self):
        plan = rl.build_plan(RULES, [item("laptop"), item("paint", "Oil-based")], date(2026, 11, 28))
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["county_hhw"])
        self.assertEqual([s["facility_id"] for s in plan["not_this_day"]], ["chesterfield_depot"])
        self.assertEqual(plan["not_this_day"][0]["next_open"][0], date(2026, 12, 1))


class PlanTests(unittest.TestCase):
    def test_three_item_flow_with_oil_based_paint(self):
        plan = rl.build_plan(RULES, [
            item("laptop", text="a dead Chromebook"),
            item("plastic_bags", text="the plastic bags my groceries came in"),
            item("paint", "Oil-based", text="half a can of paint"),
        ])
        stops = {s["facility_id"]: [e["item"] for e in s["items"]] for s in plan["stops"]}
        self.assertEqual(stops, {"chesterfield_depot": ["laptop", "plastic_bags"], "county_hhw": ["paint"]})
        self.assertTrue(plan["shared_windows"])

    def test_three_item_flow_with_latex_paint(self):
        plan = rl.build_plan(RULES, [
            item("laptop"), item("plastic_bags"), item("paint", "Latex or water-based"),
        ])
        stops = {s["facility_id"]: [e["item"] for e in s["items"]] for s in plan["stops"]}
        self.assertEqual(stops, {"chesterfield_depot": ["laptop", "plastic_bags"], "county_hhw": ["paint"]})
        self.assertEqual(plan["check_first"], [])

    def test_unsupported_item_is_not_added_to_trip(self):
        plan = rl.build_plan(RULES, [item("not_supported", text="an old mattress")])
        self.assertEqual(plan["stops"], [])
        self.assertEqual(plan["check_first"][0]["type"], "none")


class OldBridgeTests(unittest.TestCase):
    def plan(self, entries, day=None, today=TODAY):
        return rl.build_plan(OB, entries, date.fromisoformat(day) if day else None, today=today)

    def test_same_item_questions_and_labels_in_every_town(self):
        for item_id, info in RULES["items"].items():
            other = OB["items"][item_id]
            self.assertEqual(info["label"], other["label"])
            self.assertEqual(info.get("question"), other.get("question"))
            self.assertEqual(list(info.get("options", {})), list(other.get("options", {})))

    def test_every_route_is_sourced_and_points_to_real_facilities(self):
        for info in OB["items"].values():
            for route in info["options"].values() if "options" in info else [info["route"]]:
                for option in [route] + route.get("alternatives", []):
                    self.assertTrue(option["sources"])
                    for sid in option["sources"]:
                        self.assertIn(sid, OB["sources"])
                    if option["type"] == "facility":
                        self.assertIn(option["facility"], OB["facilities"])

    def test_published_paint_days_are_the_second_saturdays(self):
        dates = sorted(OB["items"]["paint"]["options"]["Oil-based"]["only_dates"])
        second_saturdays = [d.isoformat() for m in range(1, 13) for d in
                            [[x for x in calendar.Calendar().itermonthdates(2026, m) if x.month == m and x.weekday() == 5][1]]]
        self.assertEqual(dates, second_saturdays)

    def test_one_stop_on_a_paint_day(self):
        plan = self.plan([item("laptop"), item("plastic_bags"), item("paint", "Oil-based")], "2026-12-12")
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["old_bridge_rc"])
        self.assertEqual([e["item"] for e in plan["stops"][0]["items"]], ["laptop", "paint"])
        self.assertEqual([e["item"] for e in plan["check_first"]], ["plastic_bags"])

    def test_county_event_day_picks_the_alternative(self):
        plan = self.plan([item("laptop"), item("paint", "Latex or water-based")], "2026-11-15")
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["middlesex_hhw_day"])
        self.assertEqual(plan["not_this_day"][0]["next_open"][0], date(2026, 11, 17))

    def test_paint_waits_for_the_next_paint_day(self):
        plan = self.plan([item("laptop"), item("paint", "Oil-based")], "2026-11-17")
        self.assertEqual([e["item"] for e in plan["stops"][0]["items"]], ["laptop"])
        self.assertEqual(plan["not_this_day"][0]["next_open"][0], date(2026, 12, 12))

    def test_leaves_and_brush_need_no_trip(self):
        route = rl.route(OB, "yard_waste")
        self.assertEqual(route["type"], "home")
        self.assertIn("paper bags", route["why"])
        self.assertIn("by appointment", route["why"])

    def test_aerosol_cans_in_old_bridge(self):
        self.assertEqual(rl.route(OB, "aerosol_can", "Empty")["type"], "verify")
        self.assertEqual(rl.route(OB, "aerosol_can", "Not sure")["type"], "verify")
        spray_paint = rl.route(OB, "aerosol_can", "Spray paint, not empty")
        self.assertEqual(spray_paint["only_dates"], OB["items"]["paint"]["options"]["Oil-based"]["only_dates"])
        other = rl.route(OB, "aerosol_can", "Something else, not empty")
        self.assertEqual(other["facility"], "middlesex_hhw_day")
        # After the last 2026 county day, a full can isn't put on a trip.
        later = self.plan([item("aerosol_can", "Something else, not empty")], today=date(2026, 11, 16))
        self.assertEqual(later["stops"], [])
        self.assertIn("no upcoming date", later["check_first"][0]["why"])

    def test_spray_paint_waits_for_paint_day(self):
        plan = self.plan([item("aerosol_can", "Spray paint, not empty")], "2026-12-12")
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["old_bridge_rc"])

    def test_fewest_stops(self):
        plan = self.plan([item("laptop"), item("motor_oil"), item("paint", "Oil-based")], "2026-11-14")
        self.assertEqual([s["facility_id"] for s in plan["stops"]], ["old_bridge_rc"])

    def test_past_event_is_never_planned(self):
        chemicals = [item("household_chemicals")]
        before = self.plan(chemicals)
        self.assertEqual(before["stops"][0]["items"][0]["next_date"][0], date(2026, 11, 15))
        after = self.plan(chemicals, today=date(2026, 11, 16))
        self.assertEqual(after["stops"], [])
        self.assertIn("no upcoming date", after["check_first"][0]["why"])
        self.assertEqual(self.plan(chemicals, "2026-11-21", today=date(2026, 11, 16))["stops"], [])

    def test_thanksgiving_is_uncertain(self):
        self.assertEqual(rl.visit_status(OB, "old_bridge_rc", date(2026, 11, 26))["status"], "uncertain")

    def test_eligibility_is_published_for_each_stop(self):
        for facility in OB["facilities"].values():
            self.assertTrue(facility["eligibility"])
            self.assertTrue(facility["eligibility_known"])


if __name__ == "__main__":
    unittest.main()
