"""The app's button handlers, tested without starting a server. "Today" is pinned to 2026-11-09."""

import copy
import re
import unittest
from urllib.parse import parse_qs, urlsplit
from datetime import date
from unittest import mock

import app
import rules as rl

N = app.MAX_ITEMS
NO_DETAILS = [None] * N
TODAY = date(2026, 11, 9)
CH, OB = app.CHESTERFIELD, app.OLD_BRIDGE
LIST = ["a dead Chromebook", "the plastic bags my groceries came in", "half a can of paint"]


def rows(out):
    """Split suggest_items/add_item output into named parts."""
    texts, status, plan = out[0], out[1], out[2]
    groups, hints, dropdowns, radios = (out[3 + k * N: 3 + (k + 1) * N] for k in range(4))
    return texts, status, plan, groups, hints, dropdowns, radios


def items(*values):
    return list(values) + [None] * (N - len(values))


def plan_for(day, paint="Oil-based"):
    """The example list, confirmed, planned for `day` ('' = any day)."""
    return app.make_plan(LIST, CH, day, *items("laptop", "plastic_bags", "paint"), *items(None, None, paint))


def plan_for_town(town, day, paint="Oil-based"):
    return app.make_plan(LIST, town, day, *items("laptop", "plastic_bags", "paint"), *items(None, None, paint))


