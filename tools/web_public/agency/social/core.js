/* THE MONTH (a-social 12-26): pure, no page, node-tested (tests/test_w26_a-social.mjs). Same client + same month = the same plan, always. */
const DAY = 864e5, D = (y, m, d) => new Date(Date.UTC(y, m - 1, d)), iso = d => d.toISOString().slice(0, 10), wd = d => (d.getUTCDay() + 6) % 7;   // 0 = Monday
export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const SEASON = m => m === 12 || m < 3 ? 'winter' : m < 6 ? 'spring' : m < 9 ? 'summer' : 'fall';
const nth = (y, m, w, n) => { if (n > 0) { const a = D(y, m, 1); return new Date(+a + (((w - wd(a) + 7) % 7) + (n - 1) * 7) * DAY); } const z = D(y, m + 1, 0); return new Date(+z - ((wd(z) - w + 7) % 7) * DAY); };
function easter(y) { const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = b >> 2, e = b % 4, f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = c >> 2, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451), n = h + l - 7 * m + 114; return D(y, Math.floor(n / 31), n % 31 + 1); }
const HANUKKAH = { 2026: [12, 4], 2027: [12, 24], 2028: [12, 12] };
/* key, name, date, weight, calm (a day of respect: it never sells), days before to post */
export function holidays(y, m) {
  const o = [], h = (key, name, date, w, calm = 0, lead = 0) => { let post = new Date(+date - lead * DAY); if (post.getUTCMonth() !== m - 1) post = date; o.push({ key, name, date: iso(date), post: iso(post), w, calm }); };
  if (m === 1) { h('new_year', "New Year's Day", D(y, 1, 1), 9); h('mlk', 'Martin Luther King Jr. Day', nth(y, 1, 0, 3), 6, 1); }
  if (m === 2) { h('valentines', "Valentine's Day", D(y, 2, 14), 8, 0, 2); h('presidents', "Presidents' Day", nth(y, 2, 0, 3), 2); }
  if (m === 3) { h('st_patricks', "St. Patrick's Day", D(y, 3, 17), 6); h('dst_start', 'Clocks go forward', nth(y, 3, 6, 2), 3, 0, 1); h('spring', 'First day of spring', D(y, 3, 20), 5); }
  if (m === 4) h('earth_day', 'Earth Day', D(y, 4, 22), 5);
  if (m === 5) { h('mothers_day', "Mother's Day", nth(y, 5, 6, 2), 9, 0, 2); h('memorial_day', 'Memorial Day', nth(y, 5, 0, -1), 7, 1); }
  if (m === 6) { h('fathers_day', "Father's Day", nth(y, 6, 6, 3), 8, 0, 2); h('juneteenth', 'Juneteenth', D(y, 6, 19), 6, 1); h('summer', 'First day of summer', D(y, 6, 21), 4); }
  if (m === 7) h('july4', 'Independence Day', D(y, 7, 4), 9);
  if (m === 8) h('back_to_school', 'Back to school', D(y, 8, 20), 5);
  if (m === 9) { h('labor_day', 'Labor Day', nth(y, 9, 0, 1), 7); h('fall', 'First day of fall', D(y, 9, 22), 5); }
  if (m === 10) h('halloween', 'Halloween', D(y, 10, 31), 8, 0, 1);
  if (m === 11) { const t = nth(y, 11, 3, 4); h('dst_end', 'Clocks go back', nth(y, 11, 6, 1), 2, 0, 1); h('veterans_day', 'Veterans Day', D(y, 11, 11), 7, 1); h('thanksgiving', 'Thanksgiving', t, 9); h('small_business_saturday', 'Small Business Saturday', new Date(+t + 2 * DAY), 8); }
  if (m === 12) { h('winter', 'First day of winter', D(y, 12, 21), 3); h('christmas_eve', 'Christmas Eve', D(y, 12, 24), 4); h('christmas', 'Christmas', D(y, 12, 25), 10); h('kwanzaa', 'Kwanzaa', D(y, 12, 26), 3); h('nye', "New Year's Eve", D(y, 12, 31), 8); }
  const e = easter(y); if (e.getUTCMonth() === m - 1) h('easter', 'Easter', e, 6); const k = HANUKKAH[y]; if (k && k[0] === m) h('hanukkah', 'Hanukkah', D(y, ...k), 4);
  return o.sort((a, b) => a.date < b.date ? -1 : 1);
}
const COLD = 'AK CO CT IA ID IL IN MA ME MI MN MT ND NE NH NY OH PA RI SD UT VT WI WY'.split(' '), WARM = 'AZ FL HI LA NV TX'.split(' '), RAIN = ['OR', 'WA'];
export function town(city) { const m = /^\s*(.+?)\s*,\s*([A-Za-z]{2})\s*$/.exec(city || ''); return m ? { city: m[1], st: m[2].toUpperCase() } : { city: (city || '').trim() || 'your town', st: '' }; }
export const zone = st => COLD.includes(st) ? 'cold' : WARM.includes(st) ? 'warm' : RAIN.includes(st) ? 'rainy' : 'mild';

