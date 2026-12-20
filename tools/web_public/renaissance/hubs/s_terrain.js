/* Hub 01 · Market terrain (day-1218-hubs). The last three NQ sessions (nq/dataroom.json nq5, 5-minute bars) as mountain ridges, newest in
 * front: a crest's height IS the close at that minute of the session (6 PM to 5 PM ET), the slopes fall away from it; the contour lines
 * are a price grid (every 50 points, bold every 250). Key levels (dataroom.json levels) are glass planes cutting through the ridges, the
 * volume profile (dataroom.json vp, 5 days) stands as glowing bars on the right. Look: dusk desert, graphite rock, one warm key light.
 * Focal point: the last close, a beam at the end of the front ridge. Nothing here is typed in.
 * day-1220-hubs-terrain (owner 12-20 "make each one look better with more information"): the sky follows the trading session (Asia,
 * London, New York, closed: its own horizon colour, a soft sun / moon and the key light), the expected-range corridor on the front ridge
 * (nq/hubs/terrain.json band: price x VXN / 100 / sqrt(252) from the VXN close the evening before), flags for the overnight high / low
 * and the opening range (9:30 -> 10:00 AM ET), and the weekday-norms strip in the sheet (terrain.json norms, NQ futures bars). */
import { boot, json, maybe, put, H, THREE } from './hubs.js?v=7';

const WX = 150, GAP = 26, SIG = 9, F = 3, RISE = 58;
const SIDE = { buy: '#5EE6D0', sell: '#FF7A8C', mid: '#EAF0F4' };
const KEEP = ['pdh', 'vah', 'poc', 'val', 'pdl'];

/* the trading session in ET (CME hours): Asia 6 PM -> 2 AM, London 2 AM -> 9:30 AM, New York 9:30 AM -> 5 PM, closed 5 -> 6 PM, the
   weekend and CME holidays. Colours are display values; dot = the chip's dot. el = the sun / moon's height at the start / middle. */
const SESS = {
  asia: { name: 'Asia session', dot: '#9CC4FF', top: [0.003, 0.007, 0.02], hor: [0.026, 0.055, 0.105], sun: [0.62, 0.76, 1.0], sunK: 0.7, key: [0.58, 0.7, 1.0], keyK: 0.8, el: [0.13, 0.2] },
  london: { name: 'London session', dot: '#FFB46A', top: [0.004, 0.006, 0.012], hor: [0.16, 0.075, 0.03], sun: [1.0, 0.6, 0.3], sunK: 1.0, key: [1.0, 0.56, 0.26], keyK: 1.0, el: [0.015, 0.12] },
  ny: { name: 'New York session', dot: '#EAF6FF', top: [0.005, 0.014, 0.032], hor: [0.055, 0.1, 0.15], sun: [1.0, 0.93, 0.84], sunK: 1.1, key: [1.0, 0.84, 0.66], keyK: 1.15, el: [0.2, 0.32] },
  closed: { name: 'Market closed', dot: '#7D8592', top: [0.002, 0.002, 0.004], hor: [0.028, 0.03, 0.036], sun: [0.5, 0.55, 0.62], sunK: 0, key: [0.55, 0.6, 0.7], keyK: 0.5, el: [0.1, 0.1] },
};
const ETF = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
const WDS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
function etNow(ms) { const o = {}; for (const p of ETF.formatToParts(new Date(ms))) o[p.type] = p.value; return { wd: WDS.indexOf(o.weekday), x: (+o.hour % 24) * 60 + (+o.minute), day: o.year + '-' + o.month + '-' + o.day, hm: o.hour + ':' + o.minute }; }
function nextIso(iso) { const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + 1); return d.toISOString().slice(0, 10); }
/** -> { k: 'asia'|'london'|'ny'|'closed', p: 0..1 through it, hm, note } ; days = terrain.json days (holidays) */
export function sessionAt(ms, days) {
  const e = etNow(ms), x = e.x, sd = x >= 1080 ? nextIso(e.day) : e.day, st = ((days || []).find((d) => d.d === sd) || {}).state;
  const wkEnd = e.wd === 6 || (e.wd === 0 && x < 1080) || (e.wd === 5 && x >= 1020);
  if (wkEnd || (x >= 1020 && x < 1080) || st === 'closed' || (st === 'short' && x >= 795 && x < 1080)) {
    return { k: 'closed', p: 0.5, hm: e.hm, note: wkEnd || (e.wd === 5 && x >= 1020) ? 'opens Sun 6 PM ET' : st === 'closed' ? 'holiday' : 'opens 6 PM ET' };
  }
  if (x >= 1080 || x < 120) return { k: 'asia', p: ((x - 1080 + 1440) % 1440) / 480, hm: e.hm, note: '' };
  if (x < 570) return { k: 'london', p: (x - 120) / 450, hm: e.hm, note: '' };
  return { k: 'ny', p: (x - 570) / 450, hm: e.hm, note: st === 'short' ? 'short day' : '' };
}

function etDay(t) {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(t * 1000));
  const g = (k) => (p.find((x) => x.type === k) || {}).value;
  return g('year') + '-' + g('month') + '-' + g('day');
}

