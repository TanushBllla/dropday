# OneTrip redesign prompt (Jersey Notice)

Written 2026-12-14 for the taste-skill redesign. Three directions were drafted with taste-skill, Meng To's design skills and Anthropic's frontend-design, then judged; this is the winning prompt. The full spec it was built from is in [spec.md](spec.md).

Use the **design-taste-frontend** skill for its principles only, not its page kit, and do not run its gate, deal or photo scripts:
- one system
- plain copy with a voice
- a hero entrance once
- quiet hover and press
- no fade-in on scroll
- no violet
- equal edges
- real icons
- reduced motion honoured

Hold the work to **no-ai-design-slop**, and use **number-details** for figures and **beautiful-shadows** for the single shadow token. This is an existing Gradio 6 app, not a new site.

## What this page is
OneTrip is a free, one-page New Jersey tool. A resident lists what they want to get rid of, by typing it, snapping a photo, or scanning the QR to use a phone camera. OneTrip suggests what each thing is, the resident confirms it, and the app builds **one drop-off trip** from the town's official rules:
- which stops, on which day
- the hours
- what to bring
- a source for every line

It never guesses. When a town's rules are not verified, it says so and points to the official directory.

Order on the page:
1. Masthead
2. How it works
3. Before/after slider
4. Towns band (the judging hook: *same pile, two towns, different plans*)
5. Step 1: your town
6. Step 2: your items (text, example, photo/QR)
7. Step 3: check each item (quick picks, status)
8. Step 4: pick a day and read the plan (summary sign, numbered stops, bring list, before-you-go, sources, check-first/not-today/directory blocks)
9. Two-town compare
10. About/sources accordion
11. Footer

Readers are New Jerseyans of every age, mostly on phones, often reading the plan slowly in a driveway.

## Classify it, then derive the look
**Civic utility with a public-notice tone.** Picture the notice board outside a municipal building, not a product launch. So:
- **Flat colour, type and the real photos.** No mosaics, tile walls, gradients, grain, glow or glass.
- **The state's own colours.**
  - Jersey blue means *verified: act on this*.
  - Buff means *information only: look it up*.
  - A brick rust means *check first*.
  - Near-black blue ink sits on warm newsprint.
  - These three meanings are the only colours that signal anything. Nothing decorative uses them.
- **Signage type.** Archivo, wide and heavy, for headings and the one big number. Public Sans, the US civic web face, for everything people read. Every time, date and count uses tabular figures.
- **One system.** One radius scale, one card, one button pair, one stamp shape for status, one shadow.
- **The plan is the calmest surface on the page.** It is one white card at 18px, rules set in ink, hours on their own line in the same place for every stop. It should print cleanly as an itinerary.
- **The test.** If someone finishing their trip wouldn't miss an element, remove it.

## Copy
Write like a helpful neighbour who works at town hall.
- Headings contain nouns. Buttons are verb plus object.
- No slogans and no "where X meets Y".
- Keep the current h1. The eyebrow names the category and the place.
- The first screen carries one hard fact, the verified-town count, computed from the app's data. Never type it by hand.
- No stats, quotes, logos or testimonials the app doesn't produce.
- Rule facts, hours, sources and the honesty wording stay word for word.

## Do not
- Violet, indigo, lavender, or purple-blue gradients.
- Gradient text, glow, glass, noise, or texture.
- The decorative mosaic. Pastel tile walls. Rows of three identical cards.
- Lime, teal or salmon accents.
- Pill buttons. A diagonal "external" arrow on a button that stays on the page.
- 300-weight display type. Uppercase tracked eyebrows. A centred hero.
- Captions under images. The AI-illustration note mid-page.
- Emoji icons.
- Fade-in on scroll, parallax, carousels, or auto-play.
- Colour as the only carrier of a state. Every state has a word and an icon, and info-only and check-first also differ by edge (dashed vs solid rule).
- More than one shadow token. Text under 15px.

## Technical constraints
- Gradio 6 stays. Restyle through the `CSS`, `HEAD` and `JS` strings in `app.py`, plus small markup edits in `masthead()`, `hook_sign()`, `step_heading()`, `before_after()` and the plan builders.
- Fonts come only from Google Fonts, loaded in `HEAD` with preconnect.
- Mobile-first at 390px. Column at most 860px. Equal left and right edges at every width.
- WCAG AA in light **and** dark:
  - text at least 4.5:1
  - control edges, state edges and focus rings at least 3:1
  - write the ratio beside each token
- Tap targets at least 44px. Visible 3px focus rings.
- `prefers-reduced-motion` stops everything. Forced-colors and print keep working.
- Must be doable in one day.

## Keep exactly as is
- Every `elem_id`.
- Every class that JS or `scripts/check_ui_flow.py` reads, including:
  - `.mast-cov` (keep it rendered, text unchanged)
  - `.sign`, `.sign-dir`, `.stop`, `.tick`, `.fold`, `.visit-time`
  - `.quick-pick`, `.detail-q`, `.status-ok`, `.row-remove`
  - `.cmp-col`, `.compare-box`, `.review-ok`, `.field-error`, `.dd-busy`
  - `.trip-where`, `.trip-day`, `.coverage`, `.check-first`, `.needs-more`, `a.dd-jump`
- Every `data-*` attribute, `#dd-live`, the skip link, heading levels, step order and step-heading focus.
- The `dd-arrive`, `dd-fill` and `dd-flash` hooks, busy spinners, and the light-first redirect.
- Everything the app decides: model, rules, sources, never-guess behaviour.
- Town and public-facility addresses only.

## Verify in a browser
1. Run the app.
2. At **390, 768, 1024 and 1440** wide, in light and `?__theme=dark`, walk the full flow:
   - Chesterfield: town, example, answer every row, pick a day, plan
   - compare
   - Old Bridge
   - a directory-only town
3. Screenshot each state next to the old captures. Confirm the dark captures really render dark.
4. Repeat once with reduced motion emulated and confirm nothing moves.
5. Print-preview the plan.
6. Measure every new token pair.
7. Run `python scripts/check_ui_flow.py` until all 52 checks pass.
8. Report what changed, what failed and what you could not check. Claim no user testing.