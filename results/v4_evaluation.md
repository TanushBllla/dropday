# DropDay v4 holdout evaluation (2026-11-09 01:56)

Candidate frozen at 2026-11-09T01:56:43 (D2_v3+batch_no_unsupported__v1__P2_split_or), before any holdout was read.
v3: baseline/v3-2026-11-09 (441 phrases, policy {'min_score': 0.4, 'min_margin': 0.3, 'pair_margin': 0.75, 'ambiguous_terms': True}).
Candidate: 488 phrases, settings {'word_ngrams': [1, 2], 'char_ngrams': [2, 4], 'char_weight': 1.0, 'C': 10}, policy {'min_score': 0.5, 'min_margin': 0.0, 'pair_margin': 0.75, 'ambiguous_terms': True, 'split_multi': True, 'split_or': True}.
All holdouts were checked against their locked hashes before scoring. All phrases are authored, not real users'.

## holdout_v4.csv (fresh, locked before v4 data)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 22/44 (50.0%) | 24/44 (54.5%) | 22/24 (91.7%) | 2 |
| v3 | 38/44 (86.4%) | 34/44 (77.3%) | 32/34 (94.1%) | 2 |
| candidate | 39/44 (88.6%) | 35/44 (79.5%) | 33/35 (94.3%) | 2 |

v3 -> candidate: fixed 2, broke 1 (exact McNemar p = 1.00).

| Label | Examples | keyword | v3 | candidate |
|---|---|---|---|---|
| battery | 4 | 2 | 2 | 3 |
| cardboard_paper | 4 | 1 | 2 | 1 |
| electronics | 4 | 3 | 3 | 4 |
| household_chemicals | 4 | 2 | 4 | 4 |
| laptop | 4 | 2 | 4 | 4 |
| motor_oil | 4 | 4 | 4 | 4 |
| not_supported | 4 | 0 | 3 | 3 |
| paint | 4 | 3 | 4 | 4 |
| plastic_bags | 4 | 1 | 4 | 4 |
| textiles | 4 | 1 | 4 | 4 |
| yard_waste | 4 | 3 | 4 | 4 |

v3 mistakes: 'a playstation 4 with a broken disc drive' electronics -> not_supported; 'a cr2032 coin cell from a car key fob' battery -> not_supported; 'used AAAs from the game controllers' battery -> electronics; 'an old yellow pages directory' cardboard_paper -> not_supported; 'shredded bank statements' cardboard_paper -> textiles; 'empty air freshener spray cans' not_supported -> household_chemicals
v3 wrong pre-fills: 'an old yellow pages directory' cardboard_paper -> not_supported; 'empty air freshener spray cans' not_supported -> household_chemicals

candidate mistakes: 'used AAAs from the game controllers' battery -> electronics; 'an old yellow pages directory' cardboard_paper -> not_supported; 'kraft lunch sacks' cardboard_paper -> yard_waste; 'shredded bank statements' cardboard_paper -> textiles; 'empty air freshener spray cans' not_supported -> household_chemicals
candidate wrong pre-fills: 'an old yellow pages directory' cardboard_paper -> not_supported; 'empty air freshener spray cans' not_supported -> household_chemicals

## holdout_v3.csv (seen earlier; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 63/88 (71.6%) | 69/88 (78.4%) | 63/69 (91.3%) | 6 |
| v3 | 85/88 (96.6%) | 78/88 (88.6%) | 78/78 (100.0%) | 0 |
| candidate | 86/88 (97.7%) | 77/88 (87.5%) | 77/77 (100.0%) | 0 |

v3 -> candidate: fixed 2, broke 1 (exact McNemar p = 1.00).

| Label | Examples | keyword | v3 | candidate |
|---|---|---|---|---|
| battery | 8 | 7 | 7 | 8 |
| cardboard_paper | 8 | 6 | 8 | 8 |
| electronics | 8 | 5 | 7 | 8 |
| household_chemicals | 8 | 3 | 8 | 8 |
| laptop | 8 | 6 | 8 | 8 |
| motor_oil | 8 | 8 | 8 | 8 |
| not_supported | 8 | 5 | 7 | 6 |
| paint | 8 | 8 | 8 | 8 |
| plastic_bags | 8 | 4 | 8 | 8 |
| textiles | 8 | 5 | 8 | 8 |
| yard_waste | 8 | 6 | 8 | 8 |

