"""OneTrip's disposal rules: verified local facts, kept separate from the model.

Every fact lives in a rules file (data/rules.json for Chesterfield, data/rules_old_bridge.json for
Old Bridge) with a link to its official source and the date it was last checked. This module only
looks rules up for items the user has already confirmed. If there is no verified rule, it says so
instead of guessing.
"""

import itertools
import json
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
RULES_JSON = DATA / "rules.json"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load(path=RULES_JSON):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def question(rules, item_id):
    """The follow-up question an item needs before routing (e.g. paint type), or None."""
    return rules["items"][item_id].get("question")


def detail_options(rules, item_id):
    return list(rules["items"][item_id].get("options", {}))


def route(rules, item_id, detail=None):
    """The verified rule for a confirmed item. Items with a question need a valid answer."""
    item = rules["items"][item_id]
    if "options" not in item:
        return item["route"]
    if detail not in item["options"]:
        raise ValueError(f"{item['label']} needs an answer first: {item['question']}")
    return item["options"][detail]


def intersect(hours_a, hours_b):
    return [[max(a, c), min(b, d)] for a, b in hours_a for c, d in hours_b if max(a, c) < min(b, d)]


def visit_status(rules, facility_id, day):
    """What the published schedule says about one facility on one date.

    Returns {"status": "open" | "closed" | "uncertain", "reason": str, "hours": [[open, close], ...]}.
    "uncertain" means hours would apply, but the day is a holiday with no published hours.
    Facilities with "event_dates" are open only on those dates (one-day events).
    """
    facility = rules["facilities"][facility_id]
    holidays = rules.get("holidays", {})
    iso = day.isoformat()
    if iso in facility.get("short_days", {}):   # the site may open briefly, but not for its usual hours
        return {"status": "closed", "reason": f"short day: {facility['short_days'][iso]}", "hours": []}
    if iso in facility.get("closures", []):
        return {"status": "closed", "reason": "published closure", "hours": []}
    yesterday = (day - timedelta(days=1)).isoformat()
    if facility.get("closed_after_monday_holiday") and day.weekday() == 1 and yesterday in holidays:
        return {"status": "closed", "reason": f"closed the Tuesday after {holidays[yesterday]}", "hours": []}
    if "event_dates" in facility:
        hours = facility["event_dates"].get(iso, [])
        if not hours:
            return {"status": "closed", "reason": "no drop-off day scheduled then", "hours": []}
        open_reason = "scheduled one-day event"
    else:
        hours = facility["regular_hours"].get(DAYS[day.weekday()], [])
        if not hours and DAYS[day.weekday()] in facility.get("unplanned_days", {}):
            return {"status": "closed", "hours": [], "reason": f"OneTrip doesn't plan {DAY_NAMES[day.weekday()]}s here, but it may be "
                                                               f"open: {facility['unplanned_days'][DAYS[day.weekday()]]}"}
        if not hours:
            return {"status": "closed", "reason": f"not open on {DAY_NAMES[day.weekday()]}s", "hours": []}
        open_reason = ("regular hours, no published closure that day" if facility.get("closures_checked", True)
                       else "regular hours; OneTrip hasn't checked this site's holiday closures")
    if iso in holidays:
        return {"status": "uncertain", "reason": f"{holidays[iso]}: OneTrip doesn't have holiday hours for this day",
                "hours": hours}
    return {"status": "open", "reason": open_reason, "hours": hours}


def route_status(rules, rule, day):
    """Like visit_status, but for one item's route, which may only be accepted on certain dates."""
    status = visit_status(rules, rule["facility"], day)
    only = rule.get("only_dates")
    if only is not None and status["status"] != "closed":
        hours = intersect(status["hours"], only.get(day.isoformat(), []))
        if not hours:
            return {"status": "closed", "reason": rule.get("only_reason", "not accepted that day"), "hours": []}
        status = {**status, "hours": hours}
    return status


def next_open_day(rules, facility_id, after, horizon=60):
    """The next date (after `after`) when the facility is confirmed open, or (None, None)."""
    return next_route_day(rules, {"facility": facility_id}, after, horizon)


def next_route_day(rules, rule, after, horizon=60):
    for offset in range(1, horizon + 1):
        day = after + timedelta(days=offset)
        status = route_status(rules, rule, day)
        if status["status"] == "open":
            return day, status
    return None, None


def is_dated(rules, rule):
    """True when the route only works on specific dates (a one-day event or paint days)."""
    return "only_dates" in rule or "event_dates" in rules["facilities"][rule["facility"]]


def build_plan(rules, confirmed, day=None, today=None):
    """Group confirmed items by where they go.

    `confirmed` is a list of dicts with keys: text, item, detail. `day` is an optional visit date;
    `today` (default: the real date) decides which dated events are still upcoming.
    Returns a dict with:
      stops: facilities to visit, each with the items to bring (and, with a day, its status)
      not_this_day: with a day, items whose stops are closed then, with the next confirmed opening
      home: items that need no trip (trash or curbside cart)
      check_first: items OneTrip won't route (unverified, unsupported, or no upcoming date)
      shared_windows: without a day, weekly times when every regular-hours stop is open
      day_windows: with a day, times that day when every stop is open (None if one stop)
    With a day, each item may use its main stop or a listed alternative; OneTrip picks the
    combination with the fewest stops open that day. An alternative marked "backup" (the county
    site behind a town's own) is used only when the main stop is closed.
    """
    today = today or date.today()
    home, check_first, facility_lines = [], [], []
    for entry in confirmed:
        rule = route(rules, entry["item"], entry.get("detail"))
        line = {**entry, "label": rules["items"][entry["item"]]["label"], **rule}
        if rule["type"] == "facility":
            facility_lines.append((line, [rule] + list(rule.get("alternatives", []))))
        elif rule["type"] == "home":
            home.append(line)
        else:  # "verify" or "none"
            check_first.append(line)

    plan = {"day": day, "home": home, "check_first": check_first, "not_this_day": [],
            "stops": [], "shared_windows": None, "day_windows": None}
    if day is None:
        return _plan_any_day(rules, plan, facility_lines, today)
    return _plan_for_day(rules, plan, facility_lines, day)


