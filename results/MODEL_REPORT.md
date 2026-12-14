# DropDay model report

The current model is **v3 (2026-11-09)**. The v2 report from 2026-11-08 is kept below for history.
The raw, regenerated numbers are in [`evaluation.md`](evaluation.md) (`python evaluate.py`) and
[`model_selection.md`](model_selection.md) (`python train.py`).

## v6 attempt (2026-11-09): not shipped, v3 kept

Summary: [`v6_report.md`](v6_report.md). Details: [`v6_evaluation.md`](v6_evaluation.md),
[`../experiments/v6/experiment_log.md`](../experiments/v6/experiment_log.md).

- **Change:** the "not supported" close-call rule. When "not supported" and a supported item are the top
  two and score within a margin of each other, the app asks instead of pre-filling.
- **Comparison:** eight variants in grouped CV (v3, the v5 candidate, margins 0.4/0.5/0.6, a 16-phrase v6
  batch, and v3 data with the rule). Only margin 0.4 kept CV coverage within 5 points of v3.
- **Fresh v6 result (v3 → candidate):**
  - top choice 32 → 36 of 47
  - tricky lines safe 15 → 18 of 19
  - wrong pre-fills 3 → 3
  - unsupported pre-filled as supported 3 → 2
  - coverage 53% → 53%
