/* DASH v6 "Olympus Deck" (dash-frame 2026-12-03): the COMMAND overview (#nqfCmd in nq/v5.html). One glance = the state of the money.
 *  - the day $: the SAME model as the Accounts section (NQX.accounts.build over the same files its load() reads: home, business accounts /
 *    payday / forecast, the ROI ledger, the PC post): W.fleet.today, with the PC report's age. Nothing yet = "—" (never a stand-in $).
 *  - the verdict: x-frame's (GO / WAIT / HALT from the real gate rows with a fresh PC post; grey DONE / NO DATA / STALE otherwise).
 *  - 3 live tiles, each opens its section: Accounts (a ring per account, the Accounts model), Brain (NQX.brain.mini, the brain lane's own
 *    view), Data Ports (NQX.ports.health: "12/13 live"). A lane not on the site = "—" + "coming".
 * At most ~30 words on the screen. ES5 (Safari 16), textContent + SVG only, GET only, nothing stored. 3D: CSS tilt (off with reduced motion). */
(function () {
  'use strict';
  var w = window, d = document;
  if (w.NQCMD) return;
  var reduce = !!(w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var NS = 'http://www.w3.org/2000/svg';
  var S = { W: null, at: 0, busy: false, brain: null, ports: null, root: null };

  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function sv(tag, attrs) { var e = d.createElementNS(NS, tag); for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) e.setAttribute(k, attrs[k]); return e; }
  function ago(s) {
    if (s == null || !isFinite(s)) return '';
    s = Math.max(0, Math.round(s));
    return s < 90 ? 'live' : s < 3600 ? Math.round(s / 60) + ' min' : s < 172800 ? Math.round(s / 3600) + ' h' : Math.round(s / 86400) + ' d';
  }
  function ageLvl(s) { return s == null ? 'none' : s < 20 * 60 ? 'ok' : s < 3600 ? 'warn' : 'bad'; }

  // ---------- the Accounts model (the one place the account $ come from) ----------
  function loadSrc(ctx) {
    var F = ctx.feed, Q = w.NQ_FEED;
    var lite = Q && Q.latest ? Promise.race([Q.latest(), new Promise(function (r) { setTimeout(function () { r(null); }, 9000); })]).then(null, function () { return null; }) : Promise.resolve(null);
    return Promise.all([F.json('../home.json'), F.json('../business/accounts.json'), F.json('../business/payday.json'), F.json('../business/forecast.json'), F.json('./roi_ledger.json'), lite])
      .then(function (r) { return { home: r[0], biz: r[1], payday: r[2], forecast: r[3], ledger: r[4], lite: r[5] }; });
  }
  function model() {
    var N = w.NQF; if (!N || S.busy) return;
    S.busy = true;
    accounts().then(function (A) {
      if (!A || typeof A.build !== 'function') { S.W = false; draw(); return null; }
      var t = Date.now() / 1000, ctx = N.ctx;
      if (ctx.demo && A.demoFeed) { S.W = A.build(A.demoFeed(t), t); S.at = t; draw(); return null; }
      if (typeof A.summary === 'function') return A.summary(ctx.base).then(function (m) { S.W = fromSummary(m); S.at = Date.now() / 1000; draw(); }, function () { S.W = false; draw(); });
      return (typeof A.load === 'function' ? A.load(ctx.base) : loadSrc(ctx)).then(function (src) {
        try { S.W = A.build(src, Date.now() / 1000); } catch (e) { S.W = false; }
        S.at = Date.now() / 1000; draw();
      });
    }).then(function () { S.busy = false; }, function () { S.busy = false; S.W = false; draw(); });
  }

  /** the Accounts lane at once (lead 2026-12-03: the real day $ on screen < 1.5 s): its module straight away (modulepreload in the head),
   * not behind the kit or the idle callback; the same URL as the slot, so need('accounts') later reuses it. ONE rule: Accounts' summary(). */
  function accounts() {
    var N = w.NQF, X = w.NQX && w.NQX.accounts; if (X) return Promise.resolve(X);
    var slot = d.querySelector('[data-nqx="accounts"][data-src]'), src = slot && slot.getAttribute('data-src');
    if (!src || (N.have && !N.have('accounts'))) return N.need('accounts');
    return N.addJs(src, true).then(function () { return (w.NQX && w.NQX.accounts) || null; }, function () { return null; });
  }
  /** NQX.accounts.summary() (accounts a69846f4: the wall's own build()) -> the shape draw() reads */
  function fromSummary(m) {
    if (!m || typeof m !== 'object') return false;
    var stale = !!m.todayStale;   // accounts a17b58da: a report not from TODAY's CME trading day -> today null + todayStale (one rule for both screens)
    return { fleet: { today: stale ? null : m.today, todayText: m.todayText, todayLvl: m.todayLvl, reportT: m.reportT, stale: stale },
      tiles: (m.tiles || []).map(function (t) { var p = t.goalPct != null ? t.goalPct : t.roomPct;
        return { name: t.name, has: p != null, goalLabel: t.goalLabel, ring: { frac: p != null ? p / 100 : null, pct: p, big: t.goal }, room: { lvl: t.roomLvl } }; }) };
  }
  // ---------- drawing ----------
  function chip(ageS, demo) {
    var c = el('span', 'xc-age ' + (demo ? 'demo' : ageLvl(ageS)));
    c.appendChild(el('i')); if (demo || ageS != null) c.appendChild(d.createTextNode(demo ? 'DEMO' : ago(ageS)));   // no report: a grey dot (the red card says it once)
    c.setAttribute('aria-label', demo ? 'example numbers' : ageS == null ? 'no PC report' : 'PC report ' + ago(ageS));
    return c;
  }
  function tile(cls, tab, label, aria) {
    var a = el('a', 'xc-tile nqf-tilt ' + cls); a.href = '#' + tab; a.setAttribute('aria-label', aria);
    var h = el('span', 'xc-tl', label); a.appendChild(h);
    return a;
  }
  function ring(frac, tone) {
    var s = sv('svg', { viewBox: '0 0 44 44', 'aria-hidden': 'true', class: 'xc-ring ' + tone }), r = 18, c = 2 * Math.PI * r;
    s.appendChild(sv('circle', { cx: 22, cy: 22, r: r, class: 'xc-rt' }));
    var f = sv('circle', { cx: 22, cy: 22, r: r, class: 'xc-rf', 'stroke-dasharray': (c * Math.max(0, Math.min(1, frac || 0))).toFixed(1) + ' ' + c.toFixed(1), transform: 'rotate(-90 22 22)' });
    s.appendChild(f); return s;
  }
  function shortName(n) { var x = String(n || '').replace(/^MFFU\s+/i, '').split(/\s+/); return x.length > 1 && /^\d|^#/.test(x[1]) ? x[0] + ' ' + x[1] : x[0]; }
  function draw() {
    var root = S.root; if (!root) return;
    var N = w.NQF, demo = !!(N && N.ctx.demo), W = S.W, F = W && W.fleet, V = (N && N.verdictNow && N.verdictNow()) || null;
    root.textContent = '';
    // the hero: today's $ (Accounts' total), its age
    var hero = el('div', 'xc-hero nqf-tilt'), top = el('div', 'xc-ht'), V0 = V;
    top.appendChild(el('span', 'xc-k', 'Today'));
    var age = F && F.reportT ? Date.now() / 1000 - F.reportT : null;
    var has = F && F.today != null && (demo || age != null); void V0;
    top.appendChild(W === null ? el('span', 'xc-age none', 'loading') : has || demo ? chip(age, demo) : el('span', 'xc-age none', 'no report today'));
    hero.appendChild(top);
    // loading: a muted digit-free stand-in as wide as the number (motion: the real value is not a new, larger LCP); no report today: '—'
    var big = el('b', 'xc-big ' + (has ? (F.todayLvl || 'none') : W === null ? 'none xc-stand' : 'none'), has ? F.todayText : W === null ? '\u2212$\u2014\u2014\u2014' : '—');
    big.setAttribute('aria-label', has ? 'Today across the accounts: ' + F.todayText : W === null ? 'Today: loading' : 'Today: no report from today');
    var M = w.NQX && w.NQX.motion, prev = S.lastBig;
    if (has && prev && prev !== F.todayText && !reduce && !(M && M.tick)) big.classList.add('xc-tick');
    S.lastBig = has ? F.todayText : null;
    hero.appendChild(big);
    if (has && prev && prev !== F.todayText && M && typeof M.tick === 'function') try { M.tick(big, prev, F.todayText); } catch (e) { /* plain text stays */ }
    // critic r3: one hero size with or without a number (no empty card, no layout jump when the number lands)
    root.appendChild(hero);
    // the tiles
    var grid = el('div', 'xc-grid');
    var ta = tile('xc-acc', 'accounts', 'Accounts', 'Accounts: open the section'), rings = el('div', 'xc-rings');
    var T = W && W.tiles ? W.tiles.slice(0, 4) : [];
    if (!T.length) rings.appendChild(el('span', 'xc-none', W === null ? '—' : '—'));
    T.forEach(function (t) {
      var c = el('span', 'xc-r'), frac = t.ring && t.ring.frac != null ? t.ring.frac : 0, tone = !t.has ? 'none' : t.room && t.room.lvl === 'bad' ? 'bad' : t.ring && t.ring.big === 'Ready' ? 'gold' : 'ok';
      c.appendChild(ring(frac, tone));
      c.appendChild(el('em', null, t.ring && t.ring.pct != null && t.has ? t.ring.pct + '%' : '—'));
      c.appendChild(el('small', null, shortName(t.name)));
      if (t.goalLabel) c.appendChild(el('small', 'xc-gl', 'to ' + t.goalLabel));
      rings.appendChild(c);
    });
    ta.appendChild(rings); grid.appendChild(ta);
    var tb = tile('xc-brain', 'brain', 'Brain', 'Brain: open the section'), bx = el('div', 'xc-mini');
    tb.appendChild(bx); grid.appendChild(tb);
    var tp = tile('xc-ports', 'ports', 'Data Ports', 'Data Ports: open the section'), pv = el('div', 'xc-pv');
    var P = S.ports;
    if (P && P.live != null && P.total != null) {
      pv.appendChild(el('b', P.live === P.total ? 'ok' : P.live >= P.total - 1 ? 'warn' : 'bad', P.live + '/' + P.total));
      pv.appendChild(el('span', null, 'live'));
      var bar = el('i', 'xc-pbar'), fill = el('i'); fill.style.transform = 'scaleX(' + Math.max(0, Math.min(1, P.live / P.total)).toFixed(3) + ')'; bar.appendChild(fill); pv.appendChild(bar);
    } else { pv.appendChild(el('b', 'none', '—')); pv.appendChild(el('span', null, S.ports === false ? 'coming' : '')); }
    tp.appendChild(pv); grid.appendChild(tp);
    root.appendChild(grid);
    brainMini(bx);
    root.setAttribute('data-state', W ? 'live' : W === false ? 'none' : 'wait');
    var day = d.getElementById('nqfDay');   // the top bar's day chip (the other sections): the same number, never on Command twice
    if (day) { day.hidden = false; day.setAttribute('data-none', has ? '0' : '1'); day.className = 'nqf-day ' + (has ? (F.todayLvl || 'none') : 'none'); day.querySelector('b').textContent = has ? F.todayText : '—';
      day.querySelector('small').textContent = has ? (demo ? 'DEMO' : ago(age)) : ''; day.setAttribute('aria-label', has ? 'Today: ' + F.todayText + (demo ? ' (example)' : ', ' + ago(age)) : 'Today: no numbers yet. Opens Command'); }
  }
  function brainMini(box) {   // brain's small classic file (x-brain-mini.js, no WebGL), on idle after the first paint; the tile opens #brain
    if (S.brain && S.brain.el) { box.appendChild(S.brain.el); return; }
    if (S.brain === false) { box.appendChild(el('b', 'none', '—')); box.appendChild(el('span', null, 'coming')); return; }
    box.appendChild(el('b', 'none', '—'));
    if (S.brain === 'wait' || !S.late) return;
    S.brain = 'wait';
    var N = w.NQF, src = N.base ? N.base + 'x-brain-mini.js?v=2' : 'x-brain-mini.js?v=2';
    if (!N.have || !N.have('brain')) { S.brain = false; draw(); return; }
    // brain's small file when the site ships it (data-have 'brainmini'), else the brain lane's own mini(): still after the first paint
    (N.have('brainmini') ? N.addJs(src, false).then(function () { return w.NQX && w.NQX.brainMini; }) : N.need('brain')).then(function (B) {
      if (!B || typeof B.mini !== 'function') { S.brain = false; draw(); return; }
      var host = el('div', 'xc-brainhost');
      try { var h = B.mini(host, N.ctx); S.brain = { el: host, h: h }; } catch (e) { S.brain = false; }
      draw();
    }, function () { S.brain = false; draw(); });
  }
  function ports() {
    w.NQF.need('ports').then(function (P) {
      if (!P || typeof P.health !== 'function') { S.ports = false; draw(); return; }
      Promise.resolve(P.health(w.NQF.ctx)).then(function (h) { S.ports = h && typeof h === 'object' ? h : false; draw(); }, function () { S.ports = false; draw(); });
    });
  }

  // ---------- 3D: a card leans toward the finger (CSS perspective; off with reduced motion) ----------
  function tilt(root) {
    if (reduce) return;
    var M = w.NQX && w.NQX.motion; if (M && typeof M.tilt === 'function') { root.setAttribute('data-nqf-mtilt', '1'); }
    root.addEventListener('pointermove', function (e) {
      var c = e.target.closest && e.target.closest('.nqf-tilt'); if (!c || e.pointerType === 'touch' && !e.isPrimary) return;
      var r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
      c.style.transform = 'perspective(900px) rotateX(' + (-y * 6).toFixed(2) + 'deg) rotateY(' + (x * 7).toFixed(2) + 'deg) translateZ(0)';
    }, { passive: true });
    var off = function (e) { var c = e.target.closest && e.target.closest('.nqf-tilt'); if (c) c.style.transform = ''; };
    root.addEventListener('pointerleave', off, true); root.addEventListener('pointerup', off, true); root.addEventListener('pointercancel', off, true);
  }

  function start() {
    var root = d.getElementById('nqfCmd'); if (!root || !w.NQF) return;
    S.root = root; tilt(root);
    // the Olympus veil hides main#app until OLYMPUS.ready(); nq.js (which called it) loads after the load event, so the veil kept the page
    // invisible until ~2 s (motion: LCP). Command is truthful ('—' / stand-ins), so lift the veil once it is painted.
    (w.requestAnimationFrame || setTimeout)(function () { try { var O = w.OLYMPUS; if (O && typeof O.ready === 'function') O.ready(); } catch (e) { /* the veil's own 12 s fallback */ } });
    draw(); model();
    var late = function () { (w.requestIdleCallback || function (f) { setTimeout(f, 400); })(function () { S.late = true; ports(); draw(); }, { timeout: 2500 }); };   // Accounts' summary, Ports' health, the brain mini: after the first paint (motion budget)   // after the first paint (ports' ask: not in the LCP path)
    if (d.readyState === 'complete') late(); else w.addEventListener('load', late, { once: true });
    w.addEventListener('nqf:verdict', draw);
    var Q = w.NQ_FEED; if (Q && Q.on) try { Q.on(function () { if (Date.now() / 1000 - S.at > 30) model(); }); } catch (e) { /* the 90 s tick below */ }
    setInterval(function () { if (d.hidden) return; if (Date.now() / 1000 - S.at > 90) model(); else draw(); }, 30000);
  }
  w.NQCMD = { draw: draw, refresh: model, state: function () { return S; } };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', function () { setTimeout(start, 0); }); else setTimeout(start, 0);
})();
