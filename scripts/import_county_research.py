"""Turn the checked research files for one county into data/<county>/county.json, data/<county>/towns.json and the
county's records in data/new_items.json.

The research folder holds county.checked.json and towns_<a>-<b>.checked.json, written by the second reader. Only
checked files are used. Records are normalised, not repaired: a value in the wrong form is dropped (and reported),
never guessed. Towns missing from the research are reported and get no rules file.

Usage: python scripts/import_county_research.py <research folder> <county folder, e.g. bergen>
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))   # places.py, for the names the app shows
DATA = ROOT / "data"
KINDS = ("bottles_cans", "fluorescent", "other_bulbs", "tires", "scrap_metal", "appliance", "appliance_coolant", "propane_tank")
MODES = {"curbside", "pickup", "trash", "dropoff", "county", "elsewhere", "ask"}
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
CHECKED = "2026-12-15"


def hours_ok(h):
    return isinstance(h, dict) and all(d in DAYS and isinstance(iv, list) and all(
        isinstance(p, list) and len(p) == 2 and HHMM.match(str(p[0])) and HHMM.match(str(p[1])) and p[0] < p[1] for p in iv)
        for d, iv in h.items())


def official_name(census, state="NJ"):
    """'Dunellen borough' -> 'Dunellen Borough', the style of every other town in OneTrip. Outside New Jersey the name
    the app's lookup shows (places.town_name): 'Johnston town' -> 'Johnston', 'Dover CCD' -> 'Dover area'."""
    place, _, kind = census.rpartition(" ")
    if state != "NJ":
        district = re.fullmatch(r"District (\w+)(?:, (.+))?", census)   # Maryland's election districts
        if district:
            return f"{district[2]} area (District {district[1]})" if district[2] else f"District {district[1]} area"
        if kind in ("town", "city") and place:
            return re.sub(r" Town$", "", place)   # Massachusetts' 'Agawam Town city' -> 'Agawam'
        return f"{place} area" if kind == "CCD" else census
    if kind == "city" and place.lower().endswith(" city"):      # 'Jersey City city' -> 'Jersey City'
        return place
    return f"{place} {kind.capitalize()}" if kind in ("borough", "township", "city", "town", "village") else census


def load(path):
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    if isinstance(data, dict) and "towns" in data and isinstance(data["towns"], list):
        return data["towns"]
    return data


def new_item_record(raw, sites, problems, name, kind):
    rec = raw if isinstance(raw, dict) else {}
    mode = rec.get("mode")
    if mode not in MODES:
        if mode is not None:
            problems.append(f"{name}: {kind}: mode {mode!r} isn't one OneTrip knows, so it's 'ask'")
        mode = "ask"
    site, hours = rec.get("site"), rec.get("hours")
    if mode == "dropoff":
        if not isinstance(site, int) or not 0 <= site < len(sites):
            problems.append(f"{name}: {kind}: drop-off site {site!r} isn't one of the town's sites, so it's 'ask'")
            mode, site = "ask", None
    else:
        site = None
    if hours is not None and not (hours_ok(hours) and any(hours.values())):
        hours = None
    note = rec.get("note") or ""
    url = rec.get("url") if isinstance(rec.get("url"), str) and rec.get("url", "").startswith("http") else None
    return {"mode": mode, "site": site, "hours": hours if mode == "dropoff" else None, "note": note if mode != "ask" or note else "", "url": url}


def state_name(st):
    path = DATA / "us" / "states.json"
    known = json.loads(path.read_text(encoding="utf-8"))["states"] if path.exists() else {}
    return known.get(st, {}).get("name") or STATE_NAMES.get(st, st)


STATE_NAMES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
               "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
               "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
               "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
               "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
               "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
               "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
               "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
               "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
               "WI": "Wisconsin", "WY": "Wyoming"}


