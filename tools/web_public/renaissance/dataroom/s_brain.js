/* 06 Second brain (reference edit, 3.9-4.4 s: "CLAUDE CODE / SECOND BRAIN" - a warm brown-black room, an amber / salmon nebula of
 * thousands of soft glowing motes, above it a bright golden knot of balls and thin gold lines, one gold horizontal line through the
 * loaded node ("CLAUDE.md / LOADED") with a reticle, white mono file labels with dim tags, a dark info card; slow push-in, a little parallax).
 * REAL DATA: renaissance/kgraph.json (the ZEUS Brain vault: every note and every [[link]], 2D positions from tools/kgraph_build.py's
 * force layout; row = [id, title, group, links, x, y, summary, date]), loaded lazily through D.graph().
 *   Nebula = every note plus one mote per link, set on the link near the note it leaves (so a note glows as much as it is linked);
 *   size = its link count, colour = the note's vault folder. Where: the layout's own neighbourhoods (k-means on layout x / y, where
 *   linked notes sit together) become the reference's "cotton" lumps with dark gaps between them; inside a lump a note keeps its
 *   direction from the lump's middle (positions only: every note is still one mote). Before the file arrives a dim deterministic dust
 *   cloud waits ("waiting for data"); the motes then fly to their places.
 *   Gold knot = the 120 most-linked notes, laid out in 3D by their own links (the root, under the knot on the gold line = the most-linked
 *   note, ZEUS Home, the vault's map: the reference's CLAUDE.md); ball size + glow = the note's link count. Every link between them is a
 *   gold line; their links into the rest of the vault are gold threads that fade into the nebula; every other link is a faint salmon
 *   thread in the cloud. The starburst = the root's own links into the cloud (its most-linked neighbours; ray length = their links).
 *   Labels = the 3 most-linked notes (name + links). File tags = each lump's most-linked note outside the knot: its vault file name and
 *   a short code (folder + its row in the vault). The card = the root note's own summary. Caption = the real note and link counts.
 * Motion: the camera pushes in and drifts round a little (pure function of t); the motes breathe; glints run along the gold lines.
 */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const KNOT = 120;                                            // the gold knot: the most-linked notes (the top 60 = the big balls)
const IS_REC = (() => { try { return /[?&]rec(=|&|$)/.test(location.search); } catch (e) { return false; } })();
const SAFE = (H, s) => !H.hidden(String(s || ''));         // a hidden bot's name never reaches the screen
let MODEL = null;                                            // the parsed graph once D.graph() resolved (hud + build share it)

const nameOf = (r) => String((r && (r[1] || r[0])) || '');
const fileOf = (r) => (r[1] ? String(r[1]) : String(r[0]) + '.md');   // title '' = the file name is the name
/* the composer renders linear light and the last pass encodes sRGB: colours below are picked as seen on screen, then made linear */
const lin = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
const L3 = (a, k = 1) => [lin(a[0]) * k, lin(a[1]) * k, lin(a[2]) * k];

/* the graph as the scene needs it: degree from the links themselves, the knot = top 60 by links (ties: file order) */
function model(raw) {
  if (!raw || !Array.isArray(raw.n) || !Array.isArray(raw.e) || raw.n.length < 2) return null;
  const rows = raw.n, N = rows.length, E = raw.e, M = Math.floor(E.length / 2), deg = new Int32Array(N);
  let links = 0;
  for (let k = 0; k < M; k++) { const a = E[2 * k], b = E[2 * k + 1]; if (a >= 0 && a < N && b >= 0 && b < N && a !== b) { deg[a]++; deg[b]++; links++; } }
  if (!links) return null;
  let cx = 0, cy = 0;
  for (const r of rows) { cx += +r[4] || 0; cy += +r[5] || 0; }
  cx /= N; cy /= N;
  const order = Array.from({ length: N }, (_, i) => i).sort((a, b) => deg[b] - deg[a] || a - b);
  const hubs = order.slice(0, Math.min(KNOT, N)), hubIx = new Int32Array(N).fill(-1);
  hubs.forEach((i, k) => { hubIx[i] = k; });
  const groups = Array.isArray(raw.g) ? raw.g.map((g, i) => ({ i, key: String(g[0]), label: String(g[1]), count: +g[2] || 0 })) : [];
  return { rows, N, E, M, links, deg, cx, cy, hubs, hubIx, groups, asof: String(raw.asof || '') };
}

function hudOf(m, H) {
  const top = m.hubs[0], nm = nameOf(m.rows[top]);
  return {
    caption: `Every dot is one of ${H.int(m.N)} notes in the bot's research memory, joined by ${H.int(m.links)} links. Bright blue = the ${m.hubs.length} most-linked notes; ${SAFE(H, nm) ? nm : 'the top note'} leads with ${H.int(m.deg[top])} links.`,
    nums: [
      { v: H.int(m.N), k: 'notes', tone: 'acc' },
      { v: H.int(m.links), k: 'links' },
      { v: H.int(m.deg[top]), k: 'top hub links' },
    ],
  };
}

/* the core fills the HUD once at start; the graph comes later, so the scene repaints its own caption + numbers (same markup as core.fillHud) */
function paintHud(sec, h) {
  if (!sec || !h) return;
  const cap = sec.querySelector('[data-cap]'); if (cap && h.caption) cap.textContent = h.caption;
  const box = sec.querySelector('[data-nums]'); if (!box) return;
  box.textContent = '';
  for (const n of (h.nums || []).slice(0, 4)) {
    const d = document.createElement('div'); d.className = 'dr-num' + (n.tone ? ' is-' + n.tone : '');
    const b = document.createElement('b'); b.textContent = n.v; const s = document.createElement('small'); s.textContent = n.k;
    d.append(b, s); box.appendChild(d);
  }
}

