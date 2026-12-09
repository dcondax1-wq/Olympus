// DASH v5 lane "cockpit" (2026-12-03): THE LIVE TRADE COCKPIT, the card the owner stares at while a trade is on.
// ES module (like nq.js). window.NQX.cockpit.mount(el, ctx) with ctx = {feed, base, demo}; or any element with data-nqx="cockpit" mounts itself.
//   model(input, nowS)  pure: input = {post (the PC's le-bars chart post), lite (the PC's status post), brief (brief.json)} -> what the card shows
//   one card per trade signal: the 50K and the 25K #2 take the same LIT signal, so they share a card with $ per account.
// Where the numbers come from (never made up): the open trades (side, size, entry, stop, target, opened) = the chart post's "open" rows
// (tools/pc_report.py pack_bars, the same post the chart draws); the live price = the newer of the chart's last bar close and the PC's
// status-post price (nqbars.pcNow, the chart's own rule); 1R = |entry - stop| while the stop is where it started, else the PC glance's risk $
// (pc.glance bots[].pos.risk_usd); the VIX band = brief.json market.vix. $ = points x contracts x $2 (MNQ, livecore.js PT_USD).
// The price's age is always on screen; after 2 minutes it freezes with a STALE badge. BLITZ never shows. Read only: sends nothing, stores nothing.
import * as B from './nqbars.js?v=b4';

export const PT_USD = 2;              // MNQ: $2 a point a contract (the bots trade micros); a row that names its instrument wins (insOf)
const AT_ID = { z50k: 'mffu50k_eval', z25k2: 'b25k_2', atlas25f: 'atlas', rapid: 'rapid', rapid25: 'rapid', rapid2: 'rapid2', rapid3: 'rapid3' };   // chart key -> the PC's id (nqbars AT_K, reversed)
/** $ a point a contract + the words, from a row's own instrument field (ins / sym); none = MNQ, labelled so */
export function insOf(r) { const v = String((isObj(r) && (r.ins || r.sym)) || '').toUpperCase();
  return /^NQ/.test(v) ? { pv: 20, unit: 'minis (NQ)', said: true } : { pv: PT_USD, unit: 'micros (MNQ)', said: /^MNQ/.test(v) }; }
export const TICK = 0.25;
export const LIVE_S = 120;            // the price is LIVE for 2 minutes (the owner's rule), then shows its time and age in gold
export const STALE_S = 1200;          // lead 12-03: red STALE (and the bead freezes) only after 20 min: the PC posts every ~15 min, normal spacing is not red
export const BANK_R = 8;              // LIT banks at 8R (CLAUDE.md: one target, VIX band, banked at 8R)
export const BE_OFF = 1.25;           // LIT breakeven + costs: at +1R the stop goes to entry + 1.25 pts (5 ticks; live_model_lit.json be_off, STRATEGY.md section 8)
const WINDOWS = [{ id: 'london', label: 'London', from: 120, to: 480 }, { id: 'ny', label: 'New York', from: 480, to: 930 }];   // = nqgoals.js ENTRY
const LIT_KEYS = { z50k: 1, z25k2: 1, rapid: 1, rapid25: 1, rapid2: 1, rapid3: 1 };   // w8-rapidtonight: Rapid #2 / #3 (2026-12-03)
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = B.num;
const hidden = (k, a) => /^(acctc|acctrb)/i.test(k) || /blitz/i.test(String(k)) || (isObj(a) && /blitz/i.test(String(a.bot || '') + ' ' + String(a.name || '')));

// ------------------------------------------------------------------------------------------------ words
export const money = (v) => B.money(v);
export const moneyS = (v) => B.moneyS(v);
export const px = (v) => B.px(v);
export const pts = (v) => { const n = num(v); return n == null ? '-' : `${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} pts`; };
export const rTxt = (v) => { const n = num(v); return n == null ? '-' : `${n >= 0.05 ? '+' : n <= -0.05 ? '-' : ''}${Math.abs(n).toFixed(1)}R`; };
const rS = (v) => (Math.abs(v - Math.round(v)) < 0.05 ? `${v > 0.05 ? '+' : v < -0.05 ? '-' : ''}${Math.abs(Math.round(v))}R` : rTxt(v));
export function dur(s) {
  const n = Math.max(0, Math.floor(num(s) || 0));
  if (n < 60) return `${n} s`;
  if (n < 3600) return `${Math.floor(n / 60)} min ${String(n % 60).padStart(2, '0')} s`;
  const h = Math.floor(n / 3600), m = Math.floor((n % 3600) / 60);
  return h >= 24 ? `${Math.floor(h / 24)} d ${h % 24} h` : `${h} h ${String(m).padStart(2, '0')} min`;
}
export function ageShort(s) {
  const n = Math.max(0, Math.floor(num(s) || 0));
  if (n < 60) return `${n} s old`;
  if (n < 3600) return `${Math.floor(n / 60)} min old`;
  if (n < 86400) return `${Math.floor(n / 3600)} h ${Math.floor((n % 3600) / 60)} min old`;
  return `${Math.floor(n / 86400)} d old`;
}

