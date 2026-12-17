"""Build one rules file per town for any New Jersey county, or any other state, from data/<folder>/county.json and
data/<folder>/towns.json. Outside New Jersey county.json is the state layer (it has "state": "RI" and so on); with
"layer_only": true (Delaware, whose Census areas have no town government) every area in the state is planned from
the state layer alone.

Used for the counties added on 2026-12-15 (Monmouth, Ocean, Sussex and Burlington keep their own builders).

county.json is the county layer: the county's sources, its facilities (weekly hours, or posted one-day event dates)
and, for each kind of item, what the county's own pages say: a county facility, "no trip needed", or "check first".
towns.json holds each town's own resident drop-off sites and policies, read from the town's official pages.
Both were read on 2026-12-15 from official sources and re-checked by a second reader.

The same rules as every other county apply:
- a town's own site is used for an item only when the town's page lists the item there, with an address and hours that
  apply every week; otherwise the county's answer stands;
- a county facility is used only when the county lists the item and the facility has weekly hours or a posted date;
- anything else is "check first", with who to ask. Nothing is guessed.

Usage: python scripts/build_county_rules.py <county folder, e.g. bergen>   (writes data/<county>/<geoid>.json and
updates data/nj/statewide.json's verified_towns; data/new_items.json must already hold the towns' new-item records)
"""
import copy
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import new_items  # noqa: E402
from build_burlington_rules import add_county_options, all_closures, closures_known, day_notes, eligibility, slug, usable  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHECKED = "2026-12-15"
TODAY = "2026-12-15"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
KEEP = {"3402354705": "rules_old_bridge.json", "3402365790": "rules_sayreville.json"}  # hand-built towns stay as they are
TOWN_ITEMS = {"laptop": ("electronics", "computers or laptops"), "electronics": ("electronics", "TVs or other electronics"),
              "plastic_bags": ("plastic_bags", "plastic bags"), "textiles": ("textiles", "clothes or textiles"),
              "yard_waste": ("yard_waste", "brush or leaves"), "motor_oil": ("motor_oil", "used motor oil")}
PAINT, BATTERY, AEROSOL = ("Oil-based", "Latex or water-based", "Not sure"), \
    ("Alkaline (AA, AAA, C, D)", "Rechargeable, lithium-ion, or button cell", "Car, truck, or other lead-acid", "Not sure"), \
    ("Empty", "Spray paint, not empty", "Something else, not empty", "Not sure")
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _hours_ok(hours):
    return isinstance(hours, dict) and all(
        d in DAYS and isinstance(iv, list) and all(len(p) == 2 and HHMM.match(p[0]) and HHMM.match(p[1]) and p[0] < p[1] for p in iv)
        for d, iv in hours.items())


def clean_facility(fid, f, sources):
    """A county facility in the shape rules.py expects. Bad hours or past event dates are dropped, never repaired."""
    hours = {d: [[a, "23:59" if b == "24:00" else b] for a, b in iv]   # "open 24 hours": until the end of the day
             for d, iv in (f.get("regular_hours") or {}).items() if iv}
    if not _hours_ok(hours):
        print(f"  {fid}: hours not in HH:MM form, left out: {hours}")
        hours = {}
    events = {d: iv for d, iv in (f.get("event_dates") or {}).items()
              if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d > TODAY and iv and _hours_ok({"Mon": iv})}
    out = {"name": f["name"], "address": f.get("address") or "", "where": f.get("where") or "", "regular_hours": hours,
           "phone": f.get("phone"), "sources": [s for s in f.get("sources") or [] if s in sources] or [next(iter(sources))],
           "schedule_notes": list(f.get("schedule_notes") or []),
           "closures": sorted(d for d in f.get("closures") or [] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d > TODAY),
           "closures_checked": bool(f.get("closures_checked")), "eligibility_known": bool(f.get("eligibility_known")),
           "eligibility": list(f.get("eligibility") or []) or ["Who may use this site isn't stated on the county's page."],
           "prep": list(f.get("prep") or [])}
    if events:
        out["event_dates"] = events
    if HOLIDAYS_CLOSED.search(" ".join(out["schedule_notes"])):   # "closed on holidays" covers these two whatever else it means
        out["closures"] = sorted(set(out["closures"]) | {d for d in ("2026-12-25", "2027-01-01") if d > TODAY})
    return out


