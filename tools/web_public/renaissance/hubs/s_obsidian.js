/* Hub 08 · Scout · THE OBSIDIAN (day-1220-scout). Owner 12-20: "I don't like the honeycomb on the spider crawlers so either get rid
 * or change that ... Instead of the honeycomb, maybe the obsidian controls everything. Everything we learn as Olympus as a whole,
 * through trading, business, everything stays in that Olympus or obsidian."
 * Loaded on the first tap of the stone in the corner (s_scout.js draws that one). Phone: a full-height sheet (pull down to close);
 * PC: one wide panel, the stone and what Olympus learned on the left, the Scout's facts on the right.
 *   1. the stone, large, slowly turning (drag to turn it; every fact is a light inside it: tap one to read it)
 *   2. what Olympus has learned, by area (Markets, Trading, Research, Business, System) with counts, new this week and the newest
 *      learnings, from nq/hubs/brain_summary.json (written nightly by the brain builder); missing or old -> the Scout's own facts only
 *   3. 3 lessons this week (the brain's, else the Scout's catches / newest facts)
 *   4. when each spider reads next + any site the crawler could not reach last night, in plain words (crawler.json spiders / blocked)
 *   5. the Scout's facts grouped by source: filters, a read card with 'used by' tags (which hubs and JARVIS use it), reading mode,
 *      Copy for Obsidian, Save as .md, and 'Open the full brain' (Brain view).
 * Public page: no $ amounts or money words, no bot names, no addresses here; data text goes in as text, never as markup.
 * The stone animates inside the Scout's one frame loop (frame() is called from it); nothing here starts a loop of its own. */
import { stoneMesh, stoneDraw, stoneSpots, stoneNear } from './s_stone.js?v=1';

const D = document, W = window;
const $ = (id) => D.getElementById(id);
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const wide = () => { try { return matchMedia('(min-width: 900px)').matches; } catch (e) { return false; } };
const isLight = () => D.documentElement.getAttribute('data-theme') === 'light'
  || (D.documentElement.getAttribute('data-theme') !== 'dark' && (() => { try { return matchMedia('(prefers-color-scheme: light)').matches; } catch (e) { return false; } })());
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } },
};
const AREAS = [['markets', 'Markets'], ['trading', 'Trading'], ['research', 'Research'], ['business', 'Business'], ['system', 'System']];
const UNSAFE = /\$\s?\d|:\/\/|\b(bal|prof|pay|draw|fund|acc)[a-z]*\b|\beval\b/i;   // money words and addresses never reach this public page
const okText = (s, n) => { s = String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); return s && !UNSAFE.test(s) ? s.slice(0, n || 240) : ''; };
const okDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(String(s || ''));

/* which Data hubs show a fact ('Scout found' strip: the newest fact that fits each hub; the same rules as each hub's scene module) and
   which facts JARVIS answers with (jarvis/connect.js: Fed speak, Treasury, auctions, a company's facts, catches, the newest) */
