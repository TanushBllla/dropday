"""The five item types added on 2026-12-15: bottles and cans, light bulbs, tires, scrap metal and appliances, propane tanks.

Every county builder calls `offer` before it lists a town's stops and `add` afterwards, so all towns get them the same way.
What each town says is in data/new_items.json: one record per town and kind of item, read from the town's own pages and the
county's on 2026-12-15 and checked by a second reader. A record's "mode" decides the route:

  curbside   the town's normal pickup takes it: no trip
  pickup     the town collects it if you arrange it: no trip
  trash      the town says household trash: no trip
  dropoff    the town's own site takes it, when that site has hours that apply every week
  county     the town refuses it or sends people to the county
  elsewhere  the town names a shop or private place only
  ask        the town's pages don't answer it

For the last three, OneTrip uses the county's site when the county's own pages say residents may bring the item there.
Otherwise the item goes to "Needs checking". Nothing is guessed.

Usage: python scripts/new_items.py   (adds the items to data/rules.json, data/rules_old_bridge.json and data/rules_sayreville.json; run it before
the county builders, which copy their item list from data/rules.json)
"""
import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHECKED = "2026-12-15"

TUBE, CFL, OTHER_BULB = "Fluorescent tube", "Compact fluorescent (CFL, the spiral kind)", "LED, halogen, or old-style"
COLD, WHITE, METAL = ("Fridge, freezer, AC, or dehumidifier", "Washer, dryer, stove, or dishwasher",
                      "Pipes, pots, tools, or other metal")
GRILL, CAMP, UNSURE = "Grill tank (about 20 pounds)", "Small camping cylinder", "Not sure"
# item -> label, question, and {option: kind of record}. The kinds are the keys in data/new_items.json.
ITEMS = {
    "bottles_cans": ("Bottles, jars, and food or drink cans", None, "bottles_cans"),
    "light_bulbs": ("Light bulb", "What kind of bulb is it?", {TUBE: "fluorescent", CFL: "fluorescent", OTHER_BULB: "other_bulbs"}),
    "tires": ("Car tires", None, "tires"),
    "metal_appliances": ("Scrap metal or large appliance", "What is it?",
                         {COLD: "appliance_coolant", WHITE: "appliance", METAL: "scrap_metal"}),
    "propane_tank": ("Propane tank", "What size is it?", {GRILL: "propane_tank", CAMP: "small_propane"}),
}
PLAIN = {"bottles_cans": "bottles and cans", "fluorescent": "fluorescent bulbs", "other_bulbs": "LED and older-style bulbs",
         "tires": "car tires", "scrap_metal": "scrap metal", "appliance": "large appliances",
         "appliance_coolant": "fridges, freezers and other cooling appliances", "propane_tank": "propane tanks",
         "small_propane": "small camping cylinders"}
HELP = {
    "light_bulbs": "Tubes and spiral CFLs contain a little mercury, so keep them out of the trash and recycling until you know where "
                   "they go. The type is usually printed on the base.",
    "metal_appliances": "Anything that cools (a fridge, freezer, AC or dehumidifier) holds a gas that must be removed, so it often goes "
                        "somewhere else. Check the label on the back.",
    "propane_tank": "Never put a propane tank in the trash or recycling, even if it's empty. Check the size on the label.",
}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def records():
    return json.loads((DATA / "new_items.json").read_text(encoding="utf-8"))["towns"]


# ---------- county sites every resident may use ----------

