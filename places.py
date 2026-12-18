"""Find a town from a town name or ZIP code. Never asks for a street address.

Data: data/nj/towns.csv and data/nj/zip_towns.csv (built from Census 2020 files by
scripts/build_nj_lookup.py), data/nj/statewide.json (NJDEP county directory, verified towns) and
data/nj/county_hhw.json (each county's household hazardous waste program, from its official page).
Other states: data/us/towns.csv and data/us/zip_towns.csv (scripts/build_us_lookup.py, same Census files) and
data/us/states.json (each state's official directory, for towns OneTrip can't plan). Outside New Jersey a town's county
carries its state ("Kent County, RI"), because county names repeat across states.
Census ZIP areas approximate USPS ZIP codes, so the app always shows the town it picked.
"""

import csv
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

DATA = Path(__file__).parent / "data" / "nj"
US = Path(__file__).parent / "data" / "us"
SURE_SHARE = 0.95  # a ZIP picks one town only if that town holds at least this share of its land
MIN_SHARE = 0.01  # smaller slivers aren't offered as choices
TYPES = ("township", "borough", "city", "town", "village")

with open(DATA / "towns.csv", newline="", encoding="utf-8") as f:
    TOWNS = {row["geoid"]: {**row, "state": "NJ"} for row in csv.DictReader(f)}
