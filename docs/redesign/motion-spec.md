# OneTrip motion spec: "One line, one trip"

Replaces the `## motion` section of `docs/redesign/spec.md`, and its bans on scroll reveals and auto-play, because the user asked for visible motion. Palette, type, layout, wording and facts stay as that spec has them.

Items marked **[tested]** were run against the real app in headless Chrome (Gradio 6.31, 14 Dec 2026). Everything else comes from reading the source and needs checking once built.

## 1. The idea

One Jersey blue route line runs down the page.

1. **Hero (signature moment):** a pile drops, sorts itself into a row, the line draws past it, and a pin lands.
2. **How list:** scrolling draws the line through squares 1, 2, 3.
3. **Before/after:** the picture sweeps from "before" to "after" and back, once.
4. **Ink band (scroll showpiece):** a card opens to full bleed, the hook inks up word by word, and 93 rolls in.
5. **Steps 1 to 4:** a short piece of the line draws over each heading. Forms never move.
6. **Trip plan (product payoff):** placed-item squares fly from the button into the sign, then the line draws from stop to stop as you scroll.
7. **Compare (judging hook):** one card splits into two towns.

After these, the page is still. There are no loops except the existing busy spinner.

### Cut, and why

| Cut | Reason |
|---|---|
| Lenis, pinning, scroll snapping | Fights `ddGo`, `ddShow`, `a.dd-jump` and Gradio's lists |
| three.js, Matter.js | Heavy or not vendored, and a live simulation gives a different take each time |
| Counting up to 93 or any other number | Shows false totals on the way |
| Cursor hatch on the sign, card and row hover lifts, marquee | Compete with the content |
| Token layer on `body`, compare tokens | The real meter squares can fly without extra nodes |
| Plan button nudge, stop-number pulses, "identical plan" settle | Small effects with extra state to track |
| JS-driven plan route | CSS scroll timelines do it and survive Svelte's patches |

## 2. Motion system

| Token | Value | Use |
|---|---|---|
| `--dd-ease` / GSAP `power4.out` | `cubic-bezier(.22,1,.36,1)` (the same curve) | Everything that arrives |
| `--m-move` / GSAP `power3.inOut` | `cubic-bezier(.76,0,.24,1)` | Everything that travels between two places |
| `power2.in` | hero only | Falling items and the pin |
| `none` | scrubbed motion only | Scroll-linked |

- Durations: **120, 240, 480, 960 ms**. The only exceptions are the hero beats in section 5, the slider sweep in 6.2, and the existing 90/150 ms press and hover and 160 ms chevrons.
- Stagger: 40 ms for small parts, 100 ms for blocks.
- Travel: 24px for blocks, 14px at 560px and below.
- Animate only `transform`, `opacity` and `clip-path`. The slider's `--pos` drives a clip-path and a transform.
- **Fail-soft rule:** outside the hero, nothing starts fully hidden. Dimmed content starts at opacity `.16`, so a stalled script or a full-page screenshot still shows it. The one exception is the 93's digits while their reel covers them.

### Two engines, one boundary

| Area | Engine | Why |
|---|---|---|
| `.mast` (hero, how, before/after, band) | GSAP + ScrollTrigger | Our static HTML. The node stayed the same through suggest, plan, compare and town switch **[tested]** |
| Everything Gradio updates (step headings, rows, town note, `#plan`, `#compare-result`) | Native `el.animate()` (WAAPI) | Gradio patches these nodes in place and strips attributes we add: an inline style was gone after an update, but a running WAAPI animation survived **[tested]** |
| Plan route line | CSS `view-timeline` | No JS, survives patches, tracked scroll exactly at 0/25/50/100% **[tested]** |

Never use GSAP, split text, add nodes or add classes inside the second group.

## 3. Files

