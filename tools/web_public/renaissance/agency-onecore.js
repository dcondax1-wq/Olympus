// THE AGENCY PAGE'S BRAIN (ES module: no DOM, no network, no storage; tests/test_agency_one.py runs it in node). One trade, one job: the first
// client. It answers four questions from plain data only: who is next, why them, what does he say, where does he stand. It never invents a
// shop, a number or a fact: what is missing is left out. Nothing here calls, texts, emails or sends anything.
//   cfg    agency_one.json      the one trade: words, offer, sample (change the trade = change that file)
//   shops  the bot's public file (names and towns only) or the private list he pasted on this phone
//   log    what happened on each call, kept on this phone ('agency.one.v1')
export const KEY = 'agency.one.v1', LIST_KEY = 'agency.one.list.v1', TZ = 'America/New_York';
export const CALLS = ['none', 'later', 'show', 'no', 'yes'];           // results of a call; 'visit' = the day he stops by, 'sent' = he showed them the sample
const KINDS = new Set([...CALLS, 'visit', 'sent']), TALKED = new Set(['later', 'show', 'no', 'yes']);
const NEVER = new Set(['dnc', 'no', 'notinterested', 'lost']), WARM = new Set(['interested', 'replied', 'booked', 'demo']);   // the marks the other agency pages write
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), DAY = 864e5;
const ID = /^[A-Za-z0-9._:-]{1,80}$/, DATE = /^\d{4}-\d\d-\d\d$/;
export const str = (v, n = 200) => (typeof v === 'string' || Number.isFinite(v) ? String(v).replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '');
export const usd = (v) => '$' + Math.round(Number(v) || 0).toLocaleString('en-US');
export const plural = (n, one, many) => n.toLocaleString('en-US') + ' ' + (n === 1 ? one : many || one + 's');

// ---------------------------------------------------------------------------------------------- days, in Maryland
const DTF = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
const SEEN = new Map();      // the phone's calendar is slow and a year of calls is thousands of dates: each minute is looked up once
export function local(ms) { const k = Math.floor(ms / 6e4); let r = SEEN.get(k); if (!r) { if (SEEN.size > 2e4) SEEN.clear(); SEEN.set(k, r = look(ms)); } return { ...r }; }
function look(ms) { const p = {}; for (const x of DTF.formatToParts(new Date(ms))) p[x.type] = x.value; return { day: p.year + '-' + p.month + '-' + p.day, min: (+p.hour % 24) * 60 + +p.minute }; }
export const wd = (day) => new Date(day + 'T12:00:00Z').getUTCDay();     // 0 = Sunday
export const plusDays = (day, n) => new Date(Date.parse(day + 'T12:00:00Z') + n * DAY).toISOString().slice(0, 10);
const OFF = /-(?:01-01|07-04|12-25)$/, free = (day) => wd(day) % 6 === 0 || OFF.test(day);      // weekends and the three fixed holidays: nobody is called or visited
export function plusWork(day, n) { let d = day; while (n > 0) { d = plusDays(d, 1); if (!free(d)) n--; } return d; }
export const dayName = (day) => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][wd(day)];
export function dayWord(day, today) { return day === today ? 'today' : day === plusDays(today, 1) ? 'tomorrow' : day === plusDays(today, -1) ? 'yesterday' : Math.abs(Date.parse(day) - Date.parse(today)) < 6.5 * DAY ? dayName(day) : new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }

// ---------------------------------------------------------------------------------------------- the log
export function parseLog(raw) {
  let d = raw; if (typeof raw === 'string') { try { d = JSON.parse(raw); } catch (_) { d = null; } }
  const log = (isObj(d) && Array.isArray(d.log) ? d.log : []).filter((e) => isObj(e) && ID.test(String(e.id)) && KINDS.has(e.k) && Number.isFinite(e.t) && e.t > 0)
    .map((e) => ({ id: String(e.id), n: str(e.n, 100), w: str(e.w, 40), k: e.k, t: e.t, ...(DATE.test(e.d) ? { d: e.d } : {}) })).sort((a, b) => a.t - b.t);
  return { v: 1, log };
}
export function add(state, shop, k, t, d) { const s = parseLog(state); if (KINDS.has(k) && ID.test(String(shop.id))) s.log.push({ id: String(shop.id), n: str(shop.name, 100), w: str(shop.town, 40), k, t, ...(DATE.test(d) ? { d } : {}) }); return s; }
/** the day he gives an answer afterwards: the last entry of that kind for this shop gets it, no new call is counted */
export function setDay(state, id, k, d) { const s = parseLog(state), e = s.log.filter((x) => x.id === String(id)).pop(); if (e && e.k === k && DATE.test(d)) e.d = d; return s; }
export function undo(state) { const s = parseLog(state); s.log.pop(); return s; }

