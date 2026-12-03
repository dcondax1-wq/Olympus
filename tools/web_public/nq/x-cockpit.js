// DASH v5 lane "cockpit" (2026-12-03): THE LIVE TRADE COCKPIT, the card the owner stares at while a trade is on.
// ES module (like nq.js). window.NQX.cockpit.mount(el, ctx) with ctx = {feed, base, demo}; or any element with data-nqx="cockpit" mounts itself.
//   model(input, nowS)  pure: input = {post (the PC's le-bars chart post), lite (the PC's status post), brief (brief.json)} -> what the card shows
//   one card per trade signal: the 50K and the 25K #2 take the same LIT signal, so they share a card with $ per account.
// Where the numbers come from (never made up): the open trades (side, size, entry, stop, target, opened) = the chart post's "open" rows
// (tools/pc_report.py pack_bars, the same post the chart draws); the live price = the newer of the chart's last bar close and the PC's
// status-post price (nqbars.pcNow, the chart's own rule); 1R = |entry - stop| while the stop is where it started, else the PC glance's risk $
// (pc.glance bots[].pos.risk_usd); the VIX band = brief.json market.vix. $ = points x contracts x $2 (MNQ, livecore.js PT_USD).
// The price's age is always on screen; after 2 minutes it freezes with a STALE badge. BLITZ never shows. Read only: sends nothing, stores nothing.
import * as B from './nqbars.js?v=b2';

export const PT_USD = 2;              // MNQ: $2 a point a contract (the bots trade micros); a row that names its instrument wins (insOf)
const AT_ID = { z50k: 'mffu50k_eval', z25k2: 'b25k_2', atlas25f: 'atlas', rapid: 'rapid', rapid25: 'rapid' };   // chart key -> the PC's id (nqbars AT_K, reversed)
/** $ a point a contract + the words, from a row's own instrument field (ins / sym); none = MNQ, labelled so */
export function insOf(r) { const v = String((isObj(r) && (r.ins || r.sym)) || '').toUpperCase();
  return /^NQ/.test(v) ? { pv: 20, unit: 'minis (NQ)', said: true } : { pv: PT_USD, unit: 'micros (MNQ)', said: /^MNQ/.test(v) }; }
export const TICK = 0.25;
export const STALE_S = 120;           // the owner's rule: the price freezes with a "stale" badge after 2 minutes
export const BANK_R = 8;
export const BE_OFF = 1.25;            // LIT breakeven + costs: at +1R the stop goes to entry + 1.25 pts (5 ticks; live_model_lit.json be_off, STRATEGY.md section 8)              // LIT banks at 8R (CLAUDE.md: one target, VIX band, banked at 8R)
const WINDOWS = [{ id: 'london', label: 'London', from: 120, to: 480 }, { id: 'ny', label: 'New York', from: 480, to: 930 }];   // = nqgoals.js ENTRY
const LIT_KEYS = { z50k: 1, z25k2: 1, rapid: 1, rapid25: 1 };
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
  if (inW && !done) return { open: true, label: inW.label, text: `${inW.label} window open now, until ${hm(inW.to)} ET (${d(inW.to - mod)} left)` };
  let add = mod < 120 && !done ? 120 - mod : 1440 - mod + 120;
  if (wd === 5 && (mod >= 930 || done)) add += 2 * 1440; else if (wd === 6) add += 1440;
  if (done) {      // the bot finished today: its next entries are the next weekday's London 02:00 (Fri -> Mon; the CME reopens Sun 18:00 ET)
    const day = add < 1440 + 120 && wd !== 5 && wd !== 6 ? 'tomorrow' : 'Monday';
    return { open: false, done: true, label: 'London', inMin: add,
      text: `${done} done for today; next entries ${day} 02:00 ET (in ${d(add)})${day === 'Monday' ? '. The market reopens Sunday 18:00 ET' : ''}` };
  }
  const when = add < 1440 ? `in ${d(add)}` : 'on Monday';
  return { open: false, label: 'London', text: `Next entry window: London 02:00 ET (${when})`, inMin: add };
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
  return { ...best, age, stale: age > STALE_S };
}

function glanceRisk(lite, bot) {
  const g = isObj(lite) && isObj(lite.pc) && isObj(lite.pc.glance) ? lite.pc.glance : null;
  const b = g ? arr(g.bots).find((x) => isObj(x) && String(x.id || '').toLowerCase() === bot.toLowerCase()) : null;
  const r = b && isObj(b.pos) ? num(b.pos.risk_usd) : null;
  return r != null && r > 0 ? r : null;
}

