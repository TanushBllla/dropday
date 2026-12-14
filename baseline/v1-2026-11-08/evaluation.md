# DropDay model evaluation (2026-11-08)

Training examples: 275 | Test examples: 89 | Categories: 11
Near-duplicates between test and train (similarity >= 0.8): 0

## Test set: same examples for both approaches

| Approach | Correct | Accuracy |
|---|---|---|
| TF-IDF + logistic regression | 80/89 | 89.9% |
| Keyword lookup baseline | 66/89 | 74.2% |

Keyword baseline found no keyword for 21/89 examples.
Model was 'sure' (confidence >= 0.5) on 67/89 examples and right on 64/67 of those. The other 22 would show no pre-selected answer and ask the user to choose.

### Correct per category

| Category | Examples | Model | Keywords |
|---|---|---|---|
| battery | 8 | 7 | 6 |
| cardboard_paper | 8 | 6 | 7 |
| electronics | 8 | 8 | 4 |
| household_chemicals | 8 | 7 | 5 |
| laptop | 9 | 9 | 8 |
| motor_oil | 8 | 8 | 8 |
| not_supported | 8 | 7 | 5 |
| paint | 8 | 8 | 7 |
| plastic_bags | 8 | 7 | 4 |
| textiles | 8 | 6 | 6 |
| yard_waste | 8 | 7 | 6 |

### Model failures (text, true label, model guess, confidence, keyword guess)

- 'dry-cleaner plastic': plastic_bags -> model household_chemicals (51%), keywords household_chemicals
- 'rechargable AAs that won't hold a charge': battery -> model laptop (39%), keywords None
- 'half a can of paint thinner': household_chemicals -> model paint (48%), keywords household_chemicals
- 'an old comforter': textiles -> model electronics (40%), keywords None
- 'a coat with a broken zipper': textiles -> model laptop (22%), keywords textiles
- 'leaves in paper bags': yard_waste -> model cardboard_paper (57%), keywords yard_waste
- 'old spiral notebooks from school': cardboard_paper -> model laptop (49%), keywords laptop
- 'paper bags from the grocery store': cardboard_paper -> model plastic_bags (82%), keywords cardboard_paper
- 'leftover food from the fridge': not_supported -> model motor_oil (29%), keywords not_supported

### Keyword baseline failures

- 'chromebok with a broken hinge': laptop -> keywords None
- 'wii console': electronics -> keywords None
- 'broken blu-ray player': electronics -> keywords None
- 'a busted home theater receiver': electronics -> keywords None
- 'the big telvision from the den': electronics -> keywords None
- 'thin bags from the pharmacy': plastic_bags -> keywords None
- 'plastic produce bags from the farmers market': plastic_bags -> keywords None
- 'the bags my bread came in': plastic_bags -> keywords None
- 'dry-cleaner plastic': plastic_bags -> keywords household_chemicals
- 'old cans of paitn': paint -> keywords None
- 'the jeep's old batery': battery -> keywords None
- 'rechargable AAs that won't hold a charge': battery -> keywords None
- 'a jug of weed and grass killer': household_chemicals -> keywords None
- 'roach killer': household_chemicals -> keywords None
- 'gel for removing rust': household_chemicals -> keywords None
- 'an old comforter': textiles -> keywords None
- 'curtains from the old house': textiles -> keywords None
- 'a few limbs off the maple tree': yard_waste -> keywords None
- 'yard clippings from the bushes': yard_waste -> keywords None
- 'old spiral notebooks from school': cardboard_paper -> keywords laptop
- 'a broken recliner': not_supported -> keywords None
- 'a cracked bathroom mirror': not_supported -> keywords None
- 'a worn out area rug': not_supported -> keywords None

## Ambiguous and unsupported inputs

Safe means the app asked a question, asked for a manual choice, or marked the item not supported, instead of pre-selecting a destination it can't stand behind.

| Input | Kind | Model suggestion | App does | Safe? |
|---|---|---|---|---|
| paint | ambiguous | paint (100%) | ask_detail | yes |
| some old paint | ambiguous | paint (93%) | ask_detail | yes |
| a dead battery | ambiguous | battery (94%) | ask_detail | yes |
| batteries from the junk drawer | ambiguous | battery (83%) | ask_detail | yes |
| notebook | ambiguous | laptop (87%) | confirm | NO |
| bags | ambiguous | plastic_bags (100%) | confirm | NO |
| stuff from the garage | ambiguous | yard_waste (15%) | choose_manually | yes |
| old junk | ambiguous | cardboard_paper (22%) | choose_manually | yes |
| an old queen mattress | unsupported | not_supported (67%) | not_supported | yes |
| leftover prescription medication | unsupported | not_supported (44%) | choose_manually | yes |
| a fire extinguisher | unsupported | not_supported (20%) | choose_manually | yes |
| a broken dishwasher | unsupported | not_supported (47%) | choose_manually | yes |
| a 20 lb propane tank | unsupported | not_supported (62%) | not_supported | yes |
| christmas lights | unsupported | not_supported (25%) | choose_manually | yes |
| asdfgh | unsupported | not_supported (21%) | choose_manually | yes |

Safe on 13/15 ambiguous or unsupported inputs.
