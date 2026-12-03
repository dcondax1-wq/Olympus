// DASH v8 BRAIN lane (dash8-brain 2026-12-03; v6 dash-brain): the bots' mind, live. v8 = ONE 3D brain, five areas (LIT, ATLAS, Market, Risk, News), synapses = real events, tap = camera fly + the area's thoughts. NQX.brain.mount(el, ctx) draws the Brain section of nq/v5.html:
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
import { brain as coreBrain } from './brainviewcore.js?v=3';

const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const arr = (v) => (Array.isArray(v) ? v : []);
const isObj = (v) => !!v && typeof v === 'object' && !Array.isArray(v);
const HIDE = /blitz|acctc|acctrb|poseidon/i;
const clean = (v, n) => String(v == null ? '' : v).replace(/\u2713/g, 'ok').replace(/\s*\u2717/g, '').replace(/\$-(\d)/g, '-$$$1').replace(/>=/g, '≥').replace(/<=/g, '≤')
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

// ------------------------------------------------------------------------------------------------ v7: the decision log + the network it fires through
// LIT's pipeline as network layers, in the order a setup passes them (bx.lit.s checks; 5m CISD has no check of its own: it is the trigger)
export const LIT_NET = [
  { k: 'window', label: 'Window', x: 0.50, y: 0.08 }, { k: 'depth', label: 'Sweep depth', x: 0.28, y: 0.22 }, { k: 'idm', label: 'Inducement', x: 0.70, y: 0.30 },
  { k: 'disp', label: 'Displacement', x: 0.36, y: 0.42 }, { k: 'cisd', label: '5m CISD', x: 0.66, y: 0.52 }, { k: 'monday', label: 'Side rule', x: 0.26, y: 0.62 },
  { k: 'stop', label: 'Stop size', x: 0.62, y: 0.72 }, { k: 'target', label: 'Target room', x: 0.34, y: 0.82 }, { k: 'entry', label: 'Entry', x: 0.56, y: 0.94 },
];
const LIT_STAGE_NODE = { 2: 'depth', 3: 'idm', 4: 'disp', 5: 'cisd', 6: 'stop', 7: 'cisd', 8: 'entry', 9: 'entry' };
const LIT_STATUS = { filled: 'filled', armed: 'armed', tapped: 'armed', entering: 'armed', rejected: 'blocked', blocked: 'blocked' };
/** the decision log: every check the bots made, newest first. Each: { bot, hm, at, age, side, verdict, ok, path: [{k, label, ok, txt}], failAt } */
export function decisionsOf(L, nowS) {
  const out = [], postT = isObj(L) ? num(L.t) : null; if (!isObj(L)) return out;
  const bxT = isObj(L.bx) ? num(L.bx.t) || postT : postT, X = isObj(L.bx) && isObj(L.bx.lit) ? L.bx.lit : null;
  const lab = (k) => (LIT_NET.find((n) => n.k === k) || { label: k }).label;
  for (const r of arr(X && X.s).filter((r) => Array.isArray(r) && r.length >= 5)) {
    const chk = {}; for (const c of arr(r[4])) if (Array.isArray(c)) chk[c[0]] = c;
    const path = [], st = LIT_STATUS[r[2]] || 'blocked'; let failAt = null;
    for (const n of LIT_NET) {
      if (n.k === 'entry') { const ok = st !== 'blocked' && !(chk.day && !chk.day[1]); path.push({ k: 'entry', label: 'Entry', ok, txt: chk.day && !chk.day[1] ? 'a trade already today' : st }); if (!ok && failAt === null) failAt = 'entry'; break; }
      if (n.k === 'cisd') { path.push({ k: 'cisd', label: n.label, ok: true, txt: 'the trigger' }); continue; }
      const c = chk[n.k]; if (!c) continue;
      path.push({ k: n.k, label: n.label, ok: !!c[1], txt: clean(c[2], 40) });
      if (!c[1] && (failAt === null || n.k === r[3])) { failAt = n.k; if (n.k === r[3]) break; }
    }
    const fa = failAt ? path.findIndex((p) => p.k === failAt) : -1; if (fa >= 0) path.length = fa + 1;
    const at = bxT !== null ? instantOf(r[0], bxT) : null, side = r[1] === 'L' ? 'LONG' : 'SHORT';
    const why = failAt ? path[path.length - 1] : null;
    out.push({ bot: 'lit', name: 'LIT', tone: 'violet', hm: String(r[0]).slice(0, 5), at, age: at !== null ? Math.max(0, nowS - at) : null, side, src: 'setup',
      ok: !failAt, verdict: failAt ? `blocked at ${lab(failAt).toLowerCase()}${why && why.txt ? ': ' + why.txt : ''}` : st === 'filled' ? 'filled' : 'armed', path, failAt });
  }
  // the sweeps LIT logged (glog): a depth check each ("Swept PDH 26,435.75 (7.70 ATR deep; deep enough + check mark)")
  for (const g of arr(isObj(L.glog) ? L.glog.lit : null)) {
    if (!Array.isArray(g) || g.length < 2) continue;
    const t = String(g[1]), m = /Swept\s+(.+?)\s+\(([\d.]+)\s*ATR deep;\s*([^)]*)\)/i.exec(t); if (!m) continue;
    const ok = /deep enough|\u2713/.test(m[3]) && !/\u2717|needs/.test(m[3]), at = postT !== null ? instantOf(g[0], num(isObj(L.pc) && L.pc.t) || postT) : null;
    out.push({ bot: 'lit', name: 'LIT', tone: 'violet', hm: String(g[0]).slice(0, 5), at, age: at !== null ? Math.max(0, nowS - at) : null, side: '', src: 'sweep', ok,
      verdict: `${clean(m[1], 28)} swept ${m[2]} ATR: ${ok ? 'deep enough' : 'too shallow'}`, path: [{ k: 'depth', label: 'Sweep depth', ok, txt: `${m[2]} ATR` }], failAt: ok ? null : 'depth' });
  }
  // ATLAS: each member's checks now (bx.atlas.l), its first failing check or armed
  const A = isObj(L.bx) && isObj(L.bx.atlas) ? arr(L.bx.atlas.l).filter(Array.isArray) : [];
  A.forEach((l) => {
    const checks = arr(l[3]).filter(Array.isArray), path = [{ k: `${l[0]}`, label: clean(l[0], 6), ok: true, txt: clean(l[1], 12) }];
    let failAt = null;
    for (const c of checks) { path.push({ k: `${l[0]}:${clean(c[0], 30)}`, label: clean(c[0], 30), ok: !!c[1], txt: clean(c[2], 24) }); if (!c[1]) { failAt = path[path.length - 1].k; break; } }
    const armed = Array.isArray(l[4]) && !failAt; if (armed) path.push({ k: 'armed', label: 'Armed', ok: true, txt: `${String(l[4][0]).toUpperCase()} ${pxs(l[4][1])}` });
    out.push({ bot: 'atlas', name: 'ATLAS', tone: 'gold', member: clean(l[0], 6), hm: bxT !== null && etParts(bxT) ? etParts(bxT).hm : '', at: bxT, age: bxT !== null ? Math.max(0, nowS - bxT) : null,
      side: armed ? String(l[4][0]).toUpperCase() : '', src: 'lobe', ok: !failAt, verdict: armed ? `${clean(l[0], 6)} armed ${String(l[4][0]).toUpperCase()} ${pxs(l[4][1])}` : failAt ? `${clean(l[0], 6)}: ${path[path.length - 1].label}: no` : `${clean(l[0], 6)} ${clean(l[1], 12)}`, path, failAt });
  });
  // today's real trades: a full path to the entry
  const today = etParts(nowS) ? etParts(nowS).day : '';
  for (const t of arr(isObj(L.board) ? L.board.trades : null).filter(isObj)) {
    if (t.acct !== 'lit' && t.acct !== 'atlas') continue;
    const et = num(t.entry_t), p = et !== null ? etParts(et) : null; if (!p || (p.day !== today && String(t.day || '') !== today)) continue;
    const lit = t.acct === 'lit', usdv = num(t.usd);
    out.push({ bot: t.acct, name: lit ? 'LIT' : 'ATLAS', tone: lit ? 'violet' : 'gold', hm: p.hm, at: et, age: Math.max(0, nowS - et), side: String(t.side || '').toUpperCase().slice(0, 5), src: 'trade', ok: true,
      verdict: `${String(t.side || '').toUpperCase().slice(0, 5)} ${String(t.exit || (t.open ? 'open' : '')).toLowerCase()} ${t.est ? '~' : ''}${usd(usdv, true)} (${fmtR(t.r)})${t.src === 'paper' ? ' · paper' : ''}`,
      path: lit ? LIT_NET.map((n) => ({ k: n.k, label: n.label, ok: true, txt: '' })) : [{ k: clean(t.member, 6) || 'ATLAS', label: clean(t.member, 6) || 'ATLAS', ok: true, txt: '' }, { k: 'armed', label: 'Armed', ok: true, txt: '' }], failAt: null, usd: usdv, r: num(t.r) });
  }
  return out.filter((d) => d.at !== null).sort((a, b) => b.at - a.at);
}
/** the network each brain fires through: LIT = its 9 pipeline nodes; ATLAS = one branch per member (its checks) joining at Armed.
 *  Each node carries today's real pass / fail counts from the decision log. */
