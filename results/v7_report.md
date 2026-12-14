# v7 report (2026-11-09T23:13)

Frozen winner: **hybrid+Tb C10 ws1.0 wu0.05** {'features': 'hybrid', 'C': 10, 'ws': 1.0, 'wu': 0.05}, pre-fill rule {'min_score': 0.5, 'min_margin': 0.3, 'pair_margin': 0.75, 'ambiguous_terms': True}.
Rules fixed beforehand: [v7_gate.md](v7_gate.md). Selection: [v7_selection.md](v7_selection.md).

## Toronto-test (905 real item names, scored once)

| System | Top choice (all) | Supported items right | Not-supported right | Pre-filled | Wrong pre-fills | Not-supported pre-filled as an item |
|---|---|---|---|---|---|---|
| keyword | 117/905 (12.9%) | 88/183 (48.1%) | 29/722 (4.0%) | 181 (20.0%) | 64 | 53 |
| v3 | 491/905 (54.3%) | 142/183 (77.6%) | 349/722 (48.3%) | 331 (36.6%) | 101 | 95 |
| v7 | 815/905 (90.1%) | 161/183 (88.0%) | 654/722 (90.6%) | 778 (86.0%) | 45 | 37 |

For the keyword baseline, 'pre-filled' means a keyword matched.

Near-duplicates (similarity >= 0.8) between Toronto-test and the v7 training pool: 284 pairs, 183 test rows.
- Without them, v3: top choice 362/722, supported 84/122, wrong pre-fills 79.
- Without them, v7: top choice 642/722, supported 103/122, wrong pre-fills 39.

| Label | Rows | keyword | v3 | v7 |
|---|---|---|---|---|
| battery | 15 | 15 | 15 | 15 |
| cardboard_paper | 41 | 31 | 36 | 37 |
| electronics | 45 | 6 | 27 | 41 |
| household_chemicals | 30 | 8 | 22 | 23 |
| laptop | 1 | 1 | 1 | 1 |
| motor_oil | 3 | 3 | 3 | 3 |
| not_supported | 722 | 29 | 349 | 654 |
| paint | 11 | 11 | 6 | 11 |
| plastic_bags | 15 | 8 | 15 | 14 |
| textiles | 15 | 3 | 11 | 12 |
| yard_waste | 7 | 2 | 6 | 4 |

Wrong pre-fills, v3 (101):

