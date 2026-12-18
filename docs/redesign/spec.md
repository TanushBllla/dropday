# OneTrip redesign spec (Jersey Notice)

> **Changed since this was written (2026-12-15), at the user's request:** the primary colour is green, not Jersey blue
> (the CSS names still say `--dd-blue`), and the large boxes have square corners; small controls inside them stay
> rounded. The page says "policies", not "rules", and doesn't say "verified". The CSS in `app.py` is the source of truth.

## palette_light
:root (light). Ratios are WCAG 2.x, recomputed. 'edge' means a non-text boundary, which needs 3:1.

Neutrals:
--dd-paper #F6F3EC: page ground, newsprint
--dd-surface #FFFFFF: cards, inputs, plan body
--dd-ink #14181F: 16.06 on paper, 17.79 on surface, 14.88 on info-soft, 14.65 on ask-soft
--dd-muted #4F5663: 6.66 on paper, 7.38 on surface, 6.17 on info-soft, 6.08 on ask-soft
--dd-line #7A8290: control edges (inputs, secondary buttons, ticks). Edge 3.87 on surface, 3.49 on paper
--dd-border #DCD6C8: decorative hairline (1.3). Never the only edge of a control

Verified and primary (Jersey blue):
--dd-blue #1D4F91: VERIFIED and primary. White on it 8.14; as text 7.35 on paper, 8.14 on surface
--dd-blue-hover #163D70: white on it 10.85
--dd-blue-soft #E4ECF7: review-ok ground. Blue text on it 6.84
--dd-sign-sub #C9DAF6: secondary text on the blue sign, 5.75

Brand accent:
--dd-buff #E2C98F: buff accent (meter squares on the blue sign, the '93' on the band). On blue 5.03, on ink 11.0, ink on buff 11.0

Info only:
--dd-info-soft #F4EAD3: INFO-ONLY ground
--dd-info-text #5C4512: 7.58 on info-soft
--dd-info-edge #8A6A22: info edge, always 1.5px DASHED. 4.55 on paper, 4.21 on info-soft

Check first:
--dd-ask-soft #FCE4DE: CHECK-FIRST ground (pinker than info-soft so the two warm states separate)
--dd-ask-text #8A2E0C: 6.98 on ask-soft, 7.65 on paper
--dd-ask-edge #B8461F: always a 4px SOLID left rule plus a 1.5px solid outline. 4.82 on paper, 4.40 on ask-soft

Not in this town:
--dd-off-bg #ECE9E2 with --dd-off-text #3D424B: 8.33

Bands and other roles:
--dd-band #14181F: ink band (towns band, footer, compare header). Paper text on it 16.06; --dd-band-muted #B9BEC8 9.54; buff 11.0
--dd-focus #1D4F91: 7.35 on paper. Rings use a 2px offset so they sit on paper, never on the blue fill
--dd-route #C9C2B3: stop connector (decorative)
--dd-shadow: 0 1px 1px rgba(20,24,31,.04), 0 6px 16px -8px rgba(20,24,31,.14)

Aliases, so existing rules keep compiling:
- --dd-sign, --dd-accent, --dd-ok-text -> var(--dd-blue)
- --dd-accent-hover -> --dd-blue-hover
- --dd-sign-soft -> --dd-sign-sub
- --dd-ok-soft -> --dd-blue-soft
- --dd-svc -> --dd-info-edge; --dd-svc-text -> --dd-info-text; --dd-svc-soft -> --dd-info-soft
- --dd-amber-bg / -text / -border -> --dd-ask-soft / -text / -edge
- --dd-lime -> --dd-buff
- --dd-t1..t6 -> --dd-blue, --dd-buff, --dd-info-soft, --dd-ask-soft, --dd-off-bg, --dd-surface, only until every reference is deleted
- --dd-reflect stays

## palette_dark
.dark (recomputed)