export function netOf(bot, decisions, stageN) {
  const D = decisions.filter((d) => d.bot === bot), nodes = [];
  if (bot === 'lit') for (const n of LIT_NET) nodes.push({ ...n });
  else {
    const members = []; for (const d of D) if (d.src === 'lobe' && members.indexOf(d.member) < 0) members.push(d.member);
    members.forEach((m, i) => {
      const d = D.find((x) => x.src === 'lobe' && x.member === m), steps = d.path.filter((p) => p.k !== 'armed'), x = members.length === 1 ? 0.5 : 0.18 + (0.64 * i) / (members.length - 1);
      steps.forEach((p, j) => nodes.push({ k: p.k, label: p.label, x, y: 0.08 + (0.66 * j) / Math.max(1, steps.length) }));
    });
    nodes.push({ k: 'armed', label: 'Armed', x: 0.5, y: 0.82 });
    nodes.push({ k: 'trade', label: 'Trade', x: 0.5, y: 0.95 });
  }
  for (const n of nodes) { n.pass = 0; n.fail = 0; }
  const byK = {}; nodes.forEach((n, i) => { byK[n.k] = i; });
  for (const d of D) for (const p of d.path) { const i = byK[p.k]; if (i === undefined) continue; if (p.ok) nodes[i].pass++; else nodes[i].fail++; }
  if (bot === 'atlas') for (const d of D) if (d.src === 'trade') nodes[byK.trade].pass++;
  const links = [];
  if (bot === 'lit') for (let i = 0; i < nodes.length - 1; i++) links.push([i, i + 1]);
  else {
    let prev = null, prevX = null;
    nodes.forEach((n, i) => { if (n.k === 'armed' || n.k === 'trade') return; if (prev !== null && prevX === n.x) links.push([prev, i]); else if (prev !== null) links.push([prev, byK.armed]); prev = i; prevX = n.x; });
    if (prev !== null) links.push([prev, byK.armed]);
    links.push([byK.armed, byK.trade]);
  }
  const fires = D.slice(0, 6).map((d) => ({ ids: d.path.map((p) => byK[p.k]).filter((i) => i !== undefined), fail: d.failAt ? byK[d.failAt] : null, ok: d.ok, at: d.at, src: d.src }))
    .filter((f) => f.ids.length);
  const nowNode = bot === 'lit' && stageN && LIT_STAGE_NODE[stageN] ? byK[LIT_STAGE_NODE[stageN]] : null;
  return { nodes, links, fires, now: nowNode === undefined ? null : nowNode };
}

// ------------------------------------------------------------------------------------------------ v8: one brain, five areas, real synapses
// The areas of the one brain (x right, y up, z towards you; the brain spans ~2.2 x 1.7 x 1.6 world units). px/py = the 400x280 poster spot.
export const AREAS = [
  { k: 'lit', name: 'LIT', tone: 'violet', col: '#9d59ee', p: [-0.9, 0.16, 0.3], px: 104, py: 118, what: 'Liquidity sweeps: a level is swept, then a 5-minute change of state.' },
  { k: 'atlas', name: 'ATLAS', tone: 'gold', col: '#f1c14b', p: [0.9, 0.16, 0.3], px: 296, py: 118, what: 'Three members: EMA pullback, MACD sweep divergence, S/R day-level reclaim.' },
  { k: 'market', name: 'Market', tone: 'mint', col: '#77db89', p: [0, 0.08, -0.62], px: 200, py: 150, what: 'What price is doing: the levels the bots watch, the sweeps, the window, the VIX band.' },
  { k: 'risk', name: 'Risk', tone: 'rose', col: '#ff8fa3', p: [0, -0.66, 0.34], px: 200, py: 236, what: 'The size and rule checks: stop size, target room, one trade a day, one position an account.' },
  { k: 'news', name: 'News', tone: 'ice', col: '#8fd3ff', p: [0, 0.9, 0.02], px: 200, py: 44, what: 'Scheduled releases from the morning brief (the bots trade through them: no news block).' },
];
// the axon bundles between areas (both directions fire along the same bundle)
export const TRACTS = [['market', 'lit'], ['market', 'atlas'], ['lit', 'risk'], ['atlas', 'risk'], ['news', 'lit'], ['news', 'atlas'], ['market', 'risk'], ['lit', 'atlas'], ['news', 'market']];
const RISK_CHECKS = { stop: 1, target: 1, entry: 1, day: 1 };
/** areas + synapses from the real post. Each area: { k, name, tone, state, heat 0..1, now, thoughts: [{ text, why, at, age, tone }] }.
 *  Each synapse: { path: [area keys], ok, at, age, text } = one real event travelling between areas (newest first). Pure. */
