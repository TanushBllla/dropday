# Motion and color polish (2026-11-09)

Phone width (375 px). From `Website-Design-Vault/UI Motion for DropDay.md` and `DropDay Color Schemes.md`.
Same forest green and warm paper palette. The model and rules weren't changed (train/config hashes still a27ba55a… / 5b8fe676…).

## Before → after

| | Before | After |
|---|---|---|
| Tapping a choice ("Plastic bags") | Gradio's 0.2 s "all" transition made the text white while the fill was still paper-colored. Contrast fell to about 1:1 for the first ~80 ms (`before-1`, captured mid-change) | Fill and edge ease for 120 ms. The text switches in one step at 60 ms (20 ms when clearing). Lowest contrast during the change: 4.22:1 light, 5.23:1 dark (`after-1`, `after-1b`) |
| Input edges | Borders were 0 px, so inputs had no visible edge in dark mode (`before-2`) | 1 px borders: #918775 light (3.54:1 vs fill), #747C70 dark (4.29:1) |
| Keyboard focus, dark | 3 px ring in #2E7A51, low against the dark card (`before-3`) | 3 px mint ring #8FCFA8, 8.85:1 vs card, no transition delay (`after-2`) |
| New town's plan | No cue. The summary swapped in place | One 160 ms settle on the summary only (opacity 0.55→1, 4 px rise). Town, "1 stop", "2 of 4 items placed" and "2 items need checking" are already final on the first frame (`after-3`, `after-3b`) |
| Fast town switching | Gradio dropped an Enter typed while the previous lookup was running, so the box could say 08857 while the plan stayed on Chesterfield | Town and day events use `trigger_mode="always_last"`. The latest town always wins |

## Checks run (headless Chrome, 375×812, `scripts/check_ui_motion.py`)

Run in four combinations: light, dark, light + reduced motion, dark + reduced motion.

- **Choice, frame by frame:** "✓ Ready" shows after the tap. Reduced motion: the final colors appear on the first frame, with no transitions.
- **Keyboard:**
  - Tab from the town box lands on the items box with `:focus-visible`.
  - The ring is there on the first frame, with 0 running transitions.
- **Plan in Chesterfield, then switch to 08857:**
  - The highlight fires once, and Old Bridge's counts are in the page right away.
  - Reduced motion: no animation, and opacity is 1 throughout.
- **No false triggers:**
  - Changing the day (same town): no highlight.
  - Re-entering the same town: no highlight.
- **Rapid switching** (08515 → 08648 → 08515 → 08857, 60 ms apart):
  - The final box, town note and plan all say Old Bridge in 7 of 7 runs.
  - Each new town's plan restarts the highlight.
- **Unit tests:** 123 pass.

Not checked: real screen readers, Safari or Firefox, and a physical phone. The in-app browser pane was hidden during this pass, so the timing came from headless Chrome rather than watching it play.
