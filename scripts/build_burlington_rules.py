"""Build one rules file per Burlington County town from data/burlington/towns.json.

towns.json holds what each town's official 2026-27 recycling brochure says (read 2026-12-14, every field
checked a second time against the brochure). The county parts (hazardous waste facility, battery and aerosol
rules) are the same for every town and come from Chesterfield's verified rules file, data/rules.json.

A town item goes to the town's drop-off site only when the brochure lists it there and the site has hours
that apply every week. Anything else is "verify": OneTrip says the brochure doesn't list it and who to ask.

Usage: python scripts/build_burlington_rules.py   (writes data/burlington/<geoid>.json and updates
data/nj/statewide.json's verified_towns)
"""
import copy
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_items  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "burlington"
CHESTERFIELD = "3400512670"
CHECKED = "2026-12-15"  # last full re-check of every town's own page against its record
TOWN_ITEMS = {  # OneTrip item -> (brochure accept key, plain name for messages)
    "laptop": ("electronics", "computers or laptops"),
    "electronics": ("electronics", "TVs or other electronics"),
    "plastic_bags": ("plastic_bags", "plastic bags"),
    "textiles": ("textiles", "clothes or textiles"),
    "yard_waste": ("yard_waste", "brush or leaves"),
}
COUNTY_FLAGS = ("Hazardous waste facility holidays", "Acceptable-items PDF date", "Latex paint (updated 2026-11-09)",
                "Aerosol cans that aren't empty")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def usable(site):
    return any(site.get("regular_hours", {}).values())


def closures_known(site):
    """True only when the town published a closing date that is still ahead. An old list says nothing about next week."""
    return any(d >= CHECKED for d in site.get("closures") or [])


# A town that says "closed holidays" without dates is surely closed on these. Other holidays stay "call first".
SURE_HOLIDAYS = ["2026-12-25", "2027-01-01", "2027-11-25", "2027-12-25"]


def all_closures(site):
    return sorted(set(site.get("closures") or []) | set(SURE_HOLIDAYS if site.get("closed_holidays") else []))


def day_notes(site):
    """Days the planner skips on purpose, with the reason people see: odd Saturdays, and days with short hours."""
    return {k: site[k] for k in ("unplanned_days", "short_days") if site.get(k)}


def add_county_options(rules, county):
    """Where a town stop replaced a county stop, keep the county as a backup for days the town is closed."""
    for item, info in rules["items"].items():
        pairs = ([(info["options"][k], county[item]["options"][k]) for k in info["options"]] if "options" in info
                 else [(info["route"], county[item]["route"])])
        for route, fallback in pairs:
            if route["type"] == fallback["type"] == "facility" and route["facility"] != fallback["facility"]:
                sites = [fallback, *fallback.get("alternatives", [])]   # a county program held at several sites
                route["alternatives"] = [{**{k: v for k, v in copy.deepcopy(o).items() if k != "alternatives"}, "backup": True}
                                         for o in sites]


def add_item_notes(town, rules, sources):
    """Adds a town's own limits ("flat screen monitors only") to the items they are about. Keys: "item" or "item|option"."""
    for key, text in (town.get("item_notes") or {}).items():
        item, _, option = key.partition("|")
        info = rules["items"][item]
        route = info["options"][option] if option else info["route"]
        route["why"] = f"{route['why']} {text}"
        route["sources"] = list(dict.fromkeys(route["sources"] + sources))


def eligibility(site, where="brochure"):
    """Who may use the site, as a list of sentences. The checkers sometimes returned one string."""
    lines = site.get("eligibility") or []
    lines = [lines] if isinstance(lines, str) else list(lines)
    lines = [l for l in lines if "does not say who may use" not in l]
    return lines or [f"Who may use this site isn't stated in the town's {where}. Check signage at the site."]


def site_address(site, town):
    printed = site["address_printed"].strip().rstrip(".").replace(" • ", ", ")
    if printed.isupper():
        printed = printed.title()
    if site.get("city_printed"):
        return printed if "NJ" in printed else printed + ", NJ"
    place = re.sub(r" (Township|Borough|City|Town)$", "", town["name"])
    return f"{printed}, {place}, NJ"