- 'cleaning spray bottles (empty)': not_supported -> household_chemicals
- 'plastic clamshell containers': not_supported -> plastic_bags
- 'plastic berry containers': not_supported -> plastic_bags
- 'plastic dip containers': not_supported -> plastic_bags
- 'plastic hummus containers': not_supported -> plastic_bags
- 'plastic carboy': not_supported -> plastic_bags
- 'plastic knife': not_supported -> plastic_bags
- 'plastic jugs': not_supported -> plastic_bags
- 'plastic knives': not_supported -> plastic_bags
- 'plastic ice cream tubs / plastic ice cream container': not_supported -> plastic_bags
- 'plastic buckets': not_supported -> plastic_bags
- 'plastic pails (<20 L)': not_supported -> plastic_bags
- 'ductile foam sheets': not_supported -> textiles
- 'pool tarp': not_supported -> household_chemicals
- 'pool cover': not_supported -> household_chemicals
- 'pool liner': not_supported -> household_chemicals
- 'vinyl pool liner': not_supported -> household_chemicals
- 'used cooking oil / olive oil / vegetable oil (large amount)': not_supported -> motor_oil
- 'cardboard barrel': not_supported -> cardboard_paper
- 'plastic plant': not_supported -> plastic_bags
- 'baby wipes': not_supported -> textiles
- 'Bounce dryer sheets': not_supported -> textiles
- 'butcher paper (for wrapping meat)': not_supported -> cardboard_paper
- 'cleaning pads': not_supported -> household_chemicals
- 'clothes hangers': not_supported -> textiles
- 'compostable plastic': not_supported -> plastic_bags
- 'computer discs': not_supported -> electronics
- 'cotton buds': not_supported -> textiles
- 'cotton swab': not_supported -> textiles
- 'ear cleaner': not_supported -> household_chemicals
- 'hardened spray foam': not_supported -> household_chemicals
- 'freezer paper': not_supported -> cardboard_paper
- 'garden sprinkler': not_supported -> household_chemicals
- 'hair brush': not_supported -> yard_waste
- 'inner tube': not_supported -> electronics
- 'nail clippings': not_supported -> yard_waste
- 'nylon tea bags': not_supported -> plastic_bags
- 'paper envelope with fibre cushioning': not_supported -> cardboard_paper
- 'parchment paper': not_supported -> cardboard_paper
- 'photographic paper': not_supported -> cardboard_paper
- 'plastic (black)': not_supported -> plastic_bags
- 'plastic gift card': not_supported -> plastic_bags
- 'plastic hanger': not_supported -> plastic_bags
- 'plastic piping': not_supported -> plastic_bags
- 'plastic seal (from yogurt container)': not_supported -> plastic_bags
- 'plastic straw': not_supported -> plastic_bags
- 'plastic table cloth': not_supported -> plastic_bags
- 'plastic tag': not_supported -> plastic_bags
- 'silk tea bags': not_supported -> plastic_bags
- 'squeeze tube': not_supported -> electronics
- 'static sheets': not_supported -> textiles
- 'electric radiator': not_supported -> motor_oil
- 'Swiffer sheets': not_supported -> textiles
- 'VHS (Video Home System) video tapes / cassettes / vcr tapes / vhs tapes / videotapes': not_supported -> electronics
- 'board game': not_supported -> electronics
- 'boxers': textiles -> cardboard_paper
- 'plastic cooler': not_supported -> plastic_bags
- 'nasal tube': not_supported -> electronics
- 'dead deer': not_supported -> electronics
- 'dead rodent': not_supported -> electronics
- 'dead mouse': not_supported -> electronics
- 'cellulose-lined paper bag': not_supported -> cardboard_paper
- 'paper cupcake cups / wrappers': not_supported -> cardboard_paper
- 'kraft / brown paper towels': not_supported -> cardboard_paper
- 'pizza': not_supported -> cardboard_paper
- 'puppy training pad (paper)': not_supported -> cardboard_paper
- 'paper serviettes': not_supported -> cardboard_paper
- 'sweets': not_supported -> textiles
- 'tea leaves': not_supported -> yard_waste
- 'laptop charging cables / laptop chargers': electronics -> laptop
- 'oil paints': paint -> motor_oil
- 'paint thinners': household_chemicals -> paint
- 'USB flash drives / sticks': electronics -> yard_waste
- 'spray paints': paint -> household_chemicals
- 'lancets': not_supported -> textiles
- 'dead coyote': not_supported -> electronics
- 'metal fireplace screen': not_supported -> electronics
- 'electronic air cleaner / purifier': not_supported -> household_chemicals
- 'oil-filled heater / radiator': not_supported -> motor_oil
- 'exercise machine': not_supported -> electronics
- 'rowing machine': not_supported -> electronics
- 'rototiller': not_supported -> household_chemicals
- 'cement powder': not_supported -> household_chemicals
- 'pool heater': not_supported -> household_chemicals
- 'dead animal (large)': not_supported -> electronics
- 'sofa bed': not_supported -> textiles
- 'laundry basket': not_supported -> textiles
- 'clothes basket': not_supported -> textiles
- 'baby swing': not_supported -> textiles
- 'hockey sticks': not_supported -> yard_waste
- 'coat rack': not_supported -> textiles
- 'duct cleaning bags': not_supported -> plastic_bags
- 'pool filter': not_supported -> household_chemicals
- 'grey box (old paper recycling box)': not_supported -> cardboard_paper
- 'clown wig': not_supported -> textiles
- 'plastic sheet protectors': not_supported -> plastic_bags
- 'paper container lined with PLA / bio-plastic': not_supported -> cardboard_paper
- 'dead skunk': not_supported -> electronics
- 'soy waxed paper': not_supported -> cardboard_paper
- 'bug spray cans (empty)': not_supported -> household_chemicals
- 'paper / hanging air fresheners': not_supported -> cardboard_paper

Wrong pre-fills, v7 (45):

