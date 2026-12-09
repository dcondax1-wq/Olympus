/* MOTION3D (day-olymp3d 2026-12-07; owner: "a lot isn't 3D proof: moving effects, high quality, 3D numbers, moving activity").
   One small shared module for the NQ screens (no libraries, no CDN, no new data). Loaded after the page's load event (motion3d.css first).
   What it adds (each one only where its element exists):
     - count-up 3D numbers: Motion3D.count(el) rolls the first $ / number in el from its last shown value (0 the first time) to the
       final one. The element's own textContent is ALWAYS the final text (screen readers, tests, copy); the moving digits are a
       ::after layer (data-m3-show), so nothing reflows. Layered text-shadow depth via .m3-3d.
     - glassy depth cards with a slow light sweep (.m3-glass + one .m3-sheen child: a transform-only band)
     - progress bars: fill animates in (todaycard.js), a shimmer and a glowing head (.m3-head, transform only)
     - LIVE pills with a pulse ring (css on .tdc-st.live)
     - a breathing live price tag over the chart (top right, left of the price scale): flashes green / red when the PC's price changes
     - the chart + footprint boxes: a depth frame, a moving scan line and a light layer that drifts with the scroll (parallax)
     - the ACTIVITY strip (#m3Tick, under the Today card): the latest events the page already has (the PC's event log, the bots'
       thought log, the last closed trades), scrolling slowly
     - [data-m3-tilt]: a small lean toward the finger (pointer only, no gyro / permission), springs back on release
   Off: prefers-reduced-motion, localStorage oly.fx = off, html[data-oly-fx-ui=off] -> html.m3-still: no movement at all (the numbers
   show their final value at once, the strip is a plain scrollable row). Every loop pauses off-screen (IntersectionObserver) and while the
   page is hidden (visibilitychange: html.m3-hidden). Never shows an account id or a hidden bot. window.Motion3D is the API + test hook. */