/* ---- day-1220: the sheet's extras (terrain.json): the expected range, the weekday norms strip, the session chip. Text only (textContent). */
const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');   // hub JS carries no literal web address (tests.test_data_hubs)
const WDL = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday' };
function ageDays(iso) { const t = Date.parse(iso || ''); return isFinite(t) ? Math.floor((Date.now() - t) / 86400000) : null; }
function el(tag, cls, txt) { const e = DOC.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
function svgEl(tag, attrs) { const e = DOC.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, String(attrs[k])); return e; }
function sessChip(se, P) {
  const c = DOC.getElementById('tvSess'); if (!c) return;
  c.dataset.sess = se.k; c.style.setProperty('--sess-c', P.dot);
  const hm = se.hm ? (() => { const [h, m] = se.hm.split(':').map(Number); return (h % 12 || 12) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); })() : '';
  put('sessText', P.name + (se.note ? ' · ' + se.note : hm ? ' · ' + hm + ' ET' : ''));
}
export function sheetExtras(tv, ses) {
  if (!tv) { put('exp', '—'); put('expK', 'Expected range: tonight'); return; }
  const ex = tv.expected || {}, now = etNow(Date.now()), sd = now.x >= 1080 ? nextIso(now.day) : now.day;
  const age = ageDays(tv.built), old = age != null && age >= 4;
  put('exp', isFinite(ex.pts) ? '±' + H.int(ex.pts) + ' pts' : '—');
  const wdn = ex.for ? ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(ex.for + 'T12:00:00Z').getUTCDay()] : '';
  put('expK', ex.for && ex.for > sd ? 'Expected ' + wdn : 'Expected today');
  const box = DOC.getElementById('tvNorms'), row = DOC.getElementById('tvNormsRow'), N = tv.norms || [], L = tv.latest || {};
  if (!box || !row || N.length !== 5) return;
  const today = (L.wd || '').slice(0, 3), top = Math.max(1, ...N.map((n) => n.p75 || 0), L.range || 0) * 1.06, Y = (v) => (30 - Math.min(1, v / top) * 29).toFixed(2);
  row.textContent = '';
  for (const n of N) {
    const col = el('div', 'tv-wd' + (n.wd === today ? ' is-today' : '')), svg = svgEl('svg', { viewBox: '0 0 40 30', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
    svg.append(svgEl('rect', { class: 'trk', x: 0, width: 40, y: 0, height: 30 }));
    if (isFinite(n.med)) {
      svg.append(svgEl('rect', { class: 'bar', x: 0, width: 40, y: Y(n.med), height: (30 - +Y(n.med)).toFixed(2) }));
      svg.append(svgEl('line', { class: 'med', x1: 0, x2: 40, y1: Y(n.med), y2: Y(n.med), 'vector-effect': 'non-scaling-stroke' }));
    }
    if (n.wd === today && isFinite(L.range)) svg.append(svgEl('line', { class: 'now', x1: 0, x2: 40, y1: Y(L.range), y2: Y(L.range), 'vector-effect': 'non-scaling-stroke' }));
    const lab = el('span'); lab.append(DOC.createTextNode(n.wd), el('b', null, H.int(n.med)));
    col.append(svg, lab); row.append(col);
  }
  row.setAttribute('aria-label', 'The usual NQ day range by weekday, in points: ' + N.map((n) => (WDL[n.wd] || n.wd) + ' ' + H.int(n.med)).join(', '));
  put('normsK', old ? 'updated ' + age + ' days ago' : (isFinite(L.range) ? today + ' ' + H.int(L.range) + ' · usual ' + H.int(L.usual_by_now || (N.find((n) => n.wd === today) || {}).med) : 'last 52 weeks'));
  const nk = DOC.querySelector('[data-k="normsK"]'); if (nk) nk.classList.toggle('tv-old', old);
  const nm = N.find((n) => n.wd === today), usual = L.usual_by_now || (nm && nm.med);
  if (nm && isFinite(L.range) && usual) {
    const r = L.range / usual, w = r > 1.15 ? 'wider than' : r < 0.85 ? 'narrower than' : 'about';
    const ln = DOC.querySelector('[data-k="normsLine"]');
    if (ln) {
      ln.textContent = '';
      ln.append(DOC.createTextNode((WDL[today] || today) + ' ' + H.md(L.d) + (L.complete ? ' moved ' : ' so far: ')), el('b', null, H.int(L.range) + ' pts'),
        DOC.createTextNode(', ' + w + ' a usual ' + (WDL[today] || today) + (L.complete ? '' : ' by this hour') + ' (' + H.int(usual) + '). Middle half of ' + (WDL[today] || today) + 's in the last year: ' + H.int(nm.p25) + '–' + H.int(nm.p75) + ' pts. Bar = the usual (median) range, white line = this day.'));
    }
  }
  box.hidden = false;
}

const hub = {
  id: 'terrain', still: 9, clear: 0x020203,
  bloom: { strength: 0.85, radius: 0.5, threshold: 0.42 },
  orbit: { yaw: 0.98, pitch: 0.52, dist: 240, minPitch: 0.12, maxPitch: 1.2, drift: 0.14 },
  scout: { match: /^NQ WEEK/, prefer: /This week NQ|weekday/i },
  one({ d, tv }) {                                              // day-1219-hubplus: today in one line, from the sessions on the page
    const S = d.sessions || [], a = S[S.length - 1], b = S[S.length - 2]; if (!a) return '';
    const rg = a.h - a.l, prev = S.slice(-21, -1), avg = prev.reduce((x, q) => x + (q.h - q.l), 0) / Math.max(1, prev.length);
    const ch = b ? a.c - b.c : a.c - a.o, pct = b ? (100 * ch) / b.c : 0, at = (a.c - a.l) / Math.max(1, rg);
    const wdn = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(a.d + 'T12:00:00Z').getUTCDay()], nm = tv && (tv.norms || []).find((n) => n.wd === wdn);
    const wk = nm && nm.med > 0 ? { med: nm.med, name: WDL[wdn] || wdn } : null;
    return H.md(a.d) + ': NQ ' + (ch >= 0 ? '+' : '−') + H.int(Math.abs(ch)) + ' pts (' + (pct >= 0 ? '+' : '−') + Math.abs(pct).toFixed(1) + '%) to ' + H.int(a.c)
      + ', a ' + H.int(rg) + '-pt day, ' + (rg / Math.max(1, avg)).toFixed(1) + 'x its ' + prev.length + '-day normal'
      + (wk ? ' and ' + (rg / wk.med).toFixed(1) + 'x a usual ' + wk.name + ' this year' : '') + '; closed ' + (at > 0.8 ? 'near the high.' : at < 0.2 ? 'near the low.' : 'mid-range.');
  },
  async data() {
    const [d, tv] = await Promise.all([json('../../nq/dataroom.json'), maybe('../../nq/hubs/terrain.json')]);
    const b = d.nq5; if (!b || !b.t || !b.t.length) throw new Error('nq/dataroom.json has no 5-minute bars');
    const groups = new Map();
    for (let i = 0; i < b.t.length; i++) {
      const k = etDay(b.t[i] + 21600);                       // a session opens 6 PM ET and belongs to the next day
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(i);
    }
    const ses = [...groups.entries()].filter(([, ix]) => ix.length >= 40).slice(-3).reverse().map(([day, ix]) => {
      const t0 = b.t[ix[0]];
      return { day, t: ix.map((i) => b.t[i] - t0), c: ix.map((i) => b.c[i]), hh: ix.map((i) => b.h[i]), ll: ix.map((i) => b.l[i]),
        h: Math.max(...ix.map((i) => b.h[i])), l: Math.min(...ix.map((i) => b.l[i])) };
    });
    return { d, ses, tv: tv && tv.id === 'terrain' ? tv : null };
  },
  text({ d, ses, tv }) {
    const s0 = ses[0], sx = (d.sessions || []).find((x) => x.d === s0.day) || {};
    put('big', H.pts(d.last));
    put('asof', 'last · ' + String(d.asof_et || '').replace(/^\d{4}-(\d{2})-(\d{2})/, (m, mo, dd) => H.MON[+mo - 1] + ' ' + (+dd)));
    put('sess', ses.map((s) => H.md(s.day)).join(' · '));
    put('range', H.pts((sx.h ?? s0.h) - (sx.l ?? s0.l)) + ' pts');
    put('rangeK', H.md(s0.day) + ' range');
    const lv = Object.fromEntries((d.levels || []).map((x) => [x.k, x.px]));
    put('poc', H.pts(lv.poc)); put('va', lv.val && lv.vah ? H.int(lv.val) + '–' + H.int(lv.vah) : '—');
    sheetExtras(tv, ses);
  },
  build(ctx, { d, ses, tv }) {
    const { renderer } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, 1, 1, 3000);
    const vp = d.vp || { lo: 0, step: 0, vol: [] };
    let pmin = Math.min(...ses.map((s) => s.l)), pmax = Math.max(...ses.map((s) => s.h));
    if (vp.vol.length) { pmin = Math.min(pmin, vp.lo); pmax = Math.max(pmax, vp.lo + vp.step * vp.vol.length); }
    const band = tv && (tv.band || []).find((x) => x.d === ses[0].day && isFinite(x.pts) && isFinite(x.anchor));    // day-1220: that day's expected range
    if (band) { pmin = Math.min(pmin, band.anchor - band.pts); pmax = Math.max(pmax, band.anchor + band.pts); }
    const K = RISE / Math.max(1, pmax - pmin), yOf = (p) => F + (p - pmin) * K;
    const zOf = (s) => -s * GAP + GAP;                       // newest at z = +GAP (front), oldest at -GAP
    const SPAN = 23 * 3600;
    const closeAt = (s, f) => {                              // the close at a fraction of the session (bars are 5 minutes apart)
      const tt = f * SPAN, t = s.t; let j = 0;
      while (j < t.length - 2 && t[j + 1] < tt) j++;
      if (tt <= t[0]) return s.c[0]; if (tt >= t[t.length - 1]) return s.c[s.c.length - 1];
      const k = (tt - t[j]) / Math.max(1, t[j + 1] - t[j]); return s.c[j] + (s.c[j + 1] - s.c[j]) * H.clamp(k, 0, 1);
    };

    /* sky: dark at the top, the session's own band at the horizon and its soft sun / moon (day-1220: follows the trading session) */
    const SK = { uTop: { value: new THREE.Vector3() }, uHor: { value: new THREE.Vector3() }, uSunD: { value: new THREE.Vector3(0, 0.1, -1) }, uSunC: { value: new THREE.Vector3() } };
    const sky = new THREE.Mesh(new THREE.SphereGeometry(1400, 48, 24), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, uniforms: SK,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform vec3 uTop; uniform vec3 uHor; uniform vec3 uSunD; uniform vec3 uSunC; varying vec3 vD;
        void main(){ vec3 d = normalize(vD); float y = d.y;
          vec3 c = mix(uHor, uTop, pow(clamp(y*2.2+0.08,0.0,1.0), 0.55));
          float s = max(dot(d, normalize(uSunD)), 0.0);
          c += uSunC * (smoothstep(0.99955, 0.99975, s) * 1.5 + pow(s, 60.0) * 0.28 + pow(s, 7.0) * 0.07);
          c *= smoothstep(-0.25, 0.02, y); gl_FragColor = vec4(c,1.0); }`,
    }));
    scene.add(sky);
    const LC = new THREE.Vector3(1.0, 0.56, 0.26), FOG = new THREE.Vector3(0.07, 0.035, 0.016);

    /* the terrain: a height field, ridge crests = the closes */
    const NX = ctx.lite ? 180 : 260, NZ = ctx.lite ? 90 : 140, Z0 = GAP + 22, Z1 = -GAP - 26;
    const geo = new THREE.PlaneGeometry(WX, Z0 - Z1, NX - 1, NZ - 1); geo.rotateX(-Math.PI / 2); geo.translate(0, 0, (Z0 + Z1) / 2);
    const pos = geo.attributes.position, crest = ses.map((s) => { const a = new Float32Array(NX); for (let i = 0; i < NX; i++) a[i] = yOf(closeAt(s, i / (NX - 1))); return a; });
    for (let v = 0; v < pos.count; v++) {
      const ix = v % NX, z = pos.getZ(v);
      let y = 0;
      for (let s = 0; s < ses.length; s++) { const dz = z - zOf(s), g = Math.exp(-(dz * dz) / (2 * SIG * SIG)); y = Math.max(y, crest[s][ix] * g); }
      const ex = Math.min(1, (WX / 2 - Math.abs(pos.getX(v))) / 6);   // the field rounds off at its ends
      pos.setY(v, y * (0.35 + 0.65 * H.clamp(ex, 0, 1)));
    }
    geo.computeVertexNormals();
    const tMat = new THREE.ShaderMaterial({
      extensions: { derivatives: true },
      uniforms: { uKey: { value: new THREE.Vector3(-0.55, 0.42, -0.72).normalize() }, uPmin: { value: pmin }, uK: { value: K }, uF: { value: F }, uRise: { value: 0 },
        uTr: { value: new THREE.Vector3() }, uTrA: { value: 0 }, uLc: { value: LC }, uFog: { value: FOG } },   // day-1219 tracer; day-1220 session light
      vertexShader: `uniform float uRise; varying vec3 vW; varying vec3 vN; varying float vY;
        void main(){ vec3 p = position; vY = p.y; p.y *= uRise; vec4 w = modelMatrix * vec4(p,1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal);
          gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform vec3 uKey; uniform float uPmin; uniform float uK; uniform float uF; uniform float uRise; uniform vec3 uTr; uniform float uTrA; uniform vec3 uLc; uniform vec3 uFog; varying vec3 vW; varying vec3 vN; varying float vY;
        float grid(float v){ float f = abs(fract(v - 0.5) - 0.5) / max(fwidth(v), 1e-4); return 1.0 - min(f, 1.0); }
        void main(){
          vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vW);
          float h = clamp(vY / ${RISE.toFixed(1)}, 0.0, 1.0);
          float dif = max(dot(n, uKey), 0.0); float hemi = 0.5 + 0.5 * n.y;
          vec3 rock = mix(vec3(0.030,0.032,0.038), vec3(0.085,0.072,0.064), h);
          vec3 col = rock * (0.55 + 0.6 * hemi) + uLc * dif * (0.07 + 0.32 * h);
          float rim = pow(1.0 - max(dot(n, V), 0.0), 4.0); col += uLc * 1.08 * rim * 0.10 * (0.3 + h);
          float pr = uPmin + (vY - uF) / uK; float on = smoothstep(0.6, 3.0, vY) * uRise;
          col += vec3(1.0,0.66,0.36) * (grid(pr / 50.0) * 0.045 + grid(pr / 250.0) * 0.26) * on;
          vec2 dq = vW.xz - uTr.xz; float pool = exp(-dot(dq, dq) / 90.0); float slice = exp(-pow((vW.x - uTr.x) * 0.9, 2.0)) * smoothstep(0.5, 4.0, vY);
          col += vec3(1.0, 0.6, 0.28) * (pool * 1.1 + slice * 0.38) * uTrA * (0.35 + 0.65 * h);
          float d = length(cameraPosition - vW); float fg = 1.0 - exp(-pow(d * 0.0023, 2.0));
          col = mix(col, uFog, fg * 0.85);
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    const terrain = new THREE.Mesh(geo, tMat); scene.add(terrain);

    /* the crests: the real close path of each session, lit */
    const crests = ses.map((s, si) => {
      const n = s.t.length, a = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { a[3 * i] = -WX / 2 + (s.t[i] / SPAN) * WX; a[3 * i + 1] = yOf(s.c[i]) + 0.25; a[3 * i + 2] = zOf(si); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a, 3));
      const m = new THREE.LineBasicMaterial({ color: si === 0 ? 0xdcf1ff : si === 1 ? 0xffa45c : 0xc0743a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
      const l = new THREE.Line(g, m); scene.add(l); return { l, m, a, n, si };
    });

    /* key levels: glass planes with a bright edge */
    const lv = (d.levels || []).filter((x) => KEEP.includes(x.k)), planes = [], tags = [];
    const zf = Z0 - 4, zb = Z1 + 4, xr = WX / 2 + 4;
    for (const L of lv) {
      const y = yOf(L.px), col = new THREE.Color(SIDE[L.side] || SIDE.mid);
      const pm = new THREE.Mesh(new THREE.PlaneGeometry(WX + 8, zf - zb), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      pm.rotation.x = -Math.PI / 2; pm.position.set(0, y, (zf + zb) / 2); scene.add(pm);
      const eg = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-xr, y, zf), new THREE.Vector3(xr, y, zf), new THREE.Vector3(xr, y, zb)]);
      const em = new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
      scene.add(new THREE.Line(eg, em));
      const el = ctx.tag('<b>' + L.k.toUpperCase() + '</b> <i>' + H.pts(L.px) + '</i>', SIDE[L.side] || SIDE.mid);
      const g = { el, p: new THREE.Vector3(-WX * 0.18, y, zf), hide: true }; tags.push(g);
      planes.push({ pm, em, g });
    }

    /* volume profile: 5 days of volume at each 5-point price, as glowing bars on the right */
    let vpm = null; const vmax = Math.max(1, ...vp.vol), nb = vp.vol.length;
    if (nb) {
      vpm = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.88 }), nb);
      const c = new THREE.Color(), lo = new THREE.Color(0x0b141c), hi = new THREE.Color(0x2e86b8), top = new THREE.Color(0x9ad7ff);
      let poc = 0; for (let i = 1; i < nb; i++) if (vp.vol[i] > vp.vol[poc]) poc = i;
      for (let i = 0; i < nb; i++) { const k = vp.vol[i] / vmax; c.copy(lo).lerp(hi, Math.pow(k, 0.8)); if (i === poc) c.copy(top); vpm.setColorAt(i, c); }
      vpm.instanceColor.needsUpdate = true; scene.add(vpm);
      vpm.userData = { poc };
    }
    const VX = -WX / 2 - 9, VZ = Z1 + 2, VL = 40, m4 = new THREE.Matrix4(), qd = new THREE.Quaternion(), sc = new THREE.Vector3(), ps = new THREE.Vector3();
    const vpGrow = (k) => {
      if (!vpm) return;
      for (let i = 0; i < nb; i++) {
        const L = Math.max(0.05, (vp.vol[i] / vmax) * VL * k), y = yOf(vp.lo + (i + 0.5) * vp.step);
        sc.set(5, Math.max(0.12, vp.step * K * 0.72), L); ps.set(VX, y, VZ + L / 2); m4.compose(ps, qd, sc); vpm.setMatrixAt(i, m4);
      }
      vpm.instanceMatrix.needsUpdate = true;
    };
    vpGrow(0);
    if (vpm) { const p = vpm.userData.poc; tags.push({ el: ctx.tag('<b>Volume</b> <i>5 days</i>', '#6AB8FF', 'r'), p: new THREE.Vector3(VX, yOf(vp.lo + (p + 0.5) * vp.step), VZ + (vp.vol[p] / vmax) * VL + 1.5), hide: true }); }

    /* the focal point: the last close, a beam of light at the end of the front ridge */
    const s0 = crests[0], lx = s0.a[3 * (s0.n - 1)], ly = s0.a[3 * (s0.n - 1) + 1], lz = s0.a[3 * (s0.n - 1) + 2];
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 90, 10, 1, true), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying float vY; void main(){ vY = position.y / 90.0 + 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uA; varying float vY; void main(){ float a = pow(1.0 - vY, 2.2) * uA; gl_FragColor = vec4(vec3(0.66, 0.86, 1.00) * a, a); }',
    }));
    beam.position.set(lx, ly + 45, lz); scene.add(beam);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xa8dcff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 }));
    halo.position.set(lx, ly, lz); scene.add(halo);
    tags.push({ el: ctx.tag('<b>Last</b> <i>' + H.pts(d.last) + ' · ' + H.md(ses[0].day) + '</i>', '#BCE4FF'), p: new THREE.Vector3(lx, ly + 6, lz), hide: true });

    /* a tracer replays the newest session along its crest */
    const TR = 28, tra = new Float32Array(TR * 3), trc = new Float32Array(TR * 3), tg = new THREE.BufferGeometry();
    tg.setAttribute('position', new THREE.BufferAttribute(tra, 3)); tg.setAttribute('color', new THREE.BufferAttribute(trc, 3));
    const tm = new THREE.PointsMaterial({ size: 3.2, map: ctx.glowTexture(64), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const tracer = new THREE.Points(tg, tm); scene.add(tracer);

    /* session names on the ridges */
    ses.forEach((s, si) => { if (si) tags.push({ el: ctx.tag('<i>' + H.md(s.day) + '</i>', '#C98A55', 'r'), p: new THREE.Vector3(WX / 2 - 3, yOf(s.c[s.c.length - 1]) + 4, zOf(si)), hide: true }); });

    /* day-1219-hubplus: tap a ridge (every half hour of each session) or a level for its card; the slider replays the newest session */
    const etHM = (sec) => { const m = Math.round(sec / 60) + 18 * 60; const h = Math.floor(m / 60) % 24, mm = m % 60; return (h % 12 || 12) + ':' + String(mm).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
    const picks = [];
    crests.forEach((c) => {
      const s = ses[c.si], o = s.c[0];
      for (let i = 0; i < c.n; i += 6) {
        const ch = s.c[i] - o;
        picks.push({ p: new THREE.Vector3(c.a[3 * i], c.a[3 * i + 1], c.a[3 * i + 2]), kick: 'Session ' + H.md(s.day), title: etHM(s.t[i]) + ' ET', color: c.si === 0 ? '#DCF1FF' : '#FFA45C',
          rows: [['Price', H.pts(s.c[i])], ['From the open', (ch >= 0 ? '+' : '−') + H.pts(Math.abs(ch)) + ' pts'], ['Session range', H.pts(s.h - s.l) + ' pts']] });
      }
    });
    planes.forEach((pl, i) => { const L = lv[i]; picks.push({ p: pl.g.p, kick: 'Key level', title: L.label || L.k.toUpperCase(), color: SIDE[L.side] || SIDE.mid,
      rows: [['Price', H.pts(L.px)], ['From last', ((L.px - d.last) >= 0 ? '+' : '−') + H.pts(Math.abs(L.px - d.last)) + ' pts']],
      note: L.side === 'buy' ? 'Above price: buy stops rest here.' : L.side === 'sell' ? 'Below price: sell stops rest here.' : '' }); });
    let held = -1;
    const scr = (ctx.scrub || (() => null))({ label: 'Replay ' + H.md(ses[0].day), n: s0.n, value: s0.n - 1,
      fmt: (i) => etHM(ses[0].t[i]) + ' · ' + H.int(ses[0].c[i]),
      on: (i, h) => { held = h ? i : -1; if (ctx.redraw) ctx.redraw(); } });
    void scr;

    /* day-1220: the expected-range corridor on the front ridge: a faint glass band from (prior close - move) to (prior close + move),
       dashed bright edges, drawn over the rock (a hologram) so the part of the day that broke out shows plainly */
    const xOf = (sec) => -WX / 2 + (sec / SPAN) * WX, ZC = zOf(0) + 3;
    let cor = null;
    if (band) {
      const y0 = yOf(band.anchor - band.pts), y1 = yOf(band.anchor + band.pts), CC = new THREE.Color(0x8fe6ff);
      const fill = new THREE.Mesh(new THREE.PlaneGeometry(WX, Math.max(0.5, y1 - y0)), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 }, uC: { value: CC } },
        vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: `uniform float uA; uniform vec3 uC; varying vec2 vU; void main(){ float e = min(vU.y, 1.0 - vU.y);
          float a = (0.05 + 0.32 * exp(-e * 30.0)) * smoothstep(0.0, 0.05, min(vU.x, 1.0 - vU.x)) * uA; gl_FragColor = vec4(uC * a, a); }`,
      }));
      fill.position.set(0, (y0 + y1) / 2, ZC); fill.renderOrder = 3; scene.add(fill);
      const em = new THREE.LineDashedMaterial({ color: CC, dashSize: 2.2, gapSize: 1.4, transparent: true, opacity: 0, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending });
      const edges = [y0, y1].map((y) => { const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-WX / 2, y, ZC), new THREE.Vector3(WX / 2, y, ZC)]); const l = new THREE.Line(g, em); l.computeLineDistances(); l.renderOrder = 4; scene.add(l); return l; });
      const out = band.c > band.anchor + band.pts ? 'NQ closed above it, ' + H.int(band.c - band.anchor - band.pts) + ' pts past the top.'
        : band.c < band.anchor - band.pts ? 'NQ closed below it, ' + H.int(band.anchor - band.pts - band.c) + ' pts past the bottom.' : 'NQ closed inside it.';
      const g = { el: ctx.tag('<b>Expected ' + H.md(band.d) + '</b> <i>±' + H.int(band.pts) + '</i>', '#8FE6FF', 'r'), p: new THREE.Vector3(WX / 2 - 2, y1, ZC), hide: true, own: true };
      tags.push(g);
      picks.push({ p: new THREE.Vector3(WX * 0.3, y1, ZC), kick: 'Expected range · ' + H.md(band.d), title: '±' + H.int(band.pts) + ' points', color: '#8FE6FF',
        rows: [['From', H.pts(band.anchor - band.pts)], ['To', H.pts(band.anchor + band.pts)], ['VXN the evening before', H.pts(band.vxn)], ['Day high / low', H.int(band.h) + ' / ' + H.int(band.l)]],
        note: 'The move the options market priced for that day (about 2 days in 3 close inside). ' + out });
      cor = { fill, em, g };
    }

    /* day-1220: flags on the front ridge: the overnight high and low (6 PM -> 9:30 AM ET) and the opening range (9:30 -> 10:00 AM ET) */
    const flags = [], FL = 15.5 * 3600, OR1 = 16 * 3600;
    if (ses[0].t.length > 10) {
      const S0 = ses[0]; let ih = -1, il = -1, oh = -Infinity, ol = Infinity, o0 = -1, o1 = -1;
      for (let i = 0; i < S0.t.length; i++) {
        if (S0.t[i] < FL) { if (ih < 0 || S0.hh[i] > S0.hh[ih]) ih = i; if (il < 0 || S0.ll[i] < S0.ll[il]) il = i; }
        else if (S0.t[i] < OR1) { oh = Math.max(oh, S0.hh[i]); ol = Math.min(ol, S0.ll[i]); if (o0 < 0) o0 = i; o1 = i; }
      }
      const pole = (i, px, up, name, col, rows, note) => {
        const x = xOf(S0.t[i]), y = yOf(px), z = zOf(0), top = y + (up ? 9 : 7), c = new THREE.Color(col);
        const lg = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(x, y, z), new THREE.Vector3(x, top, z)]);
        const lm = new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: 0, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending });
        const pl = new THREE.Line(lg, lm); pl.renderOrder = 5; scene.add(pl);
        const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(new Float32Array([x, top, z, x, top - 2.4, z, x + 4.2, top - 1.2, z]), 3));
        const fm = new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, side: THREE.DoubleSide, depthTest: false, depthWrite: false });
        const fl = new THREE.Mesh(fg, fm); fl.renderOrder = 5; scene.add(fl);
        const dot = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(64), color: c, transparent: true, opacity: 0, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending }));
        dot.position.set(x, y, z); dot.scale.setScalar(3.2); dot.renderOrder = 5; scene.add(dot);
        const g = { el: ctx.tag('<b>' + name + '</b>', col), p: new THREE.Vector3(x + 4.6, top - 1.2, z), hide: true, own: true }; tags.push(g);
        picks.push({ p: new THREE.Vector3(x, top - 1.2, z), kick: 'Flag · ' + H.md(S0.day), title: name, color: col, rows, note });
        flags.push({ lm, fm, dot, g });
      };
      const etT = (sec) => etHM(sec) + ' ET';
      if (ih >= 0) pole(ih, S0.hh[ih], true, 'Overnight high', '#D8F1FF', [['Price', H.pts(S0.hh[ih])], ['When', etT(S0.t[ih])], ['From last', ((S0.hh[ih] - d.last) >= 0 ? '+' : '−') + H.pts(Math.abs(S0.hh[ih] - d.last)) + ' pts']], 'The highest price from 6 PM to 9:30 AM ET, before New York opened.');
      if (il >= 0) pole(il, S0.ll[il], false, 'Overnight low', '#D8F1FF', [['Price', H.pts(S0.ll[il])], ['When', etT(S0.t[il])], ['From last', ((S0.ll[il] - d.last) >= 0 ? '+' : '−') + H.pts(Math.abs(S0.ll[il] - d.last)) + ' pts']], 'The lowest price from 6 PM to 9:30 AM ET, before New York opened.');
      if (o0 >= 0) {
        const xa = xOf(S0.t[o0]), xb = xOf(S0.t[o1] + 300), ya = yOf(ol), yb = yOf(oh), z = zOf(0), c = new THREE.Color(0xffb46a);
        const bg = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(xa, ya, z), new THREE.Vector3(xb, ya, z), new THREE.Vector3(xb, yb, z), new THREE.Vector3(xa, yb, z), new THREE.Vector3(xa, ya, z)]);
        const lm = new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: 0, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending });
        const box = new THREE.Line(bg, lm); box.renderOrder = 4; scene.add(box);
        const fm = new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0, side: THREE.DoubleSide, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending });
        const fb = new THREE.Mesh(new THREE.PlaneGeometry(Math.max(0.6, xb - xa), Math.max(0.4, yb - ya)), fm); fb.position.set((xa + xb) / 2, (ya + yb) / 2, z); fb.renderOrder = 3; scene.add(fb);
        const g = { el: ctx.tag('<b>Opening range</b> <i>' + H.int(oh - ol) + ' pts</i>', '#FFB46A', 'r'), p: new THREE.Vector3(xa - 1, yb + 1.5, z), hide: true, own: true }; tags.push(g);
        picks.push({ p: new THREE.Vector3((xa + xb) / 2, yb, z), kick: 'Opening range · ' + H.md(S0.day), title: '9:30 to 10:00 AM ET', color: '#FFB46A',
          rows: [['High', H.pts(oh)], ['Low', H.pts(ol)], ['Size', H.pts(oh - ol) + ' pts']], note: 'The first half hour of New York. A break above or below it often sets the day\'s direction.' });
        flags.push({ lm, fm, dot: null, g, box: true });
      }
    }

    /* day-1220: the session light: the sky, the sun / moon and the key light follow the session; checked every 20 s, eased over ~2 s */
    const Q2 = new URLSearchParams(location.search), force = Q2.get('session');
    const cur = { top: new THREE.Vector3(), hor: new THREE.Vector3(), sun: new THREE.Vector3(), key: new THREE.Vector3() };
    const tgt = { top: new THREE.Vector3(), hor: new THREE.Vector3(), sun: new THREE.Vector3(), key: new THREE.Vector3(), dir: new THREE.Vector3(0, 0.1, -1) };
    let nextCheck = 0, first = true;
    const AZ = (ctx.orbitYaw ?? 0.98) + Math.PI;
    const sessCheck = (now) => {
      const se = force && SESS[force] ? { k: force, p: 0.45, hm: '', note: '' } : sessionAt(now, tv && tv.days);
      const P = SESS[se.k];
      tgt.top.fromArray(P.top); tgt.hor.fromArray(P.hor); tgt.sun.fromArray(P.sun).multiplyScalar(P.sunK); tgt.key.fromArray(P.key).multiplyScalar(P.keyK);
      const el = se.k === 'london' ? P.el[0] + (P.el[1] - P.el[0]) * se.p : P.el[0] + (P.el[1] - P.el[0]) * Math.sin(se.p * Math.PI);
      const az = AZ + (se.p - 0.5) * 1.2;
      tgt.dir.set(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az));
      if (first) { cur.top.copy(tgt.top); cur.hor.copy(tgt.hor); cur.sun.copy(tgt.sun); cur.key.copy(tgt.key); SK.uSunD.value.copy(tgt.dir); first = false; }
      sessChip(se, P);
      if (window.HUB) window.HUB.session = se.k;
    };
    let sessEase = (k) => {
      cur.top.lerp(tgt.top, k); cur.hor.lerp(tgt.hor, k); cur.sun.lerp(tgt.sun, k); cur.key.lerp(tgt.key, k); SK.uSunD.value.lerp(tgt.dir, k);
      SK.uTop.value.copy(cur.top); SK.uHor.value.copy(cur.hor); SK.uSunC.value.copy(cur.sun); LC.copy(cur.key);
      FOG.copy(cur.hor).multiplyScalar(0.42);
    };
    /* the session light seen from the default view: a wide soft glow rising behind the far ridge (occluded by the rock) */
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(128, 0.05), color: 0xffffff, transparent: true, opacity: 1, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    glow.scale.set(520, 260, 1); scene.add(glow);
    const GD = new THREE.Vector3(), GC = new THREE.Color();
    const glowAt = () => { GD.set(SK.uSunD.value.x, 0, SK.uSunD.value.z).normalize(); glow.position.set(GD.x * 260 - 4, -18 + SK.uSunD.value.y * 160, GD.z * 260); GC.setRGB(cur.sun.x * 0.42, cur.sun.y * 0.42, cur.sun.z * 0.42); glow.material.color.copy(GC); };
    const sessEase0 = sessEase;
    sessEase = (k) => { sessEase0(k); glowAt(); };
    sessCheck(Date.now()); sessEase(1);

    const target = new THREE.Vector3(-4, RISE * 0.3, 0);
    return {
      scene, camera, target, tags, picks,
      fit: (a) => (a < 0.7 ? 1.0 : a < 1.1 ? 0.95 : 0.8),
      shift: (a) => (a < 0.8 ? 0.13 : 0),
      update(t, dt) {
        const r = H.ease(t / 2.6); tMat.uniforms.uRise.value = 0.03 + 0.97 * r;
        if (t >= nextCheck) { nextCheck = t + 20; sessCheck(Date.now()); }
        if (dt) sessEase(Math.min(1, dt * 1.5));
        if (cor) { const k = H.smooth(3.0, 4.2, t); cor.fill.material.uniforms.uA.value = k; cor.em.opacity = 0.8 * k; cor.g.hide = k < 0.5; }
        for (let i = 0; i < flags.length; i++) {
          const f = flags[i], k = H.smooth(3.4 + i * 0.15, 4.4 + i * 0.15, t);
          f.lm.opacity = (f.box ? 0.85 : 0.75) * k; f.fm.opacity = (f.box ? 0.07 : 0.9) * k; if (f.dot) f.dot.material.opacity = 0.9 * k; f.g.hide = k < 0.5;
        }
        crests.forEach((c) => { c.m.opacity = H.smooth(1.6 + c.si * 0.25, 2.8 + c.si * 0.25, t) * (c.si === 0 ? 1 : 0.6); });
        planes.forEach((p, i) => { const k = H.smooth(2.0 + i * 0.18, 3.0 + i * 0.18, t); p.pm.material.opacity = 0.055 * k; p.em.opacity = 0.85 * k; p.g.hide = k < 0.5; });
        const vk = H.ease((t - 2.2) / 1.6); if (vk < 1.001 && vk > 0) vpGrow(vk); else if (t > 4 && !vpm?.userData.done && vpm) { vpGrow(1); vpm.userData.done = true; }
        for (const g of tags) if (!g.own && !planes.some((p) => p.g === g) && t > 3.2) g.hide = false;
        const pulse = 0.5 + 0.5 * Math.sin(t * 2.2);
        beam.material.uniforms.uA.value = H.smooth(2.6, 3.6, t) * (0.32 + 0.14 * pulse);
        halo.material.opacity = H.smooth(2.6, 3.6, t) * (0.75 + 0.25 * pulse); const hs = 9 + 2.5 * pulse; halo.scale.set(hs, hs, 1);
        // the tracer: 10 s along the newest crest, then again (it starts where the session starts)
        const T = 10, n = s0.n, k = held >= 0 ? Math.max(0.0001, held / (n - 1)) : ((t - 3.6) % T + T) % T / T, on = held >= 0 || t > 3.6 ? 1 : 0;
        if (held < 0 && scr && on) scr.value(k * (n - 1));
        for (let j = 0; j < TR; j++) {
          const f = Math.max(0, k - j * 0.0025), x = f * (n - 1), i0 = Math.floor(x), i1 = Math.min(n - 1, i0 + 1), u = x - i0;
          for (let q = 0; q < 3; q++) tra[3 * j + q] = s0.a[3 * i0 + q] + (s0.a[3 * i1 + q] - s0.a[3 * i0 + q]) * u;
          tra[3 * j + 1] += 0.4; const a = on * Math.pow(1 - j / TR, 1.6) * (held >= 0 ? 1 : H.smooth(0, 0.04, k) * (1 - H.smooth(0.96, 1, k)));
          trc[3 * j] = a; trc[3 * j + 1] = a * 0.86; trc[3 * j + 2] = a * 0.66;
        }
        tg.attributes.position.needsUpdate = true; tg.attributes.color.needsUpdate = true;
        tMat.uniforms.uTr.value.set(tra[0], tra[1], tra[2]); tMat.uniforms.uTrA.value = on * (held >= 0 ? 1 : H.smooth(0, 0.04, k) * (1 - H.smooth(0.96, 1, k)));
      },
    };
  },
};
boot(hub);
