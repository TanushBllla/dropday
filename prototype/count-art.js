/*
  Town count. One square is one verified town, stacked into a column per area.
  As you scroll, the squares drop straight into place. Columns are sized from data.areas.
*/
(function () {
  'use strict';
  // area counts from data: "35 towns", "all 33 towns", or a single township
  function counts(data) {
    return data.areas.map(function (a) { var m = /(\d+)/.exec(a.detail); return { name: a.name, n: m ? +m[1] : 1 }; });
  }

  function create(canvas, data) {
    var ctx = canvas.getContext('2d'), groups = counts(data);
    var total = groups.reduce(function (a, g) { return a + g.n; }, 0);
    var W = 0, H = 0, p = 1, squares = [], PER = 5, GAP = 5, SQ = 20;

    function build() {
      var r = canvas.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = Math.max(200, Math.round(r.width)); H = Math.max(120, Math.round(r.height));
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var colW = W / groups.length, rows = Math.ceil(Math.max.apply(null, groups.map(function (g) { return g.n; })) / PER);
      SQ = Math.floor(Math.min((colW * 0.86 + GAP) / PER, (H - 4 + GAP) / rows) - GAP);
      squares = [];
      groups.forEach(function (g, gi) {
        var across = Math.min(PER, g.n), left = colW * (gi + 0.5) - (across * (SQ + GAP) - GAP) / 2;
        for (var k = 0; k < g.n; k++) {
          squares.push({ x: left + (k % across) * (SQ + GAP), y: H - 2 - SQ - Math.floor(k / across) * (SQ + GAP),
            delay: (squares.length / total) * 0.6 });
        }
      });
      draw(p);
    }

    function draw(prog) {
      p = prog > 0.95 ? 1 : prog;
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = '#E2C98F';
      squares.forEach(function (s) {
        var t = Math.min(1, Math.max(0, (p - s.delay) / 0.4));
        if (!t) return;
        ctx.fillRect(s.x, s.y - Math.pow(1 - t, 3) * (s.y + SQ), SQ, SQ);
      });
    }

    var rt = 0;
    window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(build, 200); });
    build();
    return { draw: draw, groups: groups };
  }
  window.CountArt = { create: create, counts: counts };
})();
