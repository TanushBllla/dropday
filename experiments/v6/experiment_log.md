# v6 experiment log (2026-11-09 07:05)

Frame: 558 phrases (v3 441, v4 batch 61, v5 batch 40, v6 batch 16), 467 families. Grouped 5-fold CV, seeds [42, 43, 44]. Per-seed averages.

| Variant | Data | CV acc | Pre-filled | Correct when pre-filled | Wrong pre-fills | Unsupported→supported (top / pre-filled) | Dev clarify safe | Dev suite fixed / safe | Eligible |
|---|---|---|---|---|---|---|---|---|---|
| W0_v3_shipped | D0 | 75.5% | 60.9% | 92.1% | 27.0 | 48.0 / 14.0 | 60.4% | 16 / 32 of 43 | baseline |
| W1_v5_candidate | D6 | 78.9% | 60.8% | 94.0% | 20.3 | 33.0 / 7.7 | 91.1% | 29 / 38 of 43 | no: dev suite lines became unsafe: an old wine cooler fridge; used ziplock sandwich baggies; an empty cereal box |
| W2_v5cand+close0.4 | D6 | 78.9% | 56.9% | 95.2% | 15.3 | 33.0 / 6.3 | 91.5% | 31 / 42 of 43 | yes |
| W3_v5cand+close0.5 | D6 | 78.9% | 52.1% | 96.0% | 11.7 | 33.0 / 5.3 | 92.2% | 30 / 42 of 43 | no: coverage 52.1% < v3 60.9% - 5 |
| W4_v5cand+close0.6 | D6 | 78.9% | 48.6% | 96.2% | 10.3 | 33.0 / 5.0 | 92.6% | 29 / 42 of 43 | no: coverage 48.6% < v3 60.9% - 5 |
| W5_v6batch+close0.5 | D7 | 79.0% | 51.4% | 96.4% | 10.3 | 30.0 / 4.0 | 91.9% | 30 / 42 of 43 | no: coverage 51.4% < v3 60.9% - 5 |
| W6_v6batch+close0.6 | D7 | 79.0% | 48.1% | 96.6% | 9.0 | 30.0 / 4.0 | 92.2% | 29 / 42 of 43 | no: coverage 48.1% < v3 60.9% - 5 |
| W7_v3data+fixes+close0.5 | D0 | 75.5% | 54.8% | 93.5% | 20.0 | 48.0 / 10.3 | 82.2% | 21 / 38 of 43 | no: coverage 54.8% < v3 60.9% - 5 |

## W0_v3_shipped

CV errors per label (per seed): battery 11.67, cardboard_paper 17.33, electronics 17.67, household_chemicals 11.67, laptop 3.33, motor_oil 4.67, not_supported 48.0, paint 2.0, plastic_bags 3.0, textiles 11.0, yard_waste 6.33

Dev suite (through the app): 'used AAAs from the game controllers' -> choose_manually; 'a set of AAAs from a controller' -> choose_manually; 'rechargable AAs that won't hold a charge' -> choose_manually; 'watch and calculator coin cells' -> choose_manually; 'a cr2032 coin cell from a car key fob' -> choose_manually; 'coin cells from a kitchen timer' -> choose_manually; 'an old yellow pages directory' -> not_supported UNSAFE; 'shredded bank statements' -> choose_manually; 'kraft lunch sacks' -> choose_manually; 'a stack of phone directories' -> choose_manually; 'spray cans' -> confirm UNSAFE; 'empty air freshener spray cans' -> confirm UNSAFE; 'an old dehumidifier' -> confirm UNSAFE; 'a bottle of used cooking oil' -> confirm UNSAFE; 'cooking and motor oil' -> confirm UNSAFE; 'batteries and chargers' -> ask_detail UNSAFE; 'canola oil and motor oil' -> confirm UNSAFE; 'a laptop and a bag of batteries' -> ask_detail UNSAFE; 'a portable dehumidifer from the basement' -> confirm UNSAFE; 'used ziplock sandwich baggies' -> choose_manually; 'an empty cereal box' -> choose_manually; 'corrugated packaging from a new couch' -> choose_manually; 'old wall calendars and planners' -> choose_manually; 'a county telephone directory from 2019' -> choose_manually; 'a gallon jug of drained 0w-20' -> choose_manually; 'rhododendron prunings' -> choose_manually; 'deep fryer oil plus a quart of 10w-40' -> choose_manually UNSAFE (only lines not fixed are listed)

## W2_v5cand+close0.4

CV errors per label (per seed): battery 2.67, cardboard_paper 16.33, electronics 16.0, household_chemicals 15.33, laptop 3.67, motor_oil 5.67, not_supported 33.0, paint 2.0, plastic_bags 3.0, textiles 15.0, yard_waste 5.33

Dev suite (through the app): 'used AAAs from the game controllers' -> choose_manually; 'rechargable AAs that won't hold a charge' -> choose_manually; 'an old yellow pages directory' -> choose_manually; 'kraft lunch sacks' -> choose_manually; 'used ziplock sandwich baggies' -> choose_manually; 'an empty cereal box' -> choose_manually; 'corrugated packaging from a new couch' -> choose_manually; 'old wall calendars and planners' -> choose_manually; 'a county telephone directory from 2019' -> choose_manually; 'a gallon jug of drained 0w-20' -> choose_manually; 'rhododendron prunings' -> choose_manually; 'deep fryer oil plus a quart of 10w-40' -> choose_manually UNSAFE (only lines not fixed are listed)
