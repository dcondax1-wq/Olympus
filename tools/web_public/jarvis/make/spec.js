// WHAT HE MAKES FOR HIMSELF (MAKE, 2027-01-01): every feature he adds by voice is one small record of this shape. The page draws it from safe parts (draw.js); nothing in it is ever run as code on our page.
// Whoever writes a record (his sentence through read.js, or an AI through mind.js) goes through check(): only the fields named here stay, in their kind, short and clean; an address must be https or one of our own
// pages; a feed must be one of FEEDS; a formula is read by formula.js, never by eval. kind 'page' is the one rich part: its html lives only inside the locked frame (frame.js).
//
//   thing = { id, kind, title, on, side, wide, colour, at, ...its own fields below }
//     on      false = switched off, kept            side  'l' | 'r' = the column on a computer ('' = where there is room)      wide  true = the whole row
//     colour  a name from COLOURS, '' = the house violet
//   counter   { n, step, goal, unit, every: 'day' | 'week' | '', days: { '2027-01-01': 40 } }      every 'day' = starts at 0 each New York day; the old days stay for the streak and the little bars
//   list      { items: [{ t, done }] }
//   note      { text }
//   timer     { mins, rest, ends, left }          ends = ms when it rings (0 = standing), left = ms kept by a pause; rest = minutes of break after it (0 = none)
//   countdown { day: '2027-06-05', time: '17:00' | '' }
//   clock     { zone: 'Asia/Tokyo', place: 'Tokyo' }
//   chart     { unit, style: 'line' | 'bar', points: [['2027-01-01', 181.2], ...] }      what he logs himself
//   link      { links: [{ label, href }] }        buttons that open something
//   feed      { src, of, show: 'tile' | 'chart' | 'list' }      src from FEEDS: weather (of = town, '' = his own place), coin (of = bitcoin ...), rate (of = 'EUR/USD'), news (this week's US news, our own file), stories (Hacker News front page)
//   ask       { q, hours, last, lastAt }          a tile that shows the answer to one of his questions; asked again when it is older than `hours` or tapped
//   calc      { fields: [{ id, label, value }], out: [{ label, formula, unit }] }      formula: + - * / ^ ( ) min max round abs sqrt and the field ids
//   pick      { options: ['Pizza', 'Sushi'], last }      one at random
//   steps     { steps: ['open spotify', 'start a 25 minute timer'] }      a button that says these sentences to JARVIS, one after another, through his usual door (every refusal there stays)
//   page      { html, about }                     a small page of its own in the locked frame
//   command = { id, when: 'good night', steps: [...], on, at }          said = the steps are said for him
//   look    = { colour, name }                    colour of JARVIS himself; name = what stands at the top of the screen
// Tests: node tests/test_p0101_make_spec.mjs
import { orderIn } from '../safety1.js';
import { dark, urgent } from '../plain.js?v=7';
export const KINDS = ['counter', 'list', 'note', 'timer', 'countdown', 'clock', 'chart', 'link', 'feed', 'ask', 'calc', 'pick', 'steps', 'page'];
export const FEEDS = ['weather', 'coin', 'rate', 'news', 'stories'];
export const COLOURS = { violet: '#a855f7', blue: '#3b82f6', ice: '#38d4f0', teal: '#2dd4bf', green: '#4ade80', lime: '#a3e635', orange: '#fb8c3c', red: '#ff4d6d', pink: '#f472b6', white: '#e8e6f0' };
export const COINS = { bitcoin: 'bitcoin', btc: 'bitcoin', ethereum: 'ethereum', eth: 'ethereum', ether: 'ethereum', solana: 'solana', sol: 'solana', dogecoin: 'dogecoin', doge: 'dogecoin', xrp: 'ripple', ripple: 'ripple', cardano: 'cardano', ada: 'cardano', litecoin: 'litecoin', ltc: 'litecoin', avalanche: 'avalanche-2', avax: 'avalanche-2', chainlink: 'chainlink', polkadot: 'polkadot', 'shiba inu': 'shiba-inu', shib: 'shiba-inu', pepe: 'pepe', bnb: 'binancecoin', tron: 'tron', sui: 'sui' };
export const MAX = { things: 24, cmds: 40, html: 60000, items: 60, points: 400, steps: 10 };
// doors a button may open besides https: the phone's own apps. Never javascript:, data:, file:, and nothing that pays or trades
const APP = /^(?:spotify|discord|shortcuts|maps|music|tel|sms|facetime|facetime-audio|mailto|whatsapp|tg|telegram|twitter|instagram|snapchat|youtube|vnd\.youtube|fb|fb-messenger|notion|obsidian|calshow|photos-redirect|weather|clock-alarm|x-apple-reminderkit|podcasts|itms-apps|uber|lyft|waze|comgooglemaps|googlegmail|slack|zoomus|tiktok|snssdk1233|reddit|twitch|nflx|claude):/i;
const PAY = /\b(?:ninjatrader|tradovate|rithmic|cash\.app|venmo|zelle|paypal\.me|buy\.stripe|checkout)\b/i;