def build(town, base, recs):
    new_items.offer(town, recs)
    rules = copy.deepcopy(base)
    name = town["name"]
    brochure = f"{slug(name)}_brochure"
    contact = town.get("recycling_contact") or "the township"
    ask = f"Ask {name} recycling: {contact}." if town.get("recycling_contact") else f"Ask {name} about it."
    rules["region"] = f"{name}, Burlington County, NJ"
    rules["town"] = {"name": name, "county": "Burlington County", "geoid": town["geoid"]}
    rules["fallback_contact"] = ("Check burlcorecycles.com, call Burlington County recycling at (609) 499-1001"
                                 + (f", ask {name} recycling at {town['recycling_contact']}" if town.get("recycling_contact") else "")
                                 + ", or use the free Recycle Coach app.")
    sources = {k: v for k, v in base["sources"].items() if not k.startswith("chesterfield_")}
    sources[brochure] = {"title": town["source"]["title"], "url": town["source"]["url"], "last_checked": "2026-12-14"}
    page = []
    if town.get("town_page"):
        page = [f"{slug(name)}_website"]
        sources[page[0]] = {**town["town_page"], "last_checked": CHECKED}
        if town.get("town_page_2"):
            page.append(f"{slug(name)}_website_2")
            sources[page[1]] = {**town["town_page_2"], "last_checked": CHECKED}
    rules["sources"] = {brochure: sources.pop(brochure), **sources}

    facilities = {"county_hhw": base["facilities"]["county_hhw"]}
    flags = [f for f in base["verification_flags"] if f["topic"] in COUNTY_FLAGS]
    site_ids = []
    item_stops = {}  # (site, accept key) -> facility with that item's own hours
    for i, site in enumerate(town["sites"]):
        fid = f"{slug(name)}_dropoff" + (f"_{i + 1}" if i else "")
        notes = list(site.get("schedule_notes") or [])
        if site.get("hours_quote"):
            notes.insert(0, f"Hours as printed: {site['hours_quote'].strip()}")
        facility = {
            "name": site["name"],
            "address": site_address(site, town),
            "where": site.get("where") or "",
            "regular_hours": site.get("regular_hours") or {},
            "phone": site.get("phone"),
            "sources": [brochure] + page,
            "schedule_notes": notes,
            "closures": all_closures(site),
            "closures_checked": closures_known(site),
            "eligibility_known": bool(site.get("eligibility_known")),
            "eligibility": eligibility(site),
            "prep": list(site.get("prep") or []),
            **day_notes(site),
        }
        if site.get("closures_note"):
            facility["closures_note"] = site["closures_note"]
        facilities[fid] = facility
        site_ids.append((fid, site))
        for j, extra in enumerate(site.get("item_hours") or []):
            xid = f"{fid}_hours_{j + 1}"
            facilities[xid] = dict(copy.deepcopy(facility), name=extra["name"], regular_hours=extra["hours"],
                                   schedule_notes=[extra["note"]] + notes[:1])  # its own note + the hours as printed
            for key in extra["keys"]:
                item_stops[(fid, key)] = xid
        if not site.get("city_printed"):
            flags.append({"topic": f"{site['name']} address",
                          "detail": f"The brochure prints \"{site['address_printed'].strip()}\" without a town name. "
                                    f"OneTrip adds {facility['address'].split(', ', 1)[1]} for directions.",
                          "source": brochure})
        if not usable(site):
            flags.append({"topic": f"{site['name']} hours",
                          "detail": "The brochure gives no hours that apply every week, so OneTrip doesn't plan "
                                    "stops there. Items it takes are shown as 'check first'.",
                          "source": brochure})
    for decision in town.get("dropday_decisions") or []:
        flags.append({"topic": "How OneTrip reads this brochure", "detail": decision, "source": brochure})
    rules["facilities"] = facilities
    rules["verification_flags"] = flags

    def at_site(key):
        hit = next(((fid, s) for fid, s in site_ids if usable(s) and (s.get("accepts") or {}).get(key) is True), None)
        return (item_stops.get((hit[0], key), hit[0]), hit[1]) if hit else None

    def listed_unusable(key):
        return next((s for _, s in site_ids if not usable(s) and (s.get("accepts") or {}).get(key) is True), None)

    items = rules["items"]
    for item, (key, plain) in TOWN_ITEMS.items():
        if item == "yard_waste":
            plain = town.get("yard_waste_takes") or plain
        hit = at_site(key)
        if hit:
            fid, site = hit
            why = f"The {name} drop-off site accepts {plain}."
            if item == "plastic_bags":
                why += " Keep them out of your curbside cart: carts with plastic bags will not be collected."
            items[item]["route"] = {"type": "facility", "facility": fid, "why": why, "sources": [brochure]}
            continue
        odd = listed_unusable(key)
        if odd:
            why = (f"{name}'s brochure lists {plain} at {odd['name']}, but gives no hours that apply every week "
                   f"({odd.get('hours_quote', '').strip()}). Check before you go. {ask}")
        elif key == "electronics" and town.get("electronics_elsewhere"):
            why = ("Computers and TVs are banned from New Jersey landfills, so don't put them out with the trash. "
                   f"{name}'s brochure doesn't list them at a town drop-off; it points to burlcorecycles.com or "
                   "(609) 499-1001 for recycling options.")
        else:
            why = f"{name}'s 2026-27 recycling brochure doesn't list a drop-off for {plain}, so OneTrip won't guess. {ask}"
            if item == "plastic_bags":
                why += " Keep them out of your curbside cart: carts with plastic bags will not be collected."
        items[item]["route"] = {"type": "verify", "why": why, "sources": [brochure]}

    lead = items["battery"]["options"]["Car, truck, or other lead-acid"]
    hit = at_site("lead_acid_battery")
    if hit:
        items["battery"]["options"]["Car, truck, or other lead-acid"] = {
            "type": "facility", "facility": hit[0],
            "why": f"The {name} drop-off site accepts automotive batteries. It is illegal to put lead-acid batteries "
                   "in the trash. The county facility also takes them.",
            "sources": [brochure, "county_battery_pdf"],
            "alternatives": [{"type": "facility", "facility": "county_hhw", "backup": True, "sources": ["county_battery_pdf"],
                              "why": "The county facility accepts car and other lead-acid batteries. It is illegal to put them in the trash."}]}
    else:
        items["battery"]["options"]["Car, truck, or other lead-acid"] = {
            "type": "facility", "facility": "county_hhw",
            "why": "The county facility accepts car and other lead-acid batteries. It is illegal to put them in the trash.",
            "sources": ["county_battery_pdf"]}
    del lead

    cardboard_site = at_site("cardboard_paper")
    items["cardboard_paper"]["route"] = {
        "type": "home",
        "why": "No trip needed: put it in your curbside recycling cart clean, dry, empty, and loose (never bagged), "
               "with cardboard flattened." + (f" The {name} drop-off site also takes paper and cardboard." if cardboard_site else ""),
        "sources": [brochure]}

    # Everything else that cited Chesterfield's brochure cites this town's brochure (same county-printed wording).
    text = json.dumps(items).replace('"chesterfield_brochure"', f'"{brochure}"')
    rules["items"] = json.loads(text)
    add_item_notes(town, rules, page)
    new_items.add(rules, "burlington", town["geoid"], recs, lambda kind: (at_site(kind) or [None])[0], ask)
    return rules


def main():
    base = json.loads((DATA / "rules.json").read_text(encoding="utf-8"))
    towns = json.loads((OUT / "towns.json").read_text(encoding="utf-8"))["towns"]
    statewide_path = DATA / "nj" / "statewide.json"
    statewide = json.loads(statewide_path.read_text(encoding="utf-8"))
    verified = {CHESTERFIELD: "rules.json"}
    verified.update({g: f for g, f in statewide["verified_towns"].items() if not f.startswith("burlington/")})
    built, recs = 0, new_items.records()
    county_level = json.loads((OUT / "towns.json").read_text(encoding="utf-8"))["county_level_only"]
    for town in towns:
        if town["geoid"] == CHESTERFIELD or town["geoid"] in county_level:
            continue
        assert any(usable(s) for s in town["sites"]), town["name"]
        rules = build(town, base, recs)
        (OUT / f"{town['geoid']}.json").write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        verified[town["geoid"]] = f"burlington/{town['geoid']}.json"
        built += 1
    statewide["verified_towns"] = verified
    statewide_path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"built {built} town rules files; {len(verified)} verified towns")


if __name__ == "__main__":
    main()
