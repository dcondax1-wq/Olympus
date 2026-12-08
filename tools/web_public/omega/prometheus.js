// PROMETHEUS (omega/prometheus.html, 2026-12-08, BRAIN screens): the central intelligence brain. ES module, GET only.
// Ten regions, each wired to a real part of the system (omega/cortex.js brainRegions); a region lights only when its own file has a
// fresh time stamp, and a pathway carries light only while its source region is fresh. The 3D (prometheus-gl.js, three.js r160) loads
// after the first paint, only in Immersive with WebGL; without it (or on a lost context) the painted brain + tappable lights + the list.
import { boot, getJSON, fresh, sheet, esc, mode } from './kit.js';
import { loadPc, loadHub, loadAtomic, brainRegions, PATHS, isLit, ageText, etStamp } from './cortex.js?v=1';

const ORDER = ['prefrontal', 'visual', 'hippo', 'temporal', 'amygdala', 'assoc', 'cerebellum', 'research', 'valid', 'memory'];
const NAMES = { prefrontal: ['Prefrontal Cortex', 'Decisions'], visual: ['Visual Cortex', 'Market perception'], hippo: ['Hippocampus', 'Market memory'],
  temporal: ['Temporal Lobe', 'Session & time'], amygdala: ['Amygdala', 'Risk & anomalies'], assoc: ['Association Cortex', 'Cross-market'],
  cerebellum: ['Cerebellum', 'Execution quality'], research: ['Research Cortex', 'Ideas being studied'], valid: ['Validation Cortex', 'Testing ideas'], memory: ['Memory Network', 'What is known'] };
// where each region sits in the brain (front = -x, top = +y, toward the viewer = +z): roughly where its namesake is
const POS = { prefrontal: [-1.0, 0.3, 0.4], research: [-0.52, 0.74, 0.3], valid: [0.1, 0.86, 0.24], assoc: [0.66, 0.6, 0.32], visual: [1.18, 0.2, 0.3],
  cerebellum: [0.88, -0.5, 0.44], temporal: [-0.2, -0.42, 0.7], hippo: [0.28, -0.14, 0.38], amygdala: [-0.38, -0.2, 0.44], memory: [0.08, 0.3, 0.04] };
const SRC_SHORT = { visual: 'PC post', hippo: 'data_health', prefrontal: 'PC post', cerebellum: 'PC post · fq', temporal: 'clock', amygdala: 'PC + updates', assoc: 'PC · map', research: 'hub', valid: 'atomic', memory: 'hub' };
const $ = (id) => document.getElementById(id);

boot({ art: 'bg-prometheus', nav: 'intel', motes: 'gold', glows: [[50, 51, 190, 'g', 1.2], [16, 30, 120, 'v', 3], [84, 34, 120, 'v', 5]] });
const stage = $('stage'), glbox = $('glbox'), hot = $('hot'), flabel = $('flabel');
let regions = ORDER.map((id) => ({ id, name: NAMES[id][0], role: NAMES[id][1], state: 'waiting', t: null, sla: 1200, value: '', line: 'reading the published file…', rows: [], inputs: [], outputs: [], sources: [], limits: [], links: [] }));
let sel = 'prefrontal', gl = null, glTried = false, loaded = false, src = {}, fallbackOn = false;
const byId = (id) => regions.find((r) => r.id === id);

// ------------------------------------------------------------------------------------------------ the painted brain's place
const ART_W = 860, ART_H = 1859, BRAIN = { x: 430, y: 462, w: 500 };     // measured on bg-prometheus-860.webp
function painted() {
  const bw = window.innerWidth || 393, bh = (window.innerHeight || 852) * 1.18, s = Math.max(bw / ART_W, bh / ART_H);
  const ox = (bw - ART_W * s) / 2, X = ox + BRAIN.x * s, Y = BRAIN.y * s;
  return { raw: { x: X, y: Y, s }, cx: bw / 2 + (X - bw / 2) * 1.02, cy: bh / 2 + (Y - bh / 2) * 1.02, w: BRAIN.w * s * 1.02 };
}
let veil = null;
function layout() {
  const p = painted(), rect = stage.getBoundingClientRect(), top = rect.top + (window.scrollY || 0), left = rect.left;
  const h = Math.round(Math.max(p.cy - top + p.w * 0.66 + 30, 380));
  stage.style.setProperty('--pm-h', h + 'px');
  if (veil) {
    const rx = p.w * 0.62, ry = p.w * 0.44;
    veil.style.background = `radial-gradient(${rx.toFixed(0)}px ${ry.toFixed(0)}px at ${p.raw.x.toFixed(0)}px ${p.raw.y.toFixed(0)}px, rgba(7,6,11,.80) 0%, rgba(7,6,11,.62) 48%, rgba(7,6,11,0) 100%)`;
  }
  if (gl) gl.align(p.cx - left, p.cy - top, p.w * 0.98);
  if (fallbackOn) placeHot(p, top, left);
}

