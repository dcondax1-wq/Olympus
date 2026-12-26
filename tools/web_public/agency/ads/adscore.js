/* ADS SERVICE · the pure part (no page, no network): the money, the luck, the limits, the test maths, the weekly verdict, the Google Ads
   Editor file, the zip. Runs the same in the browser, in node (tests/test_w26_a-ads.mjs) and in build.mjs. */
import {SEARCH, SOCIAL, trade, tradeId, services} from './trades.js?v=1';

export const MONTH = 30.4;                                   // Google's own month: the most it can charge is 30.4 x the daily budget
const num = (v, d, lo, hi) => { const n = typeof v === 'number' ? v : parseFloat(String(v ?? '').replace(/[$,%\s]/g, '')); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : d; };
const txt = (v, n = 80) => String(v ?? '').replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n);

/* The client file every agency tool shares (intake/ and agency/deliver.py: name, trade, town, domain, services as [name, line]) reads as a brief.
   A service the trade already has is ticked; any other one is kept in the client's own words. */
const words = v => String(v).toLowerCase().replace(/[^a-z ]+/g, ' ').split(' ').filter(w => w.length > 2 && !['and', 'the', 'service', 'services', 'new'].includes(w)).map(w => w.replace(/(ing|s)$/, ''));
export function fromIntake(r) {
  const t = trade(tradeId(r.trade)), on = [], own = [];
  for (const row of Array.isArray(r.services) ? r.services : []) { const [n, does] = Array.isArray(row) ? row : [row && typeof row === 'object' ? row.name : row, row && typeof row === 'object' ? row.line || row.text : '']; if (!n) continue;
    const w = words(n), hit = t.services.map(s => { const all = words(s.n + ' ' + s.kw.join(' ')), name = words(s.n); return [w.filter(x => all.includes(x)).length / (w.length || 1) + w.filter(x => name.includes(x)).length / 10, s]; }).sort((a, b) => b[0] - a[0])[0];
    if (hit && hit[0] >= 1 && !on.includes(hit[1].id)) on.push(hit[1].id); else own.push({n, does}); }
  return {sample: !!r.sample, business: r.name, town: r.town, state: r.state, trade: t.id, own, phone: r.phone, email: r.email, site: r.domain, own, services: [...on, ...own.map(o => 'own-' + slug(o.n))], facts: r.facts, offer: r.offer, money: r.money, miles: r.miles};
}
function ownList(list) {
  const seen = new Set(); return (Array.isArray(list) ? list : []).map(o => {
    const n = txt(o && o.n, 34).replace(/[.!?]+$/, ''), id = 'own-' + slug(n); if (!n || seen.has(id) || lint(n, 'headline').some(e => !/long/.test(e))) return null; seen.add(id);
    let does = txt(o.does, 88).replace(/([^.!?])$/, '$1.'); if (!does || lint(does, 'description').length) does = `${n}. Call to ask what it takes.`; const l = n.toLowerCase();
    return {id, n, does, own: true, say: `Looking for ${/^[A-Z]{2}/.test(n) ? n : l}`, kw: [l, l + ' near me', l + ' service', l + ' cost', 'local ' + l], h: [`Ask About ${n}`, 'Tell Us About the Job']};
  }).filter(Boolean).slice(0, 6);
}
/* one brief in, one clean brief out. Unknown or broken values fall back, never throw. */
export function clean(raw) {
  let r = raw && typeof raw === 'object' ? raw : {}; if (r.name && !('business' in r)) r = fromIntake(r);
  const t = trade(tradeId(r.trade)), m = r.money || {}, own = ownList(r.own); if (!t.services.length && !own.length) own.push(...ownList([{n: 'Our Services'}]));
  const ids = services({trade: t.id, own}).map(s => s.id), picked = Array.isArray(r.services) ? ids.filter(i => r.services.includes(i)) : ids.slice(0, 3);
  const facts = {};
  for (const [k, v] of Object.entries(r.facts && typeof r.facts === 'object' ? r.facts : {})) if (/^[a-z]+$/.test(k) && v) facts[k] = v === true ? true : txt(v, 24);
  const site = txt(r.site, 200), url = site && !/^https?:\/\//i.test(site) ? 'https://' + site : site;
  return {v: 1, sample: !!r.sample, draft: !r.sample && !!r.draft, business: txt(r.business, 60), town: txt(r.town, 40), state: txt(r.state, 20), trade: t.id, own, phone: txt(r.phone, 24), email: txt(r.email, 100),
    site: /^https?:\/\/[^\s"'<>]+\.[^\s"'<>]+$/i.test(url) ? url.replace(/\/+$/, '') : '', offer: txt(r.offer, 60), services: picked.length ? picked : ids.slice(0, 1), facts,
    miles: num(r.miles, 15, 1, 100),
    money: {budget: num(m.budget, 600, 0, 100000), split: num(m.split, 100, 0, 100), job: num(m.job, t.ex.job, 1, 1e6), margin: num(m.margin, t.ex.margin, 1, 100), close: num(m.close, t.ex.close, 1, 100), visits: num(m.visits, t.ex.visits, 1, 365),
      fee: num(m.fee, 0, 0, 100000), cpc: num(m.cpc, 0, 0, 500), cvr: num(m.cvr, 0, 0, 100), scpl: num(m.scpl, 0, 0, 5000)}};
}

/* what an ad cannot run without: the file for Google is held back until these are filled in */
export function missing(raw) { const i = clean(raw); return [['business', 'the business name'], ['town', 'the town'], ['phone', 'the phone'], ['site', 'the website']].filter(([k]) => !i[k]).map(v => v[1]); }
export const listed = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' and ' + l.at(-1);

/* Poisson: the chance of exactly / at most k when lambda is expected */
export function atMost(k, lam) { if (k < 0) return 0; if (lam <= 0) return 1; let p = Math.exp(-lam), s = p; for (let i = 1; i <= k; i++) { p *= lam / i; s += p; } return Math.min(1, s); }
export function luck(lam) {                                  // the middle 80% of months
  let lo = 0, hi = 0; if (lam > 400) { const d = 1.2816 * Math.sqrt(lam); return {lo: Math.round(lam - d), hi: Math.round(lam + d), none: 0}; }
  while (atMost(lo, lam) < .1) lo++; while (atMost(hi, lam) < .9) hi++;
  return {lo, hi, none: Math.exp(-lam)};
}

/* a month of ads, from published prices or the client's own */
export function month(inp) {
  const i = clean(inp), t = trade(i.trade), m = i.money, b = SEARCH[t.search], f = SOCIAL[t.social];
  const sSearch = m.budget * m.split / 100, sSocial = m.budget - sSearch;
  const cpc = m.cpc || b.cpc, cvr = m.cvr ? m.cvr / 100 : b.cvr, scpl = m.scpl || (f ? f.cpl : 0);
  const clicks = sSearch / cpc, searchLeads = clicks * cvr, socialLeads = scpl ? sSocial / scpl : 0, leads = searchLeads + socialLeads;
  const jobs = leads * m.close / 100, keep = m.job * m.margin / 100 * m.visits, cost = m.budget + m.fee, profit = jobs * keep - cost;
  return {cpc, cvr, scpl, clicks, views: clicks / b.ctr, searchLeads, socialLeads, leads, jobs, sales: jobs * m.job * m.visits, keep, cost, profit,
    need: Math.ceil(cost / keep - 1e-9), leadCost: leads ? m.budget / leads : 0, jobCost: jobs ? cost / jobs : 0, leadMax: keep * m.close / 100, clickMax: keep * m.close / 100 * cvr, perDollar: 100 / m.margin,
    day: m.budget / MONTH, dayMax: 2 * m.budget / MONTH, luckLeads: luck(leads), luckJobs: luck(jobs), chance: 1 - atMost(Math.ceil(cost / keep - 1e-9) - 1, jobs), chanceYear: 1 - atMost(Math.ceil(12 * cost / keep - 1e-9) - 1, 12 * jobs),
    bench: b, social: f, unknownSocial: sSocial > 0 && !scpl, own: {cpc: !!m.cpc, cvr: !!m.cvr, scpl: !!m.scpl}, sSearch, sSocial};
}
/* the verdict in one plain sentence. pays = better than even odds of covering the cost AND a profit at the average */
export function verdict(x) {
  if (x.cost <= 0) return {k: 'none', t: 'Set a budget to see what it buys.'};
  if (x.unknownSocial && !x.sSearch) return {k: 'none', t: 'No published price for social leads in this trade. Type your own cost per lead.'};
  const m = x.chance > .95 ? 'almost every month' : `about ${Math.round(x.chance * 10)} months in 10`, y = x.chanceYear > .95 ? 'almost every year' : `about ${Math.round(x.chanceYear * 10)} years in 10`;
  if (x.profit < 0) return {k: 'no', t: `At these numbers the ads lose money: a lead costs ${usd(x.leadCost)} and is worth ${usd(x.leadMax)}.`};
  if (x.chance < .6) return {k: 'thin', t: `It pays on average, but unevenly: ${m} cover their cost, ${y} do. Plan for a year, not a month.`};
  return {k: 'yes', t: `It covers its cost ${m}.`};
}
/* the average month in words a client can picture: "1 or 2 new customers", "a new customer about every 3 months" */
export function customers(x) {
  if (x.jobs < .05) return ''; if (x.jobs < .75) return `a new customer about every ${Math.max(2, Math.round(1 / x.jobs))} months`;
  const h = Math.round(x.jobs * 2) / 2, n = Math.round(x.jobs); return x.jobs < 5 && h % 1 ? `${Math.floor(x.jobs)} or ${Math.floor(x.jobs) + 1} new\u00a0customers a month` : `about ${n} new\u00a0${n === 1 ? 'customer' : 'customers'} a month`;
}
export const usd = (n, c) => { const v = Number.isFinite(n) ? n : 0, cents = c ?? Math.abs(v) < 20; return (v < 0 ? '-' : '') + '$' + Math.abs(v).toLocaleString('en-US', cents && v % 1 ? {minimumFractionDigits: 2, maximumFractionDigits: 2} : {maximumFractionDigits: 0}); };

/* ---- limits and rules every ad line is checked against ---- */
export const LIMIT = {headline: 30, description: 90, path: 15, callout: 25, sitelink: 25, primary: 125, social: 40, note: 30};
const CLAIM = /\b(best|#1|number one|top[- ]rated|cheapest|lowest price|guarantee(d|s)?|award|leading|trusted by|100%)\b/i;
export function lint(line, kind) {
  const s = String(line || ''), out = [], n = [...s].length;
  if (!s.trim()) out.push('empty');
  if (LIMIT[kind] && n > LIMIT[kind]) out.push(`${n - LIMIT[kind]} characters too long`);
  if (/(\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]?\d{4}/.test(s)) out.push('phone numbers belong in the call button, not in the text');
  if (kind === 'headline' && /!/.test(s)) out.push('no exclamation mark in a headline');
  if (/[!?]{2,}/.test(s)) out.push('one mark is enough');
  if (/\b[A-Z]{5,}\b/.test(s)) out.push('no words in capitals');
  if (CLAIM.test(s)) out.push('a claim that needs proof');
  if ((kind === 'primary' || kind === 'social') && /\b(are you|do you have|your) (overweight|depressed|broke|diabetic|divorced|bad teeth|ugly|disabled)\b/i.test(s)) out.push('names something personal about the reader');
  return out;
}

/* ---- can this test be read at all? people needed on EACH side to see a change from p to q (two sided 10%, 80% power) ---- */
export function people(p, q) { if (!(p > 0 && q > 0 && p < 1 && q < 1) || p === q) return Infinity; const m = (p + q) / 2, a = 1.6449 * Math.sqrt(2 * m * (1 - m)) + .8416 * Math.sqrt(p * (1 - p) + q * (1 - q)); return Math.ceil(a * a / ((p - q) ** 2)); }
export function tests(inp) {
  const x = month(inp), b = x.bench, i = clean(inp), s = services(i).find(q => i.services.includes(q.id)), wk = v => v * 7 / MONTH;
  const row = (id, t, what, why, base, lift, perWeek, unit) => { const n = people(base, Math.min(.95, base * lift)), weeks = perWeek > 0 && Number.isFinite(n) ? Math.ceil(2 * n / perWeek) : Infinity; return {id, t, what, why, base, lift, n, weeks, unit, ok: weeks <= 12}; };
  return [
    row('head', 'Two headlines', `Say the problem ("${s.say}") against say the service ("${s.n}").`, 'More of the people who see the ad click it.', b.ctr, 1.4, wk(x.views), 'views'),
    row('offer', 'Reason to call', 'The same ad with your offer and without it.', 'More clicks for the same number of views.', b.ctr, 1.6, wk(x.views), 'views'),
    row('page', 'Two landing pages', 'Call button first against short form first.', 'More of the paid clicks turn into calls.', x.cvr, 1.6, wk(x.clicks), 'clicks'),
    row('big', 'Landing page against home page', 'Send half the clicks to the service page, half to the home page.', 'Shows what the page itself is worth.', x.cvr, 2.2, wk(x.clicks), 'clicks'),
  ].sort((a, c) => a.weeks - c.weeks);
}

/* ---- the week that just ended ---- */
export function wilson(k, n) { if (!n) return [0, 1]; const z = 1.2816, p = k / n, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return [Math.max(0, c - h), Math.min(1, c + h)]; }
export function cleanWeeks(list) {
  return (Array.isArray(list) ? list : []).filter(w => w && /^\d{4}-\d{2}-\d{2}$/.test(w.week) && !Number.isNaN(Date.parse(w.week))).map(w => {
    const o = {week: w.week, note: txt(w.note, 240)}; for (const k of ['spend', 'views', 'clicks', 'calls', 'forms', 'jobs', 'sales']) o[k] = num(w[k], 0, 0, 1e7); return o;
  }).sort((a, b) => a.week < b.week ? -1 : 1).slice(-104);
}
export function total(ws) { const o = {n: ws.length, spend: 0, views: 0, clicks: 0, calls: 0, forms: 0, jobs: 0, sales: 0}; for (const w of ws) for (const k of Object.keys(o)) if (k !== 'n') o[k] += w[k] || 0; o.leads = o.calls + o.forms; o.cpc = o.clicks ? o.spend / o.clicks : 0; o.ctr = o.views ? o.clicks / o.views : 0; o.cvr = o.clicks ? o.leads / o.clicks : 0; o.leadCost = o.leads ? o.spend / o.leads : 0; return o; }
export function report(inp, weeks) {
  const i = clean(inp), ws = cleanWeeks(weeks), all = total(ws), last = ws.length ? total(ws.slice(-1)) : null, prev = ws.length > 1 ? total(ws.slice(-2, -1)) : null, x = month(i);
  const profit = all.sales * i.money.margin / 100 - all.spend - i.money.fee * all.n * 7 / MONTH, say = [];
  if (!ws.length) return {weeks: ws, all, last, prev, profit: 0, say, head: 'No week entered yet.'};
  const expect = all.clicks * x.cvr;
  if (all.clicks && all.leads === 0 && Math.exp(-expect) < .1) say.push({k: 'fix', t: `${all.clicks} clicks and no call or form. That is unlikely to be bad luck (${Math.exp(-expect) < .01 ? 'less than 1' : 'about ' + Math.round(Math.exp(-expect) * 100)} in 100). Test the call button and the form first, then the page.`});
  else if (all.leads < 10) say.push({k: 'wait', t: `${all.leads} ${all.leads === 1 ? 'lead' : 'leads'} so far. Under 10 is too few to judge the ads, so change nothing big yet.`});
  if (all.leads >= 10 && all.leadCost > x.leadMax) say.push({k: 'fix', t: `A lead costs ${usd(all.leadCost)}. It can cost ${usd(x.leadMax)} before the ads lose money. Pause the service with the dearest leads.`});
  if (all.leads >= 10 && all.leadCost <= x.leadMax) say.push({k: 'good', t: `A lead costs ${usd(all.leadCost)}, under the ${usd(x.leadMax)} it is allowed to cost.`});
  if (all.views > 500 && wilson(all.clicks, all.views)[1] < x.bench.ctr) say.push({k: 'fix', t: `${pct(all.ctr)} of people who see the ad click it. The published figure for this trade is ${pct(x.bench.ctr)}. Read the search terms list and add words to leave out.`});
  if (all.clicks > 30 && all.cpc > x.clickMax) say.push({k: 'fix', t: `A click costs ${usd(all.cpc)}. At these numbers it can cost ${usd(x.clickMax)}.`});
  if (all.leads >= 5 && all.jobs / all.leads < wilson(all.jobs, all.leads)[1] && wilson(all.jobs, all.leads)[1] < i.money.close / 100) say.push({k: 'fix', t: `${all.jobs} of ${all.leads} leads became a job. The plan counted on ${i.money.close} in 100. Check how fast calls are answered.`});
  const head = all.jobs ? `${usd(all.spend)} spent, ${all.leads} leads, ${all.jobs} ${all.jobs === 1 ? 'job' : 'jobs'} worth ${usd(all.sales)}.` : `${usd(all.spend)} spent, ${all.leads} ${all.leads === 1 ? 'lead' : 'leads'}, no job yet.`;
  return {weeks: ws, all, last, prev, profit, say, head, leadMax: x.leadMax};
}
export const pct = (v, d = 1) => (v * 100).toFixed(d).replace(/\.0$/, '') + '%';

/* ---- a report saved from Google Ads (CSV, comma, semicolon or tab; titles above the header and total rows are skipped) ---- */
export function readCsv(text) {
  let s = String(text || ''); if (s.charCodeAt(0) === 0xFEFF) s = s.slice(1); if (s.length > 2e7) return [];
  const first = s.split(/\r?\n/).find(l => /clicks/i.test(l)) || '', sep = ['\t', ';', ','].sort((a, b) => first.split(b).length - first.split(a).length)[0], rows = []; let row = [], c = '', q = false;
  for (let k = 0; k < s.length; k++) { const ch = s[k]; if (q) { if (ch === '"') { if (s[k + 1] === '"') { c += '"'; k++; } else q = false; } else c += ch; } else if (ch === '"' && !c) q = true; else if (ch === sep) { row.push(c); c = ''; } else if (ch === '\n') { row.push(c.replace(/\r$/, '')); rows.push(row); row = []; c = ''; } else c += ch; }
  if (c || row.length) { row.push(c); rows.push(row); } return rows;
}
export function readReport(text) {
  const rows = readCsv(text), norm = v => String(v).toLowerCase().replace(/[^a-z]/g, ''), at = rows.findIndex(r => { const h = r.map(norm); return h.includes('clicks') && (h.includes('cost') || h.includes('spend') || h.includes('amountspentusd')); }); if (at < 0) return null;
  const h = rows[at].map(norm), col = (...n) => h.findIndex(v => n.includes(v)), C = {term: col('searchterm'), camp: col('campaign', 'campaignname', 'adset', 'adsetname'), cost: col('cost', 'spend', 'amountspentusd'), views: col('impr', 'impressions'), clicks: col('clicks'), conv: col('conversions', 'conv', 'results')}, N = (r, k) => C[k] < 0 ? 0 : num(r[C[k]], 0, 0, 1e9);
  const list = rows.slice(at + 1).filter(r => r.length >= 2 && !/^\s*total/i.test(r[0] || '') && !(C.term >= 0 && /^\s*(total|--)/i.test(r[C.term] || ''))).map(r => ({name: txt(C.term >= 0 ? r[C.term] : r[Math.max(0, C.camp)], 120), cost: N(r, 'cost'), views: N(r, 'views'), clicks: N(r, 'clicks'), conv: N(r, 'conv')})).filter(r => r.name && (r.clicks || r.cost || r.views));
  return {kind: C.term >= 0 ? 'terms' : 'totals', hasConv: C.conv >= 0, list, sum: list.reduce((a, r) => ({cost: a.cost + r.cost, views: a.views + r.views, clicks: a.clicks + r.clicks, conv: a.conv + r.conv}), {cost: 0, views: 0, clicks: 0, conv: 0})};
}
/* where the search money went: words already on the leave-out list that still cost money, and terms with clicks and no lead. A term is only called
   "unlikely to work" when that many clicks without a lead would happen by luck less than 1 time in 10 at the expected rate. */
export function waste(rep, inp, neg) {
  const x = month(inp), i = clean(inp), out = [], word = (t, n) => ` ${t.toLowerCase().replace(/[^a-z0-9]+/g, ' ')} `.includes(` ${n} `);
  for (const r of rep.list) { const n = neg.find(v => word(r.name, v)); if (n && !r.conv) out.push({...r, why: `has "${n}" in it`, add: n, sure: 2}); else if (!r.conv && r.clicks && rep.hasConv && Math.exp(-r.clicks * x.cvr) < .1) out.push({...r, why: `${r.clicks} clicks, no lead`, add: r.name.toLowerCase(), sure: 1}); }
  out.sort((a, b) => b.cost - a.cost); return {rows: out, cost: out.reduce((s, r) => s + r.cost, 0), spent: rep.sum.cost, need: Math.ceil(Math.log(10) / x.cvr), town: i.town};
}

/* ---- files ---- */
const cell = v => { let s = String(v ?? ''); if (/^[=+\-@\t]/.test(s)) s = "'" + s; return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
export const csv = (head, rows) => '\ufeff' + [head, ...rows.map(r => head.map(h => r[h] ?? ''))].map(r => r.map(cell).join(',')).join('\r\n') + '\r\n';
let TAB; const crc = u => { if (!TAB) { TAB = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ c >>> 1 : c >>> 1; TAB[n] = c >>> 0; } } let c = ~0; for (const b of u) c = TAB[(c ^ b) & 255] ^ c >>> 8; return ~c >>> 0; };
/* a plain (stored) zip: [{name, data: string | Uint8Array}] -> Uint8Array */
export function zip(files) {
  const enc = new TextEncoder(), parts = [], dir = []; let at = 0, dirLen = 0;
  for (const f of files) {
    const name = enc.encode(f.name), data = typeof f.data === 'string' ? enc.encode(f.data) : f.data, c = crc(data);
    const h = new DataView(new ArrayBuffer(30)), d = new DataView(new ArrayBuffer(46));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(12, 0x5C21, true); h.setUint32(14, c, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, name.length, true);
    d.setUint32(0, 0x02014b50, true); d.setUint16(4, 20, true); d.setUint16(6, 20, true); d.setUint16(8, 0x800, true); d.setUint16(14, 0x5C21, true); d.setUint32(16, c, true); d.setUint32(20, data.length, true); d.setUint32(24, data.length, true); d.setUint16(28, name.length, true); d.setUint32(42, at, true);
    parts.push(new Uint8Array(h.buffer), name, data); dir.push(new Uint8Array(d.buffer), name); at += 30 + name.length + data.length; dirLen += 46 + name.length;
  }
  const e = new DataView(new ArrayBuffer(22)); e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, dirLen, true); e.setUint32(16, at, true);
  const all = [...parts, ...dir, new Uint8Array(e.buffer)], out = new Uint8Array(all.reduce((s, a) => s + a.length, 0)); let o = 0; for (const a of all) { out.set(a, o); o += a.length; } return out;
}
export const slug = s => String(s || '').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40) || 'client';
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
