"""Build one rules file per Sussex County town from data/sussex/towns.json and data/sussex/county.json.

Every Sussex County resident may use the SCMUA Solid Waste & Recycling Facility in Lafayette (Mon-Sat 7 AM-2 PM), which
takes electronics, rechargeable and car batteries, motor oil, plastic bags, clothing, cardboard, brush and leaves. So
every town gets a full trip from SCMUA's own pages. Oil-based paint, spray paint and chemicals are taken only at SCMUA's
two household hazardous waste days (June 5 and November 6, 2027). A town's own drop-off is used for an item only when
the town's official site lists that item there, with an address and hours that apply every week.

Facts were read from scmua.org and each town's site, then re-checked by a second agent (2026-12-14). Where SCMUA's own
pages disagree (car battery fee, motor oil limit), the rule says so instead of picking one.

Usage: python scripts/build_sussex_rules.py   (writes data/sussex/<geoid>.json, updates statewide.json's verified_towns)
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
OUT = DATA / "sussex"
CHECKED = "2026-12-14"
HOURS = {d: [["07:00", "14:00"]] for d in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]}  # FAQ, Recycling and Visit Us pages
PHONE = "(973) 579-6998"
ADDRESS = "34 South Route 94, Lafayette, NJ 07848"
HHW_DAYS = {"2027-06-05": [["07:00", "14:00"]], "2027-11-06": [["07:00", "14:00"]]}  # 2027 event schedule and brochure
# SCMUA's 2026 holiday page ("Solid Waste and Recycling Facilities") and 2027 holiday PDF ("Solid Waste Facilities closed").
CLOSURES = ["2026-11-11", "2026-11-26", "2026-12-25", "2027-01-01", "2027-02-15", "2027-05-31", "2027-07-05", "2027-09-06",
            "2027-10-11", "2027-11-11", "2027-11-25", "2027-12-25", "2028-01-01"]

SOURCES = {
    "scmua_recycling": ("SCMUA Recycling (Recycling Center items and hours)", "https://scmua.org/recycling/scmua-recycling/"),
    "scmua_faq": ("SCMUA: Frequently Asked Questions", "https://scmua.org/administration/faq/"),
    "scmua_visit": ("SCMUA: Visit Us", "https://scmua.org/administration/visit-us/"),
    "scmua_hhw": ("SCMUA: Hazardous Waste", "https://scmua.org/solid-waste/hazardous-waste/"),
    "scmua_bulk": ("SCMUA: Household & Bulk Garbage", "https://scmua.org/solid-waste/household-and-bulk-garbage/"),
    "scmua_vegetative": ("SCMUA: Vegetative Waste", "https://scmua.org/vegetative-waste/"),
    "scmua_in_your_town": ("SCMUA: Recycling in Your Town", "https://scmua.org/recycling/recycling-in-your-town/"),
    "scmua_holidays_2026": ("SCMUA: Facility Holiday Schedule (2026)", "https://scmua.org/administration/facility-holiday-schedule/"),
    "scmua_holidays_2027": ("SCMUA 2027 Holiday Schedule (PDF)",
                            "https://scmua.org/wp-content/uploads/2026/11/2027-HOLIDAY-SCHEDULE-11-18-26-web-REV.pdf"),
    "scmua_brochure_2027": ("SCMUA 2027 brochure (PDF)", "https://scmua.org/wp-content/uploads/2026/12/SCMUA2027-brochure-b.pdf"),
    "scmua_events_2027": ("SCMUA 2027 Recycling Event Schedule",
                          "https://scmua.org/wp-content/uploads/2026/12/2027-Recyclng-Event-Schedule-1-1-pdf.jpg"),
    "scmua_hhw_flyer_2027": ("SCMUA Household Hazardous Waste Day flyer (June 5, 2027)",
                             "https://scmua.org/wp-content/uploads/2026/12/HHW-Spring-2027-flyer.jpg"),
    "scmua_batteries": ("SCMUA battery recycling flyer (July 2026)", "https://scmua.org/wp-content/uploads/2026/07/Batteries-web-2026-July.png"),
}
ELIGIBILITY = [
    "Sussex County residents only. SCMUA only accepts waste generated in Sussex County. Its pages don't say what proof of residency is checked.",
    "Rented trucks (U-Haul, Home Depot, Lowe's and the like) aren't allowed for hauling waste.",
]
HOLIDAY_NOTE = ("Holiday closures come from SCMUA's 2026 holiday page and its 2027 holiday PDF. The 2027 PDF lists 'Solid Waste "
                "Facilities' and doesn't name the Recycling Center separately.")


def scmua(name, where, sources, notes, **extra):
    return {"name": name, "address": ADDRESS, "where": where, "regular_hours": HOURS, "phone": PHONE, "sources": sources,
            "schedule_notes": notes + [HOLIDAY_NOTE], "closures": CLOSURES, "closures_checked": True,
            "eligibility_known": True, "eligibility": ELIGIBILITY, "prep": [], **extra}


FACILITIES = {
    "scmua_recycling": scmua("SCMUA Recycling Center", "After the gate, stay in the right lane and follow the green arrows",
                             ["scmua_recycling", "scmua_visit", "scmua_holidays_2026", "scmua_holidays_2027"],
                             ["Recycling Center items are free for Sussex County residents."]),
    "scmua_convenience": scmua("SCMUA Residents' Convenience Center", "Residents' Convenience Area (bagged garbage lane for single "
                               "items under 65 lbs)", ["scmua_recycling", "scmua_faq", "scmua_bulk", "scmua_holidays_2026",
                                                       "scmua_holidays_2027"],
                               ["Items charged by weight are paid at the bagged-garbage scale, cash or check ($0.50 minimum)."]),
    "scmua_vegetative": scmua("SCMUA Vegetative Waste (brush and leaves)", "Pickups and vehicles with trailers cross the scale",
                              ["scmua_vegetative", "scmua_holidays_2026", "scmua_holidays_2027"],
                              ["Brush $0.02/lb, $5.00 minimum; no charge for 2 or fewer bags or barrels. Keep brush, leaves and "
                               "grass apart. Leaves in brown paper bags or loose."]),
    "scmua_hhw_day": {"name": "SCMUA Household Hazardous Waste Day", "address": ADDRESS, "where": "SCMUA Solid Waste Facility",
                      "regular_hours": {}, "event_dates": HHW_DAYS, "closures": [], "phone": PHONE,
                      "schedule_notes": ["Two one-day events in 2027. No appointment needed. Free up to 100 lbs or 10 gallons; "
                                         "more is charged by weight (the web page says $1.76/lb, the June 2027 flyer $1.78/lb)."],
                      "eligibility_known": True, "eligibility": ["Sussex County residents only. Household waste only; no businesses."],
                      "prep": ["Original or labeled containers only. No empty containers.",
                               "Put everything in the rear cargo area and stay in your vehicle."], "sources": ["scmua_hhw", "scmua_events_2027", "scmua_brochure_2027", "scmua_hhw_flyer_2027"]},
}

TOWN_ITEMS = {"laptop": ("electronics", "computers or laptops"), "electronics": ("electronics", "TVs or other electronics"),
              "plastic_bags": ("plastic_bags", "plastic bags"), "textiles": ("textiles", "clothes or textiles"),
              "yard_waste": ("yard_waste", "brush or leaves")}


def county_items(base_items):
    """Routes every Sussex County resident gets from SCMUA's pages; town stops replace some of these per town."""
    items = copy.deepcopy(base_items)
    fac = lambda f, why, src, **kw: {"type": "facility", "facility": f, "why": why, "sources": src, **kw}
    hhw = ("SCMUA takes it only at its household hazardous waste days: Saturday, June 5 and Saturday, November 6, 2027, "
           "7 AM-2 PM. Free up to 100 lbs or 10 gallons.")
    items["laptop"]["route"] = fac("scmua_convenience", "SCMUA takes laptops, computers, TVs and desktop printers free, any day it's "
                                   "open.", ["scmua_recycling", "scmua_faq"])
    items["electronics"]["route"] = fac("scmua_convenience", "SCMUA takes TVs, computers, monitors and desktop printers free. Other "
                                        "electronics (radios, cameras, speakers) are $0.15 per pound, cash or check.",
                                        ["scmua_recycling", "scmua_faq"])
    items["plastic_bags"]["route"] = fac("scmua_recycling", "SCMUA's Recycling Center takes clean, dry plastic bags and film free "
                                         "(grocery and bread bags, overwrap, mailers, bubble wrap). Never put them in your recycling "
                                         "bin.", ["scmua_recycling", "scmua_in_your_town"])
    p = items["paint"]["options"]
    p["Oil-based"] = fac("scmua_hhw_day", hhw, ["scmua_hhw", "scmua_events_2027"])
    p["Latex or water-based"] = {"type": "home", "sources": ["scmua_hhw", "scmua_brochure_2027"],
                                 "why": "No trip needed: SCMUA says to pour latex paint into a can until it's half full, stir in "
                                        "clay kitty litter or Speedy Dry, let it dry, and put the can in your household trash. It "
                                        "isn't taken at the hazardous waste days."}
    p["Not sure"] = {"type": "verify", "sources": ["scmua_hhw"],
                     "why": "Latex paint is dried out and trashed, while oil-based paint goes only to SCMUA's hazardous waste days "
                            "(June 5 and November 6, 2027). Check the label: 'clean up with soap and water' means latex."}
    b = items["battery"]["options"]
    b["Alkaline (AA, AAA, C, D)"] = {"type": "home", "sources": ["scmua_batteries", "scmua_hhw"],
                                     "why": "No trip needed: SCMUA says to put alkaline batteries in the trash."}
    b["Rechargeable, lithium-ion, or button cell"] = fac(
        "scmua_recycling", "SCMUA's Recycling Center takes household rechargeable batteries (under 300 watt-hours) free, including "
        "lithium-ion and cell phones. No e-bike batteries. Button cells go to the hazardous waste days instead (June 5 and "
        "November 6, 2027).", ["scmua_recycling", "scmua_batteries"],
        prep=["Tape the ends or bag each battery. Never put them in the trash or recycling bin."])
    b["Car, truck, or other lead-acid"] = fac(
        "scmua_convenience", "SCMUA takes car batteries at the Residents' Convenience Area for a fee by weight. Its pages disagree on "
        "the rate ($0.15 or $0.0625 per pound).", ["scmua_bulk", "scmua_hhw"])
    b["Not sure"] = {"type": "verify", "sources": ["scmua_batteries"],
                     "why": "Alkaline batteries go in the trash; rechargeable and car batteries go to SCMUA. Check the label, or call "
                            f"SCMUA at {PHONE}."}
    items["motor_oil"]["route"] = fac("scmua_recycling", "SCMUA takes used motor oil and antifreeze free, up to 5 gallons (its web page "
                                      "says per person, its 2027 brochure per car per day).", ["scmua_recycling", "scmua_brochure_2027"])
    items["household_chemicals"]["route"] = fac("scmua_hhw_day", hhw, ["scmua_hhw", "scmua_events_2027"])
    items["textiles"]["route"] = fac("scmua_recycling", "SCMUA's Recycling Center takes clean clothes, shoes, handbags, sheets and "
                                     "towels free.", ["scmua_recycling"])
    items["yard_waste"]["route"] = fac("scmua_vegetative", "SCMUA takes brush (under 24 inches across, under 6 feet long) and leaves. "
                                       "Up to 2 bags or barrels is free; more is $0.02 per pound with a $5 minimum.",
                                       ["scmua_vegetative"])
    items["cardboard_paper"]["route"] = fac("scmua_recycling", "SCMUA's Recycling Center takes cardboard (no need to flatten), "
                                            "newspaper and mixed paper free.", ["scmua_recycling"])
    a = items["aerosol_can"]["options"]
    a["Empty"] = {"type": "verify", "sources": ["scmua_in_your_town"],
                  "why": "SCMUA's pages don't say whether empty aerosol cans go in recycling or the trash. Ask your town or SCMUA."}
    for k in ("Spray paint, not empty", "Something else, not empty", "Not sure"):
        a[k] = fac("scmua_hhw_day", "SCMUA lists aerosols as household hazardous waste. " + hhw, ["scmua_brochure_2027", "scmua_hhw"])
    items["not_supported"]["route"] = {"type": "none", "sources": ["scmua_recycling"],
                                       "why": "OneTrip doesn't have a policy for this item yet, so it won't guess."}
    return items


