// THE AGENCY PAGE'S BRAIN (ES module: no DOM, no network, no storage; tests/test_agency_one.py runs it in node). One trade, one job: the first
// client. It answers four questions from plain data only: who is next, why them, what does he say, where does he stand. It never invents a
// shop, a number or a fact: what is missing is left out. Nothing here calls, texts, emails or sends anything.
//   cfg    agency_one.json      the one trade: words, offer, sample (change the trade = change that file)
//   shops  the bot's public file (names and towns only) or the private list he pasted on this phone
//   log    what happened on each call, kept on this phone ('agency.one.v1')
export const KEY = 'agency.one.v1', LIST_KEY = 'agency.one.list.v1', TZ = 'America/New_York';
export const CALLS = ['none', 'later', 'show', 'no', 'yes'];           // results of a call; 'sent' = he showed them the sample
const KINDS = new Set([...CALLS, 'sent']), TALKED = new Set(['later', 'show', 'no', 'yes']);
const NEVER = new Set(['dnc', 'no', 'notinterested', 'lost']), WARM = new Set(['interested', 'replied', 'booked', 'demo']);   // the marks the other agency pages write
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x), DAY = 864e5;
const ID = /^[A-Za-z0-9._:-]{1,80}$/;
export const str = (v, n = 200) => (typeof v === 'string' || Number.isFinite(v) ? String(v).replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n) : '');
export const usd = (v) => '$' + Math.round(Number(v) || 0).toLocaleString('en-US');
export const plural = (n, one, many) => n.toLocaleString('en-US') + ' ' + (n === 1 ? one : many || one + 's');

