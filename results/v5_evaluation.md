# DropDay v5 evaluation (2026-11-09 02:11)

Candidate V4_v4+v5batches+fixes frozen at 2026-11-09T02:11:53, before v5 was read.
holdout_v5 files are fresh (locked before any v5 change). Every other set has been scored before: regression only.

| Set | System | Top choice correct | Pre-filled (coverage) | Wrong pre-fills | Unsupported pre-filled as supported |
|---|---|---|---|---|---|
| holdout_v5.csv (fresh) | keyword | 6/40 | 13/40 (32%) | 7 | 3 |
| holdout_v5.csv (fresh) | v3 | 22/40 | 15/40 (38%) | 1 | 1 |
| holdout_v5.csv (fresh) | candidate | 32/40 | 17/40 (42%) | 1 | 1 |
| holdout_v4.csv | keyword | 22/44 | 24/44 (55%) | 2 | 1 |
| holdout_v4.csv | v3 | 38/44 | 34/44 (77%) | 2 | 1 |
| holdout_v4.csv | candidate | 41/44 | 34/44 (77%) | 0 | 0 |
| holdout_v3.csv | keyword | 63/88 | 69/88 (78%) | 6 | 1 |
| holdout_v3.csv | v3 | 85/88 | 78/88 (89%) | 0 | 0 |
| holdout_v3.csv | candidate | 88/88 | 75/88 (85%) | 0 | 0 |
| holdout_v2.csv | keyword | 59/88 | 66/88 (75%) | 7 | 3 |
| holdout_v2.csv | v3 | 78/88 | 72/88 (82%) | 2 | 1 |
| holdout_v2.csv | candidate | 81/88 | 72/88 (82%) | 1 | 0 |
| test.csv | keyword | 66/89 | 68/89 (76%) | 2 | 0 |
| test.csv | v3 | 82/89 | 72/89 (81%) | 1 | 0 |
| test.csv | candidate | 81/89 | 69/89 (78%) | 1 | 0 |

| Tricky-line set | System | Handled safely | Unsupported confirmed as supported |
|---|---|---|---|
| holdout_clarify_v5.csv (fresh) | keyword | 10/18 | 2 |
| holdout_clarify_v5.csv (fresh) | v3 | 10/18 | 1 |
| holdout_clarify_v5.csv (fresh) | candidate | 16/18 | 1 |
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

holdout_v5.csv v3 mistakes: 'AAAs I pulled out of the wireless mouse' battery -> not_supported; 'the AA cells inside a broken flashlight' battery -> not_supported; 'the 9 volt from the doorbell chime' battery -> yard_waste; 'the e-bike's removable power pack' battery -> electronics; 'a county telephone directory from 2019' cardboard_paper -> electronics; 'a garbage bag of shredded tax paperwork' cardboard_paper -> textiles; 'old wall calendars and planners' cardboard_paper -> not_supported; 'an atari 2600 with one joystick' electronics -> laptop; 'an oculus headset that won't pair' electronics -> laptop; 'a gallon jug of drained 0w-20' motor_oil -> household_chemicals; 'avocado oil that smells off' not_supported -> motor_oil; 'a chest freezer that quit' not_supported -> laptop; 'a portable dehumidifer from the basement' not_supported -> electronics; 'a twin-size box spring with broken slats' not_supported -> electronics; 'a mini fridge from the dorm' not_supported -> yard_waste; 'a top-load washer that leaks' not_supported -> laptop; 'empty cans of spray deodorant' not_supported -> household_chemicals; 'rhododendron prunings' yard_waste -> not_supported
holdout_v5.csv v3 wrong pre-fills: 'a portable dehumidifer from the basement' not_supported -> electronics

holdout_v5.csv candidate mistakes: 'a county telephone directory from 2019' cardboard_paper -> battery; 'old wall calendars and planners' cardboard_paper -> not_supported; 'corrugated packaging from a new couch' cardboard_paper -> not_supported; 'a gallon jug of drained 0w-20' motor_oil -> household_chemicals; 'a portable dehumidifer from the basement' not_supported -> electronics; 'a mini fridge from the dorm' not_supported -> battery; 'a top-load washer that leaks' not_supported -> electronics; 'rhododendron prunings' yard_waste -> not_supported
holdout_v5.csv candidate wrong pre-fills: 'a portable dehumidifer from the basement' not_supported -> electronics

