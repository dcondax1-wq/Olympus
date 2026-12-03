// DASH v6 BRAIN lane (dash-brain 2026-12-03): the bot's mind, live. NQX.brain.mount(el, ctx) draws the Brain section of nq/v5.html:
//   1. the brain: two lobes, LIT (violet) and ATLAS (gold); a neuron per event (armed, sweep, CISD wait, entry, break-even, target, stop,
//      done, news hold) lights from the REAL post; a calm idle pulse when nothing happens. 3D through the shared engine (NQX.gl.view, never
//      our own WebGL context); a CSS-3D / SVG poster when there is no engine, no WebGL, low power or reduced motion (never blank).
//   2. the thought stream: the last 8 steps the bots logged (lite.glog + the PC's model_state), time ET + age, short plain words.
//   3. watching now: the levels in the glance (distance in pts and $ a micro), the next entry window + countdown, the VIX band dial.
//   4. tap a lobe: a sheet with that bot's today (state, gates, trades $ + R, skipped + why); balances live in Accounts (a link, one number
//      in ONE place).
// Sources: NQ_FEED (the PC post, pc_feed.js) + ctx.feed.home() + brief.json (VIX). Nothing made up: a missing field says so, a stand-in is
// "-". BLITZ / POSEIDON / other accounts never appear (hidden or paper). ?demo=1 reads x-brain-demo.json (a real post, labelled DEMO).
// ES module (Safari 16): no lookbehind, no .at(), textContent only. model() is pure (node-tested: tests/test_dash_brain.py).
import { brain as coreBrain } from './brainviewcore.js?v=2';

const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const arr = (v) => (Array.isArray(v) ? v : []);
const isObj = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
const HIDE = /blitz|acctc|acctrb|poseidon/i;
const clean = (v, n) => String(v == null ? '' : v).replace(/✓/g, 'ok').replace(/\s*✗/g, '').replace(/\$-(\d)/g, '-$$$1').replace(/>=/g, '≥').replace(/<=/g, '≤')
  .replace(/[<>]/g, '').replace(/[\u{1F000}-\u{1FAFF}\u2600-\u27BF]/gu, '').replace(/\b[A-Z]{4,}\d*[-…]+\d{3,}\b/g, '').replace(/\s+/g, ' ').trim().slice(0, n || 200);
const usd = (v, sign) => { const n = num(v); if (n === null) return '-'; const a = '$' + Math.round(Math.abs(n)).toLocaleString('en-US'); return n < 0 && Math.round(n) ? '-' + a : sign && Math.round(n) > 0 ? '+' + a : a; };
const fmtR = (v) => { const n = num(v); if (n === null) return ''; const t = Math.abs(n).toFixed(1); return (n < 0 ? '-' : n > 0 ? '+' : '') + t + 'R'; };
const pxs = (v) => (num(v) === null ? '-' : num(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

export const BOTS = [
  { id: 'lit', name: 'LIT', tone: 'violet', what: 'Liquidity sweeps: a level is swept, then a 5-minute change of state.' },
  { id: 'atlas', name: 'ATLAS', tone: 'gold', what: 'Three lobes: EMA pullback, MACD sweep divergence, S/R day-level reclaim.' },
];
// the neurons: one per real event. Positions are in a lobe's own unit box (x 0..1 from the brain's middle outwards, y 0..1 top-down).
export const REGIONS = [
  { k: 'armed', label: 'Armed', x: 0.30, y: 0.16 },
  { k: 'sweep', label: 'Sweep', x: 0.62, y: 0.22 },
  { k: 'cisd', label: 'CISD wait', x: 0.84, y: 0.42 },
  { k: 'entry', label: 'Entry', x: 0.55, y: 0.46 },
  { k: 'be', label: 'Break-even', x: 0.26, y: 0.44 },
  { k: 'target', label: 'Target', x: 0.70, y: 0.70 },
  { k: 'stop', label: 'Stop', x: 0.40, y: 0.74 },
  { k: 'done', label: 'Done today', x: 0.16, y: 0.70 },
  { k: 'news', label: 'News hold', x: 0.88, y: 0.72 },
];
export const LINKS = [['armed', 'sweep'], ['sweep', 'cisd'], ['cisd', 'entry'], ['sweep', 'entry'], ['entry', 'be'], ['entry', 'target'], ['entry', 'stop'],
  ['be', 'stop'], ['stop', 'done'], ['target', 'done'], ['news', 'target'], ['armed', 'be'], ['news', 'cisd']];

// ------------------------------------------------------------------------------------------------ time (ET)
const ET = (() => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }); } catch (_) { return null; } })();
export function etParts(s) {
  const o = {}; if (!ET || num(s) === null) return null;
  for (const p of ET.formatToParts(new Date(s * 1000))) o[p.type] = p.value;
  const h = +o.hour % 24, m = +o.minute;
  return { wd: o.weekday, day: `${o.year}-${o.month}-${o.day}`, hm: `${String(h).padStart(2, '0')}:${o.minute}`, min: h * 60 + m, sec: +o.second };
}
const hmMin = (hm) => { const m = /^(\d{1,2}):(\d\d)$/.exec(String(hm || '')); return m ? (+m[1] % 24) * 60 + +m[2] : null; };
/** the epoch second of an "HH:MM" ET clock, the latest one at or before the reference second (logs only look back) */
export function instantOf(hm, refS) {
  const p = etParts(refS), m = hmMin(hm); if (!p || m === null) return null;
  const back = ((p.min - m) % 1440 + 1440) % 1440;
  return refS - p.sec - back * 60;
}
export function ageText(sec) { const n = num(sec); if (n === null) return '-'; if (n < 90) return 'now'; if (n < 3600) return `${Math.round(n / 60)} min`; if (n < 172800) return `${Math.round(n / 3600)} h`; return `${Math.round(n / 86400)} d`; }
export const ageLevel = (sec, warn, bad) => (num(sec) === null ? 'bad' : sec > bad ? 'bad' : sec > warn ? 'warn' : 'ok');
const sessionOf = (min) => (min === null ? '' : min >= 1080 || min < 120 ? 'Asia' : min < 480 ? 'London' : 'New York');
const durS = (min) => { const h = Math.floor(min / 60), m = Math.round(min % 60); return h ? `${h}h ${String(m).padStart(2, '0')}m` : `${m}m`; };
const dur = (min) => { const h = Math.floor(min / 60), m = Math.round(min % 60); return h ? `${h} h ${String(m).padStart(2, '0')} min` : `${m} min`; };

/** LIT's entry window (02:00-15:30 ET, Mon-Fri): open now or the next one + the minutes to it */
export function windowOf(nowS) {
  const p = etParts(nowS); if (!p) return { open: false, text: 'Clock unknown', mins: null, label: '' };
  const wd = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.wd), mod = p.min + p.sec / 60, weekday = wd >= 1 && wd <= 5;
  const L = (m) => (m < 480 ? 'London' : 'New York');
  if (weekday && mod >= 120 && mod < 930) return { open: true, label: `${L(mod)} window open`, text: `closes 15:30 ET`, mins: 930 - mod, frac: (mod - 120) / 810 };
  let add = 0;
  if (weekday && mod < 120) add = 120 - mod;
  else {
    let k = 1; let d = (wd + 1) % 7; while (d === 0 || d === 6) { k++; d = (d + 1) % 7; }
    add = (1440 - mod) + (k - 1) * 1440 + 120;
  }
  return { open: false, label: 'Next: London 02:00 ET', text: add < 1440 ? `in ${dur(add)}` : `in ${dur(add)}`, mins: add, frac: 0 };
}
/** the VIX dial: brief.market.vix -> value, band, the LIT target move, age in days */
export function vixOf(brief, nowS) {
  const v = isObj(brief) && isObj(brief.market) && isObj(brief.market.vix) ? brief.market.vix : null;
  if (!v || num(v.value) === null) return null;
  const d = Date.parse(String(v.date || '') + 'T21:00:00Z'), age = Number.isFinite(d) && num(nowS) !== null ? Math.max(0, nowS - d / 1000) : null;
  const val = num(v.value), band = String(v.band || (val < 15 ? 'calm' : val < 20 ? 'normal' : val < 30 ? 'elevated' : 'high')).slice(0, 20);
  return { value: val, band, frac: Math.max(0, Math.min(1, (val - 10) / 30)), move: num(v.day_move_pts), date: String(v.date || '').slice(0, 10), age,
    tone: val < 15 ? 'good' : val < 20 ? 'calm' : val < 30 ? 'warn' : 'bad' };
}