const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
const shuffle = (a, seed) => a.map((x, i) => [hash(seed + '|' + i + '|' + (x.h || x)), x]).sort((p, q) => p[0] - q[0]).map(p => p[1]);
/* one full mix = 12 posts; more posts add from the back. No kind twice in a row. */
const MIX = ['service', 'tip', 'photo', 'check', 'season', 'faq', 'service', 'review', 'tip', 'engage', 'offer', 'local', 'tip', 'photo', 'service', 'faq', 'team', 'tip', 'book', 'service'];

const PAST = new Map();
/* the lines of the three months before, so a client does not read the same thing twice in a row */
function recent(pack, common, brand, ym) {
  // one chain from a fixed first month, so the answer never depends on which month was opened first
  const key = [pack.id, brand.id || '', town(brand.city).st].join('|'), b = { id: brand.id, trade: brand.trade, city: brand.city }, H = PAST.get(key) || PAST.set(key, { m: '2026-01', last: [], by: new Map() }).get(key);
  for (; H.m <= ym && H.by.size < 600; H.m = shift(H.m, 1)) { const seen = new Map(H.last.flatMap((L, i) => L.map(h => [h, i + 3 - H.last.length]))), raw = []; H.by.set(H.m, seen); plan(pack, common, b, H.m, 12, raw, seen); H.last = [...H.last, raw].slice(-3); }
  return H.by.get(ym) || new Map();
}
export function plan(pack, common, brand, ym, n = 12, raw = [], past = null) {
  past = past || recent(pack, common, brand, ym);
  const [y, m] = ym.split('-').map(Number), t = town(brand.city), z = zone(t.st), sea = SEASON(m), idx = y * 12 + m, seed = (brand.id || '') + pack.id, no = new Set(Object.entries(brand.answers || {}).filter(a => a[1] === 'no').map(a => a[0]));
  const ok = x => (!x.m || x.m.includes(m)) && (!x.s || x.s === sea) && (!x.z || x.z.includes(z)), pool = {}; for (const x of [...pack.items, ...common.items]) if (ok(x)) (pool[x.k] = pool[x.k] || []).push(x);
  // the days: the trade's own posting hours, spread over the month; holidays keep their own date
  const last = new Date(Date.UTC(y, m, 0)).getUTCDate(), hol = holidays(y, m).filter(h => h.w >= 5 || n >= 16).sort((a, b) => b.w - a.w).slice(0, Math.max(1, Math.round(n / 5))).sort((a, b) => a.post < b.post ? -1 : 1), hd = new Set(hol.map(h => h.post)), days = []; for (let d = 1; d <= last; d++) { const x = D(y, m, d), k = String(wd(x)); if (pack.times[k] && !hd.has(iso(x))) days.push({ date: iso(x), time: pack.times[k] }); }
  const need = Math.max(0, n - hol.length), slots = []; for (let i = 0; i < Math.min(need, days.length); i++) slots.push(days[Math.floor((i + .5) * days.length / Math.min(need, days.length))]);
  const all = [...slots, ...hol.map(h => ({ date: h.post, time: '09:00', hol: h }))].sort((a, b) => a.date < b.date ? -1 : 1);
  // the words: each kind walks its own shuffled list, a month further every month, so nothing comes back until the list is used up
  const quota = {}; MIX.slice(0, need).forEach(k => quota[k] = (quota[k] || 0) + 1); let want = MIX.slice(0, need).filter(k => pool[k]); const spare = Object.keys(pool); while (want.length < slots.length) want.push(spare[want.length % spare.length]);
  const used = {}, seen = new Set(), count = {}, posts = []; let prev = '';
  for (const s of all) {
    let x, k; if (s.hol) { k = 'holiday'; const v = (pack.holiday || {})[s.hol.key] || common.holiday[s.hol.key], c = v[idx % v.length]; x = { h: c[0], b: c[1] }; }
    else { let j = want.findIndex(q => q !== prev); if (j < 0) j = 0; k = want.splice(j, 1)[0]; const L = shuffle(pool[k], seed + k), st = ((idx * (quota[k] || 1)) % L.length + (used[k] || 0)) % L.length; used[k] = (used[k] || 0) + 1; const good = y => !(y.ask && no.has(y.ask)), ring = L.map((_, q) => L[(st + q) % L.length]); const fresh = y => good(y) && !seen.has(y.h), age = y => past.has(y.h) ? past.get(y.h) : -1, byAge = (a, z) => age(a) - age(z), F = ring.filter(fresh).sort(byAge); x = (F[0] && age(F[0]) < 2 ? F[0] : null) || pool.tip.filter(fresh).sort(byAge)[0] || F[0] || ring.find(good) || pool.tip.find(good); raw.push(x.h); k = x.k; seen.add(x.h); }
    prev = k; const i = posts.length; posts.push(fill({ id: s.date + (posts.some(p => p.date === s.date) ? 'b' : ''), date: s.date, time: s.time, k, n: (count[k] = (count[k] || 0) + 1) - 1, h: x.h, b: x.b || '', li: x.li, ask: x.ask, shot: x.shot, hol: s.hol && s.hol.key, holName: s.hol && s.hol.name, holDate: s.hol && s.hol.date, calm: s.hol && s.hol.calm }, pack, common, brand, idx));
  }
  return posts;
}
/* every other line that would fit this day: the Swap button walks it */
export function options(pack, common, brand, ym, k) { const m = +ym.split('-')[1], z = zone(town(brand.city).st); return [...pack.items, ...common.items].filter(x => x.k === k && (!x.m || x.m.includes(m)) && (!x.s || x.s === SEASON(m)) && (!x.z || x.z.includes(z)) && !(x.ask && (brand.answers || {})[x.ask] === 'no')); }
export function fill(x, pack, common, brand, idx) {
  const t = town(brand.city), y = +x.date.slice(0, 4), m = +x.date.slice(5, 7), W = (common.weather || {})[SEASON(m) + '.' + zone(t.st)] || ['the weather'], v = { city: t.city, name: brand.name || 'our shop', visit: pack.visit, pro: pack.pro, weather: W[idx % W.length], month: MONTHS[m - 1], season: SEASON(m), last_year: y - 1, next_year: y + 1, year: y }, f = s => String(s || '').replace(/\{(\w+)\}/g, (a, k) => v[k] == null ? a : v[k]);
  return { ...x, h: f(x.h), b: f(x.b), li: x.li && x.li.map(f) };
}
export const plain = h => String(h || '').replace(/\*/g, '');
const PHONE = /(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}/g, tagify = s => '#' + String(s).replace(/[^A-Za-z0-9]/g, '');
export function hashtags(post, pack, brand) { const t = town(brand.city), c = t.city === 'your town' ? [] : [tagify(t.city + pack.tag), tagify(t.city + t.st)], i = +post.date.slice(8), T = pack.tags; return [...new Set([...c, T[i % T.length], T[(i + 2) % T.length], '#shoplocal'])].slice(0, 5); }
/* where: 'social' (Instagram, Facebook) or 'google' (no hashtags, no phone number: Google turns those posts away, the button does that job) */
export function caption(post, pack, brand, where = 'social') {
  if (post.cap && where === 'social') return post.cap;
  let cta = ''; if (!post.calm && !['engage', 'review'].includes(post.k)) { const okc = pack.cta.filter(c => (brand.site || !c.includes('{site}')) && (brand.phone || !c.includes('{phone}')) && !(where === 'google' && c.includes('{phone}'))); cta = okc.length ? okc[+post.date.slice(8) % okc.length].replace('{site}', brand.site || '').replace('{phone}', brand.phone || '') : where === 'google' && brand.site ? 'More at ' + brand.site : ''; }
  const li = post.li ? post.li.map(s => '• ' + s).join('\n') : '', out = [plain(post.h) + (/[.!?…]$/.test(plain(post.h)) ? '' : '.'), [post.b, li].filter(Boolean).join('\n\n'), cta, pack.tail || ''].filter(Boolean);
  let s = out.join('\n\n'); if (where === 'google') s = s.replace(PHONE, '').replace(/[ \t]+\n/g, '\n').trim(); else s += '\n\n' + hashtags(post, pack, brand).join(' '); return s;
}
/* the reel's caption lists its own tips */
export function reelCaption(sc, posts, pack, brand) { const t = sc.slice(1, -1), base = { k: 'tip', date: t[0].date, h: sc[0].h, b: t.map((p, i) => `${i + 1}. ${plain(p.h)}${/[.!?]$/.test(plain(p.h)) ? '' : ':'} ${p.b}`).join('\n\n') }; return caption(base, pack, brand); }
/* what must be true before a post may go out */
export function questions(posts, brand) { const a = brand.answers || {}; return [...new Map(posts.filter(p => p.ask).map(p => [p.ask, { q: p.ask, a: a[p.ask] || '', post: p }])).values()]; }
export const waiting = (post, brand) => !!post.ask && (brand.answers || {})[post.ask] !== 'yes';
export function nice(time) { const [h, m] = time.split(':').map(Number); return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); }
export function dayName(date, long) { const d = new Date(date + 'T12:00:00Z'); return d.toLocaleDateString('en-US', { weekday: long ? 'long' : 'short', month: long ? 'long' : 'short', day: 'numeric', timeZone: 'UTC' }); }
export const nextMonth = (now = new Date()) => { const d = new Date(now.getFullYear(), now.getMonth() + (now.getDate() > 7 ? 1 : 0), 1); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0'); };
export const shift = (ym, by) => { const [y, m] = ym.split('-').map(Number), d = new Date(Date.UTC(y, m - 1 + by, 1)); return d.toISOString().slice(0, 7); };

/* ---- the pack ---- */
const cell = s => { s = String(s == null ? '' : s); if (/^[=+\-@\t]/.test(s)) s = "'" + s; return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
export function csv(posts, pack, brand) { return '\ufeff' + [['Date', 'Time', 'Kind', 'Headline', 'Caption', 'Google text', 'Image', 'Ask the client first'], ...posts.map((p, i) => [p.date, nice(p.time), p.k, plain(p.h), caption(p, pack, brand), caption(p, pack, brand, 'google'), fileBase(p, i), waiting(p, brand) ? p.ask : ''])].map(r => r.map(cell).join(',')).join('\r\n') + '\r\n'; }
export const fileBase = (p, i) => String(i + 1).padStart(2, '0') + '_' + p.date + '_' + p.k;
const icsT = s => String(s).replace(/\\/g, '\\\\').replace(/\n/g, '\\n').replace(/([,;])/g, '\\$1'), fold = l => { const o = []; let s = '', n = 0; for (const ch of l) { const b = new TextEncoder().encode(ch).length; if (n + b > 73) { o.push(s); s = ' '; n = 1; } s += ch; n += b; } o.push(s); return o.join('\r\n'); };
export function ics(posts, pack, brand) { const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//social studio//EN', 'CALSCALE:GREGORIAN']; posts.forEach((p, i) => { const s = p.date.replace(/-/g, '') + 'T' + p.time.replace(':', '') + '00', [H, M] = p.time.split(':').map(Number), e = p.date.replace(/-/g, '') + 'T' + String(H).padStart(2, '0') + String(M).padStart(2, '0') + '00'; L.push('BEGIN:VEVENT', 'UID:' + hash((brand.id || '') + p.id + p.h) + '-' + p.date + '@social-studio', 'DTSTAMP:' + p.date.replace(/-/g, '') + 'T000000Z', 'DTSTART:' + s, 'DTEND:' + e, 'SUMMARY:' + icsT('Post for ' + (brand.name || 'client') + ': ' + plain(p.h)), 'DESCRIPTION:' + icsT(caption(p, pack, brand) + '\n\nImage: ' + fileBase(p, i)), 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:Time to post', 'TRIGGER:PT0M', 'END:VALARM', 'END:VEVENT'); }); L.push('END:VCALENDAR'); return L.map(fold).join('\r\n') + '\r\n'; }
export function clientMessage(posts, pack, brand, ym) {
  const [y, m] = ym.split('-').map(Number), q = questions(posts, brand).filter(x => x.a !== 'yes'), ph = posts.filter(p => p.shot), h = posts.filter(p => p.hol).map(p => p.holName);
  return [`Hi, here are your ${posts.length} posts for ${MONTHS[m - 1]} ${y}. Please look at them on your phone and tell me what to change.`, h.length ? `They cover ${h.join(', ')}, plus tips and what you offer.` : 'They mix tips, what you offer and a few questions for your neighbors.', q.length ? 'Before some of them go out I need a yes or no from you:\n' + q.map((x, i) => `${i + 1}. ${x.q}`).join('\n') : '', ph.length ? 'Real photos beat drawings. If you can, send me:\n' + ph.map(p => '- ' + p.shot).join('\n') : '', 'Nothing is posted until you say yes. Reply "OK" and I will schedule them.'].filter(Boolean).join('\n\n');
}
/* three finished posts for a shop he wants to win: only lines that need no answer from them */
export function sampler(posts, brand) { const ok = posts.filter(p => !p.ask && !p.hol && !p.shot), out = []; for (const k of ['service', 'tip', 'check', 'season', 'faq', 'engage']) { const p = ok.find(x => x.k === k && !out.includes(x)); if (p && out.length < 3) out.push(p); } return out; }
export const samplerMessage = brand => `Hi, I made three posts for ${brand.name || 'your shop'} so you can see what a month could look like. They are yours to keep and use, no charge.\n\nWant to see the rest of the month?`;
/* a zip with no library: images are already packed, so files are only stored */
const CRC = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[i] = c >>> 0; } return t; })();
export function crc32(b) { let c = ~0; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return ~c >>> 0; }
export function zip(files, when = new Date()) {
  const enc = new TextEncoder(), parts = [], cen = []; let off = 0; const dt = ((when.getFullYear() - 1980) << 9) | ((when.getMonth() + 1) << 5) | when.getDate(), tm = (when.getHours() << 11) | (when.getMinutes() << 5);
  for (const f of files) {
    const n = enc.encode(f.name), d = typeof f.data === 'string' ? enc.encode(f.data) : f.data, crc = crc32(d), h = new DataView(new ArrayBuffer(30)), c = new DataView(new ArrayBuffer(46));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(10, tm, true); h.setUint16(12, dt, true); h.setUint32(14, crc, true); h.setUint32(18, d.length, true); h.setUint32(22, d.length, true); h.setUint16(26, n.length, true);
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x800, true); c.setUint16(12, tm, true); c.setUint16(14, dt, true); c.setUint32(16, crc, true); c.setUint32(20, d.length, true); c.setUint32(24, d.length, true); c.setUint16(28, n.length, true); c.setUint32(42, off, true);
    parts.push(new Uint8Array(h.buffer), n, d); cen.push(new Uint8Array(c.buffer), n); off += 30 + n.length + d.length;
  }
  const cs = cen.reduce((a, b) => a + b.length, 0), e = new DataView(new ArrayBuffer(22)); e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, cs, true); e.setUint32(16, off, true); return [...parts, ...cen, new Uint8Array(e.buffer)];
}
