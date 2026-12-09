// DASH v7 lane "worlds" (2026-12-03): WORLDS, the accounts as planets in orbit around the NQ world.
//   size = the balance (NinjaTrader's balance: start + profit; a funded account's label still shows MFFU's number from $0),
//   the ring around a planet = the drawdown room left (green > half, gold, red < a quarter), moons = payouts taken,
//   glow = the bot's state (gold ARMED, mint ON, none OFF / not reported). Tap a planet (or its chip) -> a holo sheet with its real numbers and their age.
// Data: the SAME model as the Accounts wall (NQX.accounts.build over NQX.accounts.load, lane accounts): this lane forks no maths.
// The NQ world in the middle = the last real NQ price from the chart lane's bars (x-worlds-land.js), with its age; none -> "—".
// 3D through the ONE shared engine (NQX.gl.view, lane gl); no WebGL / low power / reduced motion -> an SVG poster of the same orbits.
// Privacy: lane names only (no ids, no last digits, no person), BLITZ / acctc / acctrb never enter. Text only via textContent. Sends nothing.
// API: window.NQX.worlds.mount(el, ctx) -> { refresh(), model(), destroy() }; ctx = { base?, demo?, feed? } (as NQX.accounts.mount).
import * as LAND from './x-worlds-landm.js?v=7';

const NS = (window.NQX = window.NQX || {});
const HIDE = /blitz|acctc|acctrb/i;
const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const arr = (x) => (Array.isArray(x) ? x : []);
const num = (v) => (v === null || v === undefined || v === '' || !Number.isFinite(+v) ? null : +v);
const DASH = '—';
const holo = (node, z) => { try { if (NS.design && typeof NS.design.holo === 'function') NS.design.holo(node, { z }); } catch (_) { /* plain glass stays */ } };
const decode = (n, t) => { try { if (NS.design && typeof NS.design.decode === 'function' && !(NS.design.reduced && NS.design.reduced())) NS.design.decode(n, t); } catch (_) { /* plain text stays */ } };
const COL = { violet: '#9d59ee', deep: '#3e255e', mid: '#4d2e76', gold: '#f1c14b', mint: '#77db89', red: '#ff4d6a', white: '#f6f1ff', mute: '#a89cc0' };
const LVL = { ok: COL.mint, warn: COL.gold, bad: COL.red };
const usd = (v, sign) => { const x = num(v); if (x === null) return DASH; const a = Math.round(Math.abs(x)).toLocaleString('en-US'); return (x < 0 ? '-' : sign && x > 0 ? '+' : '') + '$' + a; };
const ago = (s) => { const v = num(s); if (v === null) return DASH; if (v < 90) return 'just now'; if (v < 3600) return Math.round(v / 60) + 'm ago'; if (v < 86400 * 2) return Math.round(v / 3600) + 'h ago'; return Math.round(v / 86400) + 'd ago'; };
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; };
const SVGNS = 'http://www.w3.org/2000/svg';
const COST = { max: 0, frames: 0 };   // the planets' own update cost per frame (ms), for the budget test
const sv = (tag, a) => { const e = document.createElementNS(SVGNS, tag); for (const k in a || {}) e.setAttribute(k, String(a[k])); return e; };