| File | Change |
|---|---|
| `static/vendor/gsap.min.js`, `static/vendor/ScrollTrigger.min.js` | New. Copy from `prototype/vendor/` unchanged, with licence headers |
| `static/motion.js` | New. All motion code |
| `app.py`: `gr.set_static_paths(...)` | `gr.set_static_paths(paths=[ASSETS, STATIC])` |
| `app.py`: `HEAD` | Replace the `m-enter` script with the loader below |
| `app.py`: `masthead()` | Add `hero_stage()` after the `.mast-go` paragraph, inside `.mast-hero` |
| `app.py`: end of `CSS` | One block headed `/* ==== Motion (2026-12-14): docs/redesign/motion-spec.md ==== */` |
| `app.py`: old hero CSS | Delete `@keyframes dd-rise`, the `html.m-enter...` rule and its comment, and the `html.m-enter` line in the second reduced-motion block |

Leave `JS`, `before_after.py`, Python callbacks, `data/`, rules and model code alone. Keep these strings, which tests read: `background-color 120ms ease-out`, `animation: dd-arrive 240ms var(--dd-ease)`, `translateY(6px)`, `town !== lastTown`, `void head.offsetWidth`. The **first** `@media (prefers-reduced-motion: reduce)` block in `CSS` must stay first and keep its contents.

### Loading

`gradio_api/file=` serves any folder registered with `gr.set_static_paths`, and relative URLs resolve through Gradio's `<base href="./">`, as the slider pictures already do. No custom route is needed.

Gradio injects `HEAD` from its own script when the app starts, so external scripts in it do not block. Adding them with `async = false` keeps their order. Measured locally: both libraries had run about 40 ms after `HEAD`, 5 to 28 ms **before** the masthead mounted, at 390, 1180 and 1440px **[tested]**. `motion.js` can therefore hide the hero after confirming GSAP, without a flash.

```python
STATIC = Path(__file__).parent / "static"

def motion_loader():
    """Loads the local GSAP files, then motion.js, in order. Reduced motion loads nothing; a missing file hides nothing."""
    names = ("vendor/gsap.min.js", "vendor/ScrollTrigger.min.js", "motion.js")
    urls = [f"gradio_api/file=static/{n}?v={int((STATIC / n).stat().st_mtime)}" for n in names]
    return ("<script>(function(){if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
            f"{urls!r}.forEach(function(u){{var s=document.createElement('script');s.src=u;s.async=false;"
            "document.head.appendChild(s);});})();</script>")
```

Define both above `HEAD`, and end `HEAD` with `+ motion_loader()`. `?v=` stops a stale cached file during edits.

### CSS facts to respect

- Gradio adds the CSS raw and again prefixed. The prefixed base rules beat raw rules rooted at `html` or `body`. Use an `html.` state class only for properties that no base rule sets. Put other state classes on nodes inside `.mast`.
- **Gradio drops `@supports` blocks entirely [tested].** Don't use them. `@media` and `@keyframes` work.
- Use `--dd-*` tokens only. Add no `.dark` overrides.
- Gradio's prose rules recolour every descendant, so `currentColor` inside an SVG is unreliable. Give SVG shapes explicit `fill` and `stroke` tokens.

## 4. `static/motion.js` structure

```js
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  if (calm.matches || window.__ddMotion) return;
  window.__ddMotion = true;
  const root = document.documentElement;
  const OUT = 'cubic-bezier(.22,1,.36,1)', MOVE = 'cubic-bezier(.76,0,.24,1)';
  const attempt = (fn) => { try { return fn(); } catch (e) { console.warn('OneTrip motion skipped:', e); } };

  attempt(product);                                    // WAAPI part; does not need GSAP
  if (!window.gsap || !window.ScrollTrigger) return;   // nothing has been hidden
  gsap.registerPlugin(ScrollTrigger);
  ScrollTrigger.config({ignoreMobileResize: true});
  root.classList.add('m-armed');                       // hides only the hero, only now
  const disarm = () => root.classList.remove('m-armed');
  const safety = setTimeout(disarm, 3000);
  whenPresent('.mast h1', (h1) => {                    // MutationObserver; gives up and disarms after 10 s
    if (!attempt(() => { hero(h1, () => { clearTimeout(safety); disarm(); }); return true; })) disarm();
    attempt(story);
  });
})();
```

