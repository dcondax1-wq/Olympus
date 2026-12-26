/* Hub `fedvoice` · The Fed's voice (wave 12-26, lane d-news). nq/hubs/fedvoice.json, built nightly by tools/hubs/fedvoice_build.py.
 * One porcelain ring per Fed statement since 2019, the oldest at the bottom. Going round a ring = reading the statement: a word that asks for
 * higher rates pushes the ring out and glows red, one that asks for lower rates pulls it in and glows blue. The ring's own width is the
 * whole statement's tone, so the outline of the vase IS the Fed's tone through the years. The slider opens the stack at one statement and its
 * own sentences stand round the opening in readable text (a drag turns to the next part): red, blue, and underlined = new since the last one.
 * The small sparks outside are speeches (tap one). Public words and market data only, never an account. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { studio, Grade } from './film.js?v=1';

const DOC = document, STEP = 0.066, BAND = 0.05, GAP = 1.78, R0 = 1.5, RT = 0.78, RD = 2.12, SEG = 300, PANELS = 4, LINES = 7;
const HOT = '#FF7F8E', COOL = '#6FC8FF';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const yr = (d) => H.md(d) + ', ' + d.slice(0, 4);
const sgn = (x, d = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);
const word = (t) => (t >= 15 ? 'Hot' : t <= -15 ? 'Cool' : 'Even');
const act = (a) => (a == null ? 'the first in this list' : a > 0 ? 'raised rates by ' + (a / 100) + ' point' : a < 0 ? 'cut rates by ' + (-a / 100) + ' point' : 'kept rates the same');
const radius = (t) => R0 + RT * t / 100;

function unpack(st) {
  return st.rows.map((r) => {
    const m = new Map(r.marks), add = new Uint8Array(r.w.length);
    for (const [a, z] of r.add || []) for (let i = a; i < z; i++) add[i] = 1;
    return { ...r, words: r.w.map((i) => st.vocab[i]), m, isNew: add, y: 0 };
  });
}

/* the sentences worth standing round the ring: those with a word that counts or a new word, in their own order, as many as fit */
function lines(g, r, w, room) {
  const sent = []; let a = 0;
  for (const z of r.ends) {
    let hot = 0, nw = 0; for (let i = a; i < z; i++) { if (r.m.has(i)) hot++; if (r.isNew[i]) nw++; }
    sent.push({ a, z, k: hot * 2 + Math.min(3, nw), i: sent.length }); a = z;
  }
  const wrap = (ss) => {
    const out = [[]]; let x = 0; const sp = g.measureText(' ').width;
    for (const s of ss) for (let i = s.a; i < s.z; i++) {
      const ww = g.measureText(r.words[i]).width;
      if (x + ww > w && out[out.length - 1].length) { out.push([]); x = 0; }
      out[out.length - 1].push([i, x, ww]); x += ww + sp;
    }
    return out;
  };
  let keep = sent, out = wrap(keep);
  while (out.length > room && keep.length > 1) {
    const worst = keep.reduce((p, s) => (s.k < p.k || (s.k === p.k && s.i > p.i) ? s : p)); keep = keep.filter((s) => s !== worst); out = wrap(keep);
  }
  return out.slice(0, room);
}

