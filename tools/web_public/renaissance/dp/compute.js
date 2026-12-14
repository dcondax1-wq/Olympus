// Supercomputer (dp-ops 2026-12-14, docs/DATAPORT.md): the real processing graph of Olympus.
// Data: dp/data/compute.json (tools/dp/compute_build.py: jobs, schedules, evidence from the repo) + dp/data/bridge.json (Nexus) + LIVE
// reads on this phone: the PC's signed status post (../../pc_feed.js), the live site's watch lines, the CRONOS run log, the site's
// publish time (sw.js Last-Modified), this phone's storage and uploads. States are decided HERE against the clock:
//   running  only the bot, only with a heartbeat in a status post under 20 minutes old (proof, never assumed)
//   on time  the newest evidence is at or after the last scheduled run
//   late     "not heard from since <time>"          no record  nothing found (said plainly)          on demand  last output shown
// Motion: a pulse runs along the status post's links only when a NEWER post arrives (a real event); none in static mode.
import { mountShell, load, esc, fmt, icon, motion, whileVisible, sourceLine } from './dpshell.js?v=1';

const { main } = mountShell({ id: 'compute' });
main.classList.add('cp');
const STATE = { doc: null, bridge: null, sel: null, ready: false };
const LIVE = { tried: false, post: null, postAt: 0, watch: null, cronos: null, cronosTried: false, publish: null, phone: null };
const FRESH_MS = 20 * 60e3;
const SEEN_KEY = 'dp.compute.seenPost';
const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }, set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode */ } } };

// ---- time (America/New_York) ------------------------------------------------------------------------------------------------
const WDN = { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 };
const PF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short' });
function et(ms) { const o = {}; for (const p of PF.formatToParts(new Date(ms))) o[p.type] = p.value; return { y: +o.year, m: +o.month, d: +o.day, hh: +o.hour % 24, mm: +o.minute, wd: WDN[o.weekday] }; }
function etMs(y, m, d, hh, mm) {
  const want = Date.UTC(y, m - 1, d, hh, mm);
  let g = want + 5 * 3600e3;
  for (let i = 0; i < 3; i++) { const p = et(g); g += want - Date.UTC(p.y, p.m - 1, p.d, p.hh, p.mm); }
  return g;
}
const DAYF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric' });
const TIMEF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' });
const WDF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short' });
const etDay = (ms) => { const p = et(ms); return `${p.y}-${String(p.m).padStart(2, '0')}-${String(p.d).padStart(2, '0')}`; };
function when(ms, now = Date.now()) {
  if (!Number.isFinite(ms)) return 'unknown';
  const day = etDay(ms), today = etDay(now), yest = etDay(now - 86400e3);
  const t = TIMEF.format(new Date(ms));
  if (day === today) return `today ${t} ET`;
  if (day === yest) return `yesterday ${t} ET`;
  return `${DAYF.format(new Date(ms))}, ${t} ET`;
}
const dayWord = (ms, now = Date.now()) => (etDay(ms) === etDay(now) ? 'today' : etDay(ms) === etDay(now + 86400e3) ? 'tomorrow' : WDF.format(new Date(ms)));
const dayLabel = (s) => { const [y, m, d] = s.split('-').map(Number); return DAYF.format(new Date(Date.UTC(y, m - 1, d, 17))); };
function agoMs(ms, now = Date.now()) {
  const s = Math.max(0, (now - ms) / 1000);
  if (s < 90) return 'just now';
  if (s < 5400) return `${Math.round(s / 60)} min ago`;
  if (s < 129600) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}
function inMs(ms, now = Date.now()) {
  const s = Math.max(0, (ms - now) / 1000);
  if (s < 90) return 'now';
  if (s < 5400) return `in ${Math.round(s / 60)} min`;
  if (s < 129600) return `in ${Math.round(s / 3600)} h`;
  return `in ${Math.round(s / 86400)} d`;
}
const isDay = (s) => /^\d{4}-\d{2}-\d{2}$/.test(String(s || ''));
const toMs = (at) => (isDay(at) ? etMs(+at.slice(0, 4), +at.slice(5, 7), +at.slice(8, 10), 12, 0) : Date.parse(at));
const sec = (v) => (typeof v === 'number' && Number.isFinite(v) && v > 1.5e9 ? (v > 1e12 ? v : v * 1000) : null);
const get = (o, path) => String(path || '').split('.').reduce((a, k) => (a && typeof a === 'object' ? a[k] : undefined), o);

// schedule slots in ET: daily = "at" times on "days" (ISO weekdays); window = its start
function slotAround(s, now, dir) {
  if (!s || !Array.isArray(s.at) || !s.at.length) return null;
  const days = s.days || [1, 2, 3, 4, 5, 6, 7];
  const base = et(now);
  let best = null;
  for (let k = 0; k <= 8; k++) {
    const dd = new Date(Date.UTC(base.y, base.m - 1, base.d + dir * k));
    const wd = dd.getUTCDay() || 7;
    if (!days.includes(wd)) continue;
    for (const a of s.at) {
      const [hh, mm] = a.split(':').map(Number);
      const t = etMs(dd.getUTCFullYear(), dd.getUTCMonth() + 1, dd.getUTCDate(), hh, mm);
      if (dir > 0 ? t > now && (best == null || t < best) : t <= now && (best == null || t > best)) best = t;
    }
    if (best != null) return best;
  }
  return best;
}

// ---- evidence + state ---------------------------------------------------------------------------------------------------------
const RUN_KEYS = new Set(['generated', 'updated', 'built_t', 'built', 'made', 't', 'built_from', 'said_when', 'last commit', 'Last-Modified', 'pc_chart_posts.last', 'newest ledger row']);
const ST_WORD = { run: 'Running', ok: 'On time', late: 'Not heard from', err: 'Problem', none: 'No record', idle: 'On demand', unknown: 'Unknown' };
const SHW = { update_blocked: 'the update is blocked', server: 'the bot server is down', disk: 'the disk is nearly full', pip: 'a package will not install',
  clock: 'the PC clock is off', git_lock: 'a git lock is stuck', oif_stuck: 'an old order file is stuck', pid: 'a pid file is stuck', nt: 'NinjaTrader is closed',
  tracked_link: 'a code folder is a link to another disk', dangling: "a moved folder's disk is missing", room_kept: "a moved folder's leftover was kept" };

