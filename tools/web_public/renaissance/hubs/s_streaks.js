/* STREAKS (wave 12-26, d-life): every habit in his planner as a crystal on a dark floor. The crystal IS the run:
 *   height = the length of the run that is open now (square root scale, the same for all), one layer a day (a week for a weekly habit)
 *   a dark layer = a missed day that was forgiven, a thin outline above = his longest run, small shards beside it = runs that ended
 *   the ice blue ones are his habits, the violet ones grow by themselves from finished tasks and focus
 * A tick in the sheet is the planner's own tick: the crystal grows its layer on the spot. Data + writes: lifecore.js, this phone only. */
import { boot, THREE, H, tag } from './hubs.js?v=10';
import * as L from './lifecore.js?v=1';
import { $, h, esc, short, EX, LS, data, mine, exampleOn, exampleBar, mineLink, seen, calm } from './lifeui.js?v=1';

const store = data(); let D = store, X = L.streaks(D, Date.now()), sel = '', S = null, planting = false, per = 'day', told = '';
const ICE = '#8BF0FF', VIO = '#B79BFF', light = () => document.documentElement.dataset.theme === 'light', colOf = (q) => (light() ? (q.own ? '#0B6A7A' : '#6B3FD1') : q.own ? ICE : VIO);
const unit = (q, n) => L.plural(n, q.per === 'week' ? 'week' : 'day'), find = (id) => X.list.find((q) => q.id === id);
const NS = 'http://www.w3.org/2000/svg';
const checkPic = () => { const s = document.createElementNS(NS, 'svg'), c = document.createElementNS(NS, 'circle'), p = document.createElementNS(NS, 'path'); for (const [k, v] of Object.entries({ viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor', 'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' })) s.setAttribute(k, v); c.setAttribute('cx', 12); c.setAttribute('cy', 12); c.setAttribute('r', 9); p.setAttribute('d', 'M8 12.2l2.8 2.8L16 9.6'); s.append(c, p); return s; };

/* ------------------------------------------------------------------ the sheet */
function tick(q, ago) {
  const on = ago ? true : !q.today;
  if (EX) { const day = L.C.addDays(X.today, ago ? -1 : 0), d = D.st.habitLog[day] || (D.st.habitLog[day] = {}); if (on) d[q.id] = 1; else delete d[q.id]; }
  else { if (!L.tick(LS, q.id, on, Date.now(), ago)) { told = 'This phone could not save the tick.'; sheet(); return; } mine(); D = L.read(LS); }
  X = L.streaks(D, Date.now()); told = ''; const n = find(q.id);
  told = ago ? `${n.name}: yesterday counted${n.run > 1 ? `, ${unit(n, n.run)} now` : ''}.` : on ? (n.per === 'week' ? `${n.name}: ${n.week} of ${n.target} this week.` : n.run === 1 ? `${n.name}: the first layer.` : `${n.name}: ${unit(n, n.run)}${n.run >= n.best ? ', your longest yet' : ''}.`) : `${n.name}: today's tick taken back.`;
  sheet(); if (S && S.world) S.world.sync(q.id, on);
}
const dots = (q) => h('span', { class: 'lf-dots', 'aria-hidden': 'true', css: { '--n': 35, '--c': colOf(q) } }, ...q.last.map((d) => h('i', { class: d.on ? 'on' : d.before ? 'no' : '' })));
function form() {
  const inp = h('input', { type: 'text', id: 'lfName', maxlength: '60', placeholder: 'Read 20 minutes', autocomplete: 'off', enterkeyhint: 'done' }), err = h('p', { class: 'lf-err', role: 'alert' });
  const pers = h('div', { class: 'lf-per', role: 'group', 'aria-label': 'How often' }), paint = () => { for (const b of pers.children) b.setAttribute('aria-pressed', String(b.dataset.p === per)); };
  for (const [k, w] of [['day', 'Every day'], ['week', '3 times a week']]) pers.append(h('button', { type: 'button', class: 'lf-btn', 'data-p': k, 'aria-pressed': 'false', onclick: () => { per = k; paint(); }, text: w })); paint();
  const have = new Set(X.list.map((q) => q.name.toLowerCase())), sug = ['Gym', 'Read 20 minutes', 'Bed by 11', 'Plan tomorrow'].filter((x) => !have.has(x.toLowerCase())).slice(0, 3);
  return h('form', { class: 'lf-form', onsubmit: (e) => {
    e.preventDefault(); const nm = inp.value.trim(); if (!nm) { err.textContent = 'Give it a name first.'; inp.focus(); return; }
    const id = L.plant(LS, nm, per, 3, Date.now()); if (!id) { err.textContent = have.has(nm.toLowerCase()) ? 'You already grow that one.' : 'This phone could not save it.'; return; }
    mine(); D = L.read(LS); X = L.streaks(D, Date.now()); planting = false; sel = id; told = `${nm} is planted. Tick it today and its first layer grows.`; sheet(); if (S && S.world) S.world.sync(id, false);
  } }, h('label', { for: 'lfName', text: 'One small thing you want to do' }), h('div', { class: 'lf-sug' }, ...sug.map((t) => h('button', { type: 'button', class: 'lf-chip', onclick: () => { inp.value = t; err.textContent = ''; }, text: t }))), pers, inp, h('button', { type: 'submit', class: 'lf-btn is-main', text: 'Plant it' }), err);
}
/* open ones first, and the order stays put while he ticks: nothing moves away under his finger */
let order = X.list.slice().sort((a, b) => Number(a.today) - Number(b.today)).map((q) => q.id); const place = (id) => { let i = order.indexOf(id); if (i < 0) i = order.push(id) - 1; return i; };
function sheet() {
  const q = find(sel), own = X.list.filter((x) => x.own), focusId = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.h : '';
  $('lfTitle').textContent = q ? q.name : 'Streaks';
  $('lfBig').textContent = q ? String(q.run) : X.own ? `${X.done} of ${X.due}` : ''; $('lfBigK').textContent = q ? (q.per === 'week' ? (q.run === 1 ? 'week' : 'weeks') : q.run === 1 ? 'day' : 'days') : X.own ? 'today' : '';
  $('lfOne').textContent = told || (q ? about(q) : X.say);
  $('lfTicks').replaceChildren(...(planting || q ? [] : own.slice().sort((a, b) => place(a.id) - place(b.id)).map((x) => h('button', { type: 'button', class: 'lf-chip', 'data-h': x.id, 'aria-pressed': String(x.today), 'aria-label': `${x.name}, ${x.today ? 'done today' : 'not done today'}`, onclick: () => tick(x) }, checkPic(), h('span', { text: x.name })))));
  if (focusId) for (const b of $('lfTicks').children) if (b.dataset.h === focusId) b.focus({ preventScroll: true });
  const act = []; if (EX) act.push(exampleBar(), mineLink());
  else if (planting) { act.push(form()); if (X.list.length) act.push(h('button', { type: 'button', class: 'lf-btn', onclick: () => { planting = false; sheet(); }, text: 'Not now' })); }
  else if (!X.own) act.push(h('button', { type: 'button', class: 'lf-btn is-main', onclick: plantOpen, text: 'Plant the first one' }), h('button', { type: 'button', class: 'lf-btn', onclick: exampleOn, text: 'See an example' }));
  if (q && q.own && !planting) { if (!q.yest) act.unshift(h('button', { type: 'button', class: 'lf-btn', onclick: () => tick(find(q.id), 1), text: q.today ? 'Yesterday too' : 'Did it yesterday' })); act.unshift(h('button', { type: 'button', class: 'lf-btn' + (q.today ? '' : ' is-main'), 'data-main': '1', onclick: () => tick(find(q.id)), text: q.today ? 'Undo today' : 'Done today' })); }
  if (q && !EX && !planting) act.push(h('button', { type: 'button', class: 'lf-btn', onclick: () => pick(q.id), text: 'All' }));
  const main = document.activeElement && document.activeElement.dataset.main; $('lfAct').replaceChildren(...act); if (main) { const b = $('lfAct').querySelector('[data-main]'); if (b) b.focus({ preventScroll: true }); } $('lfPanel').replaceChildren(...panel(q));
}
function plantOpen() { planting = true; told = ''; sel = ''; sheet(); const i = $('lfName'); if (i && matchMedia('(pointer: fine)').matches) i.focus(); }
const about = (q) => (q.risk ? `Missed yesterday. Do it today and the ${q.run}-day run lives.` : q.per === 'week' ? `${q.week} of ${q.target} this week. ${q.run ? unit(q, q.run) + ' in a row' : 'No full week yet'}${q.best > q.run ? `, your longest was ${q.best}` : ''}.`
  : q.run ? `${q.run >= q.best ? 'Your longest run yet' : `Your longest was ${unit(q, q.best)}`}. ${q.now.days.filter((d) => !d).length ? L.plural(q.now.days.filter((d) => !d).length, 'missed day') + ' forgiven on the way.' : 'No day missed.'}` : q.best ? `No run is open. Your longest was ${unit(q, q.best)}.` : 'Planted. The first tick grows the first layer.');
function panel(q) {
  const out = [], P = (t) => h('p', { text: t });
  if (q) {
    out.push(h('h2', { text: 'Last 5 weeks' }), dots(q));
    if (q.line) out.push(P(q.line)); if (q.slip) out.push(P(q.slip));
    out.push(h('ul', {}, ...[['Now', unit(q, q.run)], ['Longest', unit(q, q.best)], ['Next mark', `${unit(q, q.next)}, ${q.next - q.run} to go`], [q.per === 'week' ? 'Full weeks in all' : 'Days done in all', String(q.total)], ['Since', L.C.dayShort(q.first)]].map(([a, b]) => h('li', {}, h('div', { class: 'lf-row' }, h('span', { text: a }), h('b', { text: b }))))));
  }
  if (X.list.length) out.push(h('h2', { text: q ? 'All crystals' : 'Every crystal' }), h('ul', {}, ...X.list.map((x) => h('li', {}, h('button', { type: 'button', class: 'lf-row' + (x.id === sel ? ' is-on' : ''), css: { '--c': colOf(x) }, onclick: () => pick(x.id) }, h('span', { text: x.name }), h('b', { text: unit(x, x.run) }), h('small', { text: `${x.own ? '' : 'Grows by itself. '}Longest ${unit(x, x.best)}.` }))))));
  if (!EX && !planting) out.push(X.own && X.own < L.C.MAX.habits ? h('button', { type: 'button', class: 'lf-btn', onclick: plantOpen, text: 'Plant another' }) : null);
  out.push(h('h2', { text: 'How to read it' }), P('A taller crystal is a longer run. Each layer is one day, or one week for a weekly habit. A dark layer is a missed day that was forgiven. The thin outline is your longest run, the small shards are runs that ended.'), P(L.RULE + ' These are the same habits and ticks as in your planner, and they stay on this phone.'));
  if (!EX) out.push(h('a', { class: 'lf-link', href: '../planner.html#more/habits', text: 'Change habits in the planner' }));
  return out.filter(Boolean);
}
function pick(id) { sel = sel === id ? '' : id; told = ''; planting = false; sheet(); if (S && S.world) S.world.look(sel); }
if (!EX && !X.own && location.hash === '#plant') planting = true;
sheet(); new MutationObserver(sheet).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

/* ------------------------------------------------------------------ the crystals */
const tall = (n) => (n > 0 ? 0.34 + 0.56 * Math.sqrt(n) : 0.16);       // 1 day 0.9, 7 days 1.8, 30 days 3.4, 100 days 5.9: one scale for every crystal
/** an uneven six-sided crystal, 1 high: a shaft that widens a little, then a leaning point. aE = distance to the nearest edge of its face (for the bright edges) */
function crystalGeo(rnd, tip) {
  const n = 6, A = [], pos = [], nor = [], ed = []; let a = rnd() * 6.28; const cuts = Array.from({ length: n }, () => 0.75 + rnd() * 0.5), tot = cuts.reduce((x, y) => x + y, 0);
  for (let i = 0; i < n; i++) { const r = 0.92 + rnd() * 0.16; A.push([Math.cos(a) * r, Math.sin(a) * r, 1 - tip * (0.78 + rnd() * 0.44)]); a += (cuts[i] / tot) * 6.283185; }
  const ap = [(rnd() - 0.5) * 0.5, 1, (rnd() - 0.5) * 0.5], u = new THREE.Vector3(), v = new THREE.Vector3(), w = new THREE.Vector3();
  const tri = (p, q, r, e) => { u.set(q[0] - p[0], q[1] - p[1], q[2] - p[2]); v.set(r[0] - p[0], r[1] - p[1], r[2] - p[2]); w.crossVectors(u, v).normalize(); for (const [i, x] of [p, q, r].entries()) { pos.push(...x); nor.push(w.x, w.y, w.z); ed.push(...e[i]); } };
  for (let i = 0; i < n; i++) { const p = A[i], q = A[(i + 1) % n], b0 = [p[0] * 0.72, 0, p[1] * 0.72], b1 = [q[0] * 0.72, 0, q[1] * 0.72], t0 = [p[0], p[2], p[1]], t1 = [q[0], q[2], q[1]];
    tri(b0, t0, b1, [[0, 1, 1], [0, 1, 0], [1, 0, 1]].map((e) => [e[0], 1 - e[0], e[2]])); tri(b1, t0, t1, [[1, 0, 1], [0, 1, 0], [1, 0, 0]]); tri(t0, ap, t1, [[0, 1, 0], [0.5, 0.5, 1], [1, 0, 0]]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('aE', new THREE.Float32BufferAttribute(ed, 3)); return g;
}
const VERT = `uniform float uH,uR,uGrow;attribute vec3 aE;varying vec3 vN,vW,vE;varying float vY;
  void main(){vE=aE;vY=position.y;vec3 p=vec3(position.x*uR,position.y*uH*uGrow,position.z*uR);vec4 w=modelMatrix*vec4(p,1.);vW=w.xyz;vN=normalize(mat3(modelMatrix)*vec3(normal.x/uR,normal.y/max(uH*uGrow,.05),normal.z/uR));gl_Position=projectionMatrix*viewMatrix*w;}`;
/* the ice: a dark room with three soft lights bent through it, layers inside, bright edges. uD = the run's days (1 lit, 0 dark) */
const FRAG = `uniform vec3 uC;uniform float uN,uLit,uDim,uT,uNew,uSeed,uBack;uniform sampler2D uD;varying vec3 vN,vW,vE;varying float vY;
  float h1(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
  float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x),mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x),mix(h1(i+vec3(0,1,1)),h1(i+vec3(1,1,1)),f.x),f.y),f.z);}
  float room(vec3 d){float a=smoothstep(.72,.97,dot(d,normalize(vec3(-.55,.75,.35))));float b=smoothstep(.86,.99,dot(d,normalize(vec3(.8,.25,.5))))*.7;float c=smoothstep(.0,1.,d.y)*.16+smoothstep(.93,1.,1.-abs(d.y-.12))*.22;return a+b+c;}
  void main(){vec3 N=normalize(vN)*(uBack>.5?-1.:1.),V=normalize(cameraPosition-vW);float nv=abs(dot(N,V)),fr=pow(1.-nv,3.);
    vec3 R=reflect(-V,N),F=refract(-V,N,.72);float vein=n3(vW*vec3(2.6,1.1,2.6)+F*1.6+uSeed),fog=n3(vW*5.+F*3.+uSeed);
    vec3 c=uC*(.05+.1*vein)+uC*room(F)*.42*(.6+.6*fog)+mix(uC,vec3(1.),.7)*room(R)*(.22+.6*fr)+uC*fr*.42;
    float y=clamp(vY,0.,.9999)*uN,k=floor(y),f=fract(y),on=uN>.5?texture2D(uD,vec2((k+.5)/uN,.5)).r:.0,w=max(fwidth(y),1e-4);
    float fine=1.-smoothstep(.22,.5,w),ln=(1.-smoothstep(.0,1.6,min(f,1.-f)/w))*fine;
    float fac=.3+1.25*room(N)+.35*max(0.,dot(N,normalize(vec3(-.5,.3,.8)))),day=.62+.5*h1(vec3(k,uSeed,1.));float glow=(.22+.78*vY*vY)*day*(.5+.9*vein);c+=uC*on*uLit*(glow*.62*fac+ln*(.1+.16*fac));c*=mix(1.,mix(.12,1.,on),step(.5,uN)*fine);
    c+=mix(uC,vec3(1.),.5)*uNew*smoothstep(uN-1.6,uN-.2,y)*1.4;
    float e=min(min(vE.x,vE.y),vE.z)/max(fwidth(min(min(vE.x,vE.y),vE.z)),1e-4);c+=mix(uC,vec3(1.),.45)*(1.-smoothstep(.4,1.8,e))*(.5+.3*uLit);
    c*=smoothstep(-.02,.16,vY)*.75+.25;gl_FragColor=vec4(c*uDim,(uBack>.5?1.:.8)*smoothstep(.0,.62,uDim));}`;

function build(ctx) {
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(32, 1, 0.3, 90), target = new THREE.Vector3(0, 1.3, 0), tags = [], instant = seen(), T = { value: 0 };
  const items = new Map(); let hits = [];
  /* floor: black glass with a faint ring of light, and the crystals' own reflection */
  const FL = { uP: { value: Array.from({ length: 12 }, () => new THREE.Vector4()) }, uC: { value: Array.from({ length: 12 }, () => new THREE.Vector3()) }, uT: T };
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: FL, transparent: true, depthWrite: false,
    vertexShader: 'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform vec4 uP[12];uniform vec3 uC[12];varying vec3 v;float hh(vec2 p){return fract(sin(dot(p,vec2(12.98,78.23)))*43758.5);}
      void main(){vec3 c=vec3(0.);for(int i=0;i<12;i++){if(uP[i].w<=0.)continue;float d=length(v.xz-uP[i].xy)/uP[i].z;c+=uC[i]*uP[i].w*(exp(-d*1.5)*.22+exp(-d*d*.09)*.03);}float r=length(v.xz);c*=.86+.28*hh(floor(v.xz*46.));c+=vec3(.012,.02,.03)*exp(-r*.16);gl_FragColor=vec4(c,.86*smoothstep(26.,4.,r)+.0);}` }));
  floor.renderOrder = 2; scene.add(floor);
  const hash = (s) => { let x = 2166136261; for (const c of String(s)) x = Math.imul(x ^ c.codePointAt(0), 16777619) >>> 0; return x; };
  const shard = (hgt, r, rnd, c, n, lit, dim, days) => {
    const g = crystalGeo(rnd, Math.min(0.42, 1 / Math.max(hgt, 0.6))), arr = new Uint8Array(Math.max(1, days.length) * 4); days.forEach((d, i) => arr.fill(d ? 255 : 0, i * 4, i * 4 + 4));
    const tx = new THREE.DataTexture(arr, Math.max(1, days.length), 1, THREE.RGBAFormat); tx.needsUpdate = true;
    const u = { uH: { value: hgt }, uR: { value: r }, uGrow: { value: instant ? 1 : 0.001 }, uC: { value: new THREE.Vector3(...new THREE.Color(c).toArray()) }, uN: { value: n }, uLit: { value: lit }, uDim: { value: dim }, uT: T, uNew: { value: 0 }, uSeed: { value: rnd() * 20 }, uD: { value: tx } }, grp = new THREE.Group();
    const mk = (back, order) => { const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...u, uBack: { value: back } }, transparent: true, side: back ? THREE.BackSide : THREE.FrontSide, depthWrite: !back })); m.renderOrder = order; m.frustumCulled = false; return m; };
    grp.add(mk(1, 3), mk(0, 4)); const mir = new THREE.Group(); mir.scale.y = -1; const mm = mk(0, 1); mm.material.side = THREE.BackSide; mm.material.depthWrite = true; mir.add(mm); grp.userData = { u, mir, tx }; return grp;
  };
  /* the longest runs stand at the back, the short ones in front, so no crystal hides another */
  const SPOT = [[0, -0.7], [-1.55, -0.45], [1.6, -0.3], [-0.85, 1.05], [0.95, 1.2], [-2.35, 1.15], [2.4, 1.3], [0.05, 2.5], [-1.6, 2.55], [1.7, 2.7], [-3.1, 2.4], [3.1, 2.6]], room = (i, n) => (n === 1 ? [0, 0] : n === 2 ? [[-0.7, -0.1], [0.8, 0.3]][i] : SPOT[i]);
  const dropOf = (o) => { for (const g of o.parts) { scene.remove(g, g.userData.mir); g.userData.tx.dispose(); g.children.forEach((m) => { m.geometry.dispose(); m.material.dispose(); }); g.userData.mir.children[0].material.dispose(); } if (o.ghost) { scene.remove(o.ghost); o.ghost.geometry.dispose(); o.ghost.material.dispose(); } };
  function make(q, x, z) {
    const s = hash(q.id + q.name), rnd = H.rng(s), c = q.own ? ICE : VIO, days = q.now ? q.now.days : [], hgt = tall(q.run), r = q.run ? Math.min(0.62, 0.2 + hgt * 0.085) : 0.12, o = { q, parts: [], x, z, h: hgt, grow: instant ? 1 : 0 };
    const put = (g, px, pz, tx, tz) => { for (const y of [g, g.userData.mir]) y.position.set(px, 0, pz); g.rotation.set(tx, 0, tz); g.userData.mir.rotation.set(-tx, 0, -tz); scene.add(g, g.userData.mir); o.parts.push(g); return g; };
    o.main = put(shard(hgt, r, rnd, c, days.length, q.run ? 1 : 0, 1, days), x, z, (rnd() - 0.5) * 0.14, (rnd() - 0.5) * 0.17 - x * 0.03);
    const past = q.past.slice(-5); past.forEach((p, i) => { const a = 0.6 + rnd() * 0.5 + (i / Math.max(1, past.length)) * 6.28, ph = Math.min(tall(p.n), 2.6) * 0.62, d = r + 0.2 + rnd() * 0.12; put(shard(ph, 0.09 + ph * 0.07, rnd, c, p.days.length, 0.16, 0.5, p.days), x + Math.cos(a) * d, z + Math.sin(a) * d, Math.sin(a) * 0.36, -Math.cos(a) * 0.36); });
    if (q.best > q.run) { const bh = tall(q.best), g = crystalGeo(H.rng(s), Math.min(0.42, 1 / Math.max(bh, 0.6))); g.scale(r * 1.12, bh, r * 1.12); o.ghost = new THREE.LineSegments(new THREE.EdgesGeometry(g, 12), new THREE.LineBasicMaterial({ color: c, transparent: true, opacity: 0.2, blending: THREE.AdditiveBlending, depthWrite: false })); g.dispose(); o.ghost.position.set(x, 0, z); o.ghost.renderOrder = 5; scene.add(o.ghost); }
    o.tag = { el: tag(`${esc(short(q.name, 18))} <b>${q.run}</b>`, c), p: new THREE.Vector3(x - 0.1, hgt + 0.2, z), hide: false }; tags.push(o.tag); return o;
  }
  const seedAt = new THREE.Vector3(); let empty = null;
  function lay() {
    const LST = X.list.slice(0, 12); LST.forEach((q, i) => { const [x, z] = room(i, LST.length), old = items.get(q.id); if (old) dropOf(old), old.tag.el.remove(), tags.splice(tags.indexOf(old.tag), 1); const o = make(q, x, z); if (old) { o.grow = 1; o.parts.forEach((g) => { g.userData.u.uGrow.value = 1; }); } items.set(q.id, o); });
    FL.uP.value.forEach((v, i) => { const q = LST[i]; if (!q) return v.set(0, 0, 1, X.list.length ? 0 : i ? 0 : 1.3); const [x, z] = room(i, LST.length); v.set(x, z, 0.4 + tall(q.run) * 0.34, (q.run ? 0.9 : 0.35) * Math.min(1, 2 / Math.sqrt(LST.length))); FL.uC.value[i].set(...new THREE.Color(q.own ? ICE : VIO).toArray()); });
    hits = [...items.values()];
    /* nothing planted: one bare seed crystal in the light, unlit, with nothing written on it */
    if (!LST.length && !empty) { FL.uC.value[0].set(...new THREE.Color(ICE).toArray()); const rnd = H.rng(5), g = shard(1.7, 0.36, rnd, ICE, 0, 0, 1.25, []); empty = [g]; for (const y of [g, g.userData.mir]) scene.add(y); for (let i = 0; i < 5; i++) { const a = i * 1.26 + 0.4, s = shard(0.35 + rnd() * 0.5, 0.1, rnd, ICE, 0, 0, 0.95, []); for (const y of [s, s.userData.mir]) y.position.set(Math.cos(a) * 0.5, 0, Math.sin(a) * 0.5); s.rotation.set(Math.sin(a) * 0.4, 0, -Math.cos(a) * 0.4); s.userData.mir.rotation.set(-Math.sin(a) * 0.4, 0, Math.cos(a) * 0.4); scene.add(s, s.userData.mir); empty.push(s); } }
    if (LST.length && empty) { dropOf({ parts: empty }); empty = null; }
  }
  lay();
  /* slow dust, only where the crystals are lit */
  const nD = ctx.lite ? 60 : 150, dr = H.rng(31), dp = new Float32Array(nD * 3), ds = new Float32Array(nD); for (let i = 0; i < nD; i++) { const a = dr() * 6.28, r = 0.6 + dr() * 5; dp.set([Math.cos(a) * r, dr() * 5, Math.sin(a) * r], i * 3); ds[i] = dr(); }
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('aS', new THREE.BufferAttribute(ds, 1)); const DU = { uT: T, uH: { value: 800 } };
  const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: DU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute float aS;uniform float uT,uH;varying float vA;void main(){vec3 p=position;p.y=mod(p.y+uT*(.02+.04*aS),5.);vA=smoothstep(0.,.6,p.y)*smoothstep(5.,3.4,p.y)*(.2+.5*aS);vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;gl_PointSize=(.02+.03*aS)*uH*projectionMatrix[1][1]*.5/-m.z;}', fragmentShader: 'varying float vA;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(vec3(.55,.8,.95)*vA*pow(max(0.,1.-d),2.),1.);}' })); dust.frustumCulled = false; dust.renderOrder = 6; scene.add(dust);

  const frame = { w: 3, h: 2.6 }, to = { x: 0, y: 1, z: 0, w: 3, h: 2.6 }; let anim = null, up = false, back = 0;
  let eye = ''; const look = (id) => { const o = items.get(id); eye = o ? id : ''; if (o) { const hh = Math.max(o.h, Math.min(o.h * 1.7, o.q.best > o.q.run ? tall(o.q.best) : 0), 1); Object.assign(to, { x: o.x, z: o.z, y: hh * 0.5, w: Math.max(1.15, hh * 0.45), h: hh * 0.62 + 0.35 }); }
    else { const L0 = [...items.values()], top = Math.max(1.6, ...L0.map((q) => q.h)), w = Math.max(1.5, ...L0.map((q) => Math.abs(q.x) * (1 + Math.max(0, q.z) * 0.06) + (L0.length > 9 ? 1.5 : 0.85))); Object.assign(to, { x: 0, z: 0, y: top * 0.46, w, h: top * 0.6 + 0.8 }); }
    /* a crowd: names for the five longest, the rest on a tap */ const few = X.list.length > 7 ? new Set(X.list.slice(0, 5).map((q) => q.id)) : null; for (const q of items.values()) q.tag.hide = o ? q !== o : !!few && !few.has(q.q.id); if (ctx.still) { step(1); if (up) ctx.redraw(); } };
  const step = (k) => { target.x += (to.x - target.x) * k; target.y += (to.y - target.y) * k; target.z += (to.z - target.z) * k; frame.w += (to.w - frame.w) * k; frame.h += (to.h - frame.h) * k; for (const o of items.values()) { const dim = eye ? (o.q.id === eye ? 1.2 : 0.2) : 1; o.parts.forEach((g, i) => { const u = g.userData.u.uDim; u.value += ((i ? 0.55 : 1) * dim - u.value) * k; }); if (o.ghost) o.ghost.material.opacity = 0.24 * dim; } };
  look(sel); step(1);
  const world = { look, sync(id, grew) { const was = items.get(id), h0 = was ? was.h : 0.05, L1 = X.list.slice(0, 12); lay(); const o = items.get(id); look(sel || id); clearTimeout(back); if (!sel && !ctx.still) back = setTimeout(() => look(sel), 2300); if (o && !ctx.still && !calm() && h0 !== o.h) anim = { o, a: h0 / o.h, t: 0, grew }; if (ctx.still) ctx.redraw(); return L1.length; } };
  return { scene, camera, target, frame, tags, world, hits: () => hits, resize(w, hh, dpr) { DU.uH.value = hh * dpr; },
    update(t, dt) {
      up = true; T.value = t; if (empty && !instant) { const e = H.ease((t - 0.2) / 1.6); empty.forEach((g) => { g.userData.u.uGrow.value = Math.max(0.001, e); }); } if (dt) step(1 - Math.exp(-dt * 4.4)); let i = 0;
      for (const o of items.values()) { if (o.grow < 1) { o.grow = H.clamp((t - 0.15 - i * 0.09) / 1.5, 0, 1); const e = H.ease(o.grow); o.parts.forEach((g) => { g.userData.u.uGrow.value = Math.max(0.001, e); }); } i++; }
      if (anim) { anim.t += dt || 0.016; const k = H.ease(anim.t / 0.7), u = anim.o.main.userData.u; u.uGrow.value = anim.a + (1 - anim.a) * k; u.uNew.value = anim.grew ? Math.max(0, 1 - anim.t / 1.6) : 0; if (anim.t > 1.7) { u.uGrow.value = 1; u.uNew.value = 0; anim = null; } }
    } };
}

const mod = { id: 'streaks', still: 9, clear: 0x020306, bloom: { strength: 0.5, radius: 0.6, threshold: 0.42 }, orbit: { yaw: 0.35, pitch: 0.24, dist: 12, minPitch: 0.04, maxPitch: 1.1, drift: 0.16 }, async data() { return X; }, build(c) { const b = build(c); S.world = b.world; return b; } };
S = boot(mod);
const v = new THREE.Vector3();
S.onTap = (x, y) => {
  const B = S.built; if (!B) return; let best = null, bd = 60 * 60;
  for (const o of B.hits()) for (const f of [0.15, 0.5, 0.85]) { v.set(o.x, o.h * f, o.z).project(B.camera); const d = ((v.x * 0.5 + 0.5) * S.w - x) ** 2 + ((-v.y * 0.5 + 0.5) * S.h - y) ** 2; if (d < bd) { bd = d; best = o; } }
  if (best) pick(best.q.id); else if (sel) pick(sel);
};
window.STREAKS = { get X() { return X; }, pick, tick: (id) => tick(find(id)) };
