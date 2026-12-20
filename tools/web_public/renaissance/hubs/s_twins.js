/* Hub 07 · Twin days (day-1219-hubs). The last NQ session's shape (30-min closes from the open, in day-ranges) drawn as a line of
 * light; its five closest past sessions are ghost lines lying almost on top of it, and at the session's end each ghost peels off into
 * what that day's NEXT session did, fanning out in depth: up in cyan, down in pink. Data: nq/hubs/twin_days.json (built nightly by
 * tools/hubs/twin_days_build.py from data/NQ_15m.csv), with its honest walk-forward score. Context, never a signal. Market data only,
 * never an account or a bot. Focal point: the split where the ghosts peel off.
 * day-1220-hubs-twins (owner 12-20 "make each one look better with more information"): the closer a twin, the brighter its glow (3D +
 * chips); a scrub chart in the sheet (touch and drag on the phone, the mouse on a PC) moves a light across every path in 3D and reads
 * the half hour; the verdict bar (up / flat / down next session); each twin's date with that day's releases (data/news/events.csv +
 * the heavyweights' report dates); the hit rate with the last 20 calls (the builder's walk-forward score). Data text goes in as text. */
import { boot, json, put, H, THREE } from './hubs.js?v=7';

const X0 = -6, X1 = 0, X2 = 6;          // the last session runs X0 -> X1, the next one X1 -> X2
const YS = 3.4;                               // one day-range = 3.4 units
const C_TODAY = 0xcdd3da, C_GHOST = 0xcfd8ff, C_UP = 0x6fe8ff, C_DN = 0xff6fae;
const DOC = document;
const ST = { i: -1, pick: -1, scene: null, chips: [], svg: null };
const yr = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? H.MON[+m[2] - 1] + ' ' + (+m[3]) + " '" + m[1].slice(2) : ''; };