function evidence(j) {
  let ev = j.last ? { ms: toMs(j.last.at), day: isDay(j.last.at) ? j.last.at : null, k: j.last.k, file: j.last.file, say: j.last.say, src: 'repo' } : null;
  const take = (e) => { if (e && Number.isFinite(e.ms) && (!ev || e.ms >= ev.ms)) ev = e; };
  if (j.id === 'watch' && LIVE.watch) take({ ms: LIVE.watch.ms, k: 't', file: 'nq/updates.json on the live site', src: 'live' });
  if (j.id === 'cronos' && LIVE.cronos) take({ ms: LIVE.cronos.ms, k: 'generated', file: 'cronos/status.json on the live site', src: 'live' });
  if (j.id === 'publish' && LIVE.publish) take({ ms: LIVE.publish.ms, k: 'Last-Modified', file: 'sw.js on the live site', src: 'live' });
  if (j.phone === 'upload' && LIVE.phone && LIVE.phone.newest) take({ ms: LIVE.phone.newest, k: 'added', file: 'this phone (IndexedDB)', src: 'phone' });
  if (j.commit && j.commit.c) take({ ms: toMs(j.commit.c), k: 'last commit', file: `git log: “${j.commit.subject}”`, src: 'repo' });
  return ev;
}

function errorsOf(j) {
  const out = (j.errors || []).slice();
  const P = LIVE.post;
  if (P && (j.id === 'heal' || j.id === 'update')) {
    const need = get(P, 'sh.need');
    if (Array.isArray(need)) for (const n of need) if (j.id === 'heal' || n === 'update_blocked') out.push({ lvl: 'bad', text: `Self-heal says: ${SHW[n] || String(n).slice(0, 40)}` });
  }
  if (P && j.id === 'bot' && get(P, 'reporter.server') === false) out.push({ lvl: 'bad', text: 'The PC says the bot server does not answer' });
  if (P && j.id === 'nt' && get(P, 'reporter.nc') === 0) out.push({ lvl: 'bad', text: 'The PC says NinjaTrader is not connected' });
  return out;
}
function findingsOf(j) {
  if (j.id === 'watch' && LIVE.watch) return LIVE.watch.items;
  return j.findings || [];
}

function evalPC(j, now) {
  if (!LIVE.tried) return { st: 'unknown', line: 'Reading the PC status post…', sub: '' };
  const P = LIVE.post;
  if (!P) return { st: 'none', line: 'No PC status post reached this phone', sub: 'The public status topic did not answer (offline, blocked, or the PC has been silent for over 12 hours).' };
  const pm = LIVE.postAt, fresh = now - pm <= FRESH_MS, src = `PC status post, ${when(pm, now)}`;
  const late = (ms, what) => ({ st: 'late', line: `Not heard from since ${when(ms || pm, now)}`, sub: what || 'The PC has not posted for over 20 minutes.', ms: ms || pm, src });
  const L = j.live || {};
  if (j.id === 'report') return fresh ? { st: 'ok', line: `Posted ${agoMs(pm, now)}`, sub: 'Every 15 minutes, signed.', ms: pm, src } : late(pm);
  if (j.id === 'bot') {
    const hb = sec(P.t);
    if (!fresh) return late(hb || pm);
    if (get(P, L.srv) === false) return { st: 'err', line: 'The bot server does not answer', sub: `PC post ${agoMs(pm, now)}.`, ms: pm, src };
    if (hb && now - hb <= FRESH_MS && get(P, L.on) !== false) return { st: 'run', line: `Running · heartbeat ${agoMs(hb, now)}`, sub: 'Proof: the heartbeat inside a status post under 20 minutes old.', ms: hb, src };
    return late(hb, 'The post is fresh but the bot heartbeat inside it is old.');
  }
  if (!fresh) return late(pm, 'Its line rides the PC status post, which is over 20 minutes old.');
  if (j.id === 'nt') {
    const nc = get(P, L.on);
    if (nc === 1 || nc === true) return { st: 'ok', line: 'Connected', sub: `PC post ${agoMs(pm, now)}.`, ms: pm, src };
    if (nc === 0 || nc === false) return { st: 'err', line: 'Not connected', sub: `PC post ${agoMs(pm, now)}.`, ms: pm, src };
    return { st: 'unknown', line: 'Connection not in the post', sub: 'The PC code that sends it is not applied yet.', ms: pm, src };
  }
  if (j.id === 'heal') {
    const t = sec(get(P, L.t));
    if (!t) return { st: 'none', line: 'No self-heal line in the newest post', sub: 'The PC sends it only while it is under 3 days old.', src };
    const bad = errorsOf(j).length;
    if (now - t > 2 * (j.sched.every_s || 3600) * 1000 + 15 * 60e3) return late(t, 'Its hourly check is overdue.');
    return { st: bad ? 'err' : 'ok', line: bad ? 'Needs you' : `Checked ${agoMs(t, now)}`, sub: bad ? errorsOf(j).map((e) => e.text).join('; ') : 'All fine at its last check.', ms: t, src };
  }
  if (j.id === 'chronos') {
    const cv = get(P, L.present);
    if (!cv) return { st: 'none', line: 'No archive line in the newest post', sub: 'The PC posts it only while under 3 days old.', src };
    const d = get(P, L.day);
    return { st: 'ok', line: 'Archive line present', sub: `Updated within 3 days of the post${isDay(d) ? `; newest archived day ${dayLabel(d)}` : ''}.`, ms: pm, src };
  }
  if (j.id === 'learnpc') {
    const t = sec(get(P, L.t));
    if (!t) return { st: 'none', line: 'No learning line in the newest post', sub: 'The PC sends it only while it is recent.', src };
    const due = slotAround(j.sched, now - 90 * 60e3, -1);
    return due && t < due - 15 * 60e3 ? late(t, `Expected a run on ${when(due, now)}.`) : { st: 'ok', line: `Ran ${agoMs(t, now)}`, sub: get(P, L.day) ? `Learning day ${get(P, L.day)}.` : '', ms: t, src };
  }
  if (j.id === 'ofhunt') return get(P, L.present) ? { st: 'ok', line: 'Verdict line present', sub: `In the PC post ${agoMs(pm, now)} (nightly).`, ms: pm, src }
    : { st: 'none', line: 'No order-flow line in the newest post', sub: 'It rides an extra post when there is room.', src };
  if (j.id === 'update') {
    return errorsOf(j).length ? { st: 'err', line: 'The update is blocked', sub: 'Reported by the self-heal line.', ms: pm, src }
      : { st: 'unknown', line: 'Not reported', sub: 'The status post carries no update time; nothing says it is blocked.', ms: pm, src };
  }
  return { st: 'unknown', line: 'Not reported', sub: '' };
}

