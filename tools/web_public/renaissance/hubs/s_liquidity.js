/* Hub 05 · Liquidity map (day-1219-hubs). Where the resting stops are for the next session: the prior day's high and low, the last
 * session's Asia (20:00-00:00 ET) and London (02:00-05:00 ET) highs and lows, each a glowing wall of liquidity around a column of light that
 * is price. A wall price already traded through after it formed is drained (grey, dashed, its pool falling away); a full one shimmers. The
 * model's most likely visit (nq/hubs/liquidity.json: the "Draw") pulses, with a beam from price to it. The other model levels are faint
 * rings, brighter the likelier a touch. Above price = buy-side stops (ice cyan), below = sell-side stops (pink).
 * Reads nq/hubs/liquidity.json + nq/dataroom.json (market files only, never an account). Focal point: the pulsing wall.
 * day-1220-hubs-liquidity (owner 12-20 "make each one look better with more information"): a wall ripples when price comes near it; a
 * stream of light drifts from the whole map toward the day's Draw; every wall carries its distance in points and how often a wall like it
 * was traded through the next session (nq/hubs/liq_walls.json, tools/hubs/liq_walls_build.py, nightly); the model's faint rings tap open
 * their kind's history (liquidity.json kinds: 'prior-day value high: touched on 72% of 1,063 days'); a replay slider walks the last session
 * Asia -> London -> New York along a helix of its 5-minute closes, the walls appearing as they formed and greying as they were swept.
 * team wave 12-25 (t-hubs-a): every wall is a glass dish on one steel rod. A pool that is still full holds real liquid (it reflects the
 * room, bends light into caustics, ripples when price is near); when price has swept it the dish drains and stands empty. Price is a pearl
 * on the rod and lights the dishes near it. The particle pools, sparks and pulsing are gone. */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=10';
import { GLSL, NOISE, noiseTile, WVERT, polish, lines, segs, filmed, sheet } from './filmkit.js?v=4';

const esc = (x) => String(x == null ? '' : x).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
/* the session's phases (ET minutes, the session runs 18:00 -> 17:00) and their helix colours: Asia blue, London pink, New York ice */
const PHASES = [[18 * 60, 20 * 60, 'Evening', 0x5d6676], [20 * 60, 24 * 60, 'Asia', 0x7fa8ff], [0, 2 * 60, 'Pre-London', 0x5d6676], [2 * 60, 5 * 60, 'London', 0xff8fd0],
  [5 * 60, 9 * 60 + 30, 'Pre-market', 0x5d6676], [9 * 60 + 30, 16 * 60, 'New York', 0xdff4ff], [16 * 60, 17 * 60, 'After close', 0x5d6676]];
const phaseOf = (m) => PHASES.find((p) => m >= p[0] && m < p[1]) || PHASES[0];
const hhmm = (m) => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
const WALL_KIND = { pdh: 'PDH', pdl: 'PDL', ah: 'ASIAH', al: 'ASIAL', lh: 'LONH', ll: 'LONL' };      // page wall -> liquidity.json kind
/* how often a wall like this one (kind, still full at the close, this far away) was traded through the next session */
function odds(lw, k, dist, adr) {
  const o = lw && lw.kinds && lw.kinds[k]; if (!o) return null;
  const r = dist / Math.max(1, adr), b = (o.by_dist || []).find((x) => r >= x.lo && r < x.hi);
  return b && b.n >= 20 && b.touch != null ? { p: b.touch, n: b.n, near: true, all: o } : { p: o.touch, n: o.n, near: false, all: o };
}
const ageDays = (iso) => { const t = Date.parse(String(iso || '').slice(0, 10)); return isFinite(t) ? Math.floor((Date.now() - t) / 864e5) : null; };

const W0 = window;
const C_UP = 0x6fe8ff, C_DN = 0xff6fae, C_DRAIN = 0x9aa4b4;
const ETF = (() => { try { return new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }); } catch (e) { return null; } })();
function etMin(t) {
  if (ETF) { const p = ETF.formatToParts(new Date(t * 1000)); let h = 0, m = 0; for (const x of p) { if (x.type === 'hour') h = +x.value % 24; if (x.type === 'minute') m = +x.value; } return h * 60 + m; }
  const d = new Date((t - 5 * 3600) * 1000); return d.getUTCHours() * 60 + d.getUTCMinutes();     // EST fallback
}

