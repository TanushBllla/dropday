## Same pile of stuff. Two NJ towns. Two different plans.

Take one pile: a dead Chromebook, the plastic bags your groceries came in, and half a can of oil-based paint, planned for the same Saturday. In **Chesterfield** (Burlington County) that's a 2-stop trip that places all 4 items: the township drop-off and the county hazardous waste facility. In **Toms River** (Ocean County) it's a different 2-stop trip with different places and hours, and the bags go to "Needs checking" because the county's centers don't list a plastic-bag drop-off. OneTrip plans both from each town's official policies, and it says plainly when something can't be confirmed.

## Inspiration

The curbside cart is the easy part. Chesterfield recycled 1,035,750 pounds of paper, cardboard, bottles and cans in 2025, saving $52,979 in landfill fees (Burlington County, *Chesterfield 2026-27 Recycling Brochure*). The hard part is everything that *doesn't* go in the cart:
- Plastic bags, electronics and textiles go to the township drop-off site.
- Oil-based paint, motor oil, chemicals and rechargeable batteries go to the county hazardous waste facility.
- The two places have different hours, and the policies are spread across a printed brochure and several county pages.

So these items end up in the trash or the wrong cart, and a cart with plastic bags in it isn't collected at all. OneTrip turns a messy list into one trip.

## How we'd measure success

A timed test with volunteers: each person plans the same disposal trips twice, once with the official pages and once with OneTrip. We compare how many pick the correct place for every item, how many pick a time when every stop is actually open, and how long it takes. The protocol and answer key are written; the sessions haven't been run yet.

## What it does

1. **Type your stuff in your own words**, one item per line, **or snap a photo** of each item (optional). Enter your town or ZIP code, anywhere in the 50 states. A street address is optional: it stays in your browser and only starts your directions. If a ZIP covers several towns, OneTrip asks which one.
2. **Confirm what each item is.** A machine-learning model suggests the item. When it isn't sure, or a word could mean two things ("bags": plastic or paper?), it shows one-tap choices instead of guessing. Paint and batteries get a follow-up question, because the type changes where they go. A photo works the same way, and one photo can hold several items: each kind OneTrip finds becomes its own row that you confirm or remove. A spray can is never pre-filled, because a photo can't show what's inside or whether it's empty. Photos are read on the computer running OneTrip and deleted right away.

   **Phone camera by QR code:** at a desk, click the QR icon in the photo box and scan it with your phone. Each photo you take on the phone shows up on the computer as a new item a second or two later, with its suggestion. Each computer page gets its own pairing code, which expires after 30 minutes, and photos wait only in memory until the page picks them up.
3. **Get one trip from official policies:**
   - stops with addresses, directions, hours and what to bring
   - an optional visit day, checked against published hours, closures and one-day events
   - the fewest stops open that day
   - a source link and check date on every stop
   - a checklist you can download

Anything it can't confirm stays out of the trip, with a number to call. The summary shows "X of Y items placed" next to the stop count, so a shorter trip never hides a gap.

**Coverage, stated plainly:**
- **All 50 states, at two levels.**
  - **Local plans: 12,143 of 35,537 towns and county areas, in 29 states.** These name real drop-off sites from the town's or county's own official pages, with addresses, hours and what each takes. Delaware, Rhode Island and South Carolina are at 100%. Hawaii, Ohio, Indiana, Vermont and New Jersey are at 95–98%, and nine more states are at 80–89%. Louisiana, Mississippi, Alabama, Arkansas, New York and Arizona are lower (20–57%), because many rural county pages couldn't be read or have no waste page.
  - **Statewide guidance everywhere else,** including 21 states with no local research yet (such as Texas, Illinois and Georgia). It names the state's official programs for hazardous waste, electronics, paint, batteries and used oil, and where to look up the nearest site. It never plans a stop it can't confirm locally.
  - Outside New Jersey and New England, places are Census county subdivisions planned from their county's official pages, not the town's own curbside rules.
- **New Jersey in full: 534 of 565 towns, in all 21 counties.**
  - **All 53 Monmouth, 33 Ocean and 24 Sussex County towns,** with county sites plus each town's own drop-off wherever the town lists the item with an address and weekly hours.
  - **35 of Burlington County's 40 towns,** each from its official 2026-27 recycling brochure. The other 5 print no hours or conflicting hours, so they stay at county level instead of guessing.
  - **387 towns in the other 17 counties,** added on Dec 15. Here about 70% of item answers are still "Needs checking": most counties haven't posted 2027 hazardous waste dates, and many town drop-offs open only on set Saturdays or by appointment. OneTrip says so instead of guessing.
  - **26 towns are left out** because their websites blocked automated reading. They get the official directory.
  - Every fact was read by one agent, then re-checked against the source by another, and a final audit re-read every planned town stop. (Outside New Jersey that final audit has been done for New England, Hawaii, Maryland, Delaware, South Carolina and West Virginia, not yet for the rest.)
- **County-level hazardous waste trips: 5 more towns** in Burlington County. These cover only items the county's year-round site lists as accepted, and are labeled "County level only".
- **All 21 NJ counties:** every other town sees its county's hazardous waste program from the county's own page.
  - Atlantic, Camden and Morris show their 2027 dates or appointment site.
  - The 14 counties that haven't posted 2027 dates say "No upcoming dates posted yet. Check back in January." OneTrip never guesses a date, time or place.
