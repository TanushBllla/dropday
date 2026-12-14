# DropDay progress

_Last updated: 2026-12-14 (93 verified towns: all 33 in Ocean County, all 24 in Sussex, 35 of Burlington's 40, and Old Bridge; all 21 counties re-read and shown: 7 with dates or sites, 14 "No upcoming dates posted yet"; before/after slider with AI pictures; county-level hazardous waste trips for 149 towns in 4 counties; light mode by default; county data for all 21 on file; v8 text model shipped by the owner's decision, v3 kept for rollback; pilot session checklist for one volunteer; photo suggestions still off). Hackathon deadline per the official rules page: Dec 20, 2026, 9:00 PM PST (Dec 21, 12:00 AM EST)._

## Latest: all 24 Sussex County towns verified (2026-12-14, late night)

Asked for: Sussex next. Every resident may use SCMUA in Lafayette, which takes nearly every item all year,
with dated 2026 and 2027 holiday closures. HHW items go to SCMUA's 2027 event days (Jun 5, Nov 6). 10 agents:
county extract + check, 4 town extractors + 4 checkers. Town stops in Hopatcong, Newton, Stanhope; see README
"Sussex County towns". Also fixed: a dated event past the 60-day window now names its date instead of
"no upcoming date"; the About page no longer lists fully verified counties as county-level; Ocean and
Sussex say "website" instead of "brochure" when a site's eligibility isn't stated. County-level tests
that used Newton now use Tinton Falls (Monmouth).
Checks: 247 unit tests OK (9 new in tests/test_sussex.py); browser check 52/52, 52/52, 52/52, 53/53.
Newton planned by hand for Sat Dec 19 (town center + SCMUA brush; oil paint waits for June 5).

## Earlier: all 33 Ocean County towns verified (2026-12-14, late night)

Asked for: another county. Ocean picked because every resident may use its two county recycling centers
(2026 guide), so all 33 towns get full trips; town drop-offs layered on top from each town's own site.
12 agents: county extract + check, 5 town extractors + 5 checkers. DropDay calls in
`data/ocean/towns.json` (`dropday_decisions`); see README "Ocean County towns". Old county-level tests
that used Toms River now use Newton (Sussex) or check the new verified Ocean rules.
Checks: 238 unit tests OK (10 new in tests/test_ocean.py); browser check 52/52, 52/52, 52/52, 53/53.
Toms River tried by hand in the preview. Not done: town holiday closures where towns list none.

## Earlier: 35 Burlington County towns verified (2026-12-14, night)