class PinnedToday(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(app, "today", lambda: TODAY)
        patcher.start()
        self.addCleanup(patcher.stop)


class AppFlowTests(PinnedToday):
    def test_three_item_flow_any_day(self):
        texts, _, _, groups, _, dropdowns, radios = rows(app.suggest_items(app.EXAMPLE))
        self.assertEqual(len(texts), 3)
        values = [d["value"] for d in dropdowns[:3]]
        self.assertEqual(values, ["laptop", "plastic_bags", "paint"])
        self.assertTrue(radios[2]["visible"])  # paint asks what kind
        self.assertFalse(groups[3]["visible"])

        unanswered = app.make_plan(texts, CH, "", *items(*values), *NO_DETAILS)
        self.assertIn("Almost there", unanswered)
        self.assertIn("What kind of paint", unanswered)

        plan = app.make_plan(texts, CH, "", *items(*values), *items(None, None, "Oil-based"))
        self.assertIn("Your trip: 2 stops", plan)
        self.assertIn("<span>Tue 7:30 AM–3:00 PM</span><span>Thu 7:30 AM–3:00 PM</span><span>Sat 8:00 AM–12:00 PM</span>", plan)
        self.assertIn("Regular hours. Pick a day above to check for closures.", plan)
        self.assertIn("checked 2026-", plan)
        self.assertIn("Directions to this stop", plan)

    def test_stop_reads_time_then_where_then_bring_then_need_to_know_then_details(self):
        plan = plan_for("2026-12-12")
        stop = plan.split('<section class="stop">')[1]
        order = [stop.index(x) for x in ('class="visit-time"', 'class="addr"', "Directions to this stop", "<h4>Bring</h4>",
                                         "<h4>Good to know</h4>", "<h4>More details</h4>", 'class="sources"')]
        self.assertEqual(order, sorted(order))

    def test_one_directions_link_holds_every_stop_and_no_start(self):
        plan = plan_for("2026-12-12")
        self.assertIn("Get directions to both stops", plan)
        url = app.html.unescape(plan.split('class="route-go"')[1].split('href="')[1].split('"')[0])
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["waypoints"], ["22000 Burlington-Columbus Rd, Florence, NJ 08518"])  # Stop 1
        self.assertEqual(query["destination"], ["300 Bordentown-Chesterfield Rd, Chesterfield, NJ 08515"])  # Stop 2
        self.assertNotIn("origin", query)  # the browser adds the start; the app never holds a home address
        self.assertNotIn("route-go", plan_for_town(OB, "2026-12-12"))  # one stop: its own link is enough

    def test_verified_visit_day(self):
        plan = plan_for("2026-12-12")
        self.assertIn("Your trip for Sat, Dec 12: 2 stops", plan)
        self.assertIn("Go between <strong>8:00 AM and 12:00 PM</strong>, when both stops are open", plan)
        # The stop that closes first is Stop 1, with a reason.
        self.assertLess(plan.index("Burlington County Household Hazardous Waste Facility"),
                        plan.index("Chesterfield Township Recycling Drop-off Site"))
        self.assertIn("Go here first: it closes earlier.", plan)
        self.assertIn("Sat, Dec 12: 7:00 AM–12:00 PM", plan)
        self.assertIn("Open that day. No closures posted.", plan)

    def test_same_items_two_days_two_plans(self):
        """The demo hook within current scope: same pile, same town, two verified days, two plans."""
        normal, closed = plan_for("2026-12-12"), plan_for("2026-11-28")
        self.assertIn(": 2 stops", normal)
        self.assertIn("Your trip for Sat, Nov 28: 1 stop", closed)
        self.assertIn("Not possible on Sat, Nov 28", closed)
        self.assertIn("published closure", closed)
        self.assertIn("Next confirmed date: Tue, Dec 1, 7:30 AM–7:30 PM", closed)
        self.assertLess(closed.index("2 items can't go on Sat, Nov 28"), closed.index('<section class="stop">'))  # up top

    def test_holiday_is_never_confirmed(self):
        plan = plan_for("2026-11-26")  # Thanksgiving: both places have a published closure
        self.assertIn("Not possible on Thu, Nov 26", plan)
        self.assertNotIn("No closures posted", plan)
        self.assertNotIn("Your trip for Thu, Nov 26: 1 stop", plan)

    def test_closed_weekday_moves_items_to_next_opening(self):
        plan = plan_for("2026-12-13")  # Sunday: the county facility is closed Sundays
        self.assertIn("Your trip for Sun, Dec 13: 1 stop", plan)
        self.assertIn("not open on Sundays", plan)
        self.assertIn("Next confirmed date: Tue, Dec 15, 7:00 AM–3:00 PM", plan)

    def test_past_day_is_refused(self):
        self.assertIn("That day has passed", plan_for("2026-11-01"))

    def test_day_choices_start_today_and_never_include_past_days(self):
        choices = app.day_choices()
        self.assertEqual(choices[0][1], "")
        self.assertEqual(choices[1], ("Mon, Nov 9", "2026-11-09"))
        self.assertTrue(all(value >= "2026-11-09" for _, value in choices[1:]))

    def test_eligibility_and_prep_are_shown(self):
        plan = plan_for("2026-12-12")
        self.assertIn("Bring proof of county residency", plan)
        self.assertIn("Who may use this site isn't stated in the township brochure", plan)
        battery = app.make_plan(["drill battery"], CH, "", *items("battery"),
                                *items("Rechargeable, lithium-ion, or button cell"))
        self.assertIn("Put leaky batteries in a sealed plastic bag", battery)

    def test_latex_paint_goes_to_county_facility(self):
        # County acceptable-items PDF lists latex paint (re-read 2026-11-09).
        plan = app.make_plan(["half a can of paint"], CH, "", *items("paint"), *items("Latex or water-based"))
        self.assertIn('<section class="stop">', plan)
        self.assertIn("Household Hazardous Waste Facility", plan)
        self.assertIn("nearly empty", plan)

    def test_empty_spray_can_needs_no_trip_in_chesterfield_but_check_in_old_bridge(self):
        args = (["an empty spray can"],)
        ch = app.make_plan(*args, CH, "", *items("aerosol_can"), *items("Empty"))
        self.assertNotIn('<section class="stop">', ch)
        self.assertIn("regular trash", ch)
        ob = app.make_plan(*args, OB, "", *items("aerosol_can"), *items("Empty"))
        self.assertNotIn('<section class="stop">', ob)
        self.assertIn("Needs checking before you go", ob)
        self.assertIn("(732) 721-5600", ob)

    def test_unsupported_item_gets_fallback(self):
        plan = app.make_plan(["an old mattress"], CH, "", *items("not_supported"), *NO_DETAILS)
        self.assertNotIn('<section class="stop">', plan)
        self.assertIn("won't guess", plan)
        self.assertIn("(609) 499-1001", plan)

    def test_manual_mode_without_typing(self):
        texts, _, _, groups, _, _, _ = rows(app.add_item([]))
        self.assertEqual(texts, [""])
        self.assertTrue(groups[0]["visible"])
        plan = app.make_plan(texts, CH, "", *items("textiles"), *NO_DETAILS)
        self.assertIn("Your trip: 1 stop<", plan)
        self.assertIn("Chesterfield Township Recycling Drop-off Site", plan)

    def test_no_overlap_shows_separate_options(self):
        rules = copy.deepcopy(app.RULES)
        rules["facilities"]["county_hhw"]["regular_hours"] = {"Mon": [["08:00", "10:00"]]}  # made-up hours
        plan = rl.build_plan(rules, [
            {"text": "", "item": "laptop", "detail": None},
            {"text": "", "item": "paint", "detail": "Oil-based"},
        ])
        self.assertEqual(plan["shared_windows"], [])
        text = app.format_plan(plan, app.RULES)
        self.assertIn("never open at the same time", text)
        self.assertIn("Mon 8:00 AM–10:00 AM", text)
        self.assertIn("Tue, Thu 7:30 AM–7:30 PM<br>Sat, Sun 8:00 AM–3:00 PM", text)

    def test_ambiguous_word_asks_beside_the_item(self):
        texts, _, _, _, hints, dropdowns, _ = rows(app.suggest_items("bags\nnotebook"))
        self.assertEqual([d["value"] for d in dropdowns[:2]], [None, None])
        self.assertIn("<strong>Plastic bags</strong> or <strong>Cardboard or paper</strong>", hints[0]["value"])
        self.assertIn("<strong>Laptop or Chromebook</strong> or <strong>Cardboard or paper</strong>", hints[1]["value"])
        self.assertIn("Needs clarification", hints[0]["value"])
        plan = app.make_plan(texts, CH, "", *items(), *NO_DETAILS)
        self.assertIn("Almost there", plan)
        self.assertNotIn('<section class="stop">', plan)

    def test_badges_only_when_action_is_needed(self):
        _, _, _, _, hints, _, _ = rows(app.suggest_items("a dead Chromebook\nbags"))
        self.assertNotIn('class="tag', hints[0]["value"])  # matched: plain status text
        self.assertIn("✓ Matched", hints[0]["value"])
        self.assertIn('class="tag tag-ask"', hints[1]["value"])

    def test_score_is_not_shown_as_a_probability(self):
        _, _, _, _, hints, _, _ = rows(app.suggest_items(app.EXAMPLE))
        for hint in hints[:3]:
            self.assertNotIn("%", hint["value"])
            self.assertNotIn("sure", hint["value"])
        self.assertIn("model score", hints[0]["value"])

    def test_user_text_is_escaped(self):
        _, _, _, _, hints, _, _ = rows(app.suggest_items("<b>bags</b>"))
        self.assertNotIn("<b>", hints[0]["value"])
        plan = app.make_plan(["<i>x</i>"], CH, "", *items("not_supported"), *NO_DETAILS)
        self.assertNotIn("<i>", plan)

    def test_row_status_updates_when_user_answers(self):
        texts = ["half a can of paint"]
        self.assertIn("Needs one detail", app.chosen_hint(texts, 0, "paint", None))
        self.assertIn("Ready", app.chosen_hint(texts, 0, "paint", "Oil-based"))
        self.assertIn("Not covered yet", app.chosen_hint(texts, 0, "not_supported", None))

    def test_steps_appear_only_when_relevant(self):
        empty = app.suggest_items("")
        for step in empty[-4:]:                 # nothing typed: no step is shown or hidden
            self.assertNotIn("visible", step)
        full = app.suggest_items("a dead Chromebook")
        self.assertTrue(full[-3]["visible"])
        self.assertTrue(full[-1]["visible"])

    def test_one_tap_buttons_for_ambiguous_and_lookalike_items(self):
        out = app.suggest_items("bags\nlaptop battery\na dead Chromebook")
        quicks = out[3 + 4 * N: 3 + 5 * N]
        self.assertEqual([c[1] for c in quicks[0]["choices"]], ["plastic_bags", "cardboard_paper", "not_supported"])
        self.assertTrue(quicks[0]["visible"])
        self.assertEqual({c[1] for c in quicks[1]["choices"]}, {"battery", "laptop", "not_supported"})
        self.assertFalse(quicks[2]["visible"])  # confident answer: no buttons
        dropdowns = out[3 + 2 * N: 3 + 3 * N]
        self.assertEqual([d["value"] for d in dropdowns[:3]], [None, None, "laptop"])

    def test_summary_shows_count_and_rule_date(self):
        plan = app.make_plan(["a dead Chromebook", "an old mattress"], CH, "", *items("laptop", "not_supported"), *NO_DETAILS)
        self.assertIn("<strong>1 of 2 items sorted</strong>", plan)
        self.assertIn("Policies checked Nov 8, 2026.", plan)
        # Coverage sits right under the stop count, before the visit window.
        self.assertLess(plan.index("1 stop</h2>"), plan.index("1 of 2 items sorted"))

    def test_stale_rules_warning(self):
        original = copy.deepcopy(app.RULES["sources"])
        try:
            for src in app.RULES["sources"].values():
                src["last_checked"] = "2020-01-01"
            plan = app.make_plan(["a dead Chromebook"], CH, "", *items("laptop"), *NO_DETAILS)
            self.assertIn("may be out of date", plan)
        finally:
            app.RULES["sources"] = original

    def test_checklist_download(self):
        texts = ["a dead Chromebook", "half a can of paint"]
        hidden = app.checklist_file(texts, CH, "", *items("laptop", "paint"), *NO_DETAILS)
        self.assertFalse(hidden["visible"])  # paint type still missing
        ready = app.checklist_file(texts, CH, "", *items("laptop", "paint"), *items(None, "Oil-based"))
        text = app.Path(ready["value"]).read_text(encoding="utf-8")
        self.assertIn("STOP 1: Chesterfield Township Recycling Drop-off Site", text)
        self.assertIn("[ ] half a can of paint (Paint, oil-based)", text)
        self.assertIn("Open at the same time (regular hours): Tue 7:30 AM-3:00 PM", text)
        dated = app.checklist_file(texts, CH, "2026-11-28", *items("laptop", "paint"), *items(None, "Oil-based"))
        dated_text = app.Path(dated["value"]).read_text(encoding="utf-8")
        self.assertIn("OneTrip trip checklist: Chesterfield Township for Sat, Nov 28", dated_text)
        self.assertIn("NOT POSSIBLE ON SAT, NOV 28", dated_text)

    def test_same_pile_two_towns_two_plans(self):
        """The judging hook: same items, same day, two verified towns, two different plans."""
        chesterfield, old_bridge = plan_for("2026-12-12"), plan_for_town(OB, "2026-12-12")
        self.assertIn("Your trip for Sat, Dec 12: 2 stops", chesterfield)
        self.assertIn("Your trip for Sat, Dec 12: 1 stop", old_bridge)
        self.assertIn("Old Bridge Township, Middlesex County", old_bridge)
        self.assertIn("Stop 1</p><h3>Old Bridge Township Recycling Center</h3>", old_bridge)
        self.assertIn("Needs checking before you go", old_bridge)  # plastic bags
        self.assertIn("Chesterfield Township, Burlington County", chesterfield)

    def test_one_day_event_without_a_visit_day(self):
        plan = app.make_plan(["weed killer"], OB, "", *items("household_chemicals"), *NO_DETAILS)
        self.assertIn("Sun, Nov 15: 8:00 AM–2:00 PM", plan)
        self.assertIn("One-day event", plan)
        self.assertIn("Includes a one-day event on <strong>Sun, Nov 15</strong>", plan)

    def test_paint_day_note_without_a_visit_day(self):
        plan = plan_for_town(OB, "")
        self.assertIn("Only on set days.</strong> Next: Sat, Nov 14, 8:00 AM–12:00 PM", plan)

    def test_directory_only_town(self):
        hamilton = "3402129310"
        plan = app.make_plan(LIST, hamilton, "2026-12-12", *items("laptop", "plastic_bags", "paint"),
                             *items(None, None, "Oil-based"))
        self.assertIn("Directory only", plan)
        self.assertIn("Hamilton Township, Mercer County", plan)
        self.assertIn("Recycle Coach for Mercer County", plan)
        self.assertIn("Mercer County hazardous waste program", plan)  # no 2027 date posted: program, no date
        self.assertIn("No upcoming dates posted yet", plan)
        self.assertIn("Your confirmed items", plan)                   # MCIA's page gives no item list
        self.assertNotIn('<section class="stop">', plan)
        self.assertNotIn('class="visit-time"', plan)
        hidden = app.checklist_file(LIST, hamilton, "", *items("laptop", "plastic_bags", "paint"),
                                    *items(None, None, "Oil-based"))
        self.assertFalse(hidden["visible"])

    def test_town_search_in_the_page(self):
        town, note, picker = app.resolve_town("08857")
        self.assertEqual(town, OB)
        self.assertIn("plan your whole trip here", note)
        town, note, picker = app.resolve_town("08060")
        self.assertIsNone(town)
        self.assertTrue(picker["visible"])
        self.assertEqual(len(picker["choices"]), 5)
        town, note, _ = app.resolve_town("Hogwarts")
        self.assertIsNone(town)
        self.assertIn("No town or ZIP code in", note)
        self.assertIn("doesn't cover this town's own policies", app.choose_town("3402129310")[1])

    def test_optional_address_sends_only_a_zip_or_town(self):
        town, note, picker, box = app.on_address("08857", CH)
        self.assertEqual((town, box["value"]), (OB, OB))
        self.assertIn("Found from the ZIP code in your address", note)
        town, note, picker, box = app.on_address("08060", CH)  # this ZIP covers five towns: ask, never guess
        self.assertIsNone(town)
        self.assertTrue(picker["visible"])
        self.assertEqual(app.on_address("", CH)[0], CH)        # no ZIP or town in it: the picked town stays
        self.assertEqual(app.on_address(None, CH)[0], CH)
        self.assertIn("street address box", app.resolve_town("12 Test Lane")[1])
        self.assertNotIn("name=", app.ADDRESS_BOX)             # plain HTML the app never receives

    def test_no_town_yet(self):
        self.assertIn("Choose your town", app.make_plan(LIST, None, "", *items("laptop"), *NO_DETAILS))

    def test_town_or_day_change_only_replans_a_shown_plan(self):
        args = (LIST, OB, "2026-12-12", *items("laptop", "plastic_bags", "paint"), *items(None, None, "Oil-based"))
        self.assertEqual(app.refresh_plan(app.PLAN_PLACEHOLDER, *args), app.gr.update())
        self.assertIn("1 stop", app.refresh_plan(plan_for("2026-12-12"), *args))

    def test_no_street_address_field(self):
        labels = [getattr(b, "label", "") or "" for b in app.demo.blocks.values()]
        self.assertFalse([l for l in labels if "address" in l.lower()])

    def test_empty_input_asks_for_items(self):
        texts, status, *_ = rows(app.suggest_items("   \n  "))
        self.assertEqual(texts, app.gr.update())  # rows already on the page are left alone
        self.assertIn("Type at least one item", status)
        self.assertIn("Type at least one item", app.items_feedback("  "))  # shown beside the items box
        self.assertIn('role="alert"', app.items_feedback(""))
        self.assertEqual(app.items_feedback("a dead Chromebook"), "")

    def test_hours_format(self):
        hours = app.RULES["facilities"]["chesterfield_depot"]["regular_hours"]
        self.assertEqual(app.format_hours(hours), "Tue, Thu 7:30 AM–7:30 PM; Sat, Sun 8:00 AM–3:00 PM")