function evaluate(j, now = Date.now()) {
  if (j.worker === 'pc' && j.live) return evalPC(j, now);
  if (j.phone === 'live') {
    if (!LIVE.tried) return { st: 'unknown', line: 'Reading…', sub: '' };
    return LIVE.post ? { st: 'ok', line: `Read the PC post (posted ${agoMs(LIVE.postAt, now)})`, sub: 'This page read it straight from the public topic.', ms: LIVE.postAt, src: 'this phone' }
      : { st: 'late', line: 'The status topic did not answer this page', sub: 'Offline, blocked, or nothing posted in 12 hours.', src: 'this phone' };
  }
  const ev = evidence(j);
  const errs = errorsOf(j).filter((e) => e.lvl === 'bad');
  const s = j.sched || {};
  if (j.phone === 'upload' && LIVE.phone && LIVE.phone.uploads != null && !LIVE.phone.uploads) return { st: 'idle', line: 'No files added on this phone yet', sub: 'Runs when you add a file.', src: 'this phone' };
  if (!ev) return { st: errs.length ? 'err' : 'none', line: j.missing ? 'Not built yet' : 'No record found', sub: j.missing || (j.note ? j.note : 'No output or status for it is in the repo or on the site.') };
  const runKey = RUN_KEYS.has(ev.k);
  const what = ev.day ? `${runKey ? 'Ran' : 'Data as of'} ${dayLabel(ev.day)}` : `${runKey ? 'Ran' : 'Data as of'} ${agoMs(ev.ms, now)}`;
  const src = `${ev.src === 'live' ? 'live: ' : ''}${ev.file || ''}${ev.k ? ` (“${ev.k}”)` : ''}`;
  let st = 'ok', sub = ev.say || '', line = what;
  if (s.kind === 'interval') {
    if (now - ev.ms > 2 * (s.every_s || 3600) * 1000 + 15 * 60e3) { st = 'late'; line = `Not heard from since ${ev.day ? dayLabel(ev.day) : when(ev.ms, now)}`; sub = `It runs ${s.text.toLowerCase()}`; }
  } else if (s.kind === 'daily') {
    const due = slotAround(s, now - 90 * 60e3, -1);
    const missed = due != null && (ev.day ? ev.day < etDay(due - 86400e3) : ev.ms < due - 15 * 60e3);
    if (missed) { st = 'late'; line = `Not heard from since ${ev.day ? dayLabel(ev.day) : when(ev.ms, now)}`; sub = `Expected a run ${when(due, now)}.`; }
  } else if (s.kind === 'weekly') {
    if (now - ev.ms > 8 * 86400e3) { st = 'late'; line = `Not heard from since ${ev.day ? dayLabel(ev.day) : when(ev.ms, now)}`; sub = 'Weekly: over 8 days without a new output.'; }
  } else {
    st = 'idle';
    line = ev.day ? `Last output ${dayLabel(ev.day)}` : `Last output ${agoMs(ev.ms, now)}`;
    sub = s.kind === 'per-ship' ? 'Runs at each ship.' : s.kind === 'continuous' ? '' : 'Runs on demand.';
  }
  if (errs.length && st !== 'late') st = 'err';
  return { st, line, sub, ms: ev.ms, src };
}

function nextRun(j, now = Date.now()) {
  const s = j.sched || {};
  if (j.blocked && !evaluate(j, now).ms) return { ms: null, text: j.blocked };      // a schedule on paper that cannot fire (CRONOS)
  if (s.kind === 'daily' || s.kind === 'window') { const t = slotAround(s, now, 1); return t ? { ms: t, text: `${dayWord(t, now)} ${TIMEF.format(new Date(t))}` } : null; }
  if (s.kind === 'interval') {
    const r = evaluate(j, now);
    if (r.ms && r.st !== 'late') return { ms: r.ms + s.every_s * 1000, text: `${dayWord(r.ms + s.every_s * 1000, now) === 'today' ? 'about' : dayWord(r.ms + s.every_s * 1000, now)} ${TIMEF.format(new Date(r.ms + s.every_s * 1000))}` };
    return { ms: null, text: 'overdue' };
  }
  if (s.kind === 'weekly') { const r = evaluate(j, now); return r.ms ? { ms: r.ms + 7 * 86400e3, text: `about ${DAYF.format(new Date(r.ms + 7 * 86400e3))}` } : null; }
  return { ms: null, text: s.kind === 'per-ship' ? 'at the next ship' : s.kind === 'continuous' ? 'always on' : 'on demand' };
}

// ---- live reads (the phone's own fetches; never from the repo) ------------------------------------------------------------------
function needPcFeed() {
  if (window.PC_FEED) return Promise.resolve(window.PC_FEED);
  return new Promise((ok) => {
    const s = document.createElement('script');
    s.src = '../../pc_feed.js';
    s.onload = () => ok(window.PC_FEED || null);
    s.onerror = () => ok(null);
    document.head.append(s);
  });
}
async function readPost() {
  try {
    const F = await needPcFeed();
    const p = F ? await F.fetchLatest({ feedUrl: '../../status_feed.json' }) : null;
    LIVE.post = p && typeof p === 'object' ? p : null;
    LIVE.postAt = LIVE.post ? (sec(get(LIVE.post, 'reporter.t')) || sec(LIVE.post.t) || 0) : 0;
  } catch (e) { LIVE.post = null; }
  LIVE.tried = true;
}
async function readJSON(u) { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }
async function readSite() {
  const w = await readJSON('../../nq/updates.json');
  if (w && sec(w.t)) {
    LIVE.watch = { ms: sec(w.t), items: (Array.isArray(w.items) ? w.items : []).filter((i) => i && (i.lvl === 'bad' || i.lvl === 'warn')).slice(0, 4).map((i) => ({ lvl: i.lvl, text: String(i.txt || '').slice(0, 120) })) };
  }
  const c = await readJSON('../../cronos/status.json');
  LIVE.cronosTried = true;
  if (c) { const t = sec(c.t) || Date.parse(c.generated || c.updated || ''); if (Number.isFinite(t)) LIVE.cronos = { ms: t }; }
  try {
    const r = await fetch('../../sw.js', { method: 'HEAD', cache: 'no-store' });
    const lm = r.ok ? Date.parse(r.headers.get('last-modified') || '') : NaN;
    if (Number.isFinite(lm)) LIVE.publish = { ms: lm };
  } catch (e) { /* offline */ }
}
async function readPhone() {
  const ph = { usage: null, quota: null, uploads: null, newest: null, persisted: null };
  try { if (navigator.storage && navigator.storage.estimate) { const e = await navigator.storage.estimate(); ph.usage = e.usage; ph.quota = e.quota; } } catch (e) { /* not offered */ }
  try { if (navigator.storage && navigator.storage.persisted) ph.persisted = await navigator.storage.persisted(); } catch (e) { /* not offered */ }
  try {
    const have = indexedDB.databases ? (await indexedDB.databases()).some((d) => d.name === 'dp-upload') : true;
    if (have) {
      const db = await new Promise((ok, no) => { const r = indexedDB.open('dp-upload'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); r.onupgradeneeded = () => { r.transaction.abort(); }; });
      if (db.objectStoreNames.contains('files')) {
        const all = await new Promise((ok) => { const q = db.transaction('files').objectStore('files').getAll(); q.onsuccess = () => ok(q.result || []); q.onerror = () => ok([]); });
        ph.uploads = all.length;
        ph.newest = all.reduce((m, f) => Math.max(m, +f.added || 0), 0) || null;
      } else ph.uploads = 0;
      db.close();
    } else ph.uploads = 0;
  } catch (e) { /* no IndexedDB: unknown */ }
  LIVE.phone = ph;
}

