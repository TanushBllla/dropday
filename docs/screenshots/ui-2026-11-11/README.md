# Interface pass, 2026-11-11

These screenshots come from `scripts/check_ui_flow.py`, which runs the whole journey in headless
Chrome against the local app and saves a full-page picture at each stage. Nothing here is mocked up.

| File | What it shows |
|---|---|
| `1-start-desktop.jpg` | The start: what DropDay does, which towns are verified, steps 1 and 2 |
| `2-review-desktop.jpg` | Step 3: a ready item, an ambiguous word with one-tap choices, a paint question |
| `3-trip-desktop.jpg` | Step 4: the visit day, the trip sign (town, day, stops, items placed), the first stop |
| `4-two-towns-desktop.jpg` | Same pile, two towns: Chesterfield 2 stops (4 of 4), Old Bridge 1 stop (3 of 4) |
| `5-directory-only-desktop.jpg` | A town DropDay hasn't verified: official directory, no stops or hours |
| `6-trip-desktop-dark.jpg` | The same trip in dark mode |
| `7-start-phone.jpg`, `8-trip-phone.jpg`, `9-two-towns-phone.jpg` | The same screens at 375 px wide |
| `full-*.jpg` | Whole pages at phone width, light and dark |

The items in these runs are: a dead Chromebook, bags, half a can of paint, and old towels (an old
mattress is added and then removed). That's why Old Bridge shows 3 of 4 here. The demo pile in
`DEMO.md` has two bag lines, so it shows 2 of 4.

**Checks run on 2026-11-11** (each run goes from an empty page to a directory-only town):

| Run | Checks | Failed |
|---|---|---|
| Phone width (375 px), light | 49 | 0 |
| Desktop width (1180 px), light | 49 | 0 |
| Phone width, dark | 49 | 0 |
| Desktop width, dark, reduced motion | 50 | 0 |

To repeat them, start the app (`python app.py`) and run, for example:

```bash
python scripts/check_ui_flow.py /tmp/dropday-shots mobile light
```

**Before this pass:** `docs/screenshots/motion-color-2026-11-09/` has the previous look, and
`baseline/ui-before-2026-11-11/app.py` is the previous page code.