Asked for: all 40 Burlington towns. Result: 35 verified (34 new + Chesterfield), 5 kept at county
level (4 print no hours, Southampton's hours conflict with its website). Brochures from the county
Document Center; 5 extractors + 5 checkers (about 20 corrections). DropDay's own calls are in
`data/burlington/towns.json` (`dropday_decisions`): staffed-hours stops for the two Pembertons and
North Hanover brush; Riverton brush/textiles and Tabernacle electronics "check first". Compare now
always pairs a Burlington town with Old Bridge. 24/7 sites show "Open 24 hours, 7 days".
Checks: 228 unit tests OK (8 new in tests/test_burlington.py); browser check 52/52, 52/52, 52/52,
53/53. Not done: town-site holiday closures (most brochures print none).

## Earlier: all 21 counties, "no dates yet", before/after slider (2026-12-14, evening)

Asked for: all 21 counties with dates after December, saying "no dates till Jan" where none are
posted; and a before/after picture slider.
- **County research:** 5 regional agents re-read every county's official page, then 5 separate
  checkers re-opened every source. New: Atlantic (ACUA) posted six 2027 dates (Apr 3, May 1, Jun 5,
  Jul 10, Sep 11, Nov 6); Camden added Sep 18 and Oct 16, 2027. No other county had a 2027 date.
  Checkers fixed: Morris electronics wrongly listing phones and a non-existent online booking (call
  instead), plus its Dec 25 / Jan 1 closures from MCMUA's PDF; Burlington's Thanksgiving note; a
  guessed Gloucester township; three unconfirmed past Mercer dates; Ocean's phone numbers now sourced.
  Passaic, Somerset and Middlesex blocked automated reading (HTTP 403) and keep their November checks.
- **Waiting tier (`places.county_waiting`, `app.county_waiting_block`):** the 14 counties without a
  date (Bergen, Cape May, Cumberland, Essex, Gloucester, Hudson, Hunterdon, Mercer, Middlesex, Passaic, Salem, Somerset, Union and Warren) now show their program, rules and sources with "No upcoming dates posted yet. Check
  back in January." (December only; later months say to check the county's page). Never a date, time
  or place. A dated county whose dates have all passed moves here and hides its stale dates note.
- **Before/after slider (`before_after.py`):** two AI-generated pictures made in Figma (a messy curb,
  then the same curb sorted into boxes), saved as `assets/before.jpg` and `assets/after.jpg` (1280x720,
  about 310 KB each), labeled "Illustrations made with AI for this page". A real range input drives it
  (keyboard, drag, screen readers).

**Verified (2026-12-14, evening):** 220 unit tests pass.

## Earlier: county-level hazardous waste trips, light mode, holiday closures (2026-12-14)

- **County-level trips (`county_plan.py`):** unverified towns in Burlington, Monmouth, Ocean and Sussex
  (149 towns) get a real trip for the hazardous waste items the county's year-round site lists as
  accepted: hours, published closures, visit-day check, downloadable checklist. Labeled "County level
  only" in the town note, the trip sign and the checklist. Everything else goes to "Needs checking".
  Camden (event days from March) and Morris (appointment only) keep the information block.
- **Burlington holiday closures** from the county's 2026/2027 notice (Nov 26, Nov 27, Dec 25, Jan 1)
  added to Chesterfield's rules and the county data. Middlesex and Old Bridge couldn't be re-read
  (403 / no content); no 2027 dates were found for either town.
- **Light mode by default:** the page adds `?__theme=light`, and light stays light on a computer set
  to dark (Gradio's own body style was painting it dark).
- **Browser check** no longer hard-codes Sat Dec 12 (past); it picks the next Saturday when both
  Chesterfield stops are open.
- **Review (6 agents, 2026-12-14):** 18 confirmed problems fixed, mostly wording that claimed too
  much. Sites without a published closure list (Monmouth, Ocean) now say "DropDay hasn't checked this
  site's holiday closures" instead of "no published closure". Sussex now uses SCMUA's published closure
  dates (2026 page, 2027 PDF). Event-only items (Sussex paint and chemicals, Ocean chemicals) say so.
  Event-only fee rules are left off year-round stops. The checklist file names Recycle Coach. The About
  text names the planned counties. Kept on purpose: Burlington's "closed the Tuesday after a Monday
  holiday" rule, which the county page states (its example list is labeled 2024). Ocean's pages were
  down (HTTP 503) during the review, so Ocean's data was **not** re-checked that day.

**Verified (2026-12-14):** 214 unit tests pass. Browser checks: 50/50, 50/50, 50/50 and 51/51. With the
computer set to dark mode, the page opens light.

## Earlier: all 17 unshown counties re-checked, two more confirmed (2026-11-22, later)

Asked for: verify all counties. All 17 counties that weren't shown were looked at again.

- **2027 dates:** none of the 17 had posted a 2027 hazardous waste date. 12 pages were downloaded again
  and 5 were read in the user's Chrome (Somerset, Union, Gloucester, Mercer, Middlesex; Passaic's page
  still links only its 2026 flyer).
- **Ocean: now shown.** Its two recycling centers (Lakewood and Manahawkin, Mon–Sat 7:30 AM–3:00 PM)
  take paint, motor oil, antifreeze, batteries, full or empty spray cans and electronics from residents
  all year. Household chemicals aren't on that list, so they show "doesn't say".
- **Sussex: now shown.** SCMUA's recycling center (Lafayette, Mon–Sat 7:00 AM–2:00 PM) takes motor oil,
  antifreeze, rechargeable and car batteries and electronics all year. Paint and chemicals are taken
  only at events, so they show "says not to bring" with the "June 2027, no day posted" note.
- **Somerset: item list read**, still not shown. Its hazardous waste days have no 2027 date. Its First
  Saturday drop-off (next Dec 5, 2026) takes motor oil but "NO hazardous waste", so it wasn't counted
  as a hazardous waste date.
- **Still not shown (15):** Atlantic, Bergen, Cape May, Cumberland, Essex, Gloucester, Hudson,
  Hunterdon, Mercer, Middlesex, Passaic, Salem, Somerset, Union, Warren. Each needs a 2027 date from
  the county; Mercer, Passaic and Salem also need an item list.
- One code change: an empty spray can is called accepted only where the county's page says empty cans
  are taken (Ocean).

**Verified:** 197 unit tests pass. Browser check 50/50, 50/50, 50/50 and 51/51 as before.

## Earlier: only confirmed counties are shown (2026-11-22)

Asked for: accuracy first, so show only verified counties. The owner left the call to Claude.

**Decision:** every town stays in the app, because "Directory only" with official links is accurate.
A county's hazardous waste block is shown only when the county is **confirmed**
(`places.county_confirmed`): its official page gave an accepted-items list and a place with a time
that is still ahead (a year-round site with published hours, or a dated event).

- **Shown (4):** Burlington, Monmouth, Morris (year-round sites) and Camden (2027 dates through Jun 5).
- **Not shown (17):** no 2027 date posted, or the place or item list was missing. These towns are back
  to the plain directory page. Their entries stay in `data/nj/county_hhw.json`; a county appears by
  itself when a date is added, and Camden drops off by itself after Jun 5, 2027.
- **Monmouth completed:** its "Acceptable Wastes" page was read on 2026-11-22 (in the user's Chrome;
  the site refuses plain downloads). Oil paint, motor oil, chemicals, rechargeable and car batteries
  accepted; latex paint, household batteries and electronics not accepted.
- **Morris corrected:** the latex note now says what the page says (listed as not accepted, with a
  $2.00 per pound fee mentioned if delivered). Electronics changed from "not accepted" to "doesn't
  say", because the page only rules out e-waste at one-day events.
- Removed from the page: "No upcoming date on file" and "Sites the county has used". The town note and
  the About text name the county drop-off only where it is shown.

**Verified 2026-11-22:** 194 unit tests pass (the county tests were rewritten: which counties are
shown, a passed date or a missing item list doesn't count, unconfirmed counties show nothing from the
county file). Browser check 50/50 phone light, 50/50 desktop light, 50/50 phone dark, 51/51 desktop
dark with reduced motion; it now checks Tinton Falls (Monmouth). Screenshots:
`docs/screenshots/county-2026-11-22/`; the fallback set was retaken into
`docs/screenshots/demo-fallback-2026-11-22/` (picture 6 changed; demo numbers are the same).

## Earlier: county layer for all 21 counties (2026-11-21, evening)

Asked for: county-level coverage for the rest of New Jersey, with dates about six months out.

**What was added:** `data/nj/county_hhw.json`, one entry per county, read from each county's official
household hazardous waste page on 2026-11-21. Each has who runs it, how it works, sites, event dates
from Nov 21, 2026 through May 31, 2027, who may use it, which of DropDay's item types the page lists
or refuses, a phone number where the page gives one, and its source links.

**What the official pages actually had (this is the honest picture for late November):**
- **Year-round sites (3):** Burlington (already verified), Monmouth (Tue, Wed, Fri 11–4; Sat 8–4),
  Morris (by appointment only).
- **Dates on file (2):** Camden's full 2027 list (Mar 20, Apr 17, May 15, Jun 5; also Sep 18 and
  Oct 16) and Hunterdon's last 2026 day (Nov 21).