Neutrals:
--dd-paper #0F1319
--dd-surface #181D26
--dd-ink #ECEEF2: 16.03 on paper, 14.55 on surface
--dd-muted #A7AEBA: 8.34 on paper, 7.57 on surface, 6.97 on info-soft, 7.31 on ask-soft
--dd-line #6D7686: edge 4.07 on paper, 3.69 on surface
--dd-border #262D38: decorative

Verified and primary:
--dd-blue #8FB3EE: primary button fill, plus verified text and edges. Button text #0F1319 on it 8.74; as text 8.74 on paper, 7.93 on surface
--dd-blue-hover #A9C5F3
--dd-sign-fill #1D4F91: the verified plan sign, chip-ok and stop squares keep Jersey blue with white text (8.14), buff 5.03 and sign-sub #C9DAF6 5.75. Because the fill sits close to dark paper, it always carries an inset 1.5px #8FB3EE ring (8.74 edge)
--dd-blue-soft #14243D: text #C9DAF6 11.0

Brand accent:
--dd-buff #EBD7A6: 13.13 on paper

Info only:
--dd-info-soft #2A2315
--dd-info-text #EBD7A6: 10.97
--dd-info-edge #B8995A: dashed, 6.87 on paper

Check first:
--dd-ask-soft #33190E
--dd-ask-text #F6B99C: 9.59
--dd-ask-edge #D9784D: 5.98 on paper, 5.24 on ask-soft

Not in this town:
--dd-off-bg #252B35 with --dd-off-text #E1E4EA: 11.17

Bands and other roles:
--dd-band #070A0E: ink 17.07; give it a 1px #262D38 top rule
--dd-band-muted #A7AEBA
--dd-focus #F0CF78: buff-gold ring, 12.33 on paper, 11.19 on surface
--dd-route #343C49
--dd-shadow: none (borders carry elevation)

The existing mobile-dark captures render on light paper. Check that the .dark class reaches the page with ?__theme=dark: the light-first redirect may be overriding it.

## fonts
Archivo (variable width and weight) for display. Public Sans for UI and reading. No third family. Replace the Atkinson link in HEAD:
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">

Tokens:
- --dd-display: "Archivo", "Public Sans", system-ui, sans-serif
- --dd-body: "Public Sans", system-ui, sans-serif

Also:
- Set --font: var(--dd-body) on .gradio-container.
- If THEME uses gr.themes.GoogleFont, point it at Public Sans (400, 600, 700).
- Apply font-variant-numeric: tabular-nums lining-nums to .visit-time, .when, .stop-mark, .cmp-big, .hook-num, the hook counts, .cty-date, .meta, the meter count and every hours or date string.

