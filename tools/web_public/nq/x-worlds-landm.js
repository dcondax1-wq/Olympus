// DASH v7 lane "worlds" (2026-12-03): THE NQ LANDSCAPE feeder. gl's world ridge (NQX.gl.ambient.setPrices) gets the
// real last-session NQ price path: the PC's "le-bars" post (the chart lane's feed: window.NQCHART.S.post + its 'nq-bars' event when the
// page has it, else nqbars.feedUrls -> ntfy). The glowing rivers = each bar's volume when the PC sends it (post.vol); none = no rivers.
// The horizon arc (session clock) is gl's. No live post = the last NQ futures session on file
// (worlds_bars.json from tools/worlds_bars.py, labelled with its date); neither = no ridges (never fake).
// API (ES module, also window.NQX.worlds.land): start({ base?, demo? }) -> state(); stop(); state() -> { n, from, to, last, act, clock, why }.
// Read only: sends nothing, stores nothing. Auto-starts on import unless <html data-nqw-land="0">.
import * as B from './nqbars.js?v=b4';

const NS = (window.NQX = window.NQX || {});
const POLL_MS = 120000, SESSION_MIN = 23 * 60;
const num = B.num;
const st = { file: null, fileTried: 0, on: false, demo: false, base: null, post: null, why: 'wait', bars: [], timer: 0, feed: undefined, last: null, act: null, sent: '' };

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
  let idx = []; for (let i = 0; i < raw.length; i += 1) if (raw[i][0] >= open) idx.push(i);
  if (idx.length < 36) { idx = []; for (let i = Math.max(0, raw.length - 276); i < raw.length; i += 1) idx.push(i); }   // just after 18:00 ET: the last ~23 h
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
  const t = await getText(new URL('./worlds_bars.json?v=2', import.meta.url).href, 6000, 'no-cache');
  try { st.file = t ? JSON.parse(t) : null; } catch (_) { st.file = null; }
}
// gl v7 (dash7-gl API.md): gl owns the world (camera, sky, fog, the horizon session clock, the price ridge). This lane feeds the ridge
// (ambient.setPrices = the session's closes) and adds the volume RIVER through NQX.gl.world.add: a stream of light just in front of the
// ridge, one bead per bar at the same x as its price, size + brightness = that bar's volume. No volume = no river.
const TER = { width: 150, ridgeZ: -16, riverZ: -11.2, riverY: 0.2 };   // fallback y when gl has no height(): low on the front ground
const RIVER_AT = /^(command|worlds)$/;   // gl r1: the river shows on these stations only (it read through see-through panels elsewhere)
function amb() { return NS.gl && NS.gl.ambient && typeof NS.gl.ambient.setPrices === 'function' ? NS.gl.ambient : null; }
function worldApi() { return NS.gl && NS.gl.world && typeof NS.gl.world.add === 'function' ? NS.gl.world : null; }
const RIV = { handle: null, data: null, set: null };
function river(vol) {
  RIV.data = vol;
  if (RIV.set) { RIV.set(vol); return; }
  const W = worldApi(); if (!W || RIV.handle || !vol) return;
  RIV.handle = W.add((c) => {
    const T = c.THREE, N = 400;
    const pos = new Float32Array(N * 3), av = new Float32Array(N), geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(pos, 3)); geo.setAttribute('aV', new T.BufferAttribute(av, 1));
    const mat = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { uT: { value: 0 }, uPx: { value: Math.min(2, window.devicePixelRatio || 1) }, uMint: { value: c.h.color('mint') }, uGold: { value: c.h.color('gold') } },
      vertexShader: 'attribute float aV; uniform float uT; uniform float uPx; varying float vV; varying float vF;'
        + 'void main(){ vV = aV; vF = 0.6 + 0.4 * sin(uT * 2.2 - position.x * 0.35); vec4 mv = modelViewMatrix * vec4(position, 1.0);'
        + ' gl_PointSize = (1.5 + 7.0 * aV) * uPx * (30.0 / max(1.0, -mv.z)); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 uMint; uniform vec3 uGold; varying float vV; varying float vF;'
        + 'void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q); if (d > 0.5) discard; float a = smoothstep(0.5, 0.0, d);'
        + ' gl_FragColor = vec4(mix(uMint, uGold, vV * vV) * a * (0.15 + 0.4 * vV) * vF, a * 0.35); }' });
    const pts = new T.Points(geo, mat); pts.frustumCulled = false; c.scene.add(pts);
    pts.visible = !c.station || RIVER_AT.test(String(c.station));
    const set = (v) => {
      if (!v || !v.length) { geo.setDrawRange(0, 0); c.invalidate(); return; }
      let vm = 0; for (const x of v) if (x > vm) vm = x;
      const n = Math.min(N, v.length);
      for (let k = 0; k < n; k += 1) {
        const f = n === 1 ? 0.5 : k / (n - 1), src = v[Math.round(f * (v.length - 1))];
        const x = (f - 0.5) * TER.width, z = TER.riverZ + Math.sin(f * 19.0) * 0.9, W2 = worldApi();
        const gy = W2 && typeof W2.height === 'function' ? W2.height(x, z) : null;   // gl faaf2557: the ground under the bead
        pos[k * 3] = x; pos[k * 3 + 1] = gy === null || !Number.isFinite(gy) ? TER.riverY : gy + 0.15; pos[k * 3 + 2] = z;
        av[k] = vm ? Math.sqrt(src / vm) : 0;
      }
      geo.attributes.position.needsUpdate = true; geo.attributes.aV.needsUpdate = true; geo.setDrawRange(0, n); c.invalidate();
    };
    RIV.set = set; set(RIV.data);
    return { update(dt, t) { mat.uniforms.uT.value = t; }, station(name) { pts.visible = RIVER_AT.test(String(name)); c.invalidate(); }, prices() { set(RIV.data); }, dispose() { RIV.set = null; } };   // the ground moves with the ridge
  });
}
function push() {
  const A = amb();
  const L = (st.post ? landOf(st.post) : null) || (st.file ? landOfFile(st.file) : null);
  st.src = !L ? null : L.file !== undefined ? 'file' : st.demo ? 'demo' : 'live'; st.session = L && L.file ? L.file : null;
  st.last = L ? { px: L.last, t: L.to } : null; st.act = L ? L.act : null; st.n = L ? L.n : 0; st.from = L ? L.from : null; st.to = L ? L.to : null;
  const key = L ? `${L.from}:${L.to}:${L.n}` : 'none';
  if (A && key !== st.sent) {
    st.sent = key;
    if (L) A.setPrices(L.path); else if (st.fed) A.clearPrice();
    st.fed = !!L;
    river(L ? L.vol : null);
  }
  try { window.dispatchEvent(new CustomEvent('nqw-land', { detail: state() })); } catch (_) { /* old browsers */ }
}

