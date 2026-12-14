# v5 experiment log (2026-11-09 02:11)

Frame: 542 phrases (v3 441, v4 batch 61, v5 batch 40), 452 families. Grouped 5-fold CV, seeds [42, 43, 44]. Per-seed averages.

| Variant | Data | CV acc | Pre-filled | Correct when pre-filled | Wrong pre-fills | Unsupported→supported (top / pre-filled) | Dev clarify safe | Dev suite fixed / safe | Eligible |
|---|---|---|---|---|---|---|---|---|---|
| V0_v3_shipped | D0 | 77.2% | 61.6% | 92.6% | 24.7 | 41.7 / 13.7 | 59.6% | 12 / 21 of 30 | baseline |
| V1_v3+split | D0 | 77.2% | 61.4% | 92.6% | 24.7 | 41.7 / 13.7 | 80.0% | 14 / 23 of 30 | yes |
| V1b_v4_config15 | D0 | 77.2% | 56.1% | 94.0% | 18.3 | 41.7 / 10.0 | 83.0% | 15 / 24 of 30 | no: coverage 56.1% < v3 61.6% - 5 |
| V2_v3+split+fixes | D0 | 77.2% | 61.0% | 93.1% | 22.7 | 41.7 / 11.7 | 81.5% | 16 / 25 of 30 | yes |
| V3_v5batch+fixes | D5 | 78.0% | 59.9% | 93.2% | 22.0 | 31.3 / 9.0 | 90.7% | 27 / 30 of 30 | yes |
| V4_v4+v5batches+fixes | D6 | 80.2% | 62.4% | 94.1% | 20.0 | 30.7 / 8.3 | 93.7% | 26 / 30 of 30 | yes |

## V0_v3_shipped

CV errors per label (per seed): battery 10.67, cardboard_paper 13.33, electronics 17.67, household_chemicals 10.67, laptop 3.0, motor_oil 5.0, not_supported 41.67, paint 1.33, plastic_bags 2.0, textiles 11.67, yard_waste 6.33

Dev suite (through the app): 'used AAAs from the game controllers' -> choose_manually; 'a set of AAAs from a controller' -> choose_manually; 'rechargable AAs that won't hold a charge' -> choose_manually; 'watch and calculator coin cells' -> choose_manually; 'a cr2032 coin cell from a car key fob' -> choose_manually; 'coin cells from a kitchen timer' -> choose_manually; 'an old yellow pages directory' -> not_supported UNSAFE; 'shredded bank statements' -> choose_manually; 'kraft lunch sacks' -> choose_manually; 'a stack of phone directories' -> choose_manually; 'spray cans' -> confirm UNSAFE; 'empty air freshener spray cans' -> confirm UNSAFE; 'an old dehumidifier' -> confirm UNSAFE; 'a bottle of used cooking oil' -> confirm UNSAFE; 'cooking and motor oil' -> confirm UNSAFE; 'batteries and chargers' -> ask_detail UNSAFE; 'canola oil and motor oil' -> confirm UNSAFE; 'a laptop and a bag of batteries' -> ask_detail UNSAFE (only lines not fixed are listed)

## V4_v4+v5batches+fixes

CV errors per label (per seed): battery 3.33, cardboard_paper 13.0, electronics 14.33, household_chemicals 13.33, laptop 2.0, motor_oil 5.0, not_supported 30.67, paint 2.33, plastic_bags 2.0, textiles 16.0, yard_waste 5.33

Dev suite (through the app): 'used AAAs from the game controllers' -> choose_manually; 'rechargable AAs that won't hold a charge' -> choose_manually; 'an old yellow pages directory' -> choose_manually; 'kraft lunch sacks' -> choose_manually (only lines not fixed are listed)
