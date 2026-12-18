"""County-level trip planning for hazardous waste, in towns OneTrip hasn't verified.

A county qualifies when it is confirmed (places.county_confirmed) and at least one of its sites in
data/nj/county_hhw.json has structured `regular_hours`. For a town in such a county, this module builds a
rules dict in the same shape as a verified town's rules file, so rules.build_plan can plan it:

- an item goes to a county site only when the county's page lists it as accepted;
- everything else (town items, items the page refuses or doesn't mention) goes to "Needs checking";
- the town's own drop-off site, curbside rules and holiday hours are never assumed.

The model is not involved: it only names the item, which the user confirms first.
"""

import places as pl
import rules as rl

SCOPE = "county"


# Added 2026-12-15 from each town's own pages, not from the county hazardous waste lists.
TOWN_BY_TOWN = {"bottles_cans", "light_bulbs", "tires", "metal_appliances", "propane_tank"}


def keys_for(item, detail):
    """Which county accept-list keys a confirmed item maps to. [] means it isn't a county hazardous-waste item."""
    detail = detail or ""
    if item == "paint":
        return {"Oil-based": ["paint_oil"], "Latex or water-based": ["paint_latex"]}.get(detail, ["paint_oil", "paint_latex"])
    if item == "battery":
        for start, key in (("Alkaline", "battery_alkaline"), ("Rechargeable", "battery_rechargeable"), ("Car", "battery_lead_acid")):
            if detail.startswith(start):
                return [key]
        return ["battery_alkaline", "battery_rechargeable", "battery_lead_acid"]
    return {"motor_oil": ["motor_oil"], "household_chemicals": ["household_chemicals"], "aerosol_can": ["aerosol_can"],
            "laptop": ["electronics"], "electronics": ["electronics"]}.get(item, [])


def plannable(program, on):
    """Whether OneTrip can plan county-level trips for this county on the date `on`."""
    return (pl.county_confirmed(program, on) and "facility" in program["kind"]
            and any(site.get("regular_hours") for site in program["sites"]))


def _route(item, detail, program, county, site_ids, source_ids):
    """One item's route at county level. Never routes an item the county's page doesn't list as accepted."""
    if item == "not_supported":
        return {"type": "none", "why": "OneTrip doesn't have a policy for this item, so it won't guess.", "sources": []}
    keys = keys_for(item, detail)
    if item in TOWN_BY_TOWN:
        return {"type": "verify", "sources": [],
                "why": "OneTrip checks this item town by town and hasn't checked your town's policy for it. "
                       "Check your town's policies in Recycle Coach."}
    if not keys:
        return {"type": "verify", "sources": [],
                "why": "This isn't a county hazardous waste item, so OneTrip doesn't plan it at county level. "
                       "Check your town's policies in Recycle Coach."}
    if item == "aerosol_can" and (detail or "").startswith("Spray paint") and "spray_paint" in program["accepts"]:
        keys = ["spray_paint"]                       # the county's list names spray paint itself
    who = program.get("short_name") or county       # the body whose page this is (e.g. SCMUA)
    names = dict(pl.COUNTY_HHW["accept_keys"], spray_paint="Spray paint")
    said = {k: program["accepts"].get(k) for k in keys}
    notes = " ".join(dict.fromkeys(program["accept_notes"][k] for k in keys if k in program["accept_notes"]))
    notes = f" {notes}" if notes else ""
    if item == "aerosol_can" and (detail or "").startswith("Empty") and not program.get("takes_empty_cans"):
        return {"type": "verify", "sources": source_ids,
                "why": "Empty cans aren't covered by the county's hazardous waste list. Ask your town." + notes}
    if all(v is True for v in said.values()):
        return {"type": "facility", "facility": site_ids[0],
                "alternatives": [{"type": "facility", "facility": s, "why": f"{who}'s page lists this as accepted."
                                  + notes, "sources": source_ids} for s in site_ids[1:]],
                "why": f"{who}'s page lists this as accepted." + notes, "sources": source_ids}
    if all(k in program.get("events_only", []) for k in keys):
        why = (f"{who}'s year-round site doesn't take this. It's taken only at the county's hazardous waste "
               "collection events." + notes)
    elif all(v is False for v in said.values()):
        why = f"{who}'s page says not to bring this." + notes
    elif all(v is None for v in said.values()):
        why = f"The {county} page OneTrip read doesn't say whether this is accepted. Ask before you go." + notes
    else:
        parts = [f"{names[k].lower()}: " + {True: "accepted", False: "not accepted", None: "not stated"}[v]
                 for k, v in said.items()]
        why = f"{who} takes some types and not others ({'; '.join(parts)}). Check the label and ask if unsure." + notes
    return {"type": "verify", "why": why, "sources": source_ids}


def county_rules(geoid, base, on):
    """A rules dict for county-level planning in an unverified town, or None if its county doesn't qualify.

    `base` is a verified town's rules (for item labels, questions and the holiday list); `on` is today."""
    program = pl.county_program(geoid)
    if not plannable(program, on):
        return None
    county = pl.TOWNS[geoid]["county"]
    _, info = pl.county_info(geoid)
    source_ids = [f"county_{i}" for i in range(len(program["sources"]))]
    sources = {sid: src for sid, src in zip(source_ids, program["sources"])}
    sites = [s for s in program["sites"] if s.get("regular_hours")]
    site_ids = [f"county_site_{i}" for i in range(len(sites))]
    facilities = {}
    # Rules that apply only at the county's one-day events don't belong on a year-round stop.
    eligibility = [w for w in program["who"] if not w.lower().startswith("at the hazardous waste event")]
    for sid, site in zip(site_ids, sites):
        notes = list(site.get("schedule_notes", []))
        if site.get("note") and not any(site["note"].rstrip(".") in n for n in notes):
            notes.append(site["note"])
        facilities[sid] = {
            "name": site["name"], "address": site["address"], "where": f"Run by {program['run_by']}",
            "regular_hours": site["regular_hours"], "phone": program.get("phone", ""), "sources": source_ids,
            "schedule_notes": notes, "closures": list(site.get("closures", [])),
            # Without a published closure list from the county, OneTrip can't call any day a confirmed opening.
            "closures_checked": bool(site.get("closures")),
            "closed_after_monday_holiday": site.get("closed_after_monday_holiday", False),
            "eligibility_known": True, "eligibility": eligibility, "prep": []}
    items = {}
    for item_id, spec in base["items"].items():
        entry = {"label": spec["label"]}
        if "options" in spec:
            entry["question"] = spec["question"]
            entry["options"] = {opt: _route(item_id, opt, program, county, site_ids, source_ids) for opt in spec["options"]}
        else:
            entry["route"] = _route(item_id, None, program, county, site_ids, source_ids)
        items[item_id] = entry
    return {
        "scope": SCOPE,
        "region": f"{pl.town_name(geoid)}, {county}, NJ (county level only)",
        "town": {"name": pl.town_name(geoid), "county": county, "geoid": geoid},
        "fallback_contact": f"Check your town's policies in Recycle Coach for {county}: {info['recycle_coach_url']}",
        "sources": sources, "facilities": facilities, "items": items,
        "holidays": dict(base.get("holidays", {})), "verification_flags": []}


def build(geoid, base, confirmed, day, on):
    """The county-level plan and its rules, or (None, None)."""
    rules = county_rules(geoid, base, on)
    if rules is None:
        return None, None
    return rl.build_plan(rules, confirmed, day, on), rules
