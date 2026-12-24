/* Trading "Two bots, two words" (day-trading2w 2026-12-10, the owner's pick: "I like two bots two words").
 * One word per bot from the PC's live report, Wait -> Watch -> Ready -> In -> Done, one plain sentence why, and the account's $ line.
 * Reads only the live model from ren-live.js (m.pc, m.cards = board.lit / board.atlas of the live report: waiting, trades_today, window,
 * position, on / armed; m.lit, m.atlas, m.accounts, m.yday, m.nq) and Home's shared rules (home8.js) for today's $ and the armed count.
 * Yesterday's $ = the PC's own "yd" (night-ydtruth: NinjaTrader's balance change per account, the morning brief's total), never a sum of trade lists.
 * Conservative by construction:
 *   In     only with an open position in the report (the bot's card, or the PC's own position flag for LIT).
 *   Done   it took its trades for the day and is flat, the bot says "Done for today", or its entry window is over (LIT: 15:30 ET).
 *   Ready  the bot's line shows the sweep AND the trap (inducement ok / setup forming / an armed or tapped limit / ATLAS "Armed (...)").
 *   Watch  the bot's line starts "Swept ..." (a level taken, no trap yet).
 *   Wait   everything else: no sweep yet, outside its hours, market closed, switched off, no report, a report over 30 min old, the PC down
 *          (then the sentence says so, with the age; nothing is invented).
 * wordOf / stepOfText / levelsOf / moneyOf / ydayOf / footerOf / othersOf are pure (tests/test_ren_trading.py runs them in node); start() writes
 * text only (textContent, never HTML from data).
 * HUD (day-hud-trading 2026-12-17): the data panels wear the HUD kit (hud.css / hud.js, window.HUD, optional: the page works without it). Each $
 * card is a .hud-nums row with ONE accent number (Zlarior's "to pass" pink, ATLAS's profit green, red when it is a loss); the footer's accent is
 * the bots' state (green all armed, red a bot down); the other accounts are a green panel whose numbers roll up once when first seen. The
 * one hero motion: nqLineOf(m) = NQ's last 6.5 h of the PC's own 5-minute closes (m.nq.bars), a pink spark drawn on once. A returning visit
 * (ren-live's kept copy, 'ren.raw.v1') rolls the first screen's $ up once; a first visit never does (its numbers land when the report does).
 * Light / dark (2026-12-17, theme.js): the NQ line takes the page's --hud-pink (hud.css: #ff2e7e dark, #c3125a light) and is redrawn at once
 * when the mode flips (<html data-scheme>). */
import { etParts, usd0, usdC, todayOf, pill } from './home8.js?v=5';

export const WORDS = ['Wait', 'Watch', 'Ready', 'In', 'Done'];
export const STALE_S = 30 * 60;               // the PC posts every 15 min: quiet for 30 min = not fresh (pc_feed.js boardOver)
const LIT_FROM = 120, LIT_END = 930, REOPEN = 1080, FRI_CLOSE = 1020;   // ET minutes: LIT entries 02:00-15:30, futures reopen 18:00, Friday close 17:00
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
const WD = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WD3 = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** '9:30 AM' from minutes after midnight (or 'HH', 'MM' strings) */
function hm12(h, m) { const H = Number(h), M = Number(m) || 0; return `${H % 12 || 12}:${String(M).padStart(2, '0')} ${H % 24 >= 12 ? 'PM' : 'AM'}`; }
/** '45 min', '3 h', '2 d' */
export function ageWords(s) { const v = Math.max(0, num(s) || 0); return v < 90 ? '1 min' : v < 3600 ? `${Math.round(v / 60)} min` : v < 86400 ? `${Math.round(v / 3600)} h` : `${Math.round(v / 86400)} d`; }
const addDays = (ymd, n) => { const [y, mo, d] = String(ymd).split('-').map(Number), x = new Date(Date.UTC(y, mo - 1, d + n)); return x.toISOString().slice(0, 10); };
const wdOf = (ymd) => new Date(ymd + 'T12:00:00Z').getUTCDay();
const nextWord = (e) => (e.wd === 5 ? 'Monday' : 'tomorrow');