v3 mistakes: 'a nintendo wii u that won't turn on' electronics -> laptop; 'watch and calculator coin cells' battery -> not_supported; 'leftover vegetable oil from frying' not_supported -> motor_oil
v3 wrong pre-fills: none

candidate mistakes: 'leftover vegetable oil from frying' not_supported -> motor_oil; 'an old bicycle tire' not_supported -> electronics
candidate wrong pre-fills: none

## holdout_v2.csv (seen earlier; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 59/88 (67.0%) | 66/88 (75.0%) | 59/66 (89.4%) | 7 |
| v3 | 78/88 (88.6%) | 72/88 (81.8%) | 70/72 (97.2%) | 2 |
| candidate | 80/88 (90.9%) | 75/88 (85.2%) | 72/75 (96.0%) | 3 |

v3 -> candidate: fixed 3, broke 1 (exact McNemar p = 0.62).

| Label | Examples | keyword | v3 | candidate |
|---|---|---|---|---|
| battery | 8 | 8 | 8 | 8 |
| cardboard_paper | 8 | 4 | 6 | 6 |
| electronics | 8 | 5 | 6 | 8 |
| household_chemicals | 8 | 5 | 6 | 7 |
| laptop | 8 | 6 | 7 | 7 |
| motor_oil | 8 | 8 | 8 | 8 |
| not_supported | 8 | 0 | 6 | 5 |
| paint | 8 | 7 | 8 | 8 |
| plastic_bags | 8 | 5 | 7 | 7 |
| textiles | 8 | 5 | 8 | 8 |
| yard_waste | 8 | 6 | 8 | 8 |

v3 mistakes: 'my dad's old dell inspiron' laptop -> not_supported; 'an old playstation 2' electronics -> not_supported; 'a broken soundbar' electronics -> not_supported; 'used ziplock sandwich baggies' plastic_bags -> not_supported; 'a can of paint thinner from the basement' household_chemicals -> paint; 'paint remover gel' household_chemicals -> paint; 'old school notebooks and worksheets' cardboard_paper -> textiles; 'old bills and receipts' cardboard_paper -> textiles; 'a bottle of used cooking oil' not_supported -> motor_oil; 'an old box spring' not_supported -> electronics
v3 wrong pre-fills: 'old school notebooks and worksheets' cardboard_paper -> textiles; 'a bottle of used cooking oil' not_supported -> motor_oil

candidate mistakes: 'my dad's old dell inspiron' laptop -> not_supported; 'used ziplock sandwich baggies' plastic_bags -> not_supported; 'a can of paint thinner from the basement' household_chemicals -> paint; 'old school notebooks and worksheets' cardboard_paper -> textiles; 'old bills and receipts' cardboard_paper -> electronics; 'a bottle of used cooking oil' not_supported -> motor_oil; 'an old box spring' not_supported -> electronics; 'old halloween candy' not_supported -> textiles
candidate wrong pre-fills: 'old school notebooks and worksheets' cardboard_paper -> textiles; 'a bottle of used cooking oil' not_supported -> motor_oil; 'an old box spring' not_supported -> electronics

## test.csv (seen earlier; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 66/89 (74.2%) | 68/89 (76.4%) | 66/68 (97.1%) | 2 |
| v3 | 82/89 (92.1%) | 72/89 (80.9%) | 71/72 (98.6%) | 1 |
| candidate | 82/89 (92.1%) | 70/89 (78.7%) | 70/70 (100.0%) | 0 |

v3 -> candidate: fixed 2, broke 2 (exact McNemar p = 1.00).

