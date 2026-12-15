# Several items in one photo (2026-12-15)

`detect.py` adds an open-vocabulary object detector, OWLv2 (`google/owlv2-base-patch16-ensemble`, Apache 2.0, used
as published, not trained by OneTrip). It looks for 48 phrases ("a paint can", "a car tire", "a light bulb",
and things OneTrip doesn't cover, such as "a chair", so those don't get called the nearest covered item). Each kind of
item it finds becomes its own row, which the person confirms. The existing 7-class photo model (MobileNetV3 Small +
logistic regression) double-checks each part of the photo that shows one of its 7 kinds.

## The rule (chosen on the test below, so the numbers are optimistic)

- A row needs a detector score of at least 0.30, and at least 0.4 of the strongest item's score.
- Overlapping boxes are one thing: a box mostly inside a stronger one (a laptop's screen) or wrapped around it is dropped.
- **Several kinds found:** one row each. One of the 7 classifier kinds is pre-filled only if the classifier, run on
  just that part of the photo, agrees. Any other kind (bottles and cans, light bulbs, tires, metal, propane,
  electronics, motor oil, chemicals, yard waste) is offered as a one-tap choice and never pre-filled. In an earlier
  version that pre-filled when the detector scored at least 0.6, it called paint cans scrap metal or motor oil
  (14 of 27 such pre-fills were wrong).
- **One kind or none:** the classifier's answer for the whole photo, as before, but pre-filled only if the detector
  agrees (or the detector found nothing and the classifier scored at least 0.9). If the classifier isn't sure and the
  detector sees a kind the classifier can't know, that kind is offered.
- A spray can is never pre-filled.
- Without the detector model or the `transformers` package, a photo gives one row from the classifier, as before.

## Test

Pictures made from photos the classifier never trained on (its test split, by item) plus photos from two Kaggle sets
for kinds it doesn't know (glass and metal from the corrected garbage-classification set; light bulbs and e-waste
from the "wastes" set). 100 single-item pictures (10 per kind) and 120 collages of 2–4 photos on a plain background
(345 items). Script: the scratch files `collage.py` (run once, saving every model output) and `replay.py` (runs the
saved outputs through the real `detect.suggest`). Tires, metal, propane and motor oil had no test photos.

"Offered" means some row pre-filled the item or showed it as a one-tap choice. "Wrong" means a pre-filled item
that isn't one of the photos' labels; a few are real things in the background (one collage photo has a tire under a
laptop), so "wrong" is slightly overstated.

| Pictures | Rule | Items offered | Rows | Rows matching nothing | Pre-filled | Wrong pre-fills |
|---|---|---:|---:|---:|---:|---:|
| 100 single items | old (classifier only) | 62/100 | 100 | 38 | 66 | 14 |
| 100 single items | new | 82/100 | 112 | 30 | 48 | 2 |
| 120 collages, 345 items | old (classifier only) | 69/345 | 120 | 55 | 52 | 24 |
| 120 collages, 345 items | new | 240/345 | 331 | 88 | 120 | 10 |

Items offered in the collages, by kind: laptop 33/35, spray can 34/41, cardboard or paper 20/26, clothes 23/31,
plastic bags 20/29, paint 23/33, battery 19/27, electronics 23/37, light bulbs 21/39, bottles and cans 24/47.

On single-item photos of the 7 kinds the classifier already knew (70 pictures), the old rule offered 62 and
pre-filled 56 with 4 wrong; the new one offers 63 and pre-fills 48 with 2 wrong, but adds 10 more rows to remove.

## What this doesn't show

- **Collages are not real photos of a pile.** Items in a real pile overlap, sit at odd angles and share lighting.
  This hasn't been tried on real multi-item phone photos.
- The thresholds were picked by looking at these same pictures, so expect lower numbers on new ones.
- About one row in four matches nothing in the picture. The app says so and asks the person to remove those.
- It is slow on a laptop CPU: about 2–3 seconds per photo.
