# DropDay timeline to the deadline (written 2026-11-09)

**Deadline:** Sun Dec 20, 2026, 9:00 PM PST, which is midnight going into Mon Dec 21 in New Jersey.
**Aim to submit Sat Dec 19,** so a broken upload or a slow internet night can't cost the project.

## Making the data stronger without photos

The text model stays paused until real volunteer phrases arrive. Training it again on phrases we
write ourselves wouldn't prove anything new. The data that *can* get stronger right now is the
**town rules**, plus the **volunteer data** that will test the model honestly.

Ranked by how much each one helps:

| # | What | Why it matters | Who |
|---|---|---|---|
| 1 | **Old Bridge's open rules.** *Done 2026-11-09 from official pages:* brush and leaves need no trip. **Still open: plastic bags and empty aerosol cans.** Ask Old Bridge recycling, (732) 721-5600 ext. 6107, or email Recycling@oldbridge.com. | Old Bridge places only 2 of the 4 demo items, because of the bags. An answer, written down with a date and the job title of whoever answered, can raise that number. | You call or email; I update `data/rules_old_bridge.json` |
| 2 | **Latex paint in Chesterfield.** *Done 2026-11-09:* the county PDF lists it as accepted, so it's routed now. **Optional call:** 609-499-5200, to ask about aerosol cans that aren't empty and about cooking oil. | Turns two "check first" answers into real ones. | You call; I update |
| 3 | **Plan for dates that expire.** The Middlesex hazardous waste day on **Nov 15** is the last 2026 date on file, and the last Old Bridge paint day is **Dec 12**. | After those dates the app correctly says "no date on file". Check for 2027 dates in early December, and record the demo by Dec 12. | Me, with sources |
| 4 | **Add items real people mentioned.** *Done 2026-11-09:* **Aerosol or spray can** added for both towns. Cooking oil (Old Bridge only) and tiles (no drop-off in either town) were left out. | Only add an item if *both* towns' official pages cover it. Otherwise it stays "Something else", with the township contact. | Me, from official pages only |
| 5 | **Volunteer phrases (Part A).** | The first honest accuracy number. Odd-numbered people's phrases can then be added to training and the model tested on the even-numbered people. | Volunteers |
| 6 | **Timed test (Part B).** | The only real "impact" number: time and correct answers, official pages vs DropDay. | Volunteers |

**Not doing:** writing more phrases to fake a bigger dataset, guessing at rules, or adding a third town.
The judge hook is about two towns done carefully.

## Week by week

### Week 1 (Nov 9–15): rules and recruiting
- Call or email Old Bridge recycling about plastic bags and empty aerosol cans (item 1). Write down
  the date, who answered (job title only), and what they said.
- Ask your first volunteer (R01) which words go with which photo.
- Line up people for Part A and Part B. Codes only, no names.
- Ask two people for the phone photos.
- Me: research items 3 and 4 from official pages, and update the rules files only where a source confirms it.

### Week 2 (Nov 16–22): first real data
- Run Part A with as many people as you can, aiming for 10–20 in total. Use one numbered answer per photo.
- Run **one** practice Part B session to check the timing kit works.
- Me: add any confirmed rule answers and rerun the tests.

### Week 3 (Nov 23–29): Thanksgiving week (Thu Nov 26)
- Family gatherings are the easiest place to find volunteers. Run Part B with 6–10 people:
  each one plans a trip with the official pages and with DropDay, with a 10-minute limit.
- Finish the Part A collection.
- Collect the phone photos if they haven't come in.

### Week 4 (Nov 30–Dec 6): measure
- Me:
  - lock the volunteer holdout (even-numbered people) before anyone looks at it;
  - score the shipped v8 model (and v3, for comparison) on it, the first real-world number;
  - add odd-numbered people's phrases to training only if that doesn't make the holdout worse;
  - score the phone batch once;
  - fill in the Part B results table from the real timing sheets;
  - re-check all 21 county hazardous waste pages (`data/nj/county_hhw.json`) for 2027 dates: a county shows in the app once it has an item list and a date ahead;
  - re-check every rule source and look for 2027 dates.
- **Feature freeze Sun Dec 6.** After this, only fixes.

### Week 5 (Dec 7–12): record
- Rehearse the two-town demo in `DEMO.md` twice.
- **Record the video by Sat Dec 12**, while the Old Bridge paint date is still upcoming.
- Use only numbers that were actually measured.

### Week 6 (Dec 13–19): package and submit
- Create the public repo using the checklist in `SUBMISSION.md`. Volunteer files, photos and models stay out.
- Do a clean install on a fresh folder and follow the README exactly.
- Final read of the submission text. **Submit Sat Dec 19.**

### Sun Dec 20: buffer only
Fix only something broken. No new features.

## If time runs short, cut in this order
1. Photo suggestions (manual photo picks already work).
2. Retraining with volunteer phrases (v8 stays as it is).
3. New rule items (item 4).

**Keep:** the timed test, the two-town demo video, and honest numbers.