HOLIDAYS_CLOSED = re.compile(r"(?<!may be )closed (on )?(all )?(observed |municipal |government )?holidays|holidays closed|"
                             r"\(except holidays", re.I)


JARGON = re.compile(r"\bnull\b|\bChecker\b|\bresearcher\b|regular_hours|item_hours|new_items|curbside_cardboard|accepts_quote|"
                    r"\b(?:[a-z]+_){1,3}[a-z]+\b|\bset to (?:true|false)\b|\b(?:true|false)\b|\bJSON\b")


def plain(text):
    """Words residents read: OneTrip says 'policies', not 'rules', and never 'verified'."""
    text = re.sub(r"\brules\b", "policies", text)
    text = re.sub(r"\bRules\b(?! and Regulations)", "Policies", text)
    return re.sub(r"\bverified\b", "confirmed", text)


def readable(lines):
    """Notes without the researchers' working words (field names, 'null', 'Checker'), which residents shouldn't see."""
    return [plain(l) for l in lines if isinstance(l, str) and l.strip() and not JARGON.search(l)]


def tidy(rules):
    """The last pass over everything a resident reads in a town's file."""
    for info in rules["items"].values():
        for r in (info["options"].values() if "options" in info else [info["route"]]):
            for o in [r, *r.get("alternatives", [])]:
                o["why"] = plain(o["why"])
    for f in rules["facilities"].values():
        for key in ("schedule_notes", "eligibility", "prep"):
            f[key] = readable(f.get(key) or [])
        if not f["eligibility"]:
            f["eligibility"] = ["Who may use this site isn't stated on its page."]
    rules["verification_flags"] = [dict(fl, detail=plain(fl["detail"])) for fl in rules["verification_flags"]
                                   if not JARGON.search(fl["detail"])]
    return rules


def plannable(f):
    return bool(f["regular_hours"]) or bool(f.get("event_dates"))


SPLIT = {}   # a county event program held at several sites -> one facility id per site


def split_by_site(county, facilities):
    """A county event program that moves from site to site has no one address. The county's own dated event list
    (data/nj/county_hhw.json, every event with its place and source) gives each date its site, so each site becomes
    its own facility with only its own dates. Dates the list doesn't place are dropped, never guessed."""
    events = (json.loads((DATA / "nj" / "county_hhw.json").read_text(encoding="utf-8"))["counties"]
              .get(county, {}).get("events") or [])
    for fid, f in list(facilities.items()):
        if f["address"] or not f.get("event_dates"):
            continue
        by_site = {}
        for e in events:
            if e["date"] in f["event_dates"] and e.get("address"):
                by_site.setdefault((e["place"], e["address"]), {})[e["date"]] = f["event_dates"][e["date"]]
        if not by_site:
            continue
        del facilities[fid]
        SPLIT[fid] = []
        for n, ((place, address), dates) in enumerate(sorted(by_site.items(), key=lambda kv: min(kv[1])), 1):
            sub = f"{fid}_{n}"
            pretty = ", ".join(date.fromisoformat(d).strftime("%b %-d") for d in sorted(dates))
            facilities[sub] = dict(copy.deepcopy(f), name=f"{f['name']} at {place}", address=address, event_dates=dates,
                                   where=f"{place}. The county holds this collection here on {pretty}; other dates are at other sites.",
                                   schedule_notes=[n for n in f["schedule_notes"] if not re.match(r"\d{4}-\d{2}-\d{2}", n)])
            SPLIT[fid].append(sub)


