/* Data hub · Market mood (d-web, wave 12-26). One drop of liquid metal, twelve markets pushing on it (nq/hubs/mood.json, tools/hubs/mood_build.py).
 * Each market sits at one of the 12 corners of an icosahedron. Its vote = its 5-day move (against its own normal) times its thread to NQ:
 *   leans risk-on  -> a smooth swell, ice blue, taller = stronger
 *   leans risk-off -> a sharp spike, red, longer = stronger (fear is pointed, calm is round)
 * The ring is the last year of evenings: bars up = risk-on, down = risk-off; the thin line is what NQ itself did over the same five days.
 * Votes use only values already published that evening. The metal's fine ripple is the one ambient motion. */
import { boot, json, put, H, THREE } from './hubs.js?v=12';
import { studio, Grade, backdrop } from './film.js?v=1';
import { COL, HEX, day, list, reach, jumps, toggle } from './wm.js?v=1';

const TAU = Math.PI * 2, R0 = 1.95, RR = 3.35;
const WORD = { on: 'Risk-on', off: 'Risk-off', mixed: 'Mixed' };
const stateOf = (s, cut) => (s >= cut ? 'on' : s <= -cut ? 'off' : 'mixed');
const f2 = (s) => (s > 0 ? '+' : s < 0 ? '−' : '') + (Math.abs(s) / 100).toFixed(1);
const lean = (v) => (v == null ? 'no value' : Math.abs(v) < 10 ? 'no push' : (v > 0 ? 'risk-on ' : 'risk-off ') + (Math.abs(v) / 100).toFixed(1));
const cls = (v) => (v == null || Math.abs(v) < 10 ? 'n' : v > 0 ? 'w' : 'a');
const pc = (k, n) => (n ? Math.round(100 * k / n) : 0);
let goTo = null;