export const HUB_USE = [
  ['Market terrain', { match: /^NQ WEEK/, prefer: /This week NQ|weekday/i }],
  ['Volatility weather', { match: /VXN|VIX/ }],
  ['Event clock', { match: /^FOMC/, prefer: /New this time|Dropped since/i }],
  ['Research galaxy', { prefer: /revenue|margin/i }],
  ['Liquidity map', { match: /^NQ WEEK/, prefer: /cluster/i }],
  ['Gamma field', { match: /^NQ WEEK/, prefer: /2% down day/i }],
  ['Twin days', { match: /^NQ WEEK/, prefer: /2% up day/i }],
  ['Earnings radar', { kind: 'business', match: /10-[QK]/, prefer: /Earnings per share/i }],
  ['Rates & Fed', { match: /^UST YIELDS/, prefer: /10-year Treasury/i }],
];
function hubPick(mem, o) {
  const ok = (m) => m && m.t && okText(m.t) && (!o.kind || m.k === o.kind) && (!o.match || o.match.test((m.src || '') + ' ' + m.t));
  const rows = (mem || []).map((m, i) => ({ m, i })).filter((x) => ok(x.m));
  if (!rows.length) return null;
  const score = (x) => (o.prefer && o.prefer.test(x.m.t) ? 1 : 0);
  rows.sort((a, b) => String(b.m.d || '').localeCompare(String(a.m.d || '')) || score(b) - score(a) || String(b.m.first || '').localeCompare(String(a.m.first || '')) || a.i - b.i);
  return rows[0].m;
}
export function usedBy(C) {
  const mem = (C && Array.isArray(C.memory)) ? C.memory.filter((m) => m && m.t) : [], out = new Map();
  const add = (m, who) => { if (!m || !m.id) return; const a = out.get(m.id) || []; if (!a.includes(who)) a.push(who); out.set(m.id, a); };
  for (const [name, o] of HUB_USE) add(hubPick(mem, o), name);
  const src = (rx) => mem.filter((m) => rx.test(String(m.src || '')));
  src(/^FED SPEAK$/).slice(0, 4).forEach((m) => add(m, 'JARVIS'));
  src(/^UST YIELDS$/).slice(0, 3).forEach((m) => add(m, 'JARVIS'));
  src(/^AUCTIONS$/).slice(0, 3).forEach((m) => add(m, 'JARVIS'));
  for (const t of ['NVDA', 'MSFT', 'AAPL', 'AMZN', 'AVGO', 'META', 'GOOGL', 'TSLA']) src(new RegExp('^' + t + '\\b')).slice(0, 5).forEach((m) => add(m, 'JARVIS'));
  const fd = (m) => (okDay(m.first) ? m.first : okDay(m.d) ? m.d : '');
  mem.filter(fd).sort((a, b) => fd(b).localeCompare(fd(a))).slice(0, 2).forEach((m) => add(m, 'JARVIS'));
  return out;
}

/* brain_summary.json: {v, asof, total, areas[{id,label,n,new7}], newest[{area,text,from,day}], lessons[{text,day}], headline}; old after 4 days */
export function readBrain(j, nowMs) {
  if (!j || typeof j !== 'object' || j.v !== 1) return null;
  const at = Date.parse(j.asof || '');
  if (!isFinite(at) || (nowMs || Date.now()) - at > 4 * 864e5) return null;
  const areas = AREAS.map(([id, label]) => {
    const a = (Array.isArray(j.areas) ? j.areas : []).find((x) => x && x.id === id) || {};
    return { id, label: okText(a.label, 24) || label, n: Math.max(0, Math.round(Number(a.n) || 0)), new7: Math.max(0, Math.round(Number(a.new7) || 0)) };
  });
  const newest = (Array.isArray(j.newest) ? j.newest : []).map((x) => x && { area: AREAS.some(([id]) => id === x.area) ? x.area : 'system',
    text: okText(x.text, 220), from: okText(x.from, 60), day: okDay(x.day) ? x.day : '' }).filter((x) => x && x.text).slice(0, 12);
  const lessons = (Array.isArray(j.lessons) ? j.lessons : []).map((x) => x && { text: okText(x.text, 220), day: okDay(x.day) ? x.day : '' })
    .filter((x) => x && x.text).slice(0, 3);
  const total = Math.max(0, Math.round(Number(j.total) || 0)) || areas.reduce((t, a) => t + a.n, 0);
  return { asof: j.asof, total, areas, newest, lessons, headline: okText(j.headline, 200) };
}

/* the spider schedule: crawler.json spiders[] (next run), rolled forward to the next weeknight 8:47 PM ET when that time has passed */
const ET = 'America/New_York';
function etParts(ms) {
  try {
    const f = new Intl.DateTimeFormat('en-US', { timeZone: ET, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false });
    const o = {}; for (const p of f.formatToParts(new Date(ms))) o[p.type] = p.value;
    return { wd: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(o.weekday), h: Number(o.hour) % 24, m: Number(o.minute), day: `${o.year}-${o.month}-${o.day}` };
  } catch (e) { const d = new Date(ms); return { wd: d.getDay(), h: d.getHours(), m: d.getMinutes(), day: d.toISOString().slice(0, 10) }; }
}
export function nextRun(nowMs) {           // the next weeknight 20:47 ET after now (minute steps, at most 8 days)
  let t = Math.ceil(nowMs / 60000) * 60000;
  const p0 = etParts(t);
  t += ((20 * 60 + 47) - (p0.h * 60 + p0.m)) * 60000;    // today's 20:47 ET (may be in the past)
  for (let i = 0; i < 9; i++, t += 864e5) { const p = etParts(t); if (t > nowMs && p.wd >= 1 && p.wd <= 5) return t; }
  return nowMs + 864e5;
}
export function whenText(ms, nowMs) {
  const d = (ms - nowMs) / 36e5, p = etParts(ms), n = etParts(nowMs);
  const hh = p.h % 12 || 12, mm = String(p.m).padStart(2, '0'), ap = p.h < 12 ? 'AM' : 'PM', clock = `${hh}:${mm} ${ap} ET`;
  if (d < 0) return 'now';
  if (p.day === n.day) return `tonight ${clock}`;
  if (d < 48 && etParts(nowMs + 864e5).day === p.day) return `tomorrow ${clock}`;
  return `${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.wd]} ${clock}`;
}
export function staleText(C, nowMs) {      // the crawl should land each weeknight ~9 PM ET; a missing night is said in plain words
  const at = Date.parse((C && C.asof) || '');
  if (!isFinite(at)) return 'The Scout has not read anything yet. It reads each weeknight at 8:47 PM ET.';
  const due = nextRun(at) + 3 * 36e5;                     // its next run after the last read, plus 3 hours to publish
  if (nowMs <= due) return '';
  const p = etParts(at);
  return `Last read ${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][p.wd]} ${p.day.slice(5).replace('-', '/')}: the newer reading has not arrived yet, so these facts may be a day or more old.`;
}

