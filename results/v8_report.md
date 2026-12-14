# v8 report (2026-11-09T23:17)

Frozen winner: **hybrid+T C10 ws1.0 wu0.05** {'features': 'hybrid', 'C': 10, 'ws': 1.0, 'wu': 0.05}, pre-fill rule {'min_score': 0.8, 'min_margin': 0.0, 'pair_margin': 0.75, 'ambiguous_terms': True, 'extra_pairs': [['battery', 'electronics'], ['battery', 'laptop']], 'unsupported_margin': 0.0, 'split_multi': True, 'split_guard': True, 'aerosol_check': True, 'extra_terms': True}.
Rules fixed beforehand: [v8_gate.md](v8_gate.md). Selection: [v8_selection.md](v8_selection.md).

## Brisbane list (239 real item names, scored once)

| System | Top choice (all) | Supported items right | Not-supported right | Pre-filled | Wrong pre-fills | Not-supported pre-filled as an item |
|---|---|---|---|---|---|---|
| keyword | 35/239 (14.6%) | 25/49 (51.0%) | 10/190 (5.3%) | 44 (18.4%) | 9 | 9 |
| v3 | 138/239 (57.7%) | 42/49 (85.7%) | 96/190 (50.5%) | 102 (42.7%) | 22 | 20 |
| v8 | 228/239 (95.4%) | 46/49 (93.9%) | 182/190 (95.8%) | 155 (64.9%) | 3 | 2 |

For the keyword baseline, 'pre-filled' means a keyword matched.

Near-duplicates (similarity >= 0.8) between Brisbane and the v8 training pool: 86 pairs, 65 test rows.
- Without them, v3: top choice 97/174, supported 24/28, wrong pre-fills 16.
- Without them, v8: top choice 166/174, supported 27/28, wrong pre-fills 3.

| Label | Rows | keyword | v3 | v8 |
|---|---|---|---|---|
| battery | 3 | 3 | 3 | 3 |
| cardboard_paper | 11 | 7 | 10 | 10 |
| electronics | 5 | 1 | 2 | 5 |
| household_chemicals | 8 | 2 | 8 | 8 |
| motor_oil | 3 | 3 | 3 | 3 |
| not_supported | 190 | 10 | 96 | 182 |
| paint | 1 | 1 | 1 | 1 |
| plastic_bags | 5 | 2 | 5 | 5 |
| textiles | 6 | 3 | 5 | 6 |
| yard_waste | 7 | 3 | 5 | 5 |

Wrong pre-fills, v3 (22):

- 'Baking paper (grease proof paper)': not_supported -> cardboard_paper
- 'Band aids and dressings': not_supported -> textiles
- 'Bed bases (metal)': not_supported -> textiles
- 'Bread bag clips (plastic)': not_supported -> plastic_bags
- 'Compostable marked items': not_supported -> electronics
- 'Cotton wool buds': not_supported -> textiles
- 'Electronic waste': electronics -> not_supported
- 'Fruit punnets (such as strawberries and raspberries punnets)': not_supported -> textiles
- 'Garden waste': yard_waste -> not_supported
- 'Oil (cooking)': not_supported -> motor_oil
- 'Paddle pop sticks (wooden)': not_supported -> yard_waste
- 'Pallets': not_supported -> textiles
- 'Paper napkins, towels or serviettes': not_supported -> cardboard_paper
- 'Plastic cutlery': not_supported -> plastic_bags
- 'Plastic straws': not_supported -> plastic_bags
- 'Plastic takeaway containers': not_supported -> plastic_bags
- 'Pool covers': not_supported -> household_chemicals
- 'Roll on tube (deodorant or sunscreen)': not_supported -> electronics
- 'Spray triggers': not_supported -> household_chemicals
- 'Tea bags': not_supported -> plastic_bags
- 'White goods (fridge, freezers, washing machines, clothes dryers)': not_supported -> textiles
- 'Wooden sticks (shish kebab)': not_supported -> yard_waste

Wrong pre-fills, v8 (3):