/** the bot's own state in the PC glance: {text, age} when it says it is done for today (same ET day, <= 6 h old), else null */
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
  const vix = vixNote(I.brief, now), done = doneToday(lite, 'lit', now), next = nextWindow(now, done ? 'LIT' : '');
  const postT = bars.length ? bars[bars.length - 1][0] + B.TF : null;
  if (!post || !bars.length) return { state: 'none', price, cards: [], last: null, next, vix, done, postT: null };
  const ok = (r) => isObj(r) && /^[a-z0-9_]{1,24}$/.test(String(r.k || '')) && !hidden(r.k, A[r.k]) && num(r.e) != null && num(r.t) != null;
  const opens = arr(post.open).filter(ok).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: Math.max(1, Math.round(num(r.q) || 1)), t: num(r.t), e: num(r.e),
    sl: num(r.sl), tp: num(r.tp), be: !!r.be, bot: botOf(r.k, A), ins: insOf(r) }));
  // one card per signal: same bot, same side, opened within 10 minutes (the 50K + 25K #2 LIT pair)
  const groups = [];
  for (const r of opens.sort((a, b) => a.t - b.t)) {
    const g = groups.find((x) => x.bot === r.bot && r.bot && x.s === r.s && Math.abs(x.t - r.t) <= 600);
    if (g) g.rows.push(r); else groups.push({ bot: r.bot, s: r.s, t: r.t, rows: [r] });
  }
  const cards = groups.map((g) => card(g, A, price, lite, vix, now));
  const closed = arr(post.closed).filter((r) => ok(r) && num(r.xt) != null).map((r) => ({ k: r.k, s: num(r.s) === -1 ? -1 : 1, q: num(r.q), t: num(r.t), xt: num(r.xt),
    e: num(r.e), x: num(r.x), usd: num(r.usd), r: num(r.r), why: String(r.why || '').toUpperCase().slice(0, 12), bot: botOf(r.k, A) })).sort((a, b) => b.xt - a.xt);
  let last = null;
  if (closed.length) {
    const h = closed[0], rows = closed.filter((r) => r.bot === h.bot && r.s === h.s && Math.abs(r.t - h.t) <= 600);
    const tot = rows.reduce((s, r) => s + (r.usd || 0), 0);
    last = { side: h.s > 0 ? 'LONG' : 'SHORT', bot: h.bot, why: B.whyText(h.why), xt: h.xt, when: B.hm(h.xt, now), ago: Math.max(0, now - h.xt), usd: Math.round(tot * 100) / 100,
      r: h.r, exit: h.x, sign: tot > 0.5 ? 'pos' : tot < -0.5 ? 'neg' : '',
      accts: rows.map((r) => ({ k: r.k, name: (A[r.k] && A[r.k].name) || r.k, tag: (A[r.k] && A[r.k].tag) || r.k, usd: r.usd, r: r.r, q: r.q })),
      nt: B.et(h.xt) && B.et(now) && B.et(h.xt).day === B.et(now).day ? ntDay(lite, rows.map((r) => r.k), now) : null };
  }
  return { state: cards.length ? 'open' : 'flat', price, cards, last, next, vix, done, postT, postAge: postT != null ? Math.max(0, now - postT) : null };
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
  const openUsd = sum('open');
  return { key: `${g.bot}:${g.s}:${g.t}`, bot: g.bot || 'BOT', side: dir > 0 ? 'LONG' : 'SHORT', dir, q, t: g.t, since: Math.max(0, now - g.t), entry: e, stop: sl, target: tp, moved,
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
  const ent = now - 41 * 60 - 12;
  if (kind === 'flat' || kind === 'none') {
    post.closed = [{ k: 'z50k', s: 1, q: 4, t: now - 5 * 3600, e: last - 140, xt: now - 4 * 3600, x: last - 140 + 186, usd: 1488, r: 3.1, why: 'TARGET' },
      { k: 'z25k2', s: 1, q: 2, t: now - 5 * 3600, e: last - 140, xt: now - 4 * 3600, x: last - 140 + 186, usd: 744, r: 3.1, why: 'TARGET' }];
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
  return { post, lite: { nt, pc: { glance: { t: now - age, bots: [{ id: 'lit', pos: kind === 'be' ? { risk_usd: 300 } : null, stage: kind === 'flat' ? 'Done for today (10/10)' : null }] } } },
    pc: { px: last, t: now - age },
    brief: { built_at: new Date((now - 3 * 3600) * 1000).toISOString(), market: { vix: { value: 21.96, band: 'elevated', day_move_pts: 370.1, date: '2026-11-30' } } } };
}

// ------------------------------------------------------------------------------------------------ the view (browser only)
const h = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (_) { return false; } };
const sgn = (v) => (v == null ? '' : v > 0.5 ? 'pos' : v < -0.5 ? 'neg' : '');

