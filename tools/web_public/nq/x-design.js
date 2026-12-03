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
    l.href = ME ? ME.replace(/x-design\.js(\?.*)?$/, 'x-design-more.css?v=1') : 'x-design-more.css?v=1';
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
    o = o || {}; var n = num(v); if (n == null) return '-';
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

  // ---------------------------------------------------------------- data-age chip
  /* age(ts, {fresh: 120, stale: 900, now, demo}) -> {el, level, text, update()}. ts = ISO / epoch s / epoch ms.
     level: fresh | stale | old | none | demo. The chip ticks itself every 15 s while it is on the page. */
  function age(ts, o) {
    o = o || {};
    var chip = el('span', 'x-age', '', { role: 'status' }), timer = null;
    function update() {
      var ms = toMs(ts), now = o.now != null ? toMs(o.now) : Date.now(), lvl, txt;
      if (o.demo) { lvl = 'demo'; txt = 'DEMO data'; }
      else if (ms == null) { lvl = 'none'; txt = 'no data'; }
      else {
        var s = (now - ms) / 1000;
        lvl = s <= (o.fresh || 120) ? 'fresh' : s <= (o.stale || 900) ? 'stale' : 'old';
        txt = s > 86400 ? 'since ' + new Date(ms).toISOString().slice(5, 10) : (lvl === 'old' ? 'old · ' : '') + fmtAgo(s);
      }
      chip.className = 'x-age x-age--' + lvl; chip.textContent = txt;
      chip.setAttribute('title', ms == null ? 'No time stamp' : 'Data time ' + fmtClock(ms) + ' New York');
      api.level = lvl; api.text = txt;
      if (o.now == null && !o.demo && ms != null && !timer) timer = setInterval(function () { if (!chip.isConnected) { clearInterval(timer); timer = null; return; } update(); }, 15000);
    }
    var api = { el: chip, update: update, set: function (t) { ts = t; update(); } };
    update(); return api;
  }

  // ---------------------------------------------------------------- card
  /* card({title, ts, ageOpts, demo, tone: 'up'|'dn', raise, busy, body: node|[nodes], foot}) -> {el, body, head, setBusy(b), age} */
  function card(o) {
    o = o || {};
    var c = el('section', 'x-card' + (o.raise ? ' x-card--raise' : '') + (o.tone === 'up' ? ' x-card--up' : o.tone === 'dn' ? ' x-card--dn' : '') + (o.cls ? ' ' + o.cls : ''));
    var head = el('header', 'x-card__head'), body = el('div', 'x-card__body'), a = null;
    if (o.title) { var h = el('h3', 'x-card__title', o.title); head.appendChild(h); var id = 'xc' + Math.random().toString(36).slice(2, 8); h.id = id; c.setAttribute('aria-labelledby', id); }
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
    return { el: c, body: body, head: head, age: a, setBusy: setBusy };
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
      r.textContent = rr == null ? '' : fmtR(rr);
      if (n == null) { u.textContent = '-'; cur = null; return; }
      if (animate === false || cur == null && o.countUp === false) { u.textContent = fmt(n); }
      else if (cur == null) countUp(u, 0, n, fmt);
      else if (cur !== n) { u.textContent = fmt(n); flip(u, n > cur ? 'up' : 'dn'); }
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
    s.appendChild(tr); s.appendChild(arc); w.appendChild(s);
    var mid = el('div', 'x-ring__mid'), val = el('b', 'x-ring__val x-num'), lbl = el('span', 'x-ring__lbl', o.label || '');
    mid.appendChild(val); if (o.label) mid.appendChild(lbl); w.appendChild(mid);
    function set(v, text) {
      var p = clamp01(num(v) || 0);
      arc.setAttribute('stroke-dashoffset', (C * (1 - p)).toFixed(2));
      arc.style.opacity = p > 0 ? '1' : '0';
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
  /* tabbar([{id, label, ico, href}], {value, onChange, fixed: true}) */
  function tabbar(items, o) {
    o = o || {};
    var nav = el('nav', 'x-tabbar' + (o.fixed === false ? ' x-tabbar--static' : ''), '', { 'aria-label': o.label || 'Sections' });
    items.forEach(function (it) {
      var a = el(it.href ? 'a' : 'button', 'x-tab', '', it.href ? { href: it.href } : { type: 'button' });
      a.appendChild(el('span', 'x-tab__ico', it.ico || '•', { 'aria-hidden': 'true' })); a.appendChild(el('span', '', it.label));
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
      m.appendChild(el('span', 'x-metric__k', it.k)); m.appendChild(el('b', 'x-metric__v x-num', it.v == null ? '-' : it.v));
      if (it.s) m.appendChild(el('span', 'x-metric__s', it.s));
      g.appendChild(m);
    });
    return g;
  }

  // ---------------------------------------------------------------- ticker strip
  /* ticker([{k, v, tone}], {seconds: 40, label}) ; pauses when off screen / tab hidden; reduced motion = a swipeable strip */
  function ticker(items, o) {
    o = o || {}; more();
    var w = el('div', 'x-ticker', '', { role: 'region', 'aria-label': o.label || 'Ticker' }), run = el('div', 'x-ticker__run');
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
      es.forEach(function (e) { if (!e.isIntersecting) return; var n = e.target; n.style.setProperty('--x-delay', Math.min(k++, 6) * 60 + 'ms'); n.classList.add('is-in'); io.unobserve(n); });
    }, { rootMargin: '0px 0px -6% 0px' });
    for (var i = 0; i < list.length; i++) { if (list[i].classList.contains('is-in')) continue; list[i].classList.add('x-enter'); io.observe(list[i]); }
  }

  // ---------------------------------------------------------------- demo fixture (clearly DEMO: shown with a dashed gold "DEMO data" chip)
  var DEMO = {
    today: { usd: 642.5, r: 1.6 },
    week: [0, 180, 95, -120, 260, 410, 642.5],
    curve: [0, 120, 80, 260, 210, 390, 520, 470, 610, 760, 700, 905, 1020, 980, 1180],
    eval: { made: 1180, target: 3000, room: 1320, maxRoom: 2000 },
    funded: { made: 401, payoutGoal: 2100 },
    bots: [{ name: 'LIT', state: 'go', note: 'armed, 1 setup today' }, { name: 'ATLAS', state: 'wait', note: 'waits for 9:45' }],
    metrics: [{ k: 'Week $', v: '+$1,180', s: '+2.9R', tone: 'up' }, { k: 'Trades/wk', v: '3', s: 'target 2-4' }, { k: 'Win rate', v: '58%', s: 'last 30' },
      { k: 'Max DD', v: '-$740', s: '-1.8R', tone: 'dn' }, { k: 'PF', v: '1.84', s: 'live, 30 trades' }, { k: '$ / month', v: '+$2,310', s: 'backtest', tone: 'up' }],
    tick: [{ k: 'NQ', v: '21,482.25', tone: 'up' }, { k: 'Today', v: '+$643', tone: 'up' }, { k: 'LIT', v: 'GO' }, { k: 'ATLAS', v: 'WAIT' }, { k: 'VIX band', v: 'normal' },
      { k: 'Room 50K', v: '$1,320' }, { k: 'Next news', v: '10:00 ISM' }, { k: 'Week', v: '+$1,180', tone: 'up' }]
  };

  // ---------------------------------------------------------------- the style guide (lab page)
  function section(root, title, note) {
    var s = el('section', 'xl-sec'); s.appendChild(el('h2', 'xl-h', title)); if (note) s.appendChild(el('p', 'xl-note', note)); root.appendChild(s);
    var g = el('div', 'xl-row'); s.appendChild(g); return g;
  }
  function mount(root, ctx) {
    ctx = ctx || {};
    var demo = ctx.demo !== false, d = DEMO, now = Date.now();
    root.classList.add('x-root');
    while (root.firstChild) root.removeChild(root.firstChild);

    // tokens
    var sw = section(root, 'Colours', 'OLYMPUS NIGHT: black, violet outlines + glow, gold only for small accents, mint = good, red = bad.');
    [['bg0', '#000000'], ['card', '#16131e'], ['line', '#3e255e'], ['line-2', '#4d2e76'], ['violet', '#9d59ee'], ['lav', '#dacbf0'], ['gold', '#f1c14b'], ['up', '#77db89'], ['dn', '#f87171'], ['muted', '#9a95a8']]
      .forEach(function (c) { var b = el('div', 'xl-sw'); var chip = el('i', 'xl-swc'); chip.style.background = c[1]; b.appendChild(chip); b.appendChild(el('b', '', c[0])); b.appendChild(el('span', 'x-num', c[1])); sw.appendChild(b); });
    var ty = section(root, 'Type', 'Tabular numbers for every $ (digits line up, nothing jumps when they change).');
    var tc = card({ body: [el('div', 'x-k', 'Label · x-k'), el('h1', 'x-h1', 'Heading 32'), el('p', 'x-h2', 'Sub heading 18'), el('p', 'x-p', 'Body 15: plain words, $ first, R second.'),
      el('p', 'x-num xl-tnum', '$1,111.11  $8,888.88  -$404.00')] });
    ty.appendChild(tc.el);

    // cards
    var cs = section(root, 'Card', 'Header + data-age chip (fresh / stale / old / none / demo) and a loading skeleton.');
    var c1 = card({ title: 'Today', ts: now - 25e3, body: [big({ usd: d.today.usd, r: d.today.r, live: true, sub: 'LIT on the 50K' }).el] }); cs.appendChild(c1.el);
    var c2 = card({ title: 'Stale feed', ts: now - 7 * 60e3, body: [big({ usd: -180, r: -0.5, size: 'sm', countUp: false }).el] }); cs.appendChild(c2.el);
    var c3 = card({ title: 'Old feed', ts: now - 3 * 3600e3, tone: 'dn', body: [empty({ kind: 'stale', since: now - 3 * 3600e3, text: 'The PC stopped reporting. Numbers below are its last report.' })] }); cs.appendChild(c3.el);
    var c4 = card({ title: 'Loading', ts: null, busy: true, body: [el('p', 'x-p', 'real content')] }); cs.appendChild(c4.el);
    var c5 = card({ title: 'Demo', demo: true, raise: true, body: [el('p', 'x-p', 'Fixture data shows a dashed gold DEMO chip, never a fake time.')] }); cs.appendChild(c5.el);

    // big numbers
    var bs = section(root, 'Big number', 'Counts up once, then flips on change. Mint up, red down. $ then R.');
    var hero = big({ usd: d.today.usd, r: d.today.r, size: 'hero', live: true, sub: 'today, all accounts' });
    var hc = card({ title: 'Hero', demo: demo, raise: true, body: [hero.el] }); bs.appendChild(hc.el);
    var b2 = big({ usd: -312, r: -0.8, sub: 'ATLAS today' }); bs.appendChild(card({ title: 'Loss', demo: demo, body: [b2.el] }).el);
    var b3 = big({ usd: 0, r: 0, sub: 'flat' }); bs.appendChild(card({ title: 'Flat', demo: demo, body: [b3.el] }).el);
    var tickBtn = el('button', 'x-btn x-btn--gold', 'Simulate a tick', { type: 'button', 'data-xl': 'tick' });
    var tv = d.today.usd;
    tickBtn.addEventListener('click', function () { var dv = Math.round((Math.random() - 0.4) * 160); tv += dv; hero.set(tv, tv / 400); flash(hero.el.querySelector('.x-big__usd'), dv >= 0 ? 'up' : 'dn'); });
    hc.body.appendChild(el('div', 'xl-gap')); hc.body.appendChild(tickBtn);

    // progress
    var ps = section(root, 'Progress', 'Ring + bar. To the target (gold tick) and to the floor (red, room left).');
    var e = d.eval, f = d.funded;
    var rc = card({ title: 'Eval 50K', demo: demo, body: [] });
    var rr = el('div', 'x-row');
    rr.appendChild(ring({ value: e.made / e.target, label: 'to pass', tone: 'up' }).el);
    rr.appendChild(ring({ value: e.room / e.maxRoom, label: 'room', size: 72, stroke: 7 }).el);
    rr.appendChild(ring({ value: 1, label: 'done', size: 72, stroke: 7, tone: 'done', text: '✓' }).el);
    rc.body.appendChild(rr); ps.appendChild(rc.el);
    var bc = card({ title: 'Bars', demo: demo, body: [] });
    bc.body.appendChild(bar({ label: 'To pass', kind: 'target', value: e.made / e.target, valText: fmtUsd(e.made) + ' of ' + fmtUsd(e.target), left: fmtUsd(e.target - e.made) + ' to go', right: Math.round(e.made / e.target * 100) + '%' }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'Room to the floor', kind: 'floor', value: e.room / e.maxRoom, valText: fmtUsd(e.room) + ' left', left: 'floor', right: 'max ' + fmtUsd(e.maxRoom) }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'Close to the floor', kind: 'floor', value: 0.18, valText: fmtUsd(360) + ' left' }).el);
    bc.body.appendChild(el('div', 'xl-gap'));
    bc.body.appendChild(bar({ label: 'First payout (25K, starts at $0)', kind: 'target', value: f.made / f.payoutGoal, target: 1, valText: fmtUsd(f.made) + ' of ' + fmtUsd(f.payoutGoal), left: fmtUsd(f.payoutGoal - f.made) + ' to the $1,000 request' }).el);
    ps.appendChild(bc.el);

    // pills
    var pl = section(root, 'Status pill', 'GO / WAIT / HALT / OFF. GO breathes; OFF is hollow.');
    var pc = card({ title: 'Bots', demo: demo, body: [] }), prow = el('div', 'x-row');
    ['go', 'wait', 'halt', 'off'].forEach(function (s) { prow.appendChild(pill(s)); });
    pc.body.appendChild(prow); pc.body.appendChild(el('div', 'xl-gap'));
    d.bots.forEach(function (b) { var r = el('div', 'x-split xl-botrow'); var l = el('div', 'x-row'); l.appendChild(pill(b.state, null, { sm: true })); l.appendChild(el('b', '', b.name)); r.appendChild(l); r.appendChild(el('span', 'x-muted', b.note)); pc.body.appendChild(r); });
    pl.appendChild(pc.el);

    // sparkline
    var sp = section(root, 'Sparkline', 'SVG, zero line dashed, gold dot on the last value.');
    var spc = card({ title: 'Equity (week)', demo: demo, body: [spark(d.curve, { h: 56, label: 'Equity' })] });
    sp.appendChild(spc.el);
    var spd = card({ title: 'Red day', demo: demo, body: [spark([0, -40, 30, -90, -60, -150, -120, -210], { h: 56 })] }); sp.appendChild(spd.el);
    sp.appendChild(card({ title: 'One point', demo: demo, body: [spark([5], { emptyTitle: 'Not enough trades for a line', emptyText: 'Needs 2 or more.' })] }).el);

    // segmented + tabbar
    var sg = section(root, 'Segmented control + tab bar', 'Thumb slides by transform; arrow keys work.');
    var out = el('p', 'x-p xl-out', 'Showing: Today');
    var s1 = seg([{ id: 'd', label: 'Today' }, { id: 'w', label: 'Week' }, { id: 'm', label: 'Month' }, { id: 'a', label: 'All' }], { label: 'Range', onChange: function (id) { out.textContent = 'Showing: ' + { d: 'Today', w: 'Week', m: 'Month', a: 'All' }[id]; } });
    var sgc = card({ title: 'Range', body: [s1.el, out] }); sg.appendChild(sgc.el);
    sg.appendChild(card({ title: 'Tab bar (static copy)', body: [tabbar([{ id: 'now', label: 'Now', ico: '◉' }, { id: 'acc', label: 'Accounts', ico: '▦' }, { id: 'chart', label: 'Chart', ico: '⌁' }, { id: 'trades', label: 'Trades', ico: '≡' }, { id: 'more', label: 'More', ico: '⋯' }], { value: 'now', fixed: false })] }).el);

    // sheet + toast
    var st = section(root, 'Bottom sheet + toast', 'Sheet: tap outside, Esc, ✕ or swipe the handle down. Toasts stack (max 3).');
    var shDemo = sheet({ title: 'Why WAIT?', body: ['ATLAS waits for 9:45 New York time before it looks for a sweep.', grid([{ k: 'Opens', v: '9:45' }, { k: 'Risk / trade', v: '$250', s: '1R' }])] });
    var sb = el('button', 'x-btn', 'Open sheet', { type: 'button', 'data-xl': 'sheet' }); sb.addEventListener('click', shDemo.open);
    var tb = el('div', 'x-row');
    [['Saved', 'up'], ['Feed is 7 min old', 'warn'], ['LIT halted: daily loss hit', 'dn'], ['Copied', '']].forEach(function (t, i) {
      var b = el('button', 'x-btn x-btn--ghost', 'Toast ' + (i + 1), { type: 'button', 'data-xl': 'toast' + i }); b.addEventListener('click', function () { toast(t[0], { tone: t[1] }); }); tb.appendChild(b); });
    var stc = card({ title: 'Overlays', body: [sb, el('div', 'xl-gap'), tb] }); st.appendChild(stc.el);

    // empty / error
    var es = section(root, 'Empty / error state', 'Never blank: skeleton, then demo, then an honest line with the time.');
    es.appendChild(card({ title: 'Stale', body: [empty({ kind: 'stale', since: now - 52 * 60e3, text: 'The PC has not posted for 52 min. Last numbers are shown greyed.' })] }).el);
    es.appendChild(card({ title: 'Error', body: [empty({ kind: 'error', title: 'Could not load trades.json', text: 'Showing the last saved copy. Pull down to try again.' })] }).el);
    es.appendChild(card({ title: 'Empty', body: [empty({ title: 'No trades today', text: 'LIT took no setup. That is normal on 2-3 days a week.' })] }).el);

    // metric grid
    var mg = section(root, 'Metric grid', 'Fits its card: 2 across in a phone card, more on a wide desktop card.');
    mg.appendChild(card({ title: 'This week', demo: demo, body: [grid(d.metrics)] }).el);

    // ticker
    var tk = section(root, 'Ticker strip', 'Runs by transform; pauses on touch and off screen; reduced motion = swipe strip.');
    tk.appendChild(ticker(d.tick, { label: 'Market and bots' }));

    // motion
    var mo = section(root, 'Motion', 'Live glow, number flip, change flash, card enter. All off under reduced motion.');
    var lv = el('b', 'x-num xl-live', fmtUsd(d.today.usd, { sign: true })); live(lv, 'up');
    var dot = el('div', 'x-row'); dot.appendChild(el('span', 'x-dot')); dot.appendChild(el('span', 'x-muted', 'live dot (gold)')); dot.appendChild(el('span', 'x-dot x-dot--up')); dot.appendChild(el('span', 'x-dot x-dot--off')); dot.appendChild(el('span', 'x-muted', 'off'));
    mo.appendChild(card({ title: 'Live value', demo: demo, body: [lv, el('div', 'xl-gap'), dot] }).el);
    var btns = el('div', 'x-row'), bb1 = el('button', 'x-btn', 'Button', { type: 'button' }), bb2 = el('button', 'x-btn x-btn--gold', 'Gold button', { type: 'button' }), bb3 = el('button', 'x-btn x-btn--ghost', 'Ghost', { type: 'button' });
    btns.appendChild(bb1); btns.appendChild(bb2); btns.appendChild(bb3); btns.appendChild(el('span', 'x-chip', 'chip')); btns.appendChild(el('span', 'x-chip x-chip--gold', 'gold chip'));
    mo.appendChild(card({ title: 'Buttons + chips', body: [btns] }).el);

    enter(root);
    return { demo: DEMO, sheet: shDemo };
  }

  NQX.design = {
    version: '1.1.0', mount: mount, more: more, el: el, svg: sv, reduced: reduced, tone: tone,
    fmtUsd: fmtUsd, fmtR: fmtR, fmtPct: fmtPct, fmtClock: fmtClock, fmtAgo: fmtAgo, toMs: toMs,
    age: age, card: card, skeleton: skeleton, big: big, countUp: countUp, flip: flip, flash: flash, live: live,
    ring: ring, bar: bar, pill: pill, spark: spark, seg: seg, tabbar: tabbar, sheet: sheet, toast: toast,
    empty: empty, grid: grid, ticker: ticker, enter: enter, demo: DEMO
  };
})();