// ------------------------------------------------------------------------------------------------ the 3D, or the painted fallback
function tier() { const P = window.OlyPerf; try { if (P && P.tier) return typeof P.tier === 'function' ? P.tier() : P.tier; } catch (e) { /* none */ } return 'full'; }
function hasGL() { try { return !!(window.WebGLRenderingContext || window.WebGL2RenderingContext); } catch (e) { return false; } }
async function startGL() {
  if (gl || glTried || mode() === 'terminal') return;
  glTried = true;
  if (/[?&]gl=0\b/.test(location.search)) return fallback('');            // ?gl=0: the 2D view on purpose (tests, a slow phone)
  if (!hasGL()) return fallback('no WebGL on this device');
  try {
    const M = await import('./prometheus-gl.js?v=1');
    gl = M.create(glbox, { regions: ORDER.map((id) => ({ id, pos: POS[id] })), paths: PATHS.map((p) => [p[0], p[1]]), tier: tier(),
      onTap: (id) => { if (id) select(id, true); }, onLost: () => { gl = null; fallback('the 3D view was lost'); }, onFrame: label });
  } catch (e) { gl = null; }
  if (!gl) return fallback('the 3D view could not start');
  const sc = document.querySelector('.o-scene');
  if (sc && !veil) { veil = document.createElement('i'); veil.className = 'pm-veil'; const art = sc.querySelector('.o-art'); if (art && art.nextSibling) sc.insertBefore(veil, art.nextSibling); else sc.appendChild(veil); }
  $('free').hidden = false;
  layout(); gl.update(stateMap()); gl.select(sel);
}
function fallback(why) {
  fallbackOn = true;
  if (veil) { veil.remove(); veil = null; }
  $('free').hidden = true;
  $('hint').textContent = 'Tap a light on the painted brain' + (why ? ' (' + why + ')' : '');
  hot.hidden = false;
  hot.innerHTML = ORDER.map((id, i) => `<button data-id="${id}" aria-label="${esc(NAMES[id][0])}" aria-pressed="${id === sel}"><i></i></button>`).join('');
  hot.querySelectorAll('button').forEach((b) => { b.onclick = () => select(b.dataset.id, true); });
  paintHot(); layout();
}
function placeHot(p, top, left) {
  const k = p.w / 2.6;
  hot.querySelectorAll('button').forEach((b) => { const q = POS[b.dataset.id]; b.style.left = (p.cx - left + q[0] * k) + 'px'; b.style.top = (p.cy - top - (q[1] - 0.1) * k * 0.92 + q[2] * 6) + 'px'; });
  label();
}
function paintHot() { hot.querySelectorAll('button').forEach((b) => { const r = byId(b.dataset.id); b.dataset.st = r ? r.state : 'waiting'; b.setAttribute('aria-pressed', String(b.dataset.id === sel)); }); }

let lastLab = '';
function label() {
  const r = byId(sel);
  if (!r || mode() === 'terminal') { flabel.hidden = true; return; }
  let x = null, y = null;
  if (gl) { const w = gl.where(sel); if (w) { x = w.x; y = w.y; } }
  else if (fallbackOn) { const b = hot.querySelector(`button[data-id="${sel}"]`); if (b) { x = parseFloat(b.style.left); y = parseFloat(b.style.top) - 6; } }
  if (x == null || !Number.isFinite(x)) { flabel.hidden = true; return; }
  const W = stage.clientWidth, half = Math.min(flabel.offsetWidth || 120, W * 0.62) / 2;
  x = Math.max(half + 8, Math.min(W - half - 8, x)); y = Math.max(150, y);
  const k = x.toFixed(0) + ',' + y.toFixed(0) + r.id + r.value;
  if (k === lastLab) return; lastLab = k;
  flabel.hidden = false; flabel.style.left = x + 'px'; flabel.style.top = y + 'px';
}