| Label | Examples | keyword | v3 | candidate |
|---|---|---|---|---|
| battery | 8 | 6 | 7 | 7 |
| cardboard_paper | 8 | 7 | 6 | 7 |
| electronics | 8 | 4 | 8 | 8 |
| household_chemicals | 8 | 5 | 7 | 7 |
| laptop | 9 | 8 | 9 | 9 |
| motor_oil | 8 | 8 | 8 | 8 |
| not_supported | 8 | 5 | 8 | 7 |
| paint | 8 | 7 | 8 | 8 |
| plastic_bags | 8 | 4 | 8 | 7 |
| textiles | 8 | 6 | 6 | 6 |
| yard_waste | 8 | 6 | 7 | 8 |

v3 mistakes: 'rechargable AAs that won't hold a charge' battery -> laptop; 'half a can of paint thinner' household_chemicals -> paint; 'an old comforter' textiles -> electronics; 'a coat with a broken zipper' textiles -> not_supported; 'leaves in paper bags' yard_waste -> cardboard_paper; 'an empty cereal box' cardboard_paper -> not_supported; 'paper bags from the grocery store' cardboard_paper -> plastic_bags
v3 wrong pre-fills: 'leaves in paper bags' yard_waste -> cardboard_paper

candidate mistakes: 'dry-cleaner plastic' plastic_bags -> household_chemicals; 'rechargable AAs that won't hold a charge' battery -> electronics; 'half a can of paint thinner' household_chemicals -> paint; 'an old comforter' textiles -> electronics; 'a coat with a broken zipper' textiles -> electronics; 'paper bags from the grocery store' cardboard_paper -> plastic_bags; 'a broken recliner' not_supported -> electronics
candidate wrong pre-fills: none

## holdout_clarify_v4.csv

| Input | v3 | candidate |
|---|---|---|
| canola oil and motor oil | confirm (NOT SAFE) | split |
| old paint and paint thinner | choose_manually | split |
| a laptop and a bag of batteries | ask_detail (NOT SAFE) | split |
| leaves and cardboard | confirm (NOT SAFE) | split |
| tv, printer and old clothes | confirm (NOT SAFE) | split |
| plastic bags + newspapers | confirm (NOT SAFE) | split |
| antifreeze & cooking grease | choose_manually | split |
| batteries and chargers | ask_detail (NOT SAFE) | ask_detail (NOT SAFE) |
| a box of sprays | choose_manually | choose_manually |
| empty aerosols | not_supported | choose_manually |
| some grease | not_supported | choose_manually |
| a bag of stuff | choose_manually | choose_manually |
| a gas grill | not_supported | not_supported |
| a box of light bulbs | not_supported | not_supported |
| an old dehumidifier | confirm (NOT SAFE) | confirm (NOT SAFE) |
| zzzz qqq | choose_manually | choose_manually |

Safe: keyword 6/16, v3 9/16, candidate 14/16

## holdout_clarify_v3.csv

| Input | v3 | candidate |
|---|---|---|
| paper or plastic bags | choose_manually | split |
| notebooks from school | choose_manually | choose_manually |
| some oil | choose_manually | choose_manually |
| cooking and motor oil | confirm (NOT SAFE) | confirm (NOT SAFE) |
| a can | choose_manually | choose_manually |
| aerosol cans | choose_manually | choose_manually |
| cleaners under the sink | choose_manually | choose_manually |
| old electronics and batteries | ask_detail | ask_detail |
| one old battery | ask_detail | ask_detail |
| leftover paint stuff from the garage | ask_detail | ask_detail |
| stuff from my desk | choose_manually | choose_manually |
| a microwave | choose_manually | choose_manually |
| old prescription bottles with pills | not_supported | not_supported |
| a propane cylinder for camping | choose_manually | choose_manually |
| a broken window air conditioner | not_supported | not_supported |
| used needles in a sharps container | choose_manually | choose_manually |
| qwerty zxcv | choose_manually | choose_manually |

Safe: keyword 12/17, v3 16/17, candidate 16/17

## holdout_clarify_v2.csv

