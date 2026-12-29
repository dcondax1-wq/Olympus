/* DATA HUB closemath (wave 12-26, d-local). The view IS the sum: every call of a year is one light. It falls to the first ring; the ones
 * nobody answers drift off; at the second ring the ones who say no drift off; each yes lands in the month it was made. Twelve columns are
 * the money of twelve months: green slices = one client's monthly payment each, pale cap = one-time fees. The line is the goal.
 * Prices: nq/hubs/closemath.json (the agency price book). His sliders stay on this phone ('agency.closemath.v1'), nothing is sent. */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { perMonth, year, needNew, needYes, needCalls, range80, none, callsForOne, wilson, int, usd, one, WEEKS } from './closecore.js?v=1';

const $ = (id) => document.getElementById(id), KEY = 'agency.closemath.v1', Q = new URLSearchParams(location.search);
const START = { plan: 'starter', calls: 100, reach: 8, yes: null, leave: 0, goal: 5000, caller: false };
let D = null, S = { ...START }, R = null, scene = null;
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
const plan = () => D.plans.find((p) => p.id === S.plan) || D.plans[0];
const SHORT = { starter: 'Starter', callengine: 'Call engine', signature3d: '3D site', noupfront: '$0 upfront' };

function load() {
  let o = null; try { o = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { /* a private window: the start values */ }
  if (!o || typeof o !== 'object') return;
  const num = (k, a, b) => { if (typeof o[k] === 'number' && isFinite(o[k])) S[k] = H.clamp(o[k], a, b); };
  num('calls', 10, 500); num('reach', 1, 50); num('yes', 0.5, 40); num('leave', 0, 20); num('goal', 1000, 20000);
  if (D.plans.some((p) => p.id === o.plan)) S.plan = o.plan; S.caller = o.caller === true;
}
function save() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* not kept, still works */ } }

function solve() {
  const P = plan(), com = S.caller ? D.commission : 0, need = needYes(P, S.goal, S.calls, S.reach, S.leave, com);
  const yes = S.yes == null ? need : S.yes, can = yes != null && yes <= 100, m = can ? perMonth(S.calls, S.reach, yes) : 0;
  return { P, com, need, yes, can, m, y: year(P, m, S.leave, com), mine: S.yes != null };
}
/* the one sentence: what it takes, or what his guess gives */
function sentence(r) {
  const [bl, bh] = D.published.book, b = document.createElement('b'), o = $('ccOne');
  if (!r.can) { b.textContent = 'Not possible at this pace.'; o.replaceChildren(b, ' Everyone who answers could say yes and it would still miss ' + usd(S.goal) + '. Make more calls or pick another plan.'); return; }
  if (r.mine) {
    const t = r.y[11].total, gap = t - S.goal, w = needCalls(r.P, S.goal, S.reach, S.yes, S.leave, r.com);
    const n = one(r.m); b.textContent = n + ' new client' + (n === '1' ? '' : 's') + ' a month';
    o.replaceChildren('Your guess gives ', b, gap >= -0.5 ? '. That reaches your ' + usd(S.goal) + ' goal.' : '. For ' + usd(S.goal) + ' you need ' + int(w) + ' calls a week.'); return;
  }
  b.textContent = one(r.yes) + ' of every 100 talks';
  const v = r.yes > bh * 1.15 ? 'Cold callers get only ' + bl + ' to ' + bh + ' to book a meeting.' : r.yes >= bl * 0.85 ? 'Cold callers book a meeting that often, and not every meeting buys.' : 'Cold callers book a meeting in ' + bl + ' to ' + bh + ', so this is within reach.';
  o.replaceChildren('To get there, ', b, ' must end in a yes. ' + v);
}