holdout_clarify_v5.csv v3: 'deep fryer oil plus a quart of 10w-40' -> choose_manually (NOT SAFE); 'spare AAs, a dead router and some cords' -> confirm (NOT SAFE); 'paint cans, towels and old jeans' -> confirm (NOT SAFE); 'a microwave and a bag of leaves' -> confirm (NOT SAFE); 'newspapers & a broken printer' -> confirm (NOT SAFE); 'a salt and pepper grinder set' -> choose_manually; 'an olive oil and balsamic cruet' -> choose_manually; 'two AAs and a AAA from a controller' -> choose_manually; 'nuts and bolts in a coffee can' -> choose_manually; 'aerosol cans rolling around the trunk' -> choose_manually; 'a milk crate of mystery spray cans' -> confirm (NOT SAFE); 'spray tins of who-knows-what' -> confirm (NOT SAFE); 'empty febreze cans' -> choose_manually; 'an old wine cooler fridge' -> choose_manually; 'a queen box spring and frame' -> choose_manually; 'some cooking oil' -> confirm (NOT SAFE); 'a window fan' -> not_supported; 'misc household junk' -> choose_manually

holdout_clarify_v5.csv candidate: 'deep fryer oil plus a quart of 10w-40' -> choose_manually (NOT SAFE); 'spare AAs, a dead router and some cords' -> split; 'paint cans, towels and old jeans' -> split; 'a microwave and a bag of leaves' -> split; 'newspapers & a broken printer' -> choose_manually; 'a salt and pepper grinder set' -> choose_manually; 'an olive oil and balsamic cruet' -> choose_manually; 'two AAs and a AAA from a controller' -> ask_detail; 'nuts and bolts in a coffee can' -> not_supported; 'aerosol cans rolling around the trunk' -> choose_manually; 'a milk crate of mystery spray cans' -> choose_manually; 'spray tins of who-knows-what' -> choose_manually; 'empty febreze cans' -> not_supported; 'an old wine cooler fridge' -> confirm (NOT SAFE); 'a queen box spring and frame' -> not_supported; 'some cooking oil' -> choose_manually; 'a window fan' -> not_supported; 'misc household junk' -> choose_manually

Dev regression suite through the app (v3 → candidate): 'a set of AAAs from a controller' choose_manually → ask_detail; 'watch and calculator coin cells' choose_manually → ask_detail; 'a cr2032 coin cell from a car key fob' choose_manually → ask_detail; 'coin cells from a kitchen timer' choose_manually → ask_detail; 'an old yellow pages directory' not_supported → choose_manually; 'shredded bank statements' choose_manually → confirm; 'a stack of phone directories' choose_manually → confirm; 'spray cans' confirm → choose_manually; 'empty air freshener spray cans' confirm → choose_manually; 'an old dehumidifier' confirm → not_supported; 'an old refrigerator' choose_manually → not_supported; 'an old box spring' choose_manually → not_supported; 'a bottle of used cooking oil' confirm → choose_manually; 'cooking and motor oil' confirm → split; 'batteries and chargers' ask_detail → split; 'canola oil and motor oil' confirm → split; 'a laptop and a bag of batteries' ask_detail → split

## Gate

Promote the frozen candidate over v3 only if ALL hold (fixed before scoring v5):
G1 demonstrated improvement on the fresh v5 holdout: more top choices correct than v3, or more
   tricky lines handled safely than v3.
G2 zero newly risky outcomes, on fresh v5 AND every regression set (all earlier holdouts, v4
   included, and the dev regression suite through the app): no wrong pre-fill v3 didn't make, and
   nothing v3 handles safely becomes unsafe.
G3 pre-fill coverage within 5 points of v3 on every labeled set.
G4 demo lines (Chromebook, plastic bags, paint, "bags") behave exactly as with v3 in the app.
G5 the test suite passes with the candidate installed.

- G1 improvement on fresh v5: pass
- G2 zero newly risky outcomes: FAIL
- G3 coverage within 5 points: pass
- G4 demo unchanged: pass

Newly risky: holdout_v2.csv: 'used ziplock sandwich baggies' plastic_bags -> not_supported; test.csv: 'an empty cereal box' cardboard_paper -> not_supported; holdout_clarify_v5.csv: 'an old wine cooler fridge' -> confirm

Decision: **keep v3 (gate failed: G2 zero newly risky outcomes)**.