def add_state(layer):
    """data/us/states.json: the state's own directory and recycling office, from its checked state layer. places.py
    adds a state's towns to the lookup only once this entry exists."""
    path = DATA / "us" / "states.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "_about": "Each state's official directory and recycling office, for towns OneTrip can't plan. Read from official "
                  "state pages and re-checked by a second reader. Written by scripts/import_county_research.py.", "states": {}}
    d, contact, st = layer.get("directory") or {}, layer.get("contact") or {}, layer["state"]
    if not (d.get("url") and d.get("title")):
        print(f"  {st}: the state layer has no official directory link, so its towns stay out of the lookup")
        return
    sources = {f"{st.lower()}_directory": {"title": d["title"], "url": d["url"], "last_checked": CHECKED}}
    if contact.get("url") and contact["url"] != d["url"]:
        sources[f"{st.lower()}_office"] = {"title": contact.get("name") or "State recycling office", "url": contact["url"],
                                           "last_checked": CHECKED}
    data["states"][st] = {"name": state_name(st), "directory": {"title": d["title"], "url": d["url"],
                                                                "agency": d.get("agency") or layer["county"]},
                          "contact": {k: contact.get(k) for k in ("name", "phone", "url")}, "sources": sources}
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(research, folder):
    research, out = Path(research), DATA / folder
    out.mkdir(exist_ok=True)
    county = json.loads((research / "county.checked.json").read_text(encoding="utf-8"))
    name, state = county["county"], county.get("state", "NJ")
    if state == "NJ":
        rows = {r["geoid"]: r["town"] for r in csv.DictReader((DATA / "nj" / "towns.csv").open(encoding="utf-8")) if r["county"] == name}
    else:   # a state layer (every town in the state), or one county's layer in a state where counties run the sites
        rows = {r["geoid"]: r["town"] for r in csv.DictReader((DATA / "us" / "towns.csv").open(encoding="utf-8"))
                if r["state"] == state and r["county"] in (name, r["county"] if name == state_name(state) else None)}
        if not list(research.glob("towns_*.checked.json")):
            county["layer_only"] = True     # no town research: every area is planned from this layer alone
    if "--light" in sys.argv:   # a light statewide pass: statewide sites are named, never planned as the stop
        county["light"] = True
    problems, towns = [], {}
    for path in sorted(research.glob("towns_*.checked.json")):
        for t in load(path):
            g = str(t.get("geoid") or "")
            if g not in rows:
                problems.append(f"{path.name}: {t.get('name')}: geoid {g!r} isn't a {name} town, left out")
                continue
            towns[g] = t
    missing = [rows[g] for g in rows if g not in towns]
    recs = {}
    for g, t in towns.items():
        t["geoid"] = g
        t["name"] = official_name(rows[g], state)
        if state != "NJ":   # the name the app's lookup shows ('Barre City' where a state also has 'Barre Town')
            import places
            t["name"] = places.town_name(g) if g in places.TOWNS else t["name"]
        notes = (t.get("notes") or "").strip().lower()
        if notes.startswith("blocked") or not t.get("recycling_contact_source_url"):
            # OneTrip never read this town's own pages, so it can't plan the town's own policies: no rules file
            t["unread"] = (t.get("notes") or "").strip() or "No official town page could be read."
        sites = [s for s in t.get("sites") or [] if isinstance(s, dict)]
        for s in sites:
            h = {d: iv for d, iv in (s.get("regular_hours") or {}).items() if iv}
            if not hours_ok(h):
                problems.append(f"{t['name']}: {s.get('name')}: hours {h} not in HH:MM form, emptied")
                h = {}
            s["regular_hours"] = h
            s["closures"] = [d for d in s.get("closures") or [] if isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d > CHECKED]
            s["item_hours"] = [x for x in s.get("item_hours") or [] if isinstance(x, dict) and hours_ok(x.get("hours") or {}) and x.get("keys")]
        t["sites"] = sites
        if not sites and re.search(r"unincorporated|no (town|municipal) government", t.get("notes") or "", re.I) and not t.get("unread"):
            # a place with no town government and no site of its own: nothing to plan beyond the state's own pages
            t["unread"] = "No town government and no drop-off site of its own: " + (t.get("notes") or "").strip()
        raw = t.pop("new_items", None) or {}
        if not t.get("unread"):
            recs[g] = {k: new_item_record(raw.get(k), sites, problems, t["name"], k) for k in KINDS}
    (out / "county.json").write_text(json.dumps({
        "_about": f"{name}'s own sites and policies for every resident, read from official county pages on {CHECKED} and re-checked "
                  "by a second reader. Built into each town's rules file by scripts/build_county_rules.py.", **county}, indent=1,
        ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "towns.json").write_text(json.dumps({
        "_about": f"{name} towns, read from each town's own official pages on {CHECKED} and re-checked by a second reader. "
                  "dropday_decisions says where OneTrip chose not to plan a stop. The five newer item types are in data/new_items.json.",
        "towns": sorted(towns.values(), key=lambda t: rows[t["geoid"]])}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    path = DATA / "new_items.json"
    allrecs = json.loads(path.read_text(encoding="utf-8"))
    keep = {"3402354705", "3402365790"}  # Old Bridge and Sayreville are hand-built; their records stay
    allrecs["towns"].update({g: r for g, r in recs.items() if g not in keep})
    for g in towns:
        if g not in recs and g not in keep:
            allrecs["towns"].pop(g, None)
    path.write_text(json.dumps(allrecs, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if state != "NJ":
        add_state(county)
    unread = [t["name"] for t in towns.values() if t.get("unread")]
    print(f"{name}: {len(towns) - len(unread)} of {len(rows)} towns imported" + (f"; not read (site blocked): {', '.join(unread)}" if unread else "") + (f"; missing: {', '.join(missing)}" if missing else ""))
    for p in problems:
        print("  " + p)
    return missing


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
