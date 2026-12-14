# DropDay photo suggestions: status and how to collect photos

## Status (2026-11-09)

- **The photo path is in the app.** Under step 1, *Take a photo / Upload a photo* adds one item row
  per photo. You confirm or correct the item, answer any questions, and the town's official rules make
  the trip. This works end to end today, in Chesterfield and Old Bridge.
- **Two local pilots are trained.** The photo manifest has 111 visually reviewed Wikimedia Commons
  photos, with an item label, creator, and license on each row. The color and edge baseline got 11 of
  22 test photos right. The MobileNet pilot got 18 of 22 on the same split, with 14 correct pre-fills
  out of 14. This is an exploratory comparison. The app still uses manual selection for photos while
  we collect an independent phone-photo test. See [baseline results](results/photo_commons_pilot.md)
  and [MobileNet results](results/photo_mobilenet_pilot.md).
  - Re-checked on 2026-11-09 from the saved model files: both scores reproduce.
  - The 22 test photos include only 1 paint can and 1 spray can.
  - The reference-photo exclusion can't be confirmed by fingerprint until copies of the 10 reference
    photos are in `photos/reference/`.
- **Suggestions stay off until a model passes the phone-photo test.**
  - The app only uses a photo model named in `models/photo_enabled.json`, with a matching file
    fingerprint. Training never writes that file.
  - The pass rules and both frozen model fingerprints were written before any phone photo existed:
    [results/phone_batch_gate.md](results/phone_batch_gate.md).
  - The request for the two people is [volunteer/phone-photo-request.md](volunteer/phone-photo-request.md).
- **MobileNet needs PyTorch.** It's installed in the project's `.venv` (torch 2.15.0, torchvision
  0.29.2, about 640 MB, added 2026-11-09). After installing, the saved pilot scored 18/22 again,
  without Codex's temporary folder. It's an optional extra: `pip install -r requirements-photo.txt`.
  The app itself still needs only `requirements.txt`.
- **The training script is ready.** `python train_photos.py` refuses to train until there's enough
  data, and writes [results/photo_report.md](results/photo_report.md) either way.
- **The tests only use generated shapes.** They check that splitting, exclusion, training, reporting
  and the app wiring work. They don't measure real-photo accuracy, and no model from them is kept.

## What the photo can and can't do

- It **suggests** one of six categories. Everything else stays with the person and the rules:

  | Photo class | What the app does |
  |---|---|
  | `laptop` | Suggests *Laptop or Chromebook* |
  | `plastic_bags` | Suggests *Plastic bags* |
  | `cardboard_paper` | Suggests *Cardboard or paper* |
  | `paint` | Suggests *Paint*, then always asks oil-based or latex |
  | `battery` | Suggests *Battery*, then always asks which kind |
  | `spray_can` | Never picks an item. Asks what's in it and whether it's empty |

- It only pre-fills when the top guess is clearly ahead (score ≥ 0.6 and 0.25 ahead of the next).
  Otherwise it shows one-tap choices.
- Anything can be changed with the dropdown. To describe the item in words instead, type it in step 1.
- **Privacy:** the photo is read on this computer, its location and camera data are dropped, and the
  uploaded file is deleted right after it's read. A check on 2026-11-09 found no photo left in
  Gradio's upload folder. Nothing is sent anywhere.

## Phone-photo test (batch 01): next step

**What to collect.** Two people (A and B), each with their own items:
- for each of the six classes, one item photographed from three angles;
- plus a shoe, a mug and a plastic water bottle as out-of-scope checks.

That's 21 photos each, 42 in total. Photos are numbered A01–A21 and B01–B21, and every angle of an
item shares one item ID (for example `A-battery`).

**How it runs:**
- The message to send, the shot list, and the steps for when photos arrive are in
  [volunteer/phone-photo-request.md](volunteer/phone-photo-request.md).
- `experiments/photo/score_phone_batch.py` does three things:
  - `prepare`: converts HEIC, applies rotation, removes location data, and numbers the files;
  - `lock`: refuses `unsure` labels and any photo that's also a training or reference photo;
  - `score`: runs once, with the pre-set rules.
- The batch is a test only. It isn't used for training until after it's scored.
- Paint type, battery type, and a spray can's contents and empty status stay questions for the person.

## Minimum for a training run

The script won't train until **every** class has:
- at least **12 usable photos**;
- at least **3 different physical items** (three different laptops, not one laptop photographed 12 times);
- photos from at least **3 different sources** (people or phones), so train, validation and test each
  get their own source.

