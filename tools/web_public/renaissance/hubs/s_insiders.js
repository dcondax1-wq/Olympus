/* Data hub "Insiders" (wave 12-26, d-short). A black glass table in a dark room with one stack for each of the 15 biggest names: every sheet of
 * glass is ONE real filing (SEC Form 4) of the 12 months up to the slider's day, oldest at the bottom. Red = the filing says shares were sold, green = bought on the
 * open market, grey = everything else (stock pay, tax, gifts). So a stack's height is how many reports, its red is how much of that was selling, and
 * the red bands are when. Data: nq/hubs/insiders.json. No names of people, no dollar amounts: the source this page can read has neither. */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { GLSL, filmed, sheet } from './filmkit.js?v=2';
import { $, el, day, mon, made, list, follow, luck, svg, rested } from './s_shortkit.js?v=1';

const DAY = 864e5, D0 = (s) => Date.parse(s + 'T12:00:00Z'), iso = (t) => new Date(t).toISOString().slice(0, 10), n0 = (x) => x.toLocaleString('en-US');
const SW = 11.6, SD = 8, TH = 0.3, GX = 19, GZ = 17.5;
const link = (cik) => 'https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=' + String(cik).padStart(10, '0') + '&type=4&dateb=&owner=include&count=40';

const GLASS_V = `attribute vec4 aS; attribute float aD; uniform float uT; uniform float uMir; uniform float uDrop; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec3 vP; varying float vK; varying float vH;
void main(){ float on = smoothstep(aD, aD + .012, uT); vK = on; vec3 p = position; vP = position; float c = cos(aS.w), s = sin(aS.w);
  p.xz = vec2(c * p.x + s * p.z, -s * p.x + c * p.z); vN = vec3(c * normal.x + s * normal.z, normal.y, -s * normal.x + c * normal.z);
  p += aS.xyz; p.y += (1. - on) * uDrop; vH = p.y; p.y *= uMir; vN.y *= uMir;
  if (on < .002) p = vec3(0., -9999., 0.); vC = instanceColor; vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;
const GLASS_F = GLSL + `uniform float uDim; uniform float uSel; uniform vec2 uAt; varying vec3 vW; varying vec3 vN; varying vec3 vC; varying vec3 vP; varying float vK; varying float vH;
void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float nv = max(dot(n, V), 0.), lum = max(vC.r, max(vC.g, vC.b));
  float edge = 1. - abs(n.y);                                                  /* light runs inside a sheet and leaves at its edges */
  vec2 q = abs(vP.xz) / vec2(${(SW / 2).toFixed(2)}, ${(SD / 2).toFixed(2)}); float rimT = smoothstep(.93, 1., max(q.x, q.y));
  vec3 refl = studio(reflect(-V, n), vec3(.75,.88,1.), .16), col = vC * (edge * (.55 + .5 * nv) + (1. - edge) * (.10 + .5 * rimT)) + refl * (.05 + .5 * pow(1. - nv, 4.));
  float near = length(vW.xz - uAt), foc = mix(1., near < 8.6 ? 1.25 : .32, uSel);
  float away = uDim < 1. ? exp(-vH * .085) * uDim : 1.;
  gl_FragColor = vec4(film(col * foc * away * vK), 1.); }`;

const hub = {
  id: 'insiders', still: 9, clear: 0x000000,
  bloom: { strength: 0.5, radius: 0.5, threshold: 0.62 },
  orbit: { yaw: 0.3, pitch: 0.52, dist: 250, minPitch: 0.16, maxPitch: 1.25, drift: 0.1 },
  async data() {
    const d = await json('../../nq/hubs/insiders.json');
    if (!d || d.id !== 'insiders' || !d.f || !d.f.length) throw new Error('nq/hubs/insiders.json has no filings');
    d.end = D0(d.asof); d.row = d.f.filter((r) => r[2] !== 'n').map((r) => ({ t: D0(r[0]), d: r[0], c: r[1], k: r[2], plan: r[3], who: r[4] }));
    d.start = d.end - 365 * DAY; d.name = Object.fromEntries(d.cos.map((c) => [c[0], c[1]])); return d;
  },
  one(d) {
    sheet('');
    const t = d.total, buys = d.cos.filter((c) => d.year[c[0]].b).map((c) => c[1]);
    return 'In the last 12 months insiders at the 15 biggest names reported ' + n0(t.s) + ' sales and ' + (t.b ? t.b + (t.b === 1 ? ' purchase' : ' purchases') + (buys.length < 4 ? ', at ' + list(buys) : '') : 'none that says it was a purchase') + '. That gap is normal: they are paid in stock.';
  },
  text(d) { put('big', n0(d.total.s)); put('asof', 'sales reported · 12 months'); reading(d); },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, 5, 900), wide = innerWidth >= 900, NC = wide ? 5 : 3, NR = Math.ceil(d.cos.length / NC);
    const rows = d.row.filter((r) => r.t > d.start && r.t <= d.end), order = [...d.cos].map((c) => ({ id: c[0], name: c[1], cik: c[2], y: d.year[c[0]], list: rows.filter((r) => r.c === c[0]) }));
    /* tall stacks at the back, so none hides another */
    order.sort((a, b) => b.list.length - a.list.length);
    const C = { s: new THREE.Color(1.0, 0.16, 0.22), b: new THREE.Color(0.10, 1.35, 0.75), o: new THREE.Color(0.13, 0.17, 0.22) };
    const N = rows.length, g = new THREE.BoxGeometry(SW, TH * 0.72, SD), aS = new Float32Array(N * 4), aD = new Float32Array(N), aC = new Float32Array(N * 3); let i = 0, tall = 1;
    order.forEach((o, k) => {
      const r = Math.floor(k / NC), inRow = Math.min(NC, order.length - r * NC); let c = k - r * NC; c = NC === 3 ? [1, 0, 2][c] : [2, 1, 3, 0, 4][c];
      o.x = (c - (NC - 1) / 2) * GX * (inRow < NC ? 1 : 1); o.z = (r - (NR - 1) / 2) * GZ; o.h = o.list.length * TH; tall = Math.max(tall, o.h);
      o.list.forEach((f, j) => {
        const q = (m) => { const v = Math.sin((k * 131 + j) * 12.9898 + m * 78.233) * 43758.5; return v - Math.floor(v) - 0.5; };
        aS.set([o.x + q(1) * 0.7, (j + 0.5) * TH, o.z + q(2) * 0.7, q(3) * 0.13], i * 4); aD[i] = (f.t - d.start) / (d.end - d.start) * 0.985; const col = C[f.k], v = 0.86 + 0.28 * (q(4) + 0.5); aC.set([col.r * v, col.g * v, col.b * v], i * 3); f.i = i++;
      });
    });
    const T = { value: ctx.still ? 1.1 : 0 }, sel = { value: 0 }, at = { value: new THREE.Vector2(0, 0) }, mats = [];
    const stack = (mir, dim) => {
      const gg = new THREE.InstancedBufferGeometry(); gg.index = g.index; gg.setAttribute('position', g.attributes.position); gg.setAttribute('normal', g.attributes.normal); gg.instanceCount = N;
      gg.setAttribute('aS', new THREE.InstancedBufferAttribute(aS, 4)); gg.setAttribute('aD', new THREE.InstancedBufferAttribute(aD, 1)); gg.setAttribute('instanceColor', new THREE.InstancedBufferAttribute(aC, 3));
      const m = new THREE.ShaderMaterial({ side: mir < 0 ? THREE.BackSide : THREE.FrontSide, uniforms: { uT: T, uMir: { value: mir }, uDim: { value: dim }, uDrop: { value: 9 }, uSel: sel, uAt: at }, vertexShader: GLASS_V.replace('attribute vec4 aS;', 'attribute vec4 aS; attribute vec3 instanceColor;'), fragmentShader: GLASS_F });
      const x = new THREE.Mesh(gg, m); x.frustumCulled = false; mats.push(m); scene.add(x); return x;
    };
    stack(1, 1); stack(-1, 0.30);
    /* the table: black glass, the stacks stand in it once more, a lamp low over the middle */
    const HW = (NC * GX) / 2 + 3, HZ = (NR * GZ) / 2 + 3;
    const tab = new THREE.Mesh(new THREE.PlaneGeometry(700, 700), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uH: { value: new THREE.Vector2(HW, HZ) } },
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `uniform vec2 uH; varying vec3 vW; void main(){ vec3 V = normalize(cameraPosition - vW); vec2 q = abs(vW.xz) - uH + 4.; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - 4.;
        float in1 = smoothstep(.12, -.12, d), lip = exp(-abs(d) * 2.6), fr = pow(1. - max(V.y, 0.), 4.);
        float lamp = exp(-dot(vW.xz / uH, vW.xz / uH) * 1.1); vec3 col = vec3(.004,.006,.009) + vec3(.020,.026,.034) * lamp + vec3(.05,.06,.075) * fr;
        vec2 gp = abs(fract(vW.xz / vec2(${GX.toFixed(1)}, ${GZ.toFixed(1)}) + vec2(${NC % 2 ? '0.' : '.5'}, ${NR % 2 ? '0.' : '.5'})) - .5);
        col = col * in1 + vec3(.40,.48,.58) * lip * .42; vec3 fl = vec3(.010,.012,.016) * exp(-max(d, 0.) * .035);
        gl_FragColor = vec4(film(mix(fl, col, max(in1, lip))), mix(1., .70, in1 * (1. - lip))); }` }));
    tab.rotation.x = -Math.PI / 2; tab.renderOrder = 2; scene.add(tab);

    const V = (x, y, z) => new THREE.Vector3(x, y, z), tags = [];
    const most = [...order].sort((a, b) => b.y.s - a.y.s).slice(0, 3);
    const now = () => d.start + (d.end - d.start) * H.clamp(T.value, 0, 1);
    for (const o of order) { o.tag = { el: ctx.tag('', o.y.b ? '#4FE0B0' : '#FF8E97'), p: V(o.x, 0, o.z), key: most.includes(o) || o.y.b ? 1 : 0 }; tags.push(o.tag); }
    const count = (o, t) => { let s = 0, b = 0, n = 0, last = ''; const p = new Set(); for (const f of o.list) if (f.t <= t) { n++; if (f.k === 's') { s++; p.add(f.who); last = f.d; } else if (f.k === 'b') b++; } return { s, b, n, last, who: p.size }; };
    let shown = -1;
    const label = (t) => { for (const o of order) { const c = count(o, t); o.now = c; const w = o.id + ' ' + c.s + (c.s === 1 ? ' sale' : ' sales') + (c.b ? ', ' + c.b + (c.b === 1 ? ' buy' : ' buys') : ''); if (o.w !== w) { o.w = w; o.tag.el.firstChild.textContent = w; o.tag.w = null; } } };
    const say = (t) => { const s = order.reduce((a, o) => a + o.now.s, 0); put('big', n0(s)); put('asof', t >= d.end - DAY ? 'sales reported · 12 months' : 'sales so far, to ' + day(iso(t)).slice(4)); };
    const LAST = 365; let man = null;
    ctx.scrub({ label: 'Walk through the last year', n: LAST + 1, value: LAST, walk: true, fmt: (i) => day(iso(d.start + i * DAY)).slice(4) + ' ' + iso(d.start + i * DAY).slice(0, 4), on: (i) => { man = i / LAST; if (ctx.still) { T.value = man >= 1 ? 1.1 : man; ctx.redraw(); } } });
    label(d.end);
    const picks = () => order.map((o) => ({ o, at: () => V(o.x, Math.max(1, o.now.n * TH * 0.55), o.z), kick: 'Reports to ' + day(iso(now()), true).slice(4), title: o.name + ' (' + o.id + ')', color: o.now.b ? '#4FE0B0' : '#FF8E97',
      rows: [['Sales', String(o.now.s)], ['Purchases', String(o.now.b)], ['Pay, tax, gifts, other', String(o.now.n - o.now.s - o.now.b)], ['People who sold', String(o.now.who)], ['Latest sale', o.now.last ? day(o.now.last) : 'none']],
      note: o.y.s ? Math.round(100 * o.y.plan / o.y.s) + '% of its sales in 12 months mention a plan set in advance.' : 'No sale reported in 12 months.' }));
    let grown = ctx.still || rested() ? 1 : 0, want = 0;
    const B = {
      scene, camera, target: V(0, Math.min(14, tall * 0.28), 0), tags, picks,
      onPick(it) { want = it ? 1 : 0; if (it) at.value.set(it.o.x, it.o.z); if (ctx.still) sel.value = want; },
      update(t, dt) {
        if (!ctx.still) { grown = Math.min(1, grown + dt / 2.4); const g = man == null ? H.smooth(0, 1, grown) * 1.012 : man >= 1 ? 1.1 : man; T.value += man == null ? g - T.value : (g - T.value) * (1 - Math.exp(-dt * 14)); sel.value += (want - sel.value) * (1 - Math.exp(-dt * 8)); }
        const key = Math.floor(H.clamp(T.value, 0, 1) * 365); if (key !== shown) { shown = key; const tt = T.value >= 0.999 ? d.end : now(); label(tt); say(tt); }
        for (const o of order) o.tag.p.y = o.now.n * TH + 1.2;
      },
      dispose() { g.dispose(); },
    };
    const hw = Math.hypot(HW, HZ) * (wide ? 0.86 : 0.82);
    return filmed(B, { hw, hh: wide ? 34 : 46, dist: 250, redraw: ctx.redraw });
  },
};

function reading(d) {
  /* six years, month by month */
  const ms = d.months, sum = ms.map((m, i) => d.cos.reduce((a, c) => a + d.table[c[0]].s[i], 0)), top = Math.max(...sum), W = 1000, HH = 128, w = W / ms.length;
  const s = svg('svg', { class: 'sk-hist', viewBox: `0 0 ${W} ${HH}`, preserveAspectRatio: 'none', role: 'img', 'aria-label': 'Sales reported each month by insiders of the 15 biggest names since ' + mon(ms[0]) });
  sum.forEach((v, i) => s.append(svg('rect', { x: (i * w + w * 0.15).toFixed(1), y: (HH - (HH * v) / top).toFixed(1), width: (w * 0.7).toFixed(1), height: ((HH * v) / top).toFixed(1), rx: 1 })));
  const ax = el('div', 'sk-ax'), hi = sum.indexOf(top); ax.append(el('span', '', ms[0].slice(0, 4)), el('span', '', 'most: ' + top + ' in ' + mon(ms[hi])), el('span', '', 'now')); const hb = $('skHist'); if (hb) hb.append(s, ax);

  const nb = $('skNames');
  if (nb) {
    const key = el('ul', 'sk-key'); for (const [c, t] of [['sk-sell', 'sales'], ['sk-buy', 'purchases'], ['sk-oth', 'pay, tax, gifts, other']]) { const li = el('li'); li.append(el('i', c), document.createTextNode(t)); key.append(li); } nb.append(key);
    const ul = el('ul', 'sk-rows'), mx = Math.max(...d.cos.map((c) => d.year[c[0]].s + d.year[c[0]].b + d.year[c[0]].o));
    for (const c of [...d.cos].sort((a, b) => d.year[b[0]].s - d.year[a[0]].s)) {
      const y = d.year[c[0]], li = el('li'), a = el('a'), b = el('span', 'sk-bar'), v = el('span', 'v', n0(y.s)); a.href = link(c[2]); a.target = '_blank'; a.rel = 'noopener noreferrer';
      for (const [k, q] of [['s', 'sk-sell'], ['b', 'sk-buy'], ['o', 'sk-oth']]) { const f = el('i', q); f.style.width = (100 * y[k] / mx) + '%'; b.append(f); }
      v.append(el('small', '', ' of ' + (y.s + y.b + y.o))); a.append(el('span', '', c[1]), b, v); a.setAttribute('aria-label', c[1] + ': ' + y.s + ' sales, ' + y.b + ' purchases, ' + y.o + ' other. Opens sec.gov'); li.append(a); ul.append(li);
    }
    nb.append(ul);
  }
  const lb = $('skLoud'), up = (d.loud || []).filter((r) => r[1] >= 3 && r[1] > r[2] * 1.25).slice(0, 5);
  if (lb) {
    if (!up.length) lb.append(el('p', 'sk-p', 'Nobody: every company is at or below its own usual pace.'));
    else { const tb = el('table', 'sk-t'), h = el('tr'); h.append(el('th', '', 'Company'), el('th', '', 'Last 30 days'), el('th', '', 'Usual month')); tb.append(h); for (const [c, n, u] of up) { const r = el('tr'); r.append(el('td', '', d.name[c]), el('td', '', String(n)), el('td', '', u.toFixed(1))); tb.append(r); } lb.append(tb); }
  }
  const bb = $('skBuys'), t = d.total;
  if (bb) {
    const by = {}; for (const [q, c] of d.buys) (by[c] = by[c] || []).push(q); const all = Object.entries(by).sort((a, b) => b[1].length - a[1].length || (a[1][a[1].length - 1] < b[1][b[1].length - 1] ? 1 : -1));
    bb.append(el('p', 'sk-p', 'Buying on the open market with your own money is rare, so this looks at the whole Nasdaq-100: ' + t.ndx_buys + ' ' + (t.ndx_buys === 1 ? 'filing' : 'filings') + ' said so in words in 12 months, at ' + t.ndx_buy_cos + (t.ndx_buy_cos === 1 ? ' company.' : ' companies.')));
    if (all.length) { const tb = el('table', 'sk-t'), h = el('tr'); h.append(el('th', '', 'Company'), el('th', '', 'Purchases reported'), el('th', '', 'Latest')); tb.append(h); for (const [c, q] of all.slice(0, 8)) { const r = el('tr'); r.append(el('td', '', c), el('td', '', String(q.length)), el('td', '', day(q[q.length - 1]).slice(4))); tb.append(r); } bb.append(tb); }
  }
  follow($('skNext'), d.follow, [['high', 'Heavy selling'], ['low', 'Light selling'], ['all', 'Any day']], [5, 20, 60]);
  const L = luck(d.follow), nx = $('skNext');
  if (nx && L) nx.append(el('p', 'sk-p sk-note', 'Heavy = the 30-day count of sales is in the top fifth of the year before it, light = the bottom fifth. ' + d.follow.from.slice(0, 4) + ' to ' + d.follow.to.slice(0, 4) + ', NQ futures closes. The days overlap, so the real number of separate cases is far smaller. The best cell is matched by ' + Math.round(100 * L.p) + '% of random shifts of the calendar' + (L.p > 0.05 ? ': luck until proven otherwise.' : ': worth watching, not proven, because six cells were looked at.')));
  const m = $('skMeans'), f = d.follow.spans && d.follow.spans[20], r = d.now30;
  if (m) m.textContent = (r.s != null && r.rank != null ? r.s + ' sales were reported in the 30 days to ' + day(r.to).slice(4) + ', more than on ' + r.rank + '% of days in the year before. ' : '') + (f && f.high ? 'Twenty days after heavy selling NQ was higher ' + f.high.up + '% of the time, after any day ' + f.all.up + '%. ' : '')
    + Math.round(100 * t.plan / Math.max(1, t.s)) + '% of the sales mention a plan set in advance, so most red sheets are calendars, not opinions. Not a reason to trade on its own.';
  const src = $('skSrc'); if (src) src.textContent = 'Source: ' + d.source + '. Filings to ' + day(d.asof, true) + ', read ' + made(d.built) + '. NQ futures data to ' + day(d.follow.to, true) + '.';
}
boot(hub);