const hub = {
  id: 'fedvoice', still: 6, clear: 0x000001,
  bloom: { strength: 0.32, radius: 0.55, threshold: 0.92 },
  orbit: { yaw: 0, pitch: 0.12, dist: 13, minPitch: 0.03, maxPitch: 1.15, drift: 0.05 },
  oneK: 'Now',
  one({ rows }) {
    return line(rows, rows.length - 1);
  },
  async data() { const j = await json('../../nq/hubs/fedvoice.json').catch(() => { DOC.body.classList.add('nv-nodata'); throw new Error('no signal. Open this page again when you are online.'); }); return { j, rows: unpack(j.st) }; },
  text({ j, rows }) {
    const last = rows[rows.length - 1];
    show(rows, rows.length - 1);
    put('next', j.next ? H.md(j.next) + ', 2 PM' : 'not set');
    put('src', j.source); put('method', j.method); put('asof', yr(last.d));
    /* who sounds how, last 12 months */
    const box = DOC.getElementById('fvWho');
    for (const m of j.members) {
      const li = el('li'), b = el('i'); b.style.setProperty('--x', String(m.tone)); b.className = m.tone >= 0 ? 'is-hot' : 'is-cool';
      li.append(el('span', '', m.who), b, el('b', '', sgn(m.tone)), el('em', '', m.n + (m.n === 1 ? ' speech' : ' speeches') + (m.n < 3 ? ', too few to rank' : ''))); box.append(li);
    }
    /* what NQ did */
    const t = j.tests, a = t.nq30, n4 = t.next4;
    put('nqline', 'In the 30 minutes after a statement NQ usually moves ' + a.abs + '%, against ' + a.base.abs + '% in the same half hour on other days (' + a.n + ' statements since late 2021).');
    put('nqtone', 'When the tone turned hotter, NQ was lower after 30 minutes on ' + (a.hot.n - a.hot.up) + ' of ' + a.hot.n + ' days. When it turned cooler, higher on ' + a.cool.up + ' of ' + a.cool.n + '. A plain day is about 50-50, and this few days can be luck.');
    put('fwd', 'After a hotter-than-usual statement, rates were higher four meetings later ' + n4.up_after_hot + ' of ' + n4.n_hot + ' times; after a cooler one, ' + n4.up_after_cool + ' of ' + n4.n_cool + '. Meetings overlap, so this counts for less than it looks.');
  },
  build(ctx, { j, rows }) {
    const { renderer, lite, still, tag, scrub } = ctx, n = rows.length, seg = lite ? 180 : SEG;
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x000102);
    scene.environment = studio(renderer, { keyK: 7, rimK: 6, fill: 0x7f9ec4, fillK: 1.2 });
    const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 80), target = new THREE.Vector3(0, 0, 0), total = n * STEP + GAP, y0 = -total / 2;
    const U = { uSel: { value: n - 1 }, uGap: { value: GAP }, uIn: { value: still || (window.OlyOnce && !window.OlyOnce.first('fedvoice.rise')) ? 1 : 0 } };
    const yOf = (i) => y0 + i * STEP;
    /* ---- the stack: every ring a thin plate, its rim pushed by its own words */
    const V = n * (seg + 1) * 6, pos = new Float32Array(V * 3), nor = new Float32Array(V * 3), col = new Float32Array(V * 3), aux = new Float32Array(V * 4), ix = [];
    const hot = new THREE.Color(0xf5201f), cool = new THREE.Color(0x1f8dff), c = new THREE.Color(), base = new THREE.Color(), prof = new Float32Array(seg + 1), heat = new Float32Array(seg + 1), fresh = new Float32Array(seg + 1);
    let v = 0;
    rows.forEach((r, i) => {
      r.i = i; prof.fill(0); heat.fill(0); fresh.fill(0); const nw = r.words.length, rad = radius(r.tone);
      for (const [k, s] of r.m) {
        const at = (k + 0.5) / nw * seg, wd = Math.max(1.6, seg / nw * 1.5);
        for (let q = Math.floor(at - wd * 3); q <= at + wd * 3; q++) { const e = Math.exp(-((q - at) ** 2) / (2 * wd * wd)), qq = ((q % seg) + seg) % seg; prof[qq] += s * e; heat[qq] += s * e; }
      }
      for (let k = 0; k < nw; k++) if (r.isNew[k]) for (let q = Math.floor(k / nw * seg); q < (k + 1) / nw * seg; q++) fresh[q] = 1;
      prof[seg] = prof[0]; heat[seg] = heat[0]; fresh[seg] = fresh[0];
      base.set(0x59626f); c.copy(r.tone >= 0 ? hot : cool); base.lerp(c, Math.min(0.62, Math.abs(r.tone) / 100 * 0.75));
      const b0 = v, y = yOf(i);
      for (let q = 0; q <= seg; q++) {
        const th = q / seg * Math.PI * 2, sx = Math.sin(th), cz = Math.cos(th), ro = rad + 0.15 * Math.max(-1.4, Math.min(1.4, prof[q])), ri = rad * 0.42;
        const slope = (prof[(q + 1) % seg] - prof[(q + seg - 1) % seg]) * 0.15 / (4 * Math.PI / seg) / ro, nl = Math.hypot(1, slope), nx = (sx - slope * cz) / nl, nz = (cz + slope * sx) / nl;
        const k = Math.min(1, Math.abs(heat[q])); c.copy(heat[q] >= 0 ? hot : cool);
        const P = [[ro, y, nx, 0, nz], [ro, y + BAND, nx, 0, nz], [ro, y + BAND, 0, 1, 0], [ri, y + BAND, 0, 1, 0], [ro, y, 0, -1, 0], [ri, y, 0, -1, 0]];
        for (const [rr, yy, a, b, d] of P) {
          pos[v * 3] = rr * sx; pos[v * 3 + 1] = yy; pos[v * 3 + 2] = rr * cz; nor[v * 3] = a; nor[v * 3 + 1] = b; nor[v * 3 + 2] = d;
          const f = rr === ri ? 0.12 : 1; col[v * 3] = H.lerp(base.r, c.r, k) * f; col[v * 3 + 1] = H.lerp(base.g, c.g, k) * f; col[v * 3 + 2] = H.lerp(base.b, c.b, k) * f;
          aux[v * 4] = i; aux[v * 4 + 1] = rr === ri ? 0 : k; aux[v * 4 + 2] = rr === ri ? 0 : fresh[q]; aux[v * 4 + 3] = i / n; v++;
        }
        if (q < seg) { const a = b0 + q * 6, b = a + 6; ix.push(a, b, a + 1, b, b + 1, a + 1, a + 2, b + 2, a + 3, b + 2, b + 3, a + 3, a + 4, a + 5, b + 4, b + 4, a + 5, b + 5); }
      }
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.setAttribute('aux', new THREE.BufferAttribute(aux, 4)); geo.setIndex(ix);
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.34, metalness: 0.12, envMapIntensity: 0.72 });
    const LIFT = 'float lift(float i){ return uGap * smoothstep(0.0, 1.0, clamp(i - uSel, 0.0, 1.0)); }';
    mat.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, U);
      s.vertexShader = 'attribute vec4 aux; varying vec4 vAux; uniform float uSel; uniform float uGap; uniform float uIn; ' + LIFT + '\n' + s.vertexShader.replace('#include <begin_vertex>',
        `vec3 transformed = position; vAux = aux; float inK = smoothstep(0.0, 1.0, clamp(uIn * 1.6 - aux.w * 0.6, 0.0, 1.0)); transformed.xz *= mix(0.55, 1.0, inK) * inK; transformed.y += lift(aux.x) + (1.0 - inK) * 0.6;`);
      s.fragmentShader = 'varying vec4 vAux; uniform float uSel;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>',
        `float on = 1.0 - smoothstep(0.35, 0.65, abs(vAux.x - uSel)); totalEmissiveRadiance += diffuseColor.rgb * vAux.y * (0.55 + on * 0.9) + vec3(0.62, 0.7, 0.8) * on * (0.10 + 0.34 * vAux.z * (1.0 - vAux.y));`);
    };
    scene.add(new THREE.Mesh(geo, mat));
    /* ---- the drum of words */
    const cv = DOC.createElement('canvas'), big = Math.min(renderer.capabilities.maxTextureSize || 4096, lite ? 2048 : 4096); cv.width = big; cv.height = Math.round(big * 0.1127);
    const g = cv.getContext('2d'), tx = new THREE.CanvasTexture(cv); tx.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); tx.generateMipmaps = true; tx.minFilter = THREE.LinearMipmapLinearFilter;
    const dh = Math.PI * 2 * RD * cv.height / cv.width, dg = new THREE.CylinderGeometry(RD, RD, dh, 128, 1, true);
    const dm = new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false }), dk = new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false, side: THREE.BackSide, opacity: 0.05 });
    const drum = new THREE.Group(); drum.add(new THREE.Mesh(dg, dk), new THREE.Mesh(dg, dm)); drum.rotation.y = -Math.PI / PANELS; scene.add(drum);
    let shown = -1;
    const paint = (i) => {
      if (shown === i) return; shown = i; const r = rows[i], pw = cv.width / PANELS, pad = pw * 0.05, lh = cv.height / LINES, fs = Math.round(lh * 0.6);
      g.clearRect(0, 0, cv.width, cv.height); g.font = '600 ' + fs + 'px Inter, -apple-system, system-ui, sans-serif'; g.textBaseline = 'middle';
      const L = lines(g, r, pw - pad * 2, PANELS * LINES), used = Math.min(LINES, L.length), top = (LINES - used) / 2;
      L.forEach((ln, k) => {
        const x0 = Math.floor(k / LINES) * pw + pad, y = (k % LINES + 0.5 + (L.length < LINES ? top : 0)) * lh;
        for (const [w, x, ww] of ln) {
          const m = r.m.get(w); g.fillStyle = m > 0 ? HOT : m < 0 ? COOL : r.isNew[w] ? '#FFFFFF' : 'rgba(214,222,232,0.72)'; g.fillText(r.words[w], x0 + x, y);
          if (r.isNew[w]) { g.fillRect(x0 + x, y + fs * 0.56, ww, Math.max(2, fs * 0.05)); }
        }
      });
      tx.needsUpdate = true;
    };
    /* ---- speeches as sparks, at the height of their day */
    const day = (d) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)) / 864e5, sd = rows.map((r) => day(r.d));
    const idx = (d) => { const t = day(d); let k = 0; while (k < n - 1 && sd[k + 1] <= t) k++; return k < n - 1 ? k + Math.max(0, (t - sd[k]) / (sd[k + 1] - sd[k])) : n - 1 + Math.min(1, Math.max(0, (t - sd[k]) / 45)); };
    const who = [...new Set(j.speeches.map((s) => s.who))], sp = j.speeches.map((s, k) => ({ s, i: idx(s.d), th: 1.05 + who.indexOf(s.who) / who.length * 4.0 + (k % 5) * 0.05, r: 2.42 + (k % 3) * 0.09 }));
    const pg = new THREE.BufferGeometry(), pp = new Float32Array(sp.length * 3), pc = new Float32Array(sp.length * 3), pi = new Float32Array(sp.length);
    sp.forEach((q, k) => { pp.set([q.r * Math.sin(q.th), y0 + q.i * STEP + 0.03, q.r * Math.cos(q.th)], k * 3); c.copy(q.s.tone >= 0 ? hot : cool).lerp(base.set(0xc8d2de), 1 - Math.min(1, Math.abs(q.s.tone) / 60)); pc.set([c.r, c.g, c.b], k * 3); pi[k] = q.i; });
    pg.setAttribute('position', new THREE.BufferAttribute(pp, 3)); pg.setAttribute('color', new THREE.BufferAttribute(pc, 3)); pg.setAttribute('aI', new THREE.BufferAttribute(pi, 1));
    const pm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { ...U, uPx: { value: 1 } },
      vertexShader: 'attribute vec3 color; attribute float aI; varying vec3 vC; uniform float uSel; uniform float uGap; uniform float uIn; uniform float uPx; ' + LIFT + ' void main(){ vec3 p = position; p.y += lift(aI); vec4 m = modelViewMatrix * vec4(p, 1.0); vC = color; gl_PointSize = uPx * 0.062 * uIn / -m.z; gl_Position = projectionMatrix * m; }',
      fragmentShader: 'varying vec3 vC; void main(){ float d = length(gl_PointCoord - 0.5) * 2.0; float a = 1.0 - smoothstep(0.55, 1.0, d); if (a < 0.02) discard; gl_FragColor = vec4(vC * 1.1, a * 0.85); }' });
    scene.add(new THREE.Points(pg, pm));
    /* ---- labels: the years on the left edge, the open statement on the right */
    const tags = [], yrs = new Map(); rows.forEach((r) => { const y = r.d.slice(0, 4); if (!yrs.has(y)) yrs.set(y, r.i); });
    for (const [y, i] of yrs) if (+y % 2) tags.push({ el: tag('<i>' + y + '</i>', '#8E99A8', 'r'), p: new THREE.Vector3(-2.3, 0, 0), i });
    const me = { el: tag('<b></b>', '#fff'), p: new THREE.Vector3(1.7, 0, 0.6) }; tags.push(me);
    let sel = n - 1, want = n - 1, alpha = 1;
    const place = () => {
      const lift = (i) => GAP * H.smooth(0, 1, H.clamp(i - U.uSel.value, 0, 1));
      for (const t of tags) if (t.i != null) t.p.y = yOf(t.i) + lift(t.i) + 0.03;
      const top = yOf(U.uSel.value) + STEP; drum.position.y = top + GAP / 2 + 0.1; me.p.set(radius(rows[want].tone) * 0.7, top - 0.02, radius(rows[want].tone) * 0.7);
    };
    const open = (i, moving) => {
      want = i; me.el.querySelector('b').textContent = H.md(rows[i].d) + ' · ' + word(rows[i].tone); me.w = null; show(rows, i, moving);
      if (still) { U.uSel.value = i; paint(i); place(); ctx.redraw(); }
    };
    scrub({ label: 'Statement', n, walk: true, fmt: (i) => yr(rows[i].d), on: open });
    paint(sel); open(sel); place();
    if (DOC.fonts && DOC.fonts.ready) DOC.fonts.ready.then(() => { shown = -1; paint(want); if (still) ctx.redraw(); });
    const picks = () => sp.map((q) => ({ p: new THREE.Vector3(pp[0], 0, 0).set(q.r * Math.sin(q.th), y0 + q.i * STEP + 0.03 + GAP * H.smooth(0, 1, H.clamp(q.i - U.uSel.value, 0, 1)), q.r * Math.cos(q.th)),
      kick: 'Speech · ' + yr(q.s.d), title: q.s.who, color: q.s.tone >= 0 ? HOT : COOL, rows: [['Tone', word(q.s.tone) + ' ' + sgn(q.s.tone)], ['Higher-rate words', String(q.s.hot)], ['Lower-rate words', String(q.s.cool)]], note: q.s.t }));
    return { scene, camera, target, tags, picks, frame: { w: 2.62, h: total / 2 + 0.5 }, passes: [new Grade({ exposure: 1.12, vignette: 0.26 })],
      resize(w, h, d) { pm.uniforms.uPx.value = h * d / (2 * Math.tan(15 * Math.PI / 180)) * 1.0; },
      update(t, dt) {
        if (U.uIn.value < 1) U.uIn.value = Math.min(1, U.uIn.value + dt / 1.5);
        const d = want - U.uSel.value; if (Math.abs(d) > 0.002) U.uSel.value += d * (1 - Math.exp(-dt * 9)); else U.uSel.value = want;
        const off = Math.abs(d) > 0.6 || U.uIn.value < 0.9; alpha += ((off ? 0 : 1) - alpha) * (1 - Math.exp(-dt * 12)); if (off && alpha < 0.05 && shown !== want && Math.abs(d) < 2) paint(want); if (!off && shown !== want) paint(want);
        dm.opacity = alpha; dk.opacity = alpha * 0.05; place();
      } };
  },
};

