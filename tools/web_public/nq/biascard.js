/* BIAS MACHINE card: reads bias.json, draws the gauge + reason chips + draw + honest record. Mounts into #biasCard (nq/bias.html),
   or, on the NQ home, makes one right under #chartCard. No eval, text only through textContent (find-site-biasold 2026-12-02: was
   HTML strings; the same classes and look). A bias for a day before today (ET) says OLD, never shown as today's. */
(function () {
  'use strict';
  var EMO = { 'Daily trend': '📈', 'Overnight direction': '🌙', 'Overnight liquidity taken': '💧' };
  var COL = { LONG: '#4baff1', SHORT: '#ff7a93', NEUTRAL: '#7a7d81' };
  var SVG = 'http://www.w3.org/2000/svg';
  function num(v, d) { v = Number(v); return isFinite(v) ? v : d; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = niceDates(text); return e; }
  function niceDates(s) { return String(s).replace(/\b(\d{4}-\d\d-\d\d)(?:T[\d:.]+(?:Z|[+-]\d\d:\d\d)?)?/g, function (_, d) { var t = new Date(d + 'T12:00:00Z'); return isNaN(t) ? d : t.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }).replace(',', ''); }); }   // "Thu Dec 24", never "2026-12-24"
  /** a small picture that keeps its own colours when the page turns light (the chrome shows a dark page as its negative) */
  function emo(t) { var e = el('span', 'bm-emo', t); e.setAttribute('data-oc-keep', ''); return e; }
  function sv(tag, attrs) { var e = document.createElementNS(SVG, tag); for (var k in attrs) e.setAttribute(k, String(attrs[k])); return e; }
  function add(p) { for (var i = 1; i < arguments.length; i++) { var c = arguments[i]; if (c == null) continue; p.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); } return p; }
  /** today's date in New York (YYYY-MM-DD); `at` (ms) for tests */
  function todayET(at) {
    try { return new Date(at != null ? at : Date.now()).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return new Date().toISOString().slice(0, 10); }
  }
  /** whole days the bias day is behind today (0 = today or later); null when the day is not a date */
  function behind(day, at) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(day || ''))) return null;
    var a = Date.parse(todayET(at) + 'T12:00:00Z'), b = Date.parse(day + 'T12:00:00Z');
    return Math.max(0, Math.round((a - b) / 86400000));
  }
  function gauge(b, conf) {
    var ang = b === 'LONG' ? 90 + 0.9 * conf : b === 'SHORT' ? 90 - 0.9 * conf : 90;   /* same angle scale as the arcs: 0 = SHORT end (left), 180 = LONG end (right) */
    var r = 4, rad = (180 - ang) * Math.PI / 180, x = 110 + 78 * Math.cos(rad), y = 110 - 78 * Math.sin(rad);
    var s = sv('svg', { 'class': 'bm-gauge', viewBox: '0 0 220 124', role: 'img', 'aria-label': 'Bias gauge: ' + b + ', confidence ' + conf + ' of 100' });
    function arc(a0, a1, col) { function p(a) { var q = (180 - a) * Math.PI / 180; return (110 + 90 * Math.cos(q)).toFixed(1) + ' ' + (110 - 90 * Math.sin(q)).toFixed(1); }
      s.appendChild(sv('path', { d: 'M' + p(a0) + ' A90 90 0 0 1 ' + p(a1), fill: 'none', stroke: col, 'stroke-width': 16, opacity: col === COL[b] ? 1 : 0.28 })); }
    arc(0, 58, COL.SHORT); arc(62, 118, COL.NEUTRAL); arc(122, 180, COL.LONG);
    s.appendChild(sv('line', { x1: 110, y1: 110, x2: x.toFixed(1), y2: y.toFixed(1), stroke: '#fff', 'stroke-width': 4, 'stroke-linecap': 'round' }));
    s.appendChild(sv('circle', { cx: 110, cy: 110, r: r + 3, fill: '#fff' }));
    return s;
  }
  /** 2026-12-23... -> Wed Dec 23 */
  function dayW(s) { var m = /^(\d{4})-(\d\d)-(\d\d)/.exec(String(s || '')); return m ? new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', '') : '?'; }
  /** the card's nodes (a DocumentFragment) */
  function build(d, full, at) {
    var f = document.createDocumentFragment();
    var b = /^(LONG|SHORT|NEUTRAL)$/.test(d.bias) ? d.bias : 'NEUTRAL', conf = Math.max(0, Math.min(100, num(d.conf, 0)));
    var old = behind(d.day, at);
    var top = el('div', 'bm-top'), h = add(el('h2'), emo('🧭'), ' BIAS MACHINE'); h.id = 'biasH';
    add(f, add(top, h, el('span', 'bm-day', 'for ' + dayW(d.day))));
    if (old) f.appendChild(el('p', 'bm-warn bm-old', 'OLD: this is the bias for ' + d.day + ' (' + old + ' day' + (old === 1 ? '' : 's') + ' ago), not today\'s. The nightly build has not made a new one yet.'));
    f.appendChild(gauge(b, conf));
    add(f, add(el('div', 'bm-call'), el('b', null, b), el('span', null, 'confidence ' + conf + ' of 100')));
    var ul = el('ul', 'bm-chips');
    (Array.isArray(d.reasons) ? d.reasons : []).forEach(function (r) {
      var s = /^(LONG|SHORT|NEUTRAL)$/.test(r && r.says) ? r.says : 'NEUTRAL';
      var i = el('i', null, EMO[r && r.name] || '🔎'); i.setAttribute('aria-hidden', 'true'); i.setAttribute('data-oc-keep', '');
      var dv = add(el('div'), el('b', null, (r && r.name) || ''), el('br'), String((r && r.why) || ''));
      var em = el('em', null, s); em.dataset.s = s;
      ul.appendChild(add(el('li', 'bm-chip'), i, dv, em));
    });
    f.appendChild(ul);
    var w = d.draw;
    if (w && isFinite(Number(w.level))) add(f, add(el('p', 'bm-draw'), emo('🎯'), ' Nearest liquidity: ', el('b', null, (w.name || 'level') + ' ' + Number(w.level).toLocaleString('en-US')),
      ', ' + num(w.pts, 0) + ' pts ' + String(w.side || '') + ' the ' + (d.data_through ? 'close of ' + dayW(d.data_through) + ' (this card\'s data, not the live price)' : 'last price in this card\'s data') + '.'));   // day-appqa: it is not the live price
    var t = d.track && d.track.last20;
    if (t && num(t.n, 0) > 0) add(f, add(el('p', 'bm-track'), 'Last ' + num(t.days, 20) + ' days: ', el('b', null, num(t.hit, 0) + ' of ' + num(t.n, 0) + ' right'),
      ' (' + (num(t.days, 20) - num(t.n, 0)) + ' days it said neutral or had no data, not counted).'));
    else f.appendChild(el('p', 'bm-track', 'Record: no calls to score yet.'));
    f.appendChild(add(el('p', 'bm-warn'), emo('⚠️'), ' Not a trade signal until research proves it.' + (d.placeholder ? ' These are placeholder rules, not researched.' : '')));
    f.appendChild(el('p', 'bm-foot', 'Data through ' + dayW(d.data_through) + ' · built ' + dayW(d.made)));
    if (!full) { var a = el('a', 'bm-more', 'Open the Bias Machine ›'); a.href = 'bias.html'; f.appendChild(a); }
    return f;
  }
  function say(el0, text) { el0.textContent = ''; el0.appendChild(el('p', 'bm-warn', text)); }
  function atParam() { try { var q = new URLSearchParams(location.search).get('at'), t = q ? Date.parse(q) : NaN; return isFinite(t) ? t : null; } catch (e) { return null; } }
  function mount() {
    var box = document.getElementById('biasCard'), full = !!box;
    if (!box) { var c = document.getElementById('chartCard'); if (!c || !c.parentNode) return; box = document.createElement('section'); box.id = 'biasCard'; box.setAttribute('aria-labelledby', 'biasH'); box.hidden = true; c.parentNode.insertBefore(box, c.nextSibling); }
    box.classList.add('bm'); var base = (document.currentScript && document.currentScript.src) ? document.currentScript.src.replace(/[^\/]*$/, '') : '';
    fetch(base + 'bias.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.bias) { if (full) say(box, 'The bias file is not ready yet. Not a trade signal.'); return; }
      var at = atParam();
      box.dataset.bias = d.bias; box.dataset.old = behind(d.day, at) ? '1' : '0';
      box.textContent = ''; box.appendChild(build(d, full, at)); box.hidden = false;
    }).catch(function () { if (full) say(box, 'Could not load the bias. Not a trade signal.'); });
  }
  window.BiasCard = { build: build, behind: behind };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount); else mount();
})();