// ------------------------------------------------------------------------------------------------ the model (pure)
/** payouts taken per account: the payout coach's count, else the PC's tracker (mf f.pn); an eval has none (0) by MFFU's rules; unknown = null */
function payoutsOf(T, src) {
  const co = T.pay && T.pay.coach ? num(T.pay.coach.payouts_n) : null;
  if (co !== null) return co;
  if (!T.funded) return 0;
  const lite = isObj(src) && isObj(src.lite) ? src.lite : null, biz = isObj(src) && isObj(src.biz) ? src.biz : null;
  const b = biz ? arr(biz.accounts).find((x) => isObj(x) && x.key === T.key) : null;
  const ids = (b ? arr(b.pc).map(String) : []).concat(T.key === 'atlas' ? ['atlas', 'acct_b'] : []);
  const row = lite && isObj(lite.mf) ? arr(lite.mf.a).find((r) => isObj(r) && ids.includes(String(r.id))) : null;
  return row && isObj(row.f) ? num(row.f.pn) : null;
}
/** wall model (NQX.accounts.build) -> planets. Size: NinjaTrader's balance against a 50K (a 25K = half a 50K; a funded account = start + MFFU profit). */
export function planets(W, src) {
  const tiles = arr(W && W.tiles).filter((T) => isObj(T) && !HIDE.test(`${T.key} ${T.name}`));
  return tiles.map((T, i) => {
    const start = num(T.G && T.G.start), prof = num(T.profit), bal = num(T.balanceN);
    const nt = T.funded ? (start !== null && prof !== null ? start + prof : null) : bal;
    const size = nt === null ? null : Math.max(0.4, Math.min(1.2, Math.max(0, nt) / 50000));
    const rf = num(T.room && T.room.frac), roomLvl = rf === null ? 'none' : rf > 0.5 ? 'ok' : rf > 0.25 ? 'warn' : 'bad';
    const moons = payoutsOf(T, src);
    return {
      key: T.key, name: T.name, i, stage: T.stage, stageText: T.stageText, funded: !!T.funded, has: !!T.has,
      bal: { usd: T.funded ? prof : bal, text: T.funded ? usd(prof) : usd(bal), sub: T.balanceSub || '' }, size,
      room: { frac: rf === null ? null : Math.max(0, Math.min(1, rf)), usd: num(T.room && T.room.usd), of: T.room && T.room.of, lvl: roomLvl, note: (T.room && T.room.note) || '' },
      moons, armed: T.armed ? T.armed.state : 'unknown', armedText: T.armed ? T.armed.text : 'NOT REPORTED',
      today: T.today ? T.today.usd : null,
      goal: T.ring ? { big: T.ring.big === '-' ? DASH : T.ring.big, unit: T.ring.unit || '', pct: num(T.ring.pct), sub: T.ring.sub || '' } : null,
      age: T.source ? { text: T.source.age, lvl: T.source.lvl, s: num(T.source.ageS), from: T.source.text } : { text: 'not reported', lvl: 'none', s: null, from: '' },
      clock: T.clock ? T.clock.text : '',
    };
  });
}

/** accounts lane's frozen snapshot (dash7-accounts NQX.accounts.snapshot) -> the same planets. Preferred over build when present. */
export function planetsFromSnap(S) {
  return arr(S && S.accounts).filter((a) => isObj(a) && !HIDE.test(`${a.key} ${a.name}`)).map((a, i) => {
    const start = num(a.start) || (/50\s*K/i.test(`${a.plan || ''} ${a.name || ''}`) ? 50000 : 25000), bal = a.has ? num(a.balance) : null;
    const nt = bal === null ? null : a.funded ? start + bal : bal;
    const R = isObj(a.room) ? a.room : {}, rf = num(R.pct) === null ? null : Math.max(0, Math.min(1, num(R.pct) / 100));
    const pr = isObj(a.progress) ? a.progress : null, ageS = num(a.ageS);
    const stageText = { passed: 'PASSED', ready: 'PAYOUT READY', funded: 'FUNDED', eval: 'EVAL' }[a.stage] || '';
    return {
      key: a.key, name: a.name, i, stage: a.stage, stageText, funded: !!a.funded, has: !!a.has,
      bal: { usd: bal, text: usd(bal), sub: a.funded ? 'MFFU profit (from $0)' : `start ${usd(start)}` },
      size: nt === null ? null : Math.max(0.4, Math.min(1.2, Math.max(0, nt) / 50000)),
      room: { frac: rf, usd: num(R.usd), of: num(R.of) === null ? '' : usd(R.of), lvl: R.lvl || 'none', note: '' },
      moons: isObj(a.payouts) ? num(a.payouts.n) : null, armed: a.armed || 'unknown',
      armedText: { armed: 'ARMED', on: 'ON', off: 'OFF' }[a.armed] || 'NOT REPORTED', today: num(a.today),
      goal: pr ? { big: num(pr.toGo) === null ? DASH : num(pr.toGo) <= 0 ? 'Ready' : usd(pr.toGo), unit: pr.label || '', pct: num(pr.pct),
        sub: pr.then && num(pr.then.ask) !== null ? `then ${usd(pr.then.ask)} at ${usd(pr.then.at)}` : '' } : null,
      age: { text: ageS === null ? 'not reported' : ago(ageS), lvl: ageS === null ? 'none' : ageS > 7200 ? 'bad' : ageS > 1800 ? 'warn' : 'ok', s: ageS,
        from: { nt: 'NinjaTrader', bot: 'Bot ledger', pc: 'PC report' }[a.source] || 'No PC numbers' },
      clock: '',
    };
  });
}

