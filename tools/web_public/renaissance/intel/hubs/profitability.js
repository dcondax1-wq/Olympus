/* DATA hub 30 (lane d-biz): what each client really leaves after costs and his hours */
import { hub, h, s, p, P, F, D, $$, pct, n0, dur, plural, tag, fig, figs, sec, src, btn, link, open, first, ART, chart, cols, fan, ranks, split, meter, sliders, chips, legend, short$, form, addBtn, entries, sheet, put1, setNum } from './_biz/ui.js';
export default hub('profitability', {
  acc: 4, look: 'profit', kinds: ['costs', 'time'], files: ['offers'],
  glance(S) { const c = D.clients(S).filter((x) => (x.collected || x.monthly) && (x.mins || x.costs)); if (!c.length) return null; return { v: plural(c.length, 'client'), l: 'with costs or hours to weigh', k: 'yours' }; },
  draw(S) {
    const rate = S.set('rate', S.offers.hourly), n = (c) => (c.start ? Math.max(1, Math.min(12, Math.floor(P.daysBetween(c.start, c.ended && c.ended < S.today ? c.ended : S.today) / 30.4) + 1)) : 1);
    const rows = D.clients(S).map((c) => { const inn = c.collected + c.monthly * n(c), t = c.mins / 60 * rate; return { c, inn, months: n(c), t, left: inn - c.costs - t, ...hourly(S, c) }; }).filter((r) => r.inn || r.c.costs || r.c.mins).sort((a, b) => b.left - a.left), pk = S.offersData.packages;
    const head = sec('What your packages earn an hour', 'Prices are the ones on the Offers page. Hours are the research estimate printed there.', ranks(pk.flatMap((x) => { const b = D.OFF.margin(x, rate), m = D.OFF.monthlyMargin(x, rate); return [{ label: x.name + ', the build', sub: `${$$(x.price)} for about ${x.hours} h`, v: b.per_hour, text: `${$$(b.per_hour)}/h`, c: b.ok ? 2 : 4 }, { label: x.name + ', each month', sub: `${$$(x.monthly)} for about ${x.monthly_hours} h`, v: m.per_hour === Infinity ? 0 : m.per_hour, text: `${$$(m.per_hour)}/h`, c: m.ok ? 2 : 4 }]; })), tag('estimate'));
    const sl = sliders([['rate', 'What an hour of yours is worth', 0, 200, 5, rate, (v) => `${$$(v)}/h`]], (v) => { setNum('rate', v.rate); clearTimeout(sl.t); sl.t = setTimeout(() => window.dispatchEvent(new CustomEvent('intel-biz')), 500); });
    if (!rows.length) return [first({ art: ART.bars(), title: 'Which client is worth your time?', line: 'A client who pays well can still cost you money once your hours count.', steps: ['Log time with the client name on it.', 'Write down what you spent on them: ads, software, help.'], actions: [addBtn('time', { area: 'client' }), addBtn('costs')], see: ['What each client leaves after costs and hours', 'What an hour with them really pays'] }), pk.length > 0 && head];
    const best = rows.filter((r) => r.hr != null).sort((a, b) => b.hr - a.hr)[0];
    return [h('p.bz-say', best ? [h('em', best.c.name), ` pays you ${$$(Math.round(best.hr))} an hour logged.`] : 'Two weeks of logged hours show what an hour with each client pays.'), sl.el,
      sec('What each client leaves', `Money in, minus costs, minus the hours you logged at that rate.${rows.some((r) => !r.c.mins) ? ' A client with no hours logged looks better than it is.' : ''}`, ranks(rows.map((r) => ({ label: r.c.name, sub: `${$$(r.inn)} in, ${$$(r.c.costs)} costs, ${dur(r.c.mins)}`, v: r.left, text: $$(Math.round(r.left)), c: 2 }))), tag('estimate')),
      h('details', h('summary', 'How this is worked out'), h('p', 'Money in = invoices marked paid, plus the monthly price for each month since the client started (12 at most). The Offers page keeps only the last payment day, so the monthly part assumes every month was paid. An hour logged = the money of the days since your first time entry for that client (monthly price by the day, plus invoices paid since), minus costs since, divided by the hours logged since. It waits for 14 days and 2 hours of entries. Shared costs such as software are not split over clients.')), pk.length > 0 && head, h('div.bz-acts', addBtn('time', { area: 'client' }), addBtn('costs'))];
  },
});
/** pay for an hour, only over the days he has been logging: old money over a few new hours would flatter every client */
function hourly(S, c) {
  const from = c.time.map((t) => t.day).sort()[0], days = from ? P.daysBetween(from, S.today) + 1 : 0; if (days < 14 || c.mins < 120) return { hr: null };
  const live = c.start && c.start > from ? P.daysBetween(c.start, S.today) + 1 : days, inn = (c.active ? c.monthly * 12 / 365 * live : 0) + D.sum(c.invoices.filter((i) => i.paid && i.paid >= from), (i) => i.amount), out = D.sum(S.own.costs.filter((x) => D.same(x.client, c.name) && x.day >= from), (x) => x.amount);
  return { hr: (inn - out) / (c.mins / 60) };
}
