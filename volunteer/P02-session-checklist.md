# Pilot session checklist: volunteer P02 (one person, about 40 minutes)

This is one pilot session with one volunteer. Report it as exactly that: one person.
Use the code **P02** on every sheet. No name, email, phone number or home address anywhere.
P02 is an even code, so their Part A phrases go to the **holdout**: they test the model and are never trained on.

Print from `volunteer/session-kit.pdf`: page 3 (Part A form), page 4 (List A and List B), page 7 (timing record).

## Before you start (you)

- [ ] Gather the Part A items, or photos of the ones you don't have (kit page 3 lists 12). Skip any you can't find.
- [ ] Laptop 1: DropDay open at http://localhost:7860, town set to **Chesterfield Township**, item box empty.
- [ ] Laptop 2 (or a second window): the five official links from kit page 5, each in its own tab.
- [ ] A phone stopwatch.
- [ ] Read the opening line from the protocol: it's a school project, only a code is written down, they can skip anything or stop.

## Part A: "How would you type it?" (about 10 minutes, before they see DropDay)

- [ ] Show each item **without saying what it is.**
- [ ] Ask: *"If you were getting rid of this, how would you type it?"*
- [ ] Write their exact words, typos and all. The label column comes from what you showed, not from what they said.

## Part B: plan two trips (two attempts of up to 10 minutes each)

Because there's only one person, run it in this order. Both lists go to the same two places, so the
second attempt is easier. Putting the official pages second gives that advantage to the official
pages, not to DropDay.

1. [ ] **List A with DropDay.** Hand over the List A sheet and laptop 1. Say "go", start the timer.
   They type the items in their own words. Don't use "Load the two-town example". Stop at "done" or at 10 minutes.
2. [ ] **List B with the official pages.** Hand over the List B sheet and laptop 2. Only those five tabs: no searching.
   Same timing.
- [ ] **Don't help, hint or point** during either attempt. If they ask, say "do whatever you'd do at home."
- [ ] Write the seconds for each attempt on the timing record.

## After the session (you, then me)

- [ ] Score both sheets with the answer key on kit page 6. Answer key re-checked against DropDay's rules on 2026-11-21.
- [ ] Note in `notes` that P02 lives locally and may already know the township drop-off site.
- [ ] Type the sheets in:
  - Part A → `volunteer/phrases_2026-MM-DD.csv` (copy of `phrases_template.csv`), `split` = `holdout`
  - Part B → `volunteer/timing_2026-MM-DD.csv` (copy of `timing_template.csv`)
- [ ] Tell me when they're saved. I'll lock the holdout, score the model on it once, and summarise the timing. Nothing gets reported beyond what was measured.