// ------------------------------------------------------------------------------------------------ events from the post
const PAT = [
  ['news', /\bnews\b|data release|cpi|fomc|nfp|hold for/i],
  ['stop', /stop(ped)?\s*(hit|out)|\bstopped\b|exit[: ]+stop|hit (the|its) stop|-1(\.0+)?R\b/i],
  ['target', /target (hit|reached|filled)|exit[: ]+target|banked|took profit/i],
  ['be', /break-?even|\bBE\b|stop (moved|to) (to )?entry/i],
  ['entry', /\b(entered|entry filled|filled|in a trade|position open|limit filled)\b/i],
  ['cisd', /cisd|change of state|confirm(ation)?/i],
  ['sweep', /\bswept\b|\bsweep\b/i],
  ['done', /done for (the day|today)|day is done|one trade a day|window .*over/i],
  ['armed', /\b(armed|disarmed)\b/i],
];
export function eventOf(text) { const t = String(text || ''); for (const [k, re] of PAT) if (re.test(t)) return k; return null; }
const LIT_STAGE = (n) => (n === null ? null : n >= 10 ? 'done' : n >= 9 ? 'entry' : n >= 8 ? 'entry' : n >= 5 ? 'cisd' : n >= 2 ? 'sweep' : null);
const ATLAS_STATE = { signal: 'sweep', armed: 'cisd', trade: 'entry', done: 'done' };
function shortThought(t) {
  let s = clean(t, 400), title = '';
  const m = /^Now:\s*([^-–]{2,40}?)\s+[-–]\s+(.*)$/.exec(s);
  if (m) { title = m[1].trim(); s = m[2]; }
  s = s.replace(/^Before \d\d:\d\d ET \(no entries yet\):\s*/i, '').replace(/\s*\(=\s*/g, ' (');
  const line = (title ? `${title} · ` : '') + s;
  return line.length > 96 ? line.slice(0, 94).replace(/\s+\S*$/, '') + '…' : line;
}

/** the PC's state line in short words: 'LIT: done for today (STOP -1.02R, $-213); 1 trade a day' -> 'LIT · done · stop -$213 (-1.0R)' */
export function plainState(ms, name) {
  const t = clean(String(ms || '').replace(/^(LIT|ATLAS):\s*/i, ''), 200);
  const d = /done for (?:the day|today)\s*\((TARGET|STOP|BE|BREAK-?EVEN|FLAT)[^,]*?(-?\d+(?:\.\d+)?)R,\s*(-?\$-?[\d,]+)\)/i.exec(t);
  if (d) { const u = num(d[3].replace(/[$,]/g, '')), r = num(d[2]); return `${name} · done · ${d[1].toLowerCase().replace('break-even', 'BE')} ${usd(u, true)} (${fmtR(r)})`; }
  if (/done for (the day|today)/i.test(t)) return `${name} · done today`;
  const w = /^waiting for (.+?)(?:\s*\((.+)\))?$/i.exec(t);
  if (w) return `${name} · waiting for ${w[1]}`;
  return `${name} · ${shortThought(t)}`;
}

function glanceBots(lite, home) {
  const H = isObj(home) ? home : {}, L = isObj(lite) ? lite : {};
  const g = (isObj(H.live) && isObj(H.live.pc) && isObj(H.live.pc.glance) && H.live.pc.glance) || (isObj(L.pc) && isObj(L.pc.glance) && L.pc.glance) || (isObj(L.glance) && L.glance) || null;
  return { g, bot: (id) => arr(g && g.bots).find((b) => isObj(b) && b.id === id) || null };
}

/** The whole Brain from the real post. lite = the PC post (NQ_FEED), home = ../home.json, brief = brief.json, nowS = epoch s. Pure. */
export function model(lite, home, brief, nowS) {
  const L = isObj(lite) ? lite : null, now = num(nowS) !== null ? num(nowS) : Date.now() / 1000;
  const postT = L ? num(L.t) : null, postAge = postT !== null ? Math.max(0, now - postT) : null;
  const pcT = L && isObj(L.pc) ? num(L.pc.t) || postT : postT;
  const G = glanceBots(L, home), notes = [];
  if (!L) notes.push('No PC report yet.');
  else if (postAge > 3600) notes.push(`The PC's last report is ${ageText(postAge)} old: the brain shows that moment, not now.`);
  const todayET = etParts(now) ? etParts(now).day : '';
  const trades = arr(L && isObj(L.board) ? L.board.trades : null).filter(isObj);
  const bots = BOTS.map((B) => {
    const gb = G.bot(B.id), core = coreBrain(B.id === 'lit' ? 'lit' : 'atlas', { lite: L || undefined, home: isObj(home) ? home : undefined }, now);
    const ar = L && isObj(L.ar) && Array.isArray(L.ar[B.id]) ? L.ar[B.id] : null;
    const on = ar ? !!ar[0] : gb ? gb.on !== false : null, armed = ar ? !!ar[1] : gb ? !!gb.armed : null;
    const glog = arr(L && isObj(L.glog) ? L.glog[B.id] : null).filter((x) => Array.isArray(x) && x.length >= 2);
    const events = [];
    for (const [hm, text] of glog) {
      const k = eventOf(text), at = postT !== null ? instantOf(hm, pcT || postT) : null;
      if (!k || HIDE.test(String(text))) continue;
      const min = hmMin(hm);
      events.push({ k, hm: String(hm).slice(0, 5), at, age: at !== null ? Math.max(0, now - at) : null, session: k === 'sweep' ? sessionOf(min) : '', text: shortThought(text) });
    }
    const tradesToday = trades.filter((t) => t.acct === B.id && (String(t.day || '') === todayET || (num(t.entry_t) !== null && etParts(num(t.entry_t)) && etParts(num(t.entry_t)).day === todayET)))
      .map((t) => ({ hm: num(t.entry_t) !== null && etParts(num(t.entry_t)) ? etParts(num(t.entry_t)).hm : '', side: String(t.side || '').toUpperCase().slice(0, 5), exit: String(t.exit || (t.open ? 'OPEN' : '')).toUpperCase().slice(0, 10),
        usd: num(t.usd), r: num(t.r), est: !!(t.est || t.usd_est), paper: t.src === 'paper', member: clean(t.member, 12), open: !!t.open, at: num(t.exit_t) || num(t.entry_t) }));
    for (const t of tradesToday) {
      const k = t.open ? 'entry' : /STOP/.test(t.exit) ? 'stop' : /TARGET/.test(t.exit) ? 'target' : /BE|BREAK/.test(t.exit) ? 'be' : null;
      if (k && t.at) events.push({ k, hm: etParts(t.at) ? etParts(t.at).hm : '', at: t.at, age: Math.max(0, now - t.at), session: '', text: `${t.side} ${t.exit || 'open'} ${t.est ? '~' : ''}${usd(t.usd, true)}${t.paper ? ' (paper)' : ''}` });
    }
    // the state the bot is in NOW (from its stage / lobe states) lights its neuron fully while the post is fresh
    let nowK = null, stageText = '', stageN = null;
    if (B.id === 'lit') {
      const m = /\((\d{1,2})\/10\)/.exec(String(gb && gb.stage || '')); stageN = m ? +m[1] : null;
      nowK = LIT_STAGE(stageN); stageText = clean(gb && gb.stage, 40) || clean(core.stage, 40);
    } else {
      const lobes = arr(L && isObj(L.bx) && isObj(L.bx.atlas) ? L.bx.atlas.l : null).filter(Array.isArray);
      const rank = ['window', 'signal', 'armed', 'trade', 'done'];
      const best = lobes.slice().sort((a, b) => rank.indexOf(String(b[1])) - rank.indexOf(String(a[1])))[0];
      nowK = best ? ATLAS_STATE[String(best[1])] || null : null;
      stageText = lobes.length ? lobes.map((l) => `${clean(l[0], 6)} ${clean(l[1], 10)}`).join(' · ') : '';
    }
    const wait = clean(gb && gb.wait, 300);
    if (/\bnews\b/i.test(wait)) nowK = 'news';
    const msB = L && isObj(L.pc) && L.pc.model_state ? String(L.pc.model_state) : L && L.model_state ? String(L.model_state) : '';
    if (msB && new RegExp('^' + B.name + '\\b', 'i').test(msB)) {
      const mk = eventOf(msB);
      if (mk === 'done' || mk === 'news' || (mk && !nowK)) nowK = mk;
      if (!stageText) stageText = clean(msB.replace(/^(LIT|ATLAS):\s*/i, ''), 40);
    }
    const stale = postAge === null || postAge > 3600;
    const heat = {};
    for (const R of REGIONS) heat[R.k] = 0;
    for (const e of events) if (e.age !== null && e.age < 6 * 3600) heat[e.k] = Math.max(heat[e.k], Math.max(0.22, 1 - e.age / 7200));
    if (armed) heat.armed = Math.max(heat.armed, 0.55);
    if (nowK && !stale) heat[nowK] = 1;
    if (stale) for (const k in heat) heat[k] = Math.min(heat[k], 0.35);
    const latest = events.slice().sort((a, b) => (b.at || 0) - (a.at || 0))[0] || null;
    const state = !L ? 'no report' : on === false ? 'off' : armed === false ? 'not armed' : nowK === 'done' ? 'done today' : nowK === 'news' ? 'news hold' : nowK === 'entry' ? 'in a trade' : nowK === 'cisd' ? 'waiting to confirm' : nowK === 'sweep' ? 'sweep seen' : 'watching';
    const skipped = arr(core.skipped).slice(-3).reverse().map((s) => ({ hm: s.hm, side: s.side, why: clean(s.why, 90) }));
    const gates = arr(core.flow).slice(0, 12).map((f) => ({ label: clean(f.label, 22), state: f.state }));
    const risk = arr(core.risk).filter((r) => !/room|balance|loss limit/i.test(r.k)).map((r) => ({ k: r.k, v: r.v, sub: clean(r.sub, 60) }));
    return { id: B.id, name: B.name, tone: B.tone, what: B.what, has: !!(gb || glog.length || core.has), on, armed, live: !!(gb && /live|atlas/i.test(String(gb.mode || ''))),
      state, nowK, stageN, stageText, wait: shortThought(wait), waitFull: wait, heat, events: events.sort((a, b) => (b.at || 0) - (a.at || 0)), latest,
      trades: tradesToday, dayUsd: tradesToday.length ? tradesToday.filter((t) => !t.paper).reduce((s, t) => s + (t.usd || 0), 0) : null, skipped, skippedN: clean(core.skippedN, 60), gates, risk, notes: arr(core.notes).map((n) => clean(n, 160)) };
  });
  // the thought stream: every logged step of both bots + the PC's own state line, newest first, 8 rows
  const rows = [];
  for (const b of bots) {
    for (const [hm, text] of arr(L && isObj(L.glog) ? L.glog[b.id] : null).filter((x) => Array.isArray(x) && x.length >= 2)) {
      if (HIDE.test(String(text))) continue;
      const at = postT !== null ? instantOf(hm, pcT || postT) : null;
      rows.push({ bot: b.id, name: b.name, tone: b.tone, hm: String(hm).slice(0, 5), at, age: at !== null ? Math.max(0, now - at) : null, text: shortThought(text), full: clean(text, 300), k: eventOf(text) });
    }
  }
  for (const b of bots) for (const t of b.trades) {
    if (!t.at) continue;
    const p = etParts(t.at), txt = t.open ? `In a ${t.side.toLowerCase()} trade${t.member ? ' (' + t.member + ')' : ''}` : `${t.side} ${t.exit ? t.exit.toLowerCase() : 'closed'}${t.member ? ' (' + t.member + ')' : ''}: ${t.est ? '~' : ''}${usd(t.usd, true)}, ${fmtR(t.r)}${t.paper ? ' · paper' : ''}`;
    rows.push({ bot: b.id, name: b.name, tone: b.tone, hm: p ? p.hm : '', at: t.at, age: Math.max(0, now - t.at), text: txt, full: txt, k: t.open ? 'entry' : /STOP/.test(t.exit) ? 'stop' : /TARGET/.test(t.exit) ? 'target' : null });
  }
  const ms = L && isObj(L.pc) && L.pc.model_state ? L.pc.model_state : L ? L.model_state : null;
  if (ms && !HIDE.test(String(ms)) && pcT !== null) {
    const b = /atlas/i.test(String(ms)) && !/^LIT/i.test(String(ms)) ? bots[1] : bots[0], p = etParts(pcT);
    rows.push({ bot: b.id, name: b.name, tone: b.tone, hm: p ? p.hm : '', at: pcT, age: Math.max(0, now - pcT), text: plainState(String(ms), b.name), full: clean(ms, 300), k: eventOf(ms), now: true });
  }
  rows.sort((a, b) => (b.at || 0) - (a.at || 0));
  const seen = new Set(), stream = [];
  for (const r of rows) { const key = r.bot + r.text; if (seen.has(key)) continue; seen.add(key); stream.push(r); if (stream.length >= 8) break; }
  // watching now: the levels LIT watches (glance), the window, the VIX band
  const gl = G.bot('lit'), px = gl ? num(gl.px) : L ? num(L.price) : null;
  const levels = arr(gl && gl.lv).filter((x) => Array.isArray(x) && num(x[1]) !== null).map(([nm, p, d]) => {
    const dist = px !== null ? num(p) - px : num(d);   // signed from the price when we have it (the glance's own distance is unsigned)
    return { name: clean(nm, 28), px: num(p), dist, side: dist === null ? '' : dist > 0 ? 'above' : 'below', micro: dist === null ? null : Math.abs(dist) * 2 };
  }).sort((a, b) => Math.abs(a.dist === null ? 1e9 : a.dist) - Math.abs(b.dist === null ? 1e9 : b.dist)).slice(0, 4);
  const any = bots.some((b) => b.nowK && b.nowK !== 'done');
  const XL = L && isObj(L.bx) && isObj(L.bx.lit) && Array.isArray(L.bx.lit.n) ? L.bx.lit.n : null, AB = L && isObj(L.ab) ? L.ab : null;
  const setups = XL ? { seen: XL ? num(XL[0]) : null, blocked: XL ? num(XL[1]) || 0 : 0, skipped: bots.reduce((n, b) => n + b.skipped.length, 0), atlasSkipped: AB ? num(AB.hn) || 0 : 0 } : null;
  return { t: postT, age: postAge, setups, ageLv: ageLevel(postAge, 20 * 60, 60 * 60), price: px, bots, stream, levels, window: windowOf(now), vix: vixOf(brief, now), idle: !any, notes };
}

// ------------------------------------------------------------------------------------------------ drawing (browser only)
const HAS_DOM = typeof document !== 'undefined';
const NS = 'http://www.w3.org/2000/svg';
const h = (tag, cls, text, at) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null && text !== '') e.textContent = String(text); if (at) for (const k in at) if (at[k] != null) e.setAttribute(k, String(at[k])); return e; };
const sv = (tag, at) => { const e = document.createElementNS(NS, tag); if (at) for (const k in at) e.setAttribute(k, String(at[k])); return e; };
const clear = (el) => { while (el && el.firstChild) el.removeChild(el.firstChild); };
const reduced = () => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || document.documentElement.classList.contains('x-calm'); } catch (_) { return false; } };
const motionLow = () => { try { const Mo = window.NQX && window.NQX.motion; return !!(Mo && typeof Mo.low === 'function' && Mo.low()); } catch (_) { return false; } };
const lowPower = () => { try { return /[?&](lite|lowpower)=1\b/.test(location.search) || document.documentElement.classList.contains('x-lite') || (navigator.connection && navigator.connection.saveData); } catch (_) { return false; } };
const ICON = {
  brain: 'M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 3h0a3 3 0 0 0 3-3V7a3 3 0 0 0-3-3zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 3h0a3 3 0 0 1-3-3',
  eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2',
  layers: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5',
  sparkle: 'M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z',
  close: 'M6 6l12 12M18 6L6 18',
  forward: 'M5 12h14M13 6l6 6-6 6',
};
const DZ = () => (HAS_DOM && window.NQX && window.NQX.design && typeof window.NQX.design.card === 'function' ? window.NQX.design : null);
/** an icon from the design set (NQX.icons, v6) when it is on the page, else our own line icon of the same name */
const icon = (k, size) => {
  const I = HAS_DOM && window.NQX && window.NQX.icons;
  if (I && typeof I.get === 'function') { try { const n = I.get(k, { size: size || 18 }); if (n) return n; } catch (_) { /* ours */ } }
  const s = sv('svg', { viewBox: '0 0 24 24', width: size || 18, height: size || 18, 'aria-hidden': 'true', class: 'xb-ic' }); s.appendChild(sv('path', { d: ICON[k] || ICON.sparkle })); return s;
};
const AGE = { now: 0, demo: false };   // the clock the chips read (the demo post's own "now" on ?demo=1)
/** the one age chip style: design's age() (LIVE / 7 min / STALE 14:02 / DEMO) when present, else ours. sec = age in seconds. */
const chip = (sec, warn, bad, demo) => {
  const D = DZ();
  if (D && D.age) { try { return D.age(sec === null || sec === undefined ? null : AGE.now - sec, { now: AGE.now, fresh: Math.min(warn, 120), stale: bad, demo: !!demo }).el; } catch (_) { /* ours */ } }
  if (demo) return h('span', 'xb-age xb-age-demo', 'DEMO');
  if (sec === null || sec === undefined) return h('span', 'xb-age xb-age-none', 'no data');
  const lv = ageLevel(sec, warn, bad), c = h('span', `xb-age xb-age-${lv}`, lv === 'bad' && sec > bad ? `STALE ${ageText(sec)}` : ageText(sec)); if (lv === 'ok' && sec !== null && sec < 300) c.classList.add('xb-live'); return c;
};
/** a glass panel: design's card() when present, else our own glass section with the same parts */
const panel = (o) => {
  const D = DZ();
  if (D) { try { const c = D.card({ title: o.title, icon: o.icon, ts: o.ts === undefined ? undefined : o.ts === null ? null : o.ts, demo: o.demo, ageOpts: { now: AGE.now, fresh: 120, stale: o.stale || 3600 }, cls: `xb-card ${o.cls || ''}` }); return { el: c.el, body: c.body }; } catch (_) { /* ours */ } }
  const el = h('section', `xb-card xb-own ${o.cls || ''}`), head = h('header', 'xb-head'), ht = h('div', 'xb-ht');
  ht.appendChild(icon(o.icon)); ht.appendChild(h('h3', '', o.title)); head.appendChild(ht);
  if (o.ts !== undefined || o.demo) head.appendChild(chip(o.ts === null || o.ts === undefined ? null : AGE.now - o.ts, 20 * 60, o.stale || 3600, o.demo));
  el.appendChild(head); const body = h('div', 'xb-body'); el.appendChild(body); return { el, body };
};