(function () {
  'use strict';
  if (window.Motion3D) return;
  var doc = document, root = doc.documentElement;
  function still() {
    try { if (matchMedia('(prefers-reduced-motion: reduce)').matches) return true; } catch (e) { /* old browser */ }
    try { if (localStorage.getItem('oly.fx') === 'off') return true; } catch (e) { /* private mode */ }
    return root.getAttribute('data-oly-fx-ui') === 'off';
  }
  function el(tag, cls, txt) { var e = doc.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function isObj(v) { return v != null && typeof v === 'object' && !Array.isArray(v); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  var STILL = still();
  root.classList.toggle('m3-still', STILL);
  root.classList.add('m3-on');
  try { matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', function () { STILL = still(); root.classList.toggle('m3-still', STILL); }); } catch (e) { /* old Safari */ }
  function vis() { root.classList.toggle('m3-hidden', doc.visibilityState === 'hidden'); }
  doc.addEventListener('visibilitychange', vis); vis();

  // ------------------------------------------------------------------ in view (the infinite loops run only while their card is on screen)
  var io = typeof IntersectionObserver === 'function' ? new IntersectionObserver(function (es) {
    es.forEach(function (e) { e.target.classList.toggle('m3-in', e.isIntersecting); });
  }, { rootMargin: '60px 0px' }) : null;
  function watch(x) { if (!x || x.__m3w) return; x.__m3w = 1; if (io) io.observe(x); else x.classList.add('m3-in'); }

  // ------------------------------------------------------------------ count-up numbers
  var LAST = {};   // key -> the last value shown (a redraw with the same number does not roll again)
  var NUM = /(-?\$?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?/;
  function fmtLike(v, dec, comma) { var s = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); return comma ? s : s.replace(/,/g, ''); }
  function count(e, opts) {
    if (!e) return;
    var o = opts || {}, txt = e.textContent || '', m = NUM.exec(txt);
    if (!m) return;
    var dec = m[3] ? m[3].length - 1 : 0, comma = m[2].indexOf(',') >= 0 || (+m[2].replace(/,/g, '') >= 1000 && /\$/.test(m[1]));
    var to = +(m[2].replace(/,/g, '') + (m[3] || ''));
    var key = o.key || e.getAttribute('data-m3-key') || '', from = key && LAST[key] != null ? LAST[key] : (o.from != null ? o.from : 0);
    e.classList.add('m3-cnt'); e.setAttribute('data-m3-to', String(to));
    if (key) LAST[key] = to;
    if (e.__m3raf) { cancelAnimationFrame(e.__m3raf); e.__m3raf = 0; }
    if (STILL || from === to) { e.classList.remove('m3-run'); e.setAttribute('data-m3-show', txt); e.setAttribute('data-m3-done', '1'); return; }
    var pre = txt.slice(0, m.index), post = txt.slice(m.index + m[0].length), t0 = 0, dur = o.ms || Math.min(1400, 650 + String(Math.round(to)).length * 90);
    e.removeAttribute('data-m3-done'); e.classList.add('m3-run');
    function frame(ts) {
      if (!t0) t0 = ts;
      var k = Math.min(1, (ts - t0) / dur), ease = 1 - Math.pow(1 - k, 3), v = from + (to - from) * ease;
      e.setAttribute('data-m3-show', pre + m[1] + fmtLike(v, dec, comma) + post);
      if (k < 1) { e.__m3raf = requestAnimationFrame(frame); return; }
      e.__m3raf = 0; e.classList.remove('m3-run'); e.setAttribute('data-m3-show', txt); e.setAttribute('data-m3-done', '1');
    }
    e.__m3raf = requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------------ glass sweep + tilt
  function glass(card) {
    if (!card) return;
    card.classList.add('m3-glass');
    if (!card.querySelector(':scope > .m3-sheen')) { var s = el('span', 'm3-sheen'); s.setAttribute('aria-hidden', 'true'); s.appendChild(el('i')); card.appendChild(s); }
    watch(card);
  }
  function tilt(x) {
    if (!x || x.__m3t) return; x.__m3t = 1; x.setAttribute('data-m3-tilt', '');
    var raf = 0, rx = 0, ry = 0;
    function apply() { raf = 0; x.style.setProperty('--m3-rx', rx.toFixed(2) + 'deg'); x.style.setProperty('--m3-ry', ry.toFixed(2) + 'deg'); }
    x.addEventListener('pointermove', function (ev) {
      if (STILL) return;
      var r = x.getBoundingClientRect(); if (!r.width || !r.height) return;
      ry = ((ev.clientX - r.left) / r.width - 0.5) * 6; rx = -((ev.clientY - r.top) / r.height - 0.5) * 5;
      x.classList.add('m3-lean'); if (!raf) raf = requestAnimationFrame(apply);
    }, { passive: true });
    function back() { rx = 0; ry = 0; x.classList.remove('m3-lean'); if (!raf) raf = requestAnimationFrame(apply); }
    x.addEventListener('pointerleave', back, { passive: true }); x.addEventListener('pointerup', back, { passive: true }); x.addEventListener('pointercancel', back, { passive: true });
  }

  // ------------------------------------------------------------------ the Today card (todaycard.js calls this after each draw)
  function today(box) {
    box = box || doc.getElementById('todayCard');
    if (!box || box.hidden) return;
    glass(box);
    box.querySelectorAll('.tdc-goal').forEach(function (g) { g.classList.add('m3-3d'); count(g, { key: 'goal:' + ((g.closest('[data-acct]') || {}).getAttribute ? g.closest('[data-acct]').getAttribute('data-acct') : '') }); });
    box.querySelectorAll('.tdc-a').forEach(tilt);
  }

  // ------------------------------------------------------------------ the chart + footprint frames
  var frames = [];
  function frame(x) {
    if (!x || x.__m3f) return; x.__m3f = 1;
    x.classList.add('m3-frame');
    var sc = el('span', 'm3-scan'); sc.setAttribute('aria-hidden', 'true'); x.appendChild(sc);
    var gl = el('span', 'm3-par'); gl.setAttribute('aria-hidden', 'true'); x.appendChild(gl);
    frames.push(gl); watch(x);
  }
  var parRaf = 0;
  function parallax() {
    parRaf = 0; if (STILL) return;
    var vh = innerHeight || 800;
    frames.forEach(function (g) {
      var b = g.parentNode; if (!b || !b.classList.contains('m3-in')) return;
      var r = b.getBoundingClientRect(), c = (r.top + r.height / 2 - vh / 2) / vh;   // -1 .. 1 across the screen
      g.style.transform = 'translate3d(0,' + (c * -28).toFixed(1) + 'px,0)';
    });
  }
  addEventListener('scroll', function () { if (!parRaf && frames.length) parRaf = requestAnimationFrame(parallax); }, { passive: true });

  // ------------------------------------------------------------------ the breathing price tag
  var PX = { v: null, t: null, tag: null };
  function lite() { var F = window.TODAY_CARD_FIXTURE; if (F && F.lite) return F.lite; try { return (window.NQ_FEED && window.NQ_FEED.cached && window.NQ_FEED.cached()) || null; } catch (e) { return null; } }
  function pcPx() {
    var L = lite(), best = null;
    if (L && typeof L.price === 'number' && isFinite(L.price)) best = { px: L.price, t: +L.t || null };
    try { var S = window.NQCHART && window.NQCHART.S; if (S && S.pc && typeof S.pc.px === 'number' && (!best || (+S.pc.t || 0) > (best.t || 0))) best = { px: S.pc.px, t: +S.pc.t || null }; } catch (e) { /* none */ }
    return best;
  }
  function ago(t) { if (!t) return ''; var s = Math.max(0, Date.now() / 1000 - t); return s < 90 ? 'now' : s < 3600 ? Math.round(s / 60) + 'm' : s < 86400 ? Math.round(s / 3600) + 'h' : Math.round(s / 86400) + 'd'; }
  function price() {
    var card = doc.getElementById('chartCard'); if (!card) return;
    var p = pcPx();
    var tag = PX.tag;
    if (!tag) {
      var host = doc.getElementById('chartBox'); if (!host) return;   // an overlay in the chart box: no layout shift when it arrives
      tag = PX.tag = el('span', 'm3-px'); tag.id = 'm3Px'; tag.setAttribute('role', 'status'); tag.setAttribute('aria-live', 'off');
      tag.appendChild(el('i', 'm3-pxd')); tag.appendChild(el('b', 'm3-pxv')); tag.appendChild(el('small', 'm3-pxa'));
      host.appendChild(tag); watch(tag);
    }
    if (!p) { tag.hidden = true; return; }
    // day-ascend-chart: when the chart's own badge already says "Chart stopped HH:MM at X · PC price HH:MM Y" (nqchart.js age(), class
    // pcnow), this second tag only repeated Y on top of it (the owner's 12-08 screenshot: two labels over each other): it steps aside
    var ag = doc.getElementById('chartAge');
    if (ag && !ag.hidden && /\bpcnow\b/.test(ag.className)) { tag.hidden = true; return; }
    var msg = doc.getElementById('chartMsg');   // the chart's own message ("Could not reach ...") owns the box: the tag steps aside
    tag.hidden = !!(msg && !msg.hidden && msg.offsetParent !== null);
    var b = tag.querySelector('.m3-pxv'), a = tag.querySelector('.m3-pxa');
    var txt = 'NQ ' + p.px.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    if (b.textContent !== txt) b.textContent = txt;
    a.textContent = p.t ? ' · ' + ago(p.t) : '';
    tag.setAttribute('aria-label', 'NQ now from the PC: ' + txt.slice(3) + (p.t ? ', ' + ago(p.t) : ''));
    if (PX.v != null && p.px !== PX.v && !STILL) {
      var dir = p.px > PX.v ? 'up' : 'dn';
      tag.classList.remove('up', 'dn'); void tag.offsetWidth; tag.classList.add(dir);
      clearTimeout(PX.to); PX.to = setTimeout(function () { tag.classList.remove('up', 'dn'); }, 1300);
    }
    tag.setAttribute('data-dir', PX.v == null || p.px === PX.v ? (tag.getAttribute('data-dir') || 'flat') : p.px > PX.v ? 'up' : 'dn');
    PX.v = p.px; PX.t = p.t;
  }

  // ------------------------------------------------------------------ the activity strip
  /** the hidden bots' names, from the page's own switch (window.OLY_HIDDEN) and the post's plan rows that say "hidden" (ck.pl);
      the strip also shows only the bots in BOT (an allowlist) and no paper-only lines */
  function hiddenRe(L) {
    var n = [];
    try { if (window.OLY_HIDDEN && window.OLY_HIDDEN.forEach) window.OLY_HIDDEN.forEach(function (k) { n.push(String(k)); }); } catch (e) { /* none */ }
    arr(isObj(L.ck) ? L.ck.pl : null).forEach(function (r) { if (Array.isArray(r) && /hidden/i.test(String(r[2] || '')) && r[0]) n.push(String(r[0])); });
    n = n.map(function (x) { return x.replace(/[^\w]/g, ''); }).filter(function (x) { return x.length >= 3; });
    return new RegExp('\\bpaper\\b|acct_c' + (n.length ? '|' + n.join('|') : ''), 'i');
  }
  var BOT = { lit: 'Zlarior', atlas: 'ATLAS', rapid: 'Rapid EOD', rapid2: 'Rapid EOD #2', rapid3: 'Rapid EOD #3', b25k_2: 'Zlarior 25K #2' };
  /** plain words only: never a broker id (MFFU..., Sim..., long digit runs, a masked …1234) */
  function clean(s, n) {
    s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim();
    s = s.replace(/\b(?:MFFU|APEX|TPT|TOPSTEP|LUCID|Sim)[\w.\-…]*/gi, '').replace(/[^\s()]*…\d+[^\s()]*/g, '').replace(/\b\d{5,}\b/g, '')
      .replace(/\(\s*\)/g, '').replace(/\s{2,}/g, ' ').replace(/[:\s]+$/, '').trim();
    return s.length > (n || 110) ? s.slice(0, (n || 110) - 1) + '…' : s;
  }
  function hmOf(t) { try { return new Date(t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }); } catch (e) { return ''; } }
  function usd(v) { var a = Math.round(Math.abs(v)); return (v < 0 ? '-$' : '+$') + a.toLocaleString('en-US'); }
  /** pure: the strip's items from a status post, newest first: [{t, k: ev|bot|trade|price, tone: up|dn|'', text}] (max n) */
  function activity(L, n) {
    L = isObj(L) ? L : {}; var out = [], seen = {}, HIDE = hiddenRe(L);
    function add(t, k, text, tone) {
      text = clean(text); if (!text || HIDE.test(text) || seen[text]) return; seen[text] = 1;
      out.push({ t: t || 0, k: k, text: text, tone: tone || '' });
    }
    var brd = isObj(L.brd) ? L.brd : {};
    arr(brd.ev).forEach(function (e) { if (Array.isArray(e) && typeof e[0] === 'number' && !HIDE.test(String(e[1] || ''))) add(e[0], 'ev', e[3] || e[1], /could not|fail|error|down|lost/i.test(String(e[3])) ? 'dn' : ''); });
    var glog = isObj(L.glog) ? L.glog : {}, base = typeof L.t === 'number' ? L.t : 0;
    Object.keys(glog).forEach(function (id) {
      if (HIDE.test(id) || !BOT[id]) return;
      arr(glog[id]).slice(0, 4).forEach(function (r, i) { if (Array.isArray(r)) add(base - (i + 1), 'bot', BOT[id] + ' ' + (r[0] || '') + ': ' + String(r[1] || '').replace(/^Now:\s*/, ''), /✓|deep enough/.test(String(r[1])) ? 'up' : ''); });
    });
    var tr = isObj(L.board) ? arr(L.board.trades) : [];
    tr.slice(0, 4).forEach(function (x) {
      if (!isObj(x) || HIDE.test(String(x.acct)) || !BOT[x.acct] || typeof x.usd !== 'number') return;
      add(+x.exit_t || +x.entry_t || 0, 'trade', BOT[x.acct] + (x.member ? ' ' + x.member : '') + ' ' + String(x.side || '').toLowerCase() + ' ' + (x.open ? 'open' : (String(x.exit || 'closed').toLowerCase() + ' ' + usd(x.usd))) + (x.day ? ' · ' + String(x.day).slice(5) : ''), x.usd > 0 ? 'up' : x.usd < 0 ? 'dn' : '');
    });
    out.sort(function (a, b) { return b.t - a.t; });
    return out.slice(0, n || 10);
  }
  var TK = { sig: '' };
  function strip() {
    var box = doc.getElementById('m3Tick'); if (!box) return;
    var items = activity(lite(), 10);
    var sig = items.map(function (x) { return x.text; }).join('|') || '-'; if (sig === TK.sig) return; TK.sig = sig;
    box.textContent = '';
    if (!items.length) { box.appendChild(el('b', 'm3-tl', 'Activity')); box.appendChild(el('span', 'm3-ti none', 'waiting for the PC\'s next events')); watch(box); return; }
    var lab = el('b', 'm3-tl', 'Activity'); box.appendChild(lab);
    var vp = el('div', 'm3-tv'), track = el('div', 'm3-tt');
    function fill(dup) {
      items.forEach(function (x) {
        var s = el('span', 'm3-ti ' + x.k + (x.tone ? ' ' + x.tone : ''));
        if (x.t && x.k !== 'bot') s.appendChild(el('time', null, hmOf(x.t)));
        s.appendChild(doc.createTextNode(x.text));
        if (dup) s.setAttribute('aria-hidden', 'true');
        track.appendChild(s);
      });
    }
    fill(false); if (!STILL) fill(true);
    track.style.setProperty('--m3-dur', Math.max(28, Math.min(120, sig.length / 9)).toFixed(0) + 's');
    vp.appendChild(track); box.appendChild(vp); watch(box);
  }

  // ------------------------------------------------------------------ wire up
  function all() {
    today();
    var cc = doc.getElementById('chartCard'); if (cc) glass(cc);
    frame(doc.getElementById('chartBox')); frame(doc.getElementById('lcStrip'));
    price(); strip(); parallax();
  }
  var sched = 0;
  function soon() { if (!sched) sched = setTimeout(function () { sched = 0; all(); }, 120); }
  addEventListener('nq-feed', soon); addEventListener('nq-bars', soon);
  try { if (window.NQ_FEED && window.NQ_FEED.on) window.NQ_FEED.on(soon); } catch (e) { /* no feed */ }
  // the chart view and the footprint strip mount late: watch the chart card for them (childList only, no attributes)
  var cc0 = doc.getElementById('chartCard');
  if (cc0 && typeof MutationObserver === 'function') new MutationObserver(function () { if (!doc.getElementById('lcStrip') || !doc.getElementById('lcStrip').__m3f) soon(); }).observe(cc0, { childList: true });
  setInterval(function () { if (doc.visibilityState !== 'hidden') { price(); strip(); } }, 30000);
  all();

  window.Motion3D = { count: count, glass: glass, tilt: tilt, today: today, frame: frame, price: price, strip: strip, activity: activity, clean: clean, still: function () { return STILL; } };
})();