/* ---------------------------------------------------------------- the sheet */
const O = { open: false, ctx: null, M: null, items: [], used: new Map(), brain: null, brainTried: false, f: 'all', pick: -1, touched: false,
  yaw: 0.6, vyaw: 0, glow: 0, t0: 0, numT: 0, cv: null, g: null, w: 0, h: 0, dpr: 1, cols: [], gi: {}, drag: null, shut: 0, rows: [], live: 0 };

function sizeStone() {
  const cv = O.cv, box = cv.parentElement.getBoundingClientRect();
  O.w = Math.max(200, Math.round(box.width)); O.h = Math.round(wide() ? clamp(box.width * 0.62, 280, 380) : clamp(box.width * 0.62, 210, 270));
  O.dpr = Math.min(W.devicePixelRatio || 1, 3);
  cv.style.height = O.h + 'px';
  cv.width = Math.round(O.w * O.dpr); cv.height = Math.round(O.h * O.dpr);
}
function stoneFrame(t, dt) {
  if (!O.cv) return;
  const g = O.g, ctx = O.ctx;
  if (!O.drag) O.yaw += dt * (ctx.reduce ? 0.07 : 0.2) + O.vyaw * dt;
  O.vyaw *= Math.exp(-dt * 2.5);
  O.glow *= Math.exp(-dt * 1.6);
  g.setTransform(O.dpr, 0, 0, O.dpr, 0, 0);
  g.clearRect(0, 0, O.w, O.h);
  const pk = O.pick >= 0 ? O.items[O.pick] : null;
  const rr = Math.min(O.w * 0.44, O.h * 0.62);
  stoneDraw(g, O.M, { x: O.w / 2, y: O.h * 0.5, r: rr, halo: Math.min(1.9, (O.h * 0.5) / rr), yaw: O.yaw, pitch: 0.38 + Math.sin(t * 0.21) * 0.05, roll: -0.1,
    glow: O.glow, light: isLight(), lw: clamp(O.h / 220, 1, 1.5), detail: 1, cols: O.cols, pick: O.pick, pickG: pk ? O.gi[ctx.spOf(pk)] : -1 });
  if (O.numT < 1) {                                     // the count rises as the stone opens
    O.numT = Math.min(1, O.numT + dt / (ctx.reduce ? 0.3 : 0.7));
    $('crObTotal').textContent = String(Math.round(total() * (1 - Math.pow(1 - O.numT, 3))));
  }
}
function total() { return O.brain ? Math.max(O.brain.total, O.items.length) : O.items.length; }