// ------------------------------------------------------------------------------------------------ data
const REL = (b, p) => new URL(p, b).href;
export async function accountsApi(base) {
  if (NS.accounts && typeof NS.accounts.build === 'function' && typeof NS.accounts.load === 'function') return NS.accounts;
  try { await import(REL(base, './x-accounts.js?v=50')); } catch (_) { /* below */ }
  return NS.accounts && NS.accounts.build ? NS.accounts : null;
}
export function loadScript(src, ok) {
  return new Promise((res) => { if (ok()) { res(); return; } const s = document.createElement('script'); s.src = src; s.defer = true; s.onload = s.onerror = () => res(); document.head.appendChild(s); setTimeout(res, 4000); });
}

// ------------------------------------------------------------------------------------------------ the holo sheet
/** the accounts as planets for another view (NQ City districts): { PL, demo } | null; same reads as Worlds (snapshot, else build) */
export async function accountsPlanets(base, o) {
  const O = isObj(o) ? o : {}; let demo = !!O.demo;
  await Promise.all([loadScript(REL(base, '../pc_feed.js?v=n12'), () => !!window.PC_FEED), loadScript(REL(base, '../business/payoutcoach.js?v=4'), () => !!window.PAYOUT_COACH)]);
  const A = await accountsApi(base); if (!A) return null;
  const t = Date.now() / 1000;
  if (typeof A.snapshot === 'function') {
    let S = null; try { S = await A.snapshot(base, t, { demo }); } catch (_) { S = null; }
    if (S && !demo && !arr(S.accounts).length) { demo = true; try { S = await A.snapshot(base, t, { demo: true }); } catch (_) { S = null; } }
    if (S) return { PL: planetsFromSnap(S), demo: demo || !!S.demo };
  }
  let src = null, W = null;
  if (!demo) { try { src = await A.load(base, O.feed); W = A.build(src, t); } catch (_) { W = null; } }
  if (demo || !W || !W.tiles.length) { demo = true; src = A.demoFeed(t); W = A.build(src, t); }
  return { PL: planets(W, src), demo };
}

export function rows(P, demo) {
  const R = [
    ['Balance', P.bal.text, P.bal.sub],
    ['Drawdown room left', P.room.usd === null ? DASH : usd(P.room.usd), P.room.frac === null ? (P.room.note || 'not reported') : `${Math.round(P.room.frac * 100)}% of ${P.room.of || 'the max loss'} left`],
    ['Today', P.today === null ? DASH : usd(P.today, true), ''],
    [P.funded ? 'To the payout' : 'To pass', P.goal ? P.goal.big : DASH, P.goal ? [P.goal.unit, P.goal.pct === null ? '' : P.goal.pct + '%'].filter(Boolean).join(' · ') : ''],
    ['Payouts taken', P.moons === null ? DASH : String(P.moons), P.funded ? 'one moon each' : 'evals take none'],
    ['Bot', P.armedText, ''],
  ];
  const box = el('div', 'xw-rows');
  for (const [k, v, s] of R) {
    const r = el('div', 'xw-row'); r.appendChild(el('span', 'xw-k', k));
    const vv = el('b', 'xw-v', v); decode(vv, v); r.appendChild(vv); if (s) r.appendChild(el('small', 'xw-s', s)); box.appendChild(r);
  }
  const age = el('p', 'xw-age'); age.dataset.lvl = demo ? 'demo' : P.age.lvl;
  age.textContent = demo ? 'DEMO · example numbers, not your accounts' : `${P.age.from || 'Source'} · ${P.age.text}`;
  const out = [age, box];
  if (P.goal && P.goal.sub) out.push(el('p', 'xw-note', P.goal.sub));
  if (P.clock) out.push(el('p', 'xw-note', `7-day rule: ${P.clock}`));
  return out;
}
export function makeSheet() {
  const D = NS.design && NS.design.sheet ? NS.design : null;
  if (D) { const s = D.sheet({ title: '' }); s.el.classList.add('xw-sheet'); return { open(title, nodes) { const t = s.el.querySelector('.x-sheet__title'); if (t) t.textContent = title; s.body.textContent = ''; nodes.forEach((n) => s.body.appendChild(n)); s.open(); }, close() { s.close(); }, el: s.el }; }
  // stand-in when the design kit is missing: a plain dialog (never blank)
  const back = el('div', 'xw-back'), sh = el('div', 'xw-sheet xw-plain'); sh.setAttribute('role', 'dialog'); sh.setAttribute('aria-modal', 'true');
  const h = el('h2', 'xw-h'), body = el('div');
  const x = NS.design && typeof NS.design.ibtn === 'function' ? NS.design.ibtn('close', 'Close', () => {}) : el('button', 'xw-x', '✕');
  x.classList.add('xw-x'); x.type = 'button'; x.setAttribute('aria-label', 'Close');
  sh.append(h, x, body); back.hidden = sh.hidden = true; document.body.append(back, sh);
  const close = () => { back.hidden = sh.hidden = true; };
  back.addEventListener('click', close); x.addEventListener('click', close);
  return { open(title, nodes) { h.textContent = title; body.textContent = ''; nodes.forEach((n) => body.appendChild(n)); back.hidden = sh.hidden = false; x.focus(); }, close, el: sh };
}