function show(jump) {
  const r = R = solve(), P = r.P;
  put('big', r.can ? usd(r.mine ? r.y[11].total : S.goal) : 'Out of reach'); put('bigK', r.mine ? 'in month 12, your guess' : 'in month 12, your goal');
  sentence(r);
  for (const b of $('ccPlans').children) b.setAttribute('aria-pressed', String(b.dataset.p === S.plan));
  const set = (i, v, txt) => { const e = $('i' + i); e.value = String(v); e.style.setProperty('--p', (100 * (e.value - e.min) / (e.max - e.min)).toFixed(1) + '%'); $('o' + i).textContent = txt; e.setAttribute('aria-valuetext', txt); };
  set('Calls', S.calls, int(S.calls)); set('Reach', S.reach, String(S.reach)); set('Leave', S.leave, S.leave + ' of 100'); set('Goal', S.goal, usd(S.goal));
  $('yesK').textContent = r.mine ? 'Yes of 100 talks, your guess' : 'Yes of 100 talks, needed'; set('Yes', H.clamp(r.yes || 40, 0.5, 40), r.yes == null ? 'none' : r.yes > 100 ? 'over 100' : one(r.yes));
  $('bNeed').hidden = !r.mine;
  $('kReach').textContent = 'Published for cold calls: ' + D.published.reach[0] + ' to ' + D.published.reach[1] + '. The start is the middle.';
  $('kLeave').textContent = P.term >= 12 ? 'This plan is signed for ' + P.term + ' months, so it starts at 0.' : 'This plan can end after ' + P.term + ' months. 0 is the best case.';
  $('bCaller').textContent = S.caller ? 'Caller paid ' + usd(D.commission) + ' a sale' : 'I make the calls'; $('bCaller').setAttribute('aria-pressed', String(S.caller));
  const y = r.can && r.yes ? r.yes : null;
  $('ccTabK').textContent = y ? 'To reach ' + usd(S.goal) + ' in month 12 when ' + one(y) + ' of 100 talks end in a yes.' : 'To reach ' + usd(S.goal) + ' in month 12.';
  $('ccTab').replaceChildren(...[...D.plans].sort((a, b) => needNew(a, S.goal, S.leave, r.com) - needNew(b, S.goal, S.leave, r.com)).map((p) => {
    const tr = el('tr', p.id === S.plan ? 'is-on' : ''), n = needNew(p, S.goal, S.leave, r.com);
    const price = p.setup ? usd(p.setup) + ' + ' + usd(p.monthly) + ' a month' : usd(p.monthly) + ' a month';
    const a = el('td'); a.append(p.name, el('br'), Object.assign(el('small', '', price), { style: 'font-weight:400;font-size:13px;color:var(--hub-dim)' }));
    tr.append(a, el('td', '', int(Math.ceil(n * 12 - 1e-6))), el('td', '', y ? int(needCalls(p, S.goal, S.reach, y, S.leave, r.com)) : 'n/a')); return tr;
  }));
  if (r.m > 0) {
    const [a, b] = range80(r.m * 12), z = none(r.m);
    $('ccLuck').textContent = 'Even with these rates exactly right, ' + (z >= 0.01 ? int(z * 100) + ' of 100 single months bring no client at all' : 'almost every month brings a client') + ', and 8 of 10 years land between ' + a + ' and ' + b
      + ' clients. It takes ' + int(callsForOne(S.reach, r.yes)) + ' calls to be 95% sure of one yes, so do not judge the plan before that.';
  } else $('ccLuck').textContent = 'No clients at these numbers, so there is no luck to measure.';
  $('ccSrc').textContent = 'Prices: ' + D.source + '. Published rates: ' + D.published.what + ' (' + D.published.source + '); those are calls to companies, not local shops. There are ' + int(D.pool) + ' numbers on the Local map: '
    + int(D.pool / S.calls) + ' weeks of calls at this pace.';
  if (scene) scene.set(r, jump);
  if (window.HUB) window.HUB.state = { yes: r.yes, m: r.m, m12: r.y[11].total, mine: r.mine };
}

/* his own record from the call app, read on this phone only */
async function mine() {
  let st = null; try { st = JSON.parse(localStorage.getItem('agency.calls.v1') || 'null'); } catch (e) { return; }
  const log = st && (st.log || st.events); if (!Array.isArray(log) || !log.length) return;
  const C = await import('../../agency/callcore.js'); const f = C.funnel(log, 0, Date.now() + 864e5); if (!f.dials) return;
  const [lo, hi] = wilson(f.closes, f.conversations), enough = f.dials >= 100 && f.conversations >= 30 && f.closes >= 1;
  $('ccMine').textContent = int(f.dials) + ' calls, ' + int(f.conversations) + ' talks, ' + int(f.closes) + ' client' + (f.closes === 1 ? '' : 's') + '. ' + (enough ? 'That is ' + one(100 * f.closes / f.conversations) + ' yes of 100 talks, but from this few the true number can be anywhere from ' + one(lo) + ' to ' + one(hi) + '.' : 'Too few to trust yet: it takes about 100 calls, 30 talks and a first client.');
  const b = $('bMine'); b.hidden = !enough;
  b.addEventListener('click', () => { S.reach = H.clamp(Math.round(100 * f.conversations / f.dials), 1, 50); S.yes = H.clamp(100 * f.closes / f.conversations, 0.5, 40); save(); show(); });
}