/* the knot: a small seeded 3D force layout of the top notes' own links (60 nodes, a few ms), root pinned under it */
function knotLayout(m, H) {
  const K = m.hubs.length, rnd = H.rng(60), P = new Float32Array(K * 3), F = new Float32Array(K * 3);
  for (let k = 0; k < K; k++) {
    const r = m.rows[m.hubs[k]];
    P[k * 3] = ((+r[4] || 0) - m.cx) / 700 + (rnd() - 0.5) * 0.3;
    P[k * 3 + 1] = -0.5 + 1.5 * (k / K) + (rnd() - 0.5) * 0.4;
    P[k * 3 + 2] = ((+r[5] || 0) - m.cy) / 700 + (rnd() - 0.5) * 0.3;
  }
  P[0] = 0; P[1] = -1.05; P[2] = 0;
  const ed = [];
  for (let e = 0; e < m.M; e++) { const a = m.hubIx[m.E[2 * e]], b = m.hubIx[m.E[2 * e + 1]]; if (a >= 0 && b >= 0 && a !== b) ed.push(a, b); }
  const IT = 260;
  for (let it = 0; it < IT; it++) {
    F.fill(0);
    for (let i = 0; i < K; i++) for (let j = i + 1; j < K; j++) {
      const dx = P[i * 3] - P[j * 3], dy = P[i * 3 + 1] - P[j * 3 + 1], dz = P[i * 3 + 2] - P[j * 3 + 2];
      const d2 = dx * dx + dy * dy + dz * dz + 0.002, f = 0.0045 / (d2 * Math.sqrt(d2));
      F[i * 3] += dx * f; F[i * 3 + 1] += dy * f; F[i * 3 + 2] += dz * f; F[j * 3] -= dx * f; F[j * 3 + 1] -= dy * f; F[j * 3 + 2] -= dz * f;
    }
    for (let q = 0; q < ed.length; q += 2) {
      const i = ed[q], j = ed[q + 1], dx = P[j * 3] - P[i * 3], dy = P[j * 3 + 1] - P[i * 3 + 1], dz = P[j * 3 + 2] - P[i * 3 + 2];
      const d = Math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6, f = (0.03 * (d - 0.55)) / d;
      F[i * 3] += dx * f; F[i * 3 + 1] += dy * f; F[i * 3 + 2] += dz * f; F[j * 3] -= dx * f; F[j * 3 + 1] -= dy * f; F[j * 3 + 2] -= dz * f;
    }
    for (let i = 0; i < K; i++) { F[i * 3] -= P[i * 3] * 0.05; F[i * 3 + 1] -= (P[i * 3 + 1] - 0.05) * 0.05; F[i * 3 + 2] -= P[i * 3 + 2] * 0.05; }
    const step = 0.06 * (1 - it / IT) + 0.005;
    for (let i = 1; i < K; i++) {
      const fx = F[i * 3], fy = F[i * 3 + 1], fz = F[i * 3 + 2], fl = Math.sqrt(fx * fx + fy * fy + fz * fz);
      if (fl < 1e-9) continue;
      const s = Math.min(step, fl * 4) / fl; P[i * 3] += fx * s; P[i * 3 + 1] += fy * s; P[i * 3 + 2] += fz * s;
    }
  }
  let cx = 0, cy = 0, cz = 0;
  for (let i = 1; i < K; i++) { cx += P[i * 3]; cy += P[i * 3 + 1]; cz += P[i * 3 + 2]; }
  cx /= Math.max(1, K - 1); cy /= Math.max(1, K - 1); cz /= Math.max(1, K - 1);
  const rs = [];
  for (let i = 1; i < K; i++) rs.push(Math.hypot(P[i * 3] - cx, P[i * 3 + 1] - cy, P[i * 3 + 2] - cz));
  rs.sort((a, b) => a - b);
  const R = Math.max(1e-6, rs[Math.floor(rs.length * 0.85)] || 1);
  for (let i = 0; i < K; i++) {
    let x = (P[i * 3] - cx) / R, y = (P[i * 3 + 1] - cy) / R, z = (P[i * 3 + 2] - cz) / R;
    const r = Math.hypot(x, y, z), k = r > 0.9 ? (0.9 + (r - 0.9) * 0.35) / r : 1;   // the few far ones pulled in: a ball, not spikes
    P[i * 3] = x * k; P[i * 3 + 1] = y * k; P[i * 3 + 2] = z * k;
  }
  P[0] = 0.66; P[1] = -0.7; P[2] = 0.3;                         // the root sits on the knot's lower right edge (the reference's loaded node)
  return P;
}

/* folder -> mote colour (displayed values: the reference's dusty rose / salmon, a little warmer for the hubs) */
const TINT = {
  hub: [1.0, 0.72, 0.52], strategy: [1.0, 0.68, 0.5], account: [1.0, 0.7, 0.52], lesson: [1.0, 0.63, 0.46], rule: [0.98, 0.63, 0.48],
  decide: [0.98, 0.65, 0.5], family: [0.9, 0.55, 0.45], research: [0.95, 0.59, 0.46], news: [0.98, 0.68, 0.54], month: [0.98, 0.66, 0.52],
  week: [0.97, 0.62, 0.49], day: [0.95, 0.58, 0.45], trade: [0.93, 0.54, 0.42], app: [0.96, 0.68, 0.55],
};

function fit(g, s, maxW) { s = String(s); if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; }

/* a file tag like the reference's: the file name (white mono on a dark chip) and its tiny id code in a dim chip under it */
function tagTex(THREE, name, code, k) {
  const S = 2 * k, c = document.createElement('canvas'), g = c.getContext('2d'), f1 = `600 10px ${MONO}`, f2 = `500 7px ${MONO}`;
  g.font = f1; const w1 = Math.ceil(g.measureText(name).width) + 10;
  g.font = f2; const w2 = Math.ceil(g.measureText(code).width) + 8;
  const off = Math.round(w1 * 0.3), W = Math.max(w1, off + w2), Hh = 29;
  c.width = Math.round(W * S); c.height = Math.round(Hh * S); g.scale(S, S); g.textBaseline = 'middle';
  g.fillStyle = 'rgba(5,8,12,.8)'; g.fillRect(0, 0, w1, 15);
  g.font = f1; g.fillStyle = '#eef4fa'; g.fillText(name, 5, 8);
  g.fillStyle = 'rgba(5,8,12,.66)'; g.fillRect(off, 18, w2, 10);
  g.font = f2; g.fillStyle = '#9fb0c0'; g.fillText(code, off + 4, 23.5);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  return { tex, W, Hh };
}
const CODE = { hub: 'hub', strategy: 'str', account: 'acc', lesson: 'les', rule: 'rul', decide: 'dec', family: 'fam', research: 'res',
  news: 'nws', month: 'mon', week: 'wk', day: 'day', trade: 'trd', app: 'app' };   // a tag's id code: folder + the note's row in the vault

/* the reference's dark info card, for the root note: its file name, its own summary, its links */
function infoCard(THREE, H, row, deg, folder, k) {
  const S = 2 * k, W = 184, Hh = 80;
  const c = document.createElement('canvas'); c.width = Math.round(W * S); c.height = Math.round(Hh * S);
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle';
  g.fillStyle = 'rgba(7,10,14,.86)'; g.fillRect(0, 0, W, Hh);
  g.strokeStyle = 'rgba(140,200,255,.24)'; g.lineWidth = 1; g.strokeRect(0.5, 0.5, W - 1, Hh - 1);
  g.font = `600 10px ${MONO}`; g.fillStyle = '#eef4fa'; g.fillText(fit(g, fileOf(row), W - 16), 8, 11);
  const parts = String(row[6] || '').split(' · ').map((s) => s.trim()).filter((s) => s && SAFE(H, s));
  let y = 25;
  const kv = (key, v, col) => {
    g.font = `500 6px ${MONO}`; g.fillStyle = '#8597a8'; g.fillText(key, 8, y); y += 8;
    g.font = `600 7.5px ${MONO}`; g.fillStyle = col || '#e3ebf3'; g.fillText(fit(g, v, W - 16), 8, y); y += 12;
  };
  if (parts[0]) kv('NOTE', parts[0]);
  if (parts.length > 1) kv('HOLDS', parts.slice(1, 4).join(' · '), '#b9c8d6');
  g.font = `500 6px ${MONO}`; g.fillStyle = '#8597a8'; g.fillText('LINKS', 8, y);
  g.font = `600 7.5px ${MONO}`; g.fillStyle = '#47b5ff'; g.textAlign = 'right'; g.fillText(fit(g, `${deg} links · ${folder}`, W - 50), W - 8, y); g.textAlign = 'left';
  g.fillStyle = 'rgba(71,181,255,.85)'; g.fillRect(8, Hh - 6, W * 0.42, 1.5);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.minFilter = THREE.LinearFilter; tex.generateMipmaps = false;
  return { tex, W, Hh };
}