async function getText(url, ms, cache) {
  const ac = typeof AbortController === 'function' ? new AbortController() : null, tm = ac ? setTimeout(() => ac.abort(), ms) : 0;
  try { const r = await fetch(url, { cache, ...(ac ? { signal: ac.signal } : {}) }); return r.ok ? await r.text() : null; } catch (_) { return null; } finally { clearTimeout(tm); }
}
/** after the page loaded pc_feed.js: read the PC's price now (the poll's first try may have come before it) */
export async function refreshPrice() { await pcPrice(); if (st.pc) { try { window.dispatchEvent(new CustomEvent('nqw-land', { detail: state() })); } catch (_) { /* old browsers */ } } }
/** the PC's own price (QA v8: the header reads the live post first): pc_feed's lite post, price + its time; never in demo */
async function pcPrice() {
  const F = window.PC_FEED; if (st.demo || !F || typeof F.fetchLatest !== 'function') return;
  let lite = null;
  try { lite = await Promise.race([F.fetchLatest({ feedUrl: new URL('../status_feed.json', st.base).href }), new Promise((r) => setTimeout(() => r(null), 12000))]); } catch (_) { lite = null; }
  if (!lite || typeof lite !== 'object') return;
  const px = num(lite.price), t = num(lite.price_t) || num(lite.t) || num(lite.data_t) || (lite.reporter && num(lite.reporter.t));
  if (px && px > 0 && t) st.pc = { px, t };
}
async function poll() {
  if (!st.on || document.hidden) return;
  pcPrice().then(() => { if (st.pc) { try { window.dispatchEvent(new CustomEvent('nqw-land', { detail: state() })); } catch (_) { /* old browsers */ } } });
  if (st.demo && !NS.chartDemo) await new Promise((res) => { const s = document.createElement('script'); s.src = new URL('./x-chart-demo.js?v=2', import.meta.url).href; s.onload = s.onerror = () => res(); document.head.appendChild(s); });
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
  poll();
  return state();
}
export function stop() {
  st.on = false; clearInterval(st.timer);
  window.removeEventListener('nq-bars', onBars); document.removeEventListener('visibilitychange', onVis);
  window.removeEventListener('nqx-gl-ready', onGl); window.removeEventListener('nqx-gl-live', onGl);
  const A = amb(); if (A && st.fed) A.clearPrice(); st.fed = false; st.sent = '';
  if (RIV.handle) { RIV.handle.remove(); RIV.handle = null; RIV.set = null; }
}
/** NQ CITY data (DASH v8, worlds lane): the session's bars, the liquidity levels (taken = traded through after they formed) and
 *  our trades, from the SAME source as the ridge: the live post, else the futures file (no trades in the file), else the demo post.
 *  -> { bars: [[t, o, h, l, c]], levels: [{ k, label, price, side, taken, at }], trades: [{ k, side, e, sl, tp, t, x, xt, usd, open }], src, session, demo, t } | null */