// ---------------------------------------------------------------------------------------------- days, in Maryland
const DTF = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
export function local(ms) { const p = {}; for (const x of DTF.formatToParts(new Date(ms))) p[x.type] = x.value; return { day: p.year + '-' + p.month + '-' + p.day, min: (+p.hour % 24) * 60 + +p.minute }; }
export const wd = (day) => new Date(day + 'T12:00:00Z').getUTCDay();     // 0 = Sunday
export const plusDays = (day, n) => new Date(Date.parse(day + 'T12:00:00Z') + n * DAY).toISOString().slice(0, 10);
export function plusWork(day, n) { let d = day; while (n > 0) { d = plusDays(d, 1); if (wd(d) % 6) n--; } return d; }
export const dayName = (day) => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][wd(day)];
export function dayWord(day, today) { return day === today ? 'today' : day === plusDays(today, 1) ? 'tomorrow' : day === plusDays(today, -1) ? 'yesterday' : Math.abs(Date.parse(day) - Date.parse(today)) < 6.5 * DAY ? dayName(day) : new Date(day + 'T12:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }

// ---------------------------------------------------------------------------------------------- the log
export function parseLog(raw) {
  let d = raw; if (typeof raw === 'string') { try { d = JSON.parse(raw); } catch (_) { d = null; } }
  const log = (isObj(d) && Array.isArray(d.log) ? d.log : []).filter((e) => isObj(e) && ID.test(String(e.id)) && KINDS.has(e.k) && Number.isFinite(e.t) && e.t > 0)
    .map((e) => ({ id: String(e.id), n: str(e.n, 100), w: str(e.w, 40), k: e.k, t: e.t })).sort((a, b) => a.t - b.t);
  return { v: 1, log };
}
export function add(state, shop, k, t) { const s = parseLog(state); if (KINDS.has(k) && ID.test(String(shop.id))) s.log.push({ id: String(shop.id), n: str(shop.name, 100), w: str(shop.town, 40), k, t }); return s; }
export function undo(state) { const s = parseLog(state); s.log.pop(); return s; }

/** the real numbers, counted from his own log; clients never fewer than the bot's file says have paid */
export function numbers(state, now, paid = 0) {
  const { log } = parseLog(state), today = local(now).day;
  // one call can have two answers ("wants to see it", then "signed" a minute later): what follows a look on the same day is the same call
  const calls = log.filter((e, i) => { if (!CALLS.includes(e.k)) return false; const b = log.slice(0, i).reverse().find((x) => x.id === e.id); return !(b && (b.k === 'show' || b.k === 'sent') && local(b.t).day === local(e.t).day); });
  const ids = (f) => new Set(log.filter(f).map((e) => e.id)).size;
  return { today: calls.filter((e) => local(e.t).day === today).length, calls: calls.length, talked: ids((e) => TALKED.has(e.k)), show: ids((e) => ['show', 'sent', 'yes'].includes(e.k)), clients: Math.max(paid, ids((e) => e.k === 'yes')) };
}

// ---------------------------------------------------------------------------------------------- the shops
export function fits(shop, cfg) { const t = shop.trade.toLowerCase(); return !t || cfg.match.some((m) => t.includes(m)); }
export function fromBot(doc, cfg) {
  const seen = new Set(), rows = isObj(doc) && doc.kind === 'agency-bot' ? [...(Array.isArray(doc.queue) ? doc.queue : []), ...(Array.isArray(doc.top) ? doc.top : [])] : [];
  return rows.filter((q) => isObj(q) && ID.test(String(q.id)) && str(q.name) && !seen.has(q.id) && seen.add(q.id))
    .map((q) => ({ id: String(q.id), name: str(q.name, 100), town: str(q.town, 40), trade: str(q.trade, 40), site: ['none', 'down', 'weak', 'dated', 'ok'].includes(q.site) ? q.site : '', web: str(q.website, 200), phone: '', note: '', score: Number(q.score) || 0 }))
    .filter((q) => q.trade && fits(q, cfg)).sort((a, b) => b.score - a.score);
}
const PHONE = /(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})(?!\d)/;
/** his own list, pasted as text: one shop a line, "Name, Town, (301) 555-0100, why". Kept on this phone only. */
export function parseList(text) {
  const out = [], seen = new Set();
  for (const raw of String(text || '').split(/\r?\n/).slice(0, 500)) {
    const line = raw.replace(/^[\s*\-\u2022]*(?:\d{1,3}[.)]\s+)?/, ''), m = PHONE.exec(line), phone = m ? m[1] + m[2] + m[3] : '';
    const parts = (m ? line.slice(0, m.index) + '|' + line.slice(m.index + m[0].length) : line).split(/\s*[|\t]\s*|\s*,\s+(?!(?:llc|inc|co|corp|ltd)\b)|\s+[\u2013\u2014]\s+/i).map((x) => str(x, 160).replace(/^[,;:]+|[,;:]+$/g, '').trim()).filter(Boolean);
    const name = str(parts[0], 100); if (name.length < 2 || !/[a-z]/i.test(name)) continue;
    const id = 'own-' + (name + (phone || parts[1] || '')).toLowerCase().replace(/[^a-z0-9]+/g, '').slice(0, 60); if (seen.has(id)) continue; seen.add(id);
    const note = parts.slice(2).join('. '), low = note.toLowerCase();
    out.push({ id, name, town: str(parts[1], 40), trade: '', site: /no (web)?site/.test(low) ? 'none' : /down|dead|broken|not open/.test(low) ? 'down' : '', web: '', phone, note: str(note, 200), score: 0 });
  }
  return out;
}
export function cleanList(raw) { let d = raw; if (typeof raw === 'string') { try { d = JSON.parse(raw); } catch (_) { d = null; } }
  return (isObj(d) && Array.isArray(d.shops) ? d.shops : []).filter((s) => isObj(s) && ID.test(String(s.id)) && str(s.name)).map((s) => ({ id: String(s.id), name: str(s.name, 100), town: str(s.town, 40), trade: str(s.trade, 40), site: str(s.site, 10), web: '', phone: /^\d{10}$/.test(s.phone) ? s.phone : '', note: str(s.note, 200), score: 0 })); }

