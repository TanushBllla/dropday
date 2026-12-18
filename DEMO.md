# OneTrip demo script (about 2:55, under 3 minutes)

> **Same pile of stuff. Different towns. Different plans.**

One pile, one Saturday (**Sat, Dec 19, 2026**), four places: **Chesterfield, NJ**, **Toms River, NJ**,
**Honolulu, HI** and **Austin, TX**. The items and answers never change, so every difference on screen
comes from official local policies.

**Talk over the whole video.** Record your screen and your voice together. Say what you're doing and why
it matters as you click; don't read the screen word for word. You don't need to show your face.

**When to record:** **Thu, Dec 17 to Sat, Dec 19, 2026**, with **Sat, Dec 19** as the visit day. On
**Sun, Dec 20** that date is no longer offered: leave **When do you want to go?** on **Any day** (regular hours)
and do one dry run first, because the plans then show weekly hours and the stop order can change. Don't
pick Dec 26 or Jan 2: Chesterfield's township drop-off is closed both days.

## The result judges should see

Planned with the app's own planner on **2026-12-17**, same four lines and answers, visit day Sat, Dec 19:

| Place (type this) | Badge | Stops | Items sorted | What happens |
|---|---|---|---|---|
| **Chesterfield, NJ (08515)** | Ready to plan | **2** | **4 of 4** | Paint → Burlington County Household Hazardous Waste Facility. Chromebook and both bag lines → Chesterfield Township Recycling Drop-off Site. Go 8:00 AM–12:00 PM, when both are open |
| **Toms River, NJ (08753)** | Ready to plan | **2** | **2 of 4** | Chromebook → the township's Recycling Convenience Center. Paint → Ocean County Northern Recycling Center. Both bag lines → **Needs checking** (the county's centers don't list plastic bags; it names a store the county points to, Stop & Shop, and the township's phone number). Go 7:30 AM–3:00 PM |
| **Honolulu, HI (96813)** | Ready to plan | **1** | **4 of 4** | Chromebook → Keʻehi Transfer Station, 7:00 AM–6:00 PM. Bags and paint → **No trip needed**: the city says plastic bags go in the gray trash cart, and oil-based paint can be dried out and thrown in the trash |
| **Austin, TX (78701)** | **Statewide guidance** (amber) | **0** | **0 of 4** | No local stop. Each item says which official Texas program takes it (for example TexasRecyclesComputers.org for the Chromebook) and gives the state's phone number |

Toms River places fewer items because OneTrip **won't guess**, not because the trip is easier. Austin
gets no stop because OneTrip hasn't read Travis County's own pages yet, and it says so.

## Script

Spoken lines are in quotes. Timing assumes about 150 words a minute plus a couple of seconds per click.

**0:00–0:12 Hook.**
"Same pile of stuff. Different towns. Different plans. Paint, a dead laptop and plastic bags each take a
different trip, and the policies are spread across a dozen official pages."

**0:12–0:35 The pile (Chesterfield, NJ).**
1. In step 1, click **Town or ZIP code**, type **08515** and press Enter. A green **Ready to plan** badge
   appears. "Just a ZIP code. No home address."
2. In step 2, type the pile, one per line:
   ```text
   a dead Chromebook
   the plastic bags my groceries came in
   half a can of paint
   bags
   ```
3. Press **Suggest items**. "A small machine learning model reads everyday wording. It knows a dead
   Chromebook is a laptop."

**0:35–0:52 One clarification.**
- On **"bags"**: "Plastic or paper? They go to different places, so OneTrip asks instead of guessing."
  Tap **Plastic bags**.
- On the paint, pick **Oil-based**.
  Answer these *after* suggesting: pressing Suggest items again starts the list over.

**0:52–1:15 The Chesterfield trip, and one official source.**
In step 4, set **When do you want to go?** to **Sat, Dec 19** and press **Make my trip plan**.
- Read the sign: "**2 stops. 4 of 4 items sorted.** Go between 8 and noon, when both are open."
- On Stop 1 (Burlington County Household Hazardous Waste Facility), open **Official sources**: "Every
  stop links to the official page it came from."

**1:15–1:40 Same pile, next county (Toms River, NJ).**
Click **Change town** under the sign, type **08753** and press Enter. Change nothing else: the items,
answers and day carry over and the plan updates by itself.
- "**Also 2 stops, but only 2 of 4 items sorted.** The Chromebook goes to the township's center, the
  paint to the county's."
- Scroll to **Needs checking**: "Ocean County's centers don't list plastic bags, so OneTrip won't make up
  a drop-off. It names the store the county points to, Stop & Shop, and who to call."

**1:40–2:00 Same pile, 5,000 miles away (Honolulu).**
Change town to **96813**.
- "**1 stop.** Honolulu says the bags go in the trash cart and dried-out oil paint can go in the trash,
  so OneTrip says **No trip needed** for them."

**2:00–2:20 How far it reaches (Austin, TX).**
Change town to **78701**.
- "OneTrip has local plans for **12,143 towns and county areas in 29 states**. Everywhere else, like
  Austin, it shows **Statewide guidance**: the official Texas programs, but **no stop**, because it
  hasn't read the county's pages yet and won't invent one."

