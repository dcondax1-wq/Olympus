/* GATE ART (day-art 2026-12-07, the owner's mockup mock4 on the real Home; the look is gate/art.css, the pictures olympus/art/*.webp).
 * This file only writes TEXT from numbers the page already has (no new request) and runs the light motion:
 *   - the status pill (#gaPill): "<n> bots running · market open|closed" from gate.js's own model (window.GATE.state.N: the PC's report,
 *     its age, the bot switch and each bot's LIVE badge) + the NQ futures clock (CME Globex: Sun 18:00 ET to Fri 17:00 ET, a daily pause
 *     17:00-18:00; holidays are not known here). No report / an old report / bots stopped say so; a number is never guessed.
 *   - the money strip (#realMoney, the Money Truth line: money/truth.json through olympus/moneytruth.js): when that reader is not on the
 *     page (or found nothing), each cell says "waiting for data" instead of a dot.
 *   - each group card's short "All N ›" (data-n from the text gate/home3.js writes; the full words stay in the link's text and label).
 *   - motion on OlyPerf 'full' only: the hero follows the scroll and the finger a little (two CSS variables, on the shared loop). 'lite' /
 *     'off' / reduced motion = nothing moves.
 * Text only through textContent. Reads window.OlyPerf defensively. No storage. ES5. window.GATE_ART (tests). */
