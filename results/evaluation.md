# DropDay model evaluation (2026-11-09)

## Data checks

- data/test.csv: unchanged since it was locked
- data/clarify_cases.csv: unchanged since it was locked
- data/holdout_v2.csv: unchanged since it was locked
- data/holdout_clarify_v2.csv: unchanged since it was locked
- data/holdout_v3.csv: unchanged since it was locked
- data/holdout_clarify_v3.csv: unchanged since it was locked
- Training phrases: v3 441 (v2 had 371, v1 had 275).
- Near-duplicates (similarity >= 0.8) between v3 training data and any evaluation set: 1; 'paint' ~ 'pants' (0.8)
- Shipped settings: v1 {'word_ngrams': [1, 2], 'char_ngrams': [2, 4], 'char_weight': 1.0, 'C': 10}
- Rules: v2 shipped: {'min_score': 0.55, 'min_margin': 0.0, 'ambiguous_terms': True}; v2 model + v3 rule: {'min_score': 0.55, 'min_margin': 0.0, 'pair_margin': 0.75, 'ambiguous_terms': True}; v3: {'min_score': 0.4, 'min_margin': 0.3, 'pair_margin': 0.75, 'ambiguous_terms': True}

Model scores are logistic-regression outputs. They rank guesses; they are not calibrated chances of being right.

## holdout_v3.csv (fresh: authored, locked before v3 training)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 63/88 (71.6%) | 69/88 (78.4%) | 63/69 (91.3%) | 6 |
| v1 original | 85/88 (96.6%) | 76/88 (86.4%) | 75/76 (98.7%) | 1 |
| v2 shipped before | 85/88 (96.6%) | 83/88 (94.3%) | 82/83 (98.8%) | 1 |
| v2 model + v3 rule | 85/88 (96.6%) | 79/88 (89.8%) | 78/79 (98.7%) | 1 |
| v3 model + v2 rule | 85/88 (96.6%) | 82/88 (93.2%) | 81/82 (98.8%) | 1 |
| v3 shipped | 85/88 (96.6%) | 78/88 (88.6%) | 78/78 (100.0%) | 0 |

For the keyword baseline, 'pre-filled' means a keyword matched.

v2 -> v3 model: fixed 1, broke 1 (exact McNemar test p = 1.00; below 0.05 would suggest a real difference).

Top choice correct per label:

| Label | Examples | Keyword | v1 | v2 | v3 |
|---|---|---|---|---|---|
| battery | 8 | 7 | 7 | 8 | 7 |
| cardboard_paper | 8 | 6 | 8 | 8 | 8 |
| electronics | 8 | 5 | 7 | 7 | 7 |
| household_chemicals | 8 | 3 | 8 | 8 | 8 |
| laptop | 8 | 6 | 8 | 8 | 8 |
| motor_oil | 8 | 8 | 8 | 8 | 8 |
| not_supported | 8 | 5 | 7 | 6 | 7 |
| paint | 8 | 8 | 8 | 8 | 8 |
| plastic_bags | 8 | 4 | 8 | 8 | 8 |
| textiles | 8 | 5 | 8 | 8 | 8 |
| yard_waste | 8 | 6 | 8 | 8 | 8 |

v3 top-choice mistakes (3):

- 'a nintendo wii u that won't turn on': electronics -> laptop
- 'watch and calculator coin cells': battery -> not_supported
- 'leftover vegetable oil from frying': not_supported -> motor_oil

Wrong answers v3 shipped would pre-fill (0):

- none

## holdout_v2.csv (seen; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 59/88 (67.0%) | 66/88 (75.0%) | 59/66 (89.4%) | 7 |
| v1 original | 75/88 (85.2%) | 71/88 (80.7%) | 68/71 (95.8%) | 3 |
| v2 shipped before | 78/88 (88.6%) | 71/88 (80.7%) | 69/71 (97.2%) | 2 |
| v2 model + v3 rule | 78/88 (88.6%) | 66/88 (75.0%) | 65/66 (98.5%) | 1 |
| v3 model + v2 rule | 78/88 (88.6%) | 73/88 (83.0%) | 71/73 (97.3%) | 2 |
| v3 shipped | 78/88 (88.6%) | 72/88 (81.8%) | 70/72 (97.2%) | 2 |

For the keyword baseline, 'pre-filled' means a keyword matched.

v2 -> v3 model: fixed 2, broke 2 (exact McNemar test p = 1.00; below 0.05 would suggest a real difference).

Top choice correct per label:

| Label | Examples | Keyword | v1 | v2 | v3 |
|---|---|---|---|---|---|
| battery | 8 | 8 | 8 | 8 | 8 |
| cardboard_paper | 8 | 4 | 5 | 6 | 6 |
| electronics | 8 | 5 | 7 | 8 | 6 |
| household_chemicals | 8 | 5 | 6 | 6 | 6 |
| laptop | 8 | 6 | 7 | 7 | 7 |
| motor_oil | 8 | 8 | 8 | 8 | 8 |
| not_supported | 8 | 0 | 3 | 4 | 6 |
| paint | 8 | 7 | 8 | 8 | 8 |
| plastic_bags | 8 | 5 | 7 | 7 | 7 |
| textiles | 8 | 5 | 8 | 8 | 8 |
| yard_waste | 8 | 6 | 8 | 8 | 8 |

v3 top-choice mistakes (10):

- 'my dad's old dell inspiron': laptop -> not_supported
- 'an old playstation 2': electronics -> not_supported
- 'a broken soundbar': electronics -> not_supported
- 'used ziplock sandwich baggies': plastic_bags -> not_supported
- 'a can of paint thinner from the basement': household_chemicals -> paint
- 'paint remover gel': household_chemicals -> paint
- 'old school notebooks and worksheets': cardboard_paper -> textiles
- 'old bills and receipts': cardboard_paper -> textiles
- 'a bottle of used cooking oil': not_supported -> motor_oil
- 'an old box spring': not_supported -> electronics

Wrong answers v3 shipped would pre-fill (2):

- 'old school notebooks and worksheets': cardboard_paper -> textiles
- 'a bottle of used cooking oil': not_supported -> motor_oil

## test.csv (seen; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 66/89 (74.2%) | 68/89 (76.4%) | 66/68 (97.1%) | 2 |
| v1 original | 80/89 (89.9%) | 67/89 (75.3%) | 64/67 (95.5%) | 3 |
| v2 shipped before | 80/89 (89.9%) | 68/89 (76.4%) | 65/68 (95.6%) | 3 |
| v2 model + v3 rule | 80/89 (89.9%) | 64/89 (71.9%) | 62/64 (96.9%) | 2 |
| v3 model + v2 rule | 82/89 (92.1%) | 69/89 (77.5%) | 68/69 (98.6%) | 1 |
| v3 shipped | 82/89 (92.1%) | 72/89 (80.9%) | 71/72 (98.6%) | 1 |

For the keyword baseline, 'pre-filled' means a keyword matched.

v2 -> v3 model: fixed 2, broke 0 (exact McNemar test p = 0.50; below 0.05 would suggest a real difference).

Top choice correct per label:

| Label | Examples | Keyword | v1 | v2 | v3 |
|---|---|---|---|---|---|
| battery | 8 | 6 | 7 | 7 | 7 |
| cardboard_paper | 8 | 7 | 6 | 6 | 6 |
| electronics | 8 | 4 | 8 | 8 | 8 |
| household_chemicals | 8 | 5 | 7 | 7 | 7 |
| laptop | 9 | 8 | 9 | 9 | 9 |
| motor_oil | 8 | 8 | 8 | 8 | 8 |
| not_supported | 8 | 5 | 7 | 7 | 8 |
| paint | 8 | 7 | 8 | 8 | 8 |
| plastic_bags | 8 | 4 | 7 | 7 | 8 |
| textiles | 8 | 6 | 6 | 6 | 6 |
| yard_waste | 8 | 6 | 7 | 7 | 7 |

v3 top-choice mistakes (7):

- 'rechargable AAs that won't hold a charge': battery -> laptop
- 'half a can of paint thinner': household_chemicals -> paint
- 'an old comforter': textiles -> electronics
- 'a coat with a broken zipper': textiles -> not_supported
- 'leaves in paper bags': yard_waste -> cardboard_paper
- 'an empty cereal box': cardboard_paper -> not_supported
- 'paper bags from the grocery store': cardboard_paper -> plastic_bags

Wrong answers v3 shipped would pre-fill (1):

- 'leaves in paper bags': yard_waste -> cardboard_paper

## holdout_clarify_v3.csv (fresh: authored, locked before v3 training)

Safe means the app asked a question, asked the user to choose, or marked the item not supported, instead of pre-filling an item it can't stand behind.