export function areasOf(L, P) {
  const now = P.now, postT = P.postT, T = {}, syn = [];
  for (const A of AREAS) T[A.k] = [];
  const add = (k, text, why, at, tone) => { if (!T[k] || !text || HIDE.test(text + ' ' + (why || ''))) return; T[k].push({ text: clean(text, 110), why: clean(why, 220), at: num(at), age: num(at) !== null ? Math.max(0, now - num(at)) : null, tone: tone || 'info' }); };
  const fire = (path, ok, at, text) => { if (num(at) === null || path.length < 1) return; syn.push({ path, ok: !!ok, at: num(at), age: Math.max(0, now - num(at)), text: clean(text, 110) }); };
  // the bots: their state line now, their checks (decisions), their trades
  for (const b of P.bots) {
    if (b.has || P.L) add(b.id, `${b.name} ${b.state}${b.stageN ? ' · ' + b.stageN + '/10' : ''}`, b.waitFull || b.stageText || '', postT, b.nowK === 'done' ? 'info' : b.nowK ? 'live' : 'info');
    const abWhy = b.id === 'atlas' && isObj(L) && isObj(L.ab) ? arr(L.ab.h).map((x) => clean(Array.isArray(x) ? x[2] : '', 160)) : [];
    for (const s of b.skipped) if (abWhy.indexOf(s.why) < 0) add(b.id, `Skipped ${s.side || ''} ${s.hm || ''}`.replace(/\s+/g, ' ').trim(), s.why, null, 'bad');
  }
  for (const d of P.decisions) {
    const why = d.failAt ? (d.path.find((p) => p.k === d.failAt) || {}) : null;
    const whyTxt = why ? `${why.label}${why.txt ? ': ' + why.txt : ''}` : d.path.length === 1 ? `${d.path[0].label}${d.path[0].txt ? ': ' + d.path[0].txt : ''}: passed` : d.path.map((p) => p.label).join(' → ') + (d.path.length ? ': all passed' : '');
    if (d.src === 'trade') {
      add(d.bot, `${d.side} trade · ${d.verdict}`, 'A real fill from the PC board (same source as the Journal).', d.at, d.usd !== null && d.usd < 0 ? 'bad' : 'good');
      add('risk', `${d.name} ${d.side} sized and sent`, `${fmtR(d.r) || 'R n/a'} on the board.`, d.at, 'good');
      fire([d.bot, 'risk', 'market'], true, d.at, `${d.name} ${d.verdict}`);
      continue;
    }
    if (d.src === 'sweep') {
      add('market', d.verdict.replace(/: (deep enough|too shallow)$/, ''), d.ok ? 'Deep enough for LIT (it needs 0.5 ATR).' : 'Too shallow for LIT (it needs 0.5 ATR).', d.at, d.ok ? 'good' : 'bad');
      add('lit', `Sweep ${d.ok ? 'taken in' : 'ignored'}: ${d.verdict}`, whyTxt, d.at, d.ok ? 'good' : 'bad');
      fire(['market', 'lit'], d.ok, d.at, `LIT read a sweep: ${d.verdict}`);
      continue;
    }
    const riskFail = d.failAt && RISK_CHECKS[d.failAt];
    add(d.bot, `${d.name}${d.side ? ' ' + d.side : ''} ${d.hm}: ${d.verdict}`, whyTxt, d.at, d.ok ? 'good' : 'bad');
    if (d.src === 'setup' && (riskFail || d.ok)) add('risk', `${d.name} ${d.side} ${d.hm} ${d.ok ? 'passed' : 'blocked'} the size checks`, whyTxt, d.at, d.ok ? 'good' : 'bad');
    const path = d.src === 'setup' ? (riskFail || d.ok ? ['market', 'lit', 'risk'] : ['market', 'lit']) : d.ok && /armed/.test(d.verdict) ? ['market', 'atlas', 'risk'] : ['market', 'atlas'];
    fire(path, d.ok, d.at, `${d.name} ${d.hm}: ${d.verdict}`);
  }
  // ATLAS skips: the account rules (one position an account) said no
  const AB = isObj(L) && isObj(L.ab) ? arr(L.ab.h).filter(Array.isArray) : [];
  for (const s of AB) {
    const at = num(s[0]), who = clean(String(s[1] || '').replace(/_.*$/, '').toUpperCase(), 8), why = clean(s[2], 160);
    if (at === null) continue;
    add('atlas', `${who || 'ATLAS'} skipped`, why, at, 'bad'); add('risk', `ATLAS ${who} held back`, why, at, 'bad');
    fire(['atlas', 'risk'], false, at, `ATLAS ${who} skipped: ${why}`);
  }
  // risk now: the next trade's size (the PC's own numbers), the one-trade-a-day rule
  for (const b of P.bots) for (const r of b.risk) add('risk', `${b.name} · ${r.k}: ${r.v}`, r.sub || '', postT, 'info');
  const sz = isObj(L) && isObj(L.bx) && isObj(L.bx.lit) && Array.isArray(L.bx.lit.sz) ? L.bx.lit.sz : null;
  if (sz && num(sz[1]) !== null && !P.bots.some((b) => b.id === 'lit' && b.risk.length)) add('risk', `LIT next size: ${num(sz[0]) !== null ? num(sz[0]) + ' micros, ' : ''}${usd(sz[1])} at risk`, sz[4] ? String(sz[4]) : '', isObj(L.bx) ? num(L.bx.t) || postT : postT, 'info');
  // market now: price, the nearest levels, the window, the VIX band
  if (P.price !== null) add('market', `NQ ${pxs(P.price)}`, 'The PC\'s last price.', postT, 'info');
  for (const l of P.levels.slice(0, 3)) add('market', `${l.name} ${pxs(l.px)}`, l.dist === null ? '' : `${Math.abs(l.dist).toFixed(1)} pts ${l.side}: a sweep of it is what LIT waits for.`, postT, 'info');
  add('market', P.window.open ? P.window.label : P.window.label || 'Window closed', P.window.text, now, P.window.open ? 'live' : 'info');
  if (P.vix) add('market', `VIX ${P.vix.value.toFixed(1)} · ${P.vix.band}`, P.vix.move !== null ? `The target is the 18:00 open ± one VIX day move (${Math.round(P.vix.move)} pts).` : '', now - (P.vix.age || 0), P.vix.tone === 'bad' ? 'bad' : 'info');
  // news: the morning brief's calendar + any news hold in the bots' own words
  const N = isObj(P.brief) && isObj(P.brief.news) ? P.brief.news : null, bt = isObj(P.brief) ? Date.parse(String(P.brief.built_at || '')) : NaN, newsT = Number.isFinite(bt) ? bt / 1000 : null;
  if (N) {
    for (const e of arr(N.today).filter(isObj).slice(0, 3)) add('news', `${clean(e.time, 5)} ${clean(e.event, 60)}`, `Tier ${num(e.tier) || '?'} today. No news block: the bots trade through it with their normal stop.`, newsT, num(e.tier) === 1 ? 'bad' : 'info');
    if (!arr(N.today).length) add('news', 'No release today', N.tier1_today ? '' : 'No tier-1 release on today\'s calendar.', newsT, 'info');
    const nx = isObj(N.next_tier1) ? N.next_tier1 : null;
    if (nx) add('news', `Next tier-1: ${clean(nx.event, 50)}`, `${clean(nx.date, 10)} ${clean(nx.time, 5)} ET${num(nx.in_days) !== null ? ` (in ${num(nx.in_days)} d)` : ''}.`, newsT, 'info');
  }
  for (const b of P.bots) if (/\bnews\b/i.test(b.waitFull || '')) { add('news', `${b.name} waiting on news`, b.waitFull, postT, 'bad'); fire(['news', b.id], false, postT, `${b.name}: ${b.wait}`); }
  // heat, state and the "now" flag per area
  const stale = P.postAge === null || P.postAge > 3600;
  const areas = AREAS.map((A) => {
    const th = T[A.k].sort((a, b) => (b.at || 0) - (a.at || 0)), recent = th.filter((t) => t.age !== null && t.age < 6 * 3600).length;
    const fired = syn.filter((s) => s.path.indexOf(A.k) >= 0 && s.age < 6 * 3600).length, bot = P.bots.find((b) => b.id === A.k);
    let heat = Math.min(1, 0.12 + 0.12 * fired + 0.05 * recent), live = false, state = '';
    if (bot) { live = !!(bot.nowK && bot.nowK !== 'done' && !stale); state = bot.state; if (live) heat = Math.max(heat, 0.8); }
    else if (A.k === 'market') { live = P.window.open; state = P.window.open ? 'open' : 'closed'; }   // short: fits the tag at 390 (critic v8 r2)
    else if (A.k === 'risk') { const bl = th.filter((t) => t.tone === 'bad').length; state = bl ? `${bl} held back` : th.length ? 'clear' : 'no data'; }
    else if (A.k === 'news') { state = !N ? 'no calendar' : arr(N.today).length ? `${arr(N.today).length} today` : 'quiet today'; live = th.some((t) => t.tone === 'bad' && t.age !== null && t.age < 3600); }
    if (stale) heat = Math.min(heat, 0.35);
    return { k: A.k, name: A.name, tone: A.tone, col: A.col, what: A.what, state, heat: +heat.toFixed(2), live, thoughts: th.slice(0, 12), fired };
  });
  syn.sort((a, b) => b.at - a.at);
  return { areas, synapses: syn.slice(0, 12) };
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
  const decisions = decisionsOf(L, now);
  for (const b of bots) b.net = netOf(b.id, decisions, b.stageN);
  const win = windowOf(now), vix = vixOf(brief, now);
  const AR = areasOf(L, { now, postT, postAge, bots, decisions, price: px, levels, window: win, vix, brief, L });
  return { t: postT, age: postAge, setups, decisions, ageLv: ageLevel(postAge, 20 * 60, 60 * 60), price: px, bots, stream, levels, window: win, vix, idle: !any, notes, areas: AR.areas, synapses: AR.synapses };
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
  if (o.ts === null && !o.demo) o = Object.assign({}, o, { ts: undefined });   // no post: no 'no data' chip per card; the one line under the brain says it (critic v8 r2)
  const D = DZ();
  if (D) { try { const c = D.card({ title: o.title, icon: o.icon, z: o.z, live: o.live, window: o.window, micro: o.micro, ts: o.ts === undefined ? undefined : o.ts === null ? null : o.ts, demo: o.demo, ageOpts: { now: AGE.now, fresh: 120, stale: o.stale || 3600 }, cls: `xb-card ${o.cls || ''}` }); return { el: c.el, body: c.body }; } catch (_) { /* ours */ } }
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
const AREA = (k) => AREAS.find((a) => a.k === k);
/** a tract's curve in the poster: a quadratic bend towards the brain's middle */
const tractD = (a, b, bend) => { const A = AREA(a), B = AREA(b), mx = (A.px + B.px) / 2, my = (A.py + B.py) / 2, cx = mx + (200 - mx) * (bend || 0.35), cy = my + (140 - my) * (bend || 0.35) + 8; return { d: `M${A.px} ${A.py} Q${cx.toFixed(1)} ${cy.toFixed(1)} ${B.px} ${B.py}`, A, B, cx, cy }; };
const tractOf = (a, b) => TRACTS.find((t) => (t[0] === a && t[1] === b) || (t[0] === b && t[1] === a));

/** the 2D poster (3D off, before the engine, under reduced motion): the one brain, its five areas, the tracts, the newest synapse drawn */
function poster(host, M, onArea) {
  const svg = sv('svg', { viewBox: '0 0 400 280', width: 400, height: 280, preserveAspectRatio: 'xMidYMid meet', class: 'xb-poster', role: 'img', 'aria-label': 'The bots\' brain: five areas (LIT, ATLAS, Market, Risk, News) and the newest real decision travelling between them' });
  const defs = sv('defs');
  const hemi = sv('radialGradient', { id: 'xbH', cx: '50%', cy: '40%', r: '65%' });
  hemi.appendChild(sv('stop', { offset: '0', 'stop-color': '#7a46c4', 'stop-opacity': '.30' })); hemi.appendChild(sv('stop', { offset: '1', 'stop-color': '#160a2c', 'stop-opacity': '.05' })); defs.appendChild(hemi);
  for (const A of AREAS) {
    const g = sv('radialGradient', { id: `xbA-${A.k}` });
    g.appendChild(sv('stop', { offset: '0', 'stop-color': A.col, 'stop-opacity': '.75' })); g.appendChild(sv('stop', { offset: '1', 'stop-color': A.col, 'stop-opacity': '0' })); defs.appendChild(g);
  }
  const f = sv('filter', { id: 'xbGlow', x: '-50%', y: '-50%', width: '200%', height: '200%' });
  f.appendChild(sv('feGaussianBlur', { stdDeviation: '3.2', result: 'b' }));
  const mg = sv('feMerge'); mg.appendChild(sv('feMergeNode', { in: 'b' })); mg.appendChild(sv('feMergeNode', { in: 'SourceGraphic' })); f.appendChild(mg); defs.appendChild(f);
  svg.appendChild(defs);
  svg.appendChild(sv('ellipse', { cx: 200, cy: 266, rx: 150, ry: 10, class: 'xb-floor' }));
  for (const i of [0, 1]) {   // the two hemispheres
    const cx = i ? 262 : 138, g = sv('g', { class: 'xb-hemi' });
    g.appendChild(sv('path', { d: lobePath(cx, 140, 124, 116, i === 1, i ? 2.1 : 0.7), class: 'xb-shell', fill: 'url(#xbH)' }));
    const gy = sv('g', { class: 'xb-gyri' }); gyri(gy, cx, 140, 124, 116, i === 1, 'xb-gy'); g.appendChild(gy);
    svg.appendChild(g);
  }
  svg.appendChild(sv('path', { d: 'M200 30 C 196 100, 204 180, 200 254', class: 'xb-fissure' }));
  const net = sv('g', { class: 'xb-net' });
  const byArea = {}; for (const a of M.areas || []) byArea[a.k] = a;
  for (const [a, b] of TRACTS) {
    const T = tractD(a, b), act = Math.min(1, (M.synapses || []).filter((s) => s.path.indexOf(a) >= 0 && s.path.indexOf(b) >= 0).length / 3);
    net.appendChild(sv('path', { d: T.d, class: 'xb-tract', style: `opacity:${(0.22 + act * 0.5).toFixed(2)}` }));
  }
  const S0 = (M.synapses || [])[0];
  if (S0 && S0.path.length > 1) {
    for (let q = 0; q < S0.path.length - 1; q++) {
      if (!tractOf(S0.path[q], S0.path[q + 1])) continue;
      const T = tractD(S0.path[q], S0.path[q + 1]), last = q === S0.path.length - 2;
      net.appendChild(sv('path', { d: T.d, class: `xb-fire ${S0.ok || !last ? 'xb-fire-ok' : 'xb-fire-no'}`, filter: 'url(#xbGlow)', style: `--d:${q * 0.5}s` }));
    }
  }
  svg.appendChild(net);
  for (const A of AREAS) {
    const a = byArea[A.k] || { heat: 0.1, live: false, state: '', name: A.name }, end = S0 && S0.path[S0.path.length - 1] === A.k;
    const g = sv('g', { class: `xb-reg xb-${A.tone}${a.live ? ' xb-now' : ''}${end && !S0.ok ? ' xb-hit' : ''}`, tabindex: '0', role: 'button', 'data-k': A.k, 'aria-label': `${A.name}: ${a.state || 'no data'}. Open its thoughts.` });
    g.appendChild(sv('circle', { cx: A.px, cy: A.py, r: (20 + a.heat * 16).toFixed(1), fill: `url(#xbA-${A.k})`, class: 'xb-halo' }));
    g.appendChild(sv('circle', { cx: A.px, cy: A.py, r: (4 + a.heat * 4).toFixed(1), class: 'xb-core', filter: 'url(#xbGlow)' }));
    if (end && !S0.ok) g.appendChild(sv('circle', { cx: A.px, cy: A.py, r: 14, class: 'xb-failring xb-failnow' }));
    const t = sv('text', { x: A.px, y: A.py - 14 - a.heat * 6, class: 'xb-ln', 'text-anchor': 'middle' }); t.textContent = A.name; g.appendChild(t);
    g.addEventListener('click', () => onArea(A.k));
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onArea(A.k); } });
    svg.appendChild(g);
  }
  host.appendChild(svg);
  return svg;
}

