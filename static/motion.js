// OneTrip's page motion: one blue route line runs down the page. Plan: docs/redesign/motion-spec.md
//
// Two parts, because the page has two owners:
// - the masthead (.mast) is our own HTML, so GSAP and ScrollTrigger animate it;
// - everything below is redrawn by Gradio, so it only gets the browser's own el.animate(), which adds
//   no nodes, classes or styles that Gradio could trip over.
// Nothing here changes what the app decides. If this file or GSAP is missing, the finished page shows.
(() => {
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  if (calm.matches || window.__ddMotion) return;
  window.__ddMotion = true;

  const root = document.documentElement;
  const OUT = 'cubic-bezier(.22,1,.36,1)';   // things that arrive
  const MOVE = 'cubic-bezier(.76,0,.24,1)';  // things that travel between two places
  const DIM = 0.16;                          // waiting content stays faintly visible, never hidden
  const travel = () => (innerWidth <= 560 ? 14 : 24);
  const attempt = (fn) => { try { return fn(); } catch (e) { console.warn('OneTrip motion skipped:', e); } };
  const atRest = [];                         // functions that jump running animations to their final state
  const undoStory = [];                      // functions that take the scroll story off the page again

  attempt(product);                          // these two do not need GSAP
  attempt(ink);
  const rest = () => atRest.forEach(attempt);
  calm.addEventListener('change', () => { if (calm.matches) { rest(); undoStory.forEach(attempt); } });
  window.addEventListener('beforeprint', rest);

  if (!window.gsap || !window.ScrollTrigger) return;  // nothing has been hidden
  gsap.registerPlugin(ScrollTrigger);
  ScrollTrigger.config({ignoreMobileResize: true});
  root.classList.add('m-armed');             // hides only the hero, and only now
  const disarm = () => root.classList.remove('m-armed');
  const safety = setTimeout(disarm, 3000);
  whenPresent('.mast h1', (h1) => {
    const ok = attempt(() => { hero(h1, () => { clearTimeout(safety); disarm(); }); return true; });
    if (!ok) disarm();
    attempt(story);
  });

  // ---------- helpers ----------

  // Calls found(el) as soon as the element is on the page. Gives up after 10 seconds.
  function whenPresent(selector, found) {
    const el = document.querySelector(selector);
    if (el) return found(el);
    const stop = () => { watcher.disconnect(); clearTimeout(timer); };
    const watcher = new MutationObserver(() => {
      const late = document.querySelector(selector);
      if (late) { stop(); found(late); }
    });
    const timer = setTimeout(() => { stop(); disarm(); }, 10000);
    watcher.observe(root, {childList: true, subtree: true});
  }

  // Wraps each word in <span class="w">. The real words and spaces stay, so the text reads the same to
  // screen readers. Returns the words and a function that puts the plain text back.
  function splitWords(el, masked) {
    const plain = el.textContent, words = [];
    el.textContent = '';
    plain.split(/(\s+)/).filter(Boolean).forEach((part) => {
      if (!part.trim()) { el.append(part); return; }
      const word = document.createElement('span');
      word.className = 'w';
      word.textContent = part;
      words.push(word);
      if (masked) {
        const mask = document.createElement('span');
        mask.className = 'w-mask';
        mask.append(word);
        el.append(mask);
      } else el.append(word);
    });
    return {words, restore: () => { el.textContent = plain; }};
  }

  // ---------- hero: a pile drops, sorts itself into a row, the line draws past it, a pin lands ----------

  function hero(h1, started) {
    const box = h1.closest('.mast-hero'), stage = box.querySelector('.mast-stage');
    const one = (selector) => box.querySelector(selector);
    const wideQuery = matchMedia('(min-width: 900px)'), wide = wideQuery.matches;
    const route = one(wide ? '.st-route-w' : '.st-route-n');
    const pin = one('.st-pin'), ring = one('.st-ring'), check = one('.st-check'), chip = one('.mast-fact .chip-ok');
    const eyebrow = one('.mast-eyebrow'), copy = ['.mast-lede', '.mast-fact', '.mast-go'].map(one);
    const items = ['paint', 'towels', 'bag', 'laptop'].map((name) => one('.st-' + name));
    const seatBase = wide ? 354 : 173;
    // Where each item lies in the pile: x, height of its base, tilt. (Phones measure x from the middle.)
    const pile = wide ? [[676, 354, -78], [752, 354, 6], [728, 296, -8], [690, 250, 14]]
                      : [[-32, 173, -78], [32, 173, 6], [14, 130, -8], [-12, 96, 14]];
    const poses = items.map((el, i) => {
      const [x, base, rotation] = pile[i], seatX = el.offsetLeft + el.offsetWidth / 2;
      return {x: (wide ? 0 : stage.offsetWidth / 2) + x - seatX, y: base - seatBase, rotation};
    });

    const goEnd = one('.mast-go').getBoundingClientRect().bottom;  // read before anything is moved
    const height = h1.offsetHeight;
    const split = splitWords(h1, true);
    if (Math.abs(h1.offsetHeight - height) > 1) { split.restore(); split.words = null; }  // would shift the page: fade it whole

    const everything = [eyebrow, h1, ...copy, ...items, route, pin, ring, check, chip];
    const tl = gsap.timeline({paused: true, onComplete: finish});
    let done = false, seen = null, backstop = 0;
    function finish() {                      // safe to call any number of times
      if (done) return;
      done = true;
      tl.kill();
      split.restore();
      gsap.set(everything, {clearProps: 'all'});
      check.removeAttribute('data-svg-origin');
      if (seen) seen.disconnect();
      clearTimeout(backstop);
      ['pointerdown', 'keydown'].forEach((type) => removeEventListener(type, hurry, true));
      disarm();
    }
    function hurry() { tl.timeScale(3); }    // someone is already using the page
    atRest.push(finish);

    attempt(() => {
      tl.fromTo(eyebrow, {opacity: 0, y: 12}, {opacity: 1, y: 0, duration: 0.48, ease: 'power4.out'}, 0);
      if (split.words) tl.fromTo(split.words, {yPercent: 130}, {yPercent: 0, duration: 0.96, stagger: 0.04, ease: 'power4.out'}, 0.05);
      else tl.fromTo(h1, {opacity: 0}, {opacity: 1, duration: 0.96, ease: 'power4.out'}, 0.05);
      copy.forEach((el, i) => tl.fromTo(el, {opacity: 0, y: 16}, {opacity: 1, y: 0, duration: 0.48, ease: 'power4.out'}, 0.55 + i * 0.1));

      items.forEach((el, i) => {             // fall into the pile, with one small bounce
        const pose = poses[i], at = 0.25 + i * 0.1, fall = wide ? 0.48 : 0.3;
        gsap.set(el, {x: pose.x, y: pose.y, rotation: pose.rotation, opacity: 0});
        // Phones: the stage sits right under the button, so items appear in that gap, never over the text.
        const drop = wide ? 420 : Math.max(0, el.getBoundingClientRect().top - goEnd - 8);
        gsap.set(el, {y: pose.y - drop});
        tl.to(el, {opacity: 1, duration: 0.12, ease: 'none'}, at)
          .to(el, {y: pose.y, duration: fall, ease: 'power2.in'}, at)
          .to(el, {y: pose.y - 12, duration: 0.12, ease: 'power2.out'}, at + fall)
          .to(el, {y: pose.y, duration: 0.12, ease: 'power2.in'}, at + fall + 0.12);
      });
      [3, 2, 1, 0].forEach((i, order) => {   // then hop out of it, top item first, into a tidy row
        const el = items[i], at = 1.5 + order * 0.09;
        tl.to(el, {x: 0, rotation: 0, duration: 0.72, ease: 'power3.inOut'}, at)
          .to(el, {y: poses[i].y - 40, duration: 0.24, ease: 'power2.out'}, at)          // up first, then across:
          .to(el, {y: 0, duration: 0.48, ease: 'power1.out'}, at + 0.24);                // never over the text
      });
      tl.fromTo(route, {clipPath: 'inset(-20px 100% -20px -10px)'},
                {clipPath: 'inset(-20px -10px -20px -10px)', duration: 0.96, ease: 'power3.inOut'}, 2.2);
      gsap.set(route, {opacity: 0});         // its round end would show as a dot before the line draws
      tl.set(route, {opacity: 1}, 2.2);
      gsap.set(pin, {opacity: 0, y: wide ? -160 : -110, transformOrigin: '50% 100%'});
      tl.set(pin, {opacity: 1}, 2.95)
        .to(pin, {y: 0, duration: 0.3, ease: 'power2.in'}, 2.95)
        .to(pin, {scaleY: 0.88, duration: 0.12, ease: 'power2.out'}, 3.25)
        .to(pin, {scaleY: 1, duration: 0.12, ease: 'power2.in'}, 3.37);
      tl.fromTo(ring, {scale: 0.4, opacity: 0.9}, {scale: 1.8, opacity: 0, duration: 0.48, ease: 'power4.out', immediateRender: false}, 3.25);
      tl.fromTo(check, {scale: 0, transformOrigin: '50% 50%'}, {scale: 1, duration: 0.24, ease: 'power4.out'}, 3.25);
      tl.to(chip, {scale: 1.08, duration: 0.12, ease: 'power2.out'}, 3.3).to(chip, {scale: 1, duration: 0.12, ease: 'power2.in'}, 3.42);
      return true;
    }) || finish();
    started();                               // the start poses are set, so the hero can stop being hidden
    if (done) return;

    ['pointerdown', 'keydown'].forEach((type) => addEventListener(type, hurry, true));
    seen = new IntersectionObserver((entries) => { if (!entries[entries.length - 1].isIntersecting) finish(); });
    seen.observe(box);
    wideQuery.addEventListener('change', finish, {once: true});
    Promise.race([document.fonts.ready, new Promise((go) => setTimeout(go, 600))]).then(() => {
      if (done) return;
      backstop = setTimeout(finish, 8000);
      tl.play();
    });
  }

  // ---------- scroll story: how list, before/after, the ink band ----------

  function story() {
    const mast = document.querySelector('.mast'), one = (selector) => mast.querySelector(selector);
    const mm = gsap.matchMedia();
    undoStory.push(() => mm.revert());
    attempt(() => sweep(one('.ba-stage')));

    mm.add({wide: '(min-width: 768px)', narrow: '(max-width: 767px)'}, (context) => {
      const wide = context.conditions.wide, undo = [];
      const scrub = (trigger, start, end, more) => ({trigger, start, end, scrub: 0.6, ...more});

      attempt(() => {                        // the line passes 1, 2, 3
        const how = one('.how'), rows = [...how.children], marks = wide ? [0.04, 0.36, 0.7] : [0.04, 0.5, 0.96];
        const line = {p: 0};
        gsap.to(line, {p: 1, duration: 1, ease: 'none', scrollTrigger: scrub(how, 'clamp(top 88%)', 'top 45%'), onUpdate: () => {
          how.style.setProperty('--p', line.p);
          rows.forEach((li, i) => li.classList.toggle('on', line.p > marks[i]));
        }});
        undo.push(() => { how.style.removeProperty('--p'); rows.forEach((li) => li.classList.remove('on')); });
      });

      attempt(() => {                        // before/after: the frame opens as it scrolls in
        const stage = one('.ba-stage');
        const open = gsap.fromTo(stage, {clipPath: 'inset(8% 6% 8% 6% round 0px)'},
          {clipPath: 'inset(0% 0% 0% 0% round 0px)', ease: 'none', scrollTrigger: scrub(stage, 'top 95%', 'top 50%'),
           onUpdate() { if (this.progress() === 1) stage.style.clipPath = ''; }});
        const free = () => { open.scrollTrigger && open.scrollTrigger.kill(); open.kill(); stage.style.clipPath = ''; };
        stage.addEventListener('focusin', free);  // never cut the focus outline
        undo.push(() => stage.removeEventListener('focusin', free));
        gsap.fromTo(stage.querySelectorAll('img'), {scale: 1.12},
                    {scale: 1, ease: 'none', scrollTrigger: scrub(stage, 'top bottom', 'center center')});
      });

      const band = mast.querySelector(':scope > .hook.band');
      if (band) attempt(() => {
        const count = band.querySelector('.hook-count'), num = band.querySelector('.hook-num');
        const side = () => Math.ceil((innerWidth - band.offsetWidth) / 2) + 2, card = wide ? 24 : 8;
        gsap.fromTo(band, {clipPath: () => `inset(0px -${card}px 0px -${card}px round 0px)`},
          {clipPath: () => `inset(0px -${side()}px 0px -${side()}px round 0px)`, ease: 'none',
           scrollTrigger: scrub(band, 'top 95%', 'top 35%', {invalidateOnRefresh: true}),
           onUpdate() { if (this.progress() === 1) band.style.clipPath = ''; }});
        gsap.fromTo(num, {scale: 0.72}, {scale: 1, ease: 'none', transformOrigin: wide ? '100% 100%' : '0% 100%',
                                        scrollTrigger: scrub(count, 'top 95%', 'top 45%')});
        rollNumber(num, count, undo);

        const areas = band.querySelector('.hook-areas');
        gsap.timeline({defaults: {duration: 0.48, stagger: 0.1, ease: 'power4.out'},
                       scrollTrigger: {trigger: areas, start: 'top 85%', once: true}})
          .fromTo(areas.querySelectorAll('p'), {opacity: DIM}, {opacity: 1}, 0)
          .fromTo(areas.querySelectorAll('span'), {x: -travel()}, {x: 0}, 0)
          .fromTo(areas.querySelectorAll('small'), {x: travel()}, {x: 0}, 0);
      });
      return () => undo.forEach(attempt);
    });
    document.fonts.ready.then(() => ScrollTrigger.refresh());
  }

  // The verified-town count rolls in like an odometer. The digits come from the page, so it can't go stale,
  // and the real digits stay in the page, under the reels, the whole time.
  function rollNumber(num, trigger, undo) {
    const plain = num.textContent;
    const restore = () => { num.textContent = plain; };
    undo.push(restore);
    let digits = [];
    const arm = () => {                      // only just before it scrolls in
      num.textContent = '';
      digits = [...plain].map((digit) => {
        const d = document.createElement('span'), r = document.createElement('span');
        d.className = 'd';                   // its ::after is the reel (see the CSS), so the page text stays "93"
        r.textContent = digit;
        r.style.opacity = 0;
        const rows = ['\u00a0', digit];      // blank, then the real digit: no wrong total can ever be read
        d.dataset.reel = rows.join('\n');
        d.dataset.end = -100 * (rows.length - 1) / rows.length + '%';
        d.style.setProperty('--y', '0%');
        d.append(r);
        num.append(d);
        return d;
      });
    };
    const roll = () => {
      if (!digits.length) arm();
      gsap.to(digits, {'--y': (i, d) => d.dataset.end, duration: 1.44, stagger: 0.12, ease: 'power4.out', onComplete: restore});
    };
    ScrollTrigger.create({trigger, start: 'top bottom', once: true, onEnter: arm});
    ScrollTrigger.create({trigger, start: 'top 82%', once: true, onEnter: roll});
  }

  // Once, the picture sweeps from "before" to "after" and back. Touching the slider takes over for good.
  function sweep(stage) {
    const range = stage.querySelector('.ba-range'), home = Number(range.value), at = {pos: home};
    const put = () => stage.style.setProperty('--pos', at.pos + '%');
    const tl = gsap.timeline({onUpdate: put, scrollTrigger: {trigger: stage, start: 'top 45%', once: true}})
      .to(at, {pos: 88, duration: 1.4, ease: 'power3.inOut'})
      .to(at, {pos: home, duration: 0.96, ease: 'power3.inOut'}, '+=0.4');
    const events = ['pointerdown', 'focusin', 'keydown', 'input'];
    const stop = () => {
      if (tl.scrollTrigger) tl.scrollTrigger.kill();
      tl.kill();
      events.forEach((type) => range.removeEventListener(type, stop));
      stage.style.setProperty('--pos', range.value + '%');  // the input's own value is never changed
    };
    events.forEach((type) => range.addEventListener(type, stop));
    undoStory.push(stop);
  }

  // ---------- text: words ink in at the bottom of the screen and fade out at the top, both ways ----------

  // Uses the browser's CSS Custom Highlight API, which paints words without touching the page, so it is safe on
  // text Gradio redraws and changes nothing for screen readers. Browsers without it just show the text.
  // Only while the page is moving: about 0.2 s after scrolling stops, everything settles to full ink.
  // Off while someone is typing: a text box that has focus and is on screen puts every word back to full ink.
  function ink() {
    if (!window.Highlight || !CSS.highlights) return;
    const LEVELS = [0.06, 0.2, 0.36, 0.52, 0.68, 0.84];
    const SKIP = 'a, button, .step-n, .stop-mark, .how li > span, input, textarea, select, svg, script, style, .btn-primary, .sr-only, .skip, .chip, .tag, '
      + '.ba-stage, .hook-num, .phone-card, #about .prose, [role=listbox], [class*=options], .mast h1';
    const TYPING = 'textarea, select, [contenteditable=true], input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=file])';
    // One set of paints per text colour, made the first time that colour is seen. (A highlight can't look up the
    // colour of the word it paints: currentColor there means the page's own text colour.)
    const style = document.head.appendChild(document.createElement('style')), paints = new Map();
    let made = 0;                            // never reused, so two colours can't share a name
    const paintsFor = (color) => {
      if (!paints.has(color)) {
        const n = made++;
        paints.set(color, LEVELS.map((alpha, i) => {
          const name = `ink-${n}-${i}`, h = new Highlight();
          CSS.highlights.set(name, h);
          style.sheet.insertRule(`::highlight(${name}) { color: color-mix(in srgb, ${color} ${alpha * 100}%, transparent); }`);
          return h;
        }));
      }
      return paints.get(color);
    };

    // Colours no word uses any more (after a theme switch, or caught halfway through one) are dropped.
    const dropUnused = () => {
      const used = new Set(words.map((w) => w.paint));
      paints.forEach((set, color) => {
        if (used.has(set)) return;
        paints.delete(color);
        CSS.highlights.forEach((h, name) => {
          if (!set.includes(h)) return;
          CSS.highlights.delete(name);
          const at = [...style.sheet.cssRules].findIndex((rule) => rule.selectorText.includes(`(${name})`));
          if (at >= 0) style.sheet.deleteRule(at);
        });
      });
    };

    let words = [], strength = 0, asked = 0, stale = 0, last = 0, moving = false, printing = false, stopped = 0;
    const clear = () => paints.forEach((set) => set.forEach((h) => h.clear()));

    // Where every word sits on the page. Measured when the page changes, not while scrolling.
    const measure = () => {
      words = [];
      const range = document.createRange();
      const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      const looks = new Map();               // element -> its text colour, and whether it is display text
      while (walk.nextNode()) {
        const node = walk.currentNode, el = node.parentElement;
        if (!node.data.trim() || !el || !el.checkVisibility() || el.closest(SKIP)) continue;
        if (!looks.has(el)) {
          const css = getComputedStyle(el);
          looks.set(el, {big: parseFloat(css.fontSize) >= 26, paint: paintsFor(css.color)});
        }
        for (const found of node.data.matchAll(/\S+/g)) {
          range.setStart(node, found.index);
          range.setEnd(node, found.index + found[0].length);
          const box = range.getBoundingClientRect();
          if (!box.width) continue;
          words.push({y: box.top + scrollY, h: box.height, x: box.left / innerWidth, el, ...looks.get(el),
                      range: new StaticRange({startContainer: node, startOffset: found.index, endContainer: node, endOffset: found.index + found[0].length})});
        }
      }
      dropUnused();
    };

    const typing = () => {
      const el = document.activeElement;
      if (!el || !el.matches(TYPING)) return false;
      const box = el.getBoundingClientRect();
      return box.bottom > 0 && box.top < innerHeight;
    };

    const draw = (now) => {
      asked = 0;
      if (stale) { stale = 0; clear(); measure(); }
      const goal = moving && !printing && !calm.matches && !typing() ? 1 : 0;
      const ms = Math.min(50, now - last);   // in about 140 ms, out about 300 ms, at any screen refresh rate
      last = now;
      strength = goal ? Math.min(1, strength + ms / 140) : Math.max(0, strength - ms / 300);
      clear();
      if (strength > 0) {
        // At the very top and the very end of the page there is nothing left to scroll, so the zones close
        // and everything there is readable.
        const room = document.documentElement.scrollHeight - innerHeight - scrollY;
        const top = Math.min(72, scrollY), focused = document.activeElement;
        const kept = focused && focused !== document.body && (focused.closest('label, summary') || focused);  // a box and its label
        words.forEach((w) => {
          const y = w.y - scrollY;
          if (y + w.h < -40 || y > innerHeight + 40) return;
          const zone = Math.min(innerHeight * (w.big ? 0.34 : 0.2), room);
          const coming = zone > 0 ? (innerHeight - y - w.h) / zone * 1.35 - w.x * 0.35 : 1;  // left words first
          const going = top > 0 ? (y + w.h * 0.5) / top : 1;
          const shown = 1 - (1 - Math.max(0, Math.min(1, coming, going))) * strength;
          if (shown >= 0.92 || (kept && kept.contains(w.el))) return;
          w.paint[Math.min(LEVELS.length - 1, Math.floor(shown * LEVELS.length))].add(w.range);
        });
      }
      if (strength !== goal) ask();
    };
    const ask = () => { if (!asked) asked = requestAnimationFrame((now) => attempt(() => draw(now))); };
    const remeasure = () => { stale = 1; ask(); };

    let timer = 0;
    const later = () => { clearTimeout(timer); timer = setTimeout(remeasure, 120); };
    addEventListener('scroll', () => {
      moving = true;
      clearTimeout(stopped);
      stopped = setTimeout(() => { moving = false; ask(); }, 200);
      ask();
    }, {passive: true});
    addEventListener('focusin', ask);
    addEventListener('resize', later);
    addEventListener('toggle', later, true);
    new ResizeObserver(later).observe(document.body);
    new MutationObserver(later).observe(document.body, {childList: true, characterData: true, subtree: true});
    new MutationObserver(later).observe(document.body, {attributes: true, attributeFilter: ['class']});  // light or dark
    addEventListener('transitionend', (e) => {  // a colour read while it was still changing is read again
      if (e.propertyName === 'color' && e.target.closest && !e.target.closest(SKIP)) later();
    });
    document.fonts.ready.then(later);
    calm.addEventListener('change', ask);
    addEventListener('beforeprint', () => { printing = true; strength = 0; clear(); });
    addEventListener('afterprint', () => { printing = false; ask(); });
    remeasure();
  }

  // ---------- product feedback: everything Gradio redraws ----------

  function product() {
    const live = new Set();                  // animations still running or waiting
    const finishAll = (anims) => anims.forEach((a) => attempt(() => a.finish()));
    atRest.push(() => finishAll([...live]));

    // One animation. fill: 'backwards' leaves nothing behind on the element when it ends.
    const play = (el, frames, options = {}) => {
      if (!el || calm.matches || !el.animate) return null;
      const a = el.animate(frames, {duration: 240, easing: OUT, fill: 'backwards', ...options});
      live.add(a);
      a.onfinish = a.oncancel = () => live.delete(a);
      return a;
    };
    const rise = (el, delay = 0, distance = travel()) => play(el, [{opacity: DIM, transform: `translateY(${distance}px)`}, {opacity: 1, transform: 'none'}], {duration: 480, delay});
    const stamp = (el, delay = 0, from = 'scale(1.25)') => play(el, [{transform: from, transformOrigin: '0 50%'}, {transform: 'none', transformOrigin: '0 50%'}], {delay});

    // Holds animations at their first frame until el is on screen (or gets focus). With a limit, they
    // simply finish after that long, so nothing waits for a reader who is elsewhere.
    const whenSeen = (el, anims, limit) => {
      anims = anims.filter(Boolean);
      if (!anims.length) return anims;
      anims.forEach((a) => a.pause());
      let timer = 0;
      const go = () => { watcher.disconnect(); clearTimeout(timer); el.removeEventListener('focusin', go);
                         anims.forEach((a) => { if (a.playState === 'paused') a.play(); }); };
      const watcher = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) go(); },
                                               {rootMargin: '0px 0px -8% 0px'});
      watcher.observe(el);
      el.addEventListener('focusin', go);
      if (limit) timer = setTimeout(() => { if (anims.some((a) => a.playState === 'paused')) { go(); finishAll(anims); } }, limit);
      return anims;
    };

    // Runs go() once, when the first edge of el reaches the screen.
    const onEntry = (el, go) => {
      const watcher = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) { watcher.disconnect(); go(); } });
      watcher.observe(el);
    };

    const shown = (el) => !!el && el.offsetParent !== null;
    const textOf = (el) => (el ? el.textContent.replace(/\s+/g, ' ').trim() : '');

    // Which button was pressed last: the plan button's place is where the squares fly from.
    let pressed = null, switched = 0;
    document.addEventListener('click', (e) => {
      const button = e.target.closest && e.target.closest('button');
      if (!button) return;
      if (button.id === 'plan-btn') {
        const r = button.getBoundingClientRect();
        pressed = {time: performance.now(), x: r.left + r.width / 2 + scrollX, y: r.bottom + scrollY};
      } else if (button.matches('.compare-box button:not(#compare-btn)')) switched = performance.now();
    }, true);

    // ----- the trip plan: one square per placed item flies from the button into the sign -----
    const revealPlan = (trip) => {
      const sign = trip.querySelector('.sign'), anims = [];
      const from = pressed && performance.now() - pressed.time < 8000 ? pressed : null;
      anims.push(play(sign, [{clipPath: 'inset(-400px -24px 100% -24px)'}, {clipPath: 'inset(-400px -24px -24px -24px)'}], {duration: 480}));
      anims.push(rise(sign.querySelector('h2'), 120, 10));
      sign.querySelectorAll('.meter i.on').forEach((square, i, all) => {
        const r = square.getBoundingClientRect();
        let dx = 0, dy = -40;                // no button nearby: drop in from just above
        if (from) {
          const x = from.x - scrollX - (r.left + r.width / 2), y = from.y - scrollY - (r.top + r.height / 2);
          const onScreen = from.y - scrollY > 0 && from.y - scrollY < innerHeight;
          if (onScreen && Math.hypot(x, y) < 600) { dx = x; dy = y; }
        }
        const lift = dx || dy !== -40 ? 36 : 0;
        if (lift) dx += (i - (all.length - 1) / 2) * 22;  // side by side under the button, so they read as separate items
        anims.push(play(square, [
          {transform: `translate(${dx}px, ${dy}px) scale(1.6)`, opacity: 0},
          {opacity: 1, offset: 0.1},
          {transform: `translate(${dx / 2 + lift * 1.5}px, ${dy / 2 - lift}px) scale(1.6)`},
          {transform: 'none'}], {duration: 480, delay: 160 + i * 40, easing: MOVE}));
      });
      trip.querySelectorAll('.stop, .check-first, .not-today, .home').forEach((el, i) => anims.push(rise(el, 360 + Math.min(i, 3) * 100)));
      trip.querySelectorAll('.stop-mark').forEach((el) => anims.push(play(el, [{transform: 'scale(1.4)'}, {transform: 'none'}], {delay: 480})));
      return whenSeen(sign, anims, 2500);
    };

    // ----- compare: one card splits into two towns (on phones the second town rises in under the first) -----
    const revealCompare = (grid) => {
      const cols = [...grid.querySelectorAll('.cmp-col')], anims = [];
      const g = grid.getBoundingClientRect(), boxes = cols.map((c) => c.getBoundingClientRect());
      const stacked = boxes.length > 1 && Math.abs(boxes[0].left - boxes[1].left) < 2;
      const rowsOf = (col, ask) => [...col.querySelectorAll('li')].filter((li) => li.classList.contains('cmp-ask') === ask);
      const stops = Math.max(0, ...cols.map((c) => rowsOf(c, false).length));
      cols.forEach((col, i) => {
        if (!stacked) anims.push(play(col, [{transform: `translateX(${g.left + g.width / 2 - (boxes[i].left + boxes[i].width / 2)}px)`},
                                            {transform: 'none'}], {duration: 960, easing: MOVE}));
        else if (i) anims.push(rise(col, 200));  // one above the other: sliding would cover the first town
        anims.push(rise(col.querySelector('.cmp-big'), stacked ? 300 : 860, 10));
        // Matching rows arrive together in both towns; what still needs checking comes last.
        const from = stacked ? 400 : 960;    // side by side: only once the cards have parted
        const arrive = (li, n) => anims.push(play(li, [{opacity: DIM, transform: stacked ? 'translateY(8px)' : 'translateX(-14px)'},
                                                       {opacity: 1, transform: 'none'}], {delay: from + n * 100}));
        rowsOf(col, false).forEach(arrive);
        rowsOf(col, true).forEach((li, n) => {
          arrive(li, stops + n);
          anims.push(stamp(li.querySelector('span'), from + (stops + n) * 100 + 240));
        });
      });
      return whenSeen(grid, anims, 1200);
    };

    // ----- watch the page. Gradio reuses nodes, so compare the text we last saw, not the nodes. -----
    const headings = new Set(), rows = new Map();
    let town = null, allReady = false, plan = '', placed = 0, compare = '';
    let planAnims = [], compareAnims = [];

    const scan = () => {
      document.querySelectorAll('.step-h').forEach((head) => {
        const n = head.querySelector('.step-n'), key = textOf(n);
        if (!shown(head) || headings.has(key)) return;
        headings.add(key);
        onEntry(head, () => whenSeen(head, [   // until it reaches the screen the heading is left alone
          play(n, [{transform: 'scale(.4) rotate(-12deg)'}, {transform: 'none'}], {duration: 480}),
          rise(head.querySelector('h2'), 80),
          play(head, [{transform: 'scaleX(0)'}, {transform: 'none'}], {duration: 960, easing: MOVE, pseudoElement: '::before'})]));
      });

      const note = textOf(document.querySelector('#town-note'));
      if (note && note !== town) {
        if (town !== null) stamp(document.querySelector('#town-note .chip'));
        town = note;
      }

      const here = new Set();
      let order = 0;
      document.querySelectorAll(':not(.item-row) > .item-row[id]').forEach((row) => {
        if (!shown(row)) return;
        const name = textOf(row.querySelector('.item-name')), ok = !!row.querySelector('.status-ok');
        if (!name) return;
        here.add(row.id);
        const old = rows.get(row.id);
        if (!old || old.name !== name) {
          if (old) finishAll(old.anims);
          const delay = Math.min(order++ * 40, 240);
          const anims = whenSeen(row, [rise(row, delay), stamp(row.querySelector('.tag, .status-ok'), delay + 160)], 1200);
          row.addEventListener('focusin', () => finishAll(anims), {once: true});  // an open list must sit in the right place
          rows.set(row.id, {name, ok, anims});
        } else if (old.ok !== ok) {
          if (ok) stamp(row.querySelector('.status-ok'), 0, 'scale(1.5) rotate(-5deg)');
          old.ok = ok;
        }
      });
      [...rows.keys()].forEach((id) => { if (!here.has(id)) rows.delete(id); });

      const ready = document.querySelector('#review-line .review-ok');
      if (!!ready !== allReady) {
        allReady = !!ready;
        if (ready) play(ready, [{clipPath: 'inset(0 100% 0 0)'}, {clipPath: 'inset(0)'}]);
      }

      const trip = document.querySelector('#plan .trip .sign') && document.querySelector('#plan .trip');
      const planText = shown(trip) ? textOf(trip) : '';
      if (planText !== plan) {
        const now = performance.now(), first = !plan;
        const squares = trip ? [...trip.querySelectorAll('.meter i.on')] : [];
        if (planText) {
          if (first || (pressed && now - pressed.time < 8000) || (switched && now - switched < 8000)) {
            finishAll(planAnims);
            planAnims = revealPlan(trip);
            pressed = null; switched = 0;
          } else squares.slice(placed).forEach((sq) => play(sq, [{transform: 'scale(.4)'}, {transform: 'none'}]));
        }
        plan = planText;
        placed = squares.length;
      }

      const grid = document.querySelector('#compare-result .cmp-grid');
      const compareText = shown(grid) ? textOf(grid) : '';
      if (compareText !== compare) {
        compare = compareText;
        finishAll(compareAnims);
        compareAnims = compareText ? revealCompare(grid) : [];
      }
    };
    new MutationObserver(() => attempt(scan)).observe(document.body, {childList: true, subtree: true, characterData: true});
    attempt(scan);
  }
})();