/** where one shop stands. do: call | show | wait | stop | client; rank orders the ones that are due */
export function standing(shop, log, mark, now) {
  const mine = log.filter((e) => e.id === shop.id), last = mine[mine.length - 1], today = local(now).day;
  if (mine.some((e) => e.k === 'no') || (isObj(mark) && NEVER.has(mark.s))) return { do: 'stop', word: 'Said no' };
  if (mine.some((e) => e.k === 'yes') || (isObj(mark) && mark.s === 'won')) return { do: 'client', word: 'Client' };
  const wait = (day, w, o) => (day > today ? { do: 'wait', day, word: w + ' ' + dayWord(day, today) } : { do: 'call', ...o });
  if (last && last.k === 'show') return { do: 'show', rank: 0, word: 'Wants to see it', since: local(last.t).day };
  if (last && last.k === 'sent') return wait(plusWork(local(last.t).day, 2), 'Ask for the yes', { rank: 1, word: 'Ask for the yes', since: local(last.t).day, stage: 'ask' });
  if (last && last.k === 'later') return wait(plusWork(local(last.t).day, 1), 'Call back', { rank: 2, word: 'Call back', since: local(last.t).day, stage: 'back' });
  if (!last && isObj(mark) && WARM.has(mark.s)) return { do: 'show', rank: 0, word: 'Wants to see it', since: Number.isFinite(mark.t) ? local(mark.t).day : '' };
  const tries = mine.filter((e) => e.k === 'none').length || (isObj(mark) && mark.s ? 1 : 0), lastT = last ? last.t : isObj(mark) && Number.isFinite(mark.t) ? mark.t : now;
  if (!tries) return { do: 'call', rank: 3, word: 'Not called yet', stage: 'new' };
  if (tries >= 2) return { do: 'stop', word: 'Two tries, no answer' };                      // never a third call (docs/COLD_CALLING_RULES.md, trade_scripts cadence)
  return wait(plusWork(local(lastT).day, 2), 'Second try', { rank: 4, word: 'Second try', since: local(lastT).day, stage: 'again' });
}
/** -> { due: the dial's shops in order, all: every shop with its standing } */
export function plan(shops, state, marks, now) {
  const { log } = parseLog(state), M = isObj(marks) ? marks : {}, all = shops.map((s, i) => ({ ...s, i, st: standing(s, log, M[s.id], now) }));
  return { due: all.filter((s) => s.st.do === 'call' || s.st.do === 'show').sort((a, b) => a.st.rank - b.st.rank || a.i - b.i), all };
}

// ---------------------------------------------------------------------------------------------- the weather: a real reason to call today
export function weather(j, cfg, now) {
  const c = isObj(j) && isObj(j.current) ? j.current : {}, d = isObj(j) && isObj(j.daily) ? j.daily : {}, T = Array.isArray(d.time) ? d.time : [], today = local(now).day, num = (a, i) => (Array.isArray(a) && Number.isFinite(a[i]) ? Math.round(a[i]) : null);
  const code = Number(c.weather_code), out = { now: Number.isFinite(c.temperature_2m) ? Math.round(c.temperature_2m) : null, snow: [71, 73, 75, 77, 85, 86].includes(code) ? 1 : 0, rain: (code >= 51 && code <= 67) || (code >= 80 && code <= 82) || code >= 95 ? 1 : 0, line: '', say: '' };
  const rows = T.map((day, i) => ({ day, lo: num(d.temperature_2m_min, i), hi: num(d.temperature_2m_max, i) })).filter((r) => r.day >= today).slice(0, 5), W = cfg.weather;
  if (!W || !rows.length) return out;
  const cold = rows.filter((r) => r.lo != null && r.lo <= W.cold_at).sort((a, b) => a.lo - b.lo || (a.day < b.day ? -1 : 1))[0], hot = rows.filter((r) => r.hi != null && r.hi >= W.hot_at).sort((a, b) => b.hi - a.hi)[0];
  // the day's low is normally its early morning, so it belongs to the night before
  if (cold) { const eve = cold.day > today ? plusDays(cold.day, -1) : today, w = eve === today ? 'tonight' : eve === plusDays(today, 1) ? 'tomorrow night' : dayName(eve) + ' night';
    if (cold.day === today && local(now).min > 600) { const next = rows.filter((r) => r.day > today && r.lo != null && r.lo <= W.cold_at).sort((a, b) => a.lo - b.lo)[0]; if (next) return weather({ current: j.current, daily: { ...d, time: T.map((x) => (x === today ? '0000-00-00' : x)) } }, cfg, now); }
    out.line = `It drops to ${cold.lo}\u00b0 ${w}.`; out.say = `It's going down to ${cold.lo} degrees ${w}.`; out.kind = 'cold'; }
  else if (hot) { const w = dayWord(hot.day, today); out.line = `It hits ${hot.hi}\u00b0 ${/^(today|tomorrow)$/.test(w) ? w : 'on ' + w}.`; out.say = `It's going to be ${hot.hi} degrees ${/^(today|tomorrow)$/.test(w) ? w : 'on ' + w}.`; out.kind = 'hot'; }
  return out;
}

