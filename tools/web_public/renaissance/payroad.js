/* THE ROAD TO THE FIRST PAYOUT (team wave 12-25, lane t-money). One line, real $, on every [data-payroad]:
 *   floor (the account closes) -> today -> the first payout -> the next one.
 * Every number and the odds sentence come from business/goals.json (tools/money/goals_build.py): the funded account's line in `now`,
 * the `pay1` milestone, `hold.until` and the next dated step in `week`. The only sum made here: floor = profit - room.
 * A line that no longer reads this way is shown as plain text, never guessed. Text goes in through textContent.
 * Motion: the light runs from the floor to today once per app open (OlyOnce / the same sessionStorage key), then the canvas is still.
 *   <link rel="stylesheet" href="../renaissance/payroad.css"> <section data-payroad></section> <script src="payroad.js" defer></script>
 *   data-payroad="lite" = without the odds and the next date. window.PAYROAD = { parse, next, ready } for the tests. */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement, SRC = (D.currentScript && D.currentScript.src) || location.href;
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  function el(t, c, x) { var e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }
  function n(s) { return s == null ? null : parseFloat(String(s).replace(/,/g, '')); }
  function usd(v) { return (v < 0 ? '\u2212$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US'); }
  function etToday() { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date()); } catch (e) { return new Date().toISOString().slice(0, 10); } }
  function day(s, wd) { var p = String(s).split('-').map(Number); return (wd ? WD[new Date(Date.UTC(p[0], p[1] - 1, p[2])).getUTCDay()] + ' ' : '') + MON[p[1] - 1] + ' ' + p[2]; }

  /* the funded account's line -> its numbers, or null when the wording changed */
  function parse(G) {
    var row = ((G && G.now) || []).filter(function (r) { return r && r[2] === 'funded' && /First payout:/.test(r[1]); })[0];
    var pay = ((G && G.ladder) || []).filter(function (m) { return m.id === 'pay1'; })[0] || null;
    if (!row || !pay || pay.status === 'done') return null;
    var t = String(row[1]), b = /^(-?)\$([\d,.]*\d)/.exec(t), r = /\$([\d,.]*\d) of room/.exec(t), f = /First payout: \$([\d,.]*\d) at \$([\d,.]*\d)/.exec(t);
    if (!b || !r || !f) return null;
    var go = /\(\$([\d,.]*\d) to go\)/.exec(t), th = /Then \$([\d,.]*\d) at \$([\d,.]*\d)/.exec(t), as = /\[([^\]]+)\]/.exec(t), od = /\bIf [A-Z][^]*$/.exec(pay.detail || '');
    var now = n(b[2]) * (b[1] ? -1 : 1), goal = n(f[2]), x = { name: String(row[0]), now: now, room: n(r[1]), floor: now - n(r[1]), ask: n(f[1]), goal: goal,
      togo: go ? n(go[1]) : Math.max(0, goal - now), then: th ? { ask: n(th[1]), at: n(th[2]) } : null, asof: as ? as[1] : '', odds: od ? od[0] : String(pay.detail || '') };
    return x.goal > x.floor ? x : null;
  }
  /* the next dated step from today on: { date, text } (the reason, not the how: the steps are on Goals) */
  function next(G, today) {
    var w = ((G && G.week) || []).filter(function (s) { return s && s.date >= today && !s.auto; }).sort(function (a, b) { return a.date < b.date ? -1 : 1; })[0];
    if (!w) return null;
    var why = String(w.why || w.what || '').split(/(?<=\.)\s+/);
    return { date: w.date, text: why.slice(0, 2).join(' ') };
  }

  /* ------------------------------------------------------------------ the line */
  function bez(t, w, h) {
    var P = [[24, h - 40], [w * .66, h - 14], [w * .26, h * .40], [w - 34, 40]], u = 1 - t;
    return [0, 1].map(function (k) { return u * u * u * P[0][k] + 3 * u * u * t * P[1][k] + 3 * u * t * t * P[2][k] + t * t * t * P[3][k]; });
  }
  function build(w, h) {                                       /* points at equal steps along the line, so $ are even along it */
    var raw = [], L = [0], i, N = 400, M = 240, out = [];
    for (i = 0; i <= N; i++) { raw.push(bez(i / N, w, h)); if (i) L.push(L[i - 1] + Math.hypot(raw[i][0] - raw[i - 1][0], raw[i][1] - raw[i - 1][1])); }
    var j = 0;
    for (i = 0; i <= M; i++) { var s = L[N] * i / M; while (j < N - 1 && L[j + 1] < s) j++; var k = (s - L[j]) / (L[j + 1] - L[j] || 1);
      out.push([raw[j][0] + (raw[j + 1][0] - raw[j][0]) * k, raw[j][1] + (raw[j + 1][1] - raw[j][1]) * k]); }
    return out;
  }
  function rgb(c) { var m = /^#([\da-f]{6})$/i.exec(c.trim()); if (!m) return [192, 132, 252]; var v = parseInt(m[1], 16); return [v >> 16, v >> 8 & 255, v & 255]; }
  function paint(cv, X, box, k) {
    var w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return;
    var dpr = Math.min(3, W.devicePixelRatio || 1); if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    var g = cv.getContext('2d'), cs = getComputedStyle(box), A = rgb(cs.getPropertyValue('--pr-acc')), light = H.getAttribute('data-scheme') === 'light';
    var line = cs.getPropertyValue('--pr-line').trim(), road = cs.getPropertyValue('--pr-road').trim(), ink = cs.getPropertyValue('--pr-ink').trim();
    var c = function (a) { return 'rgba(' + A[0] + ',' + A[1] + ',' + A[2] + ',' + a + ')'; };
    var P = cv._p && cv._w === w ? cv._p : (cv._w = w, cv._p = build(w, h)), M = P.length - 1, at = X.at, i;
    var wide = function (t) { return 30 * Math.pow(1 - t, 1.25) + 5; }, nrm = function (i) { var a = P[Math.max(0, i - 1)], b = P[Math.min(M, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l]; };
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h); g.lineCap = 'round'; g.lineJoin = 'round';
    /* the road bed: wide near you, narrow far away */
    var up = [], dn = [];
    for (i = 0; i <= M; i++) { var q = nrm(i), r = wide(i / M); up.push([P[i][0] + q[0] * r, P[i][1] + q[1] * r * .55]); dn.push([P[i][0] - q[0] * r, P[i][1] - q[1] * r * .55]); }
    g.beginPath(); up.concat(dn.slice().reverse()).forEach(function (p, i) { if (i) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); }); g.closePath(); g.fillStyle = road; g.fill();
    [up, dn].forEach(function (e) { g.beginPath(); e.forEach(function (p, i) { if (i) g.lineTo(p[0], p[1]); else g.moveTo(p[0], p[1]); }); g.strokeStyle = line; g.lineWidth = 1; g.stroke(); });
    /* still to go: one mark every $100 */
    for (var v = Math.ceil(X.floor / 100) * 100; v <= X.end; v += 100) { var t = at(v); if (t <= X.tNow || t > 1) continue; var p = P[Math.round(t * M)];
      g.beginPath(); g.arc(p[0], p[1], 2.4 - 1.4 * t, 0, 7); g.fillStyle = v <= X.goal ? c(light ? .75 : .7) : line; g.fill(); }
    /* the way already made: one line of light, thinner with distance */
    var end = Math.max(1, Math.round(X.tNow * k * M));
    [[16, light ? .07 : .10], [8, light ? .14 : .22], [3.6, 1]].forEach(function (s) {
      for (i = 1; i <= end; i++) { var f = i / M; g.beginPath(); g.moveTo(P[i - 1][0], P[i - 1][1]); g.lineTo(P[i][0], P[i][1]); g.lineWidth = s[0] * (1 - .55 * f);
        g.strokeStyle = s[1] === 1 ? c(.35 + .65 * i / end) : c(s[1] * i / end); g.lineCap = s[1] === 1 ? 'round' : 'butt'; g.stroke(); }
    });
    var e = P[end], gl = g.createRadialGradient(e[0], e[1], 0, e[0], e[1], 26); gl.addColorStop(0, c(light ? .28 : .5)); gl.addColorStop(1, c(0));
    g.fillStyle = gl; g.beginPath(); g.arc(e[0], e[1], 26, 0, 7); g.fill(); g.fillStyle = light ? c(1) : '#fff'; g.beginPath(); g.arc(e[0], e[1], 5, 0, 7); g.fill();
    /* the floor (a bar across the road) and the two payout gates */
    var bar = function (t, col, tall) { var i = Math.round(t * M), q = nrm(i), r = wide(t); g.strokeStyle = col; g.lineWidth = 2;
      g.beginPath(); g.moveTo(P[i][0] + q[0] * r, P[i][1] + q[1] * r * .55); g.lineTo(P[i][0] - q[0] * r, P[i][1] - q[1] * r * .55); g.stroke();
      if (tall) { var b = g.createLinearGradient(0, P[i][1], 0, P[i][1] - tall); b.addColorStop(0, col); b.addColorStop(1, c(0)); g.strokeStyle = b; g.beginPath(); g.moveTo(P[i][0], P[i][1]); g.lineTo(P[i][0], P[i][1] - tall); g.stroke(); } };
    bar(0, cs.getPropertyValue('--pr-risk').trim(), 0); bar(X.tGoal, c(1), 34); if (X.then) bar(1, ink, 0);
    return P;
  }
  function place(stage, tag, p, dx, dy) {                      /* a label near its point, always inside the stage */
    var w = stage.clientWidth, h = stage.clientHeight, a = tag.offsetWidth, b = tag.offsetHeight;
    tag.style.left = Math.max(16, Math.min(w - a - 16, p[0] + dx * a)) + 'px'; tag.style.top = Math.max(0, Math.min(h - b, p[1] + dy)) + 'px';
  }

  function once(name) {
    if (W.OlyOnce) return !W.OlyOnce.instant && W.OlyOnce.first(name);
    try { var K = 'oly.once.' + name; if (sessionStorage.getItem(K)) return false; sessionStorage.setItem(K, '1'); return true; } catch (e) { return false; }
  }
  function still() { return !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) || H.getAttribute('data-oly-tier') === 'off'; }

  function draw(box, G) {
    box.setAttribute('data-oc-keep', '');
    var X = parse(G), lite = box.getAttribute('data-payroad') === 'lite', today = etToday(), hold = G && G.hold && G.hold.until, nx = next(G, today);
    box.textContent = ''; box.classList.add('payroad');
    var top = el('div', 'pr-top'); top.appendChild(el('h2', '', 'Your first payout'));
    if (hold && hold > today) top.appendChild(el('span', 'pr-chip', 'Trading paused to ' + day(hold)));
    box.appendChild(top);
    if (!X) {                                                  /* the honest plain version */
      var m = ((G && G.ladder) || []).filter(function (s) { return s.status === 'next'; })[0];
      box.classList.add('is-flat'); box.appendChild(el('p', 'pr-sub', m ? m.what : 'The plan file did not load. Your entries on this page still work.'));
      if (m) box.appendChild(el('p', 'pr-odds', m.detail || '')); return;
    }
    var big = el('p', 'pr-big'); big.appendChild(el('span', '', X.togo > 0 ? usd(X.togo) : 'Reached')); big.appendChild(el('small', '', X.togo > 0 ? 'to go' : 'check the payout rules'));
    box.appendChild(big);
    box.appendChild(el('p', 'pr-sub', X.name.replace(/\s*\(.*\)$/, '') + '\u2019s funded account pays its first ' + usd(X.ask) + ' at ' + usd(X.goal) + ' profit.'));
    X.end = X.then ? X.then.at : X.goal * 1.15;
    X.at = function (v) { return Math.max(0, Math.min(1, (v - X.floor) / (X.end - X.floor))); };
    X.tNow = Math.max(.02, X.at(X.now)); X.tGoal = X.at(X.goal);
    var stage = el('div', 'pr-stage'), cv = el('canvas'); stage.setAttribute('role', 'img');
    stage.setAttribute('aria-label', 'The road: closes at ' + usd(X.floor) + ', now ' + usd(X.now) + ', first payout at ' + usd(X.goal) + (X.then ? ', then ' + usd(X.then.ask) + ' at ' + usd(X.then.at) : ''));
    var tag = function (cls, a, b) { var t = el('div', 'pr-tag ' + cls); t.appendChild(el('b', '', a)); t.appendChild(el('span', '', b)); stage.appendChild(t); return t; };
    stage.appendChild(cv);
    var tf = tag('is-floor', usd(X.floor), 'account closes'), tn = tag('is-now', usd(X.now), 'now'), tg = tag('is-goal', usd(X.goal), 'first ' + usd(X.ask)), te = X.then ? tag('is-end', usd(X.then.at), 'then ' + usd(X.then.ask)) : null;
    box.appendChild(stage);
    if (!lite) {
      var od = el('p', 'pr-odds'); X.odds.split(/(\d+ in 100|\d+ and \d+ in 100)/).forEach(function (s, i) { od.appendChild(i % 2 ? el('b', '', s) : D.createTextNode(s)); }); box.appendChild(od);
      if (nx) { var a = el('a', 'pr-next'); a.href = new URL('../business/goals.html#weekH', SRC).href; a.appendChild(el('b', '', 'Next date: ' + day(nx.date, true))); a.appendChild(el('span', '', nx.text)); a.appendChild(el('i')); box.appendChild(a); }
    }
    if (X.asof) box.appendChild(el('p', 'pr-asof', X.asof + (/last report/i.test(X.asof) ? ', not live' : '')));
    var k = 1, all = function () {
      var P = paint(cv, X, box, k); if (!P) return; var M = P.length - 1;
      place(stage, tf, P[0], -.15, -62); place(stage, tn, P[Math.round(X.tNow * M)], -.4, -58);
      place(stage, tg, P[Math.round(X.tGoal * M)], 0, 14); if (te) place(stage, te, P[M], -.8, 12);
      /* when today is near the floor or the goal the labels would meet: today steps under the line, the floor's drops its words */
      if (X.tNow < .45 || tn.offsetLeft < tf.offsetLeft + tf.offsetWidth + 8 && Math.abs(tn.offsetTop - tf.offsetTop) < 38) place(stage, tn, P[Math.round(X.tNow * M)], .1, 12);
    };
    all(); if (D.fonts && D.fonts.ready) D.fonts.ready.then(all);
    if (W.ResizeObserver) new ResizeObserver(all).observe(stage); else W.addEventListener('resize', all);
    new MutationObserver(all).observe(H, { attributes: true, attributeFilter: ['data-scheme'] });
    if (still() || !W.IntersectionObserver || !once('payroad')) return;
    k = 0; box.classList.add('is-drawing'); all();
    var io = new IntersectionObserver(function (es) {
      if (!es.some(function (e) { return e.isIntersecting; })) return; io.disconnect();
      var t0 = 0, step = function (t) {
        if (H.classList.contains('oly-intro-on')) { W.requestAnimationFrame(step); return; }
        if (!t0) t0 = t; var u = Math.min(1, (t - t0) / 900); k = 1 - Math.pow(1 - u, 3); paint(cv, X, box, k);
        if (u < 1) W.requestAnimationFrame(step); else box.classList.remove('is-drawing');
      }; W.requestAnimationFrame(step);
    }, { threshold: .2 }); io.observe(stage);
  }

  var api = W.PAYROAD = { parse: parse, next: next, ready: false };
  /* estimates on a page were worked out as if trading ran on: say so while it is paused (goals.json hold.until) */
  function hold(p, G) {
    var u = G && G.hold && /^\d{4}-\d\d-\d\d$/.test(G.hold.until || '') ? G.hold.until : ''; if (!u || u <= etToday()) return;
    p.textContent = 'Trading is paused to ' + day(u) + '. The dates and $ below were worked out before that and will move later.'; p.hidden = false;
  }
  /* the folds: a key figure in the row (copied from the page's own element), a link to an id inside opens it, charts re-measure */
  function folds() {
    [].forEach.call(D.querySelectorAll('[data-fv]'), function (v) {
      var src = D.querySelector(v.getAttribute('data-fv')); if (!src) return;
      var put = function () { var t = src.textContent.trim(); v.textContent = t.length > 1 && t.length < 32 ? t : ''; };
      put(); new MutationObserver(put).observe(src, { childList: true, characterData: true, subtree: true });
    });
    var open = function () {
      var t = /^#[\w-]+$/.test(location.hash) && D.getElementById(location.hash.slice(1)); if (!t) return;
      for (var d = t.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true; t.scrollIntoView();
    };
    W.addEventListener('hashchange', open); open();
    D.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[href^="#"]'); if (a && a.getAttribute('href') === location.hash) open(); });
    [].forEach.call(D.querySelectorAll('details.mfold'), function (d) { d.addEventListener('toggle', function () { if (d.open) W.dispatchEvent(new Event('resize')); }); });
  }
  function start() {
    folds();
    var boxes = [].slice.call(D.querySelectorAll('[data-payroad]')), holds = [].slice.call(D.querySelectorAll('[data-hold]')); if (!boxes.length && !holds.length) return;
    fetch(new URL('../business/goals.json', SRC).href, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })
      .then(function (G) { boxes.forEach(function (b) { draw(b, G); }); holds.forEach(function (p) { hold(p, G); }); api.ready = true; });
  }
  if (D.readyState === 'loading') D.addEventListener('DOMContentLoaded', start); else start();
})();