// ------------------------------------------------------------------------------------------------ the orbits (shared by 3D and the poster)
function orbitOf(i, n) { const a = 1.25 + i * (n > 4 ? 0.42 : 0.55); return { a, b: a * 0.78, speed: 0.05 / Math.pow(a, 1.5), phase: i * (Math.PI * 2 / Math.max(1, n)) + 0.5 }; }
const glowOf = (s) => (s === 'armed' ? COL.gold : s === 'on' ? COL.mint : null);

/** the SVG poster: the same orbits, still (3D off / before the first frame) */
function poster(svgHost, PL, nq) {
  svgHost.textContent = '';
  const W = 360, H = 300, cx = W / 2, cy = H / 2 - 4, k = 52, n = PL.length;
  const s = sv('svg', { viewBox: `0 0 ${W} ${H}`, class: 'xw-svg', role: 'img', 'aria-label': `The NQ world with ${n} account planet${n === 1 ? '' : 's'}` });
  const defs = sv('defs'); const g = sv('radialGradient', { id: 'xwCore' }); g.append(sv('stop', { offset: '0', 'stop-color': '#f6f1ff' }), sv('stop', { offset: '.35', 'stop-color': COL.violet }), sv('stop', { offset: '1', 'stop-color': COL.deep, 'stop-opacity': '0' }));
  const lit = sv('radialGradient', { id: 'xwLit', cx: '.35', cy: '.3', r: '.75' });
  lit.append(sv('stop', { offset: '0', 'stop-color': '#e9d8ff' }), sv('stop', { offset: '.35', 'stop-color': COL.violet }), sv('stop', { offset: '.8', 'stop-color': '#2a1450' }), sv('stop', { offset: '1', 'stop-color': '#0b0616' }));
  defs.append(g, lit); s.appendChild(defs);
  PL.forEach((P, i) => { const o = orbitOf(i, n); s.appendChild(sv('ellipse', { cx, cy, rx: o.a * k, ry: o.b * k, fill: 'none', stroke: COL.mid, 'stroke-width': 1, 'stroke-dasharray': '2 5', opacity: '.8' })); });
  s.appendChild(sv('circle', { cx, cy, r: 46, fill: 'url(#xwCore)', opacity: '.55' }));
  s.appendChild(sv('circle', { cx, cy, r: 20, fill: '#120a22', stroke: COL.violet, 'stroke-width': 1.5 }));
  const t = sv('text', { x: cx, y: cy + 4, 'text-anchor': 'middle', class: 'xw-svg-nq' }); t.textContent = 'NQ'; s.appendChild(t);
  PL.forEach((P, i) => {
    const o = orbitOf(i, n), ang = o.phase, x = cx + Math.cos(ang) * o.a * k, y = cy + Math.sin(ang) * o.b * k, r = 7 + 14 * (P.size || 0.5);
    const gl = glowOf(P.armed); if (gl) s.appendChild(sv('circle', { cx: x, cy: y, r: r + 9, fill: gl, opacity: '.18' }));
    const C = 2 * Math.PI * (r + 5), f = P.room.frac;
    s.appendChild(sv('circle', { cx: x, cy: y, r: r + 5, fill: 'none', stroke: COL.deep, 'stroke-width': 2.5 }));
    if (f !== null) s.appendChild(sv('circle', { cx: x, cy: y, r: r + 5, fill: 'none', stroke: LVL[P.room.lvl] || COL.mute, 'stroke-width': 2.5, 'stroke-linecap': 'round',
      'stroke-dasharray': `${(C * f).toFixed(1)} ${C.toFixed(1)}`, transform: `rotate(-90 ${x} ${y})` }));
    s.appendChild(sv('circle', { cx: x, cy: y, r, fill: P.size === null ? '#1d1233' : 'url(#xwLit)', stroke: glowOf(P.armed) || COL.violet, 'stroke-width': 1.2, 'stroke-opacity': '.8', 'stroke-dasharray': P.size === null ? '3 3' : '' }));
    for (let m = 0; m < Math.min(5, P.moons || 0); m += 1) { const ma = m * 1.25 - 0.6; s.appendChild(sv('circle', { cx: x + Math.cos(ma) * (r + 12), cy: y + Math.sin(ma) * (r + 12), r: 2.6, fill: COL.gold })); }
    const lb = sv('text', { x, y: y + r + 18, 'text-anchor': 'middle', class: 'xw-svg-l' }); lb.textContent = P.name; s.appendChild(lb);
  });
  svgHost.appendChild(s);
  return s;
}

