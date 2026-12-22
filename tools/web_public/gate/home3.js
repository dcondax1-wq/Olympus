/* OLYORG Home (day-olyorg 2026-12-07, owner: "very unorganized, I don't know where anything is. Revamp and organize it"): fills the parts of
 * gate/index.html that say WHERE THINGS ARE and WHAT IS HAPPENING, from what the page already loaded (no new request):
 *   - RIGHT NOW (#rnow): the bots (in a trade / live and flat / off / silent), today's $ across the accounts, the next payout ($ done of the line +
 *     its likely date) from gate.js's state (window.GATE.state.N) and gate/arenas.js (window.GATE_ARENAS: the payday plan it read);
 *   - the BOT CORES (#rnCores): one chip per account: gold = in a trade, violet glow = armed and scanning, grey = idle, red = off / PC silent;
 *   - each group card's 'Everything in it' link names its count (olympus/gate-catalog.js), and the cards get the FX contract class .m3-card.
 * FX contract (the motion layer reads these, nothing here animates): .m3-card, .m3-num[data-value], .m3-bar, and window.OLY_ACTIVITY =
 *   { level: 'trade' | 'scan' | 'idle' | 'silent' | 'unknown', bots: [{ key, name, s }] } + the event 'oly:activity' on window when it changes.
 * SESSION AMBIENT: html[data-oly-session] = asia | london | ny | closed (New York time), the tint layer .g-amb and the line under the title follow it.
 * Text only through textContent. Reads window.OlyPerf only to slow its 20 s refresh in 'off'. No storage. window.GATE_HOME3 (tests). */
