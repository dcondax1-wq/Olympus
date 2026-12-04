/* DASH v7 "OLYMPUS 3000" (dash7-frame 2026-12-03): the COMMAND bridge (#nqfCmd in nq/v5.html). One glance = the state of the money.
 *  - THE CORE: a plasma reactor (NQX.gl.view: ONE shared WebGL context; a CSS/SVG poster without 3D) whose colour = the day's state from the
 *    SAME model as the Accounts section (NQX.accounts.summary: mint calm, red agitated, gold pulse while a trade is open on the chart post),
 *    the day $ raised above it (decodes in when it changes), 4 orbital rings = the accounts' real progress (each a satellite); tap -> Accounts.
 *  - HOLO TILES: Brain (brain's mini), Core (NQX.core.summary: the real simulations), Ports (NQX.ports.health), Features (NQX.features.mount:
 *    the next-setup radar + the risk shield). A lane not on the site = "—" (never a stand-in number).
 * ES5 (Safari 16), textContent + SVG only, GET only, nothing stored. Everything heavy after the first paint (motion budget). */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.NQCMD) return;
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var NS = 'http://www.w3.org/2000/svg';
  var S = { D: undefined, W: null, at: 0, busy: false, brain: null, ports: null, core: null, feat: {}, root: null, late: false, view: null, state: 'none', rings: [] };
  var E = {};   // the skeleton's live nodes

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function sv(tag, attrs) { var e = d.createElementNS(NS, tag); for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]); return e; }
  function ago(s) {
    if (s == null || !isFinite(s)) return '';
    s = Math.max(0, Math.round(s));
    return s < 90 ? 'LIVE' : s < 3600 ? Math.round(s / 60) + ' MIN' : s < 172800 ? Math.round(s / 3600) + ' H' : Math.round(s / 86400) + ' D';
  }
  function ageLvl(s) { return s == null ? 'none' : s < 20 * 60 ? 'ok' : s < 3600 ? 'warn' : 'bad'; }
  function idle(f, t) { (w.requestIdleCallback || function (g) { setTimeout(g, 400); })(f, { timeout: t || 2500 }); }

  // ---------- the Accounts model (the one place the account $ come from) ----------
  function fromSummary(m) {
    if (!m || typeof m !== 'object') return false;
    var stale = !!m.todayStale;   // accounts a17b58da: ONE Today rule (a report from today's CME trading day, else '—' + 'no report today')
    return { fleet: { today: stale ? null : m.today, todayText: m.todayText, todayLvl: m.todayLvl, reportT: m.reportT, stale: stale },
      tiles: (m.tiles || []).map(function (t) { var p = t.goalPct != null ? t.goalPct : t.roomPct;
        return { name: t.name, has: p != null, goalLabel: t.goalLabel, ring: { frac: p != null ? p / 100 : null, pct: p, big: t.goal }, room: { lvl: t.roomLvl } }; }) };
  }
  function accounts() {   // the slot's own URL (one module instance), not behind the kit or the idle callback
    var N = w.NQF, X = w.NQX && w.NQX.accounts; if (X) return Promise.resolve(X);
    var slot = d.querySelector('[data-nqx="accounts"][data-src]'), src = slot && slot.getAttribute('data-src');
    if (!src || (N.have && !N.have('accounts'))) return N.need('accounts');
    return N.addJs(src, true).then(function () { return (w.NQX && w.NQX.accounts) || null; }, function () { return null; });
  }
  /** the hero's day $ first (lead 16:20): accounts' x-accounts-day.js (4.6 KB, 1 import, the PC post fetch shared with the page), modulepreloaded */
  function dayUrl(N) {   // the ONE URL: the head's modulepreload (so the module is fetched once, never a stale ?v of its own)
    var l = d.querySelector('link[rel="modulepreload"][href*="x-accounts-day.js"]');
    return l ? l.href : (N.base || '') + 'x-accounts-day.js';
  }
  function day() {   // accounts c3cad22d: the module fetches nothing; it gets the SAME inputs as the wall (home.json from NQ_EARLY + the PC post the page holds)
    var N = w.NQF; if (!N || (N.have && !N.have('accountsday'))) { S.D = false; return; }
    var Q = w.NQ_FEED, cap = function (p, ms) { return Promise.race([p, new Promise(function (r) { setTimeout(function () { r(null); }, ms); })]).then(null, function () { return null; }); };
    var home = cap(N.ctx.feed.json('../home.json'), 6000), post = Q && Q.latest ? cap(Promise.resolve().then(function () { return Q.latest(); }), 3000) : Promise.resolve(null);
    Promise.all([N.addJs(dayUrl(N), true), home, post]).then(function (r) {
      var X = w.NQX && w.NQX.accountsDay; if (!X || typeof X.get !== 'function') { S.D = false; paint(); return; }
      return Promise.resolve(X.get({ home: r[1], post: r[2] })).then(function (v) { S.D = v && typeof v === 'object' ? v : false; paint(); });
    }).then(null, function () { S.D = false; paint(); });
  }
  function model() {
    var N = w.NQF; if (!N || S.busy || !S.late) return;   // the full Accounts model (rings, tiles) after the load event; the hero's $ comes from day() first
    S.busy = true;
    accounts().then(function (A) {
      if (!A || typeof A.build !== 'function') { S.W = false; paint(); return null; }
      var t = Date.now() / 1000, ctx = N.ctx;
      if (ctx.demo && A.demoFeed) { S.W = A.build(A.demoFeed(t), t); S.at = t; paint(); return null; }
      if (typeof A.summary === 'function') return A.summary(ctx.base).then(function (m) { S.W = fromSummary(m); S.at = Date.now() / 1000; paint(); }, function () { S.W = false; paint(); });
      return A.load(ctx.base).then(function (src) { try { S.W = A.build(src, Date.now() / 1000); } catch (e) { S.W = false; } S.at = Date.now() / 1000; paint(); });
    }).then(function () { S.busy = false; }, function () { S.busy = false; S.W = false; paint(); });
  }
  /** a trade open right now: the chart post's open rows (the same post the cockpit reads) */
  function tradeOpen() { try { var P = w.NQCHART && w.NQCHART.S && w.NQCHART.S.post; return !!(P && P.open && P.open.length); } catch (e) { return false; } }

  // ---------- numbers decode in (scramble -> value, ~300 ms; at once with reduced motion) ----------
  function decode(node, text) {
    var D = w.NQX && w.NQX.design;   // v8: holographic rolling numerals (design's odometer) once x-design is in
    if (D && typeof D.odometer === 'function' && /\d/.test(text) && !reduce) { if (node._odoT !== text) { node._odoT = text; try { D.odometer(node, text); return; } catch (e) { /* plain below */ } } else return; }
    node._odoT = null;
    if (node.textContent === text) return;
    if (reduce || !/\d/.test(text)) { node.textContent = text; return; }
    var t0 = 0, chars = '0123456789', run = function (ts) {
      if (!t0) t0 = ts; var k = Math.min(1, (ts - t0) / 300), out = '';
      for (var i = 0; i < text.length; i++) { var c = text.charAt(i); out += /\d/.test(c) && i / text.length > k ? chars.charAt((Math.random() * 10) | 0) : c; }
      node.textContent = out; if (k < 1) w.requestAnimationFrame(run); else node.textContent = text;
    };
    w.requestAnimationFrame(run);
  }

  // ---------- THE CORE: plasma reactor + 4 orbital rings through the ONE shared engine ----------
  var COL = { ok: '#77db89', bad: '#ff5a6e', open: '#f1c14b', none: '#9d59ee' };
  // day state -> the core (gl v7 plasmaCore.set): calm mint, agitated red, trade open gold + pulse, no number violet
  var CORE = { ok: { color: 'mint', color2: 'violetDeep', turbulence: 0.2, pulse: 0 }, bad: { color: '#ff4d6a', color2: '#3e0a1a', turbulence: 0.9, pulse: 0 },
    open: { color: 'gold', color2: 'violetMid', turbulence: 0.45, pulse: 1 }, none: { color: 'violet', color2: 'violetDeep', turbulence: 0.3, pulse: 0 } };
  var RR = [1.2, 1.46, 1.72, 1.98];   // the 4 orbits stay inside the card (camera z 7.4, 35 deg: half height 2.33)
  function dot(T) {   // a soft round glow for the particles (a 32 px canvas, made once)
    if (S.dot) return S.dot;
    var cv = d.createElement('canvas'); cv.width = cv.height = 32; var x = cv.getContext('2d'), gr = x.createRadialGradient(16, 16, 0, 16, 16, 16);
    gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.35, 'rgba(255,255,255,.55)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = gr; x.fillRect(0, 0, 32, 32); S.dot = new T.CanvasTexture(cv); return S.dot;
  }
  function reactorSetup(c) {
    var T = c.THREE, H = c.h, g = new T.Group(); c.scene.add(g);
    var pp = c.el.querySelector('.xc-rx-poster'); if (pp) pp.hidden = true;   // the static poster (first paint) gives way to the 3D core
    c.camera.position.set(0, 0.35, 7.4); c.camera.lookAt(0, 0, 0);
    var core = H.plasmaCore ? H.plasmaCore({ radius: 0.78, color: 'violet', color2: 'violetDeep', turbulence: 0.3 }) : H.glowSprite('violet', 2.2);
    g.add(core);
    var rings = [];
    for (var i = 0; i < 4; i++) {
      var holder = new T.Group(); holder.rotation.x = 1.13 + i * 0.06; holder.rotation.y = -0.25 + i * 0.17; g.add(holder);   // ~65 deg tilt, fanned
      var ring = H.energyRing ? H.energyRing({ radius: RR[i], tube: 0.022, color: 'violetMid', value: 0, speed: 0.35 + i * 0.12 })
        : H.ringGauge({ radius: RR[i], tube: 0.02, value: 0, color: 'violetMid' });
      holder.add(new T.Mesh(new T.TorusGeometry(RR[i], 0.009, 6, 160), new T.MeshBasicMaterial({ color: '#8a5ad6', transparent: true, opacity: 0.5, depthWrite: false })));   // the full orbit (faint)
      holder.add(ring);
      ring.rotation.z += i * Math.PI / 2;   // each orbit starts a quarter turn on (the 4 satellites never bunch up; the arc still = the real %)
      var sf = new T.Group(); sf.rotation.z = ring.rotation.z; sf.scale.copy(ring.scale); holder.add(sf);   // the ring's own frame (energyRing starts at 12 o'clock, clockwise),
      var sat = H.glowSprite('violet', 0.34); sat.visible = false; sf.add(sat);   // a sibling, not a child of the mesh (gl's warm-up hides a mesh's children's parent)
      var trail = [];   // v8 light trail: 7 fading glints behind the satellite, along its real arc
      for (var k = 1; k <= 7; k++) { var tg = H.glowSprite('violet', 0.3 - k * 0.03); tg.material.opacity = 0.55 - k * 0.07; tg.visible = false; sf.add(tg); trail.push(tg); }
      rings.push({ holder: holder, ring: ring, sat: sat, trail: trail, sf: sf, r: RR[i], spin: 0.05 + i * 0.02, tone: '', v: 0 });
    }
    // v8 particles that mean something: each account's progress streams into the core (density = its real %; colour = its status)
    var NP = 160, pg = new T.BufferGeometry(), pp = new Float32Array(NP * 3), pc = new Float32Array(NP * 3), pa = [];
    pg.setAttribute('position', new T.BufferAttribute(pp, 3)); pg.setAttribute('color', new T.BufferAttribute(pc, 3));
    var pts = new T.Points(pg, new T.PointsMaterial({ size: 0.16, map: dot(T), alphaTest: 0.01, vertexColors: true, transparent: true, opacity: 0.9, blending: T.AdditiveBlending, depthWrite: false }));
    pts.frustumCulled = false; g.add(pts);
    for (var q = 0; q < NP; q++) pa.push({ ring: q % 4, t: Math.random(), sp: 0.18 + Math.random() * 0.22, on: false, j: (Math.random() - 0.5) * 0.4 });
    var vs = new T.Vector3(), cc = new T.Color();
    var flow = function (dt) {
      for (var q = 0; q < NP; q++) {
        var P = pa[q], R = rings[P.ring];
        P.on = !!(R && R.sat.visible && Math.floor(q / 4) / (NP / 4) < 0.1 + R.v * 0.9);   // more progress = a denser stream
        if (!P.on) { pp[q * 3] = pp[q * 3 + 1] = pp[q * 3 + 2] = 9999; continue; }
        P.t += dt * P.sp; if (P.t > 1) P.t -= 1;
        R.sat.getWorldPosition(vs); g.worldToLocal(vs);
        var e = P.t * P.t, sw = Math.sin(P.t * Math.PI) * P.j;   // accelerates into the core, a slight swirl
        pp[q * 3] = vs.x * (1 - e) + sw; pp[q * 3 + 1] = vs.y * (1 - e) + sw * 0.5; pp[q * 3 + 2] = vs.z * (1 - e);
        cc.set(COL[R.tone || 'none']); var f = 0.35 + 0.65 * (1 - P.t);
        pc[q * 3] = cc.r * f; pc[q * 3 + 1] = cc.g * f; pc[q * 3 + 2] = cc.b * f;
      }
      pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
    };
    var em = null; try { if (H.emitter) { em = H.emitter({ preset: 'money', shape: 'sphere', radius: 0.9 }); if (em && em.isObject3D) g.add(em); else if (em && em.object) g.add(em.object); } } catch (e) { em = null; }
    S.gl = { c: c, core: core, rings: rings, T: T, em: em }; S.rings = rings;
    // critic v7 r1: each account's % + name rides its satellite (an HTML label pinned to the 3D point every frame), not a chip grid
    var VW = 0, VH = 0, v3 = new T.Vector3(), rx = c.el.closest ? c.el.closest('.xc-reactor') : null, settle = 3;
    if (rx) rx.classList.add('xc-3d');
    var pin = function () {
      var L = E.labels && E.labels.children, top = c.el.offsetTop || 0; if (!L || !VW) return;
      if (settle > 0) { settle--; return; }   // hidden (CSS) for the first frames after the switch: poster band -> satellite is never one visible jump (motion v8 CLS)
      for (var i = 0; i < rings.length && i < L.length; i++) {
        var R = rings[i], lb = L[i]; if (!R.sat.visible) { lb.style.visibility = 'hidden'; continue; }
        R.sat.getWorldPosition(v3); v3.project(c.camera);
        var x = (v3.x + 1) / 2 * VW - (E.labels.offsetLeft || 0), y = (1 - v3.y) / 2 * VH + top - (E.labels.offsetTop || 0) - (E.labels.parentNode ? E.labels.parentNode.offsetTop : 0);   // relative to the labels' own box
        lb.style.visibility = 'visible'; lb.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px) translate(-50%, -135%)';
      }
    };
    apply();
    return {
      update: function (dt) { g.rotation.y += dt * 0.08; flow(dt); pin(); },
      resize: function (wd, ht) { VW = wd; VH = ht; c.camera.aspect = wd / Math.max(1, ht); c.camera.position.z = wd < ht * 1.05 ? 8.2 : 7.4; c.camera.updateProjectionMatrix(); },
      dispose: function () { if (rx) rx.classList.remove('xc-3d'); S.gl = null; S.rings = []; if (pp) pp.hidden = false; }
    };
  }
  /** the CSS / SVG poster: low power, reduced motion, no WebGL (never blank) */
  function reactorPoster(el) {
    var p = el.querySelector('.xc-rx-poster'); if (p) p.hidden = false;
    return function () { if (p) p.hidden = true; };
  }
  function tone(t) { return !t || !t.has ? 'none' : t.room && t.room.lvl === 'bad' ? 'bad' : t.ring && t.ring.big === 'Ready' ? 'open' : 'ok'; }
  function apply() {   // the model -> the 3D (core state, each ring's real % and status colour)
    var G = S.gl, col = COL[S.state] || COL.none, T = S.W && S.W.tiles ? S.W.tiles.slice(0, 4) : [];
    if (G) {
      var cs = CORE[S.state] || CORE.none; if (G.core.set) try { G.core.set(cs); } catch (e) { /* stays */ }
      for (var i = 0; i < G.rings.length; i++) {
        var R = G.rings[i], t = T[i], tn = tone(t), v = t && t.has && t.ring && t.ring.frac != null ? Math.max(0, Math.min(1, t.ring.frac)) : 0;
        if (R.ring.set) try { R.ring.set(v); } catch (e) { /* stays */ }
        if (R.tone !== tn) { R.tone = tn; if (R.ring.setColor) R.ring.setColor(COL[tn]); R.sat.material.color = new G.T.Color(COL[tn]); }
        var a = v * Math.PI * 2; R.sat.position.set(Math.cos(a) * R.r, Math.sin(a) * R.r, 0); R.sat.visible = !!(t && t.has); R.v = R.sat.visible ? v : 0;
        for (var k = 0; k < R.trail.length; k++) { var ak = a - (k + 1) * 0.06, tg = R.trail[k]; tg.position.set(Math.cos(ak) * R.r, Math.sin(ak) * R.r, 0);
          tg.visible = R.sat.visible && ak > 0; if (R.tone && tg.material.color) tg.material.color = new G.T.Color(COL[R.tone]); }
      }
      G.c.invalidate && G.c.invalidate(1500);
    }
    var po = E.poster; if (po) { po.style.setProperty('--rx', col); }
  }

  // ---------- the skeleton (built once: the 3D view stays bound to its element) ----------
  function holoTile(cls, tab, label, aria) {
    var a = el('a', 'xc-tile xc-holo nqf-tilt ' + cls); a.href = '#' + tab; a.setAttribute('aria-label', aria);
    a.appendChild(el('i', 'xc-sweep')); a.appendChild(el('span', 'xc-tl', label));
    return a;
  }
  function build(root) {   // v7: v5.html ships the skeleton as static HTML (the first paint / LCP); built here only when a page has none (the lab)
    if (!root.querySelector('.xc-reactor')) {
      root.textContent = '';
      var rx = el('a', 'xc-reactor'); rx.href = '#accounts'; rx.setAttribute('aria-label', 'The core: today across the accounts and each account\'s progress. Opens Accounts');
      var gl = el('div', 'xc-rx-gl'), po = el('div', 'xc-rx-poster'); po.setAttribute('aria-hidden', 'true');
      var svg = sv('svg', { viewBox: '-100 -100 200 200' }); svg.appendChild(sv('circle', { r: 30, 'class': 'xc-po-core' }));
      for (var i = 0; i < 4; i++) svg.appendChild(sv('ellipse', { rx: 52 + i * 11, ry: 16 + i * 5, transform: 'rotate(' + (-18 + i * 14) + ')', 'class': 'xc-po-ring' }));
      po.appendChild(svg); gl.appendChild(po); rx.appendChild(gl);
      var hud = el('div', 'xc-rx-hud'), top = el('div', 'xc-rx-top'), age = el('span', 'xc-age none');
      top.appendChild(el('span', 'xc-micro', 'CORE // DAY P&L')); age.appendChild(el('i')); age.appendChild(el('b')); top.appendChild(age); hud.appendChild(top);
      hud.appendChild(el('b', 'xc-big none', '—')); hud.appendChild(el('div', 'xc-rx-labels')); rx.appendChild(hud); root.appendChild(rx);
      var grid = el('div', 'xc-grid');
      [['xc-brain', 'brain', 'BRAIN', 'Brain: open the section', 'xc-mini'], ['xc-coret', 'core', 'CORE', 'Core, the supercomputer: open the section', 'xc-pv'],
        ['xc-ports xc-wide', 'ports', 'DATA PORTS', 'Data Ports: open the section', 'xc-pv'], ['xc-feat xc-radar xc-wide', 'trade', 'NEXT SETUP', 'Next setup radar: open Trade', 'xc-fbox'],
        ['xc-feat xc-shield xc-wide', 'accounts', 'RISK SHIELD', 'Risk shield: open Accounts', 'xc-fbox']].forEach(function (t) {
        var a = holoTile(t[0], t[1], t[2], t[3]); a.appendChild(el('div', t[4])); grid.appendChild(a); });
      root.appendChild(grid);
    }
    var q = function (s) { return root.querySelector(s); };
    E.poster = q('.xc-rx-poster'); E.age = q('.xc-age'); E.ageT = q('.xc-age b'); E.big = q('.xc-big'); E.labels = q('.xc-rx-labels');
    E.brainBox = q('.xc-brain .xc-mini'); E.coreBox = q('.xc-coret .xc-pv'); E.portsBox = q('.xc-ports .xc-pv'); E.radarBox = q('.xc-radar .xc-fbox'); E.shieldBox = q('.xc-shield .xc-fbox');
  }
  function dash(box, sub) { box.textContent = ''; box.appendChild(el('b', 'none', '—')); if (sub) box.appendChild(el('span', null, sub)); }
  function shortName(n) { var x = String(n || '').replace(/^MFFU\s+/i, '').split(/\s+/); return x.length > 1 && /^\d|^#/.test(x[1]) ? x[0] + ' ' + x[1] : x[0]; }

  function paint() {
    if (!S.root) return;
    var N = w.NQF, demo = !!(N && N.ctx.demo), W = S.W, D = S.D, F = W && W.fleet;
    // the hero: accounts' x-accounts-day (early, the SAME dayOf Accounts uses) until a newer full model is in; demo = the full model's demo feed
    if (D && !demo && !(F && F.reportT && D.asOf && F.reportT > D.asOf)) F = { today: D.stale ? null : D.usd, todayText: D.text, todayLvl: D.lvl, reportT: D.asOf };
    var L = !F && W === null;   // still loading (no day $ and no full model yet)
    var age = F && F.reportT ? Date.now() / 1000 - F.reportT : null, has = !!(F && F.today != null && (demo || age != null));
    E.age.className = 'xc-age ' + (demo ? 'demo' : L || !has ? 'none' : ageLvl(age));
    E.ageT.textContent = demo ? 'DEMO' : L ? '' : !has ? 'NO REPORT TODAY' : ago(age);
    E.age.setAttribute('aria-label', demo ? 'example numbers' : L ? 'loading' : !has ? 'no PC report from today' : 'PC report ' + ago(age));
    // loading = the static muted stand-in as wide as a number (no new, larger LCP); no report today = '—'
    E.big.className = 'xc-big ' + (has ? (F.todayLvl || 'none') : L ? 'none xc-stand' : 'none');
    decode(E.big, has ? F.todayText : L ? '\u2212$\u2014\u2014\u2014' : 'no P&L yet today');   // design v8: words, never a filled bar
    var top = E.age.parentNode, want = !has && !L ? E.big.parentNode : S.root.querySelector('.xc-rx-top');   // no report: the chip sits under the '—'
    if (!has && !L) { if (E.big.nextSibling !== E.age) E.big.parentNode.insertBefore(E.age, E.big.nextSibling); }
    else if (top !== want && want) want.appendChild(E.age);
    S.root.querySelector('.xc-reactor').setAttribute('data-day', has ? 'on' : L ? 'wait' : 'none');
    E.big.setAttribute('aria-label', has ? 'Today across the accounts: ' + F.todayText : L ? 'Today: loading' : 'Today: no report from today');
    var was = S.state;
    S.state = !has ? 'none' : tradeOpen() ? 'open' : F.todayLvl === 'bad' ? 'bad' : 'ok';
    if (S.state === 'open' && was && was !== 'open' && was !== 'none' && S.gl && S.gl.em) try { S.gl.em.burst(120); } catch (e) { /* gl's own */ }   // gl v8: a money burst only on a REAL fill (the chart post's open trade appears)
    // the ring labels (mono micro-labels; the same tiles as Accounts)
    E.labels.textContent = '';
    (W && W.tiles ? W.tiles.slice(0, 4) : []).forEach(function (t, i) {
      var l = el('span', 'xc-rl xc-rl' + i + (!t.has ? ' none' : t.room && t.room.lvl === 'bad' ? ' bad' : '')); l.appendChild(el('i')); l.appendChild(el('b', null, t.has && t.ring && t.ring.pct != null ? t.ring.pct + '%' : '—'));
      l.appendChild(el('small', null, shortName(t.name))); l.title = t.goalLabel ? 'to ' + t.goalLabel : ''; E.labels.appendChild(l);
    });
    apply();
    var day = d.getElementById('nqfDay');   // the top bar's day (other sections): the same number, never twice on a screen
    if (day) { day.setAttribute('data-none', has ? '0' : '1'); day.className = 'nqf-day ' + (has ? (F.todayLvl || 'none') : 'none');
      day.querySelector('b').textContent = has ? F.todayText : '—'; day.querySelector('small').textContent = has ? (demo ? 'DEMO' : ago(age)) : ''; }
    paintPorts(); paintCore();
    S.root.setAttribute('data-state', W ? 'live' : W === false ? 'none' : 'wait');
  }
  function paintPorts() {
    var P = S.ports, box = E.portsBox; if (!box) return;
    if (P && P.live != null && P.total != null) {
      box.textContent = '';
      box.appendChild(el('b', P.live === P.total ? 'ok' : P.live >= P.total - 1 ? 'warn' : 'bad', P.live + '/' + P.total));
      box.appendChild(el('span', null, 'LIVE'));
      var bar = el('i', 'xc-pbar'), f = el('i'); f.style.transform = 'scaleX(' + Math.max(0, Math.min(1, P.live / P.total)).toFixed(3) + ')'; bar.appendChild(f); box.appendChild(bar);
    } else dash(box);
  }
  function paintCore() {
    var C = S.core, box = E.coreBox; if (!box) return;
    if (C && C.passOdds != null) {
      box.textContent = '';
      box.appendChild(el('b', 'gold', Math.round(C.passOdds * 100) + '%'));
      var lb = String(C.label || '').replace(/^MFFU\s+/i, '');   // core be470d10: name the account AND the kind (same number as Core's tab)
      box.appendChild(el('span', null, (lb ? lb.toUpperCase() + ' · ' : '') + 'PASS ODDS' + (C.asOf ? ' · ' + String(C.asOf).slice(5) : '')));
    } else dash(box, C && C.asOf ? 'SIM ' + String(C.asOf).slice(5) + ' · NO ODDS' : C && C.sims ? C.sims + ' SIMS' : '');   // design: an honest empty state, the run's real date when known
  }

  // ---------- the lanes behind the tiles (all after the first paint) ----------
  function brainMini() {
    var N = w.NQF, box = E.brainBox; if (!box || S.brain) return;
    if (!N.have || !N.have('brain')) { S.brain = false; dash(box); return; }
    S.brain = 'wait';
    (N.have('brainmini') ? N.addJs(N.base + 'x-brain-mini.js?v=3', false).then(function () { return w.NQX && w.NQX.brainMini; }) : N.need('brain')).then(function (B) {
      if (!B || typeof B.mini !== 'function') { S.brain = false; dash(box); return; }
      box.textContent = ''; var host = el('div', 'xc-brainhost'); box.appendChild(host);
      try { S.brain = { h: B.mini(host, N.ctx) }; } catch (e) { S.brain = false; dash(box); }
    }, function () { S.brain = false; dash(box); });
  }
  function ports() {
    w.NQF.need('ports').then(function (P) {
      if (!P || typeof P.health !== 'function') { S.ports = false; paintPorts(); return; }
      Promise.resolve(P.health(w.NQF.ctx)).then(function (h) { S.ports = h && typeof h === 'object' ? h : false; paintPorts(); }, function () { S.ports = false; paintPorts(); });
    });
  }
  function core() {
    w.NQF.need('core').then(function (C) {
      if (!C || typeof C.summary !== 'function') { S.core = false; paintCore(); return; }
      Promise.resolve(C.summary(w.NQF.ctx)).then(function (s) { S.core = s && typeof s === 'object' ? s : false; paintCore(); }, function () { S.core = false; paintCore(); });
    });
  }
  function features() {
    var N = w.NQF;
    N.need('features').then(function (X) {
      [['radar-tile', E.radarBox], ['shield-tile', E.shieldBox]].forEach(function (p) {
        if (!X || typeof X.mount !== 'function') { dash(p[1]); return; }
        p[1].textContent = '';
        try { X.mount(p[1], p[0], N.ctx); } catch (e) { dash(p[1]); }
      });
      var tn = d.getElementById('xcTonight');   // v8: features' 'tonight' card (the 2 new Rapids checklist; it decides itself whether tonight is on)
      if (tn && X && typeof X.mount === 'function') try { X.mount(tn, 'tonight', N.ctx); } catch (e) { tn.textContent = ''; }
    });
  }
  function reactor() {
    var G = w.NQX && w.NQX.gl, host = S.root && S.root.querySelector('.xc-rx-gl');
    if (!host) return;
    if (!G || typeof G.view !== 'function') { reactorPoster(host); return; }
    try { S.view = G.view(host, reactorSetup, { poster: reactorPoster, host: S.root.querySelector('.xc-reactor'), fx: { bloom: 0.9, threshold: 0.55 } }); } catch (e) { reactorPoster(host); }
  }

  // ---------- 3D: a card leans toward the finger (CSS perspective; off with reduced motion) ----------
  function tilt(root) {
    if (reduce) return;
    root.addEventListener('pointermove', function (e) {
      var c = e.target.closest && e.target.closest('.nqf-tilt'); if (!c) return;
      var r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      c.style.transform = 'perspective(900px) rotateX(' + (-y * 6).toFixed(2) + 'deg) rotateY(' + (x * 7).toFixed(2) + 'deg) translateZ(0)';
    }, { passive: true });
    var off = function (e) { var c = e.target.closest && e.target.closest('.nqf-tilt'); if (c) c.style.transform = ''; };
    root.addEventListener('pointerleave', off, true); root.addEventListener('pointerup', off, true); root.addEventListener('pointercancel', off, true);
  }

  function start() {
    var root = d.getElementById('nqfCmd'); if (!root || !w.NQF) return;
    S.root = root; build(root); tilt(root); paint(); day();
    // the Olympus veil hides main#app until OLYMPUS.ready(); nq.js (which called it) now loads after the load event, so the veil held the
    // whole page invisible until ~2 s (motion v7: LCP 2.8 s). Command's skeleton is truthful ('—' stand-ins), so lift it once it is painted.
    (w.requestAnimationFrame || setTimeout)(function () { try { var O = w.OLYMPUS; if (O && typeof O.ready === 'function') O.ready(); } catch (e) { /* the veil's own 12 s fallback */ } });
    var late = function () { idle(function () {
      S.late = true; model(); ports(); core(); brainMini(); features();
      var N = w.NQF; if (N.have && N.have('land')) N.addJs(N.base + 'x-worlds-land.js?v=3', true).then(null, function () { /* the plain ambient stays */ });   // worlds: the NQ landscape behind every section
      var dz = function () { var D = w.NQX && w.NQX.design; if (!D || typeof D.holo !== 'function' || !S.root) return false;   // design v7: its holo panels (edge light, HUD, scan; film + station flights re-sweep them)
        try { D.holo(S.root.querySelector('.xc-reactor'), { z: 3, live: true }); [].forEach.call(S.root.querySelectorAll('.xc-grid > .xc-tile'), function (t) { D.holo(t, { z: 2 }); }); S.root.classList.add('xc-dsn'); } catch (e) { /* ours stay */ }
        return true; };
      if (!dz()) { var k = 0, ik = setInterval(function () { if (dz() || ++k > 40) clearInterval(ik); }, 250); }
      var go = function () { reactor(); };   // the 3D core once the shared engine is on the page (x-gl loads after the first paint)
      if (w.NQX && w.NQX.gl) go(); else { var n = 0, iv = setInterval(function () { if ((w.NQX && w.NQX.gl) || ++n > 40) { clearInterval(iv); go(); } }, 250); }
    }); };
    if (d.readyState === 'complete') late(); else w.addEventListener('load', late, { once: true });
    w.addEventListener('nq-bars', function () { var was = S.state; paint(); if (was !== S.state) apply(); });
    var Q = w.NQ_FEED; if (Q && Q.on) try { Q.on(function () { if (Date.now() / 1000 - S.at > 30) model(); }); } catch (e) { /* the 90 s tick below */ }
    setInterval(function () { if (d.hidden) return; if (Date.now() / 1000 - S.at > 90) { model(); day(); } else paint(); }, 30000);
  }
  w.NQCMD = { paint: paint, refresh: model, state: function () { return S; } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { setTimeout(start, 0); }); else setTimeout(start, 0);
})();
