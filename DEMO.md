# DropDay demo script (2–3 minutes)

> **Same pile of stuff. Two NJ towns. Two different plans.**

The video opens with that. One pile, one Saturday (**Sat, Dec 12, 2026**), two verified towns.
The items stay the same, so every difference on screen comes from official local rules.

**Record on or before Sat, Dec 12, 2026.** Old Bridge's paint days in the rules file come from the
county's 2026 guide, and Dec 12 is the last one. After that date the live app correctly says "No
confirmed date found" for paint in Old Bridge. Then use the dated screenshots
([below](#after-dec-12-dated-screenshot-fallback)).

## The result judges should see

Rehearsed live in the local app on **2026-11-09**, and again on **2026-11-11** after the interface
pass (including the side-by-side comparison), using the same four lines and the same answers:

| Sat, Dec 12 | Stops | Items placed (verified rules) | Go | Not placed |
|---|---|---|---|---|
| **Chesterfield (08515)** | **2** | **4 of 4** | 8:00 AM–12:00 PM, when both are open | none |
| **Old Bridge (08857)** | **1** | **2 of 4** | 8:00 AM–12:00 PM | **Both bag lines → "Needs checking"** |

The "items placed" line sits right under the stop count in the app. So Old Bridge's "1 stop" reads
together with "2 of 4 items placed". It's fewer stops because DropDay **won't guess** for the bags,
not because the trip is easier. Old Bridge's center lists reusable cloth bags, not plastic bags, and
Middlesex says plastic film doesn't go in recycling bins. DropDay gives the township's phone number instead.

## Script

**0:00–0:15 Hook.**
"Same pile of stuff. Two New Jersey towns. Two different plans."

**0:15–0:40 The pile (Chesterfield).**
1. In step 1, click *Town or ZIP code*, type **08515** and press Enter. The note shows a **Verified town**
   chip and says DropDay has verified trip planning here. "Just a ZIP. It never asks for a street address."
2. In step 2, type the pile, one per line:
   ```text
   a dead Chromebook
   the plastic bags my groceries came in
   half a can of paint
   bags
   ```
3. Press **Suggest items**. The page moves to step 3. "The model reads everyday wording. It knows a
   dead Chromebook is a laptop."

**0:40–1:00 One clarification.**
- On **"bags"**: "This could be plastic or paper, and they go to different places, so DropDay asks
  instead of guessing." Tap **Plastic bags**.
- On the paint, pick **Oil-based**. The line above the rows now says **All 4 items are ready**.
  Answer these *after* suggesting, because pressing Suggest items again starts the list over.

**1:00–1:30 The Chesterfield trip, and one official source.**
In step 4, set **Visit day** to **Sat, Dec 12** and press **Make my trip plan**.
- Read the green sign: "**2 stops. 4 of 4 items placed.** Go between 8 and noon, when both are open."
- On Stop 1 (Burlington County Household Hazardous Waste Facility), open **Official sources**: "Every
  stop links to the official page it came from, with the date I checked it." Optionally click it.

**1:30–2:00 Same pile, different town.**
Click **Compare towns** beside the sign (or scroll under the plan) and press **Compare with Old Bridge
Township**. Change nothing else.
- The two towns appear side by side. "**Chesterfield: 2 stops, 4 of 4. Old Bridge: 1 stop, but only
  2 of 4 items placed.** The recycling center takes the Chromebook, and Dec 12 is its 2nd-Saturday paint day."
- Press **Show Old Bridge Township's full plan** and scroll to **Needs checking**: "Old Bridge doesn't
  list plastic bags, so DropDay won't make up a drop-off. It gives you the number to call."
- Typing **08857** in the town box and pressing Enter does the same switch, if you'd rather show that.

**2:00–2:15 Verified vs. directory.**
Type **08648** (Lawrence, Mercer County). "Two towns are verified. Every other New Jersey town gets
**Directory only**: the official links, with no guessed stops or hours. It still shows the county's
hazardous waste program, and when the county hasn't posted 2027 dates it says so instead of guessing." Then type **Toms River**
with the same pile: "In four counties DropDay can still plan the hazardous waste part at county
level, from the county's own page. The paint and the Chromebook get a stop; the bags stay under
Needs checking, because that's a town rule DropDay hasn't verified."

**2:15–2:40 Under the hood (say it plainly).**
- "The model only names the item. Where it goes comes from a rules file per town, with sources and check dates."
- "On 88 test phrases locked before training, it picked the right item 85 times. Keyword matching got 63.
  When it pre-filled an answer, it was right 78 of 78 times."
- "**I wrote those test phrases myself.** On later sets I wrote to target its weak spots, it did worse,
  for example 32 of 47. Real people's wording is the next test."

**2:40–3:00 Impact and what's next.**
"Success means more people pick the right place, at a time it's open, faster than with the official
pages." If the volunteer test has been run, show the table below. **If not, say it's planned and show nothing.**

## Volunteer results (Part B)

Fill this **only** from `python scripts/summarize_part_b.py` after real sessions (kit page 7 →
`volunteer/timing_YYYY-MM-DD.csv`). Leave it blank otherwise.

| Method | People (n) | Correct destinations | Valid visit time | Median time | Timeouts (10 min) |
|---|---|---|---|---|---|
| Official pages | | | | | |
| DropDay | | | | | |

## Before recording: checklist

- [ ] Date is **on or before Dec 12, 2026** (otherwise use the screenshot fallback).
- [ ] Re-check the five official links on kit page 5. If an hour or date changed, stop and update the rules file first.
- [ ] `python app.py`, open http://127.0.0.1:7860. Use a clean browser window at about 1100 px wide and zoom 110–125%.
- [ ] Do one dry run of both towns. Confirm **2 stops · 4 of 4** and **1 stop · 2 of 4**.
- [ ] Close other tabs and notifications. Hide bookmarks. Nothing personal on screen.
- [ ] Record the screen and your voice with QuickTime (File → New Screen Recording), keep it under 3:00.
- [ ] Watch it once before uploading. Check that the stop counts, the source link and "Directory only" are readable.
- [ ] Upload to YouTube or Vimeo as **Unlisted** until you're ready to submit.

## After Dec 12: dated screenshot fallback

[docs/screenshots/demo-fallback-2026-11-22/](docs/screenshots/demo-fallback-2026-11-22/README.md) has
six pictures of the current page, captured on **2026-11-22** planning Sat, Dec 12: the clarification,
Chesterfield's plan, the two towns side by side, Old Bridge's plan, its "Needs checking" bags, and the
Directory-only page. Each one has a strip at the bottom saying when it was captured, so the date is
on screen when you show it. The folder also has the whole page for each town's plan.

If the page or the rules change before you record, retake them with
`python scripts/capture_demo_fallback.py docs/screenshots/demo-fallback-YYYY-MM-DD`. The script saves
nothing unless the page shows 2 stops, 4 of 4 for Chesterfield and 1 stop, 2 of 4 for Old Bridge.

The live app still works after Dec 12 (checked by simulating Dec 14):
- **Chesterfield, Sat Dec 19:** 2 stops, 4 of 4 placed.
- **Old Bridge, Sat Dec 19:** 1 stop, 1 of 4 placed. The paint shows "No confirmed date found in the
  next two months", which is honest but a weaker demo.

## Backup beats (for questions)

**Photo instead of words (optional, about 15 seconds).** In step 2, open **Add an item from a photo** and
upload a photo of a battery. It becomes a row named "Photo 1".
- **Say it plainly:** "Photo suggestions are switched off until they pass a test on real phone photos, so
  I pick the item myself." Pick **Battery**, then **Rechargeable**.
- **Same item, two towns:** in Chesterfield it goes to the county hazardous waste facility. In Old Bridge
  it goes to the township recycling center. Checked in the local app on 2026-11-09.
- **Don't quote** the 18/22 Commons pilot as accuracy. It's an exploratory test on internet photos,
  not on phone photos.

Checked with the planner on 2026-11-09:

- **Old Bridge, Sun Nov 15:** 1 stop, the Middlesex County household hazardous waste day (8 AM–2 PM)
  for the paint. The Chromebook can't go that day (the center is closed Sundays); next confirmed date **Tue, Nov 17**.
- **Ambiguous ZIP:** **08060** spans several towns, so DropDay asks which one. **Lawrence** asks for
  the county, because two NJ towns share the name.
- **Chesterfield, one town, two days:** Sat, Nov 28 or Sat, Dec 26 is 1 stop (the township drop-off
  has a published holiday closure); the Chromebook and bags show "can't go on this day" with the next opening.