/** an organic lobe outline (polar wobble), mirrored for the right lobe; cx/cy centre in the 400x280 poster */
function lobePath(cx, cy, rx, ry, flip, seed) {
  const pts = [];
  for (let i = 0; i <= 48; i++) {
    const a = (i / 48) * Math.PI * 2, w = 1 + 0.045 * Math.sin(a * 7 + seed) + 0.03 * Math.sin(a * 13 + seed * 2);
    let x = Math.cos(a) * rx * w, y = Math.sin(a) * ry * w;
    if ((flip ? x > 0 : x < 0) === false && Math.abs(x) > 0) x *= 0.72;           // flatter on the inner (middle) side
    pts.push(`${(cx + x).toFixed(1)},${(cy + y).toFixed(1)}`);
  }
  return `M${pts.join('L')}Z`;
}
function gyri(g, cx, cy, rx, ry, flip, cls) {
  const d = flip ? -1 : 1;
  for (let i = 0; i < 6; i++) {
    const y = cy - ry * 0.7 + i * ry * 0.28, x0 = cx - d * rx * 0.55, x1 = cx + d * rx * 0.6;
    g.appendChild(sv('path', { d: `M${x0},${y} Q${cx},${y - 16 + (i % 2) * 30} ${x1},${y + 6}`, class: cls }));
  }
}
const POS = (lobe, R) => {   // a region's spot in the poster
  const left = lobe === 0, cx = left ? 118 : 282, rx = 92, ry = 104;
  return { x: cx + (left ? -1 : 1) * (R.x - 0.45) * rx * 1.55, y: 140 + (R.y - 0.45) * ry * 1.7 };
};

