// ORACLE page (dp-oracle, day-dp-d 2026-12-14; owner's brief §7, references 09 phone / 05 wide). The knowledge graph on top (the live
// Knowledge Universe in an iframe: ../graph.html?embed=1, the kg-focus / kg-ready contract with dp-graph; until it answers, this page's
// own still drawing of kgraph.json), the evidence workspace below: question, Sources / Trace Evidence / Focus Graph / Search Authorized,
// the five evidence groups with the number of supporting records (never a score), the related nodes, research assignments and the voice.
// Retrieval and wording: oraclecore.js (pure, extractive). Real data only: dp/data/oracle_index.json, briefing.json, ../kgraph.json and
// whichever Data Port files exist. Test hook: window.ORACLE.
import { mountShell, load, esc, fmt, h, motion, sourceLine } from './dpshell.js?v=1';
import * as OC from './oraclecore.js?v=1';

const P = {
  search: 'M11 4.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M16 16l4.5 4.5',
  send: 'M4 12 20 4l-4 16-4-7zM12 13l8-9',
  mic: 'M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21',
  speak: 'M4 10v4h3.5L12 18V6L7.5 10zM15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11',
  stop: 'M7 7h10v10H7z',
  sources: 'M12 3 21 8 12 13 3 8zM3 12l9 5 9-5M3 16l9 5 9-5',
  trace: 'M9.5 14.5l5-5M8 11l-2 2a3.5 3.5 0 0 0 5 5l2-2M16 13l2-2a3.5 3.5 0 0 0-5-5l-2 2',
  focus: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2v4M12 18v4M2 12h4M18 12h4',
  shield: 'M12 3 19 6v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6zM9 12l2 2 4-4',
  check: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M8 12.5l2.7 2.7L16 9.8',
  layers: 'M12 3 21 8 12 13 3 8zM3 12l9 5 9-5M3 16l9 5 9-5',
  flask: 'M9.5 3.5h5M10.5 3.5v6L5 18.5a1.5 1.5 0 0 0 1.3 2.2h11.4a1.5 1.5 0 0 0 1.3-2.2l-5.5-9v-6',
  warn: 'M12 4 21.5 20h-19zM12 10v4.5M12 17.2v.3',
  dots: 'M6 6h.01M12 6h.01M18 6h.01M6 12h.01M12 12h.01M18 12h.01M6 18h.01M12 18h.01M18 18h.01',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 11v5.5M12 7.6v.3',
  chev: 'M9 5l7 7-7 7',
  expand: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',
  file: 'M7 3h7l5 5v13H7zM14 3v5h5',
  open: 'M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5',
  copy: 'M8 8h11v12H8zM5 16V4h11',
  share: 'M12 15V3M7.5 7.5 12 3l4.5 4.5M5 12v8h14v-8',
  download: 'M12 4v11M7.5 10.5 12 15l4.5-4.5M5 20h14',
  close: 'M6 6l12 12M18 6 6 18',
  task: 'M9 4h6v3H9zM7 5.5H5V21h14V5.5h-2M8.5 12h7M8.5 16h5',
  oracle: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M12 4c2.5 2.5 2.5 13.5 0 16M12 4c-2.5 2.5-2.5 13.5 0 16M4.5 9.5h15M4.5 14.5h15',
};
const ic = (n, cls = 'dp-ic') => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${P[n] || P.info}"/></svg>`;
const GICON = { verified: 'check', supported: 'layers', hypotheses: 'flask', contradictions: 'warn', insufficient: 'dots' };

const QS = new URLSearchParams(location.search);
const FROM = (QS.get('from') || '').replace(/[^a-z]/g, '');
// the question a workspace's "Ask ORACLE" opens with (the shell passes ?from=<page>)
const FROM_Q = { genome: 'Which research ideas were tested more than once?', matrix: 'What information is missing?', evidence: 'Which records contradict each other?',
  compute: 'Which sources are out of date?', streams: 'Which sources are out of date?', sources: 'Which sources are out of date?',
  opportunity: 'What business opportunities have evidence?', capital: 'What business opportunities have evidence?', decision: 'What information is missing?',
  market: 'Explain how LIT trades', timeline: 'What has Olympus learned today?', journal: 'What has Olympus learned today?' };
const DEFAULT_Q = FROM_Q[FROM] || 'What has Olympus learned today?';
const SUGGEST = ['What has Olympus learned today?', 'Which records contradict each other?', 'Which sources are out of date?', 'What information is missing?',
  'Which research ideas were tested more than once?', 'Compare the ATLAS experiments', 'How is ATLAS related to LIT?', 'Explain how LIT trades',
  'What business opportunities have evidence?', 'Prepare a research assignment on order flow'];
const pad = (n) => String(n).padStart(2, '0');
const localISO = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const TODAY = localISO(new Date());
const isWide = () => matchMedia('(min-width: 900px)').matches;
const anim = () => motion.get() === 'full';

const S = { corpus: null, full: false, fullP: null, answer: null, sel: null, panel: null, focusZoom: false, mode: 'loading', kgReady: false,
  ready: false, extras: null, speaking: false, listening: false, to: 'claude', index: null, brief: null, kg: null, asks: 0 };

