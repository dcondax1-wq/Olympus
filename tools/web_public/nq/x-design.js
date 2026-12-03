/* NQ DASH v5 design system: the tiny JS helpers (lane "design", 2026-12-03). Pairs with x-design.css.
   window.NQX.design = { mount(el, ctx), fmt*, age, card, big, countUp, ring, bar, pill, spark, seg, sheet, toast, empty, grid, ticker,
   flip, flash, live, enter, skeleton, el, demo }.  ES5, text only via textContent, no libraries, no network.
   Every helper returns plain DOM; every animation is transform / opacity and is skipped under prefers-reduced-motion.
   mount(el, ctx) draws the style guide (lab-design.html). Class list: research/handoff/2026-12-03/dash/design/README.md */
(function () {
  'use strict';
  var W = window, D = document, SVGNS = 'http://www.w3.org/2000/svg';
  var NQX = W.NQX = W.NQX || {};
  var ME = D.currentScript && D.currentScript.src ? D.currentScript.src : '';

  /* more(): link x-design-more.css (sparkline, seg, sheet, toast, ticker) once, next to this script; skipped when the page already links it */
  function more() {
    if (D.querySelector('link[data-x-more], link[href*="x-design-more.css"]')) return;
    var l = D.createElement('link'); l.rel = 'stylesheet'; l.setAttribute('data-x-more', '1');
    l.href = ME ? ME.replace(/x-design\.js(\?.*)?$/, 'x-design-more.css?v=4') : 'x-design-more.css?v=4';
    (D.head || D.documentElement).appendChild(l);
  }

  // ---------------------------------------------------------------- basics
  function reduced() {
    try { return !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches) || D.documentElement.classList.contains('x-calm'); } catch (e) { return false; }
  }
  /* el('div', 'x-card x-up', 'text', {role: 'group'}) ; text always through textContent */
  function el(tag, cls, text, attrs) {
    var n = D.createElement(tag);
    if (cls) n.className = cls;
    if (text != null && text !== '') n.textContent = String(text);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] != null) n.setAttribute(k, String(attrs[k]));
    return n;
  }
  function sv(tag, attrs) {
    var n = D.createElementNS(SVGNS, tag);
    if (attrs) for (var k in attrs) if (Object.prototype.hasOwnProperty.call(attrs, k)) n.setAttribute(k, String(attrs[k]));
    return n;
  }
  function num(v) { var n = typeof v === 'number' ? v : parseFloat(v); return isFinite(n) ? n : null; }
  function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
  function tone(v) { return v == null || v === 0 ? 'flat' : v > 0 ? 'up' : 'dn'; }

  // ---------------------------------------------------------------- formatters ($ first, R second)
  function groups(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  /* fmtUsd(1234.5) "$1,235"; {sign: true} "+$1,235"; {cents: true} "$1,234.50"; {short: true} "$1.2k" */
  function fmtUsd(v, o) {
    o = o || {}; var n = num(v); if (n == null) return '—';
    var neg = n < 0, a = Math.abs(n), s;
    if (o.short && a >= 1000) s = (a >= 1e6 ? (a / 1e6).toFixed(a >= 1e7 ? 0 : 1) + 'M' : (a / 1e3).toFixed(a >= 1e4 ? 0 : 1) + 'k').replace('.0', '');
    else if (o.cents) { var p = a.toFixed(2).split('.'); s = groups(p[0]) + '.' + p[1]; }
    else s = groups(Math.round(a));
    if (s === '0' || s === '0.00') neg = false;
    return (neg ? '-' : o.sign && n > 0 ? '+' : '') + '$' + s;
  }
  /* fmtR(1.234) "+1.2R" (always signed, one decimal) */
  function fmtR(v) { var n = num(v); if (n == null) return ''; var t = Math.abs(n).toFixed(1); return (n < 0 && t !== '0.0' ? '-' : n > 0 && t !== '0.0' ? '+' : '') + t + 'R'; }
  function fmtPct(v, d) { var n = num(v); return n == null ? '-' : (n * 100).toFixed(d == null ? 0 : d) + '%'; }
  function toMs(t) {
    if (t == null || t === '' || t === false) return null;
    if (typeof t === 'number') return t < 1e12 ? t * 1000 : t;   // epoch s or ms
    var m = Date.parse(t); return isFinite(m) ? m : null;
  }
  /* "14:02" (New York time; the market's clock) */
  function fmtClock(t) {
    var ms = toMs(t); if (ms == null) return '-';
    try { return new Date(ms).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'America/New_York' }).replace(/^24/, '00'); }
    catch (e) { var d = new Date(ms); return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2); }
  }
  function fmtAgo(sec) {
    if (sec == null || !isFinite(sec)) return '-';
    if (sec < 0) sec = 0;
    if (sec < 60) return Math.floor(sec) + 's ago';
    if (sec < 3600) return Math.floor(sec / 60) + 'm ago';
    if (sec < 86400) return Math.floor(sec / 3600) + 'h ' + ('0' + Math.floor(sec % 3600 / 60)).slice(-2) + 'm ago';
    return Math.floor(sec / 86400) + 'd ago';
  }

  // ---------------------------------------------------------------- trading days (New York calendar; weekends skipped, holidays not)
  function etYmd(ms) { try { return new Date(ms).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return new Date(ms).toISOString().slice(0, 10); } }
  function etDate(ms, short) { var d = etYmd(ms).split('-'), M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; return M[+d[1] - 1] + ' ' + (+d[2]); }
  /* weekdays after the data's New York date, up to and including today's: Friday's file on Monday = 1. holidays = ['2026-11-26', ...] (CME closed days) are skipped */
  function tradingDaysBehind(ms, now, holidays) {
    var a = etYmd(ms), b = etYmd(now), n = 0, d = new Date(a + 'T12:00:00Z'), end = new Date(b + 'T12:00:00Z'), off = holidays || [];
    for (var i = 0; i < 400 && d < end; i++) { d.setUTCDate(d.getUTCDate() + 1); var w = d.getUTCDay(); if (w !== 0 && w !== 6 && off.indexOf(d.toISOString().slice(0, 10)) < 0) n++; }
    return n;
  }

  // ---------------------------------------------------------------- data-age chip (v6: live / min / STALE)
  /* age(ts, {fresh: 120, stale: 900, now, demo, tradingDay, lag: 1, label}) -> {el, level, text, set(ts), update()}. ts = ISO / epoch s / epoch ms.
     tradingDay: true = a DAILY file (holidays: ['YYYY-MM-DD'] CME closed days skipped): "today" / "Nov 28" while <= lag trading days behind (Friday's file on Monday is fine), else red "STALE Nov 18".
     label: a fixed text or fn(level, ms, now) to word it yourself (the level and colour stay the helper's).
     level (data-age): live (<= fresh s: pulsing mint dot, "LIVE") | min ("3 min", "2 h 05") | stale (> stale s: red "STALE 14:02", older days "STALE 12-02")
     | none ("no data") | demo ("DEMO"). The v5 classes x-age--fresh / --stale / --old stay on it too. Ticks itself every 15 s while on the page. */
  function age(ts, o) {
    o = o || {};
    var chip = el('span', 'x-age', '', { role: 'status' }), timer = null, V5 = { live: 'fresh', min: 'stale', stale: 'old', none: 'none', demo: 'demo' };
    function update() {
      var ms = toMs(ts), now = o.now != null ? toMs(o.now) : Date.now(), lvl, txt;
      if (o.demo) { lvl = 'demo'; txt = 'DEMO'; }
      else if (ms == null) { lvl = 'none'; txt = 'no data'; }
      else if (o.tradingDay) {
        var lag = tradingDaysBehind(ms, now, o.holidays), ok = o.lag == null ? 1 : o.lag;
        lvl = lag <= ok ? 'min' : 'stale';
        txt = lvl === 'stale' ? 'STALE ' + etDate(ms, true) : lag === 0 ? 'today' : etDate(ms, true);
      }
      else {
        var s = Math.max(0, (now - ms) / 1000);
        lvl = s <= (o.fresh || 120) ? 'live' : s <= (o.stale || 900) ? 'min' : 'stale';
        if (lvl === 'live') txt = 'LIVE';
        else if (lvl === 'min') txt = s < 3600 ? Math.max(1, Math.floor(s / 60)) + ' min' : Math.floor(s / 3600) + ' h ' + ('0' + Math.floor(s % 3600 / 60)).slice(-2);
        else txt = 'STALE ' + (s < 72000 ? fmtClock(ms) : new Date(ms).toISOString().slice(5, 10));
      }
      if (o.label) txt = typeof o.label === 'function' ? o.label(lvl, ms, now) : o.label;
      chip.className = 'x-age x-age--' + V5[lvl]; chip.setAttribute('data-age', lvl); chip.textContent = txt;
      chip.setAttribute('title', ms == null ? 'No time stamp' : 'Data time ' + fmtClock(ms) + ' ET (' + fmtAgo((now - ms) / 1000) + ')');
      api.level = lvl; api.text = txt;
      if (o.now == null && !o.demo && ms != null && !timer) timer = setInterval(function () { if (!chip.isConnected) { clearInterval(timer); timer = null; return; } update(); }, 15000);
    }
    var api = { el: chip, update: update, set: function (t) { ts = t; update(); } };
    update(); return api;
  }

  // ---------------------------------------------------------------- card
  /* card({title, icon, micro, window (clear glass for a direct-mode 3D view; put .x-window inside), ts, ageOpts, demo, tone: 'up'|'dn', raise, z: 1|2|3, live (edge light keeps turning), tilt, busy, skel, body, foot}) -> {el, body, head, age, setBusy(b), refresh(ts)} -> {el, body, head, setBusy(b), age} */
  function card(o) {
    o = o || {};
    var c = el('section', 'x-card' + (o.window ? ' x-card--window' : '') + (o.raise ? ' x-card--raise' : '') + (o.tone === 'up' ? ' x-card--up' : o.tone === 'dn' ? ' x-card--dn' : '') + (o.cls ? ' ' + o.cls : ''));
    var head = el('header', 'x-card__head'), body = el('div', 'x-card__body'), a = null;
    if (o.title) { var h = el('h3', 'x-card__title', o.title); if (o.icon) h.insertBefore(icon(o.icon), h.firstChild); head.appendChild(h); var id = 'xc' + Math.random().toString(36).slice(2, 8); h.id = id; c.setAttribute('aria-labelledby', id); }
    if (o.ts !== undefined || o.demo) { a = age(o.ts, Object.assign ? Object.assign({ demo: o.demo }, o.ageOpts || {}) : { demo: o.demo }); head.appendChild(a.el); }
    if (o.title || a) c.appendChild(head);
    c.appendChild(body);
    [].concat(o.body || []).forEach(function (n) { if (n) body.appendChild(n); });
    if (o.foot) c.appendChild(el('footer', 'x-card__foot', o.foot));
    function setBusy(b) {
      var old = body.querySelectorAll(':scope > .x-skel');
      for (var i = 0; i < old.length; i++) body.removeChild(old[i]);
      if (b) { c.setAttribute('aria-busy', 'true'); var sk = skeleton(o.skel || ['big', 'line', 'line w60']); for (var j = sk.length - 1; j >= 0; j--) body.insertBefore(sk[j], body.firstChild); }
      else c.removeAttribute('aria-busy');
    }
    if (o.busy) setBusy(true);
    holo(c, o);
    if (o.micro) { var mi = el('span', 'x-micro', o.micro); if (a) head.insertBefore(mi, a.el); else head.appendChild(mi); if (!head.parentNode) c.insertBefore(head, body); }
    if (o.tilt) tilt(c);
    offscreen(c);
    return { el: c, body: body, head: head, age: a, setBusy: setBusy, refresh: function (ts) { if (a && ts !== undefined) a.set(ts); scan(c); } };
  }
  /* offscreen(node) - one shared IntersectionObserver: .x-off while the card is out of view, so its loops (pulses, glow, sheen) pause */
  var offIO = null;
  function offscreen(node) {
    if (!W.IntersectionObserver) return node;
    if (!offIO) offIO = new W.IntersectionObserver(function (es) { es.forEach(function (e) { e.target.classList.toggle('x-off', !e.isIntersecting); }); }, { rootMargin: '80px 0px' });
    offIO.observe(node); return node;
  }
  /* holo(node, {z, live}) - v7 holo layers on any panel: edge-light ring (sweeps once on enter), HUD corner brackets, scan line, glass texture */
  function holo(node, o) {
    o = o || {};
    if (node._xholo) return node; node._xholo = 1;
    if (!node.classList.contains('x-card')) node.classList.add('x-holo');
    node.setAttribute('data-z', o.z || (o.raise ? 3 : 2));
    var edge = el('span', 'x-edge' + (o.live ? ' is-live' : ''), '', { 'aria-hidden': 'true' });
    node.insertBefore(el('span', 'x-holo-tex', '', { 'aria-hidden': 'true' }), node.firstChild);
    node.appendChild(edge); node.appendChild(el('span', 'x-hud', '', { 'aria-hidden': 'true' })); node.appendChild(el('span', 'x-ruler', '', { 'aria-hidden': 'true' })); node.appendChild(el('span', 'x-spec', '', { 'aria-hidden': 'true' })); node.appendChild(el('span', 'x-scan', '', { 'aria-hidden': 'true' }));
    return node;
  }
  function replay(n, cls) { if (!n || reduced()) return; n.classList.remove(cls); void n.offsetWidth; n.classList.add(cls); }
  /* scan(panel) - the refresh effect: a scan line passes once and the edge light sweeps; call it when the panel's data updates */
  function scan(node) { replay(node.querySelector(':scope > .x-scan'), 'is-run'); replay(node.querySelector(':scope > .x-edge'), 'is-sweep'); replay(node.querySelector(':scope > .x-spec'), 'is-run'); }
  /* roll(node, text) - v8 holographic numerals on CHANGE: the new value's glyphs roll up into place one by one (28 ms stagger). Only the real new
     characters are ever shown (no intermediate or scrambled digits); textContent is exact at once. Reduced motion = plain text. */
  function roll(node, text) {
    text = String(text);
    if (reduced() || !W.requestAnimationFrame) { node.textContent = text; return; }
    while (node.firstChild) node.removeChild(node.firstChild);
    var w = el('span', 'x-roll');
    for (var i = 0; i < text.length; i++) { var s = el('span', '', text.charAt(i)); s.style.setProperty('--i', i); w.appendChild(s); }
    node.appendChild(w);
  }
  /* decode(node, text, ms) - the number materializes: unlocked digits show block glyphs (never other digits), then lock left to right (300 ms). textContent ends exact; reduced motion = instant */
  function decode(node, text, ms) {
    text = String(text);
    if (reduced() || D.hidden || !W.requestAnimationFrame) { node.textContent = text; return; }
    var dur = ms || 300, t0 = null, id = (node._xdc || 0) + 1, G = '\u2591\u2592\u2593\u2588\u2596\u2597\u2598\u259d\u2590\u258c';   /* block glyphs only: no frame ever shows a believable wrong $ (qa) */
    node._xdc = id; node.classList.add('x-dec', 'is-decoding'); node.setAttribute('aria-label', text);
    function step(t) {
      if (node._xdc !== id) return;
      if (t0 == null) t0 = t;
      var p = Math.min(1, (t - t0) / dur), lock = Math.floor(p * text.length), out = '';
      for (var i = 0; i < text.length; i++) { var ch = text.charAt(i); out += i < lock || !/[0-9]/.test(ch) ? ch : G.charAt(Math.floor(Math.random() * G.length)); }
      node.textContent = p >= 1 ? text : out;
      if (p < 1) W.requestAnimationFrame(step); else { node.classList.remove('is-decoding'); node.removeAttribute('aria-label'); }
    }
    /* the first frame is written NOW (same length as the final text), so the box never starts empty: no layout shift (accounts, CLS) */
    var first = ''; for (var q = 0; q < text.length; q++) { var cq = text.charAt(q); first += /[0-9]/.test(cq) ? G.charAt(q % G.length) : cq; }
    node.textContent = first;
    W.requestAnimationFrame(step);
  }
  /* parallax(node, depth) - floats a panel by scroll (depth 0.02-0.12). Zero layout reads per frame (motion v8): positions are measured once and on
     resize (all reads, then all writes), scrollY comes from the scroll event, an IntersectionObserver keeps the on-screen list, and the frame only writes
     the compositor-only `translate` property (it also carries the page tilt --nq-tx/--nq-ty, depth k px). Off under reduced motion. */
  var parList = [], parRaf = 0, parVh = 0, parSy = 0, parIO = null;
  function parMeasure() {
    parVh = W.innerHeight || 800; parSy = W.pageYOffset || 0;
    var tops = parList.map(function (p) { var r = p.n.getBoundingClientRect(); return [r.top + parSy, r.height]; });
    for (var i = 0; i < parList.length; i++) { parList[i].top = tops[i][0]; parList[i].h = tops[i][1]; }
  }
  function parTick() {
    parRaf = 0;
    for (var i = 0; i < parList.length; i++) {
      var p = parList[i]; if (!p.on) continue;
      var v = (-(p.top + p.h / 2 - (parSy + parVh / 2)) * p.d).toFixed(1);
      p.n.style.translate = 'calc(var(--nq-tx, 0) * ' + p.k + 'px) calc(var(--nq-ty, 0) * ' + p.k + 'px + ' + v + 'px)';
    }
  }
  function parallax(node, depth) {
    if (reduced() || !node) return node;
    var z = +node.getAttribute('data-z') || 2;
    var it = { n: node, d: depth == null ? 0.05 : depth, k: z === 3 ? 7 : z === 1 ? 2 : 4, on: true, top: 0, h: 0 };
    node.classList.add('x-par'); parList.push(it);
    if (parList.length === 1) {
      W.addEventListener('scroll', function () { parSy = W.pageYOffset || 0; if (!parRaf) parRaf = W.requestAnimationFrame(parTick); }, { passive: true });
      W.addEventListener('resize', function () { parMeasure(); if (!parRaf) parRaf = W.requestAnimationFrame(parTick); });
      if (W.IntersectionObserver) parIO = new W.IntersectionObserver(function (es) { es.forEach(function (e) { for (var i = 0; i < parList.length; i++) if (parList[i].n === e.target) parList[i].on = e.isIntersecting; }); }, { rootMargin: '120px 0px' });
    }
    if (parIO) parIO.observe(node);
    W.requestAnimationFrame(function () { parMeasure(); parTick(); });   /* one batched measure after layout settles */
    return node;
  }
  /* skeleton(['big','line','line w60','box']) -> [nodes] */
  function skeleton(kinds) {
    return [].concat(kinds || ['line']).map(function (k) { var p = String(k).split(' '); return el('span', 'x-skel x-skel--' + p[0] + (p[1] ? ' ' + p[1] : ''), '', { 'aria-hidden': 'true' }); });
  }

  // ---------------------------------------------------------------- big number (count-up, $ then R)
  /* big({usd, r, sub, size: 'hero'|'sm', sign: true, live: true}) -> {el, set(usd, r)} */
  function big(o) {
    o = o || {};
    var w = el('div', 'x-big' + (o.size ? ' x-big--' + o.size : '')), u = el('b', 'x-big__usd x-num x-flip'), r = el('span', 'x-big__r x-num'), cur = null;
    w.appendChild(u); w.appendChild(r);
    if (o.sub) w.appendChild(el('span', 'x-big__sub', o.sub));
    if (o.live) u.classList.add('x-live');
    var fmt = function (v) { return fmtUsd(v, { sign: o.sign !== false }); };
    function set(usd, rr, animate) {
      var n = num(usd), t = tone(n);
      w.classList.remove('is-up', 'is-dn'); if (t !== 'flat') w.classList.add('is-' + t);
      u.classList.remove('is-up', 'is-dn'); if (o.live && t !== 'flat') u.classList.add('is-' + t);
      r.textContent = rr == null ? '' : fmtR(rr); r.hidden = rr == null;
      if (n == null) { u.textContent = '—'; u.classList.add('x-none'); cur = null; return; }
      u.classList.remove('x-none');
      if (animate === false || cur == null && o.countUp === false) { u.textContent = fmt(n); }
      else if (cur == null) { if (o.countUp) countUp(u, 0, n, fmt); else decode(u, fmt(n)); }
      else if (cur !== n) { if (o.odometer) { if (W.NQX.motion && W.NQX.motion.tick) W.NQX.motion.tick(u, cur, n, { format: fmt }); else odometer(u, fmt(n)); } else { roll(u, fmt(n)); flash(u, n > cur ? 'up' : 'dn'); } }
      cur = n;
      w.setAttribute('aria-label', fmt(n) + (rr == null ? '' : ', ' + fmtR(rr)));
    }
    set(o.usd, o.r);
    return { el: w, set: set };
  }
  /* countUp(node, from, to, fmt, ms) - ends on the exact final text; instant under reduced motion or when hidden */
  function countUp(node, from, to, fmt, ms) {
    fmt = fmt || function (v) { return fmtUsd(v); };
    if (reduced() || D.hidden || !W.requestAnimationFrame) { node.textContent = fmt(to); return; }
    var t0 = null, dur = ms || 800, id = (node._xcu || 0) + 1; node._xcu = id;
    function step(t) {
      if (node._xcu !== id) return;
      if (t0 == null) t0 = t;
      var p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
      node.textContent = fmt(p >= 1 ? to : from + (to - from) * e);
      if (p < 1) W.requestAnimationFrame(step);
    }
    node.textContent = fmt(from); W.requestAnimationFrame(step);
  }
  /* flip(node, 'up'|'dn') - the number slides in */
  function flip(node, dir) {
    if (reduced()) return;
    node.classList.remove('is-flip-up', 'is-flip-dn'); void node.offsetWidth; node.classList.add('is-flip-' + (dir === 'dn' ? 'dn' : 'up'));
  }
  /* flash(node, 'up'|'dn') - a tinted layer fades out behind it */
  function flash(node, dir) {
    if (reduced()) return;
    node.classList.add('x-flash'); node.classList.remove('is-flash-up', 'is-flash-dn'); void node.offsetWidth; node.classList.add('is-flash-' + (dir === 'dn' ? 'dn' : 'up'));
  }
  /* live(node, tone) - a breathing glow behind a live value */
  function live(node, t) { node.classList.add('x-live'); node.classList.remove('is-up', 'is-dn'); if (t === 'up' || t === 'dn') node.classList.add('is-' + t); return node; }

  /* odometer(node, text) - each digit rolls to its new value; the digits are drawn by CSS (::before), so textContent stays the exact text
     (a hidden copy for screen readers + text scans). Other characters stay. Plain text under reduced motion. */
  function odometer(node, text) {
    text = String(text);
    if (reduced() || !W.requestAnimationFrame) { node.textContent = text; node._odo = null; return; }
    var prev = node._odo || node.textContent || '', shape = function (t) { return t.replace(/\d/g, '0'); };
    if (!node._odo || shape(prev) !== shape(text)) {
      while (node.firstChild) node.removeChild(node.firstChild);
      node.classList.add('x-odo'); node.appendChild(el('span', 'x-sr x-odo__t', text));
      for (var i = 0; i < text.length; i++) {
        var ch = text.charAt(i);
        if (/\d/.test(ch)) { var col = el('span', 'x-odo__d', '', { 'aria-hidden': 'true' }); col.style.setProperty('--x-n', /\d/.test(prev.charAt(i)) ? +prev.charAt(i) : 0); node.appendChild(col); }
        else node.appendChild(el('span', 'x-odo__c', '', { 'aria-hidden': 'true', 'data-c': ch }));
      }
    }
    node._odo = text; node.removeAttribute('aria-label');
    node.querySelector('.x-odo__t').textContent = text;
    var cols = node.querySelectorAll('.x-odo__d'), digits = text.replace(/\D/g, '');
    W.requestAnimationFrame(function () { W.requestAnimationFrame(function () { for (var k = 0; k < cols.length; k++) cols[k].style.setProperty('--x-n', digits.charAt(k)); }); });
  }
  /* tilt(el, {max}) - CSS 3D tilt that follows the finger / pointer, with a soft sheen; springs back on release. No gyro (no permission prompt). Off under reduced motion. */
  function tilt(node, o) {
    if (!node || node._xtilt) return node; node._xtilt = 1;
    node.classList.add('x-tilt');
    if (W.NQX && W.NQX.motion && W.NQX.motion.tilt) { node.appendChild(el('span', 'x-tilt__sheen', '', { 'aria-hidden': 'true' })); W.NQX.motion.tilt(node); return node; }   /* motion owns timing: its tilt sets --nqm-rx/ry/gx/gy, styled here */
    if (reduced() || !W.requestAnimationFrame) return node;
    var max = (o && o.max) || 6, sheen = el('span', 'x-tilt__sheen', '', { 'aria-hidden': 'true' }), raf = 0, px = 0, py = 0;
    node.appendChild(sheen);
    function paint() { raf = 0; node.style.setProperty('--x-rx', (-py * max).toFixed(2) + 'deg'); node.style.setProperty('--x-ry', (px * max).toFixed(2) + 'deg');
      node.style.setProperty('--x-mx', ((px + 1) * 50).toFixed(1) + '%'); node.style.setProperty('--x-my', ((py + 1) * 50).toFixed(1) + '%'); }
    function move(e) { var r = node.getBoundingClientRect(); if (!r.width) return; px = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width) * 2 - 1)); py = Math.max(-1, Math.min(1, ((e.clientY - r.top) / r.height) * 2 - 1));
      node.classList.add('is-tilting'); if (!raf) raf = W.requestAnimationFrame(paint); }
    function leave() { px = 0; py = 0; node.classList.remove('is-tilting'); if (!raf) raf = W.requestAnimationFrame(paint); }
    node.addEventListener('pointermove', move, { passive: true }); node.addEventListener('pointerdown', move, { passive: true });
    node.addEventListener('pointerleave', leave); node.addEventListener('pointerup', leave); node.addEventListener('pointercancel', leave);
    return node;
  }
  /* icon(name, {size, label}) - from x-icons.js (NQX.icons); a quiet dot when x-icons.js is not loaded (never blank, never emoji) */
  function icon(name, o) {
    if (W.NQX && W.NQX.icons) return W.NQX.icons.get(name, o);
    return el('span', 'x-ico', '•', { 'aria-hidden': 'true' });
  }
  /* sechead({icon, kicker, title, sub, right: node}) - kicker = small gold caps above the title - the section header (Command, Trade, ...) */
  function sechead(o) {
    o = o || {};
    var h = el('header', 'x-sechead'), ic = el('span', 'x-sechead__ico', '', { 'aria-hidden': 'true' }), t = el('div', 'x-sechead__t');
    ic.appendChild(icon(o.icon || 'command')); h.appendChild(ic);
    if (o.kicker) t.appendChild(el('span', 'x-sechead__kick', o.kicker));
    t.appendChild(el(o.level || 'h2', '', o.title || '')); if (o.sub) t.appendChild(el('p', '', o.sub)); h.appendChild(t);
    if (o.right) h.appendChild(o.right);
    return h;
  }
  /* hero({k, usd, r, ts, demo, sub, icon, ageOpts: {tradingDay, lag, holidays, label, fresh, stale}}) - the raised hero number in a glass card: label + age chip, giant $ (count-up, then odometer), R chip, a light pool under it */
  function hero(o) {
    o = o || {};
    var ao = { demo: o.demo, fresh: o.fresh, stale: o.stale }; if (o.ageOpts) for (var q in o.ageOpts) if (Object.prototype.hasOwnProperty.call(o.ageOpts, q)) ao[q] = o.ageOpts[q];
    var c = card({ raise: true, z: 3, live: o.live !== false, micro: o.micro, tilt: o.tilt !== false, cls: 'x-hero' }), k = el('div', 'x-hero__k'), a = age(o.ts, ao);
    var lab = el('span', 'x-k', o.k || 'Today'); if (o.icon) lab.insertBefore(icon(o.icon), lab.firstChild);
    k.appendChild(lab); k.appendChild(a.el); c.body.appendChild(k);
    var b = big({ usd: o.usd, r: o.r, size: 'hero', live: o.live !== false, sub: o.sub }); c.body.appendChild(b.el);
    c.el.appendChild(el('span', 'x-hero__floor', '', { 'aria-hidden': 'true' }));
    var ro = el('span', 'x-readout', '', { 'aria-hidden': 'true' }); c.el.appendChild(ro);
    function readout(t) { var ms = toMs(t); ro.textContent = ao.demo ? 'DEMO DATA' : ms == null ? 'NO DATA' : 'T ' + fmtClock(ms) + ' ET'; }   /* real data time only */
    var lastTs = o.ts;
    function set(usd, r, ts) { if (c.el.isConnected) scan(c.el); b.set(usd, r); var t = tone(num(usd)); c.el.classList.remove('is-up', 'is-dn'); if (t !== 'flat') c.el.classList.add('is-' + t); if (ts !== undefined) { lastTs = ts; a.set(ts); } readout(lastTs); }
    set(o.usd, o.r);
    return { el: c.el, set: set, age: a };
  }
  /* tile({k, v, s, tone, icon, spark: [values]}) - a stat tile; v is shown as given (format with fmtUsd first) */
  function tile(o) {
    o = o || {};
    var t = el('div', 'x-tile' + (o.tone === 'up' || o.tone === 'dn' ? ' is-' + o.tone : '')), k = el('span', 'x-tile__k', o.k || '');
    if (o.icon) k.insertBefore(icon(o.icon), k.firstChild);
    t.appendChild(k); t.appendChild(el('b', 'x-tile__v x-num' + (o.v == null || o.v === '—' ? ' x-none' : ''), o.v == null ? '—' : o.v));
    if (o.s) t.appendChild(el('span', 'x-tile__s', o.s));
    if (o.spark && o.spark.length > 1) { var sp = spark(o.spark, { h: 30, zero: false, tone: o.tone, dot: false }); sp.classList.add('x-tile__spark'); t.appendChild(sp); }
    return t;
  }
  /* expand({summary, body, open}) - tap to see the detail (<details>, so it works with no JS too) */
  function expand(o) {
    o = o || {}; more();
    var d = el('details', 'x-expand'), s = el('summary', '');
    s.appendChild(el('span', '', o.summary || 'Details')); s.appendChild(icon('down')); d.appendChild(s);
    [].concat(o.body || []).forEach(function (n) { if (n) d.appendChild(typeof n === 'string' ? el('p', 'x-p', n) : n); });
    if (o.open) d.open = true;
    return d;
  }
  /* ibtn(iconName, label, onClick) - a 44 px icon button */
  function ibtn(name, label, onClick) {
    var b = el('button', 'x-ibtn', '', { type: 'button', 'aria-label': label || name, 'data-press': '' }); b.appendChild(icon(name));
    if (onClick) b.addEventListener('click', onClick); return b;
  }
  /* demoBadge() - the solid gold DEMO badge for fixture screens */
  function demoBadge() { return el('span', 'x-demo', 'DEMO'); }

  // ---------------------------------------------------------------- progress ring + bar
  /* ring({value 0..1, label, text, size: 96, stroke: 8, tone: 'up'|'dn'|'done'}) -> {el, set(v, text)} */
  function ring(o) {
    o = o || {};
    var size = o.size || 96, sw = o.stroke || 8, rr = 50 - sw / 2 * (100 / size), C = 2 * Math.PI * rr;
    var w = el('div', 'x-ring' + (o.tone ? ' x-ring--' + o.tone : '') + (reduced() ? '' : ' x-pop'), '', { role: 'img' });
    w.style.setProperty('--x-ring', size + 'px');
    var s = sv('svg', { viewBox: '0 0 100 100', 'aria-hidden': 'true' });
    var tr = sv('circle', { cx: 50, cy: 50, r: rr, 'class': 'x-ring__track', 'stroke-width': sw * 100 / size });
    var arc = sv('circle', { cx: 50, cy: 50, r: rr, 'class': 'x-ring__arc', 'stroke-width': sw * 100 / size, 'stroke-dasharray': C.toFixed(2) });
    var glow = sv('circle', { cx: 50, cy: 50, r: rr, 'class': 'x-ring__arc x-ring__glow', 'stroke-width': sw * 100 / size * 2.4, 'stroke-dasharray': C.toFixed(2) });
    s.appendChild(tr); s.appendChild(glow); s.appendChild(arc); w.appendChild(s);
    var mid = el('div', 'x-ring__mid'), val = el('b', 'x-ring__val x-num'), lbl = el('span', 'x-ring__lbl', o.label || '');
    mid.appendChild(val); if (o.label) mid.appendChild(lbl); w.appendChild(mid);
    function set(v, text) {
      var p = clamp01(num(v) || 0);
      arc.setAttribute('stroke-dashoffset', (C * (1 - p)).toFixed(2)); glow.setAttribute('stroke-dashoffset', (C * (1 - p)).toFixed(2));
      arc.style.opacity = p > 0 ? '1' : '0'; glow.style.opacity = p > 0 ? '' : '0';
      val.textContent = text != null ? text : Math.round(p * 100) + '%';
      w.setAttribute('aria-label', (o.label ? o.label + ': ' : '') + val.textContent);
    }
    set(o.value, o.text);
    return { el: w, set: set };
  }
  /* bar({label, value 0..1, valText, left, right, tone, target 0..1, floor 0..1}) -> {el, set(v, valText)}
     to the target: value = made / target. to the floor: value = room left / max room, tone flips to 'dn' under 25 %. */
  function bar(o) {
    o = o || {};
    var w = el('div', 'x-bar', '', { role: 'meter', 'aria-valuemin': 0, 'aria-valuemax': 100 });
    var top = el('div', 'x-bar__top'), lb = el('span', 'x-bar__lbl', o.label || ''), vt = el('span', 'x-bar__val x-num');
    top.appendChild(lb); top.appendChild(vt);
    var track = el('div', 'x-bar__track'), fill = el('i', 'x-bar__fill');
    track.appendChild(fill);
    if (o.target != null) { var tk = el('i', 'x-bar__tick', '', { title: 'target' }); tk.style.left = (clamp01(o.target) * 100) + '%'; track.appendChild(tk); }
    if (o.floor != null) { var fk = el('i', 'x-bar__tick x-bar__tick--floor', '', { title: 'floor' }); fk.style.left = (clamp01(o.floor) * 100) + '%'; track.appendChild(fk); }
    var bot = el('div', 'x-bar__bot'), l = el('span', 'x-num', o.left || ''), r = el('span', 'x-num', o.right || '');
    bot.appendChild(l); bot.appendChild(r);
    if (o.label || o.valText) w.appendChild(top);
    w.appendChild(track);
    if (o.left || o.right) w.appendChild(bot);
    function set(v, txt, left, right) {
      var p = clamp01(num(v) || 0), t = o.tone;
      if (o.kind === 'floor' && !t) t = p < 0.25 ? 'dn' : p < 0.5 ? 'warn' : 'up';
      if (o.kind === 'target' && !t) t = p >= 1 ? 'done' : 'up';
      w.className = 'x-bar' + (t ? ' x-bar--' + t : '');
      if (reduced()) fill.style.setProperty('--x-v', p);
      else { fill.style.setProperty('--x-v', 0); void fill.offsetWidth; W.requestAnimationFrame(function () { fill.style.setProperty('--x-v', p); }); }
      vt.textContent = txt != null ? txt : Math.round(p * 100) + '%';
      if (left != null) l.textContent = left; if (right != null) r.textContent = right;
      w.setAttribute('aria-valuenow', Math.round(p * 100));
      w.setAttribute('aria-label', (o.label || 'Progress') + ': ' + vt.textContent);
    }
    set(o.value, o.valText);
    return { el: w, set: set };
  }

  // ---------------------------------------------------------------- status pill
  var PILL = { go: 'GO', wait: 'WAIT', halt: 'HALT', off: 'OFF' };
  /* pill('go'|'wait'|'halt'|'off', 'optional text', {sm}) */
  function pill(state, text, o) {
    var s = PILL[state] ? state : 'off';
    var p = el('span', 'x-pill' + (o && o.sm ? ' x-pill--sm' : ''), text || PILL[s], { 'data-state': s, role: 'status' });
    return p;
  }

  // ---------------------------------------------------------------- sparkline
  /* spark(values, {h: 40, zero: true, area: true, dot: true, tone: auto|'up'|'dn'|'violet', label, fmt}) -> div.x-spark-wrap (svg + gold dot).
     Under 2 points it returns an honest empty state instead of a flat line. */
  var sparkN = 0;
  function spark(vals, o) {
    o = o || {}; more();
    var v = (vals || []).map(num).filter(function (x) { return x != null; });
    if (v.length < 2) return empty({ title: o.emptyTitle || 'Not enough data for a line yet', text: o.emptyText || '' });
    var H = 40, Wd = 120, wrap = el('div', 'x-spark-wrap'), s = sv('svg', { 'class': 'x-spark', viewBox: '0 0 ' + Wd + ' ' + H, preserveAspectRatio: 'none', role: 'img' });
    if (o.h) s.style.setProperty('--x-spark-h', o.h + 'px');
    wrap.appendChild(s);
    var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v);
    if (o.zero !== false) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
    if (hi === lo) { hi += 1; lo -= 1; }
    var pad = 3, y = function (x) { return pad + (H - 2 * pad) * (1 - (x - lo) / (hi - lo)); };
    var pts = v.map(function (x, i) { return (i * Wd / (v.length - 1)).toFixed(2) + ',' + y(x).toFixed(2); });
    var last = v[v.length - 1], t = o.tone || (last > v[0] ? 'up' : last < v[0] ? 'dn' : 'violet');
    s.setAttribute('class', 'x-spark x-spark--' + t);
    var col = t === 'up' ? '#77db89' : t === 'dn' ? '#ef4444' : '#9d59ee', gid = 'xsg' + (++sparkN);
    if (o.area !== false) {
      var defs = sv('defs'), g = sv('linearGradient', { id: gid, x1: 0, y1: 0, x2: 0, y2: 1 });
      g.appendChild(sv('stop', { offset: 0, 'stop-color': col, 'stop-opacity': 1 })); g.appendChild(sv('stop', { offset: 1, 'stop-color': col, 'stop-opacity': 0 }));
      defs.appendChild(g); s.appendChild(defs);
      s.appendChild(sv('polygon', { 'class': 'x-spark__area', fill: 'url(#' + gid + ')', points: '0,' + H + ' ' + pts.join(' ') + ' ' + Wd + ',' + H }));
    }
    if (o.zero !== false && lo < 0 && hi > 0) s.appendChild(sv('line', { 'class': 'x-spark__zero', x1: 0, x2: Wd, y1: y(0).toFixed(2), y2: y(0).toFixed(2) }));
    s.appendChild(sv('polyline', { 'class': 'x-spark__glow', points: pts.join(' ') }));
    s.appendChild(sv('polyline', { 'class': 'x-spark__line', points: pts.join(' ') }));
    if (o.dot !== false) { var dt = el('i', 'x-spark__dot', '', { 'aria-hidden': 'true' }); dt.style.left = '100%'; dt.style.top = (y(last) / H * 100).toFixed(2) + '%'; wrap.appendChild(dt); }
    var f = o.fmt || fmtUsd;
    s.setAttribute('aria-label', (o.label ? o.label + ': ' : '') + v.length + ' points, from ' + f(v[0]) + ' to ' + f(last));
    return wrap;
  }

  // ---------------------------------------------------------------- segmented control / tab bar
  /* seg([{id, label}], {value, onChange(id), label}) -> {el, set(id), value()} ; arrow keys move, a thumb slides by transform */
  function seg(items, o) {
    o = o || {}; more();
    var w = el('div', 'x-seg', '', { role: 'tablist', 'aria-label': o.label || 'Choose a view' }), thumb = el('span', 'x-seg__thumb', '', { 'aria-hidden': 'true' });
    w.appendChild(thumb);
    var btns = items.map(function (it) {
      var b = el('button', 'x-seg__btn', it.label, { type: 'button', role: 'tab', 'aria-selected': 'false', 'data-id': it.id, tabindex: '-1' });
      b.addEventListener('click', function () { set(it.id, true); });
      w.appendChild(b); return b;
    });
    var cur = null;
    function place() {
      var b = btns.filter(function (x) { return x.getAttribute('data-id') === cur; })[0]; if (!b || !b.offsetWidth) return;
      thumb.style.width = b.offsetWidth + 'px'; thumb.style.transform = 'translateX(' + b.offsetLeft + 'px)';
    }
    function set(id, user) {
      if (id === cur) return; cur = id;
      btns.forEach(function (b) { var on = b.getAttribute('data-id') === id; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1; });
      place();
      if (user && o.onChange) o.onChange(id);
    }
    w.addEventListener('keydown', function (e) {
      var i = btns.indexOf(D.activeElement); if (i < 0) return;
      var j = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? btns.length - 1 : -2;
      if (j === -2) return; e.preventDefault(); j = (j + btns.length) % btns.length; btns[j].focus(); set(btns[j].getAttribute('data-id'), true);
    });
    set(o.value || (items[0] && items[0].id));
    if (W.ResizeObserver) new W.ResizeObserver(place).observe(w); else W.addEventListener('resize', place);
    W.requestAnimationFrame(place);
    return { el: w, set: function (id) { set(id, false); }, value: function () { return cur; } };
  }
  /* tabbar([{id, label, icon (x-icons name), href}], {value, onChange, fixed: true}) */
  function tabbar(items, o) {
    o = o || {};
    var nav = el('nav', 'x-tabbar' + (o.fixed === false ? ' x-tabbar--static' : ''), '', { 'aria-label': o.label || 'Sections' });
    items.forEach(function (it) {
      var a = el(it.href ? 'a' : 'button', 'x-tab', '', it.href ? { href: it.href, 'data-press': '' } : { type: 'button', 'data-press': '' });
      var ti = el('span', 'x-tab__ico', it.icon ? '' : (it.ico || '•'), { 'aria-hidden': 'true' }); if (it.icon) ti.appendChild(icon(it.icon)); a.appendChild(ti); a.appendChild(el('span', '', it.label));
      if (it.id === o.value) a.setAttribute('aria-current', 'page');
      a.addEventListener('click', function (e) {
        if (!it.href) e.preventDefault();
        var all = nav.querySelectorAll('.x-tab'); for (var i = 0; i < all.length; i++) all[i].removeAttribute('aria-current');
        a.setAttribute('aria-current', 'page'); if (o.onChange) o.onChange(it.id);
      });
      nav.appendChild(a);
    });
    return nav;
  }

  // ---------------------------------------------------------------- bottom sheet
  /* sheet({title, body: node|[nodes], onClose}) -> {el, open(), close(), body}. Backdrop tap, Esc, the close button or a swipe down closes. */
  function sheet(o) {
    o = o || {}; more();
    var back = el('div', 'x-sheet-back', '', { hidden: '' }), sh = el('div', 'x-sheet x-root', '', { role: 'dialog', 'aria-modal': 'true', hidden: '' });
    var grab = el('button', 'x-sheet__grab', '', { type: 'button', 'aria-label': 'Close' }), head = el('div', 'x-sheet__head');
    var tid = 'xs' + Math.random().toString(36).slice(2, 8), title = el('h2', 'x-sheet__title', o.title || '', { id: tid });
    var x = el('button', 'x-sheet__close', '✕', { type: 'button', 'aria-label': 'Close' }), body = el('div', 'x-sheet__body');
    sh.setAttribute('aria-labelledby', tid);
    head.appendChild(title); head.appendChild(x); sh.appendChild(grab); sh.appendChild(head); sh.appendChild(body);
    [].concat(o.body || []).forEach(function (n) { if (n) body.appendChild(typeof n === 'string' ? el('p', 'x-p', n) : n); });
    var opener = null, isOpen = false;
    function onKey(e) { if (e.key === 'Escape') close(); }
    function open() {
      if (isOpen) return; isOpen = true; opener = D.activeElement;
      if (!back.parentNode) { D.body.appendChild(back); D.body.appendChild(sh); }
      back.hidden = false; sh.hidden = false; void sh.offsetWidth;
      back.classList.add('is-open'); sh.classList.add('is-open'); sh.style.removeProperty('--x-drag');
      D.addEventListener('keydown', onKey); try { x.focus({ preventScroll: true }); } catch (e) { x.focus(); }
    }
    function close() {
      if (!isOpen) return; isOpen = false;
      back.classList.remove('is-open'); sh.classList.remove('is-open'); D.removeEventListener('keydown', onKey);
      setTimeout(function () { if (!isOpen) { back.hidden = true; sh.hidden = true; } }, reduced() ? 0 : 320);
      if (opener && opener.focus) try { opener.focus({ preventScroll: true }); } catch (e) { /* gone */ }
      if (o.onClose) o.onClose();
    }
    back.addEventListener('click', close); x.addEventListener('click', close); grab.addEventListener('click', close);
    // swipe down on the grab bar (transform only)
    var y0 = null, dy = 0;
    grab.addEventListener('touchstart', function (e) { y0 = e.touches[0].clientY; dy = 0; sh.classList.add('is-drag'); }, { passive: true });
    grab.addEventListener('touchmove', function (e) { if (y0 == null) return; dy = Math.max(0, e.touches[0].clientY - y0); sh.style.setProperty('--x-drag', dy + 'px'); }, { passive: true });
    grab.addEventListener('touchend', function () { sh.classList.remove('is-drag'); if (dy > 80) close(); else sh.style.removeProperty('--x-drag'); y0 = null; });
    return { el: sh, body: body, open: open, close: close, isOpen: function () { return isOpen; } };
  }

  // ---------------------------------------------------------------- toast
  var toastBox = null;
  /* toast('Saved', {tone: 'up'|'dn'|'warn', ms: 3200}) */
  function toast(msg, o) {
    o = o || {}; more();
    if (!toastBox || !toastBox.isConnected) { toastBox = el('div', 'x-toasts x-root', '', { 'aria-live': 'polite', role: 'status' }); D.body.appendChild(toastBox); }
    var t = el('div', 'x-toast' + (o.tone ? ' x-toast--' + o.tone : ''), msg);
    toastBox.appendChild(t);
    while (toastBox.children.length > 3) toastBox.removeChild(toastBox.firstChild);
    W.requestAnimationFrame(function () { W.requestAnimationFrame(function () { t.classList.add('is-in'); }); });
    function gone() { t.classList.remove('is-in'); setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, reduced() ? 0 : 300); }
    t.addEventListener('click', gone);
    setTimeout(gone, o.ms || 3200);
    return t;
  }

  // ---------------------------------------------------------------- empty / error state
  /* empty({kind: 'empty'|'stale'|'error', title, text, since}) ; since = last data time -> "No data since 14:02" */
  function empty(o) {
    o = o || {};
    var k = o.kind || 'empty', w = el('div', 'x-empty x-empty--' + k, '', { role: k === 'error' ? 'alert' : 'status' });
    w.appendChild(el('span', 'x-empty__ico', k === 'error' ? '!' : k === 'stale' ? '⏱' : '–', { 'aria-hidden': 'true' }));
    var tx = el('div', ''), t = o.title;
    if (!t) t = o.since != null ? 'No data since ' + fmtClock(o.since) + ' ET' : k === 'error' ? 'Could not load' : 'No data yet';
    tx.appendChild(el('p', 'x-empty__t', t));
    if (o.text) tx.appendChild(el('p', 'x-empty__d', o.text));
    w.appendChild(tx); return w;
  }

  // ---------------------------------------------------------------- metric grid
  /* grid([{k, v, s, tone}], {cols: 3}) ; v is shown as given (format it with fmtUsd / fmtR first) */
  function grid(items, o) {
    var g = el('div', 'x-grid' + (o && o.cols === 3 ? ' x-grid--3' : ''));
    (items || []).forEach(function (it) {
      var m = el('div', 'x-metric' + (it.tone === 'up' || it.tone === 'dn' ? ' is-' + it.tone : ''));
      m.appendChild(el('span', 'x-metric__k', it.k)); m.appendChild(el('b', 'x-metric__v x-num' + (it.v == null || it.v === '—' ? ' x-none' : ''), it.v == null ? '—' : it.v));
      if (it.s) m.appendChild(el('span', 'x-metric__s', it.s));
      g.appendChild(m);
    });
    return g;
  }

  // ---------------------------------------------------------------- ticker strip
  /* ticker([{k, v, tone}], {run: false, seconds: 40, label}) ; run: true = the endless marquee (off by default: motion rule) ; pauses when off screen / tab hidden; reduced motion = a swipeable strip */
  function ticker(items, o) {
    o = o || {}; more();
    var w = el('div', 'x-ticker' + (o.run ? ' x-ticker--run' : ''), '', { role: 'region', 'aria-label': o.label || 'Ticker' }), run = el('div', 'x-ticker__run');
    function group(hidden) {
      var g = el('div', 'x-ticker__group', '', hidden ? { 'aria-hidden': 'true' } : null);
      (items || []).forEach(function (it) {
        var i = el('span', 'x-ticker__item' + (it.tone === 'up' || it.tone === 'dn' ? ' is-' + it.tone : ''));
        i.appendChild(el('span', 'x-ticker__k', it.k)); i.appendChild(el('span', 'x-ticker__v', it.v)); g.appendChild(i);
      });
      return g;
    }
    run.appendChild(group(false)); run.appendChild(group(true)); w.appendChild(run);
    if (o.seconds) w.style.setProperty('--x-tick-s', o.seconds + 's');
    w.addEventListener('touchstart', function () { w.classList.add('is-paused'); }, { passive: true });
    w.addEventListener('touchend', function () { w.classList.remove('is-paused'); });
    if (W.IntersectionObserver) new W.IntersectionObserver(function (es) { es.forEach(function (e) { run.style.animationPlayState = e.isIntersecting ? '' : 'paused'; }); }).observe(w);
    return w;
  }

  // ---------------------------------------------------------------- card enter
  /* enter(root) - every .x-card (or [data-x-enter]) under root fades/slides in as it scrolls into view, staggered 60 ms */
  function enter(root) {
    root = root || D;
    var list = root.querySelectorAll('.x-card, [data-x-enter]');
    if (reduced() || !W.IntersectionObserver) return;
    var io = new W.IntersectionObserver(function (es) {
      var k = 0;
      es.forEach(function (e) { if (!e.isIntersecting) return; var n = e.target; n.style.setProperty('--x-delay', Math.min(k++, 6) * 60 + 'ms'); n.classList.add('is-in'); replay(n.querySelector(':scope > .x-edge'), 'is-sweep'); io.unobserve(n); });
    }, { rootMargin: '0px 0px 12% 0px' });
    for (var i = 0; i < list.length; i++) { if (list[i].classList.contains('is-in')) continue; list[i].classList.add('x-enter'); io.observe(list[i]); }
  }

  // ---------------------------------------------------------------- demo fixture (clearly DEMO: shown with a dashed gold "DEMO data" chip)
  var DEMO = {
    today: { usd: 642.5, r: 1.6 },
    week: [0, 180, 95, -120, 260, 410, 642.5],
    curve: [0, 120, 80, 260, 210, 390, 520, 470, 610, 760, 700, 905, 1020, 980, 1180],
    eval: { made: 1180, target: 3000, room: 1320, maxRoom: 2000 },
    funded: { made: 401, payoutGoal: 2100 },
    tiles: [{ k: 'Week', icon: 'trendUp', v: '+$1,180', s: '+2.9R · 3 trades', tone: 'up', spark: [0, 180, 95, -120, 260, 410, 642] }, { k: 'Month', icon: 'calendar', v: '+$2,310', s: '+5.8R', tone: 'up', spark: [0, 300, 250, 800, 1200, 1100, 1700, 2310] },
      { k: 'Win rate', icon: 'target', v: '58%', s: 'last 30 trades' }, { k: 'Max DD', icon: 'shield', v: '-$740', s: '-1.8R', tone: 'dn' }],
    bots: [{ name: 'LIT', state: 'go', note: 'armed, 1 setup today' }, { name: 'ATLAS', state: 'wait', note: 'waits for 9:45' }],
    metrics: [{ k: 'Week $', v: '+$1,180', s: '+2.9R', tone: 'up' }, { k: 'Trades/wk', v: '3', s: 'target 2-4' }, { k: 'Win rate', v: '58%', s: 'last 30' },
      { k: 'Max DD', v: '-$740', s: '-1.8R', tone: 'dn' }, { k: 'PF', v: '1.84', s: 'live, 30 trades' }, { k: '$ / month', v: '+$2,310', s: 'backtest', tone: 'up' }],
    tick: [{ k: 'NQ', v: '21,482.25', tone: 'up' }, { k: 'Today', v: '+$643', tone: 'up' }, { k: 'LIT', v: 'GO' }, { k: 'ATLAS', v: 'WAIT' }, { k: 'VIX band', v: 'normal' },
      { k: 'Room 50K', v: '$1,320' }, { k: 'Next news', v: '10:00 ISM' }, { k: 'Week', v: '+$1,180', tone: 'up' }]
  };

  // ---------------------------------------------------------------- the style guide (nq/lab-style.html, also nq/lab-design.html)
  function section(root, ico, title, note) {
    var s = el('section', 'xl-sec'); s.appendChild(sechead({ icon: ico, title: title, sub: note })); root.appendChild(s);
    var g = el('div', 'xl-row'); s.appendChild(g); return g;
  }
  function mount(root, ctx) {
    ctx = ctx || {};
    var demo = ctx.demo !== false, d = DEMO, now = Date.now();
    root.classList.add('x-root');
    while (root.firstChild) root.removeChild(root.firstChild);

    // 1. hero + tiles (what screen 1 looks like)
    var hs = section(root, 'command', 'Command', 'One glance: the day in $, then R. Tap and tilt the card.'); hs.parentNode.replaceChild(sechead({ icon: 'command', kicker: 'Overview', title: 'Command', sub: 'One glance: the day in $, then R.' }), hs.parentNode.firstChild);
    var h = hero({ k: 'Today · all accounts', icon: 'bolt', usd: d.today.usd, r: d.today.r, demo: demo, sub: 'LIT +$512 · ATLAS +$131' }); parallax(h.el, 0.03);
    hs.appendChild(h.el);
    var tiles = el('div', 'x-grid');
    d.tiles.forEach(function (t) { tiles.appendChild(tile(t)); });
    var tc = card({ title: 'This week', icon: 'perf', demo: demo, tilt: true, body: [tiles] }); hs.appendChild(tc.el);
    var tickBtn = el('button', 'x-btn x-btn--gold', 'Simulate a tick', { type: 'button', 'data-xl': 'tick' }); var tv = d.today.usd;
    tickBtn.insertBefore(icon('bolt'), tickBtn.firstChild);
    tickBtn.addEventListener('click', function () { var dv = Math.round((Math.random() - 0.4) * 160) || 7; tv += dv; h.set(tv, tv / 400); });
    var tb = el('div', 'x-row'); tb.appendChild(tickBtn); tb.appendChild(el('span', 'x-muted xl-small', 'decodes in, then rolls on change')); h.el.querySelector('.x-card__body').appendChild(tb);

    // 1b. v7 holo: depth levels, edge light, scan refresh, decode, micro-labels, parallax
    var hz = section(root, 'layers', 'Holo panels', 'Depth z1-z3, edge light, HUD brackets, scan on refresh.');
    hz.parentNode.replaceChild(sechead({ icon: 'layers', kicker: 'v7 · Olympus 3000', title: 'Holo panels', sub: 'Depth z1-z3, edge light, HUD brackets, scan on refresh.' }), hz.parentNode.firstChild);
    var zc = [];
    [1, 2, 3].forEach(function (z) {
      var v = el('b', 'x-num xl-zval', fmtUsd([310, 1180, 2310][z - 1], { sign: true }));
      var c = card({ title: 'Depth z' + z, icon: ['grid', 'layers', 'sparkle'][z - 1], micro: 'SRC fixture', demo: demo, z: z, live: z === 3, tilt: true, body: [v, el('p', 'x-p xl-small', ['flat, quiet', 'the default card', 'the hero layer: live edge light'][z - 1])] });
      parallax(c.el, [0.02, 0.04, 0.07][z - 1]); hz.appendChild(c.el); zc.push({ c: c, v: v });
    });
    var acts = el('div', 'x-row'), rb = el('button', 'x-btn', 'Refresh data', { type: 'button', 'data-xl': 'scan' }), db = el('button', 'x-btn x-btn--gold', 'Decode a number', { type: 'button', 'data-xl': 'decode' });
    rb.insertBefore(icon('refresh'), rb.firstChild); db.insertBefore(icon('sparkle'), db.firstChild);
    rb.addEventListener('click', function () { zc.forEach(function (z) { z.c.refresh(); }); });
    db.addEventListener('click', function () { zc.forEach(function (z) { var n = Math.round((Math.random() - 0.3) * 4000); decode(z.v, fmtUsd(n, { sign: true })); z.v.className = 'x-num xl-zval ' + (n >= 0 ? 'x-up' : 'x-dn'); z.c.refresh(); }); });
    acts.appendChild(rb); acts.appendChild(db);
    hz.appendChild(card({ title: 'Effects', icon: 'bolt', body: [acts, el('p', 'x-p xl-small', 'Scan line + edge sweep run once per refresh. Numbers decode in 300 ms.')] }).el);

    // 2. icon set + dock
    var ic = section(root, 'grid', 'Icons', 'One line set, 24 px grid, currentColor. No emoji.');
    var dockItems = (W.NQX.icons ? W.NQX.icons.dock : ['command', 'trade', 'accounts', 'worlds', 'brain', 'core', 'market', 'ports', 'journal', 'perf', 'system']);
    var dg = el('div', 'xl-icons xl-icons--dock');
    dockItems.forEach(function (n) { var b = el('div', 'xl-icon'); b.appendChild(icon(n, { size: 28 })); b.appendChild(el('span', '', W.NQX.icons ? W.NQX.icons.label(n) : n)); dg.appendChild(b); });
    ic.appendChild(card({ title: 'Dock · 11 stations', icon: 'layers', body: [dg] }).el);
    var cg = el('div', 'xl-icons');
    (W.NQX.icons ? W.NQX.icons.names() : []).filter(function (n) { return dockItems.indexOf(n) < 0; }).forEach(function (n) { var b = el('div', 'xl-icon xl-icon--sm'); b.appendChild(icon(n, { size: 22 })); b.appendChild(el('span', '', n)); cg.appendChild(b); });
    ic.appendChild(card({ title: 'Common', icon: 'sparkle', body: [cg] }).el);
    ic.appendChild(card({ title: 'Dock (static copy)', icon: 'command', body: [tabbar(dockItems.slice(0, 5).map(function (n) { return { id: n, label: W.NQX.icons ? W.NQX.icons.label(n) : n, icon: n }; }), { value: 'command', fixed: false })] }).el);

    // 3. colour + type + depth
    var co = section(root, 'eye', 'Colour + type', 'Black depths, violet glow, gold accents, mint up, red down.');
    var sw = el('div', 'xl-sws');
    [['bg0', '#000000'], ['glass', '#16131e'], ['line', '#3e255e'], ['violet', '#9d59ee'], ['lav', '#dacbf0'], ['gold', '#f1c14b'], ['up', '#77db89'], ['dn', '#ff6b81'], ['muted', '#9d95b0']]
      .forEach(function (c) { var b = el('div', 'xl-sw'); var chip = el('i', 'xl-swc'); chip.style.background = c[1]; b.appendChild(chip); b.appendChild(el('b', '', c[0])); b.appendChild(el('span', 'x-num', c[1])); sw.appendChild(b); });
    co.appendChild(card({ title: 'Palette', icon: 'sparkle', body: [sw] }).el);
    co.appendChild(card({ title: 'Type', icon: 'journal', body: [el('div', 'x-k', 'Label · small caps'), el('h1', 'x-h1', 'Display 32'), el('p', 'x-h2', 'Title 18'), el('p', 'x-p', 'Body 15: max 12 words a card.'), el('p', 'x-num xl-tnum', '$1,111.11  $8,888.88  -$404.00')] }).el);
    var depth = el('div', 'xl-depth');
    ['bg', 'glass', 'raised', 'hero'].forEach(function (n, k) { var l = el('div', 'xl-layer xl-layer--' + k, n); depth.appendChild(l); });
    co.appendChild(card({ title: 'Depth layers', icon: 'layers', body: [depth] }).el);

    // 4. cards + age chips
    var cs = section(root, 'clock', 'Cards + age', 'Every number shows its age: LIVE, 3 min, or STALE in red.');
    cs.appendChild(card({ title: 'Live feed', icon: 'wifi', ts: now - 20e3, tilt: true, body: [big({ usd: 642.5, r: 1.6, sub: 'LIT on the 50K' }).el] }).el);
    cs.appendChild(card({ title: 'Minutes old', icon: 'clock', ts: now - 7 * 60e3, tilt: true, body: [big({ usd: -180, r: -0.5, size: 'sm', countUp: false }).el] }).el);
    cs.appendChild(card({ title: 'Stale feed', icon: 'alert', ts: now - 3 * 3600e3, tone: 'dn', body: [empty({ kind: 'stale', since: now - 3 * 3600e3, text: 'The PC stopped reporting. Last report shown.' })] }).el);
    var calls = el('div', 'xl-calls');
    [['NQX.design.age(ts)', now - 20e3, {}], ['age(ts, {fresh: 120, stale: 1800})', now - 7 * 60e3, {}], ['age(ts) · old', now - 3 * 3600e3, {}],
     ['age(ts, {tradingDay: true, lag: 1, holidays})', now - 86400e3, { tradingDay: true }], ['age(null)', null, {}], ['card({demo: true})', null, { demo: true }]]
      .forEach(function (c) { var r = el('div', 'x-split xl-call'); r.appendChild(el('code', '', c[0])); r.appendChild(age(c[1], c[2]).el); calls.appendChild(r); });
    cs.appendChild(card({ title: 'Age chip · the only one', icon: 'clock', body: [calls, el('p', 'x-p xl-small', 'No own chips: Perf, Journal, Ports and Chart switch to these calls.')] }).el);
    var nn = el('div', 'x-grid'); nn.appendChild(tile({ k: 'Today', icon: 'dollar', v: null, s: 'no PC report yet' })); nn.appendChild(tile({ k: 'Week', icon: 'trendUp', v: '+$1,180', s: '+2.9R', tone: 'up' }));
    cs.appendChild(card({ title: 'No number = —', icon: 'info', body: [nn, el('p', 'x-p xl-small', 'Missing: a muted em dash in the stat font. Never $0, a bar or "coming".')] }).el);
    cs.appendChild(card({ title: 'Loading', icon: 'refresh', ts: null, busy: true, body: [el('p', 'x-p', 'real content')] }).el);
    cs.appendChild(card({ title: 'Demo', icon: 'eye', demo: true, raise: true, body: [el('div', 'x-row', '')] }).el);
    cs.lastChild.querySelector('.x-row').appendChild(demoBadge()); cs.lastChild.querySelector('.x-row').appendChild(el('span', 'x-p', 'Fixture data: always says DEMO.'));

    // 5. progress
    var ps = section(root, 'target', 'Progress', 'To the target (gold tick), to the floor (red under 25%).');
    var e = d.eval, f = d.funded, rr = el('div', 'x-row xl-rings');
    rr.appendChild(ring({ value: e.made / e.target, label: 'to pass', tone: 'up' }).el);
    rr.appendChild(ring({ value: e.room / e.maxRoom, label: 'room', size: 76, stroke: 7 }).el);
    rr.appendChild(ring({ value: 1, label: 'done', size: 76, stroke: 7, tone: 'done', text: '✓' }).el);
    ps.appendChild(card({ title: 'Eval 50K', icon: 'target', demo: demo, tilt: true, body: [rr] }).el);
    var bc = card({ title: 'Bars', icon: 'shield', demo: demo, body: [] });
    bc.body.appendChild(bar({ label: 'To pass', kind: 'target', value: e.made / e.target, valText: fmtUsd(e.made) + ' of ' + fmtUsd(e.target), left: fmtUsd(e.target - e.made) + ' to go', right: Math.round(e.made / e.target * 100) + '%' }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'Room to the floor', kind: 'floor', value: e.room / e.maxRoom, valText: fmtUsd(e.room) + ' left', right: 'max ' + fmtUsd(e.maxRoom) }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'Close to the floor', kind: 'floor', value: 0.18, valText: fmtUsd(360) + ' left' }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'First payout (25K starts at $0)', kind: 'target', value: f.made / f.payoutGoal, target: 1, valText: fmtUsd(f.made) + ' of ' + fmtUsd(f.payoutGoal), left: 'request $1,000 at ' + fmtUsd(f.payoutGoal) }).el);
    ps.appendChild(bc.el);

    // 6. status + sparkline
    var st = section(root, 'cpu', 'Status + lines', 'GO breathes, OFF is hollow. Lines glow, gold dot = now.');
    var pc = card({ title: 'Bots', icon: 'system', demo: demo, body: [] }), prow = el('div', 'x-row');
    ['go', 'wait', 'halt', 'off'].forEach(function (x) { prow.appendChild(pill(x)); }); pc.body.appendChild(prow); pc.body.appendChild(el('div', 'xl-gap'));
    d.bots.forEach(function (b) { var r = el('div', 'x-split xl-botrow'), l = el('div', 'x-row'); l.appendChild(pill(b.state, null, { sm: true })); l.appendChild(el('b', '', b.name)); r.appendChild(l); r.appendChild(el('span', 'x-muted', b.note)); pc.body.appendChild(r); });
    st.appendChild(pc.el);
    st.appendChild(card({ title: 'Equity · week', icon: 'trendUp', demo: demo, body: [spark(d.curve, { h: 64, label: 'Equity' })] }).el);
    st.appendChild(card({ title: 'Red day', icon: 'trendDown', demo: demo, body: [spark([0, -40, 30, -90, -60, -150, -120, -210], { h: 64 })] }).el);

    // 7. controls
    var ct = section(root, 'settings', 'Controls', 'Segmented, buttons, expand, sheet, toast.');
    var out = el('p', 'x-p xl-out', 'Showing: Today');
    var s1 = seg([{ id: 'd', label: 'Today' }, { id: 'w', label: 'Week' }, { id: 'm', label: 'Month' }, { id: 'a', label: 'All' }], { label: 'Range', onChange: function (id) { out.textContent = 'Showing: ' + { d: 'Today', w: 'Week', m: 'Month', a: 'All' }[id]; } });
    ct.appendChild(card({ title: 'Range', icon: 'calendar', body: [s1.el, out] }).el);
    var shDemo = sheet({ title: 'Why WAIT?', body: ['ATLAS waits for 9:45 ET before it looks for a sweep.', grid([{ k: 'Opens', v: '9:45' }, { k: 'Risk / trade', v: '$250', s: '1R' }])] });
    var sb = el('button', 'x-btn', 'Open sheet', { type: 'button', 'data-xl': 'sheet' }); sb.insertBefore(icon('layers'), sb.firstChild); sb.addEventListener('click', shDemo.open);
    var brow = el('div', 'x-row'); brow.appendChild(sb);
    var g2 = el('button', 'x-btn x-btn--gold', 'Gold', { type: 'button' }), g3 = el('button', 'x-btn x-btn--ghost', 'Ghost', { type: 'button' });
    brow.appendChild(g2); brow.appendChild(g3); brow.appendChild(ibtn('refresh', 'Refresh')); brow.appendChild(ibtn('share', 'Share'));
    var trow = el('div', 'x-row');
    [['Saved', 'up'], ['Feed is 7 min old', 'warn'], ['LIT halted: daily loss hit', 'dn'], ['Copied', '']].forEach(function (t, k) {
      var b = el('button', 'x-btn x-btn--ghost', 'Toast ' + (k + 1), { type: 'button', 'data-xl': 'toast' + k }); b.addEventListener('click', function () { toast(t[0], { tone: t[1] }); }); trow.appendChild(b); });
    ct.appendChild(card({ title: 'Buttons', icon: 'bolt', body: [brow, el('div', 'xl-gap'), trow, expand({ summary: 'Why this trade?', body: ['Swept the Asia low, closed back inside, stop 1 tick past the sweep.'] })] }).el);
    var chips = el('div', 'x-row'); chips.appendChild(el('span', 'x-chip', 'chip')); chips.appendChild(el('span', 'x-chip x-chip--gold', 'gold chip'));
    var lv = el('b', 'x-num xl-live', fmtUsd(d.today.usd, { sign: true })); live(lv, 'up');
    var dots = el('div', 'x-row'); dots.appendChild(el('span', 'x-dot')); dots.appendChild(el('span', 'x-muted', 'live')); dots.appendChild(el('span', 'x-dot x-dot--up')); dots.appendChild(el('span', 'x-dot x-dot--off')); dots.appendChild(el('span', 'x-muted', 'off'));
    ct.appendChild(card({ title: 'Live value', icon: 'flame', demo: demo, body: [lv, el('div', 'xl-gap'), dots, el('div', 'xl-gap'), chips] }).el);

    // 8. states + grid + ticker
    var es = section(root, 'info', 'States', 'Never blank: skeleton, then DEMO, then an honest line.');
    es.appendChild(card({ title: 'Error', icon: 'alert', body: [empty({ kind: 'error', title: 'Could not load trades', text: 'Showing the last saved copy.' })] }).el);
    es.appendChild(card({ title: 'Empty', icon: 'journal', body: [empty({ title: 'No trades today', text: 'Normal on 2-3 days a week.' })] }).el);
    es.appendChild(card({ title: 'Metric grid', icon: 'grid', demo: demo, body: [grid(d.metrics)] }).el);
    es.appendChild(ticker(d.tick, { label: 'Market and bots' }));

    enter(root);
    return { demo: DEMO, sheet: shDemo, hero: h };
  }

  /* gl station flights: window 'nqx-gl-station' fires at the start of the 340 ms flight; on arrival the panels on screen re-run the edge sweep + scan */
  W.addEventListener('nqx-gl-station', function () {
    if (reduced()) return;
    setTimeout(function () {
      var vh = W.innerHeight || 800, list = D.querySelectorAll('.x-card, .x-holo');
      for (var i = 0; i < list.length; i++) { var r = list[i].getBoundingClientRect(); if (r.bottom > 0 && r.top < vh && r.width) scan(list[i]); }
    }, 340);
  });

  NQX.design = {
    version: '8.0.0', mount: mount, holo: holo, scan: scan, decode: decode, roll: roll, parallax: parallax, more: more, icon: icon, odometer: odometer, tilt: tilt, offscreen: offscreen, tradingDaysBehind: tradingDaysBehind, sechead: sechead, hero: hero, tile: tile, expand: expand, ibtn: ibtn, demoBadge: demoBadge, el: el, svg: sv, reduced: reduced, tone: tone,
    fmtUsd: fmtUsd, fmtR: fmtR, fmtPct: fmtPct, fmtClock: fmtClock, fmtAgo: fmtAgo, toMs: toMs,
    age: age, card: card, skeleton: skeleton, big: big, countUp: countUp, flip: flip, flash: flash, live: live,
    ring: ring, bar: bar, pill: pill, spark: spark, seg: seg, tabbar: tabbar, sheet: sheet, toast: toast,
    empty: empty, grid: grid, ticker: ticker, enter: enter, demo: DEMO
  };
})();