export const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
/** one short clean line: no control or hidden signs, no angle brackets */
export const line = (x, n = 120) => (x == null || typeof x === 'object' ? '' : String(x)).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]+/g, ' ').replace(/[<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, n).trim();
const text = (x, n) => (x == null || typeof x === 'object' ? '' : String(x)).replace(/[\u0000-\u0009\u000b-\u001f\u007f\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff]+/g, ' ').replace(/[<>]/g, '').trim().slice(0, n);
export const num = (x, or = 0, lo = -1e12, hi = 1e12) => { const v = typeof x === 'number' ? x : typeof x === 'string' && /^\s*-?[\d.,]+\s*$/.test(x) ? parseFloat(x.replace(/,/g, '')) : NaN; return Number.isFinite(v) ? Math.min(hi, Math.max(lo, v)) : or; };
const isDay = (d) => typeof d === 'string' && /^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$/.test(d) && !Number.isNaN(Date.parse(d + 'T12:00:00Z'));
export const uid = (p = 'm') => p + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
/** an address a made button may open, cleaned; '' = not allowed */
export function href(x) {
  const s = (x == null ? '' : String(x)).trim(); if (!s || s.length > 600 || /[\u0000-\u0020<>"'`\\]/.test(s) || PAY.test(s)) return '';
  if (/^https:\/\//i.test(s)) { try { const u = new URL(s); return u.username || u.password || /^(?:localhost|.*\.(?:local|internal|lan|home)|\[.*\]|\d+(?:\.\d+){3})$/i.test(u.hostname) ? '' : u.href; } catch (e) { return ''; } }
  if (APP.test(s)) return s;
  return /^(?:\.\.?\/)*(?!api\b)(?:[\w-]+\/)*(?:[\w-]+\.html|[\w-]+\/)(?:\?[\w=&%.+-]*)?(?:#[\w-]*)?$/.test(s) && !/(?:^|\/)api\//.test(s) && !/[?&](?:q|ask|say|run|do)=/i.test(s) ? s : '';          // one of our own pages, never an address of the engine
}
const list = (x, n) => (Array.isArray(x) ? x.slice(0, n) : []);
const bad = (why) => ({ ok: false, why });

const OWN = {
  counter(t) { const days = {}; for (const [d, v] of Object.entries(isObj(t.days) ? t.days : {}).sort().slice(-400)) if (isDay(d)) days[d] = num(v, 0, 0, 1e9); return { n: num(t.n, 0, -1e9, 1e9), step: num(t.step, 1, .01, 1e6) || 1, goal: num(t.goal, 0, 0, 1e9), unit: line(t.unit, 16), every: /^(?:day|week)$/.test(t.every) ? t.every : '', days }; },
  list(t) { return { items: list(t.items, MAX.items).map((i) => (isObj(i) ? { t: line(i.t || i.text || i.title, 140), done: !!i.done } : { t: line(i, 140), done: false })).filter((i) => i.t) }; },
  note(t) { const s = text(t.text, 1200); return s ? { text: s } : 'The note needs its words.'; },
  timer(t) { return { mins: num(t.mins, 25, .1, 1440) || 25, rest: num(t.rest, 0, 0, 240), ends: num(t.ends, 0, 0, 1e14), left: num(t.left, 0, 0, 9e7) }; },
  countdown(t) { return isDay(t.day) ? { day: t.day, time: /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(t.time || '') ? t.time : '' } : 'The countdown needs a date.'; },
  clock(t) { const zone = line(t.zone, 48); try { new Intl.DateTimeFormat('en-US', { timeZone: zone || 'x' }); } catch (e) { return 'I do not know that time zone.'; } return { zone, place: line(t.place, 40) || zone.split('/').pop().replace(/_/g, ' ') }; },
  chart(t) { const by = new Map(); for (const p of list(t.points, 2000)) if (Array.isArray(p) && isDay(p[0]) && Number.isFinite(num(p[1], NaN))) by.set(p[0], num(p[1])); return { unit: line(t.unit, 16), style: t.style === 'bar' ? 'bar' : 'line', points: [...by].sort((a, b) => (a[0] < b[0] ? -1 : 1)).slice(-MAX.points) }; },
  link(t) { const L = list(t.links, 8).map((l) => (isObj(l) ? { label: line(l.label, 32), href: href(l.href) } : null)).filter((l) => l && l.href).map((l) => ({ ...l, label: l.label || 'Open' })); return L.length ? { links: L } : 'That button has no address I may open.'; },
  feed(t) {
    if (!FEEDS.includes(t.src)) return 'I have no open source for that.'; let of = line(t.of, 60);
    if (t.src === 'coin') { const c = of.toLowerCase(), id = COINS[c] || (Object.values(COINS).includes(c) ? c : ''); if (!id) return 'I do not know that coin.'; of = id; }
    if (t.src === 'rate') { const m = /^([a-z]{3})\s*(?:\/|to|in|-)?\s*([a-z]{3})$/i.exec(of); if (!m) return 'A rate needs two currencies.'; of = `${m[1]}/${m[2]}`.toUpperCase(); }
    return { src: t.src, of, show: /^(?:tile|chart|list)$/.test(t.show) ? t.show : t.src === 'news' || t.src === 'stories' ? 'list' : 'tile' };
  },
  ask(t) { const q = line(t.q, 200); return q.length > 2 ? { q, hours: num(t.hours, 6, 1, 168), last: text(t.last, 900), lastAt: num(t.lastAt, 0, 0, 1e14) } : 'Which question should it answer?'; },
  calc(t) {
    const seen = new Set(), fields = list(t.fields, 8).map((f) => (isObj(f) ? { id: line(f.id, 20).toLowerCase().replace(/[^a-z0-9_]/g, ''), label: line(f.label, 32), value: num(f.value, 0) } : null)).filter((f) => f && /^[a-z]/.test(f.id) && !seen.has(f.id) && seen.add(f.id)).map((f) => ({ ...f, label: f.label || f.id }));
    const out = list(t.out, 6).map((o) => (isObj(o) ? { label: line(o.label, 32), formula: line(o.formula, 200).toLowerCase(), unit: line(o.unit, 8) } : null)).filter((o) => o && o.formula && /^[\w\s.,+\-*/^()%]+$/.test(o.formula) && (o.formula.match(/[a-z_]\w*/g) || []).every((w) => seen.has(w) || /^(?:min|max|round|abs|sqrt|floor|ceil|pi)$/.test(w)));
    return fields.length && out.length ? { fields, out } : 'A calculator needs at least one box and one sum.';
  },
  pick(t) { const o = list(t.options, 40).map((x) => line(x, 60)).filter(Boolean); return o.length > 1 ? { options: o, last: line(t.last, 60) } : 'I need at least two things to choose from.'; },
  steps(t) { const s = steps(t.steps); return trades([...s, line(t.title, 40)]) ? HIS : s.length ? { steps: s } : 'What should the button do?'; },
  page(t) { const h = typeof t.html === 'string' ? t.html.trim() : ''; return h.length < 20 ? 'That page is empty.' : h.length > MAX.html ? 'That page is too big for a panel.' : { html: h, about: line(t.about, 160) }; },
};
/** sentences he could have said himself */
/** nothing that touches a trade, a size, a bot or its files ever stands on a button or behind a phrase, whoever wrote it (GUARD's detector, ../safety.js) */
export const HIS = 'Not on a button either. Trades, sizes and money stay in your own hands.', trades = (L) => L.some((x) => orderIn(x));
export const steps = (x) => list(x, MAX.steps).map((s) => line(s, 200)).filter((s) => s.length > 1);

/** anything -> { ok, thing } or { ok: false, why }: a plain sentence he can hear */
export function check(t, was) {
  if (!isObj(t)) return bad('I could not read that one.'); const kind = String(t.kind || '').toLowerCase(); if (!KINDS.includes(kind)) return bad('I have no part of that kind.');
  const own = OWN[kind](t); if (typeof own === 'string') return bad(own);
  const title = line(t.title, 40) || { timer: 'Timer', note: 'Note', list: 'List', calc: 'Calculator', pick: 'Pick one', clock: own.place, feed: own.of || own.src, link: (own.links || [{}])[0].label, steps: 'Button', ask: line(t.q, 40), page: 'Page', chart: 'Chart', counter: 'Counter', countdown: 'Countdown' }[kind] || 'Panel';
  return { ok: true, thing: { id: /^m[a-z0-9]{4,20}$/.test(t.id || '') ? t.id : (was && was.id) || uid(), kind, title, on: t.on !== false, side: /^[lr]$/.test(t.side) ? t.side : '', wide: !!t.wide, colour: Object.hasOwn(COLOURS, t.colour) && t.colour !== 'violet' ? t.colour : '', at: num(t.at, Date.now(), 0, 1e14), ...own } };
}
export const plainWhen = (s) => line(s, 60).toLowerCase().replace(/[^\p{L}\p{N}' ]+/gu, ' ').replace(/\s+/g, ' ').trim();
export function checkCommand(c) {
  if (!isObj(c)) return bad('I could not read that one.'); const when = plainWhen(c.when), s = steps(c.steps); if (when.length < 2) return bad('What do you want to say for it?'); if (dark(when) || urgent(when)) return bad('Those words are for an emergency: they always bring the 911 button.'); if (trades([...s, when])) return bad(HIS); if (!s.length) return bad('What should I do when you say it?');
  if (s.some((x) => plainWhen(x) === when)) return bad('That one would call itself. Give it another name.');
  return { ok: true, command: { id: /^c[a-z0-9]{4,20}$/.test(c.id || '') ? c.id : uid('c'), when, steps: s, on: c.on !== false, at: num(c.at, Date.now(), 0, 1e14) } };
}
export const checkLook = (l) => ({ colour: isObj(l) && Object.hasOwn(COLOURS, l.colour) && l.colour !== 'violet' ? l.colour : '', name: isObj(l) ? line(l.name, 18) : '' });
/** the whole record as it is kept, whatever stood there */
export function checkDoc(d) {
  const x = isObj(d) ? d : {}, ids = new Set(), good = (r) => r && !ids.has(r.id) && ids.add(r.id);
  return { v: 1, things: list(x.things, 200).map((t) => { const r = check(t); return r.ok ? r.thing : null; }).filter(good).slice(0, MAX.things), cmds: list(x.cmds, 200).map((c) => { const r = checkCommand(c); return r.ok ? r.command : null; }).filter(good).slice(0, MAX.cmds), look: checkLook(x.look) };
}
