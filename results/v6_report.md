# DropDay v6 report (2026-11-09 07:05)

**Decision: keep v3 (gate failed: G2 zero newly risky outcomes, G3 coverage within 5 points).**

**What happened.** The frozen candidate is the v5 candidate plus the new close-call rule at margin 0.4:
when "not supported" and a supported item are the top two and their scores are within 0.4, the app asks
instead of pre-filling. 0.4 was the only eligible setting; 0.5, 0.6 and the small v6 batch cut CV
pre-fill coverage by more than 5 points. On the fresh v6 holdout it beat v3 (top choice 36 vs 32 of 47,
tricky lines 18 vs 15 of 19, same 3 wrong pre-fills). On every older set its wrong pre-fills went to 0, and
the three v5 failures (wine cooler fridge, ziplock baggies, cereal box) now ask. It still failed two checks:
- **G2:** "the plastic wrap from a case of water" is pre-filled as "Something else" (score 0.64 vs Plastic
  bags 0.16, a gap of 0.48, outside the 0.4 rule); v3 asked. Caveat: the holdout labels this line
  "supported", but Chesterfield's verified rule names plastic bags, not plastic film, so "Something else" may
  be the defensible answer. The gate counts it as written, and the locked holdout is not edited.
- **G3:** asking more costs pre-fills. Coverage fell 5.7 points on holdout_v3 (78 → 73 of 88) and 5.6 points
  on test.csv (72 → 67 of 89), past the 5-point limit. In CV the drop was 4.0 points.

Either failure alone keeps v3.

**What it shows.** The rule does what it was built for: close calls involving "not supported" now ask. The
worst remaining errors are confident ones it can't see, and v3 makes them too: "a gas clothes dryer" →
textiles (0.85), "an ice machine that only hums now" → electronics (0.68), "a flattened mattress delivery
carton" → not supported (0.65). Fixing those needs words the model hasn't seen, not a threshold.

**Recommendation.** Keep v3 for the demo and pause authored rounds. Three attempts in a row (v4, v5, v6)
improved the fresh holdout but each tripped the gate on a few lines, and every holdout was written by the
same author as the fixes. Real volunteer phrases (VOLUNTEER-PROTOCOL.md Part A) are the next real evidence.
If you want one more round, the targeted change is to apply the rule in one direction only (a supported item
on top with "not supported" close behind, the risky fridge case), which should cost less coverage. It would
need a fresh v7 holdout.

v3 reproduced (grouped CV 81.9%); test suite with v3: Ran 115 tests in 3.062s | OK. Variants compared: 8 of 24 allowed. Frozen candidate: W2_v5cand+close0.4 (542 phrases), before v6 was read.

## Fresh v6 holdout (scored once): v3 → candidate

| Measure | Keyword | v3 | candidate |
|---|---|---|---|
| Top choice correct (of 47) | 7 | 32 | 36 |
| Wrong pre-fills | 6 | 3 | 3 |
| Unsupported pre-filled as supported | 4 | 3 | 2 |
| Tricky lines handled safely (of 19) | 15 | 15 | 18 |
| Pre-fill coverage | 28% | 53% | 53% |

## Regression sets (seen before; not fresh proof)

| Set | Top choice | Pre-filled | Wrong pre-fills | Handled safely |
|---|---|---|---|---|
| holdout_v5.csv / holdout_clarify_v5.csv | 22 → 32 of 40 | 15 → 16 | 1 → 0 | 10 → 17 of 18 |
| holdout_v4.csv / holdout_clarify_v4.csv | 38 → 41 of 44 | 34 → 33 | 2 → 0 | 9 → 16 of 16 |
| holdout_v3.csv / holdout_clarify_v3.csv | 85 → 88 of 88 | 78 → 73 | 0 → 0 | 16 → 17 of 17 |
| holdout_v2.csv / holdout_clarify_v2.csv | 78 → 81 of 88 | 72 → 68 | 2 → 0 | 16 → 17 of 17 |
| test.csv / clarify_cases.csv | 82 → 81 of 89 | 72 → 67 | 1 → 0 | 15 → 15 of 15 |
| Dev regression suite (through the app) | | | | 32 → 42 of 43 (fixed 16 → 31) |

## Gate

- G1 improvement on fresh v6: pass
- G2 zero newly risky outcomes: **FAIL**
- G3 coverage within 5 points: **FAIL**
- G4 demo unchanged: pass

Newly risky: holdout_clarify_v6.csv: 'the plastic wrap from a case of water' -> not_supported

## Still failing

- fresh v6: 'the lithium pack off a cordless drill' battery → not_supported
- fresh v6: 'empty quaker oats tubes' cardboard_paper → not_supported
- fresh v6: 'the kids' finished workbooks and coloring pages' cardboard_paper → textiles
- fresh v6: 'a flattened mattress delivery carton' cardboard_paper → not_supported
- fresh v6: 'an ice machine that only hums now' not_supported → electronics
- fresh v6: 'a gas clothes dryer' not_supported → textiles
- fresh v6: 'the dishwasher we ripped out' not_supported → yard_waste
- fresh v6: 'rat bait blocks from the shed' household_chemicals → yard_waste
- fresh v6: 'clumps of pulled weeds' yard_waste → not_supported
- fresh v6: 'a wheelbarrow of hydrangea cuttings' yard_waste → not_supported
- fresh v6: 'rain sleeves from the morning paper' plastic_bags → cardboard_paper
- fresh v6 tricky: 'the plastic wrap from a case of water' → not_supported
- dev suite: 'used AAAs from the game controllers' → choose_manually
- dev suite: 'rechargable AAs that won't hold a charge' → choose_manually
- dev suite: 'an old yellow pages directory' → choose_manually
- dev suite: 'kraft lunch sacks' → choose_manually
- dev suite: 'used ziplock sandwich baggies' → choose_manually
- dev suite: 'an empty cereal box' → choose_manually
- dev suite: 'corrugated packaging from a new couch' → choose_manually
- dev suite: 'old wall calendars and planners' → choose_manually
- dev suite: 'a county telephone directory from 2019' → choose_manually
- dev suite: 'a gallon jug of drained 0w-20' → choose_manually
- dev suite: 'rhododendron prunings' → choose_manually
- dev suite: 'deep fryer oil plus a quart of 10w-40' → choose_manually (unsafe)

## Blockers

- No real volunteer phrases exist (volunteer/ has only templates), so v6 is authored by the same author as the training data. It was locked before any v6 change, but it is not independent real-world evidence.
- The v6 holdout's author also wrote the close-call rule and knew the v5 failures it targets, so v6 can't be fully blind to it; the rule uses model scores, not word lists, to limit that.

Details: results/v6_evaluation.md, experiments/v6/experiment_log.md, experiments/v6/logs/run.log.
