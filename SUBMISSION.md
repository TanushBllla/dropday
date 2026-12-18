# Arbiter Hacks V1 submission kit

A checklist against the official rules, a draft write-up you can paste into Devpost, and what
past waste-app winners did. Read and edit everything before you submit. **Nothing here has been
published.** You decide when to make the repository public and upload the video.

## 1. Rules check

Checked against the official pages on 2026-11-09
([rules](https://arbiter-hacks-v1.devpost.com/rules), [overview](https://arbiter-hacks-v1.devpost.com/)).

| Requirement | Status |
|---|---|
| Students aged 13+, team of 1–4 or solo | Confirm for yourself |
| One submission, one track: **Theme Track: Rethinking Waste** | Planned |
| Primary purpose is waste reduction, sorting or recycling (not "bolted on") | Yes. The whole app routes items to the right disposal place |
| **Public code repository** (missing it = ineligible) | **To do.** This folder isn't a git repo yet. Follow the public repo checklist in section 4 |
| **Demo video, 2–3 minutes, on YouTube or Vimeo** (missing it = ineligible) | **To do.** Script in [DEMO.md](DEMO.md) |
| Written description: what it does, how you built it, what's next | Draft below |
| Theme Track paragraph: the waste problem and how you'd measure success | Draft below |
| Deadline | **Dec 20, 2026, 9:00 PM PST** (Dec 21, 12:00 AM EST). Submissions opened Oct 20, 2026; OneTrip was started Nov 8, 2026 |
| Late submissions are not judged | Aim to submit a few days early |

**Theme Track scoring (100 points):**

| Criterion | Points | What OneTrip shows | Gap |
|---|---|---|---|
| Impact on the waste problem | 35 | Routes items people commonly misplace (plastic bags, electronics, paint, oil, batteries) to verified places. It also keeps unsure or unsupported items out of the plan, and shows "X of Y items placed" next to the stop count | No measured impact yet. Run Part B of [VOLUNTEER-PROTOCOL.md](VOLUNTEER-PROTOCOL.md); the results table below stays blank until then |
| Technical execution | 25 | A trained text classifier, grouped cross-validation, locked holdouts, a keyword baseline, significance tests, 347 unit tests (model, rules, the five newest item types in every town, several items per photo, visit days, 534 verified towns, a sanity check of every county folder, town lookup, multi-item lines, an app-level regression suite, locked files, the Part B summary, the page's interactions), and a browser check that runs the whole page at phone and desktop widths. v4, v5 and v6 models were tried and held back by a pre-set promotion gate (results/v6_report.md) | OneTrip's own training and test phrases were written by me. Later rounds (v7, v8) were tested on city-written item lists (Toronto, Brisbane) that I labeled, and v3 got 54–58% there. v8 got 95% on Brisbane and shipped, although it missed two pre-set checks narrowly (stated in the write-up). v9 (shipped 2026-12-15) adds five item types and does worse on Brisbane's unchanged rows (88% right, 9 wrong pre-fills against v8's 3). Real phrases from people (Part A) are still needed |
| Feasibility | 20 | Real facilities and hours, source links with check dates, a warning when the rules get stale, a downloadable checklist, and free local hosting. Each town's rules are one JSON file; adding a town means verifying its facts, not retraining. Unverified NJ towns get the official county directory | Local plans for 12,143 places in 29 states and statewide guidance in all 50; 534 of 565 NJ towns verified, in all 21 counties; about 70% of item answers in the 17 newest counties are still "Needs checking" until counties post 2027 dates, and Old Bridge and Sayreville (Middlesex County). Not deployed (on purpose). Say how you would host it, for example on a free Hugging Face Space |
| Presentation and demo clarity | 20 | Demo script rehearsed in both towns on 2026-11-09 and again on 2026-11-11 with the new page: a four-step journey that works on a phone, and a side-by-side "same pile, two towns" comparison. Dated screenshot fallback retaken with the new page on 2026-11-11, plain-English reports | Record the video Dec 15–19 |

There are also **Best ML Usage** and **Best Pitch** prizes in the Theme Track. The measured
model comparison in [results/MODEL_REPORT.md](results/MODEL_REPORT.md) is the evidence for Best ML Usage.

## 2. Draft Devpost write-up

**Judging hook:** *Same pile of stuff. Two NJ towns. Two different plans.*

Four lines (a dead Chromebook, grocery plastic bags, half a can of oil-based paint, "bags"), one
Saturday, Dec 19, 2026. Planned with the app's planner on 2026-12-15:

| Sat, Dec 19 | Stops | Items placed with verified rules |
|---|---|---|
| Chesterfield Township (Burlington County) | 2 | 4 of 4 |
| Toms River Township (Ocean County) | 2 | 2 of 4: both bag lines go to "Needs checking", because Ocean County's centers don't list plastic bags |

Toms River places fewer items because OneTrip refuses to guess, not because the trip is easier. The
app shows the item count next to the stop count so that's visible. Script: [DEMO.md](DEMO.md). Record
Dec 15–19 with Sat, Dec 19 as the visit day; on Dec 20, use "Any day" (same counts).

**Coverage, stated plainly:**
- **All 50 states (added 2026-12-16).** Local plans from town or county official pages for 12,143 of 35,537 towns
  and county areas in 29 states (Delaware, Rhode Island and South Carolina at 100%; Hawaii, Ohio, Indiana, Vermont
  and New Jersey at 95–98%; Alabama lowest at 20%). Everywhere else gets statewide guidance: the state's official
  programs and where to look, with no stop planned. Full table in README.md.
- **Verified trip planning: 534 of New Jersey's 565 towns.** All 53 Monmouth County towns (the county's two Tinton Falls sites,
  plus town drop-offs where the town lists the item with an address and weekly hours), all 33 Ocean County towns,
  all 24 Sussex County towns, 35 of Burlington County's 40 towns (from each town's official 2026-27 brochure), and,
  added on 2026-12-15, 387 towns in the other 17 counties. Every fact was read by one agent and checked a second time
  by another, and a final audit re-read every planned town stop. Stops, hours, closures and eligibility come from
  official sources with check dates. In the 17 newest counties about 70% of item answers are "Needs checking",
  because most counties haven't posted 2027 dates and many town drop-offs open only on set Saturdays or by appointment.