/** the calls in the log. One call can have two answers ("wants to see it", then "signed" a minute later): what follows a look on the same day is the same call */
const callsOf = (log) => { const last = new Map(); return log.filter((e) => { const b = last.get(e.id); last.set(e.id, e); return CALLS.includes(e.k) && !(b && ['show', 'visit', 'sent'].includes(b.k) && local(b.t).day === local(e.t).day); }); };
/** the real numbers, counted from his own log; clients never fewer than the bot's file says have paid */
export function numbers(state, now, paid = 0) {
  const { log } = parseLog(state), today = local(now).day, calls = callsOf(log), ids = (f) => new Set(log.filter(f).map((e) => e.id)).size;
  return { today: calls.filter((e) => local(e.t).day === today).length, calls: calls.length, talked: ids((e) => TALKED.has(e.k)), show: ids((e) => ['show', 'visit', 'sent', 'yes'].includes(e.k)), clients: Math.max(paid, ids((e) => e.k === 'yes')) };
}
/** the roof: one shingle a call since the last client, `total` calls to the ridge. n = shingles that lie there, n0 = those from before today, full = the ridge is reached.
 *  A signed client finishes the roof whatever the count (home = the lights are on); the next call starts the next one. lit = the calls that said "show me". */
export function roof(state, now, total) {
  const { log } = parseLog(state), today = local(now).day, won = log.map((e) => e.k).lastIndexOf('yes'), after = new Set(log.slice(won + 1)), calls = callsOf(log).filter((e) => after.has(e)), n = calls.length;
  if (!n) return { n: won >= 0 ? total : 0, n0: won >= 0 ? total : 0, full: won >= 0, home: won >= 0, lit: [] };
  const k = ((n - 1) % total) + 1, look = new Set(log.filter((e) => ['show', 'visit', 'sent'].includes(e.k)).map((e) => e.id + '|' + local(e.t).day));
  return { n: k, n0: Math.max(0, k - calls.filter((e) => local(e.t).day === today).length), full: k === total, home: false, lit: calls.slice(n - k).flatMap((e, i) => (look.has(e.id + '|' + local(e.t).day) ? [i] : [])) };
}

