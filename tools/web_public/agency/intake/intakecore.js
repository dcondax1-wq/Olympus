// THE INTAKE FILE: one shape for every tool that makes something for a client (tests/fixtures/w26_made_up_client.json).
// Pure functions, no page, no network: used by the intake form, the client desk and node (tests/test_w26_a-portal.mjs).
// The keys in KEYS are never renamed; tools/client_deliver.py reads the same ones. Extra fields are optional (EXTRA).

export const KEYS = ['name', 'trade', 'phone', 'email', 'address', 'town', 'state', 'zip', 'domain', 'hours', 'tagline', 'about', 'services', 'areas', 'package', 'goals', 'logo', 'photos'];
export const EXTRA = { code: 'reference from the link', needdomain: 'no web address yet', contact: 'the person we talk to', owner_name: 'the same person, the name other tools read', google_url: 'their Google page', google_review_url: 'the link that opens a new Google review', facebook: 'page', instagram: 'page', brand_color: '#rrggbb', pay: 'none = nothing upfront, the monthly plan (the word the proposal tool reads)', proof: 'licenses or awards to check before they go on the site',
  logo_file: 'name of the logo file sent along', photo_files: 'names of the photo files sent along', style: 'the look they picked', like: 'a website they like', confirmed: 'the day they ticked "true and mine"', site: 'the look of their draft and changes to the site (live/)' };

export const DAYS = [['Mo', 'Mon'], ['Tu', 'Tue'], ['We', 'Wed'], ['Th', 'Thu'], ['Fr', 'Fri'], ['Sa', 'Sat'], ['Su', 'Sun']];

// trade -> services people usually list (a tap adds one; every word can be changed)
export const TRADES = [
  ['plumber', 'Plumber', ['Leak repair', 'Drain cleaning', 'Water heaters', 'Bathroom fitting']],
  ['hvac', 'Heating and cooling', ['AC repair', 'Furnace repair', 'New systems', 'Seasonal tune-up']],
  ['electrician', 'Electrician', ['Repairs', 'Panel upgrades', 'Lighting', 'EV chargers']],
  ['roofer', 'Roofer', ['Roof repair', 'Roof replacement', 'Gutters', 'Storm damage checks']],
  ['contractor', 'Contractor', ['Kitchens', 'Bathrooms', 'Decks', 'Additions']],
  ['landscaping', 'Landscaping', ['Lawn care', 'Planting and beds', 'Patios and walls', 'Spring and fall cleanup']],
  ['cleaning', 'Cleaning', ['House cleaning', 'Deep cleaning', 'Move-out cleaning', 'Office cleaning']],
  ['auto repair', 'Auto repair', ['Brakes', 'Oil changes', 'Diagnostics', 'Tires']],
  ['detailer', 'Car detailer', ['Full detail', 'Interior clean', 'Paint protection', 'Mobile service']],
  ['barber', 'Barber', ['Haircuts', 'Beard trims', 'Hot towel shave', 'Kids cuts']],
  ['salon', 'Hair or nail salon', ['Cut and style', 'Color', 'Nails', 'Waxing']],
  ['med spa', 'Med spa', ['Facials', 'Laser treatments', 'Skin consultations', 'Massage']],
  ['dentist', 'Dentist', ['Checkups and cleaning', 'Fillings and crowns', 'Whitening', 'Emergency visits']],
  ['restaurant', 'Restaurant', ['Lunch', 'Dinner', 'Takeout', 'Catering']],
  ['cafe', 'Cafe', ['Coffee', 'Breakfast', 'Fresh baking', 'Catering']],
  ['bakery', 'Bakery', ['Bread', 'Cakes to order', 'Pastries', 'Wedding cakes']],
  ['gym', 'Gym or studio', ['Memberships', 'Personal training', 'Classes', 'First visit']],
  ['law office', 'Law office', ['Family law', 'Wills and estates', 'Business law', 'First consultation']],
  ['pet groomer', 'Pet groomer', ['Bath and brush', 'Full groom', 'Nail trims', 'Cat grooming']],
  ['other', 'Something else', []],
];
export const GOALS = ['more calls', 'more bookings', 'more quote requests', 'more visits', 'look more professional'];
export const STYLES = [['clean', 'Clean and bright'], ['bold', 'Bold and dark'], ['warm', 'Warm and friendly']];
export const STATES = 'AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split(' ');
export const LIMITS = { name: 80, trade: 40, phone: 24, email: 120, address: 160, town: 60, state: 2, zip: 10, domain: 80, tagline: 120, about: 1200, goals: 200, proof: 400, like: 200, services: 6, areas: 12, photos: 12, svcName: 60, svcLine: 200 };