// ---------------------------------------------------------------------------------------------------- the page
const { main } = mountShell({ id: 'oracle', sub: 'Evidence-grounded analyst' });
main.insertAdjacentHTML('beforeend', `
<section class="or-graph" id="orGraph" data-mode="loading" aria-label="Knowledge graph: the notes this answer stands on are gold">
  <div class="or-gwrap" id="orGwrap"><canvas class="or-canvas" id="orCanvas" aria-hidden="true"></canvas></div>
  <div class="or-gload" id="orGload">Loading the knowledge graph…</div>
  <div class="or-gtop"><span class="or-gstat" id="orGstat"></span></div>
  <div class="or-gtools">
    <a class="or-gbtn" id="orGopen" href="../graph.html" aria-label="Open the Knowledge Universe"><span class="or-iv">${ic('expand')}</span></a>
    <button class="or-gbtn" id="orGfit" type="button" aria-pressed="false" aria-label="Zoom to the retrieved notes"><span class="or-iv">${ic('focus')}</span></button>
  </div>
  <div class="or-gfoot"><i class="or-dot" aria-hidden="true"></i><span id="orGlegend">gold = notes this answer stands on</span>
    <a class="or-gpick" id="orGpick" href="../graph.html"><span class="or-cv"><span id="orGpickT"></span>${ic('open')}</span></a></div>
</section>
<section class="or-ws dp-panel" aria-label="ORACLE workspace">
  <div class="or-brand">
    <span class="or-mark">${ic('oracle')}</span><b class="or-nm">ORACLE</b><span class="or-sub">Intelligence Workspace</span>
    <div class="or-voice">
      <span class="or-vstate" id="orVstate" role="status"></span>
      <canvas class="or-wave" id="orWave" width="144" height="48" aria-hidden="true"></canvas>
      <button class="or-ibtn" id="orSpeak" type="button" aria-pressed="false" aria-label="Read the answer aloud"><span class="or-iv">${ic('speak')}</span></button>
      <button class="or-ibtn" id="orMic" type="button" aria-pressed="false" aria-label="Ask by voice" hidden><span class="or-iv">${ic('mic')}</span></button>
    </div>
  </div>
  <form class="or-ask" id="orAsk" role="search" autocomplete="off">
    ${ic('search')}
    <label class="dp-sr" for="orQ">Ask ORACLE</label>
    <input id="orQ" type="search" enterkeyhint="search" spellcheck="false" placeholder="Ask about Olympus’s records" value="${esc(QS.get('q') || DEFAULT_Q)}">
    <button class="or-send" type="submit" aria-label="Ask"><span class="or-iv">${ic('send')}</span></button>
  </form>
  <div class="or-chips" role="toolbar" aria-label="Evidence tools">
    <button class="or-chip" type="button" data-panel="sources" aria-pressed="false"><span class="or-cv">${ic('sources')}<span id="orSrcN">Sources</span></span></button>
    <button class="or-chip" type="button" data-panel="trace" aria-pressed="false"><span class="or-cv">${ic('trace')}<span>Trace Evidence</span></span></button>
    <button class="or-chip" type="button" id="orFocus" aria-pressed="false"><span class="or-cv">${ic('focus')}<span>Focus Graph</span></span></button>
    <button class="or-chip" type="button" data-panel="auth" aria-pressed="false"><span class="or-cv">${ic('shield')}<span>Search Authorized</span></span></button>
  </div>
  <div class="or-body">
    <div class="or-main" id="orMain">
      <div class="or-resh"><h2 id="orTitle">Results</h2><span class="or-count" id="orCount"></span></div>
      <p class="or-lead" id="orLead" aria-live="polite"></p>
      <div class="or-groups" id="orGroups"></div>
      <div class="or-rel" id="orRel"></div>
      <p class="or-info">${ic('info')}<span>ORACLE searches and connects Olympus’s own records; it does not make things up.</span></p>
      <div class="or-actions">
        <button class="dp-btn" type="button" id="orAssign">${ic('task')}Prepare research assignment</button>
      </div>
    </div>
    <aside class="or-side" id="orSide" aria-live="polite"></aside>
  </div>
</section>
<section class="dp-panel or-suggest" aria-label="Questions ORACLE can answer">
  <h2 class="dp-h">${ic('oracle')}Ask ORACLE about</h2>
  <div class="or-sq" id="orSq">${SUGGEST.map((q) => `<button type="button"><span class="or-cv"><span>${esc(q)}</span></span></button>`).join('')}</div>
  <div id="orSrcLine"></div>
</section>
<div class="dp-sheet or-sheet" id="orSheet" role="dialog" aria-modal="true" aria-labelledby="orSheetT"></div>`);

const $ = (id) => document.getElementById(id);
const el = { graph: $('orGraph'), wrap: $('orGwrap'), canvas: $('orCanvas'), gload: $('orGload'), gstat: $('orGstat'), legend: $('orGlegend'), pick: $('orGpick'),
  pickT: $('orGpickT'), fit: $('orGfit'), q: $('orQ'), title: $('orTitle'), count: $('orCount'), lead: $('orLead'), groups: $('orGroups'), rel: $('orRel'),
  side: $('orSide'), srcN: $('orSrcN'), focus: $('orFocus'), sheet: $('orSheet'), speak: $('orSpeak'), mic: $('orMic'), vstate: $('orVstate'), wave: $('orWave') };

// ---------------------------------------------------------------------------------------------------- the graph (live iframe or still canvas)
const G = { notes: [], adj: [], e: [], frame: null, W: 0, H: 0, dpr: 1, kx: 1, fit0: 0, box: [0, 0, 1, 1], view: null, target: null, base: null, baseKey: '', focusIdx: [], focusEdges: [],
  sel: -1, k: 1, raf: 0, timer: 0, labels: [] };

function startFrame() {
  const f = h('iframe', { class: 'or-frame', title: 'Knowledge Universe (live)', src: '../graph.html?embed=1', tabindex: '-1' });
  G.frame = f;
  el.wrap.append(f);
  G.timer = setTimeout(() => {            // the contract's fallback: no kg-ready within 3 s -> this page's own still drawing
    if (S.kgReady) return;
    setMode('static');
    setTimeout(() => { if (!S.kgReady && G.frame) { G.frame.remove(); G.frame = null; } }, 9000);   // a late answer is still taken for 9 s
  }, 3000);
}
// dp-graph's embed contract (graph.js): kg-ready {notes, links} once; kg-focused {found, missing, edges, dropped} after each kg-focus;
// kg-select {id, title} when a note is tapped in the embed. Only from this origin and from our own frame.
window.addEventListener('message', (e) => {
  if (e.origin !== location.origin || !G.frame || e.source !== G.frame.contentWindow) return;
  const m = e.data;
  if (!m || typeof m !== 'object') return;
  if (m.type === 'kg-ready') {
    S.kgReady = true;
    clearTimeout(G.timer);
    setMode('live', m);
    sendFocus();
  } else if (m.type === 'kg-focused' && S.kgReady) {
    S.offMap = Array.isArray(m.missing) ? m.missing.filter((x) => typeof x === 'string') : [];
    legend();
  } else if (m.type === 'kg-select' && S.kgReady && typeof m.id === 'string') {
    const n = S.corpus && S.corpus.notes.find((x) => x.nid === m.id);
    if (n) ask(`Tell me about ${n.title}`);              // the tapped note's own records (a real note of kgraph.json, never the message's text)
  }
});
// the line under the graph: how many gold notes and links, and (live graph) how many of them the map could not show
function legend() {
  const idx = G.focusIdx, off = S.mode === 'live' ? (S.offMap || []).length : 0;
  el.legend.textContent = (idx.length ? `gold = ${idx.length} note${idx.length > 1 ? 's' : ''} this answer stands on · ${G.focusEdges.length} link${G.focusEdges.length === 1 ? '' : 's'}`
    : 'no vault note in this answer') + (off ? ` · ${off} note${off > 1 ? 's' : ''} not on the map` : '');
}
function setMode(mode, ready) {
  S.mode = mode;
  el.graph.dataset.mode = mode;
  el.gload.hidden = mode !== 'loading' || !!G.notes.length;
  const n = ready && Number.isFinite(+ready.notes) ? +ready.notes : G.notes.length, l = ready && Number.isFinite(+ready.links) ? +ready.links : G.e.length / 2;
  el.gstat.innerHTML = n ? `<b>${fmt(n)}</b> notes · <b>${fmt(l)}</b> links · ${mode === 'live' ? 'live graph' : 'still view'}` : 'Knowledge graph not available';
  el.fit.hidden = mode === 'live';
}
function sendFocus(one) {
  if (!S.kgReady || !G.frame || !G.frame.contentWindow) return;
  const a = S.answer;
  const ids = one ? [one] : (a ? a.nodes : []), edges = one ? [] : (a ? a.edges : []);
  try { G.frame.contentWindow.postMessage({ type: 'kg-focus', ids, edges }, location.origin); } catch (e) { /* frame gone */ }
}

