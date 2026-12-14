# v4 experiment log (2026-11-09 01:56)

Configurations run: 16 of 24. Elapsed: 0 min. Stop reason: all planned rounds finished.
Validation phrases: 502 (441 v3 + 61 v4 batch), 416 phrase families; dev clarify lines: 18. Grouped 5-fold CV, seeds [42, 43, 44].

| # | Round | Data | Settings | Policy | CV acc | v3 rows | batch rows | Pre-filled | Correct when pre-filled | Wrong pre-fills/seed | Dev clarify safe |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | R0 baseline | v3 only | v1 | v3 rule | 81.9% | | | 66.6% | 95.2% | | |
| 2 | R1 data | D0_v3 | v1 | P0_v3_rule | 81.8% | 82.8% | 74.9% | 59.2% | 95.4% | 13.7 | 61.9% |
| 3 | R1 data | D1_v3+batch | v1 | P0_v3_rule | 82.6% | 83.5% | 76.0% | 64.3% | 95.1% | 16.0 | 55.9% |
| 4 | R1 data | D2_v3+batch_no_unsupported | v1 | P0_v3_rule | 83.2% | 84.0% | 77.6% | 64.2% | 95.1% | 15.7 | 54.1% |
| 5 | R2 policy | D2_v3+batch_no_unsupported | v1 | P1_split | 83.2% | 84.0% | 77.6% | 64.1% | 95.1% | 15.7 | 83.7% |
| 6 | R2 policy | D2_v3+batch_no_unsupported | v1 | P2_split_or | 83.2% | 84.0% | 77.6% | 64.1% | 95.1% | 15.7 | 84.1% |
| 7 | R2 policy | D2_v3+batch_no_unsupported | v1 | P3_split_or_terms | 83.2% | 84.0% | 77.6% | 64.1% | 95.1% | 15.7 | 84.1% |
| 8 | R2 policy | D2_v3+batch_no_unsupported | v1 | P4_terms_only | 83.2% | 84.0% | 77.6% | 64.2% | 95.1% | 15.7 | 54.1% |
| 9 | R3 settings | D2_v3+batch_no_unsupported | v1_C3 | P2_split_or | 82.3% | 83.1% | 76.5% | 62.0% | 95.1% | 15.3 | 78.5% |
| 10 | R3 settings | D2_v3+batch_no_unsupported | v1_C30 | P2_split_or | 83.9% | 84.7% | 78.1% | 66.7% | 95.3% | 15.7 | 84.4% |
| 11 | R3 settings | D2_v3+batch_no_unsupported | char_2to5 | P2_split_or | 83.7% | 84.5% | 77.6% | 67.1% | 95.3% | 16.0 | 77.8% |
| 12 | R3 settings | D2_v3+batch_no_unsupported | char_half_weight | P2_split_or | 80.5% | 81.7% | 71.6% | 57.2% | 95.2% | 13.7 | 80.4% |
| 13 | R3 settings | D2_v3+batch_no_unsupported | words_1gram | P2_split_or | 83.6% | 84.3% | 78.7% | 66.7% | 95.0% | 16.7 | 81.1% |
| 14 | R3 settings | D2_v3+batch_no_unsupported | balanced | P2_split_or | 83.1% | 84.0% | 77.0% | 63.7% | 95.5% | 14.3 | 80.7% |
| 15 | R4 refine | D0_v3 | v1 | P2_split_or | 81.8% | 82.8% | 74.9% | 59.2% | 95.4% | 13.7 | 82.2% |
| 16 | R4 refine | D1_v3+batch | v1 | P2_split_or | 82.6% | 83.5% | 76.0% | 64.3% | 95.1% | 16.0 | 87.8% |

## Rounds

- R1 data: improved=True. best D2_v3+batch_no_unsupported acc 0.832 vs 0.818 on v3 data.
- R2 policy: improved=True. best P2_split_or dev safe 0.841 vs 0.541, wrong pre-fills 15.7 vs 15.7.
- R3 settings: improved=False. best v1_C30 acc 0.839 vs 0.832.
- R4 refine: improved=False. best D2_v3+batch_no_unsupported acc 0.832 vs 0.832.

## Starting point (v3 data, v1 settings, v3 rule) on the shared frame: D0_v3__v1__P0_v3_rule