COUNTY_SOURCES = {
    "burlington": {
        "county_complex_rates": ("Burlington County: Disposal Rates, Forms and Procedures",
                                 "https://www.burlingtoncountynj.gov/905/Disposal-Rates-Forms-and-Procedures"),
        "county_complex_page": ("Burlington County: Solid Waste (Resource Recovery Complex)",
                                "https://www.burlingtoncountynj.gov/344/Resource-Recovery-Complex"),
        "county_bulbs": ("Burlington County: Fluorescent Lights", "https://www.burlingtoncountynj.gov/981/Fluorescent-Lights"),
        "county_tires": ("Burlington County: Tires", "https://www.burlingtoncountynj.gov/998/tires"),
        "county_unacceptable_page": ("Burlington County Hazardous Waste: Unacceptable Items",
                                     "https://www.burlingtoncountynj.gov/359/Unacceptable-Items"),
    },
    "ocean": {
        "ocean_bulbs": ("Ocean County: Fluorescent & LED bulbs",
                        "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=7badfeef-21cb-4e0c-a414-f1d61f8ad1e7"),
        "ocean_tires": ("Ocean County: Tires",
                        "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=b90e93a3-28f7-4f94-9bb9-36db366be1f2"),
        "ocean_metal": ("Ocean County: Scrap metal",
                        "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=2ed1e609-ab74-4d52-a89a-2d45d622af44"),
        "ocean_appliances": ("Ocean County: Appliances",
                             "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=07fbdec0-d9d4-4ae0-b847-d93b53ed5c7a"),
        "ocean_propane": ("Ocean County: Propane tanks",
                          "https://www.co.ocean.nj.us/OC/SolidWaste/frmRegContentSW.aspx?ID=a08f62e6-6751-45c5-9518-a4d3888c58a4"),
    },
    "sussex": {
        "scmua_rates_2027": ("SCMUA rate schedule (from December 1, 2026, PDF)",
                             "https://scmua.org/wp-content/uploads/2026/11/SCMUA-FY27-FINAL-RATE-SCHEDULE-2027-12-1-26-SW-only.pdf"),
    },
    "monmouth": {
        "monmouth_guide_pages": ("Monmouth County Residents Recycling Guide (March 2026, PDF)",
                                 "https://mcrcnj.com/wp-content/uploads/2026/04/Recycling-Guide-Revised-March-2026.pdf"),
        "monmouth_rules": ("Monmouth County Reclamation Center: What it doesn't take", "https://mcrcnj.com/reclamation-center-rules/"),
    },
    "middlesex": {},
}
COMPLEX = {
    "name": "Burlington County Resource Recovery Complex", "address": "22000 Burlington-Columbus Rd, Florence, NJ 08518",
    "where": "The county landfill. The hazardous waste building at the same address keeps shorter hours.",
    "regular_hours": {**{d: [["07:00", "17:00"]] for d in ("Mon", "Tue", "Wed", "Thu", "Fri")}, "Sat": [["07:00", "12:00"]]},
    "phone": "609-499-5300", "sources": ["county_complex_page", "county_complex_rates"],
    "schedule_notes": ["Closed December 25 and January 1. The county hasn't listed its other 2027 holidays, so call before going near one."],
    "closures": ["2026-12-25", "2027-01-01"],
    "short_days": {"2026-12-24": "closes at 3 PM", "2026-12-31": "closes at 4 PM"},
    "closures_checked": True, "eligibility_known": True,
    "eligibility": ["Fill out the county's Waste Origin and Disposal Form first, and bring your vehicle registration. No rental vehicles."],
    "prep": ["Pay by cash, credit card, certified check or money order. No personal checks."],
}


def _to(facility, why, *sources):
    return {"type": "facility", "facility": facility, "why": why, "sources": list(sources)}


def _check(why, *sources):
    return {"type": "verify", "why": why, "sources": list(sources)}


def _home(why, *sources):
    return {"type": "home", "why": why, "sources": list(sources)}