// ---------------------------------------------------------------------------------------------- the shops
export function fits(shop, cfg) { const t = shop.trade.toLowerCase(); return !t || cfg.match.some((m) => t.includes(m)); }
export function fromBot(doc, cfg) {
  const seen = new Set(), rows = isObj(doc) && doc.kind === 'agency-bot' ? [...(Array.isArray(doc.queue) ? doc.queue : []), ...(Array.isArray(doc.top) ? doc.top : [])] : [];
  return rows.filter((q) => isObj(q) && ID.test(String(q.id)) && str(q.name) && !seen.has(q.id) && seen.add(q.id))
    .map((q) => ({ id: String(q.id), name: str(q.name, 100), town: str(q.town, 40), trade: str(q.trade, 40), site: ['none', 'down', 'weak', 'dated', 'ok'].includes(q.site) ? q.site : '', web: str(q.website, 200), phone: '', note: '', score: Number(q.score) || 0 }))
    .filter((q) => q.trade && fits(q, cfg)).sort((a, b) => b.score - a.score);
}
/** the public file may say "A roofer in Urbana (name on your private sheet)": such a row is a count, never a shop to call */
export const hidden = (shop) => /private sheet/i.test(shop.name);
const PHONE = /(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})(?!\d)/;
const SAID = [[/no website/, 'none'], [/not open|down|dead|broken/, 'down'], [/weak/, 'weak']], ENT = { amp: '&', lt: ' ', gt: ' ', quot: '"', apos: "'", nbsp: ' ', middot: '\u00b7' };
const plain = (h) => h.replace(/<[^>]*>/g, ' ').replace(/&(?:#(\d+)|#x([0-9a-f]+)|(\w+));/gi, (_, d, x, n) => (n ? ENT[n.toLowerCase()] || ' ' : String.fromCodePoint(Math.min(0x10ffff, d ? +d : parseInt(x, 16) || 32))));
/** a web address and nothing else: http or https, no spaces, no sign-in part */
const link = (u) => { try { const x = new URL(str(u, 300)); return /^https?:$/.test(x.protocol) && !x.username && x.hostname.includes('.') ? x.href : ''; } catch (_) { return ''; } };
/** the bot's private call sheet (data/agency_bot/today.html), as the file itself or copied off the screen: name, "town . miles . what is wrong", a Call button */
export function parseSheet(text) {
  const out = [], seen = new Set(), src = String(text || ''), put = (name, meta, tel, site) => {
    const phone = String(tel || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, ''), p = meta.split('\u00b7').map((x) => str(x, 80)), n = str(name, 100), web = link(site), id = 'own-' + (n + phone).toLowerCase().replace(/[^a-z0-9]+/g, '').slice(0, 60);
    if (n.length < 2 || !/^[2-9]\d{9}$/.test(phone) || p.length < 2 || seen.has(id)) return; seen.add(id);
    const mi = /in town/i.test(p[1]) ? 1 : parseInt(p[1], 10), low = p.slice(1).join(' ').toLowerCase();
    out.push({ id, name: n, town: str(p[0], 40), trade: '', site: (SAID.find(([re]) => re.test(low)) || [0, ''])[1], web, phone, note: '', score: 0, ...(mi > 0 && mi < 500 ? { miles: mi } : {}) });
  };
  if (/<article[\s>]/i.test(src)) for (const card of src.split(/<article[\s>]/i).slice(1, 501)) { const g = (re) => (re.exec(card) || [])[1] || ''; put(plain(g(/<h2[^>]*>([\s\S]*?)<\/h2>/i)), plain(g(/<p class=["']?m["']?>([\s\S]*?)<\/p>/i)), g(/href=["']?tel:([+\d]+)/i), plain(g(/<a [^>]*href="([^"]+)"[^>]*>\s*Their website/i))); }
  else { let name = '', meta = '', last = ''; for (const raw of src.split(/\r?\n/).slice(0, 8000)) { const l = raw.trim(); if (!l) continue; if (/\u00b7\s*(?:in town|\d+ miles?)\s*\u00b7/.test(l)) { name = last; meta = l; } else { const m = meta && /\bCall\b/.test(l) && PHONE.exec(l); if (m) { put(name, meta, m[1] + m[2] + m[3]); meta = ''; } } last = l; } }
  return out;
}
const FACT = /^(?:no website found|their website does not open|weak website)$/i, HEAD = /^(?:name|roofer|shop|company|business)s?$/i;
/** his own list, pasted as text: one shop a line, "Name, Town, (301) 555-0100, why", or the bot's private sheet (today.txt: the same with | between, today.html).
 *  Copied out of a chat it may carry stars, a table's head or a line of talk: with numbers on the list, a line without one that reads like talk is left out; a bare name stays. Kept on this phone only. */
export function parseList(text) {
  const sheet = parseSheet(text); if (sheet.length) return sheet; if (/<html|<body|<article/i.test(String(text))) return [];
  const out = [], seen = new Set(), talk = new Set();
  for (const raw of String(text || '').split(/\r?\n/).slice(0, 500)) {
    const line = raw.replace(/[*`]+/g, '').replace(/^[\s*\-\u2022]*(?:\d{1,3}[.)]\s+)?/, ''), m = PHONE.exec(line), phone = m ? m[1] + m[2] + m[3] : '';
    const parts = (m ? line.slice(0, m.index) + '|' + line.slice(m.index + m[0].length) : line).split(/[|\t]/.test(line) ? /\s*[|\t]\s*/ : /\s*\|\s*|\s*,\s+(?!(?:llc|inc|co|corp|ltd)\b)|\s+[\u2013\u2014]\s+/i).map((x) => str(x, 300).replace(/^[,;:]+|[,;:]+$/g, '').trim()).filter(Boolean);
    const name = str(parts[0], 100); if (name.length < 2 || !/[a-z]/i.test(name)) continue;
    const id = 'own-' + (name + (phone || parts[1] || '')).toLowerCase().replace(/[^a-z0-9]+/g, '').slice(0, 60); if (seen.has(id)) continue; seen.add(id);
    const rest = parts.slice(2).filter((x) => !/^(?:md|maryland)$/i.test(x)), far = rest.find((x) => /^(?:\d{1,3} miles?|in town)$/i.test(x)), url = rest.find((x) => /^https?:\/\//i.test(x)), said = rest.filter((x) => x !== far && x !== url).join('. '), low = said.toLowerCase(), note = FACT.test(said) ? '' : said, mi = far ? (/in town/i.test(far) ? 1 : parseInt(far, 10)) : 0;
    if (!phone && ((parts.length < 2 && name.split(' ').length > 5) || HEAD.test(name) || /[.?!:]\s*$/.test(line))) talk.add(id);
    out.push({ id, name, town: str(parts[1], 40), trade: '', site: /no (web)?site/.test(low) ? 'none' : /down|dead|broken|not open/.test(low) ? 'down' : /weak/.test(low) ? 'weak' : '', web: link(url), phone, note: str(note, 200), score: 0, ...(mi > 0 && mi < 500 ? { miles: mi } : {}) });
  }
  return out.some((s) => s.phone) ? out.filter((s) => !talk.has(s.id)) : out;
}
export function cleanList(raw) { let d = raw; if (typeof raw === 'string') { try { d = JSON.parse(raw); } catch (_) { d = null; } }
  return (isObj(d) && Array.isArray(d.shops) ? d.shops : []).filter((s) => isObj(s) && ID.test(String(s.id)) && str(s.name)).map((s) => ({ id: String(s.id), name: str(s.name, 100), town: str(s.town, 40), trade: str(s.trade, 40), site: str(s.site, 10), web: link(s.web), phone: /^\d{10}$/.test(s.phone) ? s.phone : '', note: str(s.note, 200), score: 0, ...(s.miles > 0 && s.miles < 500 ? { miles: Math.round(s.miles) } : {}) })); }

/** where one shop stands. do: call | show | wait | stop | client; rank orders the ones that are due */
export function standing(shop, log, mark, now, days = [0, 3, 7]) {
  const mine = log.filter((e) => e.id === shop.id), last = mine[mine.length - 1], today = local(now).day;
  if (mine.some((e) => e.k === 'no') || (isObj(mark) && NEVER.has(mark.s))) return { do: 'stop', word: 'Said no' };
  if (mine.some((e) => e.k === 'yes') || (isObj(mark) && mark.s === 'won')) return { do: 'client', word: 'Client' };
  const wait = (day, w, o) => (day > today ? { do: 'wait', day, word: w + ' ' + dayWord(day, today), stage: o.stage, since: o.since } : { do: 'call', ...o });
  if (last && last.k === 'show') return { do: 'show', rank: 0, word: 'Wants to see it', since: local(last.t).day, stage: 'book' };
  if (last && last.k === 'visit') return last.d > today ? { do: 'wait', day: last.d, word: 'Visit ' + dayWord(last.d, today), stage: 'visit', since: last.d } : { do: 'show', rank: 0, word: 'Visit ' + dayWord(last.d || today, today), since: last.d || today, stage: 'visit' };
  if (last && last.k === 'sent') return wait(plusWork(local(last.t).day, 2), 'Ask for the yes', { rank: 1, word: 'Ask for the yes', since: local(last.t).day, stage: 'ask' });
  if (last && last.k === 'later') return wait(last.d || plusWork(local(last.t).day, 1), 'Call back', { rank: 2, word: 'Call back', since: local(last.t).day, stage: 'back' });
  if (!last && isObj(mark) && WARM.has(mark.s)) return { do: 'show', rank: 0, word: 'Wants to see it', since: Number.isFinite(mark.t) ? local(mark.t).day : '', stage: 'book' };
  const tries = mine.filter((e) => e.k === 'none').length || (isObj(mark) && mark.s ? 1 : 0), lastT = last ? last.t : isObj(mark) && Number.isFinite(mark.t) ? mark.t : now;
  if (!tries) return { do: 'call', rank: 3, word: 'Not called yet', stage: 'new' };
  if (tries >= days.length) return { do: 'stop', word: `${['No', 'One', 'Two', 'Three', 'Four', 'Five'][tries] || tries} tries, no answer` };        // the kit's rule: three tries, day 0, 3 and 7, then never again
  const first = mine.find((e) => e.k === 'none'), lastDay = local(lastT).day; let next = plusDays(first ? local(first.t).day : lastDay, days[tries]); if (next <= lastDay) next = plusDays(lastDay, 1); while (free(next)) next = plusDays(next, 1);
  return wait(next, 'Try again', { rank: 4, word: `Try ${tries + 1} of ${days.length}`, since: lastDay, stage: 'again', n: tries + 1, of: days.length });
}
const key = (t) => str(t, 100).toLowerCase().replace(/[^a-z0-9]+/g, '');
/** A new call sheet takes the place of the old one. Whoever he already tried, called or promised a visit stays, with what he logged, and a shop that comes
 *  back under another id (the bot's file, then the private sheet) is still the same shop: a "no" or "never call" said once holds. */
export function carry(shops, state, marks, now, days) {
  const { log } = parseLog(state), M = isObj(marks) ? marks : {}, have = new Set(shops.map((s) => s.id)), old = new Map(), by = new Map();
  for (const [id, m] of Object.entries(M)) if (!have.has(id) && ID.test(id) && isObj(m) && str(m.n)) old.set(id, { id, name: str(m.n, 100), town: '', log: 0 });
  for (const e of log) if (e.n && !have.has(e.id)) old.set(e.id, { id: e.id, name: e.n, town: e.w, log: 1 });
  for (const o of old.values()) { const k = key(o.name); if (k) by.set(k, [...(by.get(k) || []), o]); }
  const known = new Set(log.map((e) => e.id)), out = shops.map((s) => { const o = !known.has(s.id) && !(isObj(M[s.id]) && M[s.id].s) && (by.get(key(s.name)) || []).find((x) => old.has(x.id) && (!x.town || !s.town || key(x.town) === key(s.town))); if (!o) return s; old.delete(o.id); return { ...s, id: o.id }; });
  for (const o of old.values()) { const p = /^\+1(\d{10})$/.exec(isObj(M[o.id]) ? M[o.id].p : ''), s = { id: o.id, name: o.name, town: o.town, trade: '', site: '', web: '', phone: p ? p[1] : '', note: '', score: 0 }; if (o.log && standing(s, log, M[o.id], now, days).do !== 'stop') out.push(s); }
  return out;
}
/** -> { due: the shops to call now, in order, all: every shop with its standing, play: who he is talking to, the nearest day first } */
export function plan(shops, state, marks, now, days) {
  const { log } = parseLog(state), M = isObj(marks) ? marks : {}, all = shops.map((s, i) => ({ ...s, i, st: standing(s, log, M[s.id], now, days) }));
  return { due: all.filter((s) => s.st.do === 'call' || s.st.do === 'show').sort((a, b) => a.st.rank - b.st.rank || a.i - b.i), all, play: all.filter((s) => s.st.do !== 'stop' && ['book', 'visit', 'ask', 'back'].includes(s.st.stage)).sort((a, b) => ((a.st.day || '') < (b.st.day || '') ? -1 : (a.st.day || '') > (b.st.day || '') ? 1 : 0) || (a.st.rank || 0) - (b.st.rank || 0)) };
}

// ---------------------------------------------------------------------------------------------- the weather: a real reason to call today
/** what the sky means for a roofer, one sentence at most: it is wet now, the wind blew, the wind is coming, it will be wet. Dry and calm = nothing */
export function weather(j, cfg, now) {
  const c = isObj(j) && isObj(j.current) ? j.current : {}, d = isObj(j) && isObj(j.daily) ? j.daily : {}, T = Array.isArray(d.time) ? d.time : [], today = local(now).day, W = cfg.weather, num = (a, i) => (Array.isArray(a) && Number.isFinite(a[i]) ? a[i] : 0);
  const code = Number(c.weather_code), snow = [71, 73, 75, 77, 85, 86].includes(code) ? 1 : 0, rain = (code >= 51 && code <= 67) || (code >= 80 && code <= 82) || code >= 95 ? 1 : 0, out = { snow, rain, line: '' };
  if (!W) return out;
  const rows = T.map((day, i) => ({ day, gust: Math.round(num(d.wind_gusts_10m_max, i)), wet: num(d.precipitation_sum, i), snow: num(d.snowfall_sum, i) })), on = (day) => { const w = dayWord(day, today); return /^(today|tomorrow|yesterday)$/.test(w) ? w : 'on ' + w; };
  const top = (f) => rows.filter((r) => f(r) && r.gust >= W.gust_at).sort((a, b) => b.gust - a.gust || (a.day < b.day ? -1 : 1))[0], soon = (day) => day > today && day <= plusDays(today, 2);
  const was = top((r) => r.day < today && r.day >= plusDays(today, -2)), next = top((r) => r.day >= today && r.day <= plusDays(today, 4)), wet = rows.find((r) => soon(r.day) && (r.wet >= W.rain_at || r.snow >= W.snow_at)), say = (k, o) => String(W[k]).replace('{n}', o.gust).replace('{day}', on(o.day));
  out.line = snow ? W.snow_now : rain ? W.wet_now : was ? say('gust_was', was) : next ? say('gust_next', next) : wet ? say(wet.snow >= W.snow_at ? 'snow_next' : 'wet_next', wet) : '';
  return out;
}

// ---------------------------------------------------------------------------------------------- the words
const fill = (t, v) => String(t).replace(/\{(\w+)\}/g, (_, k) => v[k] || '').replace(/\s+/g, ' ').replace(/ ([.,?!])/g, '$1').trim();
const onDay = (since, today) => { const w = since ? dayWord(since, today) : ''; return !w || /^(today|tomorrow|yesterday)$/.test(w) ? w : 'on ' + w; };
/** one or two short sentences: why this shop, why now. Only from facts */
export function why(shop, st, wx, cfg, today) {
  const W = cfg.why, v = { on: onDay(st.since, today), try: st.n, tries: st.of }; if (st.stage && st.stage !== 'new' && W[st.stage]) return fill(W[st.stage], v);
  const note = shop.note && shop.note.charAt(0).toUpperCase() + shop.note.slice(1), fact = note ? (/[.!?]$/.test(note) ? note : note + '.') : W.site[shop.site] || W.site.other;
  return `${fact} ${wx.line || (cfg.season && cfg.season.months.includes(+today.slice(5, 7)) ? cfg.season.line : W.any)}`;
}
export const siteWord = (shop, cfg) => cfg.site_word[shop.site] || '';
export const where = (shop) => [shop.town, shop.miles > 1 ? shop.miles + ' miles' : ''].filter(Boolean).join(', ');
/** the blanks in his words: the prices, the next day he can stop by, the day he calls again. fact = the one thing he saw on their weak website */
export function blanks(cfg, me, today, fact) {
  const o = cfg.offer, near = (d) => { const w = dayWord(d, today); return w === 'tomorrow' ? w : dayName(d); };
  return { me: me || '[your name]', area: cfg.area.town, setup: usd(o.setup), half: usd(o.setup / 2), monthly: usd(o.monthly), cost: usd(o.setup + o.min_months * o.monthly), year: usd(o.setup + 12 * o.monthly), visit: near(plusWork(today, 1)), day: near(plusWork(today, 2)), fact: fact || '[what you saw]' };
}
/** what he reads out, in short paragraphs */
export function opener(shop, st, cfg, v) {
  const S = cfg.say; if (S[st.stage] && st.stage !== 'new') return S[st.stage].map((t) => fill(t, v));
  return [S.hello, S.fact[shop.site] || S.fact.other, S.look].map((t) => fill(t, v));
}
export { fill };
/** the road to the goal, in plain arithmetic: monthly fees only, then what it takes */
export function goal(cfg, n, bot) {
  const o = cfg.offer, mrr = Math.max(Number(bot && bot.mrr) || 0, n.clients * o.monthly), left = Math.max(0, cfg.goal_month - mrr);
  return { mrr, of: cfg.goal_month, pct: Math.min(100, Math.round((mrr / cfg.goal_month) * 100)), more: Math.ceil(left / o.monthly), collected: Number(bot && bot.collected) || 0, own: n.clients > 0 && !(Number(bot && bot.mrr) > 0) };
}