def county_route(c, key, facilities, first_source):
    """One county answer as a OneTrip route. A facility route that can't be planned becomes 'check first'."""
    raw = (c.get("items") or {}).get(key) or {}
    sources = [s for s in raw.get("sources") or [] if s in c["sources"]] or [first_source]
    why = (raw.get("why") or "").strip()
    kind, fid = raw.get("route"), raw.get("facility")
    if kind == "facility" and fid in SPLIT:     # whichever site holds the collection on the chosen day
        first, *rest = SPLIT[fid]
        return {"type": "facility", "facility": first, "why": why, "sources": sources,
                "alternatives": [{"type": "facility", "facility": o, "why": why, "sources": sources} for o in rest]}
    if kind == "facility" and fid in facilities and plannable(facilities[fid]):
        return {"type": "facility", "facility": fid, "why": why, "sources": sources}
    if kind == "home" and why:
        lead = why if why.startswith("No trip needed") or why[1:2].isupper() else f"{why[0].lower()}{why[1:]}"
        return {"type": "home", "why": lead if lead.startswith("No trip needed") else f"No trip needed: {lead}",
                "sources": sources}
    return {"type": "verify", "why": why or "The county's pages don't say where this goes, so OneTrip won't guess.", "sources": sources}


def ask_county(route, ask):
    if route["type"] == "verify" and ask not in route["why"]:
        route = dict(route, why=f"{route['why']} {ask}")
    return route


def combined(routes, ask, lead):
    """The 'Not sure' answer: the shared stop if every choice goes to the same place, else 'check first' with each answer."""
    kinds = {(r["type"], r.get("facility")) for r in routes}
    if len(kinds) == 1 and routes[0]["type"] == "facility":
        return copy.deepcopy(routes[0])
    why = " ".join(dict.fromkeys(r["why"] for r in routes if r["why"]))
    return {"type": "verify", "why": f"{lead} {why} {ask}".strip(), "sources": list(dict.fromkeys(s for r in routes for s in r["sources"]))}


def county_items(base_items, c, facilities, ask):
    first = next(iter(c["sources"]))
    r = lambda key: county_route(c, key, facilities, first)
    items = copy.deepcopy(base_items)
    for item, key in (("laptop", "electronics"), ("electronics", "electronics"), ("plastic_bags", "plastic_bags"),
                      ("textiles", "textiles"), ("yard_waste", "yard_waste"), ("motor_oil", "motor_oil"),
                      ("household_chemicals", "household_chemicals"), ("cardboard_paper", "cardboard_paper")):
        items[item]["route"] = ask_county(r(key), ask)
    oil, latex = r("paint_oil"), r("paint_latex")
    items["paint"]["options"] = {PAINT[0]: ask_county(oil, ask), PAINT[1]: ask_county(latex, ask),
                                 PAINT[2]: combined([oil, latex], ask, "Check the label: 'clean up with soap and water' means latex.")}
    bats = [r("battery_alkaline"), r("battery_rechargeable"), r("battery_lead_acid")]
    items["battery"]["options"] = {**{k: ask_county(v, ask) for k, v in zip(BATTERY, bats)},
                                   BATTERY[3]: combined(bats, ask, "Check the label on the battery.")}
    sprays = [r("aerosol_empty"), r("aerosol_spray_paint"), r("aerosol_other")]
    items["aerosol_can"]["options"] = {**{k: ask_county(v, ask) for k, v in zip(AEROSOL, sprays)},
                                       AEROSOL[3]: combined(sprays[1:], ask, "Cans that still hold something go to hazardous waste.")}
    items["not_supported"]["route"] = {"type": "none", "sources": [first],
                                       "why": "OneTrip doesn't have a policy for this item yet, so it won't guess."}
    return items


NOTE_KEYS = {"laptop": ["laptop"], "electronics": ["laptop", "electronics"], "plastic_bags": ["plastic_bags"], "textiles": ["textiles"],
             "yard_waste": ["yard_waste"], "motor_oil": ["motor_oil"], "cardboard_paper": ["cardboard_paper"],
             "household_chemicals": ["household_chemicals"], "latex_paint": [f"paint|{PAINT[1]}"], "paint": [f"paint|{p}" for p in PAINT],
             "lead_acid_battery": [f"battery|{BATTERY[2]}"], "rechargeable_battery": [f"battery|{BATTERY[1]}"]}