/* ------------------------------------------------------------------ the bot's own line -> a step */
const READY_RX = /inducement ok|setup forming|limit armed|\btapped at\b|cisd already closed|(?:^|[.:;]\s*)entering\b|\barmed \((?:long|short)\)|\bsignal \((?:long|short)\)/i;
const WATCH_RX = /(?:^|[.:;]\s*)swept\b/i;      // "Swept ..." at the start of a clause; never "... to be swept" (a line still waiting for a sweep)
const DONE_RX = /\bdone for today\b|entry window closed/i;
/** 'ready' | 'done' | 'watch' | '' from what a bot says it waits for (board.<bot>.waiting, cut to 80 characters by the PC report) */
export function stepOfText(text) {
  const s = String(text || '');
  if (READY_RX.test(s)) return 'ready';        // first: one ATLAS member armed while another is done is still a live setup
  if (DONE_RX.test(s)) return 'done';
  if (WATCH_RX.test(s)) return 'watch';
  return '';
}

/* ------------------------------------------------------------------ the levels, in plain words */
const PD = { PDH: "yesterday's high", PDL: "yesterday's low", PWH: "last week's high", PWL: "last week's low", PMH: "last month's high", PML: "last month's low",
  NWOG: 'the weekly opening gap', NDOG: 'the daily opening gap' };
