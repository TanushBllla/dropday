"""Label Brisbane's "What goes in my bins" item names with DropDay's 11 labels (v8 fresh test, 2026-11-09).

Source: Brisbane City Council, "Waste and recycling - What goes in my bins", via data.gov.au,
CC BY 4.0 (https://data.brisbane.qld.gov.au/explore/dataset/what-goes-in-my-bin).
Labels follow the same conventions as experiments/v7/label_toronto.py and were set before any model
was scored on these rows. Default: not_supported. Every row is test data (never trained on).

Usage: python experiments/v8/label_brisbane.py RAW_JSON
"""

import csv
import hashlib
import json
import shutil
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXT = ROOT / "data" / "external"
OUT, LOCK = EXT / "brisbane_v8_test.csv", EXT / "LOCK_v8.txt"

LABELS = {
    "electronics": ["Electronic waste", "Keyboards", "Mobile phones", "Remote controls", "Televisions"],
    "battery": ["Batteries (household, lithium, rechargeable)",
                "Batteries (lead acid car, e-bike, e-scooter, rechargeable tools)", "Solar batteries"],
    "paint": ["Paint (water or oil based)"],
    "motor_oil": ["Antifreeze", "Motor oil, sump oil, gear oil", "Oil (vehicle)"],
    "household_chemicals": ["Chemicals", "Dry cleaning solvents", "Fungicide (insecticides)",
                            "Herbicides (weed killers)", "Insect sprays", "Swimming pool chemicals",
                            "Photogenic chemicals", "Metal polish with solvent"],
    "textiles": ["Clothing and textiles (good condition)", "Clothing and textiles (poor condition)",
                 "Curtains (good condition)", "Curtains (poor condition", "Rags", "Sheets and towels"],
    "yard_waste": ["Branches and leaves", "Leaves", "Garden waste", "Prunings (shrubs)", "Sticks, twigs and branches",
                   "Weeds", "Palm fronds"],
    "cardboard_paper": ["Cardboard (non-waxed)", "Envelopes", "Junk mail", "Magazines", "Newspapers", "Paper",
                        "Phone books", "Pizza boxes", "Toilet paper rolls", "Business cards", "Sticky notes"],
    "plastic_bags": ["Bags (plastic bags)", "Shopping bags (plastic)", "Snaplock or Ziplock bags", "Ziplock bags",
                     "Plastic and biodegradable fresh produce bags"],
    "exclude": [
        "Computers, laptops and monitors", "Data storage devices (USBs, hard drives, CDs and DVDs and their cases)",
        "EPIRB (emergency position indicating radio beacons)", "Vapes or e-cigarettes", "Vape pods or e-liquid bottles",
        "Solar panels", "Cartridges (printer and toner)", "Printer and ink cartridges", "Electric blankets",
        "Paint tins (empty and dry)", "Oil can (empty)", "Brake fluid", "Hazardous waste", "Floor care products",
        "Fibreglass resins", "Petrol", "Fuel (petrol) containers", "Shoes (poor condition)", "Shoes (good condition)",
        "Boots (safety)", "Wetsuits", "Vines", "Grass clippings", "Bark (loose)", "Flowers", "Plants (small)",
        "Bamboo plants", "Palm trunks", "Tree stumps", "Wood (untreated)", "Butchers paper", "Egg cartons",
        "Shredded paper", "Books (unusable)", "Books (usable)", "Disposable paper plates",
        "Wrapping paper (foil and plastic coated)", "Cardboard (plasticised or waxed)", "Receipts", "Matchbox",
        "Wax boxes", "Frozen food bags", "Bags (reuseable bags made of woven polypropylene)",
        "Cling wrap (and snack, sandwich and freezer bags)", "Soft plastic", "Plastic wrap low density polyethylene (LDPE)",
        "Dry pet food bags", "Confectionary bags", "Chip and cracker packets", "Cereal box plastic liners", "Bubble wrap",
        "Citrus bag netting", "Sealers, silicones and builder fillers", "Silicone", "Asbestos",
    ],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(raw_json):
    if OUT.exists():
        sys.exit(f"{OUT.name} already exists; it is labeled and locked once.")
    raw = json.load(open(raw_json))
    names = [" ".join(x["item_name"].split()) for x in raw]
    decided = {n: lab for lab, items in LABELS.items() for n in items}
    missing = sorted(set(decided) - set(names))
    assert not missing, f"decisions that matched no item: {missing}"
    rows = [{"text": n, "label": decided.get(n, "not_supported")} for n in names]
    raw_copy = EXT / "raw" / "brisbane_what_goes_in_my_bin.json"
    shutil.copyfile(raw_json, raw_copy)
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["text", "label", "origin"])
        w.writerows([[r["text"], r["label"], "brisbane_what_goes_in_my_bin"] for r in rows if r["label"] != "exclude"])
    lines = [f"# Locked {datetime.now().isoformat(timespec='seconds')} before any model was scored on it."]
    lines += [f"{sha(p)}  {p.relative_to(ROOT)}" for p in (raw_copy, OUT)]
    LOCK.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(Counter(r["label"] for r in rows).most_common())


if __name__ == "__main__":
    main(sys.argv[1])
