"""Find a New Jersey town from a town name or ZIP code. Never asks for a street address.

Data: data/nj/towns.csv and data/nj/zip_towns.csv (built from Census 2020 files by
scripts/build_nj_lookup.py), data/nj/statewide.json (NJDEP county directory, verified towns) and
data/nj/county_hhw.json (each county's household hazardous waste program, from its official page).
Census ZIP areas approximate USPS ZIP codes, so the app always shows the town it picked.
"""

import csv
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

DATA = Path(__file__).parent / "data" / "nj"
SURE_SHARE = 0.95  # a ZIP picks one town only if that town holds at least this share of its land
MIN_SHARE = 0.01  # smaller slivers aren't offered as choices
TYPES = ("township", "borough", "city", "town", "village")

with open(DATA / "towns.csv", newline="", encoding="utf-8") as f:
    TOWNS = {row["geoid"]: row for row in csv.DictReader(f)}
ZIPS = defaultdict(list)
with open(DATA / "zip_towns.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        ZIPS[row["zip"]].append((row["geoid"], float(row["land_share"])))
STATEWIDE = json.loads((DATA / "statewide.json").read_text(encoding="utf-8"))
COUNTY_HHW = json.loads((DATA / "county_hhw.json").read_text(encoding="utf-8"))


def town_name(geoid):
    """'Old Bridge township' -> 'Old Bridge Township'."""
    name = TOWNS[geoid]["town"]
    base, _, kind = name.rpartition(" ")
    return f"{base} {kind.capitalize()}" if kind in TYPES else name


def label(geoid):
    return f"{town_name(geoid)}, {TOWNS[geoid]['county']}"


def is_verified(geoid):
    return geoid in STATEWIDE["verified_towns"]


def county_info(geoid):
    county = TOWNS[geoid]["county"]
    return county, STATEWIDE["counties"][county]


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
    """A county whose official page DropDay read, but which isn't confirmed on `on`: no year-round site with hours
    and no dated event still ahead (or no item list). The app shows its program, rules and sources with a plain
    "No upcoming dates posted yet", and never a date, time or place to go."""
    return bool(program and program["sources"]) and not county_confirmed(program, on)


def no_dates_line(on):
    """What a waiting county says instead of a date. In December the new year's dates are usually still to come."""
    return ("No upcoming dates posted yet. Check back in January." if on.month == 12
            else "No upcoming dates posted yet. Check the county's page before you go.")


def _base(text):
    words = re.sub(r"[^a-z0-9 ]", " ", text.lower()).split()
    words = [w for w in words if w not in TYPES + ("twp", "boro", "nj", "new", "jersey")] or words
    return " ".join(words)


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
    wanted = _base(query)
    exact = [g for g, row in TOWNS.items() if _base(row["town"]) == wanted]
    if not exact:
        exact = sorted((g for g, row in TOWNS.items() if _base(row["town"]).startswith(wanted)),
                       key=lambda g: TOWNS[g]["town"])[:8]
    # "Lawrence Township" matches the township, not Lawrence borough, when the type is given.
    typed = [g for g in exact if TOWNS[g]["town"].lower().endswith(query.lower().split()[-1])]
    if len(exact) > 1 and query.lower().split()[-1] in TYPES and typed:
        exact = typed
    if not exact:
        return {"status": "none", "candidates": []}
    return {"status": "found" if len(exact) == 1 else "ambiguous", "candidates": exact}