function priceChip(price, demo) {
  const w = h('div', 'xc-px');
  if (!price) { w.appendChild(h('span', 'xc-px-v', 'NQ -')); w.appendChild(h('span', 'xc-badge none', 'no price yet')); return w; }
  w.classList.toggle('stale', !!price.stale);
  const v = h('span', 'xc-px-v ag-num'); v.appendChild(h('small', '', 'NQ ')); v.appendChild(document.createTextNode(px(price.px))); w.appendChild(v);
  w.appendChild(h('span', 'xc-badge x-age ' + (price.stale ? 'stale x-age--stale' : demo ? 'live x-age--demo' : 'live x-age--fresh'), price.stale ? 'STALE' : demo ? 'DEMO' : 'LIVE'));
  const a = h('span', 'xc-age', ageShort(price.age)); a.setAttribute('data-age', ''); w.appendChild(a);
  w.appendChild(h('span', 'xc-src', `from ${price.srcText}${price.stale ? ' · frozen until a newer price comes' : ''}`));
  return w;
}

function ladder(c, price) {
  const L = h('div', 'xc-lad'); L.setAttribute('role', 'img');
  const rs = c.rungs; if (!rs.length) return L;
  const val = (x) => (c.riskPts ? x.r : (x.px - c.entry) * c.dir);         // R, or points when 1R is unknown
  const lo = Math.min(...rs.map(val)), hi = Math.max(...rs.map(val)), span = hi - lo || 1;
  const pos = (v) => 100 - ((v - lo) / span) * 100;                          // % from the top
  const track = h('div', 'xc-track'); L.appendChild(track);
  const zero = pos(0);
  for (const x of rs) {
    const row = h('div', 'xc-rung ' + x.kind); row.style.top = pos(val(x)) + '%';
    row.appendChild(h('span', 'xc-rl', x.kind === 'stop' ? (x.r != null && Math.abs(x.r) < 0.1 ? 'BE STOP' : `STOP ${x.r != null ? rS(x.r) : ''}`) : x.kind === 'entry' ? 'ENTRY · 0R' : x.kind === 'target' ? `TGT ${x.r != null ? rS(x.r) : ''}` : x.kind === 'be' ? '+1R → BE' : rS(x.r)));
    row.appendChild(h('span', 'xc-rp ag-num', px(x.px)));
    row.appendChild(h('span', 'xc-ru ag-num ' + sgn(x.usd[0] && x.usd[0].usd), x.usd.map((u) => moneyS(u.usd)).join(' · ')));
    track.appendChild(row);
  }
  const v = price && c.riskPts ? c.nowR : price ? (price.px - c.entry) * c.dir : null;
  if (v != null) {
    const cl = Math.max(lo - span * 0.04, Math.min(hi + span * 0.04, v)), p = pos(cl);
    const fill = h('div', 'xc-fill ' + (v >= 0 ? 'pos' : 'neg')); fill.style.top = Math.min(p, zero) + '%'; fill.style.height = Math.abs(zero - p) + '%'; track.appendChild(fill);
    const mk = h('div', 'xc-mark' + (price.stale ? ' stale' : '')); mk.style.top = p + '%';
    mk.appendChild(h('span', 'xc-mk-px ag-num', `${px(price.px)} · ${c.riskPts ? rTxt(v) : (v >= 0 ? '+' : '') + pts(v)}`));
    track.appendChild(mk);
    L.setAttribute('aria-label', `R ladder: price ${px(price.px)} is at ${c.riskPts ? rTxt(v) : pts(v)} between the stop ${px(c.stop)} and the target ${px(c.target)}`);
  } else L.setAttribute('aria-label', 'R ladder: no live price yet');
  return L;
}

