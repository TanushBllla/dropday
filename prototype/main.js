/* OneTrip prototype: data binding, demo, motion wiring.
   Every number, time, item, reason and URL below renders from data.json (or the
   inline copy in index.html when opened from file://). */
(function () {
  'use strict';
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var hasGsap = !!(window.gsap && window.ScrollTrigger);
  if (hasGsap) gsap.registerPlugin(ScrollTrigger);
  var root = document.documentElement;

  function inline() { return JSON.parse(document.getElementById('data').textContent); }
  function load() {
    var fallback = inline();
    if (location.protocol === 'file:' || !window.fetch) return Promise.resolve(fallback);
    var timer = new Promise(function (res) { setTimeout(function () { res(fallback); }, 2000); });
    var req = fetch('data.json', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : fallback; }).catch(function () { return fallback; });
    return Promise.race([req, timer]);
  }

  // ---------- tiny DOM helpers ----------
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function icon(id) { return '<svg aria-hidden="true"><use href="#' + id + '"/></svg>'; }
  function two(n) { return ('0' + n).slice(-2); }
  function hoursOnly(t) { var i = t.indexOf(': '); return i >= 0 ? t.slice(i + 2) : t; }
  function dayShort(d) { return d.replace(/, \d{4}$/, ''); }
  function hostOf(u) { try { return new URL(u).hostname.replace(/^www\./, ''); } catch (e) { return u; } }

  function placedCount(tw) { var n = 0; tw.stops.forEach(function (s) { n += s.bring.length; }); return n; }
  function summary(tw, total) {
    var placed = placedCount(tw), cf = tw.check_first.length, nt = tw.not_today.length;
    if (!cf && !nt) return placed + ' of ' + total + ' placed';
    var parts = [placed + ' placed'];
    if (cf) parts.push(cf + ' check first');
    if (nt) parts.push(nt + ' not this day');
    return parts.join(', ');
  }
  function mapsFor(tw) {
    var m = tw.sources.filter(function (u) { return /google\.com\/maps/.test(u); });
    return m.length === tw.stops.length ? m : [];
  }

  // One Google Maps link with every stop in order. It has no starting point: Maps uses the person's own location.
  function routeHTML(tw) {
    var stops = mapsFor(tw).map(function (u) { return new URL(u).searchParams.get('destination'); });
    if (stops.length < 2) return '';
    var url = 'https://www.google.com/maps/dir/?' + new URLSearchParams({ api: 1, destination: stops[stops.length - 1], travelmode: 'driving', waypoints: stops.slice(0, -1).join('|') });
    return '<div class="route-go"><a class="btn btn-primary" href="' + esc(url) + '" target="_blank" rel="noopener">Get directions to ' + (stops.length === 2 ? 'both' : 'all ' + stops.length) + ' stops</a>' +
      '<p>Google Maps opens with every stop in order, starting from your location.</p></div>';
  }
  function stopsHTML(tw, opt) {
    var maps = mapsFor(tw), hTag = opt.h || 'h4';
    return '<ol class="stops">' + tw.stops.map(function (s, i) {
      var bring = opt.ticks
        ? '<p class="bring-h">Bring</p><ul class="bring">' + s.bring.map(function (b) { return '<li><label class="tick"><input type="checkbox"><span>' + esc(b) + '</span></label></li>'; }).join('') + '</ul>'
        : '<p class="bring-h">Bring: <span style="font-weight:400">' + esc(s.bring.join(', ')) + '</span></p>';
      var dir = maps[i] ? '<a class="dir" href="' + esc(maps[i]) + '" target="_blank" rel="noopener">' + icon('i-pin') + 'Get directions</a>' : '';
      return '<li class="stop"><span class="stop-mark">' + two(i + 1) + '</span><div><' + hTag + '>' + esc(s.name) + '</' + hTag + '><span class="visit-time">' + esc(s.time) + '</span>' + bring + dir + '</div></li>';
    }).join('') + '</ol>';
  }
  function askHTML(tw) {
    return tw.check_first.map(function (c) {
      return '<div class="ask"><span class="stamp stamp-ask">' + icon('i-alert') + 'Check first</span><h4>' + esc(c.item) + '</h4><p>' + esc(c.why) + '</p></div>';
    }).join('') + tw.not_today.map(function (c) {
      return '<div class="ask off"><span class="stamp stamp-off">' + icon('i-minus') + 'Not this day</span><h4>' + esc(c.item) + '</h4><p>' + esc(c.why) + '</p></div>';
    }).join('');
  }
  function isMap(u) { return /google\.com\/maps/.test(u); }
  function officialHTML(tw) {
    return tw.sources.filter(function (u) { return !isMap(u); }).map(function (u) { return '<li><a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(hostOf(u)) + '</a> <span class="sr-only">' + esc(u) + '</span></li>'; }).join('');
  }
  function directionsHTML(tw) {
    var maps = mapsFor(tw);
    return maps.map(function (u, i) { return '<li><a href="' + esc(u) + '" target="_blank" rel="noopener">' + two(i + 1) + ' ' + esc(tw.stops[i].name) + '</a></li>'; }).join('');
  }
  function sourcesHTML(tw) {
    return tw.sources.map(function (u) { return '<li><a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(hostOf(u)) + '</a> <span class="sr-only">' + esc(u) + '</span></li>'; }).join('');
  }
  function meterHTML(placed, total) {
    var sq = ''; for (var i = 0; i < total; i++) sq += '<i class="' + (i < placed ? '' : 'off') + '"></i>';
    return '<div class="meter" aria-hidden="true">' + sq + '</div><p class="meter-count" style="margin-top:8px">' + placed + ' of ' + total + ' items placed</p>';
  }
  function planHTML(d, tw) {
    var total = d.pile.length, placed = placedCount(tw);
    return '<div class="plan-body">' +
      '<div class="sign"><p class="where">' + esc(tw.town) + ' · ' + esc(d.day) + '</p><h4 id="out-h" tabindex="-1">' + esc(tw.headline) + '</h4>' + meterHTML(placed, total) + '</div>' +
      routeHTML(tw) + stopsHTML(tw, { ticks: true }) + askHTML(tw) +
      '<details class="fold"><summary>Sources</summary><ul>' + sourcesHTML(tw) + '</ul></details></div>';
  }
  function laneHTML(d, tw) {
    var total = d.pile.length;
    var rows = tw.stops.map(function (s, i) {
      return '<li class="l-ok">' + icon('i-check') + '<span><b>' + two(i + 1) + ' ' + esc(s.name) + '</b><span class="visit-time">' + esc(hoursOnly(s.time)) + '</span>' + esc(s.bring.join(', ')) + '</span></li>';
    }).concat(tw.check_first.map(function (c) {
      return '<li class="l-ask">' + icon('i-alert') + '<span>' + esc(c.item) + '<br><span class="stamp stamp-ask">Check first</span></span></li>';
    })).concat(tw.not_today.map(function (c) {
      return '<li class="l-off">' + icon('i-minus') + '<span>' + esc(c.item) + '<br><span class="stamp stamp-off">Not this day</span></span></li>';
    }));
    var n = tw.stops.length;
    return '<p class="lane-town">' + esc(tw.town) + '<small>' + esc(tw.county) + '</small></p>' +
      '<p class="lane-big">' + n + (n === 1 ? ' stop' : ' stops') + '</p><p class="lane-sum">' + esc(summary(tw, total)) + '</p><ul>' + rows.join('') + '</ul>';
  }

  // ---------- bind everything ----------
  function bind(d) {
    document.querySelectorAll('[data-bind="verified_towns"]').forEach(function (el) { el.textContent = d.verified_towns; });
    document.querySelectorAll('[data-bind="dayShort"]').forEach(function (el) { el.textContent = dayShort(d.day); });
    document.getElementById('note').textContent = d.note;

    var ch = d.towns[0], ob = d.towns[1];
    d.towns.slice(0, 2).forEach(function (tw, ti) {
      var asks = askHTML(tw);
      document.getElementById('plan-' + ti).innerHTML =
        '<h3 class="plan-town">' + esc(tw.town) + '<small>' + esc(tw.headline) + '</small></h3>' +
        routeHTML(tw) + stopsHTML(tw, { ticks: true }) + (asks ? '<div class="check-cards">' + asks + '</div>' : '') +
        '<details class="fold"><summary>Official sources</summary><ul>' + officialHTML(tw) + '</ul></details>';
    });
    document.getElementById('lane-0').innerHTML = laneHTML(d, ch);
    document.getElementById('lane-1').innerHTML = laneHTML(d, ob);

    document.getElementById('areas').innerHTML = d.areas.map(function (a) { return '<li><span>' + esc(a.name) + '</span><small>' + esc(a.detail) + '</small></li>'; }).join('');
    document.getElementById('src-cols').innerHTML = d.towns.map(function (tw) {
      var dir = directionsHTML(tw);
      return '<div><h3>Official sources: ' + esc(tw.town) + '</h3><ul>' + officialHTML(tw) + '</ul>' +
        (dir ? '<h4>Directions</h4><ul>' + dir + '</ul>' : '') + '</div>';
    }).join('');

    // before/after caption: the boxes as drawn in after.jpg (large: Chromebook + bags, small: paint),
    // each mapped to its Chesterfield stop from the data
    var boxes = [{ label: 'Large box', items: [d.pile[0], d.pile[1]] }, { label: 'Small box', items: [d.pile[2]] }];
    document.getElementById('ba-cap').innerHTML = boxes.map(function (bx) {
      var si = -1; ch.stops.forEach(function (s, i) { if (s.bring.indexOf(bx.items[0]) >= 0) si = i; });
      var where = si >= 0 ? two(si + 1) + ' ' + esc(ch.stops[si].name) : 'no verified stop';
      return '<li><b>' + bx.label + '</b> → ' + where + '<span>' + esc(bx.items.join(', ')) + '</span></li>';
    }).join('');
  }

  // ---------- demo: four steps ----------
  function demo(d) {
    var items = document.getElementById('items'), out = document.getElementById('demo-out'), hint = document.getElementById('out-hint');
    var status = document.getElementById('demo-status'), how = document.querySelectorAll('#how li');
    var town = 0, planned = false;
    document.getElementById('pile').innerHTML = d.pile.map(function (p) { return '<li>' + esc(p) + '</li>'; }).join('');
    items.innerHTML = d.confirmed.map(function (c, i) {
      return '<div class="item"><p><b>' + esc(d.pile[i]) + '</b><br><span class="sugg">Suggested: <b>' + esc(c) + '</b></span></p><button type="button" aria-pressed="false" data-sr="' + esc(': ' + d.pile[i] + ' as ' + c) + '">Confirm item' + srOf(d.pile[i], c) + '</button></div>';
    }).join('');
    function srOf(p, c) { return '<span class="sr-only">: ' + esc(p) + ' as ' + esc(c) + '</span>'; }
    function setBtn(b, on) {
      b.setAttribute('aria-pressed', on);
      b.innerHTML = (on ? icon('i-check') + 'Confirmed' : 'Confirm item') + '<span class="sr-only">' + esc(b.dataset.sr) + '</span>';
    }
    var words = ['', 'one', 'two', 'three', 'four', 'five'];
    var all = document.getElementById('confirm-all');
    all.textContent = 'Confirm all ' + (words[d.confirmed.length] || d.confirmed.length);
    all.addEventListener('click', function () {
      items.querySelectorAll('button').forEach(function (b) { setBtn(b, true); });
      status.textContent = ''; steps();
    });
    out.innerHTML = ''; hint.hidden = false;
    function allConfirmed() { return [].every.call(items.querySelectorAll('button'), function (b) { return b.getAttribute('aria-pressed') === 'true'; }); }
    function steps() {
      var s = planned ? 4 : allConfirmed() ? 3 : 2;
      how.forEach(function (li, i) { li.classList.toggle('is-done', i + 1 < s || (planned && i === 3)); li.classList.toggle('is-now', i + 1 === s && !planned); if (i + 1 === s) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current'); });
    }
    function plan(show) {
      out.innerHTML = planHTML(d, d.towns[town]); hint.hidden = true; planned = true; status.textContent = ''; steps();
      if (show) {
        out.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
        var h = document.getElementById('out-h'); if (h) h.focus({ preventScroll: true });
      }
    }
    items.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var on = b.getAttribute('aria-pressed') !== 'true';
      setBtn(b, on);
      if (!on && planned) { planned = false; out.innerHTML = ''; hint.hidden = false; }
      if (allConfirmed()) status.textContent = '';
      steps();
    });
    document.getElementById('town-toggle').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      town = +b.dataset.town;
      this.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
      if (planned) plan();
    });
    document.getElementById('plan-btn').addEventListener('click', function () {
      if (!allConfirmed()) { status.textContent = 'Confirm all three items first.'; return; }
      plan(true);
    });
    steps();
  }

  // ---------- hero entrance (once) ----------
  function heroEnter() {
    if (!hasGsap || !root.classList.contains('m-enter')) { root.classList.remove('m-enter'); return; }
    var h1 = document.getElementById('h1');
    var label = h1.textContent.replace(/\s+/g, ' ').trim();
    var vis = document.createElement('span'); vis.setAttribute('aria-hidden', 'true');
    while (h1.firstChild) vis.appendChild(h1.firstChild);
    var walker = document.createTreeWalker(vis, NodeFilter.SHOW_TEXT), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (tok) {
        if (!tok) return;
        if (/^\s+$/.test(tok)) { frag.appendChild(document.createTextNode(' ')); return; }
        var w = document.createElement('span'); w.className = 'h1-w'; var inner = document.createElement('span'); inner.textContent = tok; w.appendChild(inner); frag.appendChild(w);
      });
      node.parentNode.replaceChild(frag, node);
    });
    var sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = label;
    h1.appendChild(sr); h1.appendChild(vis);
    var tl = gsap.timeline({ defaults: { ease: 'expo.out' }, onComplete: function () { root.classList.remove('m-enter'); } });
    tl.from('#h1 .h1-w > span', { yPercent: 110, duration: 0.7, stagger: 0.04 }, 0)
      .from('.hero [data-e]', { y: 12, opacity: 0, duration: 0.52, stagger: 0.06 }, 0.15)
      .from('#hero-art', { scale: 0.98, duration: 0.9, transformOrigin: '70% 50%' }, 0);
  }

  // ---------- hero art ----------
  function heroArt(d) {
    if (!window.HeroArt) return;
    var art;
    try { art = HeroArt.create(document.getElementById('hero-canvas'), d, { pointerArea: document.getElementById('top') }); }
    catch (e) { return; }
    window.heroArt = art;
    var ctl = document.getElementById('art-ctl'); ctl.hidden = false;
    var seedIn = document.getElementById('art-seed'), dens = document.getElementById('art-density'), spd = document.getElementById('art-speed');
    var lbl = document.getElementById('art-seed-label');
    function setSeed(s) { s = Math.max(1, Math.min(999999, s | 0)); seedIn.value = s; lbl.textContent = s; art.setParams({ seed: s }); }
    seedIn.addEventListener('change', function () { setSeed(+seedIn.value); });
    dens.addEventListener('input', function () { document.getElementById('art-density-v').textContent = (+dens.value).toFixed(1); art.setParams({ density: +dens.value }); });
    spd.addEventListener('input', function () { document.getElementById('art-speed-v').textContent = (+spd.value).toFixed(1); art.setParams({ speed: +spd.value }); });
    document.getElementById('art-town').addEventListener('change', function () { art.setTown(+this.value); });
    ctl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-art]'); if (!b) return;
      var a = b.dataset.art, s = art.params.seed;
      if (a === 'prev') setSeed(s - 1);
      if (a === 'next') setSeed(s + 1);
      if (a === 'rand') setSeed(1 + Math.floor(Math.random() * 99999));
      if (a === 'reset') { dens.value = 1; spd.value = 1; document.getElementById('art-density-v').textContent = '1.0'; document.getElementById('art-speed-v').textContent = '1.0'; document.getElementById('art-town').value = '0'; art.setParams({ density: 1, speed: 1 }); art.setTown(0); setSeed(1219); }
      if (a === 'png') art.png('onetrip-route-' + s);
    });
    ctl.addEventListener('keydown', function (e) { if (e.key === 'Escape') { ctl.open = false; ctl.querySelector('summary').focus(); } });
  }

  // ---------- word reveal (scroll-scrubbed-word-reveal) ----------
  function wordReveal() {
    var el = document.querySelector('[data-reveal]');
    if (!el || reduce || !hasGsap) return;
    var text = el.textContent.replace(/\s+/g, ' ').trim();
    var vis = document.createElement('span'); vis.setAttribute('aria-hidden', 'true');
    while (el.firstChild) vis.appendChild(el.firstChild);
    var walker = document.createTreeWalker(vis, NodeFilter.SHOW_TEXT), nodes = [], n;
    while ((n = walker.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var frag = document.createDocumentFragment();
      node.textContent.split(/(\s+)/).forEach(function (tok) {
        if (!tok) return;
        if (/^\s+$/.test(tok)) { frag.appendChild(document.createTextNode(tok)); return; }
        var s = document.createElement('span'); s.setAttribute('data-word', ''); s.textContent = tok; frag.appendChild(s);
      });
      node.parentNode.replaceChild(frag, node);
    });
    var sr = document.createElement('span'); sr.className = 'sr-only'; sr.textContent = text;
    el.appendChild(sr); el.appendChild(vis); el.classList.add('reveal-on');
    var words = [].slice.call(el.querySelectorAll('[data-word]'));
    ScrollTrigger.create({
      trigger: '#split', start: 'top 75%', end: 'top top', scrub: true,
      onUpdate: function (s) { var k = words.length; words.forEach(function (w, i) { w.style.setProperty('--p', Math.min(1, Math.max(0, s.progress * k * 1.15 - i)).toFixed(3)); }); }
    });
  }

  // ---------- the two-town 3D split ----------
  function split(d) {
    var stage = document.getElementById('stage');
    var wide = window.innerWidth >= 1024;
    var weak = window.innerWidth <= 480 && (navigator.hardwareConcurrency || 8) <= 4;
    if (!wide || weak) return;
    if (!window.THREE || !window.SplitScene) {
      if (split.loading) return; split.loading = true;
      loadScript('vendor/three.min.js', function () { loadScript('scene.js', function () { if (window.THREE && window.SplitScene) split(d); }); });
      return;
    }
    var scene;
    function fail() { stage.classList.remove('is-3d'); root.classList.remove('has-3d'); if (hasGsap) ScrollTrigger.refresh(); }
    try {
      scene = SplitScene.create(document.getElementById('scene'), document.getElementById('stage-tags'), d, { onFail: fail });
    } catch (e) { return; }
    stage.classList.add('is-3d');
    var lanes = [document.querySelectorAll('#lane-0 li'), document.querySelectorAll('#lane-1 li')];
    function light(p) { lanes.forEach(function (list, ti) { list.forEach(function (li, i) { li.classList.toggle('lit', p >= 0.62 + 0.04 * i + 0.08 * ti); }); }); }
    window.addEventListener('resize', function () { scene.resize(); });
    if (reduce || !hasGsap) { scene.render(1); light(1); return; }
    root.classList.add('has-3d');
    scene.resize();
    var st = { p: 0 };
    function update() { scene.render(st.p); light(st.p); }
    gsap.timeline({ scrollTrigger: { trigger: '#split', start: 'top top', end: 'bottom bottom', scrub: 0.6 } })
      .addLabel('pile').to(st, { p: 1, ease: 'none', duration: 1, onUpdate: update });
    update();
    ScrollTrigger.refresh();
  }

  function loadScript(src, done) {
    var s = document.createElement('script'); s.src = src; s.onload = done; s.onerror = function () {}; document.body.appendChild(s);
  }

  // ---------- towns count art ----------
  function towns(d) {
    if (!window.CountArt) return;
    var art = CountArt.create(document.getElementById('count-canvas'), d);
    document.getElementById('count-legend').innerHTML = art.groups.map(function (g) { return '<span><b>' + g.n + '</b>' + esc(g.name.replace(/ (County|Township)$/, '')) + '</span>'; }).join('');
    if (reduce || !hasGsap) { art.draw(1); return; }
    ScrollTrigger.create({ trigger: '#towns', start: 'top 70%', end: 'top 20%', scrub: 0.4, onUpdate: function (s) { art.draw(s.progress); }, onRefresh: function (s) { art.draw(s.progress); } });
  }

  // ---------- before / after ----------
  function beforeAfter() {
    var ba = document.getElementById('ba'), r = document.getElementById('ba-range');
    function set() { ba.style.setProperty('--pos', r.value + '%'); }
    r.addEventListener('input', set); set();
  }

  heroEnter();
  beforeAfter();
  load().then(function (d) {
    bind(d); demo(d); heroArt(d); wordReveal(); split(d); towns(d);
    if (hasGsap) {
      ScrollTrigger.refresh();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { ScrollTrigger.refresh(); });
    }
  });
})();
