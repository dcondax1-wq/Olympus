/* DASH v7 lane CORE (dash-core 2026-12-03): the supercomputer. window.NQX.core.mount(el, ctx) -> {setView(key), refresh(), destroy()}
 * Shows the simulations we really ran (nq/core.json, built by tools/core_build.py from nq/payfan.json, research/lab/montecarlo.json and
 * research/fleetplan-*): a glowing compute core (racks of light cores, heat shimmer, data streams) with the simulated futures fanning
 * out of it as light paths at their real percentiles (or the study's real sample paths), the headline raised above it.
 * Truth: a number that is not in core.json shows "—"; every run carries its own date; BLITZ never appears; lanes, never account ids.
 * 3D through the shared engine only (NQX.gl.view; never an own context). 3D off / no WebGL / reduced motion = the SVG poster. */
(function () {
  'use strict';
  var w = window, d = document;
  w.NQX = w.NQX || {};
  if (w.NQX.core) return;

  var MEMO = {}, DASH = '—', SEEN = 'nqx.core.made', HERE = (d.currentScript && d.currentScript.src) || location.href;
  // the fan's screen layout (fractions of the stage), shared by the 3D view, the SVG poster and the HTML end labels
  var L = { x0: 0.36, x1: 0.84, y0: 0.40, y1: 0.90, cx: 0.2, cy: 0.66 };
  var COL = { violet: '#9d59ee', gold: '#f1c14b', mint: '#77db89', red: '#ff4d6a', white: '#f6f1ff', lav: '#dacbf0' };

  function el(tag, cls, txt, attrs) {
    var e = d.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    return e;
  }
  function svgEl(tag, attrs) { var e = d.createElementNS('http://www.w3.org/2000/svg', tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
  function num(x) { return typeof x === 'number' && isFinite(x) ? x : null; }
  function fmtInt(n) { return Math.round(Math.abs(n)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function usd(n, signed) { n = num(n); if (n == null) return DASH; return (n < 0 ? '-$' : signed && n > 0 ? '+$' : '$') + fmtInt(n); }
  function pct(n) { n = num(n); return n == null ? DASH : (Math.round(n * 10) / 10).toFixed(1) + '%'; }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function day(s) { var m = /(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? MON[+m[2] - 1] + ' ' + (+m[3]) : DASH; }
  function daysOld(s) { var m = /(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); return m ? Math.floor((Date.now() - Date.UTC(+m[1], +m[2] - 1, +m[3])) / 864e5) : null; }
  function tdBehind(s) {   // trading days (Mon-Fri) from s to today
    var m = /(\d{4})-(\d{2})-(\d{2})/.exec(s || ''); if (!m) return null;
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])), now = new Date(), end = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()), n = 0;
    while (d.getTime() < end) { d.setUTCDate(d.getUTCDate() + 1); var wd = d.getUTCDay(); if (wd && wd < 6) n++; }
    return n;
  }
  function low() { try { return !!(w.NQX.motion && w.NQX.motion.low()) || (w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (e) { return false; } }
  function store(k, v) { try { if (v === undefined) return w.localStorage.getItem(k); w.localStorage.setItem(k, v); } catch (e) { return null; } return null; }

  /* ---------- the views (all from core.json; missing = "—") ---------- */
  function views(doc) {
    var out = [];
    (doc.accounts || []).forEach(function (a) {
      if (/blitz/i.test(a.name || '')) return;
      var f = a.fan || {}, n = (f.p50 || []).length, ev = a.stage === 'eval';
      var lines = [];
      if (ev && num(a.pass_line) != null) lines.push({ y: a.pass_line, label: 'pass ' + usd(a.pass_line, true), color: 'gold' });
      if (num(a.start) != null) lines.push({ y: a.start, label: 'start ' + day(a.asof) + ' ' + usd(a.start, true), color: 'lav', faint: true });
      out.push({
        key: 'a:' + a.name, tab: a.name, kind: 'fan', n: a.n, made: a.made, asof: a.asof,
        what: (ev ? 'eval' : 'funded') + ' · next ' + (a.horizon || n || DASH) + ' sessions · ' + (a.fan_means || ''),
        p10: f.p10 || [], p50: f.p50 || [], p90: f.p90 || [], start: a.start, lines: lines, paths: a.paths || [], horizon: a.horizon || n,
        from: a.from, to: a.to, cap: ev ? a.pass_line : null,
        head: ev ? [
          { k: 'pass odds', v: pct(a.pass_odds), hot: true },
          { k: 'median to pass', v: num(a.pass_median) == null ? DASH : Math.round(a.pass_median) + ' days', sub: num(a.pass_median) == null ? '' : '~' + day(a.pass_median_date) },
          { k: 'risk of ruin', v: pct(a.ruin), sub: 'blown in the run', bad: (num(a.ruin) || 0) >= 10 }
        ] : [
          { k: 'first payout odds', v: pct(a.first_odds), hot: true },
          { k: 'first payout', v: day(a.first_median_date), sub: num(a.first_median) == null ? '' : 'median · session ' + Math.round(a.first_median) },
          { k: 'payout P50', v: usd(a.payout_p50), sub: num(a.payout_p50) == null ? '' : (a.horizon || n) + ' sessions, gross' }
        ],
        stats: (ev ? [
          { k: 'first payout odds', v: pct(a.first_odds), sub: 'within ' + (a.horizon || n) + ' sessions' },
          { k: 'first payout, median', v: day(a.first_median_date), sub: num(a.first_median) == null ? '' : 'session ' + Math.round(a.first_median) }
        ] : [
          { k: 'risk of ruin', v: pct(a.ruin), sub: 'account blown in the run', bad: (num(a.ruin) || 0) >= 10 },
          { k: 'start balance', v: usd(a.start, true), sub: 'MFFU profit · ' + day(a.asof) }
        ]).concat([
          { k: 'fan end P10 / P90', v: usd((f.p10 || [])[n - 1]) + ' / ' + usd((f.p90 || [])[n - 1]), sub: day(a.to) },
          { k: 'paths drawn', v: (a.paths || []).length ? String((a.paths || []).length) : DASH, sub: 'of ' + (num(a.n) == null ? DASH : fmtInt(a.n)) + ' · mint pass · red blown' }
        ])
      });
    });
    (doc.studies || []).forEach(function (s) {
      if (s.id === 'fleet') {
        var pts = s.points || [];
        out.push({
          key: 'fleet', tab: 'Fleet K', kind: 'fan', n: s.n, made: s.made, what: s.what,
          p10: [0].concat(pts.map(function (p) { return p.p10; })), p50: [0].concat(pts.map(function (p) { return p.p50; })),
          p90: [0].concat(pts.map(function (p) { return p.p90; })), start: 0, lines: [{ y: 0, label: '$0', color: 'lav', faint: true }],
          from: s.made, to: pts.length ? pts[pts.length - 1].date : null, ticks: pts.map(function (p) { return day(p.date); }),
          head: [
            { k: 'cash P50 by ' + (pts.length ? day(pts[pts.length - 1].date) : DASH), v: usd(pts.length ? pts[pts.length - 1].p50 : null, true), hot: true },
            { k: 'mean', v: usd(pts.length ? pts[pts.length - 1].mean : null, true) },
            { k: 'below $0', v: pct(s.below0) }
          ],
          stats: pts.map(function (p) { return { k: day(p.date) + ' P50', v: usd(p.p50, true), sub: 'P10 ' + usd(p.p10, true) + ' · P90 ' + usd(p.p90, true), bad: (num(p.p50) || 0) < 0 }; })
        });
      } else if (s.id === 'lit') {
        var lines2 = [];
        if (num(s.pass_line) != null) lines2.push({ y: s.pass_line, label: 'pass ' + usd(s.pass_line, true), color: 'gold' });
        if (num(s.floor) != null) lines2.push({ y: s.floor, label: 'max loss ' + usd(s.floor), color: 'red', faint: true });
        out.push({
          key: 'lit', tab: 'LIT study', kind: 'paths', n: s.n, made: s.made, what: s.what + ' · ' + (s.paths || []).length + ' of its sample paths drawn',
          paths: s.paths || [], lines: lines2, horizon: 60,
          head: [
            { k: 'pass odds', v: pct(s.pass_odds), hot: true },
            { k: 'median to pass', v: num(s.median_days) == null ? DASH : Math.round(s.median_days) + ' days', sub: 'trading days' },
            { k: 'risk of ruin', v: pct(s.ruin) }
          ],
          stats: (s.steps || []).map(function (t) { return { k: 'in ' + t.label.replace('w', ' weeks'), v: pct(t.pass), sub: 'fail ' + pct(t.fail) }; })
            .concat([{ k: 'drawdown P90', v: usd(s.dd_p90), sub: 'deepest dip, 9 in 10 runs' }])
        });
      }
    });
    return out;
  }

  /* screen-fraction geometry of a view: [{fx, fy}] lists (shared by 3D + poster + labels) */
  function geom(v) {
    var ys = [], i;
    (v.lines || []).forEach(function (l) { ys.push(l.y); });
    (v.paths || []).forEach(function (p) { ys = ys.concat(p.y); });
    if (v.kind !== 'paths') ys = ys.concat(v.p10, v.p50, v.p90);
    ys = ys.filter(function (y) { return num(y) != null; });
    if (!ys.length) return null;
    var lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys), pad = (hi - lo || 1) * 0.06;
    lo -= pad; hi += pad;
    function fy(y) { return L.y1 - (y - lo) / (hi - lo) * (L.y1 - L.y0); }
    function line(arr, n) { var o = []; n = n || arr.length; for (i = 0; i < arr.length; i++) if (num(arr[i]) != null) o.push({ fx: L.x0 + (n > 1 ? i / (n - 1) : 0) * (L.x1 - L.x0), fy: fy(arr[i]) }); return o; }
    var g = { lo: lo, hi: hi, fy: fy, lines: (v.lines || []).map(function (l) { return { fy: fy(l.y), l: l }; }) };
    g.paths = (v.paths || []).map(function (p) { return { r: p.r, pts: line(p.y, v.horizon || 60) }; });
    if (v.kind !== 'paths') { var n = v.p50.length; g.p10 = line(v.p10, n); g.p50 = line(v.p50, n); g.p90 = line(v.p90, n); }
    return g;
  }

  /* ---------- the SVG poster (3D off, and until the first 3D frame) ---------- */
  function poster(host, v, g) {
    host.textContent = '';
    var s = svgEl('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true', class: 'xcore-poster__svg' });
    host.appendChild(s);
    if (!g) return;
    function P(pts) { return pts.map(function (p) { return (p.fx * 100).toFixed(2) + ',' + (p.fy * 100).toFixed(2); }).join(' '); }
    g.lines.forEach(function (l) { s.appendChild(svgEl('line', { x1: L.x0 * 100, x2: L.x1 * 100, y1: l.fy * 100, y2: l.fy * 100, class: 'xcore-pl xcore-pl--' + l.l.color })); });
    g.paths.forEach(function (p) { s.appendChild(svgEl('polyline', { points: P([{ fx: L.cx + 0.04, fy: L.cy }].concat(p.pts)), class: 'xcore-pp xcore-pp--' + p.r + (g.p50 ? ' is-faint' : '') })); });
    if (g.p50) {
      var band = g.p90.concat(g.p10.slice().reverse());
      s.appendChild(svgEl('polygon', { points: P(band), class: 'xcore-pband' }));
      [['p10', 'violet'], ['p90', 'mint'], ['p50', 'gold']].forEach(function (q) {
        s.appendChild(svgEl('polyline', { points: P([{ fx: L.cx + 0.04, fy: L.cy }].concat(g[q[0]])), class: 'xcore-pf xcore-pf--' + q[1] }));
      });
    }
  }

  /* ---------- the 3D supercomputer (shared engine) ---------- */
  function scene3d(stage, api) {
    var G = w.NQX.gl;
    if (!G || typeof G.view !== 'function') return null;
    var box = el('div', 'xcore-gl');
    stage.insertBefore(box, stage.firstChild);
    var S = { spin: 1, spinT: 0, want: null, aspect: 1 };
    var view = G.view(box, function (c) {
      var T = c.THREE, h = c.h, scene = c.scene, cam = c.camera;
      var H = Math.tan((cam.fov || 35) * Math.PI / 360) * cam.position.z;
      function wx(fx) { return (fx * 2 - 1) * H * S.aspect; }
      function wy(fy) { return (1 - fy * 2) * H; }
      // racks: a curved wall of tiny round LEDs behind the core, mostly dim; a brightness wave of compute sweeps it
      // a dark backdrop inside the view: the world behind the page (direct mode) never shows through the fan
      var back = new T.Mesh(new T.PlaneGeometry(60, 40), new T.MeshBasicMaterial({ color: 0x07040d, depthWrite: false }));
      back.position.z = -9; back.renderOrder = -10; scene.add(back);
      var root = new T.Group(); scene.add(root);
      var racks = new T.Group(); racks.position.z = -4.6; root.add(racks);
      var COLS = 13, ROWS = 30, PER = 3, N = COLS * ROWS * PER;
      var lpos = new Float32Array(N * 3), lcol = new Float32Array(N * 3), heat = new Float32Array(N), kind = new Uint8Array(N);
      for (var i = 0; i < N; i++) {
        var cx = Math.floor(i / (ROWS * PER)), ry = Math.floor(i / PER) % ROWS, led = i % PER, ang = (cx - (COLS - 1) / 2) * 0.17;
        var r0 = 6.2, lx = (led - 1) * 0.06;
        lpos.set([Math.sin(ang) * r0 + Math.cos(ang) * lx, (ry - (ROWS - 1) / 2) * 0.2, -Math.cos(ang) * r0 + r0 + Math.sin(ang) * lx], i * 3);
        heat[i] = Math.random() * 0.3; kind[i] = Math.random() < 0.12 ? (Math.random() < 0.5 ? 2 : 3) : 1;
      }
      var lgeo = new T.BufferGeometry(); lgeo.setAttribute('position', new T.BufferAttribute(lpos, 3)); lgeo.setAttribute('color', new T.BufferAttribute(lcol, 3));
      var leds = new T.Points(lgeo, new T.PointsMaterial({ map: (h.glowSprite('violet', 1).material.map), size: 0.075, vertexColors: true, transparent: true, opacity: 1, blending: T.AdditiveBlending, depthWrite: false }));
      leds.frustumCulled = false; racks.add(leds);
      var base = [h.color('violetDeep'), h.color('violet'), h.color('gold'), h.color('mint')], tmp = new T.Color();
      var ups = [];   // rack uprights: ONE line object (the engine warms each object in its own idle slice: fewer objects = a faster first frame)
      for (var u = 0; u <= COLS; u++) { var ua = (u - COLS / 2) * 0.17, ux = Math.sin(ua) * 6.2, uz = -Math.cos(ua) * 6.2 + 6.2; ups.push(ux, -ROWS * 0.1, uz, ux, ROWS * 0.1, uz); }
      var ugeo = new T.BufferGeometry(); ugeo.setAttribute('position', new T.BufferAttribute(new Float32Array(ups), 3));
      var upl = new T.LineSegments(ugeo, new T.LineBasicMaterial({ color: h.color('violetMid'), transparent: true, opacity: 0.5, depthWrite: false })); upl.frustumCulled = false; racks.add(upl);
      // the core
      var core = new T.Group(); core.scale.setScalar(0.5); scene.add(core);
      var inner = new T.Mesh(new T.IcosahedronGeometry(0.12, 2), new T.MeshBasicMaterial({ color: h.color('white') }));
      var shell = new T.Mesh(new T.IcosahedronGeometry(0.36, 3), h.glowMat('violet', { power: 1.8, intensity: 1.8 }));
      var cage = new T.Mesh(new T.IcosahedronGeometry(0.46, 1), new T.MeshBasicMaterial({ color: h.color('violet'), wireframe: true, transparent: true, opacity: 0.35, depthWrite: false }));
      var halo = h.glowSprite('violet', 2.1), hot = h.glowSprite('gold', 0.9);
      core.add(halo); core.add(shell); core.add(inner); core.add(cage); core.add(hot);
      var plasma = null;   // gl v7: the engine's own plasma reactor as the processor (v6 engine: the glow shell above)
      if (typeof h.plasmaCore === 'function') { try { plasma = h.plasmaCore({ radius: 0.34, color: 'violet', color2: '#f6f1ff', turbulence: 0.35, pulse: 0.3 }); core.add(plasma); core.remove(shell); core.remove(inner); core.remove(hot); } catch (e) { plasma = null; } }
      var rings = [];
      [[0.62, 'gold', 1.2], [0.78, 'violet', -0.8], [0.94, 'mint', 0.5]].forEach(function (r, k) {
        var m = new T.Mesh(new T.TorusGeometry(r[0], 0.008, 6, 96), new T.MeshBasicMaterial({ color: h.color(r[1]), transparent: true, opacity: 0.75, blending: T.AdditiveBlending, depthWrite: false }));
        m.rotation.set(1.1 + k * 0.5, k * 0.7, 0); m.userData.s = r[2]; core.add(m); rings.push(m);
      });
      // heat shimmer: rising soft lights over the core
      var shim = [];
      for (var q = 0; q < 2; q++) { var sp = h.glowSprite(q % 2 ? 'violet' : 'gold', 0.5); sp.material.opacity = 0; core.add(sp); shim.push({ s: sp, t: q / 2 }); }
      // data streams: racks -> core
      var NS = 110, spos = new Float32Array(NS * 3), sfrom = new Float32Array(NS * 3), sk = new Float32Array(NS), sv = new Float32Array(NS);
      var sgeo = new T.BufferGeometry(); sgeo.setAttribute('position', new T.BufferAttribute(spos, 3));
      var streams = new T.Points(sgeo, new T.PointsMaterial({ color: h.color('#dacbf0'), size: 0.05, transparent: true, opacity: 0.85, blending: T.AdditiveBlending, depthWrite: false }));
      streams.frustumCulled = false; scene.add(streams);
      function spawn(j) {
        var a = (Math.random() - 0.5) * 1.8, yy = (Math.random() - 0.5) * 4;
        sfrom[j * 3] = Math.sin(a) * 6.2 * 0.6; sfrom[j * 3 + 1] = yy; sfrom[j * 3 + 2] = -4.6 + (1 - Math.cos(a)) * 2;
        sk[j] = 0; sv[j] = 0.25 + Math.random() * 0.5;
      }
      for (var j = 0; j < NS; j++) { spawn(j); sk[j] = Math.random(); }
      // the fan
      var fan = new T.Group(); scene.add(fan);
      var pulses = [];
      function clearFan() {
        while (fan.children.length) { var o = fan.children.pop(); o.traverse(function (x) { if (x.geometry) x.geometry.dispose(); if (x.material) x.material.dispose(); }); }   // maps are the shared glow textures: kept
        pulses = [];
      }
      function V(p, z) { return [wx(p.fx), wy(p.fy), z || 0]; }
      function build(v, g, reveal) {
        clearFan();
        if (!g) return 0;
        var corePt = { fx: L.cx + 0.03, fy: L.cy }, ms = reveal ? 1100 : 0;
        g.lines.forEach(function (l) {
          var r = h.ribbon([V({ fx: L.x0, fy: l.fy }, -0.05), V({ fx: L.x1, fy: l.fy }, -0.05)], { width: 0.012, color: l.l.color === 'lav' ? 'violet' : l.l.color, opacity: l.l.faint ? 0.35 : 0.7 });
          fan.add(r);
        });
        if (g.paths.length) {
          var alone = !g.p50, segs = [], cols = [], C3 = { P: h.color('mint'), B: h.color('red'), A: h.color('violet'), F: h.color('red') };
          g.paths.forEach(function (p, k) {
            var pts = [V(corePt, -0.15)].concat(p.pts.map(function (x) { return V(x, -0.15 - 0.01 * (k % 7)); })), cc = C3[p.r] || C3.A;
            var gain = (alone ? (p.r === 'B' || p.r === 'F' ? 0.9 : 0.5) : (p.r === 'B' ? 0.42 : 0.2));
            for (var q2 = 1; q2 < pts.length; q2++) { segs.push(pts[q2 - 1][0], pts[q2 - 1][1], pts[q2 - 1][2], pts[q2][0], pts[q2][1], pts[q2][2]); cols.push(cc.r * gain, cc.g * gain, cc.b * gain, cc.r * gain, cc.g * gain, cc.b * gain); }
            if (k % (alone ? 6 : 12) === 0) pulses.push({ pts: pts, t: Math.random(), sp: 0.2 + Math.random() * 0.2, s: addPulse(p.r === 'B' || p.r === 'F' ? 'red' : alone ? 'gold' : 'mint', alone ? 0.18 : 0.12) });
          });
          var pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(new Float32Array(segs), 3)); pg.setAttribute('color', new T.BufferAttribute(new Float32Array(cols), 3));
          var pl = new T.LineSegments(pg, new T.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }));
          pl.frustumCulled = false;
          var c0p = V(corePt), pivot = new T.Group(); pivot.position.set(c0p[0], c0p[1], 0); pl.position.set(-c0p[0], -c0p[1], 0); pivot.add(pl); fan.add(pivot);
          if (reveal) { var t0r = 0; pivot.scale.set(0.001, 0.2, 1); pl.onBeforeRender = function () { var tn = (w.performance || Date).now(); if (!t0r) t0r = tn; var k3 = Math.min(1, (tn - t0r) / 1100), e3 = 1 - Math.pow(1 - k3, 3); pivot.scale.set(Math.max(0.001, e3), 0.2 + 0.8 * e3, 1); if (k3 >= 1) pl.onBeforeRender = function () {}; }; }
        }
        if (g.p50) {
          // the P10-P90 band (80% of the futures land inside it)
          var a = g.p90, b = g.p10, n = Math.min(a.length, b.length);
          if (n > 1) {
            var pos = new Float32Array((n + 1) * 6), al = new Float32Array((n + 1) * 2), idx = [];
            var c0 = V(corePt);
            pos.set([c0[0], c0[1], -0.1, c0[0], c0[1], -0.1], 0); al.set([0.05, 0.05], 0);
            for (var i2 = 0; i2 < n; i2++) {
              var A = V(a[i2], -0.1), B = V(b[i2], -0.1);
              pos.set([A[0], A[1], A[2], B[0], B[1], B[2]], (i2 + 1) * 6); al.set([0.32, 0.32], (i2 + 1) * 2);
              idx.push(i2 * 2, i2 * 2 + 1, i2 * 2 + 2, i2 * 2 + 1, i2 * 2 + 3, i2 * 2 + 2);
            }
            var bg = new T.BufferGeometry(); bg.setAttribute('position', new T.BufferAttribute(pos, 3)); bg.setAttribute('a', new T.BufferAttribute(al, 1)); bg.setIndex(idx);
            var bm = new T.ShaderMaterial({
              uniforms: { uC: { value: h.color('violet') }, uT: { value: 0 } },
              vertexShader: 'attribute float a; varying float vA; varying vec2 vP; void main(){ vA = a; vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
              fragmentShader: 'uniform vec3 uC; uniform float uT; varying float vA; varying vec2 vP; void main(){ float s = 0.75 + 0.25 * sin(vP.x * 9.0 - uT * 2.0); gl_FragColor = vec4(uC * s, vA * s); }',
              transparent: true, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide
            });
            var band = new T.Mesh(bg, bm); band.frustumCulled = false; band.userData.band = bm; fan.add(band);
          }
          [['p10', 'violet', 0.03, 0.9], ['p90', 'mint', 0.03, 0.9], ['p50', 'gold', 0.055, 1]].forEach(function (q, k) {
            var pts2 = [V(corePt)].concat(g[q[0]].map(function (x) { return V(x); }));
            var r2 = h.ribbon(pts2, { width: q[2], color: q[1], opacity: q[3] });
            fan.add(r2); if (reveal) r2.reveal(900 + k * 150);
            for (var m2 = 0; m2 < (q[0] === 'p50' ? 3 : 2); m2++) pulses.push({ pts: pts2, t: m2 / 3 + k * 0.1, sp: 0.18 + k * 0.03, s: addPulse(q[1], q[0] === 'p50' ? 0.32 : 0.22) });
          });
        }
        pulsePoints();
        return ms;
      }
      // light pulses: ONE Points object for all of them (brightness = colour, additive)
      var pulseObj = null, pulseMap = h.glowSprite('gold', 1).material.map;
      function addPulse(color) { return h.color(color); }
      function pulsePoints() {
        if (!pulses.length) { pulseObj = null; return; }
        var pg2 = new T.BufferGeometry(); pg2.setAttribute('position', new T.BufferAttribute(new Float32Array(pulses.length * 3), 3)); pg2.setAttribute('color', new T.BufferAttribute(new Float32Array(pulses.length * 3), 3));
        pulseObj = new T.Points(pg2, new T.PointsMaterial({ map: pulseMap, size: 0.26, vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }));
        pulseObj.frustumCulled = false; fan.add(pulseObj);
      }
      function along(pts, t) {
        var n = pts.length - 1, f = Math.max(0, Math.min(0.9999, t)) * n, i = Math.floor(f), k = f - i, A = pts[i], B = pts[i + 1];
        return [A[0] + (B[0] - A[0]) * k, A[1] + (B[1] - A[1]) * k, A[2] + (B[2] - A[2]) * k];
      }
      function place() { core.position.set(wx(L.cx), wy(L.cy), 0); }
      S.build = function (v, g, reveal) { place(); var ms = build(v, g, reveal); c.invalidate(ms + 200); return ms; };
      S.spinUp = function () { S.spin = 7; S.spinT = 0; c.invalidate(1800); if (plasma && plasma.set) { plasma.set({ turbulence: 1, pulse: 1 }); setTimeout(function () { if (plasma) plasma.set({ turbulence: 0.35, pulse: 0.3 }); }, 1600); } try { h.burst(core, { at: [0, 0, 0], color: 'gold', count: 70, speed: 1.4, life: 1.1, size: 0.1 }); } catch (e) { /* engine without burst */ } };
      S.aspect = Math.max(0.3, (stage.clientWidth || 390) / (stage.clientHeight || 380)); place();
      if (S.want) { S.build(S.want.v, S.want.g, true); S.want = null; }
      var flick = 0;
      return {
        update: function (dt, t) {
          dt = Math.min(0.05, dt || 0.016);
          if (S.spin > 1) { S.spinT += dt; S.spin = 1 + 6 * Math.max(0, 1 - S.spinT / 1.6); }
          var sp = S.spin;
          core.rotation.y += dt * 0.35 * sp; cage.rotation.x += dt * 0.25 * sp; cage.rotation.y -= dt * 0.4 * sp;
          rings.forEach(function (r) { r.rotation.z += dt * r.userData.s * sp; });
          var br = 1 + Math.sin(t * 2.1) * 0.06 + (sp - 1) * 0.08;
          shell.scale.setScalar(br); halo.scale.setScalar(2.1 * br + (sp - 1) * 0.15); hot.material.opacity = 0.55 + Math.sin(t * 3.3) * 0.2 + (sp - 1) * 0.06;
          shim.forEach(function (o) {
            o.t += dt * 0.35 * (0.6 + sp * 0.4); if (o.t > 1) o.t -= 1;
            o.s.position.set(Math.sin(o.t * 9 + t) * 0.08, 0.15 + o.t * 0.9, 0.05); o.s.material.opacity = Math.sin(o.t * Math.PI) * 0.45;
            o.s.scale.setScalar(0.35 + o.t * 0.5);
          });
          // rack lights: a running wave of compute, sharper while spinning up
          flick += dt;
          if (flick > 0.07) {
            flick = 0;
            var ca = lgeo.attributes.color.array;
            for (var i3 = 0; i3 < N; i3++) {
              heat[i3] = heat[i3] * 0.9 + (Math.random() < 0.006 * sp ? 1 : 0);
              var col = Math.floor(i3 / (ROWS * PER)), row = Math.floor(i3 / PER) % ROWS;
              var wv = Math.pow(0.5 + 0.5 * Math.sin(t * 1.4 - col * 0.55 + row * 0.12), 6), hh = Math.min(1, heat[i3] + wv * 0.55);
              tmp.copy(base[0]).multiplyScalar(0.55).lerp(base[kind[i3] === 1 ? 1 : kind[i3]], hh);
              ca[i3 * 3] = tmp.r; ca[i3 * 3 + 1] = tmp.g; ca[i3 * 3 + 2] = tmp.b;
            }
            lgeo.attributes.color.needsUpdate = true;
          }
          racks.rotation.y = Math.sin(t * 0.07) * 0.06; racks.position.x = wx(L.cx) * 0.3;
          // streams into the core
          var cp = core.position;
          for (var j2 = 0; j2 < NS; j2++) {
            sk[j2] += dt * sv[j2] * (0.7 + sp * 0.3);
            if (sk[j2] >= 1) spawn(j2);
            var e = sk[j2] * sk[j2];
            spos[j2 * 3] = sfrom[j2 * 3] + (cp.x - sfrom[j2 * 3]) * e; spos[j2 * 3 + 1] = sfrom[j2 * 3 + 1] + (cp.y - sfrom[j2 * 3 + 1]) * e;
            spos[j2 * 3 + 2] = sfrom[j2 * 3 + 2] + (cp.z - sfrom[j2 * 3 + 2]) * e;
          }
          sgeo.attributes.position.needsUpdate = true;
          // light pulses running out along the real paths
          if (pulseObj) {
            var pa = pulseObj.geometry.attributes.position.array, pc = pulseObj.geometry.attributes.color.array;
            pulses.forEach(function (p, i4) { p.t += dt * p.sp; if (p.t > 1) p.t -= 1; var q2 = along(p.pts, p.t), b4 = Math.sin(p.t * Math.PI);
              pa[i4 * 3] = q2[0]; pa[i4 * 3 + 1] = q2[1]; pa[i4 * 3 + 2] = q2[2] + 0.01; pc[i4 * 3] = p.s.r * b4; pc[i4 * 3 + 1] = p.s.g * b4; pc[i4 * 3 + 2] = p.s.b * b4; });
            pulseObj.geometry.attributes.position.needsUpdate = true; pulseObj.geometry.attributes.color.needsUpdate = true;
          }
          fan.children.forEach(function (o) { if (o.userData.band) o.userData.band.uniforms.uT.value = t; });
        },
        resize: function (wd, ht) { S.aspect = Math.max(0.3, wd / (ht || 1)); if (api.cur) S.build(api.cur.v, api.cur.g, false); },
        dispose: function () { clearFan(); }
      };
    }, { host: stage, poster: function () { return function () {}; }, fx: { bloom: 0.9, threshold: 0.55 } });
    S.view = view;
    return S;
  }

  /* ---------- numbers that decode in (scramble -> value, 300 ms) ---------- */
  function decode(node, text, on) {
    var D7 = w.NQX.design && w.NQX.design.decode;
    if (!on || low() || !/\d/.test(text)) { node.textContent = text; return; }
    if (typeof D7 === 'function') { D7(node, text); return; }
    var t0 = 0, glyph = '\u2591\u2592\u2593\u2588\u2596\u2597\u2598\u259d\u2590\u258c';   // block glyphs only: no frame shows a believable wrong $
    function step(ts) {
      if (!t0) t0 = ts;
      var k = Math.min(1, (ts - t0) / 300), keep = Math.floor(text.length * k), s = '';
      for (var i = 0; i < text.length; i++) { var ch = text.charAt(i); s += i < keep || !/\d/.test(ch) ? ch : glyph.charAt((Math.random() * glyph.length) | 0); }
      node.textContent = k < 1 ? s : text;
      if (k < 1) w.requestAnimationFrame(step);
    }
    w.requestAnimationFrame(step);
  }

  /* summary(ctx) -> Promise<{sims, passOdds 0-1|null, medianDays|null, asOf 'YYYY-MM-DD'|null}> for Command's Core tile (real files, null when unknown):
     the main eval account's run (Builder 50K), else the LIT study; sims = every future in core.json */
  function getDoc(ctx) {
    ctx = ctx || {};
    var src = ctx.src || ((ctx.base || new URL('.', HERE).href).replace(/\/?$/, '/') + 'core.json');
    if (ctx.feed && typeof ctx.feed.json === 'function') { try { var p = ctx.feed.json(src); if (p && p.then) return p; } catch (e) { /* fall through */ } }
    if (!MEMO[src]) MEMO[src] = fetch(src).then(function (r) { if (!r.ok) throw new Error('core.json ' + r.status); return r.json(); });
    return MEMO[src];   // one request per page, shared by mount() and summary()
  }
  function summary(ctx) {
    var none = { sims: null, passOdds: null, medianDays: null, asOf: null };
    return getDoc(ctx).then(function (doc) {
      var a = (doc.accounts || []).filter(function (x) { return x.stage === 'eval' && num(x.pass_odds) != null; })[0];
      var lit = (doc.studies || []).filter(function (x) { return x.id === 'lit'; })[0];
      var po = a ? a.pass_odds : lit ? lit.pass_odds : null, md = a ? a.pass_median : lit ? lit.median_days : null;
      // every account, each with the odds that matter for its stage (eval: pass; funded: first payout), same numbers as Core's tabs
      var accts = (doc.accounts || []).filter(function (x) { return !/blitz/i.test(x.name || ''); }).map(function (x) {
        var ev = x.stage === 'eval', o = ev ? x.pass_odds : x.first_odds;
        return { name: x.name, stage: x.stage, oddsKind: ev ? 'pass' : 'first payout', odds: num(o) == null ? null : o / 100,
          medianDays: num(ev ? x.pass_median : x.first_median), asOf: x.asof || null, made: x.made || null };
      });
      return { sims: num(doc.total), passOdds: num(po) == null ? null : po / 100, medianDays: num(md), asOf: (a ? a.made : lit ? lit.made : null) || null,
        label: a ? a.name : lit ? lit.title : null, accounts: accts };
    }, function () { return none; });
  }

  /* ---------- v8: the RESEARCH DISTRICT (dash8-core) ----------
   * One glowing tower per research hub (nq/district.json from tools/core_build.py <- nq/hubs/*.json, built nightly), around the
   * compute core (the odds sims). Tower height = the hub's own out-of-sample track record (hits / tries, its score block); a hub
   * without one is a short dim tower. Labels: name + the hub's headline stat + its age. Tap = the camera flies in and the hub opens.
   * Shared engine only (NQX.gl.view); 3D off = an SVG poster of the same district. */
  var DCAM = { pos: [0, 2.3, 8.4], look: [0, -0.35, -1.6], fov: 35 };
  var DSLOT = [[-1.75, -0.35], [-1.6, -2.3], [-1.0, -3.9], [0, -4.6], [1.0, -3.9], [1.6, -2.3], [1.75, -0.35]];
  var DCODE = { dayplan: 'DAY', news: 'NEWS', liquidity: 'LIQ', intermarket: 'XMKT', orderflow: 'FLOW', edge: 'EDGE', twins: 'TWIN' };   // x, z on the ground
  var GROUND = -1.25, CORE_AT = [0, -0.45, -1.2];
  function v3sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function v3dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function v3cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
  function v3norm(a) { var l = Math.sqrt(v3dot(a, a)) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
  /* the same pinhole the 3D camera uses: world point -> stage fractions (labels + poster line up with the 3D) */
  function dproj(p, aspect, cam) {
    cam = cam || DCAM;
    var f = v3norm(v3sub(cam.look, cam.pos)), r = v3norm(v3cross(f, [0, 1, 0])), u = v3cross(r, f), d = v3sub(p, cam.pos);
    var z = v3dot(d, f), t = Math.tan(cam.fov * Math.PI / 360);
    return { fx: 0.5 + v3dot(d, r) / (z * t * aspect) / 2, fy: 0.5 - v3dot(d, u) / (z * t) / 2 };
  }
  function towerH(t) { var p = t.score && num(t.score.pct); return p == null ? 0.55 : 0.55 + 2.4 * p / 100; }
  function ageChip(iso, fallbackText, stale) {   // design's shared age chip (trading-day STALE colour) when the kit has it
    var D7 = w.NQX.design;
    if (D7 && typeof D7.age === 'function' && iso) { try { var c = D7.age(iso, { tradingDay: true, lag: 1 }); if (c && c.nodeType) return c; } catch (e) { /* fall back */ } }
    return el('span', 'xcore-chip' + (stale ? ' is-stale' : ''), (stale ? 'STALE \u00b7 ' : '') + fallbackText);
  }
  function isoOf(s) { var m = /(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(s || ''); return m ? m[1] + '-' + m[2] + '-' + m[3] + 'T' + (m[4] || '12') + ':' + (m[5] || '00') + ':00-05:00' : null; }
  function hubAge(s) {   // '2026-12-02T21:09 ET' / '2026-12-02T09:25:00-05:00' -> 'Dec 2 21:09' + trading days behind
    var m = /(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}))?/.exec(s || '');
    if (!m) return { txt: DASH, lag: null };
    return { txt: MON[+m[2] - 1] + ' ' + (+m[3]) + (m[4] ? ' ' + m[4] + ':' + m[5] : ''), lag: tdBehind(m[1] + '-' + m[2] + '-' + m[3]) };
  }

  function districtGl(stage, D) {
    var G = w.NQX.gl;
    if (!G || typeof G.view !== 'function') return null;
    var box = el('div', 'xcd-gl'); stage.insertBefore(box, stage.firstChild);
    var S = { aspect: 1, fly: null, home: true };
    var view = G.view(box, function (c) {
      var T = c.THREE, h = c.h, scene = c.scene, cam = c.camera;
      var camPos = DCAM.pos.slice(), camLook = DCAM.look.slice();
      function aim() { cam.position.set(camPos[0], camPos[1], camPos[2]); cam.lookAt(camLook[0], camLook[1], camLook[2]); }
      aim();
      var back = new T.Mesh(new T.PlaneGeometry(80, 50), new T.MeshBasicMaterial({ color: 0x07040d, depthWrite: false }));
      back.position.set(0, 0, -14); back.renderOrder = -10; scene.add(back);
      // ground: a faint violet grid that fades with distance (one LineSegments)
      var gl = [], N = 14;
      for (var i = -N; i <= N; i++) { gl.push(i * 0.5, GROUND, 2.5, i * 0.5, GROUND, -9); gl.push(-7, GROUND, 2.5 - (i + N) * 0.42, 7, GROUND, 2.5 - (i + N) * 0.42); }
      var gg = new T.BufferGeometry(); gg.setAttribute('position', new T.BufferAttribute(new Float32Array(gl), 3));
      var grid = new T.LineSegments(gg, new T.LineBasicMaterial({ color: h.color('violetMid'), transparent: true, opacity: 0.32, depthWrite: false }));
      scene.add(grid);
      // towers: glass bodies (one InstancedMesh), bright edges (one LineSegments), beacons + rising window lights (one Points each)
      var n = D.towers.length, body = new T.InstancedMesh(new T.BoxGeometry(0.36, 1, 0.36), new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.22, blending: T.AdditiveBlending, depthWrite: false }), n);
      body.frustumCulled = false;
      var edges = [], ecol = [], dm = new T.Object3D(), tops = [], gold = h.color('gold'), vio = h.color('violet'), mint = h.color('mint'), tmpc = new T.Color();
      var ebox = new T.EdgesGeometry(new T.BoxGeometry(0.36, 1, 0.36)), ep = ebox.attributes.position.array;
      D.towers.forEach(function (t, k) {
        var s = DSLOT[k % DSLOT.length], ht = towerH(t), fresh = t.age.lag != null && t.age.lag <= 1, cc = t.score && num(t.score.pct) != null ? (t.score.pct >= 60 ? gold : vio) : vio;
        dm.position.set(s[0], GROUND + ht / 2, s[1]); dm.scale.set(1, ht, 1); dm.updateMatrix(); body.setMatrixAt(k, dm.matrix);
        tmpc.copy(cc).multiplyScalar(fresh ? 1 : 0.45); body.setColorAt(k, tmpc);
        for (var q = 0; q < ep.length; q += 3) { edges.push(s[0] + ep[q], GROUND + ht / 2 + ep[q + 1] * ht, s[1] + ep[q + 2]); ecol.push(tmpc.r, tmpc.g, tmpc.b); }
        tops.push({ p: [s[0], GROUND + ht + 0.12, s[1]], c: fresh ? (t.score && t.score.pct >= 60 ? gold : mint) : vio, ht: ht, base: [s[0], GROUND, s[1]], fresh: fresh });
      });
      scene.add(body);
      var eg = new T.BufferGeometry(); eg.setAttribute('position', new T.BufferAttribute(new Float32Array(edges), 3)); eg.setAttribute('color', new T.BufferAttribute(new Float32Array(ecol), 3));
      var edgeObj = new T.LineSegments(eg, new T.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }));
      edgeObj.frustumCulled = false; scene.add(edgeObj);
      var map = h.glowSprite('violet', 1).material.map;
      // beacons (tower tops) + window lights climbing each tower (the hub "computing"); fresh hubs climb, stale ones idle
      var NW = 6, pts = new Float32Array((n + n * NW + 120) * 3), pcol = new Float32Array(pts.length), wl = [];
      var pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(pts, 3)); pg.setAttribute('color', new T.BufferAttribute(pcol, 3));
      var lights = new T.Points(pg, new T.PointsMaterial({ map: map, size: 0.2, vertexColors: true, transparent: true, blending: T.AdditiveBlending, depthWrite: false }));
      lights.frustumCulled = false; scene.add(lights);
      for (var a = 0; a < n * NW; a++) wl.push({ k: a % n, t: Math.random() });
      // data trails: particles flowing from each tower's base to the core (the hubs feed the brain), 120 total
      var trail = []; for (var b = 0; b < 120; b++) trail.push({ k: b % n, t: Math.random(), sp: 0.15 + Math.random() * 0.25 });
      // the core: the engine's plasma reactor when there (else a glow), floating between the towers = the odds sims
      var core = new T.Group(); core.position.set(CORE_AT[0], CORE_AT[1], CORE_AT[2]); scene.add(core);
      if (typeof h.plasmaCore === 'function') { try { var pl = h.plasmaCore({ radius: 0.36, color: 'violet', color2: '#f6f1ff', turbulence: 0.4, pulse: 0.3 }); core.add(pl); } catch (e) { core.add(h.glowSprite('violet', 1.4)); } }
      else { core.add(new T.Mesh(new T.IcosahedronGeometry(0.3, 2), h.glowMat('violet', { power: 1.8, intensity: 1.8 }))); core.add(h.glowSprite('gold', 0.8)); }
      var ring = new T.Mesh(new T.TorusGeometry(0.62, 0.008, 6, 96), new T.MeshBasicMaterial({ color: h.color('gold'), transparent: true, opacity: 0.7, blending: T.AdditiveBlending, depthWrite: false }));
      ring.rotation.x = 1.25; core.add(ring);
      // gl v8 GPU particles when the engine has them: a gentle compute flow off the core ring, a burst when a hub opens
      var em = null;
      if (typeof h.emitter === 'function') {
        try { em = h.emitter({ preset: 'liquidity', shape: 'ring', at: CORE_AT, radius: 0.6, rate: (w.NQX.gl.tier === 'low' || low()) ? 0 : 14 }); scene.add(em); } catch (e) { em = null; }
      }
      S.flyTo = function (k) {   // k = tower index, -1 = the core, null = home
        var from = { p: camPos.slice(), l: camLook.slice() }, to;
        if (k == null) to = { p: DCAM.pos.slice(), l: DCAM.look.slice() };
        else { var tp = k < 0 ? CORE_AT : [tops[k].base[0], GROUND + tops[k].ht * 0.6, tops[k].base[2]]; to = { p: [tp[0] * 0.75, tp[1] + 0.55, tp[2] + 3.1], l: tp }; }
        S.fly = { from: from, to: to, t0: 0, ms: low() ? 1 : 650 }; S.home = k == null; c.invalidate(800);
        if (em && k != null && k >= 0 && !low()) { try { c.invalidate(em.burst(90, { color: tops[k].fresh ? 'gold' : 'violet', at: tops[k].p })); } catch (e) { /* old engine */ } }
      };
      S.aspect = Math.max(0.3, (stage.clientWidth || 358) / (stage.clientHeight || 440));
      return {
        update: function (dt, t) {
          dt = Math.min(0.05, dt || 0.016);
          if (S.fly) {
            var fl = S.fly; if (!fl.t0) fl.t0 = t;
            var k2 = Math.min(1, (t - fl.t0) * 1000 / fl.ms), e = k2 < 0.5 ? 4 * k2 * k2 * k2 : 1 - Math.pow(-2 * k2 + 2, 3) / 2;
            for (var j = 0; j < 3; j++) { camPos[j] = fl.from.p[j] + (fl.to.p[j] - fl.from.p[j]) * e; camLook[j] = fl.from.l[j] + (fl.to.l[j] - fl.from.l[j]) * e; }
            cam.fov = DCAM.fov + Math.sin(k2 * Math.PI) * 6; cam.updateProjectionMatrix();   // a small FOV kick mid-flight
            aim(); if (k2 >= 1) S.fly = null;
          } else if (S.home) {   // slow drift around home
            camPos[0] = DCAM.pos[0] + Math.sin(t * 0.12) * 0.35; camPos[1] = DCAM.pos[1] + Math.sin(t * 0.09) * 0.08; aim();
          }
          ring.rotation.z += dt * 0.6;
          var o = 0;
          tops.forEach(function (tp) { var pu = tp.fresh ? 0.75 + 0.25 * Math.sin(t * 2.4 + tp.p[0]) : 0.35; pts.set(tp.p, o * 3); pcol.set([tp.c.r * pu, tp.c.g * pu, tp.c.b * pu], o * 3); o++; });
          wl.forEach(function (x) {
            var tp = tops[x.k]; if (tp.fresh) { x.t += dt * 0.22; if (x.t > 1) x.t -= 1; }
            pts.set([tp.base[0], GROUND + tp.ht * x.t, tp.base[2] + 0.185], o * 3);
            var br = (tp.fresh ? 0.9 : 0.25) * Math.sin(x.t * Math.PI); pcol.set([tp.c.r * br, tp.c.g * br, tp.c.b * br], o * 3); o++;
          });
          trail.forEach(function (x) {
            var tp = tops[x.k]; x.t += dt * x.sp * (tp.fresh ? 1 : 0.35); if (x.t > 1) x.t -= 1;
            var e2 = x.t, sx = tp.base[0], sz = tp.base[2], arc = Math.sin(e2 * Math.PI) * 0.5;
            pts.set([sx + (CORE_AT[0] - sx) * e2, GROUND + 0.05 + (CORE_AT[1] - GROUND) * e2 + arc, sz + (CORE_AT[2] - sz) * e2], o * 3);
            var br2 = 0.55 * Math.sin(e2 * Math.PI); pcol.set([0.85 * br2, 0.8 * br2, 1 * br2], o * 3); o++;
          });
          pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
        },
        resize: function (wd, ht) { S.aspect = Math.max(0.3, wd / (ht || 1)); }
      };
    }, { host: stage, poster: function () { return function () {}; }, fx: { bloom: 0.9, threshold: 0.5 } });
    S.view = view;
    return S;
  }

  function districtPoster(host, D, aspect) {
    host.textContent = '';
    var s = svgEl('svg', { viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true', class: 'xcd-poster__svg' });
    host.appendChild(s);
    D.towers.forEach(function (t, k) {
      var sl = DSLOT[k % DSLOT.length], ht = towerH(t), b = dproj([sl[0], GROUND, sl[1]], aspect), tp = dproj([sl[0], GROUND + ht, sl[1]], aspect);
      var wd = Math.abs(dproj([sl[0] + 0.18, GROUND, sl[1]], aspect).fx - b.fx) * 100;
      var hot = t.age.lag != null && t.age.lag <= 1;
      s.appendChild(svgEl('rect', { x: (b.fx * 100 - wd).toFixed(2), y: (tp.fy * 100).toFixed(2), width: (wd * 2).toFixed(2), height: ((b.fy - tp.fy) * 100).toFixed(2),
        class: 'xcd-pt' + (hot ? '' : ' is-stale') + (t.score && t.score.pct >= 60 ? ' is-gold' : '') }));
      s.appendChild(svgEl('line', { x1: (b.fx * 100).toFixed(2), y1: (b.fy * 100).toFixed(2), x2: (dproj(CORE_AT, aspect).fx * 100).toFixed(2), y2: (dproj(CORE_AT, aspect).fy * 100).toFixed(2), class: 'xcd-pl' }));
    });
  }

  function mountDistrict(host, ctx, opts) {
    var api = { D: null };
    var head = el('header', 'xcore-head');
    head.appendChild(el('div', 'xcore-kick', 'CORE · RESEARCH DISTRICT'));
    var title = el('h2', 'xcore-title'); var tn = el('span', 'xcore-num', DASH); title.appendChild(tn); title.appendChild(d.createTextNode(' research hubs live'));
    var sub = el('p', 'xcore-sub', 'Tower height = each hub’s own out-of-sample hit rate (gold = 60%+, violet = below, dim = stale). Tap a tower to fly in.');
    head.appendChild(title); head.appendChild(sub);
    var stage = el('div', 'xcd-stage'), post = el('div', 'xcd-poster'), labels = el('div', 'xcd-labels');
    var scoreChip = el('div', 'xcd-score');
    stage.appendChild(post); stage.appendChild(labels); stage.appendChild(scoreChip);
    var list = el('div', 'xcd-list'), sheet = el('section', 'xcd-sheet', null, { 'aria-live': 'polite' }); sheet.hidden = true;
    [head, stage, sheet, list].forEach(function (x) { host.appendChild(x); });
    var DZ = w.NQX.design;
    if (DZ && typeof DZ.holo === 'function') { try { DZ.holo(stage, { z: 3, live: true }); } catch (e) { /* v6 kit */ } }
    if (DZ && typeof DZ.parallax === 'function') { try { DZ.parallax(stage, 0.04); } catch (e) { /* v6 kit */ } }   // design's shared scroll/tilt depth (off under reduced motion)
    var gl = null, sel = null;
    function aspect() { return Math.max(0.3, (stage.clientWidth || 358) / (stage.clientHeight || 440)); }
    function open(k) {
      var D = api.D; if (!D) return;
      if (k === -1) { if (gl && gl.flyTo) gl.flyTo(-1); stage.classList.add('is-flying'); setTimeout(function () { if (gl && gl.flyTo) gl.flyTo(null); stage.classList.remove('is-flying'); if (opts.onOdds) opts.onOdds(); }, low() ? 0 : 700); return; }
      var t = D.towers[k]; if (!t) return;
      sel = k; stage.classList.add('is-flying');
      if (gl && gl.flyTo) gl.flyTo(k);
      [].forEach.call(list.children, function (b, i) { b.classList.toggle('is-on', i === k); });
      sheet.textContent = ''; sheet.hidden = false;
      var top = el('div', 'xcd-sheet__top');
      top.appendChild(el('span', 'xcore-kick', t.name.toUpperCase()));
      top.appendChild(ageChip(isoOf(t.asof), t.age.txt, t.age.lag > 1));
      var x = el('button', 'xcd-close', 'Back to the district', { type: 'button' });
      x.addEventListener('click', function () { sel = null; sheet.hidden = true; stage.classList.remove('is-flying'); if (gl && gl.flyTo) gl.flyTo(null); [].forEach.call(list.children, function (b) { b.classList.remove('is-on'); }); });
      sheet.appendChild(top); sheet.appendChild(el('h3', 'xcd-sheet__t', t.title || t.name)); sheet.appendChild(el('p', 'xcd-sheet__h', t.headline || DASH));
      (t.rows || []).forEach(function (r) { var row = el('div', 'xcd-row'); row.appendChild(el('span', 'xcd-row__k', r.k)); var vv = el('b', 'xcd-row__v'); decode(vv, String(r.v == null ? DASH : r.v), true); row.appendChild(vv); if (r.why) row.appendChild(el('span', 'xcd-row__w', r.why)); sheet.appendChild(row); });
      if (t.score) sheet.appendChild(el('p', 'xcd-sheet__s', 'Track record: ' + (num(t.score.hits) == null ? DASH : fmtInt(t.score.hits)) + ' of ' + fmtInt(t.score.tries) + ' right (' + pct(t.score.pct) + '). ' + (t.score.what || '')));
      sheet.appendChild(el('p', 'xcore-foot', 'Source: nq/hubs/' + t.id + '.json (built ' + t.age.txt + '). Research, paper only; not a trade signal.'));
      sheet.appendChild(x);
      if (DZ && typeof DZ.holo === 'function' && !sheet._xholo) { try { DZ.holo(sheet, { z: 2 }); } catch (e) { /* v6 kit */ } }
      if (sheet.scrollIntoView && !low()) setTimeout(function () { try { sheet.scrollIntoView({ behavior: 'smooth', block: 'nearest' }); } catch (e) { /* old */ } }, 650);
    }
    function render(D) {
      api.D = D;
      D.towers.forEach(function (t) { t.age = hubAge(t.asof); });
      decode(tn, String(D.towers.length), true);
      scoreChip.textContent = D.scores && num(D.scores.right) != null && num(D.scores.calls) != null ? 'Grade ' + day(D.scores.day) + ' \u00b7 ' + D.scores.right + ' of ' + D.scores.calls + ' right' : '';
      var asp = aspect();
      districtPoster(post, D, asp);
      labels.textContent = ''; list.textContent = '';
      D.towers.forEach(function (t, k) {
        var sl = DSLOT[k % DSLOT.length], p = dproj([sl[0], GROUND + towerH(t) + 0.28, sl[1]], asp), b = dproj([sl[0], GROUND, sl[1]], asp);
        // on the tower: a short code + the tower's own height meaning (its hit rate); the full stat is in the list below
        var lb = el('button', 'xcd-tag', null, { type: 'button', 'aria-label': t.name + ': ' + (t.stat ? t.stat.v : DASH) + (t.score ? ', hit rate ' + pct(t.score.pct) : '') });
        lb.style.left = (p.fx * 100) + '%'; lb.style.top = 'calc(' + (p.fy * 100) + '% - 30px)'; lb.style.height = Math.max(44, 30 + (b.fy - p.fy) * (stage.clientHeight || 440)) + 'px';
        lb.appendChild(el('span', 'xcd-tag__n', DCODE[t.id] || t.name)); lb.appendChild(el('b', 'xcd-tag__v', t.score ? pct(t.score.pct).replace('.0%', '%') : DASH));
        lb.addEventListener('click', function () { open(k); }); labels.appendChild(lb);
      });
      // the list: its own tasks after a paint, 4 rows per slice (motion: no task over 120 ms at 4x CPU)
      var rowsTodo = D.towers.map(function (t, k) { return [t, k]; });
      function listSlice() {
        rowsTodo.splice(0, 4).forEach(function (tk) { var t = tk[0], k = tk[1];
        var row = el('button', 'xcd-item' + (t.age.lag > 1 ? ' is-stale' : ''), null, { type: 'button' });
        row.appendChild(el('span', 'xcd-item__n', t.name));
        var v = el('b', 'xcd-item__v'); decode(v, t.stat ? t.stat.v : DASH, true); row.appendChild(v);
        row.appendChild(el('span', 'xcd-item__k', t.stat ? t.stat.k : ''));
        row.appendChild(el('span', 'xcd-item__s', (t.score ? 'hit rate ' + pct(t.score.pct) + ' of ' + fmtInt(t.score.tries) : 'no track record yet') + ' · ' + (t.age.lag > 1 ? 'STALE ' : '') + t.age.txt));
        row.addEventListener('click', function () { open(k); });
        if (DZ && typeof DZ.holo === 'function') { try { DZ.holo(row, { z: 1 }); } catch (e) { /* v6 kit */ } }
        list.appendChild(row);
        });
        if (rowsTodo.length) later(listSlice);
      }
      later(listSlice);
      if (D.odds) {
        var cp = dproj(CORE_AT, asp), ob = el('button', 'xcd-tag xcd-tag--core', null, { type: 'button', 'aria-label': 'Odds sims: ' + (D.odds.stat ? D.odds.stat.v : DASH) });
        ob.style.left = (cp.fx * 100) + '%'; ob.style.top = (cp.fy * 100 + 7) + '%';
        ob.appendChild(el('span', 'xcd-tag__n', 'Odds sims')); ob.appendChild(el('b', 'xcd-tag__v', D.odds.stat ? D.odds.stat.v : DASH));
        ob.addEventListener('click', function () { open(-1); }); labels.appendChild(ob);
      }
      idle(function () { if (!gl && w.NQX.gl) { try { gl = districtGl(stage, D); } catch (e) { gl = null; } } });
    }
    function idle(fn) { if (w.requestIdleCallback) w.requestIdleCallback(fn, { timeout: 900 }); else setTimeout(fn, 60); }
    function later(fn) { (w.requestAnimationFrame || setTimeout)(function () { setTimeout(fn, 0); }); }
    var src = ctx.base.replace(/\/?$/, '/') + 'district.json';
    var p = ctx.feed && typeof ctx.feed.json === 'function' ? ctx.feed.json(src) : null;
    if (!p || typeof p.then !== 'function') p = fetch(src).then(function (r) { if (!r.ok) throw new Error('district ' + r.status); return r.json(); });
    p.then(function (D) {
      if (!D || !D.towers || !D.towers.length) throw new Error('empty');
      D.towers = D.towers.filter(function (t) { return !/blitz/i.test(t.id + t.name); });
      (w.requestAnimationFrame || setTimeout)(function () { setTimeout(function () { render(D); }, 0); });
    }).catch(function () { host.classList.add('is-empty'); sub.textContent = 'The research hubs file did not load: nothing shown (never stand-ins).'; });
    api.open = open;
    return api;
  }

  /* ---------- mount ---------- */
  function mount(root, ctx) {
    ctx = ctx || {};
    var base = ctx.base || new URL('.', HERE).href;
    var src = ctx.src || (base.replace(/\/?$/, '/') + 'core.json');
    root.classList.add('xcore', 'x-root');
    root.textContent = '';
    var api = { cur: null, doc: null, views: [], key: null };
    var head = el('header', 'xcore-head');
    var kick = el('div', 'xcore-kick', 'CORE · SUPERCOMPUTER · ODDS SIMS');
    var title = el('h2', 'xcore-title'); var tN = el('span', 'xcore-num', DASH); title.appendChild(tN); title.appendChild(d.createTextNode(' futures simulated'));
    var sub = el('p', 'xcore-sub', 'Every number is from a run we really did, with its date.');
    head.appendChild(kick); head.appendChild(title); head.appendChild(sub);
    if (ctx.demo || /[?&]demo=1\b/.test(location.search)) head.appendChild(el('span', 'xcore-real', 'REAL RUNS \u00b7 no demo data for Core'));   // QA: demo mode still shows the real runs, said plainly
    var tabs = el('div', 'xcore-tabs', null, { role: 'tablist', 'aria-label': 'Simulation' });
    var stage = el('div', 'xcore-stage');
    var post = el('div', 'xcore-poster'); var orb = el('div', 'xcore-orb', null, { 'aria-hidden': 'true' });
    var hud = el('div', 'xcore-hud');
    var runline = el('div', 'xcore-run');
    var heads = el('div', 'xcore-heads');
    hud.appendChild(runline); hud.appendChild(heads);
    var ends = el('div', 'xcore-ends', null, { 'aria-hidden': 'true' });
    var axis = el('div', 'xcore-axis', null, { 'aria-hidden': 'true' });
    var corner = ['tl', 'tr', 'bl', 'br'].map(function (k) { return el('i', 'xcore-br xcore-br--' + k); });
    stage.appendChild(post); stage.appendChild(orb); stage.appendChild(ends); stage.appendChild(axis); stage.appendChild(hud);
    corner.forEach(function (c) { stage.appendChild(c); });
    var what = el('p', 'xcore-what');
    var grid = el('div', 'xcore-grid');
    var foot = el('p', 'xcore-foot');
    // v8: the research district first, then the supercomputer's simulations (the district's core tower scrolls here)
    var distHost = el('div', 'xcd'), sims = el('div', 'xcore-sims');
    root.appendChild(distHost); root.appendChild(sims);
    [head, tabs, stage, what, grid, foot].forEach(function (n) { sims.appendChild(n); });
    try { api.district = mountDistrict(distHost, { base: base, feed: ctx.feed }, { onOdds: function () { try { sims.scrollIntoView({ behavior: low() ? 'auto' : 'smooth', block: 'start' }); } catch (e) { /* old */ } } }); } catch (e) { distHost.textContent = ''; }
    var DZ = w.NQX.design;
    if (DZ && typeof DZ.holo === 'function') { try { DZ.holo(stage, { z: 3 }); root.classList.add('xcore--v7'); } catch (e) { /* v6 kit */ } }   // design: 1 live edge per screen = the district
    stage.style.setProperty('--cx', (L.cx * 100) + '%'); stage.style.setProperty('--cy', (L.cy * 100) + '%');

    var gl = null;
    function ensureGl() {
      if (gl || !w.NQX.gl) return;
      try { gl = scene3d(stage, api); } catch (e) { gl = null; if (w.console) console.warn('core: 3D off', e); }
    }

    // motion: no task over 120 ms -> work is staged: frame A (poster, chips, labels) now, B (HUD numbers, tiles, 3D fan) in the next
    // task after a paint, the 3D engine + the sample paths in idle time
    function later(fn) { (w.requestAnimationFrame || setTimeout)(function () { setTimeout(fn, 0); }); }
    function idle(fn) { if (w.requestIdleCallback) w.requestIdleCallback(fn, { timeout: 900 }); else setTimeout(fn, 60); }
    var seq = 0;
    function show(key, reveal, staged) {
      var v = api.views.filter(function (x) { return x.key === key; })[0] || api.views[0];
      if (!v) return;
      api.key = v.key;
      [].forEach.call(tabs.children, function (b) { var on = b.getAttribute('data-k') === v.key; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.classList.toggle('is-on', on); });
      var g = geom(v);
      api.cur = { v: v, g: g };
      poster(post, v, g);
      // run line: N futures, run date (age), as-of
      runline.textContent = '';
      var nn = el('span', 'xcore-chip xcore-chip--n'); decode(nn, (num(v.n) == null ? DASH : fmtInt(v.n)) + ' futures', reveal); runline.appendChild(nn);
      var old = daysOld(v.made), rc = el('span', 'xcore-chip' + (old != null && old > 7 ? ' is-old' : ''), 'run ' + day(v.made) + (old == null ? '' : old === 0 ? ' · today' : ' · ' + old + 'd ago'));
      runline.appendChild(rc);
      if (v.asof) {
        var lag = tdBehind(v.asof);   // the run starts from these balances: more than 1 trading day old = its odds are out of date
        var bc = ageChip(isoOf(v.asof), 'balances ' + day(v.asof), lag > 1);
        if (bc.className.indexOf('xcore-chip') < 0) { var wrap = el('span', 'xcore-chip xcore-chip--age', 'balances '); wrap.appendChild(bc); bc = wrap; }
        runline.appendChild(bc);
      }
      var my = ++seq;
      function partB() {
      if (my !== seq || dead) return;
      heads.textContent = '';
      v.head.forEach(function (hd) {
        var b = el('div', 'xcore-h' + (hd.hot ? ' is-hot' : '') + (hd.v === DASH ? ' is-none' : ''));
        var val = el('b', 'xcore-h__v'); decode(val, hd.v, reveal);
        b.appendChild(val); b.appendChild(el('span', 'xcore-h__k', hd.k)); if (hd.sub) b.appendChild(el('span', 'xcore-h__s', hd.sub));
        heads.appendChild(b);
      });
      grid.textContent = '';
      v.stats.forEach(function (st) {
        var c = el('div', 'xcore-stat' + (st.bad ? ' is-bad' : '') + (st.v === DASH ? ' is-none' : ''));
        c.appendChild(el('span', 'xcore-stat__k', st.k)); var b2 = el('b', 'xcore-stat__v'); decode(b2, st.v, reveal); c.appendChild(b2);
        if (st.sub) c.appendChild(el('span', 'xcore-stat__s', st.sub));
        if (DZ && typeof DZ.holo === 'function') { try { DZ.holo(c, { z: 1 }); } catch (e) { /* v6 kit */ } }
        grid.appendChild(c);
      });
      if (gl) { if (gl.build) gl.build(v, g, reveal); else gl.want = { v: v, g: g }; }
      }
      // end labels at the real fan ends
      ends.textContent = ''; axis.textContent = '';
      if (g && g.p50) {
        var lab = [['P90', g.p90, v.p90, 'mint'], ['P50', g.p50, v.p50, 'gold'], ['P10', g.p10, v.p10, 'violet']], prev = -1;
        // equal ends merge into one label ("P50–P90 +$3,000 (pass cap)")
        var merged = [];
        lab.forEach(function (q) { var val = q[2][q[2].length - 1], m = merged[merged.length - 1]; if (m && m[2][m[2].length - 1] === val) { m[0] = q[0] + '\u2013' + m[0]; m[3] = q[3]; } else merged.push(q.slice()); });
        merged.forEach(function (q) {
          var last = q[1][q[1].length - 1], val2 = q[2][q[2].length - 1]; if (!last) return;
          if (q[0].indexOf('\u2013') > 0 && num(v.cap) != null && val2 === v.cap) q[0] += ' (pass cap)';
          var y = Math.max(last.fy, prev + 0.075); prev = y;
          var t = el('span', 'xcore-end xcore-end--' + q[3]); t.style.top = (y * 100) + '%';
          t.appendChild(el('b', '', usd(val2, true))); t.appendChild(el('i', '', q[0])); ends.appendChild(t);
        });
      }
      if (g) g.lines.forEach(function (l) { var t2 = el('span', 'xcore-ln xcore-ln--' + l.l.color, l.l.label); t2.style.top = (l.fy * 100) + '%'; axis.appendChild(t2); });
      var ax = el('span', 'xcore-ax', v.ticks ? v.ticks.join(' · ') : (v.from ? day(v.from) + ' → ' + day(v.to) : v.horizon ? 'session 1 → ' + v.horizon : ''));
      axis.appendChild(ax);
      what.textContent = v.what || '';
      if (staged) later(partB); else partB();
    }

    function render(doc, fresh) {
      api.doc = doc; api.views = views(doc);
      decode(tN, num(doc.total) == null ? DASH : fmtInt(doc.total), true);
      var runs = doc.runs || [];
      sub.textContent = (runs.length ? 'Runs ' + day(runs[0]) + (runs.length > 1 ? ' \u2013 ' + day(runs[runs.length - 1]) : '') + '. ' : '') + 'Every number is from a run we really did, with its date.';
      tabs.textContent = '';
      api.views.forEach(function (v) {
        var b = el('button', 'xcore-tab', v.tab, { type: 'button', role: 'tab', 'data-k': v.key });
        b.addEventListener('click', function () { show(v.key, true); });
        tabs.appendChild(b);
      });
      foot.textContent = 'Sources: ' + (doc.sources || []).join(' · ') + ' · core.json made ' + (doc.made || DASH) + '. ' + (doc.market || '') + ' Estimates, not promises.';
      show(api.key, true, true);
      idle(function () {
        if (dead) return;
        ensureGl();
        if (gl && api.cur) { if (gl.build) gl.build(api.cur.v, api.cur.g, true); else gl.want = api.cur; }
        paths(doc);
        if (DZ && typeof DZ.scan === 'function') { try { DZ.scan(stage); } catch (e) { /* v6 kit */ } }
        spin(fresh);
      });
    }
    function spin(fresh) {
      if (fresh) { root.classList.add('is-spin'); setTimeout(function () { root.classList.remove('is-spin'); }, 1700); if (gl && gl.spinUp) gl.spinUp(); else if (gl) setTimeout(function () { if (gl.spinUp) gl.spinUp(); }, 900); }
    }

    // the runs' own sample paths: nq/payfan_paths.json, fetched lazily after the first paint; used only when it is the SAME run
    // (its build day = the account's run day), else the fan shows the percentiles alone
    function paths(doc) {
      var want = (doc.accounts || []).filter(function (a) { return a.paths_key && !a.paths; });
      if (!want.length) return;
      (function () { var u = base.replace(/\/?$/, '/') + 'payfan_paths.json', fp = ctx.feed && typeof ctx.feed.json === 'function' ? ctx.feed.json(u) : null;
        return fp && typeof fp.then === 'function' ? fp : fetch(u).then(function (r) { if (!r.ok) throw new Error('paths ' + r.status); return r.json(); }); })()
        .then(function (pd) {
          if (dead || api.doc !== doc) return;
          var day0 = String(pd.built || '').slice(0, 10), got = 0;
          want.forEach(function (a) { var p = (pd.accounts || {})[a.paths_key]; if (p && p.length && day0 === a.made) { a.paths = p.filter(function (q) { return /^[PBA]$/.test(q.r); }); got++; } });
          if (got) { api.views = views(doc); show(api.key, false); }
        })
        .catch(function () { /* the fan without its sample paths */ });
    }
    var lastFetch = 0, dead = false;
    // first load: ONE request, through the page's memoized feed (ctx.feed.json) when the frame gives one; a later refresh (tab back
    // after 10 min) asks the network again with no-store so a new run's date shows
    function load(again) {
      lastFetch = Date.now();
      var p = !again && ctx.feed && typeof ctx.feed.json === 'function' ? ctx.feed.json(src) : null;
      if ((!p || typeof p.then !== 'function') && !again) p = getDoc({ src: src });
      if (!p || typeof p.then !== 'function') p = fetch(src, { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error('core.json ' + r.status); return r.json(); });
      return p
        .then(function (doc) {
          if (dead) return;
          var seen = store(SEEN), changed = !api.doc || api.doc.made !== doc.made;
          if (!changed) return;
          later(function () { if (!dead) render(doc, seen !== doc.made); });   // its own task (a memoized feed resolves inside mount's); a new run = spin-up
          store(SEEN, doc.made || '');
        })
        .catch(function (e) {
          if (dead || api.doc) return;
          root.classList.add('is-empty');
          sub.textContent = 'The simulation file did not load: no numbers shown (never stand-ins).';   // silent "—" state (tN stays "—")
        });
    }
    function onVis() { if (d.visibilityState === 'visible' && Date.now() - lastFetch > 10 * 6e4) load(true); }
    d.addEventListener('visibilitychange', onVis);
    var ready = load();
    api.ready = ready;
    api.setView = function (k) { show(k, true); };
    api.refresh = function () { return load(true); };
    api.destroy = function () { dead = true; d.removeEventListener('visibilitychange', onVis); if (gl && gl.view && gl.view.remove) gl.view.remove(); root.textContent = ''; };
    return api;
  }

  w.NQX.core = { mount: mount, summary: summary, version: '7.1.0', _views: views };
})();