# kind of item -> what the county's own pages say. "fluorescent" may be split into "tube" and "cfl".
COUNTY = {
    "burlington": {
        "fluorescent": _to("county_hhw", "The county's hazardous waste facility takes fluorescent tubes and CFLs free. Bring them unbroken.",
                           "county_bulbs"),
        "tires": _to("county_complex", "The county complex takes up to 4 tires. A clean car tire is $4.50 without the rim or $5.50 with it.",
                     "county_complex_rates", "county_tires"),
        "scrap_metal": _to("county_complex", "The county complex takes scrap metal at no charge when it's kept apart from other waste.",
                           "county_complex_rates"),
        "appliance": _to("county_complex", "The county complex takes large metal appliances at no charge when they're kept apart from other "
                         "waste.", "county_complex_rates"),
        "appliance_coolant": _to("county_complex", "The county complex takes them for $16 each. Keep them apart from other metal and leave "
                                 "the cooling lines in one piece.", "county_complex_rates"),
        "propane_tank": _to("county_complex", "The county complex takes propane tanks for $15 each.", "county_complex_rates"),
        "small_propane": _to("county_hhw", "The county's hazardous waste facility takes 1-pound propane cylinders free.",
                             "county_unacceptable_page"),
    },
    "ocean": {
        "bottles_cans": _to("county_dropoff", "The county's resident drop-off areas take glass bottles and jars, metal cans, and plastic "
                            "bottles and tubs marked 1, 2 or 5. Bring them empty, clean and loose.", "ocean_guide_2026"),
        "fluorescent": _to("county_special", "The county's recycling center takes up to 5 tubes, CFLs or LED bulbs a day, free. No broken "
                           "ones.", "ocean_bulbs"),
        "other_bulbs": _to("county_special", "The county's recycling center takes LED bulbs, up to 5 a day, free. Its list doesn't mention "
                           "old-style or halogen bulbs, so call first about those.", "ocean_bulbs"),
        "tires": _to("county_special", "The county's recycling center takes up to 5 tires a day for $2 each, exact change. Rims off. No "
                     "bicycle or motorcycle tires.", "ocean_tires"),
        "scrap_metal": _check("The county says to take scrap metal to a private scrap yard, and to call the yard first.", "ocean_metal"),
        "appliance": _check("The county's centers don't take large appliances. It points to your town or a private scrap yard.",
                            "ocean_appliances"),
        "appliance_coolant": _check("The county's centers don't take them. It points to your town or a scrap yard that accepts cooling "
                                    "appliances. If yours still works, your electric company may pick it up and pay you $50.",
                                    "ocean_appliances", "ocean_metal"),
        "propane_tank": _check("The county's centers don't list propane tanks. If your town doesn't take them, it says to ask a propane "
                               "dealer or swap the tank at a store.", "ocean_propane"),
    },
    "sussex": {
        "bottles_cans": _to("scmua_recycling", "SCMUA's Recycling Center takes glass bottles, metal cans, and plastics marked 1, 2 or 5 "
                            "free. Empty and clean, and kept apart from paper.", "scmua_recycling", "scmua_brochure_2027"),
        "tube": _to("scmua_convenience", "SCMUA takes unbroken fluorescent tubes: the first 10 are free, then $1.32 per pound.",
                    "scmua_hhw", "scmua_rates_2027"),
        "cfl": _check("SCMUA says to take CFLs to Home Depot or Lowe's. Call the store first.", "scmua_hhw"),
        "tires": _to("scmua_convenience", "SCMUA takes up to 4 car tires for $4.50 each, with or without rims. Cash or check.",
                     "scmua_faq", "scmua_rates_2027"),
        "scrap_metal": _to("scmua_convenience", "SCMUA takes scrap metal for $0.15 per pound. Big loads are weighed on the truck scale "
                           "instead ($10 minimum).", "scmua_bulk", "scmua_brochure_2027"),
        "appliance": _to("scmua_convenience", "SCMUA takes large appliances. They're weighed on the main scale: $0.0625 per pound, $10 "
                         "minimum.", "scmua_faq", "scmua_brochure_2027"),
        "appliance_coolant": _to("scmua_convenience", "SCMUA takes them for a $10 refrigerant fee each, plus a charge by weight.",
                                 "scmua_faq", "scmua_rates_2027"),
        "propane_tank": _to("scmua_convenience", "SCMUA takes 20-pound grill tanks for a small charge by weight.", "scmua_brochure_2027",
                            "scmua_faq"),
        "small_propane": _check("SCMUA's pages disagree about small cylinders: one takes them, another says 20-pound tanks only. Call "
                                "(973) 579-6998 first.", "scmua_faq", "scmua_brochure_2027"),
    },
    "monmouth": {
        "tube": _to("county_hhw", "The county's hazardous waste facility takes unbroken fluorescent tubes free.", "monmouth_accepts"),
        "cfl": _check("The county's facility doesn't take CFLs. It says home improvement stores such as Lowe's do. Call the store first.",
                      "monmouth_accepts"),
        "other_bulbs": _home("No trip needed: the county says LED and old round bulbs go in your household trash, not recycling.",
                             "monmouth_guide_pages"),
        "tires": _to("county_reclamation", "The county's Reclamation Center takes up to 8 car tires from residents, 18 inches or smaller, "
                     "rims off.", "monmouth_guide_pages"),
        "scrap_metal": _check("The county's Reclamation Center doesn't take scrap metal. It points to your town or a private scrap yard.",
                              "monmouth_guide_pages"),
        "appliance": _check("The county's Reclamation Center doesn't take large appliances. It points to your town's pickup or drop-off.",
                            "monmouth_rules", "monmouth_tariff_2026"),
        "appliance_coolant": _check("The county's sites don't take them. It points to your town, a private scrap yard (for a fee), or the "
                                    "state's refrigerator pickup program.", "monmouth_guide_pages", "monmouth_accepts"),
        "propane_tank": _to("county_hhw", "The county's hazardous waste facility takes grill tanks free, empty or full, with the valve "
                            "still on.", "monmouth_guide_pages"),
    },
    "middlesex": {},
}