- **Every NJ town** gets links to the official directory (NJDEP Recycle Coach and the county coordinator).

## How we built it

- **Stack:** Python, scikit-learn and Gradio. No paid APIs, accounts or GPU.
- **The model only names the item.** It never decides where anything goes. Each town's policies are a separate JSON file with source links and check dates, so adding a town means checking its facts, not retraining.
- **Model:** TF-IDF features plus small pretrained word embeddings, with logistic regression. It's trained on 660 phrases I wrote for the project and 1,784 labeled item names from Toronto's public Waste Wizard list.
- **Several items per photo:** a published open-vocabulary detector (OWLv2, not trained by me) finds the items, and the photo model below double-checks each part of the photo it knows. Kinds only the detector knows (tires, bulbs, bottles) are offered as one-tap choices, never filled in. On 120 test collages of 2–4 items it offered 240 of 345 items (the one-item version offered 69) and 10 of its 120 filled-in rows were wrong. Collages aren't real photos of a pile, so that's optimistic.
- **Photo model:** a frozen, pretrained image network (MobileNetV3 Small) turns each photo into features, and a scikit-learn logistic regression picks the item. It's trained on 9,168 photos from open datasets (Wikimedia Commons, Openverse, TrashNet, TrashBox, Kaggle and Roboflow sets). Every photo was looked at by one agent and checked again by a separate reviewer before training, with licenses and credits recorded for each one. It only pre-fills an item when its top score is at least 0.6 and well ahead of the next guess.
- **Phone link:** the QR code (made with `segno`) opens a small phone page served by the same Gradio app, through a free temporary Gradio share link, so it works on Wi-Fi or cellular data. If that link can't be made, it falls back to the computer's Wi-Fi address. A timer on the computer page picks up waiting photos and runs them through the same photo model.
- **Choosing settings:** grouped cross-validation, so paraphrases never leak between training and testing. The same method set when the app should ask instead of guess.
- **Town lookup:** Census 2020 files for every town and county subdivision in the 50 states (35,537 places) and their ZIP codes. Twin names like Barre City and Barre Town stay apart, and a name shared across states asks which one.
- **County data:** all 21 counties' official hazardous waste pages were read, then a second pass re-opened every source and dropped anything it couldn't confirm.
- **Testing:** 347 unit tests, plus a browser check that runs the whole page at phone and desktop widths, in light and dark mode.

## Results (stated honestly)

- **Wording I didn't write:** 239 item names from Brisbane's public waste list, scored once and never trained on. The shipped model (v8) picked the right item for 95%. The earlier model (v3) got 58%. Wrong pre-filled answers dropped from 22 to 3.
- **v9, with five more item types (2026-12-15):** same settings as v8, retrained with new phrases. On 62 new test phrases locked before training it got 54 right with 1 wrong pre-fill, and it matched v8 on my older phrase sets. On Brisbane's unchanged items it does worse than v8 (88% right, 9 wrong pre-fills instead of 3), mostly glass bottles and oven dishes it now calls bottles and cans or metal. Brisbane had already been seen by then, so it's not a fresh test.
- **Shipped despite two missed checks:** v8 missed two of my pre-set promotion checks narrowly. It got 46 of 49 covered Brisbane items right where the check needed 47, and on my own older phrase sets it asks more often. I shipped it anyway because it's far better on outside wording, and the user still confirms every item before any policy is applied.
- **Earlier versions held back:** three models (v4–v6) were held back by promotion rules written before testing.
- **Photos: promising, not yet tested on phone photos.** The photo model got 92.4% of 1,833 held-out photos right (balanced accuracy 89.0%). Those photos come from the same datasets as the training photos, so that number is optimistic. It hasn't been tested on real phone photos yet, and the app says so ("still in testing") next to the photo box. Paint (205 photos) and spray cans (489) are its thinnest categories.
- **Not tested with real people yet.** The timed volunteer test (official pages vs. OneTrip) is written but hasn't been run, so there are no user results to report.

## Challenges

- Making the app admit uncertainty without asking about everything.
- Keeping every claim tied to an official source. For example, no official page says where an empty aerosol can goes in Old Bridge, so OneTrip sends it to "Needs checking" instead of guessing.
- County pages publish dates at different times. Most hadn't posted 2027 dates in December, so OneTrip shows the program and says plainly that dates aren't posted yet.

## What we learned

A trip planner is only as good as its sources. The most useful thing OneTrip does is refuse to guess: it plans what it can confirm, and it says what it can't.

## What's next

1. Run the timed trip-planning test with volunteers: official pages vs. OneTrip.
2. Test the photo model on real phone photos (the test and pass rules are already written and locked), and collect more photos of paint cans and spray cans.
3. Collect real people's phrases, keeping some people completely out of training.
4. Bring the 21 statewide-only states up to local plans, and run the final stop-by-stop audit on the states added Dec 16.
5. Re-check county pages in January 2027, when most post new schedules.
6. Show townships how to update their own policy file.
