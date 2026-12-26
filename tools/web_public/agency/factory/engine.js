// THE MULTI-PAGE FACTORY in the browser: the same rules as agency/multisite.py, line for line (tests/test_w26_a_factory.py
// builds the same intakes with both and compares every byte). Change both together. Pure functions, nothing is fetched here.
let B = null, CACHE = new Map();
export const setBundle = (b) => { B = b; CACHE = new Map(); };
export const looks = () => B.looks;
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const DAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'], NAMES = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const LONG = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const p2 = (n) => String(n).padStart(2, '0');

// ---------- templates
export const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
function parse(src) {
  if (CACHE.has(src)) return CACHE.get(src);
  const root = [], stack = [[null, root]]; let pos = 0;
  for (const m of src.matchAll(/\{\{\{(\w+)\}\}\}|\{\{([#^/]?)([\w.]+)\}\}/g)) {
    const top = stack[stack.length - 1][1];
    if (m.index > pos) top.push(['t', src.slice(pos, m.index)]);
    pos = m.index + m[0].length;
    if (m[1]) top.push(['r', m[1]]);
    else if (m[2] === '#' || m[2] === '^') { const kids = []; top.push([m[2], m[3], kids]); stack.push([m[3], kids]); }
    else if (m[2] === '/') stack.pop();
    else top.push(['v', m[3]]);
  }
  root.push(['t', src.slice(pos)]);
  CACHE.set(src, root);
  return root;
}
const isObj = (o) => !!o && typeof o === 'object' && !Array.isArray(o);
const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const last = (a) => a[a.length - 1];
function find(ctx, key) {
  if (key === '.') return last(ctx);
  for (let i = ctx.length - 1; i >= 0; i--) if (isObj(ctx[i]) && has(ctx[i], key)) return ctx[i][key];
  return '';
}
function run(nodes, ctx) {
  let out = '';
  for (const n of nodes) {
    if (n[0] === 't') { out += n[1]; continue; }
    const v = find(ctx, n[1]), on = Array.isArray(v) ? v.length > 0 : !!v;
    if (n[0] === 'r' || n[0] === 'v') { const s = v === null || v === undefined || v === false ? '' : String(v); out += n[0] === 'r' ? s : esc(s); }
    else if (n[0] === '^') { if (!on) out += run(n[2], ctx); }
    else if (Array.isArray(v)) for (const x of v) out += run(n[2], [...ctx, x]);
    else if (on) out += run(n[2], [...ctx, v]);
  }
  return out;
}
const mustache = (src, view) => run(parse(src), [view]);

// ---------- small helpers
const txt = (v) => (typeof v === 'string' || typeof v === 'number' ? String(v).replace(/\s+/g, ' ').trim() : '');
const num = (x) => String(Math.floor(x * 100 + 0.5) / 100);
export const slugify = (s) => s.replace(/['\u2019]/g, '').normalize('NFKD').replace(/[^\x00-\x7f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 48).replace(/^-+|-+$/g, '') || 'site';
function phoneParts(raw) {
  let d = raw.replace(/[^0-9]/g, '');
  if (d.length === 11 && d[0] === '1') d = d.slice(1);
  return d.length === 10 ? [`(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}`, 'tel:+1' + d] : [raw, ''];
}
function clip(s, n) {
  s = txt(s);
  if (s.length <= n) return s;
  s = s.slice(0, n - 1);
  if (s.includes(' ')) s = s.slice(0, s.lastIndexOf(' '));
  return s.replace(/[ ,;:.\-]+$/, '') + '.';
}
const firstFit = (o, n) => o.find((x) => x.length <= n) ?? clip(last(o), n);
const joinAnd = (x) => (x.length === 1 ? x[0] : x.length ? x.slice(0, -1).join(', ') + ' and ' + last(x) : '');
function splitFirst(s) {
  for (const m of s.matchAll(/[.!?]\s+(?=[A-Z0-9"'])/g)) {
    const word = /(\S*)$/.exec(s.slice(0, m.index))[1];
    if (s[m.index] === '.' && /^(Dr|St|Mr|Mrs|Ms|Jr|Sr|No|[A-Z])$/.test(word)) continue;
    return [s.slice(0, m.index + 1), s.slice(m.index + m[0].length)];
  }
  return [s, ''];
}
function initials(name) {
  const skip = new Set(['the', 'and', 'of', 'a', 'an', 'llc', 'inc', 'co', 'dds', 'pc', 's']);
  return (name.replace(/['\u2019]/g, '').match(/[A-Za-z0-9]+/g) || []).filter((x) => !skip.has(x.toLowerCase())).slice(0, 2).map((x) => x[0]).join('').toUpperCase() || 'S';
}
const enc = (s) => encodeURIComponent(s);

// ---------- hours (agency/hours.py)
const HD = { mon: 'Mo', tue: 'Tu', wed: 'We', thu: 'Th', fri: 'Fr', sat: 'Sa', sun: 'Su' };
export function hoursText(raw) {
  let s = txt(raw).replace(/[\u2013\u2014]/g, '-');
  s = s.replace(/\b(mon|tue|wed|thu|fri|sat|sun)(?:day|sday|s|nesday|rsday|rs|r|urday)?s?\b\.?/gi, (m, a) => HD[a.toLowerCase()]);
  s = s.replace(/\b(every ?day|daily)\b/gi, 'Mo-Su').replace(/\bclosed\b/gi, 'off').replace(/\bnoon\b/gi, '12:00pm');
  s = s.replace(/\b(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m\b\.?/gi, (m, h, mm, ap) => p2((+h % 12) + (ap.toLowerCase() === 'p' ? 12 : 0)) + ':' + (mm || '00'));
  s = s.replace(/\s*(?:-|\bto\b|\buntil\b|\bthrough\b)\s*/gi, '-').replace(/\b(Mo|Tu|We|Th|Fr|Sa|Su)\s*:\s*/g, '$1 ').replace(/\s*(?:&|\band\b)\s*(?=(?:Mo|Tu|We|Th|Fr|Sa|Su)\b)/g, ',');
  return s;
}
function dayList(sel) {
  const out = [];
  for (let part of sel.split(',')) {
    part = part.trim();
    if (!part) continue;
    const m = /^(Mo|Tu|We|Th|Fr|Sa|Su)(?:-(Mo|Tu|We|Th|Fr|Sa|Su))?$/.exec(part);
    if (!m) return null;
    const a = DAYS.indexOf(m[1]), b = m[2] ? DAYS.indexOf(m[2]) : a;
    for (let i = a; ; i = (i + 1) % 7) { if (!out.includes(i)) out.push(i); if (i === b) break; }
  }
  return out;
}
function timeList(sel) {
  const out = [];
  for (const part of sel.split(',')) {
    const m = /^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$/.exec(part.trim());
    if (!m) return null;
    const [h1, m1, h2, m2] = m.slice(1).map(Number);
    if (h1 > 24 || h2 > 48 || m1 > 59 || m2 > 59) return null;
    const s = h1 * 60 + m1; let e = h2 * 60 + m2;
    if (e <= s) e += 1440;
    out.push([s, e]);
  }
  return out;
}
export function parseHours(raw) {
  raw = (raw || '').trim();
  const week = [[], [], [], [], [], [], []];
  if (!raw) return { ok: false, week };
  if (['24/7', 'Mo-Su 00:00-24:00', '00:00-24:00'].includes(raw)) return { ok: true, week: week.map(() => [[0, 1440]]) };
  const D = '(?:Mo|Tu|We|Th|Fr|Sa|Su)';
  const text = raw.replace(/"[^"]*"/g, '').replace(new RegExp(`([0-9fd])\\s*,\\s*(?=(?:${D}|PH)\\b)`, 'g'), '$1; ');
  let ok = true, any = false;
  for (let rule of text.split(/\s*(?:;|\|\|)\s*/)) {
    rule = rule.trim();
    if (!rule || /^(PH|SH)\b/.test(rule)) continue;
    const m = new RegExp(`^((?:${D}(?:\\s*-\\s*${D})?\\s*,?\\s*)+)(.*)$`).exec(rule);
    const days = m ? dayList(m[1].replace(/\s+/g, '').replace(/,+$/, '')) : [0, 1, 2, 3, 4, 5, 6];
    const rest = m ? m[2].trim().replace(/^,?\s*PH\s*/, '') : rule;
    if (!days) { ok = false; continue; }
    const off = ['off', 'closed'].includes(rest.toLowerCase()), times = off ? [] : timeList(rest);
    if (!times) { ok = false; continue; }
    for (const d of days) week[d] = times.map((t) => [...t]);
    any = true;
  }
  return { ok: ok && any, week };
}
function clock(m) {
  if (m === 0 || m === 1440) return 'midnight';
  m %= 1440;
  if (m === 720) return 'noon';
  const h = Math.floor(m / 60), mm = m % 60;
  return `${h % 12 || 12}${mm ? ':' + p2(mm) : ''} ${h < 12 ? 'AM' : 'PM'}`;
}
const span = ([s, e]) => (s === 0 && e >= 1440 ? 'Open 24 hours' : `${clock(s)} - ${clock(e)}`);
function short(m) { m %= 1440; const h = Math.floor(m / 60), mm = m % 60; return `${h % 12 || 12}${mm ? ':' + p2(mm) : ''}${h < 12 ? 'am' : 'pm'}`; }

// ---------- colour
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const hex = (c) => '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('');
const lum = (h) => { const [r, g, b] = rgb(h).map((v) => v / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export function contrast(a, b) { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return Math.round(((x + 0.05) / (y + 0.05)) * 100) / 100; }
function toward(h, target, min, against) {
  const a = rgb(h), b = rgb(target);
  for (let k = 0; k <= 20; k++) { const c = hex(a.map((x, i) => Math.floor(x + ((b[i] - x) * k) / 20 + 0.5))); if (against.every((g) => contrast(c, g) >= min)) return c; }
  return target;
}
function brandPalette(p, color) {
  const ink = (c) => (contrast('#ffffff', c) >= 4.5 ? '#ffffff' : '#000000');
  p = { ...p };
  p.accent = toward(color, p.ink, 3, [p.bg, p.surface]); p.accent_ink = ink(p.accent);
  p.accent_text = toward(color, p.ink, 4.5, [p.bg, p.surface]);
  const rgb = [1, 3, 5].map((i) => parseInt(p.hero_bg.slice(i, i + 2), 16)), loud = Math.max(...rgb) - Math.min(...rgb) > 90 && contrast(color, p.hero_bg) < 3;
  p.hero_accent = loud ? p.hero_ink : toward(color, p.hero_ink, 3, [p.hero_bg]); p.hero_accent_ink = ink(p.hero_accent);
  return p;
}
function brandOf(id, color, name) {
  const lk = B.looks[id], p = color ? brandPalette(lk[lk.native], color) : lk[lk.native];
  return { accent: p.accent, ink: p.ink, paper: p.bg, mark: initials(name), on_accent: p.accent_ink, surface: p.surface, muted: p.muted, hero: p.hero_bg, look: id };
}

// ---------- intake -> facts
export function tradeKey(raw) {
  const t = raw.toLowerCase().replace(/[^a-z]+/g, ' ').trim(), T = B.trades, under = t.split(' ').join('_');
  if (!t) return 'default';
  if (has(T, under)) return under;
  for (const [k, v] of Object.entries(T)) if (t === v.label.toLowerCase() || v.alias.includes(t)) return k;
  let best = 'default', size = 0;
  for (const [k, v] of Object.entries(T)) for (const a of [...v.alias, ...(k === 'default' ? [] : [k.split('_').join(' ')])]) if (a.length > size && new RegExp('\\b' + a + '\\b').test(t)) { best = k; size = a.length; }
  return best;
}
function rows(list, keys) {
  const out = [];
  for (let r of Array.isArray(list) ? list : []) {
    if (!isObj(r) && !Array.isArray(r)) r = [r];
    const d = {};
    keys.forEach((k, i) => { d[k] = txt(Array.isArray(r) ? r[i] : r[k]); });
    if (d[keys[0]]) out.push(d);
  }
  return out;
}
export function siteFromIntake(x, lookId = '', photos = [], logo = '') {
  const name = txt(x.name);
  if (!name) throw new Error('the intake has no business name');
  const tin = txt(x.trade || x.type || x.industry), key = tradeKey(tin), tr = B.trades[key];
  const label = key === 'default' && tin ? tin[0].toUpperCase() + tin.slice(1) : tr.label;
  const lk = lookId || txt(x.look) || tr.look;
  if (!has(B.looks, lk)) throw new Error(`unknown look '${lk}'`);
  const [phone, tel] = phoneParts(txt(x.phone));
  const raw = txt(x.hours);
  let h = parseHours(raw);
  if (raw && !h.ok) h = parseHours(hoursText(raw));
  const services = [], seen = new Set(['index', '']);
  for (const s of rows(x.services, ['title', 'line', 'details', 'price'])) {
    const base = slugify(s.title); let id = base, n = 2;
    while (seen.has(id)) id = `${base}-${n++}`;
    seen.add(id); services.push({ ...s, id });
  }
  const areas = [];
  for (let a of Array.isArray(x.areas) ? x.areas : String(x.areas || '').split(/[,;\n]/)) { a = txt(a); if (a && !areas.some((z) => z.toLowerCase() === a.toLowerCase())) areas.push(a); }
  const soc = isObj(x.social) ? x.social : {}, social = [], https = (v) => (/^https:\/\/\S+$/.test(txt(v)) ? txt(v) : '');
  for (const [k, t] of [['google', 'Google'], ['facebook', 'Facebook'], ['instagram', 'Instagram'], ['tiktok', 'TikTok'], ['youtube', 'YouTube'], ['nextdoor', 'Nextdoor']]) { const url = https(soc[k] || x[k]); if (url) social.push({ t, url }); }
  let color = txt((isObj(x.colors) && x.colors.accent) || x.brand_color).toLowerCase();
  color = /^#[0-9a-f]{6}$/.test(color) ? color : '';
  const dom = txt(x.domain || x.website).toLowerCase().replace(/^https?:\/\//, '').replace(/^\/+|\/+$/g, ''), state = txt(x.state), email = txt(x.email);
  return { v: 2, kind: 'multi', sample: !!x.sample, slug: slugify(name), look: lk, name, trade: key, label, phone, tel, email: /^\S+@\S+\.\S+$/.test(email) ? email : '',
    street: x.hide_address ? '' : txt(x.address), town: txt(x.town || x.city), state, zip: txt(x.zip), domain: /^[a-z0-9.-]+\.[a-z]{2,}$/.test(dom) ? dom : '',
    tz: txt(x.tz) || B.tz[state.toUpperCase()] || '', hours: { raw, ok: h.ok, week: h.week }, headline: txt(x.headline), tagline: txt(x.tagline),
    about: String(x.about || '').split(/\n+/).map(txt).filter(Boolean), services, areas, reviews: rows(x.reviews, ['text', 'name', 'source']).filter((r) => r.name), faq: rows(x.faq, ['q', 'a']),
    team: rows(x.team, ['name', 'role', 'line']), licence: txt(x.license || x.licence), founded: txt(x.founded), booking: https(x.booking_url), review_url: https(x.review_url), social,
    form: txt(x.form) || 'netlify', brand_color: color, brand: brandOf(lk, color, name), package: txt(x.package), photos, logo };
}
export function todo(s) {
  const missing = [
    [s.tel, 'a phone number'], [s.email, 'an email address (the form needs one to arrive at)'], [s.services.length, 'the services (at least three)'], [s.about.length, 'two or three sentences about the business'],
    [s.hours.ok, 'opening hours we can read, like: Mon-Fri 8am-5pm; Sat 9am-12pm'], [s.town && s.state, 'town and state'], [s.domain, 'the web address'],
    [s.photos.length, 'photos (three to six of their own work)'], [s.logo, 'a logo file']].filter((r) => !r[0]).map((r) => r[1]);
  for (const sv of s.services) if (!sv.line) missing.push(`one line about: ${sv.title}`);
  const n = s.services.filter((sv) => !sv.details).length;
  if (n) missing.push(`a longer text for ${n} of ${s.services.length} services (each one with a text gets its own page)`);
  const read = ['Every page once, on a phone: names, prices, towns, hours.', 'The tips: general advice for the trade, not promises. Remove any the client does not like.',
    'Privacy, terms and accessibility pages: plain starting texts. The client is responsible for them; a lawyer can check them.'];
  if (s.reviews.length) read.push('Every review: real, word for word, and the customer is fine with it.');
  if (s.photos.some((p) => !p.own_alt)) read.push('Photo descriptions: write what is in each picture (for blind visitors and for search).');
  return { missing, read };
}

// ---------- facts -> view
const RING = [[79, 21], [21, 79], [21, 21], [79, 79], [50, 8], [50, 92], [86, 50], [14, 50]];
function heroObject(s) {
  let o = B.looks[s.look].object;
  if (['dial', 'week', 'track'].includes(o) && !s.hours.ok) o = 'index';
  if (o === 'rings' && s.areas.length < 2) o = 'index';
  if (['ticket', 'menu', 'index'].includes(o) && s.services.length < 2) o = 'sign';
  return o;
}
function hoursView(s) {
  const { week, ok, raw } = s.hours, ask = "Ask us for today's hours.";
  if (!ok) return { has_hours: false, hours_fallback: raw ? `Listed as: ${raw}` : ask };
  const out = [];
  for (let i = 0; i < 7;) {
    let j = i;
    while (j + 1 < 7 && JSON.stringify(week[j + 1]) === JSON.stringify(week[i])) j++;
    out.push({ d: i === j ? NAMES[i] : `${NAMES[i]} - ${NAMES[j]}`, h: week[i].length ? week[i].map(span).join(', ') : 'Closed', days: Array.from({ length: j - i + 1 }, (_, k) => i + k).join(','), n: j - i + 1, at: i });
    i = j + 1;
  }
  const opened = out.filter((r) => r.h !== 'Closed');
  const v = { has_hours: opened.length > 0, hours_rows: out, hours_summary: opened.map((r) => `${r.d} ${r.h}`), hours_fallback: ask };
  if (!opened.length) return v;
  v.hours_first = `${opened[0].d} ${opened[0].h}`;
  let main = opened[0];
  for (const r of opened) if (r.n > main.n) main = r;
  const iv = week[main.at], cuts = [], parts = [], end = last(iv)[1];
  for (const [a, b] of iv) cuts.push(...(b <= 1440 ? [[a, b]] : [[a, 1440], [0, b - 1440]]));
  cuts.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  let at = 0;
  for (const [a, b] of cuts) { if (a > at) parts.push(`var(--face) ${num(at / 4)}deg ${num(a / 4)}deg`); parts.push(`var(--accent) ${num(a / 4)}deg ${num(b / 4)}deg`); at = Math.max(at, b); }
  if (at < 1440) parts.push(`var(--face) ${num(at / 4)}deg 360deg`);
  const full = iv[0][0] === 0 && end >= 1440;
  Object.assign(v, { dial_css: `conic-gradient(${parts.join(',')})`, dial_days: main.d, dial_open: full ? 'Open' : clock(iv[0][0]), dial_close: full ? '24 hours' : `to ${clock(end)}`, dial_label: `${main.d}: ${main.h}` });
  const used = week.filter((d) => d.length), lo = Math.min(...used.map((d) => d[0][0])) - 60, hi = Math.max(...used.map((d) => last(d)[1])) + 60;
  v.week7 = week.map((d, i) => {
    if (!d.length) return { i, d: NAMES[i], top: '0', len: '0', h: 'Closed', long: 'Closed' };
    const a = d[0][0], b = last(d)[1];
    return { i, d: NAMES[i], top: num((100 * (a - lo)) / (hi - lo)), len: num((100 * (b - a)) / (hi - lo)), h: `${short(a)} ${short(b)}`, long: `${short(a)} to ${short(b)}` };
  });
  return v;
}
function nameWords(name) {
  let out = [], buf = '';
  for (const w of name.split(' ')) { if (/^(llc|inc\.?|co\.?)$/i.test(w)) continue; buf = `${buf} ${w}`.trim(); if (buf.length >= 4) { out.push(buf); buf = ''; } }
  if (buf) out = out.length ? [...out.slice(0, -1), last(out) + ' ' + buf] : [buf];
  if (out.length > 4) out = [...out.slice(0, 3), out.slice(3).join(' ')];
  return out.map((t) => { let n = 0; for (const c of t.toUpperCase()) n += B.caps[c] ?? 0.5; return { t, n: num(Math.max(1.6, n)) }; });
}
function baseView(s, o) {
  const tr = B.trades[s.trade], kd = B.kinds[tr.kind], kind = tr.kind;
  const town = s.town && s.state ? `${s.town}, ${s.state}` : s.town || s.state;
  const [first, rest] = s.about.length ? splitFirst(s.about[0]) : ['', ''];
  const lead = s.headline && s.tagline ? s.tagline : first;
  const addr = s.street ? [s.street, s.town, [s.state, s.zip].filter(Boolean).join(' ')].filter(Boolean).join(', ') : '';
  const q = enc(`${s.name}, ${addr || town}`), phone = s.tel ? s.phone : '';
  const svcs = s.services.map((sv) => { const own = sv.details ? `service-${sv.id}.html` : ''; return { ...sv, own, href: own || `services.html#${sv.id}` }; });
  const by = 'Come by, or call ahead.';
  const v = { look: s.look, mode: B.looks[s.look].native, name: s.name, label: s.label, town: s.town, town_state: town, initials: initials(s.name), kicker: town ? `${s.label} in ${town}` : s.label,
    headline: s.headline || s.tagline || (s.town ? `${s.label} in ${s.town}` : s.name), lead, about: lead === first ? [...(rest ? [rest] : []), ...s.about.slice(1)].join(' ') : s.about.join(' '),
    about_paras: s.about, about_more: s.about.length > 1 || s.team.length > 0, phone, tel: s.tel, email: s.email, address_line: addr, google: 'https://www.google.com/maps/search/?api=1&query=' + q, apple: 'https://maps.apple.com/?q=' + q,
    licence: s.licence, social: s.social, booking: s.booking, review_url: s.review_url, cta: s.booking ? 'Book online' : kd.cta, cta_href: s.booking || 'contact.html', form_title: kd.form, form_need: kd.need, form_hint: kd.msg,
    services_title: s.trade === 'law' ? 'Practice areas' : kd.services, services: svcs, services6: svcs.slice(0, 6),
    cta_line: { trade: 'Tell us what needs doing.', care: 'Find a time that suits you.', food: by, shop: by, office: 'Start with a short talk.', club: 'Come and see it for yourself.' }[kind],
    tips_title: kd.tips, tips: tr.tips.map(([t, l]) => ({ t, l })), has_tips: tr.tips.length > 0 && !o.no_tips, where_title: kind === 'trade' && s.areas.length ? 'Where we work' : 'Find us', has_areas: s.areas.length > 0, areas_line: joinAnd(s.areas),
    areas: s.areas.map((t) => ({ t, base: t.toLowerCase() === s.town.toLowerCase() })), reviews: s.reviews, has_reviews: s.reviews.length > 0, team: s.team, has_team: s.team.length > 0, photos: s.photos, has_photos: s.photos.length > 0, photos3: s.photos.slice(0, 3), photos_n: Math.min(4, s.photos.length),
    logo: s.logo, year: o.today.slice(0, 4), made: `${MONTHS[+o.today.slice(5, 7) - 1]} ${+o.today.slice(8, 10)}, ${o.today.slice(0, 4)}`, credit: o.credit || '', credit_url: o.credit_url || '', theme_script: B.theme_script, ...hoursView(s) };
  for (const k of ['phone', 'menu', 'directions', 'arrow', 'moon']) v['i_' + k] = `<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${B.icons[k]}</svg>`;
  v.object = heroObject(s);
  v.ring_towns = s.areas.filter((a) => a.toLowerCase() !== s.town.toLowerCase()).slice(0, 8).map((t, i) => ({ t, x: RING[i][0], y: RING[i][1] }));
  v.name_words = nameWords(s.name);
  const d = phone.replace(/[^0-9]/g, '');
  Object.assign(v, { plate_top: town || s.label, plate_main: d ? `${d.slice(0, 3)} ${d.slice(3, 6)} ${d.slice(6)}` : v.initials, plate_low: s.name });
  const kv = (list) => list.filter((r) => r[1]).map(([k, z]) => ({ k, v: z }));
  v.plate_facts = kv([['Name', s.name], ['Trade', s.label], ['Base', town], ['Phone', phone], ['License', s.licence]]).slice(0, 4);
  v.blocks = [...(s.town ? [{ small: 'In', t: s.town }] : []), ...s.services.slice(0, 3).map((sv) => ({ small: '', t: sv.title })), ...(v.hours_rows || []).filter((r) => r.h !== 'Closed').slice(0, 1).map((r) => ({ small: r.d, t: r.h })), ...(phone ? [{ small: 'Call', t: phone }] : [])].slice(0, 6).map((b, i) => ({ ...b, n: i + 1 }));
  v.facts = kv([['Based in', town], ['Works in', kind === 'trade' ? v.areas_line : ''], ['Since', s.founded], ['License', s.licence], ['Address', addr], ['Phone', phone]]);
  const faq = s.faq.filter((f) => f.a).map((f) => ({ q: f.q, a: f.a }));
  if (s.areas.length && kind === 'trade') faq.push({ q: 'Which towns do you work in?', a: v.areas_line + '.' });
  if (s.services.length) faq.push({ q: `What does ${s.name} do?`, a: joinAnd(s.services.map((x) => x.title)) + '.' });
  if (v.has_hours) faq.push({ q: 'When are you open?', a: v.hours_summary.join('; ') + '.' });
  const ways = [...(phone ? [`call ${phone}`] : []), ...(s.email ? [`write to ${s.email}`] : []), ...(s.form !== 'none' ? ['use the form on this page'] : [])];
  if (ways.length) { const w = ways.length > 1 ? ways.slice(0, -1).join(', ') + ' or ' + last(ways) : ways[0]; faq.push({ q: 'How do I reach you?', a: w[0].toUpperCase() + w.slice(1) + '.' }); }
  v.faq = faq;
  return v;
}

// ---------- view -> files
const js = (d) => JSON.stringify(d).replace(/</g, '\\u003c');
const cities = (s) => s.areas.map((name) => ({ '@type': 'City', name }));
function ldBusiness(s, v, url) {
  const d = { '@context': 'https://schema.org', '@type': B.trades[s.trade].schema, name: s.name };
  if (url) { d['@id'] = url + '/#business'; d.url = url + '/'; }
  if (s.tel) d.telephone = s.tel.slice(4);
  if (s.email) d.email = s.email;
  if (s.town) d.address = Object.fromEntries(Object.entries({ '@type': 'PostalAddress', streetAddress: s.street, addressLocality: s.town, addressRegion: s.state, postalCode: s.zip, addressCountry: 'US' }).filter((e) => e[1]));
  if (s.areas.length) d.areaServed = cities(s);
  if (s.hours.ok) {
    const hm = (m) => `${p2(Math.floor(m / 60))}:${p2(m % 60)}`;
    const spec = s.hours.week.flatMap((ts, i) => ts.map(([a, b]) => ({ '@type': 'OpeningHoursSpecification', dayOfWeek: LONG[i], opens: hm(a), closes: hm(b >= 1440 ? 1439 : b) })));
    if (spec.length) d.openingHoursSpecification = spec;
  }
  if (s.services.length) d.makesOffer = s.services.map((x) => ({ '@type': 'Offer', itemOffered: { '@type': 'Service', name: x.title, ...(x.line ? { description: x.line } : {}) } }));
  if (url && s.photos.length) d.image = s.photos.map((p) => url + '/' + p.src);
  if (s.social.length) d.sameAs = s.social.map((x) => x.url);
  return d;
}
export function cssFor(s) {
  const lk = B.looks[s.look];
  const out = lk.fonts.map(([fam, file, w]) => `@font-face{font-family:'${fam}';src:url(fonts/${file}.woff2) format('woff2');font-weight:${w};font-display:swap}`);
  for (const m of [lk.native, lk.native === 'light' ? 'dark' : 'light']) {
    const p = s.brand_color ? brandPalette(lk[m], s.brand_color) : lk[m];
    out.push(`${m === lk.native ? ':root,' : ''}[data-theme=${m}]{color-scheme:${m};${Object.entries(p).map(([k, c]) => `--${k.split('_').join('-')}:${c}`).join(';')}}`);
  }
  out.push(`:root{--display:${lk.display};--body:${lk.body};--radius:${lk.radius}}`);
  return (out.join('\n') + '\n' + B.css.base + '\n' + B.css[s.look]).replace(/\/\*[\s\S]*?\*\//g, '').replace(/\s*\n\s*/g, '\n').trim() + '\n';
}
function legalPages(s) {
  const n = s.name, o = s.form;
  const host = { netlify: 'The form is delivered to us by the company that hosts this website.', mailto: 'The form opens your own email app. Nothing is stored on this website.' }[o] ?? (o.startsWith('formspree:') ? 'The form is delivered to us by an outside form service.' : '');
  const h = (t, ...p) => ({ h: t, p });
  const priv = [h('What we collect', o !== 'none' ? 'Only what you send us: your name, phone number, email address and message.' : 'This website has no form. If you call or write, we see what you tell us.', ...(host ? [host] : [])),
    h('What we use it for', 'To answer you and to do the work you ask for. We do not sell your details.'),
    h('Cookies and tracking', 'This website sets no cookies and has no ads or visitor tracking. If you switch between light and dark, that choice is saved on your own device only.', 'Like every website, the hosting company may keep short technical logs, such as an IP address, for security.'),
    h('Links to other sites', 'The map and other outside links take you to other companies. Their own privacy rules apply there.'),
    h('Your choices', 'Ask us what we hold about you, or ask us to delete it. This form is not meant for children under 13.')];
  const terms = [h('What this website is', `General information about ${n}. It is not an offer or a contract. Prices, hours and services can change.`), h('Prices and work', `Any work is agreed directly between you and ${n}.`),
    h('Tips on this website', 'The tips are general. Your situation can be different, so ask before you act on them. In an emergency call 911.'), h('Content', `The words, logo and pictures belong to ${n} or are used with permission.`)];
  if (s.trade === 'law') terms.push(h('No legal advice', 'Nothing here is legal advice. Sending a message does not make you a client.'));
  if (['dentist', 'chiropractor', 'physio', 'med_spa', 'massage', 'vet'].includes(s.trade)) terms.push(h('No medical advice', 'Nothing here is medical advice. Please do not send health details by form.'));
  const acc = [h('Our aim', 'Everyone should be able to use this website, including with a screen reader or only a keyboard. We build toward the WCAG 2.1 AA guidelines.'),
    h('What is in place', 'Readable text contrast, buttons large enough to tap, labels on every form field, a visible keyboard focus, and less motion if your device asks for it.'),
    h('Something does not work?', 'Tell us which page and what happened. We will help you directly and work on a fix.')];
  return [['privacy', 'Privacy', `How ${n} handles what you send through this website.`, priv], ['terms', 'Terms of use', `The short rules for using the ${n} website.`, terms], ['accessibility', 'Accessibility', `How ${n} keeps this website usable for everyone.`, acc]];
}
export function render(s, mode, opts) {
  const v = baseView(s, opts), T = B.tpl, lk = B.looks[s.look], form = s.form, n = s.name, demo = mode === 'demo';
  const url = (opts.url || (s.domain && !demo ? 'https://' + s.domain : '')).replace(/\/+$/, '');
  let attrs = { netlify: 'action="thanks.html" data-netlify="true" netlify-honeypot="company"', mailto: `action="mailto:${esc(s.email)}" enctype="text/plain" data-mailto="${esc(s.email)}"` }[form] ?? '';
  if (form.startsWith('formspree:')) attrs = `action="https://formspree.io/f/${form.slice(10).replace(/[^A-Za-z0-9]/g, '')}"`;
  if (form === 'mailto' && !s.email) attrs = '';
  Object.assign(v, { form_attrs: attrs + (demo ? ' data-preview="1"' : ''), has_form: !!attrs, photos_home: v.has_photos, photos_about: v.has_photos, root: '', robots: demo ? 'noindex, nofollow' : 'index, follow', theme_color: lk[lk.native].bg, font0: lk.fonts[0][1],
    demo: !demo ? '' : s.sample ? '<b>Sample site.</b> A made-up business, to show the design.' : `<b>Preview</b> for ${esc(n)}. Not the official site yet.`,
    og_image: url && !demo && s.photos.length ? url + '/' + s.photos[0].src : '', site_data: js({ tz: s.tz, week: s.hours.ok ? s.hours.week : null }) });
  const fifth = s.reviews.length ? 'reviews' : s.areas.length > 1 ? 'areas' : '';
  const nav = [['services', 'Services'], ...(fifth ? [[fifth, fifth === 'reviews' ? 'Reviews' : 'Areas']] : []), ['about', 'About'], ['contact', 'Contact']];
  v.object_html = mustache(T['hero_' + v.object], v).trim();
  const where = mustache(T.where, v).trim(), cta = mustache(T.cta, v).trim(), revs = s.reviews.length ? mustache(T.reviews, v).trim() : '';
  const biz = { json: js(ldBusiness(s, v, url)) }, town = v.town_state, files = {}, listed = [];
  const tidy = (t) => t.replace(/\n\s*\n+/g, '\n');
  const page = (name, tpl, title, description, { h1 = '', sub = '', crumb = null, extra = {}, index = true, body = '' } = {}) => {
    const w = { ...v, page: body || name, title, description, h1, sub, crumb: crumb ? crumb[0] : '', crumb_href: crumb ? crumb[1] : '', where_html: where, cta_html: cta, reviews_html: revs, ...extra };
    w.canonical = url && !demo && index ? url + '/' + (name === 'index' ? '' : name + '.html') : '';
    if (!index) w.robots = 'noindex';
    w.head_html = mustache(T.head, w).trim();
    w.ld = [biz, ...(extra.ld2 ? [{ json: js(extra.ld2) }] : [])];
    if (crumb && url) w.ld.push({ json: js({ '@context': 'https://schema.org', '@type': 'BreadcrumbList', name: 'Breadcrumb', itemListElement: [{ '@type': 'ListItem', position: 1, name: crumb[0], item: url + '/' + (crumb[1] === 'index.html' ? '' : crumb[1]) }, { '@type': 'ListItem', position: 2, name: h1 }] }) });
    w.nav = nav.map(([a, t]) => ({ href: a + '.html', t, here: a === name || (a === 'services' && name.startsWith('service-')) }));
    w.main = tidy(mustache(T[tpl], w)).trim();
    files[name + '.html'] = tidy(mustache(T.page, w));
    if (index) listed.push(name);
  };
  const names = s.services.map((x) => x.title), call = v.phone ? ` Call ${v.phone}.` : '', what = town ? `${s.label} in ${town}` : s.label, inTown = town ? ' in ' + town : '', home = ['Home', 'index.html'];
  const need = (t) => 'contact.html?need=' + enc(t);
  page('index', 'home', firstFit([`${what} | ${n}`, `${s.label} in ${s.town} | ${n}`, `${n} | ${s.label}`, n], 62), clip(`${n}: ${what}. ` + (names.length ? joinAnd(names.slice(0, 3)) + '.' : '') + call + (v.lead ? ' ' + v.lead : ''), 158));
  page('services', 'services', firstFit([`${v.services_title} | ${n}`, `Services | ${n}`, n], 62), clip(`What ${n} does${inTown}: ${joinAnd(names).toLowerCase()}.${call} See each service and ask about it online.`, 158),
    { h1: v.services_title, sub: v.kicker, crumb: home, extra: { services: v.services.map((x) => ({ ...x, href: x.own || need(x.title), go: x.own ? 'Read more' : 'Ask about this' })) } });
  for (const x of v.services) if (x.own) page(x.own.slice(0, -5), 'service', firstFit([town ? `${x.title} in ${town} | ${n}` : `${x.title} | ${n}`, `${x.title} | ${n}`, x.title], 62), clip(`${x.title} from ${n}${inTown}. ${x.line || x.details}${call}`, 158),
    { h1: x.title, sub: x.line, crumb: [v.services_title, 'services.html'], extra: { service_title: x.title, price: x.price, paras: [x.details], need_href: s.booking || need(x.title), others: v.services.filter((o) => o.id !== x.id).slice(0, 4), has_others: v.services.length > 1,
      ld2: { '@context': 'https://schema.org', '@type': 'Service', name: x.title, description: x.details, provider: { '@type': B.trades[s.trade].schema, name: n }, ...(s.areas.length ? { areaServed: cities(s) } : {}) } } });
  if (fifth === 'areas') page('areas', 'areas', firstFit([s.town ? `Towns we serve around ${s.town} | ${n}` : `Towns we serve | ${n}`, `Towns we serve | ${n}`, n], 62), clip(`${n} works in ${v.areas_line}.${call} Not on the list? Ask, it takes a minute.`, 158), { h1: 'Towns we serve', sub: v.kicker, crumb: home });
  if (fifth === 'reviews') page('reviews', 'reviews_page', firstFit([`Reviews | ${n}`, n], 62), clip(`What customers wrote about ${n}${inTown}, word for word, with their names.${call}`, 158), { h1: `Reviews of ${n}`, sub: 'Word for word, from customers.', crumb: home });
  page('about', 'about', firstFit([`About ${n} | ${what}`, `About ${n}`, n], 62), clip(`About ${n}, ${what[0].toLowerCase() + what.slice(1)}. ${s.about.join(' ')}${call}`, 158), { h1: `About ${n}`, sub: v.kicker, crumb: home });
  const sub = [v.phone ? 'Call' : '', attrs ? 'send a message' : ''].filter(Boolean).join(' or ');
  page('contact', 'contact', firstFit([town ? `Contact ${n} | ${town}` : `Contact ${n}`, `Contact ${n}`, n], 62), clip(`Contact ${n}${inTown}: phone, email, opening hours, address and a short form.${call}`, 158), { h1: 'Contact', sub: sub ? sub[0].toUpperCase() + sub.slice(1).toLowerCase() + '.' : '', crumb: home,
    extra: v.faq.length ? { ld2: { '@context': 'https://schema.org', '@type': 'FAQPage', name: `Quick answers from ${n}`, mainEntity: v.faq.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })) } } : {} });
  for (const [key, h1, sb, legal] of legalPages(s)) page(key, 'legal', firstFit([`${h1} | ${n}`, h1], 62), clip(sb, 158), { h1, sub: sb, crumb: home, extra: { legal }, body: 'legal' });
  page('thanks', 'simple', firstFit([`Thank you | ${n}`, 'Thank you'], 62), `Your message to ${n} was sent.`, { h1: 'Thank you', sub: `Your message is on its way to ${n}.` + (v.phone ? ` In a hurry? Call ${v.phone}.` : ''), index: false, body: 'simple' });
  page('404', 'simple', firstFit([`Page not found | ${n}`, 'Page not found'], 62), 'This page does not exist.', { h1: 'Page not found', sub: 'The address may have changed. The home page has everything.', index: false, body: 'simple', extra: { root: demo ? '' : '/' } });
  if (!demo) files['404.html'] = files['404.html'].replace(/href="((?:contact|index|services)\.html)/g, 'href="/$1');
  files['site.css'] = cssFor(s);
  files['site.js'] = B.js;
  const pal = s.brand_color ? brandPalette(lk[lk.native], s.brand_color) : lk[lk.native];
  files['favicon.svg'] = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="${pal.accent}"/><text x="32" y="42" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" font-size="27" font-weight="700" fill="${pal.accent_ink}">${esc(v.initials)}</text></svg>\n`;
  files['robots.txt'] = demo ? 'User-agent: *\nDisallow: /\n' : 'User-agent: *\nAllow: /\n' + (url ? `Sitemap: ${url}/sitemap.xml\n` : '');
  files._headers = '/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  X-Frame-Options: SAMEORIGIN\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n'
    + `  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' '${B.theme_hash}'; form-action 'self'${form.startsWith('formspree:') ? ' https://formspree.io' : ''}${form === 'mailto' ? ' mailto:' : ''}; `
    + "frame-ancestors 'self'; base-uri 'self'\n/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n/img/*\n  Cache-Control: public, max-age=604800\n";
  if (!demo && url) files['sitemap.xml'] = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + listed.map((x) => `  <url><loc>${esc(url)}/${x === 'index' ? '' : x + '.html'}</loc><lastmod>${opts.today}</lastmod></url>\n`).join('') + '</urlset>\n';
  return files;
}
export const fontsOf = (s) => B.looks[s.look].fonts.map((f) => f[1]);
export function todoText(s, td) {
  return `${s.name}: before this website goes live\n\nAsk the client for\n` + (td.missing.map((t) => `[ ] ${t}\n`).join('') || 'Nothing is missing.\n') + '\nThe client reads and says yes to\n' + td.read.map((t) => `[ ] ${t}\n`).join('')
    + '\nLast steps\n[ ] Build again with --final, put the site folder online, send yourself one test message through the form.\n[ ] Open the site on a phone and tap the phone number and the map.\n';
}

// ---------- zip (stored, no compression library needed; every host takes it)
const CRC = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[i] = c >>> 0; } return t; })();
export function zipBytes(files) {
  const te = new TextEncoder(), parts = [], central = []; let off = 0;
  const u = (n, b) => Array.from({ length: b }, (_, i) => (n >>> (8 * i)) & 255);
  for (const [name, body] of Object.entries(files).sort((a, b) => (a[0] < b[0] ? -1 : 1))) {
    const data = typeof body === 'string' ? te.encode(body) : body, nm = te.encode(name);
    let c = 0xffffffff;
    for (const x of data) c = CRC[(c ^ x) & 255] ^ (c >>> 8);
    c = (c ^ 0xffffffff) >>> 0;
    const head = [...u(20, 2), ...u(0x0800, 2), ...u(0, 2), ...u(0, 2), ...u(0x5c21, 2), ...u(c, 4), ...u(data.length, 4), ...u(data.length, 4), ...u(nm.length, 2), ...u(0, 2)];
    parts.push(new Uint8Array([...u(0x04034b50, 4), ...head]), nm, data);
    central.push([new Uint8Array([...u(0x02014b50, 4), ...u(20, 2), ...head, ...u(0, 2), ...u(0, 2), ...u(0, 2), ...u(0, 4), ...u(off, 4)]), nm]);
    off += 30 + nm.length + data.length;
  }
  const flat = central.flat(), size = flat.reduce((a, x) => a + x.length, 0);
  const all = [...parts, ...flat, new Uint8Array([...u(0x06054b50, 4), ...u(0, 4), ...u(central.length, 2), ...u(central.length, 2), ...u(size, 4), ...u(off, 4), 0, 0])];
  const out = new Uint8Array(all.reduce((a, x) => a + x.length, 0)); let at = 0;
  for (const x of all) { out.set(x, at); at += x.length; }
  return out;
}
