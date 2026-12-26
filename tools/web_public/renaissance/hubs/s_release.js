/* Release days (wave 12-26, d-macro). Every inflation report, jobs report and Fed decision since NQ's 5-minute bars start, as one burst: all
 * threads leave one point at the second of the release. Outward = time (rings: 5 minutes, 1 hour, 4 PM), up / down = what NQ really did from
 * the price just before. Three fans by report, oldest to newest inside a fan. No thread is drawn by hand or smoothed.
 * Data: nq/hubs/release.json (official dates + NQ futures bars; tools/hubs/release_build.py). */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { Grade, backdrop } from './film.js?v=1';

const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join('');
const KEYS = ['cpi', 'jobs', 'fed'], NAME = { cpi: 'Inflation', jobs: 'Jobs', fed: 'Fed' }, LONG = { cpi: 'Inflation report', jobs: 'Jobs report', fed: 'Fed decision' }, TIME = { cpi: '8:30 AM', jobs: '8:30 AM', fed: '2:00 PM' };
const UP = 0x3fc8ff, DN = 0xff5a48, CUP = '#7CE9FF', CDN = '#FF9A8F';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const p2 = (v, d = 2) => (v == null ? 'closed early' : (Math.abs(v) < 0.005 ? '' : v > 0 ? '+' : '−') + Math.abs(v).toFixed(d) + '%');
const luck = (p) => (p < 0.001 ? '<0.001' : p.toFixed(p < 0.01 ? 3 : 2));
const table = (head, rows) => { const t = el('table', 'mc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr'); r.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };
const said = (k, c) => (!c || !c.k ? null : k === 'cpi' ? 'Inflation ' + c.v.toFixed(1) + '%, ' + (c.k === 'same' ? 'unchanged' : c.k + ' (from ' + c.p.toFixed(1) + '%)') : k === 'jobs' ? 'Unemployment ' + c.v.toFixed(1) + '%, ' + (c.k === 'same' ? 'unchanged' : c.k + ' (from ' + c.p.toFixed(1) + '%)') : c.k === 'held' ? 'Held the rate' : (c.k === 'cut' ? 'Cut' : 'Raised') + ' by ' + (Math.abs(c.c) / 100).toFixed(2) + ' points');
const dname = (d) => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(d + 'T12:00Z').getUTCDay()];
/** the next release that has not happened yet, by New York time */
export function nextRelease(L, now = new Date()) {
  const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(now), hm = new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit' }).format(now);
  return (L || []).find(([d, k]) => d > day || (d === day && hm < (k === 'fed' ? '14:00' : '08:30'))) || null;
}
function calmChart(box, k, a) {
  const W = 360, Hh = 150, B = 24, T = 24, n = a.length, bw = W / n, m = Math.max(...a), y = (v) => T + (1 - v / m) * (Hh - T - B), s = DOC.createElementNS(SVGNS, 'svg');
  const add = (t, at, x) => { const e = DOC.createElementNS(SVGNS, t); for (const q in at) e.setAttribute(q, at[q]); if (x != null) e.textContent = x; s.append(e); };
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'mc-c'); s.setAttribute('role', 'img'); s.setAttribute('aria-label', NAME[k] + ': size of each 5 minutes against a usual day, ' + a.map((v, i) => (i * 5) + ' minutes ' + v + ' times').join(', '));
  a.forEach((v, i) => add('rect', { class: v >= 2 ? 'hot' : '', x: (i * bw + 1.5).toFixed(1), width: (bw - 3).toFixed(1), y: y(v).toFixed(1), height: (Hh - B - y(v)).toFixed(1), rx: 2 }));
  add('line', { x1: 0, x2: W, y1: y(1), y2: y(1) }); add('text', { class: 'hot', x: 0, y: y(a[0]) - 7 }, a[0].toFixed(1) + '×'); add('text', { x: W, y: y(1) - 8, 'text-anchor': 'end' }, a[n - 1] > 1.6 ? '' : '1× = usual');
  add('text', { x: 0, y: Hh - 6 }, TIME[k].replace(/ .M/, '')); add('text', { x: W / 2, y: Hh - 6, 'text-anchor': 'middle' }, '1 hour later'); add('text', { x: W, y: Hh - 6, 'text-anchor': 'end' }, '2 hours'); box.append(s);
}