function drawCard(c, M, demo) {
  const s = h('article', `x-card xc-card ${c.side === 'LONG' ? 'long' : 'short'}${c.sign ? ' is-' + c.sign : ''}`);
  s.setAttribute('aria-label', `${c.bot} ${c.side} ${c.q} MNQ`);
  const hd = h('header', 'xc-hd');
  hd.appendChild(h('span', 'xc-pill side', c.side));
  hd.appendChild(h('b', 'xc-bot', c.bot));
  hd.appendChild(h('span', 'xc-accts', `${c.accts.map((a) => a.q).join(' + ')} ${c.unit}`)); hd.lastChild.title = c.accts.map((a) => `${a.name} ${a.q}`).join(', ');
  const tm = h('span', 'xc-time ag-num', dur(c.since)); tm.setAttribute('data-since', String(c.t)); tm.title = `Opened ${c.opened}`; hd.appendChild(tm);
  s.appendChild(hd);
  s.appendChild(priceChip(M.price, demo));
  // the money: open $ big, then R, then $ per account
  const big = h('div', 'xc-money');
  big.appendChild(h('span', 'xc-k', c.accts.length > 1 ? `OPEN P&L · TOTAL OF ${c.accts.length} ACCOUNTS` : `OPEN P&L · ${c.accts[0].name}`));
  big.appendChild(h('b', 'xc-big ag-num ' + c.sign, c.openUsd == null ? '-' : moneyS(c.openUsd)));
  big.appendChild(h('span', 'xc-r ag-num ' + c.sign, c.nowR != null ? rTxt(c.nowR) : c.riskPts ? '-' : 'R: 1R not in the report'));
  if (c.accts.length > 1) {
    const per = h('div', 'xc-per');
    for (const a of c.accts) { const x = h('span', 'xc-per-a'); x.appendChild(h('small', '', a.name)); x.appendChild(h('b', 'ag-num ' + sgn(a.open), a.open == null ? '-' : moneyS(a.open))); per.appendChild(x); }
    big.appendChild(per);
  }
  s.appendChild(big);
  const body = h('div', 'xc-body');
  body.appendChild(ladder(c, M.price));
  const st = h('dl', 'xc-stats');
  const kv = (k, v, cls) => { st.appendChild(h('dt', '', k)); st.appendChild(h('dd', 'ag-num ' + (cls || ''), v)); };
  kv('To stop', c.toStopPts == null ? '-' : `${pts(c.toStopPts)} · ${money(c.toStopUsd)}${c.moved ? ' back' : ''}`, 'neg');
  kv('To target', c.toTgtPts == null ? '-' : `${pts(c.toTgtPts)} · ${money(c.toTgtUsd)}`, 'pos');
  kv('Entry', px(c.entry));
  kv('Stop', `${px(c.stop)}${c.moved ? ' (moved)' : ''}`, c.moved ? 'pos' : '');
  kv('Target', px(c.target));
  kv('1R', c.riskPts ? `${pts(c.riskPts)} · ${money(c.risk)}` : 'not in the report');
  kv('In trade', dur(c.since)); st.lastChild.setAttribute('data-since', String(c.t));
  body.appendChild(st);
  s.appendChild(body);
  const nx = h('div', 'xc-next'); nx.appendChild(h('span', 'xc-k', 'WHAT HAPPENS NEXT'));
  const ul = h('ul'); for (const l of c.lines) ul.appendChild(h('li', '', l)); nx.appendChild(ul);
  if (c.vix) nx.appendChild(h('p', 'xc-vix', `${c.vix.text} (VIX of ${c.vix.date})`));
  s.appendChild(nx);
  return s;
}

function drawFlat(M, demo) {
  const s = h('article', 'x-card xc-card flat');
  const hd = h('header', 'xc-hd'); hd.appendChild(h('span', 'xc-pill', 'FLAT')); hd.appendChild(h('b', 'xc-bot', 'No trade open')); s.appendChild(hd);
  s.appendChild(priceChip(M.price, demo));
  if (M.last) {
    const L = M.last, w = h('div', 'xc-money');
    w.appendChild(h('span', 'xc-k', `LAST TRADE · ${L.bot} ${L.side} · ${L.why} · TRADE RESULT (BOT FILLS)${L.accts.length > 1 ? `, TOTAL OF ${L.accts.length} ACCOUNTS` : ''}`));
    w.appendChild(h('b', 'xc-big ag-num ' + L.sign, moneyS(L.usd)));
    w.appendChild(h('span', 'xc-r ag-num ' + L.sign, `${L.r != null ? rTxt(L.r) + ' · ' : ''}closed ${L.when}${L.exit != null ? ' at ' + px(L.exit) : ''}`));
    if (L.nt) w.appendChild(h('span', 'xc-nt ag-num ' + sgn(L.nt.usd), `NinjaTrader day: ${moneyS(L.nt.usd)} (the same ${L.accts.length === 1 ? 'account' : L.accts.length + ' accounts'}, its own fills, ${ageShort(L.nt.age)})`));
    if (L.accts.length > 1) { const per = h('div', 'xc-per'); for (const a of L.accts) { const x = h('span', 'xc-per-a'); x.appendChild(h('small', '', a.name)); x.appendChild(h('b', 'ag-num ' + sgn(a.usd), moneyS(a.usd))); per.appendChild(x); } w.appendChild(per); }
    s.appendChild(w);
  } else s.appendChild(h('p', 'xc-honest', 'No closed trade in the PC\'s chart report (it holds today\'s trades).'));
  const nx = h('div', 'xc-next' + (M.next.open ? ' open' : ''));
  nx.appendChild(h('span', 'xc-k', M.next.open ? 'ENTRY WINDOW' : M.next.done ? 'DONE FOR TODAY' : 'NEXT WINDOW'));
  nx.appendChild(h('p', 'xc-win', M.next.text));
  if (M.done) nx.appendChild(h('p', 'xc-sub', `The bot says: "${M.done.text}" (PC report ${ageShort(M.done.age)})`));
  nx.appendChild(h('p', 'xc-sub', 'LIT entry windows: London 02:00-08:00 and New York 08:00-15:30 ET, Mon-Fri.'));
  s.appendChild(nx);
  return s;
}

