# DropDay model evaluation (2026-11-09)

## Data checks

- data/test.csv: unchanged since it was locked
- data/clarify_cases.csv: unchanged since it was locked
- data/holdout_v2.csv: unchanged since it was locked
- data/holdout_clarify_v2.csv: unchanged since it was locked
- Training phrases: v1 275, v2 371 (96 gap-fill phrases added).
- Near-duplicates (similarity >= 0.8) between v2 training data and any evaluation set: 1; 'paint' ~ 'pants' (0.8)
- Shipped settings: v1 {'word_ngrams': [1, 2], 'char_ngrams': [2, 4], 'char_weight': 1.0, 'C': 10}; rule: {'min_score': 0.55, 'min_margin': 0.0, 'ambiguous_terms': True}
- Rule B uses for the v1 model (chosen the same way, on v1 training data): {'min_score': 0.55, 'min_margin': 0.0, 'ambiguous_terms': True}

Model scores are logistic-regression outputs. They rank guesses; they are not calibrated chances of being right.

## test.csv (seen before v2; regression check)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 66/89 (74.2%) | 68/89 (76.4%) | 66/68 (97.1%) | 2 |
| A v1 model, v1 rule | 80/89 (89.9%) | 67/89 (75.3%) | 64/67 (95.5%) | 3 |
| B v1 model + safeguards | 80/89 (89.9%) | 62/89 (69.7%) | 60/62 (96.8%) | 2 |
| C v2 model, v1 rule | 80/89 (89.9%) | 72/89 (80.9%) | 68/72 (94.4%) | 4 |
| D v2 model + safeguards (shipped) | 80/89 (89.9%) | 68/89 (76.4%) | 65/68 (95.6%) | 3 |

For the keyword baseline, 'pre-filled' means a keyword matched.

Top choice correct per label:

| Label | Examples | Keyword | v1 model | v2 model |
|---|---|---|---|---|
| battery | 8 | 6 | 7 | 7 |
| cardboard_paper | 8 | 7 | 6 | 6 |
| electronics | 8 | 4 | 8 | 8 |
| household_chemicals | 8 | 5 | 7 | 7 |
| laptop | 9 | 8 | 9 | 9 |
| motor_oil | 8 | 8 | 8 | 8 |
| not_supported | 8 | 5 | 7 | 7 |
| paint | 8 | 7 | 8 | 8 |
| plastic_bags | 8 | 4 | 7 | 7 |
| textiles | 8 | 6 | 6 | 6 |
| yard_waste | 8 | 6 | 7 | 7 |

v1 -> v2 model: fixed 1, broke 1 (exact McNemar test p = 1.00; below 0.05 would suggest a real difference).

Top-choice mistakes, v1 model (9):

- 'dry-cleaner plastic': plastic_bags -> household_chemicals
- 'rechargable AAs that won't hold a charge': battery -> laptop
- 'half a can of paint thinner': household_chemicals -> paint
- 'an old comforter': textiles -> electronics
- 'a coat with a broken zipper': textiles -> laptop
- 'leaves in paper bags': yard_waste -> cardboard_paper
- 'old spiral notebooks from school': cardboard_paper -> laptop
- 'paper bags from the grocery store': cardboard_paper -> plastic_bags
- 'leftover food from the fridge': not_supported -> motor_oil

Top-choice mistakes, v2 model (9):

- 'dry-cleaner plastic': plastic_bags -> household_chemicals
- 'rechargable AAs that won't hold a charge': battery -> laptop
- 'half a can of paint thinner': household_chemicals -> paint
- 'an old comforter': textiles -> electronics
- 'a coat with a broken zipper': textiles -> laptop
- 'leaves in paper bags': yard_waste -> cardboard_paper
- 'an empty cereal box': cardboard_paper -> not_supported
- 'paper bags from the grocery store': cardboard_paper -> plastic_bags
- 'leftover food from the fridge': not_supported -> motor_oil

Wrong answers the shipped app would pre-fill (3):

- 'an old comforter': textiles -> electronics
- 'leaves in paper bags': yard_waste -> cardboard_paper
- 'paper bags from the grocery store': cardboard_paper -> plastic_bags

## holdout_v2.csv (authored, locked before v2 training)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 59/88 (67.0%) | 66/88 (75.0%) | 59/66 (89.4%) | 7 |
| A v1 model, v1 rule | 75/88 (85.2%) | 71/88 (80.7%) | 68/71 (95.8%) | 3 |
| B v1 model + safeguards | 75/88 (85.2%) | 68/88 (77.3%) | 66/68 (97.1%) | 2 |
| C v2 model, v1 rule | 78/88 (88.6%) | 74/88 (84.1%) | 70/74 (94.6%) | 4 |
| D v2 model + safeguards (shipped) | 78/88 (88.6%) | 71/88 (80.7%) | 69/71 (97.2%) | 2 |

For the keyword baseline, 'pre-filled' means a keyword matched.

Top choice correct per label:

| Label | Examples | Keyword | v1 model | v2 model |
|---|---|---|---|---|
| battery | 8 | 8 | 8 | 8 |
| cardboard_paper | 8 | 4 | 5 | 6 |
| electronics | 8 | 5 | 7 | 8 |
| household_chemicals | 8 | 5 | 6 | 6 |
| laptop | 8 | 6 | 7 | 7 |
| motor_oil | 8 | 8 | 8 | 8 |
| not_supported | 8 | 0 | 3 | 4 |
| paint | 8 | 7 | 8 | 8 |
| plastic_bags | 8 | 5 | 7 | 7 |
| textiles | 8 | 5 | 8 | 8 |
| yard_waste | 8 | 6 | 8 | 8 |