(function () {
  'use strict';
  var d = document, w = window;
  if (w.GATE_HOME3) return;
  function $(id) { return d.getElementById(id); }
  function num(x) { var n = typeof x === 'number' ? x : parseFloat(x); return isFinite(n) ? n : null; }
  function money(n) { return '$' + Math.round(Math.abs(n)).toLocaleString('en-US'); }
  function moneyS(n) { return (n > 0.5 ? '+' : n < -0.5 ? '-' : '') + money(n); }
  function el(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  var STALE = 6 * 3600, QUIET = 20 * 60;

  /** the Right-now model from gate.js's N (pure: tests call it). -> { bots: {v, s, tone}, day: {v, s, tone, n}, pay: {v, s, pct}, cores: [...], level } */
  function model(N, payWhen) {
    var out = { bots: { v: 'No data', s: 'PC not heard yet', tone: 'warn' }, day: { v: '-', s: 'all accounts', tone: '', n: null }, pay: { v: '-', s: '', pct: 0 }, cores: [], level: 'unknown' };
    if (!N || !N.has) return out;
    var cards = N.cards || [], open = N.open || [], age = num(N.pcAge), silent = age == null || age > STALE, quiet = !silent && age > QUIET;
    var armed = N.armed && N.armed.n != null ? N.armed.n : cards.filter(function (c) { return c.armed === true; }).length;
    if (N.running === false) { out.bots = { v: 'OFF', s: 'the bot is stopped', tone: 'down' }; out.level = 'silent'; }
    else if (silent) { out.bots = { v: 'Silent', s: age == null ? 'no PC report' : 'PC quiet for hours', tone: 'down' }; out.level = 'silent'; }
    else if (open.length) {
      var o = open[0], p = num(o.pnl);
      out.bots = { v: 'IN A TRADE', s: o.name + ' ' + String(o.side || '').toLowerCase() + (p != null ? ' ' + moneyS(p) : ''), tone: 'live' }; out.level = 'trade';
    } else if (N.paused && num(N.paused.until) > Date.now() / 1000) {   /* day-1222-f-truth: every strategy paused (your call), the keep-alive only */
      out.bots = { v: 'Paused', s: 'until ' + N.paused.label + (N.paused.ka === true ? ' · keep-alive on' : '') + (quiet ? ' · PC quiet' : ''), tone: quiet ? 'warn' : '' }; out.level = 'idle';
    } else { out.bots = { v: 'Live · flat', s: (armed ? armed + ' armed, ' : '') + (quiet ? 'PC quiet' : 'scanning'), tone: quiet ? 'warn' : 'up' }; out.level = armed ? 'scan' : 'idle'; }
    var day = 0, has = false;
    cards.forEach(function (c) { var t = num(c.today); if (t != null) { day += t; has = true; } });
    if (has) out.day = { v: moneyS(day), s: cards.length + ' account' + (cards.length === 1 ? '' : 's'), tone: day > 0.5 ? 'up' : day < -0.5 ? 'down' : '', n: Math.round(day) };
    var f = cards.filter(function (c) { return c.kind === 'funded'; })[0];
    if (f) {
      var ask = num(f.toAsk), G = num(f.goal) != null ? num(f.goal) : 2100, left = num(f.toGoal) != null ? num(f.toGoal) : ask;
      if (ask != null && ask <= 0) out.pay = { v: 'Ready', s: 'ask MFFU now', pct: 100, tone: 'up' };
      else if (left != null) { var done = Math.max(0, G - left); out.pay = { v: money(done) + ' / ' + money(G), s: payWhen ? '~' + payWhen + ' (estimate)' : (f.name || 'funded account'), pct: Math.max(0, Math.min(100, Math.round(done / G * 100))) }; }
    }
    var inTrade = {}; open.forEach(function (o) { inTrade[o.key] = o; });
    out.cores = cards.map(function (c) {
      var s = N.running === false || silent ? 'off' : inTrade[c.key] ? 'trade' : c.armed === true && !(out.bots.v === 'Paused') ? 'scan' : 'idle';
      var t = num(c.today);
      return { key: c.key, name: String(c.name || c.key).replace(/\s*\(.*\)$/, '').slice(0, 18), s: s, today: t };
    });
    return out;
  }

  /** the market session now (New York time; NQ futures hours): 'asia' 18:00-03:00, 'london' 03:00-09:30, 'ny' 09:30-17:00, 'closed' (the daily
      17:00-18:00 pause, Friday 17:00 to Sunday 18:00). Pure: tests pass a date. -> { id, name } */
  function session(at) {
    var p = {};
    try { new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', weekday: 'short', hour: '2-digit', minute: '2-digit' }).formatToParts(at || new Date()).forEach(function (x) { p[x.type] = x.value; }); } catch (e) { return { id: '', name: '' }; }
    var m = (parseInt(p.hour, 10) % 24) * 60 + parseInt(p.minute, 10), wd = p.weekday, closed = { id: 'closed', name: 'Market closed' };
    if (wd === 'Sat' || (wd === 'Sun' && m < 18 * 60) || (wd === 'Fri' && m >= 17 * 60) || (m >= 17 * 60 && m < 18 * 60)) return closed;
    if (m >= 18 * 60 || m < 3 * 60) return { id: 'asia', name: 'Asia session' };
    if (m < 9 * 60 + 30) return { id: 'london', name: 'London session' };
    return { id: 'ny', name: 'New York session' };
  }
  function drawSession() {
    var S = session(), r = d.documentElement;
    if (!S.id) return S;
    if (r.getAttribute('data-oly-session') !== S.id) r.setAttribute('data-oly-session', S.id);
    var n = $('sessName'), l = $('sessLine'); if (n) n.textContent = S.name; if (l) l.hidden = false;
    return S;
  }

  var last = '';
  function draw() {
    var G = w.GATE, N = G && G.state && G.state.N, A = w.GATE_ARENAS;
    var when = A && A.nextPay && A.data ? A.nextPay(A.data().payday) : '';
    var M = model(N, when), box = $('rnow'); if (!box) return M;
    var set = function (id, v, s, tone) { var a = $(id), b = $(id + 'V'), i = $(id + 'S'); if (!a) return; b.textContent = v; if (i) i.textContent = s || ' '; if (tone) a.setAttribute('data-tone', tone); else a.removeAttribute('data-tone'); };
    set('rnBots', M.bots.v, M.bots.s, M.bots.tone);
    set('rnDay', M.day.v, M.day.s, M.day.tone); $('rnDayV').setAttribute('data-value', M.day.n == null ? '' : String(M.day.n));
    set('rnPay', M.pay.v, M.pay.s, M.pay.tone); var bar = $('rnPayBar'); if (bar && bar.firstChild) bar.firstChild.style.width = M.pay.pct + '%';
    box.setAttribute('data-state', N && N.has ? 'ready' : 'empty');
    var cores = $('rnCores'), key = JSON.stringify(M.cores);
    if (cores && key !== last) {
      last = key; cores.replaceChildren();
      M.cores.forEach(function (c) {
        var a = el('a', 'g-core m3-card'); a.href = (w.GATE_BASE || '') + 'nq/index.html'; a.setAttribute('data-s', c.s); a.setAttribute('data-key', c.key);
        a.appendChild(el('i')); a.appendChild(el('span', '', c.name));
        a.appendChild(el('em', '', c.s === 'trade' ? 'in a trade' : c.s === 'scan' ? 'scanning' : c.s === 'off' ? 'off' : (c.today != null && Math.abs(c.today) > 0.5 ? moneyS(c.today) : 'idle')));
        a.setAttribute('aria-label', c.name + ': ' + (c.s === 'trade' ? 'in a trade' : c.s === 'scan' ? 'armed, scanning' : c.s === 'off' ? 'off' : 'idle'));
        cores.appendChild(a);
      });
      cores.hidden = !M.cores.length;
    }
    var act = { level: M.level, bots: M.cores.map(function (c) { return { key: c.key, name: c.name, s: c.s }; }) };
    var prev = w.OLY_ACTIVITY ? w.OLY_ACTIVITY.level : '';
    w.OLY_ACTIVITY = act; d.documentElement.setAttribute('data-oly-activity', M.level);
    if (prev !== M.level) { try { w.dispatchEvent(new CustomEvent('oly:activity', { detail: act })); } catch (e) { /* old browser */ } }
    return M;
  }

  function groups() {   // the FX class on the cards + each 'Everything in it' link says how many apps it holds
    var C = w.OLYMPUS_GATE, tiles = d.querySelectorAll('#arenas .g-arena');
    for (var i = 0; i < tiles.length; i++) {
      tiles[i].classList.add('m3-card');
      var id = tiles[i].getAttribute('data-arena'), x = C && C.arena ? C.arena(id) : null, all = tiles[i].querySelector('.g-all');
      if (x && all) { var n = x.count + (C.spotsOf ? C.spotsOf(id).length : 0); all.textContent = 'All ' + n + ' in ' + x.name + ' ›'; all.setAttribute('aria-label', 'Everything in ' + x.name + ': ' + n + ' apps and pages'); }
    }
  }

  function boot() {
    groups(); draw(); drawSession();
    var tries = 0;
    (function wait() {
      var G = w.GATE;
      if (!w.OLYMPUS_GATE && tries < 40) { tries++; w.setTimeout(wait, 250); return; }
      groups();
      if (G && G.ready && G.ready()) { draw(); API.ready = true; return; }
      if (++tries > 80) { draw(); API.ready = true; return; }
      w.setTimeout(wait, 250);
    })();
    w.setInterval(function () {      // gate.js refreshes its numbers every minute; follow them (cheap: text only), not while hidden
      if (d.hidden) return;
      var P = w.OlyPerf; if (P && P.tier === 'off' && (Date.now() / 1000 | 0) % 60 > 20) return;
      draw(); drawSession();
    }, 20000);
    w.addEventListener('pageshow', function () { draw(); });
  }
  var API = { model: model, draw: draw, session: session, ready: false };
  w.GATE_HOME3 = API;
  if (typeof module === 'object' && module && module.exports) module.exports = API;
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot); else boot();
}());