function poster(host, M, onLobe) {
  const svg = sv('svg', { viewBox: '0 0 400 280', width: 400, height: 280, preserveAspectRatio: 'xMidYMid meet', class: 'xb-poster', role: 'img', 'aria-label': 'The bot brain: LIT on the left, ATLAS on the right; lit neurons are real events' });
  const defs = sv('defs');
  for (const [id, c0, c1] of [['xbV', '#b98cff', '#2a1552'], ['xbG', '#f7d77c', '#3a2a08']]) {
    const g = sv('radialGradient', { id, cx: '50%', cy: '42%', r: '62%' });
    g.appendChild(sv('stop', { offset: '0', 'stop-color': c0, 'stop-opacity': '.42' })); g.appendChild(sv('stop', { offset: '1', 'stop-color': c1, 'stop-opacity': '.06' }));
    defs.appendChild(g);
  }
  const f = sv('filter', { id: 'xbGlow', x: '-50%', y: '-50%', width: '200%', height: '200%' });
  f.appendChild(sv('feGaussianBlur', { stdDeviation: '3.2', result: 'b' }));
  const mg = sv('feMerge'); mg.appendChild(sv('feMergeNode', { in: 'b' })); mg.appendChild(sv('feMergeNode', { in: 'SourceGraphic' })); f.appendChild(mg); defs.appendChild(f);
  svg.appendChild(defs);
  svg.appendChild(sv('ellipse', { cx: 200, cy: 262, rx: 150, ry: 12, class: 'xb-floor' }));
  M.bots.forEach((b, i) => {
    const g = sv('g', { class: `xb-lobe xb-${b.tone}${b.nowK ? ' xb-active' : ''}`, tabindex: '0', role: 'button', 'aria-label': `${b.name}: ${b.state}. Open its day.` });
    const cx = i === 0 ? 118 : 282, flip = i === 1;
    g.appendChild(sv('path', { d: lobePath(cx, 140, 96, 108, flip, i ? 2.1 : 0.7), class: 'xb-shell', fill: `url(#${i ? 'xbG' : 'xbV'})` }));
    const gy = sv('g', { class: 'xb-gyri' }); gyri(gy, cx, 140, 96, 108, flip, 'xb-gy'); g.appendChild(gy);
    const net = sv('g', { class: 'xb-net' });
    for (const [a, c] of LINKS) {
      const A = POS(i, REGIONS.find((r) => r.k === a)), C = POS(i, REGIONS.find((r) => r.k === c)), hot = Math.min(b.heat[a], b.heat[c]);
      net.appendChild(sv('line', { x1: A.x.toFixed(1), y1: A.y.toFixed(1), x2: C.x.toFixed(1), y2: C.y.toFixed(1), class: `xb-syn${hot > 0.2 ? ' xb-syn-on' : ''}`, style: `opacity:${(0.18 + hot * 0.7).toFixed(2)}` }));
    }
    g.appendChild(net);
    for (const R of REGIONS) {
      const p = POS(i, R), v = b.heat[R.k] || 0, n = sv('g', { class: `xb-n${v >= 0.99 ? ' xb-now' : v > 0.2 ? ' xb-lit' : ''}`, 'data-k': R.k });
      n.appendChild(sv('circle', { cx: p.x.toFixed(1), cy: p.y.toFixed(1), r: (3 + v * 5).toFixed(1), class: 'xb-dot', filter: v > 0.2 ? 'url(#xbGlow)' : null, style: `opacity:${(0.35 + v * 0.65).toFixed(2)}` }));
      if (v >= 0.5) { const t = sv('text', { x: p.x.toFixed(1), y: (p.y - 11).toFixed(1), class: 'xb-nl', 'text-anchor': 'middle' }); t.textContent = R.label; n.appendChild(t); }
      g.appendChild(n);
    }
    const lab = sv('text', { x: cx, y: 28, class: 'xb-ln', 'text-anchor': 'middle' }); lab.textContent = b.name; g.appendChild(lab);
    g.addEventListener('click', () => onLobe(b.id));
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onLobe(b.id); } });
    svg.appendChild(g);
  });
  svg.appendChild(sv('path', { d: 'M200 40 C 196 100, 204 180, 200 252', class: 'xb-fissure' }));
  host.appendChild(svg);
  return svg;
}