function graphInit(kg) {
  const { notes, adj } = OC.notesFromKgraph(kg);
  G.notes = notes; G.adj = adj; G.e = kg.e || [];
  // the view's box: trimmed bounds (the 1% strays may touch the rim), as the Data home preview does
  const xs = Float32Array.from(notes, (n) => n.x).sort(), ys = Float32Array.from(notes, (n) => n.y).sort(), c = Math.floor(notes.length * 0.01);
  G.box = notes.length ? [xs[c], ys[c], xs[notes.length - 1 - c], ys[notes.length - 1 - c]] : [0, 0, 1, 1];
  G.hubs = notes.slice().sort((a, b) => b.deg - a.deg).slice(0, 14).map((n) => n.i);
  new ResizeObserver(() => resize()).observe(el.wrap);
  resize();
  el.canvas.addEventListener('pointerdown', (e) => { G.down = [e.clientX, e.clientY]; });
  el.canvas.addEventListener('pointerup', (e) => {
    if (!G.down || Math.hypot(e.clientX - G.down[0], e.clientY - G.down[1]) > 10) return;
    const r = el.canvas.getBoundingClientRect();
    tapAt(e.clientX - r.left, e.clientY - r.top);
  });
  if (S.mode === 'loading') { el.gload.hidden = true; setMode('loading'); }
}
function fitOf(idx, pad) {
  let [x0, y0, x1, y1] = G.box;
  if (idx && idx.length) {
    x0 = y0 = Infinity; x1 = y1 = -Infinity;
    for (const i of idx) { const n = G.notes[i]; if (n.x < x0) x0 = n.x; if (n.x > x1) x1 = n.x; if (n.y < y0) y0 = n.y; if (n.y > y1) y1 = n.y; }
    const w = Math.max(220, x1 - x0), hh = Math.max(160, y1 - y0), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    x0 = cx - w / 2; x1 = cx + w / 2; y0 = cy - hh / 2; y1 = cy + hh / 2;
  }
  const W = G.W - pad * 2, H = G.H - pad * 2 - 40;            // 40: the count line on top and the legend below
  const s = Math.min(W / (Math.max(1, x1 - x0) * G.kx), H / Math.max(1, y1 - y0));
  return { s, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 - 3 / s };
}
function resize() {
  const r = el.wrap.getBoundingClientRect();
  if (!r.width || !r.height) return;
  G.W = r.width; G.H = r.height; G.dpr = Math.min(2, window.devicePixelRatio || 1);
  el.canvas.width = Math.round(G.W * G.dpr); el.canvas.height = Math.round(G.H * G.dpr);
  const [x0, y0, x1, y1] = G.box;                          // a wide card stretches x a little (up to 1.3x) to fill it, as the Data home does
  G.kx = Math.min(1.3, Math.max(1, ((G.W - 28) / (G.H - 68)) / ((x1 - x0) / Math.max(1, y1 - y0))));
  G.fit0 = fitOf(null, 14).s;
  G.view = currentTarget(); G.base = null;
  draw();
}
function currentTarget() {
  if (G.sel >= 0) { const f = fitOf(null, 14), n = G.notes[G.sel]; return { s: f.s * 2.6, cx: n.x, cy: n.y }; }
  return S.focusZoom && G.focusIdx.length ? fitOf(G.focusIdx, 34) : fitOf(null, 14);
}
const sx = (x) => (x - G.view.cx) * G.view.s * G.kx + G.W / 2;
const sy = (y) => (y - G.view.cy) * G.view.s + G.H / 2;
const zoomR = () => Math.min(2.2, Math.max(1, G.view.s / (G.fit0 || G.view.s)));
const nodeR = (n) => (0.5 + 0.24 * Math.pow(n.deg, 0.33)) * zoomR();      // small points; the hubs a little larger