// ---- drawing ----------------------------------------------------------------------------------------------------------------
const NS = 'http://www.w3.org/2000/svg';
const COL = { run: 'var(--dp-node)', ok: 'var(--dp-ice)', late: 'var(--dp-warn)', err: 'var(--dp-bad)', none: '#4a535e', idle: 'var(--dp-text2)', unknown: '#4a535e' };
function shape(worker, x, y, st, big) {
  const c = COL[st] || COL.none, solid = st === 'ok' || st === 'run' || st === 'err';
  const fill = solid ? c : 'var(--dp-bg)', sw = solid ? 0 : 1.4, dash = st === 'none' || st === 'unknown' ? ' stroke-dasharray="2 1.6"' : '';
  const k = big ? 1.35 : 1;
  if (worker === 'pc') { const s = 4.6 * k; return `<rect x="${x - s}" y="${y - s}" width="${2 * s}" height="${2 * s}" rx="2" fill="${fill}" stroke="${c}" stroke-width="${sw}"${dash}/>`; }
  if (worker === 'phone') { const s = 6 * k; return `<path d="M${x} ${y - s}L${x + s} ${y}L${x} ${y + s}L${x - s} ${y}Z" fill="${fill}" stroke="${c}" stroke-width="${sw}"${dash}/>`; }
  return `<circle cx="${x}" cy="${y}" r="${5 * k}" fill="${fill}" stroke="${c}" stroke-width="${sw}"${dash}/>`;
}
const glyph = (worker, st) => `<svg class="cp-ic" viewBox="-8 -8 16 16" aria-hidden="true">${shape(worker, 0, 0, st || 'ok')}</svg>`;

let MEAS = null;
function textW(s, px) { MEAS = MEAS || document.createElement('canvas').getContext('2d'); MEAS.font = `500 ${px}px Inter, -apple-system, system-ui, sans-serif`; return MEAS.measureText(s).width; }
function wrapLabel(s, maxW) {
  if (textW(s, 10.5) <= maxW) return [s];
  const w = s.split(' ');
  if (w.length > 1) {
    let best = null;
    for (let i = 1; i < w.length; i++) { const a = w.slice(0, i).join(' '), b = w.slice(i).join(' '); const m = Math.max(textW(a, 10.5), textW(b, 10.5)); if (!best || m < best[0]) best = [m, a, b]; }
    if (best[0] <= maxW) return [best[1], best[2]];
  }
  return [s];
}

const G = { svg: null, pos: {}, edges: [], W: 0 };
function drawMap(wrap) {
  const doc = STATE.doc, W = Math.max(280, Math.round(wrap.clientWidth || 340)), phone = W < 600;
  const rowH = phone ? 70 : 74, top = 6, m = 10, now = Date.now();
  const H = top + doc.stages.length * rowH + 4;
  G.W = W; G.pos = {};
  for (const j of doc.jobs) {
    const sp = Math.min((W - 2 * m) / j.n, phone ? 999 : 150), x0 = (W - sp * j.n) / 2;
    G.pos[j.id] = { x: Math.round(x0 + sp * (j.col + 0.5)), y: top + j.row * rowH + 22, sp };
  }
  let s = '';
  doc.stages.forEach((st, i) => {
    const y = top + i * rowH;
    if (i) s += `<line class="rowline" x1="${m}" x2="${W - m}" y1="${y}" y2="${y}"/>`;
    s += `<text class="stage" x="${m}" y="${y + 9}">${esc(st.title)}</text>`;
  });
  G.edges = [];
  const EO = { run: 0.62, ok: 0.5, idle: 0.3, err: 0.34, late: 0.24, none: 0.13, unknown: 0.13 };   // a line is as bright as its source's evidence
  const stOf = {};
  for (const j of doc.jobs) stOf[j.id] = evaluate(j, now).st;
  doc.edges.forEach(([a, b, w], i) => {
    const p = G.pos[a], q = G.pos[b];
    if (!p || !q) return;
    let d, cls = 'e';
    if (q.y > p.y) { const my = (p.y + q.y) / 2; d = `M${p.x} ${p.y + 7}C${p.x} ${my} ${q.x} ${my} ${q.x} ${q.y - 7}`; }
    else if (q.y === p.y) { d = `M${p.x} ${p.y}Q${(p.x + q.x) / 2} ${p.y - 22} ${q.x} ${q.y}`; }
    else { cls += ' back'; const lx = 3; d = `M${p.x - 7} ${p.y}C${lx} ${p.y} ${lx} ${q.y} ${q.x - 7} ${q.y}`; }
    G.edges.push({ a, b, w, i });
    s += `<path class="${cls}" style="--eo:${EO[stOf[a]] || 0.2}" data-a="${esc(a)}" data-b="${esc(b)}" id="cpE${i}" d="${d}"><title>${esc(`${a} → ${b}: ${w}`)}</title></path>`;
  });
  for (const j of doc.jobs) {
    const { x, y, sp } = G.pos[j.id], r = evaluate(j, now), hw = Math.max(22, Math.min(sp / 2 - 1, 32));
    const lines = wrapLabel(j.short || j.title, sp - 6);
    const halo = (r.st === 'run' || r.st === 'ok') && r.ms && now - r.ms < 6 * 3600e3 ? `<circle class="halo" cx="${x}" cy="${y}" r="${r.st === 'run' ? 13 : 10}" fill="${COL[r.st]}"/>` : '';
    let lb = '', ly = y + 18;
    for (const ln of lines) {
      const tw = textW(ln, 10.5), lx = Math.min(Math.max(x, tw / 2 + 2), W - tw / 2 - 2);
      lb += `<text class="lb" x="${lx}" y="${ly}" text-anchor="middle">${esc(ln)}</text>`;
      ly += 12;
    }
    s += `<g class="n" data-id="${esc(j.id)}" role="button" tabindex="0" aria-label="${esc(`${j.title}: ${ST_WORD[r.st]}. ${r.line}`)}">`
      + `<rect class="hit" x="${x - hw}" y="${y - 20}" width="${2 * hw}" height="48" rx="8"/>${halo}${shape(j.worker, x, y, r.st)}${lb}</g>`;
  }
  wrap.innerHTML = `<svg class="cp-svg" id="cpSvg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="group" aria-label="Processing graph: ${doc.jobs.length} jobs, ${doc.edges.length} links">${s}</svg>`;
  G.svg = wrap.firstElementChild;
  G.svg.querySelectorAll('.n').forEach((g) => {
    g.addEventListener('click', () => openJob(g.dataset.id));
    g.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openJob(g.dataset.id); } });
  });
  if (STATE.sel) markSel(STATE.sel);
}
function markSel(id) {
  if (!G.svg) return;
  G.svg.classList.toggle('sel', !!id);
  const near = new Set();
  G.svg.querySelectorAll('.e').forEach((e) => { const on = !!id && (e.dataset.a === id || e.dataset.b === id); e.classList.toggle('on', on); if (on) { near.add(e.dataset.a); near.add(e.dataset.b); } });
  G.svg.querySelectorAll('.n').forEach((n) => { n.classList.toggle('on', n.dataset.id === id); n.classList.toggle('near', near.has(n.dataset.id)); });
}