/** the 3D brain through the ONE shared engine (x-gl: NQX.gl.view(el, setup, {poster})). The engine owns the canvas, DPR, pausing off
 *  screen / hidden tab and the quality tier; quality 'off' (reduced motion, Save-Data, no WebGL, slow phone) = our SVG poster stays. */
const L3 = (i, R) => {   // a region's spot on the front of lobe i (x0 = brain middle), in world units
  const side = i ? 1 : -1, lx = (R.x - 0.45) * 1.05, ly = (0.45 - R.y) * 1.55, rx = 0.78, ry = 1.0, rz = 0.95;
  const q = 1 - (lx / rx) * (lx / rx) - (ly / ry) * (ly / ry);
  return [side * (0.86 + lx), ly, rz * Math.sqrt(Math.max(0.05, q)) * 0.98];
};
function gl3d(host, getM) {
  const G = window.NQX && window.NQX.gl;
  if (!G || typeof G.view !== 'function' || motionLow()) return null;
  try {
    return G.view(host, (ctx) => {
      const T = ctx.THREE, H = ctx.h || {}, scene = ctx.scene, cam = ctx.camera, hi = ctx.quality !== 'low';
      host.parentNode.parentNode.classList.add('xb-3d');
      cam.position.set(0, 0.1, 5.4); cam.lookAt(0, 0, 0);
      const COL = ['#9d59ee', '#f1c14b'], root = new T.Group(); root.rotation.x = 0.12; scene.add(root);
      const dotTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
        g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
        const t = new T.CanvasTexture(c); t.minFilter = T.LinearFilter; t.generateMipmaps = false; return t; })();
      const coreGeo = new T.SphereGeometry(0.045, 10, 8);   // one geometry for all 18 neurons
      let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
      const lobes = [0, 1].map((i) => {
        const side = i ? 1 : -1, grp = new T.Group(); grp.position.x = side * 0.86; root.add(grp);
        // the cortex: a point cloud on a folded ellipsoid (gyri = sine folds), flat on the middle side, a sparse core inside
        const N = hi ? 1800 : 900, P = new Float32Array(N * 3);
        for (let k = 0; k < N; k++) {
          const u = rnd() * 2 - 1, th = rnd() * Math.PI * 2, s = Math.sqrt(1 - u * u);
          let x = s * Math.cos(th), y = u, z = s * Math.sin(th);
          const fold = 1 + 0.075 * Math.sin(x * 11 + y * 4) * Math.cos(y * 9 - z * 3) + 0.035 * Math.sin(z * 15 + x * 5);
          const r = k % 7 === 0 ? Math.pow(rnd(), 0.5) * 0.85 : fold;
          x *= r * 0.78; y *= r * 1.0; z *= r * 0.95;
          if (x * side < 0) x *= 0.55;                                        // the medial side is flatter (the two halves meet)
          P[k * 3] = x; P[k * 3 + 1] = y; P[k * 3 + 2] = z;
        }
        const pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(P, 3));
        const pm = new T.PointsMaterial({ color: COL[i], map: dotTex, size: hi ? 0.062 : 0.075, transparent: true, opacity: 0.55, depthWrite: false, blending: T.AdditiveBlending, sizeAttenuation: true });
        grp.add(new T.Points(pg, pm));
        let shell = null;
        if (H.glowMat) { shell = new T.Mesh(new T.SphereGeometry(1, 40, 28), H.glowMat(COL[i], { power: 2.4, intensity: 1.1, opacity: 0.55 })); shell.scale.set(0.62, 1.0, 0.92); shell.position.x = side * 0.17; grp.add(shell); }
        // neurons + synapses (world coords, so they sit on the front of the cortex)
        const dots = REGIONS.map((R) => {
          const p = L3(i, R), core = new T.Mesh(coreGeo, new T.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.5 }));
          core.position.set(p[0], p[1], p[2]); root.add(core);
          const glow = H.glowSprite ? H.glowSprite(COL[i], 0.5) : null; if (glow) { glow.position.copy(core.position); root.add(glow); }
          return { k: R.k, label: R.label, core, glow, lab: null, p };   // the label sprite is made the first time the neuron lights (a canvas each)
        });
        const LP = new Float32Array(LINKS.length * 6);
        LINKS.forEach(([a, c], j) => { const A = dots.find((d) => d.k === a).p, C2 = dots.find((d) => d.k === c).p; LP.set(A, j * 6); LP.set(C2, j * 6 + 3); });
        const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.BufferAttribute(LP, 3));
        const lm = new T.LineBasicMaterial({ color: COL[i], transparent: true, opacity: 0.25, blending: T.AdditiveBlending, depthWrite: false });
        root.add(new T.LineSegments(lg, lm));
        const sparks = LINKS.map(([a, c], j) => ({ a: dots.find((d) => d.k === a).p, c: dots.find((d) => d.k === c).p, ka: a, kc: c, sp: null, off: j * 0.37, col: i ? '#ffe39a' : '#d9c2ff' }));   // a spark sprite is made when its path first goes hot
        const name = H.textSprite ? H.textSprite(i ? 'ATLAS' : 'LIT', { height: 0.2, color: COL[i], weight: 800 }) : null;
        if (name) { name.position.set(side * 0.86, 1.22, 0.2); root.add(name); }
        return { grp, pm, shell, dots, lm, sparks };
      });
      return {
        update(dt, t) {
          const M = getM(); if (!M) return;
          root.rotation.y = Math.sin(t * 0.16) * 0.32; root.rotation.x = 0.12 + Math.sin(t * 0.11) * 0.05;
          lobes.forEach((L, i) => {
            const b = M.bots[i]; if (!b) return;
            const breathe = 0.5 + 0.5 * Math.sin(t * 1.05 + i * 1.7), act = b.nowK ? 1 : 0;
            L.pm.opacity = 0.32 + 0.16 * breathe + 0.12 * act;
            if (L.shell && L.shell.material.uniforms) L.shell.material.uniforms.uO.value = 0.35 + 0.25 * breathe + 0.2 * act;
            let hot = 0;
            for (const d of L.dots) {
              const v = b.heat[d.k] || 0, pulse = v >= 0.99 ? 0.75 + 0.25 * Math.sin(t * 4.2) : 1, s = 1 + v * 1.6 * pulse;
              d.core.scale.set(s, s, s); d.core.material.opacity = 0.25 + 0.75 * v;
              if (d.glow) { d.glow.material.opacity = v * pulse; const g = 0.25 + v * 0.75; d.glow.scale.set(g, g, 1); }
              if (v >= 0.5 && !d.lab && H.textSprite) { d.lab = H.textSprite(d.label, { height: 0.16, color: 'white', weight: 700, glowColor: 'rgba(0,0,0,.98)' }); d.lab.position.set(d.p[0], d.p[1] + 0.2, d.p[2] + 0.12); d.lab.renderOrder = 10; root.add(d.lab); }
              if (d.lab) d.lab.visible = v >= 0.5;
              hot = Math.max(hot, v);
            }
            L.lm.opacity = 0.12 + 0.3 * hot;
            for (const S of L.sparks) {
              const v = Math.min(b.heat[S.ka] || 0, b.heat[S.kc] || 0) || ((b.heat[S.ka] || 0) >= 0.99 || (b.heat[S.kc] || 0) >= 0.99 ? 0.4 : 0);
              if (v > 0.2 && !S.sp && H.glowSprite) { S.sp = H.glowSprite(S.col, 0.16); root.add(S.sp); }
              if (!S.sp) continue;
              S.sp.visible = v > 0.2;
              if (!S.sp.visible) continue;
              const f = (t * 0.55 + S.off) % 1;
              S.sp.position.set(S.a[0] + (S.c[0] - S.a[0]) * f, S.a[1] + (S.c[1] - S.a[1]) * f, S.a[2] + (S.c[2] - S.a[2]) * f);
              S.sp.material.opacity = v * Math.sin(f * Math.PI);
            }
          });
        },
        resize(w, h) { cam.aspect = w / Math.max(1, h); cam.position.z = w / h < 1.3 ? 6.6 : 5.4; cam.updateProjectionMatrix(); },
        still: true,
        dispose() { dotTex.dispose(); host.parentNode && host.parentNode.parentNode && host.parentNode.parentNode.classList.remove('xb-3d'); },
      };
    }, { poster: () => () => {} });
  } catch (e) { return null; }
}