// ------------------------------------------------------------------------------------------------ the 3D scene
const PLANET_V = 'varying vec3 vN; varying vec3 vP; void main(){ vN = normalize(normalMatrix * normal); vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const PLANET_F = 'uniform vec3 uC; uniform vec3 uRim; uniform vec3 uL; uniform float uR; uniform float uT; varying vec3 vN; varying vec3 vP;'
  + 'void main(){ vec3 n = normalize(vN); float lam = max(dot(n, normalize(uL)), 0.0); float term = smoothstep(-0.05, 0.35, dot(n, normalize(uL)));'
  + ' float bands = 0.5 + 0.5 * sin(vP.y / uR * 9.0 + sin(vP.x / uR * 3.0 + uT * 0.2) * 1.2);'
  + ' vec3 col = uC * (0.06 + 1.05 * lam) * (0.82 + 0.3 * bands) + uC * 0.25 * term;'
  + ' float fr = pow(1.0 - max(n.z, 0.0), 2.6); col += uRim * fr * 1.1;'
  + ' gl_FragColor = vec4(col, 1.0); }';
/** a label plate: name over $ on a dark rounded backing (mono $), drawn once into a canvas sprite */
export function plate(T, name, val, valCol) {
  const c = document.createElement('canvas'), x = c.getContext('2d'), W = 300, H = 112; c.width = W; c.height = H;
  x.fillStyle = 'rgba(10,6,20,.82)'; x.strokeStyle = 'rgba(157,89,238,.75)'; x.lineWidth = 3;
  const rr = 22; x.beginPath(); x.moveTo(rr, 2); x.arcTo(W - 2, 2, W - 2, H - 2, rr); x.arcTo(W - 2, H - 2, 2, H - 2, rr); x.arcTo(2, H - 2, 2, 2, rr); x.arcTo(2, 2, W - 2, 2, rr); x.closePath(); x.fill(); x.stroke();
  x.textAlign = 'center'; x.textBaseline = 'middle';
  x.fillStyle = '#f6f1ff'; x.font = "700 34px 'Space Grotesk', system-ui, sans-serif"; x.fillText(name, W / 2, 36, W - 24);
  x.fillStyle = valCol; x.font = "700 36px 'JetBrains Mono', ui-monospace, Menlo, monospace"; x.fillText(val, W / 2, 78, W - 24);
  const tex = new T.CanvasTexture(c); tex.minFilter = T.LinearFilter; tex.generateMipmaps = false;
  const sp = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false }));
  sp.renderOrder = 20; sp.scale.set(1.25, 1.25 * H / W, 1); return sp;
}
function scene3d(view, PL, nqText, onPick) {
  const G = NS.gl; if (!G || typeof G.view !== 'function') return null;
  const pts = [];   // projected planet positions for taps: {x, y, r, i}
  const v = G.view(view, (c) => {
    const T = c.THREE, h = c.h, S = c.scene, cam = c.camera;
    cam.position.set(0, 3.6, 8.2); cam.lookAt(0, -0.15, 0);
    const root = new T.Group(); S.add(root);
    // the NQ world: a dark core, a violet holo shell (lat/long lines), a gold glow, the label
    const core = new T.Mesh(new T.SphereGeometry(0.66, 40, 28), new T.MeshBasicMaterial({ color: 0x0b0616 }));
    const shell = new T.Mesh(new T.SphereGeometry(0.7, 40, 28), h.glowMat('violet', { power: 2.0, intensity: 1.8 }));
    const wire = new T.LineSegments(new T.WireframeGeometry(new T.SphereGeometry(0.72, 14, 9)), new T.LineBasicMaterial({ color: h.color('violetMid'), transparent: true, opacity: 0.35, depthWrite: false }));
    const halo = h.glowSprite('violet', 4.6); halo.material.opacity = 0.7; const halo2 = h.glowSprite('gold', 2.2); halo2.material.opacity = 0.25; root.add(halo2);
    const nqL = h.textSprite('NQ', { height: 0.36, color: 'gold', weight: 800 }); nqL.position.set(0, 0.02, 0.95);
    root.add(halo, core, shell, wire, nqL);
    // orbits + planets
    const n = PL.length, P3 = [];
    PL.forEach((P, i) => {
      const o = orbitOf(i, n), curve = new T.EllipseCurve(0, 0, o.a, o.b, 0, Math.PI * 2);
      const line = new T.LineLoop(new T.BufferGeometry().setFromPoints(curve.getPoints(128).map((p) => new T.Vector3(p.x, 0, p.y))),
        new T.LineBasicMaterial({ color: h.color('violetMid'), transparent: true, opacity: 0.7, depthWrite: false }));
      root.add(line);
      const g = new T.Group(), r = 0.13 + 0.38 * (P.size || 0.5);
      const stc = P.armed === 'armed' ? 'gold' : P.armed === 'on' ? 'mint' : 'violet';
      const mat = new T.ShaderMaterial({ vertexShader: PLANET_V, fragmentShader: PLANET_F,
        uniforms: { uC: { value: h.color('violet') }, uRim: { value: h.color(stc) }, uL: { value: new T.Vector3(-0.6, 0.7, 0.5) }, uR: { value: r }, uT: { value: 0 } } });
      const body = new T.Mesh(new T.SphereGeometry(r, 40, 28), mat);
      const rim = new T.Mesh(new T.SphereGeometry(r * 1.08, 32, 20), h.glowMat(stc, { power: 3.0, intensity: 0.9 }));
      g.add(body, rim);
      const gc = glowOf(P.armed); let glow = null;
      if (gc) { glow = h.glowSprite(gc, r * 6); glow.material.opacity = 0.5; g.add(glow); }
      const ring = h.ringGauge({ radius: r * 1.75, tube: 0.026, color: P.room.lvl === 'ok' ? 'mint' : P.room.lvl === 'warn' ? 'gold' : P.room.lvl === 'bad' ? 'red' : 'violetMid' });
      if (P.room.frac !== null) ring.set(P.room.frac); ring.rotation.set(-1.2, 0.25, 0); g.add(ring);   // a tilted Saturn ring: lit = room left, the gap = room used
      const moons = [];
      for (let m = 0; m < Math.min(5, P.moons || 0); m += 1) { const mo = new T.Mesh(new T.SphereGeometry(0.045, 12, 8), new T.MeshBasicMaterial({ color: h.color('gold') })); g.add(mo); moons.push(mo); }
      const lab = plate(T, P.name, P.bal.usd === null ? 'not reported' : P.bal.text, P.bal.usd === null ? COL.mute : P.funded ? COL.gold : COL.mint); root.add(g, lab);
      const lead = new T.Line(new T.BufferGeometry().setFromPoints([new T.Vector3(), new T.Vector3()]), new T.LineBasicMaterial({ color: h.color('violet'), transparent: true, opacity: 0.6, depthTest: false }));
      lead.renderOrder = 19; lead.frustumCulled = false; root.add(lead);
      P3.push({ g, o, r, ring, moons, glow, P, mat, lab, lead, ang: o.phase });
    });
    const tmp = new T.Vector3();
    return {
      update(dt, t) {
        const t0 = performance.now();
        shell.rotation.y += dt * 0.12; wire.rotation.y -= dt * 0.05; halo.material.opacity = 0.45 + 0.1 * Math.sin(t * 0.9);
        pts.length = 0;
        const w = view.clientWidth, hh = view.clientHeight;
        for (const q of P3) {
          q.ang += dt * q.o.speed;
          q.g.position.set(Math.cos(q.ang) * q.o.a, 0, Math.sin(q.ang) * q.o.b);
          q.mat.uniforms.uT.value = t;
          // the plate sits outside the orbit, away from the NQ world, joined by a leader line
          // the plate floats over its planet, pulled a little toward the middle so it never leaves the card
          q.lab.position.set(q.g.position.x * 0.8, q.r * 1.9 + 0.5, q.g.position.z * 0.8 - q.r * 1.2 - 0.35);
          const lp = q.lead.geometry.attributes.position; lp.setXYZ(0, q.g.position.x, q.r * 1.05, q.g.position.z); lp.setXYZ(1, q.lab.position.x, q.lab.position.y - 0.2, q.lab.position.z); lp.needsUpdate = true;
          q.moons.forEach((m, k) => { const a = t * (0.9 + k * 0.15) + k * 1.26; m.position.set(Math.cos(a) * q.r * 2.2, Math.sin(a * 0.7) * q.r * 0.4, Math.sin(a) * q.r * 2.2); });
          if (q.glow) q.glow.material.opacity = 0.38 + 0.14 * Math.sin(t * 2 + q.o.phase);
          tmp.copy(q.g.position).project(cam);
          pts.push({ x: (tmp.x + 1) / 2 * w, y: (1 - tmp.y) / 2 * hh, r: Math.max(26, q.r * hh * 0.28), i: q.P.i });
          tmp.copy(q.lab.position).project(cam); pts.push({ x: (tmp.x + 1) / 2 * w, y: (1 - tmp.y) / 2 * hh, r: 30, i: q.P.i });   // the plate taps too
        }
        const ms = performance.now() - t0; COST.frames += 1; if (ms > COST.max) COST.max = ms;   // motion: this lane's own per-frame cost
      },
      resize(w, hh) {   // fit the outer orbit (+ a planet and its label) to the width: tan(17.5 deg) = 0.315
        const R = orbitOf(n - 1, n).a + 0.45, d = Math.max(4.5, R / (0.315 * Math.max(0.3, Math.min(1.4, w / hh))) * 0.8);
        cam.position.set(0, d * 0.98, d * 0.5); cam.lookAt(0, 0, -0.75);   // the system sits in the middle of the card
      },
    };
  }, { host: view.closest('.xw-stage') || view, poster: () => () => {}, still: false });
  const tap = (e) => {
    const b = view.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
    let best = null, bd = Infinity; for (const p of pts) { const d = Math.hypot(p.x - x, p.y - y); if (d < p.r + 14 && d < bd) { bd = d; best = p; } }
    if (best) onPick(best.i);
  };
  view.addEventListener('click', tap);
  return { v, destroy() { view.removeEventListener('click', tap); try { v.remove(); } catch (_) { /* gone */ } } };
}