- **No upcoming date (16):** 2026 events finished and 2027 not posted. Each entry says what the page
  showed. Sussex says "June 2027" with no day; Warren says to check in early spring.
- **Thin entries:** Mercer's events page listed nothing; Passaic's 2026 flyer couldn't be opened;
  Salem's and Cumberland's pages don't say where events are held; Monmouth's and Somerset's item lists
  weren't read; Hunterdon's item list is an image. These show as "doesn't say".

**On the page:** a directory-only town still says **Directory only** and still gets no town stops,
town hours or visit day. Above the official directory it now shows a block marked "County level
only · checked 2026-11-21": upcoming dates or facility hours, a line per confirmed item (listed as
accepted / says not to bring / doesn't say / depends on the type / not a county item), who can use
it, and the sources. Past dates drop off by themselves. Verified towns are unchanged.

**Code:** `places.county_program`, `app.county_keys`, `app.county_item_line`, `app.county_block`;
`format_directory` now includes the block. The old Mercer note in `statewide.json` is no longer shown
(the county entry covers it).

**Verified 2026-11-21:**
- 187 unit tests pass (18 new in `tests/test_county.py`: all 21 counties present and sourced, events
  dated and placed, no past date shown as upcoming, gaps never rounded up to "accepted", no stop in any
  directory result, verified towns unchanged).
- Browser check, with one new check for the county block: 50/50 phone light, 50/50 desktop light,
  50/50 phone dark, 51/51 desktop dark with reduced motion. No sideways scroll at 390 px.
- Screenshots: `docs/screenshots/county-2026-11-21/`. The demo fallback set was retaken into
  `docs/screenshots/demo-fallback-2026-11-21/` because picture 6 (directory only) changed; demo
  numbers are the same.

**How pages were read:** plain downloads where the site allowed it, and the user's Chrome for sites
that refused them. Two sites showed an automatic "checking your connection" page that cleared by
itself in Chrome. Nothing was guessed from search snippets or town republications.

**Limits:**
- County level only. It doesn't cover any town's own drop-off site, curbside rules or town paint days.
- Dates and hours are a snapshot from Nov 21, 2026. Most counties post 2027 schedules in winter or
  early spring, so the 16 "no date" counties need a re-check then.
- Accept lists cover only DropDay's item types, and only what the page read says.

## Earlier: v8 shipped, pilot session ready (2026-11-21)

**v8 is now the app's text model**, by the project owner's decision, even though it failed gate checks
G1 (46 of 49 covered Brisbane items, needed 47) and G4 (pre-fills less often; 3 newly wrong lines). The
reasons and numbers are in README.md ("Shipped model") and results/v8_report.md.
- `model_config.json` is the scored v8 config (`experiments/v8/candidate/`), with its status updated.
  v3 is in `baseline/v3-2026-11-09/` for rollback.
- `model2vec==0.6.0` moved into `requirements.txt`. The first run downloads potion-base-8M (about 30 MB).
- The About section describes the v8 model and credits Toronto's data (Open Government Licence – Toronto).
- `train.py` now refuses to overwrite v8 (it only chooses v3-style models). VOLUNTEER-PROTOCOL.md step 5
  says to add the train rows to `data/train.csv`; the app re-fits at startup.
- **Tests changed (5), each still checking the same thing:**
  - the shipped config must equal the scored v8 config;
  - v3 is kept for rollback;
  - the look-alike check now uses "laptop battery", since v8 is sure "paint remover gel" is a chemical;
  - the one-tap test uses the same line;
  - the regression check allows exactly one known v8 regression ("used AAAs from the game controllers")
    and still fails on any other.
- **Verified 2026-11-21:** 169 unit tests pass. Browser check 49/49 (phone, light) and 50/50 (desktop,
  dark, reduced motion). The demo fallback script ran against v8 and found the same demo numbers:
  Chesterfield 2 stops (4 of 4), Old Bridge 1 stop (2 of 4). The demo lines give the same suggestions as under v3 (test_demo_lines_unchanged), so the dated pictures were kept.

**Pilot session:** `volunteer/P02-session-checklist.md` covers one volunteer (code P02, holdout group):
Part A first, then Part B with DropDay on List A followed by the official pages on List B. Both lists go
to the same two places, so the second attempt gets the learning advantage, and here that goes to the
official pages. The Part B answer key was re-checked against the rules on 2026-11-21. The session
kit's "Try the example" wording now says "Load the two-town example", and the PDF was reprinted.
**No session has been run yet.**

## Earlier: interface pass (2026-11-11)

The page was rebuilt inside the same Python and Gradio app. The model, the rules and the
confirm-first safeguards are unchanged: v3 is still the active model, v8 is still staged, and photo
suggestions are still off.

**The journey is now four steps:**
1. **Where are you?** A searchable list of all 565 NJ towns, with the two verified ones first. It also
   takes a typed ZIP code. A chip under it says **Verified town** or **Directory only**.
2. **What are you getting rid of?** The items box, **Load the two-town example**, **Pick items from a
   list instead**, and the photo box (folded, labelled "Photo suggestions: off").
3. **Check each item.** One row per item with its state on the left edge. A line above counts what's
   ready. Rows can be removed, and **Add another item** adds one without starting over.
4. **Pick a day and get your plan.** The visit day now sits with the result.

**The trip plan:**
- A green sign on top shows the town, the day, the stops and "X of Y items placed", with links to
  change the town or day.