if __name__ == "__main__":
    unittest.main()


class MotionAndFocusTest(unittest.TestCase):
    """The polish pass stays in place: timings, reduced motion, dark focus ring, latest town wins."""

    def test_motion_timings_and_reduced_motion(self):
        self.assertIn("background-color 120ms ease-out", app.CSS)
        self.assertIn("animation: dd-arrive 240ms var(--dd-ease)", app.CSS)
        reduced = app.CSS.split("@media (prefers-reduced-motion: reduce)")[1].split("@media")[0]
        self.assertIn("transition: none !important", reduced)
        self.assertIn(".quick-pick label:has(input:checked) span", reduced)  # beats the selected-state rule
        self.assertIn("animation: none", reduced)
        self.assertIn("translateY(6px)", app.CSS)

    def test_dark_focus_ring_is_buff_gold(self):
        self.assertIn("--dd-focus: #F0CF78", app.CSS)
        self.assertIn("outline: 3px solid var(--dd-focus) !important", app.CSS)

    def test_summary_highlight_only_on_town_change(self):
        self.assertIn("town !== lastTown", app.JS)
        self.assertIn("void head.offsetWidth", app.JS)  # restarts on a rapid second switch

    def test_town_and_day_changes_keep_the_latest(self):
        triggers = {(fn.fn.__name__ if fn.fn else "", fn.trigger_mode) for fn in app.demo.fns.values()}
        self.assertIn(("on_town", "always_last"), triggers)
        self.assertIn(("choose_town", "always_last"), triggers)
        self.assertIn(("switch_town", "always_last"), triggers)


