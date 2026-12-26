/* ADS SERVICE · the words: search ads, social ads, the files. Only facts the client ticked are ever printed. Every line passes lint(). */
import {trade, services, FACTS, NEG_ALL} from './trades.js?v=1';
import {clean, lint, LIMIT, slug, csv, month, MONTH, usd} from './adscore.js?v=1';

const fits = (s, k) => [...s].length <= LIMIT[k] && !lint(s, k).length;
export const factLines = i => FACTS.filter(f => i.facts[f.id] && (!f.need || i.facts[f.id] !== true)).map(f => {
  const v = i.facts[f.id], x = v === true ? '' : v;
  return {id: f.id, h: f.h.replace('{x}', x), c: f.c.replace('{x}', x), s: f.need ? f.s.replace('{x}', x) : f.s.replace('{x}', x ? ', number ' + x : '')};
});
const pick = (lines, k, max) => { const seen = new Set(), out = []; for (const l of lines) { const s = String(l || '').replace(/\s+/g, ' ').trim(), key = s.toLowerCase(); if (s && !seen.has(key) && fits(s, k)) { seen.add(key); out.push(s); if (out.length === max) break; } } return out; };
const where = i => i.town || 'your town';
export const page = (i, s) => `${i.site || 'https://example.com'}/${slug(s.n)}`;
const tag = (url, src, i, s) => `${url}?utm_source=${src}&utm_medium=${src === 'google' ? 'cpc' : 'paid_social'}&utm_campaign=${slug(i.business || 'client')}&utm_content=${s.id}`;

export function searchAds(raw) {
  const i = clean(raw), t = trade(i.trade), town = where(i), biz = i.business || 'Your business', facts = factLines(i);
  return services(i).filter(s => i.services.includes(s.id)).map(s => {
    const headlines = pick([`${s.n} in ${town}`, s.h[0], s.n, s.h[1], `${s.n} Near You`, biz, `${town} ${t.noun}`, ...facts.map(f => f.h), i.offer,
      `Call ${biz}`, `${t.noun} in ${town}`, 'Tell Us What You Need', `Local to ${town}`, `${s.n}: Call or Write`, 'Call or Send a Message', `${t.name} in ${town}`, 'Ask Us a Question', 'See How It Works', 'Two Minutes to Ask', 'Talk to Us First', 'Pick a Time That Suits'], 'headline', 15);
    const extra = facts.map(f => f.s).join(' ');
    const descriptions = pick([s.does + ` In ${town} and nearby.`, ...(fits(s.does + ` In ${town} and nearby.`, 'description') ? [] : [s.does]), `${s.say}? Call ${biz} and say what you see.`, extra, ...facts.map(f => f.s), 'Call, or send a short message with what you need. You hear back from us directly.', `Serving ${town} and the towns around it. Call to ask a question or to book.`, 'Ask a question or book a time. Two minutes on the phone is enough.'], 'description', 4);
    const short = v => slug(v).split('-').reduce((a, w) => { const n = a ? a + '-' + w : w; return n.length <= LIMIT.path ? n : a; }, '').replace(/-(and|of|the)$/, ''), paths = pick([short(town), short(s.n)], 'path', 2);
    return {id: s.id, name: s.n, say: s.say, does: s.does, headlines, descriptions, paths, url: page(i, s), keywords: s.kw, pin: headlines[0]};
  });
}
/* words to leave out, minus any that would block one of the client's own search words */
export function negatives(raw) { const i = clean(raw), t = trade(i.trade), own = services(i).flatMap(s => s.kw.map(k => ' ' + k + ' ')); return [...new Set([...NEG_ALL, ...t.neg])].filter(n => !own.some(k => k.includes(' ' + n + ' '))); }
export function callouts(raw) { const i = clean(raw); return pick([...factLines(i).map(f => f.c), `In ${where(i)}`, 'Call or message', ...services(i).filter(s => i.services.includes(s.id)).map(s => s.n)], 'callout', 8); }

