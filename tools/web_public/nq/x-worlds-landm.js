// DASH v7 lane "worlds" (2026-12-03): THE NQ LANDSCAPE feeder. The ridges of the page background (x-gl ambient, setLand) are the
// real last-session NQ price path: the PC's "le-bars" post (the chart lane's feed: window.NQCHART.S.post + its 'nq-bars' event when the
// page has it, else nqbars.feedUrls -> ntfy). The glowing rivers = each bar's volume when the PC sends it (post.vol); none = no rivers.
// The horizon arc = the CME session clock (18:00 ET -> 17:00 ET). No live post = the last NQ futures session on file
// (worlds_bars.json from tools/worlds_bars.py, labelled with its date); neither = no ridges (never fake).
// API (ES module, also window.NQX.worlds.land): start({ base?, demo? }) -> state(); stop(); state() -> { n, from, to, last, act, clock, why }.
// Read only: sends nothing, stores nothing. Auto-starts on import unless <html data-nqw-land="0">.
import * as B from './nqbars.js?v=b2';

const NS = (window.NQX = window.NQX || {});
const POLL_MS = 120000, SESSION_MIN = 23 * 60;
const num = B.num;
const st = { file: null, fileTried: 0, on: false, demo: false, base: null, post: null, why: 'wait', bars: [], timer: 0, clockT: 0, feed: undefined, last: null, act: null, sent: '' };

/** minutes since the session open (18:00 ET) for epoch t; null on the weekend break (Fri 17:00 -> Sun 18:00) and the daily 17:00-18:00 halt */
export function sessionMin(t) {
  const p = B.et(t); if (!p) return null;
  const m = +p.hm.slice(0, 2) * 60 + +p.hm.slice(3), wd = p.wd;
  if (m >= 17 * 60 && m < 18 * 60) return null;
  if (wd === 6 || (wd === 5 && m >= 17 * 60) || (wd === 0 && m < 18 * 60)) return null;
  return m >= 18 * 60 ? m - 18 * 60 : m + 6 * 60;
}
/** the session clock 0..1 now, or null when the market is shut */
export function clockOf(t) { const m = sessionMin(t); return m === null ? null : Math.max(0, Math.min(1, m / SESSION_MIN)); }

/** the last session's bars out of a post: bars from the newest bar's session open (18:00 ET before it) to it.
 *  -> { path: [close per bar], vol: [volume per bar] | null, act: 'volume' | null, n, from, to, last } | null */
export function landOf(post) {
  let raw; try { raw = B.unpack(post); } catch (_) { raw = []; }
  if (!raw.length) return null;
  const tf = num(post.tf) || B.TF, lastT = raw[raw.length - 1][0], lm = sessionMin(lastT);
  const open = lm === null ? lastT - 6.5 * 3600 : lastT - lm * 60;          // the halt / weekend edge: the last 6.5 hours
  const vol = Array.isArray(post.vol) && post.vol.length === raw.length ? post.vol : null;
  const idx = []; for (let i = 0; i < raw.length; i += 1) if (raw[i][0] >= open) idx.push(i);
  if (idx.length < 2) return null;
  const t0 = raw[idx[0]][0], path = idx.map((i) => raw[i][4]);   // the bars in order (a gap in the feed is not drawn as a cliff)
  const act = vol ? idx.map((i) => Math.max(0, num(vol[i]) || 0)) : null;   // no volume from the PC = no rivers (never a stand-in)
  return { path, vol: act, act: vol ? 'volume' : null, n: idx.length, from: t0, to: lastT, last: raw[raw.length - 1][4] };
}

/** the fallback file (tools/worlds_bars.py: the last NQ futures session from data/NQ_5m.csv, with volume) -> the same shape as landOf */
export function landOfFile(d) {
  if (!d || !Array.isArray(d.bars) || d.bars.length < 2) return null;
  const B0 = d.bars.filter((b) => Array.isArray(b) && b.length >= 5 && num(b[4]) !== null), vol = Array.isArray(d.vol) && d.vol.length === d.bars.length ? d.vol : null;
  if (B0.length < 2) return null;
  return { path: B0.map((b) => +b[4]), vol: vol ? vol.map((x) => Math.max(0, num(x) || 0)) : null, act: vol ? 'volume' : null, n: B0.length,
    from: B0[0][0], to: B0[B0.length - 1][0], last: +B0[B0.length - 1][4], file: String(d.session || '') };
}
async function loadFile() {
  if (st.file || Date.now() - st.fileTried < 600000) return;
  st.fileTried = Date.now();
  const t = await getText(new URL('./worlds_bars.json?v=1', import.meta.url).href, 6000, 'no-cache');
  try { st.file = t ? JSON.parse(t) : null; } catch (_) { st.file = null; }
}
function gl() { return NS.gl && NS.gl.ambient && typeof NS.gl.ambient.setLand === 'function' ? NS.gl.ambient : null; }
function push() {
  const A = gl(); if (!A) return;
  const now = Date.now() / 1000, L = (st.post ? landOf(st.post) : null) || (st.file ? landOfFile(st.file) : null), c = clockOf(now);
  st.src = !L ? null : L.file !== undefined ? 'file' : st.demo ? 'demo' : 'live'; st.session = L && L.file ? L.file : null;
  st.last = L ? { px: L.last, t: L.to } : null; st.act = L ? L.act : null; st.n = L ? L.n : 0; st.from = L ? L.from : null; st.to = L ? L.to : null;
  const key = L ? `${L.from}:${L.to}:${L.n}` : 'none';
  if (key !== st.sent) { st.sent = key; if (L) A.setLand({ path: L.path, vol: L.vol, clock: c }); else A.clearLand(); }
  if (L && typeof A.setClock === 'function') A.setClock(c);
  try { window.dispatchEvent(new CustomEvent('nqw-land', { detail: state() })); } catch (_) { /* old browsers */ }
}

