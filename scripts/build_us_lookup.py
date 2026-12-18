"""Build OneTrip's town and ZIP lookup for states beyond New Jersey, from the same official Census 2020 files.

Run:  python scripts/build_us_lookup.py RI DE CT ...

Writes (New Jersey keeps its own files in data/nj/):
  data/us/towns.csv      geoid, town, county, state   (every county subdivision in the given states)
  data/us/zip_towns.csv  zip, geoid, land_share       (how much of each ZIP area's land is in each town)

Sources (U.S. Census Bureau, 2020):
  ZIP area (ZCTA) to county subdivision relationship file:
    https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_cousub20_natl.txt
  County names:
    https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt
In New England, New Jersey and some other states a county subdivision is a real town with its own government. In
others it is a Census county division (CCD) with no government; the state's own rules file says how those are used.
"""

import csv
import io
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

REL_URL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_cousub20_natl.txt"
COUNTY_URL = "https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt"
OUT = Path(__file__).resolve().parent.parent / "data" / "us"
FIPS = {"AL": "01", "AK": "02", "AZ": "04", "AR": "05", "CA": "06", "CO": "08", "CT": "09", "DE": "10", "DC": "11",
        "FL": "12", "GA": "13", "HI": "15", "ID": "16", "IL": "17", "IN": "18", "IA": "19", "KS": "20", "KY": "21",
        "LA": "22", "ME": "23", "MD": "24", "MA": "25", "MI": "26", "MN": "27", "MS": "28", "MO": "29", "MT": "30",
        "NE": "31", "NV": "32", "NH": "33", "NM": "35", "NY": "36", "NC": "37", "ND": "38", "OH": "39", "OK": "40",
        "OR": "41", "PA": "42", "RI": "44", "SC": "45", "SD": "46", "TN": "47", "TX": "48", "UT": "49", "VT": "50",
        "VA": "51", "WA": "53", "WV": "54", "WI": "55", "WY": "56"}


def fetch(url):
    with urllib.request.urlopen(url, timeout=300) as response:
        return response.read().decode("utf-8-sig")


def main(states):
    states = sorted({s.upper() for s in states} - {"NJ"})
    wanted = {FIPS[s]: s for s in states}
    counties = {r["STATEFP"] + r["COUNTYFP"]: r["COUNTYNAME"]
                for r in csv.DictReader(io.StringIO(fetch(COUNTY_URL)), delimiter="|")}
    towns, land = {}, defaultdict(dict)
    for r in csv.DictReader(io.StringIO(fetch(REL_URL)), delimiter="|"):
        geoid = r["GEOID_COUSUB_20"]
        if not geoid or geoid[:2] not in wanted or "not defined" in r["NAMELSAD_COUSUB_20"]:
            continue
        towns[geoid] = (r["NAMELSAD_COUSUB_20"], counties[geoid[:5]], wanted[geoid[:2]])
        if r["GEOID_ZCTA5_20"] and int(r["AREALAND_PART"] or 0) > 0:
            land[r["GEOID_ZCTA5_20"]][geoid] = int(r["AREALAND_PART"])

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "towns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["geoid", "town", "county", "state"])
        for geoid, (name, county, state) in sorted(towns.items()):
            w.writerow([geoid, name, county, state])
    with open(OUT / "zip_towns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["zip", "geoid", "land_share"])
        for zcta in sorted(land):
            total = sum(land[zcta].values())
            for geoid, area in sorted(land[zcta].items(), key=lambda kv: -kv[1]):
                w.writerow([zcta, geoid, round(area / total, 4)])
    by_state = defaultdict(int)
    for _, _, s in towns.values():
        by_state[s] += 1
    print(f"{len(towns)} towns ({dict(by_state)}), {len(land)} ZIP areas written to {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
