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
  return { t: postT, age: postAge, setups, decisions, ageLv: ageLevel(postAge, 20 * 60, 60 * 60), price: px, bots, stream, levels, window: windowOf(now), vix: vixOf(brief, now), idle: !any, notes };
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
const POS = (lobe, R) => {   // a node's spot in the poster
  const left = lobe === 0, cx = left ? 118 : 282, rx = 92, ry = 104;
  return { x: cx + (left ? -1 : 1) * (R.x - 0.5) * rx * 1.25, y: 140 + (R.y - 0.5) * ry * 1.75 };
};
const nodeLabel = (b, i) => (b.net.now === i || (b.net.fires[0] && b.net.fires[0].fail === i));

/** the 2D poster (3D off, before the engine, and the tap targets): each brain's real decision network, the newest decision's path drawn */
function poster(host, M, onLobe) {
  const svg = sv('svg', { viewBox: '0 0 400 280', width: 400, height: 280, preserveAspectRatio: 'xMidYMid meet', class: 'xb-poster', role: 'img', 'aria-label': 'The two bot brains as their decision networks: LIT left, ATLAS right; the newest decision\'s path is drawn' });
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
    const cx = i === 0 ? 118 : 282, flip = i === 1, N = b.net.nodes;
    g.appendChild(sv('path', { d: lobePath(cx, 140, 96, 108, flip, i ? 2.1 : 0.7), class: 'xb-shell', fill: `url(#${i ? 'xbG' : 'xbV'})` }));
    const gy = sv('g', { class: 'xb-gyri' }); gyri(gy, cx, 140, 96, 108, flip, 'xb-gy'); g.appendChild(gy);
    const net = sv('g', { class: 'xb-net' });
    for (const [a, c] of b.net.links) {
      const A = POS(i, N[a]), C = POS(i, N[c]), act = Math.min(1, (N[a].pass + N[a].fail + N[c].pass + N[c].fail) / 6);
      net.appendChild(sv('line', { x1: A.x.toFixed(1), y1: A.y.toFixed(1), x2: C.x.toFixed(1), y2: C.y.toFixed(1), class: 'xb-syn', style: `opacity:${(0.2 + act * 0.5).toFixed(2)}` }));
    }
    const F = b.net.fires[0];
    if (F && F.ids.length > 1) {
      const pts = F.ids.map((k) => POS(i, N[k])).map((q) => `${q.x.toFixed(1)},${q.y.toFixed(1)}`).join(' ');
      net.appendChild(sv('polyline', { points: pts, class: `xb-fire ${F.ok ? 'xb-fire-ok' : 'xb-fire-no'}`, filter: 'url(#xbGlow)' }));
    }
    g.appendChild(net);
    N.forEach((n, k) => {
      const q = POS(i, n), act = n.pass + n.fail, isNow = b.net.now === k, isFail = F && F.fail === k;
      const c = sv('g', { class: `xb-n${isNow ? ' xb-now' : act ? ' xb-lit' : ''}`, 'data-k': n.k });
      c.appendChild(sv('circle', { cx: q.x.toFixed(1), cy: q.y.toFixed(1), r: (3 + Math.min(5, act) * 0.8).toFixed(1), class: 'xb-dot', filter: act || isNow ? 'url(#xbGlow)' : null, style: `opacity:${(act || isNow ? 0.95 : 0.4).toFixed(2)}` }));
      if (n.fail) c.appendChild(sv('circle', { cx: q.x.toFixed(1), cy: q.y.toFixed(1), r: (6 + Math.min(5, n.fail) * 1.2).toFixed(1), class: `xb-failring${isFail ? ' xb-failnow' : ''}` }));
      if (nodeLabel(b, k)) { const t = sv('text', { x: q.x.toFixed(1), y: (q.y - 11).toFixed(1), class: 'xb-nl', 'text-anchor': 'middle' }); t.textContent = n.label.length > 16 ? n.label.slice(0, 15) + '…' : n.label; c.appendChild(t); }
      g.appendChild(c);
    });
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
 *  screen / hidden tab, post-FX and the quality tier; quality 'off' (reduced motion, Save-Data, no WebGL, slow phone) = our SVG poster.
 *  Each brain = a particle cortex around its REAL decision network: nodes = the checks (size = today's checks there, a red halo = fails),
 *  links = the pipeline; on news the last decisions replay as light trails along their real path, ending red at the failing check. */
const L3 = (i, R) => {   // a node's spot inside lobe i (x0 = brain middle), in world units
  const side = i ? 1 : -1, lx = (R.x - 0.5) * 0.95, ly = (0.5 - R.y) * 1.6;
  const q = 1 - (lx / 0.78) * (lx / 0.78) - (ly / 1.0) * (ly / 1.0);
  return [side * 0.86 + side * lx, ly, 0.75 * Math.sqrt(Math.max(0.05, q)) + 0.25];
};
const FIRE_S = 1.25, FIRE_GAP = 0.6;   // one decision's trail: 0.95 s; the next starts 0.55 s later
function gl3d(host, getM) {
  const G = window.NQX && window.NQX.gl;
  if (!G || typeof G.view !== 'function' || motionLow()) return null;
  let handle = null;
  try {
    handle = G.view(host, (ctx) => {
      const T = ctx.THREE, H = ctx.h || {}, scene = ctx.scene, cam = ctx.camera, hi = ctx.quality !== 'low';
      host.parentNode.parentNode.classList.add('xb-3d');
      cam.position.set(0, 0.1, 5.4); cam.lookAt(0, 0, 0);
      const COL = ['#9d59ee', '#f1c14b'], OK = new T.Color('#77db89'), BAD = new T.Color('#ff4d6a'), LITE = [new T.Color('#d9c2ff'), new T.Color('#ffe39a')], root = new T.Group(); root.rotation.x = 0.12; scene.add(root);
      const dotTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
        g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
        const t = new T.CanvasTexture(c); t.minFilter = T.LinearFilter; t.generateMipmaps = false; return t; })();
      const coreGeo = new T.SphereGeometry(0.05, 10, 8);
      let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
      // the cortex (built once): a point cloud on a folded ellipsoid + a fresnel shell + the name
      const lobes = [0, 1].map((i) => {
        const side = i ? 1 : -1, grp = new T.Group(); grp.position.x = side * 0.86; root.add(grp);
        const N = hi ? 1800 : 900, P = new Float32Array(N * 3);
        for (let k = 0; k < N; k++) {
          const u = rnd() * 2 - 1, th = rnd() * Math.PI * 2, sq = Math.sqrt(1 - u * u);
          let x = sq * Math.cos(th), y = u, z = sq * Math.sin(th);
          const fold = 1 + 0.075 * Math.sin(x * 11 + y * 4) * Math.cos(y * 9 - z * 3) + 0.035 * Math.sin(z * 15 + x * 5);
          const r = k % 7 === 0 ? Math.pow(rnd(), 0.5) * 0.85 : fold;
          x *= r * 0.78; y *= r * 1.0; z *= r * 0.95;
          if (x * side < 0) x *= 0.55;
          P[k * 3] = x; P[k * 3 + 1] = y; P[k * 3 + 2] = z;
        }
        const pg = new T.BufferGeometry(); pg.setAttribute('position', new T.BufferAttribute(P, 3));
        const pm = new T.PointsMaterial({ map: dotTex, color: COL[i], size: hi ? 0.055 : 0.07, transparent: true, opacity: 0.4, depthWrite: false, blending: T.AdditiveBlending, sizeAttenuation: true });
        grp.add(new T.Points(pg, pm));
        let shell = null;
        if (H.holoMesh) { shell = H.holoMesh(new T.SphereGeometry(1, 40, 28), { color: COL[i], opacity: 0.55, lines: 22 }); }   // v7 holographic glass
        else if (H.glowMat) shell = new T.Mesh(new T.SphereGeometry(1, 40, 28), H.glowMat(COL[i], { power: 2.4, intensity: 1.1, opacity: 0.5 }));
        if (shell) { shell.scale.set(0.62, 1.0, 0.92); shell.position.x = side * 0.17; grp.add(shell); }
        const name = H.textSprite ? H.textSprite(i ? 'ATLAS' : 'LIT', { height: 0.2, color: COL[i], weight: 800 }) : null;
        if (name) { name.position.set(side * 0.86, 1.22, 0.2); root.add(name); }
        return { pm, shell, net: null, key: '' };
      });
      // the network (rebuilt only when its shape changes): node cores + fail halos + link lines with per-vertex colour + a pool of trail heads
      const buildNet = (i, b) => {
        const L = lobes[i], old = L.net;
        if (old) { root.remove(old.grp); old.grp.traverse((o) => { if (o.geometry && o.geometry !== coreGeo) o.geometry.dispose(); if (o.material) o.material.dispose(); }); }
        const grp = new T.Group(); root.add(grp);
        const N = b.net.nodes, pos = N.map((n) => L3(i, n));
        const cores = N.map((n, k) => {
          const m = new T.Mesh(coreGeo, new T.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.6, depthTest: false })); m.renderOrder = 6;
          m.position.set(pos[k][0], pos[k][1], pos[k][2]); const sc = 1 + Math.min(5, n.pass + n.fail) * 0.22; m.scale.set(sc, sc, sc); grp.add(m);
          let halo = null; if (n.fail && H.glowSprite) { halo = H.glowSprite('#ff4d6a', 0.34 + Math.min(5, n.fail) * 0.08); halo.position.copy(m.position); halo.material.opacity = 0.6; halo.material.depthTest = false; halo.renderOrder = 5; grp.add(halo); }
          let glow = null; if (H.glowSprite) { glow = H.glowSprite(COL[i], 0.62); glow.position.copy(m.position); glow.material.opacity = (n.pass + n.fail) ? 0.85 : 0.3; glow.material.depthTest = false; glow.renderOrder = 5; grp.add(glow); }
          return { m, halo, glow, lab: null, n };
        });
        const LP = new Float32Array(b.net.links.length * 6), LC = new Float32Array(b.net.links.length * 6), base = new T.Color(COL[i]).multiplyScalar(0.55);
        b.net.links.forEach(([a, c], j) => { LP.set(pos[a], j * 6); LP.set(pos[c], j * 6 + 3); for (let v = 0; v < 2; v++) LC.set([base.r, base.g, base.b], j * 6 + v * 3); });
        const lg = new T.BufferGeometry(); lg.setAttribute('position', new T.BufferAttribute(LP, 3)); lg.setAttribute('color', new T.BufferAttribute(LC, 3));
        const lines = new T.LineSegments(lg, new T.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 1, blending: T.AdditiveBlending, depthWrite: false, depthTest: false }));
        lines.renderOrder = 4; grp.add(lines);
        const heads = [0, 1, 2, 3].map(() => { const sp = H.glowSprite ? H.glowSprite('#ffffff', 0.55) : null; if (sp) { sp.visible = false; sp.material.depthTest = false; sp.renderOrder = 7; grp.add(sp); } return sp; });
        const linkOf = {}; b.net.links.forEach(([a, c], j) => { linkOf[a + '-' + c] = j; linkOf[c + '-' + a] = j; });
        const fires = b.net.fires.slice(0, 4).reverse();
        const ribbons = fires.map((F) => {   // the trail itself: a glowing ribbon along the decision's real path, revealed by uR
          if (!H.ribbon || F.ids.length < 2) return null;
          const r = H.ribbon(F.ids.map((k) => pos[k]), { width: 0.06, color: F.ok ? '#77db89' : i ? '#ffe39a' : '#d9c2ff', opacity: 0 });
          if (r.material) { r.material.depthTest = false; } r.renderOrder = 5; grp.add(r); return r;
        });
        L.net = { grp, cores, pos, lines, LC, base, heads, linkOf, fires, ribbons };
      };
      let replay0 = -1, lastKey = '', tNow = 0, landed = {};
      const sync = (M) => {
        const key = M.bots.map((b) => b.net.nodes.map((n) => n.k + n.pass + n.fail).join(',')).join('|') + (M.decisions[0] ? M.decisions[0].at : '');
        if (key === lastKey) return; lastKey = key;
        M.bots.forEach((b, i) => buildNet(i, b));
        replay0 = tNow; landed = {};   // new decisions: replay the last ones as light trails
        if (handle && handle.invalidate) handle.invalidate(Math.round((FIRE_GAP * 3 + FIRE_S) * 1000) + 300);
      };
      const label = (L, k, on) => {
        const c = L.cores[k]; if (!c) return;
        if (on && !c.lab && H.textSprite) { const t = c.n.label.length > 16 ? c.n.label.slice(0, 15) + '…' : c.n.label; c.lab = H.textSprite(t, { height: 0.14, color: '#cfc6e0', weight: 700, glowColor: 'rgba(0,0,0,.98)' }); c.lab.position.set(L.pos[k][0], L.pos[k][1] + 0.17, L.pos[k][2] + 0.12); c.lab.renderOrder = 10; L.grp.add(c.lab); }
        if (c.lab) c.lab.visible = on;
      };
      return {
        update(dt, t) {
          tNow = t; const M = getM(); if (!M) return;
          sync(M);
          root.rotation.y = Math.sin(t * 0.16) * 0.3; root.rotation.x = 0.12 + Math.sin(t * 0.11) * 0.05;
          lobes.forEach((L, i) => {
            const b = M.bots[i], NN = L.net; if (!b || !NN) return;
            const breathe = 0.5 + 0.5 * Math.sin(t * 1.05 + i * 1.7);
            L.pm.opacity = 0.14 + 0.08 * breathe + (b.nowK ? 0.05 : 0);
            if (L.shell && L.shell.material.uniforms) L.shell.material.uniforms.uO.value = 0.3 + 0.2 * breathe;
            // links back to their resting colour, then the trails paint over them
            for (let j = 0; j < NN.LC.length; j += 3) { NN.LC[j] = NN.base.r; NN.LC[j + 1] = NN.base.g; NN.LC[j + 2] = NN.base.b; }
            NN.cores.forEach((c, k) => { const isNow = b.net.now === k; c.m.material.opacity = isNow ? 0.75 + 0.25 * Math.sin(t * 4.2) : 0.6; label(NN, k, isNow || (b.net.fires[0] && b.net.fires[0].fail === k)); });
            NN.fires.forEach((F, f) => {
              const head = NN.heads[f], p = (t - replay0 - f * FIRE_GAP) / FIRE_S;
              if (!head) return;
              if (replay0 < 0 || p < 0 || p > 1.6 || F.ids.length < 1) { head.visible = false; const rb0 = NN.ribbons[f]; if (rb0 && rb0.material && rb0.material.uniforms) rb0.material.uniforms.uO.value = 0; return; }
              const segs = Math.max(1, F.ids.length - 1), x = Math.min(1, p) * segs, s0 = Math.min(segs - 1, Math.floor(x)), fr = x - s0;
              const a = NN.pos[F.ids[s0]], c = NN.pos[F.ids[Math.min(F.ids.length - 1, s0 + 1)]];
              head.visible = p <= 1.05; head.position.set(a[0] + (c[0] - a[0]) * fr, a[1] + (c[1] - a[1]) * fr, a[2] + (c[2] - a[2]) * fr);
              const fade = p > 1 ? Math.max(0, 1 - (p - 1) / 0.6) : 1, col = F.ok ? OK : LITE[i];
              head.material.color.copy(p >= 0.98 && !F.ok ? BAD : col); head.material.opacity = fade;
              for (let q = 0; q < Math.min(segs, Math.ceil(x)); q++) {   // the trail: segments already crossed light up
                const j = NN.linkOf[F.ids[q] + '-' + F.ids[q + 1]]; if (j === undefined) continue;
                const last = q === segs - 1 && !F.ok && p >= 0.98, cc = last ? BAD : col;
                for (let v = 0; v < 2; v++) { const o = j * 6 + v * 3; NN.LC[o] = Math.max(NN.LC[o], cc.r * fade); NN.LC[o + 1] = Math.max(NN.LC[o + 1], cc.g * fade); NN.LC[o + 2] = Math.max(NN.LC[o + 2], cc.b * fade); }
              }
              if (F.fail !== null && p >= 0.98 && NN.cores[F.fail] && NN.cores[F.fail].halo) NN.cores[F.fail].halo.material.opacity = 0.55 + 0.45 * fade;
              if (p >= 1 && !landed[i + ':' + f] && H.burst) {   // the decision lands: a burst at its last node (mint = passed, red = blocked there)
                landed[i + ':' + f] = 1; const end = NN.pos[F.ids[F.ids.length - 1]];
                const ms = H.burst(NN.grp, { at: end, color: F.ok ? '#77db89' : '#ff4d6a', count: 36, life: 0.8, speed: 0.9, size: 0.1 });
                if (handle && handle.invalidate) handle.invalidate((ms || 800) + 50);
              }
              const rb = NN.ribbons[f];
              if (rb && rb.material && rb.material.uniforms) { rb.material.uniforms.uR.value = Math.min(1, Math.max(0, p)); rb.material.uniforms.uO.value = p < 0 ? 0 : fade * 0.9; }
            });
            NN.lines.geometry.attributes.color.needsUpdate = true;
          });
        },
        resize(w, h) { cam.aspect = w / Math.max(1, h); cam.position.z = w / h < 1.3 ? 6.6 : 5.4; cam.updateProjectionMatrix(); },
        still: true,
        dispose() { dotTex.dispose(); coreGeo.dispose(); host.parentNode && host.parentNode.parentNode && host.parentNode.parentNode.classList.remove('xb-3d'); },
      };
    }, { poster: () => () => {}, fx: { bloom: 0.9, threshold: 0.86 }, host: host.closest ? host.closest('.x-card') || undefined : undefined });
    return handle;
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
