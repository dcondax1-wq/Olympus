/* Auctions (wave 12-26, d-cot). Treasury sales as an organ of steel pipes: seven towers, the 2-year note to the 30-year bond, six pipes each
 * = the last six sales up to the chosen month, oldest left. A pipe's full height is every dollar bid, its dark foot is what was sold, and the
 * mouth between them glows by demand against the same maturity's own last 8 sales: ice = strong, coral = soft, dim = usual.
 * Data: nq/hubs/auctions.json (US Treasury + NQ futures; tools/hubs/auctions_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop } from './film.js?v=1';

const DOC = document, SVGNS = ['http', '://www.w3.org/2000/svg'].join(''), NP = 6, HS = innerWidth < 900 ? 9.4 : 7.4, RAD = 13;
const C = { strong: 0x6fe8ff, soft: 0xff6a5c, usual: 0x9fb0bd }, CSS = { strong: '#7CE9FF', soft: '#FF9A8F', usual: '#C5D0D8' };
const WORD = { strong: 'Strong demand', soft: 'Soft demand', usual: 'Usual demand' };
const kind = (t) => (t === '20-Year' || t === '30-Year' ? 'bond' : 'note'), yr = (t) => parseInt(t, 10);
const p2 = (v, d = 2) => (Math.abs(v) < 0.005 ? '' : v >= 0 ? '+' : '−') + Math.abs(v).toFixed(d) + '%';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const table = (head, rows) => { const t = el('table', 'dc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr', r.hot ? 'is-hot' : ''); r.c.forEach((x) => { const td = el('td'); if (Array.isArray(x)) { td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };

/** the 1 PM chart: three average NQ paths, % from 1:00 PM */
function pathChart(box, P) {
  const W = 360, Hh = 210, L = 50, R = 4, T = 14, B = 26, all = [...P.strong, ...P.soft, ...P.none], m = Math.max(0.04, ...all.map(Math.abs)) * 1.45, n = P.t.length;
  const x = (i) => L + i / (n - 1) * (W - L - R), y = (v) => T + (m - v) / (2 * m) * (Hh - T - B), s = DOC.createElementNS(SVGNS, 'svg');
  const add = (t, a, txt) => { const e = DOC.createElementNS(SVGNS, t); for (const k in a) e.setAttribute(k, String(a[k])); if (txt != null) e.textContent = txt; s.append(e); return e; };
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'au-c'); s.setAttribute('role', 'img');
  s.setAttribute('aria-label', 'Average NQ path from 12:30 to 4 PM: strong sale days end ' + p2(P.strong[n - 1]) + ', soft sale days ' + p2(P.soft[n - 1]) + ', days without a sale ' + p2(P.none[n - 1]) + ' from the 1 PM price');
  const st = m > 0.09 ? 0.1 : 0.05; for (const v of [-st, 0, st]) { add('line', { class: 'ax', x1: L, x2: W - R, y1: y(v), y2: y(v) }); add('text', { x: 0, y: y(v) + 4 }, v ? p2(v) : '0'); }
  const o = P.t.indexOf('13:00'); add('line', { class: 'one', x1: x(o), x2: x(o), y1: T - 6, y2: Hh - B }); add('text', { x: x(o), y: Hh - 6, 'text-anchor': 'middle' }, '1 PM');
  for (const [i, a, w] of [[P.t.indexOf('14:00'), 'middle', '2 PM'], [P.t.indexOf('15:00'), 'middle', '3 PM'], [n - 1, 'end', '4 PM']]) add('text', { x: x(i), y: Hh - 6, 'text-anchor': a }, w);
  for (const k of ['none', 'soft', 'strong']) add('path', { class: k, d: P[k].map((v, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1)).join('') });
  add('text', { class: 'strong', x: W - R, y: y(Math.max(...P.strong.slice(-14))) - 8, 'text-anchor': 'end' }, 'Strong sale'); add('text', { class: 'soft', x: W - R, y: y(Math.min(...P.soft.slice(-14))) + 18, 'text-anchor': 'end' }, 'Soft sale');
  add('text', { x: W - R, y: y(Math.min(...P.none.slice(-14))) + 18, 'text-anchor': 'end' }, 'No sale'); box.append(s);
}