// a real event: a newer PC post than this phone saw before -> one pulse along the status post's links (full motion only)
function pulse(fromIds) {
  if (!G.svg || motion.get() !== 'full' || document.visibilityState !== 'visible') return;
  const paths = [...G.svg.querySelectorAll('.e')].filter((e) => fromIds.includes(e.dataset.a));
  const dots = paths.map(() => { const c = document.createElementNS(NS, 'circle'); c.setAttribute('r', '2.2'); c.setAttribute('class', 'pulse'); G.svg.append(c); return c; });
  const t0 = performance.now(), D = 1400;
  const step = (t) => {
    const k = Math.min(1, (t - t0) / D);
    paths.forEach((p, i) => { const L = p.getTotalLength(), pt = p.getPointAtLength(L * k); dots[i].setAttribute('cx', pt.x); dots[i].setAttribute('cy', pt.y); dots[i].setAttribute('opacity', String(1 - k * 0.6)); });
    if (k < 1 && motion.get() === 'full') requestAnimationFrame(step); else dots.forEach((d) => d.remove());
  };
  requestAnimationFrame(step);
  STATE.pulses = (STATE.pulses || 0) + 1;
}

// ---- panels -------------------------------------------------------------------------------------------------------------------
const WORKER_T = { pc: 'PC', cloud: 'Cloud', phone: 'Phone' };
function counts(now = Date.now()) {
  const c = { jobs: 0, on: 0, late: 0, none: 0, err: 0, idle: 0 };
  for (const j of STATE.doc.jobs) {
    const r = evaluate(j, now);
    c.jobs++;
    if (r.st === 'ok' || r.st === 'run') c.on++; else if (r.st === 'late') c.late++; else if (r.st === 'err') c.err++; else if (r.st === 'idle') c.idle++; else c.none++;
  }
  return c;
}
function renderSummary() {
  const c = counts();
  $('#cpSum').innerHTML = [[c.jobs, 'jobs'], [c.on, 'on time'], [c.late, 'not heard from'], [c.err, 'problems'], [c.none, 'no record']]
    .map(([n, t]) => `<div class="cp-tile"><b>${fmt(n)}</b><span>${t}</span></div>`).join('');
  const pc = LIVE.tried ? (LIVE.post ? `PC post ${when(LIVE.postAt)}` : 'PC status post not reachable') : 'reading the PC status post…';
  $('#cpAsof').textContent = `Repo evidence as of ${STATE.doc.asof ? when(toMs(STATE.doc.asof)) : 'unknown'} · ${pc}`;
}
function renderUpNext() {
  const now = Date.now();
  const rows = STATE.doc.jobs.map((j) => ({ j, n: nextRun(j, now) })).filter((x) => x.n && x.n.ms > now).sort((a, b) => a.n.ms - b.n.ms).slice(0, 7);
  $('#cpNext').innerHTML = rows.length ? rows.map(({ j, n }) => `<li><span class="when">${esc(n.text)}</span><span class="what">${esc(j.title)}</span><span class="in">${esc(inMs(n.ms, now))}</span></li>`).join('')
    : '<li><span class="what">No scheduled run found.</span></li>';
}
function kv(rows) { return `<dl class="cp-kv">${rows.map(([k, v, na]) => `<dt>${esc(k)}</dt><dd${na ? ' class="na"' : ''}>${v}</dd>`).join('')}</dl>`; }
function renderWorkers() {
  const P = LIVE.post, now = Date.now(), doc = STATE.doc;
  const wk = (id) => doc.workers.find((w) => w.id === id) || {};
  let pcRows;
  if (!LIVE.tried) pcRows = [['Status post', 'reading…', true]];
  else if (!P) pcRows = [['Status post', 'not reachable from this phone', true]];
  else {
    const free = get(P, 'sh.free'), pb = Array.isArray(P.pb) ? P.pb : null, hb = sec(P.t);
    pcRows = [
      ['Status post', esc(`${when(LIVE.postAt, now)} (${agoMs(LIVE.postAt, now)})`)],
      ['Bot heartbeat', hb ? esc(when(hb, now)) : 'not in the post', !hb],
      ['Bot server', get(P, 'reporter.server') === true ? 'answers' : get(P, 'reporter.server') === false ? 'does not answer' : 'not reported', get(P, 'reporter.server') == null],
      ['NinjaTrader', get(P, 'reporter.nc') === 1 ? 'connected' : get(P, 'reporter.nc') === 0 ? 'not connected' : 'not reported', get(P, 'reporter.nc') == null],
      ['Free disk', typeof free === 'number' ? esc(`${fmt(free, free < 10 ? 1 : 0)} GB (self-heal)`) : 'not reported', typeof free !== 'number'],
      ['Power', pb ? esc(`${pb[0] === 1 ? 'charger in' : pb[0] === 0 ? 'on battery' : 'charger unknown'}${typeof pb[1] === 'number' ? ` · battery ${pb[1]}%` : ''}`) : 'not reported', !pb],
    ];
  }
  pcRows.push(['CPU / memory', 'not reported by the PC', true]);
  const ph = LIVE.phone || {};
  const mb = (b) => (b == null ? null : b / 1048576);
  const phRows = [
    ['Site storage', ph.usage != null ? esc(`${fmt(mb(ph.usage), 1)} MB used${ph.quota ? ` of ${fmt(mb(ph.quota) / 1024, 1)} GB allowed` : ''}`) : 'not offered by this browser', ph.usage == null],
    ['Kept when low on space', ph.persisted == null ? 'unknown' : ph.persisted ? 'yes (persistent)' : 'no (the browser may clear it)', ph.persisted == null],
    ['Uploads', ph.uploads == null ? 'unknown' : esc(`${fmt(ph.uploads)} file${ph.uploads === 1 ? '' : 's'}${ph.newest ? `, newest ${agoMs(ph.newest, now)}` : ''}`), ph.uploads == null],
    ['CPU / memory', 'not exposed by browsers', true],
  ];
  const shipJ = doc.jobs.find((j) => j.id === 'ship'), cron = doc.jobs.find((j) => j.id === 'cronos');
  const clRows = [
    ['Runner session', 'nightly learning, data pull, hub keeper, Kalshi paper, weekly learning'],
    ['Routines', 'health watch (hourly), finder loop (5 a day)'],
    ['Last ship commit', shipJ && shipJ.commit && shipJ.commit.c ? esc(when(toMs(shipJ.commit.c), now)) : 'unknown', !(shipJ && shipJ.commit && shipJ.commit.c)],
    ['GitHub Actions', LIVE.cronos ? esc(`CRONOS log ${when(LIVE.cronos.ms, now)}`) : 'no run log on the live site', !LIVE.cronos],
    ['CPU / memory', 'not reported (no public log)', true],
  ];
  void cron;
  $('#cpWorkers').innerHTML = [['pc', pcRows], ['cloud', clRows], ['phone', phRows]].map(([id, rows]) =>
    `<div class="cp-wk"><h3>${glyph(id, 'ok')}${esc(wk(id).title || id)}</h3>${kv(rows)}</div>`).join('');
}
function renderStorage() {
  const s = STATE.doc.storage, P = LIVE.post;
  if (!s) { $('#cpStore').innerHTML = '<div class="dp-empty">The builder could not list the repo files.</div>'; return; }
  const max = Math.max(...s.rows.map((r) => r.mb), 1);
  const rows = s.rows.slice().sort((a, b) => b.mb - a.mb).map((r) => `<li><span class="t">${esc(r.title)}</span><span class="v">${fmt(r.mb, 1)} MB · ${fmt(r.files)} files</span><span class="bar"><i style="width:${Math.max(0.6, (r.mb / max) * 100).toFixed(1)}%"></i></span></li>`).join('');
  const free = P && get(P, 'sh.free');
  $('#cpStore').innerHTML = `<ul class="cp-bars">${rows}</ul>
    <p class="dp-src">Repo total ${fmt(s.total_mb, 1)} MB (${esc(s.how)}). PC free disk: ${typeof free === 'number' ? esc(`${fmt(free, 1)} GB, from its self-heal line`) : 'not reported'}.</p>`;
}

