# OneTrip

OneTrip turns a messy list of household items into one drop-off trip, planned from official local policies.
You enter a town or ZIP code (a street address is optional and stays in your browser) and type items in your own words
("a dead Chromebook"). A small machine-learning model suggests what each one is, and you confirm
or correct it. Then OneTrip uses official town, county and state policies to group your items by facility.
For each stop it shows the visit time, what to bring, eligibility, the address with a directions
link, and its sources.

**Coverage (as of 2026-12-16): all 50 states, two levels.**

| Level | Where | What you get |
|---|---|---|
| **Local plan** | 12,143 of 35,537 towns and county areas in 29 states | Real drop-off sites from the town's or county's own official pages: addresses, hours, closures, what each site takes, and a visit-day check |
| **Statewide guidance** | Every other place in all 50 states | The state's official programs (hazardous waste, electronics, paint, batteries, used oil) and where to look up the nearest site. Nothing becomes a trip stop: a site open to every resident of the state is named, but the item stays in "Needs checking" because it may be far away |

Local plans by state (share of the state's towns or county areas with a local plan):

| Coverage | States |
|---|---|
| 100% | Delaware, Rhode Island, South Carolina |
| 90–99% | Hawaii 98%, Ohio 96%, Indiana 96%, Vermont 96%, New Jersey 95% |
| 80–89% | Pennsylvania 89%, Massachusetts 89%, Connecticut 89%, Nevada 89%, Tennessee 88%, Florida 85%, Maryland 84%, New Hampshire 81%, Virginia 81%, North Carolina 80% |
| 60–79% | Washington 75%, California 74%, Maine 71%, Kentucky 71%, West Virginia 63% |
| Under 60% | Arizona 57%, Arkansas 50%, Mississippi 41%, New York 41%, Louisiana 38%, Alabama 20% |

The other 21 states (Alaska, Colorado, Georgia, Idaho, Illinois, Iowa, Kansas, Michigan, Minnesota, Missouri,
Montana, Nebraska, New Mexico, North Dakota, Oklahoma, Oregon, South Dakota, Texas, Utah, Wisconsin, Wyoming)
have statewide guidance only. A place falls back to statewide guidance when its own official pages blocked
automated reading or had no waste page; OneTrip never fills that gap with a guess. Outside New Jersey and New
England, places are Census county subdivisions planned from their county's official pages, not the town's own
curbside rules.

**How the facts were gathered.** One agent read each town's, county's or state's official pages and wrote down
only what they said, with links and dates. A second agent re-opened every source and corrected or removed
anything it couldn't confirm. In New Jersey, New England, Hawaii, Maryland, Delaware, South Carolina and West
Virginia, a third pass re-read every planned stop. Indiana, Kentucky, Tennessee, Maine, Virginia and the states
added on Dec 16 haven't had that third pass yet. Culpeper County, Virginia was left out because one of its checks
was flagged; it gets statewide guidance.

**New Jersey in detail (as of 2026-12-15):**

| Level | Where | What you get |
|---|---|---|
| **Verified town** | 534 of New Jersey's 565 towns, in all 21 counties: every town in Atlantic, Cumberland, Gloucester, Hunterdon, Monmouth, Ocean, Passaic, Salem and Sussex counties, and most towns in the other 12 | A full trip: every item, town and county stops, hours, closures, visit-day check |
| **County level only** | 5 Burlington County towns (Beverly, Edgewater Park, New Hanover, Southampton, Washington) | A trip for the **hazardous waste items** the county's year-round site lists as accepted, with hours, published closures and a visit-day check. Everything else goes to "Needs checking" |
| **Directory only** | 26 towns whose own websites blocked automated reading (listed under "The other 17 counties" below) | Official links (NJDEP Recycle Coach, county coordinator), plus the county's hazardous waste program, marked "County level only". Where the county has posted no upcoming date it says "No upcoming dates posted yet" and gives no date, time or place |

A town is never shown as verified unless its own rules file exists. County-level trips are built by
`county_plan.py` from `data/nj/county_hhw.json` with the same planner as the verified towns. An item
reaches a county stop only when the county's page lists it as accepted at that site; items the page
refuses, doesn't mention, or takes only at one-day events stay out of the trip. Monmouth's hazardous
waste site ("all Major Holidays") and Ocean's centers don't list their holiday dates, so near a holiday the
plan says to call instead of promising "open".

The app opens in **light mode** (it adds `?__theme=light`); use `?__theme=dark` for dark mode.

**County layer (all 21 counties re-read 2026-12-14).** `data/nj/county_hhw.json` has what each of
the 21 counties' official hazardous waste pages said, read by one agent per region and checked
again by a second agent that re-opened every source and dropped anything it couldn't confirm.
- **Confirmed (7)** (`places.county_confirmed`: an accepted-items list and a place with a time still
  ahead): Burlington, Monmouth, Ocean and Sussex (year-round sites, planned as trips), Morris
  (appointment only), Atlantic (ACUA, six 2027 dates from Apr 3) and Camden (six 2027 dates from Mar 20).
- **Waiting (14)** (`places.county_waiting`): Bergen, Cape May, Cumberland, Essex, Gloucester, Hudson, Hunterdon, Mercer, Middlesex, Passaic, Salem, Somerset, Union and Warren. Their 2026 events are over and no 2027 date was
  posted on Dec 14, 2026. Towns there see the county's program, rules and sources with "No upcoming
  dates posted yet. Check back in January." (in December; later months say to check the county's
  page). No date, time or place is shown until the county posts one.
