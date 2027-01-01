/* Stress (wave 12-26, d-tide). One sheet of dark glass, five fractures: credit, funding, volatility, equity valuation, safe assets, the five
 * parts of the US Treasury's own stress index (OFR). How far a crack reaches follows the word beside it (tidekit.js, crack): a chip while calm, modest
 * while normal, at the thin etched ring where a part enters its most strained quarter; past it the crack grows evenly with the reading, to the
 * edge on that part's worst week. Ice when not
 * strained, coral when strained.
 * The page opens on the worst day on file and heals to today; the slider breaks it again.
 * Data: nq/hubs/stress.json (OFR, Federal Reserve, New York Fed, NQ futures; tools/hubs/stress_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=13';
import { studio, Grade, backdrop, mirror } from './film.js?v=1';
import { table, line, bars, years, sign, box, el, RING, word, crack } from './tidekit.js?v=1';

const PW = 2.5, PH = 3.35, REACH = 2.35, THICK = 0.075, ICE = '#C9DDFF', HOT = '#FF9A8F', MIDC = '#D8E0EA';
const AT = { credit: [-1.05, 1.95], funding: [1.25, 1.35], vol: [0.05, -0.1], equity: [-1.3, -1.75], safe: [1.2, -2.05] };
const NAME = { credit: 'Credit', funding: 'Funding', vol: 'Volatility', equity: 'Stock prices', safe: 'Safe assets' };
const WHAT = { credit: 'How much more companies pay to borrow than the government.', funding: 'How easily banks and dealers borrow from each other.', vol: 'How big a move traders pay to insure against, VIX included.', equity: 'How far stock values have fallen against earnings.', safe: 'How hard people run into Treasuries and the dollar.' };
const num = (v) => (v < 0 ? '−' : '') + Math.abs(v).toFixed(2);
const day = (d) => H.md(d) + ', ' + d.slice(0, 4);

/** the broken glass: points in rings round each impact, each point's own cell (a polygon), cut to the sheet */
function shards(keys, rnd) {
  const S = [];
  keys.forEach((k, o) => { const [cx, cy] = AT[k], n = 11, a0 = rnd() * 6.28, spin = Array.from({ length: n }, () => (rnd() - 0.5) * 0.3);
    for (let r = 0.075, q = 0; r < 4.4; r *= 1.52, q++) for (let i = 0; i < n; i++) { const a = a0 + i / n * 6.283 + spin[i] + (rnd() - 0.5) * 0.07, R = r * (1 + (rnd() - 0.5) * 0.22), x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R;
      if (Math.abs(x) > PW || Math.abs(y) > PH) continue; let own = true; for (const j of keys) if (j !== k && Math.hypot(x - AT[j][0], y - AT[j][1]) < R) { own = false; break; }
      if (own) S.push({ x, y, o, r: R }); } });
  return S.map((s, i) => { let P = [[-PW, -PH], [PW, -PH], [PW, PH], [-PW, PH]];
    for (let j = 0; j < S.length && P.length > 2; j++) { if (j === i) continue; const t = S[j], nx = t.x - s.x, ny = t.y - s.y, m = (t.x * t.x + t.y * t.y - s.x * s.x - s.y * s.y) / 2, Q = [], f = (p) => p[0] * nx + p[1] * ny - m;
      for (let a = 0; a < P.length; a++) { const p = P[a], q = P[(a + 1) % P.length], fp = f(p), fq = f(q); if (fp <= 0) Q.push(p); if (fp * fq < 0) { const k = fp / (fp - fq); Q.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]); } } P = Q; }
    return { ...s, P }; }).filter((s) => s.P.length > 2);
}

