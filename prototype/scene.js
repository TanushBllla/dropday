/*
  Two-town split (threejs + webgl-3d-object + gsap-scrolltrigger-storytelling).
  One WebGL context. Render on demand only: main.js calls render(p) from a single
  scrubbed GSAP timeline, and on resize. Every destination comes from data.json:
  stops (blue pads), check_first (rust ring), not_today (grey ring).
  Vendor three.js is r128: outputEncoding, no CapsuleGeometry.
*/
(function () {
  'use strict';
  function create(canvas, tagsEl, data, opts) {
    var T = window.THREE;
    opts = opts || {};
    var renderer = new T.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true });
    renderer.outputEncoding = T.sRGBEncoding;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.shadowMap.enabled = !opts.lite;
    renderer.shadowMap.type = T.PCFSoftShadowMap;

    var scene = new T.Scene();
    var camera = new T.PerspectiveCamera(35, 1, 0.1, 100);
    var CAM_Y = 9.6, CAM_Z0 = 5.6, CAM_Z1 = 6.6;
    scene.add(new T.AmbientLight(0xffffff, 0.55));
    var sun = new T.DirectionalLight(0xffffff, 1.5);
    sun.position.set(3, 6, 4); sun.castShadow = !opts.lite;
    sun.shadow.mapSize.set(1024, 1024);
    var sc = sun.shadow.camera; sc.left = -6; sc.right = 6; sc.top = 6; sc.bottom = -6; sc.near = 1; sc.far = 20;
    scene.add(sun);
    var ground = new T.Mesh(new T.PlaneGeometry(30, 30), new T.ShadowMaterial({ opacity: 0.15 }));
    ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);

    function col(hex) { return new T.Color(hex).convertSRGBToLinear(); }
    function mat(hex, extra) { return new T.MeshStandardMaterial(Object.assign({ color: col(hex), flatShading: true, roughness: 0.5, metalness: 0.1 }, extra || {})); }
    function mesh(geo, m) { var o = new T.Mesh(geo, m); o.castShadow = !opts.lite; return o; }

    // seeded jitter for the crumpled bag
    var seed = 1219; function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }

    function laptop() {
      var g = new T.Group();
      var base = mesh(new T.BoxGeometry(1.0, 0.07, 0.7), mat(0x14181F)); base.position.y = 0.035; g.add(base);
      var hinge = new T.Group(); hinge.position.set(0, 0.07, -0.35); g.add(hinge);
      var lid = mesh(new T.BoxGeometry(1.0, 0.66, 0.04), mat(0x14181F)); lid.position.set(0, 0.33, 0); hinge.add(lid);
      var screen = mesh(new T.BoxGeometry(0.88, 0.54, 0.01), mat(0x4F5663)); screen.position.set(0, 0.33, 0.025); hinge.add(screen);
      hinge.rotation.x = -0.32;
      return g;
    }
    function bag() {
      var g = new T.Group();
      var geo = new T.IcosahedronGeometry(0.4, 1), pos = geo.attributes.position;
      for (var i = 0; i < pos.count; i++) { var k = 0.86 + rnd() * 0.24; pos.setXYZ(i, pos.getX(i) * k, pos.getY(i) * k * 0.85, pos.getZ(i) * k); }
      geo.computeVertexNormals();
      var body = mesh(geo, mat(0xE4DED0)); body.position.y = 0.34; g.add(body);
      var handle = mesh(new T.TorusGeometry(0.17, 0.035, 6, 14, Math.PI), mat(0x7A8290)); handle.position.y = 0.66; g.add(handle);
      return g;
    }
    function paint() {
      var g = new T.Group();
      var can = mesh(new T.CylinderGeometry(0.32, 0.32, 0.5, 20), mat(0xE2C98F)); can.position.y = 0.25; g.add(can);
      var rim = mesh(new T.TorusGeometry(0.31, 0.035, 6, 24), mat(0x1A5F38)); rim.rotation.x = Math.PI / 2; rim.position.y = 0.5; g.add(rim);
      var lid = mesh(new T.CylinderGeometry(0.29, 0.29, 0.02, 20), mat(0xC9A86A)); lid.position.y = 0.51; g.add(lid);
      return g;
    }
    var makers = [laptop, bag, paint];
    var pileOff = [[-0.42, 0, -0.18], [0.4, 0, 0.05], [-0.02, 0, 0.5]];

    // destinations per town, straight from the data
    var LANE_X = [-2.5, 2.5];
    var copies = [], tags = [], pads = [];
    var v = new T.Vector3();
    function addTag(cls, text, pos, at, dy) {
      var el = document.createElement('span'); el.className = 'tag ' + cls; el.textContent = text;
      tagsEl.appendChild(el); tags.push({ el: el, pos: pos, at: at, dy: dy }); return el;
    }
    // the pile stays put the whole time: a buff footprint at the origin
    var foot = new T.Mesh(new T.CylinderGeometry(1.0, 1.0, 0.03, 40), mat(0xC9A86A, { roughness: 1, metalness: 0 }));
    foot.position.y = 0.015; foot.receiveShadow = true; scene.add(foot);
    addTag('tag-pile', 'Your pile', new T.Vector3(0, 0, 1.0), 0, 10);
    // dashed divider between the towns, broken around the pile
    [[-3.2, -1.25], [1.25, 3.2]].forEach(function (zz) {
      var g = new T.BufferGeometry().setFromPoints([new T.Vector3(0, 0.03, zz[0]), new T.Vector3(0, 0.03, zz[1])]);
      var line = new T.Line(g, new T.LineDashedMaterial({ color: col(0x7A8290), dashSize: 0.16, gapSize: 0.14 }));
      line.computeLineDistances(); scene.add(line);
    });
    data.towns.slice(0, 2).forEach(function (tw, ti) {
      var slots = [];
      tw.stops.forEach(function (s, i) { slots.push({ kind: 'stop', n: i + 1, items: s.bring }); });
      tw.check_first.forEach(function (c) { slots.push({ kind: 'ask', items: [c.item] }); });
      tw.not_today.forEach(function (c) { slots.push({ kind: 'off', items: [c.item] }); });
      var nS = slots.length;
      slots.forEach(function (sl, si) {
        var z = nS === 1 ? 0 : -2.3 + (4.6 * si) / (nS - 1);
        sl.pos = new T.Vector3(LANE_X[ti], 0, z);
        var pad;
        if (sl.kind === 'stop') pad = new T.Mesh(new T.CylinderGeometry(0.66, 0.66, 0.05, 32), mat(0x1A5F38));
        else pad = new T.Mesh(new T.RingGeometry(0.46, 0.66, 40), new T.MeshBasicMaterial({ color: col(sl.kind === 'ask' ? 0xB8461F : 0x9AA0AA), side: T.DoubleSide }));
        if (sl.kind !== 'stop') pad.rotation.x = -Math.PI / 2;
        pad.position.copy(sl.pos); pad.position.y = 0.026; pad.receiveShadow = true;
        scene.add(pad); pads.push(pad);
        var el = document.createElement('span');
        if (sl.kind === 'stop') { el.className = 'tag stop-mark'; el.textContent = ('0' + sl.n).slice(-2); }
        else if (sl.kind === 'ask') { el.className = 'tag stamp stamp-ask'; el.textContent = 'Check first'; }
        else { el.className = 'tag stamp stamp-off'; el.textContent = 'Not this day'; }
        tagsEl.appendChild(el);
        tags.push({ el: el, pos: sl.pos, at: 0.62 + 0.04 * si + 0.08 * ti });
      });
      addTag('tag-town', tw.town.replace(/ Township$/, ''), new T.Vector3(LANE_X[ti], 0, -2.96), 0.3, -10);
      data.pile.slice(0, 3).forEach(function (item, k) {
        var slot = slots.filter(function (s) { return s.items.indexOf(item) >= 0; })[0];
        var obj = makers[k]();
        var side = ti === 0 ? -1 : 1;
        var from = new T.Vector3(pileOff[k][0], 0, pileOff[k][2]);
        var to = slot ? slot.pos.clone() : from.clone();
        if (slot && slot.items.length > 1) { var off = slot.items.indexOf(item) - (slot.items.length - 1) / 2; to.z += off * 0.8; to.x -= side * off * 0.25; }
        var mid = from.clone().lerp(to, 0.5); mid.y = 1.6;
        // bend every route out to its own town's side first, so the two lanes never cross
        if (side * mid.x < 1.1) mid.x = side * 1.1;
        var curve = new T.QuadraticBezierCurve3(from, mid, to);
        var pts = curve.getPoints(60);
        // routes are drawn from the edge of the pile footprint, so nothing crosses on top of the pile
        var s0 = 0; while (s0 < pts.length - 1 && Math.hypot(pts[s0].x, pts[s0].z) < 1.0) s0++;
        pts = pts.slice(s0);
        var lg = new T.BufferGeometry().setFromPoints(pts.map(function (p) { return new T.Vector3(p.x, 0.04 + p.y * 0.15, p.z); }));
        var colr = !slot ? 0x9AA0AA : slot.kind === 'stop' ? 0x1A5F38 : slot.kind === 'ask' ? 0xB8461F : 0x7A8290;
        var line = new T.Line(lg, new T.LineBasicMaterial({ color: col(colr) }));
        lg.setDrawRange(0, 0);
        scene.add(line); scene.add(obj);
        if (slot && slot.kind === 'off') obj.traverse(function (o) { if (o.material) { o.material = o.material.clone(); o.material.transparent = true; } });
        copies.push({ obj: obj, curve: curve, line: line, from: from, slot: slot, town: ti, k: k, s0: s0 });
      });
    });

    function sm(a, b, x) { var t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
    var W = 1, H = 1, last = 0;
    function resize() {
      W = Math.max(1, canvas.clientWidth); H = Math.max(1, canvas.clientHeight);
      renderer.setSize(W, H, false);
      camera.aspect = W / H;
      camera.fov = W / H < 1.1 ? 40 : 35;
      camera.updateProjectionMatrix();
      render(last);
    }
    function render(p) {
      last = p;
      var yaw = (1 - sm(0, 0.3, p)) * 0.5;
      var t = sm(0.3, 0.7, p), settle = sm(0.7, 1, p);
      for (var i = 0; i < copies.length; i++) {
        var c = copies[i];
        c.obj.visible = c.town === 0 || p > 0.3;
        if (t <= 0) {
          // the pile: one set, slow yaw around the centre
          var ox = c.from.x, oz = c.from.z, cs = Math.cos(yaw), sn = Math.sin(yaw);
          c.obj.position.set(ox * cs - oz * sn, 0, ox * sn + oz * cs);
          c.obj.rotation.y = yaw;
        } else {
          c.curve.getPoint(t, v); c.obj.position.copy(v); c.obj.rotation.y = 0;
        }
        c.line.geometry.setDrawRange(0, Math.max(0, Math.round(t * 61) - c.s0));
        if (c.slot && c.slot.kind === 'off') {
          c.obj.traverse(function (o) { if (o.material) o.material.opacity = 1 - 0.6 * settle; });
        }
        if (c.slot && c.slot.kind === 'ask') c.obj.position.y = 0.35 * settle;
      }
      camera.position.set(0, CAM_Y, CAM_Z0 + (CAM_Z1 - CAM_Z0) * settle);
      camera.lookAt(0, 0, -0.5);
      camera.updateMatrixWorld();
      renderer.render(scene, camera);
      for (var j = 0; j < tags.length; j++) {
        var tg = tags[j];
        v.copy(tg.pos); v.y = 0.05; v.project(camera);
        tg.el.style.left = ((v.x + 1) / 2 * W).toFixed(1) + 'px';
        tg.el.style.top = ((1 - v.y) / 2 * H + (tg.dy == null ? 22 : tg.dy)).toFixed(1) + 'px';
        tg.el.classList.toggle('is-on', p >= tg.at);
      }
    }
    function dispose() {
      scene.traverse(function (o) { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
      renderer.dispose();
    }
    canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); if (opts.onFail) opts.onFail(); });
    window.addEventListener('pagehide', dispose);
    resize();
    return { render: render, resize: resize, dispose: dispose };
  }
  window.SplitScene = { create: create };
})();
