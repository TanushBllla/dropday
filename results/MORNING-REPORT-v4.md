# DropDay v4 overnight run: morning report (2026-11-09 01:56)

**Ship decision: keep v3 (gate failed).** The shipped `data/train.csv` and `model_config.json` are
byte-identical to `baseline/v3-2026-11-09/`, and all 109 tests pass with v3 installed.

**In one paragraph.** The candidate was better on the fresh holdout (39/44 vs 38/44 top choice) and
much safer on fresh tricky inputs (14/16 vs 9/16), almost entirely because of the new "this line
names more than one item, please split it" prompt. But it newly pre-filled two wrong answers on older
sets ("an old box spring" as electronics; "an old refrigerator" confirmed instead of asked), so it
failed G2 and wasn't installed. G6 (tests with the candidate installed) didn't run, because the gate
had already failed.

**Why it failed, and what to change next.** The data round chose D2 (the batch *without* its
unsupported items) on accuracy alone. Dropping those items removed the cooking-oil and odd-object
examples, so "not supported" errors rose (25.0 → 28.3 per seed in CV) and wrong pre-fills rose
(13.7 → 15.7 per seed). The holdout gate caught the same drift: big objects slid toward
"electronics", and "cooking and motor oil" still isn't split because "cooking oil" still reads as
motor oil. Next run: (1) don't accept a data change that raises CV wrong pre-fills; (2) the
strongest CV-only result is the split prompt on its own: v3 data and settings plus the split rule
(config #15) kept v3's accuracy, coverage and wrong pre-fills and raised dev safe handling from 62%
to 82%; (3) score that on a **new** fresh holdout (v5). The v4 holdouts have now been used, so trying
another candidate on them would be picking by test results.

Run: 2026-11-09T01:56:18 → 01:56, under 1 min of compute, 16 of 24 configurations. Stopped because: all planned rounds finished.
v3 reproduced: grouped CV top choice 81.9% (saved 81.9%), evaluation report byte-identical after the code changes. Test suite with v3: Ran 109 tests in 2.332s | OK.

## Before → after on the locked holdouts (v3 → frozen candidate)

| Holdout | Top choice correct | Pre-filled | Wrong pre-fills | Keyword |
|---|---|---|---|---|
| holdout_v4.csv (fresh) | 38/44 → 39/44 | 34/44 → 35/44 | 2 → 2 | 22/44 |
| holdout_v3.csv | 85/88 → 86/88 | 78/88 → 77/88 | 0 → 0 | 63/88 |
| holdout_v2.csv | 78/88 → 80/88 | 72/88 → 75/88 | 2 → 3 | 59/88 |
| test.csv | 82/89 → 82/89 | 72/89 → 70/89 | 1 → 0 | 66/89 |

| Tricky inputs | Handled safely, v3 → candidate |
|---|---|
| holdout_clarify_v4.csv (fresh) | 9/16 → 14/16 |
| holdout_clarify_v3.csv | 16/17 → 16/17 |
| holdout_clarify_v2.csv | 16/17 → 15/17 |
| clarify_cases.csv | 15/15 → 15/15 |

## Gate

- G1 improvement: pass
- G2 no new risky pre-fills: **FAIL**
- G3 coverage within 5 points: pass
- G4 older sets within 2: pass
- G5 demo unchanged: pass

New risky outcomes: holdout_v2.csv: 'an old box spring' not_supported -> electronics; holdout_clarify_v2.csv: 'an old refrigerator' -> confirm (was safe in v3)

## What the search chose (grouped CV, training data only)

- R1 data: kept the change. best D2_v3+batch_no_unsupported acc 0.832 vs 0.818 on v3 data.
- R2 policy: kept the change. best P2_split_or dev safe 0.841 vs 0.541, wrong pre-fills 15.7 vs 15.7.
- R3 settings: no meaningful gain. best v1_C30 acc 0.839 vs 0.832.
- R4 refine: no meaningful gain. best D2_v3+batch_no_unsupported acc 0.832 vs 0.832.
- Frozen candidate: D2_v3+batch_no_unsupported__v1__P2_split_or (488 phrases), policy {'min_score': 0.5, 'min_margin': 0.0, 'pair_margin': 0.75, 'ambiguous_terms': True, 'split_multi': True, 'split_or': True}.

## What still fails (candidate, fresh v4 holdout)

- 'used AAAs from the game controllers': battery → electronics
- 'an old yellow pages directory': cardboard_paper → not_supported
- 'kraft lunch sacks': cardboard_paper → yard_waste
- 'shredded bank statements': cardboard_paper → textiles
- 'empty air freshener spray cans': not_supported → household_chemicals

Unsafe tricky inputs (all clarify sets): 'batteries and chargers' → ask_detail; 'an old dehumidifier' → confirm; 'cooking and motor oil' → confirm; 'spray cans' → confirm; 'an old refrigerator' → confirm

## Real volunteer data

None available (only empty templates). Nothing was trained on volunteer data.

## Blockers and caveats

- All training and test phrases are authored by the same author (synthetic). The fresh v4 holdout was written after seeing v3's failures, before the v4 batch.
- Collecting real volunteer phrases (VOLUNTEER-PROTOCOL.md) needs people, so it wasn't done.

Details: results/v4_evaluation.md (holdouts, per-label counts, gate), experiments/v4/experiment_log.md (every configuration), experiments/v4/logs/run.log.