function dial(V) {
  const s = sv('svg', { viewBox: '0 0 120 70', width: 120, height: 70, class: 'xb-dial', role: 'img', 'aria-label': V ? `VIX ${V.value.toFixed(1)}, ${V.band}` : 'VIX not in this build' });
  const arc = (a0, a1) => { const p = (a) => [60 + 48 * Math.cos(Math.PI * (1 - a)), 62 - 48 * Math.sin(Math.PI * (1 - a))]; const [x0, y0] = p(a0), [x1, y1] = p(a1); return `M${x0.toFixed(1)} ${y0.toFixed(1)} A48 48 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`; };
  s.appendChild(sv('path', { d: arc(0, 1), class: 'xb-dial-bg' }));
  if (V) {
    if (V.frac > 0.01) s.appendChild(sv('path', { d: arc(0, V.frac), class: 'xb-dial-v' }));
    const a = Math.PI * (1 - V.frac), x = 60 + 40 * Math.cos(a), y = 62 - 40 * Math.sin(a);
    s.appendChild(sv('line', { x1: 60, y1: 62, x2: x.toFixed(1), y2: y.toFixed(1), class: 'xb-needle' }));
  }
  s.appendChild(sv('circle', { cx: 60, cy: 62, r: 4, class: 'xb-hub' }));
  return s;
}

function sheet(root, M, id, hooks) {
  const b = M.bots.find((x) => x.id === id); if (!b) return;
  let dlg = root.querySelector('dialog.xb-sheet');
  if (!dlg) { dlg = h('dialog', 'xb-sheet'); root.appendChild(dlg); dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); }); }
  clear(dlg); dlg.className = `xb-sheet xb-${b.tone}`; dlg.setAttribute('aria-label', `${b.name} today`);
  const top = h('div', 'xb-sh-top');
  top.appendChild(h('span', 'xb-grab', '', { 'aria-hidden': 'true' }));
  const tl = h('div', 'xb-sh-title'); tl.appendChild(h('b', '', b.name)); tl.appendChild(h('span', `xb-pill xb-st-${b.nowK || 'idle'}`, b.state)); top.appendChild(tl);
  const x = h('button', 'xb-x', '', { type: 'button', 'aria-label': 'Close' }); x.appendChild(icon('close', 20)); x.addEventListener('click', () => dlg.close()); top.appendChild(x);
  dlg.appendChild(top);
  dlg.appendChild(h('p', 'xb-sh-what', b.what));
  const st = h('div', 'xb-sh-grid');
  const cell = (k, v, cls) => { const c = h('div', 'xb-cell'); c.appendChild(h('span', 'xb-k', k)); c.appendChild(h('b', cls || '', v)); st.appendChild(c); };
  cell('Program', b.on === null ? '-' : b.on ? 'on' : 'off', b.on ? 'xb-good' : b.on === false ? 'xb-bad' : '');
  cell('Armed', b.armed === null ? '-' : b.armed ? 'yes' : 'no', b.armed ? 'xb-good' : b.armed === false ? 'xb-bad' : '');
  cell('Stage', b.stageN ? `${b.stageN}/10` : b.stageText ? b.stageText.split(' · ')[0] : '-');
  cell('Trades', String(b.trades.filter((t) => !t.paper).length));
  dlg.appendChild(st);
  if (b.waitFull) { const n = h('div', 'xb-sh-now'); n.appendChild(h('span', 'xb-k', 'Thinking')); n.appendChild(h('p', '', b.waitFull)); dlg.appendChild(n); }
  if (b.gates.length) {
    const gw = h('div', 'xb-gates', '', { 'aria-label': 'Its gates now' });
    for (const g of b.gates) gw.appendChild(h('span', `xb-gate xb-g-${g.state}`, g.label));
    dlg.appendChild(gw);
  }
  const tr = h('div', 'xb-sh-sec'); tr.appendChild(h('h4', '', 'Today\'s trades'));
  if (!b.trades.length) tr.appendChild(h('p', 'xb-muted', 'No trade today.'));
  for (const t of b.trades) {
    const r = h('div', 'xb-trade');
    r.appendChild(h('span', 'xb-t', t.hm || '-'));
    r.appendChild(h('span', 'xb-tx', `${t.member ? t.member + ' · ' : ''}${t.side} · ${t.exit || 'open'}${t.paper ? ' · paper' : ''}`));
    r.appendChild(h('b', t.usd === null ? '' : t.usd >= 0 ? 'xb-good' : 'xb-bad', (t.est ? '~' : '') + usd(t.usd, true), t.est ? { title: 'estimated (no fill yet)' } : null));
    r.appendChild(h('span', 'xb-r', fmtR(t.r)));
    tr.appendChild(r);
  }
  dlg.appendChild(tr);
  if (b.risk.length) {
    const rk = h('div', 'xb-sh-sec'); rk.appendChild(h('h4', '', 'Next trade'));
    for (const r of b.risk) { const row = h('div', 'xb-kv'); row.appendChild(h('span', '', r.k)); row.appendChild(h('b', '', r.v)); rk.appendChild(row); }
    dlg.appendChild(rk);
  }
  if (b.skipped.length) {
    const sk = h('div', 'xb-sh-sec'); sk.appendChild(h('h4', '', `Skipped${b.skippedN ? ' · ' + b.skippedN : ''}`));
    for (const s of b.skipped) { const row = h('div', 'xb-kv'); row.appendChild(h('span', 'xb-t', `${s.hm} ${s.side || ''}`.trim())); row.appendChild(h('span', 'xb-tx', s.why)); sk.appendChild(row); }
    dlg.appendChild(sk);
  }
  const a = h('a', 'xb-link', '', { href: '#accounts' }); a.appendChild(h('span', '', 'Balance, room and payout: Accounts')); a.appendChild(icon('forward', 18));
  a.addEventListener('click', () => { try { dlg.close(); } catch (_) { /* closed */ } });
  dlg.appendChild(a);
  try { dlg.showModal(); } catch (_) { dlg.setAttribute('open', ''); }
  if (hooks && hooks.opened) hooks.opened(id);
}