- Stops are a numbered route. Each has tick boxes for what to bring, its rules (open), and its
  official sources (folded).
- Items that aren't on the trip sit in their own amber block, each with a **Change this item** link.
- **Same pile, two towns:** a button under the plan compares the same items, answers and day under
  the other verified town's rules, side by side. Another button shows that town's full plan.

**Behaviour that changed:**
- Pressing **Suggest items** with nothing typed shows a message beside the box and keeps existing rows.
- Changing an item, removing one or adding one updates a plan that's already showing.
- "Almost there" lists each missing answer with an **Answer it** link that moves focus to that row.
- The example sets the visit day to Old Bridge's next published paint day (Nov 14, then Dec 12, then
  none). It doesn't answer the paint question for you.
- Typing a name two towns share (like Lawrence) and pressing Enter still asks which town you mean.
- Typing in the town or day box replaces the old text, so it searches the list.

**Accessibility and motion:**
- Town, review and trip changes are announced through one polite live region.
- Focus moves to step 3 when it appears, to the row after "Answer it", to the next row after a
  removal, and to the new plan after switching towns.
- Primary buttons show a spinner from the click until the result is on the page.
- Rows, folds and the town-change highlight take 160 ms or less. Reduced motion turns them off.

**Look:** warm paper, one deep green, Overpass (a road-sign typeface) for headings and the trip
sign, Public Sans for everything else, one small icon set, and a tab icon. Gradio's footer is
replaced by a short privacy and sources note.

**Checked on 2026-11-11:**
- **Unit tests:** 169 pass (16 new ones for rows, the review line, the town box, the comparison, the
  example day, and the photo status).
- **Browser check** (`scripts/check_ui_flow.py`, headless Chrome, whole journey):

  | Run | Checks | Failed |
  |---|---|---|
  | Phone width (375 px), light | 49 | 0 |
  | Desktop width (1180 px), light | 49 | 0 |
  | Phone width, dark | 49 | 0 |
  | Desktop width, dark, reduced motion | 50 | 0 |

- **By hand in the app's browser:** the demo pile on Sat, Dec 12. Chesterfield: 2 stops, 4 of 4.
  Old Bridge: 1 stop, 2 of 4, both bag lines under "Needs checking".