def item_notes(town, items, sources):
    """A town's own limits ("brush only, no leaves"), added to the items they are about. Notes about the five newer item
    types are left to new_items.py, which reads them from data/new_items.json; keys OneTrip doesn't know are skipped."""
    for key, text in (town.get("item_notes") or {}).items():
        if not isinstance(text, str) or not text.strip():
            continue
        for target in NOTE_KEYS.get(key, [key] if key in items else []):
            item, _, option = target.partition("|")
            if item not in items:
                continue
            info = items[item]
            targets = [info["options"][option]] if option else list(info["options"].values()) if "options" in info else [info["route"]]
            for route in targets:
                if text.strip() not in route["why"]:
                    route["why"] = f"{route['why']} {text.strip()}"
                    route["sources"] = list(dict.fromkeys(route["sources"] + sources))


def town_address(site, name, state="NJ"):
    addr = site["address"].strip().rstrip(".").replace("; ", ", ").replace(f" {state} 0", f", {state} 0").replace(f",, {state}", f", {state}")
    if re.search(rf"\b{state}\b", addr):
        return addr
    place = site.get("city") or re.sub(r" (Township|Borough|City|Town|Village|city|borough|township|town|village|area)$", "", name)
    return f"{addr}, {state}" if addr.endswith(place) else f"{addr}, {place}, {state}"


US_COUNTY = {}   # geoid -> "Kent County, RI", for towns outside New Jersey


def town_county(geoid, county):
    if not US_COUNTY and (DATA / "us" / "towns.csv").exists():
        import csv
        with (DATA / "us" / "towns.csv").open(encoding="utf-8") as f:
            US_COUNTY.update({r["geoid"]: f"{r['county']}, {r['state']}" for r in csv.DictReader(f)})
    return US_COUNTY.get(geoid, county)


def first_url(text):
    m = re.search(r"https?://\S+", text or "")
    return m[0].rstrip(".,;)") if m else None