function renderNexus() {
  const b = STATE.bridge, el = $('#cpNexus');
  if (!b) { el.innerHTML = '<div class="dp-empty">bridge.json is missing (tools/dp/bridge_build.py has not run), so the Nexus state cannot be shown.</div>'; return; }
  const now = Date.now(), DAYS14 = 14 * 86400e3;
  const syncMs = b.sync && b.sync.last ? toMs(b.sync.last) : null;
  const resMs = Math.max(0, ...b.results.map((r) => (r.c ? toMs(r.c) : 0)), ...b.receipts.map((r) => (r.c ? toMs(r.c) : 0)));
  const claudeOk = syncMs && now - syncMs <= DAYS14, gptOk = resMs && now - resMs <= DAYS14;
  const conn = claudeOk && gptOk;
  const why = `Claude side: last sync ${syncMs ? when(syncMs, now) : 'never'}. ChatGPT side: last result ${resMs ? when(resMs, now) : 'none on record'}.`
    + (conn ? '' : ' Connected is shown only when both happened in the last 14 days.');
  const waiting = b.assignments.filter((a) => a.state === 'waiting').length;
  const res = b.results.slice().sort((x, y) => String(y.c || '').localeCompare(String(x.c || '')) || x.id.localeCompare(y.id)).slice(0, 5);
  const ex = JSON.stringify(b.format.example, null, 1).replace(/\n\s*/g, ' ');
  el.innerHTML = `
    <p class="cp-nx-state"><span class="dp-dot ${conn ? 'ok' : 'bad'}"></span><b>${conn ? 'Connected' : 'Disconnected'}</b><span class="dp-muted">${conn ? '(verified)' : '(cannot be verified)'}</span></p>
    <p class="cp-nx-why">${esc(why)}</p>
    <div class="cp-counts">
      <div><b>${fmt(b.assignments.length)}</b><span>assignments${waiting ? ` · ${waiting} waiting` : ''}</span></div>
      <div><b>${fmt(b.receipts.length)}</b><span>receipts</span></div>
      <div><b>${fmt(b.results_n)}</b><span>results</span></div>
      <div><b>${b.sync && Array.isArray(b.sync.branches) ? fmt(b.sync.branches.length) : '—'}</b><span>open ChatGPT branches</span></div>
      <div><b>${fmt(b.queue.open)}</b><span>open queue tasks</span></div>
      <div><b>${b.site.library != null ? fmt(b.site.library) : '—'}</b><span>ready jobs</span></div>
    </div>
    <p class="dp-src">Branches as of the last sync (${esc(b.sync.file)}). Receipts = DONE.md / QUESTION.md in handoff/inbox/. Results = handoff/done/.</p>
    ${b.assignments.length ? `<ul class="cp-list cp-res">${b.assignments.map((a) => `<li><b>${esc(a.title)}</b> <span class="dp-badge">${esc(a.to)}</span> <span class="dp-badge ${a.state === 'answered' ? 'ok' : a.state === 'question' ? 'warn' : ''}">${esc(a.state)}</span><div class="d">${esc(a.created)} · ${esc(a.file)}</div></li>`).join('')}</ul>` : ''}
    ${b.rejected.length ? `<p class="dp-src">Rejected inbox items: ${b.rejected.map((r) => esc(`${r.id} (${r.why})`)).join(', ')}</p>` : ''}
    <details class="cp-more"><summary>Latest results (${fmt(b.results_n)})</summary><ul class="cp-list cp-res">${res.map((r) => `<li>${esc(r.title)}<div class="d">${r.c ? esc(when(toMs(r.c), now)) : 'date unknown'} · ${esc(r.file)}</div></li>`).join('')}</ul></details>
    <details class="cp-more" id="cpFmt"><summary>Assignment format (for ORACLE)</summary>
      <p class="cp-what">One file per assignment at <code class="cp-mono">${esc(b.format.path)}</code>, &lt;id&gt; = ${esc(b.format.id_rule)}.</p>
      <pre class="cp-code">${esc(ex).replace(/&quot;(kind|to|title|question|evidence|created)&quot;/g, '<b>&quot;$1&quot;</b>')}</pre>
      <ol class="cp-what">${b.format.flow.map((f) => `<li>${esc(f)}</li>`).join('')}</ol>
      <p class="cp-what">${esc(b.format.rule)}</p></details>
    <a class="cp-link" href="${esc(b.page)}">Open the Bridge page</a>`;
}

function renderList() {
  const now = Date.now();
  $('#cpList').innerHTML = ['pc', 'cloud', 'phone'].map((w) => {
    const js = STATE.doc.jobs.filter((j) => j.worker === w);
    return `<p class="dp-kicker cp-grp">${esc(WORKER_T[w])} · ${js.length}</p><ul class="cp-list">${js.map((j) => {
      const r = evaluate(j, now), n = nextRun(j, now);
      return `<li><button type="button" class="cp-job" data-id="${esc(j.id)}">${glyph(j.worker, r.st)}<span class="dp-grow"><span class="dp-t">${esc(j.title)}</span>`
        + `<span class="dp-s cp-st-${r.st}">${esc(r.line)}</span></span><span class="cp-nx">${n ? esc(n.ms ? inMs(n.ms, now) : n.text) : ''}</span>${icon('chevron')}</button></li>`;
    }).join('')}</ul>`;
  }).join('');
}