/** minute by minute around 1 PM: how far NQ usually moves, sale days as bars, other days as a step line */
function minuteChart(box, M) {
  const a = M.t.indexOf('12:55'), z = M.t.indexOf('1:11'), T = M.t.slice(a, z), S = M.sale.slice(a, z), N = M.none.slice(a, z), n = T.length;
  const W = 360, Hh = 150, L = 4, R = 4, Tp = 30, B = 24, m = Math.max(...S, ...N) * 1.02, bw = (W - L - R) / n, y = (v) => Tp + (1 - v / m) * (Hh - Tp - B), s = DOC.createElementNS(SVGNS, 'svg');
  const add = (t, at, txt) => { const e = DOC.createElementNS(SVGNS, t); for (const k in at) e.setAttribute(k, String(at[k])); if (txt != null) e.textContent = txt; s.append(e); };
  let k = 0; for (let i = 0; i < n; i++) if (S[i] - N[i] > S[k] - N[k]) k = i;
  s.setAttribute('viewBox', '0 0 ' + W + ' ' + Hh); s.setAttribute('class', 'au-c'); s.setAttribute('role', 'img');
  s.setAttribute('aria-label', 'NQ move by the minute from 12:55 to 1:10 PM. The minute from ' + T[k] + ' stands out: ' + S[k].toFixed(3) + '% on sale days against ' + N[k].toFixed(3) + '% on other days');
  for (let i = 0; i < n; i++) add('rect', { class: i === k ? 'mb is-k' : 'mb', x: (L + i * bw + 1.5).toFixed(1), width: (bw - 3).toFixed(1), y: y(S[i]).toFixed(1), height: (Hh - B - y(S[i])).toFixed(1), rx: 2 });
  add('path', { class: 'none', d: N.map((v, i) => (i ? 'L' : 'M') + (L + i * bw).toFixed(1) + ' ' + y(v).toFixed(1) + 'H' + (L + (i + 1) * bw).toFixed(1)).join('') });
  for (const q of ['12:55', '1:00', '1:05', '1:10']) { const i = T.indexOf(q); if (i >= 0) add('text', { x: L + (i + 0.5) * bw, y: Hh - 6, 'text-anchor': i ? 'middle' : 'start' }, q); }
  add('text', { class: 'k', x: L + (k + 0.5) * bw, y: y(S[k]) - 8, 'text-anchor': 'middle' }, T[k]); box.append(s);
  let o = 1; M.sale.forEach((v, i) => { if (M.t[i] !== T[k]) o = Math.max(o, v / M.none[i]); });
  return { t: T[k], x: S[k] / N[k], o };
}
/** the next sale from the Treasury's own list, in the reader's words; null when none is announced */
export function nextSale(next, now = new Date()) {
  const f = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }), g = new Intl.DateTimeFormat('en-GB', { timeZone: 'America/New_York', hour: '2-digit', minute: '2-digit' });
  const day = f.format(now), hm = g.format(now), at24 = (s) => { const m = /(\d+):(\d\d) ?(AM|PM)/.exec(s || ''); return m ? String(+m[1] % 12 + (m[3] === 'PM' ? 12 : 0)).padStart(2, '0') + ':' + m[2] : '13:00'; };
  const L = (next || []).filter((x) => at24(x.at) >= '13:00' && (x.d > day || (x.d === day && hm < '13:05'))); if (!L.length) return null;
  const d = L[0].d, same = L.filter((x) => x.d === d), gap = Math.round((Date.parse(d + 'T12:00Z') - Date.parse(day + 'T12:00Z')) / 86400000);
  const when = gap === 0 ? 'today' : gap === 1 ? 'tomorrow' : gap < 7 ? ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(d + 'T12:00Z').getUTCDay()] : H.md(d);
  return { when, names: same.map((x) => x.t.toLowerCase() + ' ' + kind(x.t)).join(' and '), at: same[0].at.replace(':00', '') };
}