def _with_option(line, option):
    """The item line, switched to one of its route options."""
    return {**line, **{k: v for k, v in option.items() if k != "alternatives"}}


def _plan_any_day(rules, plan, facility_lines, today):
    stops = {}
    for line, options in facility_lines:
        chosen = None
        for option in options:
            if not is_dated(rules, option):
                chosen = _with_option(line, option)
                break
            next_day, status = next_route_day(rules, option, today - timedelta(days=1))
            if next_day:
                chosen = {**_with_option(line, option), "next_date": (next_day, status)}
                break
        if chosen is None:
            facility = rules["facilities"][line["facility"]]
            later = sorted(d for d in facility.get("event_dates", {}) if d >= today.isoformat())
            if later:  # a published date exists, just beyond the 60-day planning window
                when = date.fromisoformat(later[0]).strftime("%A, %B %-d, %Y")
                note = f"The next {facility['name']} is {when}, more than 60 days away. Check back closer to the date."
            else:
                note = f"OneTrip found no upcoming date for the {facility['name']}."
            plan["check_first"].append({**line, "type": "verify", "why": f"{line['why']} {note}"})
            continue
        stops.setdefault(chosen["facility"], []).append(chosen)
    plan["stops"] = [{"facility_id": fid, "facility": rules["facilities"][fid], "items": items}
                     for fid, items in stops.items()]
    weekly = [s["facility"]["regular_hours"] for s in plan["stops"] if "event_dates" not in s["facility"]]
    plan["shared_windows"] = shared_windows(weekly) if len(weekly) > 1 else None
    return plan


def _plan_for_day(rules, plan, facility_lines, day):
    choosable = []
    for line, options in facility_lines:
        open_options = [(o, s) for o in options if (s := route_status(rules, o, day))["status"] != "closed"]
        open_options = [(o, s) for o, s in open_options if not o.get("backup")] or open_options  # backups only if nothing else is open
        if open_options:
            choosable.append((line, open_options))
            continue
        nexts = [n for o in options if (n := next_route_day(rules, o, day))[0]]
        next_open = min(nexts, key=lambda n: n[0]) if nexts else (None, None)
        reason = route_status(rules, options[0], day)["reason"]
        _add_not_this_day(plan, rules, line, reason, next_open)

    # Fewest stops: try every combination of open options (small lists, so this is quick).
    best = None
    for combo in itertools.product(*(opts for _, opts in choosable)):
        key = (len({o["facility"] for o, _ in combo}), sum(opts.index(c) for (_, opts), c in zip(choosable, combo)))
        if best is None or key < best[0]:
            best = (key, combo)
    stops = {}
    for (line, _), (option, status) in zip(choosable, best[1] if best else []):
        stops.setdefault(option["facility"], []).append((_with_option(line, option), status))
    for fid, entries in stops.items():
        hours = entries[0][1]["hours"]
        for _, status in entries[1:]:
            hours = intersect(hours, status["hours"]) or hours
        uncertain = [s for _, s in entries if s["status"] == "uncertain"]
        status = {**(uncertain[0] if uncertain else entries[0][1]), "hours": hours}
        plan["stops"].append({"facility_id": fid, "facility": rules["facilities"][fid],
                              "items": [e for e, _ in entries], "status": status})
    plan["stops"].sort(key=lambda s: max(end for _, end in s["status"]["hours"]))  # closes first, goes first
    if len(plan["stops"]) > 1:
        weekday = DAYS[day.weekday()]
        plan["day_windows"] = [(start, end) for _, start, end in
                               shared_windows([{weekday: s["status"]["hours"]} for s in plan["stops"]])]
    return plan


def _add_not_this_day(plan, rules, line, reason, next_open):
    for entry in plan["not_this_day"]:
        if entry["facility_id"] == line["facility"] and entry["status"]["reason"] == reason and entry["next_open"] == next_open:
            entry["items"].append(line)
            return
    plan["not_this_day"].append({"facility_id": line["facility"], "facility": rules["facilities"][line["facility"]],
                                 "items": [line], "status": {"reason": reason}, "next_open": next_open})


def shared_windows(hours_list):
    """Times when every facility is open, as (day, start, end) tuples.

    Each item in `hours_list` maps a day ("Tue") to a list of [open, close] pairs.
    Times are zero-padded "HH:MM" strings, so comparing them as text works.
    """
    windows = []
    for day in DAYS:
        open_now = [("00:00", "24:00")]
        for hours in hours_list:
            open_now = [
                (max(a_start, b_start), min(a_end, b_end))
                for a_start, a_end in open_now
                for b_start, b_end in hours.get(day, [])
                if max(a_start, b_start) < min(a_end, b_end)
            ]
        windows += [(day, start, end) for start, end in open_now]
    return windows