const NAMED = { asia: 'the Asia', tokyo: 'the Tokyo', london: 'the London', frankfurt: 'the Frankfurt', premarket: 'the premarket', 'ny 1st hour': 'the first-hour', 'asia 18-00': 'the evening' };
function plainLevel(raw) {
  const s = String(raw || '').replace(/\s+ok$/i, '').trim();
  if (PD[s.toUpperCase()]) return PD[s.toUpperCase()];
  if (/^equal (highs|lows)$/i.test(s)) return s.toLowerCase();
  const m = /^(.+?) (high|low)$/i.exec(s); if (!m) return '';
  const name = m[1].trim(), side = m[2].toLowerCase();
  if (NAMED[name.toLowerCase()]) return `${NAMED[name.toLowerCase()]} ${side}`;
  const t = /^(?:NY|London|Asia)?\s*(\d{1,2})(?::(\d{2}))?(?:-(\d{1,2})(?::(\d{2}))?)?$/i.exec(name);   // 'NY 08:30', 'NY 08-09', 'NY 09:30-10', 'London 03-04'
  if (!t) return '';
  const a = +t[1], b = t[3] != null ? +t[3] : a, part = (h, mm) => `${h % 12 || 12}${mm ? ':' + mm : ''}`;
  if (a > 23 || b > 23) return '';
  return `the ${part(a, t[2])}${t[3] != null ? '-' + part(b, t[4]) : ''} ${b >= 12 ? 'PM' : 'AM'} ${side}`;
}
/** the levels a line says were swept, in plain words: 'Swept equal highs, NY 08:30 high by 0.62 ATR ...' -> 'equal highs and the 8:30 AM high' ('' when none is readable) */
export function levelsOf(text, max) {
  const m = /\bswept (.+?)(?= by \d| \(|:\s|;|\.(?:\s|$)|$)/i.exec(String(text || ''));
  if (!m) return '';
  const out = [];
  for (const raw of m[1].split(/,\s*|\s+and\s+/)) { const p = plainLevel(raw); if (p && !out.includes(p)) out.push(p); }
  return out.slice(0, max || 2).join(' and ');
}

/* ------------------------------------------------------------------ the word */
const W = (i, line, why) => ({ word: WORDS[i], step: i + 1, line, why });
function nextWindow(text, e) {     // 'next entry window Thu 09:30-11:00 ET' -> { day: 'Thu', at: 'Thu 9:30 AM' / 'today 9:30 AM', today }
  const m = /next entry window (\w{3}) (\d{1,2}):(\d{2})/i.exec(String(text || ''));
  if (!m) return null;
  const today = m[1].slice(0, 3).toLowerCase() === WD3[e.wd].toLowerCase();
  return { today, at: `${today ? 'today' : m[1]} ${hm12(m[2], m[3])}` };
}
function inLine(p, e) {
  const side = p && /^(long|short)$/.test(p.side) ? p.side : '', t = p && num(p.entryT) ? etParts(p.entryT) : null;
  const since = t && t.ymd === e.ymd ? ` since ${hm12(Math.floor(t.min / 60), t.min % 60)}` : '';
  return `In a ${side ? side + ' ' : ''}trade${since}. Its stop and target are set.`;
}
function doneLine(n, acct, e) {
  const v = acct ? num(acct.today) : null;
  return `${n > 1 ? `Took ${n} trades today` : 'Took its trade today'}${v != null ? ': ' + usd0(v, true) : ''}. Flat until ${nextWord(e)}.`;
}

/** key 'lit' | 'atlas', the ren-live model m (or null), now (epoch s) -> { word, step 1-5, line (one plain sentence), why (the rule that chose it) } */
export function wordOf(key, m, nowS) {
  const now = num(nowS) || Date.now() / 1000, e = etParts(now), lit = key === 'lit';
  if (!m || !m.pc || m.pc.state === 'none') return W(0, 'No PC report yet, so no word on this bot.', 'none');
  const pc = m.pc, t = num(pc.t) || num(pc.heardT);
  if (pc.state === 'down' && pc.planned) return W(0, 'The PC is off today on purpose (your choice), so this bot is not trading.', 'off');
  if (pc.state === 'down') return W(0, pc.code === 'DOWN' ? 'The bot is down on the PC.' : pc.code === 'OFF' ? 'The bot is switched off on the PC.'
    : `No word from the PC for ${ageWords(now - (num(pc.heardT) || t || now))}.`, 'down');
  if (!t) return W(0, 'No PC report yet, so no word on this bot.', 'none');
  if (now - t > STALE_S) return W(0, `No fresh PC report (${ageWords(now - t)}).`, 'stale');
  const c = (m.cards && m.cards[key]) || {}, text = String(c.waiting || ''), acct = m[key] || null;
  if (c.position) return W(3, inLine(c.position, e), 'position');
  const n = num(c.tradesToday) || 0, cap = num(c.maxDay) || 1;
  if (n >= cap) return W(4, doneLine(n, acct, e), 'traded');
  const weekend = e.wd === 6 || (e.wd === 0 && e.min < REOPEN) || (e.wd === 5 && e.min >= FRI_CLOSE);
  if (weekend) return W(0, `Market closed for the weekend.${lit ? ' Entries again Monday from 2:00 AM.' : ''}`, 'closed');
  if (/^market closed/i.test(text)) return W(0, 'Market closed today.', 'closed');
  if (c.on === false) return W(0, 'Switched off on the PC, so it places no orders.', 'off');
  if (c.paused) return W(0, 'Paused on the PC, so it places no orders.', 'paused');
  if (c.on && c.armed === false) return W(0, 'On but not armed, so it places no orders.', 'unarmed');
  const step = stepOfText(text), weekday = e.wd >= 1 && e.wd <= 5;
  if (step === 'ready') {
    if (/^entering\b|[.:;]\s*entering\b/i.test(text)) return W(2, 'Entering a trade now.', 'ready');
    if (/\btapped at\b/i.test(text)) return W(2, 'Price reached its order. Waiting for the turn to confirm.', 'ready');
    if (/limit armed/i.test(text)) return W(2, 'Its order is set. It fills if price comes back to it.', 'ready');
    if (/\bsignal \((?:long|short)\)/i.test(text)) return W(2, 'Signal in. It enters on the next candle.', 'ready');
    const lv = levelsOf(text, 1), at = /\bswept at (\d{1,2}):(\d{2})/i.exec(text);
    return W(2, lit ? `Took ${lv || 'a key level'} and the trap is set. Waiting for the turn.` : `Took ${lv || 'a key level'}${at ? ' at ' + hm12(at[1], at[2]) : ''}. Waiting for the turn.`, 'ready');
  }
  if (step === 'done') return W(4, n ? doneLine(n, acct, e) : `No setup today. Back ${nextWord(e)}.`, 'done');
  if (lit && weekday && e.min >= LIT_END && e.min < REOPEN) return W(4, `No setup today. Entries closed at 3:30 PM.`, 'window');
  const nw = !lit && c.window && !c.window.open ? nextWindow(c.window.text, e) : null;
  if (!lit && weekday && c.window && !c.window.open && e.min >= 570 && e.min < REOPEN && (!nw || !nw.today)) return W(4, `No setup in its hours today.${nw ? ' Next: ' + nw.at + '.' : ''}`, 'window');
  if (step === 'watch') {
    const lv = levelsOf(text, 2) || 'a key level';
    if (/\bneeds >=|\bfurther\b/i.test(text)) return W(1, `Poked through ${lv}. It needs a deeper push first.`, 'watch');   // swept, not deep enough yet
    if (/run of candles/i.test(text)) return W(1, `Took ${lv}. Waiting for the setup to form.`, 'watch');
    return W(1, `Took ${lv}. Waiting for the ${lit ? 'trap' : 'turn'}.`, 'watch');
  }
  if (lit && (e.min >= REOPEN || e.min < LIT_FROM)) return W(0, 'Entries start at 2:00 AM ET.', 'early');
  if (nw) return W(0, `Outside its hours. Next window ${nw.at}.`, 'hours');
  if (!text && !c.has) return W(0, 'The PC report has no line for this bot yet.', 'noline');
  return W(0, "Price hasn't reached a key level yet.", 'wait');
}

/* ------------------------------------------------------------------ the $ lines */
/** [{ v, k }] for the bot's account: LIT '$1,435 to pass · $1,486 room'; ATLAS (sim-funded, MFFU counts from $0) '$635 profit · $715 to payout · $752 room' */
export function moneyOf(key, m) {
  const a = m && m[key] ? m[key] : null, go = a ? num(a.toGo) : null;
  if (key === 'lit') return [go != null && go <= 0 ? { v: 'Target', k: 'reached' } : { v: usd0(go), k: 'to pass' }, { v: usd0(a ? a.room : null), k: 'room' }];
  return [{ v: usd0(a ? a.profit : null), k: 'profit' }, go != null && go <= 0 ? { v: 'Payout', k: 'ready' } : { v: usd0(go), k: 'to payout' }, { v: usd0(a ? a.room : null), k: 'room' }];
}

/** today's CME trading date by the 18:00 ET roll (the PC's morning_brief.trading_date): Tue 8 PM = Wed; Sat / Sun before 6 PM = that day */
export function tradingDate(nowS) { const e = etParts(num(nowS) || Date.now() / 1000); return e.min >= REOPEN ? addDays(e.ymd, 1) : e.ymd; }
const dayLabel = (d, today) => (d === addDays(today, -1) ? 'Yesterday' : WD[wdOf(d)]);
/** the session before today's (the weekday before tradingDate) and its label: 'Yesterday', else the day's name (Monday -> 'Friday';
 *  after the 6 PM roll the day that just closed: Tue 8 PM -> 'Tuesday'). A CME holiday is not known here: the PC's own day decides (ydayOf) */
export function prevDay(nowS) {
  const now = num(nowS) || Date.now() / 1000;
  let d = addDays(tradingDate(now), -1); while ([0, 6].includes(wdOf(d))) d = addDays(d, -1);
  return { ymd: d, label: dayLabel(d, etParts(now).ymd) };
}
/** YESTERDAY (night-ydtruth): the PC's "yd" (m.yday: the morning brief's total = NinjaTrader's balance change per account), never a sum of trade
 *  lists (they undercount: Dec 9 -$672 vs -$1,094). Shown only for the right day: the session before today's, or the PC's day worked out on
 *  today's trading date (a CME holiday in between: Mon after Christmas -> Thursday). 'b' = every account by its balance; 'm' = some from their
 *  trade list ('≈'); 't' (no NinjaTrader day: the trade lists only), missing or another day = '—'.  -> { ymd, label, text, src } */
export function ydayOf(m, nowS) {
  const now = num(nowS) || Date.now() / 1000, p = prevDay(now), T = tradingDate(now), y = m && m.yday;
  const day = y && /^\d{4}-\d{2}-\d{2}$/.test(String(y.day)) ? y.day : '';
  const right = day && (day === p.ymd || (y.from === T && day < T && day >= addDays(T, -7)));
  if (!right || num(y.usd) == null || !(y.src === 'b' || y.src === 'm')) return { ymd: p.ymd, label: p.label, text: '—', src: right ? String(y.src || '') : '' };
  return { ymd: day, label: dayLabel(day, etParts(now).ymd), text: (y.src === 'm' ? '≈' : '') + usd0(y.usd, true), src: y.src };
}
/** the footer row: TODAY (Home's rule: NinjaTrader's realized + open, else the bot's record), YESTERDAY (ydayOf), BOTS (the armed count) */
export function footerOf(m, nowS) {
  const y = ydayOf(m, nowS), b = m ? pill(m) : { text: '—', lvl: 'wait' };
  return { today: m ? usdC(todayOf(m), true) : '—', yLabel: y.label, yday: y.text, bots: b.text, lvl: b.lvl };
}
/** the other accounts (Zlarior 25K #2, the Rapids ...) as small rows: name + '$X to pass · +$Y since start' */
export function othersOf(m, bot) {
  return (m && Array.isArray(m.accounts) ? m.accounts : []).filter((a) => a && a.id !== 'lit' && a.id !== 'atlas').map((a) => ({
    name: String(a.bot === 'lit' ? String(a.name).replace(/^Zlarior/, bot || 'Zlarior') : a.name || '').slice(0, 32),
    go: num(a.toGo) == null ? '—' : a.toGo > 0 ? `${usd0(a.toGo)} ${a.goalWord || 'to go'}` : a.kind === 'funded' ? 'Payout ready' : 'At target',
    pl: num(a.profit) == null ? '' : `${usd0(a.profit, true)} since start` }));
}
/** the top line: 'NQ 26,682' and '11:35 AM ET' */
export function topOf(m, nowS) {
  const e = etParts(num(nowS) || Date.now() / 1000), p = m && m.nq ? num(m.nq.price) : null;
  return { px: p == null ? 'NQ —' : 'NQ ' + p.toLocaleString('en-US', { maximumFractionDigits: 0 }), clock: `${hm12(Math.floor(e.min / 60), e.min % 60)} ET` };
}
/** how old the PC report is, in words */
export function ageOf(m, nowS) {
  const now = num(nowS) || Date.now() / 1000, t = m && m.pc ? num(m.pc.heardT) : null;
  return t ? `PC report ${now - t < 90 ? 'just now' : ageWords(now - t) + ' ago'}` : 'No PC report yet';
}

/** the NQ line (HUD spark): the last 6.5 h (78 bars, the NQ chart's first view) of the PC's 5-minute closes, lifted off their low so the
 *  spark (scaled to its max) shows the move; [] with fewer than 2 bars. Only the PC's own bars, never a made-up point. */
export const NQ_BARS = 78;
export function nqLineOf(m) {
  const bars = m && m.nq && Array.isArray(m.nq.bars) ? m.nq.bars : [];
  const c = bars.slice(-NQ_BARS).map((b) => (Array.isArray(b) ? num(b[4]) : null)).filter((v) => v != null);
  if (c.length < 2) return [];
  const lo = Math.min(...c), hi = Math.max(...c), lift = (hi - lo) * 0.08 || 1;
  return c.map((v) => v - lo + lift);
}

/* ------------------------------------------------------------------ the page (text only) */
const $ = (id) => document.getElementById(id);
function text(e, s) { if (e && e.textContent !== s) e.textContent = s; }
function el(tag, cls, t) { const e = document.createElement(tag); if (cls) e.className = cls; if (t != null) e.textContent = t; return e; }
const botName = () => (typeof window !== 'undefined' && window.OLYMPUS_NAMES && window.OLYMPUS_NAMES.bot) || 'Zlarior';
const hud = () => (typeof window !== 'undefined' && window.HUD) || null;
const PINK = '#ff2e7e';
/** the NQ line's colour in the current light / dark mode: the page's HUD pink (hud.css --hud-pink), else the kit's own */
function pinkNow() {
  try { const v = getComputedStyle(document.body).getPropertyValue('--hud-pink').trim(); return /^#[0-9a-f]{6}$/i.test(v) ? v : PINK; } catch (e) { return PINK; }
}

function paintBot(key, m, now) {
  const box = document.querySelector(`[data-tw="${key}"]`); if (!box) return;
  const w = wordOf(key, m, now);
  box.setAttribute('data-step', String(w.step)); box.classList.remove('is-loading');
  text(box.querySelector('.tw-step'), `${w.step} of 5`);
  const word = box.querySelector('.tw-word');
  if (word.textContent !== w.word + '.') { word.textContent = w.word + '.'; word.classList.remove('tw-new'); void word.offsetWidth; word.classList.add('tw-new'); }
  text(box.querySelector('.tw-line'), w.line);
  const mo = box.querySelector('.tw-money'), parts = moneyOf(key, m), sig = parts.map((x) => x.v + ' ' + x.k).join(' · ') + '. Open the MFFU center.';
  if (mo.getAttribute('aria-label') !== sig) {                      // rebuilt only when a number changes (it was rebuilt on every draw)
    mo.textContent = '';
    parts.forEach((x, i) => {    // HUD: one .hud-num per number (big mono $ over a small label); the first is the panel's one accent
      if (i) mo.appendChild(el('span', 'dot', ' · '));
      const c = el('span', 'cell hud-num c' + i + (i === 0 && x.v !== '—' ? ' is-accent' : ''));
      c.append(el('b', 'tnum', x.v), el('small', 'k', ' ' + x.k)); mo.appendChild(c);
    });
    if (key === 'atlas') { const loss = /^[−-]/.test(parts[0].v); mo.classList.toggle('hud-red', loss); mo.classList.toggle('hud-green', !loss); }   // money up green, a loss red
    mo.setAttribute('aria-label', sig);
  }
}
/* the NQ line: drawn on once; a new set of bars redraws it quickly on a fresh canvas (the kit keeps one resize watcher per canvas);
   a light / dark flip redraws it at once in the new pink (quick) */
let nqSig = '', nqDrawn = false;
function paintNq(m, quick) {
  let cv = $('twNq'); const H = hud();
  if (!cv || !H || !m) return;
  const v = nqLineOf(m), sig = v.join(',');
  if (v.length < 2 || sig === nqSig) return;                        // no bars yet (ren-live's early fill, draw(null)): keep the line it has
  nqSig = sig;
  if (nqDrawn) { const c = cv.cloneNode(false); cv.replaceWith(c); cv = c; }
  cv.classList.add('is-on');
  H.spark(cv, v, { color: pinkNow(), ms: quick ? 1 : nqDrawn ? 320 : 1100 }); nqDrawn = true;
}
let lastM = null;
/** draw from the live model m (or the last one; null before any report) */
export function draw(m) {
  if (m) lastM = m;
  const M = lastM, now = Date.now() / 1000, bot = botName();
  text($('twLitName'), bot);
  const tp = topOf(M, now); text($('twPx'), tp.px); text($('twClock'), tp.clock);
  if (M || draw.giveUp) { paintBot('lit', M, now); paintBot('atlas', M, now); }
  const f = footerOf(M, now);
  text($('twToday'), f.today); text($('twYdayK'), f.yLabel); text($('twYday'), f.yday); text($('twBots'), f.bots);
  const bl = $('twBots'); if (bl) bl.setAttribute('data-lvl', f.lvl);
  const ft = bl && bl.closest ? bl.closest('.tw-foot') : null;
  if (ft) { ft.classList.toggle('hud-green', f.lvl === 'ok'); ft.classList.toggle('hud-red', f.lvl === 'bad'); }   // the footer's one accent: the bots
  paintNq(m);
  text($('twAge'), M ? ageOf(M, now) : draw.giveUp ? 'No PC report yet' : 'Checking the PC report…');
  const box = $('twOthers');
  if (box) {
    const rows = othersOf(M, bot), sig = JSON.stringify(rows);
    if (box.getAttribute('data-sig') !== sig) {
      box.setAttribute('data-sig', sig); box.textContent = '';
      if (!rows.length) box.appendChild(el('p', 'tw-msg hud-log', M ? 'No other account in the PC report.' : 'Waiting for the PC report…'));
      for (const r of rows) {      // HUD: the $ roll up once when the panel is first seen (hud.js [data-hud-roll]); a gain is the green accent
        const a = el('a', 'tw-acc'); a.href = 'mffu.html'; const go = el('span', 'go tnum', r.go); go.setAttribute('data-hud-roll', '');
        a.append(el('span', 'nm', r.name), go);
        if (r.pl) { const pl = el('span', 'pl tnum' + (/^\+/.test(r.pl) ? ' is-up' : ''), r.pl); pl.setAttribute('data-hud-roll', ''); a.appendChild(pl); }
        box.appendChild(a);
      }
    }
  }
}
draw.giveUp = false;
/** wire the page: the live model as it lands ('ren:data'), the clock and the ages every 30 s; no report in 20 s = say so */
export function start() {
  const H = hud();
  let rollFirst = false;      // a returning visit: ren-live draws its kept copy first ('ren.raw.v1'), so the first $ can roll up once
  try { rollFirst = !!(H && (sessionStorage.getItem('ren.raw.v1') || localStorage.getItem('ren.raw.v1'))); } catch (e) { rollFirst = false; }
  addEventListener('ren:data', (ev) => {
    draw(ev.detail);
    if (rollFirst && ev.detail) {
      rollFirst = false;
      for (const e of document.querySelectorAll('.tw-money b, #twToday, #twYday')) { e.setAttribute('data-hud-roll', ''); H.roll(e); }
    }
  });
  const R = window.REN; draw(R && R.last && R.last.m ? R.last.m : null);
  if (H) H.observe(document);                                     // every HUD panel scans in once when first seen
  try {                                                           // the light / dark switch: the NQ line in the new mode's pink
    new MutationObserver(() => { if (lastM && nqDrawn) { nqSig = ''; paintNq(lastM, true); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  } catch (e) { /* no observer: the next report redraws it */ }
  setTimeout(() => { if (!lastM) { draw.giveUp = true; draw(null); } }, 20000);
  setInterval(() => { if (!document.hidden) draw(null); }, 30000);
}
if (typeof window !== 'undefined' && typeof document !== 'undefined' && document.querySelector('[data-tw]')) start();