// the still drawing in the look of reference 00 / 09 (the Data home preview's approach): hundreds of fine translucent ice-blue links
// (#8DD7EA, 0.5-0.6px, additive, batched by brightness), small blue-white points, a soft white glow only on the high-degree hubs
let SPRITE = null;
function glowSprite() {            // one soft halo drawn once and stamped per hub (a gradient per node is slow)
  if (SPRITE) return SPRITE;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const x = c.getContext('2d'), g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(236,251,255,.8)'); g.addColorStop(0.16, 'rgba(176,232,248,.45)'); g.addColorStop(0.42, 'rgba(124,206,235,.12)'); g.addColorStop(1, 'rgba(110,200,235,0)');
  x.fillStyle = g; x.fillRect(0, 0, 64, 64);
  return (SPRITE = c);
}
function baseLayer() {
  const key = `${G.W}x${G.H}@${G.dpr}:${G.view.s.toFixed(5)},${G.view.cx.toFixed(1)},${G.view.cy.toFixed(1)}`;
  if (G.base && G.baseKey === key) return G.base;
  const c = G.base || document.createElement('canvas');
  c.width = el.canvas.width; c.height = el.canvas.height;
  const x = c.getContext('2d');
  x.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
  x.clearRect(0, 0, G.W, G.H);
  const N = G.notes, e = G.e, M = e.length >> 1, phone = G.W < 600, zr = zoomR();
  const PX = new Float32Array(N.length), PY = new Float32Array(N.length);
  for (let i = 0; i < N.length; i++) { PX[i] = sx(N[i].x); PY[i] = sy(N[i].y); }
  const sat = (n) => n.deg < 12 && n.group !== 'hub', mega = (n) => n.deg > 300;
  // 1. links: additive, so busy hubs glow from their own links; hub-to-hub lines brightest, satellite spokes faintest
  x.globalCompositeOperation = 'lighter';
  x.lineWidth = phone ? 0.5 : 0.6;
  const AL = [0.016, 0.05, 0.1, 0.2], buckets = [[], [], [], []];
  for (let k = 0; k < M; k++) {
    const A = N[e[2 * k]], B = N[e[2 * k + 1]];
    if (!A || !B) continue;
    const ma = mega(A), mb = mega(B), sa = sat(A), sb = sat(B);
    const al = ma && mb ? 0.45 : (ma || mb) ? ((ma ? sb : sa) ? 0.012 : 0.08) : (!sa && !sb) ? 0.16 : (sa && sb) ? 0.05 : 0.06;
    buckets[al >= 0.15 ? 3 : al >= 0.07 ? 2 : al >= 0.04 ? 1 : 0].push(k);
  }
  buckets.forEach((list, bi) => {
    x.strokeStyle = `rgba(141, 215, 234, ${Math.min(0.6, AL[bi] * (phone ? 1.1 : 1.7)).toFixed(3)})`;
    x.beginPath();
    for (const k of list) { const a = e[2 * k], b = e[2 * k + 1]; x.moveTo(PX[a], PY[a]); x.lineTo(PX[b], PY[b]); }
    x.stroke();
  });
  // 2. the soft white glow: only the high-degree hubs
  const spr = glowSprite();
  for (let i = 0; i < N.length; i++) {
    const d = N[i].deg;
    if (d <= 60) continue;
    const gr = nodeR(N[i]) * (d > 300 ? 7.5 : 6);
    x.drawImage(spr, PX[i] - gr, PY[i] - gr, 2 * gr, 2 * gr);
  }
  // 3. the points: satellites one pixel, the rest small dots, hubs brighter
  x.fillStyle = 'rgba(196, 238, 250, .78)';
  const px = Math.max(1, zr * 0.9);
  for (let i = 0; i < N.length; i++) if (sat(N[i])) x.fillRect(PX[i] - px / 2, PY[i] - px / 2, px, px);
  x.globalCompositeOperation = 'source-over';
  for (let i = 0; i < N.length; i++) {
    const n = N[i];
    if (sat(n)) continue;
    x.fillStyle = n.deg > 60 ? '#f4fdff' : 'rgba(216, 248, 255, .9)';
    x.beginPath(); x.arc(PX[i], PY[i], nodeR(n), 0, Math.PI * 2); x.fill();
  }
  G.baseKey = key; G.base = c;
  return c;
}
function overlaps(b, list) { return list.some((o) => b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1]); }
function draw() {
  if (!G.notes.length || !G.W || !G.view) return;
  const x = el.canvas.getContext('2d');
  x.setTransform(1, 0, 0, 1, 0, 0);
  x.fillStyle = '#030405'; x.fillRect(0, 0, el.canvas.width, el.canvas.height);
  const has = G.focusIdx.length > 0, k = G.k;
  x.globalAlpha = has ? 1 - 0.55 * k : 1;            // everything else dimmed under the gold
  x.drawImage(baseLayer(), 0, 0);
  x.globalAlpha = 1;
  x.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
  const boxes = [];
  if (has) {
    x.lineWidth = 1;
    x.strokeStyle = `rgba(241, 193, 75, ${(0.85 * k).toFixed(3)})`;
    x.beginPath();
    for (const [a, b] of G.focusEdges) { const A = G.notes[a], Bn = G.notes[b]; x.moveTo(sx(A.x), sy(A.y)); x.lineTo(sx(Bn.x), sy(Bn.y)); }
    x.stroke();
    for (const i of G.focusIdx) {
      const n = G.notes[i], X = sx(n.x), Y = sy(n.y), r = nodeR(n) + 1.4;
      const g = x.createRadialGradient(X, Y, 0, X, Y, r * 4);
      g.addColorStop(0, `rgba(241, 193, 75, ${(0.42 * k).toFixed(3)})`); g.addColorStop(1, 'rgba(241, 193, 75, 0)');
      x.fillStyle = g; x.beginPath(); x.arc(X, Y, r * 4, 0, Math.PI * 2); x.fill();
      x.fillStyle = `rgba(241, 193, 75, ${k.toFixed(3)})`;
      x.beginPath(); x.arc(X, Y, i === G.sel ? r + 1.8 : r, 0, Math.PI * 2); x.fill();
      if (i === G.sel) { x.strokeStyle = '#f1f4f8'; x.lineWidth = 1.2; x.beginPath(); x.arc(X, Y, r + 4, 0, Math.PI * 2); x.stroke(); }
    }
  }
  // labels: the selected note, then the retrieved notes by links (gold pills), then a few hubs (muted), none overlapping
  x.font = '500 11px Inter, -apple-system, system-ui, sans-serif';
  x.textBaseline = 'middle';
  const maxGold = G.W < 500 ? 7 : 14;
  const gold = has ? G.focusIdx.slice().sort((a, b) => (b === G.sel) - (a === G.sel) || G.notes[b].deg - G.notes[a].deg).slice(0, maxGold) : [];
  G.labels = [];
  for (const i of gold) {
    const n = G.notes[i], t = n.title.length > 26 ? n.title.slice(0, 25) + '…' : n.title, w = x.measureText(t).width + 12;
    let X = sx(n.x) + 7, Y = sy(n.y) - 11;
    if (X + w > G.W - 54) X = sx(n.x) - 7 - w;
    const b = [X, Y - 9, X + w, Y + 9];
    if (X < 4 || Y < 30 || Y > G.H - 30 || overlaps(b, boxes)) continue;
    boxes.push(b); G.labels.push(i);
    x.fillStyle = 'rgba(5, 6, 8, 0.86)'; x.strokeStyle = i === G.sel ? 'rgba(241, 244, 248, .9)' : `rgba(241, 193, 75, ${(0.7 * k).toFixed(3)})`; x.lineWidth = 1;
    x.beginPath(); x.roundRect ? x.roundRect(b[0], b[1], w, 18, 5) : x.rect(b[0], b[1], w, 18); x.fill(); x.stroke();
    x.fillStyle = `rgba(246, 226, 168, ${k.toFixed(3)})`; x.fillText(t, X + 6, Y + 0.5);
  }
  x.font = '400 9.5px Inter, -apple-system, system-ui, sans-serif';
  x.fillStyle = has ? 'rgba(138, 149, 163, .45)' : 'rgba(138, 149, 163, .8)';
  let hubN = 0;
  for (const i of G.focusIdx) { const n = G.notes[i], r = nodeR(n) + 6; boxes.push([sx(n.x) - r, sy(n.y) - r, sx(n.x) + r, sy(n.y) + r]); }   // no muted label on a gold dot
  for (const i of G.hubs) {
    if (hubN >= (G.W < 500 ? 6 : 10) || gold.includes(i)) continue;
    const n = G.notes[i], t = n.title.replace(/^ZEUS /, ''), w = x.measureText(t).width;
    const X = sx(n.x) - w / 2, Y = sy(n.y) + nodeR(n) + 9, b = [X - 2, Y - 6, X + w + 2, Y + 6];
    if (X < 4 || X + w > G.W - 54 || Y < 30 || Y > G.H - 30 || overlaps(b, boxes)) continue;
    boxes.push(b); x.fillText(t, X, Y); hubN++;
  }
  x.globalAlpha = 1;
}
function animateTo(fn) {
  cancelAnimationFrame(G.raf);
  const from = G.view, to = currentTarget(), k0 = fn === 'focus' ? 0 : G.k;
  if (!anim() || !from) { G.view = to; G.k = 1; G.base = null; draw(); return; }
  const t0 = performance.now(), dur = 480;
  const step = (now) => {
    const t = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - t, 3);
    G.view = { s: from.s + (to.s - from.s) * e, cx: from.cx + (to.cx - from.cx) * e, cy: from.cy + (to.cy - from.cy) * e };
    G.k = k0 + (1 - k0) * e;
    draw();
    if (t < 1) G.raf = requestAnimationFrame(step); else { G.view = to; G.k = 1; draw(); }
  };
  G.raf = requestAnimationFrame(step);
}
function setGraphFocus(a) {
  const idx = a.nodeIdx || [];
  const same = idx.join(',') === G.focusIdx.join(',') && G.sel < 0;      // the same notes again (e.g. the full index arrived): no new fade
  G.focusIdx = idx; G.focusEdges = a.edgeIdx || []; G.sel = -1;
  el.pick.classList.remove('on');
  S.offMap = [];
  legend();
  if (G.notes.length) { if (same) draw(); else animateTo('focus'); }
  sendFocus();
}
function selectNode(i) {
  if (i == null || i < 0 || !G.notes[i]) { G.sel = -1; el.pick.classList.remove('on'); animateTo('view'); sendFocus(); markChips(); return; }
  G.sel = i;
  const n = G.notes[i];
  el.pickT.textContent = n.title;
  el.pick.href = `../graph.html?n=${encodeURIComponent(n.id)}`;
  el.pick.setAttribute('aria-label', `Open ${n.title} in the Knowledge Universe`);
  el.pick.classList.add('on');
  animateTo('view');
  sendFocus(n.nid);
  markChips();
}
function tapAt(px, py) {
  if (!G.view) return;
  let best = -1, bd = 26 * 26;
  for (const i of G.focusIdx) { const n = G.notes[i], dx = sx(n.x) - px, dy = sy(n.y) - py, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = i; } }
  if (best < 0) {
    bd = 12 * 12;
    for (const n of G.notes) { const dx = sx(n.x) - px, dy = sy(n.y) - py, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = n.i; } }
  }
  if (best >= 0 && best === G.sel) best = -1;
  selectNode(best);
}