// ------------------------------------------------------------------------------------------------ the next entry window (ET)
export function nextWindow(nowS, done) {
  const p = B.et(nowS); if (!p) return { open: false, text: '' };
  const mod = +p.hm.slice(0, 2) * 60 + +p.hm.slice(3), wd = p.wd;          // 0 = Sun
  const weekend = wd === 6 || (wd === 0 && mod < 1080) || (wd === 5 && mod >= 1020);
  const hm = (m) => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const d = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`);
  const inW = !weekend && WINDOWS.find((w) => mod >= w.from && mod < w.to);
  if (inW && !done) return { open: true, label: inW.label, leftMin: inW.to - mod, spanMin: inW.to - inW.from, at: hm(inW.to), text: `${inW.label} window open now, until ${hm(inW.to)} ET (${d(inW.to - mod)} left)` };
  let add = mod < 120 && !done ? 120 - mod : 1440 - mod + 120;
  if (wd === 5 && (mod >= 930 || done)) add += 2 * 1440; else if (wd === 6) add += 1440;
  if (done) {      // the bot finished today: its next entries are the next weekday's London 02:00 (Fri -> Mon; the CME reopens Sun 18:00 ET)
    const day = add < 1440 + 120 && wd !== 5 && wd !== 6 ? 'tomorrow' : 'Monday';
    return { open: false, done: true, label: 'London', inMin: add, day,
      text: `${done} done for today; next entries ${day} 02:00 ET (in ${d(add)})${day === 'Monday' ? '. The market reopens Sunday 18:00 ET' : ''}` };
  }
  const when = add < 1440 ? `in ${d(add)}` : 'on Monday';
  return { open: false, label: 'London', text: `Next entry window: London 02:00 ET (${when})`, inMin: add, day: add < 1440 ? (mod < 120 ? 'today' : 'tomorrow') : 'Monday' };
}

// ------------------------------------------------------------------------------------------------ the model (pure)
function names(post) {
  const out = {};
  for (const a of B.ACCTS) if (a.k !== 'all') out[a.k] = { k: a.k, name: a.name, tag: a.tag, bot: a.bot };
  const ac = isObj(post && post.ac) ? post.ac : {};
  for (const k of Object.keys(ac)) {
    if (!/^[a-z0-9_]{1,24}$/.test(k)) continue;
    const v = Array.isArray(ac[k]) ? ac[k] : [];
    const label = String(v[0] || '').replace(/[<>]/g, '').slice(0, 32), bot = String(v[1] || '').toUpperCase().slice(0, 8);
    out[k] = { k, name: (out[k] && out[k].name) || label || `Account ${k}`, tag: (out[k] && out[k].tag) || (label || k).slice(0, 10), bot: bot || (out[k] && out[k].bot) || '' };
  }
  return out;
}
const botOf = (k, A) => String((A[k] && A[k].bot) || (LIT_KEYS[k] ? 'LIT' : /^atlas/.test(k) ? 'ATLAS' : '')).toUpperCase();

/** the live price: the newer of the last bar's close (time = the bar's close) and the PC's status-post price */
export function livePrice(bars, pc, nowS) {
  const c = [];
  if (bars && bars.length) { const b = bars[bars.length - 1]; c.push({ px: b[4], t: Math.min(nowS, b[0] + B.TF), src: 'bar', srcText: `NinjaTrader 5-min bar ${B.hm(b[0], nowS)}` }); }
  if (pc && num(pc.px) != null && num(pc.t) != null && pc.t <= nowS + B.SKEW_S) c.push({ px: num(pc.px), t: num(pc.t), src: 'pc', srcText: 'the PC\'s status report' });
  const best = c.sort((a, b) => b.t - a.t)[0];
  if (!best) return null;
  const age = Math.max(0, nowS - best.t);
  return { ...best, age, live: age <= LIVE_S, stale: age > STALE_S };
}

function glanceRisk(lite, bot) {
  const g = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null;
  const b = g ? arr(g.bots).find((x) => isObj(x) && String(x.id || '').toLowerCase() === bot.toLowerCase()) : null;
  const r = b && isObj(b.pos) ? num(b.pos.risk_usd) : null;
  return r != null && r > 0 ? r : null;
}

/** the bot's own state in the PC glance: {text, age} when it says it is done for today (same ET day, <= 6 h old), else null */
/** per-bot state for the flat rings, from the PC glance only (LIT + ATLAS only): {id, name, on, armed, done, wait, age}; [] when absent / old */
export function botStates(lite, nowS) {
  const g = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null, t = g ? num(g.t) : null;
  if (!g || t == null || nowS - t > 6 * 3600) return [];
  return arr(g.bots).filter((b) => isObj(b) && /^(lit|atlas)$/i.test(String(b.id || ''))).map((b) => {
    const id = String(b.id).toLowerCase(), d = doneToday(lite, id, nowS);
    // ONE armed source (lead 12-03): the PC's ar block [on, armed] wins over the glance; armed in config but the PC bot stopped
    // (pc.running false) or the lane off (ar[0] 0) = "armed · off now", never a bare "armed" (QA 12-03: NinjaTrader closed)
    const a = isObj(lite.ar) && Array.isArray(lite.ar[id]) ? lite.ar[id] : null;
    const on = a ? !!a[0] : b.on == null ? null : !!b.on, armed = a ? !!a[1] : b.armed == null ? null : !!b.armed;
    const offNow = lite.pc.running === false || (a ? !a[0] : false);
    return { id, name: id === 'lit' ? 'LIT' : 'ATLAS', on: offNow ? false : on, armed, offNow, done: !!d,
      wait: String(b.wait || b.stage || '').replace(/[<>]/g, '').slice(0, 90), age: Math.max(0, nowS - t) };
  });
}
export function doneToday(lite, bot, nowS) {
  const g = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null, t = g ? num(g.t) : null;
  const b = g ? arr(g.bots).find((x) => isObj(x) && String(x.id || '').toLowerCase() === String(bot).toLowerCase()) : null;
  const sameDay = (tt) => { const x = B.et(tt), n = B.et(nowS); return tt != null && nowS - tt <= 6 * 3600 && !!x && !!n && x.day === n.day; };
  const txt = b && sameDay(t) ? [b.stage, b.wait].map((x) => String(x || '')).find((x) => /done for today/i.test(x)) : null;
  if (txt) return { text: txt.replace(/[<>]/g, '').slice(0, 80), age: Math.max(0, nowS - t) };
  // fallback (a post with no glance block): the core post's model_state line "LIT: done for today (STOP -1.02R, $-213); 1 trade a day", same ET day as the post
  const L = isObj(lite) ? lite : {}, pt = num(L.t), ms = [L.model_state, isObj(L.pc) ? L.pc.model_state : null];
  const want = new RegExp('^\\s*' + String(bot).replace(/[^A-Za-z0-9]/g, '') + '\\s*:', 'i');
  for (const m of ms) for (const line of (Array.isArray(m) ? m : [m]).map((x) => String(x == null ? '' : x)).join('\n').split('\n')) {
    if (want.test(line) && /done for today/i.test(line) && sameDay(pt)) return { text: line.trim().replace(/[<>]/g, '').slice(0, 90), age: Math.max(0, nowS - pt) };
  }
  return null;
}
/** NinjaTrader's own realized $ today for these chart keys (the PC's nt block, rows [l4, id, p, u, c, r, dt]); null unless every one is known today */
export function ntDay(lite, keys, nowS) {
  const nt = isObj(lite) && isObj(lite.nt) ? lite.nt : null, T = nt ? num(nt.t) : null;
  if (!nt || T == null) return null;
  const a = B.et(T), n = B.et(nowS); if (!a || !n || a.day !== n.day) return null;
  let sum = 0;
  for (const k of keys) {
    const id = AT_ID[k], row = id ? arr(nt.a).find((r) => Array.isArray(r) && String(r[1] || '') === id) : null, v = row ? num(row[5]) : null;
    if (v == null) return null; sum += v;
  }
  return { usd: sum, age: Math.max(0, nowS - T) };
}

/** the real price path between two times from the chart post's 5-min bars: [[t, close], ...] (max 120 points), the live price appended */
export function pathOf(bars, t0, t1, live) {
  const out = [];
  if (!Array.isArray(bars) || !bars.length || num(t0) == null) return out;
  const end = num(t1) != null ? t1 : Infinity;
  for (const b of bars) { const tc = b[0] + B.TF; if (tc >= t0 && b[0] <= end) out.push([Math.min(tc, end), b[4]]); }
  if (live && num(live.px) != null && num(live.t) != null && live.t > (out.length ? out[out.length - 1][0] : t0) && live.t <= end) out.push([live.t, live.px]);
  const step = Math.ceil(out.length / 120); return step > 1 ? out.filter((x, i) => i % step === 0 || i === out.length - 1) : out;
}

export function vixNote(brief, nowS) {
  const v = isObj(brief) && isObj(brief.market) && isObj(brief.market.vix) ? brief.market.vix : null;
  if (!v || num(v.value) == null) return null;
  const mv = num(v.day_move_pts), built = Date.parse(String(brief.built_at || '')) / 1000;
  return { value: num(v.value), band: String(v.band || '').slice(0, 16), move: mv, date: String(v.date || '').slice(0, 10),
    age: Number.isFinite(built) ? Math.max(0, nowS - built) : null,
    text: `VIX ${num(v.value).toFixed(1)}${v.band ? ` (${String(v.band).slice(0, 16)})` : ''}${mv != null ? `: one VIX day move = ${Math.round(mv)} pts` : ''}. The LIT target is that move, at least 1.5R, banked at ${BANK_R}R.` };
}

/** input {post, lite, brief}; nowS seconds -> {state: none | open | flat, price, cards[], last, next, vix, asOf} */
export function model(input, nowS) {
  const now = num(nowS) != null ? num(nowS) : Date.now() / 1000;
  const I = isObj(input) ? input : {}, post = isObj(I.post) ? I.post : null, lite = isObj(I.lite) ? I.lite : null;
  const bars = post ? B.unpack(post) : [], A = names(post);
  const price = livePrice(bars, I.pc || B.pcNow(lite), now);
  const pcAge = lite && num(lite.t) != null ? Math.max(0, now - num(lite.t)) : null;
  const vix = vixNote(I.brief, now), done = doneToday(lite, 'lit', now), next = nextWindow(now, done ? 'LIT' : '');
  const postT = bars.length ? bars[bars.length - 1][0] + B.TF : null;
  if (!post || !bars.length) return { at: now, pcAge, state: 'none', price, cards: [], last: null, next, vix, done, postT: null };
  const ok = (r) => isObj(r) && /^[a-z0-9_]{1,24}$/.test(String(r.k || '')) && !hidden(r.k, A[r.k]) && num(r.e) != null && num(r.t) != null;
  const opens = arr(post.open).filter(ok).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: Math.max(1, Math.round(num(r.q) || 1)), t: num(r.t), e: num(r.e),
    sl: num(r.sl), tp: num(r.tp), be: !!r.be, bot: botOf(r.k, A), ins: insOf(r) }));
  // one card per signal: same bot, same side, opened within 10 minutes (the 50K + 25K #2 LIT pair)
  const groups = [];
  for (const r of opens.sort((a, b) => a.t - b.t)) {
    const g = groups.find((x) => x.bot === r.bot && r.bot && x.s === r.s && Math.abs(x.t - r.t) <= 600);
    if (g) g.rows.push(r); else groups.push({ bot: r.bot, s: r.s, t: r.t, rows: [r] });
  }
  const cards = groups.map((g) => { const c = card(g, A, price, lite, vix, now); c.path = [[g.t, c.entry]].concat(pathOf(bars, g.t, null, price)); return c; });
  const closed = arr(post.closed).filter((r) => ok(r) && num(r.xt) != null).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: num(r.q), t: num(r.t), xt: num(r.xt),
    e: num(r.e), x: num(r.x), usd: num(r.usd), r: num(r.r), why: String(r.why || '').toUpperCase().slice(0, 12), bot: botOf(r.k, A) })).sort((a, b) => b.xt - a.xt);
  let last = null;
  if (closed.length) {
    const h = closed[0], rows = closed.filter((r) => r.bot === h.bot && r.s === h.s && Math.abs(r.t - h.t) <= 600);
    const tot = rows.reduce((s, r) => s + (r.usd || 0), 0);
    last = { side: h.s > 0 ? 'LONG' : 'SHORT', bot: h.bot, why: B.whyText(h.why), xt: h.xt, when: B.hm(h.xt, now), ago: Math.max(0, now - h.xt), usd: Math.round(tot * 100) / 100,
      r: h.r, exit: h.x, sign: tot > 0.5 ? 'pos' : tot < -0.5 ? 'neg' : '',
      accts: rows.map((r) => ({ k: r.k, name: (A[r.k] && A[r.k].name) || r.k, tag: (A[r.k] && A[r.k].tag) || r.k, usd: r.usd, r: r.r, q: r.q })),
      entry: h.e, t: h.t, dir: h.s, path: [[h.t, h.e]].concat(pathOf(bars, h.t, h.xt, null)).concat(h.x != null ? [[h.xt, h.x]] : []),
      nt: B.et(h.xt) && B.et(now) && B.et(h.xt).day === B.et(now).day ? ntDay(lite, rows.map((r) => r.k), now) : null };
  }
  return { at: now, pcAge, bots: botStates(lite, now), state: cards.length ? 'open' : 'flat', price, cards, last, next, vix, done, postT, postAge: postT != null ? Math.max(0, now - postT) : null };
}

function card(g, A, price, lite, vix, now) {
  const lead = g.rows[0], dir = g.s, e = lead.e, sl = lead.sl, tp = lead.tp, P = price ? price.px : null;
  const moved = g.rows.some((r) => r.be) || (sl != null && (dir > 0 ? sl >= e : sl <= e));
  // 1R in points: the stop's distance while it is where it started; after a move, the PC glance's risk $ for the lead account's size
  let riskPts = null, riskSrc = '';
  if (!moved && sl != null && Math.abs(e - sl) >= TICK) { riskPts = Math.abs(e - sl); riskSrc = 'stop'; }
  else { const rk = glanceRisk(lite, g.bot); if (rk != null) { riskPts = rk / (lead.q * lead.ins.pv); riskSrc = 'glance'; } }
  const toR = (p) => (riskPts && p != null ? ((p - e) * dir) / riskPts : null);
  const nowR = toR(P), stopR = toR(sl), tgtR = toR(tp);
  const accts = g.rows.map((r) => {
    const per = r.q * r.ins.pv, open = P != null ? (P - r.e) * dir * per : null;
    return { k: r.k, name: (A[r.k] && A[r.k].name) || `Account ${r.k}`, tag: (A[r.k] && A[r.k].tag) || r.k, q: r.q, e: r.e, per,
      open, risk: riskPts ? riskPts * per : null, toStop: r.sl != null && P != null ? Math.abs(P - r.sl) * per : null,
      atStop: r.sl != null ? (r.sl - r.e) * dir * per : null, atTarget: r.tp != null ? (r.tp - r.e) * dir * per : null, toTarget: r.tp != null && P != null ? Math.abs(r.tp - P) * per : null };
  });
  const sum = (f) => accts.reduce((s, a) => (a[f] == null || s == null ? null : s + a[f]), 0);
  const q = accts.reduce((s, a) => s + a.q, 0);
  // the ladder: stop -1R ... entry 0 ... the target (1 rung per R; every 2R past 10)
  let rungs = [];
  if (riskPts) {
    const top = tgtR != null ? tgtR : BANK_R, step = top > 10 ? 2 : 1;
    rungs.push({ r: stopR != null ? stopR : -1, kind: 'stop' }, { r: 0, kind: 'entry' });
    for (let k = step; k < top - 0.25; k += step) rungs.push({ r: k, kind: k === 1 && g.bot === 'LIT' && !moved ? 'be' : 'step' });
    if (tgtR != null) rungs.push({ r: tgtR, kind: 'target' });
    if (stopR != null && Math.abs(stopR) < 0.1) rungs = rungs.filter((x) => x.kind !== 'entry');       // the break-even stop sits on the entry (+1.25 pts)
    rungs = rungs.map((x) => ({ ...x, px: e + (x.r * riskPts * dir), usd: accts.map((a) => ({ tag: a.tag, usd: x.r * riskPts * a.per })) }));
  } else {
    // no 1R known (the stop moved and the PC glance has no risk $): the ladder in points, stop / entry / target only
    rungs = [{ kind: 'stop', p: sl }, { kind: 'entry', p: e }, { kind: 'target', p: tp }].filter((x) => x.p != null)
      .map((x) => ({ kind: x.kind, px: x.p, r: null, usd: accts.map((a) => ({ tag: a.tag, usd: (x.p - e) * dir * a.per })) }));
  }
  const sweep = sl != null ? sl + dir * TICK : null;          // the stop sits 1 tick beyond the sweep extreme (CLAUDE.md)
  const lines = [];
  if (moved) lines.push(`Stop moved to ${sl != null && Math.abs(sl - e - dir * BE_OFF) < TICK / 2 ? 'break-even + costs (entry + 1.25 pts)' : sl != null && Math.abs(sl - e) < TICK / 2 ? 'break-even' : 'lock profit'} at ${px(sl)}: ${sum('atStop') != null && sum('atStop') >= 0 ? `${moneyS(sum('atStop'))} is safe if it is hit` : `a hit costs ${money(Math.abs(sum('atStop') || 0))}`}.`);
  else if (sl != null) lines.push(`Stop is 1 tick past the sweep ${dir > 0 ? 'low' : 'high'} at ${px(sweep)} (stop ${px(sl)}): a hit costs ${money(Math.abs(sum('atStop') || 0))}.`);
  if (tp != null) lines.push(`Target ${px(tp)}: ${moneyS(sum('atTarget'))}${tgtR != null ? ` (${rTxt(tgtR)})` : ''} if it is reached.`);
  if (g.bot === 'LIT' && !moved && riskPts) lines.push(`At +1R (${px(e + riskPts * dir)}) the stop moves to entry + 1.25 pts = ${px(e + BE_OFF * dir)} (covers costs: ${moneyS(BE_OFF * accts.reduce((s2, a) => s2 + a.per, 0))} if it is hit); LIT is flat by 15:55 ET.`);
  else if (g.bot === 'LIT') lines.push('LIT is flat by 15:55 ET at the latest.');
  const perAll = accts.reduce((s2, a) => s2 + a.per, 0), beOn = g.bot === 'LIT' && !moved && riskPts;
  const levels = [];      // the glowing planes: price, the $ there for all the accounts, the R
  if (sl != null) levels.push({ kind: moved ? 'bestop' : 'stop', px: sl, usd: sum('atStop'), r: stopR });
  levels.push({ kind: 'entry', px: e, usd: 0, r: 0 });
  if (beOn) levels.push({ kind: 'be', px: e + dir * BE_OFF, usd: BE_OFF * perAll, r: BE_OFF / riskPts, at: e + riskPts * dir });
  if (tp != null) levels.push({ kind: 'target', px: tp, usd: sum('atTarget'), r: tgtR });
  const short = moved ? (sl != null && Math.abs(sl - e - dir * BE_OFF) < TICK / 2 ? 'Stop at break-even + costs' : 'Stop moved: profit locked')
    : sl != null ? `Stop 1 tick past the sweep ${dir > 0 ? 'low' : 'high'} ${px(sweep)}` : 'No stop in the report';
  const openUsd = sum('open');
  const toGoal = P != null && tp != null && Math.abs(tp - e) >= TICK ? ((P - e) * dir) / Math.abs(tp - e) : null;   // the reticle's arc: the way from the entry to the target
  return { levels, short, perAll, toGoal, atStopUsd: sum('atStop'), atTgtUsd: sum('atTarget'), key: `${g.bot}:${g.s}:${g.t}`, bot: g.bot || 'BOT', side: dir > 0 ? 'LONG' : 'SHORT', dir, q, t: g.t, since: Math.max(0, now - g.t), entry: e, stop: sl, target: tp, moved,
    riskPts, riskSrc, nowR, stopR, tgtR, accts, rungs, openUsd, risk: sum('risk'), sign: openUsd == null ? '' : openUsd > 0.5 ? 'pos' : openUsd < -0.5 ? 'neg' : '',
    toStopPts: P != null && sl != null ? Math.abs(P - sl) : null, toStopUsd: sum('toStop'), toTgtPts: P != null && tp != null ? Math.abs(tp - P) : null, toTgtUsd: sum('toTarget'),
    lines, vix: g.bot === 'LIT' ? vix : null, opened: B.hm(g.t, now), unit: lead.ins.unit, pv: lead.ins.pv };
}

// ------------------------------------------------------------------------------------------------ demo fixtures (?demo=1; always labelled DEMO)
export function demoInput(kind, nowS) {
  const now = Math.floor(num(nowS) || Date.now() / 1000), t0 = now - (now % 300) - 300 * 60 - (kind === 'stale' ? 1800 : 0);
  const base = 26750, b = [];
  // a packed le-bars post (nqbars.unpack format: deltas in ticks), 60 bars that drift up
  let prev = Math.round(base / TICK), seed = 7; const rnd = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
  for (let i = 0; i < 60; i++) { const o = prev + Math.round((rnd() - 0.45) * 8), up = Math.round(rnd() * 24), dn = Math.round(rnd() * 24), c = o + Math.round((rnd() - 0.42) * 30);
    b.push(o - prev, Math.max(up, c - o, 0), Math.max(dn, o - c, 0), c - o); prev = c; }
  const last = prev * TICK, ac = { z50k: ['Zlarior 50K', 'LIT', 'SIM'], z25k2: ['Zlarior 25K #2', 'LIT', 'SIM'], atlas25f: ['ATLAS funded', 'ATLAS', 'SIM'] };
  const post = { kind: 'le-bars', n: 60, tf: 300, tick: TICK, t0, p0: Math.round(base / TICK), b, ac, open: [], closed: [], t: now - (kind === 'stale' ? 900 : 20), rt: now };
  const ent = now - (kind === 'fill' ? 120 : 41 * 60 + 12);
  if (kind === 'flat' || kind === 'none' || kind === 'tp') {
    const xt = kind === 'tp' ? now - 120 : now - 4 * 3600;
    post.closed = [{ k: 'z50k', s: 1, q: 4, t: now - 5 * 3600, e: last - 140, xt, x: last - 140 + 186, usd: 1488, r: 3.1, why: 'TARGET' },
      { k: 'z25k2', s: 1, q: 2, t: now - 5 * 3600, e: last - 140, xt, x: last - 140 + 186, usd: 744, r: 3.1, why: 'TARGET' }];
  } else if (kind === 'short') {
    post.open = [{ k: 'atlas25f', s: -1, q: 3, t: ent, e: last + 22, sl: last + 22 + 30, tp: last + 22 - 90 }];
  } else if (kind === 'be') {
    post.open = [{ k: 'z50k', s: 1, q: 4, t: ent, e: last - 48, sl: last - 48 + 1.25, tp: last - 48 + 300, be: true }];
  } else {
    // LONG, the 50K + 25K #2 pair: 1R = 37.5 pts, the VIX-band target 300 pts = 8R
    post.open = [{ k: 'z50k', s: 1, q: 4, t: ent, e: last - 31.25, sl: last - 31.25 - 37.5, tp: last - 31.25 + 300 },
      { k: 'z25k2', s: 1, q: 2, t: ent + 2, e: last - 31.25, sl: last - 31.25 - 37.5, tp: last - 31.25 + 300 }];
  }
  if (kind === 'none') return { post: null, lite: null, brief: null, pc: null };
  const age = kind === 'stale' ? 23 * 60 : 6;
  const nt = kind === 'flat' ? { t: now - 90, a: [['0000', 'mffu50k_eval', 'F', 0, null, 1486, 0], ['0000', 'b25k_2', 'F', 0, null, 743, 0]] } : undefined;
  return { post, lite: { nt, pc: { glance: { t: now - age, bots: [{ id: 'lit', on: true, armed: true, pos: kind === 'be' ? { risk_usd: 300 } : null, stage: kind === 'flat' ? 'Done for today (10/10)' : null }, { id: 'atlas', on: true, armed: true, wait: 'Waits for the EMA cross + MACD on the 5-min' }] } } },
    pc: { px: last, t: now - age },
    brief: { built_at: new Date((now - 3 * 3600) * 1000).toISOString(), market: { vix: { value: 21.96, band: 'elevated', day_move_pts: 370.1, date: '2026-11-30' } } } };
}

// ------------------------------------------------------------------------------------------------ the view (browser only) · v6 "OLYMPUS DECK"
// The DOM is built once per shape (state + the trades + stale) and then updated in place: the numbers tick (motion's odometer when the page
// has it), the bead slides, the ages count. The 3D ladder lives in NQX.gl's one shared WebGL context (gl.view); without it (no WebGL, low power,
// reduced motion, gl not loaded) the same ladder is drawn in CSS 3D. Never a second WebGL context.
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };
const sgn = (v) => (v == null ? '' : v > 0.5 ? 'pos' : v < -0.5 ? 'neg' : '');
const NS = 'http://www.w3.org/2000/svg';
const sv = (tag, at) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); return e; };
const hmLeft = (m) => { const n = Math.max(0, Math.floor(m)); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };
const LVL = { stop: 'STOP', bestop: 'BE STOP', entry: 'ENTRY', be: 'BE +1.25', target: 'TARGET' };

// ---- the shared pieces: x-design v6 (card, sechead, tile, expand, age) and x-motion's tick when the page has them, look-alikes when not -----
const DZ = () => (window.NQX && window.NQX.design) || null;
/** a number that ticks to its new value: x-motion's tick (one timing for the deck), else a 320 ms roll; reduced motion / low = at once */
function tickTo(el, v, fmt) {
  if (!el) return;
  const n = num(v);
  if (n == null) { el.textContent = '—'; el.dataset.v = ''; return; }
  const from = num(el.dataset.v), txt = fmt(n);
  el.dataset.v = String(n);
  const Mo = window.NQX && window.NQX.motion;
  if (Mo && typeof Mo.tick === 'function') { try { Mo.tick(el, from == null ? '' : fmt(from), txt); return; } catch (e) { /* the roll below */ } }
  if (from == null || from === n || reduced() || typeof requestAnimationFrame !== 'function') { el.textContent = txt; return; }
  const t0 = performance.now(), d = 320;
  const step = (t) => { const k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 3); el.textContent = k < 1 ? fmt(from + (n - from) * e) : txt; if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
/** the one age chip (design's age(): LIVE / "7 min" / STALE 14:02 / DEMO). Default = the open-trade price rule (lead 12-03): LIVE <= LIVE_S (2 min),
 *  gold "N min" up to STALE_S (20 min), red STALE after; the flat card passes the PC report's cadence (20 / 60 min) */
function ageOf(ts, demo, o) {
  const opt = Object.assign({ fresh: LIVE_S, stale: STALE_S, demo: !!demo }, o || {}), D = DZ();
  if (D && D.age) { const a = D.age(ts == null ? null : ts, opt); a.el.setAttribute('data-xc-age', ''); a.el.__a = a; return a.el; }
  const el = h('span', 'x-age'); el.setAttribute('data-xc-age', ''); el.setAttribute('role', 'status');
  el.__a = { update: () => {
    let lvl, t;
    if (opt.demo) { lvl = 'demo'; t = 'DEMO'; } else if (ts == null) { lvl = 'none'; t = 'no data'; }
    else { const a = Math.max(0, Date.now() / 1000 - ts); lvl = a <= opt.fresh ? 'live' : a <= opt.stale ? 'min' : 'stale';
      const p = B.et(ts); t = lvl === 'live' ? 'LIVE' : lvl === 'min' ? `${Math.max(1, Math.floor(a / 60))} min` : `STALE ${p ? p.hm : ''}`; }
    el.setAttribute('data-age', lvl); el.className = 'x-age x-age--' + ({ live: 'fresh', min: 'stale', stale: 'old', none: 'none', demo: 'demo' })[lvl]; el.textContent = t;
  } };
  el.__a.update(); return el;
}
function mkCard(o) {
  const D = DZ();
  if (D && D.card) { const c = D.card({ title: o.title, icon: o.icon, tilt: !reduced(), cls: o.cls, z: o.z, live: !!o.live, micro: o.micro }); if (o.chip) c.head.appendChild(o.chip); c.v7 = !!D.holo; return c; }
  const el = h('section', 'x-card ' + (o.cls || '')), head = h('header', 'x-card__head'), body = h('div', 'x-card__body');
  head.appendChild(h('h3', 'x-card__title', o.title)); if (o.chip) head.appendChild(o.chip); el.appendChild(head); el.appendChild(body);
  return { el, head, body, v7: false };
}
function mkTile(k, icon, tone) {
  const D = DZ();
  const t = D && D.tile ? D.tile({ k, icon, v: '—', s: ' ', tone }) : (() => { const x = h('div', 'x-tile' + (tone ? ' is-' + tone : '')); x.appendChild(h('span', 'x-tile__k', k)); x.appendChild(h('b', 'x-tile__v x-num', '—')); x.appendChild(h('span', 'x-tile__s', ' ')); return x; })();
  t.__v = t.querySelector('.x-tile__v'); t.__s = t.querySelector('.x-tile__s'); return t;
}
function mkExpand(summary, nodes) {
  const D = DZ();
  if (D && D.expand) { const d = D.expand({ summary, body: nodes }); d.classList.add('xc-more'); return d; }
  const d = h('details', 'x-expand xc-more'), sm = h('summary', 'xc-line'); sm.appendChild(h('span', '', summary)); sm.appendChild(h('i', 'xc-chev')); d.appendChild(sm);
  for (const n of nodes) if (n) d.appendChild(n); return d;
}
function priceRow(M) {
  const w = h('div', 'xc-px' + (M.state === 'open' && M.price && M.price.stale ? ' stale' : ''));
  if (!M.price) { w.appendChild(h('span', 'x-age x-age--none xc-nopx', 'NQ price · no bars')); return w; }   // one chip, not two blanks (critic round 1)
  const v = h('b', 'xc-px-v x-num'); v.appendChild(h('small', '', 'NQ ')); const n = h('span', '', M.price ? px(M.price.px) : '—'); n.setAttribute('data-px', ''); v.appendChild(n);
  w.appendChild(v);
  // the price's own age, right beside it (real age even on DEMO). Open trade (lead 12-03): LIVE <= 2 min, gold "N min" to 20, red STALE after.
  // Flat (lead 12-03, QA wording): LIVE only <= 2 min, then gold "N min" up to 60, then STALE (a 19-min price never says LIVE).
  w.appendChild(ageOf(M.price.t, false, M.state === 'open' ? null : { fresh: LIVE_S, stale: 3600 }));
  if (M.price) w.title = `From ${M.price.srcText}${M.price.stale ? '; frozen until a newer price comes' : ''}`;
  return w;
}

// ---- the ladder: the planes' screen layout (shared by the 3D view and the CSS fallback) -----------------------------------------------
export function ladderLayout(c, P) {
  const ps = c.levels.map((l) => l.px).concat(P != null ? [P] : []).concat((Array.isArray(c.path) ? c.path : []).map((q) => q[1]));
  let lo = Math.min(...ps), hi = Math.max(...ps); const pad = (hi - lo) * 0.08 || 5; lo -= pad; hi += pad;
  const up = c.dir > 0;                                             // the money goes up the screen: a short's target sits on top too
  const y = (p) => { const f = (p - lo) / (hi - lo); return up ? 1 - f : f; };  // 0 = top, 1 = bottom
  const ticks = [];
  if (c.riskPts) { const top = c.tgtR != null ? c.tgtR : BANK_R, step = top > 10 ? 2 : 1; for (let k = step; k < top - 0.25; k += step) ticks.push({ r: k, y: y(c.entry + k * c.riskPts * c.dir) }); }
  const path = Array.isArray(c.path) ? c.path : [], ta = path.length ? path[0][0] : 0, tb = path.length ? path[path.length - 1][0] : 1;
  const trail = path.map(([t, p]) => ({ x: tb > ta ? (t - ta) / (tb - ta) : 1, y: y(Math.max(lo, Math.min(hi, p))) }));   // the real path, 0..1 across the plot
  return { y, lo, hi, ticks, trail, planes: c.levels.map((l) => ({ ...l, y: y(l.px) })), bead: P != null ? y(Math.max(lo, Math.min(hi, P))) : null };
}
/** labels never overlap: sorted by y, at least gap px apart, kept inside [0, H] */
export function spread(ys, H, gap) {
  const o = ys.map((y, i) => ({ i, y: y * H })).sort((a, b) => a.y - b.y);
  for (let k = 1; k < o.length; k++) if (o[k].y - o[k - 1].y < gap) o[k].y = o[k - 1].y + gap;
  const over = o.length ? o[o.length - 1].y - H : 0;
  if (over > 0) { o[o.length - 1].y -= over; for (let k = o.length - 2; k >= 0; k--) if (o[k + 1].y - o[k].y < gap) o[k].y = o[k + 1].y - gap; }
  const out = []; for (const x of o) out[x.i] = Math.max(0, x.y); return out;
}

function stage(c, M) {
  const st = h('div', 'xc-stage'); st.setAttribute('role', 'img');
  const css = h('div', 'xc-css3d'); const slab = h('div', 'xc-slab'); css.appendChild(slab); st.appendChild(css);
  const labels = h('div', 'xc-labels'); st.appendChild(labels);
  const L0 = ladderLayout(c, M.price ? M.price.px : null);
  for (const t of L0.ticks) { const r = h('i', 'xc-tick'); r.style.top = (t.y * 100) + '%'; r.setAttribute('data-r', String(t.r)); slab.appendChild(r); }
  for (const p of L0.planes) {
    const pl = h('i', 'xc-plane ' + p.kind); pl.style.top = (p.y * 100) + '%'; slab.appendChild(pl);
    const lb = h('div', 'xc-lab ' + p.kind); lb.appendChild(h('span', 'xc-lab-k', LVL[p.kind] || p.kind));
    lb.appendChild(h('b', 'xc-lab-usd x-num ' + sgn(p.usd), p.kind === 'entry' ? px(p.px) : (p.usd == null ? '—' : moneyS(p.usd))));
    if (p.kind !== 'entry') lb.appendChild(h('span', 'xc-lab-px x-num', px(p.px)));
    labels.appendChild(lb);
  }
  const bead = h('i', 'xc-bead' + (M.price && M.price.stale ? ' stale' : '')); slab.appendChild(bead);
  const btag = h('span', 'xc-btag x-num'); st.appendChild(btag);
  const fill = h('i', 'xc-rail'); slab.appendChild(fill);
  // the poster's light trail (3D off): the same real path as an SVG line over the CSS planes
  const svg = sv('svg', { class: 'xc-trail', viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' }), pl = sv('polyline', { points: '' }), plg = sv('polyline', { points: '', class: 'g' });
  svg.appendChild(plg); svg.appendChild(pl); slab.appendChild(svg);
  st.__layout = (Mx) => {
    st.__lastM = Mx;
    const cn = Mx.cards ? Mx.cards.find((x) => x.key === c.key) || c : c;
    const L = ladderLayout(cn, Mx.price ? Mx.price.px : null), H = st.clientHeight || 230;
    const ptsTxt = L.trail.map((q) => `${(q.x * 100).toFixed(2)},${(q.y * 100).toFixed(2)}`).join(' '); pl.setAttribute('points', ptsTxt); plg.setAttribute('points', ptsTxt);
    const endX = L.trail.length ? L.trail[L.trail.length - 1].x : 0; bead.style.left = (endX * 100) + '%'; fill.hidden = L.trail.length > 1;
    btag.style.left = `calc(6px + ${(endX * 47).toFixed(2)}% - ${endX > 0.5 ? 150 : 0}px)`;
    // BE (+1.25 pts) sits a hair above the entry: under 24 px apart they share one row "ENTRY 26,754.75 · BE +1.25"
    const iE = L.planes.findIndex((p) => p.kind === 'entry'), iB = L.planes.findIndex((p) => p.kind === 'be'), LB = [...labels.children];
    const merge = iE >= 0 && iB >= 0 && Math.abs(L.planes[iE].y - L.planes[iB].y) * H < 24;
    if (iB >= 0) { LB[iB].hidden = merge; const k = LB[iE].querySelector('.xc-lab-k'), u = LB[iE].querySelector('.xc-lab-usd');
      k.textContent = merge ? 'ENTRY · BE +1.25' : 'ENTRY'; LB[iE].classList.toggle('merged', merge);
      let sm = LB[iE].querySelector('.xc-lab-px'); if (merge && !sm) { sm = h('span', 'xc-lab-px x-num'); LB[iE].appendChild(sm); }
      if (sm) { sm.hidden = !merge; sm.textContent = merge ? `BE ${moneyS(L.planes[iB].usd)}` : ''; } u.textContent = px(L.planes[iE].px); }
    const iS = L.planes.findIndex((p) => p.kind === 'bestop');      // the stop moved to break-even + costs sits 1.25 pts off the entry: one label (BE STOP) for both
    if (iE >= 0 && iS >= 0) LB[iE].hidden = Math.abs(L.planes[iE].y - L.planes[iS].y) * H < 24;
    const vis = L.planes.map((p, i) => i).filter((i) => !LB[i].hidden);
    const tops = spread(vis.map((i) => L.planes[i].y), H - 32, 32);
    vis.forEach((i, j) => { LB[i].style.transform = `translateY(${tops[j] + 1}px)`; });
    if (L.bead != null) {
      bead.style.top = (L.bead * 100) + '%'; bead.hidden = false;
      btag.hidden = false; btag.style.top = `${14 + L.bead * (H - 28)}px`;
      const cc = Mx.cards ? Mx.cards.find((x) => x.key === c.key) || c : c;
      const asOf = Mx.price.live ? '' : ' · ' + (B.et(Mx.price.t) || { hm: '' }).hm;   // not live: the bead says when the price is from
      btag.textContent = `${px(Mx.price.px)}${cc.nowR != null ? ' · ' + rTxt(cc.nowR) : ''}${asOf}`; btag.classList.toggle('stale', !!Mx.price.stale);
      const z = L.planes.find((p) => p.kind === 'entry'); const a = Math.min(z.y, L.bead), b = Math.max(z.y, L.bead);
      fill.style.top = (a * 100) + '%'; fill.style.height = ((b - a) * 100) + '%'; fill.className = 'xc-rail ' + (c.openUsd >= 0 ? 'pos' : 'neg');
    } else { bead.hidden = true; btag.hidden = true; }
    bead.classList.toggle('stale', !!(Mx.price && Mx.price.stale));
    st.setAttribute('aria-label', `Price ladder: ${Mx.price ? 'NQ ' + px(Mx.price.px) + ', ' : ''}stop ${px(c.stop)}, entry ${px(c.entry)}, target ${px(c.target)}`);
    if (st.__gl && st.__gl.set) st.__gl.set(L, c, Mx);
  };
  // the 3D view starts a frame after the cards paint: the first render stays one short task (QA 12-03: 181 ms > 120 budget)
  const raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : (f) => setTimeout(f, 16);
  raf(() => setTimeout(() => { if (!st.isConnected) return; gl3d(st, c); if (st.__lastM) st.__layout(st.__lastM); }, 0));
  return st;
}

// ---- the 3D view in NQX.gl's shared context (gl lane: nq/x-gl.js). Any failure keeps the CSS 3D ladder. --------------------------------
const COL = { stop: '#ff6b81', bestop: '#77db89', entry: '#f2eefb', be: '#77db89', target: '#f1c14b' };
// ---- v8 "OLYMPUS BEYOND": the trade in a time x price space. The real price path since the entry (the chart post's 5-min closes + the live
// price) is replayed as a glowing light trail; stop and target are light walls across the whole span (the stop's curtain hangs down, the
// target's rises), the entry is a translucent position plane, the bead + targeting reticle ride the end of the trail. Still view: it draws on
// data changes (+ a short tween), never every frame. Nothing in it is decoration that looks like data: every line is a real price.
let WALLTEX = null;
const BURST = new Set();   // events already celebrated on this page (a fill, a target hit): one burst per real event, never a loop
const FRESH_EVENT_S = 300;
function wallTex(T) {      // a vertical alpha ramp (bright at the level, fading away): shared by every light wall
  if (WALLTEX) return WALLTEX;
  const cv = document.createElement('canvas'); cv.width = 4; cv.height = 64; const x = cv.getContext('2d');
  const g = x.createLinearGradient(0, 0, 0, 64); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.7, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,1)');
  x.fillStyle = g; x.fillRect(0, 0, 4, 64); WALLTEX = new T.CanvasTexture(cv); WALLTEX.__nqglShared = true; return WALLTEX;
}
function gl3d(st, c) {
  const G = window.NQX && window.NQX.gl;
  if (!G || typeof G.view !== 'function') {     // x-gl loads later on some pages: gl's 'nqx-gl-ready' (or the page's load) mounts the 3D view then
    if (!st.__glWait) { st.__glWait = true; const go = () => { if (st.isConnected && !st.__gl && window.NQX && window.NQX.gl && window.NQX.gl.view) { gl3d(st, c); if (st.__lastM) st.__layout(st.__lastM); } };
      addEventListener('nqx-gl-ready', go, { once: true }); addEventListener('load', go, { once: true }); }
    return;
  }
  let S = null;
  const poster = () => { st.classList.remove('is-gl'); return () => st.classList.add('is-gl'); };   // 3D off: the CSS 3D HUD is the poster
  try {
    st.classList.add('is-gl');
    const v = G.view(st, (ctx) => {
      const T = ctx.THREE, scene = ctx.scene, cam = ctx.camera, H = ctx.h;
      const INSET = 14, grp = new T.Group(); scene.add(grp);
      const add = (o) => { grp.add(o); return o; };
      const basic = (col, op) => new T.MeshBasicMaterial({ color: new T.Color(col), transparent: true, opacity: op, side: T.DoubleSide, depthWrite: false, blending: T.AdditiveBlending });
      let vw = 3.8, vh = 3.8, pxW = 336, pxH = 280;
      // one Group per level, renderables side by side (never a renderable inside a renderable)
      const levels = c.levels.map((l) => {
        const g = new T.Group(), col = COL[l.kind] || '#9d59ee', wallKind = l.kind === 'stop' || l.kind === 'target' || l.kind === 'bestop';
        const line = new T.Mesh(new T.PlaneGeometry(1, 0.012), basic(col, 0.95)); g.add(line);                       // the level itself: a bright filament
        let wall = null;
        if (wallKind) {                                                                                                 // the light wall: a curtain off the level
          wall = new T.Mesh(new T.PlaneGeometry(1, 0.42), new T.MeshBasicMaterial({ color: new T.Color(col), map: wallTex(T), transparent: true, opacity: 0.5, side: T.DoubleSide, depthWrite: false, blending: T.AdditiveBlending }));
          const up = l.kind === 'target'; wall.position.y = up ? 0.21 : -0.21; if (!up) wall.rotation.z = Math.PI; g.add(wall);
        } else {                                                                                                        // the entry (or BE) position plane: flat, receding
          const pl = new T.Mesh(new T.PlaneGeometry(1, 0.5), basic(col, l.kind === 'entry' ? 0.1 : 0.16)); pl.rotation.x = -1.2; g.add(pl);
        }
        if (H && H.glowSprite && l.kind !== 'entry') { const gs = H.glowSprite(col, 0.8); gs.material.opacity = 0.4; g.add(gs); g.__glow = gs; }
        g.__line = line; g.__wall = wall; g.__pl = g.children.find((o) => o !== line && o !== wall && o.isMesh) || null; add(g); return g;
      });
      // the trail (the real path) + a soft glow tube under it, rebuilt when the path changes
      const trailMat = basic('#f1c14b', 1), glowMat = basic('#f1c14b', 0.22);
      let trail = null, tglow = null, pathKey = '';
      const bead = add(new T.Group()), core = new T.Mesh(new T.SphereGeometry(0.07, 24, 16), new T.MeshBasicMaterial({ color: new T.Color('#f1c14b') })); bead.add(core);
      const halo = H && H.glowSprite ? H.glowSprite('gold', 0.8) : null; if (halo) bead.add(halo);
      const ret = new T.Group(); ret.scale.setScalar(1.25); bead.add(ret);
      ret.add(new T.Mesh(new T.RingGeometry(0.3, 0.315, 64), basic('#9d59ee', 0.35)));
      const er = H && H.energyRing ? H.energyRing({ radius: 0.313, tube: 0.014, color: 'gold', value: 0, dashes: 28, speed: 0.6 }) : null; if (er) ret.add(er);
      let arc = null;
      const setArc = (f) => { if (er) { er.set(Math.max(0, f)); if (er.setColor) er.setColor(f >= 0 ? 'gold' : '#ff6b81'); return; }
        if (arc) { ret.remove(arc); arc.geometry.dispose(); } const k = Math.max(0.001, Math.min(1, f));
        arc = new T.Mesh(new T.RingGeometry(0.296, 0.33, 64, 1, Math.PI / 2, -k * Math.PI * 2), basic(f >= 0 ? '#f1c14b' : '#ff6b81', 0.95)); ret.add(arc); };
      const inner = new T.Group(); ret.add(inner);
      for (let i = 0; i < 4; i++) inner.add(new T.Mesh(new T.RingGeometry(0.19, 0.2, 24, 1, i * Math.PI / 2 + 0.25, Math.PI / 2 - 0.5), basic('#f2eefb', 0.55)));
      // gl v8 particles, bound to a REAL event only: the fill. A trade opened <= 5 min ago gets one burst of order streaks along its trail
      const em = H && H.emitter ? H.emitter({ preset: 'orders', shape: 'line', from: [0, 0, 0], to: [1, 0, 0] }) : null; if (em) scene.add(em);
      grp.rotation.y = -0.16; grp.rotation.x = 0.06;
      let L0 = null, stale = false, frac = 0, t0 = 0, goal = null, cur = null;
      const yOf = (f) => { const inner2 = (pxH - 2 * INSET) / pxH; return (0.5 - (INSET / pxH + f * inner2)) * vh; };   // the same rows as the HTML labels
      const plot = () => { const l = -vw / 2 + (6 / pxW) * vw, r = -vw / 2 + 0.47 * vw; return { l, w: r - l }; };   // the reticle at the trail's end stays clear of the labels (from 54%)
      const place = () => {
        if (!L0) return;
        const P = plot(), cx = P.l + P.w / 2;
        L0.planes.forEach((p, i) => { const g = levels[i]; if (!g) return; g.position.set(cx, yOf(p.y), 0); g.__line.scale.x = P.w; if (g.__wall) g.__wall.scale.x = P.w; if (g.__pl) g.__pl.scale.x = P.w;
          if (g.__glow) g.__glow.position.x = P.w / 2 - 0.05; });
        // the trail through the real path
        const pts = (L0.trail || []).map((q) => new T.Vector3(P.l + q.x * P.w, yOf(q.y), 0.02));
        const key = pts.map((q) => q.x.toFixed(3) + ',' + q.y.toFixed(3)).join(';');
        if (key !== pathKey) {
          pathKey = key; [trail, tglow].forEach((o) => { if (o) { grp.remove(o); o.geometry.dispose(); } }); trail = tglow = null;
          if (pts.length >= 2) {
            const curve = new T.CatmullRomCurve3(pts, false, 'centripetal'), seg = Math.min(240, pts.length * 6);
            trail = add(new T.Mesh(new T.TubeGeometry(curve, seg, 0.011, 6, false), trailMat));
            tglow = add(new T.Mesh(new T.TubeGeometry(curve, seg, 0.04, 6, false), glowMat));
          }
        }
        trailMat.color.set(stale ? '#8a7fa0' : c.openUsd != null && c.openUsd < 0 ? '#ff6b81' : '#f1c14b'); glowMat.color.copy(trailMat.color);
        const end = pts.length ? pts[pts.length - 1] : null;
        if (end) { goal = end; if (!cur) cur = end.clone(); bead.visible = true; } else bead.visible = false;
        core.material.color.set(stale ? '#8a7fa0' : '#f1c14b'); if (halo) halo.visible = !stale; setArc(frac);
        const fk = 'fill:' + c.key;
        if (em && pts.length >= 2 && !BURST.has(fk) && Date.now() / 1000 - c.t <= FRESH_EVENT_S && !reduced()) {
          BURST.add(fk); const a = pts[0], b = pts[pts.length - 1];
          try { const ms = em.burst(90, { color: c.dir > 0 ? 'mint' : 'red', from: [a.x, a.y, a.z], to: [b.x, b.y, b.z] }); ctx.invalidate(ms || 1500); } catch (e) { /* no burst */ }
        }
      };
      S = { set: (L, cc, Mx) => { L0 = L; stale = !!(Mx.price && Mx.price.stale); frac = cc.toGoal != null ? cc.toGoal : 0; place(); ctx.invalidate(900); } };
      setTimeout(() => { if (st.__lastM && st.__layout) st.__layout(st.__lastM); }, 0);   // the view builds after three.js loads: lay out the data it missed
      return {
        update: (dt) => {
          if (goal && cur) { cur.lerp(goal, Math.min(1, (dt || 0.016) * 8)); bead.position.copy(cur); }
          t0 += dt || 0.016; inner.rotation.z = -t0 * 0.9;
        },
        resize: (w, hh) => { pxW = w || 336; pxH = hh || 280; const a = (w || 1) / (hh || 1); vh = 2 * cam.position.z * Math.tan((cam.fov * Math.PI / 180) / 2); vw = vh * a; pathKey = ''; place(); },
        dispose: () => { S = null; [trail, tglow].forEach((o) => o && o.geometry.dispose()); if (arc) arc.geometry.dispose(); }
      };
    }, { poster, still: true, host: st.closest('.xc-card') || null, fx: { bloom: 0.9, threshold: 0.55, chroma: 0, grain: 0, vignette: 0 } });
    st.__gl = { set: (...a) => S && S.set(...a), view: { dispose: () => v && v.remove && v.remove() } };
  } catch (e) { st.classList.remove('is-gl'); st.__gl = null; }
}

// ---- v7 helpers: holo frame (HUD corner brackets + the edge sweep), decode-in numbers, the energy meter ------------------------------------
function holo(el) { el.classList.add('xc-holo'); for (const k of ['tl', 'tr', 'bl', 'br']) { const b = h('i', 'xc-brk ' + k); b.setAttribute('aria-hidden', 'true'); el.appendChild(b); } return el; }
/** numbers materialise: scramble -> the value in ~300 ms the first time (design's decode() when it ships); later changes tick (x-motion) */
function decodeIn(el, text) {
  const D = DZ();
  if (D && typeof D.decode === 'function') { try { D.decode(el, text); return; } catch (e) { /* ours below */ } }
  if (reduced() || typeof requestAnimationFrame !== 'function' || !/\d/.test(text)) { el.textContent = text; return; }
  const t0 = performance.now(), dur = 300, G = '0123456789';
  const step = (t) => { const k = Math.min(1, (t - t0) / dur), n = Math.floor(text.length * k);
    el.textContent = k >= 1 ? text : text.slice(0, n) + text.slice(n).replace(/\d/g, () => G[(Math.random() * 10) | 0]);
    if (k < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}
function setNum(el, v, fmt) { if (!el) return; if (el.dataset.v == null || el.dataset.v === '') { const n = num(v); if (n == null) { el.textContent = '—'; return; } el.dataset.v = String(n); decodeIn(el, fmt(n)); } else tickTo(el, v, fmt); }

/** the P&L energy meter: stop ... entry ... target on one bar; the charge fills from the entry to the price (mint up / red down) */
function meter(c) {
  const m = h('div', 'xc-meter'); m.setAttribute('role', 'img');
  const bar = h('div', 'xc-m-bar'); const zone = h('i', 'xc-m-risk'), chg = h('i', 'xc-m-chg'), mk = h('i', 'xc-m-mk'), ent = h('i', 'xc-m-ent');
  bar.appendChild(zone); bar.appendChild(chg); bar.appendChild(ent);
  if (c.riskPts && c.stop != null && c.target != null) {                // one notch per R
    const span = Math.abs(c.target - c.stop), top = c.tgtR != null ? c.tgtR : BANK_R, step = top > 10 ? 2 : 1;
    for (let k = step; k < top - 0.25; k += step) { const n = h('i', 'xc-m-tick'); n.style.left = ((Math.abs(c.entry + k * c.riskPts * c.dir - c.stop) / span) * 100) + '%'; bar.appendChild(n); }
  }
  const rk = h('span', 'xc-m-rk x-num'); mk.appendChild(rk);   // the live R, riding the marker
  bar.appendChild(mk); m.appendChild(bar);
  const ends = h('div', 'xc-m-ends');
  const l = h('span', 'xc-m-l'); l.appendChild(h('small', '', c.moved ? 'GIVE-BACK' : 'STOP')); const lv = h('b', 'x-num neg'); lv.setAttribute('data-k', 'stop'); l.appendChild(lv); const lp = h('small', 'x-num'); lp.setAttribute('data-k', 'stopp'); l.appendChild(lp);
  const mid = h('span', 'xc-m-c'); mid.appendChild(h('small', '', '1R')); const rv = h('b', 'x-num'); rv.setAttribute('data-k', 'risk'); mid.appendChild(rv);
  const r = h('span', 'xc-m-r'); r.appendChild(h('small', '', 'TARGET')); const tv = h('b', 'x-num pos'); tv.setAttribute('data-k', 'tgt'); r.appendChild(tv); const tp = h('small', 'x-num'); tp.setAttribute('data-k', 'tgtp'); r.appendChild(tp);
  ends.appendChild(l); ends.appendChild(mid); ends.appendChild(r); m.appendChild(ends);
  m.__set = (cc, P) => {
    const span = cc.stop != null && cc.target != null ? Math.abs(cc.target - cc.stop) : 0;
    const f = (p) => (span ? Math.max(0, Math.min(1, Math.abs(p - cc.stop) / span * (Math.sign((p - cc.stop) * cc.dir) || 1))) : 0);
    const fe = f(cc.entry); ent.style.left = (fe * 100) + '%'; zone.style.width = (fe * 100) + '%';
    if (P != null && span) { const fp = f(P), a = Math.min(fe, fp), b = Math.max(fe, fp); chg.style.left = (a * 100) + '%'; chg.style.width = ((b - a) * 100) + '%'; chg.className = 'xc-m-chg ' + (fp >= fe ? 'pos' : 'neg'); mk.style.left = (fp * 100) + '%'; mk.hidden = false; rk.textContent = cc.nowR != null ? rTxt(cc.nowR) : ''; rk.className = 'xc-m-rk x-num ' + (cc.sign || ''); rk.style.transform = fp > 0.85 ? 'translateX(-80%)' : fp < 0.1 ? 'translateX(-20%)' : ''; }
    else mk.hidden = true;
    m.setAttribute('aria-label', `Energy meter: ${cc.openUsd != null ? moneyS(cc.openUsd) : 'no price'} between the stop (${money(cc.atStopUsd)}) and the target (${moneyS(cc.atTgtUsd)})`);
  };
  return m;
}

// ---- the open trade: the targeting HUD ------------------------------------------------------------------------------------------------------
function tradeCard(c, M, demo) {
  const card = mkCard({ title: `${c.bot} · ${c.side === 'LONG' ? 'Long' : 'Short'}`, icon: c.dir > 0 ? 'trendUp' : 'trendDown', chip: null,   // one age chip per card: the price's, on the price line (QA 12-03)
    cls: `xc-card xc-live ${c.side === 'LONG' ? 'long' : 'short'}`, z: 3, live: true, micro: 'SRC PC chart post' });   // the one live panel on the Trade screen
  const s = card.v7 ? card.el : holo(card.el), B0 = card.body;
  s.setAttribute('aria-label', `${c.bot} ${c.side}, ${c.q} ${c.unit}`);
  // the micro-label line (mono): side · size · time in the trade
  const hd = h('div', 'xc-hd xc-micro');
  hd.appendChild(h('span', 'xc-pill side', c.side));
  const q = h('span', 'xc-q', `${c.accts.map((a) => a.q).join('+')} ${c.unit.replace(/^.*\((.*)\)$/, '$1')}`); q.title = c.accts.map((a) => `${a.name} ${a.q}`).join(', '); hd.appendChild(q);
  hd.appendChild(h('span', 'xc-sep', '//'));
  const tm = h('span', 'xc-time x-num', dur(c.since)); tm.setAttribute('data-since', String(c.t)); tm.title = `In the trade since ${c.opened}`; hd.appendChild(tm);
  B0.appendChild(hd);
  // the hero: $ first (all the accounts of this signal), R second
  const hero = h('div', 'xc-hero');
  const big = h('b', 'xc-big x-num'); big.setAttribute('data-k', 'open'); hero.appendChild(big);
  const sub = h('div', 'xc-sub');
  const r = h('span', 'xc-r x-num'); r.setAttribute('data-k', 'r'); sub.appendChild(r);
  sub.appendChild(h('span', 'xc-k', c.accts.length > 1 ? `open · ${c.accts.length} accounts` : 'open'));
  hero.appendChild(sub);
  if (c.accts.length > 1) {
    const per = h('div', 'xc-chips');
    c.accts.forEach((a, i) => { const x = h('span', 'xc-chip'); x.appendChild(h('small', '', a.tag)); const b = h('b', 'x-num'); b.setAttribute('data-k', 'acct' + i); x.appendChild(b); per.appendChild(x); });
    hero.appendChild(per);
  }
  B0.appendChild(hero);
  B0.appendChild(priceRow(M));
  B0.appendChild(stage(c, M));
  const mt = meter(c); B0.appendChild(mt);
  // one line, the rest behind a tap
  const ul = h('ul', 'xc-lines'); for (const l of c.lines) ul.appendChild(h('li', '', l));
  B0.appendChild(mkExpand(c.short, [ul, c.vix ? h('p', 'xc-fine', `${c.vix.text} (VIX of ${c.vix.date})`) : null,
    h('p', 'xc-fine', `$ = points × contracts × $${c.pv} (${c.unit}). Trade as of the PC's chart report${M.postAge != null ? ', ' + ageShort(M.postAge).replace(' old', ' ago') : ''}.`)]));
  s.__update = (Mx) => {
    const cc = Mx.cards.find((x) => x.key === c.key) || c;
    s.classList.toggle('is-pos', cc.sign === 'pos'); s.classList.toggle('is-neg', cc.sign === 'neg');
    const q1 = (k) => s.querySelector(`[data-k="${k}"]`);
    setNum(q1('open'), cc.openUsd, moneyS); q1('open').className = 'xc-big x-num ' + cc.sign;
    q1('r').textContent = cc.nowR != null ? rTxt(cc.nowR) : cc.riskPts ? '—' : '1R not in the report'; q1('r').className = 'xc-r x-num ' + cc.sign;
    cc.accts.forEach((a, i) => { const b = q1('acct' + i); if (b) { setNum(b, a.open, moneyS); b.className = 'x-num ' + sgn(a.open); } });
    q1('risk').textContent = cc.risk != null ? money(cc.risk) : '—';
    setNum(q1('stop'), cc.toStopUsd, money); q1('stopp').textContent = cc.toStopPts != null ? pts(cc.toStopPts) : '';
    setNum(q1('tgt'), cc.toTgtUsd, money); q1('tgtp').textContent = cc.toTgtPts != null ? pts(cc.toTgtPts) : '';
    mt.__set(cc, Mx.price ? Mx.price.px : null);
    const pe = s.querySelector('[data-px]'); if (pe && Mx.price) pe.textContent = px(Mx.price.px);
    const stg = s.querySelector('.xc-stage'); if (stg && stg.__layout) stg.__layout(Mx);
    if (card.refresh) { if (s.__seen !== (Mx.price ? Mx.price.t : 0)) { s.__seen = Mx.price ? Mx.price.t : 0; card.refresh(); } }   // design v7: the scan line + edge sweep once per new price
    else { s.classList.remove('is-scan'); void s.offsetWidth; s.classList.add('is-scan'); }
  };
  return s;
}