// words tools/client_deliver.py will not print until someone has checked them (tools/site_factory.py BANNED, same list, same rule)
export const NEEDS_PROOF = ['review', 'testimonial', 'rated', 'stars', 'award', 'best in', '#1', 'number one', 'licensed', 'certified', 'insured', 'years of experience', 'since 19', 'since 20', 'trusted by', 'voted', 'guarantee'];

const str = (v, max = 400) => String(v == null ? '' : v).replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, ' ').trim().slice(0, max);
const line = (v, max) => str(v, 4000).replace(/\s+/g, ' ').slice(0, max || 400).trim();

export function needsProof(text) {
  const t = String(text || '').toLowerCase();
  return NEEDS_PROOF.filter((w) => new RegExp('(?<![a-z])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![0-9])', 'i').test(t));
}
export function phoneDigits(p) {
  let d = String(p || '').replace(/\D/g, '');
  if (d.length === 11 && d[0] === '1') d = d.slice(1);
  return d.length === 10 && d[0] > '1' ? d : '';
}
export function cleanPhone(p) { const d = phoneDigits(p); return d ? `(${d.slice(0, 3)}) ${d.slice(3, 6)}-${d.slice(6)}` : line(p, LIMITS.phone); }
export function cleanDomain(d) {
  d = String(d || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/[/?#].*$/, '').replace(/^www\./, '');
  return /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}$/.test(d) && !/github\.io|pages\.dev|\.ts\.net/.test(d) ? d : '';
}
export const LINKS = ['google_url', 'google_review_url', 'facebook', 'instagram'];
/** a pasted page address -> https://...; "@name" or "name" works for Instagram; anything else is left out */
export function webLink(u, kind = '') {
  u = String(u || '').trim(); if (!u) return '';
  if (kind === 'instagram' && /^@?[\w.]{2,30}$/.test(u) && !/\.com$/i.test(u)) return 'https://www.instagram.com/' + u.replace(/^@/, '');
  u = 'https://' + u.replace(/^https?:\/\//i, ''); return /^https:\/\/(?:[a-z0-9-]+\.)+[a-z]{2,24}(?:[/?#][^\s"'<>]*)?$/i.test(u) ? u.slice(0, 300) : '';
}
export const emailOk = (e) => /^[^\s@,;<>]+@[^\s@,;<>]+\.[a-z]{2,}$/i.test(String(e || '').trim());

/** 7 rows [{closed, open, close}] (Mon first) -> "Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off". A row without times is left out. */
export function hoursString(rows, always) {
  if (always) return '24/7';
  const p = [];
  DAYS.forEach(([d], i) => {
    const r = (rows || [])[i] || {};
    if (r.closed) p.push([i, 'off']);
    else if (/^\d\d:\d\d$/.test(r.open || '') && /^\d\d:\d\d$/.test(r.close || '')) p.push([i, `${r.open}-${r.close}`]);
  });
  if (!p.length || p.every((x) => x[1] === 'off')) return '';
  const out = [];
  for (let i = 0; i < p.length;) {
    let j = i;
    while (j + 1 < p.length && p[j + 1][1] === p[i][1] && p[j + 1][0] === p[j][0] + 1) j++;
    out.push((j > i ? `${DAYS[p[i][0]][0]}-${DAYS[p[j][0]][0]}` : DAYS[p[i][0]][0]) + ' ' + p[i][1]);
    i = j + 1;
  }
  return out.join('; ');
}
/** the same string back to 7 rows, or null when it is not one of our simple forms */
export function parseHours(s) {
  s = str(s, 300);
  if (!s) return null;
  if (s === '24/7') return DAYS.map(() => ({ closed: false, open: '00:00', close: '24:00', always: true }));
  const rows = DAYS.map(() => ({ closed: false, open: '', close: '' }));
  const ix = (d) => DAYS.findIndex((x) => x[0] === d);
  for (const part of s.split(/\s*;\s*/)) {
    if (!part) continue;
    const m = /^(Mo|Tu|We|Th|Fr|Sa|Su)(?:-(Mo|Tu|We|Th|Fr|Sa|Su))?\s+(off|closed|(\d\d:\d\d)-(\d\d:\d\d))$/.exec(part);
    if (!m) return null;
    let k = ix(m[1]); const end = m[2] ? ix(m[2]) : k;
    for (;;) { rows[k] = m[4] ? { closed: false, open: m[4], close: m[5] } : { closed: true, open: '', close: '' }; if (k === end) break; k = (k + 1) % 7; }
  }
  return rows;
}
/** hours as people say them ("Mon-Fri 7am to 5pm, Sat 8-12, Sun closed") -> our form; anything not fully understood stays as typed */
export function easyHours(s) {
  if (!s || parseHours(s)) return s;
  if (/^(24\s*\/\s*7|open 24 hours|always open)$/i.test(s)) return '24/7';
  const day = '(mon|tue|wed|thu|fri|sat|sun)[a-z]*', T = '(\\d{1,2})(?::(\\d\\d))?\\s*([ap])?\\.?(?:m\\.?)?', to = '\\s*(?:-|\u2013|to|until)\\s*';
  const re = new RegExp(`^${day}(?:${to}${day})?:?\\s+(?:(closed|off)|${T}${to}${T})$`, 'i'), two = (d) => d[0].toUpperCase() + d[1].toLowerCase(), out = [];
  for (const part of s.split(/\s*[;,]\s*/).filter(Boolean)) {
    const m = re.exec(part.trim()); if (!m) return s;
    const days = two(m[1]) + (m[2] ? '-' + two(m[2]) : ''); if (m[3]) { out.push(days + ' off'); continue; }
    if (!m[6] && !m[9]) return s;                                    // "7 to 5" alone could mean two things: ask, never guess
    if (!m[9] || (!m[6] && +m[4] < 12 && +m[4] < 6)) return s;
    const at = (h, mi, ap) => { h = +h; if (h > 12 || !h) return ''; return String((h % 12) + (/p/i.test(ap) ? 12 : 0)).padStart(2, '0') + ':' + (mi || '00'); };
    const a = at(m[4], m[5], m[6] || 'a'), b = at(m[7], m[8], m[9]); if (!a || !b || a >= b) return s;
    out.push(`${days} ${a}-${b}`);
  }
  const o = out.join('; '); return parseHours(o) ? o : s;
}
export function clock(t) {
  const m = /^(\d\d):(\d\d)$/.exec(t || ''); if (!m) return '';
  const h = +m[1] % 24, a = h < 12 ? 'am' : 'pm';
  return `${h % 12 || 12}${m[2] === '00' ? '' : ':' + m[2]} ${a}`;
}

/** "Mo-Fr 07:00-17:00; Su off" -> "Mon to Fri 7 am to 5 pm, Sun closed" (what a person reads) */
export function hoursNice(h) {
  if (h === '24/7') return 'Open day and night'; if (!parseHours(h)) return h || '';
  const nm = (d) => (DAYS.find((x) => x[0] === d) || [])[1];
  return h.split(/\s*;\s*/).filter(Boolean).map((p) => { const [d, t] = p.split(' '), [a, b] = d.split('-'), [o, c] = t.split('-'); return `${nm(a)}${b ? (DAYS.findIndex((x) => x[0] === b) - DAYS.findIndex((x) => x[0] === a) === 1 ? ' and ' : ' to ') + nm(b) : ''} ${c ? `${clock(o)} to ${clock(c)}` : 'closed'}`; }).join(', ');
}

/** anything (a form, a pasted file) -> a clean intake: every key of the contract, in its order, plus the extras that were filled */
export function toIntake(f) {
  f = f && typeof f === 'object' ? f : {};
  const list = (v) => (Array.isArray(v) ? v : String(v || '').split(/[,\n]/));
  const out = {};
  if (f._note) out._note = line(f._note, 400);
  if (f.sample) out.sample = true;
  for (const k of ['name', 'trade']) out[k] = line(f[k], LIMITS[k]);
  out.phone = cleanPhone(f.phone);
  out.email = line(f.email, LIMITS.email);
  out.address = line(f.address, LIMITS.address);
  out.town = line(f.town, LIMITS.town);
  out.state = line(f.state, 2).toUpperCase();
  out.zip = line(f.zip, 10);
  out.domain = cleanDomain(f.domain);
  out.hours = easyHours(line(f.hours, 300));
  out.tagline = line(f.tagline, LIMITS.tagline);
  out.about = str(f.about, LIMITS.about);
  out.services = (Array.isArray(f.services) ? f.services : []).map((x) => (Array.isArray(x) ? [line(x[0], LIMITS.svcName), line(x[1], LIMITS.svcLine)] : [line(x, LIMITS.svcName), '']))
    .filter((x) => x[0]).slice(0, LIMITS.services);
  out.areas = [...new Set(list(f.areas).map((x) => line(x, 60)).filter(Boolean))].slice(0, LIMITS.areas);
  out.package = line(f.package, 30) || 'starter';
  out.goals = line(f.goals, LIMITS.goals);
  out.logo = line(f.logo, 300);
  out.photos = (Array.isArray(f.photos) ? f.photos : []).map((x) => line(x, 300)).filter(Boolean).slice(0, LIMITS.photos);
  if (f.code) { const c = String(f.code).replace(/[^A-Za-z0-9-]/g, '').slice(0, 20); if (c) out.code = c; }
  if ((f.needdomain || f.need_domain) && !out.domain) out.needdomain = true;
  const who = line(f.contact || f.owner_name, 80); if (who) { out.contact = who; out.owner_name = who; }
  for (const k of LINKS) { const u = webLink(f[k], k); if (u) out[k] = u; }
  if (/^#[0-9a-f]{6}$/i.test(f.brand_color || '')) out.brand_color = f.brand_color.toLowerCase();
  if (['none', 'no_upfront'].includes(f.pay) && out.package === 'starter') out.pay = 'none'; else if (f.pay === 'once') out.pay = 'once';
  for (const [k, n] of [['avg_job', 20], ['proof', LIMITS.proof], ['logo_file', 120], ['style', 30], ['like', LIMITS.like], ['confirmed', 10]]) { const v = line(f[k], n); if (v) out[k] = v; }
  const pf = (Array.isArray(f.photo_files) ? f.photo_files : []).map((x) => line(x, 120)).filter(Boolean).slice(0, LIMITS.photos);
  if (pf.length) out.photo_files = pf;
  const site = cleanSite(f.site); if (site) out.site = site;
  return out;
}
/** what the site itself remembers (live/sitecore.js): the look of the draft they said yes to, a headline, a notice, changed words, real reviews */
export function cleanSite(x) {
  if (!x || typeof x !== 'object') return null; const o = {}, pairs = (v, n, a, b) => (Array.isArray(v) ? v : []).filter(Array.isArray).map((r) => [line(r[0], a), line(r[1], b)]).filter((r) => r[0]).slice(0, n);
  if (/^[a-z]{3,12}(-[a-z]{2,10})?$/.test(x.look || '')) o.look = x.look; if (Number.isInteger(+x.seed) && +x.seed >= 0) o.seed = +x.seed % 6; if (/^[a-z2-9]{8}$/.test(x.draft || '')) o.draft = x.draft;
  for (const [k, n] of [['headline', 90], ['notice', 140]]) { const v = line(x[k], n); if (v) o[k] = v; } if (/^\d{4}-\d\d-\d\d$/.test(x.notice_until || '')) o.notice_until = x.notice_until;
  const w = pairs(x.words, 30, 300, 300), r = pairs(x.reviews, 6, 600, 60).filter((y) => y[1]); if (w.length) o.words = w; if (r.length) o.reviews = r; if (x.proof_ok) o.proof_ok = true;
  // a flagship look (live/flagcore.js): their own words from the draft, prices if they want them, a license line only if they give it, their yes to the promises
  for (const [k, n] of [['last', 90], ['ways_head', 90], ['makes_head', 60], ['one', 60], ['license', 80]]) { const v = line(x[k], n); if (v) o[k] = v; }
  for (const [k, n, a, b] of [['hero', 2, 40, 40], ['ways', 4, 90, 240], ['faq', 6, 120, 500], ['prices', 8, 60, 160]]) { const v = pairs(x[k], n, a, b); if (v.length) o[k] = v; }
  if (Array.isArray(x.hero) && x.hero.length === 2 && x.hero.every((y) => typeof y === 'string')) o.hero = x.hero.map((y) => line(y, 60));
  const mk = (Array.isArray(x.makes) ? x.makes : []).map((y) => line(y, 30)).filter(Boolean).slice(0, 24); if (mk.length) o.makes = mk; if (x.promises_ok === true) o.promises_ok = true;
  return Object.keys(o).length ? o : null;
}

/** what is wrong, in plain words: [{field, msg}]; [] = ready. packages = ids from the price book. */
export function check(it, packages = ['starter', 'callengine', 'signature3d']) {
  const bad = [], b = (field, msg) => bad.push({ field, msg });
  if (!it || typeof it !== 'object') return [{ field: 'name', msg: 'This is not a client file.' }];
  if (!it.name) b('name', 'Type your business name.');
  if (!it.trade) b('trade', 'Pick what kind of business it is.');
  if (!it.phone) b('phone', 'Type the phone number customers should call.');
  else if (!phoneDigits(it.phone)) b('phone', 'That phone number needs 10 digits, like (301) 555-0142.');
  if (!it.email) b('email', 'Type the email where website messages should go.');
  else if (!emailOk(it.email)) b('email', 'That email does not look right.');
  if (!it.town) b('town', 'Type your town.');
  if (it.state && !STATES.includes(it.state)) b('state', 'Use the two-letter state, like MD.');
  if (it.zip && !/^\d{5}(-\d{4})?$/.test(it.zip)) b('zip', 'The ZIP code has 5 digits.');
  if (!it.domain && !it.needdomain) b('domain', 'Type your web address, like joesdiner.com, or tick "I don\'t have one".');
  if (it.hours && !parseHours(it.hours)) b('hours', 'Those hours could not be read. Pick them again.');
  if (!it.services || !it.services.length) b('services', 'Add at least one service.');
  if (!packages.includes(it.package)) b('package', 'Pick a package.');
  for (const [field, text] of [['tagline', it.tagline], ['about', it.about], ['services', (it.services || []).map((x) => x.join(' ')).join(' ')]]) {
    const w = needsProof(text);
    if (w.length) b(field, `Take out "${w[0].trim()}" here. We check claims like that first: write it under "Licenses and awards".`);
  }
  return bad;
}

/** what the person can still add; never blocks */
export function missing(it) {
  const m = [];
  if (!it.hours) m.push('opening hours');
  if (!it.tagline) m.push('one line about you');
  if (!it.about) m.push('a few sentences about you');
  if (!it.areas.length) m.push('the towns you serve');
  if (!it.logo && !it.logo_file) m.push('a logo');
  if (!it.photos.length && !it.photo_files) m.push('photos');
  return m;
}

export const slug = (s) => String(s || '').normalize('NFKD').toLowerCase().replace(/['\u2019\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60) || 'client';
export const fileName = (it) => slug(it && it.name) + '-intake.json';
export const toFile = (it) => JSON.stringify(it, null, 2) + '\n';

/** the readable email: the summary first, the file's text last so one paste brings everything over */
export function toText(it) {
  const L = [];
  const add = (k, v) => { if (v) L.push(`${k}: ${v}`); };
  L.push(`Website details for ${it.name}${it.code ? ` (${it.code})` : ''}`, '');
  add('Contact', it.contact); add('Business', [it.name, it.trade].filter(Boolean).join(', ')); add('Phone', it.phone); add('Email', it.email);
  add('Address', [it.address, it.town, [it.state, it.zip].filter(Boolean).join(' ')].filter(Boolean).join(', '));
  add('Web address', it.domain || (it.needdomain ? 'none yet' : '')); add('Hours', hoursNice(it.hours)); add('Line', it.tagline); add('About', it.about);
  if (it.services.length) { L.push('Services:'); it.services.forEach((x) => L.push(`  - ${x[0]}${x[1] ? ': ' + x[1] : ''}`)); }
  add('Towns', it.areas.join(', ')); add('Goal', it.goals); add('To check first', it.proof); add('A site they like', it.like);
  L.push('', '--- client file, please leave this part in ---', JSON.stringify(it));
  return L.join('\n');
}

/** a file, or a whole pasted email with the file's text somewhere inside -> an intake, or null */
export function fromText(text) {
  let t = String(text || '').slice(0, 400000).replace(/^\uFEFF/, '');
  const tries = [t, t.replace(/^[> ]+/gm, ''), t.replace(/^[> ]+/gm, '').replace(/\r?\n/g, ' '), t.replace(/[\u201c\u201d]/g, '"').replace(/\r?\n/g, ' ')];
  for (const s of tries) {
    for (let i = s.lastIndexOf('{'), n = 0; i >= 0 && n < 400; i = i ? s.lastIndexOf('{', i - 1) : -1, n++) {
      const end = matchBrace(s, i);
      if (end < 0) continue;
      try { const j = JSON.parse(s.slice(i, end + 1)); if (j && typeof j === 'object' && typeof j.name === 'string' && ('trade' in j || 'services' in j || 'phone' in j)) return toIntake(j); } catch { /* not this one */ }
    }
  }
  return null;
}
function matchBrace(s, i) {
  let d = 0, q = false;
  for (let k = i; k < s.length; k++) {
    const c = s[k];
    if (q) { if (c === '\\') k++; else if (c === '"') q = false; continue; }
    if (c === '"') q = true; else if (c === '{') d++; else if (c === '}' && --d === 0) return k;
  }
  return -1;
}