def build(town, c, county, folder, base_items, facilities_c, recs):
    new_items.offer(town, recs)
    state = c.get("state", "NJ")
    name, notes = town["name"], town.get("item_notes") or {}
    contact = town.get("dpw_phone")
    office = c.get("contact") or {}
    if town.get("area"):   # a Census area with no town government: only the state layer answers
        ask = f"Call {office.get('name')} at {office['phone']}." if office.get("phone") else "Check the state's recycling page."
    else:
        ask = f"Ask {name}" + (f" at {contact}." if contact else (f", or call {office.get('name')} at {office['phone']}." if office.get("phone")
                                                              else "."))
    home_county = town_county(town["geoid"], county)
    rules = {"region": f"{name}, {home_county}" + (", NJ" if state == "NJ" else ""),
             "town": {"name": name, "county": home_county, "geoid": town["geoid"], **({"area": True} if town.get("area") else {})},
             "fallback_contact": "Check " + (office.get("url") or "your county's recycling page") +
                                 (f", call {office.get('name') or 'the county recycling office'} at {office['phone']}" if office.get("phone") else "") +
                                 (f", or ask {name} at {contact}" if contact else "") +
                                 (", or use the free Recycle Coach app." if state == "NJ" else "."),
             "sources": {k: {"title": v["title"], "url": v["url"], "last_checked": CHECKED} for k, v in c["sources"].items()},
             "holidays": copy.deepcopy(base_items["__holidays"]), "verification_flags": [], "facilities": {}}
    facilities = copy.deepcopy(facilities_c)
    flags = [{"topic": f["topic"], "detail": f["detail"], "source": f["source"] if f.get("source") in c["sources"] else next(iter(c["sources"]))}
             for f in c.get("flags") or [] if f.get("topic") and f.get("detail")]
    town_src = None
    url = first_url(town.get("recycling_contact_source_url"))
    if url:
        town_src = f"{slug(name)}_town"
        rules["sources"][town_src] = {"title": f"{name}: recycling and public works", "url": url, "last_checked": CHECKED}
    stops = {}
    for i, site in enumerate(town.get("sites") or []):
        url = first_url(site.get("source_url"))
        takes = [k for k, ok in (site.get("accepts") or {}).items() if ok is True]
        hours = {d: iv for d, iv in (site.get("regular_hours") or {}).items() if iv}
        if not _hours_ok(hours):
            print(f"  {name}: {site.get('name')}: hours not in HH:MM form, site left out")
            continue
        site["regular_hours"] = hours
        if not (usable(site) and site.get("address") and url and takes):
            continue
        sid = f"{slug(name)}_source_{i + 1}"
        rules["sources"][sid] = {"title": site.get("source_title") or f"{name} recycling page", "url": url, "last_checked": CHECKED}
        fid = f"{slug(name)}_dropoff" + (f"_{i + 1}" if i else "")
        lines = ([f"Hours as published: {site['hours_quote'].strip()}"] if site.get("hours_quote") else []) + list(site.get("schedule_notes") or [])
        facility = {"name": site["name"], "address": town_address(site, name, state), "where": site.get("where") or "",
                    "regular_hours": hours, "phone": site.get("phone") or contact, "sources": [sid],
                    "schedule_notes": lines, "closures": [d for d in all_closures(site) if d > TODAY],
                    "closures_checked": closures_known(site), "eligibility_known": bool(site.get("eligibility_known")),
                    "eligibility": eligibility(site, "website"), "prep": list(site.get("prep") or []), **day_notes(site)}
        facilities[fid] = facility
        for key in takes:
            stops.setdefault(key, fid)
        for j, extra in enumerate(site.get("item_hours") or []):
            if not _hours_ok(extra.get("hours") or {}) or not any((extra.get("hours") or {}).values()):
                for key in extra.get("keys") or []:   # these items have no weekly hours here: never plan them at this site
                    if stops.get(key) == fid:
                        del stops[key]
                continue
            xid = f"{fid}_hours_{j + 1}"
            facilities[xid] = dict(copy.deepcopy(facility), name=extra.get("name") or f"{site['name']} ({', '.join(extra['keys']).replace('_', ' ')} hours)",
                                   regular_hours=extra["hours"], schedule_notes=[extra.get("note") or ""] + lines[:1])
            for key in extra["keys"]:
                if stops.get(key) == fid:
                    stops[key] = xid
    for d in town.get("dropday_decisions") or []:
        flags.append({"topic": "How OneTrip reads this town's pages", "detail": d, "source": town_src or next(iter(c["sources"]))})

    items = county_items({k: v for k, v in base_items.items() if k != "__holidays"}, c, facilities, ask)
    county_base = copy.deepcopy(items)
    at_town = lambda key, why: {"type": "facility", "facility": stops[key], "why": why, "sources": facilities[stops[key]]["sources"]}
    for item, (key, plain) in TOWN_ITEMS.items():
        if item == "yard_waste":
            plain = town.get("yard_waste_takes") or plain
        if key in stops:
            items[item]["route"] = at_town(key, f"{facilities[stops[key]]['name']} takes {plain}.")
    if "lead_acid_battery" in stops:
        items["battery"]["options"][BATTERY[2]] = at_town(
            "lead_acid_battery", f"{facilities[stops['lead_acid_battery']]['name']} takes car batteries.")
    if "rechargeable_battery" in stops:
        items["battery"]["options"][BATTERY[1]] = at_town(
            "rechargeable_battery", f"{facilities[stops['rechargeable_battery']]['name']} takes rechargeable batteries.")
    if "latex_paint" in stops and items["paint"]["options"][PAINT[1]]["type"] != "home":
        items["paint"]["options"][PAINT[1]] = at_town("latex_paint", f"{facilities[stops['latex_paint']]['name']} takes latex paint.")
    curb, here = town.get("curbside_cardboard"), [town_src] if town_src else []
    if curb == "center" and "cardboard_paper" in stops:
        items["cardboard_paper"]["route"] = at_town(
            "cardboard_paper", f"{name} doesn't list cardboard in its curbside pickup, but {facilities[stops['cardboard_paper']]['name']} takes it.")
    elif curb is True:
        items["cardboard_paper"]["route"] = {"type": "home", "sources": here or items["cardboard_paper"]["route"]["sources"],
                                             "why": f"No trip needed: {name} collects paper and cardboard at the curb. Flatten boxes, keep "
                                                    "paper clean and dry, and never bag recyclables. Check the town's schedule for your day."}
    else:
        items["cardboard_paper"]["route"] = {"type": "verify", "sources": here + items["cardboard_paper"]["route"]["sources"],
                                             "why": f"OneTrip couldn't confirm {name}'s curbside pickup for paper and cardboard. {ask}"}
    rules["items"] = items
    item_notes(town, items, here)
    for n, extra in enumerate(town.get("item_sources") or []):
        key = f"{slug(name)}_page_{n + 1}"
        rules["sources"][key] = {"title": extra["title"], "url": extra["url"], "last_checked": CHECKED}
        for item in extra["items"]:
            items[item]["route"]["sources"] = items[item]["route"]["sources"] + [key]
    add_county_options(rules, county_base)
    rules["facilities"] = facilities
    new_items.add(rules, folder, town["geoid"], recs, stops.get, ask)
    items = rules["items"]
    used = {o["facility"] for info in items.values() for rt in (info["options"].values() if "options" in info else [info["route"]])
            for o in [rt, *rt.get("alternatives", [])] if o["type"] == "facility"}
    rules["facilities"] = {k: v for k, v in facilities.items() if k in used}
    rules["verification_flags"] = flags
    return tidy(rules)


