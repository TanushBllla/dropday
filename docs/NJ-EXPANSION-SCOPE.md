# DropDay New Jersey expansion: research and scope

_Research done 2026-11-09 (Burlington and Chesterfield facts last checked 2026-11-08). No app code was changed during the research; the build updates below came after._

## Bottom line

**Demo hook:** *Same pile of stuff. Two NJ towns. Two different plans.* Keep the items and the day
fixed, and let official local rules change the plan. The second town is now built (see the second
update), so DEMO.md uses Chesterfield vs. Old Bridge. Two Chesterfield visit days remain the fallback.

**Update 1 (later the same day):** the schedule engine from section 5 now exists for Chesterfield and
Burlington. It covers an optional visit day, published closure dates, holiday flags, and the
next regular opening.

**Update 2 (2026-11-09): town search and Old Bridge are built.**
- **Town search:** one *Town or ZIP code (New Jersey)* field (`places.py`, `data/nj/`). It confirms
  the town for split ZIPs and repeated names, and never asks for a street address.
- **Old Bridge rules:** `data/rules_old_bridge.json`. It covers the Old Bridge Recycling Center, its
  2026 2nd-Saturday paint days, and the Middlesex county drop-off day on Sun Nov 15. With a visit
  day, the planner picks the fewest stops; past events and unpublished holiday hours never count
  as confirmed.
- **Directory only:** every other NJ town, using `data/nj/statewide.json` (all 21 counties).
- **Differences from the plan in section 6:**
  - The rules live in one file per verified town, not `data/nj/middlesex.json`.
  - The cooking-oil sites and other towns' paint days aren't included. Cooking oil has no model label yet.
  - Edison is *Directory only*, not a residency test. Only Old Bridge residents get Old Bridge stops,
    which matches the open eligibility question in section 9.
- **Checked against section 7:** 1 stop for Old Bridge on Sat Dec 12, the computed paint Saturdays
  equal the published 2026 list, the Nov 15 event drops out after it passes, and Thanksgiving shows
  as "holiday hours not published". These are covered by unit tests and checked in the browser.
  Screenshots are in `docs/screenshots/v5-two-towns/`.

- **Build Burlington/Chesterfield plus Middlesex first.** Middlesex beats Mercer for a demo before
  Dec 20, 2026:
  - **Middlesex** has recurring regular-hours programs: a monthly paint cycle, weekly cooking-oil
    sites, and a town recycling center (Old Bridge) with published hours. It also has one county
    hazardous-waste day still ahead, **Sun Nov 15, 2026**.
  - **Mercer**'s 2026 county hazardous-waste and e-waste events (Mar 21, Jun 13, Sep 26) have all
    passed, and no later date is published.
- **Every county gets an official fallback today.** NJDEP bought Recycle Coach for the whole state,
  and all 21 county pages on dep.nj.gov load and embed it. NJDEP also lists each county's recycling
  coordinator agency. DropDay can link to both, and mark the area "directory only", for any New
  Jersey town it hasn't verified.
- **Town-or-ZIP search is feasible** with the Census 2020 ZIP-area to municipality file. It must
  confirm the town:
  - In **37% of New Jersey ZIP areas** (219 of 598), no single municipality covers 95% of the land.
  - **30 town names repeat**, such as Ocean Township in two counties, and Boonton town vs. Boonton township.
- **The hard part is scheduling honesty, not ML.** The rules need four kinds of schedule (regular
  hours, nth-weekday cycles, one-day events, appointment-only), plus holiday exceptions and
  residency limits. The current classifier and confirmation flow can stay as they are.

## 1. How the research was done