/* Google Ads Editor > Account > Import > From file. Everything arrives PAUSED: nothing spends until a person switches it on. */
export function editorCsv(raw) {
  const i = clean(raw), ads = searchAds(i), x = month(i), camp = `${i.business || 'Client'} | Search | ${where(i)}`, day = (x.sSearch / MONTH).toFixed(2);
  const H = ['Campaign', 'Campaign type', 'Networks', 'Budget', 'Bid strategy type', 'Campaign status', 'Ad group', 'Ad group status', 'Keyword', 'Criterion type', 'Ad type', ...Array.from({length: 15}, (_, k) => `Headline ${k + 1}`), ...Array.from({length: 4}, (_, k) => `Description ${k + 1}`), 'Path 1', 'Path 2', 'Final URL', 'Callout text', 'Sitelink text', 'Status'];
  const rows = [{Campaign: camp, 'Campaign type': 'Search', Networks: 'Google search', Budget: day, 'Bid strategy type': 'Maximize clicks', 'Campaign status': 'Paused'}];
  for (const a of ads) {
    rows.push({Campaign: camp, 'Ad group': a.name, 'Ad group status': 'Paused'});
    for (const k of a.keywords) for (const type of ['Phrase', 'Exact']) rows.push({Campaign: camp, 'Ad group': a.name, Keyword: k, 'Criterion type': type, Status: 'Paused'});
    const r = {Campaign: camp, 'Ad group': a.name, 'Ad type': 'Responsive search ad', 'Path 1': a.paths[0] || '', 'Path 2': a.paths[1] || '', 'Final URL': tag(a.url, 'google', i, a), Status: 'Paused'};
    a.headlines.forEach((h, k) => { r[`Headline ${k + 1}`] = h; }); a.descriptions.forEach((d, k) => { r[`Description ${k + 1}`] = d; }); rows.push(r);
  }
  for (const n of negatives(i)) rows.push({Campaign: camp, Keyword: n, 'Criterion type': 'Campaign negative phrase'});
  for (const c of callouts(i)) rows.push({Campaign: camp, 'Callout text': c, Status: 'Paused'});
  if (ads.length > 1) for (const a of ads) rows.push({Campaign: camp, 'Sitelink text': a.name, 'Final URL': a.url, Status: 'Paused'});
  return csv(H, rows);
}

/* three angles per service: the problem, the answer, the business. Each has the text above the picture, the headline under it, the words on it. */
export function socialAds(raw) {
  const i = clean(raw), t = trade(i.trade), town = where(i), biz = i.business || 'Your business', f = factLines(i), one = f[0] ? ' ' + f[0].s : '';
  return services(i).filter(s => i.services.includes(s.id)).flatMap(s => {
    const base = {sid: s.id, service: s.n, url: tag(page(i, s), 'facebook', i, s)};
    return [
      {...base, id: s.id + '-problem', angle: 'The problem', big: s.say, small: `${s.n} in ${town}`, text: `${s.say}? ${s.does}${one} Call ${biz} in ${town}.`, head: `${s.n} in ${town}`, button: 'Call now'},
      {...base, id: s.id + '-answer', angle: 'The answer', big: s.n, small: s.does, text: `${s.does} ${biz}, ${town}.${one} Send a message with what you need.`, head: s.h[1], button: 'Send message'},
      {...base, id: s.id + '-local', angle: i.offer ? 'The offer' : 'The neighbor', big: i.offer || `${t.noun} in\u00a0${town}`, small: i.offer ? `${s.n} in ${town}` : (i.services.length > 1 ? `${s.n} and more` : s.n), text: `${biz} works in ${town} and the towns around it.${f.length ? ' ' + f.map(q => q.s).join(' ') : ''} ${i.offer ? i.offer + '. ' : ''}Ask about ${s.n === s.n.toUpperCase() ? s.n : s.n.replace(/\b([A-Z])([a-z])/g, (m, a, b) => a.toLowerCase() + b)}.`, head: i.offer || `Local to ${town}`, button: 'Learn more'},
    ].map(a => ({...a, text: a.text.replace(/([.?!])\1+/g, '$1')}));
  });
}
export const SIZES = {square: [1080, 1080, 'Square'], tall: [1080, 1350, 'Tall'], story: [1080, 1920, 'Story']};

/* the whole plan as text a person can read, for the pack and for "copy all" */
export function planText(raw) {
  const i = clean(raw), x = month(i), L = [];
  L.push(`# Ads plan: ${i.business || 'Client'}, ${where(i)}${i.sample ? ' (SAMPLE)' : ''}`, '', `Budget ${usd(x.sSearch + x.sSocial)} a month, about ${usd(x.day)} a day. Google may spend up to ${usd(x.dayMax)} on one day and evens it out over the month.`);
  L.push(`An average month: ${Math.round(x.clicks)} search clicks, ${x.leads.toFixed(1)} leads, ${x.jobs.toFixed(1)} jobs. It breaks even at ${x.need} ${x.need === 1 ? 'job' : 'jobs'}.`, 'These are estimates from published averages, not a promise.', '');
  for (const a of searchAds(i)) L.push(`## Search: ${a.name}`, `Page: ${a.url}`, '', 'Headlines', ...a.headlines.map(h => '- ' + h), '', 'Descriptions', ...a.descriptions.map(h => '- ' + h), '', 'Search words: ' + a.keywords.join(', '), '');
  L.push('## Words to leave out', negatives(i).join(', '), '');
  for (const a of socialAds(i)) L.push(`## Social: ${a.service}, ${a.angle.toLowerCase()}`, a.text, `Headline: ${a.head}`, `Button: ${a.button}`, '');
  return L.join('\n');
}
