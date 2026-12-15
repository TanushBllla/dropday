"""Build one rules file per Monmouth County town from data/monmouth/towns.json and data/monmouth/county.json.

Two county sites serve every Monmouth County resident: the Household Hazardous Waste Facility (3211 Shafto Road) takes
oil-based and spray paint, chemicals, motor oil, and rechargeable and car batteries; the Reclamation Center (6000 Asbury
Ave) takes electronics. So every town gets a full trip from county sources. A town's own drop-off is used for an item
only when the town's own website lists that item there, with an address and hours that apply every week. Items that
appear only in the county guide's town table stay "check first".

Facts were read on 2026-12-15 from the county's March 2026 guide, its 2026 tariff sheet and web pages, and each town's
site, then re-checked by a second reader. Where official pages disagree, the record says which hours or place OneTrip uses.

Usage: python scripts/build_monmouth_rules.py   (writes data/monmouth/<geoid>.json, updates statewide.json's verified_towns)
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_items  # noqa: E402
from build_burlington_rules import add_county_options, add_item_notes, all_closures, closures_known, day_notes, eligibility, slug, usable  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "monmouth"
CHECKED = "2026-12-15"
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
HHW_PHONE = "732-683-8686 ext. 5210"

SOURCES = {
    "monmouth_guide_2026": ("Monmouth County Residents Recycling Guide (March 2026, PDF)",
                            "https://co.monmouth.nj.us/documents/70/2026_Recycling-Guide.pdf"),
    "monmouth_tariff_2026": ("Monmouth County Reclamation Center Tariff Schedule (April 2026, PDF)",
                             "https://mcrcnj.com/wp-content/uploads/2026/04/2026-Tariff-Rates.pdf"),
    "monmouth_hhw": ("Monmouth County Reclamation Center: Household Hazardous Waste Facility",
                     "https://mcrcnj.com/household-hazardous-waste-facility/"),
    "monmouth_accepts": ("Monmouth County Reclamation Center: Acceptable Wastes", "https://mcrcnj.com/acceptable-wastes/"),
    "monmouth_hours": ("Monmouth County Reclamation Center: Hours & Holiday Schedules", "https://mcrcnj.com/hours-holiday-schedules/"),
    "monmouth_fees": ("Monmouth County Reclamation Center: Fees and what to bring", "https://mcrcnj.com/reclamation-center-fees/"),
    "monmouth_batteries": ("Monmouth County battery disposal flyer (2024, PDF)",
                           "https://mcrcnj.com/wp-content/uploads/2024/11/Battery_Disposal_Flyer_2024.pdf"),
}
FACILITIES = {
    "county_hhw": {
        "name": "Monmouth County Household Hazardous Waste Facility", "address": "3211 Shafto Road, Tinton Falls, NJ 07753",
        "where": "", "regular_hours": {**{d: [["11:00", "16:00"]] for d in ("Tue", "Wed", "Fri")}, "Sat": [["08:00", "16:00"]]},
        "phone": HHW_PHONE, "sources": ["monmouth_hhw", "monmouth_guide_2026"],
        "schedule_notes": ["Closed Sundays, Mondays and Thursdays.",
                           "Closed holidays: the county's guide says 'all Major Holidays' but doesn't list them, so call before going near one."],
        "closures": ["2026-12-25", "2027-01-01"], "closures_checked": False,  # "Major Holidays" isn't a list of dates
        "eligibility_known": True,
        "eligibility": ["Monmouth County residents only. Bring ID that shows you live in the county. Free, no appointment.",
                        "No rental vehicles or commercial license plates, and no business waste.",
                        "Limit per visit: 20 gallons of liquid, in containers of 5 gallons or less, and 220 pounds of dry material, "
                        "in packages of 50 pounds or less."],
        "prep": ["Make sure every chemical is labeled. Keep items in the trunk and stay in your vehicle."]},
    "county_reclamation": {
        "name": "Monmouth County Reclamation Center", "address": "6000 Asbury Ave, Tinton Falls, NJ 07753",
        "where": "Electronics recycling for county residents",
        "regular_hours": {**{d: [["07:00", "15:30"]] for d in WEEKDAYS}, "Sat": [["07:00", "12:00"]]},
        "phone": "732-683-8686", "sources": ["monmouth_guide_2026", "monmouth_hours", "monmouth_fees"],
        "schedule_notes": ["Closed Thanksgiving, Christmas and New Year's Day. Closes at noon on Memorial Day, July 4 and Labor Day."],
        "closures": ["2026-12-25", "2027-01-01", "2027-05-31", "2027-09-06", "2027-11-25", "2027-12-25"], "closures_checked": True,
        "closures_note": "Noon-closing holidays (May 31 and September 6, 2027) count as closed here.",
        "eligibility_known": True,
        "eligibility": ["For Monmouth County residents. Bring your license and vehicle registration (and the trailer's, if you use one).",
                        "No rental vehicles or commercial license plates."],
        "prep": []},
}
TOWN_ITEMS = {"laptop": ("electronics", "computers or laptops"), "electronics": ("electronics", "TVs or other electronics"),
              "plastic_bags": ("plastic_bags", "plastic bags"), "textiles": ("textiles", "clothes or textiles"),
              "yard_waste": ("yard_waste", "brush or leaves"), "motor_oil": ("motor_oil", "used motor oil")}


def county_items(base_items):
    """Routes every Monmouth County resident gets from county sources; town stops replace some of these per town."""
    items = copy.deepcopy(base_items)
    fac = lambda f, why, src, **kw: {"type": "facility", "facility": f, "why": why, "sources": src, **kw}
    check = lambda why, src: {"type": "verify", "why": why, "sources": src}
    elec = ("The county's 2026 guide says to bring computers, laptops, TVs and other electronics here, free. It doesn't say where on "
            "the site, so call 732-683-8686 first.")
    for item in ("laptop", "electronics"):
        items[item]["route"] = fac("county_reclamation", elec, ["monmouth_guide_2026"])
    items["plastic_bags"]["route"] = check(
        "Monmouth County says never to put plastic bags in your recycling bin, and that local grocery stores take them back. "
        "OneTrip has no confirmed drop-off with hours for them.", ["monmouth_guide_2026"])
    items["textiles"]["route"] = check(
        "The county's guide says clothing drop boxes are in grocery store parking lots. It also lists Helpsy, a clothing collector, "
        "at 246 Industrial Way W., Eatontown (800-244-6350). It gives no hours, so call first.", ["monmouth_guide_2026"])
    items["yard_waste"]["route"] = check(
        "The county's Reclamation Center refuses leaves and charges by weight for brush.",
        ["monmouth_tariff_2026"])
    p = items["paint"]["options"]
    p["Oil-based"] = fac("county_hhw", "The county's hazardous waste facility takes oil-based paint from residents.",
                         ["monmouth_accepts", "monmouth_guide_2026"])
    p["Latex or water-based"] = {"type": "home", "sources": ["monmouth_guide_2026", "monmouth_tariff_2026"],
                                 "why": "No trip needed: the county says to dry latex paint out, take the lid off, and put it in your "
                                        "household trash. Its hazardous waste facility doesn't take latex paint."}
    p["Not sure"] = check("Dried-out latex paint goes in the trash, and oil-based paint goes to the county's hazardous waste facility. "
                          "Check the label: 'clean up with soap and water' means latex.", ["monmouth_guide_2026", "monmouth_accepts"])
    b = items["battery"]["options"]
    b["Alkaline (AA, AAA, C, D)"] = {"type": "home", "sources": ["monmouth_guide_2026", "monmouth_batteries"],
                                     "why": "No trip needed: the county says regular household batteries can go in the trash. Never put "
                                            "them in your recycling bin."}
    b["Rechargeable, lithium-ion, or button cell"] = fac(
        "county_hhw", "The county's hazardous waste facility takes rechargeable and button batteries. For single-use lithium, call first.",
        ["monmouth_accepts", "monmouth_guide_2026", "monmouth_batteries"],
        prep=["Bag each battery or tape its ends before you go."])
    b["Car, truck, or other lead-acid"] = fac("county_hhw", "The county's hazardous waste facility takes car batteries.",
                                              ["monmouth_accepts", "monmouth_guide_2026"])
    b["Not sure"] = check("Regular alkaline batteries can go in the trash. Rechargeable, button and car batteries go to the county's "
                          f"hazardous waste facility. Check the label, or call {HHW_PHONE}.", ["monmouth_guide_2026", "monmouth_accepts"])
    items["motor_oil"]["route"] = fac("county_hhw", "The county's hazardous waste facility takes motor oil and other car fluids.",
                                      ["monmouth_accepts", "monmouth_guide_2026"])
    items["household_chemicals"]["route"] = fac(
        "county_hhw", "The county's hazardous waste facility takes cleaners, pesticides, solvents and other household chemicals.",
        ["monmouth_accepts", "monmouth_guide_2026"])
    a = items["aerosol_can"]["options"]
    a["Empty"] = check("The county's guide puts 'non-hazardous aerosol cans' in curbside recycling, but it doesn't define them and your "
                       "town may differ. Ask your town. Cans that held spray paint or chemicals go to the county's hazardous waste "
                       "facility.", ["monmouth_guide_2026"])
    for k in ("Spray paint, not empty", "Something else, not empty", "Not sure"):
        a[k] = fac("county_hhw", "The county's hazardous waste facility takes spray paint and other aerosol cans.",
                   ["monmouth_guide_2026", "monmouth_accepts"])
    items["not_supported"]["route"] = {"type": "none", "sources": ["monmouth_guide_2026"],
                                       "why": "OneTrip doesn't have a policy for this item yet, so it won't guess."}
    return items


def town_address(site, name):
    addr = site["address"].strip().rstrip(".").replace("; ", ", ").replace(" NJ 0", ", NJ 0").replace(",, NJ", ", NJ")
    place = name.rsplit(" ", 1)[0]
    if "NJ" not in addr:
        addr = f"{addr}, NJ" if addr.endswith(place) or "Millstone" in addr else f"{addr}, {site.get('city') or place}, NJ"
    return addr


def build(town, base, recs):
    new_items.offer(town, recs)
    rules = copy.deepcopy(base)
    name, notes = town["name"], town.get("item_notes") or {}
    contact = town.get("dpw_phone")
    rules["region"] = f"{name}, Monmouth County, NJ"
    rules["town"] = {"name": name, "county": "Monmouth County", "geoid": town["geoid"]}
    ask = f"Ask {name}{f' at {contact}' if contact else ', or call the county at 732-683-8686'}."
    rules["fallback_contact"] = (f"Check the county's recycling guide, call the Monmouth County Reclamation Center at 732-683-8686"
                                 + (f", or ask {name} at {contact}" if contact else "") + ".")
    rules["sources"] = {k: {"title": t, "url": u, "last_checked": CHECKED} for k, (t, u) in SOURCES.items()}
    facilities = copy.deepcopy(FACILITIES)
    flags = [{"topic": "Monmouth County sites", "detail": "Both county sites in Tinton Falls are for every Monmouth County resident, so "
              "OneTrip plans with them when the town has no drop-off of its own for an item.", "source": "monmouth_guide_2026"},
             {"topic": "Electronics", "detail": "Two county pages say computers and TVs are 'no longer accepted for disposal'. That is New "
              "Jersey's ban on putting them in the trash; the 2026 guide still says to bring them to the Reclamation Center for "
              "recycling.", "source": "monmouth_guide_2026"}]
    town_src = None
    url = (town.get("recycling_contact_source_url") or "").split(" ")[0].rstrip(";,")
    if url.startswith("http") and "co.monmouth" not in url:
        town_src = f"{slug(name)}_town"
        rules["sources"][town_src] = {"title": f"{name}: public works and recycling", "url": url, "last_checked": CHECKED}
    stops = {}
    for i, site in enumerate(town["sites"]):
        url = (site.get("source_url") or "").split(" ")[0].rstrip(";,")
        takes = [k for k, ok in (site.get("accepts") or {}).items() if ok is True]
        if not (usable(site) and site.get("address") and url and takes):
            continue
        sid = f"{slug(name)}_source_{i + 1}"
        rules["sources"][sid] = {"title": site.get("source_title") or f"{name} recycling page", "url": url, "last_checked": CHECKED}
        fid = f"{slug(name)}_dropoff" + (f"_{i + 1}" if i else "")
        lines = ([f"Hours as published: {site['hours_quote'].strip()}"] if site.get("hours_quote") else []) + list(site.get("schedule_notes") or [])
        facility = {"name": site["name"], "address": town_address(site, name), "where": site.get("where") or "",
                    "regular_hours": site["regular_hours"], "phone": site.get("phone") or contact, "sources": [sid],
                    "schedule_notes": lines, "closures": all_closures(site), "closures_checked": closures_known(site),
                    "eligibility_known": bool(site.get("eligibility_known")), "eligibility": eligibility(site, "website"),
                    "prep": list(site.get("prep") or []), **day_notes(site)}
        facilities[fid] = facility
        for key in takes:
            stops.setdefault(key, fid)
        for j, extra in enumerate(site.get("item_hours") or []):
            xid = f"{fid}_hours_{j + 1}"
            facilities[xid] = dict(copy.deepcopy(facility), name=f"{site['name']} ({', '.join(extra['keys']).replace('_', ' ')} hours)",
                                   regular_hours=extra["hours"], schedule_notes=[extra["note"]] + lines[:1])
            for key in extra["keys"]:
                if stops.get(key) == fid:
                    stops[key] = xid
    for d in town.get("dropday_decisions") or []:
        flags.append({"topic": "How OneTrip reads this town's pages", "detail": d, "source": town_src or "monmouth_guide_2026"})
    items = rules["items"]
    at_town = lambda key, why: {"type": "facility", "facility": stops[key], "why": why, "sources": facilities[stops[key]]["sources"]}
    for item, (key, plain) in TOWN_ITEMS.items():
        if item == "yard_waste":
            plain = town.get("yard_waste_takes") or plain
        if key in stops:
            items[item]["route"] = at_town(key, f"{facilities[stops[key]]['name']} takes {plain}.")
        elif item in ("textiles", "yard_waste") and item not in notes:
            items[item]["route"]["why"] += f" {ask}"
    if "lead_acid_battery" in stops:
        items["battery"]["options"]["Car, truck, or other lead-acid"] = at_town(
            "lead_acid_battery", f"{facilities[stops['lead_acid_battery']]['name']} takes car batteries. The county's facility takes them too.")
    curb, here = town.get("curbside_cardboard"), [town_src] if town_src else []
    home = lambda why: {"type": "home", "why": why, "sources": here + ["monmouth_guide_2026"]}
    if curb == "center":
        items["cardboard_paper"]["route"] = at_town(
            "cardboard_paper", f"{name} doesn't list cardboard in its curbside pickup, but {facilities[stops['cardboard_paper']]['name']} takes it.")
    elif curb == "list":
        items["cardboard_paper"]["route"] = home(
            f"No trip needed: {name} collects recycling at the curb, and the county's guide lists cardboard and paper as curbside "
            "recyclables. Flatten boxes and never bag recyclables.")
    elif curb:
        items["cardboard_paper"]["route"] = home(
            f"No trip needed: {name} collects paper and cardboard at the curb. Flatten boxes, keep paper clean and dry, and never bag "
            "recyclables. Check the town's schedule for your day.")
    else:
        items["cardboard_paper"]["route"] = {
            "type": "verify", "sources": here + ["monmouth_guide_2026"],
            "why": f"The county's guide lists cardboard and paper as curbside recyclables, but OneTrip couldn't confirm {name}'s pickup. {ask}"}
    add_item_notes(town, rules, here)
    for n, extra in enumerate(town.get("item_sources") or []):   # a fact read on another page of the town's site
        key = f"{slug(name)}_page_{n + 1}"
        rules["sources"][key] = {"title": extra["title"], "url": extra["url"], "last_checked": CHECKED}
        for item in extra["items"]:
            items[item]["route"]["sources"] = items[item]["route"]["sources"] + [key]
    add_county_options(rules, base["items"])
    rules["facilities"] = facilities
    new_items.add(rules, "monmouth", town["geoid"], recs, stops.get, ask)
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
    verified = {g: f for g, f in statewide["verified_towns"].items() if not f.startswith("monmouth/")}
    recs = new_items.records()
    for town in towns:
        rules = build(town, base, recs)
        (OUT / f"{town['geoid']}.json").write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        verified[town["geoid"]] = f"monmouth/{town['geoid']}.json"
    statewide["verified_towns"] = verified
    statewide_path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"built {len(towns)} Monmouth County rules files; {len(verified)} verified towns")


if __name__ == "__main__":
    main()