| Source | Result |
|---|---|
| [NJDEP county recycling coordinators](https://dep.nj.gov/dshw/rhwm/recycoor/county-recycling-coordinators/) ("Last Updated October 2026") | Read in Chrome after you cleared an hCaptcha. The site blocks scripted requests. Lists all 21 counties' coordinator agencies and mailing addresses, but no website links |
| [NJDEP Recycle Coach](https://dep.nj.gov/dshw/rhwm/recycle-coach/) | Read in Chrome. NJDEP describes Recycle Coach as "an online platform purchased by the New Jersey Department of Environmental Protection… accessible to every resident in the State", with pickup schedules and a "What Goes Where" tool. All 21 county pages (`/recycle-coach/<county>/`) returned HTTP 200 and embed `app.my-waste.mobi/US/NJ/<County>_County_NJ` |
| Official county and town pages | Read directly for Burlington, Middlesex (county site, 2026 schedule flyer, 2026 Recycling and Solid Waste Guide) and Mercer (MCIA), plus Old Bridge Township. The rest of the 21 counties got a reachability check only (section 4) |
| Census 2020 relationship file [`tab20_zcta520_cousub20_natl.txt`](https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/) | Downloaded, then filtered to New Jersey (state code 34) |

The Recycle Coach widget is a script-driven commercial app. **DropDay should link to it, not
scrape it.** Using its data directly would need permission from NJDEP or Recycle Coach.

## 2. Verified coverage

### 2a. Burlington County / Chesterfield (already in DropDay, checked 2026-11-08)

| Stop | Schedule type | Hours (as published) | Accepted (relevant items) | Who can use it | ID / fees | Prep | Source |
|---|---|---|---|---|---|---|---|
| Chesterfield Township Recycling Drop-off Site, 300 Bordentown-Chesterfield Rd, Chesterfield 08515 | Regular hours, plus published closures | Tue and Thu 7:30am–7:30pm; Sat and Sun 8am–3pm. Closed May 23 & 24; July 4 & 5; Sep 5 & 6; Nov 26–29; Dec 24–27 & 31, 2026; Jan 2 & 3, 2027. "Hours are subject to change" | Electronics, plastic bags, textiles, brush and leaves, automotive batteries, metal and white goods, paper, cardboard | **Not stated in the brochure.** Verify before ranking (section 9) | Not stated | None stated | [Chesterfield 2026-27 brochure](https://www.burlingtoncountynj.gov/DocumentCenter/View/6913/Chesterfield_2026-27?bidId=) |
| Burlington County Household Hazardous Waste Facility, 22000 Burlington-Columbus Rd, Florence 08518 | Regular hours; appointment only for out-of-county residents | Tue–Fri 7am–3pm; Sat 7am–12pm; closed Mon. If a holiday falls on a Monday, also closed that Tuesday. The page's holiday list is labeled 2024 | Oil-based paint, motor oil and antifreeze, pesticides and other chemicals, rechargeable and lead-acid batteries. Latex paint is unclear (already flagged) | County residents walk in. Out-of-county residents and small businesses need an appointment and pay a fee | County residents: free, with proof of residency. No commercial or rental vehicles | None stated beyond the vehicle rules | [County HHW page](https://www.burlingtoncountynj.gov/346/Hazardous-Waste), [acceptable items PDF](https://www.burlingtoncountynj.gov/DocumentCenter/View/6825) |

### 2b. Middlesex County (chosen contrast county, checked 2026-11-09)

| Stop | Schedule type | Hours (as published) | Accepted (relevant items) | Who can use it | ID / fees | Prep | Source |
|---|---|---|---|---|---|---|---|
| County HHW drop-off day: Middlesex College, 2600 Woodbridge Ave (Mill Road entrance), Edison 08837 | **One-day event** | **Sun Nov 15, 2026**, 8am–2pm, rain or shine. Earlier 2026 days (Mar 15, May 16, Jun 28, Sep 19) have passed | Latex and oil paints, paint thinner, motor oil and filters, antifreeze, car batteries, rechargeable and button batteries, pesticides, cleaners, propane tanks and more. **Not**: electronics, appliances, tires, smoke detectors, medical waste, empty containers | "County residents only". "Residential material and residential license plates only" | Free. The flyer doesn't name an ID document | Stay in your vehicle with items in the trunk; bag each rechargeable battery or tape its terminals; no containers over 10 gallons; asbestos must be pre-registered | [2026 HHW schedule (county PDF)](https://www.middlesexcountynj.gov/home/showpublisheddocument/9531/639071131240300000) |
| County paint drop-off cycle, at municipal sites | **Nth-weekday cycle** | 8am–12pm. 1st Fri: Sayreville. 1st Sat: Middlesex Borough, East Brunswick. 2nd Sat: Dunellen, New Brunswick, Old Bridge. 3rd Sat: South Plainfield, Helmetta, Monroe. 4th Sat: Woodbridge, South Brunswick. "May be closed holidays and some holiday weekends" | Latex, water- and oil-based paint, stains, varnishes, lacquers, thinners, paint aerosols. Must be labeled. Dried paint goes in the trash; no commercial paint | The guide says "Other services at these drop-off sites are for the municipality's residents only". Who can use the paint program itself isn't stated outright (section 9) | Not stated | Labeled containers | [2026 Recycling and Solid Waste Guide](https://www.middlesexcountynj.gov/home/showpublisheddocument/9707/639063985251330000), paint page |
| County cooking-oil drop-off (5 sites) | Regular weekly | Every Fri 8am–12pm: Monroe Public Works, South Plainfield Recycling Center. Every Sat 8am–12pm: East Brunswick, Old Bridge and Woodbridge sites | Vegetable oils only (no shortening, lard or motor oil) | "NO BUSINESSES" | Not stated | See an attendant before unloading | Same guide, cooking-oil page |
| **Old Bridge Township Recycling Center**, 1 Old Bridge Plaza (behind the Animal Shelter), Old Bridge 08857 | Regular hours, plus a 2nd-Saturday paint day | Tue and Thu 7am–3pm; Sat 8am–12pm. Paint and fluorescent-bulb days in 2026: Jan 10, Feb 14, Mar 14, Apr 11, May 9, Jun 13, Jul 11, Aug 8, Sep 12, Oct 10, **Nov 14, Dec 12** | TVs, computers, electronics, motor oil, cooking oil, rechargeable batteries, used clothing and shoes, metal and appliances, cardboard. Paint and bulbs only on the 2nd Saturday. Bags: "Reusable bags (cloth only)". **No plastic bags listed** | Town residents for the center's own services (per the county guide note above). The township page itself doesn't say | Not stated | Flatten cardboard | [Old Bridge Recycling Center](https://www.oldbridge.com/page/recycling-center), plus the county guide |
| Electronics in other Middlesex towns | Directory only | n/a | "Most municipalities have a program." Otherwise use the NJDEP e-cycle list, Staples (no TVs) or NewTech Recycling, and "please call the location ahead of time" | Town-specific | Not stated | Call ahead | County guide, e-waste page. Its municipal contact table covers all 25 towns |

### 2c. Mercer County (comparison county, checked 2026-11-09)

| Stop | Schedule type | Published dates | Accepted | Who can use it | Status for a Dec 2026 demo |
|---|---|---|---|---|---|
| MCIA hazardous-waste and e-waste day: Dempster Fire Training School, 350 Lawrence Station Rd, Lawrence Twp 08648 | One-day events | Mar 21, Jun 13, Sep 26, 2026, 8am–2pm. **All past** | HHW (motor oil, antifreeze, oil-based paint, thinner, pesticides, car batteries, propane, CFLs and more) and electronics (computers, TVs, printers and more) | "Mercer County residents only. ID required" | **No upcoming county date published.** DropDay must show "next date not published", never Sep 26. On Nov 9, MCIA's own homepage still lists the September event under "Upcoming Events". |

Source: [MCIA Special Events](https://mcianj.org/index.asp?SEC=A0ED2747-BDCB-4462-AC34-D0297A6D7C63) (the schedule is an image on the page).

### 2d. Mercer vs. Middlesex: pick Middlesex

| Question | Mercer | Middlesex |
|---|---|---|
| County hazardous-waste options left before Dec 20, 2026 | None published | Event Sun Nov 15. Paint cycle: 2nd-Saturday sites on Nov 14 and Dec 12, plus other weeks |
| Recurring regular-hours county programs found | Not in what I read | Paint cycle, cooking oil (5 sites), tires (4 sites) |
| Town-level verified example | Not researched | Old Bridge (electronics, oil, batteries, textiles, paint days) |
| Useful as a test case | Yes: "no upcoming event" and "past events never shown" | Yes: residency limits, nth-weekday dates, one-day events, things that are directory only |

Middlesex gives the demo a real, eligible plan. Keep Mercer as a test fixture and as an honest
directory-only example.

## 3. Town-or-ZIP search (no street address)

- **Default:** New Jersey preselected. One field: "Town or ZIP code".
- **ZIP code entered:** look up the 2020 Census ZIP area (ZCTA). If one municipality covers at least
  95% of its land, preselect that town and still show it ("Chesterfield Township, Burlington County: change").
  Otherwise list the candidate towns, largest share first, and ask.
  - 08515 → Chesterfield township (100%)
  - 08857 → Old Bridge township (99%)
  - 08837 → Edison township (98%)
  - 08648 → Lawrence township (100%)
  - **08060 → ask**: Westampton 50%, Eastampton 26%, Mount Holly 13%, Springfield 7%, Pemberton 3%, Hainesport.
- **Town name entered:** match against the municipality list with county shown. Always confirm when a
  name repeats (30 base names do, for example Ocean Township in Monmouth and in Ocean).
- **Caveats:** Census ZIP areas aren't identical to USPS ZIP codes, so always show the town and let
  the user change it. The Census file lists 565 named county subdivisions, plus 5 "not defined"
  water areas to drop. Reconcile that against the State's official municipal list before shipping.
- **Optional trip day:** a date picker. Blank means "show the best upcoming day."

## 4. All 21 counties: official fallback audit

Every county has the statewide fallback: NJDEP's Recycle Coach county page (HTTP 200, widget
embedded, checked 2026-11-09) and the coordinator agency from NJDEP's October 2026 list. The
county page column shows what I could confirm about each county's own hazardous-waste page.

| County | Coordinator agency (NJDEP list) | NJDEP Recycle Coach page | County HHW page check (2026-11-09) | DropDay tier at demo time |
|---|---|---|---|---|
| Atlantic | Atlantic County Utilities Authority | [atlantic](https://dep.nj.gov/dshw/rhwm/recycle-coach/atlantic/) ✓ | acua.com/hhw: reachable, not parsed | Directory only |
| Bergen | Bergen County Utilities Authority | [bergen](https://dep.nj.gov/dshw/rhwm/recycle-coach/bergen/) ✓ | 2026 HHW PDF linked from bcua.org: reachable, not parsed | Directory only |
| **Burlington** | Burlington County Dept. of Solid Waste | [burlington](https://dep.nj.gov/dshw/rhwm/recycle-coach/burlington/) ✓ | **Read**: permanent facility | **Verified plan** (Chesterfield) |
| Camden | Camden Co. Division of Environmental Affairs | [camden](https://dep.nj.gov/dshw/rhwm/recycle-coach/camden/) ✓ | Candidate page returned 404; official page not confirmed | Directory only |
| Cape May | Cape May County MUA | [capemay](https://dep.nj.gov/dshw/rhwm/recycle-coach/capemay/) ✓ | Homepage reachable; HHW page not located | Directory only |
| Cumberland | Cumberland Co. Improvement Authority | [cumberland](https://dep.nj.gov/dshw/rhwm/recycle-coach/cumberland/) ✓ | theauthoritynj.com/hazardous-waste: reachable, not parsed | Directory only |
| Essex | DeFeo Associates (coordinator) | [essex](https://dep.nj.gov/dshw/rhwm/recycle-coach/essex/) ✓ | ecuanj.com: reachable, not parsed | Directory only |
| Gloucester | GCIA Office of Recycling | [gloucester](https://dep.nj.gov/dshw/rhwm/recycle-coach/gloucester/) ✓ | gcianj.com blocks scripted reads | Directory only |
| Hudson | Hudson County Improvement Authority | [hudson](https://dep.nj.gov/dshw/rhwm/recycle-coach/hudson/) ✓ | hcia.org/hazardous-waste: reachable, not parsed | Directory only |
| Hunterdon | Hunterdon County Division of Health Services | [hunterdon](https://dep.nj.gov/dshw/rhwm/recycle-coach/hunterdon/) ✓ | Homepage reachable; HHW page not located | Directory only |
| **Mercer** | Mercer Co. Improvement Authority | [mercer](https://dep.nj.gov/dshw/rhwm/recycle-coach/mercer/) ✓ | **Read**: all 2026 events past | **Verified: no upcoming date** → directory |
| **Middlesex** | Middlesex County Div. of Solid Waste Management | [middlesex](https://dep.nj.gov/dshw/rhwm/recycle-coach/middlesex/) ✓ | **Read**: flyer and 2026 guide | **Verified plan** (county programs + Old Bridge) |
| Monmouth | County DPW & Engineering, Reclamation Center | [monmouth](https://dep.nj.gov/dshw/rhwm/recycle-coach/monmouth/) ✓ | mcrcnj.com HHW facility page (linked from the county site) blocks scripted reads | Directory only |
| Morris | Morris County MUA | [morris](https://dep.nj.gov/dshw/rhwm/recycle-coach/morris/) ✓ | mcmua.com events page: reachable, not parsed | Directory only |
| Ocean | Ocean Co. Dept. of Solid Waste Management | [ocean](https://dep.nj.gov/dshw/rhwm/recycle-coach/ocean/) ✓ | co.ocean.nj.us HHW program page: reachable, not parsed | Directory only |
| Passaic | County Solid Waste & Recycling Programs | [passaic](https://dep.nj.gov/dshw/rhwm/recycle-coach/passaic/) ✓ | 2026 flyer blocks scripted reads | Directory only |
| Salem | Coordinator at 286 Welchville Rd, Alloway (agency name not shown) | [salem](https://dep.nj.gov/dshw/rhwm/recycle-coach/salem/) ✓ | scianj.org certificate error for scripts | Directory only |
| Somerset | Somerset County Div. of Solid Waste Management | [somerset](https://dep.nj.gov/dshw/rhwm/recycle-coach/somerset/) ✓ | HHW days page blocks scripted reads | Directory only |
| Sussex | Sussex County MUA | [sussex](https://dep.nj.gov/dshw/rhwm/recycle-coach/sussex/) ✓ | scmua.org hazardous-waste page: reachable, not parsed (the homepage advertised a Nov 7 event, now past) | Directory only |
| Union | Union County Dept. of Engineering, Public Works & Facilities | [union](https://dep.nj.gov/dshw/rhwm/recycle-coach/union/) ✓ | ucnj.org/recycling: reachable, not parsed | Directory only |
| Warren | Warren County Planning Department | [warren](https://dep.nj.gov/dshw/rhwm/recycle-coach/warren/) ✓ | co.warren.nj.us blocks scripted reads; HHW page not located | Directory only |

"Reachable, not parsed" means the official page loaded, but I didn't verify any schedule from it.
**Search results** (township pages and news) gave leads for other counties, for example a
Hunterdon event on Nov 21 and appointment-based programs in Morris and Ocean. None were read on
official county pages, so none appear above as facts.

## 5. Planning rules to implement

1. **Schedule types per stop:**
   - `regular`: weekly hours.
   - `nth_weekday`: for example the 2nd Saturday, 8–12.
   - `dated_event`: a list of dates and hours.
   - `appointment_only`: who it's for, a phone number, and fees if published.
   - Each can carry **published closures**, a **holiday note** (for example "may be closed holidays"),
     and its own source and last-checked date.
2. **Eligibility first.** Each stop or program has an eligibility scope: municipality, county, or
   anyone. It's checked against the confirmed town *before* ranking. Ineligible stops are dropped
   with a reason, such as "Old Bridge residents only". If eligibility is **unknown**, the stop can be
   shown but never as confirmed.
3. **Ranking:** for the selected day, keep stops that are open, eligible and accept the item. Pick
   the **fewest stops** that cover the most confirmed items. Break ties by the longest shared opening
   window, then by fewer "check first" flags. With no day selected, look ahead through published
   dates (for example 21 days) and suggest the day with the fewest stops.
4. **Never confirm:**
   - past events
   - days whose hours or holiday status are unknown: shown as "regular hours; holiday hours not
     published" and not counted as confirmed on a holiday such as Thanksgiving
   - appointment-only stops as walk-ins
   - drive times, which DropDay doesn't have
5. **Directory-only areas:** show a clear "DropDay hasn't verified this county yet" panel, with the
   NJDEP Recycle Coach county link, the coordinator agency, and the official county page if confirmed.
   No stops are shown.
6. **Each stop card shows:**
   - accepted items from the list
   - **why it was picked** (for example "the only open eligible stop for paint and electronics on Sat Dec 12")
   - prep, and ID and fees **only if published**
   - a public-address directions link
   - the source with its last-checked date

## 6. Recommended build slice (before the Dec 20 deadline)

1. **Location step:** New Jersey preselected, one town-or-ZIP field using the Census file, a
   confirmation step for ambiguous ZIPs and repeated names, and no street address.
2. **Optional trip day:** a date picker.
3. **Rules split by jurisdiction.** Keep the model and the rules separate, as now:
   - `data/nj/statewide.json`: the 21 Recycle Coach links and coordinator agencies
   - `data/nj/burlington.json`: the existing Chesterfield and HHW facts, moved over
   - `data/nj/middlesex.json`: county event, paint cycle and cooking-oil sites, plus Old Bridge Recycling Center
   - `data/nj/mercer.json`: the past 2026 events, as a test that they're never shown
   - All other counties are directory only.
4. **A schedule engine** (section 5) that takes "today" as an input, so tests and the demo are repeatable.
5. **Ranking by fewest eligible stops on the selected day.** Stop cards gain "why picked", eligibility, prep and ID/fees.
6. **Keep the current flow and design:** Gradio, the design-vault style, ML suggestion, one-tap
   confirmation and the "check first" list.

**Not in this slice:**
- drive times or routing
- the remaining 562 municipalities
- Recycle Coach data
- **new ML labels.** "Cooking oil" is currently "not supported". Routing it in Middlesex needs a
  new label with training phrases and a fresh locked holdout, so it's a second slice.

## 7. Demo examples (from the facts above)

All examples assume the video is recorded **before Sat Dec 12, 2026**, with trip day **Sat Dec 12, 2026**:
- 2nd Saturday: Old Bridge paint day.
- Chesterfield's published closures don't include Dec 12.
- The Burlington facility is open Saturdays 7–12.

Same list in every run: `a dead Chromebook` / `the plastic bags my groceries came in` / `half a can of paint`.

| Town (search) | Expected result for Sat Dec 12, 2026 |
|---|---|
| **Chesterfield** (08515) | **Oil-based paint: 2 stops.** The Chesterfield drop-off takes the Chromebook and plastic bags; the Burlington facility takes the paint. Both open Sat 8:00 AM–12:00 PM. **Latex paint: 1 stop**, with paint under "check first" (existing flag) |
| **Old Bridge** (08857) | **1 stop:** Old Bridge Recycling Center, Sat 8:00 AM–12:00 PM, for the Chromebook (electronics) and the paint (2nd-Saturday paint day; latex *or* oil accepted). **Plastic bags:** no verified destination, so "check first" with the Old Bridge recycling contact |
| **Edison** (08837) | **Residency test.** Old Bridge's center is excluded for electronics (its own residents only), so the Chromebook goes under "check first" with Edison's recycling phone from the county guide. Paint eligibility at the 2nd-Saturday county sites depends on the open question in section 9. Show it as "confirm eligibility" until that's settled |
| **Lawrence** (08648, Mercer) | **Directory only:** "Mercer's 2026 county collection days have passed and no next date is published." NJDEP Recycle Coach and MCIA links are shown. Sep 26 never appears as a plan |
| **08060** | **Confirmation step:** "Which town? Westampton, Eastampton, Mount Holly, Springfield, Pemberton, Hainesport" |
| **Any Bergen ZIP** | **Directory-only panel:** BCUA, the NJDEP Recycle Coach Bergen page, and the 2026 HHW PDF link |

If you record before Sun Nov 15, an Old Bridge or Edison run with trip day **Sun Nov 15** can
also show the county event at Middlesex College, which takes paint but not electronics. After
Nov 15, the same run must show that event as past.

### 2–3 minute demo script (same list, two towns)

1. **0:00–0:20 Problem.** "The same junk goes to different places depending on your town, and the
   rules are spread across county flyers and town pages."
2. **0:20–0:50 Chesterfield.** Type the list, confirm (paint → Oil-based), pick Sat Dec 12. Two stops,
   both open 8–12, with sources and dates.
3. **0:50–1:30 Same list, Old Bridge.** Change the town to 08857. Now it's **one stop**: Old Bridge
   Recycling Center takes the Chromebook, and paint because Dec 12 is its paint day. Plastic bags
   move to "check first" because Old Bridge only lists cloth bags. "Same list, different town,
   different trip, every fact linked to the town's own page."
4. **1:30–1:55 Honesty.** Type 08648 (Lawrence, Mercer): "Mercer's events this year have passed, so
   DropDay sends you to the official directory instead of showing an old date." Then 08060: it asks which town.
5. **1:55–2:30 Under the hood.** The ML evaluation (existing numbers); the schedule tests (2nd-Saturday
   dates match Old Bridge's published list); past events are never shown.
6. **2:30–3:00 Impact plan.** The timed volunteer comparison below.

## 8. Tests to add (with injected dates)

| Test | Expected |
|---|---|
| Computed 2nd Saturdays of 2026 | Equal Old Bridge's published 12 paint dates exactly (Jan 10 … Nov 14, Dec 12). Verified by hand on 2026-11-09 |
| Mercer events with today = 2026-11-09 | No dated event returned; status "no upcoming date published" |
| Middlesex event, today = 2026-11-16 | The Nov 15 event is excluded |
| Chesterfield, trip day Sat 2026-11-28 | Drop-off closed (published Nov 26–29 closure). Plan says so; no confirmed depot stop |
| Old Bridge, trip day Thu 2026-11-26 (Thanksgiving) | Shown as "regular hours; holiday hours not published". Not counted as confirmed |
| Burlington HHW, out-of-county town | Appointment-only and fee noted. Not ranked as a walk-in stop |
| Old Bridge Recycling Center, Edison resident | Electronics stop excluded with reason "town residents only" |
| Ranking, Old Bridge, Sat Dec 12, Chromebook + paint | 1 stop (Old Bridge Recycling Center), not 2 |
| ZIP 08515 / 08857 / 08837 | Single town preselected |
| ZIP 08060 | Ambiguous: 6 candidates, sorted by land share |
| Town name "Ocean Township" | Asks for county (Monmouth or Ocean) |
| Any directory-only county | No stops; NJDEP Recycle Coach link and coordinator agency shown |
| UI | No street-address field anywhere; no drive times |
| Every stop and program | Has a source URL and last-checked date; every dated event has a year |
| Model and rules separation | The model module still never reads rules files (existing test pattern) |

## 9. Open questions to settle before building (each blocks a confirmed claim)

1. **Chesterfield drop-off residency.** The brochure doesn't say who may use it. Check the township's
   own page, or call. Until then, show the residency as unknown.
2. **Middlesex paint-program eligibility.** The guide says "Other services at these drop-off sites are
   for the municipality's residents only". Confirm whether the *paint* program is open to all county
   residents (732-745-4170).
3. **Old Bridge holiday closures:** not published.
4. **ZIP areas vs. USPS ZIP codes,** and 565 vs. the State's official municipality count.
5. **Recycle Coach data:** linking is fine; any data reuse needs permission.

## 10. Volunteer comparison (fill in only after running it)

Extends Part B of [VOLUNTEER-PROTOCOL.md](../VOLUNTEER-PROTOCOL.md).

- **Tasks:** the same three-item list for **two towns** (Chesterfield and Old Bridge), with a fixed
  trip day (for example Sat Dec 12).
- **Methods, counterbalanced:**
  - **A.** Official pages only: county and town pages linked above.
  - **B.** NJDEP Recycle Coach for that county.
  - **C.** DropDay.
  - Each volunteer does two methods on different towns.
- **Measures:**
  - time to a final written plan (stop at 10 minutes)
  - correct stop for each item
  - an eligible stop (residency)
  - open on the chosen day
  - whether they relied on a past event
- **Answer key:** sections 2 and 7, re-checked on test day.
- **Results:**

  | Method | People | Median time | Items routed correctly | Eligibility errors | Past-event errors |
  |---|---|---|---|---|---|
  | Official pages | | | | | |
  | Recycle Coach | | | | | |
  | DropDay | | | | | |

**Rubric fit:**
- **Impact (35):** the measured comparison above, run on real towns.
- **Technical (25):** the schedule engine, residency gating, ZIP disambiguation, the ML evaluation, and the tests in section 8.
- **Feasibility (20):** official sources with dates, a statewide directory fallback for all 21 counties, and no scraping.
- **Presentation (20):** the same-list, two-towns demo.

## 11. What it would take to reach all 21 counties

1. **County programs.** For each of the 19 counties not yet read: read the official HHW, paint,
   electronics, tire and cooking-oil information. Classify each as regular, nth-weekday, dated
   event or appointment, with eligibility and sources.
   - Seven candidate county pages are blocked to scripts (Gloucester, Monmouth, Passaic, Salem,
     Somerset, Warren, plus Middlesex itself), so expect manual reading in a browser.
   - Most counties publish yearly flyers, so plan a **January refresh** and auto-expire events after their date.
2. **Municipal centers.** Electronics, plastic bags and textiles are often handled by towns. The Census
   file lists 565 named areas. Start from county-published town contact tables (Middlesex's guide
   covers all 25 towns) and add town centers one by one, with "directory only" as the default.
3. **Statewide sources to evaluate next:**
   - NJDEP's e-cycle locations list (electronics), referenced by the Middlesex guide
   - Call2Recycle / batterynetwork.org (rechargeable batteries)

   Both need their own check before use.
4. **Data partnership.** Ask NJDEP about using Recycle Coach "What Goes Where" data with permission,
   instead of re-verifying everything by hand.
5. **Maintenance in the app:** stale-source warnings (already built), expired-event suppression, and a
   "report a wrong rule" link to the county coordinator listed by NJDEP.