// ---------------------------------------------------------------------------------------------------- the answer
const plural = (n, w) => `${fmt(n)} ${w}${n === 1 ? '' : 's'}`;
const SHOW = () => (isWide() ? 5 : 2);
function itemHTML(it, gi, k) {
  const d = it.doc;
  if (!d) {
    const nodes = (it.records || []).map((id) => S.corpus.byId.get(id)).filter((x) => x && x.note);
    const tag = it.stale ? '<span class="or-tag stale">stale</span>' : '';
    const meta = `${tag}${esc(it.via || (it.source ? 'file dates' : 'ORACLE’s search'))}${it.source ? ` · ${esc(it.source)}` : ''}`;
    if (!nodes.length) return `<li class="or-it plain"><div class="or-ib"><span class="or-tx">${esc(it.text)}</span><span class="or-meta">${meta}</span></div></li>`;
    return `<li class="or-it"><button class="or-ib" type="button" data-show="${esc(nodes.map((x) => x.note).join('\n'))}"><span class="or-tx">${esc(it.text)}</span><span class="or-meta">${meta} · show in graph</span></button></li>`;
  }
  const tags = (d.date && d.date === S.answer.today ? '<span class="or-tag today">today</span>' : '');
  const via = it.via && /^linked to /.test(it.via) ? ` · ${esc(it.via)}` : '';
  const sim = it.similar || [];
  const meta = `${tags}${esc(OC.labelOf(d))} · ${d.date ? esc(OC.fmtDay(d.date)) : 'undated'}${sim.length ? ` · +${sim.length} similar` : ''}${via} · ${esc(d.src)}`;
  const href = OC.hrefOf(d);
  const acts = [];
  if (d.note) acts.push(`<button type="button" data-node="${esc(d.note)}"><span class="or-cv">${ic('focus')}<span>Show in graph</span></span></button>`);
  if (href) acts.push(`<a href="${esc(href)}"><span class="or-cv">${ic('open')}<span>${d.note ? 'Open note' : d.kind === 'decision' ? 'Open Decide cards' : 'Open'}</span></span></a>`);
  const refs = (d.refs || []).length ? `<p>Cites: ${d.refs.map((r) => `<code>${esc(r)}</code>`).join(', ')}</p>` : '';
  return `<li class="or-it" data-g="${gi}" data-k="${k}"><button class="or-ib" type="button" aria-expanded="false"><span class="or-tx">${esc(it.text)}</span><span class="or-meta">${meta}</span></button>
    <div class="or-det"><p>${esc(d.text || d.title)}</p>${d.status ? `<p>Status: ${esc(d.status)}</p>` : ''}${refs}${sim.length ? `<p>Similar records in the same file:</p><ul class="or-sim">${sim.map((x) => `<li>${x.date ? `${esc(OC.fmtDay(x.date))} · ` : ''}${esc(x.text)}</li>`).join('')}</ul>` : ''}<div class="or-acts">${acts.join('')}</div></div></li>`;
}
function render(a) {
  S.answer = a;
  el.title.textContent = `Results — ${a.label}`;
  el.count.textContent = a.records ? `${plural(a.records, 'record')} · ${plural(a.sources.length, 'source')}` : 'no records';
  el.lead.textContent = a.lead || '';
  el.lead.hidden = !a.lead;
  el.groups.innerHTML = OC.GROUPS.map((g) => {
    const items = a.groups[g.key] || [], n = a.counts[g.key] || 0, show = SHOW();
    return `<section class="or-g${items.length ? ' open' : ' empty'}" data-g="${g.key}">
      <button class="or-gh" type="button" aria-expanded="${items.length ? 'true' : 'false'}"${items.length ? '' : ' disabled'}><span class="or-gi">${ic(GICON[g.key])}</span>
        <b>${g.title} (${items.length})</b>${items.length ? ic('chev', 'dp-ic or-chev') : ''}<span class="or-nrec">${n ? plural(n, 'record') : 'none'}</span></button>
      <ul class="or-items">${items.slice(0, show).map((it, k) => itemHTML(it, g.key, k)).join('')}</ul>
      ${items.length > show ? `<ul class="or-items" hidden data-rest="${g.key}">${items.slice(show).map((it, k) => itemHTML(it, g.key, k + show)).join('')}</ul>
        <div class="or-items" style="padding-top:0"><button class="or-more" type="button" data-more="${g.key}">Show all ${items.length}</button></div>` : ''}
    </section>`;
  }).join('');
  const notes = (a.nodeIdx || []).map((i) => S.corpus.notes[i]).filter(Boolean);
  el.rel.innerHTML = notes.length ? `<h3>Related Nodes (${notes.length})</h3><div class="or-nodes">
      <button class="or-node" type="button" data-node="" aria-pressed="true"><span class="or-cv"><span>All ${notes.length}</span></span></button>
      ${notes.map((n) => `<button class="or-node" type="button" data-node="${esc(n.id)}" aria-pressed="false" title="${esc(n.groupLabel)}"><span class="or-cv"><span>${esc(n.title.length > 30 ? n.title.slice(0, 29) + '…' : n.title)}</span></span></button>`).join('')}</div>`
    : '<h3>Related Nodes (0)</h3><p class="dp-muted" style="margin:0;font-size:12.5px">No vault note is part of this answer.</p>';
  el.srcN.textContent = `Sources (${a.sources.length})`;
  renderSide();
  setGraphFocus(a);
}
function markChips() {
  const id = G.sel >= 0 ? G.notes[G.sel].id : '';
  el.rel.querySelectorAll('.or-node').forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.node || '') === id)));
}