/** the 3D brain through the ONE shared engine (x-gl: NQX.gl.view(el, setup, {poster})). The engine owns the canvas, DPR, pausing off
 *  screen / hidden tab, post-FX and the quality tier; quality 'off' (reduced motion, Save-Data, no WebGL, slow phone) = our SVG poster.
 *  v8: ONE brain (two hemispheres of folded cortex points), five areas (LIT, ATLAS, Market, Risk, News) glowing by their real activity,
 *  axon tracts between them; on news the latest real events replay as light pulses along the tracts (mint = passed, red = held back
 *  at the end area), each landing in a burst. A tap flies the camera to the area. Idle = a calm breath, nothing invented. */
const FIRE_S = 1.1, FIRE_GAP = 0.55, TRACT_N = 26;
function gl3d(host, getM) {
  const G = window.NQX && window.NQX.gl;
  if (!G || typeof G.view !== 'function' || motionLow()) return null;
  let handle = null, focusK = null, picks = [], W = 1, Hh = 1, cam = null;
  try {
    handle = G.view(host, (ctx) => {
      const T = ctx.THREE, H = ctx.h || {}, scene = ctx.scene, hi = ctx.quality !== 'low';
      cam = ctx.camera;
      const card = host.closest ? host.closest('.xb-stage') : null; if (card) card.classList.add('xb-3d');
      cam.position.set(0, 0.15, 5.2); cam.lookAt(0, 0, 0);
      const root = new T.Group(); root.rotation.x = 0.1; scene.add(root);
      const COLS = {}; for (const A of AREAS) COLS[A.k] = new T.Color(A.col);
      const OK = new T.Color('#77db89'), BAD = new T.Color('#ff4d6a'), WHITE = new T.Color('#ffffff');
      const dotTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
        g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
        const t = new T.CanvasTexture(c); t.minFilter = T.LinearFilter; t.generateMipmaps = false; return t; })();
      let seed = 11; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
      const V = (p) => new T.Vector3(p[0], p[1], p[2]);
      // the cortex: two folded hemispheres of points, each point tinted by the area it sits nearest to
      // v8: built in slices of 500 points after setup (no long task on open); the brain assembles itself in a few frames
      const N = hi ? 3400 : 1600, P = new Float32Array(N * 3), C = new Float32Array(N * 3), base = new T.Color('#5b3a8f'), tmp = new T.Color();
      let built = 0, dead = false;
      const cortexSlice = (k0, k1) => { for (let k = k0; k < k1; k++) {
        const side = k % 2 ? 1 : -1, u = rnd() * 2 - 1, th = rnd() * Math.PI * 2, sq = Math.sqrt(1 - u * u);
        let x = sq * Math.cos(th), y = u, z = sq * Math.sin(th);
        const fold = 1 + 0.07 * Math.sin(x * 12 + y * 5) * Math.cos(y * 10 - z * 4) + 0.035 * Math.sin(z * 16 + x * 6);
        const r = k % 6 === 0 ? Math.pow(rnd(), 0.6) * 0.9 : fold;
        x *= r * 0.6; y *= r * 0.8; z *= r * 0.98;
        if (x * side < 0) x *= 0.35;               // flat on the middle (the fissure)
        if (y < -0.35) { x *= 0.85; z *= 0.9; }     // narrower towards the stem
        x += side * 0.56;
        P[k * 3] = x; P[k * 3 + 1] = y; P[k * 3 + 2] = z;
        tmp.copy(base);
        let best = 0, bk = null;
        for (const A of AREAS) { const dx = x - A.p[0], dy = y - A.p[1], dz = z - A.p[2], w = Math.exp(-(dx * dx + dy * dy + dz * dz) / 0.16); if (w > best) { best = w; bk = A.k; } }
        if (bk) tmp.lerp(COLS[bk], Math.min(0.85, best * 1.1));
        C[k * 3] = tmp.r; C[k * 3 + 1] = tmp.g; C[k * 3 + 2] = tmp.b;
      } };
      const pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(P, 3)); pg.setAttribute('color', new T.BufferAttribute(C, 3));
      pg.setDrawRange(0, 0); pg.boundingSphere = new T.Sphere(new T.Vector3(0, 0, 0), 1.8);
      const grow = () => {
        if (dead) return;
        if (later.length) { later.splice(0).forEach((f) => { try { f(); } catch (_) { /* a label is optional */ } }); if (handle && handle.invalidate) handle.invalidate(120); setTimeout(grow, 16); return; }
        const k1 = Math.min(N, built + 500); cortexSlice(built, k1); built = k1; pg.setDrawRange(0, built);
        pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
        if (handle && handle.invalidate) handle.invalidate(built < N ? 120 : 600);
        if (built < N) setTimeout(grow, 16);
      };
      setTimeout(grow, 0);
      const pm = new T.PointsMaterial({ map: dotTex, vertexColors: true, size: hi ? 0.05 : 0.065, transparent: true, opacity: 0.5, depthWrite: false, blending: T.AdditiveBlending, sizeAttenuation: true });
      root.add(new T.Points(pg, pm));
      const shells = [-1, 1].map((side) => {
        let s = null;
        if (H.holoMesh) s = H.holoMesh(new T.SphereGeometry(1, 40, 28), { color: '#9d59ee', opacity: 0.2, lines: 26 });
        else if (H.glowMat) s = new T.Mesh(new T.SphereGeometry(1, 40, 28), H.glowMat('#9d59ee', { power: 2.6, intensity: 1, opacity: 0.4 }));
        if (s) { s.scale.set(0.62, 0.84, 1.02); s.position.x = side * 0.56; root.add(s); }
        return s;
      });
      // the areas: a bright core, a coloured glow (size = activity), a small cluster of neurons, the name
      const coreGeo = new T.SphereGeometry(0.06, 12, 10), later = [];   // later: the name labels, drawn in the first slice after setup
      const areas = {};
      for (const A of AREAS) {
        const grp = new T.Group(); grp.position.set(A.p[0], A.p[1], A.p[2]); root.add(grp);
        const core = new T.Mesh(coreGeo, new T.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.85, depthTest: false })); core.renderOrder = 6; grp.add(core);
        const glow = H.glowSprite ? H.glowSprite(A.col, 0.9) : null; if (glow) { glow.material.depthTest = false; glow.renderOrder = 5; grp.add(glow); }
        const n = 40, cp = new Float32Array(n * 3);
        for (let j = 0; j < n; j++) { const a = rnd() * 6.283, b = Math.acos(rnd() * 2 - 1), r = 0.08 + rnd() * 0.16; cp[j * 3] = r * Math.sin(b) * Math.cos(a); cp[j * 3 + 1] = r * Math.cos(b); cp[j * 3 + 2] = r * Math.sin(b) * Math.sin(a); }
        const cg = new T.BufferGeometry(); cg.setAttribute('position', new T.BufferAttribute(cp, 3));
        const cm = new T.PointsMaterial({ map: dotTex, color: A.col, size: 0.07, transparent: true, opacity: 0.9, depthWrite: false, depthTest: false, blending: T.AdditiveBlending });
        const cl = new T.Points(cg, cm); cl.renderOrder = 5; grp.add(cl);
        later.push(() => { const name = H.textSprite ? H.textSprite(A.name, { height: 0.15, color: '#e9e2f7', weight: 800, glowColor: 'rgba(0,0,0,.98)' }) : null;
          if (name) { name.position.set(0, 0.27, 0.05); name.renderOrder = 10; if (name.material) name.material.depthTest = false; grp.add(name); } });
        areas[A.k] = { grp, core, glow, cl, cm, flash: -9, hit: -9, heat: 0.2, live: false };
      }
      // the tracts: three bent axons per pair, tinted from one area's colour to the other's
      const tracts = {}, LP = [], LC = [];
      for (const [a, b] of TRACTS) {
        const A = V(AREAS.find((x) => x.k === a).p), B = V(AREAS.find((x) => x.k === b).p), mid = A.clone().add(B).multiplyScalar(0.5);
        const curves = [0, 1, 2].map((q) => {
          const c = mid.clone().multiplyScalar(0.35).add(new T.Vector3((rnd() - 0.5) * 0.3, (rnd() - 0.5) * 0.3 - 0.05, (rnd() - 0.5) * 0.3 + 0.12));
          const cv = new T.QuadraticBezierCurve3(A, c, B), pts = cv.getPoints(TRACT_N);
          for (let j = 0; j < pts.length - 1; j++) {
            LP.push(pts[j].x, pts[j].y, pts[j].z, pts[j + 1].x, pts[j + 1].y, pts[j + 1].z);
            const t0 = j / TRACT_N, t1 = (j + 1) / TRACT_N, ca = COLS[a], cb = COLS[b], m = (u, v, t) => (u + (v - u) * t) * 0.32;
            LC.push(m(ca.r, cb.r, t0), m(ca.g, cb.g, t0), m(ca.b, cb.b, t0), m(ca.r, cb.r, t1), m(ca.g, cb.g, t1), m(ca.b, cb.b, t1));
          }
          return pts;
        });
        tracts[a + '>' + b] = curves[0]; tracts[b + '>' + a] = curves[0].slice().reverse();
      }
      const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.BufferAttribute(new Float32Array(LP), 3)); lg.setAttribute('color', new T.BufferAttribute(new Float32Array(LC), 3));
      const lines = new T.LineSegments(lg, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.9, blending: T.AdditiveBlending, depthWrite: false, depthTest: false }));
      lines.renderOrder = 4; root.add(lines);
      // the synapses: real events replayed as a head + a ribbon along their tracts; a pool rebuilt when the events change
      const fx = new T.Group(); root.add(fx);
      // v8 engine: GPU bursts (orders preset) when an event lands, one emitter for the whole brain; old engines: h.burst
      let em = null; try { if (H.emitter) { em = H.emitter({ preset: 'orders', shape: 'sphere', radius: 0.08, color: 'violet', color2: 'mint', max: hi ? 1200 : 500, rate: 0 }); root.add(em); } } catch (_) { em = null; }
      let fires = [], replay0 = -1, lastKey = '', tNow = 0, landed = {};
      const pathPts = (path) => { const out = []; for (let q = 0; q < path.length - 1; q++) { const seg = tracts[path[q] + '>' + path[q + 1]]; if (!seg) continue; for (let j = out.length ? 1 : 0; j < seg.length; j++) out.push(seg[j]); } return out; };
      const clearFx = () => { while (fx.children.length) { const o = fx.children.pop(); if (o.geometry && o.geometry !== coreGeo) o.geometry.dispose(); if (o.material && o.material.dispose) o.material.dispose(); } };
      const sync = (M) => {
        const S = (M.synapses || []).slice(0, 6), key = S.map((s) => s.at + s.path.join('')).join('|') + '|' + (M.areas || []).map((a) => a.heat + (a.live ? 'L' : '')).join(',');
        for (const a of M.areas || []) { const R = areas[a.k]; if (R) { R.heat = a.heat; R.live = a.live; } }
        if (key === lastKey) return; lastKey = key;
        clearFx(); landed = {};
        fires = S.slice().reverse().map((s) => {   // oldest first: the story plays in time order, the newest last
          const pts = s.path.length > 1 ? pathPts(s.path) : [];
          const head = H.glowSprite ? H.glowSprite('#ffffff', 0.42) : null; if (head) { head.visible = false; head.material.depthTest = false; head.renderOrder = 8; fx.add(head); }
          let rb = null; if (H.ribbon && pts.length > 1) { rb = H.ribbon(pts, { width: 0.045, color: s.ok ? '#77db89' : '#d9c2ff', opacity: 0 }); if (rb.material) rb.material.depthTest = false; rb.renderOrder = 7; fx.add(rb); }
          return { s, pts, head, rb };
        });
        replay0 = tNow;
        if (handle && handle.invalidate) handle.invalidate(Math.round((FIRE_GAP * Math.max(0, fires.length - 1) + FIRE_S) * 1000) + 700);
      };
      const camFrom = new T.Vector3(0, 0.15, 5.2), camTo = new T.Vector3(), look = new T.Vector3(), lookTo = new T.Vector3(), wp = new T.Vector3();
      let rotY = 0;
      return {
        update(dt, t) {
          tNow = t; const M = getM(); if (!M) return;
          sync(M);
          // the camera: idle sway, or fly to the tapped area (the brain turns that area to face you)
          const fA = focusK ? AREAS.find((a) => a.k === focusK) : null, k = 1 - Math.exp(-Math.min(0.1, dt || 0.016) * 3.2);
          const wantY = fA ? -Math.atan2(fA.p[0], fA.p[2] + 0.35) * 0.9 : Math.sin(t * 0.15) * 0.28;
          const NX = window.NQX || {}, TL = (NX.tilt && typeof NX.tilt.x === 'number' ? NX.tilt : null) || (NX.gl && NX.gl.tilt), tx = TL && !fA ? +TL.x || 0 : 0, ty = TL && !fA ? +TL.y || 0 : 0;   // the phone's tilt leans the brain
          rotY += (wantY + tx * 0.35 - rotY) * k; root.rotation.y = rotY; root.position.y = ty * 0.06; root.rotation.x = 0.22 + (fA ? -fA.p[1] * 0.25 : Math.sin(t * 0.1) * 0.04);
          if (fA) { camTo.set(0, 0.1, W / Hh < 1.3 ? 3.2 : 2.8); lookTo.set(0, 0, 0); } else { camTo.copy(camFrom); camTo.z = W / Hh < 1.3 ? 4.5 : 4.1; lookTo.set(0, 0, 0); }
          cam.position.lerp(camTo, k); look.lerp(lookTo, k); cam.lookAt(look);
          const breathe = 0.5 + 0.5 * Math.sin(t * 0.9);
          pm.opacity = 0.32 + 0.1 * breathe;
          for (const s of shells) if (s && s.material && s.material.uniforms && s.material.uniforms.uO) s.material.uniforms.uO.value = 0.12 + 0.08 * breathe;
          const pk = [];
          for (const A of AREAS) {
            const R = areas[A.k], fl = Math.max(0, 1 - (t - R.flash) / 0.7), hit = Math.max(0, 1 - (t - R.hit) / 1.2), live = R.live ? 0.5 + 0.5 * Math.sin(t * 3.4) : 0;
            const sc = 0.8 + R.heat * 0.9 + fl * 0.7 + live * 0.25 + (focusK === A.k ? 0.3 : 0);
            R.core.scale.set(sc, sc, sc); R.core.material.color.copy(hit > 0 ? WHITE.clone().lerp(BAD, hit) : WHITE);
            if (R.glow) { const g = 0.6 + R.heat * 1.1 + fl * 0.8 + live * 0.3; R.glow.scale.set(g, g, 1); R.glow.material.opacity = 0.35 + R.heat * 0.45 + fl * 0.3 + 0.08 * breathe; R.glow.material.color.copy(hit > 0 ? COLS[A.k].clone().lerp(BAD, hit) : COLS[A.k]); }
            R.cm.opacity = 0.35 + R.heat * 0.5 + fl * 0.3; R.cl.rotation.y = t * 0.2;
            R.grp.getWorldPosition(wp); wp.project(cam);
            pk.push({ k: A.k, x: (wp.x * 0.5 + 0.5) * W, y: (-wp.y * 0.5 + 0.5) * Hh });
          }
          picks = pk;
          fires.forEach((F, f) => {
            const p = replay0 < 0 ? -1 : (t - replay0 - f * FIRE_GAP) / FIRE_S;
            if (F.head) F.head.visible = false;
            if (p < 0) { if (F.rb && F.rb.material && F.rb.material.uniforms) F.rb.material.uniforms.uO.value = 0; return; }
            const path = F.s.path, end = areas[path[path.length - 1]];
            if (!F.pts.length) { if (p >= 0 && !landed[f]) { landed[f] = 1; areas[path[0]].flash = t; } return; }
            const fade = p > 1 ? Math.max(0, 1 - (p - 1) / 0.9) : 1, idx = Math.min(F.pts.length - 1, Math.floor(Math.min(1, p) * (F.pts.length - 1))), q = F.pts[idx];
            if (F.head && p <= 1.02) { F.head.visible = true; F.head.position.copy(q); F.head.material.color.copy(F.s.ok ? OK : p > 0.9 ? BAD : WHITE); F.head.material.opacity = fade; }
            if (F.rb && F.rb.material && F.rb.material.uniforms) { F.rb.material.uniforms.uR.value = Math.min(1, Math.max(0, p)); F.rb.material.uniforms.uO.value = fade * 0.85; }
            const seg = path.length - 1; for (let s = 0; s <= seg; s++) if (p >= s / seg && !landed[f + ':' + s]) { landed[f + ':' + s] = 1; areas[path[s]].flash = t; }
            if (p >= 1 && !landed[f]) {
              landed[f] = 1; if (!F.s.ok) end.hit = t;
              const ep = end.grp.position, col = F.s.ok ? '#77db89' : '#ff4d6a';
              let ms = 0;
              if (em && em.burst) { try { ms = em.burst(hi ? 60 : 30, { at: [ep.x, ep.y, ep.z], color: col }); } catch (_) { ms = 0; } }
              else if (H.burst) ms = H.burst(end.grp, { at: [0, 0, 0], color: col, count: 40, life: 0.9, speed: 0.8, size: 0.09 });
              if (handle && handle.invalidate) handle.invalidate((ms || 900) + 60);
            }
          });
        },
        resize(w, h) { W = w; Hh = Math.max(1, h); cam.aspect = w / Hh; cam.updateProjectionMatrix(); },
        still: true,
        dispose() { dead = true; if (em && em.parent) em.parent.remove(em); clearFx(); dotTex.dispose(); coreGeo.dispose(); if (card) card.classList.remove('xb-3d'); },
      };
    }, { poster: () => () => {}, fx: { bloom: 0.95, threshold: 0.82 }, backdrop: 0.85, host: host.closest ? host.closest('.x-card') || undefined : undefined });
  } catch (e) { return null; }
  if (!handle) return null;
  const onTilt = () => { if (handle.invalidate) handle.invalidate(320); };   // still view: a lean renders a few frames, then holds
  window.addEventListener('nqx-gl-tilt', onTilt);
  let unTilt = null; try { const FT = window.NQX && window.NQX.tilt; if (FT && typeof FT.on === 'function') unTilt = FT.on(onTilt); } catch (_) { unTilt = null; }   // on the deck the frame owns tilt
  return {
    invalidate: (ms) => { if (handle.invalidate) handle.invalidate(ms); },
    remove: () => { window.removeEventListener('nqx-gl-tilt', onTilt); if (typeof unTilt === 'function') unTilt(); if (handle.remove) handle.remove(); },
    /** fly to an area (null = back to the whole brain) */
    focus: (k) => { focusK = k || null; if (handle.invalidate) handle.invalidate(1800); },
    /** the area under a tap (css px inside the stage), if one is within 46 px */
    pick: (x, y) => { let best = null, bd = 46; for (const p of picks) { const d = Math.hypot(p.x - x, p.y - y); if (d < bd) { bd = d; best = p.k; } } return best; },
    get frames() { return handle.frames; },
  };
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