- `hero(h1, started)` sets its GSAP start states, then calls `started()`.
- The `/phone` page has no `.mast h1`, so motion gives up there and leaves it alone.
- `document.fonts.ready.then(() => ScrollTrigger.refresh())` once. Never refresh after plan runs: everything Gradio changes sits below the story.
- If `calm` turns on mid-visit: finish the hero, revert the `gsap.matchMedia()`, and finish all WAAPI animations.
- On `beforeprint`: finish the hero and all WAAPI animations.

## 5. Hero: "Pile to pin"

### Markup

`hero_stage()` returns decoration only, with no words or ids:

```html
<div class="mast-stage" aria-hidden="true">
  <svg class="st-route st-route-w" viewBox="0 0 812 400"><path d="M6 356H600C664 356 716 330 716 240"/></svg>
  <svg class="st-route st-route-n" viewBox="0 0 100 200" preserveAspectRatio="none"><path d="M0 176H90"/></svg>
  <span class="st-item st-laptop"><svg viewBox="0 0 76 76">
    <rect class="a" x="14" y="20" width="48" height="36" rx="4"/><rect class="b" x="20" y="26" width="36" height="24" rx="2"/>
    <path class="a" d="M14 56h48l8 12a4 4 0 0 1-3 6H9a4 4 0 0 1-3-6z"/></svg></span>
  <span class="st-item st-bag"><svg viewBox="0 0 76 76">
    <path class="a" d="M16 30h44l6 38a6 6 0 0 1-6 6H16a6 6 0 0 1-6-6z"/><path class="n" d="M26 38V20a12 12 0 0 1 24 0v18"/></svg></span>
  <span class="st-item st-paint"><svg viewBox="0 0 76 76">
    <path class="n" d="M16 30a22 22 0 0 1 44 0"/><rect class="a" x="12" y="28" width="52" height="46" rx="4"/>
    <path class="c" d="M12 32a4 4 0 0 1 4-4h44a4 4 0 0 1 4 4v10c-5 0-5 10-11 10s-5-10-11-10-5 16-11 16-5-16-10-16-4 6-9 6z"/></svg></span>
  <span class="st-item st-towels"><svg viewBox="0 0 76 76">
    <rect class="a" x="8" y="56" width="60" height="18" rx="9"/><rect class="d" x="11" y="38" width="54" height="18" rx="9"/>
    <rect class="b" x="8" y="20" width="60" height="18" rx="9"/></svg></span>
  <span class="st-ring"></span>
  <span class="st-pin"><svg viewBox="0 0 80 110">
    <path class="p" d="M40 108S6 70 6 40a34 34 0 0 1 68 0c0 30-34 68-34 68z"/><path class="st-check" d="m25 41 11 11 20-22"/></svg></span>
</div>
```

These match the before/after pile: laptop, bag, paint can, towels. Never label them or link one to a destination. The paint sits in its can, as in the "after" picture.

### CSS (the finished picture is the default)

