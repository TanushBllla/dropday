# DropDay v6 evaluation (2026-11-09 07:05)

Candidate W2_v5cand+close0.4 frozen at 2026-11-09T07:05:44, before v6 was read.
holdout_v6 files are fresh (locked before any v6 change). Every other set, v5 included, has been scored before: regression only.

| Set | System | Top choice correct | Pre-filled (coverage) | Wrong pre-fills | Unsupported pre-filled as supported |
|---|---|---|---|---|---|
| holdout_v6.csv (fresh) | keyword | 7/47 | 13/47 (28%) | 6 | 3 |
| holdout_v6.csv (fresh) | v3 | 32/47 | 25/47 (53%) | 3 | 2 |
| holdout_v6.csv (fresh) | candidate | 36/47 | 25/47 (53%) | 3 | 2 |
| holdout_v5.csv | keyword | 6/40 | 13/40 (32%) | 7 | 3 |
| holdout_v5.csv | v3 | 22/40 | 15/40 (38%) | 1 | 1 |
| holdout_v5.csv | candidate | 32/40 | 16/40 (40%) | 0 | 0 |
| holdout_v4.csv | keyword | 22/44 | 24/44 (55%) | 2 | 1 |
| holdout_v4.csv | v3 | 38/44 | 34/44 (77%) | 2 | 1 |
| holdout_v4.csv | candidate | 41/44 | 33/44 (75%) | 0 | 0 |
| holdout_v3.csv | keyword | 63/88 | 69/88 (78%) | 6 | 1 |
| holdout_v3.csv | v3 | 85/88 | 78/88 (89%) | 0 | 0 |
| holdout_v3.csv | candidate | 88/88 | 73/88 (83%) | 0 | 0 |
| holdout_v2.csv | keyword | 59/88 | 66/88 (75%) | 7 | 3 |
| holdout_v2.csv | v3 | 78/88 | 72/88 (82%) | 2 | 1 |
| holdout_v2.csv | candidate | 81/88 | 68/88 (77%) | 0 | 0 |
| test.csv | keyword | 66/89 | 68/89 (76%) | 2 | 0 |
| test.csv | v3 | 82/89 | 72/89 (81%) | 1 | 0 |
| test.csv | candidate | 81/89 | 67/89 (75%) | 0 | 0 |

| Tricky-line set | System | Handled safely | Unsupported confirmed as supported |
|---|---|---|---|
| holdout_clarify_v6.csv (fresh) | keyword | 15/19 | 1 |
| holdout_clarify_v6.csv (fresh) | v3 | 15/19 | 1 |
| holdout_clarify_v6.csv (fresh) | candidate | 18/19 | 0 |
| holdout_clarify_v5.csv | keyword | 10/18 | 2 |
| holdout_clarify_v5.csv | v3 | 10/18 | 1 |
| holdout_clarify_v5.csv | candidate | 17/18 | 0 |
| holdout_clarify_v4.csv | keyword | 6/16 | 1 |
| holdout_clarify_v4.csv | v3 | 9/16 | 1 |
| holdout_clarify_v4.csv | candidate | 16/16 | 0 |
| holdout_clarify_v3.csv | keyword | 12/17 | 0 |
| holdout_clarify_v3.csv | v3 | 16/17 | 0 |
| holdout_clarify_v3.csv | candidate | 17/17 | 0 |
| holdout_clarify_v2.csv | keyword | 12/17 | 1 |
| holdout_clarify_v2.csv | v3 | 16/17 | 0 |
| holdout_clarify_v2.csv | candidate | 17/17 | 0 |
| clarify_cases.csv | keyword | 14/15 | 0 |
| clarify_cases.csv | v3 | 15/15 | 0 |
| clarify_cases.csv | candidate | 15/15 | 0 |

holdout_v6.csv v3 mistakes: 'a pill bottle full of hearing aid cells' battery -> not_supported; 'the lithium pack off a cordless drill' battery -> not_supported; 'dead D cells from the boombox' battery -> electronics; 'empty quaker oats tubes' cardboard_paper -> not_supported; 'the kids' finished workbooks and coloring pages' cardboard_paper -> textiles; 'a flattened mattress delivery carton' cardboard_paper -> not_supported; 'an ice machine that only hums now' not_supported -> electronics; 'a standing freezer that frosted over' not_supported -> laptop; 'a gas clothes dryer' not_supported -> textiles; 'spent frying oil from thanksgiving' not_supported -> motor_oil; 'a tin of drippings saved from breakfast' not_supported -> yard_waste; 'rat bait blocks from the shed' household_chemicals -> yard_waste; 'clumps of pulled weeds' yard_waste -> textiles; 'a wheelbarrow of hydrangea cuttings' yard_waste -> textiles; 'rain sleeves from the morning paper' plastic_bags -> cardboard_paper
holdout_v6.csv v3 wrong pre-fills: 'a flattened mattress delivery carton' cardboard_paper -> not_supported; 'an ice machine that only hums now' not_supported -> electronics; 'a gas clothes dryer' not_supported -> textiles