// ---- the job sheet ----------------------------------------------------------------------------------------------------------
let SHEET = null;
function sheet() {
  if (SHEET) return SHEET;
  SHEET = document.createElement('aside');
  SHEET.className = 'dp-sheet cp-sheet';
  SHEET.id = 'cpSheet';
  SHEET.setAttribute('role', 'dialog');
  SHEET.setAttribute('aria-modal', 'false');
  SHEET.setAttribute('aria-labelledby', 'cpSheetT');
  SHEET.hidden = true;
  document.body.append(SHEET);
  SHEET.addEventListener('click', (e) => {
    const t = e.target.closest('[data-go]');
    if (t) { e.preventDefault(); openJob(t.dataset.go); }
    if (e.target.closest('.cp-x')) closeJob();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && STATE.sel) closeJob(); });
  return SHEET;
}
function openJob(id) {
  const j = STATE.doc.jobs.find((x) => x.id === id);
  if (!j) return;
  STATE.sel = id;
  markSel(id);
  const el = sheet(), now = Date.now(), r = evaluate(j, now), n = nextRun(j, now);
  const errs = errorsOf(j), finds = findingsOf(j);
  const ins = STATE.doc.edges.filter((e) => e[1] === id), outs = STATE.doc.edges.filter((e) => e[0] === id);
  const byId = (x) => STATE.doc.jobs.find((q) => q.id === x) || { title: x, worker: 'cloud' };
  const chip = (x, w) => `<a class="dp-chip" href="#job=${esc(x)}" data-go="${esc(x)}">${glyph(byId(x).worker, evaluate(byId(x), now).st)}${esc(byId(x).title)}<span class="dp-muted">· ${esc(w)}</span></a>`;
  const facts = [['Worker', esc(`${WORKER_T[j.worker]} · ${j.via || ''}`)], ['Schedule', esc(j.sched.text)], ['Next run', n ? esc(n.ms ? `${n.text} (${inMs(n.ms, now)})` : n.text) : '—'],
    ['Last evidence', r.ms ? esc(when(r.ms, now)) : 'none', !r.ms], ['Evidence from', esc(r.src || '—'), !r.src]];
  if (j.dur_s != null) facts.push(['Duration', esc(`${fmt(j.dur_s, 1)} s${j.dur_note ? ` (${j.dur_note})` : ''}`)]);
  else facts.push(['Duration', 'not logged', true]);
  if (j.queue) facts.push(['Queue', esc(`${j.queue.n} ${j.queue.what}`)]);
  for (const [k, v] of j.facts || []) facts.push([k, esc(v)]);
  const outsH = (j.outputs || []).map((o) => `<li><code>${esc(o.p)}</code>${o.pub ? ` · <a href="${esc(o.pub)}">open</a>` : ''}<span class="m">${o.exists === false ? 'not in the repo' : [o.at ? `stamp “${o.k}” ${isDay(o.at) ? dayLabel(o.at) : when(toMs(o.at), now)}` : 'no stamp inside', o.c ? `last commit ${when(toMs(o.c), now)}` : 'commit date unknown', o.kb != null ? `${fmt(o.kb, 1)} KB` : ''].filter(Boolean).map(esc).join(' · ')}</span></li>`).join('');
  const subs = (j.subs || []).map((b) => `<li><code>${esc(b.tool)}</code> → ${b.pub ? `<a href="${esc(b.pub)}">${esc(b.out.split('/').pop())}</a>` : esc(b.out)}<span class="m">${esc([b.self ? 'this page’s own data' : b.at ? `stamp “${b.k}” ${isDay(b.at) ? dayLabel(b.at) : when(toMs(b.at), now)}` : b.exists === false ? 'not built yet' : 'no stamp inside', b.c ? `last commit ${when(toMs(b.c), now)}` : '', b.kb != null ? `${fmt(b.kb, 1)} KB` : '', b.in_ship ? '' : 'not in ship yet'].filter(Boolean).join(' · '))}</span></li>`).join('');
  const tasks = (j.tasks || []).map((t) => `<li><b>${esc(t.name)}</b> <span class="dp-badge">${esc(t.every)}</span><span class="m">${esc(t.what || t.workflow)}</span></li>`).join('');
  const qItems = j.queue && j.queue.items ? j.queue.items.map((q) => `<li>${esc(q)}</li>`).join('') : '';
  el.innerHTML = `
    <div class="cp-sheet-h">${glyph(j.worker, r.st)}<div class="dp-grow"><h2 id="cpSheetT">${esc(j.title)}</h2><p>${esc(WORKER_T[j.worker])} · ${esc(j.via || '')}</p></div>
      <button type="button" class="cp-x" aria-label="Close">${icon('close')}</button></div>
    <div class="cp-state"><b class="cp-st-${r.st}"><span class="dp-dot ${r.st === 'ok' || r.st === 'run' ? 'ok' : r.st === 'late' ? 'warn' : r.st === 'err' ? 'bad' : ''}"></span>${esc(r.line.startsWith(ST_WORD[r.st]) ? r.line : `${ST_WORD[r.st]} · ${r.line}`)}</b>${r.sub ? `<p>${esc(r.sub)}</p>` : ''}</div>
    <p class="cp-what">${esc(j.what)}</p>
    ${kv(facts)}
    ${errs.length ? `<h3 class="dp-h cp-sec">Problems</h3><ul class="cp-errs">${errs.map((e) => `<li><span class="dp-dot ${e.lvl === 'bad' ? 'bad' : 'warn'}"></span><span>${esc(e.text)}</span></li>`).join('')}</ul>` : ''}
    ${finds.length ? `<h3 class="dp-h cp-sec">What it reported</h3><ul class="cp-errs">${finds.map((e) => `<li><span class="dp-dot ${e.lvl === 'bad' ? 'bad' : 'warn'}"></span><span>${esc(e.text)}</span></li>`).join('')}</ul>` : ''}
    ${j.note ? `<p class="dp-src">${esc(j.note)}</p>` : ''}
    ${outsH ? `<h3 class="dp-h cp-sec">Outputs (its log)</h3><ul class="cp-list cp-outs">${outsH}</ul>` : ''}
    ${subs ? `<h3 class="dp-h cp-sec">Builders (${(j.subs || []).length})</h3><ul class="cp-list cp-outs">${subs}</ul>` : ''}
    ${tasks ? `<h3 class="dp-h cp-sec">Tasks (${(j.tasks || []).length})</h3><ul class="cp-list cp-outs">${tasks}</ul>` : ''}
    ${qItems ? `<h3 class="dp-h cp-sec">Queue</h3><ul class="cp-list cp-outs">${qItems}</ul>` : ''}
    ${ins.length ? `<h3 class="dp-h cp-sec">Inputs from</h3><div class="cp-chips">${ins.map((e) => chip(e[0], e[2])).join('')}</div>` : ''}
    ${outs.length ? `<h3 class="dp-h cp-sec">Feeds into</h3><div class="cp-chips">${outs.map((e) => chip(e[1], e[2])).join('')}</div>` : ''}
    ${j.page || j.log || j.panel ? `<div class="cp-chips cp-sec">${j.page ? `<a class="dp-btn" href="${esc(j.page)}">Open its page</a>` : ''}${j.log ? `<a class="dp-btn" href="${esc(j.log)}">Public log</a>` : ''}${j.panel ? `<a class="dp-btn" href="#cpNexusP" data-panel="1">Nexus panel</a>` : ''}</div>` : ''}
    <p class="dp-src">Code: <code>${esc(j.code)}</code> · Schedule source: ${esc(j.sched.doc || '—')}</p>`;
  const pn = el.querySelector('[data-panel]');
  if (pn) pn.addEventListener('click', (e) => { e.preventDefault(); closeJob(); document.getElementById('cpNexusP').scrollIntoView({ behavior: motion.get() === 'full' ? 'smooth' : 'auto' }); });
  el.hidden = false;
  el.scrollTop = 0;
  requestAnimationFrame(() => el.classList.add('open'));
  try { history.replaceState(null, '', `#job=${id}`); } catch (e) { /* file: */ }
  el.querySelector('.cp-x').focus({ preventScroll: true });
}
function closeJob() {
  STATE.sel = null;
  markSel(null);
  if (SHEET) { SHEET.classList.remove('open'); setTimeout(() => { if (!STATE.sel) SHEET.hidden = true; }, motion.get() === 'static' ? 0 : 480); }
  try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* file: */ }
}