function el(tag, cls, text) { const e = D.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
function fillHead() {
  const ctx = O.ctx, C = ctx.data || {}, lr = C.learned || {}, src = new Set(O.items.map((m) => m.src)).size, nights = lr.nights || 1;
  $('crObTotalK').textContent = O.brain ? 'things Olympus knows' : 'facts the Scout keeps';
  const head = $('crObHead'); head.textContent = '';
  const line = O.brain && O.brain.headline ? O.brain.headline
    : `${O.items.length} facts from ${src} sources \u00b7 ${nights} ${nights === 1 ? 'night' : 'nights'} of reading.`;
  head.append(D.createTextNode(line));
  const st = staleText(C, Date.now()), so = $('crObStale');
  so.hidden = !st; so.textContent = st;
  const lv = $('crObLive'); lv.hidden = !ctx.got.size; lv.textContent = `${ctx.got.size} caught live`;
}
function fillAreas() {
  const box = $('crObAreas'), nw = $('crObNew'), B = O.brain;
  box.hidden = !B; nw.hidden = !(B && B.newest.length);
  box.textContent = '';
  if (!B) return;
  for (const a of B.areas) {
    const li = el('li', 'ar-' + a.id), b = el('b', '', String(a.n)), s = el('span', '', a.label), e = el('em', '', a.new7 ? `+${a.new7} this week` : 'none new this week');
    li.append(s, b, e); box.append(li);
  }
  const ol = $('crObNewL'); ol.textContent = '';
  const lab = Object.fromEntries(B.areas.map((a) => [a.id, a.label]));
  B.newest.slice(0, wide() ? 8 : 5).forEach((x) => {
    const li = el('li', 'ar-' + x.area), h = el('span', 'cr-obk', `${lab[x.area] || 'System'}${x.from ? ' \u00b7 ' + x.from : ''}${x.day ? ' \u00b7 ' + O.ctx.md(x.day) : ''}`);
    li.append(h, el('p', '', x.text)); ol.append(li);
  });
}
export function lessonsOf(brain, C, nowMs) {   // 3 lessons this week: the brain's, else the Scout's catches (7 days), else its newest facts
  if (brain && brain.lessons.length) return brain.lessons.map((x) => ({ text: x.text, why: '', day: x.day, from: 'Olympus' }));
  const wk = new Date((nowMs || Date.now()) - 7 * 864e5).toISOString().slice(0, 10), out = [];
  for (const c of (C && Array.isArray(C.catches) ? C.catches : [])) {
    const tx = okText(c && c.text, 200); if (!tx || out.some((o) => o.text === tx)) continue;
    if (okDay(c.t) && c.t >= wk) out.push({ text: tx, why: okText(c.why, 160), day: c.t, from: 'Scout' });
  }
  if (out.length < 3) {
    const mem = (C && Array.isArray(C.memory) ? C.memory : []).filter((m) => m && okText(m.t) && okDay(m.first || m.d))
      .sort((a, b) => String(b.first || b.d).localeCompare(String(a.first || a.d)));
    for (const m of mem) { if (out.length >= 3) break; if (!out.some((o) => o.text === m.t)) out.push({ text: okText(m.t, 200), why: '', day: m.first || m.d, from: okText(m.src, 30) || 'Scout' }); }
  }
  return out.slice(0, 3);
}
function fillLessons() {
  const ol = $('crObLessonsL'); ol.textContent = '';
  const L = lessonsOf(O.brain, O.ctx.data, Date.now());
  $('crObLessons').hidden = !L.length;
  L.forEach((x, i) => {
    const li = el('li'), n = el('i', '', String(i + 1)), p = el('p', '', x.text);
    li.append(n, p);
    if (x.why) li.append(el('span', 'cr-obwhy', x.why));
    li.append(el('span', 'cr-obk', `${x.from}${x.day ? ' \u00b7 ' + O.ctx.md(x.day) : ''}`));
    ol.append(li);
  });
}
function fillSched() {
  const C = O.ctx.data || {}, now = Date.now(), ul = $('crObSchedL'), bl = $('crObBlocked');
  ul.textContent = ''; bl.textContent = '';
  const sps = Array.isArray(C.spiders) && C.spiders.length ? C.spiders : Object.keys(O.ctx.SPECIES).map((id) => ({ id, name: O.ctx.SPECIES[id].name, reads: O.ctx.SPECIES[id].reads }));
  const blocked = Array.isArray(C.blocked) ? C.blocked : Object.entries(C.sources || {}).filter(([, v]) => /^kept old/.test(String(v)))
    .map(([k]) => ({ id: k.startsWith('sec-') ? 'scout' : ({ nq: 'runner', fomc: 'jumper', ust: 'weaver' })[k] || k, what: k, why: 'the site could not be read' }));
  const bset = new Set(blocked.map((b) => b.id));
  let soonest = Infinity;
  for (const s of sps) {
    const sp = O.ctx.SPECIES[s.id] ? s.id : 'scout';
    let at = Date.parse(s.next || ''); if (!isFinite(at) || at < now) at = nextRun(now);
    soonest = Math.min(soonest, at);
    const li = el('li', 'sp-' + sp + (bset.has(s.id) ? ' is-blocked' : '')), i = el('i'), b = el('b', '', okText(s.name, 20) || O.ctx.SPECIES[sp].name);
    const r = el('span', 'cr-obsr', okText(s.reads, 60) + (s.next_what ? ` \u00b7 next: ${okText(s.next_what, 40)}` : ''));
    const w = el('em', '', whenText(at, now));
    li.append(i, b, r, w); ul.append(li);
  }
  $('crObSchedS').textContent = isFinite(soonest) ? `Next read ${whenText(soonest, now)}` : 'Reads each weeknight 8:47 PM ET';
  const bn = $('crObSchedB'); bn.hidden = !blocked.length;
  bn.textContent = blocked.length === 1 ? '1 site blocked' : `${blocked.length} sites blocked`;
  for (const b0 of blocked) {
    const p = el('p', 'cr-obblk'), what = okText(b0.what, 60) || 'One source', why = okText(b0.why, 80) || 'the site could not be read';
    const since = okDay(b0.since) ? ` (since ${O.ctx.md(b0.since)})` : '';
    p.append(el('b', '', `${okText(b0.name, 20) || 'A spider'} could not reach ${what}`), D.createTextNode(`: ${why}${since}. It kept its last copy and tries again on the next read.`));
    bl.append(p);
  }
}

/* the Scout's facts by source */
function visible(i) { const m = O.items[i]; return !!m && (O.f === 'all' || O.f === O.ctx.spOf(m)); }
function tabs() {
  const f = $('crObF'), n = { all: O.items.length }, ctx = O.ctx;
  f.textContent = '';
  for (const m of O.items) { const sp = ctx.spOf(m); n[sp] = (n[sp] || 0) + 1; }
  for (const k of ['all', ...ctx.VORDER]) {
    if (k !== 'all' && !n[k]) continue;
    const x = el('button', 'sp-' + k), i = el('i'), b = el('b', '', String(n[k] || 0));
    x.type = 'button'; x.dataset.f = k; x.setAttribute('aria-pressed', String(k === O.f));
    x.append(i, D.createTextNode(ctx.VGROUP[k]), b);
    x.addEventListener('click', () => filter(k));
    f.append(x);
  }
}
function filter(k) {
  O.f = k;
  for (const b of $('crObF').children) b.setAttribute('aria-pressed', String(b.dataset.f === k));
  list();
  pick(visible(O.pick) ? O.pick : first(), 'auto');
}
function first() {
  let f = -1;
  for (let i = 0; i < O.items.length; i++) { if (!visible(i)) continue; if (f < 0) f = i; if (O.ctx.got.has(O.items[i].id)) return i; }
  return f;
}
function tagsEl(m) {
  const u = O.used.get(m.id);
  if (!u || !u.length) return null;
  const p = el('p', 'cr-obused'); p.append(el('span', 'cr-obusedk', 'Used by'));
  for (const w of u) p.append(el('span', w === 'JARVIS' ? 'cr-obtag is-j' : 'cr-obtag', w === 'JARVIS' ? 'JARVIS' : `${w} hub`));
  return p;
}
function read(i) {
  const out = $('crObPick'), ctx = O.ctx, m = O.items[i];
  out.textContent = ''; out.className = m ? `cr-vread sp-${ctx.spOf(m)}` : 'cr-vread';
  if (!m) { out.append(el('p', 'cr-vnone', 'Nothing here yet: the Scout fills this tonight.')); return; }
  const sp = ctx.spOf(m), h = el('div', 'cr-vrh'), live = ctx.got.has(m.id);
  h.append(el('i'), el('b', '', m.src || 'Scout'), el('span', '', `${ctx.VGROUP[sp]} \u00b7 first seen ${ctx.md(m.first || m.d) || 'tonight'}`));
  if (live || !O.touched) { const e = el('em', live ? '' : 'is-hint', live ? 'caught live' : wide() ? 'point at any fact' : 'tap any fact'); h.append(e); }
  out.append(h, el('p', '', m.t));
  const tg = tagsEl(m); if (tg) out.append(tg);
}
function pick(i, how) {
  if (i >= 0 && !visible(i)) return;
  if (how === 'tap') O.touched = true;
  if (O.pick !== i || how === 'auto') {
    const old = O.rows[O.pick]; if (old) old.classList.remove('is-pick');
    O.pick = i;
    const r = O.rows[i]; if (r) r.classList.add('is-pick');
    if (i >= 0 && how !== 'auto') O.glow = Math.max(O.glow, 0.35);
  }
  read(i);
  if (i >= 0 && how === 'stone' && O.rows[i] && wide()) O.rows[i].scrollIntoView({ block: 'nearest', behavior: O.ctx.reduce ? 'auto' : 'smooth' });
}
function list() {
  const ol = $('crObL'), ctx = O.ctx, groups = [];
  ol.textContent = ''; O.rows = [];
  O.items.forEach((m, i) => {
    if (!visible(i)) return;
    let G = groups[groups.length - 1];
    if (!G || G.src !== m.src) { G = { src: m.src, sp: ctx.spOf(m), ix: [] }; groups.push(G); }
    G.ix.push(i);
  });
  const n = groups.reduce((t, G) => t + G.ix.length, 0);
  $('crObLH').textContent = `${n} ${O.f === 'all' ? '' : ctx.VGROUP[O.f] + ' '}${n === 1 ? 'fact' : 'facts'}, by source`;
  for (const G of groups) {
    const li = el('li', 'sp-' + G.sp), h = el('div', 'cr-vgh');
    const day = G.ix.map((i) => O.items[i].d || '').sort().pop();
    h.append(el('i'), el('b', '', G.src || 'Scout'), el('span', '', ctx.VGROUP[G.sp]), el('em', '', `${G.ix.length}${day ? ' \u00b7 ' + ctx.md(day) : ''}`));
    const ul = el('ul', 'cr-vfacts');
    for (const i of G.ix) {
      const m = O.items[i], r = el('li'), bt = el('button', '', m.t);
      bt.type = 'button';
      if (ctx.got.has(m.id)) r.classList.add('is-got');
      if (i === O.pick) r.classList.add('is-pick');
      const u = O.used.get(m.id);
      if (u && u.length) { const s = el('span', 'cr-obmini', u.length === 1 ? (u[0] === 'JARVIS' ? 'JARVIS' : u[0]) : `${u.length} places`); bt.append(s); }
      bt.addEventListener('click', () => pick(i, 'tap'));
      bt.addEventListener('pointerenter', (ev) => { if (ev.pointerType === 'mouse') pick(i, 'point'); });
      r.append(bt); ul.append(r); O.rows[i] = r;
    }
    li.append(h, ul); ol.append(li);
  }
}
function reading(on) {
  const s = $('crOb'), b = $('crObRead');
  s.classList.toggle('is-reading', on); b.setAttribute('aria-pressed', String(on));
  store.set('scout.reading.v1', on);
}

/* Obsidian note: the Scout's facts (+ what Olympus learned when the brain summary is there) */
export function obsidianMd(ctx, items, brain) {
  const by = {}, day = ctx.asofDay || '';
  for (const m of items) (by[m.src] = by[m.src] || []).push(m);
  const keys = Object.keys(by).sort((a, b) => ctx.VORDER.indexOf(ctx.spOf(by[a][0])) - ctx.VORDER.indexOf(ctx.spOf(by[b][0])) || a.localeCompare(b));
  const out = ['---', 'type: olympus-obsidian'];
  if (day) out.push(`date: ${day}`);
  out.push(`facts: ${items.length}`, `sources: ${keys.length}`, 'tags: [scout, olympus]', '---', '', `# The Obsidian ${day}`.trim(), '');
  if (brain) {
    out.push(`Olympus knows ${brain.total} things. ${brain.headline || ''}`.trim(), '', '## What Olympus learned', '');
    for (const a of brain.areas) out.push(`- [[${a.label}]]: ${a.n} (${a.new7} new this week)`);
    out.push('');
    for (const x of brain.newest) out.push(`- ${x.text}${x.day ? ` (${x.day})` : ''} #olympus/${x.area}`);
    out.push('');
  }
  out.push(`${items.length} facts the Scout collected from ${keys.length} sources. #scout`, '');
  for (const src of keys) {
    const ms = by[src], grp = ctx.VGROUP[ctx.spOf(ms[0])];
    out.push(`## [[${src}]]`, `Group: [[${grp}]]`, '');
    for (const m of ms) out.push(`- ${m.t} (first seen ${m.first || m.d || '?'}) #scout/${grp.toLowerCase().replace(/[^a-z]+/g, '-')}`);
    out.push('');
  }
  return out.join('\n');
}
function sayBtn(b, txt, back) { b.textContent = txt; clearTimeout(b._t); b._t = setTimeout(() => { b.textContent = back; }, 2600); }
async function copyMd() {
  const txt = obsidianMd(O.ctx, O.items, O.brain), b = $('crObCopy');
  let ok = false;
  try { const cb = navigator.clipboard; if (!cb || !cb.writeText) throw new Error('no clip'); await cb.writeText(txt); ok = true; } catch (e) {
    try { const ta = D.createElement('textarea'); ta.value = txt; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;opacity:0;top:0'; D.body.append(ta); ta.select(); ok = D.execCommand('copy'); ta.remove(); } catch (e2) { ok = false; }
  }
  sayBtn(b, ok ? 'Copied: paste in Obsidian' : 'Copy blocked: use Save', 'Copy for Obsidian');
}
async function saveMd() {
  const name = `olympus-obsidian-${O.ctx.asofDay || 'today'}.md`, txt = obsidianMd(O.ctx, O.items, O.brain), b = $('crObDl');
  if (!wide() && navigator.share && navigator.canShare && typeof File === 'function') {
    try {
      const f = new File([txt], name, { type: 'text/markdown' });
      if (navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: 'The Obsidian' }); return; }
    } catch (e) { if (e && e.name === 'AbortError') return; }
  }
  const a = D.createElement('a');
  a.href = URL.createObjectURL(new Blob([txt], { type: 'text/markdown' })); a.download = name;
  D.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
  sayBtn(b, 'Saved', 'Save as .md');
}