## type_scale
Page base: 17px (1.0625rem) Public Sans 400, line-height 1.5.
Plan body (#plan): 18px (1.125rem), line-height 1.6, max 62ch.
Smallest text anywhere: .9375rem (15px), for sources and meta only.

Headings:
- h1 (.mast h1, current wording kept): Archivo 800, font-stretch 112%, clamp(2.4rem, 8.2vw, 4.25rem)/1.02, letter-spacing -0.02em, max 14ch, text-wrap balance.
- Type moment (.hook-num '93'): Archivo 800, stretch 125%, clamp(5rem, 22vw, 10rem)/0.9, tabular, buff on band.
- h2 (step headings, section heads, the hook line): Archivo 700, stretch 108%, clamp(1.7rem, 5vw, 2.35rem)/1.1, -0.015em.
- Plan sign h2: Archivo 800, stretch 108%, clamp(2rem, 7vw, 3rem)/1.04.
- Stop h3: Archivo 700, 1.375rem/1.25.
- Block h3 (check-first, directory): Archivo 700, 1.2rem.
- h4 inside the plan (Bring, Before you go): Public Sans 700, 1.0625rem, ink.

Text:
- Lede: Public Sans 400, 1.2rem/1.5, ink, max 38ch.
- .visit-time: Public Sans 700, 1.1875rem, tabular, on its own line.
- Before-you-go rules: 1.125rem ink (not muted).
- Meta, sources, .mast-cov: .9375rem-1rem muted.
- Chips and tags: Public Sans 700, .875rem (exception to the 15px floor only for one- or two-word stamps), +.01em, sentence case.
- Eyebrows ('Step 1 of 4', masthead eyebrow): Public Sans 600, .9375rem, muted, sentence case, no tracking.
- Buttons: Public Sans 700, 1.0625rem.

## layout_changes
MASTHEAD (masthead()):
- Delete mosaic() and its CSS and print rules.
- Nav (.mast-bar): drop the dark pill and make it a plain 56px row with a 1px --dd-border bottom rule. Left: MARK plus 'OneTrip' in Archivo 800 1.125rem. Right: text links 'Plan a trip' and 'Sources', 44px targets, 1px underline that thickens to 2px on hover. Keep the nav aria-label. .mast-pill can stay as a wrapper with no fill.
- Hero, left-aligned, in this order:
  - eyebrow 'New Jersey household drop-off planner' (sentence case)
  - the current h1
  - .mast-lede (drop its margin-left:auto; same left edge)
  - a new fact line .mast-fact: Archivo 700 1.25rem, f'Verified for {len(RULESETS)} towns' preceded by a chip-ok stamp reading 'Verified'
  - one primary-styled anchor 'Plan my trip' href='#town' (reuse the skip-link focus logic)
- Give eyebrow, h1, lede, fact and CTA data-enter with --d:0..4.
- At 1024px and up: .mast is a 7fr/5fr grid. The right column holds before_after() (move its call before the how list in the string, and place it with grid-area). Under 1024 it stacks after the CTA.

HOW IT WORKS (.how):
- Keep the ol and its aria-label. Remove the tile fills.
- Each li: 1px --dd-border top rule, padding 1rem 0, min-height 56px.
- The span numeral sits in a 2.25rem square with a 1.5px --dd-blue outline and 8px radius: Archivo 800 1.25rem, blue.
- Line text: Public Sans 600.
- 768px and up: three columns divided by 1px vertical rules, no fills, no cards.

BEFORE/AFTER (.ba):
- Keep the range input and its focus rule. Stage radius 14px.
- Tags become stamps (radius 6px): After = blue fill, white text; Before = ink fill, paper text.
- Handle: 48px white circle, 1.5px ink ring, two-way chevron SVG instead of the glyph. Divider line 2px white with a 1px rgba(20,24,31,.4) shadow.
- Move .ba-cap text into a visually-hidden span inside the figure.
- Move 'Illustrations made with AI for this page.' to the footer credit line.

TOWNS BAND (.hook.band, hook_sign()):
- Ink band, full bleed as now.
- Mobile: stacked. 768px and up: two columns, 7fr/5fr.
  - Left: eyebrow 'Same pile of stuff.' (band-muted), then the hook line in Archivo 700 paper: '{n} NJ towns. Different plans.'
  - Right: <p class="hook-num" aria-hidden="true">{n}</p><p>verified towns</p> in buff. n = len(RULESETS). The hook line already says it for screen readers.
- .hook-areas becomes a ruled list, not tiles. Each <p> is a flex row: name (span) on the left in Archivo 600 1.25rem paper; detail (small) right-aligned, tabular, buff. Separate rows with 1px rgba(246,243,236,.18) rules. Keep its aria-label.
- Move .mast-cov from the hero to just below this list. The element, class and text stay unchanged: 1rem, band-muted, strong in paper, max 66ch. It stays rendered (check_ui_flow line 165 reads it).

STEPS 1-4 (step_heading()):
- .step-n stays inside the aria-hidden eyebrow. Drop STEP_TILES and render a 2rem blue square, radius 6px, with the numeral n in white Archivo 800 1rem.
- Eyebrow 'Step n of 4' in sentence case, then the h2 (sr-only prefix kept).
- Each .step: paper ground, 1px --dd-border top rule, padding-top 3.5rem (3rem under 561px). No fills.
- Inputs, the town badge and the action row: one column, 100% width, max 40rem on desktop.
- 'Load the two-town example' is a secondary button; 'Pick items from a list instead' is a text link.
- The photo panel keeps the dashed --dd-line edge on #photo, on surface, radius 14px.

ITEM ROWS (Step 3, .item-row):
- One card: surface, 1px --dd-border, radius 14px, padding 16px, 12px between rows.
- Top line: .item-name (Public Sans 700 1.0625rem) on the left; status on the right.
  - .status-ok = blue text plus check icon ('Matched'/'Ready')
  - .tag-ask = rust stamp ('Needs an answer')
  - .tag-off = neutral stamp
- Rows needing an answer: --dd-ask-soft ground, 4px solid --dd-ask-edge left rule, inside the card radius.
- Quick-pick and detail-q labels use the secondary shape. Selected = blue fill, white text, plus a leading 1em check icon via ::before mask.
- 'Remove this item' is a muted underlined text button, bottom right, 44px.

TRIP PLAN (#plan):
- Summary .sign (verified): blue fill, radius 16px, padding 24px, --dd-shadow. Inside it:
  - .trip-where / .trip-day in --dd-sign-sub, Public Sans 600 1rem, on one line
  - h2 in white
  - meter squares in buff, with the count line in white tabular
  - .when and .coverage at 1.125rem white
  - In dark: #1D4F91 fill plus an inset 1.5px #8FB3EE ring.
- Info-only signs (.sign-svc, .sign-dir): info-soft ground, 1.5px dashed --dd-info-edge, ink text, a chip-dir stamp reading 'Information only'.
- Plan body: everything under the sign sits in ONE surface card (1px --dd-border, radius 16px, padding 20px, 24px from 768px), at 18px type.
- Stops (.stop):
  - grid 2.25rem + 1fr, gap 1rem
  - .stop-mark is a blue square, radius 8px, with a white Archivo 800 numeral, joined by a 2px --dd-route line
  - info-only trips use an info-soft mark with a dashed info-edge ring
  - stop h3 in Archivo 700
  - .visit-time always on its own line directly under the h3: Public Sans 700 1.1875rem, tabular
  - .directions is a blue 700 link with a map-pin icon, 44px
- Bring checklist: covered under TICKS.
- Before you go: 1.125rem ink.
- Folds: 1px hairline top, 48px summary, chevron. Sources inside at .9375rem muted with underlined links.
- .check-first, .not-today, .needs-more: ask-soft card, radius 14px, 4px solid ask-edge left rule, alert icon in the h3.
- .directory, .county: info-soft card, radius 14px, 1.5px dashed info-edge outline, 'i' icon in the h3.
- Print: @media print hides .mast, .hook, steps 1-3 (except the plan), the compare and the footer. The plan prints on white: ink text, blue becomes black with a 1px border, no shadow, stops kept together (break-inside: avoid), source URLs shown after their links.

COMPARE (.compare-box, #compare-result):
- Header: ink card, radius 14px. 'Same pile, two towns' in Archivo 700 buff, one band-muted line under it.
- .cmp-col: two columns from 768px, one on mobile. Surface card, 1px border, radius 14px.
- .cmp-town is a text header (Archivo 700 1.25rem ink) with a 1.5px ink bottom rule, not a filled tile.
- .cmp-flag is a buff stamp.
- .cmp-big is Archivo 800 tabular 2.25rem.
- Status lines: blue with a check icon for placed; rust with an alert icon for check-first.

FOOTER (.foot):
- Ink band.
- 'Check before you go.' in Archivo 700 1.5rem paper. The existing honesty text in band-muted 1rem, max 62ch.
- One credit line: 'Illustrations made with AI for this page. Built for Arbiter Hacks V1 with Python, scikit-learn and Gradio.'

## components
BUTTONS (one pair plus a text link):
- Primary (button.primary, #suggest-btn, #plan-btn, the hero anchor .btn-primary):
  - background --dd-blue; color #fff (dark: #0F1319 on #8FB3EE); border 0
  - radius 10px; min-height 52px; padding 0 1.4rem; Public Sans 700 1.0625rem
  - The ::after slot shows a right arrow mask (M5 12h14 M13 6l6 6-6 6) instead of the diagonal arrow, and becomes the spinner only under .dd-busy
  - Full width under 561px, auto above
  - Hover (fine pointer): --dd-blue-hover, translateY(-1px). Active: translateY(1px) scale(.985)
  - Focus-visible: 3px solid --dd-focus, offset 2px
- Secondary ('Load the two-town example', .compare-box button, #add-typed-btn):
  - surface fill, ink text, 1.5px solid --dd-ink, radius 10px, min-height 48px
  - Hover: background color-mix(in srgb, var(--dd-ink) 6%, var(--dd-surface))
- Text link (Pick items from a list, .row-remove, Change day, nav links):
  - no box; underline 1px, offset 3px; 2px on hover; min-height 44px
  - .row-remove is muted and turns ink on hover

INPUTS (#town, items textarea, #add-box, #day):
- surface fill, 1.5px solid --dd-line (3.87 on white), radius 10px, min-height 52px, 1.0625rem
- Placeholder in muted
- Focus: border --dd-blue plus one 3px --dd-focus outline, offset 2px, on .wrap (as today)
- Labels: Public Sans 700 1rem ink. Info text: .9375rem muted

STAMPS (.chip, .tag, .ba-tag, .cmp-flag), one shape, no pills:
- inline-flex, gap .35rem, padding .3rem .65rem .3rem .5rem, radius 6px, Public Sans 700 .875rem, 16px icon, always with a word
- chip-ok / tag-ok: blue fill, white text, check-badge icon. Dark: #1D4F91 plus an inset 1.5px #8FB3EE ring
- chip-dir: info-soft, info-text, 1.5px DASHED info-edge, 'i' icon
- chip-ask / tag-ask: ask-soft, ask-text, 1.5px SOLID ask-edge, alert-triangle icon
- chip-off / tag-off: off-bg, off-text, 1.5px solid --dd-line, minus-circle icon

QUICK-PICK and DETAIL-Q (.quick-pick label, .detail-q label):
- Secondary shape at 44px, radius 10px, 1.5px --dd-line edge, Public Sans 600 1rem
- Checked: blue fill, white text, blue border, plus a 1em check icon via ::before mask. Dark: #8FB3EE fill, #0F1319 text
- Keep the existing 120ms steps(1) colour switch

CARDS (one style):
- surface, 1px solid --dd-border, radius 14px (16px for the plan sign and plan body), padding 16-24px, no shadow at rest, never lift (cards are not links)
- --dd-shadow only on the verified plan sign and the phone QR card. None in dark

STATUS BLOCKS:
- check-first family: 4px solid ask-edge left rule, ask-soft ground, alert icon
- info family: 1.5px dashed info-edge outline, info-soft ground, 'i' icon
- Same 14px radius; text in the matching -text token or ink
- review-ok: blue-soft ground with a 4px blue left rule. review-ask and field-error: the ask style

STOP LIST:
- grid 2.25rem 1fr
- .stop-mark: blue square, radius 8px, white Archivo 800 numeral. Dark: #1D4F91 plus #8FB3EE ring
- 2px --dd-route connector, ending at the last stop
- Info-only variant: info-soft square with a dashed info-edge ring and info-text numeral

TICKS (.tick):
- 24px boxes, 1.5px --dd-line edge, radius 6px, rows 48px
- Checked: blue fill with a white tick; the label gets line-through in muted

METER:
- 14px squares, radius 3px
- On: buff on the blue sign, blue on info signs. Off: 1.5px outline in the same colour
- Next to it, a tabular text count ('4 of 4 items placed') so the meter is never the only carrier

ACCORDIONS (#photo-path, #about, .fold):
- 1px --dd-border top rule, 48px summary, Public Sans 600 1.0625rem
- muted CSS chevron that rotates 180deg (160ms); open body padding 0 0 1rem

ICONS:
- the existing inline stroke SVG set (.ic) at a 1.75 stroke, 1.1em, inheriting colour
- no icon tiles, no emoji

SKIP LINK and FOCUS:
- unchanged behaviour; restyle as a blue stamp when focused
- every interactive element gets a 3px --dd-focus ring, offset 2px, never removed

## motion
Tokens: --m-in 150ms, --m-out 120ms, --m-press 90ms, --m-ease cubic-bezier(.22,1,.36,1).

1) Hero entrance, once per page load:
- HEAD adds <script>document.documentElement.classList.add('m-enter');setTimeout(()=>document.documentElement.classList.add('m-enter-done'),900)</script>.
- CSS: html.m-enter:not(.m-enter-done) .mast [data-enter] { animation: dd-rise 600ms var(--m-ease) both; animation-delay: calc(var(--d,0) * 70ms) }.
- @keyframes dd-rise { from { opacity: 0; transform: translateY(12px) } }.
- Applies to the eyebrow, h1, lede, fact line and CTA. Without JS, nothing is hidden.

2) Hover and press layer, inside @media (hover: hover) and (pointer: fine):
- Buttons: background-color and transform, 150ms in / 120ms out; -1px lift; press 1px down plus scale(.985) at 90ms.
- Primary arrow: translateX(3px) on hover.
- Text links: underline from 1px to 2px.
- .row-remove: colour steps to ink.
- Before/after handle: scale(1.06) on stage hover.
- No card lifts.

3) Keep the existing functional motion:
- quick-pick 120ms steps(1)
- fold chevron 160ms
- dd-arrive 240ms settle on .trip-head
- dd-fill meter
- dd-flash focus pulse
- busy spinner

4) Nothing else: no fade-in on scroll, no parallax, no looping motion except the spinner.

5) @media (prefers-reduced-motion: reduce):
- animation and transition none on all of the above (entrance, lifts, presses, arrow, chevrons, arrive, fill, flash)
- the spinner becomes a static ring at .6 opacity
- the JS scroll-to-plan uses behavior 'auto'

## bans
- Violet, indigo, lavender, or purple-to-blue gradients.
- Any gradient ground, gradient text, glow, glass blur, noise, grain or paper texture.
- mosaic() and every pastel tile wall (how-it-works tiles, county tiles, STEP_TILES colours).
- Rows of three identical cards.
- Lime, teal, salmon or pink accents. Only blue, buff and rust signal anything, and buff is also the brand accent on the ink band.
- Pill buttons or pill chips. 999px radius is allowed only on the before/after handle.
- A diagonal external-link arrow on in-page buttons.
- Uppercase letter-spaced eyebrows.
- Display weights under 600.
- A centred hero.
- Captions under images, or the AI note mid-page.
- Emoji icons.
- Fade-in on scroll, parallax, carousels, auto-play.
- Any shadow except --dd-shadow on the plan sign and QR card.
- More than one dark band style.
- Invented stats, testimonials, user counts, logos, seals or quotes. Every number comes from app data ('93' is len(RULESETS)).
- Colour-only status. Every state has a word and an icon, and info vs check-first also differ by dashed vs solid edge.
- Text under 15px, except one- or two-word stamps at 14px.
- Removing, renaming or hiding any elem_id, data-* attribute, #dd-live, the skip link, or any class read by JS or check_ui_flow.py. .mast-cov stays rendered with its text unchanged.
- A third font family, or non-Google font sources.
- Changing rule wording, hours, sources, the model, or the never-guess behaviour.