def without_stop(route, why):
    """The route once its town stop is taken away: the county stop it already had as a backup, else 'check first'."""
    rest = [{k: v for k, v in o.items() if k != "backup"} for o in route.get("alternatives", [])]
    if rest:
        return {**rest[0], **({"alternatives": rest[1:]} if rest[1:] else {})}
    return {"type": "verify", "why": why, "sources": route["sources"]}


LAYER_KEYS = {"laptop": ["electronics"], "paint": dict(zip(PAINT, (["paint_oil"], ["paint_latex"], ["paint_oil", "paint_latex"]))),
              "battery": dict(zip(BATTERY, (["battery_alkaline"], ["battery_rechargeable"], ["battery_lead_acid"],
                                            ["battery_alkaline", "battery_rechargeable", "battery_lead_acid"]))),
              "aerosol_can": dict(zip(AEROSOL, (["aerosol_empty"], ["aerosol_spray_paint"], ["aerosol_other"],
                                                ["aerosol_spray_paint", "aerosol_other"])))}


def layer_keys(item, opt):
    """The layer's own item names for one OneTrip item (and option): ('battery', 'Car or truck battery') -> battery_lead_acid."""
    keys = LAYER_KEYS.get(item)
    if isinstance(keys, dict):
        return keys.get(opt, [])
    return (keys or []) + [item]


def closest_sites(rules, nearby, facilities):
    """A statewide layer names one site per item; data/<folder>/nearby.json says which of the sites that take it are in
    this town's own county. The first is planned and the rest become alternatives (used when it's closed that day)."""
    county = rules["town"]["county"].rsplit(", ", 1)[0]
    area = nearby.get("by_area", {}).get(rules["town"]["name"], {})
    for item, info in rules["items"].items():
        for opt, route in (info["options"].items() if "options" in info else [(None, info["route"])]):
            if route["type"] != "facility":
                continue
            fid = route["facility"]
            # "site|item" lists the sites for one item only (item as the layer names it: paint_oil, battery_lead_acid...);
            # a plain "site" key covers every item routed to that site
            keys = [f"{fid}|{k}" for k in layer_keys(item, opt)] + [fid]
            by = next((nearby["by_site"][k] for k in keys if k in nearby["by_site"]), {})
            sites = by.get(county) or by.get("*")
            first = next((area[k] for k in keys if k in area), None)
            if not sites and first != "check":
                continue
            sites = sites or []
            if first == "check":   # every plannable site is far from this area; closer ones have no posted hours
                old_why, old_sources = route["why"], list(route["sources"])
                route.clear()
                route.update(type="verify", sources=old_sources,
                             why=f"The closest sites for {rules['town']['name']} don't post hours OneTrip can plan with, and the "
                                 f"one that does is far away. {old_why}")
                continue
            order = [first] + [s for s in sites if s != first] if first in sites else sites
            for s in order:
                rules["facilities"].setdefault(s, copy.deepcopy(facilities[s]))
            name = rules["facilities"][order[0]]["name"]
            why = route["why"] if name in route["why"] else f"Closest for {county}: {name}. {route['why']}"
            route.update(facility=order[0], why=why,
                         alternatives=[{"type": "facility", "facility": s, "why": why, "sources": route["sources"]} for s in order[1:]])
    return rules