const hub = {
  id: 'auctions', still: 9, clear: 0x000000,
  bloom: { strength: 0.42, radius: 0.5, threshold: 0.92 },
  orbit: { yaw: 0.0, pitch: 0.12, dist: 24, minPitch: 0.02, maxPitch: 1.0, drift: 0.07 },
  oneK: 'Next',
  one({ r }) { const n = nextSale(r.next); if (n) return 'The ' + n.names + ', ' + n.when + ' at ' + n.at + ' ET. NQ can jump at about 1:02; by 1:05 the news is in the price.'; hub.oneK = 'Latest'; if (window.HUB) window.HUB.oneK = 'Latest'; return r.headline; },
  async data() {
    const r = await json('../../nq/hubs/auctions.json').catch(() => { throw new Error('the auction results did not load. Check the signal and open this page again.'); }), S = (r.sales || []).map((a) => Object.fromEntries(r.cols.map((c, i) => [c, a[i]])));
    if (S.length < 60) throw new Error('the auction results are not on file yet');
    return { r, S };
  },
  text({ r, S }) {
    const last = S.filter((x) => x.w).slice(-1)[0], st = r.study, f = st.first, nw = (st.holds || []).find((q) => q.k === '2025-26' && q.strong.n && q.soft.n);
    put('span', 'sales to ' + H.md(r.asof) + ', ' + r.asof.slice(0, 4)); put('big', last.btc.toFixed(2)); put('bigK', 'bids per 1 sold, ' + H.md(last.d));
    put('cap', r.headline + ' One pipe is one sale. Its full height is every dollar bid, the dark foot is what was sold, so the bright part is money that went home empty. The mouth glows ice blue when demand was stronger than that maturity’s last 8 sales, coral when it was softer. Six sales a tower, the newest on the right.');
    put('find', 'The result lands about 1:02 PM. By 1:05 NQ was up after ' + f.strong.up + '% of strong sales and after ' + f.soft.up + '% of soft ones, against ' + f.none.up + '% on days with no sale.' + (nw ? ' It has faded: since 2025 it is ' + nw.strong.up + '% and ' + nw.soft.up + '%.' : '') + ' After 1:05 nothing dependable is left.');
    pathChart(DOC.getElementById('auPath'), st.path);
    const row = (nm, k) => { const q = st[k]; return { c: [nm, [q.strong.up + '%', p2(q.strong.avg)], [q.soft.up + '%', p2(q.soft.avg)], [q.none.up + '%', p2(q.none.avg)], q.p < 0.001 ? '<0.001' : q.p.toFixed(2)] }; };
    DOC.getElementById('auTab').append(table(['NQ up', 'Strong', 'Soft', 'No sale', 'Luck'], [{ ...row('1:00 to 1:05', 'first'), hot: true }, row('1:05 to 1:30', 'm25'), row('1:05 to 2:00', 'm55'), row('1:05 to 4:00', 'close')]));
    const hd = st.holds || []; if (hd.length) DOC.getElementById('auTab').append(table(['1:00 to 1:05 again', 'Strong', 'Soft'], hd.map((q) => ({ c: [q.k, [q.strong.up + '%', q.strong.n + ' days'], [q.soft.up + '%', q.soft.n + ' days']] }))));
    if (st.min) { const q = minuteChart(DOC.getElementById('auMin'), st.min); put('min', 'By the minute in 2026: the one starting ' + q.t + ' is ' + Math.round((q.x - 1) * 100) + '% bigger on sale days (bars, ' + st.min.n + ' days) than on days without one (line, ' + st.min.n0 + ' days). Other minutes differ by up to ' + Math.round((q.o - 1) * 100) + '% from chance alone, so take it as the likely minute, not as proof.'); }
    put('findN', st.from.slice(0, 4) + ' to ' + st.to.slice(0, 4) + ': ' + f.strong.n + ' strong days, ' + f.soft.n + ' soft days, ' + f.none.n + ' days with no 1 PM sale. Fed decision days are out. The small number is the average move. Luck = how often shuffled labels do as well. The first row was added after the chart was seen, but over all years it is far beyond luck. It is weakest in the newest years, so do not count on it. S&P 500 futures lean the same way on fewer days.');
    const N = r.next || [], nb = DOC.getElementById('auNext');
    if (N.length) nb.append(table(['', 'Size', 'Time ET'], N.map((x) => ({ c: [[H.md(x.d), x.t.toLowerCase() + ' ' + (kind(x.t))], H.int(x.size) + ' billion', x.at] })))); else nb.append(el('p', 'dc-p', 'None announced yet. The Treasury announces them about a week ahead.'));
    DOC.getElementById('auLast').append(table(['', 'Bids', 'Yield', 'Demand'], r.terms.map((t) => S.filter((x) => x.t === t).slice(-1)[0]).filter(Boolean).map((x) => ({ c: [[x.t, H.md(x.d)], [x.btc.toFixed(2), x.b8 ? 'usual ' + x.b8.toFixed(2) : ''], x.y.toFixed(2) + '%', [x.w ? x.w[0].toUpperCase() + x.w.slice(1) : '—', 'dealers kept ' + Math.round(x.deal) + '%', x.w === 'strong' ? 'up' : x.w === 'soft' ? 'dn' : '']] }))));
    put('means', 'On a sale day NQ usually moves between 1:00 and 1:05: up more often on strong demand, down more often on soft, though less reliably since 2025. It is small, about ' + f.soft.size.toFixed(2) + '% on a soft day against ' + f.none.size.toFixed(2) + '% normally, and it is over before the result can be read and acted on. The use is to know why NQ jumped at 1:02, not to chase it.');
    put('cannot', 'Traders judge a sale by the price just before it (the “tail”). No free source has that, so demand here is measured against the same maturity’s own recent sales. Dealers, funds and foreign buyers are the Treasury’s groups; it does not name anyone.');
    put('src', 'Source: ' + r.src + '. Sales closing at 1 PM ET only; no bills, inflation-linked or floating-rate notes.');
  },
  build(ctx, { r, S }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), T = r.terms, NT = T.length, phone = innerWidth < 900;
    backdrop(scene, 0x060b11, 0x010203);
    /* a hall light behind the front: it draws the tops of the pipes against the dark */
    const hall = new THREE.Mesh(new THREE.PlaneGeometry(44, 26), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec2 vUv; void main(){ vec2 p = (vUv - vec2(.5, .42)) * vec2(2.5, 2.6); float a = exp(-dot(p, p) * 1.5); gl_FragColor = vec4(vec3(.012,.036,.054) * a, a); }' }));
    hall.position.set(0, 4.2, -5); hall.renderOrder = -1; scene.add(hall);
    scene.environment = studio(ctx.renderer, { keyK: 13, rim: 0xbfe2ff, rimK: 12, fill: 0x6fa6d0, fillK: 3.2, room: 0x0a121a });
    const sun = new THREE.DirectionalLight(0xeaf4ff, 1.3); sun.position.set(-6, 9, 8); scene.add(sun);
    const by = T.map((t) => S.filter((x) => x.t === t)), top = Math.max(...S.map((x) => x.size * x.btc)), yOf = (bn) => bn / top * HS;
    const months = [...new Set(S.map((x) => x.d.slice(0, 7)))].sort().slice(8), M = months.length;
    /* the towers stand on a shallow arc that opens to you; inside a tower the pipes step in and out like a real front */
    const place = []; for (let a = 0; a < NT; a++) for (let q = 0; q < NP; q++) { const u = ((a - (NT - 1) / 2) * 1.0 + (q - (NP - 1) / 2) * 0.143) * (phone ? 0.118 : 0.135), z = 0.24 * (1 - Math.pow(Math.abs(q - (NP - 1) / 2) / 2.5, 2));
      place.push({ a, q, x: Math.sin(u) * (RAD - z), z: RAD - Math.cos(u) * (RAD - z) - 1.2, ry: -u, now: 0.001, foot: 0.001, g: 0 }); }
    const N = place.length, r0 = phone ? 0.106 : 0.121;
    const speak = new THREE.CylinderGeometry(r0, r0, 1, ctx.lite ? 12 : 20, 1, true); speak.translate(0, 0.5, 0);
    const foot = new THREE.CylinderGeometry(r0 * 1.02, r0 * 0.5, 1, ctx.lite ? 12 : 20, 1, true); foot.translate(0, 0.5, 0);
    const rim = new THREE.TorusGeometry(r0, r0 * 0.13, 5, 20); rim.rotateX(Math.PI / 2);
    const hole = new THREE.CircleGeometry(r0, 24); hole.rotateX(-Math.PI / 2);
    const mouth = new THREE.PlaneGeometry(r0 * 1.25, 0.42);
    const steel = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.9, roughness: 0.24 }), dark = new THREE.MeshStandardMaterial({ color: 0x4a5a68, metalness: 0.9, roughness: 0.36 }), ringM = new THREE.MeshStandardMaterial({ color: 0xe6eef4, metalness: 1, roughness: 0.14 });
    const black = new THREE.MeshBasicMaterial({ color: 0x010203 });
    const mouthM = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 vUv; varying vec3 vC; void main(){ vUv = uv; vC = instanceColor; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec2 vUv; varying vec3 vC; void main(){ vec2 p = vUv * 2. - 1.; float arch = 1. - smoothstep(.55, .75, abs(p.x)); float s = smoothstep(-1., -.72, p.y) * (1. - smoothstep(-.1, 1., p.y + abs(p.x) * .7)); float a = arch * s; gl_FragColor = vec4(vC * (.5 + 1.6 * smoothstep(.2, -.8, p.y)), a); }' });
    const inst = (g, m, col) => { const k = new THREE.InstancedMesh(g, m, N); k.frustumCulled = false; k.instanceMatrix.setUsage(THREE.DynamicDrawUsage); if (col) for (let i = 0; i < N; i++) k.setColorAt(i, new THREE.Color(1, 1, 1)); return k; };
    const parts = { speak: inst(speak, steel, true), foot: inst(foot, dark, true), rim: inst(rim, ringM), hole: inst(hole, black), mouth: inst(mouth, mouthM, true) };
    const organ = new THREE.Group(), twin = new THREE.Group(); scene.add(organ, twin); twin.scale.y = -1; twin.position.y = -0.02;
    for (const k in parts) { organ.add(parts[k]); if (k === 'hole') continue; const m0 = parts[k].material, g = new THREE.InstancedMesh(parts[k].geometry, k === 'mouth' ? m0 : new THREE.MeshLambertMaterial({ color: k === 'foot' ? 0x263a4a : 0x5f8ba6, emissive: 0x1a3346, emissiveIntensity: k === 'foot' ? 0.5 : 0.9 }), N);      /* the reflection shows at a fifth of the light: plain shading is enough */ g.instanceMatrix = parts[k].instanceMatrix; g.instanceColor = parts[k].instanceColor; g.frustumCulled = false; twin.add(g); }
    parts.mouth.renderOrder = 2;
    /* polished black floor: the organ mirrored and fading, a slow sheet of light from the strongest tower */
    const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 64), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: 'varying vec3 vW; void main(){ float r = length(vW.xz - vec2(0., 1.)); gl_FragColor = vec4(vec3(.0012,.0022,.0034), mix(mix(.80, .97, smoothstep(5., 10., r)), 0., smoothstep(10., 34., r))); }' }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -0.01; floor.renderOrder = 3; scene.add(floor); twin.traverse((o) => { o.renderOrder = 1; });

    let sel = -1; const goal = place.map(() => null), O = new THREE.Object3D(), col = new THREE.Color();
    const setMonth = (i) => { const m = months[i]; by.forEach((L, a) => { const up = L.filter((x) => x.d.slice(0, 7) <= m).slice(-NP); for (let q = 0; q < NP; q++) goal[a * NP + q] = up[q - (NP - up.length)] || null; }); };
    setMonth(M - 1);
    const paint = (t, dt) => {
      const e = dt ? 1 - Math.exp(-dt * 7) : 1;
      for (let i = 0; i < N; i++) { const p = place[i], s = goal[i], rise = H.ease((t - 0.25 - p.a * 0.11 - p.q * 0.03) / 0.9), h = s ? yOf(s.size * s.btc) : 0.001, f = s ? yOf(s.size) : 0.001;
        p.now += (h - p.now) * e; p.foot += (f - p.foot) * e; const hh = Math.max(0.002, p.now * rise), ff = Math.max(0.001, Math.min(hh * 0.98, p.foot * rise)), out = r0 * 1.03;
        const set = (k, y, sy) => { O.position.set(p.x, y, p.z); O.rotation.set(0, p.ry, 0); O.scale.set(1, sy, 1); O.updateMatrix(); parts[k].setMatrixAt(i, O.matrix); };
        set('foot', 0, ff); set('speak', ff, hh - ff); set('rim', hh, 1); set('hole', hh, 1);
        O.position.set(p.x + Math.sin(p.ry) * out, ff + 0.2, p.z + Math.cos(p.ry) * out); O.rotation.set(0, p.ry, 0); O.scale.set(1, s ? rise : 0.001, 1); O.updateMatrix(); parts.mouth.setMatrixAt(i, O.matrix);
        const on = sel < 0 ? 1 : sel === i ? 1.7 : 0.35, w = (s && s.w) || 'usual', k = w === 'usual' ? 0.28 : 1.5;
        parts.mouth.setColorAt(i, col.set(C[w]).multiplyScalar(k * on)); parts.speak.setColorAt(i, col.set(w === 'strong' ? 0xbfe6f5 : w === 'soft' ? 0xe0b4ae : 0xc3ccd4).multiplyScalar(sel < 0 ? 0.92 : on * 0.75)); parts.foot.setColorAt(i, col.setScalar(sel < 0 ? 1 : Math.min(1.4, on)));
      }
      for (const k in parts) { parts[k].instanceMatrix.needsUpdate = true; if (parts[k].instanceColor) parts[k].instanceColor.needsUpdate = true; }
    };
    const tags = T.map((t, a) => { const e = ctx.tag('<span class="dc-tag"><b>' + yr(t) + 'y</b><i></i></span>', CSS.usual, ''); return { el: e, i: e.querySelector('i'), key: true, hide: true, a, p: new THREE.Vector3() }; });
    const label = () => tags.forEach((g) => { const mid = place[g.a * NP + 2], s = goal[g.a * NP + NP - 1]; let h = 0; for (let q = 0; q < NP; q++) h = Math.max(h, place[g.a * NP + q].now); g.p.set(mid.x, h + (phone ? 1.45 : 0.8), mid.z);
      const x = s ? s.btc.toFixed(2) : '', c = CSS[(s && s.w) || 'usual']; if (g.x !== x + c) { g.x = x + c; g.i.textContent = x; g.el.style.setProperty('--tag-c', c); g.w = null; } });

    /* sound: off until he asks. A tapped pipe speaks: more bids for each one sold = a higher note */
    let snd = false, ac = null;
    const play = (s) => { if (!snd || !s) return; try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); const steps = [0, 2, 4, 7, 9], n = H.clamp(Math.round((s.btc - 2.1) / 0.8 * 15), 0, 15), f = 130.8 * Math.pow(2, Math.floor(n / 5) + steps[n % 5] / 12), t = ac.currentTime, g = ac.createGain();
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.16, t + 0.09); g.gain.setValueAtTime(0.16, t + 0.7); g.gain.exponentialRampToValueAtTime(0.0008, t + 1.9); g.connect(ac.destination);
      [[1, 1], [2, 0.42], [3, 0.2], [4, 0.09]].forEach(([k, v]) => { const o = ac.createOscillator(), q = ac.createGain(); o.frequency.value = f * k; q.gain.value = v; o.connect(q); q.connect(g); o.start(t); o.stop(t + 2); }); } catch (x) { /* no sound on this device */ } };
    const sb = el('button', 'au-snd', 'Sound off'); sb.type = 'button'; sb.setAttribute('aria-pressed', 'false'); sb.addEventListener('click', () => { snd = !snd; sb.textContent = snd ? 'Sound on' : 'Sound off'; sb.setAttribute('aria-pressed', String(snd)); if (snd) play(goal[N - 1]); });
    DOC.querySelector('.hub-sheet').append(sb);

    const picks = () => goal.flatMap((s, i) => { if (!s) return []; const p = place[i], it = { kick: H.md(s.d) + ', ' + s.d.slice(0, 4), title: s.t + ' ' + kind(s.t), color: CSS[s.w || 'usual'], i,
      rows: [['Sold', s.size + ' billion'], ['Bid', H.int(s.size * s.btc) + ' billion'], ['Bids per one sold', s.btc.toFixed(2) + (s.b8 ? ' (usual ' + s.b8.toFixed(2) + ')' : '')], ['Yield', s.y.toFixed(3) + '%'], ['Funds and foreign', Math.round(s.ind) + '%'], ['Left with dealers', Math.round(s.deal) + '%']].concat(s.nq ? [['NQ 1:00 to 1:05', p2(s.nq[0])], ['NQ 1:05 to 4:00', p2(s.nq[3])]] : []),
      note: (s.w ? WORD[s.w] + ' against the last 8 sales of this maturity.' : 'Too early in the file to compare.') + (s.fed ? ' A Fed decision came at 2 PM that day.' : '') }; const h = yOf(s.size * s.btc); return [0.2, 0.55, 0.9].map((f) => ({ ...it, p: new THREE.Vector3(p.x, h * f, p.z) })); });
    const mName = (m) => H.MON[+m.slice(5) - 1] + ' ' + m.slice(0, 4);
    ctx.scrub({ label: 'Month', walk: true, n: M, value: M - 1, fmt: (i) => mName(months[i]), on: (i) => { setMonth(i); if (ctx.redraw) ctx.redraw(); } });
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    return {
      scene, camera, target: new THREE.Vector3(0, HS * 0.46, 0), tags, picks, passes: [new Grade({ exposure: 1.5, vignette: 0.34 })], frame: { w: phone ? 5.6 : 6.6, h: HS * (phone ? 0.7 : 0.66) },
      onPick: (it) => { sel = it ? it.i : -1; if (it) play(goal[it.i]); },
      update(t, dt) { paint(t, dt); label(); for (const g of tags) g.hide = t < 1.7; },
      dispose() { if (ac) ac.close(); },
    };
  },
};
boot(hub);