/** an area's thoughts: what it saw / decided, why, and how old (each its own age chip) */
function thoughts(A, demo) {
  const sec = h('div', 'xb-sh-sec xb-thoughts'); sec.appendChild(h('h4', '', 'Thoughts'));
  if (!A || !A.thoughts.length) { sec.appendChild(h('p', 'xb-muted', 'Nothing logged here in this post.')); return sec; }
  for (const t of A.thoughts.slice(0, 8)) {
    const r = h('div', `xb-th xb-th-${t.tone}`);
    const top = h('div', 'xb-th-top'); top.appendChild(h('b', '', t.text)); top.appendChild(chip(t.age, 3 * 3600, 12 * 3600, demo)); r.appendChild(top);
    if (t.why) r.appendChild(h('p', 'xb-th-why', t.why));
    sec.appendChild(r);
  }
  return sec;
}
function sheetBase(root, cls, label, hooks) {
  let dlg = root.querySelector('dialog.xb-sheet');
  if (!dlg) {
    dlg = h('dialog', 'xb-sheet'); root.appendChild(dlg);
    dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener('close', () => { if (dlg._hooks && dlg._hooks.closed) dlg._hooks.closed(); });
  }
  dlg._hooks = hooks || null;
  clear(dlg); dlg.className = `xb-sheet ${cls}`; dlg.setAttribute('aria-label', label);
  return dlg;
}
function sheetTop(dlg, name, pillCls, pill) {
  const top = h('div', 'xb-sh-top');
  top.appendChild(h('span', 'xb-grab', '', { 'aria-hidden': 'true' }));
  const tl = h('div', 'xb-sh-title'); tl.appendChild(h('b', '', name)); tl.appendChild(h('span', `xb-pill ${pillCls}`, pill)); top.appendChild(tl);
  const x = h('button', 'xb-x', '', { type: 'button', 'aria-label': 'Close' }); x.appendChild(icon('close', 20)); x.addEventListener('click', () => dlg.close()); top.appendChild(x);
  dlg.appendChild(top);
}
function showSheet(dlg, hooks, id) { try { dlg.showModal(); } catch (_) { dlg.setAttribute('open', ''); } if (hooks && hooks.opened) hooks.opened(id); }
function sheet(root, M, id, hooks, demo) {
  const A = (M.areas || []).find((a) => a.k === id) || null;
  const b = M.bots.find((x) => x.id === id);
  if (!b) {
    if (!A) return;
    const dlg = sheetBase(root, `xb-${A.tone}`, `${A.name}: its thoughts`, hooks);
    sheetTop(dlg, A.name, `xb-st-${A.live ? 'live' : 'idle'}`, A.state || 'no data');
    dlg.appendChild(h('p', 'xb-sh-what', A.what));
    dlg.appendChild(thoughts(A, demo));
    if (id === 'risk') { const a = h('a', 'xb-link', '', { href: '#accounts' }); a.appendChild(h('span', '', 'Balance, room and payout: Accounts')); a.appendChild(icon('forward', 18)); a.addEventListener('click', () => { try { dlg.close(); } catch (_) { /* closed */ } }); dlg.appendChild(a); }
    showSheet(dlg, hooks, id);
    return;
  }
  const dlg = sheetBase(root, `xb-${b.tone}`, `${b.name} today`, hooks);
  sheetTop(dlg, b.name, `xb-st-${b.nowK || 'idle'}`, b.state);
  dlg.appendChild(h('p', 'xb-sh-what', b.what));
  const st = h('div', 'xb-sh-grid');
  const cell = (k, v, cls) => { const c = h('div', 'xb-cell'); c.appendChild(h('span', 'xb-k', k)); c.appendChild(h('b', cls || '', v)); st.appendChild(c); };
  cell('Program', b.on === null ? '-' : b.on ? 'on' : 'off', b.on ? 'xb-good' : b.on === false ? 'xb-bad' : '');
  cell('Armed', b.armed === null ? '-' : b.armed ? 'yes' : 'no', b.armed ? 'xb-good' : b.armed === false ? 'xb-bad' : '');
  cell('Stage', b.stageN ? `${b.stageN}/10` : b.stageText ? b.stageText.split(' · ')[0] : '-');
  cell('Trades', String(b.trades.filter((t) => !t.paper).length));
  dlg.appendChild(st);
  if (b.waitFull) { const n = h('div', 'xb-sh-now'); n.appendChild(h('span', 'xb-k', 'Thinking')); n.appendChild(h('p', '', b.waitFull)); dlg.appendChild(n); }
  dlg.appendChild(thoughts(A ? { ...A, thoughts: A.thoughts.slice(1) } : null, demo));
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
  showSheet(dlg, hooks, id);
}

