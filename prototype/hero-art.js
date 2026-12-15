/*
  CONVERGENT ERRAND (algorithmic-art skill, adapted to OneTrip)

  A household pile has no order. Each thing drifts on its own current: noise,
  habit, indecision. Verified rules work like gravity. Each item feels a weak
  pull toward one route at first, and the pull grows the longer it drifts.
  Particles ride a layered noise flow field. Attraction to the nearest point on
  a single fixed route rises with each particle's age. Once a particle touches
  the route it stops wandering, turns trip green (verified) and travels along
  the line to the stop its item kind belongs to. There it is absorbed and reborn
  in the pile. The route never bends to the cursor. The rules are fixed and only
  the clutter moves. Same seed, same frame. The default seed is 1219: the trip
  date, Sat Dec 19.

  Data binding: kinds = data.confirmed mapped to data.pile by index; stops and
  each kind's destination come from town.stops[].bring. In Old Bridge mode,
  not_today kinds get no pull and fade; check_first kinds stall 18px short of
  the route in rust. No text, stats or stop names are drawn on the canvas.

  Plain 2D canvas (no p5): hand-rolled seeded value noise, typed arrays, no
  per-frame allocation.
*/
(function () {
  'use strict';
  var TAU = Math.PI * 2;
  var WANDER = 0, RIDE = 1, FADE = 2;
  var GO = 0, ASK = 1, OFF = 2;
  // unsorted tints by kind: electronics, film, paint (alpha .55)
  var KIND_RGB = ['79,86,99', '138,106,34', '201,168,106'];

  function rngFrom(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function noiseFrom(seed) {
    function h(x, y, z) {
      var n = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1274126177) ^ Math.imul(seed, 144665);
      n = Math.imul(n ^ (n >>> 13), 1274126177);
      return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
    }
    function fade(t) { return t * t * (3 - 2 * t); }
    function v(x, y, z) {
      var xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
      var xf = fade(x - xi), yf = fade(y - yi), zf = fade(z - zi);
      var a = h(xi, yi, zi), b = h(xi + 1, yi, zi), c = h(xi, yi + 1, zi), d = h(xi + 1, yi + 1, zi);
      var e = h(xi, yi, zi + 1), f = h(xi + 1, yi, zi + 1), g = h(xi, yi + 1, zi + 1), k = h(xi + 1, yi + 1, zi + 1);
      var x1 = a + (b - a) * xf, x2 = c + (d - c) * xf, x3 = e + (f - e) * xf, x4 = g + (k - g) * xf;
      var y1 = x1 + (x2 - x1) * yf, y2 = x3 + (x4 - x3) * yf;
      return y1 + (y2 - y1) * zf;
    }
    return function (x, y, z) { return v(x, y, z) * 0.65 + v(x * 2 + 17.3, y * 2 + 5.1, z * 2) * 0.35; };
  }
  function smooth(a, b, x) { var t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }

  function create(canvas, data, opts) {
    opts = opts || {};
    var host = canvas.parentElement;
    var ctx = canvas.getContext('2d');
    var trail = document.createElement('canvas');
    var tctx = trail.getContext('2d');
    var params = { seed: 1219, density: 1, speed: 1 };
    var townIdx = 0;
    var W = 0, H = 0, dpr = 1, running = false, visible = true, raf = 0;
    var rng, noise, t = 0;
    var N = 0, X, Y, VX, VY, AGE, S, FD, ND, K, ST;
    var mode = [GO, GO, GO], dest = [0, 0, 0];
    var stops = [], stopS = [];
    var RS = 480, RX = new Float32Array(RS), RY = new Float32Array(RS), RL = new Float32Array(RS);
    var CELL = 32, gw = 0, gh = 0, grid = null;
    var pulses = []; // {stop, t0}
    var fcount = 0;
    var lastPulse = [0, 0, 0, 0];
    var cur = { x: -9999, y: -9999, tx: -9999, ty: -9999, on: 0, leaveAt: 0 };
    var coarse = matchMedia('(pointer: coarse)').matches;
    var mqReduce = matchMedia('(prefers-reduced-motion: reduce)');
    var reduce = mqReduce.matches;

    function town() { return data.towns[townIdx]; }

    function bindTown() {
      var tw = town();
      stops = tw.stops;
      for (var k = 0; k < data.pile.length && k < 3; k++) {
        var item = data.pile[k];
        var si = -1;
        for (var j = 0; j < stops.length; j++) if (stops[j].bring.indexOf(item) >= 0) si = j;
        var isAsk = tw.check_first.some(function (c) { return c.item === item; });
        var isOff = tw.not_today.some(function (c) { return c.item === item; });
        mode[k] = si >= 0 ? GO : (isAsk ? ASK : OFF);
        if (isOff) mode[k] = OFF;
        dest[k] = Math.max(0, si);
      }
    }

    function count() {
      var c = Math.round(W * H / 700 * params.density);
      c = Math.max(500, Math.min(2600, c));
      if (coarse || window.innerWidth < 768) c = Math.min(c, 650);
      if ((navigator.hardwareConcurrency || 8) <= 4) c = Math.round(c * 0.7);
      return c;
    }

    function buildRoute() {
      var n = stops.length;
      var pts = [[0.42, 0.54]];
      for (var i = 0; i < n; i++) {
        var fx = n === 1 ? 0.78 : 0.64 + (0.24 * i) / (n - 1);
        var fy = i % 2 === 0 ? 0.24 : 0.40;
        pts.push([fx, fy]);
      }
      pts = pts.map(function (p) { return [(p[0] + (rng() * 2 - 1) * 0.035) * W, (p[1] + (rng() * 2 - 1) * 0.035) * H]; });
      // Catmull-Rom with duplicated ends, sampled to RS points
      var segs = pts.length - 1;
      for (var s = 0; s < RS; s++) {
        var u = (s / (RS - 1)) * segs, i0 = Math.min(segs - 1, Math.floor(u)), f = u - i0;
        var p0 = pts[Math.max(0, i0 - 1)], p1 = pts[i0], p2 = pts[i0 + 1], p3 = pts[Math.min(pts.length - 1, i0 + 2)];
        var f2 = f * f, f3 = f2 * f;
        RX[s] = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * f + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * f2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * f3);
        RY[s] = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * f + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * f2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * f3);
        RL[s] = s === 0 ? 0 : RL[s - 1] + Math.hypot(RX[s] - RX[s - 1], RY[s] - RY[s - 1]);
      }
      stopS = [];
      for (var k = 1; k < pts.length; k++) stopS.push(RL[Math.round((k / segs) * (RS - 1))]);
      // nearest-point bucket grid
      gw = Math.ceil(W / CELL) + 1; gh = Math.ceil(H / CELL) + 1;
      grid = new Int16Array(gw * gh);
      for (var gy = 0; gy < gh; gy++) for (var gx = 0; gx < gw; gx++) {
        var cx = gx * CELL + CELL / 2, cy = gy * CELL + CELL / 2, best = 1e12, bi = 0;
        for (var r = 0; r < RS; r += 2) { var dx = RX[r] - cx, dy = RY[r] - cy, d = dx * dx + dy * dy; if (d < best) { best = d; bi = r; } }
        grid[gy * gw + gx] = bi;
      }
    }
    function nearestIdx(x, y) {
      var gx = Math.min(gw - 1, Math.max(0, (x / CELL) | 0)), gy = Math.min(gh - 1, Math.max(0, (y / CELL) | 0));
      var c = grid[gy * gw + gx], best = 1e12, bi = c;
      for (var r = Math.max(0, c - 14); r <= Math.min(RS - 1, c + 14); r++) { var dx = RX[r] - x, dy = RY[r] - y, d = dx * dx + dy * dy; if (d < best) { best = d; bi = r; } }
      return bi;
    }
    function routeAt(s, i) {
      // binary search arc length
      var lo = 0, hi = RS - 1;
      while (lo < hi - 1) { var m = (lo + hi) >> 1; if (RL[m] < s) lo = m; else hi = m; }
      var span = RL[hi] - RL[lo] || 1, f = (s - RL[lo]) / span;
      X[i] = RX[lo] + (RX[hi] - RX[lo]) * f; Y[i] = RY[lo] + (RY[hi] - RY[lo]) * f;
    }
    function gauss() { var u = 1 - rng(), v = rng(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(TAU * v); }
    function spawn(i, ageOffset) {
      X[i] = Math.min(W - 2, Math.max(2, 0.34 * W + gauss() * 0.075 * W));
      Y[i] = Math.min(H - 2, Math.max(2, 0.62 * H + gauss() * 0.09 * H));
      VX[i] = 0; VY[i] = 0; AGE[i] = -ageOffset; S[i] = 0; FD[i] = 1; ND[i] = 999; ST[i] = WANDER;
    }

    function build() {
      var r = host.getBoundingClientRect();
      W = Math.max(200, Math.round(r.width)); H = Math.max(150, Math.round(r.height));
      dpr = Math.min(window.devicePixelRatio || 1, (coarse || window.innerWidth < 768) ? 1.5 : 2);
      canvas.width = trail.width = Math.round(W * dpr);
      canvas.height = trail.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); tctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      rng = rngFrom(params.seed); noise = noiseFrom(params.seed); t = 0;
      bindTown(); buildRoute();
      N = count();
      X = new Float32Array(N); Y = new Float32Array(N); VX = new Float32Array(N); VY = new Float32Array(N);
      AGE = new Float32Array(N); S = new Float32Array(N); FD = new Float32Array(N); ND = new Float32Array(N);
      K = new Uint8Array(N); ST = new Uint8Array(N);
      for (var i = 0; i < N; i++) { K[i] = i % 3; spawn(i, rng() * 200); AGE[i] = rng() * 300 - 200; }
      tctx.clearRect(0, 0, W, H);
      pulses.length = 0; warmed = false;
    }
    var warmed = false;
    function warm(steps) {
      var now = performance.now();
      for (var i = 0; i < steps; i++) { step(now); marks(); }
      pulses.length = 0; warmed = true;
    }

    function absorb(i, now) {
      var si = dest[K[i]];
      if (now - lastPulse[si] > 400 && pulses.length < 8) { pulses.push({ stop: si, t0: now }); lastPulse[si] = now; }
      ST[i] = FADE; FD[i] = 1;
    }

    function step(now) {
      var sp = params.speed;
      t += 0.00055 * sp;
      // ease cursor
      if (cur.on && now - cur.leaveAt > 600 && cur.leaveAt) cur.on = 0;
      cur.x += (cur.tx - cur.x) * 0.15; cur.y += (cur.ty - cur.y) * 0.15;
      var cr = coarse ? 100 : 140, cr2 = cr * cr;
      for (var i = 0; i < N; i++) {
        var st = ST[i];
        if (st === FADE) { FD[i] -= 1 / 24; if (FD[i] <= 0) spawn(i, rng() * 200); continue; }
        if (st === RIDE) {
          var target = stopS[dest[K[i]]], dir = target >= S[i] ? 1 : -1;
          S[i] += 1.7 * sp * dir;
          if ((dir > 0 && S[i] >= target) || (dir < 0 && S[i] <= target)) { S[i] = target; routeAt(S[i], i); absorb(i, now); continue; }
          routeAt(S[i], i); continue;
        }
        var m = mode[K[i]];
        AGE[i] += 1;
        var a = noise(X[i] * 0.0021, Y[i] * 0.0021, t) * TAU * 1.6;
        var w = m === OFF ? 0 : smooth(40, 260, AGE[i]);
        var ni = nearestIdx(X[i], Y[i]);
        var dx = RX[ni] - X[i], dy = RY[ni] - Y[i], d = Math.sqrt(dx * dx + dy * dy) || 1;
        ND[i] = d;
        var ax = (dx / d) * w * 1.6 * sp, ay = (dy / d) * w * 1.6 * sp;
        var fx = Math.cos(a) * 0.9 * sp * (1 - 0.75 * w), fy = Math.sin(a) * 0.9 * sp * (1 - 0.75 * w);
        if (m === ASK && d < 18) { ax = -(dx / d) * 0.4; ay = -(dy / d) * 0.4; fx *= 0.1; fy *= 0.1; }
        if (cur.on) {
          var cx = X[i] - cur.x, cy = Y[i] - cur.y, c2 = cx * cx + cy * cy;
          if (c2 < cr2) {
            var cd = Math.sqrt(c2) || 1, fall = (1 - cd / cr); fall *= fall;
            ax += (cx / cd) * 0.9 * fall * 3; ay += (cy / cd) * 0.9 * fall * 3;
            ax += (-cy / cd) * 0.4 * fall * 3; ay += (cx / cd) * 0.4 * fall * 3;
          }
        }
        VX[i] = VX[i] * 0.94 + (fx + ax) * 0.06;
        VY[i] = VY[i] * 0.94 + (fy + ay) * 0.06;
        X[i] += VX[i]; Y[i] += VY[i];
        if (m === GO && d < 5) { ST[i] = RIDE; S[i] = RL[ni]; continue; }
        if (m === OFF && AGE[i] > 260) { ST[i] = FADE; FD[i] = 1; continue; }
        if (m === ASK && AGE[i] > 620) { ST[i] = FADE; FD[i] = 1; continue; }
        if (X[i] < -20 || X[i] > W + 20 || Y[i] < -20 || Y[i] > H + 20 || AGE[i] > 1400) spawn(i, rng() * 200);
      }
    }

    function marks() {
      // fade toward transparent; a stronger pass every 8th frame clears 8-bit residue
      fcount = (fcount + 1) % 8;
      tctx.globalCompositeOperation = 'destination-out';
      tctx.fillStyle = fcount === 0 ? 'rgba(0,0,0,0.2)' : 'rgba(0,0,0,0.07)';
      tctx.fillRect(0, 0, W, H);
      tctx.globalCompositeOperation = 'source-over';
      var i;
      // electronics: 2.5px square dash
      tctx.fillStyle = 'rgba(' + KIND_RGB[0] + ',0.55)';
      for (i = 0; i < N; i++) if (K[i] === 0 && ST[i] === WANDER && !(mode[0] === ASK && ND[i] < 40)) tctx.fillRect(X[i] - 1.25, Y[i] - 1.25, 2.5, 2.5);
      // film: 1px stroke, 6px along velocity
      tctx.strokeStyle = 'rgba(' + KIND_RGB[1] + ',0.55)'; tctx.lineWidth = 1; tctx.beginPath();
      for (i = 0; i < N; i++) if (K[i] === 1 && ST[i] === WANDER && !(mode[1] === ASK && ND[i] < 40)) {
        var v = Math.hypot(VX[i], VY[i]) || 1; tctx.moveTo(X[i], Y[i]); tctx.lineTo(X[i] - VX[i] / v * 6, Y[i] - VY[i] / v * 6);
      }
      tctx.stroke();
      // paint: 2.2px round dot
      tctx.fillStyle = 'rgba(' + KIND_RGB[2] + ',0.55)'; tctx.beginPath();
      for (i = 0; i < N; i++) if (K[i] === 2 && ST[i] === WANDER && !(mode[2] === ASK && ND[i] < 40)) {
        var al = mode[2] === OFF ? 1 - smooth(120, 260, AGE[i]) : 1;
        if (al > 0.3) { tctx.moveTo(X[i] + 1.1, Y[i]); tctx.arc(X[i], Y[i], 1.1, 0, TAU); }
      }
      tctx.fill();
      // check first: rust, stalled short of the route
      tctx.fillStyle = 'rgba(184,70,31,0.7)';
      for (i = 0; i < N; i++) if (ST[i] === WANDER && mode[K[i]] === ASK && ND[i] < 40) tctx.fillRect(X[i] - 1.25, Y[i] - 1.25, 2.5, 2.5);
      // verified: blue riders
      tctx.fillStyle = 'rgba(26,95,56,0.85)';
      for (i = 0; i < N; i++) if (ST[i] === RIDE || (ST[i] === FADE && FD[i] > 0.5 && mode[K[i]] === GO)) tctx.fillRect(X[i] - 1.25, Y[i] - 1.25, 2.5, 2.5);
    }

    function rr(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }

    function render(now) {
      ctx.clearRect(0, 0, W, H);
      ctx.drawImage(trail, 0, 0, W, H);
      ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(RX[0], RY[0]);
      for (var r = 1; r < RS; r++) ctx.lineTo(RX[r], RY[r]);
      ctx.strokeStyle = '#C9C2B3'; ctx.lineWidth = 6; ctx.stroke();
      ctx.strokeStyle = '#14181F'; ctx.lineWidth = 2; ctx.stroke();
      // start tick
      ctx.fillStyle = '#14181F'; ctx.beginPath(); ctx.arc(RX[0], RY[0], 4, 0, TAU); ctx.fill();
      // verified riders sit on top of the route
      ctx.fillStyle = 'rgba(26,95,56,0.9)';
      for (var i = 0; i < N; i++) if (ST[i] === RIDE) ctx.fillRect(X[i] - 1.75, Y[i] - 1.75, 3.5, 3.5);
      // pulses (buff rings)
      for (var p = pulses.length - 1; p >= 0; p--) {
        var pu = pulses[p], k = (now - pu.t0) / 600;
        if (k >= 1) { pulses.splice(p, 1); continue; }
        var sx = posOfStop(pu.stop), sc = 1 + 0.6 * k, half = 11 * sc + 3;
        ctx.strokeStyle = 'rgba(226,201,143,' + (1 - k).toFixed(3) + ')'; ctx.lineWidth = 3;
        rr(ctx, sx[0] - half, sx[1] - half, half * 2, half * 2, 5 * sc); ctx.stroke();
      }
      // stops: 22px blue squares, white numerals
      ctx.font = '800 12px Archivo, "Public Sans", sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      for (var s = 0; s < stopS.length; s++) {
        var q = posOfStop(s);
        ctx.fillStyle = '#1A5F38'; rr(ctx, q[0] - 11, q[1] - 11, 22, 22, 5); ctx.fill();
        ctx.fillStyle = '#FFFFFF'; ctx.fillText(('0' + (s + 1)).slice(-2), q[0], q[1] + 0.5);
      }
    }
    var tmp = [0, 0];
    function posOfStop(s) {
      var target = stopS[s], lo = 0, hi = RS - 1;
      while (lo < hi - 1) { var m = (lo + hi) >> 1; if (RL[m] < target) lo = m; else hi = m; }
      tmp[0] = RX[hi]; tmp[1] = RY[hi]; return tmp;
    }

    function frame(now) {
      raf = 0;
      if (!running) return;
      step(now); marks(); render(now);
      raf = requestAnimationFrame(frame);
    }
    function still() {
      warm(420); render(performance.now());
    }
    function start() {
      if (reduce) { running = false; still(); return; }
      if (running || !visible || document.hidden) return;
      if (!warmed) { warm(300); render(performance.now()); }
      running = true; raf = requestAnimationFrame(frame);
    }
    function stop() { running = false; if (raf) cancelAnimationFrame(raf); raf = 0; }
    function rebuild() { stop(); build(); start(); }

    // events
    var io = new IntersectionObserver(function (es) { visible = es[0].isIntersecting; visible ? start() : stop(); }, { threshold: 0 });
    io.observe(host);
    document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
    var rt = 0, lastW = 0, lastH = 0;
    new ResizeObserver(function () {
      var r = host.getBoundingClientRect();
      if (Math.abs(r.width - lastW) < 2 && Math.abs(r.height - lastH) < 2) return;
      lastW = r.width; lastH = r.height;
      clearTimeout(rt); rt = setTimeout(rebuild, 200);
    }).observe(host);
    var hero = opts.pointerArea || host;
    function pt(e) { var r = canvas.getBoundingClientRect(); cur.tx = e.clientX - r.left; cur.ty = e.clientY - r.top; if (!cur.on) { cur.x = cur.tx; cur.y = cur.ty; } cur.on = 1; cur.leaveAt = 0; }
    if (!coarse) hero.addEventListener('pointermove', pt);
    hero.addEventListener('pointerdown', pt);
    hero.addEventListener('pointerleave', function () { cur.leaveAt = performance.now(); });
    function onReduce(e) { reduce = e.matches; stop(); build(); start(); }
    if (mqReduce.addEventListener) mqReduce.addEventListener('change', onReduce);
    window.addEventListener('pagehide', stop);

    lastW = host.getBoundingClientRect().width; lastH = host.getBoundingClientRect().height;
    build(); start();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (!running) render(performance.now()); });

    return {
      params: params,
      setParams: function (p) {
        var needs = (p.seed != null && p.seed !== params.seed) || (p.density != null && p.density !== params.density);
        Object.assign(params, p);
        if (needs) rebuild(); else if (reduce) { build(); still(); }
      },
      setTown: function (i) { townIdx = Math.max(0, Math.min(data.towns.length - 1, i | 0)); rebuild(); },
      pause: stop, resume: start,
      stats: function () { var c = [0, 0, 0]; for (var i = 0; i < N; i++) c[ST[i]]++; return { wander: c[0], ride: c[1], fade: c[2], n: N }; },
      png: function (name) {
        var a = document.createElement('a'); a.download = name + '.png';
        a.href = canvas.toDataURL('image/png'); document.body.appendChild(a); a.click(); a.remove();
      }
    };
  }
  window.HeroArt = { create: create };
})();