Errors per label (average per seed, out of label size):

- battery: 4.0 of 41
- cardboard_paper: 7.33 of 46
- electronics: 14.67 of 59
- household_chemicals: 12.0 of 50
- laptop: 3.0 of 36
- motor_oil: 3.67 of 40
- not_supported: 25.0 of 66
- paint: 1.67 of 38
- plastic_bags: 2.0 of 35
- textiles: 11.67 of 51
- yard_waste: 6.33 of 40

Top confusions (true -> predicted, per seed): textiles -> not_supported (7.33); electronics -> not_supported (7.0); not_supported -> textiles (7.0); not_supported -> motor_oil (6.0); household_chemicals -> not_supported (4.67); not_supported -> household_chemicals (4.67); household_chemicals -> paint (4.0); cardboard_paper -> not_supported (3.67)

Wrong pre-fills (times across 3 seeds): 'broken television': electronics -> not_supported (3); 'broken ps3': electronics -> not_supported (3); 'a dell latitude with no battery': laptop -> battery (3); 'the battery that came out of my laptop': battery -> laptop (3); 'used canola oil from the fryer': not_supported -> motor_oil (3); 'olive oil that went rancid': not_supported -> motor_oil (3); 'leaves bagged in brown paper yard sacks': yard_waste -> cardboard_paper (3); 'sesame oil past its date': not_supported -> motor_oil (3); 'garden hose': not_supported -> household_chemicals (2); 'paint stripping chemicals': household_chemicals -> paint (2); 'kraft paper lawn bags stuffed with fall leaves': yard_waste -> cardboard_paper (2); 'newspaper sleeves': plastic_bags -> cardboard_paper (2)

Dev clarify lines handled unsafely (times across 15 fold models): 'frying oil and engine oil' -> confirm (15); 'clothes and car batteries' -> ask_detail (15); 'branches and plastic bags' -> confirm (15); 'olive oil or motor oil' -> confirm (15); 'batteries and a broken tv' -> ask_detail (12); 'coolant, bleach and old towels' -> confirm (11); 'raked leaves plus shipping boxes' -> confirm (6); 'an old space heater' -> confirm (4)

## Frozen candidate: D2_v3+batch_no_unsupported__v1__P2_split_or

Errors per label (average per seed, out of label size):

- battery: 3.33 of 41
- cardboard_paper: 8.33 of 46
- electronics: 7.33 of 59
- household_chemicals: 10.67 of 50
- laptop: 2.67 of 36
- motor_oil: 4.0 of 40
- not_supported: 28.33 of 66
- paint: 2.33 of 38
- plastic_bags: 1.67 of 35
- textiles: 10.67 of 51
- yard_waste: 5.0 of 40

Top confusions (true -> predicted, per seed): not_supported -> textiles (6.67); not_supported -> motor_oil (6.67); textiles -> not_supported (6.0); not_supported -> household_chemicals (6.0); not_supported -> electronics (4.67); household_chemicals -> paint (4.0); household_chemicals -> not_supported (3.67); textiles -> electronics (3.67)

Wrong pre-fills (times across 3 seeds): 'broken television': electronics -> not_supported (3); 'broken ps3': electronics -> not_supported (3); 'a dell latitude with no battery': laptop -> battery (3); 'used canola oil from the fryer': not_supported -> motor_oil (3); 'olive oil that went rancid': not_supported -> motor_oil (3); 'an old futon frame': not_supported -> electronics (3); 'sesame oil past its date': not_supported -> motor_oil (3); 'garden hose': not_supported -> household_chemicals (2); 'the battery that came out of my laptop': battery -> laptop (2); 'paint stripping chemicals': household_chemicals -> paint (2); 'kraft paper lawn bags stuffed with fall leaves': yard_waste -> cardboard_paper (2); 'leftover oil from deep frying fish': not_supported -> motor_oil (2)

Dev clarify lines handled unsafely (times across 15 fold models): 'olive oil or motor oil' -> confirm (14); 'an old space heater' -> confirm (14); 'frying oil and engine oil' -> confirm (7); 'grocery bags & magazines' -> confirm (3); 'paint plus paint stripper' -> ask_detail (3); 'coolant, bleach and old towels' -> confirm (1); 'batteries and a broken tv' -> ask_detail (1)