async function getText(url, ms, cache) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), ms) : 0;
  try { const r = await fetch(url, { cache, ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.text() : null; } catch (_) { return null; } finally { clearTimeout(tm); }
}
async function poll() {
  if (!st.on || document.hidden) return;
  if (st.demo && !NS.chartDemo) await new Promise((res) => { const s = document.createElement('script'); s.src = new URL('./x-chart-demo.js?v=1', import.meta.url).href; s.onload = s.onerror = () => res(); document.head.appendChild(s); });
  if (st.demo) { const D = NS.chartDemo; st.post = D && D.post ? D.post(Date.now() / 1000) : null; st.why = st.post ? '' : 'demo'; push(); return; }
  const page = window.NQCHART && window.NQCHART.S ? window.NQCHART : null;
  if (page && (page.S.post || page.S.why)) { st.post = page.S.post || null; st.why = page.S.why || ''; if (!st.post) await loadFile(); push(); return; }
  if (st.feed === undefined) { const t = await getText(new URL('../status_feed.json', st.base).href, 6000, 'no-cache'); try { st.feed = t ? JSON.parse(t) : null; } catch (_) { st.feed = null; } }
  const urls = B.feedUrls(st.feed); let got = null, reached = false;
  for (const u of urls) { const t = await getText(u, 7000, 'no-store'); if (t == null) continue; reached = true; try { got = await B.parseVerified(t, st.feed); } catch (_) { got = null; } if (got) break; }
  if (got || !st.post) { st.post = got; st.why = got ? '' : !urls.length ? 'nofeed' : reached ? 'none' : 'offline'; }
  if (!st.post) await loadFile();
  push();
}
const onBars = () => poll();
const onVis = () => { if (!document.hidden) poll(); };
const onGl = () => { st.sent = ''; push(); };

export function start(ctx) {
  const C = ctx && typeof ctx === 'object' ? ctx : {};
  st.demo = !!C.demo; st.base = new URL(C.base || './', C.base ? location.href : import.meta.url).href;
  if (st.on) { poll(); return state(); }
  st.on = true;
  loadFile().then(() => { if (st.on && !st.post && !st.demo) push(); });   // the ridges come up at once from the file; the live post replaces it
  window.addEventListener('nq-bars', onBars); document.addEventListener('visibilitychange', onVis);
  window.addEventListener('nqx-gl-ready', onGl); window.addEventListener('nqx-gl-live', onGl);
  st.timer = setInterval(poll, POLL_MS);
  st.clockT = setInterval(() => { const A = gl(); if (A && A.land && A.setClock) A.setClock(clockOf(Date.now() / 1000)); }, 60000);
  poll();
  return state();
}
export function stop() {
  st.on = false; clearInterval(st.timer); clearInterval(st.clockT);
  window.removeEventListener('nq-bars', onBars); document.removeEventListener('visibilitychange', onVis);
  window.removeEventListener('nqx-gl-ready', onGl); window.removeEventListener('nqx-gl-live', onGl);
  const A = gl(); if (A) A.clearLand(); st.sent = '';
}
/** what the landscape shows right now (for labels): { on, demo, n, from, to, last: {px, t} | null, act, clock, why } */
export function state() {
  return { on: st.on, demo: st.demo, n: st.n || 0, from: st.from || null, to: st.to || null, last: st.last, act: st.act, src: st.src || null, session: st.session || null, clock: clockOf(Date.now() / 1000), why: st.why };
}

NS.worlds = NS.worlds || {};
NS.worlds.land = { start, stop, state, landOf, landOfFile, clockOf, sessionMin };
if (document.documentElement.getAttribute('data-nqw-land') !== '0' && !NS.worlds.landManual) {
  const go = () => { if (!st.on) start(document.documentElement.getAttribute('data-nqw-demo') === '1' ? { demo: true } : {}); };
  if (document.readyState === 'complete') setTimeout(go, 0); else window.addEventListener('load', go, { once: true });
}