def county_route(county, kind, option=None):
    table = COUNTY.get(county, {})   # a county with no entry: only the town's own answer counts
    if kind == "fluorescent" and kind not in table:
        kind = "tube" if option == TUBE else "cfl"
    return copy.deepcopy(table.get(kind))


# ---------- one town ----------

def offer(town, recs):
    """Before the builder lists a town's stops: tell it which of the town's sites take the new kinds of item."""
    if any("plans no stop" in d for d in town.get("dropday_decisions") or []):
        for rec in (recs.get(town["geoid"]) or {}).values():
            rec["unconfirmed_site"] = True   # OneTrip already decided not to send anyone to this town's own site
        return
    for kind, rec in (recs.get(town["geoid"]) or {}).items():
        if rec["mode"] != "dropoff" or rec["hours"] == {}:
            continue
        site = town["sites"][rec["site"]]
        if not any((rec["hours"] or site.get("regular_hours") or {}).values()):
            continue
        site.setdefault("accepts", {})[kind] = True
        if rec["hours"]:
            site.setdefault("item_hours", []).append({"name": f"{site['name']} ({PLAIN[kind]})", "hours": rec["hours"], "keys": [kind],
                                                      "note": f"These hours are for {PLAIN[kind]}."})


def _source(rules, name, url):
    """The id of the source with this address, added if it's new."""
    for sid, src in rules["sources"].items():
        if src["url"].split("?")[0] == url.split("?")[0] and ("?ID=" not in url or src["url"] == url):
            return sid
    n = sum(k.startswith(f"{slug(name)}_items_") for k in rules["sources"]) + 1
    sid = f"{slug(name)}_items_{n}"
    page = re.sub(r"\.\w+$", "", url.rstrip("/").split("/")[-1].split("?")[0])
    words = re.sub(r"%20|[-_]+", " ", page).strip()
    title = words if re.fullmatch(r"[A-Za-z][A-Za-z ,&']{4,60}", words) else "recycling information"
    rules["sources"][sid] = {"title": f"{name}: {title[0].upper() + title[1:]}" + (" (PDF)" if ".pdf" in url.lower() else ""),
                             "url": url, "last_checked": CHECKED}
    return sid


REPEATS = re.compile(r"SCMUA|[Cc]ounty (Reclamation|hazardous|facility|takes|Recycling)|18 inches|Open Monday|^Ask first about|"
                     r"^Open |unbroken|^Up to \d|^Free for|^(Tubes|CFLs) only|^Call 732-683-8686|^Nothing containing")


def _town_only(note):
    """A note without the sentences that only repeat the county's own answer, which is shown in full beside it."""
    return " ".join(s for s in re.split(r"(?<=[.!?]) (?=[A-Z])", note) if not REPEATS.search(s))


def _join(*parts):
    return " ".join(p.strip() for p in parts if p and p.strip())


def town_route(rules, county, name, kind, option, rec, stop, ask):
    """One kind of item in one town. `stop` is the facility id the builder made for it, or None."""
    back = county_route(county, kind, option)
    if kind == "small_propane":     # no town's pages were read for these, so only the county's answer counts
        return back or _check(_join(f"OneTrip doesn't know where {name} sends these, so it won't guess. Never put one in the trash or "
                                    "recycling.", ask))
    plain, mode, note = {TUBE: "fluorescent tubes", CFL: "CFLs"}.get(option, PLAIN[kind]), rec["mode"], rec["note"]
    src = [_source(rules, name, rec["url"])] if rec.get("url") else []
    only = re.match(r"(Tubes|CFLs) only\.", note)
    if only and option in (TUBE, CFL) and (only[1] == "Tubes") != (option == TUBE):
        mode, note, stop = "ask", "", None      # the town's answer is about the other kind of bulb
    if mode == "curbside":
        return _home(_join(f"No trip needed: {name} collects {plain} at the curb.", note), *src)
    if mode == "pickup":
        return _home(_join(f"No trip needed: {name} picks up {plain} at the curb if you arrange it first.", note), *src)
    if mode == "trash" and note.startswith("Regular bulbs only."):
        return _home(f"No trip needed: {name} says regular bulbs go in your household trash. {note.split('. ', 1)[1]}", *src)
    if mode == "trash":
        return _home(_join(f"No trip needed: {name} says {plain} go in your household trash.", note), *src)
    if mode == "dropoff" and stop:
        route = _to(stop, _join(f"{rules['facilities'][stop]['name'].split(' (')[0]} takes {plain}.", note), *src)
        route["sources"] = src or list(rules["facilities"][stop]["sources"])
        if back and back["type"] == "facility":
            route["alternatives"] = [{**back, "backup": True}]
        return route
    if mode == "dropoff" and rec.get("unconfirmed_site"):
        note = _join(f"{name} has a drop-off that may take {plain}, but OneTrip couldn't confirm its hours or address, so check "
                     "before you go.", note)
    elif mode == "dropoff":
        note = _join(f"{name} has a drop-off that takes {plain}, but not with the same hours every week, so check before you go.", note)
    if back and back["type"] != "verify":
        back["why"] = _join(back["why"], _town_only(note))
        back["sources"] = back["sources"] + [s for s in src if s not in back["sources"]]
        return back
    lead = "" if note else f"OneTrip couldn't find {name}'s policy for {plain}, so it won't guess."
    return _check(_join(lead, note, back["why"] if back else "", ask), *dict.fromkeys(src + (back["sources"] if back else [])))