/* the named pools of the last session from its 5m bars: a window's high / low, swept if a later bar of the session traded through */
function windows(nq5, from, to) {
  const t = nq5.t, out = { asia: null, london: null, bars: [] };
  const span = [['asia', 20 * 60, 24 * 60], ['london', 2 * 60, 5 * 60]];
  const inSess = []; for (let i = 0; i < t.length; i++) if (t[i] >= from && t[i] < to) inSess.push(i);
  out.bars = inSess.map((i) => ({ m: etMin(t[i]), h: nq5.h[i], l: nq5.l[i], c: nq5.c[i] }));          // the replay: bar k of the session
  for (const [k, a, b] of span) {
    let hi = -Infinity, lo = Infinity, end = -1;
    inSess.forEach((i, j) => { const m = etMin(t[i]); if (m >= a && m < b) { hi = Math.max(hi, nq5.h[i]); lo = Math.min(lo, nq5.l[i]); end = j; } });
    if (end < 0) continue;
    let sh = -1, sl = -1;                                   // the session bar that first traded through (-1 = still full)
    inSess.forEach((i, j) => { if (j > end) { if (sh < 0 && nq5.h[i] > hi) sh = j; if (sl < 0 && nq5.l[i] < lo) sl = j; } });
    out[k] = { hi, lo, sh: sh >= 0, sl: sl >= 0, end, shAt: sh, slAt: sl };
  }
  return out;
}