// ------------------------------------------------------------------------------------------------ painting the data
const stateMap = () => { const m = {}; regions.forEach((r) => { m[r.id] = loaded ? r.state : 'waiting'; }); return m; };
const stWord = (st) => ({ live: 'fresh', alert: 'fresh · warning', aging: 'aging', stale: 'old', waiting: 'waiting for data' }[st] || st);
function freshChip(el, r) {
  if (!loaded) { el.className = 'o-fresh'; el.textContent = 'loading'; return; }
  if (r.id === 'temporal' && r.t) { el.className = 'o-fresh ok'; el.textContent = 'live clock'; return; }
  fresh(el, r.t, r.sla);
}
function render() {
  // the focus card
  const r = byId(sel) || regions[0];
  const card = $('focus');
  card.querySelector('.pm-dot').dataset.st = loaded ? r.state : 'waiting';
  $('fName').textContent = r.name; $('fRole').textContent = r.role + (r.maps ? ' · ' + r.maps : '');
  $('fVal').textContent = loaded ? (r.value || (r.state === 'waiting' ? 'Waiting for data' : '—')) : '…';
  $('fLine').textContent = r.line || '';
  freshChip($('fFresh'), r);
  $('flName').textContent = r.name; $('flVal').textContent = loaded ? (r.value || stWord(r.state)) : '…';
  // the list
  $('list').innerHTML = regions.map((x, i) => `<div class="o-row" role="button" tabindex="0" data-id="${x.id}" aria-current="${x.id === sel}">
      <span class="num">${i + 1}</span><span class="pm-dot" data-st="${loaded ? x.state : 'waiting'}"></span>
      <div class="t"><div>${esc(x.name)}</div><small>${esc(x.line || x.role)}</small></div><b>${esc(loaded ? (x.value || (x.state === 'waiting' ? 'waiting' : '')) : '…')}</b></div>`).join('');
  // the terminal table
  $('table').querySelector('tbody').innerHTML = regions.map((x) => `<tr data-id="${x.id}" tabindex="0">
      <td><span class="pm-dot" data-st="${loaded ? x.state : 'waiting'}"></span>${esc(x.name)}<small>${esc(x.role)}</small></td>
      <td>${esc(x.value || stWord(loaded ? x.state : 'waiting'))}<small>${esc(x.line || '')}</small></td>
      <td>${esc(SRC_SHORT[x.id] || '')}<small>${esc(loaded ? (x.id === 'temporal' ? 'live clock' : ageText(x.t)) + ' · ' + stWord(x.state) : 'loading')}</small></td></tr>`).join('');
  // the HUD: real counts only
  const freshN = regions.filter((x) => isLit(x.state)).length, lit = PATHS.filter((p) => { const a = byId(p[0]); return a && isLit(a.state); }).length;
  const amy = byId('amygdala'), warns = amy && Array.isArray(amy.warnings) ? amy.warnings.length : null;
  $('hFresh').textContent = loaded ? freshN + ' / 10' : '—'; $('hFreshI').textContent = loaded ? 'own time stamps' : 'waiting for data';
  $('hLit').textContent = loaded ? String(lit) : '—';
  $('hWarn').textContent = loaded && warns != null ? String(warns) : '—'; $('hWarnI').textContent = loaded ? (src.updates ? 'watch ' + ageText(src.updates.t) : 'watch: waiting') : 'health watch';
  $('hWarn').className = warns ? 'down' : '';
  $('regAsOf').textContent = loaded ? 'checked ' + new Date().toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }) + ' ET' : '';
  $('paths').querySelector('tbody').innerHTML = PATHS.map((p) => { const a = byId(p[0]), b = byId(p[1]), on = loaded && a && isLit(a.state);
    return `<tr><td>${esc(a ? a.name : p[0])} → ${esc(b ? b.name : p[1])}</td><td>${esc(p[2])}</td><td>${on ? '<span class="pm-fibre on"></span> lit' : '<span class="pm-fibre"></span> dark'}<small>${esc(a ? stWord(loaded ? a.state : 'waiting') : '')}</small></td></tr>`; }).join('');
  $('pathN').textContent = loaded ? lit + ' of ' + PATHS.length + ' carrying light' : '';
  paintHot(); lastLab = ''; label();
  if (gl) { gl.update(stateMap()); gl.select(sel); }
}
function select(id, fromTap) {
  if (!byId(id)) return;
  const again = id === sel;
  sel = id; render();
  if (fromTap && again && loaded) open(id);
}