```css
.mast-hero { position: relative; isolation: isolate; }
.mast-stage { position: relative; z-index: -1; pointer-events: none; height: 200px; max-width: 480px; margin-top: 24px; }
.mast-stage svg { display: block; width: 100%; height: 100%; overflow: visible; }
.st-route { position: absolute; inset: 0; }
.st-route path { fill: none; stroke: var(--dd-blue); stroke-width: 4; stroke-linecap: round; vector-effect: non-scaling-stroke; }
.mast-stage .st-route-w { display: none; }
.st-item { position: absolute; width: 56px; height: 56px; margin-left: -28px; top: 117px; }
.st-laptop { left: 13%; } .st-bag { left: 32%; } .st-paint { left: 51%; } .st-towels { left: 70%; }
.st-item svg * { stroke: var(--dd-ink); stroke-width: 3; stroke-linejoin: round; stroke-linecap: round; }
.st-item .a { fill: var(--dd-surface); } .st-item .b { fill: var(--dd-blue-soft); }
.st-item .c { fill: var(--dd-buff); } .st-item .d { fill: var(--dd-ask-soft); } .st-item .n { fill: none; }
.st-pin { position: absolute; left: 90%; top: 96px; width: 58px; height: 80px; margin-left: -29px; transform-origin: 50% 100%; }
.st-pin .p { fill: var(--dd-sign-fill); stroke: var(--dd-blue); stroke-width: 3; }
.st-pin .st-check { fill: none; stroke: #fff; stroke-width: 7; stroke-linecap: round; stroke-linejoin: round; transform-box: fill-box; transform-origin: 50% 50%; }
.st-ring { position: absolute; left: 90%; top: 176px; width: 64px; height: 20px; margin: -10px 0 0 -32px; border: 3px solid var(--dd-blue); border-radius: 50%; opacity: 0; }
@media (min-width: 900px) {
  .mast-hero { padding-bottom: 132px; }
  .mast-stage { position: absolute; left: 0; right: 0; bottom: 0; height: 400px; max-width: none; margin: 0; }
  .mast-stage .st-route-w { display: block; } .mast-stage .st-route-n { display: none; }
  .st-item { width: 76px; height: 76px; margin-left: -38px; top: 278px; }
  .st-laptop { left: 230px; } .st-bag { left: 340px; } .st-paint { left: 450px; } .st-towels { left: 560px; }
  .st-pin { left: 716px; top: 130px; width: 80px; height: 110px; margin-left: -40px; }
  .st-ring { left: 716px; top: 240px; }
}
html.m-armed .mast [data-enter], html.m-armed .mast-stage { opacity: 0; }
.w-mask { display: inline-block; clip-path: inset(-.06em -.1em -.2em); }
.w { display: inline-block; }
.chip-ok .ic * { color: #fff !important; }   /* existing bug: prose colour paints the check dark on blue */
```

From 900px up the column is always 812px, so pixel positions are safe. The stage's space is reserved in CSS, so nothing shifts. `.how` moves down about 132px on desktop and 224px on phones. The phone button keeps its place, ending at y 644. Don't use `visibility` or `autoAlpha`: the button must stay focusable.

### Headline split

Rebuild the `h1` as text nodes for whitespace and `span.w-mask > span.w` for each word, set with `textContent`. No `aria-label` and no `aria-hidden` are needed, because the real words stay in the DOM. With this exact recipe, `innerText` was identical, the height unchanged, and no word moved more than 1px at 390, 1180 and 1440px **[tested]**. Don't use `overflow: hidden`, which shifts baselines. If `offsetHeight` changes after the split, restore the text and fade the whole `h1` instead. When the hero finishes, put the original plain text back.

### Timeline

Start after `Promise.race([document.fonts.ready, 600 ms])`. It plays once per load and has no ScrollTrigger.

| At (s) | Target | Motion | Duration, ease |
|---|---|---|---|
| 0 | `.mast-eyebrow` | opacity 0 to 1, y 12 to 0 | .48 `power4.out` |
| .05 | `h1 .w` | yPercent 130 to 0, stagger .04 | .96 `power4.out` |
| .25 | `.st-item`: paint, towels, bag, laptop | fall into the pile: y from -420 (-260 narrow), opacity 0 to 1 in the first .12, stagger .1; then 12px up and down, .12 each | .48 `power2.in` |
| .55 / .65 / .75 | `.mast-lede`, `.mast-fact`, `.mast-go` | opacity 0 to 1, y 16 to 0 | .48 `power4.out` |
| 1.5 | `.st-item`: laptop, bag, towels, paint | pile to seats: x and rotation over .72 `power3.inOut`; y arcs 64px up (.36 `power2.out`) and down (.36 `power2.in`); stagger .09 | .72 |
| 2.2 | the visible `.st-route` | clip-path `inset(-20px 100% -20px -10px)` to `inset(-20px -10px -20px -10px)` | .96 `power3.inOut` |
| 2.95 | `.st-pin` | opacity to 1 at once, y -160 to 0, then scaleY 1, .88, 1 over .24 | .30 `power2.in` |
| 3.25 | `.st-ring` | scale .4 to 1.8, opacity .9 to 0 | .48 `power4.out` |
| 3.25 | `.st-check` | scale 0 to 1 | .24 `power4.out` |
| 3.3 | `.mast-fact .chip-ok` | scale 1, 1.08, 1 | .24 |

The message and button are readable by 1.25s, and everything ends by about 3.75s.

Pile poses are target base-centre positions. Subtract each seat to get `x` and `y`. Rotate about the item's centre.