let wired = false;
function wire() {
  if (wired) return; wired = true;
  $('crObX').addEventListener('click', close);
  $('crOb').addEventListener('click', (e) => { if (e.target === $('crOb')) close(); });
  D.addEventListener('keydown', (e) => { if (e.key === 'Escape' && O.open) close(); });
  $('crObCopy').addEventListener('click', copyMd);
  $('crObDl').addEventListener('click', saveMd);
  $('crObRead').addEventListener('click', () => reading(!$('crOb').classList.contains('is-reading')));
  W.addEventListener('resize', () => { if (O.open) sizeStone(); });
  const cv = O.cv;
  cv.addEventListener('pointerdown', (e) => { O.drag = { x: e.clientX, x0: e.clientX, y0: e.clientY, t: performance.now(), moved: false }; try { cv.setPointerCapture(e.pointerId); } catch (x) { /* old browser */ } });
  cv.addEventListener('pointermove', (e) => {
    const d = O.drag;
    if (d) { const dx = e.clientX - d.x; if (Math.abs(e.clientX - d.x0) > 6) d.moved = true; if (d.moved) { O.yaw += dx * 0.012; O.vyaw = dx * 0.5; } d.x = e.clientX; return; }
    if (e.pointerType !== 'mouse') return;
    const r = cv.getBoundingClientRect(), i = stoneNear(O.M, e.clientX - r.left, e.clientY - r.top, 14, visible);
    if (i >= 0) pick(i, 'point');
  });
  const up = (e) => {
    const d = O.drag; O.drag = null;
    if (!d || d.moved) return;
    const r = cv.getBoundingClientRect(), i = stoneNear(O.M, e.clientX - r.left, e.clientY - r.top, 26, visible);
    if (i >= 0) pick(i, 'stone'); else O.glow = Math.max(O.glow, 0.5);
  };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', () => { O.drag = null; });
  const box = $('crObIn');                                  // a phone: pull the sheet down from its top to close it
  let y0 = 0, dy = 0, t0 = 0, drag = 0;
  box.addEventListener('touchstart', (e) => {
    drag = !wide() && e.touches.length === 1 && box.scrollTop <= 0 && !(e.target === cv) ? 1 : 0;
    y0 = e.touches[0].clientY; dy = 0; t0 = Date.now();
  }, { passive: true });
  box.addEventListener('touchmove', (e) => {
    if (!drag) return;
    dy = e.touches[0].clientY - y0;
    if (drag === 1) { if (dy < -4 || box.scrollTop > 0) { drag = 0; return; } if (dy < 10) return; drag = 2; }
    if (e.cancelable) e.preventDefault();
    box.style.transition = 'none'; box.style.transform = `translateY(${Math.max(0, dy - 10)}px)`;
  }, { passive: false });
  const letGo = () => {
    if (drag !== 2) { drag = 0; return; }
    drag = 0; box.style.transition = ''; box.style.transform = '';
    if (dy > 130 || (dy > 50 && Date.now() - t0 < 280)) close();
  };
  box.addEventListener('touchend', letGo); box.addEventListener('touchcancel', letGo);
}