// ---- page -------------------------------------------------------------------------------------------------------------------
const $ = (s) => main.querySelector(s);
function renderAll() {
  renderSummary();
  drawMap($('#cpMapW'));
  renderUpNext();
  renderWorkers();
  renderStorage();
  renderList();
}

async function refreshLive(first) {
  const before = LIVE.postAt;
  await Promise.all([readPost(), readSite(), readPhone()]);
  renderAll();
  if (STATE.sel) openJob(STATE.sel);
  const seen = +store.get(SEEN_KEY) || 0;
  if (LIVE.postAt && LIVE.postAt > Math.max(seen, before)) {
    store.set(SEEN_KEY, String(LIVE.postAt));
    if (!first || seen) pulse(['bot', 'report']);       // a post this phone had not seen: the one real event this page animates
  }
}

async function start() {
  const [doc, bridge] = await Promise.all([load('compute'), load('bridge')]);
  STATE.doc = doc;
  STATE.bridge = bridge;
  if (!doc || !Array.isArray(doc.jobs)) {
    main.insertAdjacentHTML('beforeend', '<div class="dp-empty">compute.json is missing or broken: run <code>python tools/dp/compute_build.py</code>. Nothing is shown rather than a guess.</div>');
    STATE.ready = true;
    return;
  }
  main.insertAdjacentHTML('beforeend', `
    <div class="cp-sum" id="cpSum" aria-label="Job states"></div>
    <p class="cp-asof" id="cpAsof"></p>
    <div class="cp-grid">
      <section class="dp-panel cp-map" aria-labelledby="cpMapH">
        <div class="cp-map-h"><h2 id="cpMapH">${icon('compute')}Processing graph</h2></div>
        <div class="cp-legend" aria-hidden="true">
          <span>${glyph('pc', 'ok')}PC</span><span>${glyph('cloud', 'ok')}Cloud</span><span>${glyph('phone', 'ok')}Phone</span>
          <span><i class="dp-dot" style="background:var(--dp-ice)"></i>on time</span><span><i class="dp-dot warn"></i>late</span><span><i class="dp-dot bad"></i>problem</span><span><i class="dp-dot" style="background:none;border:1px dashed #5d6773"></i>no record</span>
        </div>
        <div id="cpMapW"></div>
        <div class="cp-map-foot"><p class="dp-src">Tap a job for its state, schedule, outputs and links. Lines = what flows between jobs; the dashed line is the update going back to the PC.</p></div>
      </section>
      <div class="cp-side">
        <section class="dp-panel" aria-labelledby="cpNextH"><h2 id="cpNextH">Up next</h2><ul class="cp-list cp-next" id="cpNext"></ul><p class="dp-src">From each job's written schedule, in New York time.</p></section>
        <section class="dp-panel" aria-labelledby="cpWkH"><h2 id="cpWkH">Workers</h2><div id="cpWorkers"></div></section>
        <section class="dp-panel" aria-labelledby="cpStH"><h2 id="cpStH">Storage</h2><div id="cpStore"></div></section>
      </div>
    </div>
    <section class="dp-panel" id="cpNexusP" aria-labelledby="cpNxH" style="margin-top:var(--dp-gap)"><h2 id="cpNxH">${icon('streams')}Nexus · ChatGPT and Claude</h2><div id="cpNexus"></div></section>
    <section class="dp-panel" aria-labelledby="cpAllH"><h2 id="cpAllH">All jobs</h2><div id="cpList"></div></section>
    ${sourceLine((doc.src || []).slice(0, 6).concat(['…', 'the PC status post (live)']), doc.asof)}`);
  main.addEventListener('click', (e) => { const b = e.target.closest('.cp-job'); if (b) openJob(b.dataset.id); });
  renderNexus();
  renderAll();
  let rt = 0;
  addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (G.W !== Math.round($('#cpMapW').clientWidth)) drawMap($('#cpMapW')); }, 150); });
  const m = /[#&]job=([a-z0-9-]+)/.exec(location.hash) || /[?&]job=([a-z0-9-]+)/.exec(location.search);
  if (m) openJob(m[1]);
  STATE.ready = true;
  await refreshLive(true);
  STATE.live = true;
  let iv = 0, tick = 0;
  whileVisible(() => { iv = setInterval(() => refreshLive(false), 5 * 60e3); tick = setInterval(() => { renderSummary(); renderList(); renderUpNext(); }, 60e3); },
    () => { clearInterval(iv); clearInterval(tick); });
  motion.on(() => drawMap($('#cpMapW')));
}

// test / tool hook (read only)
window.COMPUTE = {
  ready: () => STATE.ready, live: () => !!STATE.live, doc: () => STATE.doc, counts: () => (STATE.doc ? counts() : null),
  state: (id) => { const j = STATE.doc && STATE.doc.jobs.find((x) => x.id === id); return j ? evaluate(j) : null; },
  open: (id) => openJob(id), close: () => closeJob(), pulses: () => STATE.pulses || 0,
  nodes: () => (G.svg ? [...G.svg.querySelectorAll('.n')].map((n) => n.dataset.id) : []),
};
start();