function draw(root, M, S, only1) {
  clear(root);
  AGE.now = S.nowS(); AGE.demo = S.demo;
  const D = DZ(), lead = M.stream[0];
  // the section top: one line of what the bots are doing
  const sub = !M.t ? 'No PC report yet' : M.bots.map((b) => `${b.name} ${b.state}`).join(' · ');
  const framed = !!(root.closest && root.closest('[data-nqf-panel]'));
  if (framed) root.appendChild(h('p', 'xb-kick', sub));
  else if (D && D.sechead) root.appendChild(D.sechead({ icon: 'brain', title: 'Brain', sub }));
  else { const sh = h('header', 'xb-sechead'); sh.appendChild(icon('brain', 22)); const t = h('div', ''); t.appendChild(h('h2', '', 'Brain')); t.appendChild(h('p', '', sub)); sh.appendChild(t); root.appendChild(sh); }
  if (S.demo) root.appendChild(h('div', 'xb-demo', 'DEMO · a real past post, not now'));
  // 1. the mind: the brain stage, the lobe tags, the one live thought
  const mind = panel({ title: 'Brain', icon: 'brain', ts: M.t, demo: S.demo, cls: 'xb-mind' });
  if (!S.stage) { S.stage = h('div', 'xb-stage'); S.tilt = h('div', 'xb-tilt'); S.glEl = h('div', 'xb-gl', '', { 'aria-hidden': 'true' }); S.tilt.appendChild(S.glEl); S.stage.appendChild(S.tilt); }
  const stage = S.stage, tilt = S.tilt;
  for (const n of [].slice.call(stage.querySelectorAll('.xb-poster, .xb-tags'))) n.parentNode.removeChild(n);
  poster(tilt, M, (id) => sheet(root, S.M, id, S.hooks));
  const tags = h('div', 'xb-tags');
  for (const b of M.bots) {
    const t = h('button', `xb-tag xb-${b.tone}`, '', { type: 'button', 'aria-label': `${b.name}: ${b.state}. Open its day.` });
    t.appendChild(h('b', '', b.name)); t.appendChild(h('span', '', b.stageN ? `${b.state} · ${b.stageN}/10` : b.state));
    t.addEventListener('click', () => sheet(root, S.M, b.id, S.hooks));
    tags.appendChild(t);
  }
  stage.appendChild(tags);
  mind.body.appendChild(stage);
  const now = h('div', 'xb-now');
  if (lead) { now.appendChild(h('span', `xb-dotb xb-${lead.tone}`, '', { 'aria-hidden': 'true' })); now.appendChild(h('p', '', lead.text)); }
  else now.appendChild(h('p', 'xb-muted', M.notes[0] || 'No thought logged yet.'));
  mind.body.appendChild(now);
  for (const n of M.notes.slice(lead ? 0 : 1, 2)) mind.body.appendChild(h('p', 'xb-note', n));
  root.appendChild(mind.el);
  if (only1) return { stage, tilt, count: null, bar: null };
  // 2. the thought stream (the lead line above is its newest step)
  const ts = panel({ title: 'Thought stream', icon: 'layers', ts: M.stream.length ? M.stream[0].at : null, demo: S.demo, stale: 3 * 3600, cls: 'xb-stream' });
  const ol = h('ol', 'xb-list', '', { 'aria-label': 'The last steps the bots logged' });
  if (M.stream.length < 2) ol.appendChild(h('li', 'xb-muted', M.stream.length ? 'No earlier step in this post.' : 'No steps logged in this post.'));
  M.stream.slice(lead ? 1 : 0).forEach((r, i) => {
    const li = h('li', `xb-row xb-${r.tone}${r.now ? ' xb-row-now' : ''}`, '', { title: r.full, style: `--i:${i}` });
    li.appendChild(h('span', 'xb-t', r.hm));
    li.appendChild(h('span', 'xb-bot', r.name));
    li.appendChild(h('span', 'xb-tx', r.text));
    li.appendChild(chip(r.age, 3 * 3600, 12 * 3600));
    ol.appendChild(li);
  });
  ts.body.appendChild(ol); root.appendChild(ts.el);
  // 3. watching now: the window, the VIX band, the levels
  const wn = panel({ title: 'Watching now', icon: 'eye', ts: M.t, demo: S.demo, cls: 'xb-watch' });
  const grid = h('div', 'xb-wgrid x-grid');
  const su = M.setups, win = h('div', 'xb-tile x-tile xb-setups');
  const wk = h('span', 'xb-k x-tile__k'); wk.appendChild(icon('target', 14)); wk.appendChild(h('span', '', 'Setups today')); win.appendChild(wk);
  win.appendChild(h('b', 'xb-big x-num', su && su.seen !== null ? String(su.seen) : '—'));
  win.appendChild(h('span', 'xb-sub', su ? `${su.skipped} skipped · ${su.blocked} blocked` : 'not in this post'));
  const tl = h('a', 'xb-tlink', '', { href: '#trade' }); tl.appendChild(h('span', '', 'Window: Trade')); tl.appendChild(icon('forward', 14)); win.appendChild(tl);
  grid.appendChild(win);
  const vx = h('div', 'xb-tile x-tile xb-vix');
  const vk = h('span', 'xb-k x-tile__k'); vk.appendChild(icon('bolt', 14)); vk.appendChild(h('span', '', 'VIX band')); vx.appendChild(vk);
  vx.appendChild(dial(M.vix));
  if (M.vix) {
    const vr = h('div', 'xb-vrow'); vr.appendChild(h('b', `xb-big x-num xb-${M.vix.tone}`, M.vix.value.toFixed(1))); vr.appendChild(h('span', 'xb-sub', M.vix.band)); vx.appendChild(vr);
    if (M.vix.move !== null) vx.appendChild(h('span', 'xb-sub', `target ±${Math.round(M.vix.move)} pts`));
    vx.appendChild(chip(M.vix.age, 26 * 3600, 2 * 86400, S.demo));
  } else vx.appendChild(h('span', 'xb-sub', '— not in this build'));
  grid.appendChild(vx);
  wn.body.appendChild(grid);
  const lv = h('div', 'xb-levels');
  if (!M.levels.length) lv.appendChild(h('p', 'xb-muted', 'No sweep levels in this post.'));
  for (const l of M.levels) {
    const r = h('div', `xb-lv xb-${l.side || 'flat'}`);
    r.appendChild(h('span', 'xb-lvn', l.name));
    r.appendChild(h('b', 'xb-lvp x-num', pxs(l.px)));
    r.appendChild(h('span', 'xb-lvd', l.dist === null ? '—' : `${l.dist > 0 ? '▲' : '▼'} ${Math.abs(l.dist).toFixed(1)} pts · ${usd(l.micro)}/micro`));
    lv.appendChild(r);
  }
  wn.body.appendChild(lv);
  root.appendChild(wn.el);
  return { stage, tilt, count: null, bar: null };
}

function tiltOn(stage, tilt) {
  if (reduced()) return () => {};
  let raf = 0, tx = 0, ty = 0;
  const set = () => { raf = 0; tilt.style.transform = `rotateX(${(-ty * 8).toFixed(2)}deg) rotateY(${(tx * 10).toFixed(2)}deg)`; };
  const mv = (e) => { const r = stage.getBoundingClientRect(); if (!r.width) return; tx = ((e.clientX - r.left) / r.width - 0.5) * 2; ty = ((e.clientY - r.top) / r.height - 0.5) * 2; if (!raf) raf = requestAnimationFrame(set); };
  const lv = () => { tx = 0; ty = 0; if (!raf) raf = requestAnimationFrame(set); };
  stage.addEventListener('pointermove', mv, { passive: true }); stage.addEventListener('pointerleave', lv);
  return () => { stage.removeEventListener('pointermove', mv); stage.removeEventListener('pointerleave', lv); if (raf) cancelAnimationFrame(raf); };
}

