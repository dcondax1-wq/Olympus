/* OLYMPUS money truth loader (CHARON, ASC-001 / ASC-184, 2026-12-07). The ONE way a page reads money: money/truth.json
   (tools/money/truth_build.py), four buckets never added together:
     realized = paid to you (payouts.csv received), spent = eval purchases (confirmed only; drafts listed apart),
     open = sim / eval account profit (NOT money), projections = ESTIMATES (label + source + asof), never summed.
   window.OlyMoneyTruth: load(root) -> Promise(truth | null), line(truth, nowMs) -> the four cells + text + stale, usd(x), mount(el, truth, nowMs).
   Any element with data-moneytruth="line" is filled on load (the Home real-money line): "Paid $0 · Spent $91.80 · Net -$91.80 ·
   Open (sim) +$3,896"; an unknown part says "waiting for data"; an old file (> stale_after_h, default 36 h) greys the line.
   ES5 only (Safari 12), no outside address, reads one file, writes nothing. Test: python -X utf8 -m tests.test_money_truth */
(function (w) {
  'use strict';
  var STALE_H = 36, WAIT = 'waiting for data';
  var SELF = (function () { try { var s = document.currentScript; return s && s.src ? s.src : ''; } catch (e) { return ''; } })();

  function num(x) { return typeof x === 'number' && isFinite(x) ? x : null; }
  function grp(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  /* $ with cents only when the amount has cents: 0 -> $0, 91.8 -> $91.80, -91.8 -> -$91.80, 3896 -> $3,896; sign '+' adds a plus */
  function usd(x, sign) {
    x = num(x); if (x === null) return WAIT;
    var a = Math.round(Math.abs(x) * 100) / 100, whole = Math.round(a) === a;
    var s = whole ? grp(Math.round(a)) : grp(Math.floor(a)) + '.' + ('0' + Math.round((a - Math.floor(a)) * 100)).slice(-2);
    return (x < 0 && a > 0 ? '-' : (sign && x > 0 ? '+' : '')) + '$' + s;
  }
  function ok(b) { return !!(b && b.state === 'ok'); }
  function etDate(t) {
    try { return new Date(t * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); }
    catch (e) { return new Date(t * 1000).toISOString().slice(0, 16).replace('T', ' '); }
  }

  function line(T, nowMs) {
    var now = (num(nowMs) || Date.now()) / 1000, have = !!(T && T.kind === 'olympus-money-truth');
    var R = have ? T.realized : null, S = have ? T.spent : null, O = have ? T.open : null, N = have ? T.net : null;
    var paid = ok(R) ? num(R.total) : null, spent = ok(S) ? num(S.confirmed_total) : null;
    var net = N && N.state === 'ok' ? num(N.usd) : null, open = ok(O) ? num(O.total) : null;
    var cells = [
      { k: 'paid', label: 'Paid', v: paid, text: usd(paid), tone: paid ? 'up' : '' },
      { k: 'spent', label: 'Spent', v: spent, text: usd(spent), tone: '' },
      { k: 'net', label: 'Net', v: net, text: usd(net), tone: net === null ? '' : net > 0 ? 'up' : net < 0 ? 'down' : '' },
      { k: 'open', label: 'Open (sim)', v: open, text: usd(open, true), tone: 'sim' }
    ];
    cells.forEach(function (c) { c.wait = c.v === null; });
    var built = have ? num(T.built) : null, limit = (have && num(T.stale_after_h)) || STALE_H;
    var stale = built !== null && now - built > limit * 3600;
    var foot = [];
    if (!have) foot.push('Waiting for data: the money file is not built yet');
    else {
      var d = S && num(S.draft_total), q = S && S.questions ? S.questions.length : 0;
      if (d) foot.push('+' + usd(d) + ' in purchases to confirm');
      else if (q) foot.push(q + ' purchase' + (q > 1 ? 's' : '') + ' to confirm');
      if (open === null) foot.push('open: waiting for the PC');
      if (built !== null) foot.push((stale ? 'old: ' : 'as of ') + etDate(built));
    }
    return { cells: cells, stale: stale, have: have, foot: foot.join(' · '),
             text: cells.map(function (c) { return c.label + ' ' + c.text; }).join(' · ') };
  }

  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  function mount(box, T, nowMs) {
    if (!box) return null;
    var L = line(T, nowMs), row = box.querySelector('.g-rm-row'), ft = box.querySelector('.g-rm-foot');
    if (!row) { row = el('span', 'g-rm-row'); box.appendChild(row); }
    while (row.firstChild) row.removeChild(row.firstChild);
    L.cells.forEach(function (c) {
      var s = el('span', 'g-rm-c mt-' + c.k); s.setAttribute('data-k', c.k); s.setAttribute('data-usd', c.v === null ? '' : String(c.v));
      if (c.tone) s.setAttribute('data-tone', c.tone); if (c.wait) s.setAttribute('data-wait', '1');
      s.appendChild(el('small', 'mt-label', c.label)); s.appendChild(el('b', 'mt-value', c.text)); row.appendChild(s);
    });
    if (!ft) { ft = el('span', 'g-rm-foot'); box.appendChild(ft); }
    ft.textContent = L.foot || ' ';
    box.setAttribute('data-state', L.have ? 'ok' : 'waiting');
    if (L.stale) box.setAttribute('data-stale', '1'); else box.removeAttribute('data-stale');
    box.setAttribute('aria-label', 'Real money: ' + L.text + (L.stale ? ' (old numbers)' : '') + '. Open the money page.');
    return L;
  }

  function root() {
    if (SELF) { var i = SELF.indexOf('olympus/moneytruth.js'); if (i >= 0) return SELF.slice(0, i); }
    return w.GATE_BASE || '';
  }
  function load(base) {
    var url = (base == null ? root() : base) + 'money/truth.json';
    if (!w.fetch) return Promise.resolve(null);
    return w.fetch(url, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { return j && j.kind === 'olympus-money-truth' ? j : null; }, function () { return null; });
  }
  function auto() {
    var boxes = document.querySelectorAll('[data-moneytruth="line"]');
    if (!boxes.length) return;
    load().then(function (T) { for (var i = 0; i < boxes.length; i++) mount(boxes[i], T); });
  }

  var api = { load: load, line: line, usd: usd, mount: mount, STALE_H: STALE_H, WAIT: WAIT };
  w.OlyMoneyTruth = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document !== 'undefined' && document.querySelectorAll) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', auto); else auto();
  }
})(typeof window !== 'undefined' ? window : this);