// the side panel: Sources (n) / Trace Evidence / Search Authorized (on a phone: under the chips when one is on; wide: always, Sources first)
function renderSide() {
  const panel = S.panel || (isWide() ? 'sources' : null);
  el.side.classList.toggle('open', !!S.panel);
  document.querySelectorAll('.or-chip[data-panel]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.panel === S.panel)));
  const a = S.answer;
  if (!panel || !a) { el.side.innerHTML = ''; return; }
  if (panel === 'sources') {
    el.side.innerHTML = `<h3>${ic('sources')}Key sources (${a.sources.length})</h3>${a.sources.length ? a.sources.map((s) => {
      const link = s.src === 'vault/ZEUS Brain' ? '../graph.html' : /business\/decisions\.json$/.test(s.src) ? '../../business/' : '';
      const inner = `${ic('file')}<span class="dp-grow"><code>${esc(s.src)}</code><small>${esc(s.label)} · ${plural(s.records, 'record')}${s.newest ? ` · newest ${esc(OC.fmtDay(s.newest))}` : ''}</small></span>`;
      return link ? `<a class="or-srcrow" href="${link}">${inner}${ic('open')}</a>` : `<div class="or-srcrow">${inner}</div>`;
    }).join('') : '<p class="or-note">No source file: this answer rests on ORACLE’s own counts.</p>'}
    <p class="or-note">Every line above the groups is cut from these files; ORACLE adds only counts.</p>`;
  } else if (panel === 'trace') {
    el.side.innerHTML = `<h3>${ic('trace')}Trace evidence</h3><ol>${a.trace.map((t) => `<li><b>${esc(t.step)}</b> · ${esc(t.detail)}</li>`).join('')}</ol>
      <p class="or-note">These are the steps ORACLE really ran for this question, with their real counts.</p>`;
  } else {
    const C = S.corpus, src = (C.sources || []);
    const ex = C.extras || { present: [], missing: [] };
    el.side.innerHTML = `<h3>${ic('shield')}Search authorized</h3>
      <p class="or-note" style="margin:0 0 6px">ORACLE searches only Olympus’s own records, on this phone: no web search, no paid service, no AI model.</p>
      ${src.length ? src.map((s) => `<div class="or-srcrow">${ic('file')}<span class="dp-grow"><code>${esc(s.where)}</code><small>${esc(s.label)} · ${plural(s.records, 'record')}${s.newest ? ` · newest ${esc(OC.fmtDay(s.newest))}` : ' · undated'}</small></span></div>`).join('')
        : '<p class="or-note">The full index is still loading: only the newest records are searchable yet.</p>'}
      ${ex.present.map((p) => `<div class="or-srcrow">${ic('file')}<span class="dp-grow"><code>dp/data/${esc(p.name)}.json</code><small>${esc(OC.EXTRAS[p.name])} · ${plural(p.records, 'record')}${p.asof ? ` · as of ${esc(p.asof)}` : ''}</small></span></div>`).join('')}
      ${ex.missing.length ? `<p class="or-note">Not on the site yet (built by other Data Port workspaces), so not searched: ${ex.missing.map((n) => `${esc(OC.EXTRAS[n])}`).join(', ')}.</p>` : ''}
      ${S.extras ? '' : '<p class="or-note">Checking the other Data Port files…</p>'}`;
  }
}

// ---------------------------------------------------------------------------------------------------- asking
async function ask(q, opts = {}) {
  q = String(q || '').trim();
  if (!q) return null;
  el.q.value = q;
  const pq = OC.parseQuery(q, TODAY);
  if (!S.full && (pq.intent !== 'briefing' || !S.corpus)) {
    el.lead.hidden = false; el.lead.textContent = 'Loading the full index…';
    await S.fullP;
  }
  if (!S.corpus) return null;
  const a = OC.ask(S.corpus, q, { today: TODAY, clock: () => performance.now() });
  render(a);
  S.asks++;
  document.querySelectorAll('#orSq button').forEach((b) => b.setAttribute('aria-current', String(b.textContent === q)));
  if (opts.url !== false) { try { history.replaceState(null, '', `?q=${encodeURIComponent(q)}${FROM ? `&from=${FROM}` : ''}`); } catch (e) { /* file view */ } }
  if (a.intent === 'assignment' && opts.sheet !== false) openSheet();
  return a;
}
document.getElementById('orAsk').addEventListener('submit', (e) => { e.preventDefault(); el.q.blur(); ask(el.q.value); });
document.getElementById('orSq').addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  ask(b.textContent);
  document.getElementById('orAsk').scrollIntoView({ behavior: anim() ? 'smooth' : 'auto', block: 'start' });
});
document.querySelector('.or-chips').addEventListener('click', (e) => {
  const b = e.target.closest('.or-chip');
  if (!b) return;
  if (b === el.focus) {
    S.focusZoom = !S.focusZoom;
    el.focus.setAttribute('aria-pressed', String(S.focusZoom)); el.fit.setAttribute('aria-pressed', String(S.focusZoom));
    G.sel = -1; el.pick.classList.remove('on'); markChips();
    animateTo('view'); sendFocus();
    if (!isWide()) el.graph.scrollIntoView({ behavior: anim() ? 'smooth' : 'auto', block: 'start' });
    return;
  }
  S.panel = S.panel === b.dataset.panel && !isWide() ? null : b.dataset.panel;
  renderSide();
});
el.fit.addEventListener('click', () => el.focus.click());
// the chip row scrolls sideways on a narrow phone: a soft fade on the right edge while more chips are out of view
const chipRow = document.querySelector('.or-chips');
const chipFade = () => chipRow.classList.toggle('more', chipRow.scrollLeft + chipRow.clientWidth < chipRow.scrollWidth - 2);
chipRow.addEventListener('scroll', chipFade, { passive: true });
new ResizeObserver(chipFade).observe(chipRow);
el.groups.addEventListener('click', (e) => {
  const more = e.target.closest('[data-more]');
  if (more) { const g = more.dataset.more; el.groups.querySelector(`[data-rest="${g}"]`).hidden = false; more.parentElement.remove(); return; }
  const node = e.target.closest('[data-node]');
  if (node) { focusNote(node.dataset.node); return; }
  const show = e.target.closest('[data-show]');
  if (show) { focusNote(show.dataset.show.split('\n')[0]); return; }
  const gh = e.target.closest('.or-gh');
  if (gh) { const sec = gh.parentElement, open = !sec.classList.contains('open'); sec.classList.toggle('open', open); gh.setAttribute('aria-expanded', String(open)); return; }
  const ib = e.target.closest('.or-ib');
  if (ib && ib.tagName === 'BUTTON') { const li = ib.parentElement, open = !li.classList.contains('open'); li.classList.toggle('open', open); ib.setAttribute('aria-expanded', String(open)); }
});
el.rel.addEventListener('click', (e) => {
  const b = e.target.closest('.or-node');
  if (b) focusNote(b.dataset.node);
});
function focusNote(id) {
  if (!id) { selectNode(-1); return; }
  const n = S.corpus && S.corpus.noteById.get(id);
  if (!n) return;
  if (!G.focusIdx.includes(n.i)) { G.focusIdx = G.focusIdx.concat([n.i]); }
  selectNode(n.i);
  if (!isWide()) el.graph.scrollIntoView({ behavior: anim() ? 'smooth' : 'auto', block: 'start' });
}