- **Screenshots:** `docs/screenshots/ui-2026-11-11/`.
- **Demo fallback retaken:** `docs/screenshots/demo-fallback-2026-11-11/` has six pictures of the new
  page for Sat, Dec 12 (plus each town's whole page), each with its capture date on it.
  `scripts/capture_demo_fallback.py` made them and saves nothing unless the page shows 2 stops,
  4 of 4 for Chesterfield and 1 stop, 2 of 4 for Old Bridge. The 2026-11-09 set is marked as replaced.

**Limits that remain:**
- Not tested on a real phone, with a real screen reader, or in Safari or Firefox. The checks ran in
  Chrome with a 375 px window.
- A photo upload wasn't exercised in the browser check. Its handler is covered by the unit tests.
- Up to 8 items. Tick boxes aren't saved and clear when the plan is rebuilt.
- Pressing **Suggest items** again still starts the list over.
- The heading font loads from Google Fonts. Offline, the page falls back to system fonts.
- The fallback pictures show the page as of 2026-11-11. Retake them if the page or rules change
  before recording.
- The previous page code is kept in `baseline/ui-before-2026-11-11/app.py` for rollback.

## Earlier: model rounds v7 and v8 on independent wording (2026-11-09, late night)

You asked to resume training, so the pause is lifted. The new test wording comes from city waste
departments, not from me. Every rule was written before scoring:
[v7_gate.md](results/v7_gate.md), [v8_gate.md](results/v8_gate.md).

**Data:**
- **Toronto Waste Wizard:** 2,206 names, Open Government Licence – Toronto. 1,809 are labeled, and
  397 ambiguous ones are excluded.
- **Brisbane "What goes in my bins":** 294 names, CC BY 4.0. 239 are labeled.
- Labels were set by hand before scoring. Files and attribution: `data/external/README.md`.

**v7** ([report](results/v7_report.md)): TF-IDF plus potion-base-8M embeddings (MIT), trained with
Toronto-train. Scored once on 905 Toronto-test names:

| | v3 | v7 |
|---|---|---|
| Top choice right | 54% | 90% |
| Wrong pre-fills | 101 | 45 |

It failed G4 (on my older phrase sets: 13 vs 9 wrong pre-fills) and G5 (78 vs 81 tricky lines
handled safely). **Kept v3.**

**v8** ([report](results/v8_report.md)) adds safety layers: battery and device look-alikes ask,
multi-item and spray-can lines ask, and a stricter pre-fill rule. Scored once on 239 Brisbane names:

| | v3 | v8 |
|---|---|---|
| Top choice right | 58% | 95% |
| Covered items right | 42/49 | 46/49 |
| Wrong pre-fills | 22 | 3 |
| Older phrase sets, right | 337/396 | 354/396 |
| Older phrase sets, wrong pre-fills | 9 | 4 |
| Tricky lines handled safely | 81 | 94 |

It failed two checks, so **v3 stays shipped**:
- **G1:** it needed 47/49 covered items right and got 46.
- **G4:** it pre-fills less (257 vs 296), which is past the 5-point limit. 3 lines are newly wrong,
  over the limit of 2: "used AAAs from the game controllers" → electronics, "hearing aid cells" →
  not supported, "hydrangea cuttings" → not supported.

**v8 is staged, not switched on:**
- **Config:** `experiments/v8/candidate/model_config.json`, which reproduces the scored model exactly.
- **Code:** `model.py` has opt-in support. The shipped config doesn't use it.
- **Dry run** with v8 swapped into a copy of the project: 4 tests fail.
  - One is bookkeeping: the config isn't in `ml.CANDIDATES`.
  - Three are real changes: "paint remover gel" is now pre-filled as chemicals instead of asking,
    the AAAs line, and a one-tap choice list.
- **Typos are weaker:** "chromebok" and "paitn" now ask instead of guessing.
- **Switching would need** `requirements-ml.txt` (model2vec) and a one-time 30 MB download.

**Fixed by v8:** "paint remover gel", "a bottle of used cooking oil" (asks now), "spray cans" (asks),
"an old comforter" (textiles first, asks).

**What's left:**
- Both independent test sets are now used, so another round has no fresh evidence until volunteer
  phrases (Part A) arrive.
- Shipping v8 despite the gate is your decision.

**Tests:** 153 pass with v3 shipped.

## Earlier: rule gaps closed from official pages (2026-11-09, night)

**Every change comes from an official page read today.**
- **Chesterfield, latex paint:** routed to the county facility. The county's acceptable-items PDF lists
  "Latex Paint" as an accepted item. Paint marked "Not sure" goes there too, since the list covers both kinds.
- **Old Bridge, brush and leaves:** no trip needed (it was "check first"). The township page says
  there's no residential drop-off; leaves are collected curbside in paper bags in season, and brush is
  picked up by appointment.
- **New item, *Aerosol or spray can*,** in both towns. It asks whether the can is empty and what was in it.

  | Can | Chesterfield | Old Bridge |
  |---|---|---|
  | Empty | Trash (Burlington FAQ) | Check first: no official answer |
  | Spray paint, not empty | Check first: call 609-499-5200 | Paint days (2nd Saturday) or the county HHW day |
  | Something else, not empty | Check first: call 609-499-5200 | County HHW day (last 2026 date: Nov 15) |

  A spray-can photo now offers this item. The model can't suggest it, because it has no training
  phrases for it, and model rounds stay paused.

**Unchanged:**
- Old Bridge plastic bags stay "check first". The township lists cloth bags only, and the county says film
  doesn't go in bins.
- The Dec 12 demo is still Chesterfield 2 stops (4 of 4) and Old Bridge 1 stop (2 of 4), re-checked.

**Found but not added**, because only one town covers each:
- **Cooking oil:** the Old Bridge center takes vegetable oil on Saturdays 8 AM–12 PM, per the Middlesex
  guide. No Chesterfield or Burlington page covers it.
- **Tiles and construction debris:** the Old Bridge center says *not* accepted, and Middlesex says to call
  public works or use a private transfer station. Chesterfield's pages don't cover it.

**Checked:**
- Tests: 150 pass. New tests cover aerosol cans in both towns, Old Bridge leaves, and latex paint.
- Both towns checked live in the local app.
- Not done: phoning anyone. Old Bridge plastic bags, empty aerosol cans, and Chesterfield cooking oil still need a call.

## Earlier: phone-photo test prepared, suggestions still off (2026-11-09 late)

- **Codex's handoff re-checked:**
  - 111 Commons photos with license notes, 0 rejected.
  - No item or source appears in two splits.
  - Both saved pilots reproduce: color/edge 11/22 (11 of 14 pre-fills right), MobileNet 18/22 (14 of 14).
  - The test split is small: 1 paint can and 1 spray can.
  - The reference-photo exclusion can't be checked until copies of the 10 photos are in `photos/reference/`.
- **Suggestions can't switch on by accident.** The app now only uses a model named, with a matching
  fingerprint, in `models/photo_enabled.json`. Training never writes that file.
- **Phone batch 01 is ready to collect:**
  - The pass rules (P1–P5) and both pilots' fingerprints are fixed before any phone photo exists
    (`results/phone_batch_gate.md`).
  - The request and shot list are in `volunteer/phone-photo-request.md`, with a 42-row template in
    `photos/phone_batch_template.csv`.
  - `experiments/photo/score_phone_batch.py` prepares (HEIC conversion, location data removed), locks,
    and scores once. A dry run on generated images worked end to end, including MobileNet.
- **PyTorch installed (on request):** torch 2.15.0 and torchvision 0.29.2 are in the project `.venv` as an
  optional extra (`requirements-photo.txt`). The MobileNet pilot re-scored 18/22 without the temp folder.
  The app still needs only `requirements.txt`.
- **Tests:** 145 pass. The text flow and the two-town hook are unchanged. The photo variant was
  checked: a rechargeable battery goes to the county hazardous waste facility in Chesterfield and to
  the township recycling center in Old Bridge.

## Earlier: photo path prototype and first volunteer reply (2026-11-09)

- **First volunteer reply (R01):**
  - Recorded word for word in `volunteer/provisional_part_a.csv` (git-ignored), marked provisional and unmapped.
  - It's kept out of training and evaluation, and a test checks that.
  - Its mapping to the 10 reference photos still needs confirming.
- **Photo path in the app** (*Take a photo / Upload a photo*):
  - One photo adds one editable row. Paint and battery still ask their type, and spray cans always ask.
  - The upload is deleted right after reading. A check found no photo left in Gradio's cache.
  - Town rules make the trip. Checked end to end in Chesterfield (2 stops, 2 of 2 placed) and Old Bridge (1 stop, 1 of 2).
- **No photo model trained:** no consented or licensed labeled photos exist yet. `train_photos.py` is
  ready: it validates permissions, excludes reference photos by fingerprint, keeps each item and
  source in one split, and refuses to train below the minimum. The collection plan is in PHOTO-DATA.md.
- **Tests:** 134 pass. The photo tests use generated shapes and say nothing about real-photo accuracy.

## Earlier: motion and color polish (2026-11-09 night)

- 120 ms choice confirmation, one 160 ms summary settle when a different town's plan arrives, stronger
  input borders, a mint focus ring in dark mode, and reduced motion honored. Before/after shots and checks:
  `docs/screenshots/motion-color-2026-11-09/README.md`.
- Fixed in passing: the selected choice's text briefly went white on a pale fill. A town typed while
  the previous one was still planning was dropped; now the latest wins (`trigger_mode="always_last"`).
- Model and rules unchanged. 123 tests pass.

## Earlier: judge-readiness pass (2026-11-09 evening)

- **No training.** Model rounds stay paused until real volunteer phrases exist; v3 is still shipped.
- **App:** the trip summary now shows "**X of Y items placed** using verified local rules" right under
  the stop count (it used to be a small gray line at the bottom).
- **Demo rehearsed live in both towns** for Sat, Dec 12: Chesterfield 2 stops · 4 of 4 placed; Old Bridge
  1 stop · 2 of 4 placed (both bag lines → Needs checking). DEMO.md rewritten around that.
- **Dated fallback:** five screenshots in `docs/screenshots/demo-fallback-2026-11-09/` for use after Dec 12.
- **Volunteer results:** `scripts/summarize_part_b.py` builds the Part B table (n, correct destinations,
  valid visit time, median time, 10-minute timeouts) from the kit's timing CSVs. It prints "No Part B
  results yet" today. Filled-in volunteer CSVs are git-ignored.
- **SUBMISSION.md:** two verified towns vs. directory-only coverage separated; ML results restated with
  the authored-data caveat and v3's weaker scores on later authored sets; public repo checklist added.
- **Clean setup smoke test:** fresh copy (git-ignored files excluded) + new Python 3.12 venv +
  `pip install -r requirements.txt` → 119 tests pass, `evaluate.py` reproduces 85/88 vs keyword 63/88,
  app serves HTTP 200 and gives the same Dec 12 results.
- **Not done:** video, public repo, Devpost submission, volunteer sessions.

## Earlier: v6 model attempt, not shipped (2026-11-09)

- **Shipped model:** still v3. v6 added one policy change, the "not supported" close-call rule: when "not
  supported" and a supported item score within 0.4 of each other, the app asks instead of pre-filling.
  - The frozen candidate (v5 candidate + the rule) beat v3 on the fresh v6 holdout (36 vs 32 of 47; tricky
    lines 18 vs 15 of 19) and had 0 wrong pre-fills on every older set.
  - It failed the gate on one new "Something else" pre-fill (plastic wrap from a case of water) and on
    coverage (down 5.6–5.7 points on two older sets), so v3 stays.
  - Summary: `results/v6_report.md`. Rerun: `python experiments/v6/run_v6.py`.
- **Locked holdout v6:** `data/holdout_v6.csv` (47) and `holdout_clarify_v6.csv` (19). It's now spent.
- **Dev regression suite:** `data/dev_regression_v6.csv` (43 lines: the v5 suite plus the v5 failures).
  v3 handles 32 safely; the v6 candidate handled 42.
- **Built, but off under v3's config:** the close-call rule (`unsupported_margin` in the policy) and its
  hint in the app. Staged data: `experiments/v6/batch_v6.csv` (16 phrases; not in the candidate).
- **Decision (2026-11-09):** model rounds are paused until real volunteer phrases exist. v3 stays the
  shipped and demo model. Parked idea for later: a v7 that applies the rule in one direction only
  (supported item on top, "not supported" close behind), scored on a fresh holdout.
- **Tests:** 116 pass at the time (119 after the judge-readiness pass). **No volunteer data yet.**

## Earlier: v5 model attempt, not shipped (2026-11-09)

- **Shipped model:** still v3. The candidate was much better on the fresh v5 holdout (32 vs 22 of 40;
  tricky lines 16 vs 10 of 18) but newly pre-filled "an old wine cooler fridge" as electronics, plus two
  "not supported" misses, so the gate kept v3.
  - Summary: `results/v5_report.md`.
  - Rerun: `python experiments/v5/run_v5.py`.
- **Locked holdout v5:** `data/holdout_v5.csv` (40) and `holdout_clarify_v5.csv` (18), new phrase
  families. It's now spent; every earlier set is regression only.
- **New dev regression suite:** `data/dev_regression_v5.csv` (30 lines: known failures, variants and
  the demo lines).
  - It runs through the app's step-2 code (`devcheck.py`, `tests/test_dev_regression.py`).
  - Shipped v3 handles 21 of 30 safely. The frozen candidate handled 30.
- **Built, but off under v3's config:**
  - split guard
  - spray-can question ("What's in the can, and is it empty?")
  - multi-item split prompt
  - Staged data: `experiments/v5/batch_v5.csv` (40 hard negatives, batteries with devices, paper items).
- **Next:** make close calls between "not supported" and a supported item ask. Score that on a fresh
  v6 holdout.
- **Tests:** 115 pass at the time.

## Earlier: v4 model attempt, not shipped (2026-11-09 overnight)

- **Shipped model:** still v3. The candidate passed the improvement test but failed "no new risky
  pre-fills" (2 cases on older sets), so the gate kept v3.
  - Summary: `results/MORNING-REPORT-v4.md`.
  - Rerun: `python experiments/v4/run_v4.py`. It resumes from `experiments/v4/runs/`.
- **New locked holdout:** `data/holdout_v4.csv` (44 phrases) and `data/holdout_clarify_v4.csv` (16 lines).
  They've now been used once, so the next candidate needs a fresh v5 holdout.
- **v3 snapshot:** `baseline/v3-2026-11-09/` holds the training data, config, model.py and hashes.
- **Split prompt:** built in `model.py` and `app.py`, but off under v3's config.
  - When on, a line like "cooking and motor oil" gets "More than one item?" and a request to put
    each item on its own line.
  - Turning it on is the best next candidate: in CV it kept v3's accuracy and wrong pre-fills and
    raised safe handling of mixed lines from 62% to 82%.
- **Tests:** 109 pass. New ones cover multi-item lines and extra ambiguous words, and the v4
  holdout and v3 snapshot locks.
- **No volunteer data yet.** Nothing real was scored or trained on.

## Earlier: second town and town search (2026-11-09)

- **Judging hook (carry into every UI, planner and demo change):** *Same pile of stuff. Two NJ towns. Two
  different plans.* Items stay fixed; official local rules change the plan. Report volunteer results
  only once they're collected.
- **Town or ZIP search** (`places.py`, `data/nj/`): New Jersey only, no street address.
  - It confirms the town when a ZIP is split (08060 lists 5 towns) or a name repeats (Lawrence asks for the county).
  - Unverified towns get **Directory only**: the county's Recycle Coach page and coordinator from
    NJDEP, with no stops, hours or visit day. Mercer's passed 2026 dates are labeled as passed.
- **Second verified town: Old Bridge Township, Middlesex County** (`data/rules_old_bridge.json`, checked 2026-11-09).
  - Recycling center hours, its 2nd-Saturday paint days, and the county's one-day drop-off on Sun Nov 15.
  - Residency notes on each stop. Plastic bags go to *Needs checking*.
- **Planner:** items can be accepted only on set dates, and facilities can be one-day events.
  - With a visit day, the planner picks the fewest stops open that day.
  - With no day, a dated item shows its next confirmed date.
  - Past events and unpublished holiday hours are never confirmed.
- **Demo results, checked with the planner and in the browser (same 4-item list):**
  - Sat Dec 12: Chesterfield 2 stops, Old Bridge 1 stop.
  - Old Bridge, Sun Nov 15: the county event takes the paint; the Chromebook waits for Tue Nov 17.
  - DEMO.md now leads with the two-town version. Two Chesterfield days are the fallback.
  - **Record by Dec 12, 2026**, because the 2026 paint days on file end then.
- **Verified in the browser:**
  - at 375px: Old Bridge Dec 12 and Nov 15, any-day, ZIP 08060 picker (chosen with Space), Lawrence picker, 08648 directory-only
  - at 1280px in dark mode: no horizontal scroll, 3px focus ring on the town box
  - The visit-day dropdown no longer looks faded after load (no opacity or filter on it).
- **Screenshots:** `docs/screenshots/v5-two-towns/`.
- **Tests:** 103 pass (new: town lookup, Old Bridge dates and ranking, directory-only town, town refresh).
- **Not done:** cooking-oil sites, other Middlesex towns, and the Edison residency case (Edison is
  Directory only). No volunteer results yet.

## Earlier: trip checklist and visit day (2026-11-09)
- **Optional visit day:** checked against published hours, Chesterfield's dated closures (Nov 26–29,
  Dec 24–27, Dec 31, Jan 2–3), the county's Tuesday-after-Monday-holiday rule, and federal holidays.
  Holidays with no published hours are labeled, never confirmed. Closed stops move to "Not possible",
  with the next regular opening.
