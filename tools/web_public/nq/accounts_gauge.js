// THE ACCOUNT GAUGE (t-accounts 12-25): one tube of light per MFFU account, from its floor (left) to its goal (right), to scale in $.
// In one second: the room to the floor, the $ to the goal, the last day of MFFU's 7-day clock. The lit part IS the room; the dark part IS
// the way to go. Input = an account of ../renaissance/hqcore.js accounts() (the PC's post, or its last real report when the bot is stopped);
// nothing is guessed: a missing number is a dash and the tube stays empty. Classic script: window.ACCT_GAUGE (+ CommonJS for node tests).
//   view(a, now)  -> {name, stage, bal, room, toGo, goalWord, p, p0, ticks, low, last, days, clock, tone}   pure
//   card(a, now, {href, onOpen, tag, static}) -> element     lead(accounts, now, goals) -> one line     source(ctx) -> where the numbers come from
// Text only through textContent. No storage, no network. Motion: the bead glides once from the start line to today (once.js), transform only.
(function (root) {
  'use strict';
  const H = root.HQ_CORE || (typeof require === 'function' ? require('../renaissance/hqcore.js') : null);
  const LOW = 0.3;                                   // under 30% of the max loss left = low room (amber, and the word)
  const WD = (d) => (d ? H.dayText(d, true).replace(/ /g, '\u00a0') : '');
  const inDays = (n) => (n == null ? '' : n < 0 ? 'passed' : n === 0 ? 'today' : n === 1 ? 'tomorrow' : 'in ' + n + ' days');
  function view(a, now) {
    const funded = a.stage === 'funded', op = a.position && a.position.open < 0 ? a.position.open : 0,   // an open loss counts against the floor at once (MFFU)
      room = a.room == null ? null : Math.max(0, a.room + op), toGo = a.toGo, ok = room != null && toGo != null && a.profit != null && a.goal != null && room + toGo > 0;
    const lo = ok ? a.profit + op - room : null, span = ok ? a.goal - lo : null, at = (v) => Math.max(0, Math.min(1, (v - lo) / span));
    const ticks = [];
    if (ok) for (let v = Math.ceil(lo / 500) * 500; v < a.goal; v += 500) if (v !== 0) ticks.push(at(v));
    const today = H.etDate(now), hard = a.clock && a.clock.hard, days = hard ? H.diffDays(hard, today) : null;
    const taken = a.fund && a.fund.taken > 0;
    return { name: String(a.name || '').replace(/ funded$/, ''), stage: funded ? 'Sim funded' : 'Eval', bal: funded ? a.profit : a.balance ? a.balance.v : null,
      room, about: a.roomSrc === 'closes', toGo, goal: a.goal, done: ok && toGo <= 0, goalWord: funded ? (taken ? 'to next payout' : 'to first payout') : 'to pass',
      p: ok ? at(a.profit + op) : null, p0: ok && lo < 0 ? at(0) : null, ticks, low: room != null && a.mll > 0 && room / a.mll < LOW, days, last: hard || null };
  }
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
  const still = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
  function clockLine(v) {
    const d = el('div', 'ag-d' + (v.days != null && v.days <= 1 ? ' soon' : ''));
    const pips = el('span', 'ag-pips'); pips.setAttribute('aria-hidden', 'true');
    const left = v.days == null ? 0 : Math.max(0, Math.min(7, v.days));
    for (let i = 0; i < 7; i++) pips.appendChild(el('i', i < left ? 'on' : ''));
    d.appendChild(pips);
    d.appendChild(el('b', '', v.last == null ? 'Last day not reported' : 'Last day ' + WD(v.last)));
    d.appendChild(el('span', '', v.last == null ? '' : inDays(v.days)));
    return d;
  }
  function card(a, now, opt) {
    const o = opt || {}, v = view(a, now), usd = (x) => (x == null ? '-' : H.usd(x));
    const c = el(o.href ? 'a' : 'div', 'ag' + (v.low ? ' low' : '') + (v.p == null ? ' none' : ''));
    if (o.href) { c.href = o.href; if (o.onOpen) c.addEventListener('click', (e) => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); o.onOpen(); }); }
    c.dataset.acct = a.slug;
    if (!o.bare) {
      const h = el('div', 'ag-h'); h.appendChild(el(o.tag || 'h3', '', v.name)); h.appendChild(el('span', 'ag-s', v.stage)); h.appendChild(el('span', 'ag-b', usd(v.bal)));
      c.appendChild(h);
    }
    const n = el('div', 'ag-n'), l = el('div'), r = el('div');
    l.appendChild(el('b', '', (v.about && v.room != null ? '≈' : '') + usd(v.room))); l.appendChild(el('span', '', v.low ? 'low room' : 'room to floor'));
    r.appendChild(el('b', '', v.done ? 'Reached' : usd(v.toGo))); r.appendChild(el('span', '', v.goalWord));
    n.appendChild(l); n.appendChild(r); c.appendChild(n);
    const t = el('div', 'ag-t'); t.setAttribute('role', 'img'); t.dataset.ocKeep = '';   // chrome.css: never shown as its negative (its own daylight glass instead)
    t.setAttribute('aria-label', v.p == null ? v.name + ': not reported yet' : v.name + ': ' + usd(v.room) + ' of room above the floor, ' + usd(v.toGo) + ' ' + v.goalWord);
    const tr = el('div', 'ag-tube'); t.appendChild(tr);
    if (v.p != null) {
      const run = el('div', 'ag-run'), fl = el('i', 'ag-fill'); run.appendChild(fl); tr.appendChild(run);
      const mk = el('div', 'ag-marks'); tr.appendChild(mk);
      for (const k of v.ticks) { const i = el('i', 'ag-tick'); i.style.left = (k * 100).toFixed(2) + '%'; mk.appendChild(i); }
      if (v.p0 != null) { const m2 = el('div', 'ag-marks'), z = el('i', 'ag-zero'); z.style.left = (v.p0 * 100).toFixed(2) + '%'; m2.appendChild(z); t.appendChild(m2); }
      const bd = el('div', 'ag-bead'); bd.appendChild(el('i')); t.appendChild(bd);
      const put = (p) => ['translateX(' + ((p - 1) * 100).toFixed(2) + '%)', 'translateX(' + (p * 100).toFixed(2) + '%)'];
      const to = put(v.p), from = put(v.p0 == null ? 0 : v.p0);
      fl.style.transform = to[0]; bd.style.transform = to[1];
      if (o.move && !still() && fl.animate) for (const [e, i] of [[fl, 0], [bd, 1]]) e.animate([{ transform: from[i] }, { transform: to[i] }], { duration: 900, delay: 60 * (o.i || 0), easing: 'cubic-bezier(.2,.8,.2,1)', fill: 'backwards' });
    }
    c.appendChild(t); c.appendChild(clockLine(v));
    return c;
  }
  /** once per app open and page (once.js); without it: once per page load */
  const moved = {};
  function mayMove(page) {
    if (moved[page]) return false; moved[page] = 1;
    const O = root.OlyOnce; return !O || (!O.instant && O.first('gauge:' + page));
  }
  /** 12-26: the bot is off, so the last report stands still while the days run out: the plan's own dates (../business/goals.json week[].k7) say who needs a
   *  trade, by when, and 'only if' the trades before were missed. The same rules as renaissance/ren-live.js k7Card. A report that shows newer trades wins. */
  function plan(accounts, now, goals, first) {
    if (!(accounts || []).some((a) => a.balance && a.balance.src === 'last PC report')) return null;
    const p = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour12: false, hour: 'numeric', minute: 'numeric' }).formatToParts(new Date(now * 1000)), get = (k) => +p.find((x) => x.type === k).value, min = (get('hour') % 24) * 60 + get('minute');
    const today = H.etDate(now), W = ((goals && goals.week) || []).filter((w) => w && w.k7 && Array.isArray(w.k7.names) && w.k7.names.length && w.date >= today && w.status !== 'done').sort((a, b) => a.date.localeCompare(b.date));
    const open = W.filter((w) => (w.k7.act ? H.diffDays(w.date, today) <= 1 && !(w.date === today && min >= 948) : w.date >= first)), w = open.find((x) => x.k7.act || first <= x.date); if (!w) return null;
    const k = w.k7, n = k.names.length, gap = H.diffDays(w.date, today), nx = k.act ? W.find((x) => !x.k7.act && x.date > w.date) : null, many = n + ' account' + (n === 1 ? '' : 's');
    if (!gap && min >= 948) return { t: 'Check ' + many + ' in the MFFU app', s: (k.if ? 'If ' + k.if + ', today' : 'Today') + ' was the last day to trade. No trade is reported.', days: gap };
    return { t: many + (k.if ? ' may need' : n === 1 ? ' needs' : ' need') + ' a trade ' + (gap === 0 ? 'today' : gap === 1 ? 'tomorrow' : 'by ' + WD(w.date)),
      s: (k.if ? 'Only if ' + k.if + '. ' : n <= 3 ? k.names.join(' and ') + '. ' : '') + (!k.before ? 'Needs the bot on.' : !gap && min >= 915 ? 'Bot on right now: the trades stop at 3:48 PM ET.' : 'Bot on before ' + k.before + (gap === 1 ? ' tomorrow.' : '.')) + (nx ? ' Last day: ' + WD(nx.date) + '.' : ''), days: gap };
  }
  /** the one line above the gauges: which clocks run out first */
  function lead(accounts, now, goals) {
    const L = (accounts || []).map((a) => view(a, now)).filter((v) => v.last); if (!L.length) return { t: 'Last days not reported yet', s: '' };
    const d = L.reduce((m, v) => (v.last < m ? v.last : m), L[0].last), P = plan(accounts, now, goals, d); if (P) return P;
    const W = L.filter((v) => v.last === d), n = W[0].days;
    return { t: (W.length === 1 ? W[0].name + ' needs a trade by ' : W.length + ' accounts need a trade by ') + WD(d), s: (W.length === 1 ? '' : W.map((v) => v.name).join(' and ') + ' · ') + inDays(n), days: n };
  }
  /** where the numbers come from, in one line */
  function source(accounts, feed) {
    const A = accounts || [], snap = A.filter((a) => a.balance && a.balance.src === 'last PC report');
    if (snap.length) {
      const t = Math.max(...snap.map((a) => a.balance.t || 0));
      return 'From the last PC report, ' + H.dayText(H.etDate(t), true) + ' ' + H.clock(t) + ' ET. The bot is off: these stand until it reports again.';
    }
    return feed ? feed.text : '';
  }
  const api = { view, card, lead, source, mayMove, LOW };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.ACCT_GAUGE = api;
})(typeof window !== 'undefined' ? window : globalThis);