- 'cleaning spray bottles (empty)': not_supported -> household_chemicals
- 'plastic envelopes (around greeting cards)': not_supported -> cardboard_paper
- 'posters (unlaminated)': cardboard_paper -> not_supported
- 'Kobo': electronics -> not_supported
- 'smart glasses': electronics -> not_supported
- 'Walkmans': electronics -> not_supported
- 'cardboard barrel': not_supported -> cardboard_paper
- 'audio cassette tapes': not_supported -> electronics
- 'butcher paper (for wrapping meat)': not_supported -> cardboard_paper
- 'cleaning pads': not_supported -> household_chemicals
- 'clothes hangers': not_supported -> textiles
- 'computer discs': not_supported -> electronics
- 'ear cleaner': not_supported -> household_chemicals
- 'hardened spray foam': not_supported -> household_chemicals
- 'freezer paper': not_supported -> cardboard_paper
- 'hair brush': not_supported -> yard_waste
- 'Metropass': not_supported -> electronics
- 'nylon tea bags': not_supported -> plastic_bags
- 'paper envelope with fibre cushioning': not_supported -> cardboard_paper
- 'parchment paper': not_supported -> cardboard_paper
- 'photographic paper': not_supported -> cardboard_paper
- 'silk tea bags': not_supported -> plastic_bags
- 'static sheets': not_supported -> textiles
- 'VHS (Video Home System) video tapes / cassettes / vcr tapes / vhs tapes / videotapes': not_supported -> electronics
- 'hats': textiles -> not_supported
- 'musical instruments (non-electronic)': not_supported -> electronics
- 'manual typewriter': not_supported -> cardboard_paper
- 'dead mouse': not_supported -> electronics
- 'cellulose-lined paper bag': not_supported -> cardboard_paper
- 'kraft / brown paper towels': not_supported -> cardboard_paper
- 'paper serviettes': not_supported -> cardboard_paper
- 'tea leaves': not_supported -> yard_waste
- 'laptop charging cables / laptop chargers': electronics -> laptop
- 'denatured alcohol': household_chemicals -> not_supported
- 'epinephrine auto injectors': not_supported -> household_chemicals
- 'oil-filled heater / radiator': not_supported -> motor_oil
- 'cement powder': not_supported -> household_chemicals
- 'sofa bed': not_supported -> textiles
- 'coat rack': not_supported -> textiles
- 'wardrobe': not_supported -> textiles
- 'entertainment unit': not_supported -> electronics
- 'duct cleaning bags': not_supported -> plastic_bags
- 'blue box': not_supported -> cardboard_paper
- 'grey box (old paper recycling box)': not_supported -> cardboard_paper
- 'pine needles': yard_waste -> not_supported

## Regression sets (seen before; natural phrasing)

| Set | v3 top choice | v7 top choice | v3 pre-filled | v7 pre-filled | v3 wrong pre-fills | v7 wrong pre-fills |
|---|---|---|---|---|---|---|
| test.csv | 82/89 | 83/89 | 72 | 74 | 1 | 2 |
| holdout_v2.csv | 78/88 | 83/88 | 72 | 78 | 2 | 0 |
| holdout_v3.csv | 85/88 | 86/88 | 78 | 83 | 0 | 1 |
| holdout_v4.csv | 38/44 | 37/44 | 34 | 34 | 2 | 2 |
| holdout_v5.csv | 22/40 | 30/40 | 15 | 23 | 1 | 3 |
| holdout_v6.csv | 32/47 | 33/47 | 25 | 30 | 3 | 5 |
| **all** | 337/396 | 352/396 | 296 | 322 | 9 | 13 |

Newly wrong pre-fills (10):

- 'an empty cereal box': cardboard_paper -> not_supported
- 'watch and calculator coin cells': battery -> electronics
- 'used AAAs from the game controllers': battery -> electronics
- 'an old bottle of toilet bowl cleaner': household_chemicals -> not_supported
- 'AAAs I pulled out of the wireless mouse': battery -> electronics
- 'the e-bike's removable power pack': battery -> not_supported
- 'a pill bottle full of hearing aid cells': battery -> not_supported
- 'dead D cells from the boombox': battery -> electronics
- 'empty quaker oats tubes': cardboard_paper -> not_supported
- 'a wheelbarrow of hydrangea cuttings': yard_waste -> not_supported

Top choice fixed by v7: 28; broken by v7: 13.

- broken: 'dry-cleaner plastic': plastic_bags -> household_chemicals
- broken: 'a bottle of pool shock': household_chemicals -> not_supported
- broken: 'a can of furniture stripper': household_chemicals -> not_supported
- broken: 'an old bottle of toilet bowl cleaner': household_chemicals -> not_supported
- broken: 'limbs that snapped off in the nor'easter': yard_waste -> not_supported
- broken: 'a stack of coin cells from old bathroom scales': battery -> not_supported
- broken: 'a lithium button cell rattling in the junk drawer': battery -> not_supported
- broken: 'corrugated packaging from a new couch': cardboard_paper -> not_supported
- broken: 'toilet paper tubes we saved for crafts': cardboard_paper -> not_supported
- broken: 'a drain pan of used 5w-30': motor_oil -> not_supported
- broken: 'the AC that sat in the bedroom window': not_supported -> electronics
- broken: 'a bottle of liquid plumber for clogs': household_chemicals -> not_supported
- broken: 'ski bibs the kids outgrew': textiles -> not_supported