def apply_fixes(rules, fixes):
    """Corrections from the sanity audit (data/<county>/fixes.json): each one a second reader confirmed against the
    town's own words. verify_item takes one item's stop away from a town site; drop_site_hours takes every stop away
    from a site whose weekly hours the town doesn't support."""
    for fx in fixes:
        fid = fx["facility"]
        if fid not in rules["facilities"]:
            if fx.get("geoid") == "*":
                continue
            print(f"  fix not applied, no facility {fid} in {rules['town']['name']}")
            continue
        wanted = None if fx["action"] == "drop_site_hours" else set(fx["items"])
        if fx["action"] == "drop_site_hours":
            rules["facilities"][fid]["regular_hours"] = {}
        for item, info in rules["items"].items():
            slots = info["options"] if "options" in info else {None: info["route"]}
            for opt, r in list(slots.items()):
                if r["type"] != "facility" or r["facility"] != fid:
                    continue
                if wanted is not None and item not in wanted and f"{item}|{opt}" not in wanted:
                    continue
                new = without_stop(r, plain(fx["why"]))
                if opt is None:
                    info["route"] = new
                else:
                    info["options"][opt] = new
    used = {x.get("facility") for info in rules["items"].values()
            for r in (info["options"].values() if "options" in info else [info["route"]]) for x in [r, *r.get("alternatives", [])]}
    for fid, f in list(rules["facilities"].items()):   # a site a fix left with no hours and no stops isn't listed
        if fid not in used and not any((f.get("regular_hours") or {}).values()) and not f.get("event_dates"):
            del rules["facilities"][fid]
    return rules