- **Directory only: 26 towns** whose own websites blocked automated reading (listed in the README). They get links to
  the official county directory and coordinator, never town stops or town hours.
- **County-level hazardous waste trips: 5 towns** in Burlington County
  (added 2026-12-14). The trip covers only items the county's year-round site lists as accepted, with
  hours, published closures and a visit-day check, and is labeled "County level only". Everything else
  goes to "Needs checking" with the town's official links.
- **County hazardous waste program: all 21 counties.** Every directory-only town also sees its
  county's household hazardous waste program: who runs it, who may use it, and which of OneTrip's
  items the county's page lists. Dates or a site appear only for the 7 confirmed counties (Atlantic,
  Burlington, Camden, Monmouth, Morris, Ocean, Sussex). The other 14 (Bergen, Cape May, Cumberland, Essex, Gloucester, Hudson, Hunterdon, Mercer, Middlesex, Passaic, Salem, Somerset, Union and Warren) had no 2027 date
  posted, so they say "No upcoming dates posted yet. Check back in January." and give no date, time or
  place. All 21 county pages were re-read on Dec 14, 2026 and checked a second time by a separate
  agent; Passaic, Somerset and Middlesex blocked automated reading that day and keep their November checks.

**Tagline:** Type your junk in your own words. Get one drop-off trip.

**Theme Track: the waste problem and how we'd measure it.** Chesterfield Township recycled
1,035,750 pounds of paper, cardboard, bottles and cans in 2025, saving $52,979 in landfill
disposal fees (Burlington County, *Chesterfield 2026-27 Recycling Brochure*). The items that
*don't* belong in the curbside cart are harder. Plastic bags, electronics, textiles and brush go
to the township drop-off site. Oil-based paint, motor oil, chemicals and rechargeable batteries
go to the county hazardous waste facility in Florence. The two have different hours. The rules
are spread across a printed brochure and several county pages, so these items often end up in
the trash or the wrong cart, and a cart with plastic bags in it isn't collected at all. OneTrip
turns a messy list into one verified trip. We'll measure success with a timed test: volunteers
plan the same trips with the official pages and with OneTrip, and we compare how many pick the
correct facility and a time both stops are open, and how long it takes.

