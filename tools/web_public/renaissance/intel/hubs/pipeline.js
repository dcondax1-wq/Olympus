/* DATA hub 31 (lane d-biz): the pipeline as a narrowing stack; tap a step to see who is in it */
import { hub, h, s, p, P, F, D, $$, pct, n0, dur, plural, tag, fig, figs, sec, src, btn, link, open, first, ART, chart, cols, fan, ranks, split, meter, sliders, chips, legend, short$, form, addBtn, entries, sheet, put1, setNum } from './_biz/ui.js';
const ST = { Leads: 'lead', Talked: 'talk', 'Call booked': 'call', Proposal: 'prop', Won: 'won', Lost: 'lost' };
export default hub('pipeline', {
  acc: 4, look: 'flow', kinds: ['deals'], files: ['leads'],
  glance(S) { const l = D.pipeline(S); return l.all.length ? { v: plural(l.nOpen, 'open lead'), l: l.neck ? `weak step: ${l.neck.from} to ${l.neck.to.toLowerCase()}` : `${l.list[4].n} won`, k: 'yours', spark: l.reach } : null; },
  draw(S) {
    const pl = D.pipeline(S), prop = S.offers.sent; if (!pl.all.length) return first({ art: ART.funnel(), title: 'Put the first lead in', line: 'Leads you mark in the Agency and call from the copilot land here by themselves. Type in the ones that come from anywhere else.', steps: ['Open the Agency and mark who you contacted.', 'Add referrals and replies here by hand.'], actions: [open('crm'), addBtn('deals'), open('calls')], see: ['How many reach each step', 'The step where most of them stop', 'Which source brings clients, not just names'] });
    const five = pl.list.slice(0, 5), mx = Math.max(1, ...pl.reach), show = (r) => sheet(r.label, h('div.bz.a4', h('div.bz-list', r.items.map((i) => h(i.own ? 'button.r' : 'div.r', i.own ? { type: 'button', onclick: () => form('deals', i.own) } : {}, h('span', h('b', i.name), h('small', [i.from, i.due && `next ${P.dayWordLc(i.due, S.today)}`].filter(Boolean).join(', '))), i.usd > 0 && h('em', $$(i.usd) + (i.est ? ' est.' : ''))))), !r.items.length && p('Nobody here now.', 'bz-sub')));
    const due = pl.all.filter((i) => i.due && i.due <= S.today && !['won', 'lost'].includes(i.stage)), lost = S.own.deals.filter((d) => d.stage === 'lost' && d.why);
    return [h('p.bz-say', pl.neck ? ['Most stop between ', h('em', pl.neck.from.toLowerCase()), ' and ', h('em', pl.neck.to.toLowerCase()), `: ${pl.neck.b} of ${pl.neck.a} go on.`] : [h('em', plural(pl.nOpen, 'lead')), ' in play. Five or more in a step are needed to call one weak.']),
      h('div.bz-flow', five.flatMap((r, i) => [i > 0 && h('span.lk', pl.reach[i - 1] ? `${Math.round(pl.reach[i] / pl.reach[i - 1] * 100)}% go on` : ''), h('button', { type: 'button', style: { '--w': `${52 + 48 * pl.reach[i] / mx}%`, '--d': `${14 + i * 9}%` }, onclick: () => show(r) }, h('span', r.label, h('small', `${n0(pl.reach[i])} got this far`)), h('b', n0(r.n)))])),
      h('div.bz-acts', addBtn('deals'), btn(`${pl.list[5].n} lost`, () => show(pl.list[5]))),
      figs(fig('Open deals, first year', $$(pl.open), 'estimate', 'The price you set for a lead, or the price of its package when you set none, plus 12 months of the monthly plan. It is what they are worth if every one signs.'), fig('Proposals sent', n0(prop + pl.list[3].n), 'recorded', 'Proposals counted by the Offers page, plus deals here that sit at Proposal.')),
      due.length > 0 && sec('Due now', null, h('div.bz-list', due.slice(0, 8).map((i) => h('div.r', h('span', h('b', i.name), h('small', i.from)), h('em.warn', P.dayWordLc(i.due, S.today)))))),
      sec('Where clients come from', null, ranks(pl.sources.map((x) => ({ label: x.src, sub: x.won ? `${x.won} won, worth ${$$(x.usd)} in year one` : 'none won yet', v: x.n, text: plural(x.n, 'lead'), c: x.won ? 2 : 3 })))),
      lost.length > 0 && sec('Why you lost them', null, h('div.bz-list', lost.map((d) => h('div.r', h('b', d.name), h('em', d.why)))))];
  },
});