ZIPS = defaultdict(list)
with open(DATA / "zip_towns.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        ZIPS[row["zip"]].append((row["geoid"], float(row["land_share"])))
STATES = json.loads((US / "states.json").read_text(encoding="utf-8")) if (US / "states.json").exists() else {"states": {}}
STATE_NAMES = {"NJ": "New Jersey", **{k: v["name"] for k, v in STATES["states"].items()}}
if (US / "towns.csv").exists():
    with open(US / "towns.csv", newline="", encoding="utf-8") as f:   # only states with an official directory on file
        TOWNS.update({row["geoid"]: {**row, "county": f"{row['county']}, {row['state']}"}
                      for row in csv.DictReader(f) if row["state"] in STATES["states"]})
    with open(US / "zip_towns.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["geoid"] in TOWNS:
                ZIPS[row["zip"]].append((row["geoid"], float(row["land_share"])))
STATEWIDE = json.loads((DATA / "statewide.json").read_text(encoding="utf-8"))
COUNTY_HHW = json.loads((DATA / "county_hhw.json").read_text(encoding="utf-8"))


def state_of(geoid):
    return TOWNS[geoid]["state"]


def is_area(geoid):
    """A Census area with no town government (Delaware's county divisions, Maryland's election districts)."""
    town = TOWNS[geoid]["town"]
    return state_of(geoid) != "NJ" and (town.endswith(" CCD") or town.startswith("District "))


_TWINS = None


def twins():
    """(state, name) pairs where a state has both 'X city' and 'X town'."""
    global _TWINS
    if _TWINS is not None:
        return _TWINS
    kinds = {}
    for row in TOWNS.values():
        base, _, kind = row["town"].rpartition(" ")
        if kind in ("town", "city"):
            kinds.setdefault((row["state"], base), set()).add(kind)
    _TWINS = {k for k, v in kinds.items() if len(v) > 1}
    return _TWINS


def town_name(geoid):
    """'Old Bridge township' -> 'Old Bridge Township'. In New England a town is called by its name alone
    ('Johnston town' -> 'Johnston'); a Census county division, which has no government, is an area ('Dover area')."""
    name = TOWNS[geoid]["town"]
    base, _, kind = name.rpartition(" ")
    if state_of(geoid) != "NJ":
        district = re.fullmatch(r"District (\w+)(?:, (.+))?", name)   # Maryland's election districts
        if district:
            return f"{district[2]} area (District {district[1]})" if district[2] else f"District {district[1]} area"
        if kind == "CCD":
            return f"{base} area"
        if kind in ("town", "city") and base:
            if (state_of(geoid), base) in twins():      # Vermont's Barre city and Barre town keep their type
                return f"{base} {kind.capitalize()}"
            return re.sub(r" Town$", "", base)   # Massachusetts' 'Agawam Town city' -> 'Agawam'
        return name
    return f"{base} {kind.capitalize()}" if kind in TYPES else name


def label(geoid):
    return f"{town_name(geoid)}, {TOWNS[geoid]['county']}"


def is_verified(geoid):
    return geoid in STATEWIDE["verified_towns"]


def county_info(geoid):
    county = TOWNS[geoid]["county"]
    return county, STATEWIDE["counties"][county]


def directory(geoid):
    """Where a town OneTrip can't plan checks its own rules: lines of (url, link text, rest of the sentence), the
    sources behind them, and their ids. New Jersey: NJDEP's Recycle Coach page and the county recycling coordinator.
    Other states: the state's own directory and recycling office."""
    county = TOWNS[geoid]["county"]
    if state_of(geoid) == "NJ":
        info = STATEWIDE["counties"][county]
        return {"lines": [(info["recycle_coach_url"], f"Recycle Coach for {county}",
                           " (NJDEP): your town's recycling policies and drop-off information."),
                          (None, "", f"County recycling coordinator: {info['coordinator_agency']} (NJDEP list).")],
                "ids": ["njdep_recycle_coach", "njdep_coordinators"], "sources": STATEWIDE["sources"]}
    st = STATES["states"][state_of(geoid)]
    d, office = st["directory"], st.get("contact") or {}
    lines = [(d["url"], d["title"], f" ({d['agency']}): where things go in {st['name']}, and your town's own contacts.")]
    if office.get("name"):
        lines.append((office.get("url"), office["name"], f": {office['phone']}." if office.get("phone") else "."))
    return {"lines": lines, "ids": list(st["sources"]), "sources": st["sources"]}


def county_program(geoid):
    """The county's household hazardous waste program, read from the county's official page, or None.
    County level only: it says nothing about the town's own drop-off site or curbside rules."""
    return COUNTY_HHW["counties"].get(TOWNS[geoid]["county"])


def county_confirmed(program, on):
    """Whether the app may show a county's program on the date `on`. The county's page must have given an
    accepted-items list and a place with a time that is still ahead: a year-round site with published hours,
    or a dated event. Anything less stays out of the app (the town gets the official directory only)."""
    if not program or not program["accepts"]:
        return False
    open_site = "facility" in program["kind"] and any(site.get("hours") for site in program["sites"])
    return open_site or any(date.fromisoformat(e["date"]) >= on for e in program["events"])


def county_waiting(program, on):
    """A county whose official page OneTrip read, but which isn't confirmed on `on`: no year-round site with hours
    and no dated event still ahead (or no item list). The app shows its program, rules and sources with a plain
    "No upcoming dates posted yet", and never a date, time or place to go."""
    return bool(program and program["sources"]) and not county_confirmed(program, on)


def no_dates_line(on):
    """What a waiting county says instead of a date. In December the new year's dates are usually still to come."""
    return ("No upcoming dates posted yet. Check back in January." if on.month == 12
            else "No upcoming dates posted yet. Check the county's page before you go.")


def _base(text):
    text = re.sub(r"\bnew jersey\s*$", "", text.lower().strip())   # "Paramus, New Jersey"; "New Canaan" keeps its "new"
    words = re.sub(r"[^a-z0-9 ]", " ", text).split()
    words = [w for w in words if w not in TYPES + ("twp", "boro", "nj", "ccd", "area")] or words
    return " ".join(words)


def _state_hint(query):
    """'Warwick, RI' or 'Warwick RI' -> ('Warwick', 'RI'). Only a state OneTrip has towns in counts."""
    m = re.fullmatch(r"(.+?)[,\s]+([A-Za-z]{2})", query.strip())
    if m and m[2].upper() in STATE_NAMES and (", " in query or "," in query or m[2].isupper()):
        return m[1], m[2].upper()
    return query, None


def search(query):
    """Returns {"status": "found" | "ambiguous" | "none" | "empty", "candidates": [geoid, ...]}."""
    query = (query or "").strip()
    if not query:
        return {"status": "empty", "candidates": []}
    if re.fullmatch(r"\d{5}", query):
        parts = [(g, share) for g, share in ZIPS.get(query, []) if share >= MIN_SHARE]
        if not parts:
            return {"status": "none", "candidates": []}
        if parts[0][1] >= SURE_SHARE:
            return {"status": "found", "candidates": [parts[0][0]]}
        return {"status": "ambiguous", "candidates": [g for g, _ in parts]}
    query, state = _state_hint(query)
    pool = {g: row for g, row in TOWNS.items() if not state or row["state"] == state}
    wanted = _base(query)
    exact = [g for g, row in pool.items() if _base(row["town"]) == wanted]
    if not exact:
        exact = sorted((g for g, row in pool.items() if _base(row["town"]).startswith(wanted)),
                       key=lambda g: TOWNS[g]["town"])[:8]
    # "Lawrence Township" matches the township, not Lawrence borough, when the type is given.
    kind = {"twp": "township", "boro": "borough"}.get(query.lower().split()[-1], query.lower().split()[-1])
    typed = [g for g in exact if TOWNS[g]["town"].lower().endswith(kind)]
    if len(exact) > 1 and kind in TYPES and typed:
        exact = typed
    if not exact:
        return {"status": "none", "candidates": []}
    return {"status": "found" if len(exact) == 1 else "ambiguous", "candidates": exact}