const S0 = { k: 'all', subs: [] };
const hub = {
  id: 'release', still: 12, clear: 0x000000,
  bloom: { strength: 0.5, radius: 0.55, threshold: 0.8 },
  orbit: { yaw: 0.5, pitch: 0.3, dist: 26, minPitch: 0.03, maxPitch: 1.45, drift: 0.1 },
  oneK: 'Next',
  one({ r }) {
    const n = nextRelease(r.next); if (!n) { hub.oneK = 'Usual'; if (window.HUB) window.HUB.oneK = 'Usual'; return r.headline; }
    const y = r.study[n[1]].years.slice(-1)[0], pts = Math.round(y[2] / 100 * r.level / 5) * 5;
    return LONG[n[1]] + ', ' + dname(n[0]) + ' ' + H.md(n[0]) + ' at ' + TIME[n[1]] + ' ET. In ' + y[0] + ' NQ usually moved about ' + pts + ' points in the first 5 minutes, ' + (y[2] / y[3]).toFixed(0) + ' times a usual day. Which way is a coin toss.';
  },
  async data() { const r = await json('../../nq/hubs/release.json').catch(() => { throw new Error('the release days did not load. Check the signal and open this page again.'); }); return { r, E: r.events.map((e) => ({ k: e[0], d: e[1], m5: e[2], h1: e[3], day: e[4], c: e[5], path: e[6] })) }; },
  text({ r, E }) {
    const st = r.study, $ = (i) => DOC.getElementById(i), c = st.cpi, two = c.m5.n + ' inflation reports, ' + st.jobs.m5.n + ' jobs reports and ' + st.fed.m5.n + ' Fed decisions';
    put('span', 'to ' + H.md(r.asof) + ', ' + r.asof.slice(0, 4)); put('big', String(E.length)); put('bigK', 'releases measured');
    put('cap', 'Every thread is one release and what NQ really did after it. They all leave from the middle, at the second of the news. Outward is time, up and down is NQ. Blue is above the price before the news, coral below. The brightest thread in each fan is the newest.');
    const pts = (v) => '≈' + (Math.round(v / 100 * r.level / 5) * 5) + ' pts';
    const seg = el('div', 'mc-seg'); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Which releases');
    for (const [k, nm] of [['all', 'All'], ...KEYS.map((k) => [k, NAME[k]])]) { const b = el('button', '', nm); b.type = 'button'; b.dataset.k = k; b.setAttribute('aria-pressed', String(k === 'all')); b.addEventListener('click', () => { S0.k = k; seg.querySelectorAll('button').forEach((q) => q.setAttribute('aria-pressed', String(q === b))); S0.subs.forEach((f) => f(k)); }); seg.append(b); }
    $('rlSeg').append(seg);
    $('rlMove').append(table(['Usual move', 'First 5 min', 'First hour', 'To 4 PM'], KEYS.map((k) => { const q = st[k], f = (s) => [q[s].size.toFixed(2) + '%', (q[s].size / q[s].size0).toFixed(1) + '× usual']; return [[NAME[k], q.n + ' times'], f('m5'), f('h1'), f('day')]; })));
    put('moveN', 'The middle move, up or down, from the price just before. “× usual” compares with ' + H.int(c.m5.n0) + ' other weekdays at the same clock time. 0.40% is about ' + pts(0.4).slice(1) + ' at the last close on file. For all three the first 5 minutes and the first hour are bigger by far more than luck; on inflation and jobs days the whole day is not clearly bigger.');
    const calm = () => { const k = S0.k === 'all' ? 'cpi' : S0.k, a = st[k].calm, box = $('rlCalm'); box.replaceChildren(); calmChart(box, k, a); const over = a.reduce((m, v, i) => (v >= 2 ? i : m), 0), m1 = r.m1[k];
      put('calmN', NAME[k] + ' days, ' + st[k].n + ' of them. Each bar is 5 minutes, against the same 5 minutes on other days; bright = at least twice the usual. ' + (k === 'fed' ? 'The second wave starts at 2:30, when the press conference does. ' : 'After ' + (over + 1) * 5 + ' minutes it is under twice the usual. The bump an hour later is the 9:30 open. ') + (m1 ? 'In 2026 the first minute alone was ' + m1.m1.toFixed(2) + '%, the first five ' + m1.m5.toFixed(2) + '% (' + m1.n + ' releases): ' + (m1.m1 > m1.m5 * 0.85 ? 'the jump is over before a five-minute candle closes.' : 'it keeps building after the first minute.') : '')); };
    calm(); S0.subs.push(calm);
    const n = r.looks[0], h = st.cpi.h1, hv = st.cpi.halves;
    put('way', 'No, not in a way to rely on. After the first 5 minutes NQ went on the same way to 4 PM on ' + st.cpi.on_day.yes + '% of inflation days, ' + st.jobs.on_day.yes + '% of jobs days and ' + st.fed.on_day.yes + '% of Fed days. A coin gives 50%.');
    $('rlWay').append(table(['NQ higher', '5 min', '1 hour', '4 PM', 'Goes on'], [...KEYS.map((k) => { const q = st[k], f = (s) => [q[s].up + '%', 'usual ' + q[s].up0 + '%']; return [[NAME[k], q.n + ' times'], f('m5'), f('h1'), f('day'), [q.on_day.yes + '%', 'usual ' + q.on_day.yes0 + '%']]; })]));
    put('wayN', 'One number stands out: an hour after inflation reports NQ was higher ' + h.up + '% of the time against ' + h.up0 + '% on other days (luck ' + luck(h.pUp) + ', and it holds in both halves: ' + hv[0][2][1] + '% in ' + hv[0][0] + ', ' + hv[1][2][1] + '% in ' + hv[1][0] + '). But ' + n + ' things were looked at here, and with that many the luck of the best one is about ' + Math.min(1, h.pUp * n).toFixed(2) + '. And the average move was ' + p2(h.avg) + ': the drops were rarer but bigger, so buying it made nothing.');
    const what = () => { const box = $('rlWhat'); box.replaceChildren(); const ks = S0.k === 'all' ? KEYS : [S0.k], W = { cpi: ['Inflation ', { lower: 'lower', same: 'the same', higher: 'higher' }], jobs: ['Unemployment ', { lower: 'lower', same: 'the same', higher: 'higher' }], fed: ['Fed ', { raised: 'raised', held: 'held', cut: 'cut' }] };
      box.append(table(['', 'Times', 'Up at 5 min', 'Up at 4 PM', 'Average'], ks.flatMap((k) => Object.entries(st[k].what).map(([w, q]) => [W[k][0] + W[k][1][w], String(q.n), q.up5 == null ? 'too few' : [q.up5 + '%', 'luck ' + luck(q.p5)], q.up == null ? 'too few' : [q.up + '%', 'luck ' + luck(q.p)], q.avg == null ? '—' : [p2(q.avg), '', q.avg > 0 ? 'up' : 'dn']])))); };
    what(); S0.subs.push(what);
    put('whatN', 'Against the month before, by today’s official tables. Usual: up ' + c.m5.up0 + '% at 5 minutes and ' + c.day.up0 + '% at 4 PM (Fed days ' + st.fed.m5.up0 + '% and ' + st.fed.day.up0 + '%). ' + (st.cpi.what.lower.p5 < 0.05 ? 'Lower inflation leans up in the first 5 minutes, but with ' + n + ' looks one or two land under 0.05 by luck alone (here: ' + r.looks[1] + ').' : 'None of these is clearly beyond luck.'));
    const yrs = [...new Set(KEYS.flatMap((k) => st[k].years.map((y) => y[0])))].sort();
    $('rlYear').append(table(['First 5 minutes', ...KEYS.map((k) => NAME[k])], yrs.map((y) => [y === 2021 ? '2021 (from Oct)' : String(y), ...KEYS.map((k) => { const q = st[k].years.find((x) => x[0] === y); return q ? [q[2].toFixed(2) + '%', q[1] + ' times'] : '—'; })])));
    const nb = $('rlNext'); if (r.next.length) nb.append(table(['', '', 'Time ET'], r.next.slice(0, 6).map(([d, k]) => [[H.md(d), dname(d)], LONG[k], TIME[k]]))); else nb.append(el('p', 'mc-p', 'No dates on file yet.'));
    put('means', 'Know the time, not the direction. In 2022 an inflation report moved NQ ' + c.years.find((y) => y[0] === 2022)[2].toFixed(1) + '% in 5 minutes; this year ' + c.years.slice(-1)[0][2].toFixed(2) + '%. That is still enough to run through a level and a stop in seconds, on both sides. The one fast hour that starts late is the Fed’s: the press conference at 2:30 moves NQ as much as the decision at 2:00.');
    put('cannot', 'Whether a number beat the forecast. The surprise drives the first move, and no free official source keeps the forecasts. With ' + two + ' since late 2021, only big differences could show. One stretch of years, mostly rising: other times can differ.');
    put('src', 'Source: ' + r.src + ' (bars from ' + H.md(st.jobs.from) + ' 2021 to ' + H.md(r.bars_to) + ', roll gaps removed). Good Friday and half days have no 4 PM figure.');
  },
  build(ctx, { r, E }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), phone = innerWidth < 900, R = 5, YS = 0.92;
    backdrop(scene, 0x07101a, 0x010203);
    /* outward = time. The first hour gets most of the room, because that is where the news lives */
    const rho = (m, k) => { const end = k === 'fed' ? 120 : 450; return R * (m <= 5 ? 0.2 * m / 5 : m <= 60 ? 0.2 + 0.42 * Math.pow((m - 5) / 55, 0.8) : 0.62 + 0.38 * Math.min(1, (m - 60) / (end - 60))); };
    const SEC = Math.PI * 2 / 3, GAP = 0.2, counts = {}, idx = {}; E.forEach((e) => { counts[e.k] = (counts[e.k] || 0) + 1; });
    const fan = { cpi: 0, jobs: 1, fed: 2 };
    E.forEach((e) => { const i = (idx[e.k] = (idx[e.k] ?? -1) + 1), n = counts[e.k]; e.i = i; e.new = i === n - 1; e.a = fan[e.k] * SEC + GAP / 2 + (SEC - GAP) * (i + 0.5) / n; const g = [0, ...(e.k === 'fed' ? r.grid.fed : r.grid.am)], v = [0, ...e.path]; e.pt = []; for (let q = 0; q < g.length; q++) if (v[q] != null && (g[q] <= 60 || e.k === 'fed' || g[q] % 30 === 0 || q === g.length - 1)) e.pt.push([rho(g[q], e.k), v[q] * YS, g[q]]); });
    const pos = (e, q) => new THREE.Vector3(Math.cos(e.a) * q[0], q[1], Math.sin(e.a) * q[0]);
    /* the threads: camera-facing ribbons of a fixed width in pixels, drawn outward with time */
    const P = [], A = [], B = [], D = [], I = [], K = [];
    E.forEach((e, ei) => { const w = e.pt.map((q) => pos(e, q)); e.w = w; const F = fan[e.k]; for (let j = 1; j < w.length; j++) { const a = w[j - 1], b = w[j], q = P.length / 3; for (const [c, z] of [[a, j - 1], [b, j]]) for (const sd of [-1, 1]) { P.push(c.x, c.y, c.z); A.push(a.x, a.y, a.z); B.push(b.x, b.y, b.z); D.push(sd, e.pt[z][0] / R, e.new ? 1 : 0); K.push(F, ei); } I.push(q, q + 1, q + 2, q + 2, q + 1, q + 3); } });
    const g = new THREE.BufferGeometry(), at = (n, a, s) => g.setAttribute(n, new THREE.Float32BufferAttribute(a, s)); at('position', P, 3); at('aA', A, 3); at('aB', B, 3); at('aD', D, 3); at('aK', K, 2); g.setIndex(I);
    const U = { uR: { value: new THREE.Vector2(1, 1) }, uW: { value: 1.6 }, uCut: { value: 1.01 }, uF: { value: new THREE.Vector3(1, 1, 1) }, uS: { value: -1 }, cU: { value: new THREE.Color(UP) }, cD: { value: new THREE.Color(DN) } };
    const threads = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
      vertexShader: `attribute vec3 aA; attribute vec3 aB; attribute vec3 aD; attribute vec2 aK; uniform vec2 uR; uniform float uW; uniform vec3 uF; uniform float uS; varying vec3 vD; varying float vY; varying float vK;
        void main(){ vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.), a = projectionMatrix * modelViewMatrix * vec4(aA, 1.), b = projectionMatrix * modelViewMatrix * vec4(aB, 1.);
          vec2 d = (b.xy / b.w - a.xy / a.w) * uR; d = length(d) < 1e-5 ? vec2(1., 0.) : normalize(d); float me = 1. - step(.5, abs(aK.y - uS)); float f = aK.x < .5 ? uF.x : aK.x < 1.5 ? uF.y : uF.z;
          float w = uW * (1. + aD.z * .9 + me * 1.6); p.xy += vec2(-d.y, d.x) * aD.x * w / uR * p.w; vD = aD; vY = position.y; vK = (uS < -.5 ? f * (1. + aD.z * 1.1) : mix(.16 * f, 3.2, me)); gl_Position = p; }`,
      fragmentShader: `uniform float uCut; uniform vec3 cU; uniform vec3 cD; varying vec3 vD; varying float vY; varying float vK;
        void main(){ if (vD.y > uCut) discard; float e = 1. - vD.x * vD.x; vec3 c = mix(cD, cU, smoothstep(-.05, .05, vY)); c = mix(vec3(1.), c, smoothstep(.0, .16, vD.y) * .55 + smoothstep(.02, .5, abs(vY)) * .45);
          float k = .34 * vK * e * (.5 + .7 * vD.y) + smoothstep(uCut - .05, uCut, vD.y) * .9 * vK * e * step(uCut, 1.); gl_FragColor = vec4(c * k, 1.); }` }));
    threads.frustumCulled = false; threads.renderOrder = 3; scene.add(threads);
    /* the ends: where NQ stood at the last bar */
    const tip = new THREE.BufferGeometry(), tp = new Float32Array(E.length * 3), tc = new Float32Array(E.length * 3), tm = new THREE.PointsMaterial({ size: phone ? 0.2 : 0.17, map: ctx.glowTexture(64, 0.3), vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    tip.setAttribute('position', new THREE.BufferAttribute(tp, 3)); tip.setAttribute('color', new THREE.BufferAttribute(tc, 3)); const tips = new THREE.Points(tip, tm); tips.frustumCulled = false; tips.renderOrder = 4; scene.add(tips);
    /* the disc of "unchanged": three rings of time and a faint pane, so above and below read at once */
    const disc = new THREE.Mesh(new THREE.CircleGeometry(R * 1.02, 128), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `varying vec2 vP; void main(){ float r = length(vP) / ${R.toFixed(1)}; float w = fwidth(r) * 1.1; float l = 0.; l += (1. - smoothstep(w, w * 2., abs(r - .2))) * .5; l += (1. - smoothstep(w, w * 2., abs(r - .62))) * .5; l += (1. - smoothstep(w, w * 2., abs(r - 1.))) * .7; float a = .10 * smoothstep(0., 1., r) + l * .55; gl_FragColor = vec4(mix(vec3(.02, .05, .08), vec3(.16, .25, .33), clamp(l, 0., 1.)), a * step(r, 1.02)); }` }));
    disc.rotation.x = -Math.PI / 2; disc.renderOrder = 1; scene.add(disc);
    const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(128, 0.12), color: new THREE.Color(0xdff4ff).multiplyScalar(1.2), transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending })); core.scale.setScalar(0.9); core.renderOrder = 5; scene.add(core);
    const mk = (b, i, c, p, small) => { const e = ctx.tag('<span class="mc-tag' + (small ? ' is-s' : '') + '"><b></b><i></i></span>', c, ''); e.querySelector('b').textContent = b; if (i) e.querySelector('i').textContent = i; else e.querySelector('i').remove(); return { el: e, key: true, hide: true, p, small }; };
    const mid = (k) => (fan[k] + 0.5) * SEC, tags = KEYS.map((k) => Object.assign(mk(NAME[k], counts[k] + ' times', '#C9D6DF', new THREE.Vector3(Math.cos(mid(k)) * R * 1.12, 0, Math.sin(mid(k)) * R * 1.12)), { k }));
    [['5 min', 0.2], ['1 hour', 0.62], ['4 PM', 1]].forEach(([t, q]) => { tags.push(mk(t, '', '#C9D6DF', new THREE.Vector3(Math.cos(SEC) * R * q, 0, Math.sin(SEC) * R * q), true)); });
    tags.push(mk('NQ +3%', '', CUP, new THREE.Vector3(0, 3 * YS, 0), true), mk('NQ −3%', '', CDN, new THREE.Vector3(0, -3 * YS, 0), true));
    const axis = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 6 * YS, 6), new THREE.MeshBasicMaterial({ color: 0x2a4658, transparent: true, opacity: 0.8 })); axis.renderOrder = 2; scene.add(axis);
    const steps = 60, cutOf = (i) => (i >= steps ? 1.01 : 0.02 + 0.98 * i / steps), mins = (i) => { const q = cutOf(i); if (q >= 1) return '4 PM'; const m = q <= 0.2 ? q / 0.2 * 5 : q <= 0.62 ? 5 + 55 * Math.pow((q - 0.2) / 0.42, 1.25) : null; return m == null ? 'after 1 h' : Math.max(1, Math.round(m)) + ' min'; };
    const seen = (() => { try { return matchMedia('(prefers-reduced-motion: reduce)').matches || !!(window.OlyOnce && !OlyOnce.first('hub-release')); } catch (x) { return false; } })();
    let hand = false, cut = 1.01, want = 1.01, sel = -1; const F = [1, 1, 1];
    ctx.scrub({ label: 'Walk: time since the news', walk: true, n: steps + 1, value: steps, fmt: mins, on: (i) => { hand = true; want = cutOf(i); if (ctx.still) { cut = want; if (ctx.redraw) ctx.redraw(); } } });
    const kEl = DOC.querySelector('.hub-scrub-k'); if (kEl) kEl.textContent = 'Time since the news';
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'), sg = DOC.getElementById('rlSeg'); if (one && sl) { one.after(sl); if (sg) sl.after(sg); }
    S0.subs.push(() => { sel = -1; if (ctx.redraw) ctx.redraw(); });
    /* where a thread stands at this moment of the slider */
    const head = (e) => { const c = Math.min(1, cut) * R; let j = 1; while (j < e.pt.length && e.pt[j][0] <= c + 1e-6) j++; if (j >= e.pt.length) return e.w[e.w.length - 1]; const a = e.pt[j - 1], b = e.pt[j], f = (c - a[0]) / (b[0] - a[0] || 1); return new THREE.Vector3().lerpVectors(e.w[j - 1], e.w[j], H.clamp(f, 0, 1)); };
    const picks = () => E.flatMap((e, i) => (S0.k !== 'all' && S0.k !== e.k ? [] : [e.w.length - 1, Math.min(12, e.w.length - 1), 6].map((j) => ({ i, p: e.w[Math.min(j, e.w.length - 1)], kick: dname(e.d) + ' ' + H.md(e.d) + ', ' + e.d.slice(0, 4) + ', ' + TIME[e.k], title: LONG[e.k], color: (e.day ?? e.h1 ?? e.m5) >= 0 ? CUP : CDN,
      rows: [['The report', said(e.k, e.c) || 'no 12-month figure (October 2025 was never published)'], ['First 5 minutes', p2(e.m5)], ['First hour', p2(e.h1)], ['To 4 PM', p2(e.day)]], note: e.k === 'jobs' && e.c.jobs != null ? 'Jobs that month: ' + (e.c.jobs >= 0 ? '+' : '−') + H.int(Math.abs(e.c.jobs)) + ' thousand, as revised since.' : '' }))));
    const cu = new THREE.Color(UP), cd = new THREE.Color(DN);
    return {
      scene, camera, target: new THREE.Vector3(0, 0.1, 0), tags, picks, passes: [new Grade({ exposure: 1.25, vignette: 0.28 })], frame: { w: R * (phone ? 1.03 : 1.12), h: 3.9 },
      onPick: (it) => { sel = it ? it.i : -1; },
      resize(w, h, dpr) { U.uR.value.set(w, h); U.uW.value = phone ? 1.5 : 1.7; },
      update(t, dt) {
        if (!hand && !ctx.still && !seen) { const k = H.clamp((t - 0.4) / 3.4, 0, 1); cut = k >= 1 ? 1.01 : 0.01 + (1 - Math.pow(1 - k, 2.2)); } else cut += (want - cut) * (dt ? 1 - Math.exp(-dt * 12) : 1);
        U.uCut.value = cut; U.uS.value = sel;
        KEYS.forEach((k, i) => { const w = S0.k === 'all' || S0.k === k ? 1 : 0.1; F[i] += (w - F[i]) * (dt ? 1 - Math.exp(-dt * 8) : 1); }); U.uF.value.set(F[0], F[1], F[2]);
        E.forEach((e, i) => { const h = head(e), f = F[fan[e.k]] * (sel < 0 ? (e.new ? 1.5 : 0.62) : sel === i ? 2 : 0.1), c = h.y >= 0 ? cu : cd; tp[i * 3] = h.x; tp[i * 3 + 1] = h.y; tp[i * 3 + 2] = h.z; tc[i * 3] = c.r * f; tc[i * 3 + 1] = c.g * f; tc[i * 3 + 2] = c.b * f; });
        tip.attributes.position.needsUpdate = true; tip.attributes.color.needsUpdate = true;
        for (const q of tags) q.hide = t < 0.8 || (q.k && S0.k !== 'all' && S0.k !== q.k);
      },
    };
  },
};
boot(hub);
