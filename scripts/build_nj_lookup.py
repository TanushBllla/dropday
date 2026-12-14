"""Rebuild DropDay's New Jersey town and ZIP lookup from official Census 2020 files.

Run:  python scripts/build_nj_lookup.py

Writes:
  data/nj/towns.csv      geoid, town, county   (New Jersey municipalities)
  data/nj/zip_towns.csv  zip, geoid, land_share (how much of each ZIP area's land is in each town)

Sources (U.S. Census Bureau, 2020):
  ZIP area (ZCTA) to county subdivision relationship file:
    https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_cousub20_natl.txt
  New Jersey county names:
    https://www2.census.gov/geo/docs/reference/codes2020/cou/st34_nj_cou2020.txt
Census ZIP areas approximate USPS ZIP codes, so the app always shows the town and lets people change it.
"""

import csv
import io
import urllib.request
from collections import defaultdict
from pathlib import Path

REL_URL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_cousub20_natl.txt"
COUNTY_URL = "https://www2.census.gov/geo/docs/reference/codes2020/cou/st34_nj_cou2020.txt"
OUT = Path(__file__).resolve().parent.parent / "data" / "nj"


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read().decode("utf-8-sig")


def main():
    counties = {r["COUNTYFP"]: r["COUNTYNAME"] for r in csv.DictReader(io.StringIO(fetch(COUNTY_URL)), delimiter="|")}
    towns, land = {}, defaultdict(dict)
    for r in csv.DictReader(io.StringIO(fetch(REL_URL)), delimiter="|"):
        geoid = r["GEOID_COUSUB_20"]
        if not geoid.startswith("34") or "not defined" in r["NAMELSAD_COUSUB_20"]:
            continue
        towns[geoid] = (r["NAMELSAD_COUSUB_20"], counties[geoid[2:5]])
        if r["GEOID_ZCTA5_20"] and int(r["AREALAND_PART"] or 0) > 0:
            land[r["GEOID_ZCTA5_20"]][geoid] = int(r["AREALAND_PART"])

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "towns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["geoid", "town", "county"])
        for geoid, (name, county) in sorted(towns.items()):
            w.writerow([geoid, name, county])
    with open(OUT / "zip_towns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["zip", "geoid", "land_share"])
        for zcta in sorted(land):
            total = sum(land[zcta].values())
            for geoid, area in sorted(land[zcta].items(), key=lambda kv: -kv[1]):
                w.writerow([zcta, geoid, round(area / total, 4)])
    print(f"{len(towns)} towns, {len(land)} ZIP areas written to {OUT}")


if __name__ == "__main__":
    main()