/* ------------------------------------------------------------------ the sheet (day-1220-hubs-twins) */
const sg = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x));
const dirOf = (tw) => tw.next_dir || (tw.next_move > 0 ? 'up' : tw.next_move < 0 ? 'down' : 'flat');
function ageDays(iso) {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  const n = (x) => Date.UTC(+x.slice(0, 4), +x.slice(5, 7) - 1, +x.slice(8, 10)) / 864e5;
  return /^\d{4}-\d\d-\d\d/.test(iso || '') ? Math.round(n(p) - n(iso)) : 0;
}
/* brightness per twin: the closest is 1, the least alike of the five 0 (plus its own % so a set of near-equal twins glows evenly) */
function glows(tw) {
  const s = tw.map((t) => +t.sim || 0), mx = Math.max(...s), mn = Math.min(...s);
  return s.map((v) => (mx - mn < 1 ? 0.8 : 0.25 + 0.75 * (v - mn) / (mx - mn)));
}
/* half hour i of the 92 (46 last session + 46 next) -> its ET clock time (a session runs 6 PM -> 5 PM ET) */
function clock(i) {
  const m = (18 * 60 + 30 * ((i % 46) + 1)) % (24 * 60), h = Math.floor(m / 60), mm = m % 60;
  return (h % 12 || 12) + ':' + String(mm).padStart(2, '0') + (h < 12 ? ' AM' : ' PM');
}
function el(tag, cls, text) { const e = DOC.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

function sheet(d, atr) {
  const T = d.today.path, tw = d.twins, G = glows(tw), end = T[T.length - 1];
  /* the chart: x 0..400 = 92 half hours, y from the lowest to the highest value on screen */
  const svg = DOC.getElementById('twSvg'); if (!svg) return;
  const NS = svg.namespaceURI, mk = (t, a) => { const e = DOC.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); svg.appendChild(e); return e; };
  const ser = [{ v: T.slice(), cls: 'now', k: -1 }];
  tw.forEach((t, k) => { ser.push({ v: t.path.slice(), cls: 'gh', k }); ser.push({ v: t.next.map((x) => end + x), cls: dirOf(t), k, nx: true }); });
  let lo = 0, hi = 0; for (const s of ser) for (const x of s.v) { lo = Math.min(lo, x); hi = Math.max(hi, x); }
  const pad = (hi - lo) * 0.08 || 0.1; lo -= pad; hi += pad;
  const X = (i) => (i / 91) * 400, Y = (v) => 92 - ((v - lo) / (hi - lo)) * 92;
  const dOf = (v, off) => v.map((x, i) => (i ? 'L' : 'M') + X(i + off).toFixed(1) + ' ' + Y(x).toFixed(1)).join('');
  mk('path', { class: 'zero', d: 'M0 ' + Y(0).toFixed(1) + 'L400 ' + Y(0).toFixed(1) });
  for (const s of ser) {
    const off = s.nx ? 45 : 0, v = s.nx ? [end].concat(s.v) : s.v;
    if (s.k < 0) { mk('path', { class: 'now-g', d: dOf(v, off) }); s.p = mk('path', { class: 'now', d: dOf(v, off) }); continue; }
    const g = G[s.k];
    if (s.nx) mk('path', { class: s.cls + ' tw-t', 'data-k': s.k, d: dOf(v, off), 'stroke-width': (3 + 6 * g).toFixed(1), 'stroke-opacity': (0.06 + 0.16 * g).toFixed(2) });
    s.p = mk('path', { class: s.cls + ' tw-t', 'data-k': s.k, d: dOf(v, off), 'stroke-width': s.nx ? (1 + 1.2 * g).toFixed(1) : '1', 'stroke-opacity': (s.nx ? 0.35 + 0.6 * g : 0.12 + 0.3 * g).toFixed(2) });
  }
  const cur = mk('path', { class: 'cur', d: 'M0 0L0 92' });
  const dots = ser.map((s) => mk('circle', { class: s.k < 0 ? 'now' : s.nx ? s.cls : 'now', r: s.k < 0 ? 3 : 2.4 }));
  const read = DOC.getElementById('twRead');
  const show = (i) => {
    ST.i = i;
    svg.classList.toggle('is-scrub', i >= 0);
    if (ST.scene) ST.scene.scrub(i);
    if (i < 0) { read.textContent = 'Touch and drag the paths to read any half hour'; return; }
    cur.setAttribute('d', 'M' + X(i).toFixed(1) + ' 0L' + X(i).toFixed(1) + ' 92');
    ser.forEach((s, k) => {
      const inDay = i <= 45, ok = s.nx ? !inDay || i === 45 : inDay, v = s.nx ? (i === 45 ? end : s.v[i - 46]) : s.v[i];
      const pk = ST.pick >= 0 && s.k >= 0 && s.k !== ST.pick;
      dots[k].style.display = ok && !(s.k >= 0 && !s.nx && !inDay) && !pk ? '' : 'none';
      if (ok) { dots[k].setAttribute('cx', X(i).toFixed(1)); dots[k].setAttribute('cy', Y(v).toFixed(1)); }
    });
    read.textContent = '';
    if (i <= 45) {
      const mv = T[i] * atr, av = tw.reduce((a, t) => a + t.path[i], 0) / tw.length * atr;
      read.append(el('b', null, H.md(d.today.d) + ' ' + clock(i) + ' ET'), ' · last ' + sg(mv) + ' pts · twins ' + sg(av));
    } else {
      const j = i - 46, vs = tw.map((t) => t.next[j] * atr), up = vs.filter((x) => x > 0).length, av = vs.reduce((a, x) => a + x, 0) / vs.length;
      read.append(el('b', null, 'Next session ' + clock(i) + ' ET'), ' · twins avg ' + sg(av) + ' · ' + up + ' of ' + vs.length + ' up');
    }
  };
  const at = (e) => { const r = svg.getBoundingClientRect(); return Math.round(H.clamp((e.clientX - r.left) / Math.max(1, r.width), 0, 1) * 91); };
  let held = false;
  svg.addEventListener('pointerdown', (e) => { held = true; try { svg.setPointerCapture(e.pointerId); } catch (x) { /* */ } show(at(e)); });
  svg.addEventListener('pointermove', (e) => { if (held || e.pointerType === 'mouse') show(at(e)); });
  const up = (e) => { held = false; if (e.pointerType !== 'mouse') setTimeout(() => { if (!held) show(-1); }, 1600); };
  svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up);
  svg.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse' && !held) show(-1); });
  ST.svg = svg; ST.show = show;

  /* the verdict bar: how many twins closed up / flat / down the session after */
  const b = (d.verdict && d.verdict.bar) || { up: tw.filter((t) => dirOf(t) === 'up').length, flat: tw.filter((t) => dirOf(t) === 'flat').length, down: tw.filter((t) => dirOf(t) === 'down').length };
  const vb = DOC.getElementById('twVbar');
  if (vb) for (const k of ['up', 'flat', 'down']) if (b[k]) { const i = el('i', k); i.style.flexGrow = String(b[k]); vb.appendChild(i); }
  const vk = DOC.getElementById('twVk'); if (vk) vk.textContent = b.up + ' up · ' + b.flat + ' flat · ' + b.down + ' down';

  /* the hit rate: the last 20 calls, filled = right */
  const sc = d.score || {}, rc = sc.recent || [], dots2 = DOC.getElementById('twDots');
  if (dots2) for (const r of rc) { const i = el('i', r.right ? 'ok' : ''); i.title = H.md(r.d) + ': called ' + r.call + ', went ' + r.real; dots2.appendChild(i); }
  const hk = DOC.getElementById('twHitK');
  if (hk) hk.textContent = rc.length ? rc.filter((r) => r.right).length + ' of ' + rc.length + ' right' : 'No calls graded yet';
  const ag = sc.agree && sc.agree['5-0'];
  if (ag && ag[1]) put('scoreK', 'Right since ' + (sc.since || '').slice(0, 4) + ' · all 5 agree ' + Math.round(100 * ag[0] / ag[1]) + '%');

  /* one chip per twin: brighter = more alike; tap lights its path in the chart and the 3D view */
  const list = DOC.getElementById('twList');
  if (list) {
    tw.forEach((t, k) => {
      const c = el('button', 'tw-chip'); c.type = 'button'; c.setAttribute('aria-pressed', 'false');
      c.style.setProperty('--g', G[k].toFixed(2)); c.style.setProperty('--tw-c', 'var(--tw-' + ({ up: 'up', down: 'dn', flat: 'fl' })[dirOf(t)] + ')');
      const ev = (t.events || []).join(', ');
      c.append(el('b', null, yr(t.d)), el('span', 's', (t.dow ? t.dow + ' · ' : '') + t.sim + '% alike'), el('span', 'e', ev || 'No big release'),
        el('span', 'n', 'Next ' + sg(Math.round(t.next_move * atr)) + ' pts'));
      c.setAttribute('aria-label', yr(t.d) + ', ' + t.sim + ' percent alike, ' + (ev || 'no big release') + ', next session ' + sg(Math.round(t.next_move * atr)) + ' points');
      c.addEventListener('click', () => pick(ST.pick === k ? -1 : k));
      list.appendChild(c); ST.chips.push(c);
    });
  }
}
function pick(k) {
  ST.pick = k;
  ST.chips.forEach((c, i) => c.setAttribute('aria-pressed', String(i === k)));
  if (ST.svg) { ST.svg.classList.toggle('has-pick', k >= 0); ST.svg.querySelectorAll('path.tw-t').forEach((p) => p.classList.toggle('is-pick', +p.getAttribute('data-k') === k)); }
  if (ST.scene) ST.scene.pick(k);
  if (ST.show && ST.i >= 0) ST.show(ST.i);
}

