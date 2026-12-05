/* HERO 3D (fx10 hero3d): lazy three.js hero for the NQ first screen: today's bars as candle towers + gold ribbon over a mirror floor, gold ENTRY /
   mint TARGET / red STOP planes when a trade is open. Mount: <div class="h3d" data-hero3d data-src="optional.json"></div> (data-hero3d="bg": behind the deck).
   Data (never invented): window.NQ_HERO3D {bars:[[t,o,h,l,c]],label,trade}, else NQCHART.S.model.candles, else data-src JSON {bars,session}.
   Trade: NQ_HERO3D.trade, else the first NQ_DECK.bots[].inTrade {entry,stop,target}. Events 'nq:deck' 'nq-bars' 'h3d:data' redraw.
   <40 fps over ~1 s -> CSS fallback (SVG of the same closes). ?h3d=css forces it, ?h3d=force skips the speed check. 3D Off / reduced motion: one still frame.
   Hook: window.HERO3D = { state(), zoom(0..1), fallback() }. */
(function () {
  'use strict';
  var SRC = (document.currentScript && document.currentScript.src) || location.href;
  var THREE_URL = new URL('../jarvis/three.module.min.js', SRC).href;   // the repo's vendored three r160 (same file fx-three.js uses)
  var mount = document.querySelector('[data-hero3d]');
  if (!mount || mount.__h3d) return; mount.__h3d = 1;
  var bgMode = mount.getAttribute('data-hero3d') === 'bg';
  var Q = ''; try { Q = new URLSearchParams(location.search).get('h3d') || ''; } catch (e) { /* old */ }
  var still = false; try { still = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* ok */ }
  try { if (localStorage.getItem('jfx') === 'off') still = true; } catch (e) { /* private mode */ }
  try { if (window.OLYMPUS && OLYMPUS.fx && OLYMPUS.fx() === 'off') still = true; } catch (e) { /* kit missing */ }
  var T = null, R = null, DATA = null, S = { mode: 'wait', fps: 0, zoom: 0, bars: 0, trade: false, fallback: false };
  var VIOLET = 0x9d59ee, GOLD = 0xf1c14b, MINT = 0x77db89, RED = 0xef5a6a;
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function num(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function px(v) { return v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function tradeFromDeck() {
    var D = window.NQ_DECK, b = D && D.bots; if (!b) return null;
    for (var i = 0; i < b.length; i++) {
      var t = b[i] && b[i].inTrade;
      if (t && num(t.entry) !== null && num(t.stop) !== null && num(t.target) !== null) return { side: t.side, entry: t.entry, stop: t.stop, target: t.target };
    }
    return null;
  }
  function readData() {
    var H = window.NQ_HERO3D, bars = null, label = '';
    if (H && H.bars && H.bars.length > 3) { bars = H.bars; label = H.label || 'NQ'; }
    else {
      try { var m = window.NQCHART.S.model; if (m && m.candles && m.candles.length > 3) { bars = m.candles.map(function (c) { return [c.time, c.open, c.high, c.low, c.close]; }); label = 'NQ 5m'; } } catch (e) { /* no chart yet */ }
    }
    if (!bars && DATA && DATA.fetched) { bars = DATA.fetched.bars; label = DATA.fetched.label; }
    var tr = (H && H.trade) || tradeFromDeck();
    if (tr && !(num(tr.entry) !== null && num(tr.stop) !== null && num(tr.target) !== null)) tr = null;
    return { bars: bars, label: label, trade: tr };
  }
  function fetchSrc(cb) {
    var u = mount.getAttribute('data-src'); if (!u || typeof fetch !== 'function') return cb();
    fetch(u, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (j && j.bars && j.bars.length > 3) DATA = { fetched: { bars: j.bars, label: 'NQ 5m' + (j.session ? ' · ' + j.session : '') } };
      cb();
    }, function () { cb(); });
  }
  function aggregate(bars, max) {
    var g = Math.ceil(bars.length / max), out = [];
    for (var i = 0; i < bars.length; i += g) {
      var o = bars[i][1], h = -Infinity, l = Infinity, c = o;
      for (var j = i; j < Math.min(bars.length, i + g); j++) { h = Math.max(h, bars[j][2]); l = Math.min(l, bars[j][3]); c = bars[j][4]; }
      out.push({ o: o, h: h, l: l, c: c });
    }
    return out;
  }
  function fallback(why) {
    if (S.fallback) return; S.fallback = true; S.why = why || '';
    try { if (R) { cancelAnimationFrame(R.raf); R.renderer.dispose(); if (R.canvas.parentNode) R.canvas.parentNode.removeChild(R.canvas); } } catch (e) { /* gone */ }
    R = null; mount.setAttribute('data-h3d', 'css');
    var old = mount.querySelector('.h3d-fb'); if (old) old.remove();
    if (bgMode) return;                                                   // behind the deck: the deck's own CSS stage shows
    var d = readData(), box = el('div', 'h3d-fb'), NS = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(NS, 'svg'); svg.setAttribute('viewBox', '0 0 300 120'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('aria-hidden', 'true');
    var pts = [], line = '';
    if (d.bars) {
      var a = aggregate(d.bars, 90), lo = Infinity, hi = -Infinity; a.forEach(function (c) { lo = Math.min(lo, c.l); hi = Math.max(hi, c.h); });
      pts = a.map(function (c, i) { return [i / (a.length - 1) * 300, 108 - (c.c - lo) / (hi - lo || 1) * 96]; });
    } else { for (var i = 0; i < 40; i++) pts.push([i / 39 * 300, 70 + Math.sin(i * 0.5) * 8]); }
    line = pts.map(function (p, i) { return (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('');
    var area = document.createElementNS(NS, 'path'); area.setAttribute('d', line + 'L300 120L0 120Z'); area.setAttribute('class', 'h3d-fb-area');
    var ln = document.createElementNS(NS, 'path'); ln.setAttribute('d', line); ln.setAttribute('class', 'h3d-fb-line');
    svg.appendChild(area); svg.appendChild(ln); box.appendChild(svg); mount.appendChild(box);
  }
  function boot() {
    if (Q === 'css') { fetchSrc(function () { fallback('forced'); }); return; }
    if (!(window.WebGLRenderingContext || window.WebGL2RenderingContext)) { fetchSrc(function () { fallback('nowebgl'); }); return; }
    try { var pc = document.createElement('canvas'), pg = pc.getContext('webgl2') || pc.getContext('webgl'); if (!pg) { fetchSrc(function () { fallback('nowebgl'); }); return; } var lx = pg.getExtension('WEBGL_lose_context'); if (lx) lx.loseContext(); } catch (e) { fetchSrc(function () { fallback('nowebgl'); }); return; }   // QA: WebGL blocked -> CSS fallback without three.js's console error
    var go = function () { fetchSrc(function () { import(THREE_URL).then(function (m) { T = m; try { build(); } catch (e) { fallback('build:' + (e && e.message)); } }, function () { fallback('import'); }); }); };
    if (typeof IntersectionObserver !== 'function') { go(); return; }
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); go(); } }, { rootMargin: '240px' });
    io.observe(mount);
  }
  function glowTex() {
    var c = document.createElement('canvas'); c.width = c.height = 64; var x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(.25, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, 64, 64); var t = new T.CanvasTexture(c); return t;
  }
  function ease(k) { return 1 - Math.pow(1 - k, 3); }
  function build() {
    var canvas = el('canvas', 'h3d-cv'); canvas.setAttribute('aria-hidden', 'true');
    var renderer;
    try { renderer = new T.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'high-performance' }); } catch (e) { fallback('context'); return; }
    var dpr = Math.min(window.devicePixelRatio || 1, 2); renderer.setPixelRatio(dpr); renderer.setClearColor(0x000000, 0);
    mount.insertBefore(canvas, mount.firstChild);
    var scene = new T.Scene(); scene.fog = new T.FogExp2(0x050308, 0.034);
    var camera = new T.PerspectiveCamera(38, 1.3, 0.1, 120);
    R = { renderer: renderer, canvas: canvas, scene: scene, camera: camera, raf: 0, vis: true, w: 0, h: 0 };
    scene.add(new T.AmbientLight(0x8a78b8, 1.1));
    var key = new T.DirectionalLight(0xffffff, 1.5); key.position.set(-4, 9, 8); scene.add(key);
    var pl = new T.PointLight(VIOLET, 60, 22, 1.6); pl.position.set(0, 3, 4); scene.add(pl);
    var world = new T.Group(); scene.add(world);
    var tex = glowTex();
    var dyn = new T.Group(); world.add(dyn); R.dyn = dyn;   // everything data-driven lives here (rebuilt on new data)
    var W = 11, H = 6.2; R.W = W; R.H = H;
    var grid = new T.GridHelper(40, 40, VIOLET, 0x3a1f66); grid.material.transparent = true; grid.material.opacity = .55; grid.position.y = .002; world.add(grid);
    var glass = new T.Mesh(new T.PlaneGeometry(60, 60), new T.MeshBasicMaterial({ color: 0x06030d, transparent: true, opacity: .72, depthWrite: false }));
    glass.rotation.x = -Math.PI / 2; glass.renderOrder = 2; world.add(glass);
    var horizon = new T.Mesh(new T.PlaneGeometry(W * 1.3, .05), new T.MeshBasicMaterial({ color: VIOLET, transparent: true, opacity: .8, blending: T.AdditiveBlending, depthWrite: false }));
    horizon.position.set(0, .01, -2.2); horizon.rotation.x = -Math.PI / 2; world.add(horizon);
    var N = 120, pos = new Float32Array(N * 3), seed = [];
    for (var i = 0; i < N; i++) { pos[i * 3] = (Math.random() - .5) * W * 1.4; pos[i * 3 + 1] = Math.random() * 7; pos[i * 3 + 2] = (Math.random() - .5) * 9; seed.push(Math.random() * 6.28); }
    var pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(pos, 3));
    var dust = new T.Points(pg, new T.PointsMaterial({ map: tex, size: .26, transparent: true, opacity: .8, depthWrite: false, blending: T.AdditiveBlending, color: 0xb98af5, sizeAttenuation: true }));
    world.add(dust); R.dust = dust; R.seed = seed;
    R.tex = tex; R.cam = {};
    R.zoom = 0; R.zoomT = 0; R.userTheta = 0; R.userPhi = 0; R.idleAt = 0; R.intro = still ? 1 : 0; R.t0 = performance.now(); R.frames = [];
    R.dirty = true; R.last = performance.now();
    mount.setAttribute('data-h3d', 'gl');
    if (!bgMode) hud();
    populate();
    resize();
    bind();
    start();
    window.addEventListener('resize', resize);
    canvas.addEventListener('webglcontextlost', function (e) { e.preventDefault(); fallback('lost'); });
  }
  function disposeGroup(g) {
    for (var i = g.children.length - 1; i >= 0; i--) {
      var c = g.children[i]; g.remove(c);
      c.traverse(function (o) { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    }
  }
  function populate() {
    var d = readData(), dyn = R.dyn, W = R.W, H = R.H; disposeGroup(dyn);
    var n, bars, lo, hi, label = d.label || '', i, isIdle = !d.bars;
    if (!isIdle) {
      bars = aggregate(d.bars, 120); n = bars.length; lo = Infinity; hi = -Infinity;
      bars.forEach(function (c) { lo = Math.min(lo, c.l); hi = Math.max(hi, c.h); });
      if (d.trade) { [d.trade.entry, d.trade.stop, d.trade.target].forEach(function (p) { lo = Math.min(lo, p); hi = Math.max(hi, p); }); }
      var pad = (hi - lo) * .06 || 1; lo -= pad; hi += pad;
    } else {
      n = 64; bars = []; for (i = 0; i < n; i++) { var m = 50 + Math.sin(i * .22) * 10 + Math.sin(i * .6) * 4; bars.push({ o: m - 1, c: m + 1, h: m + 3, l: m - 3 }); }
      lo = 30; hi = 80;
    }
    var yOf = function (p) { return (p - lo) / (hi - lo) * H; };
    var sx = W / n, bw = sx * .78, x0 = -W / 2 + sx / 2;
    R.n = n; R.sx = sx; R.lastX = x0 + (n - 1) * sx; R.lastY = yOf(bars[n - 1].c); R.idle = isIdle; R.bars = bars; R.yOf = yOf;
    S.bars = isIdle ? 0 : d.bars.length; S.trade = !!d.trade; S.mode = isIdle ? 'idle' : 'data';
    var box = new T.BoxGeometry(1, 1, 1);
    var mkMat = function (op, add) { return new T.MeshLambertMaterial({ color: 0xffffff, emissive: 0x2a1650, transparent: op < 1, opacity: op, blending: add ? T.AdditiveBlending : T.NormalBlending, depthWrite: !add }); };
    var body = new T.InstancedMesh(box, mkMat(1), n), wick = new T.InstancedMesh(box, mkMat(1), n), tower = new T.InstancedMesh(box, mkMat(.11, true), n);
    var up = new T.Color(MINT), dn = new T.Color(0x7d3fd0), tmp = new T.Matrix4(), q = new T.Quaternion(), p = new T.Vector3(), s = new T.Vector3();
    R.inst = { n: n, bars: bars, yOf: yOf, x0: x0, sx: sx, bw: bw, isIdle: isIdle, meshes: [body, wick, tower], tmp: tmp, q: q, p: p, s: s, body: body, wick: wick, tower: tower, };
    for (i = 0; i < n; i++) {
      var c = bars[i], col = c.c >= c.o ? up : dn;
      body.setColorAt(i, col); wick.setColorAt(i, col); tower.setColorAt(i, col);
    }
    [body, wick, tower].forEach(function (m) { m.instanceColor.needsUpdate = true; m.instanceMatrix.setUsage(T.DynamicDrawUsage); });
    setInst(1);
    dyn.add(body, wick, tower);
    var mir = new T.Group(); mir.scale.y = -1;
    var rb = new T.InstancedMesh(box, mkMat(.55), n), rw = new T.InstancedMesh(box, mkMat(.4), n);
    rb.instanceMatrix = body.instanceMatrix; rb.instanceColor = body.instanceColor; rw.instanceMatrix = wick.instanceMatrix; rw.instanceColor = wick.instanceColor;
    mir.add(rb, rw); mir.renderOrder = 1; dyn.add(mir);
    var cp = bars.map(function (c, k) { return new T.Vector3(x0 + k * sx, yOf(c.c), 0); });
    var curve = new T.CatmullRomCurve3(cp, false, 'catmullrom', .3);
    var tube = new T.Mesh(new T.TubeGeometry(curve, Math.min(n * 3, 360), .05, 6, false), new T.MeshBasicMaterial({ color: isIdle ? VIOLET : GOLD }));
    var halo = new T.Mesh(new T.TubeGeometry(curve, Math.min(n * 3, 360), .17, 6, false), new T.MeshBasicMaterial({ color: isIdle ? VIOLET : GOLD, transparent: true, opacity: .16, blending: T.AdditiveBlending, depthWrite: false }));
    var cg = new T.BufferGeometry(), cpos = [], cuv = [], cidx = [];
    var samples = curve.getPoints(Math.min(n * 2, 240));
    samples.forEach(function (v, k) { cpos.push(v.x, v.y, 0, v.x, 0, 0); cuv.push(1, 0, 0, 0); if (k) { var a = (k - 1) * 2; cidx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } });
    cg.setAttribute('position', new T.Float32BufferAttribute(cpos, 3)); cg.setAttribute('uv', new T.Float32BufferAttribute(cuv, 2)); cg.setIndex(cidx);
    var curtain = new T.Mesh(cg, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide,
      uniforms: { c1: { value: new T.Color(isIdle ? VIOLET : GOLD) }, c2: { value: new T.Color(VIOLET) } },
      vertexShader: 'varying float h; void main(){ h = uv.x; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform vec3 c1; uniform vec3 c2; varying float h; void main(){ gl_FragColor = vec4(mix(c2, c1, h), 1.0) * (h*h*.28 + .02); }' }));
    dyn.add(curtain, halo, tube); R.ribbonGrp = [tube, halo, curtain];
    var beam = new T.Mesh(new T.CylinderGeometry(.05, .22, 6, 12, 1, true), new T.MeshBasicMaterial({ color: GOLD, transparent: true, opacity: .13, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide }));
    beam.position.set(R.lastX, R.lastY + 3, 0); if (isIdle) beam.visible = false;
    var spr = new T.Sprite(new T.SpriteMaterial({ map: R.tex, color: GOLD, transparent: true, opacity: .95, blending: T.AdditiveBlending, depthWrite: false }));
    spr.position.set(R.lastX, R.lastY, .1); spr.scale.set(.9, .9, 1); if (isIdle) spr.visible = false;
    var core = new T.Mesh(new T.SphereGeometry(.08, 16, 12), new T.MeshBasicMaterial({ color: 0xfff3c4 })); core.position.copy(spr.position); if (isIdle) core.visible = false;
    dyn.add(beam, spr, core); R.spr = spr; R.core = core;
    R.planes = [];
    if (d.trade) {
      [['entry', GOLD, d.trade.entry], ['target', MINT, d.trade.target], ['stop', RED, d.trade.stop]].forEach(function (z) {
        var y = yOf(z[2]), g = new T.Group(); g.position.y = y;
        var pm = new T.Mesh(new T.PlaneGeometry(W + 1, 2.2), new T.MeshBasicMaterial({ color: z[1], transparent: true, opacity: .2, side: T.DoubleSide, depthWrite: false, blending: T.AdditiveBlending }));
        pm.rotation.x = -Math.PI / 2; g.add(pm);
        var edge = new T.Mesh(new T.BoxGeometry(W + 1, .035, .035), new T.MeshBasicMaterial({ color: z[1], transparent: true, opacity: .95 })); edge.position.z = 1.1; g.add(edge);
        var edge2 = edge.clone(); edge2.position.z = 0; g.add(edge2);
        var gl = new T.Mesh(new T.BoxGeometry(W + 1, .22, .03), new T.MeshBasicMaterial({ color: z[1], transparent: true, opacity: .14, blending: T.AdditiveBlending, depthWrite: false })); gl.position.z = 0; g.add(gl);
        dyn.add(g); R.planes.push(g);
      });
    }
    R.dirty = true;
    hudText(d, isIdle, label);
  }
  function setInst(k) {
    var I = R.inst; if (!I) return;
    for (var i = 0; i < I.n; i++) {
      var c = I.bars[i], x = I.x0 + i * I.sx, yo = I.yOf(c.o), yc = I.yOf(c.c), yh = I.yOf(c.h), yl = I.yOf(c.l);
      var kk = ease(Math.max(0, Math.min(1, k * 1.6 - (i / I.n) * .6)));
      var top = Math.max(yo, yc), bot = Math.min(yo, yc), bh = Math.max(top - bot, .05);
      I.p.set(x, (bot + bh / 2) * kk, 0); I.s.set(I.bw, bh * kk, I.bw * 1.5); I.tmp.compose(I.p, I.q, I.s); I.body.setMatrixAt(i, I.tmp);
      I.p.set(x, ((yl + yh) / 2) * kk, 0); I.s.set(I.bw * .13, Math.max(yh - yl, .05) * kk, I.bw * .13); I.tmp.compose(I.p, I.q, I.s); I.wick.setMatrixAt(i, I.tmp);
      var th = bot * kk; I.p.set(x, th / 2, 0); I.s.set(I.bw * .95, Math.max(th, .001), I.bw * 1.2); I.tmp.compose(I.p, I.q, I.s); I.tower.setMatrixAt(i, I.tmp);
    }
    I.body.instanceMatrix.needsUpdate = I.wick.instanceMatrix.needsUpdate = I.tower.instanceMatrix.needsUpdate = true;
    if (R.ribbonGrp) R.ribbonGrp.forEach(function (m) { m.scale.y = Math.max(.001, ease(k)); });
    if (R.planes) R.planes.forEach(function (g, j) { g.scale.x = Math.max(.001, ease(Math.max(0, Math.min(1, k * 1.4 - .25 - j * .12)))); });
    if (R.spr) { var v = k > .85; R.spr.visible = R.core.visible = v && !R.idle; }
  }
  var HUD = {};
  function hud() {
    var h = el('div', 'h3d-hud');
    HUD.tag = el('span', 'h3d-tag', ''); HUD.px = el('b', 'h3d-px', ''); HUD.leg = el('span', 'h3d-leg', '');
    var top = el('div', 'h3d-top'); top.appendChild(HUD.tag); top.appendChild(HUD.px);
    var bot = el('div', 'h3d-bot'); HUD.day = el('button', 'h3d-chip on', 'Full day'); HUD.now = el('button', 'h3d-chip', 'Latest candle');
    HUD.day.type = HUD.now.type = 'button'; HUD.day.setAttribute('aria-pressed', 'true'); HUD.now.setAttribute('aria-pressed', 'false');
    HUD.day.addEventListener('click', function (e) { e.stopPropagation(); setZoom(0); }); HUD.now.addEventListener('click', function (e) { e.stopPropagation(); setZoom(1); });
    HUD.hint = el('span', 'h3d-hint', 'drag to turn · pinch or double-tap to zoom');
    bot.appendChild(HUD.day); bot.appendChild(HUD.now);
    h.appendChild(top); h.appendChild(HUD.leg); h.appendChild(HUD.hint); h.appendChild(bot); mount.appendChild(h);
    setTimeout(function () { if (HUD.hint) HUD.hint.classList.add('gone'); }, 5200);
  }
  function hudText(d, idle, label) {
    if (!HUD.tag) return;
    HUD.tag.textContent = idle ? 'NQ · waiting for the PC\'s price bars' : label;
    var last = idle ? null : d.bars[d.bars.length - 1][4];
    HUD.px.textContent = last === null ? '' : px(last);
    while (HUD.leg.firstChild) HUD.leg.removeChild(HUD.leg.firstChild);
    if (d.trade) [['Entry', d.trade.entry, 'g'], ['Target', d.trade.target, 'm'], ['Stop', d.trade.stop, 'r']].forEach(function (z) {
      var s = el('span', 'h3d-lg ' + z[2]); s.appendChild(el('i')); s.appendChild(document.createTextNode(z[0] + ' ' + px(z[1]))); HUD.leg.appendChild(s);
    });
  }
  function setZoom(z) {
    R.zoomT = z ? 1 : 0; R.idleAt = performance.now();
    if (HUD.day) { HUD.day.classList.toggle('on', !z); HUD.now.classList.toggle('on', !!z); HUD.day.setAttribute('aria-pressed', String(!z)); HUD.now.setAttribute('aria-pressed', String(!!z)); }
    if (HUD.hint) HUD.hint.classList.add('gone');
    if (still) R.dirty = true;
  }
  function bind() {
    if (bgMode || still) return;
    var pts = {}, pinch0 = 0, z0 = 0, lastTap = 0, moved = 0;
    var cv = R.canvas, host = mount;
    host.addEventListener('pointerdown', function (e) {
      if (e.target.closest && e.target.closest('button')) return;
      pts[e.pointerId] = [e.clientX, e.clientY]; moved = 0; R.idleAt = performance.now();
      var k = Object.keys(pts); if (k.length === 2) { pinch0 = dist(); z0 = R.zoomT; }
      try { host.setPointerCapture(e.pointerId); } catch (x) { /* ok */ }
    });
    host.addEventListener('pointermove', function (e) {
      var p = pts[e.pointerId]; if (!p) return; var dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
      R.idleAt = performance.now();
      if (Object.keys(pts).length >= 2) { var d = dist(); if (pinch0) { R.zoomT = Math.max(0, Math.min(1, z0 + Math.log(d / pinch0) * 1.2)); syncChips(); } return; }
      R.userTheta = Math.max(-1.1, Math.min(1.1, R.userTheta + dx * .008)); R.userPhi = Math.max(-.35, Math.min(.35, R.userPhi - dy * .004));
    });
    var up = function (e) {
      if (!pts[e.pointerId]) return; var wasOne = Object.keys(pts).length === 1; delete pts[e.pointerId]; pinch0 = 0;
      if (wasOne && moved < 8 && e.type === 'pointerup') { var now = performance.now(); if (now - lastTap < 320) { setZoom(R.zoomT < .5 ? 1 : 0); lastTap = 0; } else lastTap = now; }
    };
    host.addEventListener('pointerup', up); host.addEventListener('pointercancel', up);
    host.addEventListener('wheel', function (e) { if (!e.ctrlKey && Math.abs(e.deltaY) < 1) return; e.preventDefault(); R.zoomT = Math.max(0, Math.min(1, R.zoomT - e.deltaY * .002)); syncChips(); R.idleAt = performance.now(); }, { passive: false });
    function dist() { var k = Object.keys(pts); return Math.hypot(pts[k[0]][0] - pts[k[1]][0], pts[k[0]][1] - pts[k[1]][1]) || 1; }
    function syncChips() { if (HUD.day) { var z = R.zoomT > .5; HUD.day.classList.toggle('on', !z); HUD.now.classList.toggle('on', z); HUD.day.setAttribute('aria-pressed', String(!z)); HUD.now.setAttribute('aria-pressed', String(z)); if (HUD.hint) HUD.hint.classList.add('gone'); } }
  }
  function resize() {
    if (!R) return; var w = mount.clientWidth || 360, h = mount.clientHeight || 280; if (w === R.w && h === R.h) return;
    R.w = w; R.h = h; R.renderer.setSize(w, h, false); R.camera.aspect = w / h;
    var half = Math.tan(R.camera.fov * Math.PI / 360) * R.camera.aspect; R.rFit = Math.max(9, (R.W / 2 * .98) / half, R.H * .98 / Math.tan(R.camera.fov * Math.PI / 360));
    R.camera.updateProjectionMatrix(); R.dirty = true;
  }
  function start() {
    var vis = function () { if (!R) return; var on = R.vis && !document.hidden; if (on && !R.running) { R.running = true; R.last = performance.now(); R.raf = requestAnimationFrame(frame); } if (!on) R.running = false; };
    R.visFn = vis;
    if (typeof IntersectionObserver === 'function') new IntersectionObserver(function (es) { if (!R) return; R.vis = es[0].isIntersecting; vis(); }, { threshold: 0 }).observe(mount);
    document.addEventListener('visibilitychange', vis);
    if (still) { setInst(1); draw(0); return; }
    vis();
  }
  function placeCamera(t, dt) {
    var c = R.cam, k = 1 - Math.exp(-dt * 4.2);
    R.zoom += (R.zoomT - R.zoom) * k; S.zoom = R.zoom; var z = ease(R.zoom);
    var io = R.intro < 1 ? ease(R.intro) : 1, inv = 1 - io;
    var quiet = (performance.now() - R.idleAt) > 3500;
    R.auto = (R.auto === undefined ? 1 : R.auto); R.auto += ((quiet && z < .5 ? 1 : 0) - R.auto) * (1 - Math.exp(-dt * 1.5));
    if (quiet) { R.userTheta *= Math.exp(-dt * .35); R.userPhi *= Math.exp(-dt * .5); }
    var theta = R.userTheta + Math.sin(t * .00022) * .3 * R.auto + inv * 1.05 - z * .28;
    var phi = 1.02 + R.userPhi - z * .18 - inv * .55 + Math.sin(t * .00031) * .04 * R.auto;
    var r = (R.rFit * (1 - z) + 8.6 * z) * (1 + inv * 1.6);
    var tx = R.lastX * z * .96, ty = (R.H * .4) * (1 - z) + R.lastY * z, tz = 0;
    var cam = R.camera;
    cam.position.set(tx + r * Math.sin(phi) * Math.sin(theta), ty + r * Math.cos(phi), tz + r * Math.sin(phi) * Math.cos(theta));
    cam.lookAt(tx, ty, tz);
    cam.fov = 38 - z * 6 + inv * 10; cam.updateProjectionMatrix();
  }
  function draw(t) {
    var D = R.dust.geometry.attributes.position, a = D.array;
    for (var i = 0; i < a.length / 3; i++) { a[i * 3 + 1] += .004 + Math.sin(R.seed[i] + t * .001) * .0015; if (a[i * 3 + 1] > 7) a[i * 3 + 1] = 0; a[i * 3] += Math.sin(t * .0004 + R.seed[i]) * .0015; }
    D.needsUpdate = true;
    if (R.spr && R.spr.visible) { var p = 1 + Math.sin(t * .004) * .14; R.spr.scale.set(.9 * p, .9 * p, 1); }
    R.renderer.render(R.scene, R.camera);
  }
  function frame(now) {
    if (!R || !R.running) return;
    var dt = Math.min(.1, (now - R.last) / 1000); R.last = now;
    if (R.intro < 1) { R.intro = Math.min(1, R.intro + dt / 2.6); setInst(R.intro); }
    placeCamera(now, dt); draw(now);
    if (Q !== 'force' && R.frames !== null) {
      R.frames.push(dt * 1000);
      if (R.frames.length === 70) {
        var s = R.frames.slice(10).sort(function (x, y) { return x - y; }), med = s[s.length >> 1]; S.fps = Math.round(1000 / med);
        R.frames = null; if (S.fps < 40) { fallback('slow:' + S.fps + 'fps'); return; }
      }
    }
    R.raf = requestAnimationFrame(frame);
  }
  var redrawT = 0;
  function redraw() { clearTimeout(redrawT); redrawT = setTimeout(function () { if (R && T) { populate(); setInst(R.intro >= 1 ? 1 : R.intro); if (still) draw(0); } }, 250); }
  ['nq:deck', 'nq-bars', 'h3d:data'].forEach(function (ev) { window.addEventListener(ev, redraw); });
  window.HERO3D = { state: function () { return S; }, zoom: function (z) { if (R) setZoom(z); }, fallback: function () { fallback('manual'); } };
  if (document.readyState === 'complete') setTimeout(boot, 60); else window.addEventListener('load', function () { setTimeout(boot, 60); });
})();
