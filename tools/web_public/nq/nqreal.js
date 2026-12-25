// The desk's money is the last REAL report (t-trading 2026-12-25). A stopped bot's post carries its PAPER twin's balance, and past ntfy's
// 12 hours there is no post at all: both cases read ../board/board.json through ../renaissance/hqcore.js realPost(), the one truth the
// Accounts page and the MFFU center use. A bot that runs live is passed through untouched. Reads only; no storage.
//   window.NQ_REAL.ready -> a promise, true once the board and hqcore are in ('nq:real' fires too)
//   window.NQ_REAL.of(lite) -> the post to show (the same object when it is real, or when nothing better is known)
//   window.NQ_REAL.last      -> the time of that last real report while it is on screen, else null
//   window.NQ_REAL.on        -> true while the PC reports (last 20 min) with its bot stopped
//   window.NQ_REAL.date(t)  -> "Wed Dec 23"
(function () {
  'use strict';
  var board = null;
  function core() {
    if (window.HQ_CORE) return Promise.resolve();
    return new Promise(function (ok) { var s = document.createElement('script'); s.src = '../renaissance/hqcore.js'; s.onload = s.onerror = ok; document.head.appendChild(s); });
  }
  function file() { return fetch('../board/board.json', { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  var ready = Promise.all([file(), core()]).then(function (a) {
    board = a[0]; dispatchEvent(new CustomEvent('nq:real')); return !!(board && window.HQ_CORE);
  });
  function swap(lite) {
    var L = window.HQ_CORE.realPost(lite, board, null, Date.now() / 1000), T = window.NQ_REAL;
    if (L === lite || !L) { T.last = null; T.on = false; return L; }
    T.on = !!(lite && lite.reporter && Date.now() / 1000 - lite.reporter.t < 1200);   // the PC itself is talking, only its bot is stopped
    delete L.pr;                                                          // the paper book's own payout rows and positions
    var g = L.pc && L.pc.glance; if (g && Array.isArray(g.bots)) g.bots.forEach(function (b) { if (b) delete b.pos; });
    if (!L.ar && !g) L.ar = { lit: [0, 0], atlas: [0, 0] };               // no post at all: the two bots are off
    T.last = Math.max.apply(null, [0].concat((L.accounts || []).map(function (a) { return a.conn && a.conn.t || 0; }))) || null;
    return L;
  }
  window.NQ_REAL = {
    ready: ready, last: null, on: false,
    of: function (lite) { try { return board && window.HQ_CORE ? swap(lite) : lite; } catch (e) { return lite; } },
    date: function (t) { return new Date(t * 1000).toLocaleDateString('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).replace(',', ''); },
  };
})();