function draw(root, M, demo) {
  clear(root);
  const top = h('div', 'xc-top'); top.appendChild(h('h2', 'xc-title', 'Live trade cockpit'));
  top.appendChild(h('span', 'xc-cnt', M.state === 'open' ? `${M.cards.length} open` : M.state === 'flat' ? 'flat' : 'waiting'));
  if (demo) top.appendChild(h('span', 'xc-badge demo x-age x-age--demo', 'DEMO DATA'));
  root.appendChild(top);
  if (M.state === 'none') {
    const s = h('article', 'xc-card none'); s.appendChild(h('p', 'xc-honest', 'No chart report from the PC yet, so no open trade can be shown. The PC posts its bars and open trades about every hour while the bots trade (01:50-16:10 ET) and right after each entry or exit.'));
    if (M.price) s.appendChild(priceChip(M.price, demo));
    s.appendChild(h('p', 'xc-win', M.next.text));
    root.appendChild(s); return;
  }
  if (M.state === 'flat') { root.appendChild(drawFlat(M, demo)); return; }
  for (const c of M.cards) root.appendChild(drawCard(c, M, demo));
  if (M.postAge != null) root.appendChild(h('p', 'xc-foot', `Open trades as of the PC's chart report ${ageShort(M.postAge).replace(' old', ' ago')}. $ = points x contracts x $${M.cards[0].pv} (${M.cards[0].unit.replace(/^.*\((.*)\)$/, '$1')}).`));
}

function skeleton(root) { clear(root); const s = h('div', 'xc-card xc-skel'); s.setAttribute('aria-busy', 'true'); for (let i = 0; i < 4; i++) s.appendChild(h('div', 'xc-sk')); root.appendChild(s); }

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
  skeleton(el);
  const render = () => { if (!st.input) return; const inp = { ...st.input, brief: st.brief || st.input.brief }; st.M = model(inp, Date.now() / 1000); draw(el, st.M, demo); };
  const tick = () => {      // every second: the ages and the time in trade (text only), a stale switch redraws
    if (document.hidden || !st.M) return;
    const now = Date.now() / 1000, P = st.M.price;
    if (P) { const age = Math.max(0, now - P.t); for (const a of el.querySelectorAll('[data-age]')) a.textContent = ageShort(age); if ((age > STALE_S) !== P.stale) render(); }
    for (const d of el.querySelectorAll('[data-since]')) d.textContent = dur(now - +d.getAttribute('data-since'));
  };
  const load = async () => {
    if (demo) { st.input = demoInput(kind, Date.now() / 1000); render(); return; }
    const f = isObj(ctx.feed) && (ctx.feed.post || ctx.feed.lite) ? ctx.feed : fromPage();
    st.input = f && (f.post || f.lite) ? f : await fetchOwn(base);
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
window.NQX.cockpit = { mount, model, demoInput, nextWindow, livePrice, insOf, doneToday, ntDay };
for (const el of document.querySelectorAll('[data-nqx="cockpit"]')) {
  const q = new URLSearchParams(location.search);
  mount(el, { base: el.getAttribute('data-base') || '', demo: q.get('demo') === '1' || el.hasAttribute('data-demo'), scenario: el.getAttribute('data-scenario') || q.get('s') || 'long' });
}
try { window.dispatchEvent(new Event('nqx-cockpit-ready')); } catch (e) { /* old phone */ }
