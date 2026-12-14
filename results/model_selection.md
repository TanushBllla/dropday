# DropDay model selection (2026-11-09)

Training data: 441 phrases in data/train.csv, 11 labels.
Phrase families (similarity >= 0.7): 364 families, largest has 13 phrases.
Validation: grouped 5-fold cross-validation, repeated with seeds [42, 43, 44]. No test data is used.

## Candidate settings (out-of-fold top-choice accuracy)

| Candidate | Mean | Seed 42 | Seed 43 | Seed 44 |
|---|---|---|---|---|
| v1 | 81.9% | 81.0% | 82.3% | 82.5% |
| v1_C3 | 81.1% | 80.7% | 81.0% | 81.6% |
| v1_C30 | 82.1% | 81.2% | 82.5% | 82.5% |
| char_2to5 | 81.7% | 80.7% | 81.9% | 82.5% |
| char_half_weight | 79.3% | 79.4% | 79.4% | 79.1% |
| words_1gram | 81.6% | 80.5% | 81.6% | 82.5% |

Rule: keep v1 unless a candidate beats it by at least 1% point. Best candidate: **v1_C30** (82.1%) vs v1 (81.9%). Chosen: **v1**.

## Pre-selection rule (same out-of-fold predictions)

Goal: keep pre-filled answers at least 95% correct; within 5% points of the most pre-fills, make the fewest look-alike mistakes. Ambiguous words (bags, notebook, oil) always ask.

- Old rule (score >= 0.5, no margin, no ambiguous-word check): pre-fills 69.8%, 95.0% of those correct.
- Chosen rule (score >= 0.4, margin >= 0.3, look-alike margin 0.75): pre-fills 66.6%, 95.2% of those correct, 11 wrong look-alike pre-fills (old rule: 19).

Rules that reached the 95% goal and stayed within 5 points of the most pre-fills, fewest look-alike mistakes first:

| Min score | Min margin | Look-alike margin | Pre-filled | Correct when pre-filled | Wrong look-alike pre-fills |
|---|---|---|---|---|---|
| 0.3 | 0.3 | 0.75 | 66.6% | 95.2% | 11 |
| 0.35 | 0.3 | 0.75 | 66.6% | 95.2% | 11 |
| 0.4 | 0.3 | 0.75 | 66.6% | 95.2% | 11 |
| 0.45 | 0.3 | 0.75 | 65.2% | 95.2% | 11 |
| 0.5 | 0.0 | 0.75 | 63.9% | 95.6% | 11 |
| 0.5 | 0.1 | 0.75 | 63.7% | 95.7% | 11 |
| 0.5 | 0.0 | 0.5 | 67.3% | 95.3% | 16 |
| 0.5 | 0.1 | 0.5 | 67.1% | 95.4% | 16 |
| 0.5 | 0.2 | 0.5 | 67.0% | 95.4% | 16 |
| 0.5 | 0.3 | 0.5 | 66.3% | 95.7% | 16 |
