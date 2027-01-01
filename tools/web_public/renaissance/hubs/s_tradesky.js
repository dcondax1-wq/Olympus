/* Data hub tradesky (wave 12-26, lane d-bots): every trade the day rules made since October 2021 as a long-exposure night sky over a lake.
 * One trail = one simulated trade (nq/hubs/tradesky.json, tools/hubs/tradesky_build.py). Round = the New York clock (15 degrees an hour, 9 AM at the
 * top), out = the date, trail = the time held, star = the result in R. The hills are the monthly closes of NQ. There is no star that is not a trade.
 * Play runs the five years and pulls back as the sky grows; the button takes the best 5% out of the sky. */
import { boot, json, put } from './hubs.js?v=13';
import { GLSL, px, filmed } from './filmkit.js?v=7';
import { H, THREE, $, R, day, zero, seg, trails, firstOpen, reduced } from './bots_kit.js?v=4';

const PHONE = innerWidth < 900, RI = 5, RO = 40, WATER = -14, PLAY = 40;
const clock = (m) => { const h = Math.floor(m / 60) % 24, q = m % 60; return ((h + 11) % 12 + 1) + ':' + String(q).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
const held = (m) => (m < 60 ? m + ' minutes' : (m / 60).toFixed(1).replace('.0', '') + ' hours');
const ang = (m) => (m - 540) / 1440 * 2 * Math.PI;

const TV = `attribute vec3 iA; attribute vec3 iB; attribute vec3 iC; attribute vec4 iD; attribute float iS; uniform vec2 uVP; uniform float uDpr; uniform float uNow; uniform float uOpen; uniform float uBest; uniform vec4 uRule; uniform float uMir; uniform float uTime; uniform float uY; uniform float uZoom;
  varying vec3 vC; varying float vS; varying float vH; varying float vA;
  vec3 mir(vec3 p){ if (uMir > .5) { float d = p.y - uY; p.y = uY - d; p.x += sin(p.y * 1.7 + uTime * .9) * .10 * (1. + d * .05) + sin(p.y * .55 - uTime * .6) * .16; } return p; }
  void main(){ vec4 a = projectionMatrix * modelViewMatrix * vec4(mir(iA), 1.), b = projectionMatrix * modelViewMatrix * vec4(mir(iB), 1.);
    float on = step(iD.x, uNow), al = mix(iD.y, iD.z, position.x); float tag = iD.w, best = step(9.5, tag), rule = tag - best * 10.;
    float k = rule < .5 ? uRule.x : rule < 1.5 ? uRule.y : uRule.z; on *= mix(.07, 1., k) * mix(1., 0., best * uBest);
    on *= smoothstep(al - .06, al + .02, uOpen * 1.08); on *= 1. + 2.2 * exp(-max(uNow - iD.x, 0.) / 22.) * step(uNow, uRule.w);
    if (a.w < .01 || b.w < .01 || on < .004) { gl_Position = vec4(2.,2.,2.,1.); return; }
    vec2 d = (b.xy / b.w - a.xy / a.w) * uVP; float L = length(d); d = L > 1e-4 ? d / L : vec2(1., 0.);
    float hw = max(iS * .5 * min(1., uZoom), .4) + .8; vec4 p = mix(a, b, position.x); p.xy += (vec2(-d.y, d.x) * position.y * hw + d * (position.x * 2. - 1.) * .4) / uVP * 2. * p.w;
    vC = iC; vS = position.y * hw; vH = hw; vA = on * (.10 + .90 * al * al) * smoothstep(.05, .7, uZoom); gl_Position = p; }`;
const TF = `uniform float uMir; varying vec3 vC; varying float vS; varying float vH; varying float vA; void main(){ float a = smoothstep(vH, vH - 1.3, abs(vS)) * vA * (uMir > .5 ? .62 : 1.); gl_FragColor = vec4(vC * a, a); }`;
const SV = `attribute vec3 aC; attribute vec4 aD; attribute float aS; uniform float uDpr; uniform float uZoom; uniform float uNow; uniform float uOpen; uniform float uBest; uniform vec4 uRule; uniform float uMir; uniform float uTime; uniform float uY; varying vec3 vC; varying float vB; varying float vA;
  void main(){ vec3 p = position; if (uMir > .5) { float d = p.y - uY; p.y = uY - d; p.x += sin(p.y * 1.7 + uTime * .9) * .10 * (1. + d * .05); }
    float best = step(9.5, aD.w), rule = aD.w - best * 10., k = rule < .5 ? uRule.x : rule < 1.5 ? uRule.y : uRule.z, age = max(uNow - aD.x, 0.);
    float on = step(aD.x, uNow) * mix(.10, 1., k) * (1. - best * uBest) * smoothstep(.75, 1., uOpen); on *= 1. + 1.6 * exp(-age / 20.) * step(uNow, uRule.w);
    vC = aC; vB = aS; vA = on * (uMir > .5 ? .55 : 1.); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); gl_PointSize = on < .004 ? 0. : aS * uDpr * uZoom * (uMir > .5 ? .8 : 1.); }`;
const SF = `varying vec3 vC; varying float vB; varying float vA; void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r = length(q), core = exp(-r * r * 40.), halo = exp(-r * 5.2) * .30, big = smoothstep(15., 34., vB);
    float ray = big * (exp(-abs(q.x) * 34.) * exp(-abs(q.y) * 3.4) + exp(-abs(q.y) * 34.) * exp(-abs(q.x) * 3.4)) * .75; float f = smoothstep(1., .72, r);
    vec3 c = vC * (halo + ray) + mix(vC, vec3(1.), .25 + .6 * big) * core * (.7 + .5 * big); gl_FragColor = vec4(c * f * vA, 1.); }`;

/** which rule wins least often and which made the most: read from the data, never typed in */
const least = (d) => { const by = (f) => d.by_rule.reduce((a, r, i) => (f(r) > f(d.by_rule[a]) ? i : a), 0), lo = by((r) => -r[1] / r[0]), hi = by((r) => r[2]); return lo === hi ? d.rules[lo] + ' wins least often and made the most.' : d.rules[lo] + ' wins least often, ' + d.rules[hi].toLowerCase() + ' made the most.'; };
const hub = {
  id: 'tradesky', still: 6, clear: 0x01020a, oneK: 'So far',
  bloom: { strength: 0.3, radius: 0.5, threshold: 0.62 },
  orbit: { yaw: 0, pitch: 0.03, dist: 118, minPitch: -0.06, maxPitch: 0.5, minDist: 40, maxDist: 190, drift: 0.05 },
  async data() { const d = await json('../../nq/hubs/tradesky.json'); if (!d.t || !d.t.length) throw new Error('no trades in tradesky.json'); return d; },
  one: (d) => d.one,
  text(d) {
    put('big', R(d.sum)); put('bigK', 'all tries to ' + H.md(d.asof)); put('asof', day(d.asof)); put('n', H.int(d.n)); put('won', Math.round(100 * d.won / d.n) + ' of 100'); put('run', d.dry_run + ' tries');
    put('src', d.src + '. ' + H.int(d.n) + ' trades, ' + day(d.since) + ' to ' + day(d.last || d.asof) + ', bars to ' + day(d.asof) + '. One at a time, at most two a day.');
    const a = d.avg_old, b = d.avg_after;
    put('yr', 'Up to 2025 the average try made ' + R(a[0], 2) + ' (honest range ' + R(a[1], 2) + ' to ' + R(a[2], 2) + '), ' + (a[1] <= 0 ? 'so nothing is proven there' : 'small but above zero')
      + '. January to June 2026 made ' + R(d.picked[4]) + ', but the rules were picked on those months. Since July 2026, ' + d.after[0] + ' fresh tries made ' + R(d.after[2]) + ' (' + R(b[1], 2) + ' to ' + R(b[2], 2) + ' each).');
    zero($('tkYears'), d.years.map((y) => ({ k: String(y[0]), n: y[1] + ' tries', v: y[3], s: R(y[3]) })));
    const hh = (h) => (h === 12 ? 12 : h % 12) + (h < 12 ? ' AM' : ' PM'), good = d.both.map(hh), av = d.hours.filter((h) => h[1] + h[4] >= 20);
    put('mean', 'Time of day mattered more than the number of tries. Hours that made points both before 2026 and in 2026: ' + good.slice(0, -1).join(', ') + (good.length > 1 ? ' and ' : '') + good[good.length - 1]
      + '. With ten hours to look at, some of that is luck: a reason to watch, not a rule. Average result of one try, New York time:');
    zero($('tkHours'), av.map((h) => ({ k: hh(h[0]), n: h[1] + ' and ' + h[4], v: h[3] / h[1], w: h[4] >= 5 ? h[6] / h[4] : null, s: R(h[3] / h[1], 2) })), { names: ['To 2025', '2026 (few tries)'] });
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 0.5, 900), T = d.t, N = T.length, dEnd = T[N - 1][0] + 1;
    const rad = (x) => RI + (RO - RI) * x / dEnd, at = (m, x) => { const a = ang(m), r = rad(x); return [r * Math.sin(a), r * Math.cos(a), r * r * 0.007]; };
    const cut = [...T].map((t) => t[5]).sort((a, b) => b - a)[d.top[0] - 1];
    const col = (r) => (r <= -0.12 ? [0.95, 0.20, 0.34] : r < 0.12 ? [0.34, 0.42, 0.62] : [H.lerp(0.26, 0.86, Math.min(1, r / 6)), H.lerp(0.55, 0.95, Math.min(1, r / 6)), 1]);

    /* the trails, 12 minutes a piece; the star sits where the trade ended */
    const A = [], B = [], C = [], D = [], S = [], sp = new Float32Array(N * 3), sc = new Float32Array(N * 3), sd = new Float32Array(N * 4), ss = new Float32Array(N), rnd = H.rng(77), pos = [];
    T.forEach((t, i) => {
      const [x, m, hold, rule, , r] = t, xx = x + rnd() * 0.8, best = r >= cut, n = Math.max(1, Math.ceil(hold / 12)), c = col(r), k = r >= 0.12 ? 0.30 + 0.55 * Math.min(1, r / 5) : r <= -0.12 ? 0.42 : 0.22, tag = rule + (best ? 10 : 0);
      for (let j = 0; j < n; j++) { A.push(...at(m + hold * j / n, xx)); B.push(...at(m + hold * (j + 1) / n, xx)); C.push(c[0] * k, c[1] * k, c[2] * k); D.push(x, j / n, (j + 1) / n, tag); S.push(best ? 1.7 : 0.9); }
      const e = at(m + hold, xx); pos.push(new THREE.Vector3(...e)); sp.set(e, 3 * i); sc.set(c, 3 * i); sd.set([x, 0, 1, tag], 4 * i); ss[i] = r > 0.12 ? (4.5 + 10.5 * Math.sqrt(Math.min(9, r))) * (0.62 + 0.38 * rad(x) / RO) : r < -0.12 ? 7 : 4.5;
    });
    const U = { uVP: px.VP, uDpr: px.DPR, uZoom: { value: 1 }, uNow: { value: dEnd }, uOpen: { value: 1 }, uBest: { value: 0 }, uRule: { value: new THREE.Vector4(1, 1, 1, dEnd - 1) }, uTime: { value: 0 }, uY: { value: WATER } };
    const arr = [A, B, C, D, S].map((a) => new Float32Array(a));
    for (const mir of [1, 0]) {
      const tr = trails(...arr, U, mir), mesh = new THREE.Mesh(tr.g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: tr.U, vertexShader: TV, fragmentShader: TF })); mesh.frustumCulled = false; mesh.renderOrder = mir ? 2 : 3; scene.add(mesh);
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(sp, 3)); g.setAttribute('aC', new THREE.BufferAttribute(sc, 3)); g.setAttribute('aD', new THREE.BufferAttribute(sd, 4)); g.setAttribute('aS', new THREE.BufferAttribute(ss, 1));
      const pt = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: tr.U, vertexShader: SV, fragmentShader: SF })); pt.frustumCulled = false; pt.renderOrder = mir ? 2 : 4; scene.add(pt);
    }

    /* the night itself: a cold glow low over the hills, nothing pretending to be a star */
    const sky = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { uTime: U.uTime },
      vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + `varying vec3 vD; void main(){ vec3 q = normalize(vD); float y = abs(q.y + .06); vec3 c = vec3(.0008,.0012,.0040) + vec3(.004,.011,.030) * exp(-y * 5.);
        c += vec3(.0035,.0030,.0085) * fbm2(q.xy * 3.4 + 4.) * smoothstep(.0, .3, y); gl_FragColor = vec4(film(c), 1.); }` })); sky.renderOrder = -1; scene.add(sky);

    /* the hills = 63 monthly closes, left 2021, right today; a second, softer range behind them is the same line, slowed to a year's average */
    const W = d.ridge, lo = Math.min(...W), hi = Math.max(...W), hill = (vals, z, x0, base, top, tint, order) => {
      const M = 420, v = [], ix = [], rr = H.rng(31 + order), o1 = rr() * 9;
      for (let i = 0; i <= M; i++) { const u = i / M, wx = (u * 2 - 1) * x0, q = H.clamp((wx / 42 + 1) / 2, 0, 1) * (vals.length - 1), far = Math.exp(-Math.max(0, Math.abs(wx) - 42) / 26), a = Math.floor(q), f = q - a, s = f * f * (3 - 2 * f), y = vals[a] + ((vals[Math.min(vals.length - 1, a + 1)]) - vals[a]) * s;
        const rough = (Math.sin(i * 0.61 + o1) + Math.sin(i * 1.37 + o1 * 2) * 0.6 + Math.sin(i * 2.9) * 0.35) * 0.10, h = WATER + (base + (top - base) * (y - lo) / (hi - lo)) * (0.25 + 0.75 * far) + rough; v.push((u * 2 - 1) * x0, h, z, (u * 2 - 1) * x0, WATER, z); if (i < M) ix.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 2, 2 * i + 1, 2 * i + 3); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(v), 3)); g.setIndex(ix);
      const hv = new Float32Array(v.length / 3); for (let i = 0; i <= M; i++) { hv[2 * i] = 0; hv[2 * i + 1] = v[6 * i + 1] - WATER; } g.setAttribute('aH', new THREE.BufferAttribute(hv, 1));
      for (const mir of [0, 1]) { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { uMir: { value: mir }, uT: { value: new THREE.Color(tint) }, uTime: U.uTime },
        vertexShader: `attribute float aH; uniform float uMir; varying float vH; varying vec3 vP; void main(){ vH = aH; vec3 p = position; if (uMir > .5) p.y = ${(2 * WATER).toFixed(1)} - p.y; vP = p; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`,
        fragmentShader: GLSL + 'uniform float uMir; uniform vec3 uT; varying float vH; varying vec3 vP; void main(){ float e = exp(-vH * 7.), n = fbm2(vP.xy * vec2(.5, 1.1)); vec3 c = uT * (.10 + .22 * n) * exp(-vH * .22) + uT * e * 2.2; gl_FragColor = vec4(film(c * (uMir > .5 ? .45 : 1.)), 1.); }' })); m.renderOrder = order; m.frustumCulled = false; scene.add(m); }
    };
    const soft = W.map((_, i) => { let s = 0, n = 0; for (let j = Math.max(0, i - 11); j <= i; j++) { s += W[j]; n++; } return s / n; });
    hill(soft, 12, 130, 1.8, 6.6, 0x0a1a38, 0); hill(W, 15, 130, 0.5, 5.6, 0x040a18, 1);
    const lake = new THREE.Mesh(new THREE.PlaneGeometry(700, 260), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uTime: U.uTime },
      vertexShader: 'varying vec3 vW; void main(){ vW = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.); }',
      fragmentShader: GLSL + 'uniform float uTime; varying vec3 vW; void main(){ float z = vW.z - 15., r = n2(vec2(vW.x * .16 + uTime * .05, z * 1.3 - uTime * .22)) * n2(vec2(vW.x * .07, z * .5 + uTime * .1)); vec3 c = vec3(.004,.010,.024) * (.4 + 2.2 * pow(r, 2.)) + vec3(.03,.06,.12) * exp(-z * 1.6) * .5; gl_FragColor = vec4(film(c), .16 + .40 * smoothstep(0., 55., z)); }' }));
    lake.rotation.x = -Math.PI / 2; lake.position.set(0, WATER, 145); lake.renderOrder = 2.5; scene.add(lake);

    /* the clock and the years, only as names on the rim */
    const tags = [], P = (m, x) => new THREE.Vector3(...at(m, x)), edge = dEnd * 1.05;
    tags.push({ key: 1, el: ctx.tag('<b>3 AM</b> <i>London</i>', '#A9C8FF'), p: P(180, edge) }, { key: 1, el: ctx.tag('<b>9:30</b> <i>the open</i>', '#A9C8FF'), p: P(570, edge) });
    for (const [m, n, s] of [[360, '6 AM'], [720, 'Noon', 'r'], [955, '4 PM, all closed', 'r']]) tags.push({ el: ctx.tag('<i>' + n + '</i>', '#7F9CD0', s), p: P(m, edge) });
    tags.push({ el: ctx.tag('<i>Oct 2021</i>', '#7F9CD0'), p: new THREE.Vector3(0, 0, 0) }, { el: ctx.tag('<i>' + H.md(d.last || d.asof) + '</i>', '#7F9CD0', 'r'), p: P(800, dEnd) });

    const base = Date.parse(d.d0), date = (x) => new Date(base + x * 864e5), iso = (x) => date(x).toISOString().slice(0, 10);
    const state = { best: false, rule: 0, m: null };
    const shown = (i) => { const t = T[i]; return t[0] <= U.uNow.value && !(state.best && t[5] >= cut) && (!state.rule || t[3] === state.rule - 1); };
    const picks = T.map((t, i) => ({ i, p: pos[i], color: t[5] >= 0.12 ? '#A9C8FF' : t[5] <= -0.12 ? '#E8738A' : '#8FA0C4', kick: 'One simulated trade', title: d.rules[t[3]] + ', ' + (t[4] > 0 ? 'long' : 'short'),
      rows: [['Day', day(iso(t[0]))], ['Started', clock(t[1]) + ' New York'], ['Held', held(t[2])], ['Result', R(t[5], 2)]], note: t[5] >= cut ? 'One of the best ' + d.top[0] + ': these few carry the whole sky.' : t[5] <= -0.9 ? 'A full stop: the risk of one trade, as planned.' : '' }));

    /* the months on the slider, and the running total that goes with them */
    const M0 = 2021 * 12 + 9, NM = W.length, mEnd = Array.from({ length: NM }, (_, i) => (Date.UTC(2021, 9 + i + 1, 1) - base) / 864e5 - 1), name = (i) => H.MON[(M0 + i) % 12] + ' ' + Math.floor((M0 + i) / 12);
    const total = () => { let s = 0, n = 0; for (let i = 0; i < N; i++) if (shown(i)) { s += T[i][5]; n++; } put('big', R(s)); put('bigK', state.best ? 'without the best ' + d.top[0] : state.rule ? d.rules[state.rule - 1].toLowerCase() + ', ' + H.int(n) : U.uNow.value >= dEnd ? 'all tries together' : H.int(n) + ' tries so far'); };
    const F = { run: false, x: dEnd, goal: dEnd, k: 1, best: 0, w: [1, 1, 1] }; window.HUB.sky = F; F.cam = 0;
    const sc2 = ctx.scrub({ label: 'Play the five years', walk: false, n: NM, value: NM - 1, fmt: (i) => name(i),
      on: (i, held2) => { if (held2) { F.run = false; F.goal = i >= NM - 1 ? dEnd : mEnd[i]; } else { if (F.x >= dEnd - 1) F.x = 0; F.run = true; } if (ctx.still) { F.x = F.goal; } if (ctx.redraw) ctx.redraw(); } });
    const btn = $('tkBest'); if (btn) { btn.hidden = false; const set = () => { btn.textContent = state.best ? 'Bring them back' : 'Hide the best ' + d.top[0]; btn.setAttribute('aria-pressed', String(state.best)); }; set();
      btn.addEventListener('click', () => { state.best = !state.best; set(); total(); if (ctx.redraw) ctx.redraw(); }); }
    const said = (i) => put('rule', i ? H.int(d.by_rule[i - 1][0]) + ' tries, ' + Math.round(100 * d.by_rule[i - 1][1] / d.by_rule[i - 1][0]) + ' of 100 won, ' + R(d.by_rule[i - 1][2]) + ' in all.' : 'Three rules share one sky. ' + least(d));
    seg($('tkRule'), ['All', 'Pullback', 'Momentum', 'Level'], (i) => { state.rule = i; said(i); total(); if (ctx.redraw) ctx.redraw(); }); said(0);

    const intro = !ctx.still && firstOpen('tradesky'), tg = new THREE.Vector3(0, 9, 6), v = new THREE.Vector3(); let t0 = null, lastM = -1;
    return filmed({ scene, camera, target: tg, tags, picks: () => picks.filter((p) => shown(p.i)),
      update(t, dt, cam) {
        if (t0 == null) t0 = t; const tt = t - t0, e = (k) => (dt && !reduced() ? 1 - Math.exp(-dt * k) : 1);
        U.uTime.value = t; U.uOpen.value = intro ? H.smooth(0.2, 3.4, tt) : 1;
        if (F.run) { F.x = Math.min(dEnd, F.x + dt * dEnd / PLAY); F.goal = F.x; if (F.x >= dEnd) F.run = false; } else F.x += (F.goal - F.x) * e(7);
        U.uNow.value = F.x; const m = mEnd.findIndex((q) => q >= F.x - 1), mi = m < 0 ? NM - 1 : m; if (mi !== lastM) { if (F.run && sc2) sc2.value(mi); if (lastM >= 0) total(); lastM = mi; }
        if (!F.run && F.x >= dEnd - 0.5 && sc2 && sc2.i !== NM - 1 && !sc2.held) sc2.value(NM - 1);
        F.best += ((state.best ? 1 : 0) - F.best) * e(3.2); U.uBest.value = F.best;
        for (let i = 0; i < 3; i++) F.w[i] += ((!state.rule || state.rule === i + 1 ? 1 : 0) - F.w[i]) * e(5); U.uRule.value.set(F.w[0], F.w[1], F.w[2], dEnd - 1);
        /* never behind the sky: turning swings the camera inside a wide arc; while it plays it starts near the pole and pulls back with the years */
        v.copy(cam.position).sub(tg); const r = v.length(), yaw = 0.62 * Math.sin(Math.atan2(v.x, v.z)), pit = Math.asin(H.clamp(v.y / r, -1, 1));
        const near = F.run || F.k < 0.999 ? H.clamp(0.30 + 0.70 * rad(F.x) / RO, 0.3, 1) : 1; F.k += ((F.run ? near : 1) - F.k) * e(F.run ? 1.6 : 1.8); if (ctx.still) F.k = 1;
        const rr = r * F.k, ty = tg.y * F.k; cam.position.set(tg.x + rr * Math.cos(pit) * Math.sin(yaw), Math.max(WATER + 2, ty + rr * Math.sin(pit)), tg.z + rr * Math.cos(pit) * Math.cos(yaw)); cam.lookAt(tg.x, ty, tg.z); cam.updateMatrixWorld();
        F.cam = rr; U.uZoom.value = H.clamp((PHONE ? 180 : 118) / rr, 0.35, 2.2); for (const g of tags) g.hide = F.k < 0.93;
      } }, { redraw: ctx.redraw, dist: 118, hw: innerWidth < 900 ? 37 : 42, hh: 33 });
  },
};
boot(hub);
