# OneTrip demo script (2–3 minutes)

> **Same pile of stuff. Two NJ towns. Two different plans.**

The video opens with that. One pile, one Saturday (**Sat, Dec 19, 2026**), two verified towns in
two different counties: **Chesterfield** (Burlington County) and **Toms River** (Ocean County). The
items stay the same, so every difference on screen comes from official local policies.

**Talk over the whole video.** Record your screen and your voice together, and say what you're doing
and why it matters as you click. Don't read the screen word for word. You don't need to show your face.

**When to record:** any day from **Tue, Dec 15 to Sat, Dec 19, 2026**, with **Sat, Dec 19** as the
visit day. If you record on **Sun, Dec 20**, Dec 19 is no longer offered. Leave the visit day on
**Any day (show regular hours)** instead: the stop and item counts below stay the same, but the plan
shows weekly hours instead of a checked date. With Any day, Chesterfield's stops swap order (the
county hazardous waste facility is Stop 2) and the sign lists weekly times: say "Both are open
Saturday 8 to noon" and open **Official sources** on Stop 2 instead. Don't pick Dec 26 or Jan 2: Chesterfield's township
drop-off is closed both days, so its trip drops to 1 of 4.

## The result judges should see

Planned with the app's own planner on **2026-12-15** (simulated), for the same four lines and answers:

| Sat, Dec 19 | Stops | Items sorted | Go | Not placed |
|---|---|---|---|---|
| **Chesterfield (08515)** | **2** | **4 of 4** | 8:00 AM–12:00 PM, when both are open | none |
| **Toms River (08753)** | **2** | **2 of 4** | 7:30 AM–3:00 PM, when both are open | **Both bag lines → "Needs checking"** |

- **Chesterfield:** the paint goes to the Burlington County Household Hazardous Waste Facility. The
  Chromebook and both bag lines go to the Chesterfield Township Recycling Drop-off Site.
- **Toms River:** the Chromebook goes to the Toms River Township Recycling Convenience Center. The
  paint goes to the Ocean County Northern Recycling Center in Lakewood. The bags go to "Needs
  checking": Ocean County says plastic bags aren't accepted in curbside recycling, and its centers
  don't list them. OneTrip names the stores the county points to (Stop & Shop) and the township's
  phone number instead of making up a drop-off.

The "items sorted" line sits right under the stop count. So Toms River's "2 stops" reads together
with "2 of 4 items sorted". It places fewer items because OneTrip **won't guess**, not because the
trip is easier.

## Script

**0:00–0:15 Hook.**
"Same pile of stuff. Two New Jersey towns. Two different plans."

**0:15–0:40 The pile (Chesterfield).**
1. In step 1, click *Town or ZIP code*, type **08515** and press Enter. The note shows a **Ready to plan**
   chip. "Just a ZIP. A street address is optional."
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
- On **"bags"**: "This could be plastic or paper, and they go to different places, so OneTrip asks
  instead of guessing." Tap **Plastic bags**.
- On the paint, pick **Oil-based**.
  Answer these *after* suggesting, because pressing Suggest items again starts the list over.

**1:00–1:30 The Chesterfield trip, and one official source.**
In step 4, set **Visit day** to **Sat, Dec 19** and press **Make my trip plan**.
- Read the sign: "**2 stops. 4 of 4 items sorted.** Go between 8 and noon, when both are open."
- On Stop 1 (Burlington County Household Hazardous Waste Facility), open **Official sources**: "Every
  stop links to the official page it came from, with the date it was checked."

**1:30–2:00 Same pile, different town.**
Scroll back to step 1 (or click **Change town** under the sign). Type **08753** (Toms River) and press
Enter. Change nothing else: the items, your answers and the visit day carry over, and the plan
updates by itself.
- "**Toms River: also 2 stops, but only 2 of 4 items sorted.** The Chromebook goes to the township's
  own center, and the paint goes to the county's center in Lakewood."
- Scroll to **Needs checking**: "Ocean County's centers don't list plastic bags, so OneTrip won't
  make up a drop-off. It tells you where the county says to take them, stores like Stop & Shop, and
  gives you the township's number."
- Don't use the **Compare towns** button for this: it compares with Old Bridge, whose paint days
  ended Dec 12, so that side-by-side is weaker now.

**2:00–2:15 How far it reaches.**
"OneTrip plans full trips in 146 New Jersey towns: every town in Monmouth, Ocean and Sussex counties,
35 of Burlington's 40, and Old Bridge." Then type **08648** (Lawrence, Mercer County): "Towns I
haven't verified never get guessed town stops or hours. Most get **Directory only**: the official
links, plus the county's hazardous waste program. When the county hasn't posted 2027 dates, it says
so." Optionally type **Beverly** (Burlington County): "In some counties it can still plan the
county's hazardous waste site from the county's own page. The paint gets a stop. The county's
page doesn't say whether it takes the Chromebook, and the bags depend on town policies OneTrip doesn't cover
yet, so they stay under Needs checking."

**2:15–2:40 Under the hood (say it plainly).**
- "The model only names the item, and you confirm it. Where it goes comes from a rules file per town,
  with sources and check dates."
- "I tested it on 239 item names from Brisbane's public waste list that it never trained on. It was
  right 95% of the time, mostly because it now spots things OneTrip doesn't cover. My earlier model
  got 58%. On the items OneTrip does cover, it went from 86% to 94%."
- "It failed two of the checks I set for myself before shipping it: one by a single item, and one
  because it fills in answers less often than the old model. I explain both in the README. It still
  hasn't been tested on real people's wording. That's the next test."

**2:40–3:00 Impact and what's next.**
"Success means more people pick the right place, at a time it's open, faster than with the official
pages." If the volunteer test has been run, show the table below. **If not, say it's planned and show nothing.**

## Volunteer results (Part B)

Fill this **only** from `python scripts/summarize_part_b.py` after real sessions (kit page 7 →
`volunteer/timing_YYYY-MM-DD.csv`). Leave it blank otherwise.

| Method | People (n) | Correct destinations | Valid visit time | Median time | Timeouts (10 min) |
|---|---|---|---|---|---|
| Official pages | | | | | |
| OneTrip | | | | | |

## Before recording: checklist

- [ ] Date is **Dec 15–19, 2026** (visit day Sat, Dec 19). On Dec 20, use **Any day** instead.
- [ ] `python app.py`, open http://127.0.0.1:7860. Use a clean browser window at about 1100 px wide and zoom 110–125%.
- [ ] Do one dry run of both towns. Confirm **2 stops · 4 of 4** (Chesterfield) and **2 stops · 2 of 4** (Toms River).
- [ ] Close other tabs and notifications. Hide bookmarks. Nothing personal on screen.
- [ ] Record the screen and your voice: press **Cmd+Shift+5**, pick **Record Selected Portion**, and under
      **Options** choose your microphone. Keep it under 3:00.
- [ ] Watch it once before uploading. Check that the stop counts, the source link and "Directory only" are readable.
- [ ] Upload to YouTube or Vimeo as **Unlisted** until you're ready to submit.

## Older material

The pictures in [docs/screenshots/demo-fallback-2026-11-22/](docs/screenshots/demo-fallback-2026-11-22/README.md)
show the earlier pair (Chesterfield and Old Bridge on Sat, Dec 12). That date has passed, so don't use
them as the demo; the live app works for the Dec 19 plan above.

## Backup beats (for questions)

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
