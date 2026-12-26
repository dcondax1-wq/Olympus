/* TRADING'S ACCOUNTS (h-trading 2026-12-25): "keep the accounts alive" and one line per account between its floor and its goal.
 *   clocksOf(lite, review, now) -> [{ key, name, last, hard, left, sessions }] : MFFU's 7-day clocks, soonest first. The post's own rows (lite.k7,
 *       engine/clock7.py) and the week file (nq/week_review.json weeks[].clock); the newer last fill wins. A stopped bot's post is its paper
 *       twin's (PRACTICE), so the week file speaks first then.
 *   aliveOf(clocks, now, bot, k7) -> { head, sub, big, unit, lvl, note } : the countdown's words. States facts and dates only: it never tells him to do anything.
 *   lanesOf(m, board, now)      -> [{ key, name, room, toGo, goal, at (0..1 between floor and goal), profit, asOf }] : live numbers, else the PC's last report, dated
 * Pure parts run in node (tests/test_ren_trading.py). Text only. */
import { etParts, usd0 } from './home8.js?v=8';
import { SHUT, dayWord as dayComma } from './nqline.js?v=4';

const dayWord = (d) => dayComma(d).replace(',', '');      // 'Mon Dec 28', as on every home screen

const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const obj = (x) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {});
const arr = (x) => (Array.isArray(x) ? x : []);
const isDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(String(s));
const add = (d, n) => new Date(Date.parse(d + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
const gap = (a, b) => Math.round((Date.parse(b + 'T12:00:00Z') - Date.parse(a + 'T12:00:00Z')) / 864e5);
const wd = (d) => new Date(d + 'T12:00:00Z').getUTCDay();
export const trades = (d) => wd(d) >= 1 && wd(d) <= 5 && !SHUT.includes(d);
const ORDER = ['lit', 'atlas', 'b25k_2', 'rapid', 'rapid2'];
const NAME = { lit: '%B 50K', atlas: 'ATLAS 25K', b25k_2: '%B 25K #2', rapid: 'Rapid EOD 25K', rapid2: 'Rapid EOD 25K #2' };
export const nameOf = (k, bot) => String(NAME[k] || k).replace('%B', bot || 'Zlarior');
const PC = { mffu50k_eval: 'lit', lit: 'lit', acct_b: 'atlas', atlas: 'atlas', b25k_2: 'b25k_2', rapid: 'rapid', rapid2: 'rapid2' };
const BOARD = { zlarior: 'lit', atlas: 'atlas', fresh25: 'b25k_2', rapid1: 'rapid', rapid2: 'rapid2' };
const keyOf = (s) => { const n = String(s || '').toLowerCase(); return /atlas/.test(n) ? 'atlas' : /rapid/.test(n) ? (/#\s*2|rapid\s*2/.test(n) ? 'rapid2' : 'rapid') : /25k/.test(n) ? 'b25k_2' : /50k|zlarior/.test(n) ? 'lit' : ''; };
export const isPractice = (lite) => { const p = obj(obj(lite).pc); return p.running === false || String(p.adapter || '').toLowerCase() === 'paper'; };

export function clocksOf(lite, review, nowS) {
  const now = num(nowS) || Date.now() / 1000, today = etParts(now).ymd, by = {};
  const put = (key, last, hard) => { if (!ORDER.includes(key) || !isDay(hard) || gap(today, hard) > 7 || (isDay(last) && last > today)) return; const l = isDay(last) ? last : ''; const o = by[key]; if (!o || (l && l > o.last)) by[key] = { key, last: l, hard }; };
  const wk = arr(obj(review).weeks).find((w) => arr(obj(w).clock).length), week = () => arr(obj(wk).clock).forEach((c) => put(keyOf(obj(c).name), obj(c).last_fill, obj(c).hard));
  const post = (only) => arr(obj(obj(lite).k7).a).forEach((a) => { const k = PC[obj(a).id]; if (k && !(only && by[k])) put(k, obj(a).lf, obj(a).hard); });
  if (isPractice(lite)) { week(); post(true); } else { post(false); week(); }
  return Object.values(by).map((c) => { let n = 0; for (let d = today; d <= c.hard; d = add(d, 1)) if (trades(d) && !(d === today && etParts(now).min >= 1020)) n += 1; return { ...c, left: gap(today, c.hard), sessions: n }; })
    .sort((a, b) => a.hard.localeCompare(b.hard) || ORDER.indexOf(a.key) - ORDER.indexOf(b.key));
}
/* engine/keepalive.py trades 3:33 to 3:48 PM ET on a full day, so 3:15 PM is the last safe moment to have the bot on. CME half days close earlier: no time then. */
const HALF = ['2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-11-26', '2028-01-17'];
export const botOnBy = (d) => (trades(d) && !HALF.includes(d) ? 'Needs the bot on before 3:15 PM ET.' : 'Needs the bot on.');
const list = (a) => (a.length < 2 ? a.join('') : a.length > 3 ? `${a.length} accounts` : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`);
export function aliveOf(clocks, nowS, bot, k7) {
  /* 12-26: a last day to trade today or tomorrow = Home's own line (ren-live.js k7Card, the PC off too), and so is the next one once the report's days are past */
  const K = obj(k7), C = obj(K.card);
  if (C.t && isDay(C.day) && (C.now || (clocks.length && clocks[0].left < 0))) {
    const g = gap(etParts(nowS).ymd, C.day), d = arr(K.days).find((x) => x.date === C.day), who = d && d.names.length <= 3 ? d.names.map((n) => String(n).replace(/^Zlarior/, bot || 'Zlarior')).join(', ') + '.\n' : '';
    return { head: C.t, sub: who + C.s, big: g <= 0 ? 'Today' : String(g), unit: g <= 0 ? '' : g === 1 ? 'day' : 'days', lvl: g <= 1 ? 'warn' : 'ok', note: '' };
  }
  if (!clocks.length) return { head: 'No 7-day clock in the report yet', sub: 'The calendar fills in with the next report.', big: '', unit: '', lvl: 'none', note: '' };
  const f = clocks[0], due = clocks.filter((c) => c.hard === f.hard), who = list(due.map((c) => nameOf(c.key, bot)));
  if (f.left < 0) return { head: `${who}: 7 days were up ${dayWord(f.hard)}`, sub: 'No newer trade is in the report. The MFFU center has the account.', big: '', unit: '', lvl: 'bad', note: '' };
  const one = f.sessions === 1 && f.left > 0 ? `${dayWord(f.hard)} is the only market day left for ${who}.` : '';
  return { head: `${due.length === 1 ? '1 account needs' : due.length + ' accounts need'} a trade by ${dayWord(f.hard)}`, sub: `${due.map((c) => nameOf(c.key, bot)).join(', ')}. ${botOnBy(f.hard)}`, big: f.left === 0 ? 'Today' : String(f.left), unit: f.left === 0 ? '' : f.left === 1 ? 'day' : 'days', lvl: f.left <= 1 ? 'warn' : 'ok', note: one };
}
export function lanesOf(m, board, nowS, bot) {
  const now = num(nowS) || Date.now() / 1000, rows = {}, out = [];
  for (const b of arr(obj(board).accounts)) { const k = BOARD[obj(b).key]; if (k && b.src === 'PC last report' && num(b.src_t) && b.src_t <= now + 600 && now - b.src_t < 10 * 86400) rows[k] = b; }
  for (const k of ORDER) {
    const a = arr(obj(m).accounts).find((x) => x && x.id === k), b = rows[k]; if (!a && !b) continue;
    const fund = k === 'atlas', live = a && !a.asOf, togo = a ? num(a.toGo) : num(b.to_pass), profit = a ? num(a.profit) : num(b.balance) == null ? null : b.balance - (k === 'lit' ? 50000 : 25000);
    let room = a ? num(a.room) : num(b.room), roomT = null; if (room == null && b) { room = num(b.room); roomT = b.src_t; }     // the post has no room for this one: the last report's, dated
    const t = live ? roomT : a ? num(a.srcT) : b.src_t;
    out.push({ key: k, name: nameOf(k, bot), stage: fund ? 'funded' : 'eval', room, toGo: togo, goal: fund ? 'to payout' : 'to pass', profit, at: room == null || togo == null || room + togo <= 0 ? null : Math.max(0, Math.min(1, room / (room + Math.max(0, togo)))), asOf: t || null });
  }
  return out;
}

/* ------------------------------------------------------------------ the page */
const $ = (id) => document.getElementById(id);
const el = (tag, cls, t) => { const e = document.createElement(tag); if (cls) e.className = cls; if (t != null) e.textContent = t; return e; };
const say = (e, s) => { if (e && e.textContent !== s) e.textContent = s; };
/** the calendar: one row per account, a bar of light from its last trade to its last day; today is the bright column, shut days are dim */
export function paintAlive(clocks, nowS, bot, src, k7) {
  const A = aliveOf(clocks, nowS, bot, k7), go = $('trNext'); if (!go) return;
  go.dataset.lvl = A.lvl; if (clocks.length && clocks[0].left <= 3) delete go.dataset.tone; else go.dataset.tone = 'calm';      /* close = the filled accent, as on every home */
  say($('trHead'), A.head); say($('trSub'), String(A.sub || '').replace('. Needs the bot', '.\nNeeds the bot')); say($('trBig'), A.big); say($('trUnit'), A.unit); say($('trNote'), A.note); $('trNote').hidden = !A.note;
  say($('trSrc'), src || ''); const cal = $('trCal'), today = etParts(nowS).ymd, ok = clocks.filter((c) => c.left >= 0), sig = JSON.stringify([clocks, today, bot]); if (cal.dataset.sig === sig) return; cal.dataset.sig = sig; cal.textContent = '';
  cal.closest('details').hidden = !ok.length; if (!ok.length) return;
  const end = ok[ok.length - 1].hard; let from = ok.map((c) => c.last || add(c.hard, -7)).sort()[0]; if (gap(from, end) > 10) from = add(end, -10);
  const n = gap(from, end) + 1, days = Array.from({ length: n }, (_, i) => add(from, i)); cal.style.setProperty('--n', n);
  const hd = el('div', 'tr-days'); hd.setAttribute('aria-hidden', 'true');
  days.forEach((d) => { const s = el('span', (d === today ? 'is-now' : '') + (trades(d) ? '' : ' is-shut')); s.append(el('i', '', 'SMTWTFS'[wd(d)]), el('b', '', String(+d.slice(8)))); hd.appendChild(s); });
  cal.appendChild(hd);
  for (const c of ok) {
    const r = el('div', 'tr-clock'), a = Math.max(0, gap(from, c.last || add(c.hard, -7))), z = gap(from, c.hard), t = gap(from, today), nm = el('p', 'nm'), bar = el('div', 'bar'); r.dataset.lvl = c.left <= 1 ? 'warn' : 'ok';
    nm.append(el('b', '', nameOf(c.key, bot)), el('span', '', `${c.last ? `Traded ${dayWord(c.last).replace(/^\w+, /, '')}, ` : ''}${c.left === 0 ? 'last day today' : `${c.left} day${c.left === 1 ? '' : 's'} left`}`));
    bar.setAttribute('aria-hidden', 'true'); bar.style.setProperty('--a', a); bar.style.setProperty('--z', z); bar.style.setProperty('--t', t); bar.append(el('i', 'run'), el('i', 'rest'), el('i', 'end')); r.append(nm, bar); cal.appendChild(r);
  }
}
/** the line itself (inside a lane's $ link): floor left, goal right, the light = where the account stands */
export function track(l) { const t = el('span', 'tr-track'); t.setAttribute('aria-hidden', 'true'); if (l && l.at != null) t.style.setProperty('--at', l.at.toFixed(4)); else t.classList.add('is-none'); if (l && l.at != null && l.at < 0.2) t.classList.add('is-thin'); t.append(el('i', 'fill'), el('i', 'pt')); return t; }
export const leftWords = (c) => (!c ? '' : c.left < 0 ? '7 days are up' : c.left === 0 ? 'last day today' : `${c.left} day${c.left === 1 ? '' : 's'} left`);
/** the room counted in this account's own losing trades: the average of its last three real stops (trading/trades.json: src live, k STOP, by ak);
 *  0 = no stops known. Said only when it is 3 or fewer. */
const AK = { lit: 'z50k', b25k_2: 'z25k2', atlas: 'atlas25f', rapid: 'rapid25', rapid2: 'rapid2' };
export function lossesOf(l, trades) {
  const s = arr(obj(trades).trades).filter((t) => t && t.src === 'live' && t.k === 'STOP' && t.ak === AK[l.key] && num(t.usd) < 0).sort((a, b) => b.t - a.t).slice(0, 3).map((t) => -t.usd);
  return l.room == null || !s.length ? null : Math.floor(l.room / (s.reduce((a, b) => a + b, 0) / s.length));
}
export const thinWords = (n) => (n == null || n > 3 ? '' : n < 1 ? 'Room for less than 1 losing trade' : `Room for about ${n} losing trade${n === 1 ? '' : 's'}`);
export function paintOthers(lanes, box) {
  const rows = lanes.filter((l) => l.key !== 'lit' && l.key !== 'atlas'), sig = JSON.stringify(rows); if (!box || box.dataset.sig === sig) return; box.dataset.sig = sig; box.textContent = '';
  for (const l of rows) {
    const a = el('a', 'tw-acc tr-lane'); a.href = 'mffu.html'; const h = el('span', 'tr-lh'); h.append(el('b', '', l.name), el('small', '', l.stage), el('span', 'days' + (l.left != null && l.left <= 1 ? ' is-warn' : ''), l.days || ''));
    const f = el('span', 'tr-ends tnum'), cell = (v, k) => { const c = el('span', 'cell'); c.append(el('b', '', v), el('small', 'k', k ? ' ' + k : '')); return c; };
    f.append(l.room == null ? el('span') : cell(usd0(l.room), 'room'), l.toGo != null && l.toGo <= 0 ? cell('At target', '') : cell(usd0(l.toGo), l.goal));
    a.append(h); if (l.thin) a.append(el('span', 'thin', l.thin)); a.append(track(l), f); box.appendChild(a);
  }
}
export const asOfWords = (lanes) => { const t = lanes.map((l) => l.asOf).filter(Boolean).sort()[0]; if (!t) return ''; const e = etParts(t); return `Numbers from ${dayWord(e.ymd)}, ${Math.floor(e.min / 60) % 12 || 12}:${String(e.min % 60).padStart(2, '0')} ${e.min >= 720 ? 'PM' : 'AM'} ET.`; };