- **Older sets:** wrong pre-fills went to 0 on all five, but coverage fell 5.6–5.7 points on two of them.
- **Gate:** failed on one newly risky outcome ("the plastic wrap from a case of water" → "Something
  else") and on coverage. v3 stays.

## v5 attempt (2026-11-09): not shipped, v3 kept

Summary: [`v5_report.md`](v5_report.md). Details: [`v5_evaluation.md`](v5_evaluation.md),
[`../experiments/v5/experiment_log.md`](../experiments/v5/experiment_log.md).

- **Comparison:** six variants in grouped CV.
  - v3
  - v3 + split prompt
  - v4 config #15
  - plus split guard and spray-can question
  - plus a 40-phrase hard-negative batch
  - plus the v4 batch
- **Eligibility rule:** variants that raised wrong pre-fills or unsupported → supported errors were
  ineligible.
- **Candidate:** the best eligible one was frozen before the fresh v5 holdout was read.
- **Fresh v5 result (v3 → candidate):**
  - top choice 22 → 32 of 40
  - tricky lines safe 10 → 16 of 18
  - wrong pre-fills 1 → 1
  - unsupported pre-filled as supported 2 → 2
  - coverage 38% → 42%
- **Gate:** failed on newly risky outcomes ("an old wine cooler fridge" → electronics; two recyclable
  items pre-filled as not supported). v3 stays.

## v4 attempt (2026-11-09 overnight): not shipped, v3 kept

Summary: [`MORNING-REPORT-v4.md`](MORNING-REPORT-v4.md). Full numbers: [`v4_evaluation.md`](v4_evaluation.md)
and [`../experiments/v4/experiment_log.md`](../experiments/v4/experiment_log.md). Rerun with
`python experiments/v4/run_v4.py`.

- **What was tried:**
  - a 61-phrase synthetic batch (`experiments/v4/batch_v4.csv`, origin `synthetic_v4_targeted`)
    aimed at cooking vs. motor oil, spray cans, leaves in paper bags, coin cells, game consoles,
    typos and everyday names
  - a new "split this line" prompt for lines that name more than one item
  - extra ambiguous words (spray cans, grease)
  - Data, settings and policy were compared separately, with grouped CV over shared folds: 16
    configurations.
- **Fair-test steps:**
  - A fresh holdout, `data/holdout_v4.csv` plus `holdout_clarify_v4.csv`, was hash-locked before the
    batch was written.
  - One candidate was frozen before any holdout was read.
  - The promotion gate was fixed in advance.
- **Result:**
  - On the fresh holdout, top choice went from 38/44 to 39/44.
  - Fresh tricky inputs handled safely went from 9/16 to 14/16.
  - Two new wrong pre-fills appeared on older sets ("an old box spring" → electronics, "an old
    refrigerator" confirmed), so the gate kept v3.
- **Lesson:** the data round chose on accuracy alone and dropped the batch's unsupported examples,
  which raised wrong pre-fills.
- **The split prompt is in `model.py` and `app.py`.** It's turned off by v3's config
  (`split_multi` isn't set), so the shipped app behaves exactly as before.
- **No real volunteer data exists yet**, so none was scored or trained on.

## v3 (2026-11-09): look-alike rule, one-tap choices, more training data

### What changed

1. **A fresh test set came first.** `data/holdout_v3.csv` (88 phrases) and
   `data/holdout_clarify_v3.csv` (17 tricky inputs) were written and hash-locked *before* any
   v3 training phrase or rule existed. Same author as the training data, and written after
   seeing v2's mistakes, so it is **authored, not independent, evidence**.
   The v2 holdout is now a regression check.
2. **70 more synthetic phrases** (`origin = synthetic_starter_v3_gapfill`), for 441 in total.
   They target an audit of the v2 training data alone:
   - unfamiliar device, clothing and chemical names that drifted to "not supported" or "electronics"
   - paint chemicals vs. paint
   - paper vs. plastic bags
   - cooking oil vs. motor oil

   Every phrase passed the near-copy check against all training and test files.
3. **The look-alike rule.** Four item pairs that words often blur (`model.LOOKALIKE_PAIRS`):
   - plastic bags ↔ paper
   - laptop ↔ paper notebooks
   - paint ↔ household chemicals
   - motor oil ↔ not supported (cooking oil)

   When the model's top two guesses are one of these pairs and within the chosen margin, the
   app shows both as **one-tap buttons** instead of pre-filling. "sack" was added next to
   "bag" as an ambiguous word, after the seen regression case "a pile of sacks" started being pre-filled.
4. **How the rule was chosen.** `train.py` searched score, margin and look-alike margin together,
   using grouped cross-validation on training data only. The rule for choosing was written down
   first: keep pre-filled answers at least 95% correct, stay within 5 points of the most
   pre-fills, then make the fewest look-alike mistakes.
   - **Result:** pre-fill only if the top score is at least 0.4 *and* it leads the second guess by
     at least 0.3. Ask whenever the top two are look-alikes within 0.75.
   - **On validation:** 66.6% pre-filled, 95.2% of those correct, and 11 look-alike mistakes,
     down from 19 under the old 0.5 rule.
5. **The model settings didn't change.** Word plus character TF-IDF, logistic regression, C=10.
   No candidate beat them by the required 1 point (best 82.1% vs 81.9%).

### Results

**Fresh v3 holdout (88 phrases, locked before v3):**

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 63 (71.6%) | 69 | 63/69 | 6 |
| v1 original | 85 (96.6%) | 76 | 75/76 | 1 |
| v2 shipped before | 85 (96.6%) | 83 | 82/83 | 1 |
| v2 model + v3 rule | 85 (96.6%) | 79 | 78/79 | 1 |
| v3 model + v2 rule | 85 (96.6%) | 82 | 81/82 | 1 |
| **v3 shipped** | **85 (96.6%)** | **78** | **78/78** | **0** |

**Fresh tricky inputs (17), handled safely:** keyword 12, v1 13, v2 15, **v3 16**. The one miss:
"cooking and motor oil" (two items on one line) gets pre-filled as motor oil.

**Regression checks (seen before):**
- **Original test set:** top choice v2 80/89 → v3 82/89 (fixed 2, broke 0; p = 0.50).
  Wrong pre-fills 3 → 1.
- **v2 holdout:** 78/88 for both, 2 wrong pre-fills for both.
- **Tricky-input sets:** 15/15 and 16/17, the same as v2.

### What improved, and why (honest version)

- **More training data alone:** no change on the fresh holdout. Every version scores 85/88, which
  suggests this holdout is easier than v2's. On the seen test set it fixed 2 and broke 0. That isn't
  statistically conclusive, and the gap-fill was partly inspired by those failures.
- **The look-alike rule alone (v2 model + v3 rule):** fresh holdout wrong pre-fills stayed at 1.
  On the seen test set they went 3 → 2. Fresh tricky inputs went 15 → 16.
- **Both together (v3 shipped):** **0 wrong pre-fills** on the fresh holdout. The cost is more
  questions: 78 of 88 pre-filled instead of 83.
- **The decision rule**, written before the run, said **ship v3**.

### Still failing

- **Mixed lines:** "cooking and motor oil" is pre-filled as motor oil.
- **"spray cans":** pre-filled as household chemicals.
- **Pre-filled wrong on seen sets:** "a bottle of used cooking oil" → motor oil, and "leaves in paper bags" → cardboard/paper.
- **Wrong top choice on the fresh holdout, but asked rather than pre-filled:**
  - "a nintendo wii u that won't turn on" → laptop
  - "watch and calculator coin cells" → not supported
  - "leftover vegetable oil from frying" → motor oil

### What this does and doesn't prove

It shows the app now asks instead of guessing more often and more precisely, with zero wrong
pre-fills on a fresh authored set. It doesn't show performance on real people's wording, and the
"more data" step had no measurable effect on fresh phrases. Volunteer phrases (Part A of
[VOLUNTEER-PROTOCOL.md](../VOLUNTEER-PROTOCOL.md)) are the next real test.

---

# Earlier: v2 report (2026-11-08)

A plain-English summary of how DropDay's item suggester was retrained and checked. The raw,
regenerated numbers are in [`evaluation.md`](evaluation.md) (`python evaluate.py`) and
[`model_selection.md`](model_selection.md) (`python train.py`).

## What the model does, and doesn't do

DropDay's model reads one line like "a dead Chromebook" and suggests a label such as `laptop`.
It never decides where anything goes. The person confirms or corrects the label, and then the
official township and county rules in `data/rules.json` decide the destination.

## What it learned from

| Version | Phrases | Where they came from |
|---|---|---|
| v1 (baseline) | 275, 25 per label | Synthetic starter phrases written for this project (`origin = synthetic_starter_v1`) |
| v2 (shipped) | 371, 31–38 per label | The same 275, plus 96 synthetic gap-fill phrases (`origin = synthetic_starter_v2_gapfill`) |

**None of the phrases come from real users or volunteers.** All of them were written by the developer with Claude.

The 96 gap-fill phrases target problems found in an audit of the **training data only**. The
audit ran grouped cross-validation on the v1 data, which scored 70.9% top-choice accuracy (one run, seed 42).

- **Confusion pairs you named:**
  - paper vs. plastic bags
  - paper notebooks vs. laptops
  - paint vs. paint thinner and other paint chemicals
  - battery types (NiMH, coin, backup/UPS, marine, smoke detector)
  - unsupported objects
- **Main audit confusions:**
  - textiles mistaken for "not supported" (9 times)
  - household chemicals mistaken for "not supported" (7 times)
  - electronics mistaken for chemicals (6 times)
  - electronics device names the model had never seen (vcr, scanner, fax)

Every new phrase was checked against all existing phrases and every evaluation file, so none is a
near-copy (text similarity under 0.8). Three drafted phrases failed that check and were dropped or reworded.

## How training and selection work

Run `python train.py`. It never reads a test file.

1. **Phrase families.** Phrases that are at least 0.7 similar (for example "car battery" and
   "a car batery") are grouped together. Each group stays on one side of every validation split,
   so the model is never checked on a near-copy of something it just trained on.
   v2 has 307 families; the largest has 13 battery phrases.
2. **Grouped cross-validation.** The training set is split 5 ways by family. Each split trains on
   4/5 and checks the held-back 1/5. This repeats with fixed seeds 42, 43 and 44.
3. **Candidate settings.** Six CPU-friendly settings were compared:

   | Candidate | Mean out-of-fold accuracy |
   |---|---|
   | v1 (word 1–2 grams + character 2–4 grams, C=10) | 77.3% |
   | C=3 (stronger regularization) | 76.7% |
   | C=30 (weaker regularization) | 77.7% |
   | character 2–5 grams | 77.7% |
   | character features at half weight | 75.3% |
   | single words only | 77.1% |

   The rule, set before running, was to keep v1 unless a candidate won by at least 1 point.
   None did, so **the v1 settings are kept**. The difference is retrained data, not a new algorithm.
4. **Pre-fill rule.** Using the same out-of-fold predictions, `train.py` picked the rule that
   pre-fills the most answers while keeping pre-filled answers at least 95% correct.
   - The result: **pre-fill only when the top score is at least 0.55.**
   - A top-two margin rule was also tested (0.1, 0.2, 0.3). It added nothing at that score, so it's off.
   - On validation, the old 0.5 rule pre-filled 64.7% of phrases, 94.3% correctly. The new rule pre-filled 59.6%, 95.6% correctly.
5. **Ambiguous words.** On top of the score rule, a line that's only "bags", "notebook" or "oil"
   (plus filler like "old" or "a box of") always asks the user. Paint and batteries still always
   ask for their type, because the type changes the destination.
6. The choice is saved to `model_config.json`. The app re-fits the model from `data/train.csv`
   at startup in under a second, with the same result every time.

**About the score:** the "model score" shown in the app is the logistic regression's top output.
It ranks guesses. It is not a calibrated chance of being right, and the app doesn't call it one.

## How it was tested

| Benchmark | Size | Status |
|---|---|---|
| `data/test.csv` | 89 | Seen before v2 was built (its failures guided the audit), so it's a **regression check**, not a blind test |
| `data/clarify_cases.csv` | 15 | Seen before v2; regression check for ambiguous and unsupported input |
| `data/holdout_v2.csv` | 88 | **Authored and hash-locked before any v2 training phrase was written or any candidate was fit** |
| `data/holdout_clarify_v2.csv` | 17 | Same lock; fresh ambiguous and unsupported inputs |

The locked holdout was written by the same author as the training data, so it is **not
independent real-world evidence**. Some of its items fall in the same confusion pairs the
gap-fill targeted, such as paper bags and paint chemicals. `tests/test_data_integrity.py`
fails if any locked file changes.

Five systems were scored on exactly the same examples:

- **keyword:** a hand-written keyword lookup
- **A:** v1 data, old rule (score ≥ 0.5)
- **B:** v1 data, plus the new safeguards
- **C:** v2 data, old rule
- **D:** v2 data, plus the new safeguards. This is what ships.

### Locked authored holdout (88 phrases)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 59 (67.0%) | 66 | 59/66 (89.4%) | 7 |
| A v1, old rule | 75 (85.2%) | 71 | 68/71 (95.8%) | 3 |
| B v1 + safeguards | 75 (85.2%) | 68 | 66/68 (97.1%) | 2 |
| C v2, old rule | 78 (88.6%) | 74 | 70/74 (94.6%) | 4 |
| **D v2 + safeguards (shipped)** | **78 (88.6%)** | **71** | **69/71 (97.2%)** | **2** |

### Seen test set, regression check (89 phrases)

| System | Top choice correct | Pre-filled | Correct when pre-filled | Wrong pre-fills |
|---|---|---|---|---|
| keyword | 66 (74.2%) | 68 | 66/68 (97.1%) | 2 |
| A v1, old rule | 80 (89.9%) | 67 | 64/67 (95.5%) | 3 |
| B v1 + safeguards | 80 (89.9%) | 62 | 60/62 (96.8%) | 2 |
| C v2, old rule | 80 (89.9%) | 72 | 68/72 (94.4%) | 4 |
| **D v2 + safeguards (shipped)** | **80 (89.9%)** | **68** | **65/68 (95.6%)** | **3** |

### Ambiguous and unsupported input (handled safely)

"Safely" means the app asked a question, asked the user to choose, or marked the item not supported.

| System | Seen set (15) | Locked set (17) |
|---|---|---|
| keyword | 14 | 12 |
| A v1, old rule | 13 | 13 |
| B v1 + safeguards | 15 | 16 |
| C v2, old rule | 13 | 12 |
| **D v2 + safeguards (shipped)** | **15** | **16** |

## What improved, and why

**Because of training (A → C, same old rule):**

- **Locked holdout:** top choice went from 75 to 78. The new model fixed 3 phrases and broke none.
  - Fixed: "a broken soundbar", "a cracked plastic kiddie pool", "paper bags from takeout".
  - An exact McNemar test gives p = 0.25, so with this few examples it is **not statistically conclusive**.
- **Seen test set:** no change (80 → 80). It fixed "old spiral notebooks from school" and broke "an empty cereal box".
- **Downside:** with the old rule alone, the retrained model pre-fills more often and makes one more wrong pre-fill (holdout 3 → 4, test 3 → 4).

**Because of the app safeguards (A → B and C → D):**

- **Ambiguous and unsupported input:** handled safely on the seen set 13 → 15 of 15. On the locked set: 13 → 16 (A → B) and 12 → 16 (C → D). "bags", "notebook", "shopping bags", "my school notebooks" and "oil" now ask.
- **Wrong pre-fills:** holdout 3 → 2 (A → B) and 4 → 2 (C → D). Seen test set 3 → 2 and 4 → 3.
- **The cost:** a few more items that the user has to pick by hand (holdout pre-fills 74 → 71 for v2).

**Shipped vs. original (A → D):**

- **Locked holdout:** top choice 75 → 78, and wrong pre-fills 3 → 2.
- **Ambiguous and unsupported input:** 13 → 15 of 15 on the seen set, and 13 → 16 of 17 on the locked set.
- **Seen test set:** the same top choice (80) and the same number of wrong pre-fills (3).

## What still fails

**Wrong answers the shipped app still pre-fills:**

- "paper bags from the grocery store" → plastic bags
- "leaves in paper bags" → cardboard/paper
- "an old comforter" → electronics
- "paint remover gel" → paint. The paint question appears, but the item is wrong.
- "a bottle of used cooking oil" → motor oil. This would put cooking oil on a trip to the county
  hazardous waste facility unless the person corrects it.
- "spray cans" → household chemicals, from the locked ambiguous set.

**Other wrong top choices (not pre-filled, so the user is asked):**

- "my dad's old dell inspiron" → electronics
- "old bills and receipts" → electronics
- "an old box spring" → electronics
- "old halloween candy" → electronics

These show the model still leans on familiar words ("old", "paint", "oil", "bags") when it
hasn't seen the main noun.

## What these numbers do and don't prove

- **They do show:**
  - The ML model beats a keyword lookup on the same phrases (holdout: 78 vs 59).
  - The retrained model didn't get worse on any benchmark's top choice.
  - The new safeguards make the app ask about ambiguous words instead of guessing.
- **They don't show:**
  - How well DropDay understands real people's wording. Every phrase here was written by one author.
  - That the 3-phrase gain from retraining is real rather than chance.
  - Anything about real-world waste. No volunteer or field test has been run yet.

[`VOLUNTEER-PROTOCOL.md`](../VOLUNTEER-PROTOCOL.md) describes how to collect real, anonymous
phrases with a person-level holdout, and how to time trip planning against the official pages.

## Reproduce

```bash
source .venv/bin/activate
```

```bash
python train.py
```

```bash
python evaluate.py
```

```bash
python -m unittest -v
```

The original model, data and report are frozen in `baseline/v1-2026-11-08/`.