| Item | Wide (x, base y, rotation) | Narrow (x from stage centre, base y, rotation) |
|---|---|---|
| paint | 676, 354, -78 | -32, 173, -78 |
| towels | 752, 354, 6 | 32, 173, 6 |
| bag | 728, 296, -8 | 14, 130, -8 |
| laptop | 690, 250, 14 | -12, 96, 14 |

Seat base y is 354 wide and 173 narrow.

### Lifecycle

`finish()` can run any number of times: kill the timeline, restore the `h1`, `gsap.set(nodes, {clearProps: 'all'})`, and disarm. Call it on completion, on any error, when `.mast-hero` leaves the viewport (IntersectionObserver), when the 900px breakpoint changes, and 8s after start as a backstop. On the first `pointerdown` or `keydown`, set `tl.timeScale(3)` so a person in a hurry isn't kept waiting.

## 6. Scroll story (GSAP, inside `.mast`)

Wrap it in `gsap.matchMedia()` with `wide: '(min-width: 768px)'` and `narrow: '(max-width: 767px)'`. Return a cleanup that restores split text and removes added nodes, classes and `--p`. Scrubs use `scrub: .6`. All content is in normal flow.

### 6.1 How list: the line passes 1, 2, 3

```css
.how { position: relative; }
.how::before { content: ""; position: absolute; background: var(--dd-blue); pointer-events: none;
  left: calc(1.125rem - 1.5px); top: 28px; bottom: 28px; width: 3px; transform: scaleY(var(--p, 0)); transform-origin: 50% 0; }
.how li span { position: relative; isolation: isolate; background: var(--dd-paper); }
.how li span::before { content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit; background: var(--dd-blue);
  transform: scale(0); transition: transform 240ms var(--dd-ease); }
.how li.on span::before { transform: none; }
.how li.on span { color: var(--dd-on-blue) !important; }
@media (min-width: 768px) { .how::before { left: 0; right: 0; top: -2px; bottom: auto; width: auto; height: 3px;
  transform: scaleX(var(--p, 0)); transform-origin: 0 50%; } }
```

- Trigger `.how`, `start: 'clamp(top 88%)'`, `end: 'top 45%'`, scrub. `clamp` matters because on desktop the list is already near the fold at scroll 0.
- `onUpdate` sets `--p` on `.how` and toggles `.on` on item `i` once progress passes `[.04, .36, .70][i]` (wide) or `[.04, .5, .96][i]` (narrow). It reverses.
- Without JS the list looks as it does today.

### 6.2 Before/after: the sweep

Move the handle from `left` to a transform:

```css
.ba-handle { left: 0; width: 100%; margin: 0; background: none; box-shadow: none; transform: translateX(var(--pos)); }
.ba-handle::before { content: ""; position: absolute; top: 0; bottom: 0; left: -1px; width: 2px; background: #fff; box-shadow: 0 0 0 1px rgba(20, 24, 31, .4); }
.ba-handle svg { left: 0; }
@media (forced-colors: active) { .ba-handle { background: none; } .ba-handle::before { background: CanvasText; } }
```

- `.ba-h`: split into `.w` words (no masks). Opacity .16 to 1 and y `.2em` to 0, stagger .5, scrubbed `top 90%` to `top 62%`. This "ink up" is the one text treatment for scrolled display text.
- `.ba-stage`: clip-path `inset(8% 6% 8% 6% round 14px)` to `inset(0% 0% 0% 0% round 14px)`, scrubbed `top 95%` to `top 50%`. Clear the clip-path on `focusin`, so the focus outline is never cut, and whenever progress is 1.
- Both `.ba-stage img` together: scale 1.12 to 1, scrubbed `top bottom` to `center center`. Use one tween for both, so the pictures stay aligned.
- Sweep, once at `top 45%`: tween a proxy that writes `--pos` from 32% to 88% (1.4s `power3.inOut`), hold .4s, then back to 32% (.96s `power3.inOut`). It must end at 32%, which is the range input's value.
- `pointerdown`, `focusin`, `keydown` or `input` on `.ba-range` kills the sweep for good and sets `--pos` from the input's value. If the sweep hasn't started, it never will. Never change the input's value or `aria-valuetext`, and never dispatch events.

