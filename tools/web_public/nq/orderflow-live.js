// ORDER FLOW LIVE page (h8-ofpage 2026-12-02): renders window.OFLIVE.page({strip, days, lite}). textContent / createElementNS only;
// GET only (of_strip.json, of_days.json from this site + the shared NQ feed for the PC report). Sends nothing, stores nothing.
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg', O = window.OFLIVE, NQF = window.NQ_FEED;
  var S = { strip: null, days: null, lite: null, gotFile: false, gotPc: false, pick: null };
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function sv(tag, a) { var e = document.createElementNS(NS, tag); Object.keys(a || {}).forEach(function (k) { e.setAttribute(k, String(a[k])); }); return e; }
  function chip(id, text, level) { var c = $(id); c.textContent = text; c.setAttribute('data-level', level); }

  function cvdChart(F) {
    var box = $('cvdChart'); box.textContent = '';
    if (!F.ok) { box.appendChild(el('p', 'empty', 'No bars to draw yet.')); return null; }
    var W = 360, H = 170, g = O.lineGeom(F.pts.map(function (p) { return p.v; }), W, H, 8);
    var s = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, preserveAspectRatio: 'none', class: 'cvd', 'aria-hidden': 'true' });
    var defs = sv('defs'), gr = sv('linearGradient', { id: 'cvdFill', x1: 0, y1: 0, x2: 0, y2: 1 });
    gr.appendChild(sv('stop', { offset: 0, 'stop-color': '#9d59ee', 'stop-opacity': 0.45 })); gr.appendChild(sv('stop', { offset: 1, 'stop-color': '#9d59ee', 'stop-opacity': 0 }));
    defs.appendChild(gr); s.appendChild(defs);
    s.appendChild(sv('line', { x1: 0, x2: W, y1: g.zeroY, y2: g.zeroY, class: 'zero' }));
    var last = g.pts[g.pts.length - 1], first = g.pts[0];
    s.appendChild(sv('path', { d: g.d + 'L' + last.x + ' ' + g.zeroY + 'L' + first.x + ' ' + g.zeroY + 'Z', fill: 'url(#cvdFill)', class: 'area' }));
    s.appendChild(sv('path', { d: g.d, class: 'ln' + (F.delta >= 0 ? ' up' : ' dn') }));
    var cur = sv('line', { x1: last.x, x2: last.x, y1: 0, y2: H, class: 'cur' });
    s.appendChild(cur);
    box.appendChild(s);
    var dot = el('i', 'dot'); box.appendChild(dot);
    return { g: g, W: W, H: H, cur: cur, dot: dot };
  }
  function pickBar(F, ch, i) {
    if (!F.ok || !ch) { $('cvdRead').textContent = ''; return; }
    var k = Math.max(0, Math.min(F.pts.length - 1, i)), p = F.pts[k], q = ch.g.pts[k];
    ch.cur.setAttribute('x1', q.x); ch.cur.setAttribute('x2', q.x);
    ch.dot.style.left = (q.x / ch.W * 100) + '%'; ch.dot.style.top = (q.y / ch.H * 100) + '%';
    $('cvdRead').textContent = p.t + ' ET · CVD ' + O.signed(p.v) + ' · bar delta ' + O.signed(p.d) + (p.c != null ? ' · close ' + O.px(p.c) : '');
  }
  function levelList(id, list, empty, kind) {
    var ul = $(id); ul.textContent = '';
    if (!list.length) { ul.appendChild(el('li', 'none', empty)); return; }
    list.forEach(function (x, i) {
      var li = el('li', 'lv'); li.setAttribute('data-who', x.who); li.setAttribute('data-kind', kind);
      li.appendChild(el('b', 'rk', String(i + 1)));
      var tx = el('div', 'tx'); tx.appendChild(el('span', 'a', x.text)); tx.appendChild(el('span', 'b', x.sub)); li.appendChild(tx);
      ul.appendChild(li);
    });
  }
  function histChart(H) {
    var box = $('histChart'); box.textContent = '';
    if (!H.ok) { box.appendChild(el('p', 'empty', 'No recorded days on the site yet (of_days.json).')); return; }
    var W = 360, Hh = 150, bars = O.barGeom(H.rows.map(function (r) { return r.d; }), W, Hh, 4), ln = O.lineGeom(H.rows.map(function (r) { return r.cv; }), W, Hh, 8);
    var s = sv('svg', { viewBox: '0 0 ' + W + ' ' + Hh, preserveAspectRatio: 'none', class: 'hbars', 'aria-hidden': 'true' });
    s.appendChild(sv('line', { x1: 0, x2: W, y1: Hh / 2, y2: Hh / 2, class: 'zero' }));
    bars.forEach(function (b, i) { var r = sv('rect', { x: b.x, y: b.y, width: b.w, height: b.h, rx: 1, class: b.up ? 'bu' : 'bd' }); var t = sv('title'); t.textContent = H.rows[i].day + ': ' + O.signed(H.rows[i].d); r.appendChild(t); s.appendChild(r); });
    s.appendChild(sv('path', { d: ln.d, class: 'ln hl' }));
    box.appendChild(s);
    var ax = el('div', 'axis'); ax.appendChild(el('span', null, H.rows[0].dayText)); ax.appendChild(el('span', null, H.rows[H.rows.length - 1].dayText)); box.appendChild(ax);
  }
  function render() {
    var M = O.page({ strip: S.strip, days: S.days, lite: S.lite });
    var F = M.flow;
    $('heroDay').textContent = F.ok ? F.dayText + "'s delta" : 'Delta';
    chip('dayChip', S.gotFile ? M.chip.text : 'Loading...', S.gotFile ? M.chip.level : 'warn');
    $('delta').textContent = F.ok ? F.deltaText : '-';
    $('hero').setAttribute('data-dir', F.ok ? (F.delta > 0 ? '1' : F.delta < 0 ? '-1' : '0') : '0');
    $('deltaLine').textContent = F.ok ? F.line : (S.gotFile ? 'No order-flow day has reached the site yet.' : 'Reading the order flow...');
    chip('pcChip', S.gotPc ? M.pc.text : 'PC: checking...', S.gotPc ? M.pc.level : 'warn');
    $('cvdRange').textContent = F.ok ? F.first + ' - ' + F.last + ' ET' : '';
    var ch = cvdChart(F), sc = $('cvdScrub');
    sc.disabled = !F.ok; sc.max = F.ok ? String(F.pts.length - 1) : '0';
    var k = S.pick == null || !F.ok || S.pick > F.pts.length - 1 ? (F.ok ? F.pts.length - 1 : 0) : S.pick;
    sc.value = String(k); sc.oninput = function () { S.pick = +sc.value; pickBar(F, ch, S.pick); };
    pickBar(F, ch, k);
    levelList('absList', F.ok ? F.absorb : [], F.ok ? 'No absorption at a bar extreme on this day.' : 'No day yet.', 'abs');
    levelList('imbList', F.ok ? F.imbal : [], F.ok ? 'No strong imbalance level (one side 2x the other) on this day.' : 'No day yet.', 'imb');
    var P = M.sim;
    $('sim').setAttribute('data-status', P.status || 'paper'); $('sim').setAttribute('data-reported', P.reported ? '1' : '0');
    chip('simChip', S.gotPc ? (P.statusWord || 'paper') + (P.run ? ' · ' + P.run : '') : 'checking...', P.status === 'yes' ? 'ok' : P.status === 'shelved' ? 'bad' : 'warn');
    $('simN').textContent = P.reported ? P.nText : 'not reported';
    $('simPf').textContent = P.pfText; $('simPf').setAttribute('data-tone', P.pfTone || 'grey');
    $('simUsd').textContent = P.netText; $('simUsd').setAttribute('data-sign', P.net > 0 ? '1' : P.net < 0 ? '-1' : '0');
    $('simFill').style.width = Math.round((P.fill || 0) * 100) + '%';
    $('simTrack').setAttribute('aria-label', 'Sim trades: ' + (P.nText || '0 of 30'));
    $('simToday').textContent = S.gotPc ? P.today : '';
    var ul = $('simLeft'); ul.textContent = ''; (S.gotPc ? P.left || [] : []).forEach(function (t) { ul.appendChild(el('li', null, t)); });
    var H = M.hist;
    $('histLine').textContent = H.ok ? H.line : 'No recorded days yet.';
    $('histSub').textContent = H.ok ? H.n + ' days' : '';
    histChart(H);
    $('note').textContent = M.note;
  }
  function getJson(url) {
    return fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function loadFiles() {
    Promise.all([getJson('of_strip.json'), getJson('of_days.json')]).then(function (a) {
      S.strip = a[0] || S.strip; S.days = a[1] || S.days; S.gotFile = true; render();
    });
  }
  function loadPc() {
    if (NQF) { NQF.latest().then(function (j) { S.gotPc = true; if (j) S.lite = j; render(); }, function () { S.gotPc = true; render(); }); return; }
    if (!window.PC_FEED) { S.gotPc = true; render(); return; }
    window.PC_FEED.fetchLatest({ feedUrl: new URL('../status_feed.json', location.href).href })
      .then(function (j) { S.gotPc = true; S.lite = j || null; render(); }, function () { S.gotPc = true; render(); });
  }
  render();
  if (NQF) { var first = NQF.cached(); if (first) { S.lite = first; render(); } NQF.on(function (j) { S.lite = j || S.lite; S.gotPc = true; render(); }); }
  loadFiles(); loadPc();
  setInterval(function () { if (document.visibilityState !== 'hidden') { loadFiles(); if (!NQF) loadPc(); } }, 5 * 60000);
})();
