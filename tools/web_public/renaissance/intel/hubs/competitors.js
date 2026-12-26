/* DATA hub 38 (lane d-biz): a dossier: every line has a day and a link */
import { hub, h, s, p, P, F, D, $$, pct, n0, dur, plural, tag, fig, figs, sec, src, btn, link, open, first, ART, chart, cols, fan, ranks, split, meter, sliders, chips, legend, short$, form, addBtn, entries, sheet, put1, setNum } from './_biz/ui.js';
let who = '';
export default hub('competitors', {
  acc: 4, look: 'dossier', kinds: ['rivals'],
  glance(S) { const r = S.own.rivals.slice().sort((a, b) => b.day.localeCompare(a.day))[0]; return r ? { v: r.name, l: r.text || r.kind, k: 'yours' } : null; },
  draw(S) {
    const all = S.own.rivals.slice().sort((a, b) => b.day.localeCompare(a.day)), names = [...new Set(all.map((r) => r.name))]; if (!all.length) return first({ art: ART.page(), title: 'Open a file on your first competitor', line: 'Nothing watches competitors for you here: that would mean copying other sites without asking. You note what you see, with the link and the day.', steps: ['Look at one local web or marketing company.', 'Write down the price or offer you see and paste the link.', 'Look again in a month: the change is the news.'], actions: [addBtn('rivals'), h('a.bz-btn', { href: 'https://www.facebook.com/ads/library/', target: '_blank', rel: 'noopener noreferrer' }, 'Facebook Ad Library'), h('a.bz-btn', { href: 'https://adstransparency.google.com/', target: '_blank', rel: 'noopener noreferrer' }, 'Google ads they run')], see: ['Their prices next to yours', 'What changed since you last looked', 'What everybody offers and nobody does'] });
    const cur = names.includes(who) ? who : '', L = cur ? all.filter((r) => r.name === cur) : all, pr = names.map((n) => { const x = all.filter((r) => r.name === n && r.price != null); return x.length ? { n, now: x[0], was: x[1] } : null; }).filter(Boolean), old = names.filter((n) => all.find((r) => r.name === n).day < P.addDays(S.today, -45));
    return [chips([['', 'Everyone'], ...names.map((n) => [n, n])], (k) => { who = k; window.dispatchEvent(new CustomEvent('intel-biz')); }, cur),
      pr.length > 0 && sec('Prices you saw', null, ranks(pr.map((x) => ({ label: x.n, sub: `seen ${P.dayShort(x.now.day)}${x.was && x.was.price !== x.now.price ? `, was ${$$(x.was.price)}` : ''}`, v: x.now.price, text: $$(x.now.price), c: 3 }))), tag('yours')),
      sec(cur || 'Everything you saw', null, L.map((r) => h('article.bz-entry', h('time', `${P.dayShort(r.day)}, ${r.kind}`), h('h3', r.name), r.text && p(r.text), h('div.bz-acts', r.url ? h('a.bz-btn', { href: r.url, target: '_blank', rel: 'noopener noreferrer' }, 'See the source') : h('span.bz-src.warn', 'No link: cannot be checked later'), btn('Change', () => form('rivals', r)))))),
      old.length > 0 && p(`Not looked at for 45 days: ${old.join(', ')}.`, 'bz-sub'), h('div.bz-acts', addBtn('rivals', cur ? { name: cur } : null))];
  },
});
