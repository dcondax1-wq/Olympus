// WEEK AHEAD card on nq/ (team-weekahead 2026-11-28). Reads ./weekahead.json (tools/weekahead.py) once; textContent / createElement only.
// Self-loading: a plain deferred script, no nq.js change. Pure model = weekModel (also run by tests/test_weekahead.js).
// day-appqa: k7 = the PC's live 7-day clocks (lite.k7.a: { nm, lf = last fill, hard = MFFU's last day, act = keep-alive day }). When they are
// in, the plan's own "LAST DAY of the MFFU 7-day clock" lines (built on Sunday, before Monday's fills) are replaced by lines from the live
// clocks (11-30: the Sunday plan warned "Wed, no fill since Nov 25"; the PC's clocks said Rapid EOD's last day is Fri 12-04)
const ISO = (v) => /^\d{4}-\d{2}-\d{2}$/.test(String(v || ''));
function weekModel(J, todayIso, k7) {
  if (!J || !Array.isArray(J.days)) return { has: false, line: 'Week ahead not published yet.' };
  const live = Array.isArray(k7) ? k7.filter((a) => a && ISO(a.hard)) : [];
  const isClock = (e) => /LAST DAY of the MFFU 7-day clock/i.test(String(e && e.what || ''));
  const days = J.days.map((d) => {
    const ev = (d.events || []).filter((e) => !(live.length && isClock(e)));
    for (const a of live) if (a.hard === d.day) ev.push({ emoji: '⚠️', t: '', what: `LAST DAY of the MFFU 7-day clock for ${a.nm || 'an account'} (last fill ${ISO(a.lf) ? a.lf.slice(5) : '?'}): a fill by today or the account closes`, lit: ISO(a.act) ? `Keep-alive acts ${a.act.slice(5)} 15:33 if nothing trades` : '' });
    return { day: d.day, wd: d.wd, today: d.day === todayIso, hot: ev.some((e) => e.emoji === '⚠️' || e.emoji === '📰'), events: ev, quiet: !ev.length };
  });
  const hid = Array.isArray(J.hidden_bots) ? J.hidden_bots.map((x) => String(x).toLowerCase()) : ['blitz'];   // f2-nqpage: hidden bots never show (an old file without the stamp: BLITZ stays off)
  return { has: true, days, bots: (J.bots || []).filter((x) => x && !hid.includes(String(x.id || '').toLowerCase())), reminders: J.reminders || [], range: `${J.start} to ${J.end}` };
}
if (typeof module !== 'undefined') module.exports = { weekModel };
if (typeof document !== 'undefined') (function () {
  const dayWords = (s) => String(s).replace(/\b(20\d\d-\d\d-\d\d)(?![\dT-])/g, (_, d) => { const t = new Date(d + 'T12:00:00Z'); return isNaN(t) ? d : t.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }).replace(',', ''); });   // "2026-12-23" reads "Wed Dec 23"
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = dayWords(x); return e; };
  const box = document.getElementById('waCard'); if (!box) return;
  const k7 = () => { try { const F = window.NQ_FEED, l = F && (F.cached ? F.cached() : null); return l && l.k7 && Array.isArray(l.k7.a) ? l.k7.a : null; } catch (e) { return null; } };
  const waitK7 = () => new Promise((ok) => { let n = 0; const t = setInterval(() => { const k = k7(); if (k || ++n > 16) { clearInterval(t); ok(k); } }, 250); });
  // draw at once with what is here (no late jump), redraw once when the PC's clocks arrive (only if they change the clock lines)
  const draw = (J, K) => {
    const M = weekModel(J, new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }), K);
    if (!M.has) return;
    box.textContent = ''; box.hidden = false;
    const hd = el('div', 'wa-head'), h = el('h2', 'wa-h', '📅 Week ahead'); h.id = 'waH'; hd.appendChild(h);
    hd.appendChild(el('span', 'wa-pill', 'paper · read only')); box.appendChild(hd);
    box.appendChild(el('p', 'wa-sub', `${M.range}. Times are New York.`));
    if (ISO(J.end) && J.end < new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' })) {   // a past week's warnings ("LAST DAY ... trade today") must never read as today's
      box.appendChild(el('p', 'wa-q', 'That week is over and no newer plan is built yet. The next one shows here.')); return;
    }
    const g = el('div', 'wa-days');
    for (const d of M.days) {
      const c = el('article', 'wa-day' + (d.hot ? ' hot' : '')), t = el('div', 'wa-dt'); t.appendChild(el('span', '', d.wd + (d.today ? ' · today' : ''))); t.appendChild(el('span', '', d.day.slice(5)));
      c.appendChild(t);
      if (d.quiet) c.appendChild(el('p', 'wa-q', '😌 Normal day: LIT and ATLAS take their usual setups, flat by 15:55.'));
      for (const e of d.events) { const p = el('p', 'wa-ev'); p.appendChild(el('b', '', `${e.emoji} ${e.t ? e.t + ' ' : ''}`)); p.appendChild(document.createTextNode(e.what)); if (e.lit) p.appendChild(el('i', '', e.lit)); c.appendChild(p); }
      g.appendChild(c);
    }
    box.appendChild(g);
    const b = el('div', 'wa-bots');
    for (const x of M.bots) { const c = el('article', 'wa-bot ' + (x.state || '')); c.appendChild(el('b', '', `${x.emoji} ${x.name}`)); c.appendChild(el('p', '', x.need)); b.appendChild(c); }
    box.appendChild(b);
    for (const r of M.reminders) box.appendChild(el('p', 'wa-rem', `${r.emoji} ${r.day.slice(5)}: ${r.what}`));
  };
  fetch('weekahead.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((J) => {
    const K0 = k7(); draw(J, K0);
    if (!K0) waitK7().then((K) => { if (K) draw(J, K); });
  });
})();
