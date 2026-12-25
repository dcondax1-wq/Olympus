// QUANT TERMINAL · 3D FLOW (night-1221-flow3d). Loaded by terminal.js with import() the first time "3D Flow" is opened.
// Three views of the SAME numbers the 2D chart draws (window.__tq.S): Skyline (every footprint cell a block, depth = volume,
// colour = who won it), Canyon (price flows down a river, walls = the resting book on the PC's live link, else traded volume at
// each price building up through the day), Terrain (the session as a landscape of volume, VWAP a light ribbon over it).
// Nothing is invented: no illustrative trades, no decorative noise on the data. Read only; text set with textContent only.
// REPLAY (12-25): the whole recorded session is built once; a clip plane moves with the play head, so the day comes in as one steady sweep
// of light with no rebuild in between. The numbers beside it are always those of the last finished 5-minute bar.
// The 3D view always stays dark (owner rule), also in light mode. Rendering runs inside terminal.js' one rAF loop (tick()).
import * as THREE from '../jarvis/three.module.min.js';
import { EffectComposer } from '../olympus/three-addons/EffectComposer.js';
import { RenderPass } from '../olympus/three-addons/RenderPass.js';
import { UnrealBloomPass } from '../olympus/three-addons/UnrealBloomPass.js';

THREE.ColorManagement.enabled = false;
const ICE = 0x7fd6ff, ICE2 = 0x36a8e6, RED = 0xff4a5c, GRN = 0x22d07d, WHITE = 0xffffff;
const HEX = { ice: '#7fd6ff', ice2: '#36a8e6', red: '#ff4a5c', grn: '#22d07d', white: '#f3f8fc' };
const VIEWS = ['skyline', 'canyon', 'terrain'];
const NAMES = { skyline: 'Skyline', canyon: 'Canyon', terrain: 'Terrain' };
const C = (hex, k = 1) => new THREE.Color(hex).multiplyScalar(k);
const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const el = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e; };