def add(rules, county, geoid, recs, stop_of, ask):
    """Add the five items to a town's rules. `stop_of(kind)` gives the facility id of a town stop, or None."""
    name = rules["town"]["name"]
    for sid, (title, url) in COUNTY_SOURCES.get(county, {}).items():
        rules["sources"].setdefault(sid, {"title": title, "url": url, "last_checked": CHECKED})
    if county == "burlington":
        rules["facilities"]["county_complex"] = copy.deepcopy(COMPLEX)
    blank = {"mode": "ask", "note": "", "url": None}
    town = recs.get(geoid, {})
    out = {}
    for item, (text, question, kinds) in ITEMS.items():
        route = lambda kind, option=None: town_route(rules, county, name, kind, option, town.get(kind, blank), stop_of(kind), ask)
        if question is None:
            out[item] = {"label": text, "route": route(kinds)}
            continue
        options = {option: route(kind, option) for option, kind in kinds.items()}
        options[UNSURE] = _check(_join(HELP[item], ask), *dict.fromkeys(s for r in options.values() for s in r["sources"][:1]))
        out[item] = {"label": text, "question": question, "options": options}
    for info in out.values():   # an item nobody's page answers still says where OneTrip looked
        for r in (info["options"].values() if "options" in info else [info["route"]]):
            r["sources"] = r["sources"] or [next(iter(rules["sources"]))]
    items = {k: v for k, v in rules["items"].items() if k not in ITEMS and k != "not_supported"}
    rules["items"] = {**items, **out, "not_supported": rules["items"]["not_supported"]}
    used = {s for info in rules["items"].values() for r in (info["options"].values() if "options" in info else [info["route"]])
            for o in [r, *r.get("alternatives", [])] for s in o["sources"]}
    new = set(COUNTY_SOURCES.get(county, {})) - {"county_unacceptable_page"}
    facility_sources = {s for f in rules["facilities"].values() for s in f["sources"]}
    rules["sources"] = {k: v for k, v in rules["sources"].items() if k not in new or k in used | facility_sources}


def main():
    recs = records()
    for path, county, depot, ask in (
            ("rules.json", "burlington", "chesterfield_depot", "Call Burlington County recycling at (609) 499-1001."),
            ("rules_old_bridge.json", "middlesex", "old_bridge_rc", "Call Old Bridge recycling at (732) 721-5600 ext. 6107."),
            ("rules_sayreville.json", "middlesex", "sayreville_fort_grumpy", "Call Sayreville recycling at (732) 390-7008.")):
        rules = json.loads((DATA / path).read_text(encoding="utf-8"))
        geoid = rules["town"]["geoid"] if "town" in rules else "3400512670"
        rules.setdefault("town", {"name": "Chesterfield Township", "county": "Burlington County", "geoid": geoid})
        town = recs.get(geoid, {})
        add(rules, county, geoid, recs, lambda kind: depot if town.get(kind, {}).get("mode") == "dropoff" else None, ask)
        (DATA / path).write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("added the new items to data/rules.json, data/rules_old_bridge.json and data/rules_sayreville.json")


if __name__ == "__main__":
    main()
