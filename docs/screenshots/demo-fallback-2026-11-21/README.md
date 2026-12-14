# Demo fallback screenshots (captured 2026-11-21)

**Replaced on 2026-11-22** by `../demo-fallback-2026-11-22/` (the directory-only page changed). Kept for the record.

Captured from the local app on **Sat, Nov 21, 2026**, planning a visit for **Sat, Dec 12, 2026**.
The same four lines are in each picture:
- a dead Chromebook
- the plastic bags my groceries came in
- half a can of paint (answered Oil-based)
- bags (answered Plastic bags)

**When to use them:** after Dec 12, 2026. From then on, Old Bridge's 2026 paint days have passed, so
the live app correctly shows the paint as "No confirmed date found". Each picture has a strip at the
bottom saying when it was captured, so the date is on screen whenever you show one.

| File | Shows |
|---|---|
| `1-clarification-bags-and-paint.jpg` | The paint asks which type; "bags" asks Plastic or Paper |
| `2-chesterfield-dec12-2-stops-4-of-4-with-source.jpg` | Chesterfield: 2 stops, 4 of 4 items placed, and Stop 1 with its official sources and check dates open |
| `3-two-towns-side-by-side-dec12.jpg` | The comparison: Chesterfield 2 stops (4 of 4) next to Old Bridge 1 stop (2 of 4), with both bag lines under "Needs checking" |
| `4-old-bridge-dec12-1-stop-2-of-4.jpg` | Old Bridge: 1 stop, 2 of 4 items placed, 2 need checking |
| `5-old-bridge-dec12-bags-need-checking.jpg` | Why both bag lines aren't placed in Old Bridge, with the phone number and sources |
| `6-lawrence-mercer-directory-only.jpg` | An unverified town (08648, Lawrence Township, Mercer County): Directory only, with Mercer County's hazardous waste program (no upcoming date on file) and no stops or hours |
| `full-chesterfield-dec12.jpg`, `full-old-bridge-dec12.jpg` | The whole page for each town's plan |

**How they were made:** `scripts/capture_demo_fallback.py` runs these steps in the real page (headless
Chrome) and saves nothing unless the page shows the numbers above. To retake them, start the app and run:

```bash
python scripts/capture_demo_fallback.py docs/screenshots/demo-fallback-YYYY-MM-DD
```

Retake them if the page or the rules change before you record. The earlier set
(`demo-fallback-2026-11-09/`) shows the page as it looked before the 2026-11-11 interface pass.

This set replaces `demo-fallback-2026-11-11/`: the directory-only page gained the county block, and the app now runs the v8 model (the demo lines give the same suggestions).