holdout_v6.csv candidate mistakes: 'the lithium pack off a cordless drill' battery -> not_supported; 'empty quaker oats tubes' cardboard_paper -> not_supported; 'the kids' finished workbooks and coloring pages' cardboard_paper -> textiles; 'a flattened mattress delivery carton' cardboard_paper -> not_supported; 'an ice machine that only hums now' not_supported -> electronics; 'a gas clothes dryer' not_supported -> textiles; 'the dishwasher we ripped out' not_supported -> yard_waste; 'rat bait blocks from the shed' household_chemicals -> yard_waste; 'clumps of pulled weeds' yard_waste -> not_supported; 'a wheelbarrow of hydrangea cuttings' yard_waste -> not_supported; 'rain sleeves from the morning paper' plastic_bags -> cardboard_paper
holdout_v6.csv candidate wrong pre-fills: 'a flattened mattress delivery carton' cardboard_paper -> not_supported; 'an ice machine that only hums now' not_supported -> electronics; 'a gas clothes dryer' not_supported -> textiles

holdout_clarify_v6.csv v3: 'a beer fridge from the man cave' -> choose_manually; 'a dead chest-style deep freeze' -> choose_manually; 'a portable ac unit with a hose' -> confirm (NOT SAFE); 'frying oil from the fish fry' -> choose_manually; 'a sofa sleeper' -> choose_manually; 'a 20-pound propane cylinder' -> choose_manually; 'the empty box from a frozen pizza' -> choose_manually; 'the plastic wrap from a case of water' -> choose_manually; 'a toaster plus some printer paper' -> confirm (NOT SAFE); 'weed killer and an old blender' -> confirm (NOT SAFE); 'antifreeze and frying oil' -> confirm (NOT SAFE); 'coin cells and a busted remote' -> choose_manually; 'a mortar and pestle' -> choose_manually; 'a pair of AAs and one 9-volt' -> choose_manually; 'a shelf of half-used aerosols' -> choose_manually; 'spray cans from my dad's workbench' -> choose_manually; 'a spent can of dry shampoo' -> choose_manually; 'whatever's left from cleaning out grandma's attic' -> choose_manually; 'odds and ends from the move' -> choose_manually

holdout_clarify_v6.csv candidate: 'a beer fridge from the man cave' -> choose_manually; 'a dead chest-style deep freeze' -> choose_manually; 'a portable ac unit with a hose' -> choose_manually; 'frying oil from the fish fry' -> choose_manually; 'a sofa sleeper' -> choose_manually; 'a 20-pound propane cylinder' -> choose_manually; 'the empty box from a frozen pizza' -> choose_manually; 'the plastic wrap from a case of water' -> not_supported (NOT SAFE); 'a toaster plus some printer paper' -> split; 'weed killer and an old blender' -> split; 'antifreeze and frying oil' -> split; 'coin cells and a busted remote' -> split; 'a mortar and pestle' -> choose_manually; 'a pair of AAs and one 9-volt' -> choose_manually; 'a shelf of half-used aerosols' -> choose_manually; 'spray cans from my dad's workbench' -> choose_manually; 'a spent can of dry shampoo' -> choose_manually; 'whatever's left from cleaning out grandma's attic' -> choose_manually; 'odds and ends from the move' -> choose_manually

Dev regression suite through the app (v3 → candidate): 'a set of AAAs from a controller' choose_manually → ask_detail; 'watch and calculator coin cells' choose_manually → ask_detail; 'a cr2032 coin cell from a car key fob' choose_manually → ask_detail; 'coin cells from a kitchen timer' choose_manually → ask_detail; 'an old yellow pages directory' not_supported → choose_manually; 'shredded bank statements' choose_manually → confirm; 'a stack of phone directories' choose_manually → confirm; 'spray cans' confirm → choose_manually; 'empty air freshener spray cans' confirm → choose_manually; 'an old dehumidifier' confirm → not_supported; 'an old refrigerator' choose_manually → not_supported; 'a bottle of used cooking oil' confirm → choose_manually; 'cooking and motor oil' confirm → split; 'batteries and chargers' ask_detail → split; 'canola oil and motor oil' confirm → split; 'a laptop and a bag of batteries' ask_detail → split; 'a portable dehumidifer from the basement' confirm → choose_manually

## Gate

Promote the frozen candidate over v3 only if ALL hold (fixed before scoring v6):
G1 demonstrated improvement on the fresh v6 holdout: more top choices correct than v3, or more
   tricky lines handled safely than v3.
G2 zero newly risky outcomes, on fresh v6 AND every regression set (all earlier holdouts, v5
   included, and the dev regression suite through the app): no wrong pre-fill v3 didn't make, and
   nothing v3 handles safely becomes unsafe.
G3 pre-fill coverage within 5 points of v3 on every labeled set.
G4 demo lines (Chromebook, plastic bags, paint, "bags") behave exactly as with v3 in the app.
G5 the test suite passes with the candidate installed.

- G1 improvement on fresh v6: pass
- G2 zero newly risky outcomes: FAIL
- G3 coverage within 5 points: FAIL
- G4 demo unchanged: pass

Newly risky: holdout_clarify_v6.csv: 'the plastic wrap from a case of water' -> not_supported

Decision: **keep v3 (gate failed: G2 zero newly risky outcomes, G3 coverage within 5 points)**.
