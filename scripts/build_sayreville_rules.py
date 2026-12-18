"""Build data/rules_sayreville.json: Sayreville Borough (Middlesex County), Old Bridge's neighbour.

Read 2026-12-15 from the borough's own pages and checked by a second reader:
  - Fort Grumpy page (hours, residency rule, computers and TVs, "Consult Recycling Guide Booklet")
  - Sanitation Division page (what Fort Grumpy takes on Mondays and Fridays, tires, appliance pickups)
  - Recycling Information page (curbside list)
  - the Recycling Guide Booklet the Fort Grumpy page points to, which is the borough's 2025 guide. OneTrip uses its
    list of what Fort Grumpy takes, but not its closure dates, which are for 2025.
Only Monday and Friday are planned: the 1st and 3rd Saturday hours change in April and July on dates the borough
hasn't posted. Holiday closures aren't posted either, so trips near a holiday say "call first".
The county hazardous waste day, the Middlesex sources and the holiday list are copied from data/rules_old_bridge.json.
The five newer item types are added afterwards by scripts/new_items.py from data/new_items.json.

Usage: python scripts/build_sayreville_rules.py && python scripts/new_items.py
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GEOID = "3402365790"
CHECKED = "2026-12-15"
ASK = "Ask Sayreville recycling: (732) 390-7008."
FG, GUIDE, SANITATION, INFO = ("sayreville_fort_grumpy_page", "sayreville_guide_2025", "sayreville_sanitation_page",
                               "sayreville_recycling_info_page")
HHW_FLYER, COUNTY_GUIDE, COUNTY_PAGE = "middlesex_hhw_flyer_2026", "middlesex_guide_2026", "middlesex_recycle_page"
STOP = "sayreville_fort_grumpy"


def to(why, *sources, facility=STOP):
    return {"type": "facility", "facility": facility, "why": why, "sources": list(sources)}


def check(why, *sources):
    return {"type": "verify", "why": why, "sources": list(sources)}


def home(why, *sources):
    return {"type": "home", "why": why, "sources": list(sources)}


def build():
    old_bridge = json.loads((DATA / "rules_old_bridge.json").read_text(encoding="utf-8"))
    sources = {
        FG: {"title": "Sayreville: Fort Grumpy (Recycling Center)", "url": "https://www.sayreville.com/cn/webpage.cfm?tpid=16042"},
        SANITATION: {"title": "Sayreville: Sanitation Division", "url": "https://www.sayreville.com/cn/webpage.cfm?tpid=8945"},
        INFO: {"title": "Sayreville: Recycling Information", "url": "https://sayreville.com/cn/webpage.cfm?tpid=12975"},
        GUIDE: {"title": "Sayreville: Recycling and Sanitation Guide (2025, the booklet the Fort Grumpy page points to) (PDF)",
                "url": "https://www.sayreville.com/documents/Sayreville%20Recycling%20Sanitation%202025%20Guide.pdf"},
    }
    sources = {k: {**v, "last_checked": CHECKED} for k, v in sources.items()}
    for key in (HHW_FLYER, COUNTY_GUIDE, COUNTY_PAGE):
        sources[key] = copy.deepcopy(old_bridge["sources"][key])

    hours = [["07:30", "12:55"]]  # the gate closes at 12:55
    facilities = {
        STOP: {
            "name": "Fort Grumpy Recycling Center",
            "address": "3750 Bordentown Ave, Sayreville, NJ 08872",
            "where": "",
            "regular_hours": {"Mon": hours, "Fri": hours},
            "closures": ["2026-12-25", "2027-01-01"],  # both on the borough's holiday list
            "phone": "(732) 390-7043",
            "schedule_notes": [
                "Hours as posted: Monday and Friday, 7:30 AM to 1:00 PM; the gate closes at 12:55 PM.",
                "Also open the 1st and 3rd Saturday of the month, 7 AM to noon, but the borough says Saturdays change in "
                "April and July and hasn't posted the dates, so OneTrip doesn't plan Saturdays.",
                "Closed on holidays, including Christmas and New Year's Day. The borough hasn't posted its other holiday "
                "dates, so call before going near one.",
            ],
            "eligibility_known": True,
            "eligibility": [
                "Sayreville residents only. Bring proof of residency for each vehicle: a driver's license, water bill or tax bill.",
                "No contractors, landscapers or businesses. One trip per household per day.",
            ],
            "prep": [
                "You unload your own vehicle.",
                "Sort recyclables into cardboard, paper, and plastic, metal and glass. Flatten all cardboard.",
                "No box trucks, flatbeds, commercial vehicles, dump trailers or trailers 10 feet or longer.",
            ],
            "sources": [FG, SANITATION],
            "closures_checked": False,
        },
        "middlesex_hhw_day": copy.deepcopy(old_bridge["facilities"]["middlesex_hhw_day"]),
    }
    hhw = "middlesex_hhw_day"
    items = copy.deepcopy(old_bridge["items"])
    electronics = "Fort Grumpy takes computers, monitors, TVs, desktop printers, DVD players, VCRs and fax machines."
    items["laptop"]["route"] = to(electronics + " Don't put them out at the curb.", FG)
    items["electronics"]["route"] = to(electronics + " Don't put them out at the curb.", FG)
    items["plastic_bags"]["route"] = check(
        "Sayreville doesn't take plastic bags at the curb or at Fort Grumpy, and its pages don't say where they go. "
        + ASK, GUIDE)
    paint = check(
        "Fort Grumpy doesn't take paint. Middlesex County's paint program lists a Sayreville drop-off on the 1st Friday "
        "of the month, 8 AM to noon, but the borough's guide doesn't mention it and OneTrip couldn't confirm where it is. "
        + ASK, GUIDE, COUNTY_GUIDE)
    items["paint"]["options"] = {k: copy.deepcopy(paint) for k in items["paint"]["options"]}
    battery = items["battery"]["options"]
    battery["Rechargeable, lithium-ion, or button cell"] = to(
        "Fort Grumpy takes rechargeable and button cell batteries. Never put batteries in the recycling: they cause fires.", GUIDE)
    battery["Car, truck, or other lead-acid"] = to(
        "Fort Grumpy takes car batteries. It is illegal to put lead-acid batteries in the trash.", GUIDE)
    battery["Not sure"] = check("Only alkaline batteries can go in the trash (Middlesex). Check the label. " + ASK, HHW_FLYER)
    items["motor_oil"]["route"] = to(
        "Fort Grumpy doesn't take oil. The county's hazardous waste day takes motor oil, oil filters and antifreeze.",
        HHW_FLYER, GUIDE, facility=hhw)
    items["textiles"]["route"] = to(
        "Fort Grumpy takes clothes and other textiles, and has a clothing bin.", GUIDE)
    items["yard_waste"]["route"] = to(
        "Fort Grumpy takes leaves, grass, branches and large tree parts. No landscapers. Sayreville also collects "
        "leaves and branches at the curb on its posted schedule.", SANITATION)
    items["cardboard_paper"]["route"] = home(
        "No trip needed: mixed paper goes in your curbside recycling, and flattened cardboard is collected at the curb "
        "too. Fort Grumpy also takes both.", INFO, SANITATION)
    aerosol = items["aerosol_can"]["options"]
    aerosol["Empty"] = check(
        "Sayreville doesn't take aerosol cans in curbside recycling, and its pages don't say where empty ones go. " + ASK, INFO)
    aerosol["Spray paint, not empty"] = to(
        "The county's household hazardous waste day takes aerosol cans. It doesn't take empty containers.", COUNTY_GUIDE, facility=hhw)
    aerosol["Something else, not empty"] = to(
        "The county's household hazardous waste day takes aerosol cans. It doesn't take empty containers.", COUNTY_GUIDE, facility=hhw)
    aerosol["Not sure"] = check(
        "Aerosol cans that aren't empty go to the county's household hazardous waste day. Sayreville doesn't say what to "
        "do with empty ones. " + ASK, COUNTY_GUIDE, INFO)
    items["not_supported"]["route"] = {"type": "none", "why": "OneTrip doesn't have a policy for this item in Sayreville yet, "
                                                              "so it won't guess.", "sources": [FG]}
    flags = [
        {"topic": "Saturday hours", "detail": "Fort Grumpy is also open the 1st and 3rd Saturday, 7 AM to noon, but changes "
                                              "Saturdays in April and July without posted dates. OneTrip plans Mondays and Fridays only.",
         "source": FG},
        {"topic": "Holiday hours", "detail": "Sayreville says Fort Grumpy is closed on holidays but hasn't posted the dates.",
         "source": INFO},
        {"topic": "Borough guide year", "detail": "The Fort Grumpy page points to the borough's Recycling Guide Booklet, "
                                                  "which is still the 2025 edition. OneTrip uses its list of what Fort Grumpy "
                                                  "takes, not its 2025 closure dates.", "source": GUIDE},
        {"topic": "Paint", "detail": "The county lists a 1st-Friday paint drop-off in Sayreville, but the borough's guide says "
                                     "Fort Grumpy doesn't take paint. OneTrip asks people to check.", "source": COUNTY_GUIDE},
    ]
    return {
        "region": "Sayreville Borough, Middlesex County, NJ",
        "town": {"name": "Sayreville Borough", "county": "Middlesex County", "geoid": GEOID},
        "fallback_contact": "Check middlesexcountynj.gov/recycle, call Middlesex County Solid Waste Management at "
                            "732-745-4170, or call Sayreville recycling at (732) 390-7008.",
        "sources": sources,
        "facilities": facilities,
        "holidays": copy.deepcopy(old_bridge["holidays"]),
        "verification_flags": flags,
        "items": items,
    }


def main():
    (DATA / "rules_sayreville.json").write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    path = DATA / "nj" / "statewide.json"
    statewide = json.loads(path.read_text(encoding="utf-8"))
    statewide["verified_towns"][GEOID] = "rules_sayreville.json"
    path.write_text(json.dumps(statewide, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote data/rules_sayreville.json")


if __name__ == "__main__":
    main()