**That minimum only proves the pipeline runs.** For a test result worth quoting, aim for about
**8 items per class × 4–5 photos each, from 4+ people**. That's about 200 photos across the six classes.

## How to take the photos

1. **One item per photo**, filling most of the frame.
2. **Vary everything else:**
   - background: floor, table, counter, garage shelf;
   - lighting: daylight, lamp, dim;
   - angle and distance;
   - the item in a hand is fine.
3. **Different physical items:** several brands of paint cans, different battery types, crumpled and
   flat bags, closed and open laptops.
4. **Nothing personal in the frame:** no faces, mail or addresses, name labels, license plates,
   receipts, or prescription labels. Laptop screens off.
5. **Save the photos** in `photos/images/` (this folder isn't uploaded to GitHub).

## Permission (required for every photo)

Each row in the manifest needs a `permission` and a `permission_note`. Rows without them are rejected.

| `permission` | When | `permission_note` example |
|---|---|---|
| `own_photo` | You took it of your own household's items | `Taken by me, 2026-11-12` |
| `consented` | Someone else took it and agreed | `P05 agreed verbally on 2026-11-14 to use for training; items only` |
| `cc0`, `public_domain`, `cc_by`, `cc_by_sa` | Openly licensed images | `CC BY 4.0, Jane Doe, https://commons.wikimedia.org/wiki/File:...` |

**What to say when asking someone:** "Can I use your photos of these items to train DropDay's photo
suggestions? Only the items, no people. They stay on my computer. You can say no, or ask me to delete
them later." If they're under 18, follow your school's rules.

**Don't use:**
- images from search results;
- stock-photo sites;
- datasets whose license you can't confirm for each image.

## The volunteer reference photos stay out

**These are the 10 numbered photos shown to Part A volunteers.**
- Put copies in `photos/reference/`.
- The script compares every training photo's file fingerprint against that folder, so a renamed copy is still rejected.
- Photos from a source with "reference" in its name are rejected too.

## The manifest

Copy `photos/manifest_template.csv` to `photos/manifest.csv` and add one row per photo:

| Column | Example |
|---|---|
| `file` | `images/paint_03_b.jpg` (relative to `photos/`) |
| `label` | one of the six classes above |
| `item_id` | `paint_03` (the same for every photo of that physical item) |
| `source` | `phone_A`, `P05_phone`, `wikimedia` (who or which camera) |
| `permission`, `permission_note` | see above |
| `camera`, `lighting`, `background`, `notes` | optional, helps explain errors |

## Train and check

```bash
python train_photos.py
```

**How the script splits and trains:**
- Photos are split so **train, validation and test never share a physical item or a source**.
  `--group item` relaxes the source rule if you can't reach 3 sources yet, and the report says so.
- The setting is chosen on validation only. Test is scored once.

**The report lists:**
- image counts per class and split;
- the test score against always guessing the most common class;
- how often it was sure enough to pre-fill, and how often that pre-fill was right;
- **every test error**.

**Training doesn't turn suggestions on.** The app ignores `models/photo_model.joblib` until a model
passes the phone-photo test and you approve writing `models/photo_enabled.json`.

## Transfer learning experiment

The current features are simple color and edge histograms, which needed no new install. They will
probably confuse similar-looking items, such as a laptop and a dark cardboard box. A pretrained image
network, fine-tuned on your photos, is usually much better with little data. It would need:
- installing PyTorch (several hundred MB);
- downloading pretrained weights once.

The pilot in `experiments/photo/run_mobilenet_pilot.py` uses the published MobileNetV3 Small image
features and trains a local classifier on top. It uses the same grouped split as the baseline.
Install PyTorch and Torchvision in a separate environment or package directory for this experiment.
Run the script from the DropDay folder with that environment available.

## Demo hook, with photos

1. Upload one photo of the item. Suggestions are off for now, so pick it yourself:
   - **Paint**, then answer **Oil-based**; or
   - **Battery**, then answer **Rechargeable, lithium-ion, or button cell**.
2. Show the plan in Chesterfield (08515), then in Old Bridge (08857).

Checked on 2026-11-09 with a rechargeable battery, alongside the three example text lines. Chesterfield
sent it to the county hazardous waste facility. Old Bridge sent it to the township recycling center.

Same item, two NJ towns, two different verified plans.
