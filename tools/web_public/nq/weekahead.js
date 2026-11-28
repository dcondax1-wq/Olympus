// WEEK AHEAD card on nq/ (team-weekahead 2026-11-28). Reads ./weekahead.json (tools/weekahead.py) once; textContent / createElement only.
// Self-loading: a plain deferred script, no nq.js change. Pure model = weekModel (also run by tests/test_weekahead.js).
function weekModel(J, todayIso) {
  if (!J || !Array.isArray(J.days)) return { has: false, line: 'Week ahead not published yet.' };
  const days = J.days.map((d) => ({
    day: d.day, wd: d.wd, today: d.day === todayIso, hot: (d.events || []).some((e) => e.emoji === '⚠️' || e.emoji === '📰'),
    events: d.events || [], quiet: !(d.events || []).length,
  }));
  return { has: true, days, bots: J.bots || [], reminders: J.reminders || [], range: `${J.start} to ${J.end}` };
}
if (typeof module !== 'undefined') module.exports = { weekModel };
if (typeof document !== 'undefined') (function () {
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = String(x); return e; };
  const box = document.getElementById('waCard'); if (!box) return;
  fetch('weekahead.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((J) => {
    const M = weekModel(J, new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }));
    if (!M.has) return;
    box.hidden = false;
    const hd = el('div', 'wa-head'), h = el('h2', 'wa-h', '📅 Week ahead'); h.id = 'waH'; hd.appendChild(h);
    hd.appendChild(el('span', 'wa-pill', 'paper · read only')); box.appendChild(hd);
    box.appendChild(el('p', 'wa-sub', `Mon-Fri ${M.range}. Times are New York.`));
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
  });
})();