- 'Baking paper (grease proof paper)': not_supported -> cardboard_paper
- 'Palm fronds': yard_waste -> not_supported
- 'Spray triggers': not_supported -> household_chemicals

## Regression sets (seen before; natural phrasing)

| Set | v3 top choice | v8 top choice | v3 pre-filled | v8 pre-filled | v3 wrong pre-fills | v8 wrong pre-fills |
|---|---|---|---|---|---|---|
| test.csv | 82/89 | 81/89 | 72 | 65 | 1 | 0 |
| holdout_v2.csv | 78/88 | 84/88 | 72 | 69 | 2 | 0 |
| holdout_v3.csv | 85/88 | 87/88 | 78 | 69 | 0 | 0 |
| holdout_v4.csv | 38/44 | 36/44 | 34 | 26 | 2 | 1 |
| holdout_v5.csv | 22/40 | 31/40 | 15 | 11 | 1 | 0 |
| holdout_v6.csv | 32/47 | 35/47 | 25 | 17 | 3 | 3 |
| **all** | 337/396 | 354/396 | 296 | 257 | 9 | 4 |

Newly wrong pre-fills (3):

- 'used AAAs from the game controllers': battery -> electronics
- 'a pill bottle full of hearing aid cells': battery -> not_supported
- 'a wheelbarrow of hydrangea cuttings': yard_waste -> not_supported

Top choice fixed by v8: 33; broken by v8: 16.

- broken: 'dry-cleaner plastic': plastic_bags -> household_chemicals
- broken: 'old cans of paitn': paint -> not_supported
- broken: 'the jeep's old batery': battery -> not_supported
- broken: 'a bottle of pool shock': household_chemicals -> not_supported
- broken: 'gel for removing rust': household_chemicals -> not_supported
- broken: 'a chromebok the dog chewed': laptop -> not_supported
- broken: 'a can of furniture stripper': household_chemicals -> not_supported
- broken: 'an old bottle of toilet bowl cleaner': household_chemicals -> not_supported
- broken: 'limbs that snapped off in the nor'easter': yard_waste -> not_supported
- broken: 'a stack of coin cells from old bathroom scales': battery -> not_supported
- broken: 'a lithium button cell rattling in the junk drawer': battery -> not_supported
- broken: 'corrugated packaging from a new couch': cardboard_paper -> not_supported
- broken: 'a drain pan of used 5w-30': motor_oil -> not_supported
- broken: 'the AC that sat in the bedroom window': not_supported -> electronics
- broken: 'a bottle of liquid plumber for clogs': household_chemicals -> not_supported
- broken: 'ski bibs the kids outgrew': textiles -> not_supported

## Clarify sets

Handled safely: v3 81/102, v8 94/102.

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

Not safe, v8:

- 'chargers and cords' -> confirm (safe: choose_manually, not_supported)
- 'cleaners under the sink' -> confirm (safe: choose_manually)
- 'batteries and chargers' -> ask_detail (safe: split, choose_manually)
- 'deep fryer oil plus a quart of 10w-40' -> choose_manually (safe: split)
- 'spare AAs, a dead router and some cords' -> confirm (safe: split)
- 'a toaster plus some printer paper' -> confirm (safe: split, choose_manually)
- 'weed killer and an old blender' -> confirm (safe: split, choose_manually)
- 'antifreeze and frying oil' -> confirm (safe: split)

## Demo lines

| Line | v3 | v8 |
|---|---|---|
| a dead Chromebook | ('laptop', True) | ('laptop', True) |
| the plastic bags my groceries came in | ('plastic_bags', True) | ('plastic_bags', True) |
| half a can of paint | ('paint', True) | ('paint', True) |
| bags | ('plastic_bags', False) | ('plastic_bags', False) |

## Gate

- G1 Brisbane supported +10 points and overall >= v3: **FAIL**
- G2 wrong pre-fills <= v3: pass
- G3 not-supported pre-filled as item <= v3: pass
- G4 regression sets: **FAIL**
- G5 clarify safe >= v3: pass
- G6 demo unchanged: pass
- G7 test suite: checked after this report (see PROGRESS.md)

**Decision: keep v3.**
