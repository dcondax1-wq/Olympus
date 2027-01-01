// DASH, the map (2027-01-01): every page of renaissance/rooms.js by any name he may use, and what stood on it when the site was built.
// jarvis/dash/index.json is made by tools/dash_index.cjs, which opens every page with reader.js. It is for FINDING (which page shows X, what moved since
// yesterday). A number he is told is read from the page itself at that moment (reader.js); one out of this file is only said with its date.
// Of a private page (accounts, money, planner, agency, his own things) the file holds names and captions, never a number.
//   createPages(index, rooms?) -> { pages, find(ref, { loose }), search(q, n), room(word), get(path), day, was }
// Pure, no DOM, no network: runs in node. Tests: tests/test_p0101_dash_talk.mjs
const LOW = (s) => String(s == null ? '' : s).toLowerCase();
/** one spelling for everything: lower case, no marks, "10-year" = "10 year", numbers kept */
export const bare = (s) => LOW(s).replace(/[’‘`]/g, "'").replace(/\b(what|who|how|where|when|that|it|here|there)'s\b/g, '$1 is').replace(/'s\b/g, '').replace(/'/g, '').replace(/&/g, ' and ').replace(/p and l|p\/l/g, 'pnl').replace(/(\d),(?=\d{3}\b)/g, '$1')
  .replace(/[^a-z0-9$%.+ ]+/g, ' ').replace(/\.(?!\d)/g, ' ').replace(/\s+/g, ' ').trim();
const STOP = new Set('a an the of to in on at for and or is are was were be been it its this that these those my me i we our you your us do does did with about from by as into up out off so than then too very just what which who whom how when where why can could should would will shall any some all there here have has had not no please jarvis sir now today right currently latest current show shows showing shown tell tells give gives see say says said look looks get got page pages dashboard dashboards hub hubs screen board site app thing stuff one many much number numbers level levels like go going doing'.split(' '));
export function stem(w) { let s = w; if (/^\d/.test(s)) return s; if (s.length > 4 && s.endsWith('ies')) s = s.slice(0, -3) + 'y'; else if (s.length > 5 && s.endsWith('ing')) s = s.slice(0, -3); else if (s.length > 4 && s.endsWith('ed')) s = s.slice(0, -2); else if (s.length > 3 && s.endsWith('s') && !/ss$|us$|is$/.test(s)) s = s.slice(0, -1); if (s.length > 4 && s.endsWith('e')) s = s.slice(0, -1); return s; }
export const words = (s) => bare(s).split(' ').filter(Boolean);
export const keys = (s) => words(s).filter((w) => !STOP.has(w) && (w.length > 1 || /\d/.test(w))).map(stem);
/* words that mean the same thing on these pages; each row is one meaning */
const SAME = ['vix volatility fear vxn', 'unemployment jobless unemployed', 'inflation cpi prices', 'yield yields rates treasury bond bonds', 'fed fomc powell', 'bitcoin btc', 'ether ethereum eth', 'insider insiders bosses', 'gamma gex dealer dealers', 'valuation expensive pe earnings', 'oil crude barrel',
  'gold silver metals', 'dollar currency dxy', 'yen jpy japan', 'margin borrowed borrow leverage owe', 'save savings saving', 'lead leads prospects', 'payout payouts withdrawal', 'money cash dollars', 'graveyard dead rejected died', 'holiday holidays', 'electricity power grid', 'semiconductor semiconductors chip chips', 'stress strain strained credit',
  'cut cuts lower', 'hike hikes raise raises', 'crowd odds probability chance chances', 'overnight night asia', 'open opening bell', 'auction auctions sale', 'short shorts shorted', 'volume traded', 'funds hedge', 'drop drops fall falls crash crashes', 'taxes tax', 'habit habits streak streaks', 'ideas strategies', 'notes note write-ups', 'earnings report reports', 'darkpool dix', 'repo repurchase', 'ratio times', 'rent housing', 'delinquent late', 'client clients customer customers', 'call calls script'];
const KIN = (() => { const m = new Map(); for (const r of SAME) { const L = r.split(' ').map(stem); for (const a of L) { const s = m.get(a) || new Set(); for (const b of L) if (b !== a) s.add(b); m.set(a, s); } } return m; })();
export function lev(a, b, max) { if (Math.abs(a.length - b.length) > max) return max + 1; let p = Array.from({ length: b.length + 1 }, (_, i) => i); for (let i = 1; i <= a.length; i++) { const c = [i]; let lo = i; for (let j = 1; j <= b.length; j++) { c[j] = Math.min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); if (c[j] < lo) lo = c[j]; } if (lo > max) return max + 1; p = c; } return p[b.length]; }
/** the name he used without the words around it: "my kalshi page" -> "kalshi" */
export const core = (s) => bare(s).replace(/^(?:the|a|an|my|our|this|that|your|me|up)\s+/g, '').replace(/^(?:the|a|an|my|our)\s+/, '').replace(/\s+(?:page|pages|dashboard|hub|screen|tab|app|section|view|site|please|now|again|for me|real quick|then|thing)(?:\s+(?:page|please|now|again|for me))*$/g, '').trim();
const ROOMS = { trading: 'trading|trade|bots?|accounts?', data: 'data|market data|markets?|nq data', jarvis: 'jarvis|assistant', planner: 'planner|plan|calendar|tasks?', money: 'money|finance|finances|cash', agency: 'agency|website|websites|business|client', personal: 'personal|private|life' };
export const ROOM_NAME = { trading: 'Trading', data: 'Data', jarvis: 'JARVIS', planner: 'Planner', money: 'Money', agency: 'Agency', personal: 'Personal' };
/* words that are everyday words too: as a page's name only together with "page", "hub" or an opening word */
const PLAIN = new Set('data|trading|money|today|goals|tasks|alerts|activity|replay|power|stress|seasons|streaks|insiders|overnight|headlines|news|weather|chart|charts|practice|calendar|events|work|bills|dates|security|backup|lock|notes|videos|memory|health|history|research|tests|taxes|payouts|live|pc|desk|nq|market|accounts|the web|web|the pull|the dollar|dollar|the river|river|the giant|giant|the opening|opening|expenses|ledger|leads|email|ads|social|reviews|map|maps|training|mffu|tape|stars|library|releases|settings|widget|voice|week|planner|agency|personal|jarvis|home|kalshi|chips|trades|evals|mood|gamma|vix|volatility|rates|economy|skyline|heartbeat|cash'.split('|'));

/* names he uses that the map does not have; they win over the map's own */
const ALSO = { 'renaissance/hubs/gamma.html': 'dealer positioning|dealers|dealer gamma|gex|dark pool|dark pool index', 'renaissance/hubs/opening.html': 'the open|open|market open|opening bell', 'renaissance/mffu.html': 'my drawdown|drawdown|trailing drawdown|my room', 'renaissance/hubs/headlines.html': 'news hub|news page|news dashboard|headlines page|headline page', 'renaissance/hubs/mood.html': 'mood|mood page|fear and greed|fear and greed page|fear and greed index|risk page|risk on risk off', 'renaissance/hubs/dollar.html': 'yen page|dollar page|currency page', 'renaissance/hubs/margin.html': 'margin debt page|margin page', 'renaissance/hubs/bigmoney.html': 'positioning|cot page|cot report|commitment of traders', 'renaissance/hubs/engine.html': 'big stocks page|magnificent seven page|mag 7', 'renaissance/hubs/wallet.html': 'consumer page|spending page', 'renaissance/hubs/cryptopulse.html': 'crypto page|bitcoin page|crypto dashboard', 'renaissance/hubs/metals.html': 'gold page|metals page|silver page|gold and oil page', 'renaissance/hubs/barrel.html': 'oil page', 'renaissance/hubs/rates.html': 'fed meeting|fed meets|fed meetings|next fed meeting|fed decision|rates and fed', 'renaissance/hubs/calendar.html': 'event clock|calendar hub|economic calendar', 'renaissance/hubs/oddsboard.html': 'odds page|odds|rate cut odds page', 'renaissance/hubs/flood.html': 'money supply page|m2 page', 'renaissance/hubs/smallacct.html': 'small account page|cheap accounts page' };
export function createPages(index, rooms) {
  const pages = (index && Array.isArray(index.pages) ? index.pages : []).map((p, i) => ({ ...p, i }));
  /* a page that came after this file was made is known by its name and its line (rooms.js) */
  for (const r of rooms || []) { const path = r.p || String(r.href || '').replace(/^\.\.\//, ''), p = r.p ? path : /^\.\.\//.test(r.href || '') ? path : 'renaissance/' + path; if (path && !pages.some((x) => x.p === p)) pages.push({ p, t: r.t, d: r.d || '', r: r.room || r.r || '', g: r.g || '', n: [LOW(r.t)], w: [], x: [], m: [], pv: (r.room || r.r) !== 'data' ? 1 : 0, l: '', a: null, added: r.added || '', i: pages.length, late: 1 }); }
  const by = new Map(pages.map((p) => [p.p, p])), strong = new Map(), weak = new Map();
  const put = (M, k, p) => { const c = core(k) || bare(k); if (!c) return; const L = M.get(c) || []; if (!L.includes(p)) L.push(p); M.set(c, L); };
  for (const k in ALSO) { const p = by.get(k); if (p) for (const n of ALSO[k].split('|')) { const c = core(n) || bare(n); strong.set(c, [p]); p.n = [...(p.n || []), n]; } }
  for (const p of pages) { const also = new Set((ALSO[p.p] || '').split('|').map((n) => core(n) || bare(n))); put(strong, p.t, p); for (const n of p.n || []) if (!also.has(core(n) || bare(n))) put(strong, n, p); for (const n of p.w || []) put(weak, n, p); }
  const namesL = [...strong.keys()].sort((a, b) => b.length - a.length);
  /* ---- the words of every page, once */
  const post = new Map(), len = [], tag = (t, i, w) => { let m = post.get(t); if (!m) post.set(t, m = new Map()); m.set(i, Math.max(m.get(i) || 0, w)); };
  const lines = [];                                                      // every sentence and every caption: { p, t, k }
  for (const p of pages) {
    for (const t of keys(p.t)) tag(t, p.i, 4); for (const n of [].concat(p.n || [], p.w || [])) for (const t of keys(n)) tag(t, p.i, 3.2);
    for (const t of keys(p.d)) tag(t, p.i, 2.4); for (const t of keys(p.k || '')) tag(t, p.i, 1.4); const add = (s, w, m) => { const k = keys(s); if (!k.length) return; for (const t of k) tag(t, p.i, w); lines.push({ p, t: s, k: new Set(k), m: m || null }); };
    add(p.l || '', 1.9); for (const m of p.m || []) add(m[0], 1.7, m); for (const x of p.x || []) add(x, 1); len.push(1);
  }
  const N = pages.length || 1, idf = (t) => { const m = post.get(t); return m ? Math.log(1 + N / (0.5 + m.size)) : 0; }, vocab = [...post.keys()];
  const near = new Map(), like = (t) => { if (near.has(t)) return near.get(t); const o = new Map(); if (post.has(t)) o.set(t, 1); for (const s of KIN.get(t) || []) if (post.has(s)) o.set(s, 0.62); if (!post.has(t) && t.length > 4 && !/\d/.test(t)) { for (const v of vocab) { if (v.length > 4 && (v.startsWith(t) || t.startsWith(v)) && Math.abs(v.length - t.length) < 4) o.set(v, Math.max(o.get(v) || 0, 0.7)); else if (Math.abs(v.length - t.length) < 2 && lev(t, v, 1) === 1) o.set(v, Math.max(o.get(v) || 0, 0.55)); } } near.set(t, o); return o; };
  /* a word no page has weighs the most: "northern lights" is not a page about lights */
  const wt = (t) => (like(t).size ? Math.max(idf(t), 1.2) : 4.5);
  /** the pages that show it, best first: [{ page, score, cover, hit }]; cover = share of his words found; hit = the caption or sentence that says it */
  function search(q, n) {
    const K = [...new Set(keys(q))], said = bare(q); if (!K.length) return []; const S = new Map(), C = new Map(), most = K.reduce((a, t) => a + wt(t), 0);
    for (const t of K) { const best = new Map(); for (const [v, k] of like(t)) for (const [i, w] of post.get(v)) best.set(i, Math.max(best.get(i) || 0, idf(v) * k * (1 + w))); for (const [i, s] of best) { S.set(i, (S.get(i) || 0) + s); C.set(i, (C.get(i) || 0) + wt(t)); } }
    const L = [...S].map(([i, s]) => { const p = pages[i], c = C.get(i) / most, hit = bestLine(p, K); return { page: p, cover: c, hit, score: s * (0.35 + 0.65 * c) * (hit && hit.c > 0.99 && K.length > 1 ? (bare(hit.text).includes(said) ? 1.8 : 1.35) : 1) }; });
    return L.sort((a, b) => b.score - a.score || a.page.i - b.page.i).slice(0, n || 5);
  }
  function bestLine(p, K) { let b = null; for (const l of lines) { if (l.p !== p) continue; let g = 0, a = 0; for (const t of K) { const w = wt(t); a += w; if (l.k.has(t)) g += w; else if ([...like(t)].some(([v]) => l.k.has(v))) g += w * 0.7; } const c = a ? g / a : 0, s = c - Math.min(0.2, l.t.length / 2400) + (l.m ? 0.04 : 0); if (c > 0.3 && (!b || s > b.s)) b = { s, c, text: l.t, m: l.m }; } return b; }
  /** the page he names. { page, how: 'name' | 'weak' | 'sound' | 'words', plain } or { two: [a, b] } or null. loose = also by what it shows ("the one with the yield curve") */
  function find(ref, o = {}) {
    const c = core(ref); if (!c || c.length < 2) return null; const one = (L, how) => (L.length === 1 ? { page: L[0], how, plain: PLAIN.has(c) } : { two: L.slice(0, 3), page: L[0], how });
    const hit = (x) => (strong.has(x) ? one(strong.get(x), 'name') : weak.has(x) ? one(weak.get(x), 'weak') : null);
    const flat = c.replace(/^(?:one|thing) (?:with|about|for|on|that shows?) /, ''); let r = hit(c) || hit(flat) || hit(c.replace(/s$/, '')) || hit(c + 's') || hit(c.replace(/ (?:map|board|check|clock|room|weather|field|radar|center|hq|lab|bot|report|view|calendar)$/, '')); if (r) return r;
    /* said to a microphone: one or two letters off, or the words glued together */
    const g = c.replace(/ /g, ''); let b = null, d0 = 9; if (g.length > 3) for (const [M, how] of [[strong, 'name'], [weak, 'weak']]) for (const [k, L] of M) { const kk = k.replace(/ /g, ''), max = kk.length > 9 ? 2 : kk.length > 4 ? 1 : 0; if (kk.length < 4) continue; const d = lev(g, kk, max); if (d <= max && d < d0) { d0 = d; b = { ...one(L, how), how: d ? 'sound' : how }; } } if (b) return b;
    /* all his words are in one page's names */
    const K = keys(c); if (K.length) { const L = pages.filter((p) => { const T = new Set([p.t, ...(p.n || []), ...(p.w || [])].flatMap(keys)); return K.every((t) => T.has(t)); }); if (L.length && (L.length < 3 || K.length > 1)) { const s = L.length > 1 ? search(c, 12).map((x) => x.page).filter((p) => L.includes(p)) : L; if (s.length) return s.length === 1 || L.length === 1 ? { page: s[0], how: 'words', plain: PLAIN.has(c) } : { two: s.slice(0, 2), page: s[0], how: 'words' }; } }
    if (!o.loose) return null; const s = search(flat, 3); if (!s.length || s[0].cover < 0.6 || !near1(s[0], K.length)) return null; return s[1] && s[1].score > s[0].score * 0.93 && s[1].cover >= s[0].cover ? { two: [s[0].page, s[1].page], page: s[0].page, how: 'shows' } : { page: s[0].page, how: 'shows', hit: s[0].hit };
  }
  /* his words have to stand together on one line of the page, or in its names; scattered over the page is another subject */
  const near1 = (x, n) => n < 2 || !!x.hit && x.hit.c >= 0.6;
  /** a page's name inside a longer sentence, the longest first: { page, name, at } */
  function inside(text) { const t = ' ' + bare(text) + ' '; for (const k of namesL) { const i = t.indexOf(' ' + k + ' '); if (i >= 0 && k.length > 2) return { page: strong.get(k)[0], name: k, at: i, plain: PLAIN.has(k) }; } return null; }
  const room = (w) => { const c = core(w); for (const k in ROOMS) if (new RegExp('^(?:' + ROOMS[k] + ')$').test(c)) return k; return null; };
  /** how much of his words a sentence holds, 0..1 */
  function rate(s, K) { const T = new Set(keys(s)); let g = 0, a = 0; for (const t of K) { const w = wt(t); a += w; if (T.has(t)) g += w; else if ([...like(t)].some(([v]) => T.has(v)) || [...(KIN.get(t) || [])].some((v) => T.has(v))) g += w * 0.7; } return a ? g / a : 0; }
  return { pages, find, search, inside, room, rate, get: (p) => by.get(p) || null, day: (index && index.day) || '', built: (index && index.built) || '', was: (index && index.was) || null, bestLine: (p, q) => bestLine(p, [...new Set(keys(q))]) };
}
