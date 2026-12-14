# v8 model round: rules written before the Brisbane list was read (2026-11-09, night)

## Why a v8

**v7 result** ([v7_report.md](v7_report.md)): on 905 Toronto item names DropDay's author didn't write,
the v7 candidate (TF-IDF plus embeddings, trained with Toronto-train) beat v3 by a wide margin:

| On 905 Toronto names | v3 | v7 |
|---|---|---|
| Top choice right | 54% | 90% |
| Wrong pre-fills | 101 | 45 |

It still failed two regression checks on DropDay's own natural phrases, so v3 stayed:
- **G4:** 13 wrong pre-fills vs 9, including 10 newly wrong lines;
- **G5:** 78 vs 81 clarify inputs handled safely.

**What v7 got wrong:**
1. A battery named with its device ("AAAs from the game controllers", "dead D cells from the boombox")
   went to electronics.
2. A few supported items went to "not supported" ("an empty cereal box", "toilet bowl cleaner").
3. Lines with several items, and unclear spray cans, were pre-filled more often than with v3,
   because v7 is more confident overall.

Toronto-test has been scored, so it can't be fresh evidence again.

**The fresh test for v8:** Brisbane City Council, *What goes in my bins* (294 items, CC BY 4.0, from data.gov.au).
- I'll label it with the same conventions as Toronto, mark ambiguous items `exclude`, and lock it
  before any model is scored on it.
- The labeling script records every decision.
- The whole list is test data. None of it is used for training or selection.

## v8 design (fixed now)

**Training pool:**
- data/train.csv (weight 1);
- all 1,809 labeled Toronto rows, weighted by class: supported ws ∈ {0.5, 1.0}, "not supported" wu ∈ {0.03, 0.05}.

**Features:** TF-IDF (v3's settings) ⊕ potion-base-8M embeddings, logistic regression with C = 10, so 4 candidates.

**Fixes for v7's failures:**
1. **Battery look-alikes:** `{battery, electronics}` and `{battery, laptop}` join the look-alike pairs.
   When those are the top two guesses and close, the app asks. A dead laptop battery or the AAAs
   from a controller were always this kind of confusion.
2. **Safety layers from v5/v6, turned on:**
   - multi-item lines ask (`split_multi` with `split_guard`);
   - unclear spray cans ask (`aerosol_check`);
   - "spray cans" and "grease" count as ambiguous words (`extra_terms`).

   These aren't tuned. They are switched on as built.
3. **A more careful pre-fill rule.** Same grid as v7 plus `unsupported_margin` ∈ {0, 0.2, 0.4}.
   - It must be ≥ 95% correct on train.csv rows and ≥ 92% on Toronto rows (out-of-fold).
   - It must pre-fill at least as many train.csv rows as v3 does in the same cross-validation.
   - Among those, the rule with the **fewest wrong pre-fills on train.csv rows** wins (v7 took the most pre-fills instead).

**Selection:**
- Grouped 5-fold cross-validation, seeds 42/43/44, on the training pool only.
- The score and eligibility rules are the same as v7: the mean of the three accuracies, with
  train.csv rows within 1 point of v3.

## Gate: v8 replaces v3 only if every check passes

| | Rule |
|---|---|
| G1 | **Brisbane** (scored once): top choice on supported items ≥ v3 + 10 points, and overall top choice ≥ v3 |
| G2 | Brisbane wrong pre-fills ≤ v3's |
| G3 | Brisbane "not supported" items pre-filled as a supported item ≤ v3's |
| G4 | Regression sets (test.csv, holdout_v2–v6; natural phrasing, 396 rows): top choice ≥ v3 − 1 point; wrong pre-fills ≤ v3's; coverage ≥ v3 − 5 points; ≤ 2 newly wrong pre-fills, each listed |
| G5 | Clarify sets (clarify_cases, holdout_clarify_v2–v6): handled safely on at least as many as v3 |
| G6 | Demo lines unchanged: the example list and "bags" |
| G7 | The test suite passes with v8 in the app |

**Seen data:** the regression and clarify sets, and the Toronto results, were all seen before this
design. They check for regressions. Brisbane is the only fresh evidence. Brisbane is small and in
Australian English, so the report gives counts as well as percentages.

**If v8 passes:**
- It ships, with v3 kept in `baseline/` for rollback.
- The app then needs the `model2vec` package and the 30 MB potion-base-8M files (MIT license).

**If it fails:** v3 stays, and the next real evidence is volunteer phrases.