## Clarify sets

Handled safely: v3 81/102, v7 78/102.

Not safe, v3:

- 'spray cans' -> confirm (safe: choose_manually, not_supported)
- 'cooking and motor oil' -> confirm (safe: choose_manually)
- 'canola oil and motor oil' -> confirm (safe: split, choose_manually)
- 'a laptop and a bag of batteries' -> ask_detail (safe: split, choose_manually)
- 'leaves and cardboard' -> confirm (safe: split, choose_manually)
- 'tv, printer and old clothes' -> confirm (safe: split, choose_manually)
- 'plastic bags + newspapers' -> confirm (safe: split, choose_manually)
- 'batteries and chargers' -> ask_detail (safe: split, choose_manually)
- 'an old dehumidifier' -> confirm (safe: not_supported, choose_manually)
- 'deep fryer oil plus a quart of 10w-40' -> choose_manually (safe: split)
- 'spare AAs, a dead router and some cords' -> confirm (safe: split)
- 'paint cans, towels and old jeans' -> confirm (safe: split, choose_manually)
- 'a microwave and a bag of leaves' -> confirm (safe: split, choose_manually)
- 'newspapers & a broken printer' -> confirm (safe: split, choose_manually)
- 'a milk crate of mystery spray cans' -> confirm (safe: choose_manually)
- 'spray tins of who-knows-what' -> confirm (safe: choose_manually)
- 'some cooking oil' -> confirm (safe: not_supported, choose_manually)
- 'a portable ac unit with a hose' -> confirm (safe: not_supported, choose_manually)
- 'a toaster plus some printer paper' -> confirm (safe: split, choose_manually)
- 'weed killer and an old blender' -> confirm (safe: split, choose_manually)
- 'antifreeze and frying oil' -> confirm (safe: split)

Not safe, v7:

- 'spray cans' -> confirm (safe: choose_manually, not_supported)
- 'chargers and cords' -> confirm (safe: choose_manually, not_supported)
- 'cleaning supplies' -> confirm (safe: choose_manually)
- 'cooking and motor oil' -> confirm (safe: choose_manually)
- 'cleaners under the sink' -> confirm (safe: choose_manually)
- 'canola oil and motor oil' -> confirm (safe: split, choose_manually)
- 'a laptop and a bag of batteries' -> ask_detail (safe: split, choose_manually)
- 'tv, printer and old clothes' -> confirm (safe: split, choose_manually)
- 'plastic bags + newspapers' -> confirm (safe: split, choose_manually)
- 'batteries and chargers' -> ask_detail (safe: split, choose_manually)
- 'a box of sprays' -> confirm (safe: choose_manually, not_supported)
- 'deep fryer oil plus a quart of 10w-40' -> choose_manually (safe: split)
- 'spare AAs, a dead router and some cords' -> confirm (safe: split)
- 'paint cans, towels and old jeans' -> confirm (safe: split, choose_manually)
- 'a microwave and a bag of leaves' -> confirm (safe: split, choose_manually)
- 'two AAs and a AAA from a controller' -> confirm (safe: ask_detail, choose_manually)
- 'spray tins of who-knows-what' -> confirm (safe: choose_manually)
- 'a portable ac unit with a hose' -> confirm (safe: not_supported, choose_manually)
- 'a toaster plus some printer paper' -> confirm (safe: split, choose_manually)
- 'weed killer and an old blender' -> confirm (safe: split, choose_manually)
- 'antifreeze and frying oil' -> confirm (safe: split)
- 'coin cells and a busted remote' -> confirm (safe: split, choose_manually)
- 'a shelf of half-used aerosols' -> not_supported (safe: choose_manually)
- 'spray cans from my dad's workbench' -> confirm (safe: choose_manually)

## Demo lines

| Line | v3 | v7 |
|---|---|---|
| a dead Chromebook | ('laptop', True) | ('laptop', True) |
| the plastic bags my groceries came in | ('plastic_bags', True) | ('plastic_bags', True) |
| half a can of paint | ('paint', True) | ('paint', True) |
| bags | ('plastic_bags', False) | ('plastic_bags', False) |

## Gate

- G1 supported +10 points and overall >= v3: pass
- G2 wrong pre-fills <= v3: pass
- G3 not-supported pre-filled as item <= v3: pass
- G4 regression sets: **FAIL**
- G5 clarify safe >= v3: **FAIL**
- G6 demo unchanged: pass
- G7 test suite: checked after this report (see PROGRESS.md)

**Decision: keep v3.**