const hub = {
  id: 'mood', still: 6, clear: 0x020204,
  bloom: { strength: 0.16, radius: 0.7, threshold: 0.8 },
  orbit: { yaw: 0.35, pitch: 0.52, dist: 20, minPitch: -0.5, maxPitch: 1.3, drift: 0.18 },
  oneK: 'Now',
  one: ({ m }) => m.headline,
  async data() {
    const m = await json('../../nq/hubs/mood.json');
    if (!m || !m.hist || m.hist.length < 20 || (m.order || []).length !== 12) throw new Error('nq/hubs/mood.json is not complete');
    return { m };
  },
  text({ m }) {
    put('span', 'Evening of ' + day(H, m.asof) + ', day ' + m.streak + ' in a row');
    put('big', WORD[m.state]); put('bigK', f2(m.score) + ', from −3 to +3');
    const A = m.whole.A, t = m.tests, E = m.whole.E, any = Object.keys(t).filter((k) => t[k].real);
    put('verdict', (any.length ? any.length + ' of ' : 'No: none of ') + Object.keys(t).length + ' ways of asking' + (any.length ? ' held up' : ' held up') + '. After a risk-on evening NQ rose the next day ' + pc(A.on.up, A.on.n) + '% of the time, after a risk-off evening '
      + pc(A.off.up, A.off.n) + '%, on any day ' + pc(A.all.up, A.all.n) + '%. That gap is luck-sized. The older check, ' + m.older.first.slice(0, 4) + ' to 2021 on the Nasdaq-100 itself, says the same: ' + pc(m.older.t.on.up, m.older.t.on.n) + '% and ' + pc(m.older.t.off.up, m.older.t.off.n) + '%.');
    const box = document.querySelector('[data-tab]');
    if (box) {
      const tb = document.createElement('table'), tr = (cells, tag, now) => { const r = document.createElement('tr'); if (now) r.className = 'is-now'; cells.forEach((c) => { const d = document.createElement(tag); if (Array.isArray(c)) { d.textContent = c[0]; const s = document.createElement('small'); s.textContent = c[1]; d.append(s); } else d.textContent = c; r.append(d); }); tb.append(r); };
      tr(['Evening', 'Up next day', 'Up in 5 days', 'Next range'], 'th');
      for (const k of ['on', 'mixed', 'off', 'all']) { const x = A[k]; tr([k === 'all' ? 'Any day' : WORD[k], [pc(x.up, x.n) + '%', H.int(x.n) + ' days'], [pc(x.up5, x.n5) + '%', x.n5 + ' weeks'], Math.round(x.rng * 100) + '%'], 'td', k === m.state); }
      box.replaceChildren(tb);
    }
    const g = m.rng;
    put('means', (g.real ? 'How big tomorrow may be. ' : 'Not much yet. ') + 'After risk-off evenings the next session ran ' + Math.round(g.off * 100) + '% of its normal range, after risk-on evenings ' + Math.round(g.on * 100) + '%' + (g.real ? ', in every period tested. Falling markets swing wider: expect more room, not a direction.' : '.') + (g.adds ? ' That holds after quiet, normal and wide days alike, so it is more than today carrying over.' : ' Part of it may just be today carrying over.')
      + ' Over the same five days the mood and NQ point the same way ' + m.same.hit + ' of ' + m.same.n + ' times. That is by design: it describes what just happened.');
    put('cant', 'It cannot tell you whether NQ goes up or down tomorrow. Votes use only values that were out that evening: yields, junk bonds and bitcoin are a day old, the dollar, the yen and oil up to a week. Pretending every value was out at once gives ' + pc(E.on.up, E.on.n) + '% and ' + pc(E.off.up, E.off.n) + '%, so the answer is the same.');
    put('src', 'Source: ' + m.source + '. Tested from ' + day(H, m.first) + ', ' + H.int(A.all.n) + ' evenings, ' + m.n_tests + ' checks counted. Next range = share of the prior 20-day average, 9:30 to 4. Built ' + day(H, m.built.slice(0, 10)) + '.');
    list(m.markets.map((x, i) => ({ i, n: x.n, f: (x.v || 0) / 300, c: cls(x.v), t: x.v == null ? '—' : f2(x.v), say: lean(x.v) })).sort((a, b) => Math.abs(b.f) - Math.abs(a.f)), (r) => reach((prep) => goTo && goTo(r.i, prep)));
  },
  build(ctx, { m }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400), HI = m.hist, n = HI.length;
    backdrop(scene, 0x05070c, 0x010102);
    const env = studio(ctx.renderer, { keyK: 11, rim: 0xcfe4ff, rimK: 10, fill: 0x8fb0d8, fillK: 1.6, room: 0x06080c }); scene.environment = env;
    const key = new THREE.DirectionalLight(0xffffff, 1.2); key.position.set(-5, 8, 6); scene.add(key);

    /* twelve corners, one a market; the four with the biggest say today face the front half */
    const ph = (1 + Math.sqrt(5)) / 2, D = [];
    for (const s of [1, -1]) for (const u of [ph, -ph]) D.push([0, s, u], [s, u, 0], [u, 0, s]);
    const dirs = D.map((d) => new THREE.Vector3(...d).normalize());
    const front = new THREE.Vector3(Math.sin(0.35), 0.45, Math.cos(0.35)).normalize();
    dirs.sort((a, b) => b.dot(front) - a.dot(front));
    const rank = m.markets.map((x, i) => i).sort((a, b) => Math.abs(m.markets[b].v || 0) - Math.abs(m.markets[a].v || 0)), dirOf = [], base = []; rank.forEach((i, k) => { base[i] = dirs[k]; dirOf[i] = dirs[k].clone(); });
    const turn = new THREE.Quaternion(), turnTo = new THREE.Quaternion();                 // a row tapped in the list turns that market to the front
    const votes = [...Array(12)].map(() => 0), want = [...Array(12)].map(() => 0);
    const U = { uD: { value: dirOf }, uV: { value: votes }, uT: { value: 0 } };
    const GL = `
      uniform vec3 uD[12]; uniform float uV[12]; uniform float uT; varying float vHeat; varying float vCold;
      float drop(vec3 n, out vec3 g){ float r = ${R0.toFixed(2)}; g = vec3(0.0); vHeat = 0.0; vCold = 0.0;
        for (int i = 0; i < 12; i++) { float x = dot(n, uD[i]), v = uV[i], h, d; 
          if (v >= 0.0) { float e = exp(11.0 * (x - 1.0)); h = v * 0.5 * e; d = 11.0 * h; vCold += min(v, 1.6) * e; }
          else { float e1 = exp(13.0 * (x - 1.0)), e2 = exp(90.0 * (x - 1.0)); h = -v * (0.34 * e1 + 0.72 * e2); d = -v * (0.34 * 13.0 * e1 + 0.72 * 90.0 * e2); vHeat += min(-v, 1.6) * (0.45 * e1 + e2); }
          r += h; g += d * (uD[i] - x * n); }
        vec3 k = vec3(3.1, 2.3, 2.7); vec3 ph = n * k + vec3(uT * 0.5, -uT * 0.4, uT * 0.3); r += 0.012 * (sin(ph.x * 1.7) + sin(ph.y * 2.1) + sin(ph.z * 1.9)); vec3 w = 0.02 * vec3(cos(ph.x * 1.7) * 1.7 * k.x, cos(ph.y * 2.1) * 2.1 * k.y, cos(ph.z * 1.9) * 1.9 * k.z); g += w - n * dot(w, n);
        return r; }`;
    const metal = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 1, roughness: 0.16 });
    metal.onBeforeCompile = (q) => {
      Object.assign(q.uniforms, U);
      q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>' + GL)
        .replace('#include <beginnormal_vertex>', 'vec3 nn = normalize(position); vec3 gr; float rr = drop(nn, gr); vec3 objectNormal = normalize(nn * rr - gr);')
        .replace('#include <begin_vertex>', 'vec3 transformed = nn * rr;');
      q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vHeat; varying float vCold;')
        .replace('#include <color_fragment>', 'float ho = clamp(vHeat, 0.0, 1.0), co = clamp(vCold * 0.8, 0.0, 1.0); diffuseColor.rgb = mix(mix(vec3(0.26, 0.29, 0.34), vec3(0.24, 0.62, 0.98), co), vec3(0.95, 0.10, 0.07), ho);')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(0.75, 0.05, 0.03) * ho * ho * 0.5 + vec3(0.02, 0.09, 0.17) * co * co;');
    };
    const drop = new THREE.Mesh(new THREE.IcosahedronGeometry(1, ctx.lite ? 40 : 72), metal); drop.frustumCulled = false; scene.add(drop);

    /* the year: one bar an evening */
    const ring = new THREE.Group(); ring.rotation.x = 0.0; scene.add(ring);
    const barM = new THREE.MeshStandardMaterial({ roughness: 0.35, metalness: 0.2 });
    barM.onBeforeCompile = (q) => { q.fragmentShader = q.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * 0.55;'); };
    const box = new THREE.BoxGeometry(1, 1, 1); box.translate(0, 0.5, 0);
    const bars = new THREE.InstancedMesh(box, barM, n);
    bars.frustumCulled = false; ring.add(bars);
    const hair = new THREE.Mesh(new THREE.TorusGeometry(RR, 0.008, 6, 220), new THREE.MeshBasicMaterial({ color: 0x2b3442 })); hair.rotation.x = TAU / 4; ring.add(hair);
    const SPAN = TAU * 0.965, th = (i) => (i - (n - 1)) / (n - 1) * SPAN, HB = 0.46;           // the newest evening at angle 0 = the front; the past runs round to the left
    const o = new THREE.Object3D(), c = new THREE.Color();
    const paintBar = (i, sel, grow) => { const s = HI[i][1] / 100, a = th(i), k = stateOf(HI[i][1], m.cut), hh = Math.max(0.03, Math.abs(s) * HB) * grow; o.position.set(Math.sin(a) * RR, 0, Math.cos(a) * RR); o.rotation.set(0, a, 0); o.scale.set(sel ? 0.1 : 0.045, s < 0 ? -hh : hh, sel ? 0.1 : 0.045); o.updateMatrix(); bars.setMatrixAt(i, o.matrix);
      const q = k === 'on' ? COL.w : k === 'off' ? COL.a : [0.34, 0.38, 0.45], b = sel ? 1.8 : 0.75; bars.setColorAt(i, c.setRGB(q[0] * b, q[1] * b, q[2] * b)); };
    const own = new THREE.CatmullRomCurve3(HI.map((x, i) => new THREE.Vector3(Math.sin(th(i)) * (RR + 0.12), x[2] / 100 * HB, Math.cos(th(i)) * (RR + 0.12))));
    ring.add(new THREE.Mesh(new THREE.TubeGeometry(own, n * 3, 0.011, 5, false), new THREE.MeshBasicMaterial({ color: 0x2a3442 })));

    let all = false, cur = n - 1, shown = -1, yawR = 0, yawTo = 0, grown = 0;
    const setDay = (i) => { cur = i; for (let k = 0; k < 12; k++) want[k] = (HI[i][3][k] || 0) / 100; yawTo = -th(i); };
    setDay(cur);
    const tags = m.markets.map((x, i) => { const e = ctx.tag('<b></b> <i></i>', HEX.n, ''); e.querySelector('b').textContent = x.s; return { el: e, i, p: new THREE.Vector3(), hide: true }; });
    const label = () => { for (const g of tags) { if (g.i == null) continue; const v = HI[cur][3][g.i]; g.el.querySelector('i').textContent = v == null ? '' : f2(v); g.el.style.setProperty('--tag-c', HEX[cls(v)]); g.w = null; }
      put('big', WORD[stateOf(HI[cur][1], m.cut)]); put('bigK', (cur === n - 1 ? '' : H.md(HI[cur][0]) + ': ') + f2(HI[cur][1]) + ', from −3 to +3'); };
    label();
    const tip = (i, out) => { const v = votes[i]; return out.copy(dirOf[i]).multiplyScalar(R0 + (v >= 0 ? v * 0.5 : -v * 1.06) + 0.1); };
    const vp = new THREE.Vector3(), picks = () => m.markets.map((x, i) => { const v = HI[cur][3][i], last = cur === n - 1; return { i, at: () => tip(i, vp), kick: last ? 'Vote now' : 'Vote on ' + H.md(HI[cur][0]), title: x.n, color: HEX[cls(v)],
      rows: [['Leans', lean(v)]].concat(last ? [['5-day move', (x.chg > 0 ? '+' : x.chg < 0 ? '−' : '') + Math.abs(x.chg) + (x.unit === '%' ? '%' : ' basis points')], ['Tie to NQ', x.r == null ? null : Math.abs(x.r) + ' of 100, ' + (x.r > 0 ? 'with' : 'against')], ['Value from', H.md(x.to)]] : []),
      note: 'Vote = its 5-day move against its own normal, times its tie to NQ.' }; }).filter((x) => vp.copy(dirOf[x.i]).dot(camera.position) > 1);
    goTo = (i, prep) => {
      if (prep) { const face = camera.position.clone().normalize(); if (dirOf[i].dot(face) > 0.35) return 0; turnTo.setFromUnitVectors(base[i], face.add(new THREE.Vector3(0.25, -0.1, 0)).normalize()); return 1; }
      const p = tip(i, new THREE.Vector3()).project(camera); return [(p.x * 0.5 + 0.5) * innerWidth, (-p.y * 0.5 + 0.5) * innerHeight]; };
    ctx.scrub({ walk: true, label: 'Walk a year', n, value: cur, fmt: (i) => H.md(HI[i][0]) + ' · ' + f2(HI[i][1]), on: (i) => { setDay(i); label(); ctx.redraw(); } });
    const best = (f) => HI.reduce((x, h, i) => (f(h) > f(HI[x]) ? i : x), 0);
    jumps([['Most fear', best((h) => -h[1])], ['Most risk-on', best((h) => h[1])], ['Now', n - 1]]);
    toggle('Labels', (on) => { all = on; ctx.redraw(); });
    const cam = new THREE.Vector3();
    return {
      scene, camera, target: new THREE.Vector3(0, 0, 0), tags, picks, frame: innerWidth < 900 ? { w: 3.75, h: 4.1 } : { w: 3.95, h: 4.1 }, passes: [new Grade({ exposure: 1.05, vignette: 0.28 })],
      update(t, dt) {
        U.uT.value = dt ? t : 0; const k = dt ? 1 - Math.exp(-dt * 5) : 1, g = dt ? H.ease((t - 0.3) / 1.6) : 1;
        if (turn.angleTo(turnTo) > 0.001) { turn.slerp(turnTo, k); for (let i = 0; i < 12; i++) dirOf[i].copy(base[i]).applyQuaternion(turn); }
        for (let i = 0; i < 12; i++) votes[i] += (want[i] * g - votes[i]) * k;
        yawR += (yawTo - yawR) * k; ring.rotation.y = yawR;
        if (shown !== cur || grown < 1) { for (let i = 0; i < n; i++) paintBar(i, i === cur, dt ? H.ease((t - 0.2 - (n - i) / n * 0.8) / 0.8) : 1); bars.instanceMatrix.needsUpdate = true; bars.instanceColor.needsUpdate = true; shown = cur; grown = dt ? (t > 1.9 ? 1 : 0) : 1; }
        cam.copy(camera.position).normalize();
        const top = tags.filter((x) => x.i != null).sort((a, b) => Math.abs(want[b.i]) - Math.abs(want[a.i])); let shownN = 0;
        for (const x of top) { tip(x.i, x.p); x.p.addScaledVector(dirOf[x.i], 0.3); const ok = (!dt || t > 1.8) && dirOf[x.i].dot(cam) > (all ? 0 : 0.05) && (all || (Math.abs(want[x.i]) >= 0.3 && shownN < 4)); if (ok) shownN++; x.hide = !ok; }
      },
      dispose() { env.dispose(); },
    };
  },
};
boot(hub);
