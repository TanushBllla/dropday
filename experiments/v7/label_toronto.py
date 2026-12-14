"""Label Toronto's Waste Wizard item names with DropDay's 11 item labels (v7, 2026-11-09).

Source: City of Toronto Open Data, "Waste Wizard" (2023-11-27 JSON export).
Contains information licensed under the Open Government Licence - Toronto.
https://open.toronto.ca/dataset/waste-wizard-lookup-table/

The item names were written by City of Toronto staff, not by DropDay's author, so they are an
independent source of real item wording. The LABELS below are DropDay's, assigned by hand (by Claude,
following DropDay's existing label conventions in data/train.csv and the holdouts) BEFORE any model
was scored on these rows. Toronto's own bin category is only used as a starting default.

Rules:
- A label means "this is what the item IS" in DropDay's 11 categories, not where Toronto puts it.
- "not_supported" = clearly none of DropDay's 10 item types (appliances, food, glass, furniture, ...),
  following existing conventions (a toaster, cooking oil, empty aerosol cans, light bulbs -> not_supported).
- "exclude" = genuinely ambiguous for DropDay (shoes, stains, aerosols with unknown contents, film wrap,
  books, devices with built-in batteries, fuels, ...). Excluded rows are kept in the file with the
  decision visible, but they are never used for training or scoring.

Usage: python experiments/v7/label_toronto.py RAW_JSON  (writes data/external/toronto_v7_labeled.csv)
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "external" / "toronto_v7_labeled.csv"

DEFAULT_BY_CATEGORY = {
    "blue bin": "not_supported", "garbage bin": "not_supported", "garbage": "not_supported",
    "green bin": "not_supported", "oversized item": "not_supported", "depot": "not_supported",
    "metal": "not_supported", "not accepted": "not_supported",
    "electronic waste": "electronics", "hhw": "exclude", "yard waste": "exclude", "christmas tree": "exclude",
}

LABELS = {
    "laptop": """laptops""",
    "electronics": """""",  # Electronic Waste defaults to electronics; exceptions below
    "battery": """laptop battery/batteries | nickel metal hydride (Ni-MH) battery/batteries | camera battery/batteries |
        power tool battery/batteries | single-use battery/batteries | AA battery/batteries | AAA battery/batteries |
        alkaline-manganese battery/batteries | car battery/car batteries, automobile battery/automobile batteries |
        button cell battery/batteries | C battery/batteries | cell phone battery pack | D battery/batteries |
        hearing aid battery/batteries | household batteries | lead acid battery/batteries |
        lithium ion (Li-Ion) battery/batteries | watch battery/batteries | motorcycle battery/batteries |
        nickel cadmium (Ni-Cd) battery/batteries | nickel zinc (Ni-Zn) battery/batteries | rechargeable battery/batteries |
        silver oxide battery/batteries | truck battery/batteries | vehicle battery/batteries | zinc air battery/batteries |
        zinc carbon battery/batteries | electric bike/e-bike battery/batteries | cell phone battery/batteries""",
    "paint": """acrylic paints | alkyd paints | concrete paints | drywall paints | floor paints | latex paints | marine paints |
        masonry paints | oil paints | oil-based paints | paints | spray paints | stain blocking paints | textured paints |
        undercoat paints | water-based paints | industrial aerosol paints | craft aerosol paints | automotive aerosol paints |
        deck paints | enamel paints | stucco paints | anti-rust paints""",
    "motor_oil": """engine oil | motor oil | vehicle engine antifreeze | vehicle engine coolants | engine oil containers |
        motor oil bottles/jugs/containers""",
    "household_chemicals": """paint remover | moth balls | ant trap (unused) | 2,4-D | 2,4-Dichlorophenoxyacetic acid | acid |
        adhesives (all types) | Ajax powder cleanser | acetone | algaecide | bleach | carpet cleaner | caustic chemicals |
        chemicals | chlorine | chlorine puck | cleaners | Clorox bleach | degreasers | denatured alcohol | Diazinon |
        drain cleaners | Draino | Easy-Off oven cleaner | flea powder | garden chemicals | lye | herbicides |
        household cleaning products | hydrochloric acid | insect repellents | insecticides | Javex bleach | lacquers |
        lacquer thinners | lawn chemicals | mineral spirits | disinfectants | muriatic acid | naphtha | oven cleaner |
        paint strippers | paint thinners | pesticides | photographic chemicals | swimming pool chemicals |
        rat poison/mouse poison | Roundup weed & grass killer | shellac | solvents | turpentine | urethane | varnish |
        weed killers | weed sprays | ammonia-based cleaners | contact cement thinners | fungicides | caustic soda |
        sodium hydroxide""",
    "textiles": """bed sheets | bedding | boxers | cloth napkin | clothes/old clothes | clothing | coat | curtains | drapes |
        dresses | duvet | fabric | goose down duvet | hats | jacket | jeans | linens | pants | quilt | rags | scarf | shirts |
        skirts | sweater | table cloth | tablecloth | textiles | towels | underwear | hemp fabric""",
    "yard_waste": """leaf | leaves | branches | garden brush | hedge clippings | hedge trimmings | tree limbs/tree branches |
        tree trimmings | twigs | garden trimmings | small shrubs | weeds | yard waste | pine needles |
        leaves with powdery mildew""",
    "cardboard_paper": """appliance boxes | Bristol boards | cardstock | cardboard boxes (unwaxed) | cereal boxes |
        paper coffee cup sleeves | computer paper | fax paper | construction paper | cover stock | cracker boxes |
        paper file folders | glossy paper | index cards | kraft paper | newsprint | corrugated cardboard (unwaxed) |
        packing paper | paper | paper gift tags | paper greeting cards/Christmas cards/birthday cards/gift cards |
        paper post cards | paper bags (unsoiled) | paper tubes | paper envelopes | pasta boxes | phone books |
        telephone directory books | pizza boxes (unsoiled) | paper report covers (Duotang) | paper hanging file folders |
        paper Post-it notes | paper sticky notes | poster boards | printed paper | paper potato bags | shoe boxes |
        Kleenex boxes | tissue boxes | cardboard rolls (from toilet paper, paper towels) | toilet paper tubes |
        cardboard (unwaxed) | fine paper | lined paper | writing paper | card stock | paper business cards | pasteboards |
        posters (unlaminated) | boxboard | brown kraft paper bags (unsoiled) | paper egg cartons |
        paper take-out coffee trays | catalogues | flyers | junk mail | magazines | newspapers | non-addressed mail |
        calendars (paper only) | daytimers (paper only) | diary (paper only) | gift wrapping paper (non-metallic) | manual |
        notebooks/notepads | paper envelopes with plastic windows | paper gift bags | paper gift boxes | spiral bound books |
        wrapping paper (tissue) | workbooks | paper sugar bags | paper flour bags | laundry detergent boxes (unwaxed) |
        detergent boxes (unwaxed) | dish detergent boxes (unwaxed) | cookie boxes | boxes (from tissues) |
        barbecue/BBQ charcoal paper bags | molded paper berry/produce boxes/baskets (unsoiled) | cardboard tubes""",
    "plastic_bags": """clear plastic recycling bags | plastic dry cleaning bags | polyethylene dry cleaning bags |
        plastic bags (contained fertilizer) | plastic bags (contained mulch) | plastic bags (contained manure) |
        plastic bags (contained peat moss) | plastic bags (contained road salt) | plastic bags (contained soil) |
        plastic bags (contained compost) | plastic bags (contained sand) | plastic bags (contained triple mix) |
        plastic bags (soft and stretchy) | polyethylene plastic bags | plastic flyer bag | plastic newspaper bags |
        plastic mailing/shipping bags/envelopes (soft & stretchy) | plastic bread bags (non-foil) | plastic bulk food bags |
        plastic grocery bags | plastic produce bags | plastic retail bags | plastic sandwich bags | plastic shopping bags |
        polyethylene bags | reclosable plastic bags (not stand-up pouch type) | resealable plastic bags (not stand-up pouch type) |
        Ziploc bags | Ziploc freezer bags | Ziploc sandwich bags""",
    "not_supported": """used cooking oil/olive oil/vegetable oil (large amount) | deep fryer oil |
        halogen light bulbs/ halogen lightbulbs | incandescent light bulbs/incandescent lightbulbs | vehicle headlight bulbs |
        light bulbs/lightbulbs | LED (light-emitting diode)light bulbs/LED lightbulbs |
        food grease/bacon grease/animal fat (large amount) | barbecue/BBQ propane tanks/cylinders | butane gas tanks |
        compact fluorescent lights (CFL) | fluorescent light tubes | compressed gas tanks (residential) | acetylene cylinders |
        fire extinguishers | fluorescent light bulb | fluorescent light tube | helium tanks/cylinders | mercury switch |
        mercury thermometer | mercury thermostat | oxygen tanks/cylinders | fluorescent light bulbs/fluorescent lightbulbs |
        propane tanks/cylinders | lighter (with fluid) | Zippo lighter (with fluid) | Bic lighter (with fluid) |
        anti-fungal creams | anti-bacterial creams | drugs | epinephrine auto injectors | epipen | hypodermic needle |
        inhaler/puffer (not empty) | insulin pens | lancets | medical injectors | medicine/medication | needles (healthcare) |
        pharmaceuticals | pills | prescription medications | medical sharps | supplements | syringes |
        Ventolin inhaler (not empty) | vitamins | over-the-counter medications | UV and germicidal light bulbs |
        projector light bulbs | Wi-Fi light bulbs | freon cylinders | nitrogen cylinders |
        carbon dioxide cylinders/tanks (residential) | pressurized gas cylinders""",
}

EXCLUDE = """
    computers (desktop/portable) | computer notebooks/notepads | musical/singing birthday/greeting cards |
    printer ink/printer cartridges/printer toner cartridges | single-use disposable cameras | smart pens/stylus pens |
    electric guitars | electric/electronic musical instruments (wired/wireless) | electronic keyboards/digital pianos |
    musical instruments with built-in electronics | synthesizers | small satellite dishes | white noise machines |
    drones with audio/visual recording equipment | pedal boards/pedalboards | electronic tuners | electronic metronomes |
    spray paint cans (empty) | sales receipts (matte paper) | cigarette packages | paper CD/DVD cases |
    paper takeout burger boxes (unsoiled) | paper lottery tickets | cardboard produce baskets | books/textbooks/text books |
    hardcover books/hard cover books | novels | paperback books | soft cover books | shredded confidential documents |
    shredded paper/files | cardboard nut cans | Pringles cans | cardboard cans | cardboard coffee cans | boxboard cans |
    cardboard cocoa powder cans | cardboard raisins cans | cardboard potato chips containers |
    cardboard powdered drink mix cans | cardboard refrigerated dough containers | spiral cardboard cans | coffee cans |
    aseptic cartons | Tetra Pak containers | gable top containers | juice boxes | juice cartons | almond milk cartons |
    milk cartons | soy milk cartons | soup cartons | wine cartons | Tim Horton's Take 12 | molded pulp vegetable trays |
    paper airplane | Chinet paper plates/bowls (unsoiled) | paper plates (unsoiled) | paper takeout fries boxes (unsoiled) |
    paper takeout containers (unsoiled) | milk bags (outer) | milk bags (inner) | frozen vegetable bags (soft & stretchy) |
    frozen fruit bags (soft & stretchy) | plastic overwrap (around paper towels) | plastic overwrap (around catalogue) |
    plastic overwrap (around magazine) | plastic overwrap (around pop cans) | plastic overwrap (around napkins) |
    plastic overwrap (around toilet paper) | plastic overwrap (around pop bottles) | plastic overwrap (around water bottles) |
    plastic overwrap (around diapers) | plastic overwrap (around feminine hygiene products) | insect repellent cans |
    plastic bleach bottles | empty paint cans (metal) | metal paint can lids | plastic paint pails/cans (non-black, empty) |
    plastic paint trays (non-black, empty) |
    oil tank (full or partially full) | gas tank (full or empty) | diesel tank (full or empty) | furnace oil tanks |
    polychlorinated biphenyls (PCBs) | asbestos | light ballasts with PCBs | grass | grass clippings | thatch | tree stump |
    large branch | tree | tree trunk |
    costume | cushions | shoes | footwear | boots | sandals | sneakers | runners | hand bags | purse | backpack | book bag |
    school bag | window covering | microfibre cloth | yarn | spun wool | threads | thread | canvas | burlap | burlap bag |
    menstrual pad (fabric, reusable) | fabric reusable bags (cloth, cotton, nylon, polyester etc.) | nylons | pantyhose |
    stuffed animals/teddy bears | flags | drop cloth | drop sheet | landscape fabric | life jacket/personal floatation device (PFD) |
    alarm clock | battery charger | electrical power bars/powerbars | earphones | earbuds | video game |
    garage door opener/remotes | remote controls NOT supplied or used with IT/telecommunications/audio-video equipment |
    musical keyboard | slide projection carousel | hearing aid | watch | key fobs | fan/air conditioner remote controls |
    ring lights | headlamps | bike/bicycle lights | paper shredder | power tools (with removable batteries) |
    electric razors/shavers/trimmers (with removable batteries) | electric toothbrushes (with removable batteries) |
    flashlights (with removable batteries) | smoke alarms/smoke detectors (with removable batteries) |
    carbon monoxide alarms/detectors (with removable batteries) | Christmas bulbs/Christmas lights | holiday lights |
    string lights | light strips | solar garden lamp | solar garden light | solar lamp | extension cords | cord |
    electrical wire | wiring | wire | vape pens | portable vaporizers | bathroom scale | kitchen scale | clock | thermostat |
    programmable thermostat | digital/electronic thermometer (e.g. body, food, outdoor) |
    blueprint | blueprint paper | carbon paper | carbon tissue | carbonic paper | laminated paper |
    metallic gift wrapping paper | paper chip bag | paper coffee cups | frozen food box | cardboard boxes (waxed) |
    corrugated cardboard (waxed) | cardboard (waxed) | detergent box (waxed) | dish detergent box (waxed) |
    laundry detergent box (waxed) | sales receipts (shiny/thermal paper) | stone paper |
    paper ice cream boxes/ ice cream cartons | foil-lined paper/boxboard/cardboard (e.g. takeout containers/lids, insulated boxes) |
    label sheets | hot drink paper cup | takeout paper coffee cup | paper cups (cone-shaped) |
    black plastic bags | vinyl plastic bags | plastic mattress bags | bubble wrap | bubblewrap | bubbled plastic packaging |
    Cling wrap | Saran wrap | food wrap | plastic food wrap | shrink wrap | stretch wrap | silage wrap |
    vacuum sealed plastic wrap | potato chip bags | pet food bag/dog food bag/cat food bag |
    plastic liner bag (from cereal box) | plastic liner bag (from cracker box) | plastic reusable bags |
    reusable grocery/shopping bags | mesh bag (contained clementines) | mesh bag (contained mandarins) |
    mesh bag (contained onions) | mesh bag (contained oranges) | mesh produce bag | plastic mesh bag |
    plastic netting bag (for fruits) | rice bag | dog strangling vine | garlic mustard plant | giant hogweed |
    invasive plant | poison ivy | poisonous plant | ant trap (used) | road salt | rock salt | ice salt |
    plastic paint bag (empty) | plastic paint tray liners (non-black, empty) |
    molded paper berry/produce boxes/baskets (food-soiled) | brown kraft paper bags (food-soiled) |
    Chinet paper plates/bowls (food-soiled) | paper takeout fries boxes (food soiled) | paper bags (food-soiled) |
    paper takeout burger boxes (food-soiled) | paper plates (food-soiled)/food soiled paper | paper popcorn bag |
    paper takeout containers (food soiled) | pizza boxes (food-soiled) | cactus (including soil) | cut flowers |
    indoor plant | dried flowers | flowers (real) | flower bouquet | houseplants | indoor potted plant |
    garland (real) | wreath (real) | Christmas tree (real)