- Passaic, Somerset and Middlesex blocked automated reading on Dec 14, so their records keep their
  November checks. Passaic and Mercer have no item list, so their item lines are left out.

An item a county's page doesn't mention is shown as "doesn't say", never as accepted. A dated county
moves to waiting by itself after its last date (Camden after Oct 16, 2027). Re-check the county pages
in January 2027, when most post new schedules.

> **Same pile of stuff. Two NJ towns. Two different plans.** On Sat, Dec 19, the example list is
> 2 stops and 4 of 4 items placed in Chesterfield, and 2 stops but only 2 of 4 in Toms River, where
> OneTrip won't guess where plastic bags go. See [DEMO.md](DEMO.md).

Built for Arbiter Hacks V1, Theme Track: Rethinking Waste.

**The waste problem (draft Theme Track paragraph).** In Chesterfield, a "simple" cleanout is
split across two places with different rules and hours. The township drop-off site takes
electronics, plastic bags and textiles. The county hazardous waste facility in Florence takes
oil-based paint, motor oil and chemicals. When people can't quickly work out where something
goes, it ends up in the trash or the wrong recycling cart. Plastic bags in a cart, for example,
mean the cart isn't collected. OneTrip's goal is to get more items to the right place in one
trip. Success is measured by how often people pick the correct facility and a correct shared
opening time, and how long that takes, compared with using the official pages alone.
See [VOLUNTEER-PROTOCOL.md](VOLUNTEER-PROTOCOL.md). It has not been run yet.
For context: Chesterfield recycled 1,035,750 pounds of paper, cardboard, bottles and cans in 2025
(Chesterfield 2026-27 Recycling Brochure). Submission notes are in [SUBMISSION.md](SUBMISSION.md).

---

## Run it on your Mac

You need **Python 3.10 or newer**. The `python3` that ships with macOS is 3.9, which is too old for Gradio.

