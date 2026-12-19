/* Hub 05 · Liquidity map (day-1219-hubs). Where the resting stops are for the next session: the prior day's high and low, the last
 * session's Asia (20:00-00:00 ET) and London (02:00-05:00 ET) highs and lows, each a glowing wall of liquidity around a column of light that
 * is price. A wall price already traded through after it formed is drained (grey, dashed, its pool falling away); a full one shimmers. The
 * model's most likely visit (nq/hubs/liquidity.json: the "Draw") pulses, with a beam from price to it. The other model levels are faint
 * rings, brighter the likelier a touch. Above price = buy-side stops (ice cyan), below = sell-side stops (pink).
 * Reads nq/hubs/liquidity.json + nq/dataroom.json (market files only, never an account). Focal point: the pulsing wall. */
import { boot, json, put, H, THREE } from './hubs.js?v=6';

const C_UP = 0x6fe8ff, C_DN = 0xff6fae, C_DRAIN = 0x7a8494, C_NOW = 0xffffff;
const ETF = (() => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }); } catch (e) { return null; } })();
function etMin(t) {
  if (ETF) { const p = ETF.formatToParts(new Date(t * 1000)); let h = 0, m = 0; for (const x of p) { if (x.type === 'hour') h = +x.value % 24; if (x.type === 'minute') m = +x.value; } return h * 60 + m; }
  const d = new Date((t - 5 * 3600) * 1000); return d.getUTCHours() * 60 + d.getUTCMinutes();     // EST fallback
}

/* the named pools of the last session from its 5m bars: a window's high / low, swept if a later bar of the session traded through */
function windows(nq5, from, to) {
  const t = nq5.t, out = { asia: null, london: null };
  const span = [['asia', 20 * 60, 24 * 60], ['london', 2 * 60, 5 * 60]];
  const inSess = []; for (let i = 0; i < t.length; i++) if (t[i] >= from && t[i] < to) inSess.push(i);
  for (const [k, a, b] of span) {
    let hi = -Infinity, lo = Infinity, end = -1;
    for (const i of inSess) { const m = etMin(t[i]); if (m >= a && m < b) { hi = Math.max(hi, nq5.h[i]); lo = Math.min(lo, nq5.l[i]); end = i; } }
    if (end < 0) continue;
    let sh = false, sl = false;
    for (const i of inSess) if (i > end) { if (nq5.h[i] > hi) sh = true; if (nq5.l[i] < lo) sl = true; }
    out[k] = { hi, lo, sh, sl };
  }
  return out;
}