// ------------------------------------------------------------------------------------------------ the dossier
function kv(rows) { return rows.length ? '<dl class="o-kv">' + rows.map((x) => `<dt>${esc(x[0])}</dt><dd>${esc(x[1])}</dd>`).join('') + '</dl>' : ''; }
function lis(a) { return a && a.length ? '<ul>' + a.map((x) => `<li>${esc(x)}</li>`).join('') + '</ul>' : '<p class="lead">—</p>'; }
function open(id) {
  const r = byId(id); if (!r) return;
  const ins = PATHS.filter((p) => p[1] === id), outs = PATHS.filter((p) => p[0] === id);
  const path = (p, dir) => { const a = byId(p[0]), b = byId(p[1]), on = a && isLit(a.state); return `<div class="path"><span class="pm-fibre${on ? ' on' : ''}"></span>${esc(dir === 'in' ? a.name : b.name)} · ${esc(p[2])} · <b>${on ? 'carrying light' : 'dark (source not fresh)'}</b></div>`; };
  const thoughts = Array.isArray(r.thoughts) && r.thoughts.length ? '<h3>The bots’ latest words</h3>' + r.thoughts.slice(0, 6).map((x) => `<div class="thought"><b>${esc(x[0])}${x[2] ? ' · ' + esc(x[2]) : ''}</b>${esc(x[1])}</div>`).join('') : '';
  const html = `<div class="pm-sh"><p class="lead">${esc(r.role)} · ${esc(r.maps || '')}</p>
    <div class="big">${esc(r.value || stWord(r.state))}</div><p class="lead">${esc(r.line || '')}</p>
    <dl class="o-kv"><dt>State</dt><dd>${esc(stWord(r.state))}</dd><dt>Last activity</dt><dd>${r.id === 'temporal' ? 'live clock' : esc(r.t ? etStamp(r.t) + ' (' + ageText(r.t) + ')' : 'no time stated')}</dd>${r.id === 'temporal' ? '' : `<dt>Fresh while younger than</dt><dd>${esc(r.sla >= 3600 ? Math.round(r.sla / 3600) + ' h' : Math.round(r.sla / 60) + ' min')}</dd>`}</dl>
    ${r.rows && r.rows.length ? '<h3>Metrics</h3>' + kv(r.rows) : '<h3>Metrics</h3><p class="lead">Waiting for data: nothing is shown until its file arrives.</p>'}
    ${thoughts}
    <h3>Inputs</h3>${lis(r.inputs)}<h3>Outputs</h3>${lis(r.outputs)}
    <h3>Pathways</h3>${ins.map((p) => path(p, 'in')).join('')}${outs.map((p) => path(p, 'out')).join('')}
    <h3>Sources</h3>${lis(r.sources)}<h3>Limitations</h3>${lis(r.limits)}
    ${r.links && r.links.length ? '<div class="links">' + r.links.map((l) => `<a class="o-btn v" href="${esc(l[0])}">${esc(l[1])}</a>`).join('') + '</div>' : ''}</div>`;
  sheet({ title: r.name, html });
}

// ------------------------------------------------------------------------------------------------ data
async function load() {
  const [pc, hub, atomic, updates, dh, cal, ofDays] = await Promise.all([loadPc(), loadHub(), loadAtomic(), getJSON('nq/updates.json'), getJSON('nq/data_health.json'), getJSON('nq/econ_calendar.json'), getJSON('nq/of_days.json')]);
  src = { home: pc.home, lite: pc.lite, hub, atomic, updates, dh, cal, ofDays };
  compute();
}
function compute() {
  try { regions = brainRegions({ ...src, now: Date.now() / 1000 }); } catch (e) { /* keep the last good set */ }
  regions.sort((a, b) => ORDER.indexOf(a.id) - ORDER.indexOf(b.id));
  loaded = true;
  render();
}

// ------------------------------------------------------------------------------------------------ wiring
$('fOpen').onclick = () => open(sel);
$('fPrev').onclick = () => select(ORDER[(ORDER.indexOf(sel) + ORDER.length - 1) % ORDER.length]);
$('fNext').onclick = () => select(ORDER[(ORDER.indexOf(sel) + 1) % ORDER.length]);
const rowGo = (e, root) => { const row = e.target.closest('[data-id]'); if (row && root.contains(row)) { select(row.dataset.id); open(row.dataset.id); } };
$('list').addEventListener('click', (e) => rowGo(e, $('list')));
$('table').addEventListener('click', (e) => rowGo(e, $('table')));
[$('list'), $('table')].forEach((el) => el.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); rowGo(e, el); } }));
$('free').onclick = () => { const on = $('free').getAttribute('aria-pressed') !== 'true'; $('free').setAttribute('aria-pressed', String(on)); stage.classList.toggle('free', on); if (gl) gl.free(on); $('hint').textContent = on ? 'Drag any way to turn · page scroll is off on the brain' : 'Drag to turn · pinch to zoom · tap a light'; };
window.addEventListener('omega:mode', (e) => { if (e.detail === 'terminal') { if (gl) gl.pause(true); flabel.hidden = true; } else { if (gl) gl.pause(false); else setTimeout(startGL, 30); layout(); label(); } });
let rz = 0; window.addEventListener('resize', () => { cancelAnimationFrame(rz); rz = requestAnimationFrame(layout); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && loaded && Date.now() - lastFetch > 4 * 60000) refetch(); });

render(); layout();
let lastFetch = Date.now();
const refetch = () => { lastFetch = Date.now(); load(); };
load();
setInterval(() => { if (!document.hidden && loaded) compute(); }, 30000);                 // the clock and the ages move; the files do not
setInterval(() => { if (!document.hidden) refetch(); }, 5 * 60000);                         // the PC posts every 15 minutes
const idle = window.requestIdleCallback || ((f) => setTimeout(f, 120));
if (mode() !== 'terminal') idle(() => startGL(), { timeout: 600 });
