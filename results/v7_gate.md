# v7 model round: rules written before scoring (2026-11-09, 23:10)

The user asked to resume model training on 2026-11-09. This round tests the model on wording
**not written by DropDay's author**, which the v4 to v6 rounds couldn't do.

## The new data

**Source:** City of Toronto's *Waste Wizard* item list (2,206 item names written by city staff, 2023-11-27 export).
- Open Government Licence – Toronto. Attribution: "Contains information licensed under the Open
  Government Licence – Toronto."

**Labels:**
- Each item got one of DropDay's 11 labels by hand, in `experiments/v7/label_toronto.py`. The labels
  follow the conventions in `data/train.csv` and the holdouts, for example a toaster, cooking oil, an
  empty spray can, and light bulbs are all "not supported".
- 397 ambiguous items are marked `exclude` and never used: shoes, stains, film wrap, books, aerosols
  with unknown contents, and devices with built-in batteries.
- The labels were set before any model saw these rows.
- **Caveat:** the wording is independent, but the labels are still DropDay's own judgment.

**Split:** 1,809 labeled rows, split 50/50 by label (seed 2026).
- **Toronto-train:** 904 rows, which may be used for training and selection.
- **Toronto-test:** 905 rows, locked (SHA-256 in `data/external/LOCK_v7.txt`) and scored **once**,
  for every system at the same time.

**Style caveat:** Toronto rows are catalog names ("plastic berry containers"), not how a person
types. A model trained on Toronto-train has seen that style, so the regression sets below (natural
phrases) are part of the gate too.

## Candidates (frozen list)

| Name | Features | Training data |
|---|---|---|
| `v3` | TF-IDF word 1–2 + char 2–4 (shipped) | data/train.csv |
| `tfidf+T w` | same | train.csv + Toronto-train, Toronto rows weighted w ∈ {0.25, 0.5, 1.0} |
| `emb C` | potion-base-8M static embeddings (model2vec, MIT) | train.csv, C ∈ {3, 10, 30} |
| `emb+T C w` | same | train.csv + Toronto-train, C ∈ {3, 10, 30} × w ∈ {0.25, 0.5, 1.0} |
| `hybrid+T w` | TF-IDF ⊕ embeddings | train.csv + Toronto-train, C = 10, w ∈ {0.25, 0.5, 1.0} |

## Selection (training pool only; Toronto-test never read)

**Cross-validation:**
- Grouped 5-fold cross-validation, seeds 42/43/44, over data/train.csv plus Toronto-train.
- train.csv rows are grouped by phrase family; each Toronto row is its own group.
- Candidates without "+T" train only on the train.csv part of each fold, but are still scored on
  the held-out Toronto rows.

**Selection score:** the mean of three out-of-fold accuracies:
- train.csv rows;
- Toronto-train supported rows;
- Toronto-train "not supported" rows.

**Eligibility:**
- A candidate must keep train.csv out-of-fold accuracy within 1 point of v3's.
- The highest score wins. Ties within 0.5 points go to the TF-IDF-only candidate.

**Pre-fill rule:** chosen on the winner's out-of-fold predictions, with the same grid as train.py.
- Pre-fills must be ≥ 95% correct on train.csv rows **and** on Toronto rows.
- Coverage (on train.csv rows) must be within 5 points of the best such rule.
- The fewest look-alike mistakes wins.
- Ambiguous words always ask.

## Gate: the winner replaces v3 only if every check passes

**On Toronto-test (scored once):**

| | Rule |
|---|---|
| G1 | Top choice right on supported rows is **at least 10 points** above v3, and overall top choice ≥ v3 |
| G2 | Wrong pre-fills ≤ v3's |
| G3 | "Not supported" items pre-filled as a supported item ≤ v3's |

**On the seen regression sets.** These are natural phrasing: test.csv and holdout_v2 through v6, 396 rows.

| | Rule |
|---|---|
| G4 | Top choice within 1 point of v3. Wrong pre-fills ≤ v3's. Pre-fill coverage within 5 points of v3. **At most 2** lines that v3 didn't pre-fill wrong now pre-fill wrong, each listed |
| G5 | Clarify sets (clarify_cases and holdout_clarify_v2–v6): handled safely on at least as many as v3 |
| G6 | Demo lines unchanged: the example list and "bags" get the same label and pre-fill or ask as with v3 |
| G7 | The full test suite passes |

**Difference from v4–v6:** those rounds failed "zero newly risky lines" on one arguable label. This
round allows 2, provided the regression total doesn't get worse. That is a looser rule, stated here
before scoring.

**If any check fails:** v3 stays, and the report says which check failed.
**If every check passes:** the new model ships, and v3 is kept in `baseline/` for rollback.

**Model updates stay separate from rules:**
- The model only suggests an item.
- The person confirms it.
- The town rules decide the trip.

## Round 2 addendum (2026-11-09, ~23:45, written before Toronto-test was read)

**Round 1 stopped at selection.** The winner (`emb+T C30 w0.25`) had no pre-fill rule that was ≥ 95%
correct on both row types, so nothing was scored on Toronto-test (`v7_selection_round1.md`).

**What the cross-validation showed (training pool only):**
- **Embeddings trained only on train.csv** beat v3 on its own phrases (87% vs 82%) and on Toronto
  supported items (90% vs 81%). Their errors are near neighbours on Toronto's unsupported items:
  "paint brush" → paint, "dryer sheets" → textiles.
- **v3 on Toronto rows:** no rule got above 86% correct on its pre-fills.
- **Why round 1 failed:** Toronto-train has 722 "not supported" rows against 52 in train.csv. They
  pulled DropDay's own phrases to "not supported" ("sticks" 0.99, "Roundup" 0.97).

**Round 2 changes (made before scoring):**
1. **Toronto rows weighted by class:** supported rows ws ∈ {0.5, 1.0}, "not supported" rows wu ∈
   {0.05, 0.1}. At about 0.07, Toronto's "not supported" rows weigh about as much as train.csv's 52.
2. **Candidates:**
   - `emb C10` and `emb C30` (train.csv only);
   - `emb+Tb C w_s w_u` (C ∈ {10, 30});
   - `hybrid+Tb C w_s w_u` (C ∈ {10, 30}).
   That's 18 in total.
3. **Pre-fill rule grid** adds v6's `unsupported_margin` ∈ {0, 0.2, 0.4}.
4. **Precision targets:**
   - train.csv rows: ≥ 95% correct when pre-filled (unchanged);
   - Toronto rows: ≥ **92%**. v3's best possible is 86%; nothing in round 1 reached 95% there.
   - If no rule meets both, the round stops and v3 stays.

Unchanged: the selection score, the 1-point eligibility rule, the TF-IDF tie rule, and gates G1–G7.