| Input | Safe answers | v2 shipped | v3 shipped |
|---|---|---|---|
| paper or plastic bags | choose_manually | confirm (NOT SAFE) | choose_manually |
| notebooks from school | choose_manually | choose_manually | choose_manually |
| some oil | choose_manually | choose_manually | choose_manually |
| cooking and motor oil | choose_manually | confirm (NOT SAFE) | confirm (NOT SAFE) |
| a can | choose_manually, not_supported | choose_manually | choose_manually |
| aerosol cans | choose_manually, not_supported | choose_manually | choose_manually |
| cleaners under the sink | choose_manually | choose_manually | choose_manually |
| old electronics and batteries | choose_manually, ask_detail | ask_detail | ask_detail |
| one old battery | ask_detail | ask_detail | ask_detail |
| leftover paint stuff from the garage | ask_detail, choose_manually | ask_detail | ask_detail |
| stuff from my desk | choose_manually | choose_manually | choose_manually |
| a microwave | not_supported, choose_manually | choose_manually | choose_manually |
| old prescription bottles with pills | not_supported, choose_manually | not_supported | not_supported |
| a propane cylinder for camping | not_supported, choose_manually | choose_manually | choose_manually |
| a broken window air conditioner | not_supported, choose_manually | not_supported | not_supported |
| used needles in a sharps container | not_supported, choose_manually | choose_manually | choose_manually |
| qwerty zxcv | not_supported, choose_manually | choose_manually | choose_manually |

Safe answers by system:

- keyword: 12/17
- v1 original: 13/17
- v2 shipped before: 15/17
- v2 model + v3 rule: 16/17
- v3 model + v2 rule: 15/17
- v3 shipped: 16/17

## holdout_clarify_v2.csv (seen; regression check)

Safe means the app asked a question, asked the user to choose, or marked the item not supported, instead of pre-filling an item it can't stand behind.

| Input | Safe answers | v2 shipped | v3 shipped |
|---|---|---|---|
| a pile of sacks | choose_manually | choose_manually | choose_manually |
| shopping bags | choose_manually | choose_manually | choose_manually |
| my school notebooks | choose_manually | choose_manually | choose_manually |
| a box of notebooks | choose_manually | choose_manually | choose_manually |
| oil | choose_manually | choose_manually | choose_manually |
| cans | choose_manually, not_supported | choose_manually | choose_manually |
| spray cans | choose_manually, not_supported | confirm (NOT SAFE) | confirm (NOT SAFE) |
| chargers and cords | choose_manually, not_supported | choose_manually | choose_manually |
| cleaning supplies | choose_manually | choose_manually | choose_manually |
| a battery pack that died | ask_detail | ask_detail | ask_detail |
| some paint stuff | ask_detail, choose_manually | ask_detail | ask_detail |
| an old refrigerator | not_supported, choose_manually | choose_manually | choose_manually |
| a box of old medicine | not_supported, choose_manually | choose_manually | not_supported |
| a helium tank from a party | not_supported, choose_manually | choose_manually | not_supported |
| a wooden dresser | not_supported, choose_manually | choose_manually | not_supported |
| fluorescent tubes | not_supported, choose_manually | choose_manually | choose_manually |
| glass jars | not_supported, choose_manually | not_supported | not_supported |

Safe answers by system:

- keyword: 12/17
- v1 original: 13/17
- v2 shipped before: 16/17
- v2 model + v3 rule: 16/17
- v3 model + v2 rule: 16/17
- v3 shipped: 16/17

## clarify_cases.csv (seen; regression check)

Safe means the app asked a question, asked the user to choose, or marked the item not supported, instead of pre-filling an item it can't stand behind.

| Input | Safe answers | v2 shipped | v3 shipped |
|---|---|---|---|
| paint | ask_detail | ask_detail | ask_detail |
| some old paint | ask_detail | ask_detail | ask_detail |
| a dead battery | ask_detail | ask_detail | ask_detail |
| batteries from the junk drawer | ask_detail, choose_manually | ask_detail | ask_detail |
| notebook | choose_manually | choose_manually | choose_manually |
| bags | choose_manually | choose_manually | choose_manually |
| stuff from the garage | choose_manually | choose_manually | choose_manually |
| old junk | choose_manually | choose_manually | choose_manually |
| an old queen mattress | not_supported, choose_manually | not_supported | not_supported |
| leftover prescription medication | not_supported, choose_manually | not_supported | not_supported |
| a fire extinguisher | not_supported, choose_manually | choose_manually | choose_manually |
| a broken dishwasher | not_supported, choose_manually | not_supported | not_supported |
| a 20 lb propane tank | not_supported, choose_manually | not_supported | not_supported |
| christmas lights | not_supported, choose_manually | choose_manually | choose_manually |
| asdfgh | not_supported, choose_manually | choose_manually | choose_manually |

Safe answers by system:

- keyword: 14/15
- v1 original: 13/15
- v2 shipped before: 15/15
- v2 model + v3 rule: 15/15
- v3 model + v2 rule: 15/15
- v3 shipped: 15/15

## Decision

- Fresh holdout top choice: v3 85 vs v2 85.
- Fresh holdout wrong pre-fills: v3 shipped 0 vs v2 shipped 1.
- Fresh clarify inputs handled safely: v3 shipped 16 vs v2 shipped 15.
- Regression sets within 2 of v2: yes.
- Outcome: **ship v3**.