1. Open **Terminal** and check for a newer Python:

   ```bash
   python3.12 --version
   ```

   If that says "command not found", install it with [Homebrew](https://brew.sh):

   ```bash
   brew install python@3.12
   ```

2. Go to this folder:

   ```bash
   cd ~/Documents/Codex/2026-10-31/gic-x20/outputs/OneTrip
   ```

3. Create a virtual environment (a private Python just for this project) and turn it on:

   ```bash
   python3.12 -m venv .venv
   ```

   ```bash
   source .venv/bin/activate
   ```

4. Install the two libraries OneTrip uses:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the app:

   ```bash
   python app.py
   ```

   Open **http://127.0.0.1:7860** in your browser. Press `Ctrl+C` in Terminal to stop it.

Next time, you only need steps 2, `source .venv/bin/activate`, and 5.

**Use your phone's camera (optional).** Start the app with `python app.py --phone` instead. In step 2, the
photo box gets a QR-code button next to Upload and Camera. Click it, scan the QR code with your phone, and each
photo you take appears on the computer as a new item a second or two later.
- `--phone` asks Gradio for a free, temporary public link (`https://...gradio.live`, valid 72 hours, only while
  the app runs), so the phone can be on Wi-Fi or cellular data. Anyone with that link could open the page; photos
  also need the QR code's pairing code, which expires after 30 minutes. The first time, Gradio downloads its small
  tunnel program (about 10 MB).
- If Gradio can't make a link, the QR code uses this computer's Wi-Fi address instead, and the phone must be on
  the same Wi-Fi. The panel says which one you're getting.
- A phone photo waits in the computer's memory until the page picks it up, and is never saved to disk.

### Try it

The page has four steps: where you are, what you have, check each item, pick a day and get your plan.
The town box starts on **Chesterfield Township**.

1. Press **Load the two-town example**. It fills in "a dead Chromebook / the plastic bags my groceries
   came in / half a can of paint", suggests each item, and sets the visit day to Old Bridge's next
   published paint day (none is posted after Dec 12, 2026, so for now it leaves the day open). Each item gets a tag: **Matched**, **Needs one detail**, **Needs clarification**
   or **Not covered yet**. The line above the rows counts how many are ready.
2. Press **Make my trip plan** right away. OneTrip says "Almost there" and lists what's missing.
   **Answer it** takes you to the row. Pick **Oil-based** and the plan appears.
3. The green sign at the top shows the town, the day, the number of stops and how many items are
   placed. Each stop then shows the visit time, tick boxes for what to bring, the rules for that stop,
   the address with directions, and its official sources (folded until you open them).
4. Press **Compare with Old Bridge Township** under the plan. The same items and answers are shown
   under both towns' rules, side by side. **Show Old Bridge Township's full plan** switches town.
5. In step 3, type `bags` in **Add another item** and press Enter. OneTrip doesn't guess: it shows
   one-tap buttons ("Plastic bags" / "Cardboard or paper"), because those go to different places.
   **Remove this item** takes a row off. The plan updates after either change.
6. **Download trip checklist** saves a plain-text version for the drop-off site.
7. Change the **Visit day** in step 4 (for example a normal Saturday, then a Saturday when the
   township site has a published closure). Same items, two days, two different plans.
8. In the town box, start typing a town and pick it from the list, or type a ZIP code and press Enter.
   Try **08060** (a ZIP split across towns) or **Lawrence** (two towns share the name) to see OneTrip
   ask which one you mean, and **08619** (Hamilton, Mercer County, whose website blocked research) for a *Directory only* town.

You can also skip typing: press **Pick items from a list instead** and choose each item yourself.
Pressing **Suggest items** again starts the list over, so use **Add another item** to keep your answers.

## Train, evaluate and test

```bash
python train.py
```

```bash
python evaluate.py
```

```bash
python -m unittest -v
```

With the app running in another Terminal tab, this checks the page itself in headless Chrome
(it needs Google Chrome installed):

```bash
python scripts/check_ui_flow.py /tmp/dropday-shots mobile light
```

- **`train.py`** compares candidate model settings and picks the "when to pre-fill" rule, using
  grouped cross-validation on `data/train.csv` only. It saves the choice to `model_config.json`
  and a report to `results/model_selection.md`. It takes about 10 seconds.
- **`evaluate.py`** scores the keyword baseline, the original model and the new model on the same
  test files. It shows separately what training and the app safeguards each changed, and applies
  a ship-or-revert rule written before it was first run. The report goes to `results/evaluation.md`.
- **`results/MODEL_REPORT.md`** is the plain-English version: what the model learned from, what
  improved, what still fails, and what the numbers do and don't prove.
- **`scripts/check_ui_flow.py`** runs the whole journey in a real browser at phone or desktop width,
  in light or dark mode: empty input, suggestions, answering, removing and adding rows, the visit day,
  the two-town comparison, a directory-only town, keyboard focus and screen-reader announcements.
  It saves a screenshot at each stage and exits with an error if any check fails.

The app itself re-fits the model from `data/train.csv` with the settings in `model_config.json`
when it starts. That takes under a second and gives the same model every time.

---

## How it works

| File | Job |
|---|---|
| `model.py` | The text classifier, the "ask instead of guess" checks, and the keyword baseline. It **only** says what an item is. |
| `rules.py` | Looks up verified rules for **confirmed** items, checks a visit day, picks the fewest stops, finds shared opening windows. |
| `places.py` | Finds a New Jersey town from a town name or ZIP code, and asks when it's ambiguous. No street addresses. |
| `app.py` | The Gradio page: town → items → check each item → visit day and trip plan, plus the two-town comparison. |
| `assets/dropday-mark.svg` | The small sign icon shown in the browser tab. |
| `train.py` | Chooses model settings and the pre-fill rule with grouped cross-validation. |
| `evaluate.py` | Reproducible comparison on fixed benchmarks. |
| `model_config.json` | The shipped model's settings and pre-fill rule: v8 since 2026-11-21 (copied from `experiments/v8/candidate/`). |
| `data/rules.json`, `data/rules_old_bridge.json`, `data/rules_sayreville.json`, `data/burlington/*.json` | One rules file per verified town: every facility, hour, closure, event date and rule, with its official source link and last-checked date. The Burlington files are built by `scripts/build_burlington_rules.py` from `data/burlington/towns.json` (see "Burlington County towns" below). |
| `data/nj/county_hhw.json` | What each county's official household hazardous waste page said (all 21 re-read 2026-12-14; Passaic, Somerset and Middlesex kept their November checks). Confirmed counties show dates; the rest show "No upcoming dates posted yet". County level only. |
| `data/nj/` | `towns.csv` and `zip_towns.csv` (565 NJ towns, 598 ZIP areas, from Census 2020 files) and `statewide.json` (all 21 counties' official directory links, and which towns are verified). |
| `scripts/build_nj_lookup.py` | Rebuilds `towns.csv` and `zip_towns.csv` from the Census files. |
| `scripts/check_ui_flow.py` | Browser check of the whole page (see above). `scripts/check_ui_motion.py` is the older motion-only check. |
| `scripts/capture_demo_fallback.py` | Retakes the dated demo pictures for Sat, Dec 12. It saves nothing unless the page shows the demo's numbers. `scripts/headless.py` is the small Chrome driver it uses. |
| `data/train.csv` | 441 labeled synthetic starter phrases (the `origin` column says which batch: v1, v2 or v3). |
| `data/holdout_v3.csv`, `data/holdout_clarify_v3.csv` | The current fresh test set, hash-locked before v3 training. |
| `data/holdout_v2.csv`, `data/test.csv` and the clarify files | Earlier test sets. Kept unchanged and now used as regression checks. |
| `baseline/v1-2026-11-08/`, `baseline/v2-2026-11-08/`, `baseline/v3-2026-11-09/` | Frozen copies of earlier versions, for fair comparison and rollback (v3 was shipped until 2026-11-21). |
| `experiments/v4/` | The v4 overnight experiment: staged batch, dev clarify lines, `run_v4.py`, per-configuration checkpoints, logs and the frozen (unshipped) candidate. |
| `SUBMISSION.md` | Arbiter rules checklist, a draft Devpost write-up, and notes on past winners. |
| `tests/` | `unittest` tests for the model, rules, opening windows, app flow and locked files. |
| `VOLUNTEER-PROTOCOL.md`, `volunteer/` | How to collect real phrases and time trip planning, plus blank templates. |
| `docs/screenshots/` | Before and after screenshots. `ui-2026-11-11/` is the current look (phone and desktop, light and dark). `county-2026-11-21/` and `county-2026-11-22/` show the county block. `demo-fallback-2026-11-22/` is the dated set to show if you record after Dec 12. `v4-checklist/` has the trip-checklist pass; `v5-two-towns/` has the second town, the town pickers and a directory-only page. |
| `docs/NJ-EXPANSION-SCOPE.md` | Research and scope for New Jersey expansion: all-21-county fallback audit, Middlesex vs. Mercer, demo towns. |

**The model.** A scikit-learn pipeline: TF-IDF features (word 1–2 grams plus character 2–4 grams,
so typos like "chromebok" still match) feeding logistic regression (C=10). It outputs one of 16 labels:

laptop · electronics · plastic_bags · paint · battery · motor_oil · household_chemicals ·
textiles · yard_waste · cardboard_paper · bottles_cans · light_bulbs · tires · metal_appliances ·
propane_tank · not_supported

The last five item types were added on 2026-12-15 (v9, [results/v9_report.md](results/v9_report.md)).
Their policies come from each town's own pages, read that day and re-checked against the quotes
([data/new_items.json](data/new_items.json), built into every town by
[scripts/new_items.py](scripts/new_items.py)). Where a town's pages don't answer, OneTrip uses the
county's own answer if its pages say residents may bring the item, and otherwise says it doesn't know.

The item list also has **Aerosol or spray can** (added 2026-11-09 from official pages). The model
can't suggest it yet, because it has no training phrases for it, but anyone can pick it from the list,
and a spray-can photo offers it.

**When OneTrip asks instead of guessing,** it leaves the answer blank and shows **one-tap
buttons** with the likely answers:

- **Low score:** the top score is below 0.4.
- **Close call:** the top guess leads the second by less than 0.3.
- **Look-alikes:** the top two guesses are a look-alike pair within 0.75. The pairs are plastic
  bags ↔ paper, laptop ↔ paper notebooks, paint ↔ paint chemicals, and motor oil ↔ cooking oil
  (not supported).
- **Ambiguous words:** a line that's only an ambiguous word (**bags**, **sacks**, **notebook**, **oil**).

Paint and batteries always ask for their type. Anything marked "Something else" or still unclear
is listed under **Needs checking**, never in the trip.

The cutoffs came from validation on the training data, never from a test set. The app shows a
"model score", which ranks the model's guesses. It is **not** the chance that a guess is right.

**Finding the town.** `places.py` matches a town name ("old bridge", "Chesterfield Twp") or a
5-digit ZIP code. A ZIP picks one town only when that town holds at least 95% of the ZIP area's land;
otherwise OneTrip lists the towns (largest share first) and asks. Repeated names like "Lawrence" ask
for the county. The app always shows which town it picked.

**The rules.** After you confirm an item, `rules.py` looks it up in the chosen town's rules file. Each rule
is one of four kinds:

- `facility`: add it to a stop.
- `home`: no trip needed, for example alkaline batteries in the trash or cardboard in the curbside cart.
- `verify`: the official sources are unclear, so OneTrip tells you who to call.
- `none`: not supported, so OneTrip shows the county recycling contact.

**Opening windows.** For two or more stops, OneTrip intersects their regular weekly hours.
If the stops never overlap, it says so and lists each stop's hours separately.

**Visit days and dated events.** With a visit day picked, OneTrip checks each stop's published hours,
closures and holidays, plus dated rules: one-day county events (Middlesex's Nov 15 drop-off day) and
items taken only on set days (Old Bridge paint on the 2nd Saturday). When an item has more than one
verified place, it picks the combination with the fewest stops open that day. Past events and
holidays with no published hours are never shown as confirmed.

## Shipped model: v9 (since 2026-12-15)

**v9** is v8 with the same settings and pre-fill rule, retrained with five more item types: 219 more phrases
written for the project and Toronto rows relabelled where they're now one of the new items
([results/v9_report.md](results/v9_report.md)). On 62 new test phrases locked before training it got 54 right and
pre-filled 1 wrong. On the older test phrases it matched v8 (342 vs 346 of 387 right, 3 vs 4 wrong pre-fills), but on
the Brisbane list it pre-filled 9 wrong against v8's 3, mostly glass bottles and oven dishes it now calls bottles
and cans or metal. The table below compares v3 and v8.

v8 (2026-11-21 to 2026-12-15) used the same TF-IDF features plus small pretrained word embeddings
(potion-base-8M, MIT license, about 30 MB, downloaded on first run), trained on OneTrip's 441 phrases and
1,809 labeled item names from Toronto's public Waste Wizard list. It asks more often: look-alike items
(a battery vs. the device it came from), lines naming several items, and spray cans that don't say what's
inside all get one-tap choices.

| | v3 | v8 |
|---|---|---|
| 239 Brisbane item names (scored once, never trained on): top choice right | 58% | 95% |
| Brisbane: wrong pre-fills | 22 | 3 |
| My older phrase sets (396): top choice right | 337 | 354 |
| My older phrase sets: wrong pre-fills | 9 | 4 |

**It shipped although it failed two of my pre-set checks**, which I'm stating plainly:
- **G1:** it got 46 of the 49 covered Brisbane items right; the check needed 47.
- **G4:** it pre-fills less often (257 vs 296 of 396 lines, past the 5-point limit), and 3 lines that v3
  asked about are now wrong pre-fills: "used AAAs from the game controllers" → electronics,
  "a pill bottle full of hearing aid cells" → not supported, "a wheelbarrow of hydrangea cuttings" → not supported.

It shipped because it's far better on wording that OneTrip's author didn't write, which is what real
users type, and because the user still confirms every item before any rule is applied.
Details: [results/v8_report.md](results/v8_report.md). To go back to v3, copy
`baseline/v3-2026-11-09/model_config.json` over `model_config.json`.
Still not tested on real people's phrases.

## Earlier model results (v3, run on 2026-11-09)

All phrases are **synthetic data written for this project**. None come from real users.
Full details are in [results/MODEL_REPORT.md](results/MODEL_REPORT.md).

**On the newest holdout (88 phrases, written and hash-locked before the v3 changes):**

| | Top choice correct | Answers pre-filled | Wrong answers pre-filled |
|---|---|---|---|
| Keyword lookup | 63/88 | 69 | 6 |
| Original model (v1) | 85/88 | 76 | 1 |
| Previous app (v2) | 85/88 | 83 | 1 |
| **Current app (v3)** | **85/88** | **78** | **0** |

- **Tricky inputs** (ambiguous or unsupported, 17 fresh): handled safely 16/17. Keyword gets 12,
  the original model 13, v2 15.
- **What did the work:** the "ask when unsure" rule and the one-tap choices. The extra
  training data didn't change the top choice on fresh phrases, though it fixed 2 and broke 0 on
  the older test set (not statistically conclusive).
- **Trade-off:** the app asks a little more often (78 of 88 pre-filled instead of 83).
- **Still failing:**
  - "cooking and motor oil" on one line → pre-filled as motor oil
  - "spray cans" → pre-filled as chemicals
  - "a bottle of used cooking oil" → pre-filled as motor oil (seen set)

**v4 attempt (not shipped).** An overnight v4 run added targeted synthetic phrases and a "split
this line" prompt for mixed lines. It improved the fresh tests (39/44 vs 38/44; tricky inputs 14/16
vs 9/16) but made two new wrong pre-fills, so the pre-set gate kept v3. See
[results/MORNING-REPORT-v4.md](results/MORNING-REPORT-v4.md).

**v5 attempt (not shipped).** It added hard negatives, a split guard and a spray-can question, and
scored a new holdout once. It was much better there (32 vs 22 of 40; tricky lines 16 vs 10 of 18),
but it newly pre-filled a wine-cooler fridge as electronics, so the gate kept v3 again. See
[results/v5_report.md](results/v5_report.md).

**v6 attempt (not shipped).** It added one rule: when "not supported" and a real item score close
together, ask instead of pre-filling. It beat v3 on a new holdout (36 vs 32 of 47; tricky lines 18 vs
15 of 19) and fixed the v5 fridge case, but it pre-filled one new line as "Something else" and asked too
often on two older sets, so the gate kept v3. See [results/v6_report.md](results/v6_report.md).

**What this does and doesn't prove.** It shows the model beats keyword matching on the same
phrases, and that the app asks instead of guessing when words are ambiguous. It doesn't show
how OneTrip does with real people's wording (one author wrote every phrase), or anything about
real-world waste. The volunteer protocol is the next step for both.

## Photos (optional, still in testing)

**What it does.** In step 2, under **Or snap a photo (optional)**, a photo adds a row for each kind of item
OneTrip sees in it. You confirm or change each row, and remove any that aren't there. Typing your items works just as well.
- The trained photo model knows seven kinds of item: laptop, plastic bags, cardboard or paper, paint, battery, spray
  can, clothes or shoes. With the optional detector, a photo can also offer the other kinds (bottles and cans, bulbs,
  tires, metal, propane and more), as one-tap choices that are never filled in for you.
- You answer what a photo can't show: paint type, battery type, or whether a spray can is empty. A spray can
  is never pre-filled.
- The town's official rules still plan the trip. The photo is read on this computer and deleted right after.

**Several items in one photo** ([detect.py](detect.py), [results/photo_multi_items.md](results/photo_multi_items.md)).
A published open-vocabulary detector, OWLv2 (about 620 MB, Apache 2.0, not trained by OneTrip), finds the items; the
seven-kind model below double-checks each part of the photo it knows. On 120 test collages of 2–4 items (345 items),
it offered 240 items (the one-item-per-photo version offered 69) and filled in 120 rows, 10 of them wrong. About one
row in four matched nothing and has to be removed. Collages aren't real photos of a pile, the thresholds were picked
on those same collages, and it hasn't been tried on real multi-item phone photos. To turn it on, install
`requirements-photo.txt` and download the model once:

```bash
.venv/bin/hf download google/owlv2-base-patch16-ensemble
```

Without it, a photo gives one row, as before.

**How it works.** A pretrained image network (MobileNetV3 Small, frozen) turns the photo into features, and a
scikit-learn logistic regression trained on 9,168 reviewed photos picks the item
([experiments/photo/run_mobilenet_v2.py](experiments/photo/run_mobilenet_v2.py)). It pre-fills only when its
top score is at least 0.6 and 0.25 ahead of the next guess; otherwise it offers one-tap choices.

**How good it is, honestly.** 92.4% of 1,833 held-out photos right (balanced accuracy 89.0%), but those photos
come from the same datasets as the training photos, so that's optimistic. **It hasn't been tested on phone
photos yet.** The owner chose to turn it on before that test, and the app says so next to the photo box. The
phone-photo test still runs once photos arrive: [results/phone_batch_gate.md](results/phone_batch_gate.md).
Data sources and licenses: [PHOTO-DATA.md](PHOTO-DATA.md).

**Running it.** It needs PyTorch and torchvision: `pip install -r requirements-photo.txt` (about 640 MB). Without them the app still runs, and photos are labelled by hand. The model file stays on this
computer (`models/` is gitignored): run `python experiments/photo/run_mobilenet_v2.py` after merging photos,
and the app uses it only when `models/photo_enabled.json` names it with a matching SHA-256. Without that
file, photos still work but you label them yourself.

## Sources and what still needs checking

Chesterfield's rules were checked on **2026-11-08** against:

- [Chesterfield 2026-27 Recycling Brochure](https://www.burlingtoncountynj.gov/DocumentCenter/View/6913/Chesterfield_2026-27?bidId=): drop-off site address, hours, closures, accepted items
- [Burlington County Hazardous Waste](https://www.burlingtoncountynj.gov/346/Hazardous-Waste): facility address, hours, residency rules
- [County acceptable items PDF](https://www.burlingtoncountynj.gov/DocumentCenter/View/6825) and [Unacceptable Items](https://www.burlingtoncountynj.gov/359/Unacceptable-Items)
- [County battery guide PDF](https://www.burlingtoncountynj.gov/DocumentCenter/View/466)

Old Bridge's rules were checked on **2026-11-09** against:

- [Old Bridge Township: Recycling Center](https://www.oldbridge.com/page/recycling-center): address, hours, accepted items
- [Middlesex County: Household Hazardous Waste Drop-off Days, 2026 schedule (PDF)](https://www.middlesexcountynj.gov/home/showpublisheddocument/9531/639071131240300000): event dates, residency, prep
- [Middlesex County: 2026 Recycling and Solid Waste Guide (PDF)](https://www.middlesexcountynj.gov/home/showpublisheddocument/9707/639063985251330000): paint days, town drop-off eligibility
- [Middlesex County: Reduce, Reuse, Recycle](https://www.middlesexcountynj.gov/recycle): plastic bags and film

Town lookup and the statewide fallback (checked **2026-11-09**):
[NJDEP County Recycling Coordinators](https://dep.nj.gov/dshw/rhwm/recycoor/county-recycling-coordinators/),
[NJDEP Recycle Coach](https://dep.nj.gov/dshw/rhwm/recycle-coach/) (linked, not copied), and the
[Census 2020 ZIP area to county subdivision file](https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/).

Flagged in the app and in `data/rules.json`:

- **Latex paint (updated 2026-11-09).** On a re-read, the county PDF lists latex paint under
  "acceptable items", and says nearly empty cans can be dried and trashed. OneTrip now routes latex
  paint to the county facility and mentions the drying option.
- **Aerosol cans that aren't empty.** The county says empty cans go in the trash and that its recycling
  program doesn't take aerosol cans. Its hazardous waste list doesn't name them, so OneTrip says to call 609-499-5200.
- **County holidays.** The county page's Monday-holiday list is labeled 2024, so OneTrip shows regular hours only.
- **Township closures.** The brochure prints "Closed May 23 & 24" with no year. OneTrip repeats it as printed.
- **County PDF date.** The acceptable-items PDF file is named 2023, but its address and hours match the current page.

Flagged in `data/rules_old_bridge.json`:

- **Holiday hours.** Old Bridge publishes no holiday closures, and Middlesex says paint sites may close
  on holidays and some holiday weekends. OneTrip shows that warning on the stop.
- **Plastic bags.** No verified drop-off in Old Bridge, so they go to *Needs checking* with the town's phone number.
- **Empty aerosol cans.** The county's hazardous waste day doesn't take empty containers, and the guide doesn't
  say where empty aerosol cans go, so they go to *Needs checking*.
- **Brush and leaves (updated 2026-11-09).** Old Bridge has no residential drop-off. Leaves go curbside in paper
  bags in season, and brush is picked up by appointment, so OneTrip marks it as no trip needed.
- **Paint days for other towns.** Middlesex doesn't say outright whether other towns' residents may use
  Old Bridge's paint days, so OneTrip only plans Old Bridge residents' trips there.

## Burlington County towns (added 2026-12-14)

Burlington County prints a 2026-27 recycling brochure for every town. OneTrip downloaded all 39
(besides Chesterfield's) from the county's Document Center. Ten agents read them: five extracted
each town's drop-off site (address, hours, accepted items, who may use it), and five separate
checkers re-read every PDF page and fixed or removed anything they couldn't confirm. Checkers made
about 20 corrections, for example a phone number that belonged to a different box, "closed Sunday"
claims the brochure doesn't make, and electronics notes that didn't say what they were taken to say.

Where the printed text isn't safe to plan from, OneTrip doesn't plan from it (`dropday_decisions` in
`data/burlington/towns.json`):
- **Item-only hours:** Pemberton Borough and Pemberton Township are open 24/7 for paper and cans, but
  electronics (and in Pemberton Township, brush) are only taken in staffed hours, so those items get a
  stop with the staffed hours. North Hanover's brush stops at 4 PM and its Saturdays change by season.
- **Unclear text:** Tabernacle's electronics are "check first". (Riverton's brush and textiles are planned since 2026-12-15, from the borough's own page.)
- **County level only (5):** Beverly, Edgewater Park, New Hanover and Washington print no drop-off
  hours. Southampton's brochure and township website give different hours.

A town item goes to the town stop only when its brochure lists it there and the site has hours that
apply every week (1st-and-3rd Saturdays and seasonal hours are shown as notes, never planned). Items
a brochure doesn't list are "Needs checking" with the town's recycling contact. The county facility,
batteries and aerosol rules are Burlington County's, shared with Chesterfield.
`tests/test_burlington.py` checks that every Burlington town is accounted for and that each stop
matches what the checked brochure lists.

## Ocean County towns (added 2026-12-14)

All 33 Ocean County towns are verified. Every Ocean County resident may use the county's two recycling
centers (Northern, Lakewood; Southern, Manahawkin), and the county's 2026 Recycling Guide and web pages
say what they take: electronics, car and rechargeable batteries, every kind of paint, motor oil,
aerosols, brush and leaves, and clothing bins. So every town gets a full trip, planned with the nearer
center. On top of that, five agents read each town's own website for a resident drop-off (address,
weekly hours, items, who may use it, closures) and five separate checkers re-opened every source and
looked for newer ones (they found a newer 2026 hours sheet for Barnegat, dropped Lakehurst electronics
that only a 2023 PDF supported, and added a missed Jackson closure). A town stop replaces the county
center for an item only when the town lists it there with a street address and weekly hours.

OneTrip's own calls (`dropday_decisions` in `data/ocean/towns.json`): Seaside Park's seasonal hours and
2025 closure list aren't planned; Sunday hours in Tuckerton and Point Pleasant are seasonal and left out;
Lacey's short Dec 24 hours count as closed; South Toms River (no street address), Ship Bottom (by
appointment), Lakehurst (2nd and 4th Saturdays) and Ocean Township (no hours) use the county centers.
Bay Head's website blocked automated reading, so its trips use the county centers too. County sources
disagree on a few things, and OneTrip says so instead of picking: holiday closures (listed without years),
the clothing bins' hours (it uses the narrower Mon-Sat 7:30 AM-7 PM), and alkaline batteries (trash is
allowed, Staples also takes them). Chemicals go to "Needs checking": the county takes them only at
events, and no 2027 dates are posted. Built by `scripts/build_ocean_rules.py`; tested in
`tests/test_ocean.py`.

## Sussex County towns (added 2026-12-14)

All 24 Sussex County towns are verified. Every Sussex County resident may use SCMUA's Solid Waste & Recycling
Facility in Lafayette (Mon-Sat 7 AM-2 PM), and SCMUA's own pages say what it takes: laptops, TVs and
other electronics, rechargeable and car batteries, motor oil, plastic bags, clothing, cardboard, brush and
leaves. Its 2026 holiday page and 2027 holiday PDF give dated closures, so OneTrip checks visit days
against them. Oil-based paint, spray paint, full aerosols and chemicals are taken only at SCMUA's two
household hazardous waste days (Saturday, June 5 and Saturday, November 6, 2027). Those are more than
60 days away, so a plan today puts them under "Needs checking" with the date. Latex paint is dried and
trashed, as SCMUA says. Empty aerosol cans go to "Needs checking": no SCMUA page covers them.

Four agents read each town's own site and four checkers re-opened every source. Town drop-offs are used
only where the town lists the item with an address and weekly hours: Hopatcong (electronics, brush and
leaves), Newton (electronics, plastic bags, cardboard, car batteries) and Stanhope (brush and leaves, car
batteries). Cardboard stays home in the 15 towns with curbside paper pickup; elsewhere it goes to SCMUA,
or to Newton's center (Newton's curbside doesn't take cardboard). OneTrip's own calls are in
`dropday_decisions` in `data/sussex/towns.json`. For example, Hopatcong's Wednesday hours start at 9 AM
because its pages disagree (8 or 9), and Byram's "daylight hours" center isn't planned. SCMUA's pages
disagree on the car battery fee ($0.15 or $0.0625 per pound) and the motor oil limit, and the plan says
so. Built by `scripts/build_sussex_rules.py`; tested in `tests/test_sussex.py`.

## Monmouth County towns (added 2026-12-15)

All 53 Monmouth County towns are covered. Two county sites in Tinton Falls serve every county resident: the
Household Hazardous Waste Facility (3211 Shafto Road) takes oil-based and spray paint, aerosol cans, chemicals,
motor oil, and rechargeable and car batteries; the Reclamation Center (6000 Asbury Avenue) takes electronics. The
county says dried latex paint and alkaline batteries go in the trash. So every town gets a trip, and a town's own
drop-off replaces the county site only where the town's website lists the item with an address and weekly hours.

OneTrip's own calls are in `dropday_decisions` in `data/monmouth/towns.json`. Items that only the county's town
table lists stay "check first" (Lake Como, Spring Lake Heights). Yards that are closed or print no hours aren't
planned (Eatontown, Farmingdale, Highlands, Monmouth Beach). Where two official pages disagree, only the hours both
agree on are used (Atlantic Highlands, Belmar, Freehold Borough). Half days count as closed. Built by
`scripts/build_monmouth_rules.py`; tested in `tests/test_monmouth.py`.

The same day, the counties already covered were re-checked against the towns' own pages. That fixed lunch
breaks, closures, shorter hours and residents-only rules in Burlington (for example Mount Laurel, Willingboro,
Florence, Tabernacle), brush-only and leaves-only yards in Ocean, and curbside wording in Sussex.

## Sayreville Borough (added 2026-12-15)

Old Bridge's neighbour in Middlesex County. Its Fort Grumpy Recycling Center (3750 Bordentown Ave) takes computers
and TVs, rechargeable and car batteries, clothes, brush and leaves, tires (up to 4), scrap metal and appliances
(fridges with the doors off), for Sayreville residents with proof of residency. OneTrip plans Mondays and Fridays,
7:30 AM to 12:55 PM (when the gate closes). The 1st and 3rd Saturdays aren't planned, because the borough changes them in April
and July without posting the dates. Christmas and New Year's Day are closed. Other holidays say "call first",
because the borough hasn't posted its holiday dates. Paint stays "check first": the county lists a 1st-Friday
Sayreville paint drop-off, but the borough's guide says Fort Grumpy doesn't take paint. The sources are the borough's
Fort Grumpy, Sanitation and Recycling Information pages, plus the guide booklet they point to (still the 2025 edition;
its 2025 closure dates aren't used). The same day, all five county-level Burlington towns were re-read on their own
websites. None publishes weekly clock hours for its drop-off, and Southampton's two current sources still disagree,
so they stay at county level. Built by `scripts/build_sayreville_rules.py`, then `scripts/new_items.py`; tested in
`tests/test_sayreville.py`.

## The other 17 counties (added 2026-12-15)

Every remaining county was added the same day: Atlantic, Bergen, Camden, Cape May, Cumberland, Essex, Gloucester,
Hudson, Hunterdon, Mercer, Middlesex, Morris, Passaic, Salem, Somerset, Union and Warren (387 new towns).

How each county was done:

1. One researcher read the county's own pages (utility authority, solid waste or hazardous waste program) and wrote
   down each county site, its hours, its 2027 dates if posted, and what it takes, with a quote and link for each.
2. Researchers read every town's own website, about 10 towns each: drop-off sites, weekly hours, holiday closures,
   who may use them, and what they take, again with quotes.
3. A second reader re-opened the sources for every county and town record and corrected or removed what didn't hold
   up (for example a Saturday the county's 2026 rules say is closed, or hours that only one old flyer gives).
4. `scripts/import_county_research.py` turns the checked research into `data/<county>/county.json` and `towns.json`;
   with `--light` it marks a whole-state layer whose sites are named but never planned as stops.
   `scripts/build_county_rules.py <county>` builds one rules file per town, adds the item answers from
   `data/new_items.json`, and applies `data/<county>/fixes.json`.
5. A final sanity audit read every planned town stop against the research quotes, and a second reader tried to refute
   each proposed fix. Only fixes that survived went into `fixes.json`.
6. `tests/test_counties.py` checks every county folder: real sources and facilities, valid times, no past dates,
   and that a trip with every item plans on a weekday and a Saturday in January 2027 without a closed stop.

What it means for a resident: 309 of the 387 new towns get at least one planned stop, but about 70% of item answers in
these towns are "Needs checking". Most counties haven't posted their 2027 hazardous waste or electronics dates yet,
and many towns' drop-offs open only on certain Saturdays or by appointment. OneTrip doesn't guess those dates.

Rules followed while building:

- A site with no weekly hours (appointment only, "1st Saturday", seasonal) is never planned; its items say what to check.
- If a town's sources disagree on hours, only the hours they all agree on are used.
- A county event program that moves between sites (Camden County's hazardous waste days) becomes one stop per site,
  each with only its own dates, so the plan always names the right address for the chosen day.
- Items a town only picks up at the curb are "No trip needed", not a stop.

Left out (no trip plan, directory only), because the town's own website blocked every automated read and nothing was
guessed instead: Closter, Ho-Ho-Kus, Leonia, Norwood and River Vale (Bergen); Audubon, Magnolia, Mount Ephraim,
Oaklyn, Pine Valley and Voorhees (Camden); West Cape May (Cape May); Maplewood and Millburn (Essex); Weehawken
(Hudson); Hamilton (Mercer); Highland Park and Monroe (Middlesex); Washington Township (Morris); Franklin and
Watchung (Somerset); Fanwood and Scotch Plains (Union); Belvidere, Frelinghuysen and Lopatcong (Warren).

## Limitations

- 534 verified towns out of 565. 5 Burlington towns get county-level hazardous waste trips only; 26 towns whose sites blocked automated reading get the official directory, not a trip plan.
- In the 17 counties added on 2026-12-15, about 70% of item answers are "Needs checking", mostly because counties haven't posted 2027 dates and many town drop-offs open only on set Saturdays or by appointment.
- Town research for those counties was done by AI research agents reading official websites, each record re-checked by a second agent. It was not checked by phone with each town.
- Burlington town hours come from each town's 2026-27 county-printed brochure, corrected on 2026-12-15 where the town's own website is stricter or newer. Most print no closure dates, so many town sites' holiday closures aren't known.
- 16 item types. Many real items (mattresses, furniture, cooking oil, small appliances) get the fallback message.
- For the five newest item types, 2,064 of the 4,272 town answers are "ask your town" because the town's pages
  didn't say (or Old Bridge's site couldn't be read). Small propane cylinders use only the county's answer.
- Up to 8 items per plan. The tick boxes on a trip aren't saved: they clear when the plan is rebuilt.
- The model learned from phrases written for the project and Toronto's public item list, not from real users. Expect lower accuracy on real wording until volunteer phrases are added.
- Middlesex and Old Bridge dated events are entered for 2026 only (last county day Nov 15, last paint day Dec 12).
  Sussex's two 2027 hazardous waste days are entered. After that, OneTrip says it has no confirmed date. No drive times.
- Census ZIP areas approximate postal ZIP codes, so OneTrip always names the town it picked and lets you change it.
- County sites require residency (Burlington: proof of residency; Middlesex: county residents only).
  OneTrip tells you this but can't check it.
- Rules can change. Re-check the sources before a demo and update `last_checked` in the rules files.
  The trip summary shows that date and warns once it's more than 90 days old.
- English only.

## Privacy

OneTrip needs only a town name or ZIP code. A street address is optional: the app receives just its ZIP code or town name, never stores it, and the full address goes to Google Maps only when you open directions.
It runs on your computer, keeps no history, and has Gradio's usage analytics turned off.
The page does load its two fonts (Public Sans and Overpass) from Google Fonts. Without internet it
falls back to the computer's own fonts and everything still works.