const hub = {
  id: 'liquidity', still: 7, clear: 0x020206,
  clear: 0x020205, bloom: { strength: 0.42, radius: 0.55, threshold: 0.8 },
  orbit: { yaw: 0.55, pitch: 0.34, dist: 17, minPitch: 0.04, maxPitch: 1.0, drift: 0.08 },
  scout: { match: /^NQ WEEK/, prefer: /cluster/i },
  full({ price, pools, draw }) {                             // day-1219-hubplus: today in one line
    const full = pools.filter((p) => !p.swept), up = full.filter((p) => p.up).length;
    const near = full.slice().sort((a, b) => a.dist - b.dist)[0];
    return (draw ? 'Likeliest visit ' + H.int(draw.px) + ' (' + draw.name + ', ' + draw.p + '%), ' + H.int(Math.abs(draw.px - price)) + ' pts ' + (draw.px >= price ? 'up' : 'down') + '. '
      : 'Price ' + H.int(price) + '. ') + full.length + ' of ' + pools.length + ' stop pools still full (' + up + ' above, ' + (full.length - up) + ' below)'
      + (near ? '; nearest: ' + near.label.toLowerCase() + ', ' + H.int(near.dist) + (Math.round(near.dist) === 1 ? ' point away' : ' points away') + (near.odds ? ' (walls that close were hit ' + Math.round(near.odds.p * 100) + '% of the time).' : '.') : '.');
  },
  one(data) {                                               // 12-25: one plain sentence; the longer line stays in 'More'
    sheet(hub.full(data));
    const { price, draw, pools } = data; if (!draw) return pools.filter((p) => !p.swept).length + ' of ' + pools.length + ' stop pools around NQ are still full.';
    /* the best level a real move away on the other side: 49% against 48% is a coin toss, so it is never told as a direction (q-charts 12-26) */
    const up = draw.px >= price, far = Math.max(25, 0.25 * data.adr), o = data.minor.filter((l) => (l.px >= price) !== up && Math.abs(l.px - price) >= far).sort((a, b) => b.p - a.p)[0];
    const say = (px, p) => p + '% to reach ' + H.int(px) + ' (' + H.int(Math.abs(px - price)) + ' points ' + (px >= price ? 'up' : 'down') + ')';
    const op = o ? Math.round(o.p * 100) : 0;
    return 'Next session: ' + say(draw.px, draw.p) + (o ? ', ' + say(o.px, op) + (Math.abs(op - draw.p) <= 5 ? '. No side has the edge.' : '.') : '.');
  },
  async data() {
    const lq = await json('../../nq/hubs/liquidity.json');
    const dr = await json('../../nq/dataroom.json');
    const lw = await maybe('../../nq/hubs/liq_walls.json');          // the walls' history: missing = the page says so, the map still draws
    const ss = dr.sessions || [];
    if (!ss.length || !isFinite(lq.price)) throw new Error('no liquidity levels yet');
    const S = ss[ss.length - 1];
    const price = +lq.price, adr = +lq.adr || (S.h - S.l) || 500;
    /* the session's 18:00 -> 17:00 ET window in epoch seconds, from the bars that carry its date */
    let w = { asia: null, london: null, bars: [] };
    if (dr.nq5 && dr.nq5.t && dr.nq5.t.length) {
      const end = dr.nq5.t[dr.nq5.t.length - 1] + 300, from = end - 23 * 3600;
      w = windows(dr.nq5, from, end);
    }
    const bars = w.bars, last = bars.length - 1;
    const pools = [];
    const add = (k, label, px, swept, form, sweptAt) => {
      if (!isFinite(px)) return;
      const dist = Math.abs(px - price);
      pools.push({ k, label, px, swept: !!swept, up: px >= price, dist, form, sweptAt: swept ? sweptAt : -1, odds: swept ? null : odds(lw, k, dist, adr) });
    };
    add('pdh', 'Prior day high', S.h, price > S.h, last, -1);
    add('pdl', 'Prior day low', S.l, price < S.l, last, -1);
    if (w.asia) { add('ah', 'Asia high', w.asia.hi, w.asia.sh, w.asia.end, w.asia.shAt); add('al', 'Asia low', w.asia.lo, w.asia.sl, w.asia.end, w.asia.slAt); }
    if (w.london) { add('lh', 'London high', w.london.hi, w.london.sh, w.london.end, w.london.shAt); add('ll', 'London low', w.london.lo, w.london.sl, w.london.end, w.london.slAt); }
    /* the draw: "DOWN to 27,879.25 (prior-day VWAP) 43%" */
    let draw = null;
    const dt0 = (lq.today || []).find((x) => /^draw$/i.test(x.k || ''));
    if (dt0) { const m = /(UP|DOWN)\s+to\s+([\d,]+(?:\.\d+)?)\s*\(([^)]*)\)\s*(\d+)%/i.exec(dt0.v || ''); if (m) draw = { dir: m[1].toUpperCase(), px: +m[2].replace(/,/g, ''), name: m[3], p: +m[4] }; }
    const kinds = {}; for (const k of lq.kinds || []) if (k && k.kind) kinds[k.kind] = k;
    const minor = (lq.levels || []).filter((l) => isFinite(l.price) && Math.abs(l.price - price) < adr * 1.1)
      .map((l) => ({ px: +l.price, p: +l.p_touch || 0, name: l.name || '', kind: l.kind || '', fam: l.family || '', k: kinds[l.kind] || null }));
    return { lq, lw, S, price, adr, pools, draw, minor, kinds, bars };
  },
  text({ lq, lw, price, adr, pools, draw }) {
    const age = ageDays(lq.asof);
    put('span', 'for ' + H.md(lq.for_session || '') + (age != null && age > 4 ? ' · levels ' + age + ' days old' : ''));
    put('big', draw ? H.pts(draw.px) : '—');
    put('bigK', draw ? 'likely visit · ' + draw.p + '%' : 'most likely visit');
    put('draw', draw ? (draw.dir === 'UP' ? '▲ ' : '▼ ') + H.int(Math.abs(draw.px - price)) + ' pts' : '—');
    put('drawK', draw ? draw.name : 'Likely visit');
    put('adr', '~' + H.int(adr) + ' pts');
    const full = pools.filter((p) => !p.swept).length;
    put('full', full + ' of ' + pools.length); put('fullK', pools.length - full + ' swept');
    /* the six walls in a list (a big screen shows it; a phone reads the same in the 3D labels): distance in points + how often hit */
    const card = document.querySelector('.hub-card'), stats = card && card.querySelector('.hub-stats');
    if (card && stats && !card.querySelector('.lq-walls')) {
      const box = document.createElement('div'); box.className = 'lq-walls';
      const h = document.createElement('p'); h.className = 'lq-walls-k';
      const lwAge = lw ? ageDays(lw.asof) : null;
      h.textContent = !lw ? 'Each wall · distance from price (wall history not built yet)'
        : 'Each wall · points from price · how often walls like it, this close, were hit the next session' + (lwAge != null && lwAge > 4 ? ' (history ' + lwAge + ' days old)' : '');
      box.appendChild(h);
      const ul = document.createElement('ul');
      for (const p of pools.slice().sort((a, b) => b.px - a.px)) {
        const li = document.createElement('li'); li.className = p.swept ? 'is-swept' : p.up ? 'is-up' : 'is-dn';
        const b = document.createElement('b'); b.textContent = p.label;
        const d = document.createElement('span'); d.textContent = (p.up ? '▲ ' : '▼ ') + H.int(p.dist) + ' pts';
        const o = document.createElement('em');
        o.textContent = p.swept ? 'already swept' : p.odds ? 'hit ' + Math.round(p.odds.p * 100) + '% · ' + H.int(p.odds.n) + ' days' : 'no history yet';
        li.append(b, d, o); ul.appendChild(li);
      }
      box.appendChild(ul); card.insertBefore(box, stats);
    }
  },
  build(ctx, { price, adr, pools, draw, minor, bars }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const pxs = pools.map((p) => p.px).concat([price]).concat(draw ? [draw.px] : []);
    const lo = Math.min(...pxs), hi = Math.max(...pxs), span = Math.max(hi - lo, adr * 0.35);
    const YS = 7.4 / span, mid = (lo + hi) / 2;
    const Y = (px) => (px - mid) * YS;
    const R = 3.4, rnd = H.rng(1219), lite = ctx.lite;
    const U = { uT: { value: 0 }, uA: { value: 0 } };
    const tags = [], walls = [];
    const NEAR = adr * 0.08;                                  // a wall starts to ripple when price is within this many points
    const nb = bars.length;


    /* a dish: a glass wall (far half, near half) and the liquid in it. uFill 1 = full, 0 = swept; uNr = price is near: rings run out from
       the middle (the ripple); uPY = where the price pearl is, it lights the dishes around it */
    const PY = { value: 0 }, DH = 0.46, NT = { value: noiseTile(ctx.renderer) };
    const dishes = [], mkDish = (y, col, r, full) => {
      const DU = { uT: U.uT, uA: U.uA, uNt: NT, uG: { value: 0 }, uC: { value: new THREE.Color(col) }, uFill: { value: full ? 1 : 0 }, uP: { value: 0 }, uIn: { value: 0 }, uNr: { value: 0 }, uR: { value: r } };
      const HEAD = GLSL + NOISE + `uniform float uT; uniform float uA; uniform float uG; uniform vec3 uC; uniform float uFill; uniform float uP; uniform float uIn; uniform float uNr; uniform float uR; varying vec3 vW; varying vec3 vN; varying vec2 vUv;`;
      const wallM = (side) => new THREE.ShaderMaterial({ uniforms: DU, transparent: true, depthWrite: false, side,        // the room in the glass is worked out at the wall's corners
        vertexShader: GLSL.replace(/ \+ \(h21\(gl_FragCoord[^;]*;/, ';') + `uniform vec3 uC; varying vec2 vUv; varying vec4 vS; void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vec3 n = normalize(mat3(modelMatrix) * normal), V = normalize(cameraPosition - w.xyz); float nv = max(dot(n, V), 0.), f1 = 1. - nv, fr = .04 + .96 * f1 * f1 * f1 * f1;
          vS = vec4(studio(reflect(-V, n), mix(vec3(.8,.9,1.), uC, .4), .06) * fr * 1.1 + vec3(.012,.015,.020), fr); gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: `uniform float uA; uniform float uG; uniform vec3 uC; uniform float uFill; uniform float uP; uniform float uIn; uniform float uNr; varying vec2 vUv; varying vec4 vS;
          void main(){ float lv = .10 + .62 * uFill, y = vUv.y, fr = vS.a, wet = (1. - smoothstep(lv - .015, lv + .015, y)) * smoothstep(.0, .06, uFill), lip = smoothstep(.93, .97, y) + (1. - smoothstep(.03, .07, y)) * .6;
            vec3 c = mix(vS.rgb, uC * uC * (.06 + .20 * smoothstep(0., lv, y) + .27 * uNr + .5 * uG) * (1. - .45 * fr) + vS.rgb * .8, wet) + mix(vec3(.30,.36,.44), uC, .5 * uFill) * lip * (.22 + .6 * fr) + uC * (max(0., 1. - abs(y - lv) * 24.) * wet * .55 + uP * .10);
            c *= .85; c = clamp(c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14), 0., 1.); gl_FragColor = vec4(sqrt(c), clamp(.10 + fr * .8 + lip * .55 + wet * .58, 0., 1.) * uIn * uA); }` });
      /* the far wall is seen through the near one: only its tint and its two bright edges */
      const farM = new THREE.ShaderMaterial({ uniforms: DU, transparent: true, depthWrite: false, side: THREE.BackSide, vertexShader: WVERT,
        fragmentShader: `uniform vec3 uC; uniform float uFill; uniform float uIn; uniform float uA; varying vec2 vUv;
          void main(){ float y = vUv.y, lip = smoothstep(.93, .97, y) + (1. - smoothstep(.03, .07, y)) * .6, wet = (1. - step(.10 + .62 * uFill, y)) * uFill;
            gl_FragColor = vec4(mix(vec3(.16,.18,.22), uC * .55, wet * .8) + vec3(.22,.26,.32) * lip, clamp(.10 + lip * .5 + wet * .5, 0., 1.) * uIn * uA); }` });
      /* the liquid: what changes slowly over the surface (its glow, how strongly it mirrors, how the two lights slide when it tilts) is worked
         out at the corners of a fine mesh; each pixel only adds the moving waves. Same picture, a third of the work */
      const liq = new THREE.ShaderMaterial({ uniforms: DU, transparent: true, depthWrite: false, side: THREE.DoubleSide,
        vertexShader: GLSL.replace(/ \+ \(h21\(gl_FragCoord[^;]*;/, ';') + `uniform float uT; uniform float uG; uniform vec3 uC; uniform float uFill; uniform float uP; uniform float uIn; uniform float uA; uniform float uR;
          varying vec4 vC; varying vec2 vP; varying vec2 vQ; varying vec3 vK; varying vec3 vB; varying vec2 vF;
          void main(){ vec4 w = modelMatrix * vec4(position, 1.); vec2 p = w.xz; vP = p; vQ = p * .85 + vec2(uT * .05, -uT * .035); float r = length(p); vec3 V = normalize(cameraPosition - w.xyz); float up = sign(V.y), nv = abs(V.y), fr = .03 + .97 * pow(1. - nv, 5.);
            vec3 K = vec3(-.5506,.7207,.4204), B = vec3(.2506,.3508,-.9022), d = vec3(-V.x, V.y, -V.z);
            vK = vec3(dot(d, K), -.84 * up * (V.xz * K.y * up + nv * K.xz)); vB = vec3(dot(d, B), -.84 * up * (V.xz * B.y * up + nv * B.xz));
            float k1 = 1. + r * r * .16, mid = 1. / (k1 * k1), edge = smoothstep(uR * .80, uR * .99, r);
            vec3 c = uC * uC * (.07 + edge * .26 + uG * mid * 1.6 + uP * .14) + uC * uG * mid * .25 + .018 * (fr + .03);
            vC = vec4(film(c), clamp(.70 + fr + edge * .2, 0., .97) * smoothstep(0., .35, uFill) * uIn * uA); vF = vec2(pow(1.22 * (fr + .03), .4545), pow(.58 * (fr + .03), .4545)) * .8;
            gl_Position = projectionMatrix * viewMatrix * w; }`,
        fragmentShader: NOISE + `uniform float uT; uniform vec3 uC; uniform float uNr; uniform float uR; varying vec4 vC; varying vec2 vP; varying vec2 vQ; varying vec3 vK; varying vec3 vB; varying vec2 vF;
          void main(){ vec4 w0 = nt(vQ); vec2 g = w0.gb * .46; float r = length(vP);
            if (uNr > .01) { float ph = r * 9. - uT * 4.; g += vP / (r + 1e-3) * uNr * .07 * exp(-r * .5) * (9. * cos(ph) - .5 * sin(ph)); }
            float ca = w0.a, key = smoothstep(.535, .705, vK.x + dot(g, vK.yz)), back = smoothstep(.665, .885, vB.x + dot(g, vB.yz));
            gl_FragColor = vec4(vC.rgb + (1. - vC.rgb) * (uC * (ca * .26 + max(0., 1. - abs(r - uR * .985) * 20.) * .30) + vec3(1., .98, .95) * key * vF.x + (uC * .25 + .75) * back * vF.y), vC.a); }` });
      const wg = new THREE.CylinderGeometry(r, r, DH, 72, 1, true), wt = new THREE.CylinderGeometry(r, r, DH * 0.4, 72, 1, true);      // wt: the far wall above the liquid, all that shows of it when full
      wt.translate(0, DH * 0.3, 0); { const q = wt.attributes.uv; for (let n = 0; n < q.count; n++) q.setY(n, 0.6 + 0.4 * q.getY(n)); }
      const back = new THREE.Mesh(wg, farM), front = new THREE.Mesh(wg, wallM(THREE.FrontSide));
      const top = new THREE.Mesh(new THREE.RingGeometry(0.001, r * 0.992, 40, 6), liq); top.rotation.x = -Math.PI / 2;
      for (const m of [back, top, front]) scene.add(m);
      const D = { y, r, u: DU, back, top, front, set(sy) { back.geometry = DU.uFill.value > 0.5 ? wt : wg; DU.uG.value = Math.exp(-0.55 * (y - PY.value) * (y - PY.value)); back.position.y = front.position.y = y; top.position.y = y + (-0.5 + 0.10 + 0.62 * DU.uFill.value) * DH; top.visible = DU.uFill.value > 0.02; void sy; } };
      D.set(); dishes.push(D); return D;
    };
    const glow = ctx.glowTexture(64);

    const picks = []; let sel = -1;
    const pct = (x) => Math.round(x * 100) + '%';
    pools.forEach((pl, i) => {
      const y = Y(pl.px), cFull = pl.up ? C_UP : C_DN, col = pl.swept ? C_DRAIN : cFull;
      const isDraw = draw && Math.abs(draw.px - pl.px) < 0.3;
      const dish = mkDish(y, cFull, R, !pl.swept);
      walls.push({ dish, i, isDraw, swept: pl.swept, pl, cFull, nr: 0, fill: pl.swept ? 0 : 1 });
      { const mn = minor.find((m) => Math.abs(m.px - pl.px) < 1), dd = pl.px - price, hx = '#' + new THREE.Color(col).getHexString(), od = pl.odds;
        const mk = WALL_KIND[pl.k], kd = mn && mn.kind === mk ? mn.k : null;
        const card = { kick: (pl.up ? 'Buy-side stops' : 'Sell-side stops') + (pl.swept ? ' · swept' : ' · full'), title: pl.label, color: hx, i,
          rows: [['Price', H.pts(pl.px)], ['From price', (dd >= 0 ? '▲ ' : '▼ ') + H.pts(Math.abs(dd)) + ' pts'], ['Day ranges away', (pl.dist / Math.max(1, adr)).toFixed(2)]]
            .concat(od ? [['Walls like it, this close', 'hit next session on ' + pct(od.p) + ' of ' + H.int(od.n) + (od.near ? ' days' : ' days (all distances)')]] : [])
            .concat(od && od.near ? [['Walls like it, any distance', 'hit on ' + pct(od.all.touch) + ' of ' + H.int(od.all.n) + ' days']] : [])
            .concat(kd ? [['Model history', 'touched on ' + pct(kd.touch) + ' of ' + H.int(kd.n) + ' days']] : [])
            .concat(mn ? [['Model touch today', pct(mn.p)]] : []).concat(isDraw ? [['Likeliest visit', draw.p + '%']] : []),
          note: pl.swept ? 'Price already traded through it: the stops there are gone.' : 'Untouched since it formed: stops still rest ' + (pl.up ? 'above' : 'below') + ' it.' };
        for (let q = 0; q < 8; q++) { const a = q / 8 * Math.PI * 2; picks.push({ ...card, p: new THREE.Vector3(Math.sin(a) * R, y, Math.cos(a) * R) }); } }
      const hex = '#' + new THREE.Color(col).getHexString();
      const a = 0.55 + (i % 2) * 0.35;
      const info = pl.swept ? 'swept' : (pl.up ? '▲ ' : '▼ ') + H.int(pl.dist) + ' pts' + (pl.odds ? ' · hit ' + pct(pl.odds.p) : '');
      tags.push({ key: isDraw, el: ctx.tag('<b>' + esc(pl.label) + '</b> <i>' + esc(info) + '</i>', hex, ''), p: new THREE.Vector3(Math.sin(a) * R, y, Math.cos(a) * R), hide: true, wall: true });
    });

    /* the minor model levels: faint rings, brightness = chance of a touch; a tap opens the kind's history */
    let minorM = null;
    if (minor.length) {
      const segs = 40, lp = [], lc = [];
      for (const m of minor) {
        const y = Y(m.px); if (y < -6.5 || y > 6.5) continue;
        const c = new THREE.Color(m.px >= price ? C_UP : C_DN).multiplyScalar(0.12 + 0.5 * m.p), r = R * 0.62;
        if (!pools.some((pl) => Math.abs(pl.px - m.px) < 1)) for (let k = 0; k < segs; k++) { const a0 = k / segs * Math.PI * 2, a1 = (k + 1) / segs * Math.PI * 2; lp.push(Math.cos(a0) * r, y, Math.sin(a0) * r, Math.cos(a1) * r, y, Math.sin(a1) * r); lc.push(c.r, c.g, c.b, c.r, c.g, c.b); }
        if (pools.some((pl) => Math.abs(pl.px - m.px) < 1)) continue;          // a named wall already carries it
        const dd = m.px - price, hx = '#' + new THREE.Color(m.px >= price ? C_UP : C_DN).getHexString();
        const card = { kick: 'Model level' + (m.fam ? ' · ' + m.fam : ''), title: m.name || 'Model level', color: hx, i: -1,
          rows: [['Price', H.pts(m.px)], ['From price', (dd >= 0 ? '▲ ' : '▼ ') + H.pts(Math.abs(dd)) + ' pts'], ['Touch chance next session', pct(m.p)]]
            .concat(m.k ? [['This kind of level', 'touched on ' + pct(m.k.touch) + ' of ' + H.int(m.k.n) + ' days']] : []),
          note: 'The model\u2019s chance that price trades here next session. The kind\u2019s history is every past day with such a level, any distance.' };
        for (let q = 0; q < 6; q++) { const a = (q + 0.5) / 6 * Math.PI * 2; picks.push({ ...card, p: new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r) }); }
      }
      minorM = lines(new Float32Array(lp), new Float32Array(lc), 1); scene.add(minorM.mesh);
    }

    /* price: a column of light through every level, and a bright ring at the last price */
    const yP = Y(price), yTop = Math.max(...pools.map((p) => Y(p.px)), yP) + 0.7, yBot = Math.min(...pools.map((p) => Y(p.px)), yP) - 0.7;
    PY.value = yP;
    const rodM = polish({ color: 0xb9c2cc, metal: 1, rough: 0.2, tint: 0xbcd0ff }), rod = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, yTop - yBot, 10, 1, true), rodM); rod.position.y = (yTop + yBot) / 2; scene.add(rod);
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.24, 28, 20), polish({ color: 0xf2f6ff, metal: 0, rough: 0.12, tint: 0xdfeaff, emi: 0xf0f5ff, emiK: 0.75 })); orb.position.y = yP; scene.add(orb);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0x9fb4d8, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending })); halo.scale.setScalar(1.5); halo.position.y = yP; scene.add(halo);
    const priceTag = { key: true, el: ctx.tag('<b>Price</b> <i>' + H.pts(price) + '</i>', '#ffffff', 'r'), p: new THREE.Vector3(0, yP + 0.55, 0), hide: true };
    tags.push(priceTag);
    const priceI = priceTag.el.querySelector('i');

    /* the session's path: a helix of its 5-minute closes around the column (one and a half turns), Asia blue, London pink, New York ice.
       Dim at rest; the replay draws it up to the bar picked and moves the price ring with it. */
    const HR = R * 0.24, hx = (k) => Math.cos(k / Math.max(1, nb - 1) * Math.PI * 3 - Math.PI / 2) * HR, hz = (k) => Math.sin(k / Math.max(1, nb - 1) * Math.PI * 3 - Math.PI / 2) * HR;
    let path = null, head = null;
    if (nb > 2) {
      const pp = new Float32Array(nb * 3), pc = new Float32Array(nb * 3), cc = new THREE.Color();
      for (let k = 0; k < nb; k++) { pp[3 * k] = hx(k); pp[3 * k + 1] = Y(bars[k].c); pp[3 * k + 2] = hz(k); cc.setHex(phaseOf(bars[k].m)[3]); pc[3 * k] = cc.r; pc[3 * k + 1] = cc.g; pc[3 * k + 2] = cc.b; }
      path = lines(segs(pp), segs(pc), 1.8, { solid: true }); path.mesh.renderOrder = 90; scene.add(path.mesh);
      head = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      head.scale.setScalar(0.42); head.position.set(hx(nb - 1), Y(bars[nb - 1].c), hz(nb - 1)); scene.add(head);
    }

    /* the draw: its own wall (if no named pool sits there) + a beam from price with sparks running down / up it */
    let drawWall = walls.find((w) => w.isDraw), beam = null, beamL = 1, yD = 0, drift = null;
    if (draw) {
      const y = Y(draw.px), col = draw.px >= price ? C_UP : C_DN; yD = y;
      if (!drawWall) {
        drawWall = { dish: mkDish(y, col, R * 0.82, true), i: pools.length, isDraw: true, swept: false, nr: 0, fill: 1 };
        walls.push(drawWall);
      }
      tags.push({ key: true, el: ctx.tag('<b>Likely visit ' + esc(draw.p) + '%</b> <i>' + (draw.px >= price ? '▲ ' : '▼ ') + H.int(Math.abs(draw.px - price)) + ' pts · ' + esc(draw.name) + '</i>', '#' + new THREE.Color(col).getHexString(), 'r'), p: innerWidth >= 900 ? new THREE.Vector3(R * 0.5, y, -R * 0.82) : new THREE.Vector3(-R * 0.82 * 0.7, y, R * 0.82 * 0.7), hide: true });
      beamL = Math.max(0.01, Math.abs(y - yP));
      const bm = new THREE.ShaderMaterial({
        uniforms: { uT: U.uT, uA: U.uA, uC: { value: new THREE.Color(col) }, uD: { value: y < yP ? 1 : -1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: 'uniform float uT; uniform float uA; uniform vec3 uC; uniform float uD; varying vec2 vU; void main(){ float d = fract(vU.y * 6.0 + uT * 0.9 * uD); float k = smoothstep(0.0, 0.25, d) * smoothstep(0.6, 0.25, d); gl_FragColor = vec4(uC * (0.30 + 0.5 * k) * uA, 1.0); }',
      });
      beam = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, beamL, 16, 1, true), bm); beam.renderOrder = 80; beam.position.set(0, (y + yP) / 2, 0); scene.add(beam);
      /* the drift: a few motes of light from all over the map float toward the Draw and gather on its dish (all on the GPU: no per-frame work) */
      const nd = lite ? 60 : 120, aS = new Float32Array(nd), aA = new Float32Array(nd), aR = new Float32Array(nd), aY = new Float32Array(nd), dp = new Float32Array(nd * 3);
      for (let i = 0; i < nd; i++) { aS[i] = rnd(); aA[i] = rnd() * Math.PI * 2; aR[i] = R * (0.35 + 1.0 * rnd()); aY[i] = H.lerp(yBot, yTop, rnd()); }
      const dg = new THREE.BufferGeometry();
      dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('aS', new THREE.BufferAttribute(aS, 1)); dg.setAttribute('aA', new THREE.BufferAttribute(aA, 1));
      dg.setAttribute('aR', new THREE.BufferAttribute(aR, 1)); dg.setAttribute('aY', new THREE.BufferAttribute(aY, 1));
      dg.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, (yTop + yBot) / 2, 0), 30);
      drift = new THREE.ShaderMaterial({
        uniforms: { uT: U.uT, uA: U.uA, uOn: { value: 0 }, uDY: { value: y }, uDR: { value: (drawWall && drawWall.dish.r) || R }, uC: { value: new THREE.Color(col) }, uMap: { value: glow }, uPR: { value: 1 } },
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: `uniform float uT; uniform float uDY; uniform float uDR; uniform float uPR; attribute float aS; attribute float aA; attribute float aR; attribute float aY; varying float vF;
          void main(){
            float f = fract(aS * 7.31 + uT * (0.045 + 0.05 * aS));
            float e = f * f * (3.0 - 2.0 * f);
            float a = aA + e * (1.2 + aS);
            float r = mix(aR, uDR * (0.94 + 0.12 * aS), e);
            float y = mix(aY, uDY + (aS - 0.5) * 0.18, e) + sin(uT * 0.8 + aS * 40.0) * 0.06 * (1.0 - e);
            vec4 mv = modelViewMatrix * vec4(cos(a) * r, y, sin(a) * r, 1.0);
            vF = f;
            gl_PointSize = (0.08 + 0.1 * aS) * uPR * 200.0 / max(1.0, -mv.z);
            gl_Position = projectionMatrix * mv;
          }`,
        fragmentShader: 'uniform sampler2D uMap; uniform vec3 uC; uniform float uA; uniform float uOn; varying float vF; void main(){ float k = texture2D(uMap, gl_PointCoord).r; float life = smoothstep(0.0, 0.15, vF) * (1.0 - smoothstep(0.86, 1.0, vF)); gl_FragColor = vec4(uC * k * life * 0.55 * uA * uOn, 1.0); }',
      });
      const dpts = new THREE.Points(dg, drift); dpts.frustumCulled = false; scene.add(dpts);
    }

    /* the replay: Asia -> London -> New York. rp = the bar shown (-1 = now); play walks the session in 6 s and returns to now */
    let rp = -1, lastShown = -2;
    const sc = nb > 2 && ctx.scrub ? ctx.scrub({ label: 'Replay the session', walk: true, n: nb, value: nb - 1,
      fmt: (k) => { const b = bars[k]; return phaseOf(b.m)[2] + ' ' + hhmm(b.m); },
      on: (k, held) => { rp = held ? k : -1; if (ctx.redraw) ctx.redraw(); } }) : null;
    if (W0.HUB) W0.HUB.replay = (k) => { rp = k < 0 ? -1 : Math.min(nb - 1, k | 0); if (sc && rp >= 0) sc.value(rp); if (ctx.redraw) ctx.redraw(); return rp; };

    return filmed({
      scene, camera, target: new THREE.Vector3(0, (yTop + yBot) / 2, 0), tags, picks,
      onPick: (it) => { sel = it ? it.i : -1; },
      resize: (w, h, dpr) => { if (drift) drift.uniforms.uPR.value = dpr * Math.min(1, h / 900); },
      update(t, dt, cam) {
        U.uT.value = t; U.uA.value = H.ease(t / 1.5);
        const live = rp < 0, k = live ? nb - 1 : rp, px = live || !nb ? price : bars[k].c, y = Y(px);
        orb.position.y = halo.position.y = PY.value = y; priceTag.p.y = y + 0.55;
        if (k !== lastShown) { lastShown = k; priceI.textContent = live || !nb ? H.pts(price) : H.pts(px) + ' · ' + phaseOf(bars[k].m)[2] + ' ' + hhmm(bars[k].m); priceTag.w = null; }
        if (beam) { const L = Math.max(0.01, Math.abs(yD - y)); beam.scale.y = L / beamL; beam.position.y = (yD + y) / 2; }
        if (path) { path.count(k); path.opacity = (live ? 0 : 0.95) * H.smooth(1.4, 2.6, t); head.position.set(hx(k), Y(bars[k].c), hz(k)); head.material.opacity = live ? 0 : 0.9; }
        halo.material.opacity = 0.5 * H.smooth(0.2, 1.2, t);
        if (minorM) minorM.opacity = 0.8 * H.smooth(1.0, 2.4, t) * (live ? 1 : 0.45);
        if (drift) drift.uniforms.uOn.value = 0.7 * H.smooth(1.8, 3.2, t) * (live ? 1 : 0.35);
        for (const w of walls) {
          const pl = w.pl, D = w.dish;
          /* in the replay a dish shows once it has formed and drains from the bar that swept it */
          const formed = live || !pl || k >= pl.form, swept = pl ? (live ? pl.swept : pl.sweptAt >= 0 && k >= pl.sweptAt) : false;
          w.swept = swept; w.fill += ((swept ? 0 : 1) - w.fill) * Math.min(1, (dt || 1) * 3);
          D.u.uFill.value = w.fill * H.smooth(0.7 + w.i * 0.15, 2.0 + w.i * 0.15, t); D.set();                    // the pools fill once, on opening
          D.u.uIn.value = H.smooth(0.2 + w.i * 0.12, 1.0 + w.i * 0.12, t) * (formed ? 1 : 0.08);
          const want = pl && !w.swept && formed ? H.clamp(1 - Math.abs(pl.px - px) / NEAR, 0, 1) : 0;
          w.nr += (want - w.nr) * Math.min(1, (dt || 1) * 4); D.u.uNr.value = w.nr;
          D.u.uP.value = w.i === sel ? 1 : w.isDraw ? 0.6 : 0;
        }
        /* glass over glass: draw the dish farthest from eye height first, in each the far wall, the liquid, the near wall */
        dishes.sort((a, b) => Math.abs(b.y - cam.position.y) - Math.abs(a.y - cam.position.y)); dishes.forEach((D, i) => { D.back.renderOrder = 3 * i + 1; D.top.renderOrder = 3 * i + 2; D.front.renderOrder = 3 * i + 3; });
        for (const g of tags) g.hide = t < 2.4 || (!live && g.wall);
      },
    }, { redraw: ctx.redraw, dist: 17, hw: R * 1.16, hh: (yTop - yBot) / 2 + 0.7 });
  },
};
boot(hub);
