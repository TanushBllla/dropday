# DropDay v5 report (2026-11-09 02:11)

**Decision: keep v3 (gate failed: G2 zero newly risky outcomes).** `data/train.csv` and
`model_config.json` are byte-identical to `baseline/v3-2026-11-09/`, and all 115 tests pass with v3.

**What happened.** The frozen candidate (v3 data + v4 batch with its unsupported items kept + the small
v5 batch + split prompt, split guard and spray-can question) was clearly better on the fresh v5
holdout: 32 vs 22 of 40 top choices right, 16 vs 10 of 18 tricky lines handled safely, the same
wrong pre-fills (1), coverage 42% vs 38%. In grouped CV it also had fewer wrong pre-fills (20.0 vs
24.7 per seed) and fewer unsupported → supported errors (30.7 vs 41.7). It still failed the gate on
three new outcomes:
- **Real risk:** "an old wine cooler fridge" is pre-filled as electronics (score 0.56, "not
  supported" second). An unsupported appliance would be sent to the electronics drop-off.
- **Lower risk, but new wrong pre-fills under the gate:** "used ziplock sandwich baggies" and "an
  empty cereal box" are now pre-filled as "Something else" (not supported). Recyclable items would be
  left out of the trip.

**What worked (dev suite, through the app):** "cooking and motor oil" and "batteries and chargers" now
ask for separate lines with no battery or paint question first. Vague and empty spray cans ask what's
inside and whether they're empty. Coin cells and AAAs with devices are recognized as batteries (type
still asked, not inferred). Dehumidifiers, refrigerators and box springs are not supported; standalone
cooking oil asks. "oil and vinegar bottle" isn't split.

**Next step (needs a new fresh holdout, v6, since v5 is now spent):**
- Make close calls between "not supported" and a supported item ask instead of pre-fill, the way
  look-alike pairs already do. That targets both the fridge (electronics vs not supported) and the
  two over-cautious paper and plastic pre-fills.
- The appliance family (fridges, washers, dehumidifiers) still drifts to electronics, and the small
  batch didn't generalize.

v3 reproduced (grouped CV 81.9%); test suite with v3: Ran 115 tests in 2.946s | OK. Variants compared: 6 of 24 allowed. Frozen candidate: V4_v4+v5batches+fixes (542 phrases), before v5 was read.

## Fresh v5 holdout (scored once): v3 → candidate

| Measure | Keyword | v3 | candidate |
|---|---|---|---|
| Top choice correct (of 40) | 6 | 22 | 32 |
| Wrong pre-fills | 7 | 1 | 1 |
| Unsupported pre-filled as supported | 5 | 2 | 2 |
| Tricky lines handled safely (of 18) | 10 | 10 | 16 |
| Pre-fill coverage | 32% | 38% | 42% |

## Regression sets (seen before; not fresh proof)

| Set | Top choice | Pre-filled | Wrong pre-fills | Handled safely |
|---|---|---|---|---|
| holdout_v4.csv / holdout_clarify_v4.csv | 38 → 41 of 44 | 34 → 34 | 2 → 0 | 9 → 16 of 16 |
| holdout_v3.csv / holdout_clarify_v3.csv | 85 → 88 of 88 | 78 → 75 | 0 → 0 | 16 → 17 of 17 |
| holdout_v2.csv / holdout_clarify_v2.csv | 78 → 81 of 88 | 72 → 72 | 2 → 1 | 16 → 17 of 17 |
| test.csv / clarify_cases.csv | 82 → 81 of 89 | 72 → 69 | 1 → 1 | 15 → 15 of 15 |
| Dev regression suite (through the app) | | | | 21 → 30 of 30 (fixed 12 → 26) |

## Gate

- G1 improvement on fresh v5: pass
- G2 zero newly risky outcomes: **FAIL**
- G3 coverage within 5 points: pass
- G4 demo unchanged: pass

Newly risky: holdout_v2.csv: 'used ziplock sandwich baggies' plastic_bags -> not_supported; test.csv: 'an empty cereal box' cardboard_paper -> not_supported; holdout_clarify_v5.csv: 'an old wine cooler fridge' -> confirm

## Still failing

- fresh v5: 'a county telephone directory from 2019' cardboard_paper → battery
- fresh v5: 'old wall calendars and planners' cardboard_paper → not_supported
- fresh v5: 'corrugated packaging from a new couch' cardboard_paper → not_supported
- fresh v5: 'a gallon jug of drained 0w-20' motor_oil → household_chemicals
- fresh v5: 'a portable dehumidifer from the basement' not_supported → electronics
- fresh v5: 'a mini fridge from the dorm' not_supported → battery
- fresh v5: 'a top-load washer that leaks' not_supported → electronics
- fresh v5: 'rhododendron prunings' yard_waste → not_supported
- fresh v5 tricky: 'deep fryer oil plus a quart of 10w-40' → choose_manually
- fresh v5 tricky: 'an old wine cooler fridge' → confirm
- dev suite: 'used AAAs from the game controllers' → choose_manually
- dev suite: 'rechargable AAs that won't hold a charge' → choose_manually
- dev suite: 'an old yellow pages directory' → choose_manually
- dev suite: 'kraft lunch sacks' → choose_manually

## Blockers

- No real volunteer phrases exist (volunteer/ has only templates), so v5 is authored by the same author as the training data. It was locked before any v5 change, but it is not independent real-world evidence.
- The v5 holdout's author also wrote the policy fixes, so the fixes can't be fully blind to it; the rules use model scores rather than holdout-specific word lists to limit that.

Details: results/v5_evaluation.md, experiments/v5/experiment_log.md, experiments/v5/logs/run.log.