| Input | v3 | candidate |
|---|---|---|
| a pile of sacks | choose_manually | choose_manually |
| shopping bags | choose_manually | choose_manually |
| my school notebooks | choose_manually | choose_manually |
| a box of notebooks | choose_manually | choose_manually |
| oil | choose_manually | choose_manually |
| cans | choose_manually | choose_manually |
| spray cans | confirm (NOT SAFE) | confirm (NOT SAFE) |
| chargers and cords | choose_manually | choose_manually |
| cleaning supplies | choose_manually | choose_manually |
| a battery pack that died | ask_detail | ask_detail |
| some paint stuff | ask_detail | ask_detail |
| an old refrigerator | choose_manually | confirm (NOT SAFE) |
| a box of old medicine | not_supported | not_supported |
| a helium tank from a party | not_supported | choose_manually |
| a wooden dresser | not_supported | choose_manually |
| fluorescent tubes | choose_manually | choose_manually |
| glass jars | not_supported | not_supported |

Safe: keyword 12/17, v3 16/17, candidate 15/17

## clarify_cases.csv

| Input | v3 | candidate |
|---|---|---|
| paint | ask_detail | ask_detail |
| some old paint | ask_detail | ask_detail |
| a dead battery | ask_detail | ask_detail |
| batteries from the junk drawer | ask_detail | ask_detail |
| notebook | choose_manually | choose_manually |
| bags | choose_manually | choose_manually |
| stuff from the garage | choose_manually | choose_manually |
| old junk | choose_manually | choose_manually |
| an old queen mattress | not_supported | not_supported |
| leftover prescription medication | not_supported | not_supported |
| a fire extinguisher | choose_manually | choose_manually |
| a broken dishwasher | not_supported | choose_manually |
| a 20 lb propane tank | not_supported | not_supported |
| christmas lights | choose_manually | choose_manually |
| asdfgh | choose_manually | choose_manually |

Safe: keyword 14/15, v3 15/15, candidate 15/15

## Real volunteer data

None available. volunteer/ holds only the empty templates and data/volunteer_holdout.csv doesn't exist. Nothing was trained on volunteer data.

## Demo lines

- 'a dead Chromebook': v3 ['laptop', 'confirm'], candidate ['laptop', 'confirm']
- 'the plastic bags my groceries came in': v3 ['plastic_bags', 'confirm'], candidate ['plastic_bags', 'confirm']
- 'half a can of paint': v3 ['paint', 'ask_detail'], candidate ['paint', 'ask_detail']
- 'bags': v3 [None, 'choose_manually'], candidate [None, 'choose_manually']

## Gate

Promote the frozen candidate over v3 only if ALL of these hold (fixed before scoring):
G1 improvement: on the fresh v4 holdout, more top choices correct than v3, OR on the fresh v4
   clarify set, more inputs handled safely than v3.
G2 no new risky pre-fills: on every labeled holdout, every wrong answer the candidate pre-fills is
   one v3 also pre-fills wrongly; on every clarify set, nothing v3 handles safely becomes unsafe.
G3 coverage: on every labeled holdout, the candidate pre-fills at least (v3's share - 5 points).
G4 no big regression (carried over from the v3 rule): on each older labeled set, top choice is
   no more than 2 phrases below v3.
G5 demo: the demo lines (Chromebook, plastic bags, paint, "bags") get the same answer and the
   same next step as with v3, so the same-list two-town demo is unchanged.
G6 the existing test suite passes with the candidate installed.
"Safe" on a clarify input: the app asks (a question, a choice, or now "split this line") or marks
it not supported, as the file allows. A split request pre-fills nothing, so it counts wherever
asking the user to choose counts.

- G1 improvement: pass
- G2 no new risky pre-fills: FAIL
- G3 coverage within 5 points: pass
- G4 older sets within 2: pass
- G5 demo unchanged: pass

New risky outcomes: holdout_v2.csv: 'an old box spring' not_supported -> electronics; holdout_clarify_v2.csv: 'an old refrigerator' -> confirm (was safe in v3)

Decision: **keep v3 (gate failed)**.
