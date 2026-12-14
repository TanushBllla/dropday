# DropDay photo model report (2026-11-09)

**Outcome: trained (11 of 22 right on test)**

Split mode: `item+source` (train, validation and test never share a physical item or a source).
Features: `color-edge-v1` (color + edge histograms; no pretrained network).

## Usable photos

| Class | Train | Val | Test | Items | Sources |
|---|---|---|---|---|---|
| laptop | 18 | 3 | 9 | 30 | 29 |
| plastic_bags | 9 | 4 | 5 | 18 | 15 |
| cardboard_paper | 5 | 6 | 2 | 13 | 12 |
| paint | 11 | 1 | 1 | 13 | 12 |
| battery | 10 | 5 | 4 | 19 | 17 |
| spray_can | 14 | 3 | 1 | 18 | 18 |

Rejected rows: 0

## Results (test split, scored once)

- Top suggestion right: **11 of 22**. Always guessing `laptop` (most common in train): 9 of 22.
- Pre-filled (sure enough to fill the box): 14 of 22; right when pre-filled: 11 of 14. The rest show choices or ask.
- Validation balanced accuracy (used to pick C=1.0): 0.35.

| Class | Right | Test photos |
|---|---|---|
| laptop | 7 | 9 |
| plastic_bags | 3 | 5 |
| cardboard_paper | 0 | 2 |
| paint | 1 | 1 |
| battery | 0 | 4 |
| spray_can | 0 | 1 |

## Every test error

- `images/laptop/commons_3207113.jpg`: laptop → paint (0.45, unsure)
- `images/laptop/commons_196834581.jpg`: laptop → spray_can (0.90, spray_can)
- `images/plastic_bags/commons_15436176.jpg`: plastic_bags → spray_can (0.79, spray_can)
- `images/plastic_bags/commons_127820957.jpg`: plastic_bags → spray_can (0.83, spray_can)
- `images/cardboard_paper/commons_103392234.jpg`: cardboard_paper → plastic_bags (0.95, sure)
- `images/cardboard_paper/commons_161592774.jpg`: cardboard_paper → plastic_bags (0.61, sure)
- `images/battery/commons_161517544.jpg`: battery → laptop (0.70, sure)
- `images/battery/commons_84934720.jpg`: battery → paint (0.50, unsure)
- `images/battery/commons_192093027.jpg`: battery → spray_can (0.94, spray_can)
- `images/battery/commons_164586523.jpg`: battery → spray_can (0.91, spray_can)
- `images/spray_can/commons_10863972.jpg`: spray_can → laptop (0.30, unsure)

These numbers come from the photos in the manifest only. They don't show how it does on other people's phones, rooms or items until those are tested.