const CITY_HIDE = /blitz|acctc|acctrb/i;
export function city() {
  const live = st.post, file = !live ? st.file : null;
  let raw = [];
  if (live) { try { raw = B.unpack(live); } catch (_) { raw = []; } } else if (file && Array.isArray(file.bars)) raw = file.bars.filter((b) => Array.isArray(b) && b.length >= 5);
  if (raw.length < 2) return null;
  const lastT = raw[raw.length - 1][0], lm = sessionMin(lastT), open = lm === null ? lastT - 6.5 * 3600 : lastT - lm * 60;
  let bars = raw.filter((b) => b[0] >= open);
  if (bars.length < 36) bars = raw.slice(-Math.min(raw.length, 276));   // a session just opened (18:00 ET): keep the one before in view
  const L = [];
  if (live) {   // the PC's own levels (prior day / Globex) + the sessions' highs and lows (nqbars.levels)
    let lv = { levels: [] }; try { lv = B.levels(raw, live, num(live.tick) || 0.25); } catch (_) { /* none */ }
    for (const x of lv.levels) L.push({ k: x.k, label: x.label, price: x.price, side: x.side, from: raw[Math.min(raw.length - 1, x.i0 || 0)][0] });
  } else if (file && file.lv) {
    if (num(file.lv.pdh) !== null) L.push({ k: 'pdh', label: 'PD high', price: +file.lv.pdh, side: 1, from: bars[0][0] });
    if (num(file.lv.pdl) !== null) L.push({ k: 'pdl', label: 'PD low', price: +file.lv.pdl, side: -1, from: bars[0][0] });
  }
  const M = [];   // one lake per price: "PD high / New York high" share the water
  for (const x of L) { const m = M.find((y) => Math.abs(y.price - x.price) < 0.01 && y.side === x.side); if (m) { m.label += ` / ${x.label}`; m.from = Math.min(m.from, x.from); } else M.push({ ...x }); }
  const levels = M.map((x) => {   // taken = a bar after it formed traded through it (the pool is drained)
    const hit = bars.find((b) => b[0] >= x.from && (x.side > 0 ? b[2] >= x.price : b[3] <= x.price));
    return { ...x, taken: !!hit, at: hit ? hit[0] : null };
  });
  const trades = [];
  if (live) {
    for (const [rows, isOpen] of [[live.open, true], [live.closed, false]]) for (const r of Array.isArray(rows) ? rows : []) {
      if (!r || CITY_HIDE.test(String(r.k || '')) || num(r.e) === null || num(r.t) === null || r.t < bars[0][0]) continue;
      trades.push({ k: String(r.k), side: num(r.s) === -1 ? -1 : 1, e: +r.e, sl: num(r.sl), tp: num(r.tp), t: +r.t, x: num(r.x), xt: num(r.xt), usd: num(r.usd), open: isOpen });
    }
  }
  return { bars, levels, trades, src: live ? (st.demo ? 'demo' : 'live') : 'file', session: file ? String(file.session || '') : null, demo: st.demo, t: lastT };
}

/** what the landscape shows right now (for labels): { on, demo, n, from, to, last: {px, t} | null, act, clock, why } */
export function state() {
  // the header price: the PC's own post when it is newer than the last bar, else the last bar (live post / file) with its time
  const pc = st.pc && (!st.last || st.pc.t >= st.last.t) ? { px: st.pc.px, t: st.pc.t, src: 'pc' } : st.last ? { ...st.last, src: st.src || 'bars' } : null;
  return { on: st.on, demo: st.demo, n: st.n || 0, from: st.from || null, to: st.to || null, last: pc, act: st.act, src: st.src || null, river: !!RIV.handle, session: st.session || null, clock: clockOf(Date.now() / 1000), why: st.why };
}

NS.worlds = NS.worlds || {};
NS.worlds.land = { start, stop, state, landOf, landOfFile, clockOf, sessionMin, city, refreshPrice };
if (document.documentElement.getAttribute('data-nqw-land') !== '0' && !NS.worlds.landManual) {
  const go = () => { if (!st.on) start(document.documentElement.getAttribute('data-nqw-demo') === '1' ? { demo: true } : {}); };
  if (document.readyState === 'complete') setTimeout(go, 0); else window.addEventListener('load', go, { once: true });
}