// ---------------------------------------------------------------------------------------------- the words
const fill = (t, v) => String(t).replace(/\{(\w+)\}/g, (_, k) => v[k] || '').replace(/\s+/g, ' ').replace(/ ([.,?!])/g, '$1').trim();
/** one or two short sentences: why this shop, why now. Only from facts */
export function why(shop, st, wx, cfg, today) {
  const W = cfg.why, since = st.since ? dayWord(st.since, today) : '', on = /^(today|tomorrow|yesterday)$/.test(since) || !since ? since : 'on ' + since;
  if (st.do === 'show') return fill(W.show, { on });
  if (st.stage === 'ask') return fill(W.ask, { on });
  if (st.stage === 'back') return fill(W.back, { on });
  if (st.stage === 'again') return fill(W.again, { on });
  const dot = (t) => (/[.!?]$/.test(t) ? t : t + '.'), big = (t) => t.charAt(0).toUpperCase() + t.slice(1), sky = wx.line ? wx.line.replace(/\.$/, '') : '', fact = W.site[shop.site] || W.site.other;
  if (shop.note) return [dot(big(shop.note)), sky ? sky + '.' : W.any].join(' ');
  return sky ? `${sky}, and ${fact}.` : `${big(fact)}. ${W.any}`;
}
export const siteWord = (shop, cfg) => cfg.site_word[shop.site] || shop.town || '';
/** what he reads out, in short paragraphs */
export function opener(shop, st, wx, cfg, me) {
  const S = cfg.say, v = { name: shop.name, me: me || '[your name]', wx: wx.say || '', town: shop.town || cfg.home, setup: usd(cfg.offer.setup), monthly: usd(cfg.offer.monthly) };
  const key = st.do === 'show' ? 'show' : st.stage === 'ask' ? 'ask' : st.stage === 'back' ? 'back' : 'new';
  if (key !== 'new') return S[key].map((t) => fill(t, v));
  return [S.hello, S.fact[shop.site] || S.fact.other, wx.say ? S.need_wx : S.need, S.ask_look].map((t) => fill(t, v));
}
/** the road to the goal, in plain arithmetic: monthly fees only, then what it takes */
export function goal(cfg, n, bot) {
  const o = cfg.offer, mrr = Math.max(Number(bot && bot.mrr) || 0, n.clients * o.monthly), left = Math.max(0, cfg.goal_month - mrr);
  return { mrr, of: cfg.goal_month, pct: Math.min(100, Math.round((mrr / cfg.goal_month) * 100)), more: Math.ceil(left / o.monthly), collected: Number(bot && bot.collected) || 0, own: n.clients > 0 && !(Number(bot && bot.mrr) > 0) };
}