/** feature test without touching the page: true when this browser can make a WebGL context */
export function supported() {
  try { const c = document.createElement('canvas'); return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl'))); } catch (e) { return false; }
}

/**
 * mount(host, api) -> controller or null (no WebGL).
 * api: { S, T, reduced, onView(view), onFail(why) }
 */
export function mount(host, api) {
  const S = api.S, T = api.T, REDUCED = !!api.reduced;
  let R;
  const canvas = el('canvas', 'tq-gl');
  canvas.setAttribute('aria-label', '3D order-flow view');
  try {
    R = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: false });
  } catch (e) { return null; }
  if (!R || !R.getContext()) return null;
  host.appendChild(canvas);
  R.outputColorSpace = THREE.LinearSRGBColorSpace; R.toneMapping = THREE.NoToneMapping; R.setClearColor(0x000000, 1); R.localClippingEnabled = true;
  const head = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e6);   // keeps x <= constant: everything after the play head is not drawn yet

  // ------------------------------------------------------------------ overlay: view buttons, labels, HUD, the honest line
  const ui = el('div', 'tq-3d', host);
  const labLayer = el('div', 'tq-3labs', ui);
  const bar = el('div', 'tq-3views', ui); bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', '3D view');
  const vbtn = {};
  VIEWS.forEach(v => { const b = el('button', '', bar, NAMES[v]); b.type = 'button'; b.setAttribute('data-v', v); b.addEventListener('click', () => setView(v, true)); vbtn[v] = b; });
  const hud = el('div', 'tq-3hud', ui);
  const hudTxt = el('div', 'tq-3ht', hud);
  const hudN = el('b', '', hudTxt, '–'), hudS = el('small', '', hudTxt, 'CVD');
  const meter = el('div', 'tq-3meter', hudTxt), meterI = el('i', '', meter);
  const hudM = el('small', 'tq-3mt', hudTxt, '');
  const honest = el('p', 'tq-3line', hud, '');

  // ------------------------------------------------------------------ renderer, camera, bloom
  const scene = new THREE.Scene(); scene.fog = new THREE.FogExp2(0x000000, 0.0065);
  const cam = new THREE.PerspectiveCamera(40, 1, 0.1, 700);
  let W = 0, H = 0, PHONE = false, DPR = 1, Q = 2;   // Q: the sharpness cap, stepped down only when frames come late
  const rt = new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, samples: R.capabilities.isWebGL2 ? 4 : 0 });
  const comp = new EffectComposer(R, rt);
  comp.addPass(new RenderPass(scene, cam));
  const bloom = new UnrealBloomPass(new THREE.Vector2(16, 16), 0.9, 0.55, 0.42);
  comp.addPass(bloom);
  let lost = false;
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; if (api.onFail) api.onFail('The 3D view lost its graphics context: showing the chart.'); });

  function fit() {
    const r = host.getBoundingClientRect(), w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    const d = Math.min(Q, Math.min(2, window.devicePixelRatio || 1));
    if (w === W && h === H && d === DPR) return false;
    W = w; H = h; DPR = d; PHONE = W < 600;
    R.setPixelRatio(DPR); R.setSize(W, H, false); comp.setPixelRatio(DPR); comp.setSize(W, H); bloom.resolution.set(W, H);
    lift = -1; cam.aspect = W / H; cam.updateProjectionMatrix();
    return true;
  }

  // ------------------------------------------------------------------ shared textures + persistent moving parts
  const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, '#fff'); gr.addColorStop(.18, 'rgba(255,255,255,.85)'); gr.addColorStop(.45, 'rgba(255,255,255,.22)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const sprite = (hex, k, o) => new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: C(hex, k), transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false }));
  // the light at the play head / the last traded price
  const comet = new THREE.Group(); scene.add(comet);
  const cCore = sprite(WHITE, 1.7, 1), cHalo = sprite(ICE, .7, .55); cCore.scale.setScalar(2.2); cHalo.scale.setScalar(4.4); comet.add(cCore, cHalo);
  const cPos = new THREE.Vector3(); let cPx = null;
  // shockwaves: one ring for each new big print on the tape
  const ringG = new THREE.RingGeometry(.86, 1, 72);
  const shocks = [];
  for (let k = 0; k < 18; k++) { const m = new THREE.Mesh(ringG, new THREE.MeshBasicMaterial({ color: C(ICE, 1.6), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); m.visible = false; m.userData.age = 9; scene.add(m); shocks.push(m); }

  // ------------------------------------------------------------------ the world (rebuilt from the data, old geometry disposed)
  let world = null, labels = [], M = null, view = VIEWS[0], builtKey = '', builtAt = 0;
  const DISPOSE = o => { if (o.geometry && o.geometry !== ringG) o.geometry.dispose(); const m = o.material; if (m) (Array.isArray(m) ? m : [m]).forEach(x => x.dispose()); };
  function clearWorld() {
    if (world) { world.traverse(DISPOSE); scene.remove(world); }
    world = null;
    labels.forEach(l => l.el.remove()); labels = [];
  }
  const add = m => (world.add(m), m);
  const glow = (pos, s, hex, k = 1, o = 1) => { const sp = sprite(hex, k, o); sp.position.copy(pos); sp.scale.setScalar(s); return add(sp); };
  const tube = (pts, r, hex, k = 1, o = 1) => pts.length < 2 ? null : add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, false, 'catmullrom', .18), Math.max(60, pts.length * 6), r, 8, false),
    new THREE.MeshBasicMaterial({ color: C(hex, k), transparent: o < 1, opacity: o, blending: o < 1 ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: o >= 1 })));
  const line = (pts, hex, o = 1) => pts.length < 2 ? null : add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: hex, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false })));
  const box = (w, h, d, pos, hex, k = 1, o = 1) => { const m = add(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: C(hex, k), transparent: o < 1, opacity: o, blending: o < 1 ? THREE.AdditiveBlending : THREE.NormalBlending, depthWrite: o >= 1 }))); m.position.copy(pos); return m; };
  const plane = (w, h, hex, k, o) => add(new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: C(hex, k), transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })));
  const label = (text, pos, color, cls, prio) => labels.push({ text, pos, color, cls: cls || 'tq-3lab', prio: prio || 0, el: null, w: 0 });
  // the data snapshot every view maps the same way: X(i) = (i - n/2) * XS, Y(p) = (p - mid) * 42 / (hi - lo)
  function snapshot() {
    const film = S.mode === 'replay' && S.full && S.full.V.length ? S.full : null, all = film ? film.V : S.V || [], B = all.slice(-140), n = B.length;
    if (!n) return null;
    const off = all.length - n, bk = (S.prof && S.prof.bucket) || S.bucket || 2;
    let lo = 1e9, hi = -1e9, vmax = 0, cells = 0;
    B.forEach(b => { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); (b.cells || []).forEach(c => { vmax = Math.max(vmax, c[1] + c[2]); cells++; }); });
    if (!film && S.last != null) { lo = Math.min(lo, S.last); hi = Math.max(hi, S.last); }
    const pad = Math.max(6, (hi - lo) * .08); lo -= pad; hi += pad;
    const mid = (lo + hi) / 2, KY = 42 / Math.max(1, hi - lo), XS = n < 78 ? 78 / n : 1;   // a short session (replay start, 1h bars) still fills the same stage
    const vw = ((film ? film.vw : S.vw) || []).slice(off), last = B[n - 1];
    const lvls = (S.levels || []).filter(l => l && l.px > lo + 3 && l.px < hi - 3);
    return { B, n, off, bk, lo, hi, mid, KY, XS, vw, vmax: Math.max(1, vmax), cells, film, poc: film ? film.poc.slice(off) : null, last, lvls, X: i => (i - n / 2) * XS, Y: p => (p - mid) * KY, prof: S.prof };
  }
  const lvColor = l => l.side === 'high' ? RED : GRN, lvHex = l => l.side === 'high' ? HEX.red : HEX.grn;
  const lvName = l => (String(l.k || l.name || '').toUpperCase() + ' ' + T.fmt(l.px, 2)).trim();

  // ---------------------------------------------------------------- SKYLINE
  function skyline(D) {
    const { B, n, bk, X, Y, KY, XS, vw, vmax, lo, hi, mid } = D;
    if (D.cells) {
      const g = new THREE.BoxGeometry(.66 * XS, bk * KY * .82, 1); g.translate(0, 0, -.5);
      const im = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: 0xffffff, side: THREE.DoubleSide }), D.cells);
      const Mx = new THREE.Matrix4(), col = new THREE.Color(), dim = new THREE.Color(0x0b1826), ice = new THREE.Color(ICE), red = new THREE.Color(RED);
      let k = 0;
      B.forEach((b, i) => (b.cells || []).forEach(c => {
        const v = c[1] + c[2], f = Math.sqrt(v / vmax), r = (c[1] - c[2]) / Math.max(1, v), s = Math.min(1, Math.abs(r) * 2.4);
        Mx.makeScale(1, 1, Math.max(.12, f * 10)); Mx.setPosition(X(i), Y(c[0] + bk / 2), 0); im.setMatrixAt(k, Mx);
        col.copy(dim).lerp(r >= 0 ? ice : red, .22 + .78 * s).multiplyScalar(.3 + 1.3 * f);
        if (Math.abs(r) > .45 && v > vmax * .1) col.multiplyScalar(1.9);
        im.setColorAt(k++, col);
      }));
      add(im);
    } else {   // a feed without footprint cells: price-only bars, said so in the honest line
      B.forEach((b, i) => box(.5 * XS, Math.max(.06, (b.h - b.l) * KY), .5, V3(X(i), Y((b.h + b.l) / 2), -.25), b.c >= b.o ? ICE : RED, .9));
    }
    B.forEach((b, i) => line([V3(X(i), Y(b.l), .05), V3(X(i), Y(b.h), .05)], 0x3a5672, .5));
    const closes = B.map((b, i) => V3(X(i), Y(b.c), .5));
    tube(closes, .08, WHITE, 1.5); tube(closes, .32, ICE, 1, .16);
    const vp = []; B.forEach((b, i) => { if (vw[i]) vp.push(V3(X(i), Y(vw[i].vw), .35)); }); tube(vp, .06, ICE2, 1.4);
    [1, -1].forEach(sd => line(B.map((b, i) => vw[i] ? V3(X(i), Y(vw[i].vw + sd * vw[i].sd), .3) : null).filter(Boolean), ICE2, .35));
    vwapLab(D, (i, p) => V3(X(i) + 1.2, Y(p), .35));
    const pr = D.prof;
    if (D.film) pocPath(D, (i, p) => V3(X(i), Y(p), .25), 1.2);
    else if (pr && pr.poc != null && pr.poc > lo && pr.poc < hi) {
      box(X(n) - X(-3), .05, .05, V3((X(n) + X(-3)) / 2, Y(pr.poc + bk / 2), .25), WHITE, 1.3); label('POC ' + T.fmt(pr.poc, 2), V3(X(n - 1) + 1.2, Y(pr.poc + bk / 2), .25), HEX.white, null, 2);
      const va = plane(X(n + 3) - X(-3), Math.max(.1, (Math.min(hi, pr.vah) - Math.max(lo, pr.val)) * KY), 0x0e4a78, 1, .35); va.position.set((X(n + 3) + X(-3)) / 2, Y((Math.min(hi, pr.vah) + Math.max(lo, pr.val)) / 2), -11);
    }
    const step = (hi - lo) > 160 ? 50 : (hi - lo) > 60 ? 25 : 10;
    for (let p = Math.ceil(lo / step) * step; p < hi; p += step) { { const gl = line([V3(X(-3), Y(p), -11), V3(X(n + 2), Y(p), -11)], 0x1a3550, .7); if (gl) gl.userData.still = true; } label(T.fmt(p, 0), V3(X(n + 2), Y(p), -11), '', 'tq-3ax', -1); }
    D.lvls.forEach(l => { const c = lvColor(l); box(X(n + 4) - X(-4), .045, .045, V3((X(n + 4) + X(-4)) / 2, Y(l.px), .7), c, 1.6);
      const pl = plane(X(n + 4) - X(-4), 11, c, .5, .05); pl.rotation.x = Math.PI / 2; pl.position.set((X(n + 4) + X(-4)) / 2, Y(l.px), -4.8);
      label(lvName(l), V3(X(0) - 3.5, Y(l.px), .7), lvHex(l), null, 1); });
    bigBars(D, (i, b) => V3(X(i), Y(b.c), .8), 'torus');
    nowBeam(V3(X(n - 1), Y(mid), -5), 42 + 6, 'y');
    const grid = new THREE.GridHelper(Math.max(80, X(n) - X(0) + 40), 60, 0x0e2a44, 0x07131f); grid.position.set(0, Y(lo) - .5, -2); grid.userData.still = true; add(grid);
    M = { up: V3(0, 1, 0), at: (i, p, h) => V3(X(i), Y(p), .55 + (h || 0)), ringRot: null, plane: 'xy' };
    return PHONE ? { fov: 50, pos: V3(X(n - 1) + 4, Y(mid) + 8, 74), tgt: V3(X(n - 1) - 15, Y(mid), -4) }
      : { fov: 38, pos: V3(X(n) + 6, Y(mid) + 15, 58), tgt: V3(X(n * .53), Y(mid) - 2, -4) };
  }

  /** a fixed text that keeps its place, or in a replay waits beside the play head until its place has been reached */
  const riding = (D, text, x, at, color, prio) => labels.push({ dyn: () => [text, at(D.film ? Math.min(x, headX - 6) : x)], text: '', color, cls: 'tq-3lab', prio, el: null, w: 0 });
  // labels whose number belongs to the bar at the play head (live: the newest bar)
  function vwapLab(D, at) { if (!D.vw.some(Boolean)) return; labels.push({ dyn: i => D.vw[i] && ['VWAP ' + T.fmt(D.vw[i].vw, 2), at(i, D.vw[i].vw)], text: '', color: HEX.ice2, cls: 'tq-3lab', prio: 2, el: null, w: 0 }); }
  /** replay: the volume point of control as it stood after each bar, not the final one drawn back over the day */
  function pocPath(D, at, dx) {
    const pts = []; D.poc.forEach((p, i) => { if (p == null) return; if (i && D.poc[i - 1] != null && D.poc[i - 1] !== p) pts.push(at(i, D.poc[i - 1])); pts.push(at(i, p)); });
    line(pts, 0xf3f8fc, .75);
    labels.push({ dyn: i => D.poc[i] != null && ['POC ' + T.fmt(D.poc[i], 0), at(i, D.poc[i]).add(V3(dx, 0, 0))], text: '', color: HEX.white, cls: 'tq-3lab', prio: 1.5, el: null, w: 0 });
  }

  // the largest delta bars of the session: rings where they closed
  function bigBars(D, at, kind) {
    const { B } = D;
    const hasBig = B.some(b => b.big), top = B.map((b, i) => [Math.abs(hasBig ? b.big || 0 : b.d || 0), i]).filter(r => r[0] > 0).sort((a, z) => z[0] - a[0]).slice(0, hasBig ? 5 : 3).map(r => r[1]);
    top.forEach(i => { const b = B[i], c = ((hasBig ? b.big : b.d) || 0) >= 0 ? ICE : RED, p = at(i, b);
      [.7, 1.3].forEach((r, k) => {
        const g = kind === 'torus' ? new THREE.TorusGeometry(r, .035 - k * .008, 8, 64) : new THREE.RingGeometry(r, r + .06, 64);
        const m = add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: C(c, 1.6), transparent: true, opacity: [.95, .5, .22][k], blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })));
        m.position.copy(p); if (kind === 'flat') m.rotation.x = -Math.PI / 2;
      });
      glow(p, 2.2, c, 1.2, .8); });
  }
  // a thin curtain of light at the play head / the newest bar: "now"
  let beam = null;
  function nowBeam(pos, h, axis) {
    const g = new THREE.PlaneGeometry(.18, h), m = new THREE.MeshBasicMaterial({ color: C(ICE, 1.2), transparent: true, opacity: .12, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    const b = add(new THREE.Mesh(g, m)); b.position.copy(pos); if (axis === 'z') b.rotation.x = Math.PI / 2;
    b.userData.still = true; beam = b; b.position.z = pos.z;
  }

  // ---------------------------------------------------------------- CANYON
  function bookCols(D, NP) {   // live only: the PC's resting book snapshots mapped onto the bar columns (summed into the cells)
    const books = (S.mode === 'live' && Array.isArray(S.books)) ? S.books : [];
    if (books.length < 2) return null;
    const { B, n, lo, bk } = D, tfS = (S.tf || 5) * 60, cols = new Array(n).fill(null);
    let j = 0;
    for (let i = 0; i < n; i++) {
      const end = B[i].t + tfS; while (j + 1 < books.length && books[j + 1].t <= end) j++;
      if (books[j].t > end || books[j].t < B[i].t - tfS * 2) continue;
      const row = new Float32Array(NP); books[j].l.forEach(q => { const k = Math.floor((+q[0] - lo) / bk); if (k >= 0 && k < NP) row[k] += +q[1] || 0; });
      cols[i] = row;
    }
    return cols.some(Boolean) ? cols : null;
  }
  /** baked light: one soft key light over the surface, so ridges and walls read as solid */
  function light(geo, cols, lx, ly, lz) {
    geo.computeVertexNormals(); const N = geo.attributes.normal, len = Math.hypot(lx, ly, lz);
    for (let v = 0; v < N.count; v++) { const d = Math.max(0, (N.getX(v) * lx + N.getY(v) * ly + N.getZ(v) * lz) / len), k = .3 + .95 * d * d; cols[v * 3] *= k; cols[v * 3 + 1] *= k; cols[v * 3 + 2] *= k; }
  }
  function canyon(D) {
    const { B, n, bk, lo, hi, mid, KY, X, Y, vw, last } = D;
    const NP = Math.max(4, Math.round((hi - lo) / bk));
    const book = bookCols(D, NP);
    // per-column heights: traded volume at each price up to that bar (the profile building through the day), or the book
    const cum = [], run = new Float32Array(NP);
    for (let i = 0; i < n; i++) {
      (B[i].cells || []).forEach(c => { const k = Math.floor((c[0] - lo) / bk); if (k >= 0 && k < NP) run[k] += c[1] + c[2]; });
      cum.push(book && book[i] ? book[i] : Float32Array.from(run));
    }
    const smooth = row => Float32Array.from(row, (v, k) => { let s = 0, w = 0; for (let d = -4; d <= 4; d++) { const j = k + d; if (j >= 0 && j < NP) { const g = Math.exp(-d * d / 6); s += row[j] * g; w += g; } } return s / w; });
    const SM = cum.map(smooth), all = []; SM.forEach(r => r.forEach(v => { if (v > 0) all.push(v); })); all.sort((a, z) => a - z);
    const smax = Math.max(1e-6, all.length ? all[Math.floor(all.length * .985)] : 1);   // the 98.5th percentile: one spike does not flatten the rest
    const cAt = x => { const f = Math.max(0, Math.min(n - 1, x)), i = Math.floor(f), j = Math.min(n - 1, i + 1); return B[i].c + (B[j].c - B[i].c) * (f - i); };
    const hAt = (fi, k) => { const i = Math.max(0, Math.min(n - 1, Math.round(fi))); return Math.min(1.25, SM[i][k] / smax); };
    const x0 = X(0) - 2, x1 = X(n - 1) + 6, segX = Math.min(260, Math.max(40, n * 3)), segY = Math.min(240, NP * 2);
    const geo = new THREE.PlaneGeometry(x1 - x0, NP * bk * KY, segX, segY), pos = geo.attributes.position, cols = new Float32Array(pos.count * 3);
    const ice = new THREE.Color(ICE), red = new THREE.Color(RED), dk = new THREE.Color(0x02060b), col = new THREE.Color();
    const cx = (x0 + x1) / 2;
    for (let v = 0; v < pos.count; v++) {
      const x = pos.getX(v) + cx, y = pos.getY(v), p = mid + y / KY, fi = x / D.XS + n / 2, c = cAt(fi), k = Math.max(0, Math.min(NP - 1, Math.floor((p - lo) / bk)));
      const valley = 1 - Math.exp(-Math.pow((p - c) / ((hi - lo) * .05), 2));
      const fade = !D.film && fi > n - 1 ? Math.max(0, 1 - (fi - (n - 1)) / 4) : 1;
      const h = Math.sqrt(hAt(fi, k)) * 6.5 * valley * fade;
      pos.setZ(v, h); const f = Math.min(1, h / 7);
      col.copy(dk).lerp(p > c ? red : ice, .15 + .85 * f).multiplyScalar(.26 + 1.05 * f); cols[v * 3] = col.r; cols[v * 3 + 1] = col.g; cols[v * 3 + 2] = col.b;
    }
    pos.needsUpdate = true; light(geo, cols, .45, .5, .74); geo.setAttribute('color', new THREE.BufferAttribute(cols, 3)); geo.translate(cx, Y(mid), 0);
    add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })));
    const river = B.map((b, i) => V3(X(i), Y(b.c), .35)); tube(river, .11, WHITE, 1.6); tube(river, .5, ICE, 1, .14);
    const vp = []; B.forEach((b, i) => { if (vw[i]) vp.push(V3(X(i), Y(vw[i].vw), 1.4)); }); tube(vp, .07, ICE2, 1.5, .9);
    vwapLab(D, (i, p) => V3(X(i) + .8, Y(p), 1.7));
    bigBars(D, (i, b) => V3(X(i), Y(b.c), .4), 'ring');
    D.lvls.forEach(l => { box(x1 - x0, .05, .05, V3(cx, Y(l.px), 3.2), lvColor(l), 1.5); riding(D, lvName(l), X(n * .55), x => V3(x, Y(l.px), 3.2), lvHex(l), 1); });
    riding(D, book ? 'Resting sell orders' : 'Volume above price', X(n * .62), x => V3(x, Y(hi - (hi - lo) * .12), 7), HEX.red, 0);
    riding(D, book ? 'Resting buy orders' : 'Volume below price', X(n * .4), x => V3(x, Y(lo + (hi - lo) * .2), 7), HEX.ice, 0);
    nowBeam(V3(X(n - 1), Y(mid), 4), 42, 'y');
    D.book = !!book;
    M = { up: V3(0, 0, 1), at: (i, p, h) => V3(X(i), Y(p), .6 + (h || 0)), plane: 'xy' };
    const ly = Y(last.c);
    return PHONE ? { fov: 52, pos: V3(X(n - 1) + 28, ly * .5 - 4, 50), tgt: V3(X(n - 1) - 17, ly * .5, 0) }
      : { fov: 46, pos: V3(X(n - 1) + 22, ly - 2, 38), tgt: V3(X(n * .3), ly + 1.5, 0) };
  }

  // ---------------------------------------------------------------- TERRAIN
  function terrain(D) {
    const { B, n, bk, lo, hi, mid, KY, X, Y, vw, XS, last } = D;
    const NP = Math.max(4, Math.round((hi - lo) / bk)), V = [];
    for (let i = 0; i < n; i++) V.push(new Float32Array(NP));
    B.forEach((b, i) => (b.cells || []).forEach(c => { const k = Math.floor((c[0] - lo) / bk); if (k >= 0 && k < NP) V[i][k] += c[1] + c[2]; }));
    const SV = V.map((row, i) => Float32Array.from(row, (v, k) => { let s = 0, w = 0; for (let di = -1; di <= 1; di++) for (let dk = -3; dk <= 3; dk++) { const a = i + di, z = k + dk; if (a >= 0 && a < n && z >= 0 && z < NP) { const g = Math.exp(-(di * di) / 1.2 - (dk * dk) / 4); s += V[a][z] * g; w += g; } } return s / w; }));
    let m = 0; SV.forEach(r => r.forEach(v => { if (v > m) m = v; })); m = Math.max(1e-6, m);
    const HMAX = 11;
    const hAt = (fi, p) => { const k = Math.max(0, Math.min(NP - 1, Math.floor((p - lo) / bk))), ii = Math.max(0, Math.min(n - 1, Math.round(fi))); return Math.sqrt(SV[ii][k] / m) * HMAX; };
    const wX = Math.max(2, X(n - 1) - X(0)), segX = Math.min(240, Math.max(24, n * 2)), segY = Math.min(220, NP);
    const geo = new THREE.PlaneGeometry(wX, NP * bk * KY, segX, segY); geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position, cols = new Float32Array(pos.count * 3), col = new THREE.Color();
    const ramp = [[0, 0x02070d], [.18, 0x051c3d], [.42, 0x0b5fa3], [.7, 0x46c2ff], [1, 0xf3fbff]].map(([t, h]) => [t, new THREE.Color(h)]);
    const cx = (X(0) + X(n - 1)) / 2;
    for (let v = 0; v < pos.count; v++) {
      const x = pos.getX(v) + cx, z = pos.getZ(v), fi = x / XS + n / 2, p = mid - z / KY, h = hAt(fi, p); pos.setY(v, h);
      const f = h / HMAX; let a = ramp[0], b = ramp[ramp.length - 1]; for (let q = 1; q < ramp.length; q++) if (f <= ramp[q][0]) { a = ramp[q - 1]; b = ramp[q]; break; }
      col.copy(a[1]).lerp(b[1], (f - a[0]) / Math.max(1e-6, b[0] - a[0])).multiplyScalar(.8 + .25 * f); cols[v * 3] = col.r; cols[v * 3 + 1] = col.g; cols[v * 3 + 2] = col.b;
    }
    pos.needsUpdate = true; light(geo, cols, .5, .7, .45); geo.setAttribute('color', new THREE.BufferAttribute(cols, 3)); geo.translate(cx, 0, 0);
    add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })));
    const path = B.map((b, i) => V3(X(i), (hAt(i, b.c) * 2 + hAt(i - 1, b.c) + hAt(i + 1, b.c)) / 4 + .6, -Y(b.c))); tube(path, .08, WHITE, 1.5); tube(path, .35, ICE, 1, .15);
    const vp = []; B.forEach((b, i) => { if (vw[i]) vp.push(V3(X(i), hAt(i, vw[i].vw) + 3.2, -Y(vw[i].vw))); }); tube(vp, .1, ICE2, 1.6); tube(vp, .45, ICE2, 1, .12);
    B.forEach((b, i) => { if (i % 3 === 0 && vw[i]) line([V3(X(i), hAt(i, vw[i].vw) + 3.2, -Y(vw[i].vw)), V3(X(i), hAt(i, vw[i].vw), -Y(vw[i].vw))], ICE2, .25); });
    const pr = D.prof;
    if (D.film) pocPath(D, (i, p) => V3(X(i), hAt(i, p) + .3, -Y(p)), 1);
    else if (pr && pr.poc != null && pr.poc > lo && pr.poc < hi) { const pp = []; for (let i = 0; i < n; i++) pp.push(V3(X(i), hAt(i, pr.poc) + .25, -Y(pr.poc + bk / 2))); tube(pp, .05, WHITE, 1.2, .8); label('POC ridge ' + T.fmt(pr.poc, 2), V3(X(n - 1) + 1, hAt(n - 1, pr.poc) + .4, -Y(pr.poc)), HEX.white, null, 2); }
    vwapLab(D, (i, p) => V3(X(i) + 1, hAt(i, p) + 3.2, -Y(p)));
    D.lvls.forEach(l => { box(wX + 4, .05, .05, V3(cx, .15, -Y(l.px)), lvColor(l), 1.6); label(lvName(l), V3(X(0) - 2, .15, -Y(l.px)), lvHex(l), null, 1); });
    bigBars(D, (i, b) => V3(X(i), hAt(i, b.c) + .5, -Y(b.c)), 'flat');
    M = { up: V3(0, 1, 0), at: (i, p, h) => V3(X(i), hAt(i, p) + .45 + (h || 0), -Y(p)), plane: 'xz' };
    return PHONE ? { fov: 52, pos: V3(X(n - 1) + 32, 46, 20 - Y(last.c) * .5), tgt: V3(X(n - 1) - 20, 0, -Y(last.c) * .5) }
      : { fov: 40, pos: V3(X(n - 1) + 20, 30, 44), tgt: V3(X(n * .42), 0, -3) };
  }

  // ------------------------------------------------------------------ orbit camera (drag / pinch / wheel / double-tap)
  const O = { def: null, tgt: V3(0, 0, 0), off: V3(0, 0, 50), up: V3(0, 1, 0), dist: 1, reset: 0 };
  let D = null, firstBuild = true, followY = 0;
  function camTo(def, keep) {
    const prev = O.def; O.def = def; O.up.copy(M.up);
    cam.up.copy(M.up); cam.fov = def.fov; cam.updateProjectionMatrix();
    if (keep && prev) {   // a live rebuild: keep the user's angle and zoom, re-centre on the new default target
      const d = def.tgt.clone().sub(prev.tgt); O.tgt.add(d);
    } else { O.tgt.copy(def.tgt); O.off.copy(def.pos).sub(def.tgt); }
  }
  function camApply(t) {
    const sh = Math.round((hud.offsetHeight + 8 - (bar.hidden ? 0 : 60)) / 2); if (sh !== lift || cam.view === null) { lift = sh; cam.setViewOffset(W, H, 0, Math.max(0, sh), W, H); }   // the picture sits in the free space above the card
    // replay: the camera travels with the play head (only as far as the head is behind the end of the day)
    const at = O.tgt.clone(), rest = O.def && O.def.head;
    if (D && D.film && rest) {
      const f = PHONE ? .95 : .6, up = M.plane === 'xz' ? 'z' : 'y';
      followY += (cPos[up] - followY) * (t ? .08 : 1); if (Math.abs(cPos[up] - followY) > .02) camDirty = true;
      at.x += (headX - rest.x) * f; at[up] += (followY - rest[up]) * (view === 'skyline' ? .35 : .5);
    }
    cam.position.copy(at).add(O.off); cam.lookAt(at);
  }
  function orbit(dx, dy) {
    if (!O.def) return;
    O.off.applyAxisAngle(O.up, -dx * .006);
    const right = new THREE.Vector3().crossVectors(O.off, O.up).normalize();
    const cur = O.off.angleTo(O.up), next = Math.max(.18, Math.min(1.72, cur + dy * .005));
    O.off.applyAxisAngle(right, -(next - cur));
  }
  function zoom(f) {
    if (!O.def) return;
    const base = O.def.pos.distanceTo(O.def.tgt), len = O.off.length(), nl = Math.max(base * .3, Math.min(base * 2.2, len * f));
    O.off.setLength(nl);
  }
  /** two fingers together: slide the scene under them */
  function slide(dx, dy) {
    const k = 2 * O.off.length() * Math.tan(cam.fov * Math.PI / 360) / Math.max(1, H), m = cam.matrixWorld.elements;
    O.tgt.addScaledVector(V3(m[0], m[1], m[2]), -dx * k).addScaledVector(V3(m[4], m[5], m[6]), dy * k);
    if (O.def) O.tgt.sub(O.def.tgt).clampLength(0, 60).add(O.def.tgt);
  }
  function resetCam() { if (!O.def) return; O.reset = 1; }
  const ptr = new Map(); let pinch0 = 0, mid0 = [0, 0], lastTap = 0, tapXY = null;
  canvas.addEventListener('pointerdown', e => {
    canvas.setPointerCapture && canvas.setPointerCapture(e.pointerId);
    ptr.set(e.pointerId, [e.clientX, e.clientY]); O.reset = 0;
    if (ptr.size === 2) { const [a, b] = [...ptr.values()]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); mid0 = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; }
    const now = performance.now();
    if (ptr.size === 1) { if (now - lastTap < 320 && tapXY && Math.hypot(e.clientX - tapXY[0], e.clientY - tapXY[1]) < 30) { resetCam(); lastTap = 0; } else { lastTap = now; tapXY = [e.clientX, e.clientY]; } }
  });
  canvas.addEventListener('pointermove', e => {
    const p = ptr.get(e.pointerId); if (!p) return;
    if (ptr.size === 1) { orbit(e.clientX - p[0], e.clientY - p[1]); }
    p[0] = e.clientX; p[1] = e.clientY;
    if (ptr.size === 2) { const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch0 > 0 && d > 0) zoom(pinch0 / d); pinch0 = d; const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2; slide(mx - mid0[0], my - mid0[1]); mid0 = [mx, my]; }
    camDirty = true;
  });
  const up = e => { ptr.delete(e.pointerId); if (ptr.size < 2) pinch0 = 0; };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(e.deltaY * .0012)); camDirty = true; }, { passive: false });
  canvas.addEventListener('dblclick', resetCam); canvas.addEventListener('contextmenu', e => e.preventDefault());

  // ------------------------------------------------------------------ build / labels / HUD
  function key() {
    if (S.mode === 'replay' && S.full) return [view, 'film', S.full.k, (S.levels || []).length, W > 0 && W < 600].join('|');
    const V = S.V || [], b = V[V.length - 1];
    return [view, S.tf, V.length, b ? b.c + ':' + b.v + ':' + b.h + ':' + b.l : '', S.prof ? S.prof.tot : 0, (S.levels || []).length, S.mode, (S.books || []).length, W > 0 && W < 600].join('|');
  }
  function build(t) {
    const d = snapshot(); beam = null;
    bar.hidden = !!d && !d.cells; if (d && !d.cells && view !== 'skyline') { view = 'skyline'; firstBuild = true; VIEWS.forEach(k => vbtn[k].setAttribute('aria-pressed', String(k === view))); }   // prices only: one view, no invented volume
    builtKey = key(); builtAt = t;
    if (!d) { clearWorld(); honest.textContent = 'Waiting for prices…'; return; }
    clearWorld(); world = new THREE.Group(); scene.add(world); D = d;
    const def = ({ skyline, canyon, terrain })[view](d);
    def.head = M.at(d.n - 1, d.last.c); if (firstBuild || O.view !== view) followY = def.head[M.plane === 'xz' ? 'z' : 'y'];
    camTo(def, !firstBuild && O.view === view); firstBuild = false; O.view = view;
    scene.fog.density = view === 'canyon' ? .0075 : .0065;
    bloom.strength = view === 'terrain' ? .28 : view === 'canyon' ? .34 : .6;
    world.traverse(o => { if (o.material && !o.userData.still) { o.material.clippingPlanes = [head]; } });
    // the latest price label (rides the comet)
    label('NQ ' + T.fmt(S.last != null ? S.last : d.last.c, 2), null, '#ffffff', 'tq-3lab tq-3now', 3);
    labels.forEach(l => { l.el = el('div', l.cls, labLayer, l.text); l.w = 0; if (l.color) { l.el.style.color = l.color; l.el.style.borderColor = l.color + '88'; } });
    honestLine(d);
    camDirty = true;
  }
  function honestLine(d) {
    honest.textContent = !d.cells ? 'Prices only for this day: volume and order flow are not on file.'
      : view === 'skyline' ? 'Each block is one price in one bar. Deeper = more volume. Blue = buyers, red = sellers.'
      : view === 'canyon' ? (d.book ? 'Walls = resting orders right now: sellers above the price, buyers below.' : 'Walls = volume traded at each price so far that day. The river is the price.')
      : 'Height = volume traded at each price and time. White = price, blue = VWAP.';
  }
  const pv = new THREE.Vector3();
  function place() {
    const used = [], topM = bar.hidden ? 14 : PHONE ? 66 : 56, botM = 14, hb = [hud].map(e => [e.offsetLeft - 4, e.offsetTop - 10, e.offsetLeft + e.offsetWidth + 4, e.offsetTop + e.offsetHeight + 10]);
    const blocked = (x, y, w) => hb.some(r => x < r[2] && x + w > r[0] && y > r[1] && y < r[3]);
    const order = labels.slice().sort((a, b) => b.prio - a.prio);
    order.forEach(l => {
      if (l.dyn) { const z = l.dyn(barAt); if (!z) { l.el.style.display = 'none'; return; } if (z[0] !== l.text) { l.text = z[0]; l.el.textContent = z[0]; l.w = 0; } l.pos = z[1]; }
      const pos = l.pos || cPos;
      pv.copy(pos).project(cam);
      const x = (pv.x + 1) / 2 * W, y = (1 - pv.y) / 2 * H;
      let ok = pv.z < 1 && x > 4 && x < W - 20 && y > topM && y < H - botM;
      if (ok && !l.w) { l.el.style.display = ''; l.w = l.el.offsetWidth || 60; }
      const lx = Math.max(4, Math.min(W - l.w - 6, x)), w = l.w, hh = l.cls.indexOf('tq-3ax') >= 0 ? 16 : 23;
      let ly = y;
      if (ok) {
        for (let t = 0; t < 8; t++) { const hit = used.find(u => Math.abs(u.y - ly) < hh && lx < u.x + u.w && lx + w > u.x); if (!hit) break; ly = hit.y + hh; }
        if (ly > H - botM || blocked(lx, ly, w)) ok = false; else used.push({ x: lx, y: ly, w });
      }
      l.el.style.display = ok ? '' : 'none';
      if (ok) l.el.style.transform = 'translate(' + Math.round(lx) + 'px,' + Math.round(ly) + 'px) translateY(-50%)';
    });
  }
  let hudKey = null;
  function hudUpdate() {
    if (hudKey === S.V) return; hudKey = S.V;
    const cv = S.cvd || [], c = cv.length ? cv[cv.length - 1] : 0, V = S.V || [];
    let bs = 0, ss = 0, stB = 0, stS = 0;
    V.forEach(b => (b.cells || []).forEach(r => { bs += r[1]; ss += r[2]; }));
    if (!bs && !ss) V.forEach(b => { const d = b.d || 0, v = b.v || 0; bs += (v + d) / 2; ss += (v - d) / 2; });
    (S.imb || []).slice(-12).forEach(m => { if (m) { stB += m.buyStacks.length; stS += m.sellStacks.length; } });
    camDirty = true;
    const tot = bs + ss, share = tot ? bs / tot : .5, col = c >= 0 ? HEX.ice : HEX.red;
    hudN.textContent = T.signed(Math.round(c)); hudN.style.color = col;
    hudS.textContent = !tot ? '' : 'net volume · ' + ( Math.abs(c) < tot * .004 ? 'balanced' : c > 0 ? 'buyers in control' : 'sellers in control');
    meter.hidden = !tot;
    meterI.style.transform = 'scaleX(' + share.toFixed(3) + ')';
    hudN.textContent = tot ? hudN.textContent : 'Prices only';
    hudM.textContent = !tot ? '' : 'Buy ' + Math.round(share * 100) + '% · Sell ' + Math.round((1 - share) * 100) + '%' + (stB + stS ? ' · stacks ' + stB + '↑ ' + stS + '↓' : '');
  }

  // ------------------------------------------------------------------ big prints -> shockwaves
  let tapeSeen = null, bigThr = 25, thrAt = 0;
  function shockScan(t) {
    const tape = S.tape || []; if (!tape.length || !D || !M) return;
    if (t - thrAt > 3000) { thrAt = t; const z = tape.slice(-1500).map(p => p.z).sort((a, b) => a - b); bigThr = Math.max(10, z.length > 40 ? z[Math.floor(z.length * .985)] : 25); }
    const lastT = tape[tape.length - 1].t;
    if (tapeSeen == null || lastT < tapeSeen) { tapeSeen = lastT; return; }   // first look, or a replay seek backwards: no burst of old rings
    let spawned = 0;
    for (let i = tape.length - 1; i >= 0 && tape[i].t > tapeSeen && spawned < 3; i--) {
      const p = tape[i]; if (p.z < bigThr) continue;
      const m = shocks.find(s => s.userData.age >= 1.4); if (!m) break;
      m.position.copy(M.at(D.n - 1, Math.max(D.lo, Math.min(D.hi, p.px)), .05));
      m.rotation.set(M.plane === 'xz' ? -Math.PI / 2 : 0, 0, 0);
      m.material.color.copy(C(p.s >= 0 ? ICE : RED, 1.8)); m.userData.age = 0; m.userData.k = Math.min(2.2, Math.sqrt(p.z / bigThr)); m.visible = true; spawned++;
    }
    tapeSeen = lastT;
  }

  // ------------------------------------------------------------------ the frame (called from terminal.js' rAF loop)
  let lift = -1, camDirty = true, on = false, lastT = 0, headF = null, headX = 0, barAt = 0, slowN = 0, seenPx = '';
  function tick(t) {
    if (!on || lost) return;
    const dt = lastT ? Math.min(.1, (t - lastT) / 1000) : 0; lastT = t;
    const resized = fit();
    if (resized || key() !== builtKey && (S.mode === 'replay' || t - builtAt > 600)) build(t);
    if (!world) return;
    const clampP = p => Math.max(D.lo, Math.min(D.hi, p)), ease = REDUCED ? 1 : Math.min(1, dt * 12);
    let moving = camDirty || resized;
    if (D.film) {   // the play head in bars of this time frame; the light rides the line of closes
      const want = Math.max(0, Math.min(D.n - 1, S.R.pos / ((S.tf || 5) / 5) - 1 - D.off));
      const was = headF; headF = headF == null || Math.abs(want - headF) < .002 ? want : headF + (want - headF) * (S.R.playing ? Math.min(1, ease * 2) : ease);
      if (was !== headF) moving = true;
      headX = D.X(headF) + .02; head.constant = headF >= D.n - 1 ? 1e6 : headX;
      const i = Math.floor(headF), k = Math.min(D.n - 1, i + 1); barAt = Math.max(0, Math.min(D.n - 1, (S.V || []).length - 1 - D.off));
      cPos.copy(M.at(headF, clampP(D.B[i].c + (D.B[k].c - D.B[i].c) * (headF - i))));
    } else {
      const px = S.last != null ? S.last : D.last.c; barAt = D.n - 1; head.constant = 1e6; headX = D.X(D.n - 1);
      if (cPx == null || Math.abs(px - cPx) > .01) { cPx = cPx == null ? px : cPx + (px - cPx) * ease; moving = true; }
      cPos.copy(M.at(D.n - 1, clampP(cPx)));
    }
    comet.position.copy(cPos); if (beam) beam.position.x = headX;
    cHalo.material.color.copy(C(S.lastSide < 0 ? RED : ICE, .6));
    shockScan(t);
    shocks.forEach(m => { if (!m.visible) return; moving = true; m.userData.age += dt; const a = m.userData.age / 1.4; if (a >= 1) { m.visible = false; return; } const s = (.6 + a * 5.5) * m.userData.k; m.scale.setScalar(s); m.material.opacity = (1 - a) * (1 - a) * .95; });
    if (O.reset && O.def) {
      const dOff = O.def.pos.clone().sub(O.def.tgt); moving = true;
      O.off.lerp(dOff, REDUCED ? 1 : .16); O.tgt.lerp(O.def.tgt, REDUCED ? 1 : .16);
      if (O.off.distanceTo(dOff) < .05) { O.off.copy(dOff); O.tgt.copy(O.def.tgt); O.reset = 0; }
    }
    hudUpdate();
    const pk = S.last + '|' + barAt + '|' + S.mode; if (pk !== seenPx) { seenPx = pk; moving = true; }
    if (moving || camDirty || window.__flow3dProbe) {   // a still picture costs nothing: draw only when something moved
      camDirty = false; camApply(t); cam.updateMatrixWorld(); comp.render();
      const nowL = labels.find(l => !l.pos && !l.dyn); if (nowL && S.last != null) { const tx = 'NQ ' + T.fmt(S.last, 2); if (nowL.el.textContent !== tx) { nowL.el.textContent = tx; nowL.w = 0; } }
      place();
      if (dt > .024 && dt < .1) { if (++slowN > 45 && Q > 1.25) { Q = Q > 1.5 ? 1.5 : 1.25; slowN = 0; } } else if (dt) slowN = Math.max(0, slowN - 2);
      window.__flow3d = { view, frames: (window.__flow3d ? window.__flow3d.frames : 0) + 1, labels: labels.length, head: headF, bar: barAt, book: !!(D && D.book) };
    }
    if (window.__flow3dProbe) probe();
  }

  // test hook (tests/test_quant_terminal.py): sample the frame just drawn -> distinct colours + lit pixels
  function probe() {
    window.__flow3dProbe = false;
    const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(4), seen = new Set(); let lit = 0, n = 0;
    for (let y = 4; y < h; y += Math.max(4, h >> 5)) for (let x = 4; x < w; x += Math.max(4, w >> 5)) { gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); n++; if (px[0] + px[1] + px[2] > 40) lit++; seen.add(px[0] >> 3 << 10 | px[1] >> 3 << 5 | px[2] >> 3); }
    window.__flow3dInk = { colours: seen.size, lit, n, w, h, view };
  }

  function setView(v, user) {
    if (VIEWS.indexOf(v) < 0) v = VIEWS[0];
    VIEWS.forEach(k => vbtn[k].setAttribute('aria-pressed', String(k === v)));
    if (v !== view || !world) { view = v; builtKey = ''; builtAt = 0; firstBuild = true; cPx = null; headF = null; tapeSeen = null; }
    if (user && api.onView) api.onView(v); camDirty = true;
  }
  function show(v) { on = true; ui.hidden = false; canvas.hidden = false; lastT = 0; camDirty = true; setView(v || view); }
  function hide() { on = false; ui.hidden = true; canvas.hidden = true; }
  function dispose() { hide(); clearWorld(); R.dispose(); comp.dispose && comp.dispose(); canvas.remove(); ui.remove(); }
  setView(view);
  return { show, hide, setView, tick, dispose, get view() { return view; }, get on() { return on; } };
}