const hub = {
  id: 'twins', still: 9, clear: 0x030302,
  bloom: { strength: 0.95, radius: 0.5, threshold: 0.3 },
  orbit: { yaw: -0.22, pitch: 0.16, dist: 19, minPitch: -0.3, maxPitch: 1.1, drift: 0.12 },
  scout: { match: /^NQ WEEK/, prefer: /2% up day/i },
  one(d) {                                                  // day-1219-hubplus: today in one line
    const v = d.verdict || {}, n = v.n || d.twins.length, up = v.up || 0, med = v.median_pts || 0, s = d.score || {};
    const hit = s.tries ? Math.round((100 * s.hits) / s.tries) : null;
    return (up * 2 > n ? up + ' of ' + n + ' twins went up next' : up * 2 < n ? (n - up) + ' of ' + n + ' twins went down next' : 'The twins split evenly')
      + ', median ' + (med > 0 ? '+' : med < 0 ? '−' : '') + H.int(Math.abs(med)) + ' pts. ' + (hit != null ? 'Their calls are right ' + hit + '% of the time: a coin, so context only.' : 'Context only.');
  },
  async data() {
    const d = await json('../../nq/hubs/twin_days.json');
    if (!d.today || !d.today.path || !(d.twins || []).length) throw new Error('nq/hubs/twin_days.json has no twins yet');
    return d;
  },
  text(d) {
    const v = d.verdict || {}, atr = d.today.atr || 0, up = v.up || 0, n = v.n || d.twins.length;
    put('span', 'after ' + H.md(d.today.d));
    put('big', up + ' of ' + n);
    put('bigK', 'twins went up next');
    put('cap', 'The light is the last session. The ghosts are the ' + n + ' past sessions most like it; past the split they show what came next. '
      + 'Context only: twins call the next day about as well as a coin.');
    const med = v.median_pts; put('med', (med > 0 ? '+' : med < 0 ? '−' : '') + H.int(Math.abs(med || 0)) + ' pts'); put('medK', 'Median next session');
    const b = d.twins[0]; put('best', yr(b.d)); put('bestK', 'Closest twin · ' + b.sim + '%');
    const s = d.score || {};
    if (s.tries) { put('score', Math.round(100 * s.hits / s.tries) + '%'); put('scoreK', 'Right since ' + (s.since || '').slice(0, 4) + ' · coin 50%'); }
    const age = ageDays(d.today.d);
    if (age > 4) put('span', 'after ' + H.md(d.today.d) + ' · ' + age + ' days old');
    sheet(d, atr);
  },
  build(ctx, d) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const T = d.today.path, n0 = T.length, end = T[n0 - 1], atr = d.today.atr || 0;
    const xa = (i, n, a, b) => a + (b - a) * (n === 1 ? 1 : i / (n - 1));
    const tags = [], seg = [];

    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.035,0.03,0.018), vec3(0.004,0.004,0.006), smoothstep(-0.2,0.5,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* a line of light along points; drawn in over time with setDrawRange (TubeGeometry indices run along the curve) */
    const line = (pts, rad, col, op, segs) => {
      const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
      const g = new THREE.TubeGeometry(curve, segs, rad, 6, false);
      const m = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      const mesh = new THREE.Mesh(g, m); scene.add(mesh);
      const total = g.index ? g.index.count : g.attributes.position.count;
      g.setDrawRange(0, 0);
      return { mesh, g, m, total, curve, op };
    };

    /* the last session: a bright tube + a soft wide glow tube under it */
    const tp = T.map((v, i) => new THREE.Vector3(xa(i, n0, X0, X1), v * YS, 0));
    const today = line(tp, 0.07, C_TODAY, 1, 180), todayGlow = line(tp, 0.2, 0x49515b, 0.35, 120);
    seg.push({ L: today, t0: 0.3, t1: 2.6 }, { L: todayGlow, t0: 0.3, t1: 2.6 });

    /* the twins: their own day as a ghost (almost on top of the light), then their next session peeling off in depth */
    const heads = [], nT = d.twins.length, picks = [], G = glows(d.twins), paths = [];
    let picked = -1;
    d.twins.forEach((tw, k) => {
      const zf = (k - (nT - 1) / 2) * 1.25, g = G[k];                              // g: 1 = the closest twin, the brightest glow
      const gp = tw.path.map((v, i) => new THREE.Vector3(xa(i, tw.path.length, X0, X1), v * YS, -0.12 * (k + 1)));
      const gL = line(gp, 0.018 + 0.014 * g, C_GHOST, 0.2 + 0.4 * g, 120); seg.push({ L: gL, t0: 1.6 + k * 0.12, t1: 3.0 + k * 0.12 });
      const nx = tw.next, nn = nx.length, col = dirOf(tw) === 'flat' ? 0xb8c0cc : tw.next_move >= 0 ? C_UP : C_DN;
      const np = [new THREE.Vector3(X1, end * YS, -0.12 * (k + 1))];
      nx.forEach((v, i) => { const f = (i + 1) / nn, e = f * f * (3 - 2 * f); np.push(new THREE.Vector3(xa(i + 1, nn + 1, X1, X2), (end + v) * YS, H.lerp(-0.12 * (k + 1), zf, e))); });
      const nL = line(np, 0.03 + 0.025 * g, col, 0.45 + 0.55 * g, 160), nG = line(np, 0.1 + 0.12 * g, col, 0.06 + 0.24 * g, 100);
      paths.push({ day: gp, next: np, col });
      const t0 = 3.2 + k * 0.35; seg.push({ L: nL, t0, t1: t0 + 2.2 }, { L: nG, t0, t1: t0 + 2.2 });
      const last = np[np.length - 1];
      const hd = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      hd.scale.setScalar(0.45 + 0.45 * g); scene.add(hd); heads.push({ hd, curve: nL.curve, t0, t1: t0 + 2.2, nL, nG, gL, op: [nL.op, nG.op, gL.op] });
      const sgA = (x) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.int(Math.abs(x * atr));
      picks.push({ p: last, kick: 'Twin ' + (k + 1) + ' of ' + nT + ' · ' + tw.sim + '% alike', title: yr(tw.d), color: '#' + new THREE.Color(col).getHexString(), k,
        rows: [['That day', (tw.events || []).join(', ') || 'No big release'], ['Next session', H.md(tw.next_d)], ['Close vs open', sgA(tw.next_move) + ' pts'], ['Best high', sgA(tw.next_hi) + ' pts'], ['Worst low', sgA(tw.next_lo) + ' pts']],
        note: 'Its path past the split is what that day did next; the others dim while it is picked.' });
      picks.push({ ...picks[picks.length - 1], p: np[Math.floor(np.length / 2)] });
      const pts = Math.round(tw.next_move * atr);
      tags.push({ el: ctx.tag('<b>' + yr(tw.d) + '</b> <i>next ' + (pts > 0 ? '+' : pts < 0 ? '−' : '') + H.int(Math.abs(pts)) + ' pts</i>', '#' + new THREE.Color(col).getHexString(), ''), p: last.clone().add(new THREE.Vector3(0.15, 0, 0)), hide: true, at: t0 + 2.0 });
    });

    /* the split: a tall glass pane where the last session ends */
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(7.5, 9), new THREE.ShaderMaterial({
      uniforms: { uA: { value: 0 }, uT: { value: 0 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uA; uniform float uT; varying vec2 vU; void main(){ float e = smoothstep(0.0, 0.25, vU.y) * smoothstep(1.0, 0.75, vU.y) * smoothstep(0.0, 0.2, vU.x) * smoothstep(1.0, 0.8, vU.x); float s = smoothstep(0.985, 1.0, sin((vU.y - uT * 0.05) * 60.0) * 0.5 + 0.5); gl_FragColor = vec4(vec3(0.65, 0.69, 0.75) * (0.04 + 0.08 * s) * e * uA, 1.0); }',
    }));
    pane.rotation.y = Math.PI / 2; pane.position.set(X1, end * YS * 0.5, 0); scene.add(pane);
    const split = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xdfe3e8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    split.position.set(X1, end * YS, 0); split.scale.setScalar(1.4); scene.add(split);

    /* floor: the zero line (the open) and +-1 day-range, faint */
    const fl = [], fc = [];
    for (const y of [-1, -0.5, 0, 0.5, 1]) { const k = y === 0 ? 0.35 : 0.12; fl.push(X0, y * YS, 0, X2, y * YS, 0); fc.push(k, k * 0.9, k * 0.6, k, k * 0.9, k * 0.6); }
    const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(fl, 3)); fg.setAttribute('color', new THREE.Float32BufferAttribute(fc, 3));
    const fm = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.LineSegments(fg, fm));

    const mv = Math.round(end * atr);
    tags.push({ el: ctx.tag('<b>Last session</b> <i>' + H.md(d.today.d) + ' · ' + (mv >= 0 ? '+' : '−') + H.int(Math.abs(mv)) + ' pts</i>', '#cdd3da', 'r'), p: new THREE.Vector3(X1 - 0.2, end * YS + 0.55, 0), hide: true, at: 2.4 });
    tags.push({ el: ctx.tag('<i>Open · 6 PM ET</i>', '#cdd3da', ''), p: new THREE.Vector3(X0, 0.35, 0), hide: true, at: 2.4 });
    tags.push({ el: ctx.tag('<i>What came next →</i>', '#dfe3e8', ''), p: new THREE.Vector3(X1 + 0.3, end * YS + 2.6, 0), hide: true, at: 3.2 });

    /* the scrub (day-1220-hubs-twins): a thin pane of light at the half hour the finger is on, a bead on every path there */
    const cur = new THREE.Mesh(new THREE.PlaneGeometry(0.05, 9), new THREE.MeshBasicMaterial({ color: 0xeef1f5, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    cur.rotation.y = Math.PI / 2; scene.add(cur);
    const bead = (c, sz) => { const b = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: c, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); b.scale.setScalar(sz); scene.add(b); return b; };
    const bNow = bead(0xffffff, 0.9), bTw = paths.map((p) => bead(p.col, 0.6));
    let scrubI = -1, scrubA = 0;
    const scrubTo = (i) => {
      scrubI = i; if (i < 0) return;
      const inDay = i <= 45, P = inDay ? tp[i] : null;
      if (P) bNow.position.copy(P);
      paths.forEach((p, k) => { const q = inDay ? p.day[Math.min(i, p.day.length - 1)] : p.next[Math.min(i - 45, p.next.length - 1)]; bTw[k].position.copy(q); });
      const x = inDay ? tp[i].x : paths.length ? paths[0].next[Math.min(i - 45, paths[0].next.length - 1)].x : X1;
      cur.position.set(x, end * YS * 0.5, 0);
    };
    ST.scene = { scrub: (i) => { scrubTo(i); if (ctx.redraw) ctx.redraw(); }, pick: (k) => { picked = k; if (ctx.redraw) ctx.redraw(); } };

    const midY = H.clamp(end * YS * 0.5, -3, 3);
    return {
      scene, camera, target: new THREE.Vector3(0.3, midY - 0.4, 0), tags, picks,
      onPick: (it) => { picked = it ? it.k : -1; ST.chips.forEach((c, i) => c.setAttribute('aria-pressed', String(i === picked))); },
      fit: (a) => (a < 0.7 ? 2.3 : a < 1.1 ? 1.2 : 0.85),
      shift: (a) => (a < 0.8 ? 0.2 : 0),
      update(t) {
        for (const s of seg) {
          const k = H.ease(H.clamp((t - s.t0) / (s.t1 - s.t0), 0, 1));
          s.L.g.setDrawRange(0, Math.floor(s.L.total * k / 6) * 6);
          s.L.m.opacity = s.L.op * Math.min(1, k * 4);
        }
        scrubA = H.clamp(scrubA + (scrubI >= 0 ? 0.15 : -0.08), 0, 1);
        cur.material.opacity = 0.35 * scrubA;
        bNow.material.opacity = scrubI >= 0 && scrubI <= 45 ? scrubA : 0;
        bTw.forEach((b, i) => { b.material.opacity = scrubA * (scrubI >= 0 && (picked < 0 || picked === i) ? 0.95 : 0); });
        if (picked >= 0) heads.forEach((h, i) => { const dim = i === picked ? 1.25 : 0.18; h.nL.m.opacity = Math.min(1, h.op[0] * dim); h.nG.m.opacity = h.op[1] * dim; h.gL.m.opacity = h.op[2] * dim; });
        for (const h of heads) {
          const k = H.clamp((t - h.t0) / (h.t1 - h.t0), 0, 1);
          const loop = t > h.t1 + 1.5 ? ((t - h.t1 - 1.5) * 0.18) % 1 : null;           // after the reveal, a spark keeps running each path
          const f = loop == null ? H.ease(k) : loop;
          h.hd.position.copy(h.curve.getPointAt(Math.min(0.999, f)));
          h.hd.material.opacity = (loop == null ? (k > 0 && k < 1 ? 1 : k >= 1 ? 0.8 : 0) : 0.55 + 0.45 * Math.sin(f * Math.PI)) * (picked >= 0 && heads.indexOf(h) !== picked ? 0.2 : 1);
        }
        pane.material.uniforms.uA.value = H.smooth(2.2, 3.2, t); pane.material.uniforms.uT.value = t;
        split.material.opacity = H.smooth(2.3, 3.0, t) * (0.75 + 0.25 * Math.sin(t * 2.2));
        fm.opacity = H.smooth(0.2, 1.4, t);
        for (const g of tags) g.hide = t < g.at;
      },
    };
  },
};
boot(hub);
