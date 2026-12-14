# DropDay model selection (2026-11-08)

Training data: 371 phrases in data/train.csv, 11 labels.
Phrase families (similarity >= 0.7): 307 families, largest has 13 phrases.
Validation: grouped 5-fold cross-validation, repeated with seeds [42, 43, 44]. No test data is used.

## Candidate settings (out-of-fold top-choice accuracy)

| Candidate | Mean | Seed 42 | Seed 43 | Seed 44 |
|---|---|---|---|---|
| v1 | 77.3% | 76.8% | 78.4% | 76.5% |
| v1_C3 | 76.7% | 75.5% | 78.2% | 76.5% |
| v1_C30 | 77.7% | 77.6% | 78.7% | 76.8% |
| char_2to5 | 77.7% | 76.5% | 79.2% | 77.4% |
| char_half_weight | 75.3% | 73.3% | 76.5% | 76.0% |
| words_1gram | 77.1% | 76.3% | 78.4% | 76.5% |

Rule: keep v1 unless a candidate beats it by at least 1% point. Best candidate: **v1_C30** (77.7%) vs v1 (77.3%). Chosen: **v1**.

## Pre-selection rule (same out-of-fold predictions)

Goal: pre-fill as many answers as possible while pre-filled answers stay at least 95% correct. Ambiguous words (bags, notebook, oil) always ask.

- Old rule (score >= 0.5, no margin, no ambiguous-word check): pre-fills 64.7%, 94.3% of those correct.
- Chosen rule (score >= 0.55, margin >= 0.0): pre-fills 59.6%, 95.6% of those correct.

Rules that reached the goal, most pre-fills first:

| Min score | Min margin | Pre-filled | Correct when pre-filled |
|---|---|---|---|
| 0.55 | 0.0 | 59.6% | 95.6% |
| 0.55 | 0.1 | 59.6% | 95.6% |
| 0.55 | 0.2 | 59.6% | 95.6% |
| 0.55 | 0.3 | 59.4% | 95.6% |
| 0.6 | 0.0 | 56.5% | 96.7% |
| 0.6 | 0.1 | 56.5% | 96.7% |
| 0.6 | 0.2 | 56.5% | 96.7% |
| 0.6 | 0.3 | 56.4% | 96.7% |