// ---- flat: the HUD in standby (the countdown reticle) + the last trade decoded ---------------------------------------------------------------
function ring(frac) {
  const sz = 132, r = 52, C = 2 * Math.PI * r, s = sv('svg', { viewBox: `0 0 ${sz} ${sz}`, class: 'xc-ring', 'aria-hidden': 'true' });
  const defs = sv('defs', {}), gr = sv('linearGradient', { id: 'xcRingG', x1: '0', y1: '0', x2: '1', y2: '1' });
  gr.appendChild(sv('stop', { offset: '0', 'stop-color': '#9d59ee' })); gr.appendChild(sv('stop', { offset: '1', 'stop-color': '#f1c14b' })); defs.appendChild(gr); s.appendChild(defs);
  const c0 = sz / 2;
  s.appendChild(sv('circle', { cx: c0, cy: c0, r: 62, class: 'xc-ring-out' }));                        // the standby scope: outer hairline + 4 crosshair ticks
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; s.appendChild(sv('line', { x1: c0 + Math.cos(a) * 58, y1: c0 + Math.sin(a) * 58, x2: c0 + Math.cos(a) * 65, y2: c0 + Math.sin(a) * 65, class: 'xc-ring-tick' })); }
  s.appendChild(sv('circle', { cx: c0, cy: c0, r, class: 'xc-ring-track' }));
  const arc = sv('circle', { cx: c0, cy: c0, r, class: 'xc-ring-arc', 'stroke-dasharray': `${C}`, 'stroke-dashoffset': `${C * (1 - Math.max(0, Math.min(1, frac)))}`, transform: `rotate(-90 ${c0} ${c0})` });
  s.appendChild(arc); s.__set = (f) => arc.setAttribute('stroke-dashoffset', String(C * (1 - Math.max(0, Math.min(1, f)))));
  const sweep = sv('g', { class: 'xc-ring-sweep' }); sweep.appendChild(sv('line', { x1: c0, y1: c0, x2: c0, y2: c0 - 62 })); s.appendChild(sweep);   // the scanning radar arm (CSS turns it; off with reduced motion)
  return s;
}
function ringFrac(M, now) {
  const n = M.next; if (!n) return 0;
  if (n.open) return 1 - (n.leftMin - (now - M.at) / 60) / n.spanMin;
  const left = n.inMin - (now - M.at) / 60, ref = M.last ? M.last.xt : M.at - 3600, span = n.inMin + (M.at - ref) / 60;
  return span > 0 ? 1 - left / span : 0;
}
function flatCard(M, demo) {
  const none = M.state === 'none';
  const card = mkCard({ title: M.next.open ? 'Entry window' : 'Next entries', icon: 'clock', chip: null,
    cls: 'xc-card xc-flat' + (M.next.open ? ' is-open' : '') + (none ? ' xc-none' : ''), z: 2, micro: none ? null : 'SRC PC status post' });
  const s = card.v7 ? card.el : holo(card.el), B0 = card.body;
  const top = h('div', 'xc-wait');
  const rw = h('div', 'xc-ringw'); const rg = ring(ringFrac(M, M.at)); rw.appendChild(rg);
  const mid = h('div', 'xc-ring-mid'); const cd = h('b', 'x-num'); cd.setAttribute('data-k', 'cd'); mid.appendChild(cd); mid.appendChild(h('small', '', M.next.open ? `${M.next.label === 'New York' ? 'NY' : M.next.label} window left` : 'to 02:00 ET')); rw.appendChild(mid);
  top.appendChild(rw);
  const tx = h('div', 'xc-wait-t');
  tx.appendChild(h('span', 'xc-micro xc-standby', none ? 'HUD // NO SIGNAL' : M.next.open ? 'HUD // ARMED' : 'HUD // STANDBY'));
  tx.appendChild(h('b', 'xc-wait-h', none ? 'No open trade' : M.next.done ? 'LIT done for today' : M.next.open ? `${M.next.label} window open` : 'No trade open'));
  tx.appendChild(h('span', 'xc-wait-s', M.next.open ? `until ${M.next.at} ET` : `next ${M.next.day === 'today' ? '' : M.next.day + ' '}02:00 ET`));
  tx.appendChild(priceRow(M));
  top.appendChild(tx); B0.appendChild(top);
  const br = none ? null : botRings(M); if (br) B0.appendChild(br);
  if (none) {
    B0.appendChild(mkExpand('Why nothing shows', [h('p', 'xc-fine', 'No chart report from the PC yet. It posts about hourly while the bots trade (01:50-16:10 ET) and at each entry or exit.')]));
  } else if (M.last) B0.appendChild(lastCard(M.last));
  else B0.appendChild(h('p', 'xc-fine', 'No closed trade in today\'s chart report.'));
  s.__update = (Mx) => {
    const now = Date.now() / 1000, n = Mx.next, left = n.open ? n.leftMin - (now - Mx.at) / 60 : n.inMin - (now - Mx.at) / 60;
    const cdEl = s.querySelector('[data-k="cd"]'); if (cdEl) { const t = hmLeft(left); if (!cdEl.textContent) decodeIn(cdEl, t); else if (cdEl.textContent !== t) cdEl.textContent = t; }
    rg.__set(ringFrac(Mx, now));
    const pe = s.querySelector('[data-px]'); if (pe && Mx.price) pe.textContent = px(Mx.price.px);
  };
  return s;
}
/** the last trade replayed as a light trail: its real path (the chart post's 5-min closes from entry to exit), entry + exit marks; draws itself once */
function replay(L) {
  const P = Array.isArray(L.path) ? L.path : []; if (P.length < 3) return null;
  const t0 = P[0][0], t1 = P[P.length - 1][0], ps = P.map((q) => q[1]), lo = Math.min(...ps), hi = Math.max(...ps), sp = hi - lo || 1;
  const X = (t) => (t1 > t0 ? ((t - t0) / (t1 - t0)) * 300 : 300), Y = (p) => 52 - ((p - lo) / sp) * 44;
  const pts = P.map((q) => `${X(q[0]).toFixed(1)},${Y(q[1]).toFixed(1)}`).join(' ');
  const w = h('div', 'xc-replay ' + L.sign); w.setAttribute('role', 'img');
  w.setAttribute('aria-label', `Replay: ${L.side.toLowerCase()} from ${px(L.entry)} to ${px(P[P.length - 1][1])}, ${moneyS(L.usd)}`);
  const s = sv('svg', { viewBox: '0 0 300 60', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
  s.appendChild(sv('line', { x1: 0, y1: Y(L.entry), x2: 300, y2: Y(L.entry), class: 'ent' }));
  s.appendChild(sv('polyline', { points: pts, class: 'g' })); const ln = sv('polyline', { points: pts, class: 'ln', pathLength: '1' }); s.appendChild(ln);
  s.appendChild(sv('circle', { cx: X(P[0][0]), cy: Y(P[0][1]), r: 3.2, class: 'in' })); s.appendChild(sv('circle', { cx: X(P[P.length - 1][0]), cy: Y(P[P.length - 1][1]), r: 4, class: 'out' }));
  w.appendChild(s); w.appendChild(h('span', 'xc-replay-k', 'REPLAY · entry → exit · 5-min closes'));
  return w;
}
/** per-bot rings: LIT counts down to its next window; ATLAS shows its real state from the PC glance (armed / on / off), never an invented time */
function botRings(M) {
  const bots = Array.isArray(M.bots) ? M.bots : []; if (!bots.length) return null;
  const row = h('div', 'xc-bots');
  for (const b of bots) {
    const it = h('div', 'xc-bot-r ' + (b.done ? 'done' : b.offNow ? 'off' : b.armed ? 'armed' : b.on ? 'on' : 'off'));
    const sz = 44, r = 18, C = 2 * Math.PI * r, s = sv('svg', { viewBox: `0 0 ${sz} ${sz}`, 'aria-hidden': 'true' });
    s.appendChild(sv('circle', { cx: 22, cy: 22, r, class: 'tr' }));
    const f = b.offNow && !b.done ? 0 : b.id === 'lit' ? Math.max(0, Math.min(1, ringFrac(M, M.at))) : (b.armed || b.on ? 1 : 0);
    s.appendChild(sv('circle', { cx: 22, cy: 22, r, class: 'ar', 'stroke-dasharray': `${C}`, 'stroke-dashoffset': `${C * (1 - f)}`, transform: 'rotate(-90 22 22)' }));
    if (b.id === 'lit') it.__lit = true;
    it.appendChild(s);
    const tx = h('div', 'xc-bot-t'); tx.appendChild(h('b', '', b.name));
    tx.appendChild(h('span', '', b.done ? 'done · 02:00 ET' : b.offNow ? (b.armed ? 'armed · off now' : 'off') : b.id === 'lit' ? (M.next.open ? `${M.next.label} window open` : 'next 02:00 ET') : b.armed ? 'armed' : b.on ? 'running, not armed' : 'off'));
    if (b.id !== 'lit' && b.wait) tx.lastChild.title = b.wait;
    it.appendChild(tx); row.appendChild(it);
  }
  return row;
}
/** the last trade as a decoded log card: a mono header line, then $ (decodes in) + the R pill on one baseline, NinjaTrader's own day $, the chips */
function lastCard(L) {
  const c = h('section', 'xc-last ' + L.sign); c.setAttribute('aria-label', 'Last trade');
  const hd = h('div', 'xc-last-hd xc-micro'); hd.appendChild(h('span', '', 'LOG // LAST TRADE')); hd.appendChild(h('span', 'xc-pill side ' + (L.side === 'LONG' ? 'long' : 'short'), L.side)); hd.appendChild(h('span', 'xc-why', L.why));
  hd.appendChild(h('span', 'xc-when x-num', L.when)); c.appendChild(hd);
  const row = h('div', 'xc-last-row');
  const m = h('b', 'xc-mid x-num ' + L.sign); decodeIn(m, moneyS(L.usd)); row.appendChild(m);
  if (L.r != null) row.appendChild(h('span', 'xc-rchip x-num ' + L.sign, rTxt(L.r)));
  c.appendChild(row);
  c.appendChild(h('span', 'xc-k xc-last-k', `Result (bot fills)${L.accts.length > 1 ? ` · ${L.accts.length} accounts` : ''}`));
  const rp = replay(L); if (rp) c.appendChild(rp);
  if (L.nt) { const n = h('p', 'xc-nt'); n.appendChild(h('span', 'xc-k', 'NinjaTrader day ')); n.appendChild(h('b', 'x-num ' + sgn(L.nt.usd), moneyS(L.nt.usd))); n.appendChild(h('span', 'xc-nt-age', ` · ${ageShort(L.nt.age).replace(' old', '')}`)); c.appendChild(n); }
  if (L.accts.length > 1) { const per = h('div', 'xc-chips'); for (const a of L.accts) { const x = h('span', 'x-chip xc-chip'); x.appendChild(h('small', '', a.tag)); x.appendChild(h('b', 'x-num ' + sgn(a.usd), moneyS(a.usd))); per.appendChild(x); } c.appendChild(per); }
  return c;
}

const shapeOf = (M) => `${M.state}|${M.cards.map((c) => c.key + ':' + c.levels.length + ':' + c.moved).join(',')}|${M.last ? M.last.xt + ':' + (M.last.nt ? 1 : 0) : ''}|${M.next.open ? 1 : 0}${M.next.done ? 1 : 0}|${M.price ? (M.state === 'open' && M.price.stale ? 's' : 'f') : 'n'}|${M.done ? 1 : 0}`;
function draw(root, M, demo) {
  const shape = shapeOf(M);
  if (root.__shape !== shape) {
    for (const g of root.querySelectorAll('.xc-stage')) if (g.__gl && g.__gl.view && g.__gl.view.dispose) { try { g.__gl.view.dispose(); } catch (e) { /* gone */ } }
    // the reserve: before the first real paint it only grows (the guess made at mount never shrinks into a shift); later a real state change
    // (a trade opens or closes) sets that state's height, and within one state it only grows
    clear(root); root.__shape = shape;
    const cur = getHold(root) || 0, key = stateKey(M);
    const want = holdOf(M);
    if (want >= cur || !root.__painted || root.__held === key) setHold(root, Math.max(cur, want));   // grow now, never shrink on its own
    if (want < cur) shrinkLater(root, want); else root.__want = null;   // a smaller card (a guess corrected, or a trade closed): the spare room goes at the next tap
    root.__held = key;
    const MM = M; requestAnimationFrame(() => requestAnimationFrame(() => learnHeight(root, MM)));
    // the section head (design's sechead): icon + kicker + title + one status chip
    const title = M.state === 'open' ? (M.cards.length > 1 ? `${M.cards.length} trades open` : `${M.cards[0].bot} in a trade`) : M.state === 'flat' ? 'Flat' : 'Waiting for the PC';
    const chip = demo ? ageOf(null, true) : h('span', 'x-age ' + (M.state === 'none' ? 'x-age--old' : 'x-age--fresh'), M.state === 'none' ? (M.pcAge != null ? `PC silent ${ageShort(M.pcAge).replace(' old', '')}` : 'no report') : M.state === 'open' ? 'IN TRADE' : 'FLAT');
    if (demo) chip.textContent = 'DEMO DATA';
    const D = DZ();
    let top;
    if (D && D.sechead) top = D.sechead({ icon: 'trade', title, right: chip });   // no kicker: frame's section head already says TRADE (critic round 1)
    else { top = h('header', 'x-sechead'); const tt = h('div', 'xc-tt'); tt.appendChild(h('h2', 'xc-title', title)); top.appendChild(tt); top.appendChild(chip); }
    top.classList.add('xc-top');
    root.appendChild(top);
    const body = M.state === 'open' ? M.cards.map((c) => tradeCard(c, M, demo)) : [flatCard(M, demo)];
    for (const b of body) root.appendChild(b);
  }
  for (const b of root.querySelectorAll('.xc-card')) if (b.__update) b.__update(M);
  // gl v8: a REAL target hit (the last trade closed at its target <= 5 min ago) gets one burst of gold in the world, once per trade
  const L = M.last, W = window.NQX && window.NQX.gl && window.NQX.gl.world;
  if (L && /target/i.test(L.why) && M.at - L.xt <= FRESH_EVENT_S && W && typeof W.emitter === 'function' && !reduced() && !BURST.has('tp:' + L.xt)) {
    BURST.add('tp:' + L.xt);
    try { const we = W.emitter({ preset: 'money', at: [0, 4, -18], radius: 2, shape: 'sphere' }); we.burst(240); setTimeout(() => { try { we.remove(); } catch (e) { /* gone */ } }, 4000); } catch (e) { /* no burst */ }
  }
}

// the reserved height per state (measured at 390 with design v7 + real fonts, + ~40 px headroom): kept as the slot's min-height after the swap too,
// so the real card is never taller than what was reserved (motion 12-03: the skeleton -> card swap moved the chart)
const HOLD = { open: 840, last: 560, bare: 360 };   // bare = the no-report / no-trade card: it first draws ~350 px, settles ~317 (motion round 3, real fonts): 360 covers both, no growth
// the reserve lives in a CSS variable (min-height: var(--xc-hold)), not in the slot's inline min-height: frame's slot loader writes and later
// clears that inline style for its own placeholder, which wiped the reserve and collapsed the slot (motion v7 round 2: CLS 0.138)
const getHold = (el) => parseFloat(el.style.getPropertyValue('--xc-hold')) || 0;
const setHold = (el, px0) => el.style.setProperty('--xc-hold', Math.round(px0) + 'px');
// a viewer's own measured heights win over the defaults on the next visit (per-viewer convenience only; the page works without storage)
try { const m = JSON.parse(localStorage.getItem('nqx.cockpit.h') || 'null'); if (m && typeof m === 'object') for (const k of Object.keys(HOLD)) if (m[k] > 150 && m[k] < 1600) HOLD[k] = Math.ceil(m[k]); } catch (e) { /* private mode */ }
const stateKey = (M) => (M.state === 'open' ? 'open' : M.last ? 'last' : 'bare');
const holdOf = (M) => HOLD[stateKey(M)];
/** an open trade in a post only counts for the reserve when the post is fresh (<= 20 min): a stale cached post must not reserve 840 */
function openFresh(post) {
  if (!isObj(post) || !Array.isArray(post.open) || !post.open.length) return false;
  const bars = B.unpack(post), t = bars.length ? bars[bars.length - 1][0] + B.TF : num(post.t);
  return t != null && Date.now() / 1000 - t <= 1200;
}
/** a smaller reserve waits for the user's next tap / the tab being left (a shift right after input is not a layout shift to the eye or to CLS) */
function shrinkLater(root, px0) {
  root.__want = px0;
  if (root.__wantHooked) return; root.__wantHooked = true;
  const go = () => { if (root.__want != null) { setHold(root, root.__want); root.__want = null; } };
  addEventListener('pointerdown', go, { capture: true, passive: true });
  document.addEventListener('visibilitychange', () => { if (document.hidden) go(); });
}
function learnHeight(root, M) {      // after the first real paint: never shrink the reserve, and remember the real height for this state
  const lc = root.lastElementChild; if (!lc) return;
  const hgt = Math.ceil(lc.getBoundingClientRect().bottom - root.getBoundingClientRect().top + 12); if (!(hgt > 150)) return; root.__painted = true;   // the content's own height, not the reserve
  const k = stateKey(M); setHold(root, Math.max(getHold(root) || 0, hgt));
  try { const m = JSON.parse(localStorage.getItem('nqx.cockpit.h') || '{}') || {}; m[k] = hgt; localStorage.setItem('nqx.cockpit.h', JSON.stringify(m)); } catch (e) { /* private mode */ }
}
function skeleton(root, px0) { clear(root); root.__shape = ''; setHold(root, px0); const s = h('div', 'x-card xc-card xc-skel'); s.style.height = (px0 - 12) + 'px';   // the flat card's height: no shift when it lands (motion round 1)
  s.setAttribute('aria-busy', 'true'); for (let i = 0; i < 4; i++) s.appendChild(h('div', 'xc-sk')); root.appendChild(s); }

// ------------------------------------------------------------------------------------------------ data in (the chart's feed) + mount
function fromPage() {
  const C = window.NQCHART; if (!C || !C.S) return null;
  return { post: C.S.post || null, lite: C.S.lite || null, pc: C.S.pc || null, at: C.S.fetchedAt || 0 };
}
async function fetchOwn(base) {        // a page without the chart (the lab): the same feed, read the same way
  const get = async (u, cache) => { try { const r = await fetch(u, { cache: cache || 'no-cache' }); return r.ok ? await r.text() : null; } catch (e) { return null; } };
  let feed = null; try { feed = JSON.parse((await get(base + '../status_feed.json')) || 'null'); } catch (e) { feed = null; }
  let post = null;
  for (const u of B.feedUrls(feed)) { const t = await get(u, 'no-store'); if (t == null) continue; post = await B.parseVerified(t, feed); if (post) break; }
  let lite = null;
  const F = window.PC_FEED;
  if (F && F.fetchLatest) { try { lite = await F.fetchLatest({ feedUrl: new URL(base + '../status_feed.json', location.href).href }); } catch (e) { lite = null; } }
  return { post, lite, pc: B.pcNow(lite) };
}

export function mount(el, ctx0) {
  if (!el || el.__xc) return el && el.__xc;
  const ctx = isObj(ctx0) ? ctx0 : {}, base = String(ctx.base || ''), demo = !!ctx.demo;
  const kind = String(ctx.scenario || 'long');
  el.classList.add('nqx-cockpit', 'x-root'); el.setAttribute('aria-live', 'polite');
  const st = { input: null, brief: null, M: null, timer: 0, sim: 0 };
  // reserve the final height in one step (motion round 1): an open trade already known to the page = the trade card's ~700 px, else the flat card's 440
  const known = isObj(ctx.feed) && ctx.feed.post ? ctx.feed : fromPage();
  // measured at 390 (v7 HUD, x-design): open trade 742, flat + last trade 460, flat with no closed trade / no report ~305
  const kp = known && known.post, opn = demo ? !/^(flat|none)$/.test(kind) : openFresh(kp);
  const cls = demo ? kind === 'flat' : !!(kp && Array.isArray(kp.closed) && kp.closed.length);
  const pre = Math.ceil(el.getBoundingClientRect().height || 0);   // frame's slot placeholder (data-h): never start below it, a shrink is a shift too
  skeleton(el, Math.max(pre, opn ? HOLD.open : cls ? HOLD.last : HOLD.bare));   // the state the page already knows; no post yet = the bare card (critic v8 r1: no empty landscape)
  if (!demo && !kp) {      // motion round 8: the chart post is usually a moment away: wait up to 600 ms for it and size the skeleton once (300 stays the fallback)
    const sizeFrom = (post) => { const sk = el.querySelector('.xc-skel'); if (!sk || !isObj(post)) return; const H = openFresh(post) ? HOLD.open : Array.isArray(post.closed) && post.closed.length ? HOLD.last : HOLD.bare; if (H < (getHold(el) || 0)) return; sk.style.height = (H - 12) + 'px'; setHold(el, H); };
    const E = window.NQ_EARLY && window.NQ_EARLY.text, k = E ? Object.keys(E).find((u) => /\/json\?poll=1&since=latest$/.test(u)) : null;
    const viaEarly = k && E[k] ? Promise.resolve(E[k]).then((t) => (t ? B.parse(t) : null)).catch(() => null) : new Promise(() => {});   // the same promise the chart awaits (not consumed)
    const viaEvent = new Promise((r) => addEventListener('nq-bars', () => { const f = fromPage(); r(f && f.post); }, { once: true }));
    Promise.race([viaEarly, viaEvent, new Promise((r) => setTimeout(() => r(null), 600))]).then(sizeFrom);
  }
  const render = () => { if (!st.input) return; const inp = { ...st.input, brief: st.brief || st.input.brief }; st.M = model(inp, Date.now() / 1000); draw(el, st.M, demo); };
  const tick = () => {      // every second: the ages and the time in trade (text only), a stale switch redraws
    if (document.hidden || !st.M) return;
    const now = Date.now() / 1000, P = st.M.price;
    if (P) { const age = Math.max(0, now - P.t); if ((age > STALE_S) !== P.stale) { render(); return; } for (const a of el.querySelectorAll('[data-xc-age]')) if (a.__a && a.__a.update) a.__a.update(); }
    for (const d of el.querySelectorAll('[data-since]')) d.textContent = dur(now - +d.getAttribute('data-since'));
    if (st.M.state === 'flat') for (const b of el.querySelectorAll('.xc-flat')) if (b.__update) b.__update(st.M);
  };
  const load = async () => {
    if (demo) { st.input = demoInput(kind, Date.now() / 1000); render(); return; }
    let f = isObj(ctx.feed) && (ctx.feed.post || ctx.feed.lite) ? ctx.feed : fromPage();
    // motion 12-03: never a second fetch of the bars topic on a page that has the chart. Use the page's own data: the chart's 'nq-bars'
    // event, or the head's early bars request (NQ_EARLY, awaited, not consumed). Only a page with neither (the lab) fetches for itself.
    const C = window.NQCHART, chartDone = () => !!(window.NQCHART && window.NQCHART.S && window.NQCHART.S.fetchedAt > 0);
    if (!(f && (f.post || f.lite)) && !chartDone()) {
      const E = window.NQ_EARLY && window.NQ_EARLY.text, k = E ? Object.keys(E).find((u) => /\/json\?poll=1&since=latest$/.test(u)) : null;
      const pageHasFeed = !!(C || k || document.getElementById('chartCard'));
      if (pageHasFeed) {
        const never = new Promise(() => {});
        const viaEarly = k && E[k] ? Promise.resolve(E[k]).then((t) => { const post = t ? B.parse(t) : null; return post ? { post, lite: null, pc: null } : never; }).catch(() => never) : never;
        const viaEvent = new Promise((r) => addEventListener('nq-bars', () => r(fromPage()), { once: true }));
        const viaPoll = new Promise((r) => { const t0 = Date.now(), iv = setInterval(() => { if (chartDone() || Date.now() - t0 > 3000) { clearInterval(iv); r(fromPage()); } }, 250); });   // the chart may have answered before we listened
        f = await Promise.race([viaEvent, viaEarly, viaPoll]);
      }
    } else if (!(f && (f.post || f.lite)) && chartDone()) f = fromPage();
    // the chart has answered (even "no report"): draw from its answer, honest "no report" when it has none; fetch only on a page without the chart
    st.input = f && (f.post || f.lite || chartDone()) ? f : (window.NQCHART || document.getElementById('chartCard') ? (f || { post: null, lite: null, pc: null }) : await fetchOwn(base));
    render();
  };
  if (!demo) {
    fetch(base + 'brief.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).then((b) => { st.brief = b; render(); }).catch(() => {});
    window.addEventListener('nq-bars', () => { const f = fromPage(); if (f) { st.input = f; render(); } });
  } else if (kind !== 'stale' && kind !== 'none' && !reduced()) {
    // DEMO only: the price wanders a few ticks every 1.5 s so the marker can be seen moving (labelled DEMO DATA on the card)
    st.sim = setInterval(() => { if (!st.input || !st.input.pc || document.hidden) return; st.input.pc = { px: st.input.pc.px + Math.round((Math.random() - 0.48) * 12) * TICK, t: Date.now() / 1000 }; render(); }, 1500);
  }
  st.timer = setInterval(tick, 1000);
  load();
  el.__xc = { render, model: () => st.M, stop: () => { clearInterval(st.timer); clearInterval(st.sim); } };
  return el.__xc;
}

window.NQX = window.NQX || {};
window.NQX.cockpit = { bursts: () => [...BURST], mount, model, demoInput, nextWindow, livePrice, insOf, doneToday, ntDay, ladderLayout, spread };
for (const el of document.querySelectorAll('[data-nqx="cockpit"]')) {
  const q = new URLSearchParams(location.search);
  mount(el, { base: el.getAttribute('data-base') || '', demo: q.get('demo') === '1' || el.hasAttribute('data-demo'), scenario: el.getAttribute('data-scenario') || q.get('s') || 'long' });
}
try { window.dispatchEvent(new Event('nqx-cockpit-ready')); } catch (e) { /* old phone */ }
