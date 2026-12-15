# Volunteer protocol

Two small studies OneTrip hasn't run yet. Both use blank templates in `volunteer/`.
Don't fill in results until the sessions actually happen.

**Printable kit:** `volunteer/session-kit.pdf` (8 pages: checklist, code sheet, Part A form, Part B tasks,
official links, answer key, timing record, and CSV steps). Edit `volunteer/session-kit.html` and re-print if anything changes.

- **Part A** collects real, anonymous descriptions so the model can learn from real wording, and be tested on people it never learned from.
- **Part B** times how long it takes to plan a correct trip with OneTrip vs. the official pages.
  This is the evidence for the 35-point "impact on the waste problem" criterion.

## Ground rules for both parts

- Volunteers are 13 or older. If they're under 18, follow your school's rules for permission.
- **Record a participant code only** (P01, P02, …). Never write down names, emails, phone numbers or home addresses.
- Read this before starting: *"I'm testing a school project about getting rid of household items
  the right way. I'll only write down a code, not your name. You can skip anything or stop at any time."*
- Keep the filled-in CSVs on your computer. Don't post them.

## Part A: collect anonymous phrases (with a person-level holdout)

**Goal:** about 10 descriptions each from 10–20 people.

1. **Decide each person's group before you meet them.** Odd codes (P01, P03, …) go to `train`,
   and even codes (P02, P04, …) go to `holdout`. Write the group in the `split` column. Every
   phrase from a holdout person stays out of training, forever.
2. **Show an item, don't name it.** Use real items or photos: a laptop, a plastic grocery bag,
   a paper bag, a paint can, a battery, an antifreeze jug, a spray bottle of weed killer, a shirt,
   leaves, a cardboard box, a mattress, and so on. Ask: *"If you were getting rid of this, how would
   you type it?"* If you said the item's name, people would copy your wording.
3. **Write down exactly what they type**, typos included, in `volunteer/phrases_template.csv`
   (save a copy as `volunteer/phrases_YYYY-MM-DD.csv`):

   | Column | What to write |
   |---|---|
   | `participant_code` | P01 |
   | `split` | `train` or `holdout` (from step 1) |
   | `item_shown` | What you showed, for example "paper grocery bag" |
   | `label` | The OneTrip label for that item, for example `cardboard_paper`, decided from the item and not from their words |
   | `phrase` | Their exact words |
   | `date` | YYYY-MM-DD |
   | `notes` | Anything unusual. Leave it blank otherwise. |

4. **Lock the holdout before training.** Copy the holdout rows (columns `text,label,origin`, with
   origin `volunteer_holdout`) into `data/volunteer_holdout.csv`. Then record its fingerprint:

   ```bash
   shasum -a 256 data/volunteer_holdout.csv >> data/HOLDOUT_LOCK.txt
   ```

5. **Train.** Append the `train` rows to `data/train.csv` with origin `volunteer_train`. The shipped
   v8 model re-fits from that file every time the app starts, so there's no training command to run.
   (`train.py` only chooses v3-style models, and it refuses to overwrite v8.) Then:

   ```bash
   python evaluate.py
   ```

   `evaluate.py` automatically adds a section for `data/volunteer_holdout.csv`. That section is
   the first real-world test of the model. Report it separately from the authored numbers.

6. **Don't** edit the volunteer holdout after you've seen its results. To try again, collect a
   new group of people.

### Replies that don't fit the form (provisional)

**What happens to a reply that doesn't fit the form.** Some volunteers send one free-text list instead of one line per photo. Each such reply is:
- kept **word for word** in `volunteer/provisional_part_a.csv`, which is git-ignored;
- **left unmapped**, and kept out of training and evaluation (a test checks this).

**First reply (R01, recorded 2026-11-09):**
- It's one unnumbered list for the 10 numbered reference photos.
- It has more comma-separated parts than there are photos, so some parts may describe the same photo, or one part may combine two.
- No participant code or group is assigned yet.

**Before it can be used:**
1. Confirm which words go with which photo, with the volunteer or from your session notes. Don't guess.
2. Give it a code. Its group (train or holdout) follows from the code, as in step 1.
3. Write one row per photo in the normal phrases CSV.

These are text descriptions. They are separate from the photo dataset in [PHOTO-DATA.md](PHOTO-DATA.md), and the reference photos never go into photo training.

## Part B: time correct trip planning (OneTrip vs. official pages)

**Who:** 6–10 volunteers, ideally people who didn't take part in Part A.

**Two item lists**, so nobody solves the same list twice:

- **List A:** a dead Chromebook · plastic grocery bags · half a can of oil-based paint
- **List B:** an old car battery · a bag of old clothes · a jug of used motor oil

**Steps**

1. Half the group does List A with the official pages, then List B with OneTrip. The other half
   does List A with OneTrip, then List B with the official pages.
2. **Official pages method:** give them only the source links from README.md.
   **OneTrip method:** give them the running app.
3. Ask them to write down, for each item, where to take it, plus one day and time when every stop on their list is open.
4. Time each attempt from "go" until they say "done". Stop at 10 minutes.
5. Score with the answer key below. Record each attempt in `volunteer/timing_template.csv` (save a dated copy).

**Answer key** (from `data/rules.json`, checked 2026-11-08; re-check before testing):

| List | Item | Correct place |
|---|---|---|
| A | dead Chromebook | Chesterfield Township Recycling Drop-off Site, 300 Bordentown-Chesterfield Rd |
| A | plastic grocery bags | Chesterfield Township Recycling Drop-off Site |
| A | oil-based paint | Burlington County Household Hazardous Waste Facility, 22000 Burlington-Columbus Rd, Florence |
| B | car battery | Chesterfield Township Recycling Drop-off Site (the county facility also accepts it) |
| B | old clothes | Chesterfield Township Recycling Drop-off Site |
| B | used motor oil | Burlington County Household Hazardous Waste Facility |

A correct shared time for both lists: Tue or Thu 7:30 AM–3:00 PM, or Sat 8:00 AM–12:00 PM (regular hours).

**What to report:** for each method, the median time, the total places right (out of 3 per person),
and how many people got a correct shared time. Report what you measured and nothing more.
This test shows whether OneTrip helps people plan a correct trip. It doesn't show that anyone
recycled more or that less waste went to landfill. Measuring that would take a follow-up.

**Results** (blank until the test is run):

| Method | People | Median time | Places right (total) | Shared time right |
|---|---|---|---|---|
| Official pages | | | | |
| OneTrip | | | | |
