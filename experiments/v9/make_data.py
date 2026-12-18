"""v9 data: five new items. Relabels Toronto and Brisbane rows that OneTrip used to call "not supported".

Every decision is a rule below; the source files stay untouched. Run from the project root.
Writes data/external/toronto_v9_train.csv, data/external/brisbane_v9_test.csv and data/label_changes_v9.csv
(the older authored test files whose items are now covered).
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
# First match wins. None = too ambiguous now, left out.
RULES = [
    (r"food from", "keep"),
    (r"aerosol|spray (paint )?cans?|hairspray cans|mousse cans|shaving cream|whip\w+ cream cans|bug spray cans|spray deodorant|dry shampoo", "keep"),
    (r"inner tube|tyres and tubes|bike tires|bicycle tires?|water tubes", "keep"),
    (r"tire rim|bicycles?$|bicycle / bike|stationary bike", "metal_appliances"),
    (r"\b(tires?|tyres?)\b", "tires"),
    (r"flower bulb|plant bulb|christmas (bulbs|lights)|holiday lights|string lights|light (switch|fixture|ballast|strips?)|ring lights|bike lights", "keep"),
    (r"light ?bulbs?|lightbulbs?|fluorescent|fluoro|\(cfl\)|headlight bulbs", "light_bulbs"),
    (r"vehicle propane tank|furnace oil|scuba|oxygen|acetylene|welding|nitrogen|carbon dioxide|helium|freon|nitrous|compressed gas|pressurized gas|hot water", "keep"),
    (r"propane|gas bottles|butane|camping stove fuel canisters", "propane_tank"),
    (r"caps?( and lids)?$|lids?\b|cartons?|clamshell|tubs?\b|wax|trays?|foil|carrier|overwrap|ink|paint|antifreeze|brake|oil (bottles?|container)|windshield washer fluid|bleach|nail polish|with pills|cardboard|boxboard|pringles|coffee cans|roofing|caulk|dough cans|hot water bottle|soy fish|cleaning spray|broken|nuts and bolts|mirror|lined|paper|foam|polystyrene", "keep"),
    (r"glass (jars?|bottles?|carboy)|(wine|beer|liquor|spirit|alcohol|pop|soda|juice|pet|pete|hdpe|plastic|aluminum|glass|drink|water|condiment)\b.*\bbottles?\b|\bbottles?\b.*(food|beverage)|(beer|food|soup|fish|salmon|sardines?|tuna|steel|tomato sauce|pasta sauce|pop|soda|beverage|aluminum|aluminium|tin) cans?\b|cans \(steel\)|aluminium cans|mason jars$|baby food glass jar|plastic jugs?$|plastic jars$|^glass containers$|milk jug|empty plastic bottles|glass jars", "bottles_cans"),
    (r"air condition|dehumidif|refrigerator$|fridges?$|freezers?\b|deep freeze|^(stove|oven|ovens|washer|dryer|clothes dryer|dishwasher|barbecue / bbq)$|washer that|gas clothes dryer|the dishwasher|broken dishwasher|charcoal grill|gas grill|white goods|old refrigerator|wine cooler fridge|mini fridge|beer fridge|large metal household appliance|household appliances$|wood burning stove|metal (chairs|sink|vanity|fireplace|barrel|range hood|exhaust hood|safe|table|bed frame|coat racks|wheelbarrow|shed|swing set|mailbox|weight|cooler|doors|garage doors|shelv)|cast iron sink|aluminum (siding|doors)|scrap metal|aluminium scrap|bed bases \(metal\)|coat hangers \(metal\)|car parts \(steel|^metal \(steel|^steel$|microwave oven", "metal_appliances"),
]
AMBIGUOUS = re.compile(r"^(microwave oven|microwaves|household appliances|aluminum bottles|metal .*bottles|.*reusable.*bottles?.*|.*(water cooler).*|plastic baby bottles|stainless steel bottles|nalgene.*|.*squeezable.*|car parts.*|a microwave|coat hangers \(metal\))$", re.I)


def new_label(text, label):
    if label != "not_supported":
        return label
    if AMBIGUOUS.match(text.strip()):
        return "exclude"
    for pattern, new in RULES:
        if re.search(pattern, text.strip(), re.I):
            return label if new == "keep" else new
    return label


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8", newline="")))


def write(p, rows, fields):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    tor = [{**r, "old": r["label"], "label": new_label(r["text"], r["label"])} for r in read(D / "external/toronto_v7_labeled.csv")]
    write(D / "external/toronto_v9_train.csv", [r for r in tor if r["label"] != "exclude"], ["text", "label"])
    bri = [{**r, "old": r["label"], "label": new_label(r["text"], r["label"])} for r in read(D / "external/brisbane_v8_test.csv")]
    write(D / "external/brisbane_v9_test.csv", [r for r in bri if r["label"] != "exclude"], ["text", "label"])
    changed = []
    for p in sorted(D.glob("*.csv")):
        if p.name in ("holdout_v9.csv", "train_v9.csv", "label_changes_v9.csv"):
            continue
        for r in read(p):
            if r.get("label") == "not_supported" and new_label(r["text"], "not_supported") != "not_supported":
                changed.append({"file": p.name, "text": r["text"], "label_v9": new_label(r["text"], "not_supported")})
    write(D / "label_changes_v9.csv", changed, ["file", "text", "label_v9"])
    for name, rows in (("toronto", tor), ("brisbane", bri)):
        for lab in ("bottles_cans", "light_bulbs", "tires", "metal_appliances", "propane_tank", "exclude"):
            print(name, lab, " ; ".join(r["text"] for r in rows if r["label"] == lab and r["old"] != lab))
    print(changed)