class PolishedJourneyTests(PinnedToday):
    """The 2026-11-11 interface pass: editable rows, honest states, the two-town comparison."""

    def answers(self, items_, details=()):
        return (*items(*items_), *items(*details))

    def test_removed_row_is_skipped_and_its_slot_is_reused(self):
        texts = ["a dead Chromebook", "bags", "half a can of paint"]
        out = app.remove_row(1, texts)
        self.assertEqual(out[0], ["a dead Chromebook", None, "half a can of paint"])
        self.assertFalse(out[1]["visible"])            # the row leaves the page
        self.assertTrue(out[6]["visible"])             # the plan button stays: items are left
        confirmed, missing = app.confirm_items(out[0], self.answers(["laptop", "plastic_bags", "paint"], [None, None, "Oil-based"]))
        self.assertEqual([c["row"] for c in confirmed], [0, 2])  # the removed row's old answer is ignored
        self.assertEqual(missing, [])
        full = [f"item {k}" for k in range(N)]
        full[3] = None
        added = app.append_row(full, "old towels", lambda t, i: "", "textiles", [], "ok")
        self.assertEqual(added[0][3], "old towels")    # a full list reuses the freed slot
        self.assertTrue(added[3 + 3]["visible"])

    def test_removing_the_last_row_hides_the_plan_button(self):
        out = app.remove_row(0, ["a dead Chromebook"])
        self.assertEqual(out[0], [])
        self.assertFalse(out[6]["visible"])
        self.assertIn("No items left", out[7])
        self.assertEqual(app.refresh_plan(plan_for(""), [], CH, "", *items(), *NO_DETAILS), app.PLAN_PLACEHOLDER)

    def test_full_list_says_so(self):
        out = app.add_typed("old towels", [f"item {k}" for k in range(N)])
        self.assertIn(f"up to {N} items", out[1])
        self.assertEqual(out[-1], app.gr.update())     # the typed text is kept

    def test_add_another_item_is_suggested_like_the_rest(self):
        out = app.add_typed("old towels", ["a dead Chromebook"])
        self.assertEqual(out[0], ["a dead Chromebook", "old towels"])
        self.assertEqual(out[3 + 2 * N + 1]["value"], "textiles")   # pre-filled like any typed line
        self.assertEqual(out[-1]["value"], "")                      # the box is cleared
        ask = app.add_typed("bags", ["a dead Chromebook"])
        self.assertIsNone(ask[3 + 2 * N + 1]["value"])              # ambiguous words still ask
        self.assertTrue(ask[3 + 4 * N + 1]["visible"])
        self.assertIn("Type the item first", app.add_typed("  ", ["a dead Chromebook"])[1])

    def test_review_line_counts_ready_and_missing(self):
        texts = ["a dead Chromebook", "bags", "half a can of paint"]
        ask = app.review_status(texts, *self.answers(["laptop", None, "paint"]))
        self.assertIn("2 items still need an answer", ask)
        self.assertIn("1 of 3 ready", ask)
        ready = app.review_status(texts, *self.answers(["laptop", "plastic_bags", "paint"], [None, None, "Oil-based"]))
        self.assertIn("All 3 items are ready", ready)
        self.assertEqual(app.review_status([], *self.answers([])), "")

    def test_missing_answers_link_to_their_rows(self):
        plan = app.make_plan(["a dead Chromebook", "bags"], CH, "", *self.answers(["laptop"]))
        self.assertIn('href="#row-1"', plan)
        self.assertNotIn('href="#row-0"', plan)
        self.assertIn('href="#town"', app.make_plan(LIST, None, "", *items("laptop"), *NO_DETAILS))

    def test_unresolved_items_sit_apart_with_a_way_to_change_them(self):
        plan = app.make_plan(["a dead Chromebook", "an old mattress"], CH, "", *self.answers(["laptop", "not_supported"]))
        check_first = plan[plan.index('<section class="check-first">'):]
        self.assertIn('href="#row-1"', check_first)
        self.assertIn("Change this item", check_first)
        self.assertLess(plan.index('<section class="stop">'), plan.index('<section class="check-first">'))

    def test_trip_keeps_town_and_day_in_view(self):
        plan = plan_for("2026-12-12")
        sign = plan[plan.index('<div class="sign">'):plan.index("</header>")]
        self.assertIn("Chesterfield Township, Burlington County", sign)
        self.assertIn('class="trip-day"', sign)
        self.assertIn("Sat, Dec 12", sign)
        self.assertIn("Any day", plan_for(""))
        self.assertIn('href="#day"', plan)   # "Change day" next to the result

    def test_need_to_know_shows_and_details_fold(self):
        plan = plan_for("2026-12-12")
        seen = re.sub(r"<details.*?</details>", "", plan, flags=re.S)  # what shows before anything is opened
        self.assertIn("Bring proof of county residency.", seen)
        self.assertIn('<details class="fold more"><summary><h4>More details</h4>', plan)
        self.assertIn('<details class="fold"><summary><h4>Official sources</h4>', plan)
        self.assertEqual(plan.count('type="checkbox"'), 3)   # one tick box per item to bring

    def test_folding_never_loses_a_policy_or_hides_one_people_must_see(self):
        for town, rules in app.RULESETS.items():
            for fid, f in rules["facilities"].items():
                tape = "Tape the ends or bag each battery."
                show, rest = app.need_to_know({"facility": f, "items": [{"prep": [tape]}]})
                self.assertEqual(set(show + rest) - set(f["schedule_notes"]), set(f["eligibility"] + f["prep"] + [tape]), (town, fid))
                self.assertIn(tape, show)
                for line in rest:
                    self.assertNotRegex(line.lower(), r"proof|\bid\b|\blicen[cs]e\b|sticker|required", (town, fid))

    def test_no_stop_in_any_town_folds_what_gets_people_turned_away(self):
        gate = re.compile(r"vehicle|truck|trailer|rental|rented|commercial(?!ly generated)|contractor", re.I)
        trip = re.compile(r"^closed (on )?((all|every) )?holidays?|closed on every holiday|may be closed on holidays"
                          r"|(trips|visits/loads) per (day|month)|\bcash\b", re.I)
        seen = set()
        for town, rules in app.RULESETS.items():
            for fid, f in rules["facilities"].items():
                stop = {"facility": f, "items": [{"item": i, "text": "", "label": i, "why": "", "sources": [], "prep": []}
                                                 for i in ("paint", "battery")],
                        "status": {"status": "open", "reason": "", "hours": [["08:00", "12:00"]]}}
                page = app.stop_block(1, stop, date(2026, 12, 19), False, rules)
                top = re.sub(r"<details.*?</details>", "", page, flags=re.S)
                other_item = lambda e: next((not ids & {"paint", "battery"} for p, ids in app.ITEM_NOTES if p.search(e)), False)
                for line in [e for e in f["eligibility"] if gate.search(e) and not other_item(e)
                                                         and not re.search(r"construction|demolition|debris|truckloads|dumpster|^businesses\b|trucking", e, re.I)] + [
                        n for n in f["schedule_notes"] if not n.startswith("Hours as") and (trip.search(n) or n.startswith("Lithium"))]:
                    seen.add(line)
                    self.assertIn(app.esc(line), top, (rules["town"]["name"], fid))
                    self.assertEqual(page.count(f"<li>{app.esc(line)}</li>"), 1, (rules["town"]["name"], fid))
        for part in ("No commercial vehicles (commercial plates", "Rented trucks", "cash or check", "Limit three (3) trips per day",
                     "Only two visits/loads per month", "Closed on All Holidays", "Lithium batteries are not yet accepted"):
            self.assertTrue(any(part in line for line in seen), part)

    def test_notes_about_other_items_stay_folded(self):
        for town, fid, part in (("Newton Town", "newton_town_dropoff", "Lithium"), ("Jackson Township", "county_special", "Paint, motor oil")):
            rules = next(r for r in app.RULESETS.values() if r["town"]["name"] == town)
            show, _ = app.need_to_know({"facility": rules["facilities"][fid], "items": [{"item": "laptop"}]})
            self.assertFalse([x for x in show if x.startswith(part)], town)

    def test_address_box_may_only_pass_on_real_town_names(self):
        names = app.town_names()
        self.assertTrue({"chesterfield", "chesterfield township", "old bridge", "old bridge township"} <= set(names))
        for name in names:
            self.assertIn(app.pl.search(name)["status"], ("found", "ambiguous"), name)
        self.assertNotIn("__TOWN_NAMES__", app.JS)

    def test_the_page_says_policies_and_does_not_lean_on_verified(self):
        page = app.masthead() + app.town_status(CH) + app.FOOTER + plan_for("") + plan_for("2026-12-12")
        words = re.sub(r"<[^>]+>", " ", page).lower()
        self.assertNotIn("verified", words)
        self.assertNotRegex(words, r"\brules?\b")
        self.assertIn("turn a pile of stuff into one trip.", words)

    def test_coverage_notes_are_labelled(self):
        self.assertIn("Ready to plan", app.town_status(CH))
        self.assertIn("Directory only", app.town_status("3402129310"))
        self.assertEqual(app.town_status(None), "")

    def test_town_box_takes_a_listed_town_a_zip_or_a_name(self):
        town, note, picker, box = app.on_town(OB)                       # chosen from the list
        self.assertEqual(town, OB)
        self.assertIn("Ready to plan", note)
        town, _, _, box = app.on_town("08857")                          # typed ZIP: the box shows the town
        self.assertEqual((town, box["value"]), (OB, OB))
        town, note, picker, _ = app.on_town("08060")                    # a ZIP shared by several towns
        self.assertIsNone(town)
        self.assertTrue(picker["visible"])
        town, note, _, _ = app.on_town("Hogwarts")
        self.assertIsNone(town)
        self.assertIn("Not found", note)
        self.assertIn("Town needed", app.on_town(None)[1])
        labels = dict((value, label) for label, value in app.town_choices())
        self.assertEqual(len(labels), len(app.pl.TOWNS))
        self.assertNotIn("verified", " ".join(labels.values()).lower())

    def test_same_pile_two_towns_side_by_side(self):
        texts = LIST + ["bags"]
        args = self.answers(["laptop", "plastic_bags", "paint", "plastic_bags"], [None, None, "Oil-based"])
        html = app.compare_towns(texts, CH, "2026-12-12", *args)
        ch, ob = html.split('<div class="cmp-col')[1:]
        self.assertIn("Chesterfield Township", ch)
        self.assertIn("2 stops", ch)
        self.assertIn("4 of 4 items sorted", ch)
        self.assertIn("Old Bridge Township", ob)
        self.assertIn("1 stop<", ob)
        self.assertIn("2 of 4 items sorted", ob)
        self.assertIn("Needs checking", ob)
        self.assertIn("Sat, Dec 12", html)
        # Never for a town OneTrip hasn't verified, and never before every item is confirmed.
        self.assertEqual(app.compare_towns(texts, "3402129310", "2026-12-12", *args), "")
        self.assertEqual(app.compare_towns(texts, CH, "2026-12-12", *self.answers(["laptop", None, "paint"])), "")

    def test_compare_is_offered_only_under_a_verified_trip(self):
        args = self.answers(["laptop", "plastic_bags", "paint"], [None, None, "Oil-based"])
        download, box, button, result, switch = app.trip_extras(plan_for("2026-12-12"), LIST, CH, "2026-12-12", args)
        self.assertTrue(box["visible"])
        self.assertEqual(button["value"], "Compare with Old Bridge Township")
        self.assertTrue(download["visible"])
        directory = app.make_plan(LIST, "3402129310", "", *args)
        self.assertFalse(app.trip_extras(directory, LIST, "3402129310", "", args)[1]["visible"])
        self.assertFalse(app.trip_extras(app.PLAN_PLACEHOLDER, LIST, CH, "", args)[1]["visible"])
        other, note, _, box = app.switch_town(CH)
        self.assertEqual((other, box["value"]), (OB, OB))
        self.assertIn("Old Bridge Township", note)

    def test_example_uses_the_next_published_paint_day(self):
        self.assertEqual(app.demo_day(), "2026-11-14")
        with mock.patch.object(app, "today", lambda: date(2026, 11, 20)):
            self.assertEqual(app.demo_day(), "2026-12-12")
        with mock.patch.object(app, "today", lambda: date(2026, 12, 13)):
            self.assertEqual(app.demo_day(), "")   # no paint day left on file: any day, nothing invented
        out = app.suggest_example()
        self.assertIn("Sat, Nov 14", out[1])
        self.assertIn("Compare with Old Bridge Township", out[1])
        self.assertIsNone(out[3 + 3 * N + 2].get("value"))   # the paint question is still the person's to answer

    def test_photo_readiness_is_stated_plainly(self):
        with mock.patch.object(app, "PHOTO_MODEL", None):
            self.assertIn("Photo suggestions: off", app.photo_readiness())
            self.assertIn("you label yourself", app.photo_readiness())
        self.assertIn("Photo", app.about_markdown())

    def test_page_helpers_for_focus_announcements_and_motion(self):
        self.assertIn("aria-live", app.JS)
        self.assertIn("data-dd-announce", app.town_status(CH))
        self.assertIn('data-dd-announce="trip"', plan_for(""))
        self.assertIn("prefers-reduced-motion", app.JS)   # scrolling to a row is instant when motion is reduced
        reduced = app.CSS.split("@media (prefers-reduced-motion: reduce)")[1].split("@media")[0]
        for selector in (".item-row", ".dd-flash", ".dd-busy::before"):
            self.assertIn(selector, reduced)
        self.assertNotIn("address", app.masthead().lower().replace("no street address", ""))