v1 -> v2 model: fixed 3, broke 0 (exact McNemar test p = 0.25; below 0.05 would suggest a real difference).

Top-choice mistakes, v1 model (13):

- 'my dad's old dell inspiron': laptop -> electronics
- 'a broken soundbar': electronics -> not_supported
- 'used ziplock sandwich baggies': plastic_bags -> not_supported
- 'a can of paint thinner from the basement': household_chemicals -> paint
- 'paint remover gel': household_chemicals -> paint
- 'old school notebooks and worksheets': cardboard_paper -> textiles
- 'old bills and receipts': cardboard_paper -> electronics
- 'paper bags from takeout': cardboard_paper -> plastic_bags
- 'a bottle of used cooking oil': not_supported -> motor_oil
- 'an old box spring': not_supported -> electronics
- 'old halloween candy': not_supported -> electronics
- 'a cracked plastic kiddie pool': not_supported -> household_chemicals
- 'a dead houseplant in a pot': not_supported -> paint

Top-choice mistakes, v2 model (10):

- 'my dad's old dell inspiron': laptop -> electronics
- 'used ziplock sandwich baggies': plastic_bags -> textiles
- 'a can of paint thinner from the basement': household_chemicals -> paint
- 'paint remover gel': household_chemicals -> paint
- 'old school notebooks and worksheets': cardboard_paper -> textiles
- 'old bills and receipts': cardboard_paper -> electronics
- 'a bottle of used cooking oil': not_supported -> motor_oil
- 'an old box spring': not_supported -> electronics
- 'old halloween candy': not_supported -> electronics
- 'a dead houseplant in a pot': not_supported -> electronics

Wrong answers the shipped app would pre-fill (2):

- 'paint remover gel': household_chemicals -> paint
- 'a bottle of used cooking oil': not_supported -> motor_oil

## clarify_cases.csv (seen before v2)

Safe means the app asked a question, asked the user to choose, or marked the item not supported, instead of pre-filling an item it can't stand behind.

| Input | Safe answers | A v1 rule | D shipped |
|---|---|---|---|
| paint | ask_detail | ask_detail | ask_detail |
| some old paint | ask_detail | ask_detail | ask_detail |
| a dead battery | ask_detail | ask_detail | ask_detail |
| batteries from the junk drawer | ask_detail, choose_manually | ask_detail | ask_detail |
| notebook | choose_manually | confirm (NOT SAFE) | choose_manually |
| bags | choose_manually | confirm (NOT SAFE) | choose_manually |
| stuff from the garage | choose_manually | choose_manually | choose_manually |
| old junk | choose_manually | choose_manually | choose_manually |
| an old queen mattress | not_supported, choose_manually | not_supported | not_supported |
| leftover prescription medication | not_supported, choose_manually | choose_manually | not_supported |
| a fire extinguisher | not_supported, choose_manually | choose_manually | choose_manually |
| a broken dishwasher | not_supported, choose_manually | choose_manually | not_supported |
| a 20 lb propane tank | not_supported, choose_manually | not_supported | not_supported |
| christmas lights | not_supported, choose_manually | choose_manually | choose_manually |
| asdfgh | not_supported, choose_manually | choose_manually | choose_manually |

Safe answers by system:

- keyword: 14/15
- A v1 model, v1 rule: 13/15
- B v1 model + safeguards: 15/15
- C v2 model, v1 rule: 13/15
- D v2 model + safeguards (shipped): 15/15

## holdout_clarify_v2.csv (authored, locked before v2 training)

Safe means the app asked a question, asked the user to choose, or marked the item not supported, instead of pre-filling an item it can't stand behind.

| Input | Safe answers | A v1 rule | D shipped |
|---|---|---|---|
| a pile of sacks | choose_manually | choose_manually | choose_manually |
| shopping bags | choose_manually | confirm (NOT SAFE) | choose_manually |
| my school notebooks | choose_manually | confirm (NOT SAFE) | choose_manually |
| a box of notebooks | choose_manually | choose_manually | choose_manually |
| oil | choose_manually | confirm (NOT SAFE) | choose_manually |
| cans | choose_manually, not_supported | choose_manually | choose_manually |
| spray cans | choose_manually, not_supported | confirm (NOT SAFE) | confirm (NOT SAFE) |
| chargers and cords | choose_manually, not_supported | choose_manually | choose_manually |
| cleaning supplies | choose_manually | choose_manually | choose_manually |
| a battery pack that died | ask_detail | ask_detail | ask_detail |
| some paint stuff | ask_detail, choose_manually | ask_detail | ask_detail |
| an old refrigerator | not_supported, choose_manually | choose_manually | choose_manually |
| a box of old medicine | not_supported, choose_manually | choose_manually | choose_manually |
| a helium tank from a party | not_supported, choose_manually | choose_manually | choose_manually |
| a wooden dresser | not_supported, choose_manually | choose_manually | choose_manually |
| fluorescent tubes | not_supported, choose_manually | choose_manually | choose_manually |
| glass jars | not_supported, choose_manually | not_supported | not_supported |

Safe answers by system:

- keyword: 12/17
- A v1 model, v1 rule: 13/17
- B v1 model + safeguards: 16/17
- C v2 model, v1 rule: 12/17
- D v2 model + safeguards (shipped): 16/17

## Decision

- Holdout top choice: v2 78 vs v1 75.
- Holdout wrong pre-fills with safeguards: v2 2 vs v1 2.
- test.csv top choice: v2 80 vs v1 80.
- Outcome: **keep the v2 training data**.