**What it does.** You enter your town or ZIP code (any of the 50 states) (a street address is optional) and type
what you're getting rid of, one item per line, in your own words. If a ZIP covers more than one
town, or two towns share a name, OneTrip asks which one you mean.
1. A machine-learning model suggests what each item is.
2. When it isn't sure, or a word could mean two things ("bags": plastic or paper?), it shows
   one-tap choices instead of guessing.
3. Paint and batteries get a follow-up question, because the type changes where they go.
4. Once you confirm, OneTrip uses your town's official township and county rules to build the trip:
   - an optional visit day, checked against published hours, closure dates, one-day county events
     and items taken only on set days (like Old Bridge's 2nd-Saturday paint day). When an item has
     more than one listed place, OneTrip picks the fewest stops open that day. When a town's own site is
     closed that day, the county site steps in if it takes the item. Otherwise a closed stop moves its items to "not possible", with the next confirmed date. Past events and holidays
     without published hours are never shown as confirmed.
   - a summary with the number of stops, how many of your items it could place, and the times all stops are open
   - one card per stop: address, directions, regular hours, what to bring, and the source with the date it was checked
   - a checklist you can download
5. Anything it can't verify stays out of the trip, with a number to call. Towns OneTrip hasn't
   verified get a "Directory only" page with official links (plus the county's hazardous waste program in every county, with dates only where the county has posted them) instead of a guessed plan.

**How we built it.**
- **Stack:** Python, scikit-learn and Gradio. No paid APIs, accounts or GPU.
- **Model:** TF-IDF word and character features with logistic regression. It only labels items;
  it never decides where anything goes. Official rules live separately, one JSON file per town,
  with source links and check dates.
- **Town lookup:** Census 2020 files for all 35,537 towns and county subdivisions in the 50 states and
  their ZIP codes, plus NJDEP's county directory for New Jersey's fallback.
- **Training data:** 660 phrases written for the project (219 added on 2026-12-15 for five new item types), plus 1,784 labeled item names from Toronto's public Waste Wizard list. The shipped model is v9 (results/v9_report.md).
- **How settings were chosen:** grouped cross-validation, so paraphrases never leak across splits.
  It also picked when the app should ask instead of guess.
- **How it was tested:** against a keyword baseline and the earlier model versions, on test sets
  that were hash-locked before each round of training.

**Results. These test phrases were written by me, not collected from real people.**
- **An earlier model (v3) vs. keyword matching**, on 88 phrases hash-locked before v3 was trained:
  the right item for 85 of 88 vs. 63 of 88. Of the answers the app pre-filled, 78 of 78 were correct.
  It asked instead of guessing on 16 of 17 tricky inputs.
- **Caveat:** I wrote that test set after seeing the previous version's mistakes, so it's authored
  evidence, not independent evidence.
- **On harder sets I wrote later to target its weak spots**, v3 does worse: 38 of 44, 22 of 40 and
  32 of 47 right. On the last one, keyword matching got 7 of 47. It pre-filled a wrong answer 2, 1 and
  3 times there. A gas dryer labeled as textiles is one example.
- **Three newer models (v4–v6) were each held back** by a promotion rule written before testing.
- **Independent wording check (2026-11-09).** Item names written by two city waste departments
  (Toronto's open Waste Wizard list, Brisbane's CC BY list), labeled by me before scoring:

  | Test | v3 (earlier) right | v3 wrong pre-fills |
  |---|---|---|
  | 905 Toronto names | 54% | 101 |
  | 239 Brisbane names | 58% | 22 |

  - **Why v3 struggles here:** it mostly can't tell when something is *not* covered. A plastic
    berry container gets "plastic bags".
  - **A staged model (v8):** word features plus small pretrained word embeddings, with Toronto names
    added to training. On Brisbane it got 95% right with 3 wrong pre-fills.
  - **v8 is shipped (2026-11-21), even though it narrowly failed two of my pre-set promotion checks:** one item short
    on Brisbane, and on my older phrase sets it asks more often and has 3 new wrong pre-fills. I chose it
    anyway because it's far better on wording I didn't write, and every suggestion is still confirmed by the user.
    v3 is kept for rollback.
  - **Details:** `results/v7_report.md`, `results/v8_report.md`.
- **Real-world testing with people: not run yet.** The volunteer table below is blank on purpose.

**Volunteer results (Part B).** Fill this only from `python scripts/summarize_part_b.py` after real sessions:

| Method | People (n) | Correct destinations | Valid visit time | Median time | Timeouts (10 min) |
|---|---|---|---|---|---|
| Official pages | | | | | |
| OneTrip | | | | | |

**Challenges.**
- Making the app admit uncertainty without asking about everything.
- Keeping every claim tied to an official source. For example, no official page says where an empty
  aerosol can goes in Old Bridge, so OneTrip sends that line to "Needs checking" instead of guessing.

**What's next.**
1. Collect anonymous phrases from volunteers, keeping some people completely out of training.
2. Run the timed trip-planning test.
3. Add more item types (cooking oil, furniture, small appliances). Bottles and cans, light bulbs, tires, scrap metal and appliances, and propane tanks were added on 2026-12-15.
4. Verify more towns, starting with other Middlesex towns that share the county's programs.
5. Show townships how to update their rules file.

## 3. What past winners did, and what OneTrip borrows

Arbiter Hacks V1 is the first Arbiter event. Its gallery isn't published, so there are no past
Arbiter winners. These are winners of similar waste-app hackathons:

| Project | Event and result | What stood out |
|---|---|---|
| [RecycLENS](https://www.fm.virginia.edu/employees/employeenews/2025/recycling-app-wins-prize.html) | HooHacks 2025, first place in sustainability | Photo → recycle, trash or compost. A clear contamination problem backed by a cited cost figure, and a roadmap including nearby recycling centers. No accuracy reported |
| [3RVision](https://dev.to/denyme24/we-came-we-coded-we-cleaned-the-planet-and-won-4ich) | A national open-innovation hackathon, first of 21 teams | Reuse, recycle or resell advice. A working live demo, a story-driven pitch, and a business model and roadmap. No accuracy reported |
| [SORTIQ](https://eng.lsm.lv/article/society/education/13.03.2023-sortiq-triumphs-at-women-in-tech-hackathon.a500600/) | Riga TechGirls hackathon 2023, main prize | ML app for disposing of household items responsibly |
| [TrashIt](https://www.santacruztechbeat.com/?p=37214) | CruzHacks 2019, second in an analytics category | ML app: recyclable, compostable or landfill |

**Patterns:**
- A concrete local problem.
- A live working demo.
- A short story-driven pitch.
- A clear "what's next".
- None of these write-ups reported tested accuracy.

**Applied to OneTrip:**
- **A sourced local statistic** in the pitch: Chesterfield's 2025 recycling totals.
- **Local destinations already in the app**, which was RecycLENS's roadmap item. OneTrip does multiple items and real sites today.
- **A "what this trip does" summary:** verified destinations, X of Y items.
- **Deployability touches:** a stale-rules warning and a downloadable checklist.
- **The evaluation story:** the measured ML evaluation is the differentiator for Best ML Usage. Lead with it in the video.

## 4. Public repo checklist (nothing is published yet)

Do these yourself, or ask Claude to do the local git steps. Nothing gets pushed until you say so.

1. **Look before you share.** On 2026-11-09, a scan found no email addresses, home addresses or
   `/Users/...` paths in the project files. Re-check anything you edit after that.
2. **Create the repo locally:** `git init`, then `git status`. Confirm these are **not** listed:
   `.venv/`, `__pycache__/`, `.claude/skills/`, and any filled-in `volunteer/phrases_YYYY-MM-DD.csv`
   or `volunteer/timing_YYYY-MM-DD.csv` (all git-ignored). Without `.venv`, the folder is about 5 MB.
3. **Decide on the AI-assistant files.** `CLAUDE.md`, `BUILD-PROMPT.md`, `START-HERE.md` and
   `.claude/launch.json` show the project was built with Claude Code. Keeping them is the honest choice.
4. **First commit**, then create the GitHub repo as **private**, push, and check that the README renders.
5. **Fresh-clone test:** clone it into a new folder and follow README "Run it on your Mac". The same
   test on a clean local copy passed on 2026-11-09: 119 tests passed and the app opened.
6. **Optional:** add a license (MIT is common for hackathons). It's your call.
7. **Switch the repo to public** before you submit, then paste the link and the video link into Devpost.
