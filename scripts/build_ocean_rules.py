"""Build one rules file per Ocean County town from data/ocean/towns.json and data/ocean/county.json.

Every Ocean County resident may use the county's two recycling centers (Northern, Lakewood; Southern, Manahawkin),
so every town gets a full trip from county sources. A town's own drop-off is used for an item only when the town's
official site lists that item there, with a street address and hours that apply every week. Each town plans with
its nearer county center ("county_center" in towns.json); both centers take the same items with the same hours.

Facts come from the county's 2026 Recycling Guide and its web pages (read and re-checked 2026-12-14). Where county
sources disagree, the rule below says so instead of picking one.

Usage: python scripts/build_ocean_rules.py   (writes data/ocean/<geoid>.json, updates statewide.json's verified_towns)
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_items  # noqa: E402
from build_burlington_rules import add_county_options, add_item_notes, all_closures, closures_known, day_notes, eligibility, slug, usable  # noqa: E402  same town-site rules as Burlington

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "ocean"
CHECKED = "2026-12-14"
WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
SPECIAL_HOURS = {d: [["07:30", "15:00"]] for d in WEEK}  # guide: "Mon-Sat 7:30 am to 3:00 pm"
DROPOFF_HOURS = {d: [["07:30", "19:00"]] for d in WEEK}  # guide + Facilities page: "Mon-Sat 7:30 am to 7 pm"

SOURCES = {
    "ocean_guide_2026": ("Ocean County Recycling Guide 2026 (PDF)",
                         "https://www.co.ocean.nj.us/WebContentFiles/011bd681-75e0-4515-9440-4d395b6c6fd5.pdf"),
    "ocean_facilities": ("Ocean County Solid Waste: Our Facilities", "https://co.ocean.nj.us/SolidWaste/frmFacilities.aspx"),
    "ocean_guides_page": ("Ocean County: Download the Recycling Guides (all 33 towns follow the same guidelines)",
                          "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=12632da1-109a-4774-b31f-63dbde5545ab"),
    "ocean_faq": ("Ocean County Solid Waste: Frequently Asked Questions", "https://www.co.ocean.nj.us/OC/SolidWaste/frmFAQ.aspx"),
    "ocean_electronics": ("Ocean County Electronics Recycling Program",
                          "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=de526036-a6e4-4177-9de5-39bba8233a16"),
    "ocean_batteries": ("Ocean County: Batteries",
                        "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=ba0b79eb-4627-4906-a7b5-805b5e9756cf"),
    "ocean_paint": ("Ocean County Paint Recycling Program",
                    "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=790ae3d9-6585-4ed5-bc18-6352e31bceb4"),
    "ocean_oil": ("Ocean County: Motor Oil & Filters",
                  "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=df7862ea-f7d3-44d6-9fee-875a9a540371"),
    "ocean_leaves": ("Ocean County: Leaves & Brush",
                     "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=417c62b7-54b4-42e6-97c6-856ac0133f70"),
    "ocean_clothing": ("Ocean County: Clothing",
                       "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=D11A2A51-E07E-4409-B494-E1C4779DE4FC"),
    "ocean_bags": ("Ocean County: Reusable bags and plastic film",
                   "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=5a5860e8-28d9-48db-ab89-b7a4f8317396"),
    "ocean_hhw": ("Ocean County Household Hazardous Waste Program registration", "https://www.co.ocean.nj.us/OC/SolidWaste/frmHHWP.aspx"),
}
CENTER_ELIGIBILITY = [
    "Ocean County residents and taxpayers. Saturdays are residents only, no commercial use.",
    "Paint, motor oil and antifreeze: residents only, no businesses or contractors. Up to 5 gallons of oil and 5 of antifreeze per day.",
]
HOLIDAY_NOTE = ("The county lists holiday closures without years (its FAQ), and the two centers' lists differ, so OneTrip "
                "can't promise holiday dates. Call 732-506-5047 before going on a holiday.")


def center(name, address, where, hours, sources, notes):
    return {"name": name, "address": address, "where": where, "regular_hours": hours, "phone": "732-506-5047",
            "sources": sources, "schedule_notes": notes + [HOLIDAY_NOTE], "closures": [], "closures_checked": False,
            "eligibility_known": True, "eligibility": CENTER_ELIGIBILITY, "prep": []}


FACILITIES = {
    "north": {
        "special": center("Ocean County Northern Recycling Center (Special Waste)", "601 New Hampshire Ave, Lakewood, NJ 08701",
                          "Special Waste Building 68", SPECIAL_HOURS, ["ocean_guide_2026", "ocean_electronics"],
                          ["The Southern Recycling Center (379 Haywood Rd, Manahawkin) takes the same items with the same hours."]),
        "brush": center("Ocean County Northern Recycling Center (Brush & Leaves)", "535 South Oberlin Ave, Lakewood, NJ",
                        "Residential brush and leaves drop-off", SPECIAL_HOURS, ["ocean_guide_2026", "ocean_leaves"],
                        ["Brush under 4 inches across and unbagged leaves only. No grass clippings, weeds, vines, stumps or bamboo."]),
        "dropoff": center("Ocean County Northern Recycling Center (Resident Drop-off)", "601 New Hampshire Ave, Lakewood, NJ 08701",
                          "Resident recyclables drop-off area, clothing donation bins", DROPOFF_HOURS,
                          ["ocean_guide_2026", "ocean_facilities", "ocean_clothing"],
                          ["The county's clothing page calls these areas '24-hour'; OneTrip uses the narrower Mon-Sat 7:30 AM-7 PM "
                           "printed in the 2026 guide and on the Facilities page."]),
    },
    "south": {
        "special": center("Ocean County Southern Recycling Center (Special Waste)", "379 Haywood Rd, Manahawkin, NJ 08050",
                          "Special Waste Building 105", SPECIAL_HOURS, ["ocean_guide_2026", "ocean_electronics"],
                          ["The Northern Recycling Center (601 New Hampshire Ave, Lakewood) takes the same items with the same hours."]),
        "dropoff": center("Ocean County Southern Recycling Center (Resident Drop-off)", "350 Haywood Rd, Manahawkin, NJ 08050",
                          "Resident recyclables drop-off area, clothing donation bins. The Facilities page gives 350 Haywood Rd; "
                          "the 2026 guide lists the center at 379 Haywood Rd.", DROPOFF_HOURS,
                          ["ocean_guide_2026", "ocean_facilities", "ocean_clothing"],
                          ["The county's clothing page calls these areas '24-hour'; OneTrip uses the narrower Mon-Sat 7:30 AM-7 PM "
                           "printed in the 2026 guide and on the Facilities page."]),
    },
}
FACILITIES["south"]["brush"] = dict(copy.deepcopy(FACILITIES["south"]["special"]),
                                    name="Ocean County Southern Recycling Center (Brush & Leaves)",
                                    sources=["ocean_guide_2026", "ocean_leaves"],
                                    schedule_notes=["Brush under 4 inches across and unbagged leaves only. No grass clippings, "
                                                    "weeds, vines, stumps or bamboo.", HOLIDAY_NOTE])

TOWN_ITEMS = {"laptop": ("electronics", "computers or laptops"), "electronics": ("electronics", "TVs or other electronics"),
              "plastic_bags": ("plastic_bags", "plastic bags"), "textiles": ("textiles", "clothes or textiles"),
              "yard_waste": ("yard_waste", "brush or leaves")}


def county_items(base_items):
    """Routes every Ocean County resident gets from county sources; town stops replace some of these per town."""
    items = copy.deepcopy(base_items)
    fac = lambda f, why, src, **kw: {"type": "facility", "facility": f, "why": why, "sources": src, **kw}
    elec = "The county's special waste drop-off takes TVs, computers, phones and other electronics. Large appliances aren't taken."
    items["laptop"]["route"] = fac("county_special", elec, ["ocean_guide_2026", "ocean_electronics"])
    items["electronics"]["route"] = fac("county_special", elec, ["ocean_guide_2026", "ocean_electronics"])
    items["plastic_bags"]["route"] = {
        "type": "verify", "sources": ["ocean_bags"],
        "why": "Ocean County says plastic bags and film aren't accepted in curbside recycling, and its recycling centers don't list "
               "them. Many grocery and big box stores take them back (the county names Stop & Shop). OneTrip has no confirmed "
               "drop-off with hours for them."}
    paint = "The county takes latex, oil-based, boat and spray paint at its special waste drop-off (residents only, up to 20 gallons a day)."
    items["paint"]["options"] = {k: fac("county_special", paint, ["ocean_guide_2026", "ocean_paint"]) for k in items["paint"]["options"]}
    b = items["battery"]["options"]
    b["Alkaline (AA, AAA, C, D)"] = {
        "type": "home", "sources": ["ocean_batteries", "ocean_guide_2026"],
        "why": "No trip needed: the county says standard alkaline batteries may go in household trash in New Jersey. Its 2026 guide "
               "also says Staples recycles them. Never put batteries in your recycling bin."}
    b["Rechargeable, lithium-ion, or button cell"] = fac(
        "county_special", "The county's special waste drop-off takes rechargeable, lithium and button cell batteries. Never put them in "
        "the trash or recycling bin.", ["ocean_guide_2026", "ocean_batteries"],
        prep=["Keep batteries dry. Put leaky batteries in a sealed plastic bag."])
    b["Car, truck, or other lead-acid"] = fac("county_special", "The county's special waste drop-off takes auto batteries.",
                                              ["ocean_guide_2026"])
    b["Not sure"] = {"type": "verify", "sources": ["ocean_guide_2026", "ocean_batteries"],
                     "why": "Never put any battery in the recycling bin. Alkaline can go in the trash; rechargeable and car batteries go "
                            "to the county's special waste drop-off. Check the label, or call the county at 732-506-5047."}
    items["motor_oil"]["route"] = fac("county_special", "The county takes motor oil, oil filters and antifreeze, up to 5 gallons each per "
                                      "day. Oil can't be mixed with gas, water or antifreeze.", ["ocean_guide_2026", "ocean_oil"])
    items["household_chemicals"]["route"] = {
        "type": "verify", "sources": ["ocean_hhw", "ocean_guide_2026"],
        "why": "Ocean County takes pesticides, pool chemicals and cleaners only at its household hazardous waste events, by "
               "appointment. The county says this year's program has concluded and hasn't posted 2027 dates. Check "
               "co.ocean.nj.us or call 732-506-5047."}
    items["textiles"]["route"] = fac("county_dropoff", "The county's resident drop-off areas have clothing and textile donation bins "
                                     "(no cost).", ["ocean_guide_2026", "ocean_clothing"])
    items["yard_waste"]["route"] = fac("county_brush", "The county takes brush (under 4 inches across) and unbagged leaves from "
                                       "residents.", ["ocean_guide_2026", "ocean_leaves"])
    items["cardboard_paper"]["route"] = {
        "type": "home", "sources": ["ocean_guide_2026", "ocean_guides_page"],
        "why": "No trip needed: put it in your curbside recycling loose, never bagged, with boxes flattened. Shredded paper doesn't go "
               "in the bin. All 33 Ocean County towns follow the same curbside guidelines."}
    aer = "The county takes aerosol cans at its special waste drop-off. Never put pressurized cans in your recycling bin."
    items["aerosol_can"]["options"] = {k: fac("county_special", aer, ["ocean_guide_2026"]) for k in items["aerosol_can"]["options"]}
    items["not_supported"]["route"] = {"type": "none", "sources": ["ocean_guide_2026"],
                                       "why": "OneTrip doesn't have a policy for this item yet, so it won't guess."}
    return items


def town_address(site, name):
    addr = (site.get("address") or "").strip().rstrip(".")
    if "NJ" not in addr:
        place = name.rsplit(" ", 1)[0]
        addr = f"{addr}, {place}, NJ"
    return addr


def build(town, base, recs):
    new_items.offer(town, recs)
    rules = copy.deepcopy(base)
    name = town["name"]
    rules["region"] = f"{name}, Ocean County, NJ"
    rules["town"] = {"name": name, "county": "Ocean County", "geoid": town["geoid"]}
    contact = town["dpw_phone_county_guide"]  # the county 2026 guide's "Contact Your Department of Public Works" list
    ask = f"Ask {name} public works: {contact}." if contact else f"Ask {name} public works."
    rules["fallback_contact"] = (f"Check co.ocean.nj.us/recycle, call Ocean County recycling at 732-506-5047"
                                 + (f", ask {name} public works at {contact}" if contact else "") + ", or use the free Recycle Coach app.")
    rules["sources"] = {k: {"title": t, "url": u, "last_checked": CHECKED} for k, (t, u) in SOURCES.items()}
    side = FACILITIES[town["county_center"]]
    facilities = {f"county_{k}": copy.deepcopy(v) for k, v in side.items()}
    flags = [{"topic": "Ocean County centers", "detail": f"OneTrip plans with the {'Southern' if town['county_center'] == 'south' else 'Northern'} "
              "Recycling Center, the nearer of the two. Both are open to every Ocean County resident and take the same items.",
              "source": "ocean_facilities"},
             {"topic": "County holiday hours", "detail": HOLIDAY_NOTE, "source": "ocean_faq"}]
    stops = {}  # accept key -> facility id
    for i, site in enumerate(town["sites"]):
        sid = f"{slug(name)}_source_{i + 1}"
        url = (site.get("source_url") or "").split(" ; ")[0].strip()
        if url:
            rules["sources"][sid] = {"title": site.get("source_title") or f"{name} recycling page", "url": url, "last_checked": CHECKED}
        if not (usable(site) and site.get("address") and url):
            continue
        fid = f"{slug(name)}_dropoff" + (f"_{i + 1}" if i else "")
        notes = ([f"Hours as published: {site['hours_quote'].strip()}"] if site.get("hours_quote") else []) + list(site.get("schedule_notes") or [])
        facility = {"name": site["name"], "address": town_address(site, name), "where": "" if (site.get("where") or "").split(",")[0] in site["address"] else (site.get("where") or ""),
                    "regular_hours": site["regular_hours"], "phone": site.get("phone"), "sources": [sid], "schedule_notes": notes,
                    "closures": all_closures(site), "closures_checked": closures_known(site),
                    "eligibility_known": bool(site.get("eligibility_known")), "eligibility": eligibility(site, "website"), "prep": list(site.get("prep") or []), **day_notes(site)}
        if site.get("closures_note"):
            facility["closures_note"] = site["closures_note"]
        facilities[fid] = facility
        for key, ok in (site.get("accepts") or {}).items():
            if ok is True and key not in stops:
                stops[key] = fid
        for j, extra in enumerate(site.get("item_hours") or []):
            xid = f"{fid}_hours_{j + 1}"
            facilities[xid] = dict(copy.deepcopy(facility), name=f"{site['name']} ({', '.join(extra['keys']).replace('_', ' ')} hours)",
                                   regular_hours=extra["hours"], schedule_notes=[extra["note"]] + notes[:1])
            for key in extra["keys"]:
                if stops.get(key) == fid:
                    stops[key] = xid
    for d in town.get("dropday_decisions") or []:
        flags.append({"topic": "How OneTrip reads this town's pages", "detail": d,
                      "source": next((k for k in rules["sources"] if k.startswith(slug(name))), "ocean_facilities")})
    items = rules["items"]
    for item, (key, plain) in TOWN_ITEMS.items():
        if key in stops:
            fid = stops[key]
            why = f"{name}'s own drop-off takes {plain}. The county's recycling centers take them too."
            if item == "plastic_bags":
                why = f"{name}'s own drop-off takes plastic bags. Keep them out of curbside recycling."
            items[item]["route"] = {"type": "facility", "facility": fid, "why": why, "sources": facilities[fid]["sources"]}
        elif item == "plastic_bags":
            items[item]["route"]["why"] += f" {ask}"
    if "lead_acid_battery" in stops:
        fid = stops["lead_acid_battery"]
        items["battery"]["options"]["Car, truck, or other lead-acid"] = {
            "type": "facility", "facility": fid, "sources": facilities[fid]["sources"],
            "why": f"{name}'s own drop-off takes car batteries. The county's special waste drop-off also takes them."}
    add_item_notes(town, rules, [k for k in rules["sources"] if k.startswith(f"{slug(name)}_source_")][:1])
    add_county_options(rules, base["items"])
    rules["facilities"] = facilities
    new_items.add(rules, "ocean", town["geoid"], recs, stops.get, ask)
    items = rules["items"]
    used = {o["facility"] for info in items.values() for r in (info["options"].values() if "options" in info else [info["route"]])
            for o in [r, *r.get("alternatives", [])] if o["type"] == "facility"}
    rules["facilities"] = {k: v for k, v in facilities.items() if k in used}
    rules["verification_flags"] = flags
    return rules


def main():
    chesterfield = json.loads((DATA / "rules.json").read_text(encoding="utf-8"))
    base = {"region": "", "fallback_contact": "", "sources": {}, "facilities": {}, "verification_flags": [],
            "items": county_items(chesterfield["items"]), "holidays": chesterfield["holidays"], "town": {}}
    towns = json.loads((OUT / "towns.json").read_text(encoding="utf-8"))["towns"]
    statewide_path = DATA / "nj" / "statewide.json"
    statewide = json.loads(statewide_path.read_text(encoding="utf-8"))
    verified = {g: f for g, f in statewide["verified_towns"].items() if not f.startswith("ocean/")}
    recs = new_items.records()
    for town in towns:
        rules = build(town, base, recs)
        (OUT / f"{town['geoid']}.json").write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        verified[town["geoid"]] = f"ocean/{town['geoid']}.json"
    statewide["verified_towns"] = verified
    statewide_path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"built {len(towns)} Ocean County rules files; {len(verified)} verified towns")


if __name__ == "__main__":
    main()
