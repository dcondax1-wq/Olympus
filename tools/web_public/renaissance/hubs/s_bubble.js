/* Bubble (wave 12-26, d-fear). The Nasdaq as a soap bubble around a solid ball. Ball = after-tax company profits, bubble = the Nasdaq, both divided
 * by the size of the economy and both 1.00 wide on average since 1971. So on an average day the film would lie ON the ball, and the gap between
 * them is the price paid above the average. March 2000 floats beside today at the same scale. Data: nq/hubs/bubble.json (tools/hubs/bubble_build.py). */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { table, line, box, pct, long } from './fearkit.js?v=1';

const x1 = (v) => v.toFixed(1), ql = (q) => ['January to March', 'April to June', 'July to September', 'October to December'][+q.slice(5) - 1] + ' ' + q.slice(0, 4), qs = (q) => q.slice(4) + ' ' + q.slice(0, 4);
const day = (d) => H.md(d) + ', ' + d.slice(0, 4);
const NOISE = `
  float h3(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
  float ns(vec3 p){ vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }`;
const VS = 'varying vec3 vN, vP, vW; void main(){ vP = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }';

const hub = {
  id: 'bubble', still: 9, clear: 0x000000,
  bloom: { strength: 0.28, radius: 0.6, threshold: 0.9 },
  orbit: { yaw: 0.12, pitch: 0.1, dist: 13, minPitch: -0.5, maxPitch: 0.9, drift: 0.08 },
  oneK: 'So',
  one({ r }) { return 'Expensive, but not 2000. The Nasdaq costs ' + x1(r.now.ratio) + ' times its average price for earnings. At the 2000 top it was ' + x1(r.then.ratio) + '. The bubble is bigger now, and so is what is inside it.'; },
  async data() {
    const r = await json('../../nq/hubs/bubble.json').catch(() => { throw new Error('the figures did not load. Check the signal and open this page again.'); });
    if (!r.skin || r.skin.length < 100 || !r.then) throw new Error('the figures are not on file yet');
    return { r };
  },
  text({ r }) {
    const a = r.now, b = r.then, f = r.last_full, A = r.after, c = r.crash, s = r.same_price, w = r.what_if, i0 = (q) => r.q.indexOf(q);
    put('span', 'close of ' + day(r.asof)); put('big', x1(a.ratio) + '×');
    put('cap', 'The bubble is the Nasdaq, the ball inside is company profits, both next to the size of the economy. On average since 1971 they would be the same size. The gap is what you pay above that.');
    const t = (v) => x1(v) + '×';
    box('bbTab').append(table(['', 'Top of 2000', 'Now'], [{ hot: true, c: ['Price for profits', t(b.ratio), t(a.ratio)] }, { c: [['Nasdaq', 'against the economy'], t(b.skin), t(a.skin)] }, { c: [['Company profits', 'share of the economy'], b.profit_gdp + '%', a.profit_gdp + '%'] }, { c: [['All US companies', 'value in years of profit'], x1(b.mult), x1(f.mult)] }, { c: ['10-year interest rate', b.y10.toFixed(1) + '%', a.y10.toFixed(1) + '%'] }]));
    put('tabN', '× means times the average since 1971. Years of profit: average ' + x1(r.mult_avg) + ', the most ever ' + x1(r.mult_max) + ' in ' + r.mult_max_q.slice(0, 4) + '. It runs to ' + ql(r.gdp_q) + '.');
    const v = r.skin.map((z, i) => z / r.core[i]);
    box('bbLine').append(line({ v, level: 1, levelK: 'average', marks: [{ i: i0(b.q), k: '2000' }, { i: v.length - 1, k: 'now ' + t(a.ratio) }], x: ['1971Q1', '1980Q1', '1990Q1', '2010Q1', '2020Q1'].map((q) => ({ i: i0(q), k: q.slice(0, 4) })), label: 'Price of the Nasdaq for company profits since 1971, ' + t(b.ratio) + ' the average at the 2000 top and ' + t(a.ratio) + ' now' }));
    put('lineN', 'The price has been lower than now in ' + r.rank_pct + '% of the quarters since 1971. In the run to 2000 it first got this high in ' + ql(s.q) + ': the Nasdaq still rose ' + s.to_top + '% to the top, then fell to ' + Math.abs(s.to_low) + '% below that level.');
    put('find', 'Nothing in the first year, a lot over ten. Bought in the dearest quarter of times, the Nasdaq was ' + pct(A.high_y10.avg) + ' ten years later on average, against ' + pct(A.all_y10) + ' from any time.');
    box('bbAfter').append(table(['Price for profits', '1 year on', 'Up', '10 years on'], [{ c: [['Dearest quarter', A.high_y1.n + ' quarters'], pct(A.high_y1.avg), A.high_y1.up + '%', pct(A.high_y10.avg)] }, { c: [['Cheapest quarter', A.low_y1.n + ' quarters'], pct(A.low_y1.avg), A.low_y1.up + '%', pct(A.low_y10.avg)] }, { c: ['Any time', pct(A.all_y1), A.all_y1_up + '%', pct(A.all_y10)] }]));
    put('findN', 'Price only. Ten years on is thin proof: the dear start dates with ten years behind them are ' + A.high_y10.n + ' quarters around one single event, the dot-com bubble, and 55 years hold only ' + A.y10.separate + ' separate ten-year stretches.');
    put('means', 'Nothing for a day or a week: a high price is not a sell signal. It says how far down is down. At the 2000 price the Nasdaq would stand at ' + H.int(w.at_2000) + ', at its average price at ' + H.int(w.at_avg) + ', with ' + H.int(a.nasdaq) + ' today. That is arithmetic, not a forecast.');
    put('cannot', 'What a fair price is. The ball is the profit of all US companies, not only the Nasdaq ones, and the Nasdaq has drifted up against the economy for 50 years as tech grew. So "average" sits lower than many would call fair. After the 2000 top the Nasdaq fell ' + Math.abs(c.fall) + '% and needed until ' + long(c.back) + ' to get back.');
    put('src', 'Source: St. Louis Fed (Nasdaq Composite, GDP, after-tax corporate profits, the Fed’s value of nonfinancial company shares, 10-year Treasury). Profits and GDP are from ' + ql(r.gdp_q) + ', published about two months later and revised; the Nasdaq is from ' + day(r.asof) + '.');
  },
  build(ctx, { r }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 200), n = r.q.length, U = { uT: { value: 0 } }, lo = ctx.lite;
    const sg = new THREE.SphereGeometry(1, lo ? 64 : 112, lo ? 44 : 76), LIGHT = 'const vec3 KEY = normalize(vec3(-.55, .72, .52)); const vec3 FILL = normalize(vec3(.8, -.25, .35));';
    const film = (side, seed) => new THREE.ShaderMaterial({ uniforms: { uT: U.uT, uS: { value: seed }, uA: { value: 1 } }, transparent: true, depthWrite: false, side, blending: THREE.AdditiveBlending, vertexShader: VS,
      fragmentShader: 'uniform float uT, uS, uA; varying vec3 vN, vP, vW;' + NOISE + LIGHT + `
      /* the room it floats in: two soft windows, seen in the film */
      float win(vec3 d, vec3 c, vec3 u, vec2 s){ vec3 w = normalize(cross(c, u)); u = cross(w, c); float z = dot(d, c); if (z < .05) return 0.; vec2 q = abs(vec2(dot(d, w), dot(d, u)) / z); vec2 e = smoothstep(s, s * .86, q); float bar = smoothstep(.012, .03, q.x) * smoothstep(.012, .03, abs(q.y - s.y * .15)); return e.x * e.y * (.35 + .65 * bar); }
      void main(){ vec3 V = normalize(cameraPosition - vW), N = normalize(vN) * ${side === THREE.BackSide ? '-1.' : '1.'}; float c = clamp(abs(dot(N, V)), 0., 1.), F = .035 + .965 * pow(1. - c, 4.2);
        /* film thickness: thin at the top, thick where it drains, stirred by slow currents. The colours are the thickness. */
        vec3 p = vP * 1.35 + uS; float t = uT * .045; vec3 q = p + .75 * vec3(ns(p * 1.3 + t), ns(p * 1.3 + 7. - t), ns(p * 1.3 + 15.)); float k = ns(q * vec3(1.5, 3.2, 1.5) + vec3(t, 0., -t)) * .62 + ns(q * 4.6) * .22;
        float th = (.55 + .85 * (1. - vP.y) * .5 + k * .95) * sqrt(1. - .56 * (1. - c * c)); vec3 ph = 6.2832 * th * vec3(1.55, 1.92, 2.45); vec3 I = .5 - .5 * cos(ph);
        vec3 col = I.r * vec3(1.0, .30, .72) + I.g * vec3(.10, .78, .80) + I.b * vec3(.34, .42, 1.0); col = mix(vec3(dot(col, vec3(.33))), col, 1.15) * .62;
        vec3 R = reflect(-V, N); float w = win(R, KEY, vec3(0., 1., 0.), vec2(.30, .42)) + .35 * win(R, normalize(vec3(.62, -.55, .6)), vec3(0., 1., 0.), vec2(.26, .2));
        vec3 o = col * (F * 1.55 + .055 + .10 * pow(1. - c, 1.6)) + w * (vec3(.75, .85, .95) * .55 + col * .5) * ${side === THREE.BackSide ? '.35' : '.95'}; gl_FragColor = vec4(o * uA, 1.); }` });
    /* the ball: real, heavy, matte porcelain with a cool shadow side */
    const ballM = () => new THREE.ShaderMaterial({ uniforms: { uO: { value: 1 } }, transparent: true, vertexShader: VS, fragmentShader: 'uniform float uO; varying vec3 vN, vP, vW;' + NOISE + LIGHT + `
      void main(){ vec3 N = normalize(vN), V = normalize(cameraPosition - vW); float d = dot(N, KEY), l = smoothstep(-.25, 1., d), g = .94 + .12 * ns(vP * 26.); vec3 c = vec3(.030, .036, .055) + vec3(.80, .82, .87) * l * l * g * .82 + vec3(.55, .16, .42) * pow(1. - max(dot(N, V), 0.), 2.6) * .42 + vec3(.05, .10, .14) * max(dot(N, FILL), 0.);
        c += vec3(1.) * pow(max(dot(reflect(-KEY, N), V), 0.), 46.) * .35; gl_FragColor = vec4(c, mix(.30 + .7 * pow(1. - max(dot(N, V), 0.), 2.), 1., uO)); }` });
    const make = (x, y, z, seed) => { const g = new THREE.Group(), back = new THREE.Mesh(sg, film(THREE.BackSide, seed)), ball = new THREE.Mesh(sg, ballM()), front = new THREE.Mesh(sg, film(THREE.FrontSide, seed)); back.renderOrder = 1; ball.renderOrder = 2; front.renderOrder = 3; g.add(back, ball, front); g.position.set(x, y, z); scene.add(g);
      return { g, set(skin, core, fade = 1) { back.scale.setScalar(skin / 2); front.scale.setScalar(skin / 2); ball.scale.setScalar(core / 2); ball.material.uniforms.uO.value = H.smooth(0.92, 1.12, skin / core); back.material.uniforms.uA.value = front.material.uniforms.uA.value = fade; }, skin: 0 }; };
    const A = make(0.66, -0.5, 0, 3), B = make(-1.86, 1.5, -0.7, 21), S = { at: n - 1, cur: n - 1 };
    const mk = () => ctx.tag('<span class="fr-tag"><b></b><i></i></span>', '#F3B1DC'), fill = (el, a, b) => { el.querySelector('b').textContent = a; el.querySelector('i').textContent = b; return el; };
    const tA = mk(), pA = new THREE.Vector3(), tB = fill(mk(), 'Top of 2000', x1(r.then.ratio) + ' times'), pB = new THREE.Vector3(-1.86, 1.5 - r.then.skin / 2 - 0.02, -0.7);
    ctx.scrub({ label: 'Walk since 1971', n, value: n - 1, walk: true, fmt: (i) => qs(r.q[i]) + ' · ' + x1(r.skin[i] / r.core[i]) + '×', on: (i) => { S.at = i; if (ctx.still) S.cur = i; ctx.redraw(); } });
    const card = (z, title, kick) => ({ title, kick, rows: [['Price for earnings', x1(z.ratio) + ' times the average'], ['Nasdaq', H.int(z.nasdaq)], ['Against the economy', x1(z.skin) + ' times the average'], ['Earnings, share of the economy', z.profit_gdp + '%']], color: '#F3B1DC' });
    return {
      scene, camera, target: new THREE.Vector3(-0.22, 0.14, 0), frame: { w: 2.95, h: 2.75 }, tags: [{ el: tB, p: pB }, { el: tA, p: pA }],
      picks: [{ p: new THREE.Vector3(0.66, -0.5, 0.9), ...card(r.now, 'Today', 'Close of ' + day(r.asof)) }, { p: new THREE.Vector3(-1.86, 1.5, -0.2), ...card(r.then, 'Top of 2000', 'End of March 2000') }],
      update(t, dt) {
        U.uT.value = t; const calm = ctx.still, k = calm ? 1 : H.smooth(0.3, 2.6, t), kb = calm ? 1 : H.smooth(0, 1.8, t);
        S.cur += (S.at - S.cur) * (calm ? 1 : Math.min(1, (dt || 0.016) * 9)); const i = H.clamp(S.cur, 0, n - 1), a = Math.floor(i), b = Math.min(n - 1, a + 1), f = i - a, sk = H.lerp(r.skin[a], r.skin[b], f), co = H.lerp(r.core[a], r.core[b], f);
        /* both are blown up once from the ball: price first equal to its average, then the gap opens */
        A.set(H.lerp(co, sk, k), co, k); B.set(H.lerp(r.then.core, r.then.skin, kb), r.then.core, kb);
        const e = Math.round(i); fill(tA, e === n - 1 ? 'Today' : qs(r.q[e]), x1(r.skin[e] / r.core[e]) + ' times'); pA.set(0.66, -0.5 - Math.max(sk, co) / 2 * 0.98, 0);
        const bob = calm ? 0 : 0.03 * Math.sin(t * 0.5); A.g.position.y = -0.5 + bob; B.g.position.y = 1.5 - bob;
      },
    };
  },
};
boot(hub);