### 6.3 Ink band: the scroll showpiece

Selector: `.mast > .hook.band`. Never match `.hook-sm`, the compare header.

```css
.hook-top .hook-line { display: block; }   /* was flex, which would drop the spaces between split words */
.hook-top .eyebrow { font-family: var(--dd-display); font-weight: 700; font-size: clamp(1.7rem, 5vw, 2.35rem); line-height: 1.1; font-stretch: 108%; letter-spacing: -.015em; }
.hook-top .hook-line { margin-top: .15em; }
.hook-num .d { display: inline-block; position: relative; clip-path: inset(0); }
.hook-num .reel { position: absolute; inset: 0 auto auto 0; font-style: normal; }
.hook-num .reel::before { content: attr(data-reel); white-space: pre; }
```

The eyebrow change is static: "Same pile of stuff. 93 NJ towns. Different plans." then reads as one display-size hook.

1. **Card to full bleed.** `fromTo` clip-path, scrubbed `top 95%` to `top 35%`, `ease: 'none'`, `invalidateOnRefresh: true`, with function values: `inset(0px -${n}px 0px -${n}px round 28px)` (n = 24 wide, 8 narrow) to `inset(0px -${b}px 0px -${b}px round 0px)` where `b = Math.ceil((innerWidth - band.offsetWidth) / 2) + 2`. The band's existing `100vmax` shadow supplies the ink, so this adds no page width.
2. **Hook words.** Split the text of `.hook-top .eyebrow` and `.hook-line` into `.w`. Ink up, scrubbed `top 78%` to `top 38%` on `.hook-top`.
3. **The 93.** Wrap each digit in `span.d > span.r`. Add one empty `i.reel` per digit with `data-reel` set to a blank row and then the real digit, so no wrong total can be read. Set `.r` to opacity 0 and roll the reel with `y` from 0 to `-(rows - 1) * rowHeight` (row height = the digit's `offsetHeight`), 1.44s `power4.out`, with the second digit .12s later, once at `.hook-count` `top 82%`. Then show `.r` and remove the reels. `innerText` stays "93" throughout. Width and height were unchanged with the digits wrapped **[tested]**. Read the digits from the DOM; never hard-code 93.
4. `.hook-num` scale .72 to 1, scrubbed `top 95%` to `top 45%`, origin `100% 100%` wide and `0% 100%` narrow.
5. **Area rows.** Each `.hook-areas p`: opacity .16 to 1, its `span` x -24 to 0, its `small` x 24 to 0, .48s `power4.out`, stagger .1, once at `.hook-areas` `top 85%`.
6. `.mast-cov` doesn't animate. It is the careful coverage statement, and `check_ui_flow.py` reads it.

## 7. Product feedback (WAAPI, in Gradio-owned HTML)

```js
const play = (el, frames, o = {}) => el && !calm.matches && el.animate
  ? el.animate(frames, {duration: 240, easing: OUT, fill: 'backwards', ...o}) : null;
```

- `whenSeen(el, anims, limit)`: pause the animations at time 0. Play them when an IntersectionObserver (`rootMargin: '0px 0px -8% 0px'`) sees `el`, or on `focusin` inside it. If `limit` is set, finish them after that many ms.
- One MutationObserver on `document.body` (`childList, subtree, characterData`) calls `scan()`. Its callback runs before paint, so nothing flashes. `scan()` compares remembered **text signatures**, not nodes, because Gradio reuses nodes. Return early when nothing changed.
- `fill: 'backwards'` leaves no transform behind, so Gradio's dropdown lists are never trapped in a transformed row. Never animate `.step`, fields, buttons, labels, or `!important` properties such as row backgrounds and borders.
- In this section "dim" means opacity .16 to 1.

| Moment | Trigger | Motion |
|---|---|---|
| **Step heading** | each `.step-h` once, through `whenSeen` with no limit. Key it by its `.step-n` text, so a remount doesn't replay | `.step-n` scale .4 and rotate -12deg to rest, 480ms; `h2` dim and y 24 to 0, 480ms, 80ms delay; `::before` line scaleX 0 to 1, 960ms `MOVE`, with `pseudoElement: '::before'` |
| **Town note** | `#town-note` text changes after first load | its `.chip`: scale 1.25 to 1, 240ms |
| **Rows arrive** | visible `:not(.item-row) > .item-row[id]` with a new id or a changed `.item-name`. Forget ids that go away | row dim and y 24 to 0 (14 narrow), 480ms, stagger 40ms capped at 240; its `.tag` or `.status-ok` scale 1.25 to 1, 240ms, 160ms later. `whenSeen`, limit 1200. Finish a row's animation on `focusin` |
| **Answer confirmed** | same id and name, `.tag-ask` becomes `.status-ok` | `.status-ok` stamps: scale 1.5 and rotate -5deg to none, 240ms |
| **All ready** | `#review-line .review-ok` appears | clip-path `inset(0 100% 0 0)` to `inset(0)`, 240ms |
| **Trip plan** | see below | |
| **Compare** | see below | |

Step line, whose finished state is always visible. It sits on the step's top hairline (3.5rem above the heading, 3rem at 560px and below):

```css
.step-h { position: relative; }
.step-h::before { content: ""; position: absolute; left: 0; top: calc(-3.5rem - 2px); width: 4rem; height: 3px; background: var(--dd-blue); transform-origin: 0 50%; }
@media (max-width: 560px) { .step-h::before { top: calc(-3rem - 2px); } }
```

One-tap choice check, in CSS:

```css
@keyframes m-check { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
.quick-pick label:has(input:checked)::before, .detail-q label:has(input:checked)::before { animation: m-check 120ms var(--dd-ease); }
```

### Trip plan: the squares fly into the sign

A capture-phase click listener on `#plan-btn` stores the time and the button's centre. Run the full reveal when `#plan .trip` first appears, when its text changes within 8s of a press, or when it changes after the "Show ... full plan" button (`.compare-box button:not(#compare-btn)`). In that last case use `whenSeen` on `.sign`, limit 2500. Any other change animates only meter squares that became `.on` (scale .4 to 1, 240ms). The existing `dd-arrive` still handles a plain town change.

| ms | Element | Motion |
|---|---|---|
| 0-480 | `#plan .sign` | clip-path `inset(-400px -24px 100% -24px)` to `inset(-400px -24px -24px -24px)`, `OUT`. Don't move the sign itself |
| 120-600 | `.sign h2` | dim, y 24 to 0 |
| 160-920 | each `.meter i.on` | from the button's centre, through a raised and sideways midpoint, to its own place: translate and scale 1.6 to 1, 480ms `MOVE`, stagger 40 |
| 360-840 | `.stop`, `.check-first`, `.not-today`, `.home` | dim, y 24 to 0, stagger 100, at most 4 steps |
| 480-720 | `.stop-mark` | scale 1.4 to 1 |

The large negative top inset lets the squares show while they are still above the sign. The squares are the real meter squares, one per placed item, so nothing is invented and nothing is added to the DOM. The meter sat 190px below the button at 1180px **[tested]**. If the button is off-screen, or more than 600px away, start each square 40px above its place.

### Trip plan: the line from stop to stop

CSS only:

```css
.stop { view-timeline: --dd-stop block; }
.stop:not(:last-child)::after { content: ""; position: absolute; left: calc(1.125rem - 1.5px); top: 2.45rem; bottom: .2rem; width: 3px;
  background: var(--dd-blue); transform-origin: 50% 0; }
.trip:has(.sign-svc) .stop:not(:last-child)::after { background: var(--dd-info-edge); }
@keyframes m-draw { from { transform: scaleY(0); } }
@media (max-width: 560px) { .stop:not(:last-child)::after { left: calc(1rem - 1.5px); top: 2.2rem; } }
@media (prefers-reduced-motion: no-preference) {
  .stop:not(:last-child)::after { animation: m-draw linear both; animation-timeline: --dd-stop;
    animation-range: cover 40vh cover calc(100% - 60vh); } }
```

The line's head stays 60% of the way down the screen. Keep `.stop::before` as the grey base. The `animation` shorthand must come before `animation-timeline`. A browser without scroll timelines runs a 0s animation and shows the full line. At 560px and below, check which `.stop` column width wins and centre the line on the marker.

### Compare: one card becomes two

Trigger: `#compare-result .cmp-grid` appears or its text changes. `whenSeen` on the grid, limit 1200. Measure both `.cmp-col` boxes first.

| ms | Element | Motion |
|---|---|---|
| 0-960 | both `.cmp-col`, side by side | start stacked at the grid's centre, then part to their places, `MOVE` |
| 0-960 | second `.cmp-col`, when stacked (same left edge) | starts over the first, then slides down to its place |
| 480-960 | `.cmp-big` | dim, y 24 to 0 |
| 640 on | `.cmp-col li`, matching rows in both towns together, `.cmp-ask` last | dim, x -24 to 0, 240ms, stagger 100 |
| after its row | `.cmp-ask > span` | stamp: scale 1.25 to 1, 240ms, origin left |

This is the strongest moment after the hero because it is the pitch: same pile, two towns, two plans. The cards only move inward from their places, so there is no sideways scroll. Don't count the stop numbers up.

### Hover and press

Keep the existing layer, with two changes inside its `(hover: hover) and (pointer: fine)` query: the primary arrow moves 5px instead of 3px, and the secondary buttons get `:active { transform: scale(.97); }`.

## 8. Reduced motion, print, forced colours

Put this last in the CSS block:

```css
@media (prefers-reduced-motion: reduce) {
  .stop::after, .how li span::before, .quick-pick label::before, .detail-q label::before { animation: none !important; transition: none !important; }
  .secondary-actions button, .compare-box button, .add-row button { transition: none !important; transform: none !important; }
}
@media print { .mast-stage { display: none !important; } }
@media (forced-colors: active) { .mast-stage { display: none; } .mast-hero { padding-bottom: 0; } }
```

- With reduced motion the loader adds no scripts. The page shows the finished hero picture, outlined how squares, the slider at 32%, the plain band, and the full plan line.
- Print already hides `.mast`, the steps and compare. The plan's base styles are its final state.

## 9. Build order

Each stage leaves a working page.

1. Files, loader, static path, CSS block, reduced-motion rules.
2. Hero.
3. Ink band.
4. Trip plan and compare.
5. Before/after and how list.
6. Step headings, rows, small stamps.

## 10. Acceptance checks

Run the app on a spare port with `GRADIO_SERVER_PORT`, never 7860, and stop it by its own pid. `check_ui_flow.py` and `check_ui_motion.py` have 7860 written in, so run scratch copies with the port changed.

1. `.venv/bin/python -m unittest discover tests` passes.
2. `check_ui_flow` passes for mobile and desktop, light and dark, and `--reduced`.
3. `check_ui_motion` still reports one `dd-arrive` per town change.
4. At 390 and 1440px, light and dark: `scrollWidth <= innerWidth` during and after the hero, the band and the compare split.
5. `.mast` `innerText` is identical before, during and after motion. The top of `.how` doesn't move while the hero plays.
6. With each vendor file, then `motion.js`, returning 404: everything is visible and there are no uncaught errors.
7. Pressing "Plan my trip" at 0.3s works and lands on the town box.
8. Dragging, or pressing arrow keys, during the sweep takes over at once and the handle matches the value.
9. Scrolling fast to the bottom and back, and resizing across 768 and 900px mid-scroll: no leftover clip, dimmed text or reel.
10. Opening a row's list during arrival puts the list in the right place.
11. Pressing "Make my trip plan" twice, a one-stop trip, a no-stop trip, an information-only town and a directory-only town all end in a clean final state.
12. Look at frames at 0.6, 1.4, 2.4, 3.2 and 4.0s of the hero and confirm the drawings look right. The SVG shapes and pile poses here have not been rendered yet, so adjust them by eye.

## 11. For the demo video

Record at 1440x900 with `?__theme=light`, which skips the theme reload. Hold for 4s on the hero, scroll slowly through the band, load the two-town example, answer the paint question, make the plan, scroll between the stops, then press Compare. Reload to replay the hero.