def town_address(site, name):
    addr = (site.get("address") or "").strip().rstrip(".")
    if "NJ" not in addr:
        addr = f"{addr}, {name.rsplit(' ', 1)[0]}, NJ"
    return addr


def build(town, base, recs):
    new_items.offer(town, recs)
    rules = copy.deepcopy(base)
    name = town["name"]
    rules["region"] = f"{name}, Sussex County, NJ"
    rules["town"] = {"name": name, "county": "Sussex County", "geoid": town["geoid"]}
    contact = town.get("dpw_phone")
    rules["fallback_contact"] = (f"Check scmua.org, call SCMUA at {PHONE}"
                                 + (f", or ask {name} public works at {contact}" if contact else "") + ".")
    ask = f"Ask {name} public works at {contact}." if contact else f"Ask {name}, or call SCMUA at {PHONE}."
    rules["sources"] = {k: {"title": t, "url": u, "last_checked": CHECKED} for k, (t, u) in SOURCES.items()}
    facilities = copy.deepcopy(FACILITIES)
    flags = [{"topic": "SCMUA", "detail": "Every Sussex County resident may use SCMUA's site in Lafayette, so OneTrip plans with it "
              "for every town.", "source": "scmua_recycling"}]
    town_src = None
    if town.get("contact_source_url"):
        town_src = f"{slug(name)}_town"
        rules["sources"][town_src] = {"title": f"{name} recycling page", "url": town["contact_source_url"], "last_checked": CHECKED}
    stops = {}
    for i, site in enumerate(town["sites"]):
        sid = f"{slug(name)}_source_{i + 1}"
        url = (site.get("source_url") or "").split(" ; ")[0].strip()
        if url:
            rules["sources"][sid] = {"title": site.get("source_title") or f"{name} recycling page", "url": url, "last_checked": CHECKED}
            town_src = town_src or sid
        if not (usable(site) and site.get("address") and url):
            continue
        fid = f"{slug(name)}_dropoff" + (f"_{i + 1}" if i else "")
        notes = ([f"Hours as published: {site['hours_quote'].strip()}"] if site.get("hours_quote") else []) + list(site.get("schedule_notes") or [])
        facilities[fid] = {"name": site["name"], "address": town_address(site, name), "where": site.get("where") or "",
                           "regular_hours": site["regular_hours"], "phone": site.get("phone"), "sources": [sid],
                           "schedule_notes": notes, "closures": all_closures(site),
                           "closures_checked": closures_known(site), "eligibility_known": bool(site.get("eligibility_known")),
                           "eligibility": eligibility(site, "website"), "prep": [], **day_notes(site)}
        for key, ok in (site.get("accepts") or {}).items():
            if ok is True and key not in stops:
                stops[key] = fid
    for d in town.get("dropday_decisions") or []:
        flags.append({"topic": "How OneTrip reads this town's pages", "detail": d, "source": town_src or "scmua_in_your_town"})
    items = rules["items"]
    for item, (key, plain) in TOWN_ITEMS.items():
        if key in stops:
            fid = stops[key]
            why = f"{name}'s own drop-off takes {plain}. SCMUA in Lafayette takes them too."
            items[item]["route"] = {"type": "facility", "facility": fid, "why": why, "sources": facilities[fid]["sources"]}
    if "lead_acid_battery" in stops:
        fid = stops["lead_acid_battery"]
        items["battery"]["options"]["Car, truck, or other lead-acid"] = {
            "type": "facility", "facility": fid, "sources": facilities[fid]["sources"],
            "why": f"{name}'s own drop-off takes car batteries. SCMUA also takes them, for a fee."}
    cb = town.get("curbside_cardboard")
    if cb is True:
        items["cardboard_paper"]["route"] = {
            "type": "home", "sources": [town_src] if town_src else ["scmua_in_your_town"],
            "why": f"No trip needed: {name} collects paper and cardboard in its curbside recycling. Check the town's schedule for "
                   "your pickup day. Never bag recyclables."}
    elif cb == "center" and "newton_town_dropoff" in facilities:
        items["cardboard_paper"]["route"] = {
            "type": "facility", "facility": "newton_town_dropoff", "sources": facilities["newton_town_dropoff"]["sources"],
            "why": "Newton's curbside pickup doesn't take cardboard, magazines or junk mail; its Recycling Center does."}
    elif cb is None:
        items["cardboard_paper"]["route"]["why"] += f" {name}'s website doesn't mention curbside recycling. Ask the town or your hauler."
    else:
        items["cardboard_paper"]["route"]["why"] += (f" {name} doesn't run curbside recycling, so if you have a private hauler, "
                                                     "ask whether it takes cardboard.")
    add_item_notes(town, rules, [town_src] if town_src else [])
    add_county_options(rules, base["items"])
    rules["facilities"] = facilities
    new_items.add(rules, "sussex", town["geoid"], recs, stops.get, ask)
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
    verified = {g: f for g, f in statewide["verified_towns"].items() if not f.startswith("sussex/")}
    recs = new_items.records()
    for town in towns:
        rules = build(town, base, recs)
        (OUT / f"{town['geoid']}.json").write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        verified[town["geoid"]] = f"sussex/{town['geoid']}.json"
    statewide["verified_towns"] = verified
    statewide_path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"built {len(towns)} Sussex County rules files; {len(verified)} verified towns")


if __name__ == "__main__":
    main()