**2:20–2:45 Under the hood (say it plainly).**
- "The model only names the item, and you confirm it. Where it goes comes from each town's policy file,
  never from the model."
- "On 62 new test phrases locked before training, it got 54 right. It's weaker on one outside word list,
  and it hasn't been tested with real people yet. The README explains every check, including the ones
  it failed."

**2:45–2:55 Close.**
"OneTrip: one list, one trip, from official local policies. The right place, at a time it's open,
without reading a dozen pages first."
If the volunteer test has been run, show the table below. **If not, show nothing and don't mention results.**

## Volunteer results (Part B)

Fill this **only** from `python scripts/summarize_part_b.py` after real sessions (kit page 7 →
`volunteer/timing_YYYY-MM-DD.csv`). Leave it blank otherwise.

| Method | People (n) | Correct destinations | Valid visit time | Median time | Timeouts (10 min) |
|---|---|---|---|---|---|
| Official pages | | | | | |
| OneTrip | | | | | |

## Before recording: checklist

- [ ] Date is **Dec 17–19, 2026** (visit day Sat, Dec 19). On Dec 20, use **Any day** instead and do a dry run.
- [ ] `python app.py`, open http://127.0.0.1:7860. Use a clean browser window at about 1100 px wide and zoom 110–125%.
- [ ] Wait until the page finishes loading (about 30 seconds after `python app.py` starts), then reload it.
- [ ] Do one dry run of all four places. Confirm **2 stops · 4 of 4** (Chesterfield), **2 stops · 2 of 4** (Toms River),
      **1 stop · 4 of 4** (Honolulu) and **Statewide guidance, 0 stops** (Austin).
- [ ] Close other tabs and notifications. Hide bookmarks. Nothing personal on screen.
- [ ] Record the screen and your voice: press **Cmd+Shift+5**, pick **Record Selected Portion**, and under
      **Options** choose your microphone. Keep it under 3:00.
- [ ] Watch it once before uploading. Check that the stop counts, the source link and the amber "Statewide guidance" badge are readable.
- [ ] Upload to YouTube or Vimeo as **Unlisted** until you're ready to submit.

## Older material

The pictures in [docs/screenshots/demo-fallback-2026-11-22/](docs/screenshots/demo-fallback-2026-11-22/README.md)
show the earlier pair (Chesterfield and Old Bridge on Sat, Dec 12). That date has passed, so don't use
them as the demo; the live app works for the Dec 19 plan above.

## Backup beats (for questions)

**Directory only (New Jersey), about 10 seconds.** Type **08619** (Hamilton, Mercer County). Hamilton's website
blocked automated reading, so it gets **Directory only**: the official links plus the county's hazardous waste
program, never guessed stops or hours. "OneTrip plans full trips in 534 of New Jersey's 565 towns."

**Model history, if asked.** The earlier v8 model got 95% of 239 Brisbane item names right; the shipped v9 adds
five item types and is weaker on Brisbane's unchanged rows (9 wrong pre-fills vs 3). Brisbane isn't a fresh test
any more. Details: README and results/v9_report.md.

**A third county (Sussex), about 15 seconds.** Switch the town to **Newton** with the same pile and
Sat, Dec 19. Newton's own Recycling Center takes the Chromebook and both bag lines (1 stop, 3 of 4).
The paint is under **Not possible on Sat, Dec 19**: Sussex County takes oil-based paint only at its
hazardous waste days, and OneTrip names the next one, **Sat, Jun 5, 2027**, more than two months
away. "It won't send you somewhere that isn't open."

**Phone camera, if you want it.** Start the app with `python app.py --phone`. In step 2, click the
QR-code icon next to Upload and Camera, scan it with your phone, and take a photo of the paint can. It shows up
on the computer as "Photo 1" a second or two later. Film the computer screen and say "the photo came from my
phone". Your phone and computer need to be on the same Wi-Fi.

**Snap a photo instead of typing (about 20 seconds).** In step 2, under **Or snap a photo (optional)**,
upload a phone photo of a paint can or a battery. It becomes a row named "Photo 1" with a suggestion, and
OneTrip still asks the paint or battery type.
- **Say it plainly:** "Photos are optional. The photo model only suggests, I confirm it, and it hasn't been
  tested on phone photos yet, so the app says so right here." Point at the amber **still in testing** chip.
- **Do say:** it's a pretrained image network plus a scikit-learn logistic regression, trained on about
  9,100 reviewed photos in seven categories.
- **Several items in one photo (optional):** a photo of, say, a laptop and a paint can side by side gives one row
  for each. Items the trained model doesn't know (tires, bulbs, bottles) show up as one-tap choices. Say: "a published
  detector finds the items, and I confirm each row." Don't call it tested on real piles: it was only tried on collages.
- **Don't quote** 92.4% as real-world accuracy. Those test photos come from the same datasets as the
  training photos. Try your photo in the app before recording, and if it guesses wrong, show yourself
  correcting it: that's the point of the confirm step.

**Ambiguous ZIP:** **07860** spans eight towns (seven in Sussex, one in Warren), so OneTrip asks which one. **Lawrence** asks
for the county, because two NJ towns share the name.