const hub = {
  id: 'stress', still: 9, clear: 0x000000,
  bloom: { strength: 0.42, radius: 0.5, threshold: 0.92 },
  orbit: { yaw: -0.3, pitch: 0.06, dist: 14, minPitch: -0.05, maxPitch: 0.8, drift: 0.14 },
  oneK: 'Now',
  one({ r }) { const f = r.study.rough, k = r.now.rank < 40 ? 0 : r.now.rank < 60 ? 1 : 2; return r.headline.replace('.', '') + '. At this level NQ usually travels about ' + f[k].range.toFixed(1) + '% from high to low in a day, against ' + f[2].range.toFixed(1) + '% when money is strained.'; },
  async data() {
    const r = await json('../../nq/hubs/stress.json').catch(() => { throw new Error('the stress index did not load. Check the signal and open this page again.'); });
    if (!r.weeks || r.weeks.length < 500) throw new Error('the stress index is not on file yet');
    const sorted = [1, 2, 3, 4, 5, 6].map((c) => r.weeks.map((w) => w[c]).sort((a, b) => a - b));
    const rank = (c, v) => { const a = sorted[c]; let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] < v) lo = m + 1; else hi = m; } return Math.round(100 * lo / a.length); };
    return { r, rank };
  },
  text({ r }) {
    const n = r.now, st = r.study, f = st.rough, g = r.gz, G = g[g.length - 1], gMax = g.reduce((a, b) => (b[1] > a[1] ? b : a)), gS = g.map((x) => x[1]).sort((a, b) => a - b), gr = Math.round(100 * gS.filter((x) => x < G[1]).length / gS.length);
    put('span', 'to ' + day(r.asof)); put('big', Math.round(n.rank) + '%');
    put('cap', 'One sheet of glass, five impacts, one for each part of the money system. A calm part is a small chip, a normal one a modest crack, and past the thin ring a part is strained and glows coral.');
    const nb = box('stNow'); r.parts.forEach((k, i) => { const q = n.ranks[i], w = el('div', 'st-r'), s = el('span'), m = el('i', q >= 75 ? 'is-hot' : ''); m.style.left = H.clamp(q, 1, 99) + '%'; s.append(m); w.append(el('div', '', NAME[k]), s, el('b', '', word(q))); w.setAttribute('role', 'img'); w.setAttribute('aria-label', NAME[k] + ': higher than ' + q + '% of days since 2000, ' + word(q)); nb.append(w); });
    const top = r.parts.map((k, i) => [k, n.ranks[i]]).sort((a, b) => b[1] - a[1])[0], ch = r.parts.map((k, i) => [k, n.wk[i + 1]]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
    put('nowN', 'Left = the calmest day since 2000, right = the most strained. Calm = under 40% of days were calmer, strained = 75% or more. The crack in the picture follows the same share, slowly at first (a tenth of the ring plus the rest times share ÷ 75 to the power 1.7), and touches the thin ring at 75%. Past it the crack grows evenly with the reading, to the edge on that part’s worst week. Highest now: ' + NAME[top[0]].toLowerCase() + ', above ' + top[1] + '% of days. In the last week the index went from ' + num(n.v[0] - n.wk[0]) + ' to ' + num(n.v[0]) + ' (0 is normal), mostly ' + NAME[ch[0]].toLowerCase() + '.');
    put('means', 'It tells you how rough NQ will be, not which way it goes. In the five days after strained readings NQ travelled ' + f[2].range.toFixed(1) + '% a day from high to low, after calm ones ' + f[0].range.toFixed(1) + '%. At NQ ' + H.int(st.last[1]) + ' (' + H.md(st.last[0]) + ') that is about ' + H.int(f[2].range / 100 * st.last[1]) + ' points against ' + H.int(f[0].range / 100 * st.last[1]) + ' points. But NQ’s own last five days already tell you that, and better: read this as the reason behind a rough week, not as an early warning.');
    bars(box('stRough'), f.map((x) => [x.k, x.range, x.range.toFixed(2) + '%']), 'NQ average daily range by stress level: ' + f.map((x) => x.k + ' ' + x.range + '%').join(', '));
    put('roughN', 'NQ high to low, average day over the next five. Calm = lower than 60% of days since 2000 (' + f[0].n + ' days), strained = higher than 60% (' + f[2].n + ' days in ' + f[2].spells + ' spells). All ' + st.n + ' days: ' + st.all.toFixed(2) + '%. On ' + st.quarters + ' separate quarters luck does as well ' + Math.round(100 * st.apart) + '% of the time, so it is likely real but not certain; it held in both halves of the file. Much of this is the VIX, which sits inside the index; without the volatility part the link drops from ' + st.link.toFixed(2) + ' to ' + st.novol.toFixed(2) + ' but stays. NQ’s own last five days say more (' + st.own.toFixed(2) + '); once you know those, stress adds ' + (st.extra < 0.1 ? 'next to nothing' : 'a little') + ' (' + sign(st.extra, 2) + ').');
    const L = { low: 'Very calm', high: 'Very strained', jump: 'Jumping' }, bestP = Math.min(...st.looks.map((q) => q.p));
    put('find', 'No. Six looks, and none beats luck (the closest is ' + bestP.toFixed(2) + '). NQ was up more often than usual after stress jumped, but not by more than chance alone gives.');
    box('stTab').append(table(['NQ up after', '5 days', '21 days', 'Spells'], Object.keys(L).map((k) => { const q = st.looks.filter((x) => x.k === k); return { c: [[L[k], q[0].on.n + ' days'], [q[0].on.up + '%', sign(q[0].on.avg, 1, '%')], [q[1].on.up + '%', sign(q[1].on.avg, 1, '%')], String(q[0].on.spells)] }; }).concat([{ hot: true, c: [['Any day', st.looks[0].all.n + ' days'], [st.looks[0].all.up + '%', sign(st.looks[0].all.avg, 1, '%')], [st.looks[1].all.up + '%', sign(st.looks[1].all.avg, 1, '%')], ''] }])));
    put('findN', 'Very calm = lowest fifth of all days since 2000 known by then, very strained = highest fifth, jumping = a five-day rise in the top tenth. Two spells is one or two stories, not a pattern.');
    put('gz', 'Big companies pay ' + G[1].toFixed(2) + ' points more than the government to borrow (' + H.MON[+G[0].slice(5) - 1] + ' ' + G[0].slice(0, 4) + '). That is higher than in ' + gr + '% of months since 2000. In ' + H.MON[+gMax[0].slice(5) - 1] + ' ' + gMax[0].slice(0, 4) + ' it was ' + gMax[1].toFixed(2) + '.');
    line(box('stGz'), { v: g.map((x) => x[1]), name: 'Extra cost of company debt, points', last: G[1].toFixed(2), marks: years(g.map((x) => x[0]), 5), h: 140, label: 'Company credit spread since 2000, now ' + G[1].toFixed(2) + ' points, highest ' + gMax[1].toFixed(2) });
    const F = r.fund;
    if (F) { const l = F.bp[F.bp.length - 1], mx = Math.max(...F.bp), mi = F.bp.indexOf(mx);
      put('fund', 'Borrowing cash overnight against Treasuries costs ' + (l === 0 ? 'the same as' : Math.abs(l) + ' hundredths of a point ' + (l > 0 ? 'more than' : 'less than')) + ' the Fed’s own rate. ' + (F.end ? 'At month ends it jumped in ' + F.end.up + ' of the last ' + F.end.n + ' months, typically by ' + F.end.med + '. A jump on those dates is calendar, not panic.' : ''));
      const m = []; F.d.forEach((d, i) => { if (i && d.slice(0, 7) !== F.d[i - 1].slice(0, 7) && [1, 4, 7, 10].includes(+d.slice(5, 7))) m.push([i, H.MON[+d.slice(5, 7) - 1]]); });
      line(box('stFund'), { v: F.bp, name: 'SOFR less fed funds, hundredths of a point', last: sign(l), marks: m, zero: 0, h: 140, label: 'SOFR less fed funds over the last year, now ' + l + ', highest ' + mx + ' on ' + day(F.d[mi]) }); } else put('fund', 'The New York Fed rates did not load on the last run.');
    put('cannot', 'The index comes out two business days late, so it never warns you of today. The daily high-yield spread you see quoted belongs to a paid index, so company credit here is the Fed’s own monthly figure. NQ prices on file start in October 2021: no 2008 and no 2020 in the odds.');
    put('src', 'Source: ' + r.src + '.');
  },
  build(ctx, { r, rank }) {
    const scene = new THREE.Scene(), phone = innerWidth < 900, camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), W = r.weeks, n = W.length, keys = r.parts, rnd = H.rng(1226);
    backdrop(scene, 0x080b10, 0x010203);
    scene.environment = studio(ctx.renderer, { keyK: 3, rim: 0xc9ddff, rimK: 11, fill: 0x7a94c0, fillK: 2.4, room: 0x040609 });
    const sun = new THREE.DirectionalLight(0xdfeaff, 0.16); sun.position.set(-5, 6, 9); scene.add(sun);
    /* a part's place in its own history -> how far its cracks reach (0 = whole, 1 = to the edge) : tidekit.js */
    const p75 = keys.map((_k, i) => { const a = W.map((w) => w[i + 2]).sort((x, y) => x - y); return [a[Math.floor(a.length * 0.75)], a[a.length - 1]]; });
    const rk = (j) => (j === n - 1 ? r.now.ranks : keys.map((_k, i) => rank(i + 1, W[j][i + 2])));
    const lv = (j) => rk(j).map((q, i) => crack(q, W[j][i + 2], ...p75[i]));
    const U = { uL: { value: [0, 0, 0, 0, 0] }, uC: { value: keys.map(() => new THREE.Color()) }, uSel: { value: -1 } };
    /* the shards: front face and side walls; the shader opens each one when its fracture reaches it */
    const P = [], N = [], C = [], A = [], X = [], wall = [], ix = [], S = shards(keys, rnd);
    const push = (x, y, z, nx, ny, nz, s, e) => { P.push(x, y, z); N.push(nx, ny, nz); C.push(s.x, s.y, s.r / REACH, s.o); A.push(s.t[0], s.t[1], s.t[2]); wall.push(e); return P.length / 3 - 1; };
    for (const s of S) { const a = rnd() * 6.283, k = 0.06 + rnd() * 0.16; s.t = [Math.cos(a) * k, Math.sin(a) * k, rnd()]; const c = push(s.x, s.y, 0, 0, 0, 1, s, 0), m = s.P.length, f = s.P.map((p) => push(p[0], p[1], 0, 0, 0, 1, s, 0));
      for (let i = 0; i < m; i++) ix.push(c, f[i], f[(i + 1) % m]);
      for (let i = 0; i < m; i++) { const p = s.P[i], q = s.P[(i + 1) % m], nx = q[1] - p[1], ny = p[0] - q[0], l = Math.hypot(nx, ny) || 1, b = [push(p[0], p[1], 0, nx / l, ny / l, 0, s, 1), push(q[0], q[1], 0, nx / l, ny / l, 0, s, 1), push(p[0], p[1], -THICK, nx / l, ny / l, 0, s, 1), push(q[0], q[1], -THICK, nx / l, ny / l, 0, s, 1)]; ix.push(b[0], b[2], b[1], b[1], b[2], b[3]); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('aC', new THREE.Float32BufferAttribute(C, 4)); g.setAttribute('aT', new THREE.Float32BufferAttribute(A, 3)); g.setAttribute('aW', new THREE.Float32BufferAttribute(wall, 1)); g.setIndex(ix);
    const glass = new THREE.MeshStandardMaterial({ color: 0x465062, metalness: 0.95, roughness: 0.11, side: THREE.DoubleSide });
    glass.onBeforeCompile = (s) => { Object.assign(s.uniforms, U);
      s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
        attribute vec4 aC; attribute vec3 aT; attribute float aW; uniform float uL[5]; uniform vec3 uC[5]; varying vec3 vG; varying float vOp;
        float opn(){ int o = int(aC.w + .5); return smoothstep(0., .16 * clamp(uL[o] * 3.4, .3, 1.), uL[o] - aC.z + .015); }
        vec3 trn(vec3 v, float k){ vec2 a = aT.xy * k; v.yz = mat2(cos(a.x), sin(a.x), -sin(a.x), cos(a.x)) * v.yz; v.xz = mat2(cos(a.y), -sin(a.y), sin(a.y), cos(a.y)) * v.xz; return v; }`)
        .replace('#include <beginnormal_vertex>', 'float op = opn(); vec3 objectNormal = trn(normalize(normal + (1. - aW) * vec3(position.x * .115, position.y * .09, 0.)), op);')
        .replace('#include <begin_vertex>', `int oi = int(aC.w + .5); vec3 rel = vec3(position.xy - aC.xy, position.z); float near = 1. - aC.z / max(uL[oi], .05); rel.z *= smoothstep(0., .1, op); rel.xy *= 1. - op * (.035 + .05 * clamp(near, 0., 1.));
          vec3 transformed = vec3(aC.xy, 0.) + trn(rel, op * (.55 + .7 * clamp(near, 0., 1.))); transformed.z += op * (aT.z - .35) * .16 * (.4 + clamp(near, 0., 1.)); vG = uC[oi] * aW * op; vOp = op;`);
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vG; varying float vOp;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vG * .55;'); };
    const pane = new THREE.Group(); scene.add(pane); const sheet = new THREE.Mesh(g, glass); sheet.frustumCulled = false; pane.add(sheet);
    /* the light behind the sheet: only a gap lets it through */
    const back = new THREE.Mesh(new THREE.PlaneGeometry(PW * 2, PH * 2), new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uL: U.uL, uC: U.uC, uO: { value: keys.map((k) => new THREE.Vector2(...AT[k])) } }, vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `varying vec2 vP; uniform float uL[5]; uniform vec3 uC[5]; uniform vec2 uO[5]; void main(){ vec3 c = vec3(0.); float best = 1e9; for (int i = 0; i < 5; i++) { float d = distance(vP, uO[i]); if (d < best) { best = d; float R = uL[i] * ${REACH.toFixed(2)}; c = uC[i] * (.35 + 1.9 * exp(-d * d / (R * R * .35 + .01))) * smoothstep(R * 1.35 + .1, R * .6, d); } } gl_FragColor = vec4(c, 1.); }` }));
    back.position.z = -0.13; pane.add(back);
    /* two steel feet, and the etched rings where strained begins */
    const steel = new THREE.MeshStandardMaterial({ color: 0x3a424e, metalness: 1, roughness: 0.34 }); for (const x of [-1.6, 1.6]) { const f = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.2, 0.34), steel); f.position.set(x, -PH + 0.05, -0.05); pane.add(f); }
    const ringM = new THREE.MeshBasicMaterial({ color: 0xb9c8de, transparent: true, opacity: 0.10, depthWrite: false }), rings = keys.map((k) => { const R = RING * REACH, seg = 160, p = [], id = [];
      for (let j = 0; j <= seg; j++) { const a = j / seg * 6.2832, c = Math.cos(a), s = Math.sin(a); p.push(AT[k][0] + c * (R - 0.009), AT[k][1] + s * (R - 0.009), 0.13, AT[k][0] + c * (R + 0.009), AT[k][1] + s * (R + 0.009), 0.13); if (j < seg) { const x = AT[k][0] + c * R, y = AT[k][1] + s * R; if (Math.abs(x) < PW && Math.abs(y) < PH) id.push(j * 2, j * 2 + 1, j * 2 + 2, j * 2 + 1, j * 2 + 3, j * 2 + 2); } }
      const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); q.setIndex(id); const m = new THREE.Mesh(q, ringM); m.userData.noMirror = true; m.renderOrder = 4; pane.add(m); return R; });
    const M = mirror(scene, pane, { y: -PH - 0.12, r: 40, fade: 12, keep: 0.82, color: 0x05080d, lift: 0.18 });

    let goal = n - 1, sel = -1, healed = ctx.still, warm = ctx.still ? 0 : 1; const worst = W.reduce((a, w, i) => (w[1] > W[a][1] ? i : a), 0), cur = lv(ctx.still ? n - 1 : worst);
    const cold = new THREE.Color(0.42, 0.66, 1.0), hot = new THREE.Color(1.0, 0.23, 0.14), q = new THREE.Color(); let G = lv(goal), K = rk(goal);
    const tags = keys.map((k, i) => ({ el: ctx.tag('<span class="dc-tag"><b>' + NAME[k] + '</b><i></i></span>', ICE), i, p: new THREE.Vector3(AT[k][0], AT[k][1] + RING * REACH + 0.16, 0.2) })); tags.forEach((t) => { t.t = t.el.querySelector('i'); });
    const say = (R) => tags.forEach((t) => { const w = word(R[t.i]); if (t.s !== w) { t.s = w; t.t.textContent = w; t.el.style.setProperty('--tag-c', w === 'strained' ? HOT : w === 'calm' ? ICE : MIDC); t.w = null; } });
    const set = (i) => { goal = i; G = lv(i); K = rk(i); say(K); };
    set(n - 1);
    ctx.scrub({ label: 'Go back to a week', walk: true, n, value: n - 1, fmt: (i) => H.md(W[i][0]).split(' ')[0] + ' ' + W[i][0].slice(0, 4), on: (i) => { healed = true; set(i); put('big', (i === n - 1 ? Math.round(r.now.rank) : Math.min(99, rank(0, W[i][1]))) + '%'); put('bigK', i === n - 1 ? 'of days were calmer' : 'were calmer than ' + H.md(W[i][0]).split(' ')[0] + ' ' + W[i][0].slice(0, 4)); if (ctx.still) for (let j = 0; j < 5; j++) cur[j] = G[j]; if (ctx.redraw) ctx.redraw(); } });
    const one = document.querySelector('.hub-card > .hub-one'), sl = document.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    const worstOf = keys.map((_k, i) => W.reduce((a, w) => (w[i + 2] > a[i + 2] ? w : a)));
    const picks = () => keys.map((k, i) => { const w = W[goal]; return { kick: 'Week of ' + day(w[0]), title: NAME[k], color: K[i] >= 75 ? HOT : ICE, i, p: new THREE.Vector3(AT[k][0], AT[k][1], 0.12),
      rows: [['Now', word(K[i])], ['Higher than', K[i] + '% of weeks since 2000'], ['Reading', num(w[i + 2] / 100) + ' (normal is 0)'], ['Worst', num(worstOf[i][i + 2] / 100) + ' on ' + day(worstOf[i][0])]], note: WHAT[k] }; });
    return {
      scene, camera, target: new THREE.Vector3(0, -0.05, 0), tags, picks, passes: [new Grade({ exposure: phone ? 1.95 : 1.6, vignette: 0.32 })], frame: phone ? { w: 2.75, h: 3.75 } : { w: 3.4, h: 3.9 },
      onPick: (it) => { sel = it ? it.i : -1; },
      update(t, dt) {
        if (!healed && t > 0.9) healed = true;                       // the worst week on file first, then it heals to today
        const e = dt ? 1 - Math.exp(-dt * (t < 4 ? 1.9 : 7)) : 1;
        if (healed) warm -= warm * e;
        for (let i = 0; i < 5; i++) { if (healed) cur[i] += (G[i] - cur[i]) * e; U.uL.value[i] = cur[i]; const h = H.smooth(66, 84, K[i]), on = sel < 0 ? 1 : sel === i ? 1.6 : 0.25; U.uC.value[i].copy(q.copy(cold).lerp(hot, Math.max(h, warm))).multiplyScalar(on * (0.8 + 0.7 * h)); }
        for (const g of tags) g.hide = t < 1.8; M.sync();
      },
    };
  },
};
boot(hub);