/** numbers / verdicts materialise: a 300 ms scramble -> the real text (design's decode() when present; nothing under reduced motion) */
const SCR = '0123456789$+-.%#/<>';
function decodeIn(box) {
  const D = DZ(); const els = [].slice.call(box.querySelectorAll('[data-decode]'));
  if (D && typeof D.decode === 'function') { for (const e of els) { try { D.decode(e, e.getAttribute('data-decode')); } catch (_) { /* as is */ } } return; }
  if (reduced() || !HAS_DOM || !window.requestAnimationFrame) return;
  const t0 = performance.now(), dur = 300;
  const step = () => {
    const k = Math.min(1, (performance.now() - t0) / dur);
    for (const e of els) { const f = e.getAttribute('data-decode'), n = Math.floor(f.length * k); let o = f.slice(0, n); for (let i = n; i < f.length; i++) o += f[i] === ' ' ? ' ' : SCR[(i * 7 + Math.floor(performance.now() / 40)) % SCR.length]; e.textContent = o; }
    if (k < 1) requestAnimationFrame(step); else for (const e of els) e.textContent = e.getAttribute('data-decode');
  };
  requestAnimationFrame(step);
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
  const mind = panel({ title: 'Brain', icon: 'brain', z: 3, live: true, window: true, micro: 'SRC PC post', ts: M.t, demo: S.demo, cls: 'xb-mind' });
  if (!S.stage) { S.stage = h('div', 'xb-stage x-window'); S.tilt = h('div', 'xb-tilt'); S.glEl = h('div', 'xb-gl', '', { 'aria-hidden': 'true' }); S.tilt.appendChild(S.glEl); S.stage.appendChild(S.tilt); }
  const stage = S.stage, tilt = S.tilt;
  for (const n of [].slice.call(stage.querySelectorAll('.xb-poster, .xb-tags'))) n.parentNode.removeChild(n);
  poster(tilt, M, (id) => S.open(id));
  const tags = h('div', `xb-tags${M.t ? '' : ' xb-tags-off'}`);
  for (const a of M.areas) {
    const b = M.bots.find((x) => x.id === a.k), st = !M.t ? '' : b && b.stageN ? `${a.state} · ${b.stageN}/10` : a.state;   // no post: names only, ONE line says why
    const t = h('button', `xb-tag xb-${a.tone}${a.live ? ' xb-tag-live' : ''}`, '', { type: 'button', 'data-k': a.k, style: `--i:${M.areas.indexOf(a)}`, 'aria-label': `${a.name}: ${st || 'no data'}. Open its thoughts.` });
    t.appendChild(h('b', '', a.name)); if (st) t.appendChild(h('span', '', st));
    t.addEventListener('click', () => S.open(a.k));
    tags.appendChild(t);
  }
  stage.appendChild(tags);
  mind.body.appendChild(stage);
  const now = h('div', 'xb-now');
  if (lead) { now.appendChild(h('span', `xb-dotb xb-${lead.tone}`, '', { 'aria-hidden': 'true' })); now.appendChild(h('p', '', lead.text)); }
  else now.appendChild(h('p', 'xb-muted', M.notes[0] || 'No thought logged yet.'));
  mind.body.appendChild(now);
  if (M.t) for (const n of M.notes.slice(lead ? 0 : 1, 2)) mind.body.appendChild(h('p', 'xb-note', n));   // no post: the one line above is all
  root.appendChild(mind.el);
  if (only1) return { stage, tilt, count: null, bar: null };
  // 2. the decision log as holo cards: each real check path, the verdict decoding in
  const dc = panel({ title: 'Decisions', icon: 'layers', z: 2, micro: 'SRC PC', ts: M.t, demo: S.demo, cls: 'xb-decs' });   // the chip = the post's age; each card carries its decision's own age
  const list = h('div', 'xb-dlist', '', { role: 'list', 'aria-label': 'The last decisions the bots made' });
  if (!M.decisions.length) list.appendChild(h('p', 'xb-muted', 'No decisions logged in this post.'));
  M.decisions.slice(0, 6).forEach((d, i) => {
    const c = h('div', `xb-dec xb-${d.tone}${d.ok ? ' xb-dec-ok' : ' xb-dec-no'}`, '', { role: 'listitem', style: `--i:${i}` });
    const top = h('div', 'xb-dtop');
    top.appendChild(h('span', 'xb-bot', d.name)); top.appendChild(h('span', 'xb-t', d.hm)); top.appendChild(h('span', 'xb-dsrc', d.src === 'setup' ? 'setup' : d.src === 'sweep' ? 'sweep' : d.src === 'lobe' ? 'lobe' : 'trade'));
    top.appendChild(chip(d.age, 3 * 3600, 12 * 3600, S.demo)); c.appendChild(top);
    const v = h('p', 'xb-verdict', d.verdict); v.setAttribute('data-decode', d.verdict); c.appendChild(v);
    const path = h('div', 'xb-path', '', { 'aria-label': d.path.map((p) => `${p.label} ${p.ok ? 'passed' : 'failed'}`).join(', ') });
    d.path.forEach((p) => { const st = h('span', `xb-step${p.ok ? ' xb-pass' : ' xb-failstep'}`, '', { title: `${p.label}${p.txt ? ': ' + p.txt : ''}` }); path.appendChild(st); });
    c.appendChild(path);
    if (D && typeof D.holo === 'function') { try { D.holo(c, { z: 1 }); } catch (_) { /* plain */ } }
    list.appendChild(c);
  });
  dc.body.appendChild(list); root.appendChild(dc.el);
  if (S.scanned && D && typeof D.scan === 'function') for (const c of [mind.el, dc.el]) { try { D.scan(c); } catch (_) { /* none */ } }
  S.scanned = true;
  if (D && typeof D.parallax === 'function') { try { D.parallax(dc.el, 0.03); } catch (_) { /* flat */ } }
  decodeIn(list);
  // 3. watching now: the window, the VIX band, the levels
  const wn = panel({ title: 'Watching now', icon: 'eye', z: 1, ts: M.t, demo: S.demo, cls: 'xb-watch' });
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
  if (D && typeof D.parallax === 'function') { try { D.parallax(wn.el, 0.05); } catch (_) { /* flat */ } }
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
  const sheetHooks = { opened: (k) => { if (S.hooks && S.hooks.opened) S.hooks.opened(k); }, closed: () => { if (view && view.focus) view.focus(null); } };
  S.open = (k) => { if (!S.M) return; if (view && view.focus) view.focus(k); sheet(el, S.M, k, sheetHooks, S.demo); };
  const want3d = () => { if (view || S.dead || !S.glEl) return; view = gl3d(S.glEl, () => S.M); if (view && view.invalidate) view.invalidate(2900); };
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
      parts.stage.addEventListener('click', (e) => {   // a tap on the 3D brain: the nearest area (the poster has its own buttons)
        if (!view || !view.pick || !S.glEl || e.target.closest('.xb-tag, .xb-reg')) return;
        const r = S.glEl.getBoundingClientRect(), k = view.pick(e.clientX - r.left, e.clientY - r.top); if (k) S.open(k);
      });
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
  let beat = 0;   // a live bot: one heartbeat every 3 s; idle: a calm breath every 6 s (the brain never looks dead, nothing invented)
  const pulse = setInterval(() => { beat++; if (!view || !view.invalidate || (HAS_DOM && document.visibilityState === 'hidden')) return; if (live()) view.invalidate(750); else if (beat % 2 === 0) view.invalidate(1500); }, 3000);   // one heartbeat (~half the neuron's 1.5 s pulse) every 3 s while a bot is live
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
    open(id) { S.open(id); },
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