"""
# Everything else in HHW and Yard Waste stays "exclude" by default (fuels, sealers, cosmetics, stains,
# aerosols with unknown contents, devices with built-in batteries, mulch, bark, fruit, cannabis, ...).


def split_list(text):
    return {x.strip() for x in text.split(" | ") if x.strip()}


def decisions():
    out = {}
    for label, text in LABELS.items():
        for item in split_list(" ".join(text.split())):
            assert item not in out, f"labeled twice: {item}"
            out[item] = label
    for item in split_list(" ".join(EXCLUDE.split())):
        assert item not in out, f"labeled and excluded: {item}"
        out[item] = "exclude"
    return out


def main(raw_path):
    raw = json.load(open(raw_path))
    explicit = decisions()
    used, rows, seen_text = set(), [], set()
    for x in raw:
        name = " ".join(x["item"].split())
        cat = x["category"].strip().lower()
        label = explicit.get(name, DEFAULT_BY_CATEGORY[cat])
        if name in explicit:
            used.add(name)
        text = name.replace("/", " / ").replace("  ", " ")
        if text.lower() in seen_text:
            continue  # exact duplicate item name
        seen_text.add(text.lower())
        rows.append({"id": x["id"], "text": text, "toronto_category": x["category"].strip(), "label": label})
    missing = sorted(set(explicit) - used)
    assert not missing, f"decisions that matched no item: {missing}"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "text", "toronto_category", "label"])
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(f"{len(rows)} rows -> {OUT.relative_to(ROOT)}")
    print(Counter(r["label"] for r in rows).most_common())


if __name__ == "__main__":
    main(sys.argv[1])
