// WALL STREET BRIEF card (day-wsbrain 2026-12-07): the PC's Market Brain brief from the status post's "wb" block (engine/wsbrain.tiny).
// DISPLAY ONLY: reads window.NQ_FEED (the one shared status-post fetch); sends nothing, arms nothing, places nothing; textContent only.
// wb = {s: "pre" | "night", d: "MM-DD" session, r: "wide" | "normal" | "quiet", x: expected range pts, k: "risk-off" | "risk-on" | "mixed",
//       h: headline, t: built (UTC s)}. Only the RANGE part has proof (size, not direction); the rest is context.
(function (root) {
  'use strict';
  var STALE_S = 20 * 3600;
  function view(wb, nowS) {
    if (!wb || typeof wb !== 'object' || !wb.h) return null;
    var age = typeof wb.t === 'number' ? Math.max(0, nowS - wb.t) : null;
    var when = wb.s === 'pre' ? 'Pre-open brief' : 'Tonight’s brief';
    return {
      title: when + (wb.d ? ' for ' + wb.d : ''),
      headline: String(wb.h),
      range: wb.r ? (wb.r === 'wide' ? 'Wide day' : wb.r === 'quiet' ? 'Quieter day' : 'Normal day') + (typeof wb.x === 'number' ? ' · ~' + wb.x.toLocaleString('en-US') + ' pts' : '') : '',
      rangeTone: wb.r === 'wide' ? 'hot' : wb.r === 'quiet' ? 'cool' : 'mid',
      risk: wb.k ? (wb.k === 'risk-off' ? 'Desks: risk-off' : wb.k === 'risk-on' ? 'Desks: risk-on' : 'Desks: mixed') : '',
      stale: age != null && age > STALE_S,
      ageText: age == null ? '' : age < 3600 ? Math.round(age / 60) + ' min ago' : Math.round(age / 3600) + ' h ago',
      note: 'Range size has proof; bonds, dollar, oil, gold, book and news are context only. Display only: the bot does not read this.'
    };
  }
  if (typeof module !== 'undefined' && module.exports) { module.exports = { view: view }; return; }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function draw(lite) {
    var box = document.getElementById('wsBrief'); if (!box) return;
    var v = view(lite && lite.wb, Date.now() / 1000);
    if (!v) { box.hidden = true; return; }
    while (box.firstChild) box.removeChild(box.firstChild);
    box.appendChild(el('h2', null, v.title));
    box.appendChild(el('p', 'wsb-h', v.headline));
    var chips = el('div', 'chips');
    if (v.range) chips.appendChild(el('span', 'chip wsb-r ' + v.rangeTone, v.range));
    if (v.risk) chips.appendChild(el('span', 'chip wsb-k', v.risk));
    box.appendChild(chips);
    box.appendChild(el('p', 'wsb-n', (v.stale ? 'Old brief (' + v.ageText + '). ' : v.ageText ? 'Built ' + v.ageText + '. ' : '') + v.note));
    box.hidden = false;
  }
  function start() {
    var F = root.NQ_FEED;
    if (F) { try { draw(F.cached()); F.on(draw); } catch (e) { /* no feed */ } }
    root.addEventListener('nq-feed', function () { if (root.NQ_FEED) draw(root.NQ_FEED.cached()); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})(typeof window !== 'undefined' ? window : globalThis);