function wire() {
  $('ccPlans').replaceChildren(...D.plans.map((p) => { const b = el('button', '', SHORT[p.id] || p.name); b.type = 'button'; b.dataset.p = p.id; b.addEventListener('click', () => { S.plan = p.id; save(); show(); }); return b; }));
  for (const [i, k] of [['Calls', 'calls'], ['Yes', 'yes'], ['Reach', 'reach'], ['Leave', 'leave'], ['Goal', 'goal']]) $('i' + i).addEventListener('input', (e) => { S[k] = +e.target.value; save(); show(); });
  $('bCaller').addEventListener('click', () => { S.caller = !S.caller; save(); show(); });
  $('bNeed').addEventListener('click', () => { S.yes = null; save(); show(); $('iYes').focus({ preventScroll: true }); });
  $('bReset').addEventListener('click', () => { S = { ...START }; save(); show(); });
  mine().catch(() => { /* the empty text stays */ });
}

const TOP = 6.6, G1 = 4.75, G2 = 3.45, BAR = 2.05, CX = (i) => (i - 5.5) * 0.44;
boot({
  id: 'closemath', still: 5, bloom: { strength: 0.5, radius: 0.5, threshold: 0.3 },
  orbit: { yaw: 0.3, pitch: 0.2, dist: 13, minPitch: 0.02, maxPitch: 1.1, minDist: 5, maxDist: 24, drift: 0.06 },
  async data() { try { D = await json('../../nq/hubs/closemath.json'); if (!D.plans.length) throw new Error('empty'); return D; }
    catch (e) { document.body.classList.add('lc-none'); put('big', ''); put('bigK', ''); $('ccOne').textContent = 'Your prices have not reached this phone yet. Open this once with a signal and try again.'; window.HUB.ready = true; throw new Error('no signal'); } },
  text() { load(); if (D.plans.some((p) => p.id === Q.get('plan'))) S.plan = Q.get('plan'); wire(); show(true); },
  build({ lite, still, tag }) {
    const scn = new THREE.Scene(), camera = new THREE.PerspectiveCamera(34, 1, 0.1, 80), target = new THREE.Vector3(0, 2.95, 0);
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
    // a year of calls: up to 26,000 lights
    const MAX = 26000, rnd = H.rng(77), rank = new Float32Array(MAX), ang = new Float32Array(MAX * 3);
    for (let i = 0; i < MAX; i++) { ang[i * 3] = rnd() * 6.2832; ang[i * 3 + 1] = Math.sqrt(rnd()); ang[i * 3 + 2] = rnd(); }
    const g = new THREE.BufferGeometry(), pos = new Float32Array(MAX * 3);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aR', new THREE.BufferAttribute(rank, 1)); g.setAttribute('aA', new THREE.BufferAttribute(ang, 3)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 3, 0), 12);
    const U = { uT: { value: 0 }, uPx: { value: 1 }, uC: { value: new THREE.Color(0x62E59B) } };
    const pm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: U,
      vertexShader: `attribute float aR; attribute vec3 aA; uniform float uT, uPx; varying float vK; varying float vF;
        void main(){ float mo = floor(aA.z * 12.0), ph = fract(uT - aA.z); vK = aR; vec3 p; float r0 = 1.9 * aA.y, cx = cos(aA.x), sz = sin(aA.x);
          float a = ph / 0.30, b = (ph - 0.30) / 0.20, c = (ph - 0.50) / 0.22; vF = smoothstep(0.0, 0.05, ph);
          float r = mix(r0, 0.86 * aA.y, smoothstep(0.0, 1.0, clamp(a, 0.0, 1.0)));
          p = vec3(cx * r, mix(${TOP.toFixed(2)}, ${G1.toFixed(2)}, clamp(a, 0.0, 1.0)), sz * r);
          if (a > 1.0) {
            if (aR < 0.5) { float q = min(b, 1.0); p.x += cx * q * 2.3; p.z += sz * q * 2.3; p.y -= q * q * 0.9; vF = 1.0 - q; }
            else { float q = clamp(b, 0.0, 1.0); p = vec3(cx * mix(0.86, 0.34, q) * aA.y, mix(${G1.toFixed(2)}, ${G2.toFixed(2)}, q), sz * mix(0.86, 0.34, q) * aA.y);
              if (b > 1.0) { if (aR < 1.5) { float w = min(c, 1.0); p.x += cx * w * 1.3; p.z += sz * w * 1.3; p.y -= w * w * 0.8; vF = 1.0 - w; }
                else { float w = clamp(c, 0.0, 1.0); vec3 e = vec3((mo - 5.5) * 0.44, 0.1, 0.0); p = mix(p, e, w * w * (3.0 - 2.0 * w)); vF = 1.0 - smoothstep(0.9, 1.0, w); } } } }
          if (ph > 0.72) vF = 0.0;
          vec4 m = modelViewMatrix * vec4(p, 1.0); gl_PointSize = clamp(uPx * (aR < 0.5 ? 0.62 : aR < 1.5 ? 1.0 : 2.6) / -m.z, 1.0, 64.0); gl_Position = projectionMatrix * m; }`,
      fragmentShader: `uniform vec3 uC; varying float vK; varying float vF; void main(){ float d = length(gl_PointCoord - 0.5) * 2.0, a = pow(max(0.0, 1.0 - d), 1.5) * vF; if (a < 0.004) discard;
        vec3 c = vK < 0.5 ? vec3(0.42, 0.52, 0.64) : vK < 1.5 ? vec3(0.86, 0.94, 1.0) : mix(uC, vec3(1.0), 0.35); gl_FragColor = vec4(c, a * (vK < 0.5 ? 0.5 : 0.95)); }` });
    const pts = new THREE.Points(g, pm); scn.add(pts);

    // the two rings
    const ring = (r, y, c) => { const m = new THREE.Mesh(new THREE.TorusGeometry(r, 0.014, 12, 128), new THREE.MeshBasicMaterial({ color: c })); m.rotation.x = Math.PI / 2; m.position.y = y; scn.add(m); return m; };
    ring(0.95, G1, 0xB8CCE0); ring(0.44, G2, 0x62E59B);

    // twelve months
    const bg = new THREE.BoxGeometry(0.3, 1, 0.3); bg.translate(0, 0.5, 0);
    const mk = (n) => { const m = new THREE.InstancedMesh(bg.clone(), null, n); m.frustumCulled = false; return m; };
    const nA = new Float32Array(12), rep = mk(12), cap = mk(12); rep.geometry.setAttribute('aN', new THREE.InstancedBufferAttribute(nA, 1));
    rep.material = new THREE.ShaderMaterial({ uniforms: { uC: U.uC }, vertexShader: 'attribute float aN; varying float vN; varying float vY; varying float vS; void main(){ vN = aN; vY = position.y; vS = normal.y > 0.5 ? 1.25 : 0.55 + 0.45 * abs(normal.z); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }',
      fragmentShader: 'uniform vec3 uC; varying float vN; varying float vY; varying float vS; void main(){ float f = vY * vN, w = fwidth(f) * 1.2, l = (1.0 - smoothstep(w * 0.6, w * 1.6, min(fract(f), 1.0 - fract(f)))) * (1.0 - smoothstep(0.12, 0.34, w)); vec3 c = uC * (0.62 + 0.4 * vY) * vS; gl_FragColor = vec4(mix(c, c * 0.45, l), 1.0); }' });
    cap.material = new THREE.ShaderMaterial({ vertexShader: 'varying float vS; void main(){ vS = normal.y > 0.5 ? 1.0 : 0.5 + 0.3 * abs(normal.z); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }', fragmentShader: 'varying float vS; void main(){ gl_FragColor = vec4(vec3(0.50, 0.62, 0.72) * vS * 0.62, 1.0); }' });
    scn.add(rep, cap);
    const line = (a, c, o) => { const q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); const l = new THREE.LineSegments(q, new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: o })); scn.add(l); return l; };
    const fl = []; for (let i = 0; i <= 12; i++) fl.push(CX(i) - 0.22, 0, -0.32, CX(i) - 0.22, 0, 0.32); fl.push(-2.64, 0, -0.32, 2.64, 0, -0.32, -2.64, 0, 0.32, 2.64, 0, 0.32); line(fl, 0x5A6B7A, 0.5);
    const goal = line([-2.64, 0, -0.32, 2.64, 0, -0.32, -2.64, 0, 0.32, 2.64, 0, 0.32, -2.64, 0, -0.32, -2.64, 0, 0.32, 2.64, 0, -0.32, 2.64, 0, 0.32], 0xFFFFFF, 0.8);

    const T = { ans: { el: tag('', '#DCEBFA'), p: new THREE.Vector3(0.95, G1, 0) }, yes: { el: tag('', '#62E59B'), p: new THREE.Vector3(0.44, G2, 0) }, all: { el: tag('', '#8FA3B8'), p: new THREE.Vector3(0.4, TOP - 0.1, 0) }, m12: { el: tag('', '#62E59B', 'r'), p: new THREE.Vector3(CX(11), 1, 0) }, goal: { el: tag('', '#FFFFFF'), p: new THREE.Vector3(-2.64, 1, 0.32) },
      cap: { el: tag('', '#9DB4C6'), p: new THREE.Vector3(CX(0) - 0.15, -0.3, 0.4) }, rep: { el: tag('', '#62E59B', 'r'), p: new THREE.Vector3(CX(11) + 0.15, -0.3, 0.4) } };
    const label = (k, b, s) => { T[k].el.firstChild.replaceChildren(el('b', '', b), document.createTextNode(' ' + s)); T[k].w = null; };
    const cur = Array.from({ length: 12 }, () => [0, 0, 0]), to = Array.from({ length: 12 }, () => [0, 0, 0]); let gl = 1, gt = 1, live = true;
    const M = new THREE.Matrix4();
    const lay = () => {
      for (let i = 0; i < 12; i++) {
        const [a, b, n] = cur[i]; M.makeScale(1, Math.max(a, 1e-4), 1); M.setPosition(CX(i), 0, 0); rep.setMatrixAt(i, M); nA[i] = n;
        M.makeScale(1, Math.max(b, 1e-4), 1); M.setPosition(CX(i), a + (b > 0.02 ? 0.02 : 0), 0); cap.setMatrixAt(i, M);
      }
      rep.instanceMatrix.needsUpdate = cap.instanceMatrix.needsUpdate = true; rep.geometry.attributes.aN.needsUpdate = true;
      goal.position.y = gl; T.goal.p.y = gl; T.m12.p.y = cur[11][0] + cur[11][1] + 0.32;
    };
    scene = {
      set(r, jump) {
        const n = Math.min(MAX, Math.round(S.calls * 52)), ta = Math.round(n * S.reach / 100), yn = r.can ? Math.min(ta, Math.round(r.m * 12)) : 0;
        // who answers and who says yes, spread evenly through the year; counts are exact, places are shuffled with a fixed seed
        rank.fill(0, 0, n); const step = n / Math.max(1, ta); for (let i = 0; i < ta; i++) rank[Math.min(n - 1, Math.floor(i * step))] = 1;
        for (let i = 0; i < yn; i++) { const j = Math.min(n - 1, Math.floor(Math.floor((i + 0.5) * ta / yn) * step)); rank[j] = 2; ang[j * 3 + 2] = (i + 0.5) / yn; }
        g.attributes.aR.needsUpdate = g.attributes.aA.needsUpdate = true; g.setDrawRange(0, n);
        const top = Math.max(S.goal, ...r.y.map((q) => q.total), 1), k = BAR / top;
        r.y.forEach((q, i) => { to[i][0] = q.repeat * k; to[i][1] = Math.max(0, (q.once - q.cost) * k); to[i][2] = q.active; }); gt = S.goal * k; live = true;
        if (jump || still || calm) { to.forEach((v, i) => { cur[i][0] = v[0]; cur[i][1] = v[1]; cur[i][2] = v[2]; }); gl = gt; lay(); }
        label('all', int(S.calls * 52), 'calls a year'); label('ans', int(ta), 'answer'); label('yes', int(yn), yn === 1 ? 'yes' : 'say yes'); label('m12', usd(r.y[11].total), 'month 12'); label('goal', usd(S.goal), 'goal');
        label('cap', usd(r.y[0].once - r.y[0].cost), 'one time'); label('rep', usd(r.y[11].repeat), 'every month'); T.cap.hide = !r.can || !r.P.setup; T.rep.hide = !r.can;
        T.goal.hide = !r.mine || Math.abs(r.y[11].total - S.goal) < S.goal * 0.12;
      },
    };
    scene.set(R, still || Q.get('intro') === '0' || !!(window.OlyOnce && window.OlyOnce.instant)); lay();
    return {
      scene: scn, camera, target, tags: Object.values(T), frame: { w: 2.8, h: 3.85 },
      resize(w, h, dpr) { U.uPx.value = h * dpr * (lite ? 0.075 : 0.085); },
      update(t, dt) {
        U.uT.value = still ? 0.42 : t / (calm ? 90 : 22) + 0.42;
        if (!live) return; let far = 0; const q = dt ? 1 - Math.exp(-dt * 7) : 1;
        for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) { const d = to[i][j] - cur[i][j]; cur[i][j] += d * q; far = Math.max(far, Math.abs(d)); }
        gl += (gt - gl) * q; if (far < 0.001) { live = false; to.forEach((v, i) => { cur[i] = [...v]; }); gl = gt; } lay();
      },
    };
  },
});