- **Trip checklist redesign** (from the vault's UI Video Notes and updated brief):
  - shorter opening; steps 2 and 3 appear only when they're needed
  - each stop reads: visit time (or labeled regular hours), then Bring, Before you go (eligibility and
    prep), Where with directions, and Source
  - stop numbers ordered by which stop closes first
  - blockers and unclear items flagged at the top
  - one surface with ruled separators instead of a box per row; badges only when you need to act
- **Verified in the browser** at 375px and 1280px, in light and dark:
  - main path, ambiguous "bags", an unresolved latex-paint and mattress result, and the same items on Dec 12 vs. Nov 28
  - no horizontal scroll, including with text enlarged to 150% via the root font size
  - a green focus ring on the keyboard path, and choosing a one-tap option with Space
  - secondary-text contrast of at least 6.9:1 (light) and 7.7:1 (dark)
- **Before and after screenshots:** `docs/screenshots/v4-checklist/`.
- **Tests:** 77 pass. New ones cover visit days, closures, holidays, closing-time ordering, past-day
  refusal, stop reading order, and the "same items, two days, two plans" demo.
- **New research:** `docs/NJ-EXPANSION-SCOPE.md`. Middlesex/Old Bridge is the verified second-town
  candidate. Mercer has no county dates left in 2026.

## Earlier (v3, 2026-11-09)

- **One-tap choice buttons:** when DropDay asks, the likely answers appear as big buttons
  ("Plastic bags" / "Cardboard or paper" / "Something else"). Tapping one fills the row and marks it Ready.
- **Look-alike rule:** the app asks instead of pre-filling when the top two guesses are a look-alike
  pair (plastic ↔ paper bags, laptop ↔ paper notebooks, paint ↔ paint chemicals, motor oil ↔ cooking oil).
  The rule was chosen by `train.py` on validation data. "sack" now counts as ambiguous, like "bag".
- **Model v3:** 441 synthetic phrases (70 added). Settings unchanged.
  - **Fresh locked holdout v3:** top choice 85/88 for v1, v2 and v3 alike, keyword 63.
  - **Wrong pre-fills there:** v3 0, v2 1.
  - **Fresh tricky inputs safe:** v3 16/17, v2 15/17.
  - **Decision rule:** said ship v3.
  - **Caveat:** more data alone didn't change the top choice on fresh phrases. Details in `results/MODEL_REPORT.md`.
- **Additions inspired by past winners:**
  - a "Verified destinations: X of Y items" summary
  - "Rules last checked" with a warning after 90 days
  - a **Download trip checklist** button
  - Chesterfield's 2025 recycling numbers in the pitch
- **Submission kit:** `SUBMISSION.md` has the official rules checklist and a draft Devpost
  write-up. The repo and video are still **to do**, and missing either makes the entry ineligible.
- **Tested:**
  - 59 unit tests pass.
  - `python train.py` and `python evaluate.py` run end to end.
  - Browser at 375px: "bags" and "paint remover gel" show buttons, tapping fills the row, the trip
    plan shows the new summary rows, and the download button appears (I didn't save a file).

**Next useful step:** run Part A of `VOLUNTEER-PROTOCOL.md`. Real phrases from people kept out
of training are the only way to know whether the model works beyond authored data. Then
create the public repo and record the video.

---

## Earlier status (v2, 2026-11-08/09)

## What works

- **Full flow:** add items → the model suggests each one → the user confirms or corrects it →
  follow-up question for paint and batteries → trip plan.
  - The trip plan has a summary first (stops and the shared regular-hours window), then one card
    per stop: address, directions, regular hours, what to bring, notes, and sources with check dates.
- **Safeguards (new):**
  - Nothing is pre-filled when the top model score is below 0.55.
  - "bags", "notebook" and "oil" always ask which item is meant.
  - Paint and batteries still ask for their type.
  - Unsupported or unclear items stay under "Needs checking", out of the trip.
- **Model v2:** the same TF-IDF + logistic regression settings as v1, retrained on 371 synthetic
  starter phrases (275 original plus 96 gap-fill).
  - Settings and the pre-fill rule were chosen by `train.py` with grouped cross-validation
    (seeds 42, 43, 44) on training data only.
- **Design polish (from the Website Design Vault brief):**
  - Warm neutral page, one deep green action color, and one primary button per step.
  - Each item has its status tag beside it and can be edited in place.
  - Readable stop cards at phone width, with light and dark themes.
  - Screenshots are in `docs/screenshots/`. The "before" ones are dark mode and the "after" ones are mostly light.
- **Rules:** unchanged. Two facilities and 10 item types from the township brochure and county pages, checked 2026-11-08.

## What was tested (2026-11-08/09)

- **Baseline reproduced** before any edits: 80/89 top choice, keyword 66/89, 64/67 pre-fills
  correct, 13/15 clarify cases safe. Frozen in `baseline/v1-2026-11-08/`.
- **`python train.py`:** no candidate beat v1's settings by 1 point (best 77.7% vs 77.3%), so v1
  settings were kept. Chosen rule: score ≥ 0.55. The margin rule added nothing.
- **`python evaluate.py`** (full numbers in `results/MODEL_REPORT.md`):
  - **Locked authored holdout:** shipped 78/88 vs original 75/88 vs keyword 59/88. Wrong pre-fills 2 vs 3 vs 7.
  - **Retraining:** fixed 3 holdout phrases and broke none (McNemar p = 0.25, not conclusive).
  - **Original test set (regression only):** 80/89 for both models.
  - **Ambiguous and unsupported inputs, handled safely:** 15/15 on the seen set (was 13/15) and 16/17 on the locked set (was 13/17).
- **`python -m unittest`:** 48 tests pass. Gradio prints a harmless `ResourceWarning` about an event loop.
  New tests cover:
  - "bags", "notebook" and "oil" asking
  - paint and battery subtype questions
  - no probability wording in the UI
  - HTML escaping of user text
  - row status updates
  - locked-file hashes
  - the phrase-family splitter
- **Browser, at 375px phone width:**
  - The three-item example: the paint question blocks the plan, then Oil-based gives 2 stops with a shared window.
  - An ambiguous "bags" item asks first; choosing Plastic bags marks it Ready and adds it to the township stop.
  - The mattress stays under "Needs checking".
  - Checked in both light and dark themes, with no horizontal scrolling.
  - No console errors during use. Each server restart logs one `ERR_INCOMPLETE_CHUNKED_ENCODING` from the cut connection.
- **Not checked:** full keyboard-only navigation, or a contrast tool on every color pair.
- **Not done:** both studies in `VOLUNTEER-PROTOCOL.md`. Their results tables are blank.

## Still failing

The shipped app still pre-fills these wrong answers:

- "paper bags from the grocery store" → plastic bags
- "leaves in paper bags" → cardboard/paper
- "an old comforter" → electronics
- "paint remover gel" → paint
- "a bottle of used cooking oil" → motor oil
- "spray cans" → chemicals

See `results/MODEL_REPORT.md`.

## Next useful step

1. **Run Part A of `VOLUNTEER-PROTOCOL.md`.** Collect anonymous phrases from 10–20 people, with
   even-numbered people kept out of training. Lock `data/volunteer_holdout.csv`, retrain, and
   rerun `python evaluate.py`. That gives the first real-world accuracy number.
2. **Run Part B** (timing DropDay vs. the official pages) for the impact criterion.
3. **App idea to try next:** when a line names a container *and* a material ("paper bags",
   "cooking oil"), show the two closest items as one-tap buttons instead of a pre-filled dropdown.
4. Call the county facility (609-499-5200) about latex paint and update `data/rules.json`.
5. Record the demo video with `DEMO.md`, **by Sat Dec 12, 2026** (the last Old Bridge paint day on file).
6. When Middlesex publishes its 2027 schedule, add the new paint and county-event dates to
   `data/rules_old_bridge.json` and re-check its sources.

## Notes for the next session

- **Run:** `source .venv/bin/activate && python app.py`. **Retrain:** `python train.py`, then `python evaluate.py`.
- Model and rules are separate on purpose: `model.py` never reads `rules.json`.
- `data/test.csv`, `data/clarify_cases.csv` and the `holdout_v2` files are locked (see `tests/test_data_integrity.py`).
  They've been seen now, so if you add training phrases because of a failure in them, write a new locked holdout first.
- Graphify indexing was deferred (small repo). Alternative ideas from the earlier chat
  (School Swap Shelf and others) are not part of DropDay.