(function () {
  'use strict';
  var d = document, w = window;
  if (w.GATE_ART) return;
  var STALE = 6 * 3600, WAIT = 'waiting for data';
  function $(id) { return d.getElementById(id); }
  function num(x) { var n = typeof x === 'number' ? x : parseFloat(x); return isFinite(n) ? n : null; }

  /** the NQ futures clock in New York time -> { open: true | false | null, id } (pure: tests pass a date) */
  function market(at) {
    var p = {};
    try {
      new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit' })
        .formatToParts(at || new Date()).forEach(function (x) { p[x.type] = x.value; });
    } catch (e) { return { open: null, id: '' }; }
    var m = (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10), wd = p.weekday;
    if (!isFinite(m) || !wd) return { open: null, id: '' };
    var shut = wd === 'Sat' || (wd === 'Sun' && m < 18 * 60) || (wd === 'Fri' && m >= 17 * 60) || (m >= 17 * 60 && m < 18 * 60);
    return { open: !shut, id: shut ? 'closed' : 'open' };
  }

  /** the pill from gate.js's N -> { text, state: 'wait' | 'live' | 'trade' | 'warn' | 'down', bots } (pure) */
  function pill(N, mk) {
    var tail = mk && mk.open === true ? ' · market open' : mk && mk.open === false ? ' · market closed' : '';
    if (!N || !N.has) return { text: 'Bots: ' + WAIT + tail, state: 'wait', bots: null };
    var age = num(N.pcAge), cards = N.cards || [], open = N.open || [];
    if (N.running === false) return { text: 'Bots stopped' + tail, state: 'down', bots: 0 };
    if (age == null) return { text: 'No PC report yet' + tail, state: 'down', bots: null };
    if (age > STALE) return { text: 'PC silent for hours' + tail, state: 'down', bots: null };
    var bots = cards.filter(function (c) { return c && (c.key === 'lit' || c.key === 'atlas'); });
    var known = bots.some(function (c) { return c.armed === true || c.armed === false; });
    var n = bots.filter(function (c) { return c.armed === true; }).length;
    if (open.length) return { text: (known && n ? n + ' bot' + (n === 1 ? '' : 's') + ' running · ' : '') + 'in a trade' + tail, state: 'trade', bots: known ? n : null };
    if (!known) return { text: 'Bots on' + tail, state: N.running === true ? 'live' : 'warn', bots: null };
    if (!n) return { text: 'Bots on, none armed' + tail, state: 'warn', bots: 0 };
    return { text: n + ' bot' + (n === 1 ? '' : 's') + ' running' + tail, state: 'live', bots: n };
  }

  function drawPill() {
    var a = $('gaPill'), t = $('gaPillT'); if (!a || !t) return null;
    var G = w.GATE, N = G && G.state ? G.state.N : null, P = pill(N, market());
    if (t.textContent !== P.text) t.textContent = P.text;
    a.setAttribute('data-state', P.state);
    a.setAttribute('aria-label', P.text + '. Open the bots and accounts.');
    return P;
  }

  /** the money strip: until olympus/moneytruth.js fills it, every cell says it waits (never a made-up number) */
  function moneyWait() {
    var box = $('realMoney'); if (!box) return;
    if (w.OlyMoneyTruth && box.getAttribute('data-state') !== 'loading') return;   // the reader filled it (its own words for anything unknown)
    if (w.OlyMoneyTruth) return;                                                    // the reader is on the page and still loading: let it finish
    var cells = box.querySelectorAll('.g-rm-c');
    for (var i = 0; i < cells.length; i++) {
      var v = cells[i].querySelector('.mt-value'); if (!v) continue;
      v.textContent = WAIT; cells[i].setAttribute('data-wait', '');
    }
    box.setAttribute('data-state', 'wait');
    box.setAttribute('aria-label', 'Real money: waiting for data. Open the Money Truth page.');
  }

  function shortAll() {   // "All 25 in Trading ›" -> data-n="25" (art.css shows "All 25 ›" on the narrow card; the words stay in the text and the label)
    var as = d.querySelectorAll('#arenas .g-all');
    for (var i = 0; i < as.length; i++) {
      var m = /^All (\d+)\b/.exec(as[i].textContent || '');
      if (m) as[i].setAttribute('data-n', m[1]); else as[i].removeAttribute('data-n');
    }
  }

  /** motion on 'full': the hero drifts against the scroll (slower than the page) and leans toward the finger */
  var moving = false;
  function motion() {
    var P = w.OlyPerf, hero = d.querySelector('#gate .ga-hero'); if (!hero || moving) return;
    var reduce = false; try { reduce = w.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { reduce = false; }
    if (reduce || !P || P.tier !== 'full') return;
    moving = true;
    var pend = false, sy = 0;
    function apply() { pend = false; if (!P || P.tier !== 'full') { hero.style.removeProperty('--ga-py'); return; } hero.style.setProperty('--ga-py', Math.round(Math.min(sy, 400) * 0.22) + 'px'); }
    function ask() { if (pend) return; pend = true; if (P.frame) P.frame(apply, hero); else w.requestAnimationFrame(apply); }
    w.addEventListener('scroll', function () { sy = w.pageYOffset || 0; ask(); }, { passive: true });
    var lean = function (x) { if (P.tier !== 'full') return; hero.style.setProperty('--ga-px', (Math.max(-1, Math.min(1, x)) * -6).toFixed(1) + 'px'); };
    w.addEventListener('touchstart', function (e) { var t = e.touches && e.touches[0]; if (t) lean(t.clientX / w.innerWidth * 2 - 1); }, { passive: true });
    w.addEventListener('touchend', function () { lean(0); }, { passive: true });
    w.addEventListener('pointermove', function (e) { if (e.pointerType === 'mouse') lean(e.clientX / w.innerWidth * 2 - 1); }, { passive: true });
  }

  function draw() { drawPill(); shortAll(); }
  function boot() {
    draw();
    var tries = 0;
    (function wait() {   // gate.js loads its numbers once (then every minute): follow it until it is ready
      var G = w.GATE;
      draw();
      if ((G && G.ready && G.ready()) || ++tries > 60) { draw(); API.ready = true; return; }
      w.setTimeout(wait, 250);
    })();
    w.setTimeout(moneyWait, 4000);
    w.setInterval(function () { if (!d.hidden) draw(); }, 20000);
    w.addEventListener('pageshow', draw);
    if (w.OlyPerf && w.OlyPerf.on) { try { w.OlyPerf.on(function () { motion(); }, true); } catch (e) { motion(); } } else motion();
  }
  var API = { market: market, pill: pill, draw: draw, moneyWait: moneyWait, ready: false };
  w.GATE_ART = API;
  if (typeof module === 'object' && module && module.exports) module.exports = API;
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot); else boot();
}());