// ---------------------------------------------------------------------------------------------------- research assignment (bridge file)
function current() {
  const a = S.answer || {};
  const title = el.sheet.querySelector('#orAT'), qq = el.sheet.querySelector('#orAQ');
  return OC.assignment({ to: S.to, title: title ? title.value : a.q, question: qq ? qq.value : a.q, evidence: a.nodes || [], created: TODAY });
}
function openSheet() {
  const a = S.answer || { q: el.q.value, nodes: [] };
  const q = a.q || el.q.value;
  const topic = q.replace(/^(please )?(prepare|write|make)( me)? (a |an )?research (assignment|task)( on| about| for)?\s*/i, '').trim() || q;
  el.sheet.innerHTML = `<div class="or-sheethead"><h2 id="orSheetT">Research assignment</h2><button class="or-ibtn" type="button" data-close aria-label="Close">${ic('close')}</button></div>
    <label>For</label><div class="or-seg" role="group" aria-label="Who does it">
      <button type="button" data-to="claude" aria-pressed="${S.to === 'claude'}">Claude</button><button type="button" data-to="chatgpt" aria-pressed="${S.to === 'chatgpt'}">ChatGPT</button></div>
    <label for="orAT">Title</label><input id="orAT" value="${esc(topic.charAt(0).toUpperCase() + topic.slice(1))}">
    <label for="orAQ">Question</label><textarea id="orAQ">${esc(q)}</textarea>
    <label>Evidence</label><p class="or-ev" id="orAE">${(a.nodes || []).length ? `${plural(a.nodes.length, 'vault note')} this answer stands on (their graph ids)` : 'No vault note in this answer: the file carries an empty evidence list.'}</p>
    <pre class="or-json" id="orAJ"></pre>
    <p class="or-honest" id="orAH"></p>
    <div class="or-sheetacts"><button class="dp-btn" type="button" data-act="copy">${ic('copy')}Copy</button><button class="dp-btn" type="button" data-act="share">${ic('share')}Share</button><button class="dp-btn primary" type="button" data-act="download">${ic('download')}Download</button></div>
    <p class="or-done" id="orAD" role="status"></p>`;
  refreshSheet();
  el.sheet.classList.add('open');
  el.sheet.querySelector('#orAT').focus({ preventScroll: true });
}
function refreshSheet() {
  const j = current();
  el.sheet.querySelector('#orAJ').textContent = JSON.stringify(j, null, 2);
  el.sheet.querySelector('#orAH').textContent = S.to === 'claude'
    ? 'This page sends nothing by itself. Download or share the file and add it to handoff/inbox/ in the Olympus repo (GitHub app: Add file, Upload), or paste it into your Claude chat. Claude picks it up at the start of its next session.'
    : 'This page sends nothing by itself. Copy it into ChatGPT (or share the file to the ChatGPT app). To give it to Claude as well, add the file to handoff/inbox/ in the Olympus repo; Claude picks it up at the start of its next session.';
  el.sheet.querySelectorAll('[data-to]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.to === S.to)));
}
el.sheet.addEventListener('input', () => refreshSheet());
el.sheet.addEventListener('click', async (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  const done = (t) => { const d = el.sheet.querySelector('#orAD'); if (d) d.textContent = t; };
  if (b.hasAttribute('data-close')) { el.sheet.classList.remove('open'); return; }
  if (b.dataset.to) { S.to = b.dataset.to; refreshSheet(); return; }
  const j = current(), text = JSON.stringify(j, null, 2), name = OC.assignmentName(j);
  if (b.dataset.act === 'copy') {
    try { await navigator.clipboard.writeText(text); done('Copied.'); } catch (err) {
      const t = h('textarea', { style: 'position:fixed;opacity:0' }); t.value = text; document.body.append(t); t.select();
      try { document.execCommand('copy'); done('Copied.'); } catch (e2) { done('Copy is blocked here: use Download.'); } t.remove();
    }
  } else if (b.dataset.act === 'share') {
    try {
      const file = typeof File === 'function' ? new File([text], name, { type: 'application/json' }) : null;
      if (file && navigator.canShare && navigator.canShare({ files: [file] })) await navigator.share({ files: [file], title: j.title });
      else if (navigator.share) await navigator.share({ title: j.title, text });
      else { done('This browser cannot share: use Copy or Download.'); return; }
      done('Shared.');
    } catch (err) { done(err && err.name === 'AbortError' ? '' : 'Sharing did not work: use Copy or Download.'); }
  } else if (b.dataset.act === 'download') {
    const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
    const aEl = h('a', { href: url, download: name }); document.body.append(aEl); aEl.click(); aEl.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    done(`Saved ${name}.`);
  }
});
document.getElementById('orAssign').addEventListener('click', () => openSheet());
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && el.sheet.classList.contains('open')) el.sheet.classList.remove('open'); });

