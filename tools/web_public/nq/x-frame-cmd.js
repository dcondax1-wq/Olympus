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
  var S = { W: null, at: 0, busy: false, brain: null, ports: null, core: null, feat: {}, root: null, late: false, view: null, state: 'none', rings: [] };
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
  function model() {
    var N = w.NQF; if (!N || S.busy) return;   // at once (lead: the real day $ < 1.5 s); x-accounts.js is modulepreloaded in the head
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
  function reactorSetup(c) {
    var T = c.THREE, g = new T.Group(); c.scene.add(g);
    var pp = c.el.querySelector('.xc-rx-poster'); if (pp) pp.hidden = true;   // the static poster (first paint) gives way to the 3D core
    c.camera.position.set(0, 0.35, 6); c.camera.lookAt(0, 0, 0);
    var uni = { t: { value: 0 }, col: { value: new T.Color(COL.none) }, turb: { value: 0.35 } };
    var core = new T.Mesh(new T.IcosahedronGeometry(0.62, c.quality === 'high' ? 5 : 3), new T.ShaderMaterial({
      uniforms: uni, transparent: true,
      vertexShader: 'uniform float t; uniform float turb; varying vec3 vN; varying vec3 vV; varying float vD;\n' +
        'void main(){ vec3 p = position; float n = sin(p.x*5.0+t*1.7)*sin(p.y*6.0+t*1.3)*sin(p.z*4.0+t*2.1); vD = n;\n' +
        ' p += normal * n * 0.09 * turb; vec4 mv = modelViewMatrix * vec4(p,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix*mv; }',
      fragmentShader: 'uniform vec3 col; uniform float t; varying vec3 vN; varying vec3 vV; varying float vD;\n' +
        'void main(){ float f = pow(1.0 - max(dot(vN, vV), 0.0), 2.2); float core = 0.35 + 0.65*smoothstep(-0.6, 1.0, vD);\n' +
        ' vec3 c = mix(col*0.35, col, core) + f * mix(col, vec3(1.0), 0.35) * 1.6; gl_FragColor = vec4(c, 0.92); }'
    }));
    g.add(core);
    var halo = c.h.glowSprite(COL.none, 3.4); g.add(halo);
    var inner = c.h.glowSprite('#ffffff', 0.9); inner.material.opacity = 0.35; g.add(inner);
    var rings = [], sats = [];
    for (var i = 0; i < 4; i++) {
      var r = 1.0 + i * 0.2, holder = new T.Group();
      holder.rotation.set(1.18 + i * 0.12, i * 0.55, i * 0.3); g.add(holder);
      var track = new T.Mesh(new T.TorusGeometry(r, 0.006, 6, 120), new T.MeshBasicMaterial({ color: '#4d2e76', transparent: true, opacity: 0.7 }));
      holder.add(track);
      var arc = new T.Mesh(new T.TorusGeometry(r, 0.014, 8, 120, 0.0001), new T.MeshBasicMaterial({ color: COL.ok, transparent: true, opacity: 0.95, blending: T.AdditiveBlending }));
      holder.add(arc);
      var sat = c.h.glowSprite(COL.ok, 0.28); holder.add(sat);
      rings.push({ holder: holder, arc: arc, sat: sat, r: r, frac: 0, shown: 0, spin: 0.08 + i * 0.03 });
    }
    S.rings = rings; S.uni = uni; S.halo = halo; S.T = T;
    apply();
    return {
      update: function (dt, t) {
        uni.t.value = t;
        var calm = S.state === 'ok' ? 0.35 : S.state === 'bad' ? 1.25 : S.state === 'open' ? 0.7 : 0.5;
        uni.turb.value += (calm - uni.turb.value) * Math.min(1, dt * 2);
        var pulse = S.state === 'open' ? 0.55 + 0.45 * Math.sin(t * 4) : 1;
        halo.material.opacity = 0.55 * pulse + 0.15;
        core.rotation.y += dt * 0.25; core.rotation.x = Math.sin(t * 0.3) * 0.2;
        for (var i = 0; i < rings.length; i++) {
          var R = rings[i]; R.holder.rotation.z += dt * R.spin;
          if (Math.abs(R.shown - R.frac) > 0.002) {   // the arc grows to the real % (a short ease), then stays
            R.shown += (R.frac - R.shown) * Math.min(1, dt * 3);
            R.arc.geometry.dispose(); R.arc.geometry = new T.TorusGeometry(R.r, 0.014, 8, 120, Math.max(0.0001, R.shown * Math.PI * 2));
          }
          var a = R.shown * Math.PI * 2; R.sat.position.set(Math.cos(a) * R.r, Math.sin(a) * R.r, 0);
        }
      },
      resize: function (wd, ht) { c.camera.aspect = wd / Math.max(1, ht); c.camera.position.z = wd < ht * 1.1 ? 6.6 : 5.6; c.camera.updateProjectionMatrix(); },
      dispose: function () { S.rings = []; S.uni = null; if (pp) pp.hidden = false; }
    };
  }
  /** the CSS / SVG poster: low power, reduced motion, no WebGL (never blank) */
  function reactorPoster(el) {
    var p = el.querySelector('.xc-rx-poster'); if (p) p.hidden = false;
    return function () { if (p) p.hidden = true; };
  }
  function apply() {   // the model -> the 3D (colour, rings)
    var col = COL[S.state] || COL.none;
    if (S.uni && S.T) { S.uni.col.value = new S.T.Color(col); if (S.halo) S.halo.material.color = new S.T.Color(col); }
    var T = S.W && S.W.tiles ? S.W.tiles.slice(0, 4) : [];
    for (var i = 0; i < S.rings.length; i++) {
      var R = S.rings[i], t = T[i], tone = !t || !t.has ? 'none' : t.room && t.room.lvl === 'bad' ? 'bad' : t.ring && t.ring.big === 'Ready' ? 'open' : 'ok';
      R.frac = t && t.has && t.ring && t.ring.frac != null ? Math.max(0, Math.min(1, t.ring.frac)) : 0;
      if (S.T) { R.arc.material.color = new S.T.Color(COL[tone]); R.sat.material.color = new S.T.Color(COL[tone]); R.sat.visible = !!(t && t.has); }
    }
    if (S.view && S.view.invalidate) S.view.invalidate(1200);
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
    var N = w.NQF, demo = !!(N && N.ctx.demo), W = S.W, F = W && W.fleet;
    var age = F && F.reportT ? Date.now() / 1000 - F.reportT : null, has = !!(F && F.today != null && (demo || age != null));
    E.age.className = 'xc-age ' + (demo ? 'demo' : W === null || !has ? 'none' : ageLvl(age));
    E.ageT.textContent = demo ? 'DEMO' : W === null ? '' : !has ? 'NO REPORT TODAY' : ago(age);
    E.age.setAttribute('aria-label', demo ? 'example numbers' : W === null ? 'loading' : !has ? 'no PC report from today' : 'PC report ' + ago(age));
    // loading = the static muted stand-in as wide as a number (no new, larger LCP); no report today = '—'
    E.big.className = 'xc-big ' + (has ? (F.todayLvl || 'none') : W === null ? 'none xc-stand' : 'none');
    decode(E.big, has ? F.todayText : W === null ? '\u2212$\u2014\u2014\u2014' : '—');
    E.big.setAttribute('aria-label', has ? 'Today across the accounts: ' + F.todayText : W === null ? 'Today: loading' : 'Today: no report from today');
    S.state = !has ? 'none' : tradeOpen() ? 'open' : F.todayLvl === 'bad' ? 'bad' : 'ok';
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
      box.appendChild(el('span', null, 'PASS ODDS' + (C.asOf ? ' · ' + String(C.asOf).slice(5) : '')));
    } else dash(box);
  }

  // ---------- the lanes behind the tiles (all after the first paint) ----------
  function brainMini() {
    var N = w.NQF, box = E.brainBox; if (!box || S.brain) return;
    if (!N.have || !N.have('brain')) { S.brain = false; dash(box); return; }
    S.brain = 'wait';
    (N.have('brainmini') ? N.addJs(N.base + 'x-brain-mini.js?v=2', false).then(function () { return w.NQX && w.NQX.brainMini; }) : N.need('brain')).then(function (B) {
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
    });
  }
  function reactor() {
    var G = w.NQX && w.NQX.gl, host = S.root && S.root.querySelector('.xc-rx-gl');
    if (!host) return;
    if (!G || typeof G.view !== 'function') { reactorPoster(host); return; }
    try { S.view = G.view(host, reactorSetup, { poster: reactorPoster }); } catch (e) { reactorPoster(host); }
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
    S.root = root; build(root); tilt(root); paint(); model();
    var late = function () { idle(function () {
      S.late = true; ports(); core(); brainMini(); features();
      var N = w.NQF; if (N.have && N.have('land')) N.addJs(N.base + 'x-worlds-land.js?v=1', true).then(null, function () { /* the plain ambient stays */ });   // worlds: the NQ landscape behind every section
      var go = function () { reactor(); };   // the 3D core once the shared engine is on the page (x-gl loads after the first paint)
      if (w.NQX && w.NQX.gl) go(); else { var n = 0, iv = setInterval(function () { if ((w.NQX && w.NQX.gl) || ++n > 40) { clearInterval(iv); go(); } }, 250); }
    }); };
    if (d.readyState === 'complete') late(); else w.addEventListener('load', late, { once: true });
    w.addEventListener('nq-bars', function () { var was = S.state; paint(); if (was !== S.state) apply(); });
    var Q = w.NQ_FEED; if (Q && Q.on) try { Q.on(function () { if (Date.now() / 1000 - S.at > 30) model(); }); } catch (e) { /* the 90 s tick below */ }
    setInterval(function () { if (d.hidden) return; if (Date.now() / 1000 - S.at > 90) model(); else paint(); }, 30000);
  }
  w.NQCMD = { paint: paint, refresh: model, state: function () { return S; } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { setTimeout(start, 0); }); else setTimeout(start, 0);
})();