// ------------------------------------------------------------------------------------------------ mount
export function mount(host, ctx) {
  const C = isObj(ctx) ? ctx : {}, base = C.base ? new URL(C.base, location.href).href : new URL('./', import.meta.url).href;
  host.classList.add('xw', 'x-root'); host.textContent = '';
  const head = el('div', 'xw-head'); const h2 = el('h2', 'xw-title', 'Worlds'); const st = el('span', 'xw-chip', 'loading');
  head.append(h2, st);
  const stage = el('div', 'xw-stage'); const view = el('div', 'xw-view'); const post = el('div', 'xw-poster');
  view.setAttribute('aria-hidden', 'true'); stage.append(post, view);
  const bar = el('div', 'xw-bar'), nqLine = el('span', 'xw-nq', `NQ ${DASH}`), info = el('button', 'xw-info', 'i');
  info.type = 'button'; info.setAttribute('aria-expanded', 'false'); info.setAttribute('aria-label', 'What the worlds and the landscape show');
  const more = el('div', 'xw-more'); more.hidden = true; const landLine = el('p', 'xw-more-p', '');
  bar.append(nqLine, info);
  info.addEventListener('click', () => { more.hidden = !more.hidden; info.setAttribute('aria-expanded', String(!more.hidden)); });
  const list = el('div', 'xw-list'); list.setAttribute('role', 'list');
  const legend = el('p', 'xw-legend', 'Size = account size · ring = drawdown room left · moons = payouts · glow = bot armed');
  more.append(landLine, legend);
  host.append(head, bar, more, stage, list);
  holo(stage, 2);
  let alive = true, demo = !!C.demo, PL = [], s3 = null, sheet = null, timer = 0, sig = '', W = null, tries = 0;
  const again = () => { if (alive && !PL.some((P) => P.bal.usd !== null) && tries < 6) { tries += 1; setTimeout(refresh, 2500); } };   // no numbers yet: the feed helpers were slow

  const nqText = () => { const L = LAND.state(); return L.last ? `${L.last.px.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} · ${ago(Date.now() / 1000 - L.last.t)}` : DASH; };
  const landWords = () => {
    const L = LAND.state();
    const where = L.src === 'file' ? `the ${L.session.slice(5)} session (futures file)` : 'the last session';
    nqLine.textContent = L.last ? `NQ ${nqText()}${L.last.src === 'pc' ? ' · PC' : L.last.src === 'file' ? ' · file' : ''}${L.demo ? ' · DEMO' : ''}` : `NQ ${DASH}`;
    landLine.textContent = L.last ? `Background ridges = ${L.n} five-minute bars of ${where}; ${L.act ? 'the glowing river = bar volume' : 'no volume from the PC yet, so no river'}.` : 'No NQ bars yet: the ridges stay flat.';
  };
  const pick = (i) => {
    const P = PL[i]; if (!P) return;
    if (!sheet) sheet = makeSheet();
    sheet.open(P.name + (P.stageText ? ' · ' + P.stageText : ''), rows(P, demo));
  };
  const drawList = () => {
    list.textContent = '';
    PL.forEach((P) => {
      const b = el('button', 'xw-planet'); b.type = 'button'; b.setAttribute('role', 'listitem'); b.dataset.key = P.key; b.dataset.armed = P.armed;
      const dot = el('i', 'xw-dot'); dot.dataset.lvl = P.room.lvl;
      const nm = el('span', 'xw-pn', P.name), v = el('b', 'xw-pv', P.bal.text); decode(v, P.bal.text); const rm = el('small', 'xw-pr', P.room.frac === null ? `room ${DASH}` : `room ${Math.round(P.room.frac * 100)}%`);
      b.append(dot, nm, v, rm);
      try {   // design v7: the shared age chip from the account's report time (DEMO in demo)
        if (NS.design && typeof NS.design.age === 'function') {
          const ts = P.age.s === null ? null : Date.now() - P.age.s * 1000, a = NS.design.age(ts, { fresh: 120, stale: 1800, demo });
          const n = a && a.el ? a.el : a; if (n && n.nodeType === 1) { n.classList.add('xw-pa'); b.appendChild(n); }
        }
      } catch (_) { /* no chip: the sheet still says the age */ } b.setAttribute('aria-label', `${P.name}: ${P.bal.text}, ${rm.textContent}, ${P.armedText}. Open its numbers`);
      b.addEventListener('click', () => pick(P.i)); list.appendChild(b); holo(b, 1);
    });
  };
  const draw = () => {
    const nsig = JSON.stringify(PL.map((P) => [P.key, P.bal.text, P.room.frac, P.moons, P.armed, P.size]));
    st.textContent = demo ? 'DEMO' : PL.length ? `${PL.length} worlds · ${PL[0].age.text}` : DASH;
    st.dataset.lvl = demo ? 'demo' : PL.length ? PL[0].age.lvl : 'none';
    host.dataset.state = demo ? 'demo' : 'live';
    drawList(); landWords();
    if (nsig === sig) return; sig = nsig;
    poster(post, PL, nqText());
    if (s3) { s3.destroy(); s3 = null; stage.classList.remove('xw-3d'); }
    if (PL.length) s3 = scene3d(view, PL, nqText, pick);
    if (s3) stage.classList.add('xw-3d');
  };
  const refresh = async () => {
    await Promise.all([loadScript(REL(base, './x-design.js?v=7'), () => !!(NS.design && NS.design.sheet)),
      loadScript(REL(base, '../pc_feed.js?v=n14'), () => !!window.PC_FEED), loadScript(REL(base, '../business/payoutcoach.js?v=4'), () => !!window.PAYOUT_COACH)]);
    const A = await accountsApi(base); if (!alive) return;
    if (!demo) LAND.refreshPrice();
    if (!A) { list.textContent = ''; list.appendChild(el('p', 'xw-empty', `${DASH} accounts not readable right now · retrying`)); return; }
    const t = Date.now() / 1000; let src = null;
    if (typeof A.snapshot === 'function') {   // the accounts lane's one read-only source (dash7)
      let S = null; try { S = await A.snapshot(base, t, { demo }); } catch (_) { S = null; }
      if (!alive) return;
      if (S && !demo && !arr(S.accounts).length) { demo = true; try { S = await A.snapshot(base, t, { demo: true }); } catch (_) { S = null; } }
      if (S) { demo = demo || !!S.demo; PL = planetsFromSnap(S); draw(); again(); return; }
    }
    if (!demo) { try { src = await A.load(base, C.feed); W = A.build(src, t); } catch (_) { W = null; } }
    if (!alive) return;
    if (demo || !W || !W.tiles.length) { demo = true; src = A.demoFeed(t); W = A.build(src, t); }
    PL = planets(W, src); draw(); again();
  };
  const onLand = () => landWords();
  window.addEventListener('nqw-land', onLand);
  LAND.start(demo ? { demo: true, base } : { base });
  refresh();
  if (!C.demo) timer = setInterval(() => { if (!document.hidden) refresh(); }, 90000);
  return {
    refresh, model: () => ({ planets: PL, demo, land: LAND.state() }),
    destroy() { alive = false; clearInterval(timer); window.removeEventListener('nqw-land', onLand); if (s3) s3.destroy(); if (sheet) sheet.close(); host.textContent = ''; host.classList.remove('xw'); },
  };
}

NS.worlds = NS.worlds || {};
Object.assign(NS.worlds, { mount, planets, planetsFromSnap, cost: () => ({ ...COST }) });