// ---------------------------------------------------------------------------------------------------- voice (../../jarvis/tts.js)
// The phone's voice (speechSynthesis) gives no audio data, so then there is no waveform, only "Speaking". A waveform is drawn only
// from a real AnalyserNode when a reply plays through an <audio> element (tts.js's Audio hook below).
let TTS = null, speaker = null;
const hasSynth = typeof speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined';
if (hasSynth) import('../../jarvis/tts.js').then((m) => { TTS = m; }).catch(() => { el.speak.hidden = true; });
else el.speak.hidden = true;
const wave = { ac: null, an: null, raf: 0 };
function AnalysedAudio(url) {
  const a = new Audio(url);
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) {
      wave.ac = wave.ac || new AC();
      const src = wave.ac.createMediaElementSource(a), an = wave.ac.createAnalyser();
      an.fftSize = 512; src.connect(an); an.connect(wave.ac.destination); wave.an = an;
      a.addEventListener('playing', drawWave); a.addEventListener('ended', stopWave); a.addEventListener('pause', stopWave);
    }
  } catch (e) { wave.an = null; }
  return a;
}
function drawWave() {
  if (!wave.an) return;
  el.wave.classList.add('on');
  const x = el.wave.getContext('2d'), buf = new Uint8Array(wave.an.fftSize);
  const step = () => {
    wave.an.getByteTimeDomainData(buf);
    x.clearRect(0, 0, 144, 48); x.strokeStyle = '#8dd7ea'; x.lineWidth = 2; x.beginPath();
    for (let i = 0; i < buf.length; i++) { const X = (i / (buf.length - 1)) * 144, Y = 24 + ((buf[i] - 128) / 128) * 22; if (i) x.lineTo(X, Y); else x.moveTo(X, Y); }
    x.stroke();
    wave.raf = requestAnimationFrame(step);
  };
  cancelAnimationFrame(wave.raf); step();
}
function stopWave() { cancelAnimationFrame(wave.raf); el.wave.classList.remove('on'); }
function setSpeaking(on) {
  S.speaking = on;
  el.speak.setAttribute('aria-pressed', String(on));
  el.speak.setAttribute('aria-label', on ? 'Stop reading' : 'Read the answer aloud');
  el.speak.firstElementChild.innerHTML = ic(on ? 'stop' : 'speak');
  el.vstate.textContent = on ? 'Speaking' : '';
  el.vstate.classList.toggle('on', on && !S.listening);
  if (!on) stopWave();
}
el.speak.addEventListener('click', () => {
  if (S.speaking) { try { speaker && speaker.cancel(); } catch (e) { /* gone */ } setSpeaking(false); return; }
  if (!S.answer) return;
  if (!TTS) { el.vstate.textContent = 'Voice loading…'; el.vstate.classList.add('on'); setTimeout(() => { if (!S.speaking) el.vstate.classList.remove('on'); }, 1500); return; }
  if (!speaker) speaker = TTS.createSpeaker({ Audio: AnalysedAudio });
  setSpeaking(true);
  speaker.speak(S.answer.speech, { onstart: () => setSpeaking(true), onend: () => setSpeaking(false), onstall: () => setSpeaking(false) });
});
// voice input only where the phone has speech recognition (as Jarvis's voice mode uses it); otherwise the mic stays hidden
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SR) {
  el.mic.hidden = false;
  let rec = null;
  const off = () => { S.listening = false; el.mic.setAttribute('aria-pressed', 'false'); el.vstate.classList.remove('on'); rec = null; };
  el.mic.addEventListener('click', () => {
    if (rec) { try { rec.stop(); } catch (e) { /* stopped */ } off(); return; }
    try {
      rec = new SR(); rec.lang = 'en-US'; rec.interimResults = true; rec.maxAlternatives = 1;
      rec.onresult = (e) => {
        let t = '', fin = false;
        for (let i = 0; i < e.results.length; i++) { t += e.results[i][0].transcript; if (e.results[i].isFinal) fin = true; }
        el.q.value = t;
        if (fin && t.trim()) { off(); ask(t); }
      };
      rec.onerror = () => off(); rec.onend = () => off();
      rec.start();
      S.listening = true; el.mic.setAttribute('aria-pressed', 'true'); el.vstate.textContent = 'Listening…'; el.vstate.classList.add('on');
    } catch (e) { off(); }
  });
}

// ---------------------------------------------------------------------------------------------------- start
const EXTRA_NAMES = Object.keys(OC.EXTRAS);
async function loadExtras() {
  const docs = await Promise.all(EXTRA_NAMES.map((n) => load(n)));
  const extras = {};
  EXTRA_NAMES.forEach((n, i) => { extras[n] = docs[i]; });
  S.extras = extras;
  S.corpus = OC.buildCorpus({ index: S.index, kgraph: S.kg, briefing: S.brief, extras });
  renderSide();
}
async function start() {
  startFrame();
  const [brief, kg] = await Promise.all([load('briefing'), load('../kgraph.json')]);
  S.brief = brief; S.kg = kg;
  if (kg && Array.isArray(kg.n)) graphInit(kg); else { el.gload.textContent = 'The knowledge graph (kgraph.json) is not available.'; el.gload.hidden = false; }
  if (S.mode === 'loading' && !S.kgReady) setMode('loading');
  S.corpus = OC.buildCorpus({ kgraph: kg, briefing: brief });
  S.fullP = load('oracle_index').then((idx) => {
    S.index = idx;
    if (idx) S.corpus = OC.buildCorpus({ index: idx, kgraph: kg, briefing: brief });
    S.full = true;
  });
  const first = QS.get('q') || DEFAULT_Q;
  if (OC.parseQuery(first, TODAY).intent === 'briefing' && brief) await ask(first, { url: false, sheet: false });
  await S.fullP;
  if (!S.answer || first !== S.answer.q || S.index) await ask(first, { url: false, sheet: false });
  el.lead.hidden = !S.answer || !S.answer.lead;
  if (!S.index) { el.lead.hidden = false; el.lead.textContent = 'The search index (dp/data/oracle_index.json) is not available: only the newest records are shown.'; }
  document.getElementById('orSrcLine').innerHTML = sourceLine(['dp/data/oracle_index.json', 'dp/data/briefing.json', 'kgraph.json'], S.index ? S.index.asof : (brief && brief.asof));
  S.ready = true;
  (window.requestIdleCallback || ((f) => setTimeout(f, 400)))(() => loadExtras());
}
addEventListener('resize', () => { if (S.answer) renderSide(); });
start();

window.ORACLE = {
  ready: () => S.ready,
  ask: (q) => ask(q),
  answer: () => S.answer && { q: S.answer.q, intent: S.answer.intent, label: S.answer.label, records: S.answer.records, counts: S.answer.counts,
    groups: Object.fromEntries(OC.GROUPS.map((g) => [g.key, S.answer.groups[g.key].map((x) => ({ text: x.text, id: x.doc ? x.doc.id : null, src: x.doc ? x.doc.src : null, records: x.records }))])),
    nodes: S.answer.nodes.slice(), noteIds: S.answer.noteIds.slice(), edges: S.answer.edges.slice(), sources: S.answer.sources.slice(), trace: S.answer.trace.slice(), speech: S.answer.speech, ms: S.answer.ms },
  graph: () => ({ mode: S.mode, kgReady: S.kgReady, offMap: (S.offMap || []).length, legend: el.legend.textContent, notes: G.notes.length, links: G.e.length / 2, focus: G.focusIdx.map((i) => G.notes[i].nid), labels: G.labels.map((i) => G.notes[i].nid), sel: G.sel >= 0 ? G.notes[G.sel].nid : null }),
  corpus: () => S.corpus && { N: S.corpus.N, full: S.corpus.full, extras: S.corpus.extras, asof: S.corpus.asof },
  extrasLoaded: () => !!S.extras,
  assignment: () => (el.sheet.classList.contains('open') ? current() : null),
  openAssignment: () => openSheet(),
};