const hub = {
  id: 'liquidity', still: 7, clear: 0x020206,
  bloom: { strength: 1.0, radius: 0.55, threshold: 0.22 },
  orbit: { yaw: 0.55, pitch: 0.2, dist: 17, minPitch: -0.25, maxPitch: 1.0, drift: 0.14 },
  scout: { match: /^NQ WEEK/, prefer: /cluster/i },
  one({ price, pools, draw }) {                             // day-1219-hubplus: today in one line
    const full = pools.filter((p) => !p.swept), up = full.filter((p) => p.up).length;
    const near = full.slice().sort((a, b) => Math.abs(a.px - price) - Math.abs(b.px - price))[0];
    return (draw ? 'Likeliest visit ' + H.int(draw.px) + ' (' + draw.name + ', ' + draw.p + '%), ' + H.int(Math.abs(draw.px - price)) + ' pts ' + (draw.px >= price ? 'up' : 'down') + '. '
      : 'Price ' + H.int(price) + '. ') + full.length + ' of ' + pools.length + ' stop pools still full (' + up + ' above, ' + (full.length - up) + ' below)'
      + (near ? '; nearest: ' + near.label.toLowerCase() + ', ' + H.int(Math.abs(near.px - price)) + ' pts away.' : '.');
  },
  async data() {
    const lq = await json('../../nq/hubs/liquidity.json');
    const dr = await json('../../nq/dataroom.json');
    const ss = dr.sessions || [];
    if (!ss.length || !isFinite(lq.price)) throw new Error('no liquidity levels yet');
    const S = ss[ss.length - 1];
    const price = +lq.price, adr = +lq.adr || (S.h - S.l) || 500;
    /* the session's 18:00 -> 17:00 ET window in epoch seconds, from the bars that carry its date */
    let w = { asia: null, london: null };
    if (dr.nq5 && dr.nq5.t && dr.nq5.t.length) {
      const end = dr.nq5.t[dr.nq5.t.length - 1] + 300, from = end - 23 * 3600;
      w = windows(dr.nq5, from, end);
    }
    const pools = [];
    const add = (k, label, px, swept) => { if (isFinite(px)) pools.push({ k, label, px, swept: !!swept, up: px >= price }); };
    add('pdh', 'Prior day high', S.h, price > S.h);
    add('pdl', 'Prior day low', S.l, price < S.l);
    if (w.asia) { add('ah', 'Asia high', w.asia.hi, w.asia.sh); add('al', 'Asia low', w.asia.lo, w.asia.sl); }
    if (w.london) { add('lh', 'London high', w.london.hi, w.london.sh); add('ll', 'London low', w.london.lo, w.london.sl); }
    /* the draw: "DOWN to 27,879.25 (prior-day VWAP) 43%" */
    let draw = null;
    const dt0 = (lq.today || []).find((x) => /^draw$/i.test(x.k || ''));
    if (dt0) { const m = /(UP|DOWN)\s+to\s+([\d,]+(?:\.\d+)?)\s*\(([^)]*)\)\s*(\d+)%/i.exec(dt0.v || ''); if (m) draw = { dir: m[1].toUpperCase(), px: +m[2].replace(/,/g, ''), name: m[3], p: +m[4] }; }
    const minor = (lq.levels || []).filter((l) => isFinite(l.price) && Math.abs(l.price - price) < adr * 1.1)
      .map((l) => ({ px: +l.price, p: +l.p_touch || 0, name: l.name || '' }));
    return { lq, S, price, adr, pools, draw, minor };
  },
  text({ lq, S, price, adr, pools, draw }) {
    put('span', 'for ' + H.md(lq.for_session || ''));
    put('big', draw ? H.pts(draw.px) : '—');
    put('bigK', draw ? 'likely visit · ' + draw.p + '%' : 'most likely visit');
    put('draw', draw ? (draw.dir === 'UP' ? '▲ ' : '▼ ') + H.int(Math.abs(draw.px - price)) + ' pts' : '—');
    put('drawK', draw ? draw.name : 'Likely visit');
    put('adr', '~' + H.int(adr) + ' pts');
    const full = pools.filter((p) => !p.swept).length;
    put('full', full + ' of ' + pools.length); put('fullK', pools.length - full + ' swept');
  },
  build(ctx, { price, adr, pools, draw, minor }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const pxs = pools.map((p) => p.px).concat([price]).concat(draw ? [draw.px] : []);
    const lo = Math.min(...pxs), hi = Math.max(...pxs), span = Math.max(hi - lo, adr * 0.35);
    const YS = 6.4 / span, mid = (lo + hi) / 2;
    const Y = (px) => (px - mid) * YS;
    const R = 3.4, rnd = H.rng(1219), lite = ctx.lite;
    const U = { uT: { value: 0 }, uA: { value: 0 } };
    const tags = [], walls = [];

    /* background: a dark vertical gradient + a faint floor glow */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(160, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.03,0.012,0.03), vec3(0.004,0.006,0.016), smoothstep(-0.3,0.5,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* a wall: an open cylinder band whose light streams upward (full) or a dashed grey band (drained) */
    const wallMat = (col, kind) => new THREE.ShaderMaterial({
      uniforms: { uT: U.uT, uA: U.uA, uC: { value: new THREE.Color(col) }, uK: { value: kind }, uP: { value: 0 }, uIn: { value: 0 } },
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vU; varying vec3 vN; varying vec3 vW; void main(){ vU = uv; vN = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: `uniform float uT; uniform float uA; uniform vec3 uC; uniform float uK; uniform float uP; uniform float uIn; varying vec2 vU; varying vec3 vN; varying vec3 vW;
        float h1(float x){ return fract(sin(x * 127.1) * 43758.5453); }
        void main(){
          float y = vU.y, x = vU.x;
          float core = exp(-pow((y - 0.5) * 7.0, 2.0));
          float edge = smoothstep(0.0, 0.08, y) * smoothstep(1.0, 0.92, y);
          vec3 V = normalize(cameraPosition - vW); float fr = 0.35 + 0.65 * pow(1.0 - abs(dot(normalize(vN), V)), 1.5);
          float col = floor(x * 180.0); float sp = 0.4 + h1(col) * 0.9;
          float str = smoothstep(0.82, 1.0, fract(y * 0.8 - uT * sp * 0.35 + h1(col + 3.0))) * (0.4 + 0.6 * h1(col + 7.0));
          float a;
          if (uK < 0.5) { a = (core * 0.85 + str * 0.5 * edge + 0.06 * edge) * fr; }
          else { float dash = step(0.5, fract(x * 48.0)); a = (core * 0.42 * dash + 0.05 * edge) * fr; }
          a *= (1.0 + uP * 1.6) * uIn;
          gl_FragColor = vec4(uC * a * uA, 1.0);
        }`,
    });

    /* a pool: a disc of points at the wall's height, slowly turning; drained pools drip downward */
    const glow = ctx.glowTexture(64);
    const mkPool = (y, col, n, drained) => {
      const p = new Float32Array(n * 3), s = new Float32Array(n);
      for (let i = 0; i < n; i++) { const a = rnd() * Math.PI * 2, r = R * (0.25 + 0.75 * Math.sqrt(rnd())); p[3 * i] = Math.cos(a) * r; p[3 * i + 1] = y + (rnd() - 0.5) * 0.08; p[3 * i + 2] = Math.sin(a) * r; s[i] = rnd(); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3));
      const m = new THREE.PointsMaterial({ size: drained ? 0.06 : 0.09, map: glow, color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      const pts = new THREE.Points(g, m); scene.add(pts);
      return { pts, g, m, s, y0: y, drained, n };
    };

    const picks = []; let sel = -1;
    pools.forEach((pl, i) => {
      const y = Y(pl.px), col = pl.swept ? C_DRAIN : pl.up ? C_UP : C_DN;
      const isDraw = draw && Math.abs(draw.px - pl.px) < 0.3;
      const mat = wallMat(col, pl.swept ? 1 : 0);
      const wall = new THREE.Mesh(new THREE.CylinderGeometry(R, R, 0.55, lite ? 72 : 128, 1, true), mat);
      wall.position.y = y; scene.add(wall);
      const pool = mkPool(y, col, pl.swept ? (lite ? 40 : 70) : (lite ? 160 : 280), pl.swept);
      walls.push({ wall, mat, pool, i, isDraw, swept: pl.swept });
      { const mn = minor.find((m) => Math.abs(m.px - pl.px) < 1), dd = pl.px - price, hx = '#' + new THREE.Color(col).getHexString();
        const card = { kick: (pl.up ? 'Buy-side stops' : 'Sell-side stops') + (pl.swept ? ' · swept' : ' · full'), title: pl.label, color: hx, i,
          rows: [['Price', H.pts(pl.px)], ['From price', (dd >= 0 ? '+' : '−') + H.pts(Math.abs(dd)) + ' pts'], ['Day ranges', (Math.abs(dd) / Math.max(1, adr)).toFixed(2)]].concat(mn ? [['Model touch', Math.round(mn.p * 100) + '%']] : []).concat(isDraw ? [['Likeliest visit', draw.p + '%']] : []),
          note: pl.swept ? 'Price already traded through it: the stops there are gone.' : 'Untouched since it formed: stops still rest ' + (pl.up ? 'above' : 'below') + ' it.' };
        for (let q = 0; q < 8; q++) { const a = q / 8 * Math.PI * 2; picks.push({ ...card, p: new THREE.Vector3(Math.sin(a) * R, y, Math.cos(a) * R) }); } }
      const hex = '#' + new THREE.Color(col).getHexString();
      const a = 0.55 + (i % 2) * 0.35;
      tags.push({ el: ctx.tag('<b>' + pl.label + '</b> <i>' + H.pts(pl.px) + (pl.swept ? ' · swept' : ' · full') + '</i>', hex, ''), p: new THREE.Vector3(Math.sin(a) * R, y, Math.cos(a) * R), hide: true });
    });

    /* the minor model levels: faint rings, brightness = chance of a touch */
    if (minor.length) {
      const segs = 64, lp = [], lc = [];
      for (const m of minor) {
        const y = Y(m.px); if (y < -6.5 || y > 6.5) continue;
        const c = new THREE.Color(m.px >= price ? C_UP : C_DN).multiplyScalar(0.12 + 0.5 * m.p), r = R * 0.62;
        for (let k = 0; k < segs; k++) { const a0 = k / segs * Math.PI * 2, a1 = (k + 1) / segs * Math.PI * 2; lp.push(Math.cos(a0) * r, y, Math.sin(a0) * r, Math.cos(a1) * r, y, Math.sin(a1) * r); lc.push(c.r, c.g, c.b, c.r, c.g, c.b); }
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(lc, 3));
      var minorM = new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.LineSegments(g, minorM));
    }

    /* price: a column of light through every level, and a bright ring at the last price */
    const yP = Y(price), yTop = Math.max(...pools.map((p) => Y(p.px)), yP) + 1.2, yBot = Math.min(...pools.map((p) => Y(p.px)), yP) - 1.2;
    const colM = new THREE.ShaderMaterial({
      uniforms: { uT: U.uT, uA: U.uA, uY: { value: yP } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying float vY; varying vec3 vN; varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position,1.0); vY = w.y; vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'uniform float uT; uniform float uA; uniform float uY; varying float vY; varying vec3 vN; varying vec3 vW; void main(){ vec3 V = normalize(cameraPosition - vW); float f = abs(dot(normalize(vN), V)); float k = exp(-abs(vY - uY) * 0.35) * (0.55 + 0.45 * f); float flow = 0.75 + 0.25 * sin(vY * 3.0 - uT * 2.0); gl_FragColor = vec4(vec3(0.85, 0.9, 1.0) * k * flow * 0.55 * uA, 1.0); }',
    });
    const column = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, yTop - yBot, 12, 1, true), colM);
    column.position.y = (yTop + yBot) / 2; scene.add(column);
    const ringM = new THREE.MeshBasicMaterial({ color: C_NOW, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const ring = new THREE.Mesh(new THREE.TorusGeometry(R * 0.36, 0.025, 8, 96), ringM); ring.rotation.x = Math.PI / 2; ring.position.y = yP; scene.add(ring);
    const orb = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    orb.position.set(0, yP, 0); orb.scale.setScalar(1.3); scene.add(orb);
    tags.push({ el: ctx.tag('<b>Price</b> <i>' + H.pts(price) + '</i>', '#ffffff', 'r'), p: new THREE.Vector3(-R * 0.36, yP, 0), hide: true });

    /* the draw: its own wall (if no named pool sits there) + a beam from price with sparks running down / up it */
    let drawWall = walls.find((w) => w.isDraw), beam = null, sparks = null;
    if (draw) {
      const y = Y(draw.px), col = draw.px >= price ? C_UP : C_DN;
      if (!drawWall) {
        const mat = wallMat(col, 0), wall = new THREE.Mesh(new THREE.CylinderGeometry(R * 0.82, R * 0.82, 0.55, lite ? 72 : 128, 1, true), mat);
        wall.position.y = y; scene.add(wall);
        drawWall = { wall, mat, pool: mkPool(y, col, lite ? 140 : 240, false), i: pools.length, isDraw: true, swept: false };
        walls.push(drawWall);
      }
      tags.push({ el: ctx.tag('<b>Likely visit ' + draw.p + '%</b> <i>' + H.pts(draw.px) + ' · ' + draw.name + '</i>', '#' + new THREE.Color(col).getHexString(), 'r'), p: new THREE.Vector3(-R * 0.82 * 0.7, y, R * 0.82 * 0.7), hide: true });
      const L = Math.abs(y - yP), bm = new THREE.ShaderMaterial({
        uniforms: { uT: U.uT, uA: U.uA, uC: { value: new THREE.Color(col) }, uD: { value: y < yP ? 1 : -1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: 'uniform float uT; uniform float uA; uniform vec3 uC; uniform float uD; varying vec2 vU; void main(){ float d = fract(vU.y * 6.0 + uT * 0.9 * uD); float k = smoothstep(0.0, 0.25, d) * smoothstep(0.6, 0.25, d); gl_FragColor = vec4(uC * (0.25 + 0.9 * k) * uA, 1.0); }',
      });
      beam = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, L, 8, 1, true), bm); beam.position.set(0, (y + yP) / 2, 0); scene.add(beam);
      const ns = lite ? 24 : 48, sp = new Float32Array(ns * 3), ss = new Float32Array(ns);
      for (let i = 0; i < ns; i++) { ss[i] = rnd(); sp[3 * i] = (rnd() - 0.5) * 0.25; sp[3 * i + 2] = (rnd() - 0.5) * 0.25; }
      const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
      sparks = { g: sg, s: ss, n: ns, y0: yP, y1: y, m: new THREE.PointsMaterial({ size: 0.16, map: glow, color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }) };
      scene.add(new THREE.Points(sg, sparks.m));
    }

    return {
      scene, camera, target: new THREE.Vector3(0, (yTop + yBot) / 2 - 0.9, 0), tags, picks,
      onPick: (it) => { sel = it ? it.i : -1; },
      fit: (a) => (a < 0.7 ? 1.42 : a < 1.1 ? 1.08 : 0.85),
      shift: (a) => (a < 0.8 ? 0.16 : 0),
      update(t, dt) {
        U.uT.value = t; U.uA.value = H.ease(t / 1.5);
        ringM.opacity = 0.9 * H.smooth(0.2, 1.2, t); orb.material.opacity = 0.75 * H.smooth(0.2, 1.2, t) * (0.85 + 0.15 * Math.sin(t * 2.0));
        if (minorM) minorM.opacity = H.smooth(1.0, 2.4, t);
        for (const w of walls) {
          const q = H.smooth(0.4 + w.i * 0.18, 1.4 + w.i * 0.18, t);
          w.mat.uniforms.uIn.value = q;
          const pulse = w.isDraw || w.i === sel ? 0.5 + 0.5 * Math.sin(t * 3.2) : 0;
          w.mat.uniforms.uP.value = pulse;
          if (w.isDraw || w.i === sel) w.wall.scale.set(1 + 0.04 * pulse, 1 + 0.6 * pulse, 1 + 0.04 * pulse); else w.wall.scale.set(1, 1, 1);
          const P = w.pool; P.m.opacity = q * (P.drained ? 0.5 : 0.75 + 0.25 * pulse); P.pts.rotation.y = t * (P.drained ? 0.02 : 0.06) * (w.i % 2 ? -1 : 1);
          if (P.drained && dt) { const a = P.g.attributes.position; for (let k = 0; k < P.n; k++) { let y = a.getY(k) - dt * (0.15 + 0.35 * P.s[k]); if (y < P.y0 - 1.6) y = P.y0; a.setY(k, y); } a.needsUpdate = true; }
        }
        if (sparks) {
          sparks.m.opacity = H.smooth(2.0, 3.0, t);
          const a = sparks.g.attributes.position;
          for (let k = 0; k < sparks.n; k++) { const f = (sparks.s[k] + t * 0.22) % 1; a.setY(k, H.lerp(sparks.y0, sparks.y1, f * f)); }
          a.needsUpdate = true;
        }
        for (const g of tags) g.hide = t < 2.4;
      },
    };
  },
};
boot(hub);