def layer_only_towns(c, recs):
    """Delaware and the like: one record per Census area, no town sites, and 'ask' for the five newer item types
    (the state's own contact answers them). The records are saved to data/new_items.json like any town's."""
    import csv
    from import_county_research import official_name
    rows = [r for r in csv.DictReader((DATA / "us" / "towns.csv").open(encoding="utf-8"))
            if r["state"] == c["state"] and (r["county"] == c["county"] or c["county"] == pl_state_name(c["state"]))]
    url = (c.get("directory") or {}).get("url") or (c.get("contact") or {}).get("url")
    path = DATA / "new_items.json"
    allrecs = json.loads(path.read_text(encoding="utf-8"))
    towns = []
    for r in rows:
        towns.append({"geoid": r["geoid"], "name": official_name(r["town"], c["state"]), "area": True, "sites": [],
                      "dropday_decisions": [f"This is a Census area, not a town with its own government. OneTrip plans it from "
                                            f"{c['county']}'s statewide sites only; your city or town may also collect some items "
                                            "at the curb."]})
        rec = {k: {"mode": "ask", "site": None, "hours": None, "note": "", "url": url} for k in new_items_kinds()}
        recs[r["geoid"]] = allrecs["towns"][r["geoid"]] = rec
    path.write_text(json.dumps(allrecs, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return towns


def pl_state_name(st):
    from import_county_research import state_name
    return state_name(st)


def new_items_kinds():
    from import_county_research import KINDS
    return KINDS


def light_pass(c):
    """A light statewide pass (a big state read only from its statewide pages): a single statewide site may be
    hundreds of miles from the resident, so it is named but never planned as the stop; the item asks to check first."""
    for info in (c.get("items") or {}).values():
        for r in [info, *((info or {}).get("options") or {}).values()]:
            if r.get("route") != "facility":
                continue
            f = c["facilities"].get(r.get("facility"), {})
            where = f"{f.get('name')}, {f.get('address')}" if f else "A statewide site"
            r["why"] = (f"{where}, takes this, but it serves the whole state and may be far from you. "
                        f"Check the distance and hours before you go. {r.get('why') or ''}").strip()
            r["route"] = "verify"
            r.pop("facility", None)
            r.pop("alternatives", None)
    used = {r.get("facility") for info in (c.get("items") or {}).values()
            for r in [info, *((info or {}).get("options") or {}).values()]}
    c["facilities"] = {fid: f for fid, f in c["facilities"].items() if fid in used}


def main(folder):
    out = DATA / folder
    c = json.loads((out / "county.json").read_text(encoding="utf-8"))
    county = c["county"]
    if c.get("light"):
        light_pass(c)
    towns = json.loads((out / "towns.json").read_text(encoding="utf-8"))["towns"]
    chesterfield = json.loads((DATA / "rules.json").read_text(encoding="utf-8"))
    base_items = {**copy.deepcopy(chesterfield["items"]), "__holidays": chesterfield["holidays"]}
    for fid, f in list(c["facilities"].items()):   # a site with no street address can't be a stop: ask first instead
        if not (f.get("address") or "").strip() and not f.get("event_dates"):   # moving events get each date's site below
            print(f"  {fid}: no address, its items ask the resident to check first")
            del c["facilities"][fid]
            for info in (c.get("items") or {}).values():
                for r in [info, *((info or {}).get("options") or {}).values()]:
                    r["alternatives"] = [a for a in r.get("alternatives") or [] if a.get("facility") != fid]
                    if r.get("facility") == fid:
                        r["route"] = "verify"
                        r.pop("facility", None)
    facilities = {fid: clean_facility(fid, f, c["sources"]) for fid, f in c["facilities"].items()}
    split_by_site(county, facilities)
    statewide_path = DATA / "nj" / "statewide.json"
    statewide = json.loads(statewide_path.read_text(encoding="utf-8"))
    verified = {g: f for g, f in statewide["verified_towns"].items() if not f.startswith(f"{folder}/")}
    recs = new_items.records()
    if c.get("layer_only"):   # every Census area of the state, planned from the state layer alone
        read = any((v or {}).get("route") in ("facility", "home") or (c.get("light") and (v or {}).get("sources"))
                   for v in (c.get("items") or {}).values())
        towns = layer_only_towns(c, recs) if read else []
        if not read:   # the layer's own pages couldn't be read: like a blocked town, its areas aren't planned
            print(f"{c['county']}: its own pages couldn't be read, so its areas stay directory-only")
    fixes_path = out / "fixes.json"
    fixes = json.loads(fixes_path.read_text(encoding="utf-8"))["fixes"] if fixes_path.exists() else []
    nearby_path = out / "nearby.json"
    nearby = json.loads(nearby_path.read_text(encoding="utf-8")) if nearby_path.exists() else None
    built = 0
    for town in towns:
        if town["geoid"] in KEEP or town.get("unread"):   # unread: the town's own site couldn't be read
            continue
        rules = build(town, c, county, folder, base_items, facilities, recs)
        rules = apply_fixes(rules, [f for f in fixes if f["geoid"] in (town["geoid"], "*")])   # "*": a county-layer fix, every area
        for f in rules["facilities"].values():   # a line the research put in two fields shows once
            f["schedule_notes"] = [n for n in f.get("schedule_notes") or [] if n not in (f.get("eligibility") or []) + (f.get("prep") or [])]
        if nearby:
            rules = closest_sites(rules, nearby, facilities)
        (out / f"{town['geoid']}.json").write_text(json.dumps(rules, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        verified[town["geoid"]] = f"{folder}/{town['geoid']}.json"
        built += 1
    for old in out.glob("[0-9]*.json"):                     # a town that is no longer built keeps no stale file
        if old.stem not in verified:
            old.unlink()
    statewide["verified_towns"] = verified
    if c.get("layer_only"):   # areas no longer built keep no records in data/new_items.json
        path = DATA / "new_items.json"
        allrecs = json.loads(path.read_text(encoding="utf-8"))
        built_here = {t["geoid"] for t in towns}
        import csv
        mine = {r["geoid"] for r in csv.DictReader((DATA / "us" / "towns.csv").open(encoding="utf-8"))
                if r["state"] == c["state"] and (r["county"] == c["county"] or c["county"] == pl_state_name(c["state"]))}
        # an area another folder still plans (a light statewide pass under an unread county) keeps its record
        allrecs["towns"] = {g: v for g, v in allrecs["towns"].items() if g not in (mine - built_here) - set(verified)}
        path.write_text(json.dumps(allrecs, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    statewide_path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"built {built} {county} rules files; {len(verified)} verified towns")


if __name__ == "__main__":
    main(sys.argv[1])