export default {
  id: 'brain', kicker: 'Research / Knowledge graph', title: 'Second brain', accent: 'gold', reelAt: 1.7,
  hud(D) {
    /* the film (?rec) is frame-exact: fetch the graph at start so the recorded scene has it from its first frame; the feed stays lazy */
    try { if (/[?&]rec(=|&|$)/.test(location.search) && D.graph) D.graph().then((raw) => { if (!MODEL) MODEL = model(raw); }, () => {}); } catch (e) { /* */ }
    return MODEL ? hudOf(MODEL, D.H) : { caption: 'waiting for data: the second brain (every research note and its links) is still loading.', nums: [] };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(46, ctx.w / ctx.h, 0.05, 200);
    scene.add(camera);
    let vw = Math.max(1, ctx.w), vh = Math.max(1, ctx.h), wide = vw / vh > 1.05;
    const px0 = (ctx.renderer && ctx.renderer.getPixelRatio && ctx.renderer.getPixelRatio()) || 1;
    const SRGB = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.SRGBColorSpace);
    const U = { scale: { value: vh / 844 } };                       // css px of a point at 844 px tall, shared by the point shaders
    const rnd = H.rng(1217);
    const gauss = (r) => { let u = 0; for (let i = 0; i < 4; i++) u += r(); return (u - 2) * 1.732; };
    let disposed = false, applied = false, lastT = null, tMorph = -1e3, tIn = 0;

    /* the room: warm brown-black, a soft pool of light behind the brain, film grain */
    const bgMat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uAsp: { value: vw / vh }, uC: { value: new THREE.Vector2(0.56, 0.66) } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, .9999, 1.); }',
      fragmentShader: `uniform float uT; uniform float uAsp; uniform vec2 uC; varying vec2 vUv;
        float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main(){ vec2 d = vUv - uC; d.x *= uAsp; float r = length(d);
          vec3 c = mix(vec3(.0036, .0044, .006), vec3(.001, .0011, .0014), smoothstep(.02, .95, r));
          float g = h(floor(gl_FragCoord.xy) + floor(uT * 24.) * 17.13) - .5;
          gl_FragColor = vec4(max(vec3(0.), c * (1. + g * .5)), 1.); }`,
      depthTest: false, depthWrite: false,
    });
    const bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), bgMat); bg.frustumCulled = false; bg.renderOrder = -100; scene.add(bg);

    /* ---------------------------------------------------------------- the nebula (placeholder now, the real notes + link motes later) */
    const NB = lite ? 8400 : 15600;                               // every note + one (lite) or two (full) motes per link
    const nPos = new Float32Array(NB * 3), nTgt = new Float32Array(NB * 3), nCol = new Float32Array(NB * 3), nInf = new Float32Array(NB * 4);
    const BL = [[-1.1, 0.8, -0.6, 0.7], [0.6, 0.75, 0.2, 0.8], [-0.2, 0.9, 0.5, 0.6], [1.3, 0.6, -0.4, 0.6], [-1.7, 0.7, 0.6, 0.5]];
    for (let i = 0; i < NB; i++) {
      const b = BL[i % BL.length];
      nPos[i * 3] = b[0] + gauss(rnd) * b[3] * 0.55; nPos[i * 3 + 1] = b[1] + gauss(rnd) * 0.3; nPos[i * 3 + 2] = b[2] + gauss(rnd) * b[3] * 0.4;
      nTgt[i * 3] = nPos[i * 3]; nTgt[i * 3 + 1] = nPos[i * 3 + 1]; nTgt[i * 3 + 2] = nPos[i * 3 + 2];
      nCol[i * 3] = 0.7; nCol[i * 3 + 1] = 0.22; nCol[i * 3 + 2] = 0.13;
      nInf[i * 4] = 2; nInf[i * 4 + 1] = 0; nInf[i * 4 + 2] = rnd(); nInf[i * 4 + 3] = rnd();
    }
    const nGeo = new THREE.BufferGeometry();
    nGeo.setAttribute('position', new THREE.BufferAttribute(nPos, 3));
    nGeo.setAttribute('aTgt', new THREE.BufferAttribute(nTgt, 3));
    nGeo.setAttribute('color', new THREE.BufferAttribute(nCol, 3));
    nGeo.setAttribute('aInf', new THREE.BufferAttribute(nInf, 4));       // size, brightness, phase, fly-in delay
    const nebMat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uMorph: { value: 0 }, uPx: { value: px0 }, uScale: U.scale, uFocus: { value: 9 }, uAp: { value: lite ? 40 : 58 },
        uMax: { value: lite ? 34 : 56 }, uOp: { value: 0 }, uPh: { value: new THREE.Vector3(...L3([0.62, 0.36, 0.28])) } },
      vertexShader: `attribute vec3 aTgt; attribute vec4 aInf; varying vec3 vC; varying float vA; varying float vB;
        uniform float uT, uMorph, uPx, uScale, uFocus, uAp, uMax, uOp; uniform vec3 uPh;
        void main(){
          float k = clamp(uMorph * 1.6 - aInf.w * .6, 0., 1.); k = k * k * (3. - 2. * k);
          vec3 p = mix(position, aTgt, k);
          float ph = aInf.z * 6.2832;
          p += vec3(sin(uT * .31 + ph), sin(uT * .23 + ph * 1.7) * .6, cos(uT * .27 + ph * 2.3)) * .028;
          vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
          float dist = max(.3, -mv.z);
          float base = mix(2.2 + aInf.z * 2., aInf.x, k) * uScale * 9. / dist;
          float dz = dist - uFocus; float coc = max(4. * uScale, uAp * uScale * abs(dz) / dist * (dz < 0. ? 1. : .6));
          float s = min(uMax * uScale, sqrt(base * base + coc * coc));
          gl_PointSize = max(1., s * uPx);
          vB = clamp(coc / max(s, .001), 0., 1.);
          float tw = .86 + .14 * sin(uT * (1.1 + aInf.z * 1.7) + ph * 3.);
          vA = mix(.5, aInf.y, k) * uOp * tw * clamp((base + 2.5) / s, .14, 1.);
          vC = mix(uPh, color, k); }`,
      fragmentShader: `varying vec3 vC; varying float vA; varying float vB;
        void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r = length(q); if (r > 1.) discard;
          float sharp = exp(-r * r * 4.5);
          float disc = smoothstep(1., .5, r) * (.8 + .2 * smoothstep(.3, .9, r));
          float a = mix(sharp, disc * .55, vB) * vA;
          vec3 c = mix(vC, vec3(dot(vC, vec3(0.18, 0.33, 0.42))) * vec3(1.06, .9, .84), vB * .4);   /* out of focus: paler, like the reference's bokeh */
          c += vec3(.95, .8, .7) * pow(sharp, 5.) * (1. - vB) * .3;                               /* in focus: a cream core */
          gl_FragColor = vec4(c * a, a); }`,
      vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    });
    H._px.add(nebMat);
    const neb = new THREE.Points(nGeo, nebMat); neb.frustumCulled = false; neb.renderOrder = 0; scene.add(neb);
    /* the haze: every note's own soft glow (size = its links), drawn from the same buffers, so the cloud reads as one lit volume */
    const hzGeo = new THREE.BufferGeometry();
    for (const k of ['position', 'aTgt', 'color', 'aInf']) hzGeo.setAttribute(k, nGeo.attributes[k]);
    hzGeo.setDrawRange(0, 0);                                     // nothing until the notes are known
    const hzMat = new THREE.ShaderMaterial({
      uniforms: { uT: nebMat.uniforms.uT, uMorph: nebMat.uniforms.uMorph, uPx: { value: px0 }, uWS: { value: 900 }, uOp: { value: 0 }, uK: { value: lite ? 0.8 : 1 } },
      vertexShader: `attribute vec3 aTgt; attribute vec4 aInf; varying vec3 vC; varying float vA;
        uniform float uT, uMorph, uPx, uWS, uOp, uK;
        void main(){
          float k = clamp(uMorph * 1.6 - aInf.w * .6, 0., 1.); k = k * k * (3. - 2. * k);
          vec3 p = mix(position, aTgt, k);
          float ph = aInf.z * 6.2832;
          p += vec3(sin(uT * .31 + ph), sin(uT * .23 + ph * 1.7) * .6, cos(uT * .27 + ph * 2.3)) * .028;
          vec4 mv = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * mv;
          float w = (.11 + .05 * aInf.x) * uK;                    /* a lump's own glow, not a wash over the gaps */
          gl_PointSize = min(190., w * uWS / max(.5, -mv.z)) * uPx;
          vA = uOp * k * (.8 + .2 * sin(uT * .45 + ph * 2.));
          vC = color; }`,
      fragmentShader: `varying vec3 vC; varying float vA;
        void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r2 = dot(q, q); if (r2 > 1.) discard;
          float g = (exp(-r2 * 3.2) - .04) * vA; gl_FragColor = vec4(vC, g); }`,
      vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    });
    H._px.add(hzMat);
    const hazeN = new THREE.Points(hzGeo, hzMat); hazeN.frustumCulled = false; hazeN.renderOrder = -1; scene.add(hazeN);

    /* ---------------------------------------------------------------- the camera: slow push-in, a little drift round (pure in t) */
    const TG = new THREE.Vector3(0.2, 1.1, 0);
    const KC = new THREE.Vector3(0.45, 2.5, -0.8);                // the knot's middle (world)
    const KR = 0.95;                                              // the knot's radius
    function camAt(t) {
      const e = 1 - Math.exp(-t / 5.5);
      const d = (wide ? 8.8 : 10.0) - (wide ? 1.4 : 1.6) * e;
      const az = -0.16 + 0.18 * e + 0.02 * Math.sin(t * 0.37);
      const el = 0.3 - 0.03 * e + 0.01 * Math.sin(t * 0.29);
      camera.position.set(TG.x + d * Math.sin(az) * Math.cos(el), TG.y + d * Math.sin(el), TG.z + d * Math.cos(az) * Math.cos(el));
      camera.lookAt(TG);
    }
    const OFF = () => (wide ? [-0.16, -0.05] : [0, 0.08]);         // lens shift (fractions of the screen): up on a phone, right on a desktop
    function frame() {
      wide = vw / vh > 1.05;
      camera.fov = wide ? 36 : 46;
      camera.aspect = vw / vh;
      const o = OFF(); camera.setViewOffset(vw, vh, o[0] * vw, o[1] * vh, vw, vh);
      camera.updateProjectionMatrix();
      U.scale.value = vh / 844;
      hzMat.uniforms.uWS.value = vh / (2 * Math.tan((camera.fov * Math.PI) / 360));   // world size -> css px at distance 1
      bgMat.uniforms.uAsp.value = vw / vh;
      bgMat.uniforms.uC.value.set(wide ? 0.62 : 0.52, wide ? 0.58 : 0.66);
    }
    const pxWorld = (px, d) => (px * 2 * d * Math.tan((camera.fov * Math.PI) / 360)) / vh;

    /* everything that needs the graph */
    const sprites = [];                                           // { sp, hpx, d } sized to css px on resize
    const L = [];                                                 // projected labels
    let inner = null, threads = null, webN = null, spheres = null, halos = null, rootGlow = null, holder = null, ring = null, ring2 = null, starR = null;
    let card = null, cardMat = null, cardInfo = null, kGlow = null, held = false;
    const rays = [], kW = [], tmp = new THREE.Vector3(), rootW = new THREE.Vector3();

    const lineMat = (o) => new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uOp: { value: 0 }, uRev: { value: 0 }, uFade: { value: o.fade || 0 }, uGlint: { value: o.glint || 0 } },
      vertexShader: `attribute vec3 aL; varying vec3 vC; varying vec3 vL;
        void main(){ vC = color; vL = aL; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
      fragmentShader: `uniform float uT, uOp, uRev, uFade, uGlint; varying vec3 vC; varying vec3 vL;
        void main(){ float k = vL.x; float g = clamp(uRev * 1.5 - vL.z * .5, 0., 1.); if (k > g) discard;
          float f = uFade > 0. ? exp(-k * vL.y / uFade) * .88 + .12 * (1. - k) : 1.;
          float gl = uGlint * exp(-pow((k - fract(uT * .2 + vL.z * 3.7)) * 9., 2.)) * f;
          float a = uOp * f + gl; gl_FragColor = vec4(vC * a, a); }`,
      vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    });
    function lineObj(pos, col, aux, o) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
      g.setAttribute('aL', new THREE.BufferAttribute(aux, 3));
      const l = new THREE.LineSegments(g, lineMat(o)); l.frustumCulled = false; l.renderOrder = o.order || 1; scene.add(l); return l;
    }
    function sizeSprite(s) { const h = pxWorld(s.hpx, s.d); s.sp.scale.set(h * s.aspect, h, 1); }

    function apply(raw, m0) {
      if (disposed || applied) return;
      const m = m0 || MODEL || model(raw);
      if (!m) return;
      applied = true; MODEL = m;
      paintHud(ctx.section, hudOf(m, H));
      if (lastT == null) { tMorph = -1e3; tIn = 0; } else { tMorph = lastT; tIn = lastT; }
      const N = m.N, rr = H.rng(4242), SX = 1 / 450, SZ = 1 / 450, cr = Math.cos(-0.06), sr = Math.sin(-0.06), cy = Math.cos(-0.15), sy = Math.sin(-0.15);
      /* floor: layout x -> X, layout y -> Z, a soft dome, tipped a little (higher on the left). The layout's neighbourhoods (k-means on
       * the layout itself: linked notes sit together there) become lumps, a gaussian puff each, pushed apart so dark gaps stay between */
      const X0 = new Float32Array(N), Z0 = new Float32Array(N);
      for (let i = 0; i < N; i++) { X0[i] = ((+m.rows[i][4] || 0) - m.cx) * SX; Z0[i] = ((+m.rows[i][5] || 0) - m.cy) * SZ; }
      const CL = Math.max(1, Math.min(7, Math.floor(N / 40)));
      const ccx = new Float64Array(CL), ccz = new Float64Array(CL), cn = new Int32Array(CL), lab = new Int32Array(N);
      const byAng = Array.from({ length: N }, (_, i) => i).sort((a, b) => Math.atan2(Z0[a], X0[a]) - Math.atan2(Z0[b], X0[b]) || a - b);
      for (let q = 0; q < N; q++) lab[byAng[q]] = Math.min(CL - 1, Math.floor((q * CL) / N));   // start: equal slices round the middle
      for (let it = 0; it < 24; it++) {
        ccx.fill(0); ccz.fill(0); cn.fill(0);
        for (let i = 0; i < N; i++) { ccx[lab[i]] += X0[i]; ccz[lab[i]] += Z0[i]; cn[lab[i]]++; }
        for (let c = 0; c < CL; c++) if (cn[c]) { ccx[c] /= cn[c]; ccz[c] /= cn[c]; }
        if (it === 23) break;
        for (let i = 0; i < N; i++) {
          let best = lab[i], bd = 1e18;
          for (let c = 0; c < CL; c++) { if (!cn[c]) continue; const d = (X0[i] - ccx[c]) ** 2 + (Z0[i] - ccz[c]) ** 2; if (d < bd) { bd = d; best = c; } }
          lab[i] = best;
        }
      }
      const LX = new Float32Array(CL), LY = new Float32Array(CL), LZ = new Float32Array(CL), LS = new Float32Array(CL), meanN = N / CL;
      for (let c = 0; c < CL; c++) {
        const r0 = Math.hypot(ccx[c] / 2.1, ccz[c] / 1.6), pull = r0 > 1e-6 ? Math.pow(Math.min(r0, 1.6), 0.3) : 1, q = (ccx[c] * ccx[c]) / 4.4 + (ccz[c] * ccz[c]) / 2.6;
        LX[c] = ccx[c] * pull * 1.25; LZ[c] = ccz[c] * pull * 1.25; LY[c] = 0.5 + 0.6 * Math.exp(-q * 1.2);
        LS[c] = H.clamp(0.25 * Math.sqrt(cn[c] / meanN), 0.1, 0.46);   // a lump's size follows its note count
      }
      for (let it = 0; it < 40; it++) for (let a = 0; a < CL; a++) for (let b = a + 1; b < CL; b++) {
        if (!cn[a] || !cn[b]) continue;
        const dx = LX[b] - LX[a], dz = LZ[b] - LZ[a], d = Math.hypot(dx, dz) + 1e-6, want = (LS[a] + LS[b]) * 2.4;
        if (d >= want) continue;
        const p = ((want - d) / d) * 0.25, wa = cn[b] / (cn[a] + cn[b]), wb = 1 - wa;
        LX[a] -= dx * p * wa; LZ[a] -= dz * p * wa; LX[b] += dx * p * wb; LZ[b] += dz * p * wb;
      }
      const F = new Float32Array(N * 3), sigN = new Float32Array(N), mem = Array.from({ length: CL }, () => []);
      const toWorld = (X, Y, Z, o, out) => { const Xr = X * cy + Z * sy, Zr = -X * sy + Z * cy; out[o] = Xr * cr - Y * sr; out[o + 1] = Xr * sr + Y * cr; out[o + 2] = Zr; };
      for (let i = 0; i < N; i++) mem[lab[i]].push(i);
      for (let c = 0; c < CL; c++) {
        const ms = mem[c], n = ms.length, dd = (i) => (X0[i] - ccx[c]) ** 2 + (Z0[i] - ccz[c]) ** 2;
        ms.sort((a, b) => dd(a) - dd(b) || a - b);
        for (let q = 0; q < n; q++) {
          const i = ms[q], rho = LS[c] * Math.sqrt(-2 * Math.log(1 - (0.94 * (q + 0.5)) / n)) * (0.85 + 0.3 * rr());
          let dx = X0[i] - ccx[c], dz = Z0[i] - ccz[c]; const dl = Math.hypot(dx, dz);
          if (dl < 1e-6) { const an = rr() * Math.PI * 2; dx = Math.cos(an); dz = Math.sin(an); } else { dx /= dl; dz /= dl; }
          toWorld(LX[c] + dx * rho, LY[c] + gauss(rr) * LS[c] * 0.85, LZ[c] + dz * rho * 0.9, i * 3, F);
          sigN[i] = LS[c];
        }
      }
      const tint = (i, k) => { const gk = m.groups[m.rows[i][2]]; return L3(TINT[gk ? gk.key : ''] || TINT.research, k); };
      let k = 0;
      for (let i = 0; i < N && k < NB; i++, k++) {
        nTgt[k * 3] = F[i * 3]; nTgt[k * 3 + 1] = F[i * 3 + 1]; nTgt[k * 3 + 2] = F[i * 3 + 2];
        const c = tint(i, 0.8 + 0.2 * rr());
        nCol[k * 3] = c[0]; nCol[k * 3 + 1] = c[1]; nCol[k * 3 + 2] = c[2];
        nInf[k * 4] = 4.2 + 3.0 * Math.log10(1 + m.deg[i]); nInf[k * 4 + 1] = 0.75;
      }
      const per = lite ? 1 : 2;                                   // motes per link: set on the link, near the note it leaves
      for (let e = 0; e < m.M && k < NB; e++) {
        const a = m.E[2 * e], b = m.E[2 * e + 1];
        if (!(a >= 0 && a < N && b >= 0 && b < N) || a === b) continue;
        const lf = m.deg[a] <= m.deg[b] ? a : b, ot = lf === a ? b : a;
        const dx = F[ot * 3] - F[lf * 3], dy = F[ot * 3 + 1] - F[lf * 3 + 1], dz = F[ot * 3 + 2] - F[lf * 3 + 2], len = Math.hypot(dx, dy, dz) + 1e-6, sg = sigN[lf] || 0.2;
        for (let s = 0; s < per && k < NB; s++, k++) {
          /* on the link, near the note it leaves, never out of that note's lump (the gaps stay dark) */
          const tt = s ? 0.1 + 0.3 * rr() : 0.04 + 0.5 * Math.pow(rr(), 1.7), reach = Math.min(tt * len, sg * (s ? 1.3 : 1.0)) / len, j = sg * (s ? 0.42 : 0.3);
          nTgt[k * 3] = F[lf * 3] + dx * reach + gauss(rr) * j; nTgt[k * 3 + 1] = F[lf * 3 + 1] + dy * reach + gauss(rr) * j * 0.8; nTgt[k * 3 + 2] = F[lf * 3 + 2] + dz * reach + gauss(rr) * j;
          const c = tint(lf, 0.55 + 0.45 * rr());
          nCol[k * 3] = c[0]; nCol[k * 3 + 1] = c[1]; nCol[k * 3 + 2] = c[2];
          nInf[k * 4] = s ? 4.5 + 4.5 * rr() : 2.2 + 3.0 * rr(); nInf[k * 4 + 1] = s ? 0.18 + 0.22 * rr() : 0.32 + 0.3 * rr();   // the 2nd: a big faint puff
        }
      }
      for (; k < NB; k++) nInf[k * 4 + 1] = 0;                    // unused motes fade out where they are
      nGeo.attributes.aTgt.needsUpdate = true; nGeo.attributes.color.needsUpdate = true; nGeo.attributes.aInf.needsUpdate = true;
      hzGeo.setDrawRange(0, Math.min(N, NB));                     // the haze = the notes' own glow

      /* the knot */
      const K = m.hubs.length, P = knotLayout(m, H);
      for (let q = 0; q < K; q++) kW.push(new THREE.Vector3(KC.x + P[q * 3] * KR, KC.y + P[q * 3 + 1] * KR * 1.15, KC.z + P[q * 3 + 2] * KR));
      rootW.copy(kW[0]);
      const rootRow = m.rows[m.hubs[0]], maxD = Math.max(1, m.deg[m.hubs[0]]);
      /* lines: gold between knot notes, gold threads knot -> nebula (fading), faint salmon threads inside the cloud */
      let nIn = 0, nTh = 0, nWb = 0;
      for (let e = 0; e < m.M; e++) {
        const a = m.E[2 * e], b = m.E[2 * e + 1]; if (!(a >= 0 && a < N && b >= 0 && b < N) || a === b) continue;
        const ha = m.hubIx[a] >= 0, hb = m.hubIx[b] >= 0;
        if (ha && hb) nIn++; else if (ha || hb) { if (!lite || e % 2 === 0) nTh++; } else if (!lite) nWb++;
      }
      const iP = new Float32Array(nIn * 6), iC = new Float32Array(nIn * 6), iA = new Float32Array(nIn * 6);
      const tP = new Float32Array(nTh * 6), tC = new Float32Array(nTh * 6), tA = new Float32Array(nTh * 6);
      const wP = new Float32Array(nWb * 6), wC = new Float32Array(nWb * 6), wA = new Float32Array(nWb * 6);
      let ii = 0, ti = 0, wi = 0;
      const put = (Pa, Ca, Aa, o, p0, p1, c0, c1, len, seed) => {
        Pa[o] = p0.x; Pa[o + 1] = p0.y; Pa[o + 2] = p0.z; Pa[o + 3] = p1.x; Pa[o + 4] = p1.y; Pa[o + 5] = p1.z;
        Ca[o] = c0[0]; Ca[o + 1] = c0[1]; Ca[o + 2] = c0[2]; Ca[o + 3] = c1[0]; Ca[o + 4] = c1[1]; Ca[o + 5] = c1[2];
        Aa[o] = 0; Aa[o + 1] = len; Aa[o + 2] = seed; Aa[o + 3] = 1; Aa[o + 4] = len; Aa[o + 5] = seed;
      };
      const va = new THREE.Vector3(), vb = new THREE.Vector3(), cWeb = L3([0.85, 0.5, 0.38]);
      for (let e = 0; e < m.M; e++) {
        const a = m.E[2 * e], b = m.E[2 * e + 1]; if (!(a >= 0 && a < N && b >= 0 && b < N) || a === b) continue;
        const ka = m.hubIx[a], kb = m.hubIx[b];
        if (ka >= 0 && kb >= 0) {
          const lo = ka < kb ? ka : kb, hi = ka < kb ? kb : ka, w = 0.45 + 0.55 * Math.pow(Math.min(m.deg[a], m.deg[b]) / maxD, 0.35);
          const g = L3([0.45, 0.74, 0.95], w);                     // amber gold: the sum of many stays gold, not white
          put(iP, iC, iA, ii * 6, kW[lo], kW[hi], g, g, kW[lo].distanceTo(kW[hi]), rr()); ii++;
        } else if (ka >= 0 || kb >= 0) {
          if (lite && e % 2) continue;
          const kh = ka >= 0 ? ka : kb, lf = ka >= 0 ? b : a;
          vb.set(F[lf * 3], F[lf * 3 + 1], F[lf * 3 + 2]);
          const w = 0.5 + 0.5 * Math.pow(m.deg[m.hubs[kh]] / maxD, 0.5), d = kW[kh].distanceTo(vb);
          put(tP, tC, tA, ti * 6, kW[kh], vb, L3([0.52, 0.8, 1.0], w), L3([0.44, 0.56, 0.9], w), d, rr()); ti++;
        } else if (!lite) {
          va.set(F[a * 3], F[a * 3 + 1], F[a * 3 + 2]); vb.set(F[b * 3], F[b * 3 + 1], F[b * 3 + 2]);
          put(wP, wC, wA, wi * 6, va, vb, cWeb, cWeb, va.distanceTo(vb), rr()); wi++;
        }
      }
      if (nWb) webN = lineObj(wP, wC, wA, { order: 1 });
      if (nTh) threads = lineObj(tP, tC, tA, { order: 2, fade: 0.34 });
      if (nIn) inner = lineObj(iP, iC, iA, { order: 3, glint: 0.5 });
      /* the starburst on the loaded node: the root's own links as crisp short rays, one per screen direction (5-degree bins; in each,
       * the most-linked neighbour that way), ray length + brightness = that note's links (log), bright at the node, gone at the tip */
      camAt(2.5); camera.updateMatrixWorld(true);
      const root = m.hubs[0], bins = new Int32Array(72).fill(-1), lnD = Math.log(1 + maxD), at = (o, v) => { const ko = m.hubIx[o]; return ko >= 0 ? v.copy(kW[ko]) : v.set(F[o * 3], F[o * 3 + 1], F[o * 3 + 2]); };
      tmp.copy(rootW).project(camera); const r0x = tmp.x, r0y = tmp.y;
      for (let e = 0; e < m.M; e++) {
        const a = m.E[2 * e], b = m.E[2 * e + 1]; if (!(a >= 0 && a < N && b >= 0 && b < N) || a === b) continue;
        const o = a === root ? b : b === root ? a : -1; if (o < 0) continue;
        at(o, tmp).project(camera);
        const an = Math.atan2((tmp.y - r0y) * vh, (tmp.x - r0x) * vw), bi = Math.min(71, Math.floor(((an + Math.PI) / (2 * Math.PI)) * 72));
        if (bins[bi] < 0 || m.deg[o] > m.deg[bins[bi]] || (m.deg[o] === m.deg[bins[bi]] && o < bins[bi])) bins[bi] = o;
      }
      const sel = Array.from(bins).filter((o) => o >= 0), RN = sel.length;
      if (RN) {
        const rP = new Float32Array(RN * 6), rC = new Float32Array(RN * 6), rA = new Float32Array(RN * 6), c1 = [0, 0, 0];
        for (let q = 0; q < RN; q++) {
          const j = sel[q], dk = Math.log(1 + m.deg[j]) / lnD; at(j, vb);
          va.subVectors(vb, rootW); const dist = va.length(); va.multiplyScalar(1 / Math.max(1e-6, dist));
          const Lr = Math.min(dist, 0.1 + 0.62 * Math.pow(dk, 1.3));
          vb.copy(rootW).addScaledVector(va, Lr);
          put(rP, rC, rA, q * 6, rootW, vb, L3([0.6, 0.86, 1.0], 0.4 + 0.6 * dk), c1, Lr, rr());
        }
        starR = lineObj(rP, rC, rA, { order: 6, glint: 0.35 });
      }
      /* the knot's own warm glow (the reference's golden haze round the cluster) */
      kGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: H.glowTex(), color: SRGB(0.32, 0.66, 1), transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, opacity: 0 }));
      kGlow.position.copy(KC); kGlow.scale.set(KR * 3.4, KR * 3.6, 1); kGlow.renderOrder = 1; scene.add(kGlow);

      /* the knot's balls: a lit gold sphere per note (size = links), a soft halo behind each */
      const sP = new Float32Array(K * 3), sS = new Float32Array(K), sR = new Float32Array(K), sCo = new Float32Array(K * 3), hS = new Float32Array(K), hc = new Float32Array(K * 3);
      for (let q = 0; q < K; q++) {
        sP[q * 3] = kW[q].x; sP[q * 3 + 1] = kW[q].y; sP[q * 3 + 2] = kW[q].z;
        const dk = m.deg[m.hubs[q]] / maxD;                         // the note's links: ball size and glow
        sS[q] = q === 0 ? 17 : 3.6 + 18 * Math.pow(dk, 0.55);
        sR[q] = q / K;
        const c = L3(q === 0 ? [0.7, 0.9, 1.0] : [0.44, 0.78, 1.0], 0.75 + 0.15 * rr());
        sCo[q * 3] = c[0]; sCo[q * 3 + 1] = c[1]; sCo[q * 3 + 2] = c[2];
        hS[q] = sS[q] * 3.4; const h = L3([0.22, 0.5, 0.78], 0.4 + 0.75 * Math.sqrt(dk)); hc[q * 3] = h[0]; hc[q * 3 + 1] = h[1]; hc[q * 3 + 2] = h[2];
      }
      const sg = new THREE.BufferGeometry();
      sg.setAttribute('position', new THREE.BufferAttribute(sP, 3)); sg.setAttribute('color', new THREE.BufferAttribute(sCo, 3));
      sg.setAttribute('aSize', new THREE.BufferAttribute(sS, 1)); sg.setAttribute('aRank', new THREE.BufferAttribute(sR, 1));
      const sMat = new THREE.ShaderMaterial({
        uniforms: { uPx: { value: px0 }, uScale: U.scale, uIn: { value: 0 } },
        vertexShader: `attribute float aSize; attribute float aRank; uniform float uPx, uScale, uIn; varying vec3 vC; varying float vA;
          void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
            float pop = clamp((uIn * 1.4 - aRank) * 5., 0., 1.);
            gl_PointSize = max(1., aSize * uScale * uPx * 9. / max(.3, -mv.z) * (.4 + .6 * pop)); vC = color; vA = pop; }`,
        fragmentShader: `varying vec3 vC; varying float vA;
          void main(){ vec2 q = gl_PointCoord * 2. - 1.; q.y = -q.y; float r2 = dot(q, q); if (r2 > 1.) discard;
            vec3 n = vec3(q, sqrt(1. - r2)); vec3 L = normalize(vec3(-.45, .6, .66));
            float dif = max(dot(n, L), 0.); float sp = pow(max(dot(reflect(-L, n), vec3(0., 0., 1.)), 0.), 14.);
            float rim = pow(1. - n.z, 2.);
            vec3 col = vC * (.12 + .68 * pow(dif, 1.2)) + vec3(1., .92, .75) * sp * .6 + vC * rim * .25;   /* the whole ball lit, a soft glowing rim */
            float a = smoothstep(1., .82, sqrt(r2)) * vA; gl_FragColor = vec4(col, a); }`,
        vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.NormalBlending,
      });
      H._px.add(sMat);
      spheres = new THREE.Points(sg, sMat); spheres.frustumCulled = false; spheres.renderOrder = 5; scene.add(spheres);
      halos = H.points(sP.slice(), hc, hS, { opacity: 0, sizeAtten: true }); halos.material.uniforms.uTex.value = H.glowTex();
      halos.material.uniforms.uSize.value = 0.03 * (vh / 844); halos.renderOrder = 4; scene.add(halos);

      /* the root: glow, the gold line across the frame (always level on screen), a reticle */
      rootGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: H.glowTex(), color: SRGB(0.4, 0.74, 1), transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, opacity: 0 }));
      rootGlow.renderOrder = 6; rootGlow.position.copy(rootW); scene.add(rootGlow);
      holder = new THREE.Group(); holder.position.copy(rootW); scene.add(holder);
      const ray = (sgn, width, col, al, soft) => {
        const pts = []; for (let i = 0; i <= 60; i++) { const kk = i / 60; pts.push(new THREE.Vector3(sgn * 24 * kk * kk, 0, 0)); }
        const c = L3(col), r = H.ribbon(pts, width, () => c, { alpha: al, soft, opacity: 0 }); r.renderOrder = 7; holder.add(r); rays.push(r); return r;
      };
      const coreA = (kk) => (0.5 + 1.2 * Math.exp((-24 * kk * kk) / 0.25)) * (1 - H.smooth(0.62, 1, kk));
      const glowA = (kk) => (0.14 + 0.7 * Math.exp((-24 * kk * kk) / 0.45)) * (1 - H.smooth(0.5, 1, kk));
      for (const s of [-1, 1]) { ray(s, 0.014, [0.52, 0.84, 1.0], coreA, 0.25); ray(s, 0.1, [0.24, 0.62, 1.0], glowA, 1); }
      const circ = (r0, a0, a1, n) => { const p = []; for (let i = 0; i <= n; i++) { const a = a0 + ((a1 - a0) * i) / n; p.push(Math.cos(a) * r0, Math.sin(a) * r0, 0); } return new Float32Array(p); };
      const rg = new THREE.BufferGeometry(); rg.setAttribute('position', new THREE.BufferAttribute(circ(1, 0, Math.PI * 2, 96), 3));
      ring = new THREE.Line(rg, new THREE.LineBasicMaterial({ color: SRGB(0.46, 0.8, 1), transparent: true, opacity: 0, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending }));
      const rg2 = new THREE.BufferGeometry(); rg2.setAttribute('position', new THREE.BufferAttribute(circ(1.5, 0.3, 5.2, 80), 3));
      ring2 = new THREE.Line(rg2, new THREE.LineBasicMaterial({ color: SRGB(0.32, 0.62, 0.9), transparent: true, opacity: 0, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending }));
      ring.renderOrder = ring2.renderOrder = 8; holder.add(ring); holder.add(ring2);

      /* labels: the 3 most-linked notes (the side flips so a label never runs off the screen) */
      for (let q = 0; q < Math.min(3, K); q++) {
        const row = m.rows[m.hubs[q]], nm = nameOf(row);
        if (!SAFE(H, nm)) continue;
        const txt = q === 0 ? `${fileOf(row)} · ${H.int(m.deg[m.hubs[q]])} links` : `${nm} · ${H.int(m.deg[m.hubs[q]])}`;
        const h = ctx.label(txt, { cls: q ? 'is-dim' : '' });
        if (q === 0 && h.el) {                                      // the loaded node: the reference's gold-framed tag
          const s = h.el.querySelector('span');
          if (s) { s.style.color = '#7acaff'; s.style.background = 'rgba(4,12,22,.8)'; s.style.border = '1px solid rgba(71,181,255,.78)'; s.style.boxShadow = '0 0 10px rgba(71,181,255,.25)'; }
        }
        L.push({ q, h, left: false, wpx: txt.length * 7.3 + 26 });
      }
      /* file tags on the lumps (the reference's file names with tiny id codes): each lump's most-linked note outside the knot, its vault
       * file name + a short code (its folder + its row in the vault); the lumps in view, biggest first */
      camAt(2.5); camera.updateMatrixWorld(true);
      tmp.copy(rootW).project(camera); const rsx = tmp.x, rsy = tmp.y;
      const pick = [], cand = [], yMin = wide ? -0.5 : -0.2;      // NDC floor: a phone's HUD covers the bottom ~38%
      const gkey = (i) => { const g = m.groups[m.rows[i][2]]; return g ? g.key : ''; };
      for (let c = 0; c < CL; c++) {
        const ns = mem[c].filter((i) => { const r = m.rows[i]; return m.hubIx[i] < 0 && SAFE(H, r[0]) && SAFE(H, r[1]) && String(r[0]).length <= 24; });
        if (!ns.length) continue;
        ns.sort((a, b) => m.deg[b] - m.deg[a] || a - b);
        cand.push({ ns, n: mem[c].length });
      }
      const used = new Set(), tagged = new Set(), maxTags = lite ? 4 : 5;
      const place = (ix) => {                                     // the tag on the note's own place, if it fits there
        const o = { i: ix, x: F[ix * 3], y: F[ix * 3 + 1] + 0.05, z: F[ix * 3 + 2] };
        const sc = 10 / Math.max(1, camera.position.distanceTo(tmp.set(o.x, o.y, o.z)));
        tmp.project(camera);
        if (Math.abs(tmp.x) > 0.9 || tmp.y > rsy - 50 / vh || tmp.y < yMin) return false;   // off screen / under the HUD
        if (wide && tmp.x < -0.1 && tmp.y < -0.3) return false;                              // desktop: the HUD's corner
        if (Math.hypot(((tmp.x - rsx) * vw) / 2, ((tmp.y - rsy) * vh) / 2) < 80) return false; // not on the loaded node
        const sx = ((tmp.x + 1) / 2) * vw, sy = ((1 - tmp.y) / 2) * vh, w = ((String(m.rows[ix][0]).length + 3) * 6.1 + 10) * sc * (wide ? 1.2 : 1), h = 29 * sc * (wide ? 1.2 : 1);
        let right = tmp.x > 0.3;
        if (!right && sx + w > vw - 6) right = true;
        const bx = { l: right ? sx - w : sx, r: right ? sx : sx + w, t: sy - h, b: sy };
        if (bx.l < 4 || bx.r > vw - 4) return false;
        if (pick.some((p) => bx.l < p.bx.r + 8 && bx.r > p.bx.l - 8 && bx.t < p.bx.b + 6 && bx.b > p.bx.t - 6)) return false;   // never on another tag
        o.right = right; o.bx = bx; used.add(gkey(ix)); tagged.add(ix); pick.push(o); return true;
      };
      cand.sort((a, b) => b.n - a.n || a.ns[0] - b.ns[0]);
      /* one per lump first (its most-linked notes, a folder not tagged yet first), then the bigger lumps' next ones, up to 5 */
      for (const L0 of cand) {
        if (pick.length >= maxTags) break;
        for (const ix of L0.ns.filter((k) => !used.has(gkey(k))).slice(0, 3).concat(L0.ns.slice(0, 1))) if (!tagged.has(ix) && place(ix)) break;
      }
      for (const L0 of cand) {
        if (pick.length >= maxTags) break;
        for (const ix of L0.ns.slice(0, 40)) if (!tagged.has(ix) && place(ix)) break;
      }
      for (const o of pick) {
        const row = m.rows[o.i], code = `${CODE[gkey(o.i)] || 'md'}:${String(o.i).padStart(4, '0')}`;
        const tt = tagTex(THREE, String(row[0]) + '.md', code, Math.min(2, Math.max(1, vh / 844)));
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tt.tex, transparent: true, depthWrite: false, depthTest: false, opacity: 0 }));
        sp.center.set(o.right ? 1 : 0, 0); sp.renderOrder = 9; sp.position.set(o.x, o.y, o.z); scene.add(sp);
        const s = { sp, hpx: tt.Hh * (wide ? 1.2 : 1), aspect: tt.W / tt.Hh, d: 10 }; sprites.push(s); sizeSprite(s);
      }
      /* the info card (camera space: it stays put while the brain drifts behind it) */
      const gl = m.groups[rootRow[2]];
      cardInfo = infoCard(THREE, H, rootRow, m.deg[m.hubs[0]], gl ? gl.label : '', Math.min(2, Math.max(1, vh / 844)));
      cardMat = new THREE.ShaderMaterial({
        uniforms: { map: { value: cardInfo.tex }, uRev: { value: 0 }, uOp: { value: 0 } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `uniform sampler2D map; uniform float uRev, uOp; varying vec2 vUv;
          void main(){ vec4 c = texture2D(map, vUv); float vis = step(vUv.x, uRev); float edge = smoothstep(uRev - .08, uRev, vUv.x) * vis * step(uRev, .999);
            gl_FragColor = vec4(c.rgb + vec3(1., .55, .2) * edge * .4, c.a * vis * uOp); }`,
        transparent: true, depthWrite: false, depthTest: false,
      });
      card = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), cardMat); card.renderOrder = 10; camera.add(card);
      placeCard();
    }

    function placeCard() {
      if (!card) return;
      const dc = 4, sc = wide ? 1.3 : 1, hw = cardInfo.W * sc, hh = cardInfo.Hh * sc, o = OFF();
      const left = wide ? vw * 0.2 : 16, top = wide ? vh * 0.16 : vh * 0.105;
      const th = Math.tan((camera.fov * Math.PI) / 360) * dc, tw = th * (vw / vh);
      const cx = left + hw / 2 + o[0] * vw, cy = top + hh / 2 + o[1] * vh;
      card.position.set(((cx / vw) * 2 - 1) * tw, (1 - (cy / vh) * 2) * th, -dc);
      card.scale.set(pxWorld(hw, dc), pxWorld(hh, dc), 1);
    }

    /* the graph: lazily, once (D.graph() caches it: a second visit has it before the first frame, so it is applied right here and
     * every frame is a pure function of t). The film (?rec) holds window.READY while this scene is the first one and the file is still
     * on its way, so a recording never starts on an empty room (local engine change: core sets READY right after this build). */
    const release = () => { if (held) { held = false; try { window.READY = true; } catch (e) { /* */ } } };
    frame();                                                      // the lens first: apply() projects the folder tags + sizes the card
    if (MODEL) apply(null, MODEL);
    else {
      try { const p = D.graph && D.graph(); if (p && p.then) p.then((raw) => { apply(raw); release(); }, release); } catch (e) { /* stays "waiting for data" */ }
      if (IS_REC && !applied) {
        try { if (window.READY !== true) Promise.resolve().then(() => { if (!applied && !disposed) { held = true; window.READY = false; } }); } catch (e) { /* */ }
      }
    }

    return {
      scene, camera, bloom: { strength: 0.78, radius: 0.6, threshold: 0.28 },
      resize(w, h) {
        vw = Math.max(1, w); vh = Math.max(1, h); frame();
        for (const s of sprites) sizeSprite(s);
        if (halos) halos.material.uniforms.uSize.value = 0.03 * (vh / 844);
        placeCard();
      },
      dispose() { disposed = true; release(); if (cardInfo) cardInfo.tex.dispose(); },
      update(t) {
        lastT = t;
        camAt(t); camera.updateMatrixWorld(true);
        bgMat.uniforms.uT.value = t;
        nebMat.uniforms.uT.value = t;
        nebMat.uniforms.uOp.value = H.smooth(0, 0.8, t);
        nebMat.uniforms.uMorph.value = applied ? H.clamp((t - tMorph) / 1.4, 0, 1) : 0;
        nebMat.uniforms.uFocus.value = camera.position.distanceTo(KC);
        if (!applied) return;
        const a = t - tIn;
        hzMat.uniforms.uOp.value = 0.0115 * H.smooth(0, 0.8, t);  // (the fly-in is inside the shader)
        if (kGlow) kGlow.material.opacity = 0.055 * H.smooth(0.1, 0.9, a) * (1 + 0.06 * Math.sin(t * 0.9));
        if (webN) { webN.material.uniforms.uOp.value = 0.045 * H.smooth(0.2, 1.2, a); webN.material.uniforms.uRev.value = H.smooth(0.1, 1.3, a); }
        if (threads) { const u = threads.material.uniforms; u.uOp.value = 0.075 * H.smooth(0.25, 1.1, a); u.uRev.value = H.smooth(0.25, 1.3, a); u.uT.value = t; }
        if (inner) { const u = inner.material.uniforms; u.uOp.value = 0.09 * H.smooth(0.05, 0.7, a); u.uRev.value = H.smooth(0.05, 0.9, a); u.uT.value = t; }
        if (starR) { const u = starR.material.uniforms; u.uOp.value = 0.9 * H.smooth(0.3, 0.55, a); u.uRev.value = H.easeOut((a - 0.3) / 0.7); u.uT.value = t; }
        spheres.material.uniforms.uIn.value = H.clamp((a - 0.1) / 0.8, 0, 1.2);
        halos.material.uniforms.uOpacity.value = 0.4 * H.smooth(0.2, 0.9, a);
        const dR = camera.position.distanceTo(rootW), pulse = 1 + 0.06 * Math.sin(t * 2.2);
        rootGlow.material.opacity = 0.55 * H.smooth(0.1, 0.6, a);
        const gs = pxWorld(64, dR) * pulse; rootGlow.scale.set(gs, gs, 1);
        holder.quaternion.copy(camera.quaternion);
        const rv = H.easeOut((a - 0.3) / 0.8);
        for (let i = 0; i < rays.length; i++) { rays[i].material.uniforms.uReveal.value = rv; rays[i].material.uniforms.uOpacity.value = H.smooth(0.3, 0.5, a); }
        const rs = pxWorld(22, dR) * (1 + 1.5 * (1 - H.easeOut((a - 0.4) / 0.6)));
        ring.scale.set(rs, rs, 1); ring2.scale.set(rs, rs, 1); ring2.rotation.z = -t * 0.5;
        ring.material.opacity = 0.65 * H.smooth(0.4, 0.8, a); ring2.material.opacity = 0.4 * H.smooth(0.5, 0.9, a);
        if (cardMat) { cardMat.uniforms.uRev.value = H.easeOut((a - 0.5) / 0.6); cardMat.uniforms.uOp.value = H.smooth(0.5, 0.7, a); }
        for (const s of sprites) s.sp.material.opacity = 0.92 * H.smooth(0.8, 1.2, a);
        for (const l of L) {
          l.h.v.copy(kW[l.q]); l.h.show(a > 0.9);
          tmp.copy(kW[l.q]).project(camera);
          const x = ((tmp.x + 1) / 2) * vw, left = x + 10 + l.wpx > vw - 40 && x - 10 - l.wpx > 6;   // never off the edge, never under the dots
          if (left !== l.left) { l.left = left; l.h.el.classList.toggle('is-left', left); }
        }
      },
    };
  },
};