/* the sheet follows the slider: number, facts, the whole statement with every counted, new and removed word */
let busy = 0;
function line(rows, i) {
  const r = rows[i], n = rows.length - 1, lower = rows.filter((x) => x.tone < r.tone).length, w = (k) => k + (k === 1 ? ' word' : ' words');
  return (i === n ? 'The last statement reads ' : 'This one reads ') + word(r.tone).toLowerCase() + ': ' + w(r.hot) + ' for higher rates, ' + r.cool + ' for lower. Hotter than ' + lower + ' of the other ' + n + ' since 2019.';
}
function show(rows, i, moving) {
  const one = DOC.querySelector('.hub-one'); if (one && one.lastChild) one.lastChild.textContent = line(rows, i);
  const r = rows[i], p = rows[i - 1];
  put('big', word(r.tone) + ' ' + sgn(r.tone)); put('bigK', 'tone, ' + yr(r.d));
  put('did', 'The Fed ' + act(r.act)); put('rate', r.rate ? r.rate[0] + ' to ' + r.rate[1] + '%' : 'not given'); put('vote', r.vote ? r.vote[0] + ' to ' + r.vote[1] : 'not given');
  put('nq', r.nq30 == null ? 'no NQ data yet' : sgn(r.nq30, 2) + '%'); put('stDay', yr(r.d));
  clearTimeout(busy); busy = setTimeout(() => {
    const box = DOC.getElementById('fvText'); if (!box) return; box.textContent = '';
    const rm = new Map((r.rm || []).map((x) => [x[0], x[1]])), ends = new Set(r.ends), whole = p && r.isNew.reduce((a, b) => a + b, 0) > r.words.length * 0.7; let q = el('p'); box.append(q);
    if (whole) box.prepend(el('p', 'fv-note', 'Written from scratch: almost nothing of the statement before it is left.'));
    r.words.forEach((w, k) => {
      if (rm.has(k) && !whole) { const cut = rm.get(k).split(' '); q.append(el('del', '', cut.length > 24 ? cut.slice(0, 22).join(' ') + ' … (' + (cut.length - 22) + ' more words)' : cut.join(' ')), ' '); }
      const m = r.m.get(k), nw = r.isNew[k] && !whole; if (m || nw) q.append(el(nw ? 'ins' : 'span', m > 0 ? 'is-hot' : m < 0 ? 'is-cool' : '', w)); else q.append(w); q.append(' ');
      if (ends.has(k + 1) && k + 1 < r.words.length && q.textContent.length > 240) { q = el('p'); box.append(q); }
    });
  }, moving ? 160 : 0);
}
boot(hub);