async function loadBrain() {
  if (O.brainTried) return;
  O.brainTried = true;
  const ctx = O.ctx || {}, hint = ctx.data && ctx.data.brain;
  if (ctx.brainRaw !== undefined) O.brain = readBrain(ctx.brainRaw, Date.now());     // the Scout fetched it already (or knows it is not there)
  else if (hint && hint.file === 'brain_summary.json') {
    try {
      const r = await fetch('../../nq/hubs/brain_summary.json', { cache: 'no-cache' });
      O.brain = r.ok ? readBrain(await r.json(), Date.now()) : null;
    } catch (e) { O.brain = null; }
  } else O.brain = null;
  if (O.open) { fillHead(); fillAreas(); fillLessons(); O.numT = Math.min(O.numT, 0.6); }
  if (O.ctx && O.ctx.onTotal) O.ctx.onTotal(total(), !!O.brain);
}

/** open the sheet (ctx from s_scout.js: items(), got, spOf, VGROUP, VORDER, SPECIES, colOf(sp), data, asofDay, md, reduce, opener) */
export function open(ctx) {
  if (O.open) return;
  clearTimeout(O.shut);
  O.ctx = ctx;
  const s = $('crOb');
  O.cv = $('crObStone'); O.g = O.cv.getContext('2d');
  if (!O.M) O.M = stoneMesh(7);
  wire();
  O.items = ctx.items().sort((a, b) => ctx.VORDER.indexOf(ctx.spOf(a)) - ctx.VORDER.indexOf(ctx.spOf(b))
    || String(a.src || '').localeCompare(String(b.src || '')) || String(b.d || '').localeCompare(String(a.d || '')));
  O.cols = ctx.VORDER.map((sp) => ctx.colOf(sp)); O.gi = Object.fromEntries(ctx.VORDER.map((k, i) => [k, i]));
  const hk = (m, k) => { let h = 2166136261 + k * 977; const t = String(m.id || m.t); for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0) / 4294967296; };
  stoneSpots(O.M, O.items, (m) => O.gi[ctx.spOf(m)] || 0, ctx.VORDER.length, hk);
  O.used = usedBy(ctx.data);
  O.open = true; O.pick = -1; O.touched = false; O.numT = 0; O.glow = 0.9;
  s.classList.remove('is-open'); s.hidden = false;
  D.documentElement.classList.add('cr-ob-open');
  reading(!!store.get('scout.reading.v1', !wide()));
  fillHead(); fillAreas(); fillLessons(); fillSched(); tabs(); filter(O.f);
  for (const id of ['crObIn', 'crObMain', 'crObSide']) { const x = $(id); if (x) { x.scrollTop = 0; x.style.transform = ''; } }
  sizeStone();
  void s.offsetWidth; s.classList.add('is-open');
  try { $('crObX').focus({ preventScroll: true }); } catch (e) { $('crObX').focus(); }
  loadBrain();
  W.SCOUT_OB = O;                                          // tests read the state
}
export function close() {
  if (!O.open) return;
  const s = $('crOb');
  O.open = false; s.classList.remove('is-open');
  D.documentElement.classList.remove('cr-ob-open');
  if (O.ctx && O.ctx.onClose) O.ctx.onClose();
  O.shut = setTimeout(() => { s.hidden = true; }, O.ctx && O.ctx.reduce ? 0 : 380);
}
export function isOpen() { return O.open; }
/** called from the Scout's frame loop while open */
export function frame(t, dt) { if (O.open) stoneFrame(t, dt); }
/** a fact landed (sparks): the stone flares, its row lights up */
export function filed(id) {
  if (!O.open) return;
  O.glow = 1;
  const i = O.items.findIndex((m) => m.id === id);
  if (i >= 0 && O.rows[i]) O.rows[i].classList.add('is-got');
  const lv = $('crObLive'); lv.hidden = !O.ctx.got.size; lv.textContent = `${O.ctx.got.size} caught live`;
}
export { loadBrain, total as knows };
