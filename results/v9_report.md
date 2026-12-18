# v9 text model: five new item types (2026-12-15)

v9 adds five labels to the item model: **bottles_cans, light_bulbs, tires, metal_appliances, propane_tank**. Its settings
and its pre-fill rule are v8's, unchanged (hybrid TF-IDF + potion-base-8M embeddings, logistic regression C=10; min score
0.8, pair margin 0.75). Only the training data changed.

## What changed in the data

| File | What |
|---|---|
| `data/holdout_v9.csv` | 62 new test phrases (the five items and look-alikes such as flower bulbs, bike tires, a microwave). Written and locked in `data/HOLDOUT_LOCK.txt` (10:21) **before** any training phrase was written. Scored once, below. |
| `data/train_v9.csv` | 219 new training phrases. 6 drafts were dropped for being too close to a holdout phrase. |
| `data/external/toronto_v9_train.csv` | The v8 Toronto rows, with "not supported" rows that are now one of the new items relabelled (60 bottles and cans, 42 metal and appliances, 14 bulbs, 3 tires, 3 propane). Made by `experiments/v9/make_data.py`; the source file is unchanged. |
| `data/train.csv` | 4 rows relabelled from not_supported ("light bulbs", "car tires", "propane tank for the grill", "empty plastic bottles"). |
| `data/label_changes_v9.csv` | Every older test or training phrase whose label is now a new item (22). Older test sets are scored only on phrases whose label didn't change. |

Kept as "not supported" on purpose: lids, cartons, tubs, foil, pans, small appliances, bike tires, drinking glasses,
microwaves, reusable and squeeze bottles. Their local policies weren't collected.

## Cross-validation on training phrases (no test file read)

5-fold grouped CV over the 660 authored rows (train.csv + train_v9.csv), Toronto rows always in training
(`python experiments/v9/score_v9.py --cv`): 588 of 660 right (89%); 438 pre-filled, 14 of them wrong (96.8% of
pre-fills right). Per new item: bottles and cans 36/41, light bulbs 24/28, tires 24/25, metal and appliances 43/56,
propane 19/24. Wrong pre-fills included "flower bulbs" and "tulip bulbs" as light bulbs and "water heater" as not
supported.

## Test results (`python experiments/v9/score_v9.py`, run once)

| Test | Lines | Right | Pre-filled | Wrong pre-fills |
|---|---:|---:|---:|---:|
| New phrases, locked first (v9) | 62 | 54 (87%) | 37 | 1 |
| Older phrase sets, unchanged labels (v8) | 387 | 346 (89%) | 256 | 4 |
| Older phrase sets, unchanged labels (v9) | 387 | 342 (88%) | 251 | 3 |
| Brisbane, unchanged labels (v8) | 210 | 199 (95%) | 134 | 3 |
| Brisbane, unchanged labels (v9) | 210 | 185 (88%) | 113 | 9 |
| Brisbane, new items (v9) | 25 | 25 (100%) | 19 | 0 |

The one wrong pre-fill on the new phrases: "chickpea tins" (bottles and cans) as not supported.

**Brisbane is not a fresh test.** v8 was already scored on it in the v8 round, and its rows were looked at when the
relabelling rules were written. v9 does worse on Brisbane's unchanged rows: 9 wrong pre-fills against v8's 3. Six of the
new ones are items v9 now calls bottles and cans or metal (glass drink bottles, glass nail polish jars, soy sauce fish
bottles, oven dishes, a non-metal bed base). Brisbane's labels say "not supported" for those because its own program
doesn't take them; in New Jersey glass drink bottles are curbside recyclables, so some of these are arguably right. They
still count as wrong here.

The older phrase sets show no drop (342 vs 346 right, 3 vs 4 wrong pre-fills).

One known regression in the development checks: "oil and vinegar bottle" now asks the user to put it on two lines
(it reads "vinegar bottle" as a separate bottle). Nothing is pre-filled wrong; it's one extra step. It is listed in
`tests/test_dev_regression.py`.

## Other changes

- `model.py`: "can" alone now asks between bottles and cans, paint and household chemicals. The keyword baseline knows
  the new items.
- The holdout was scored once. The pre-fill rule wasn't changed after seeing it. (A stricter pair margin looked slightly
  safer in training-only CV, but it would have been chosen after the test was seen, so it wasn't adopted.)

## Not done

- No user testing of the new items.
- The new items' policies come from official pages read on 2026-12-15 (`data/new_items.json`); where a town's pages
  don't answer, OneTrip uses the county's own answer or says it doesn't know.