const cssOnce = () => {
  if (!HAS_DOM || document.querySelector('link[data-nqx-css="brain"], link[data-xb-css]')) return;
  const l = document.createElement('link'); l.rel = 'stylesheet'; l.setAttribute('data-xb-css', '1');
  try { l.href = new URL('./x-brain.css?v=3', import.meta.url).href; } catch (_) { l.href = 'x-brain.css?v=3'; }
  document.head.appendChild(l);
};

/** the brain's data, shared by mount() and mini(): the PC post (NQ_FEED, live), ../home.json, brief.json; ?demo = x-brain-demo.json */
function source(ctx, onChange) {
  const C = isObj(ctx) ? ctx : {}, F = isObj(C.feed) ? C.feed : {}, demo = !!C.demo;
  const S = { demo, lite: null, home: null, brief: null, dead: false };
  const at = (u) => { try { return new URL(u, C.base || (HAS_DOM ? document.baseURI : '')).href; } catch (_) { return u; } };
  const json = (u) => (typeof F.json === 'function' ? Promise.resolve(F.json(u)).catch(() => null)
    : typeof fetch === 'function' ? fetch(at(u), { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null) : Promise.resolve(null));
  S.nowS = () => (demo && S.lite && num(S.lite.t) ? num(S.lite.t) + 120 : Date.now() / 1000);
  S.model = () => model(S.lite, S.home, S.brief, S.nowS());
  const fire = () => { if (!S.dead) onChange(S); };
  let unsub = null;
  const brief = json('brief.json').then((b) => { S.brief = b; });
  if (demo) Promise.all([json('x-brain-demo.json'), brief]).then(([d]) => { S.lite = d && isObj(d.lite) ? d.lite : null; S.brief = (d && d.brief) || S.brief; fire(); });
  else {
    const home = typeof F.home === 'function' ? Promise.resolve(F.home()).catch(() => null) : json('../home.json');
    Promise.all([home, brief]).then(([hm]) => { S.home = hm; fire(); });
    const NF = HAS_DOM ? window.NQ_FEED : null;
    if (NF && typeof NF.on === 'function') unsub = NF.on((post) => { S.lite = post; fire(); });
    else if (NF && typeof NF.cached === 'function') S.lite = NF.cached();
  }
  S.stop = () => { S.dead = true; if (unsub) unsub(); };
  return S;
}

/** mount(el, ctx): the Brain section. ctx = { base, demo, feed: { json(u), home(), pc } } (the frame's ctx; every field optional).
 *  Returns { update(lite), open('lit'|'atlas'), model(), destroy() }. */
export function mount(el, ctx) {
  cssOnce();
  el.classList.add('xb-root', 'x-root');
  let parts = null, view = null, untilt = () => {}, timer = 0, glTry = 0;
  const S = source(ctx, () => render());
  S.hooks = isObj(ctx) && ctx.hooks ? ctx.hooks : null;
  const want3d = () => { if (view || S.dead || !S.glEl) return; view = gl3d(S.glEl, () => S.M); if (view && view.invalidate) view.invalidate(700); };
  function render() {
    if (S.dead) return;
    S.M = S.model();
    const first = !parts;
    parts = draw(el, S.M, S, first);
    if (first) {
      // motion: the first task draws the kicker + the Brain card (poster); the other cards next frame; the 3D scene when the phone is idle
      const raf = HAS_DOM && window.requestAnimationFrame ? window.requestAnimationFrame.bind(window) : (f) => setTimeout(f, 16);
      const idle = HAS_DOM && window.requestIdleCallback ? (f) => window.requestIdleCallback(f, { timeout: 600 }) : (f) => setTimeout(f, 120);
      raf(() => { if (!S.dead && parts) { parts = draw(el, S.M, S); idle(want3d); } });
      untilt = tiltOn(parts.stage, parts.tilt);
      // load order never matters: no engine yet = the poster now, the 3D the moment NQX.gl turns up (its ready promise, the page load, or a short poll)
      if (HAS_DOM) {   // load order never matters: the 3D the moment NQX.gl is there, always on an idle slice
        const later = () => idle(want3d), G = window.NQX && window.NQX.gl;
        if (G && G.ready && typeof G.ready.then === 'function') G.ready.then(later, () => {});
        window.addEventListener('nqx-gl-ready', later, { once: true });
        if (document.readyState !== 'complete') window.addEventListener('load', later, { once: true });
        let n = 0; glTry = setInterval(() => { if (view || S.dead || ++n > 40) { clearInterval(glTry); return; } later(); }, 1500);
      }
    } else if (view && view.invalidate) view.invalidate(700);
  }
  const live = () => !!(S.M && S.M.age !== null && S.M.age < 3600 && S.M.bots.some((b) => b.nowK && b.nowK !== 'done'));
  const pulse = setInterval(() => { if (view && view.invalidate && live() && (!HAS_DOM || document.visibilityState !== 'hidden')) view.invalidate(750); }, 3000);   // one heartbeat (~half the neuron's 1.5 s pulse) every 3 s while a bot is live
  const onMotion = () => {
    if (motionLow()) { if (view && view.remove) { try { view.remove(); } catch (_) { /* gone */ } } view = null; if (S.stage) S.stage.classList.remove('xb-3d'); }
    else want3d();
  };
  if (HAS_DOM) window.addEventListener('nqx:motion', onMotion);
  const tick = () => {
    if (S.dead || !parts || !S.M) return;
    const W = windowOf(S.nowS()); if (parts.count) parts.count.textContent = W.mins === null ? '—' : durS(W.mins);
    if (parts.bar) parts.bar.style.transform = `scaleX(${(W.frac || 0).toFixed(3)})`;
  };
  render();
  timer = setInterval(() => { if (!HAS_DOM || document.visibilityState !== 'hidden') tick(); }, 30000);
  return {
    update(lite) { S.lite = lite; render(); },
    open(id) { if (S.M) sheet(el, S.M, id, S.hooks); },
    model() { return S.M; },
    destroy() { S.stop(); clearInterval(timer); clearInterval(glTry); clearInterval(pulse); if (HAS_DOM) window.removeEventListener('nqx:motion', onMotion); untilt(); if (view && view.remove) { try { view.remove(); } catch (_) { /* gone */ } } clear(el); el.classList.remove('xb-root', 'x-root'); },
  };
}

/** mini(el, ctx): the Command overview's "Brain pulse" tile (~160x120 css px): the two lobes as the poster (no extra 3D context),
 *  at most 4 words, the post's age (DEMO on ?demo=1). The frame makes the tile a link to #brain. Returns { destroy() }. */
export function mini(el, ctx) {
  cssOnce();
  el.classList.add('xb-root', 'x-root', 'xb-mini-root');
  const S = source(ctx, () => paint());
  function paint() {
    if (S.dead) return;
    const M = S.model(); AGE.now = S.nowS();
    clear(el);
    const box = h('div', 'xb-mini');
    poster(box, M, () => {});
    const b = M.bots.find((x) => x.nowK && x.nowK !== 'done') || M.bots.find((x) => x.nowK) || null;
    const words = !M.t ? 'No report yet' : b ? `${b.name} ${b.state}`.split(' ').slice(0, 4).join(' ') : 'Both bots idle';
    const foot = h('div', 'xb-mini-foot');
    foot.appendChild(h('span', `xb-mini-w${b ? ' xb-' + b.tone : ''}`, words));
    foot.appendChild(chip(M.age, 20 * 60, 60 * 60, S.demo));
    box.appendChild(foot);
    box.setAttribute('aria-label', `Brain: ${words}`);
    el.appendChild(box);
  }
  paint();
  const timer = setInterval(() => { if (!HAS_DOM || document.visibilityState !== 'hidden') paint(); }, 60000);
  return { destroy() { S.stop(); clearInterval(timer); clear(el); el.classList.remove('xb-root', 'x-root', 'xb-mini-root'); } };
}

if (HAS_DOM) { const N = window.NQX = window.NQX || {}; N.brain = { mount, mini, model, BOTS, REGIONS }; try { document.dispatchEvent(new CustomEvent('nqx:ready', { detail: { lane: 'brain' } })); } catch (_) { /* old */ } }
