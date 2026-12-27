/* Hub `headlines` · Headlines (wave 12-26, lane d-news). nq/hubs/headlines.json, built nightly by tools/hubs/headlines_build.py.
 * A dark plain; every official release since late 2021 lands on it and leaves a dome of light. The dome's size = how far NQ travelled in the
 * first 5 minutes against a normal 5 minutes at that clock time; its colour = where NQ stood after them (green higher, pink lower). One row
 * per kind of release, the loudest in front, time from left to right. The slider replays the years: the domes land in their real order.
 * Official data and NQ futures bars only, never an account; no money figure. */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { Grade } from './film.js?v=1';

const DOC = document, W = 5, K = innerWidth < 900 ? 0.125 : 0.092, UP = '#5FE8B8', DN = '#FF7FA6';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const sgn = (x, d = 2) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);
const dayN = (d) => Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)) / 864e5;
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], wd = (d) => WD[new Date(dayN(d) * 864e5).getUTCDay()];
const clock = (t) => { const h = +t.slice(0, 2), m = t.slice(3); return (h % 12 || 12) + (m === '00' ? '' : ':' + m) + (h < 12 ? ' AM' : ' PM'); };
const etNow = () => { const o = {}; for (const p of new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date())) o[p.type] = p.value; return o.year + '-' + o.month + '-' + o.day + 'T' + o.hour + ':' + o.minute; };
const times = (x) => (x >= 10 ? Math.round(x) : x.toFixed(1)) + 'x';
const loudWord = (x) => (x >= 4 ? 'very loud' : x >= 2 ? 'loud' : x >= 1.35 ? 'a little loud' : 'quiet');
const pts = (k) => k.now;          // the middle of the last 8 releases of its kind, high to low in points
let pickKind = () => {};

const hub = {
  id: 'headlines', still: 7, clear: 0x000101,
  bloom: { strength: 0.28, radius: 0.6, threshold: 0.75 },
  orbit: { yaw: 0.0, pitch: innerWidth < 900 ? 1.02 : 0.64, dist: 15, minPitch: 0.12, maxPitch: 1.35, drift: 0.07 },
  oneK: 'Next',
  one({ j, by, next }) {
    const a = next[0], big = next.find((x) => by[x.k] && by[x.k].loud >= 4), k = a && by[a.k];
    if (!a || !k) return j.headline;
    const size = (q) => 'about ' + q.now + ' points';
    return k.name + ', ' + wd(a.d) + ' ' + H.md(a.d) + ' at ' + clock(a.t) + ': ' + size(k) + ' high to low in 5 minutes.' + (big && big !== a ? ' Then the loud one: ' + by[big.k].name + ', ' + wd(big.d) + ' ' + H.md(big.d) + ', ' + size(by[big.k]) + '.' : '');
  },
  async data() {
    const j = await json('../../nq/hubs/headlines.json').catch(() => { DOC.body.classList.add('nv-nodata'); throw new Error('no signal. Open this page again when you are online.'); }), by = {}, now = etNow(); j.kinds.forEach((k, i) => { by[k.id] = k; k.i = i; });
    return { j, by, next: j.next.filter((x) => x.d + 'T' + x.t > now) };
  },
  text({ j, by, next }) {
    const top = j.kinds[0], stat = (k) => { put('s1', pts(k) + ' points'); put('s2', times(k.hi) + ' normal'); put('s3', times(k.after) + ' normal'); }, all = () => { put('big', times(top.loud)); put('bigK', 'normal, on ' + top.name + ' day'); stat(top); };
    all(); put('src', j.source); put('method', j.method); put('asof', H.md(j.data_day) + ', ' + j.data_day.slice(0, 4)); put('where', 'Releases to ' + H.md(j.data_day));
    const about = (k) => {
      const v = j.events.filter((e) => e.k === k.id), up = v.filter((e) => e.p5 > 0).length, a = next.find((x) => x.k === k.id);
      return k.what + '. ' + (a ? 'Next: ' + wd(a.d) + ' ' + H.md(a.d) + ' at ' + clock(a.t) + '. ' : '') + 'The last ' + k.near_n + ' went ' + k.near[0] + ' to ' + k.near[1] + ' points high to low in 5 minutes, the middle ' + pts(k) + '. ' + 'NQ was higher after 5 minutes ' + up + ' of ' + v.length + ' times.';
    };
    const chips = DOC.getElementById('hlChips');
    const chip = (id, name) => { const b = el('button', 'hl-chip', name); b.type = 'button'; b.setAttribute('aria-pressed', id ? 'false' : 'true'); b.addEventListener('click', () => choose(id)); b.dataset.id = id; chips.append(b); };
    chip('', 'All'); j.kinds.forEach((k) => chip(k.id, k.name));
    const choose = (id) => {
      chips.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === id)));
      const k = by[id]; if (k) { put('big', times(k.loud)); put('bigK', 'normal, ' + k.n + ' releases'); stat(k); } else all();
      const one = DOC.querySelector('.hub-one'); if (one && one.lastChild) one.lastChild.textContent = k ? about(k) : hub.one({ j, by, next });
      pickKind(id);
    };
    hub.choose = choose;
    const nx = DOC.getElementById('hlNext');
    for (const x of next.slice(0, 7)) {
      const k = by[x.k], li = el('li'); if (!k) continue;
      li.append(el('time', '', wd(x.d) + ' ' + H.md(x.d) + ', ' + clock(x.t)), el('b', '', k.name), el('span', k.loud >= 4 ? 'is-loud' : '', loudWord(k.loud) + ', about ' + k.now + ' points'), el('small', '', k.what)); nx.append(li);
    }
    if (!nx.children.length) nx.append(el('li', '', 'Nothing on the official calendars in the next days.'));
    const la = DOC.getElementById('hlLanded');
    for (const x of j.landed.filter((q) => !/enforcement action|invites comment/i.test(q.h)).slice(0, 7)) {
      const li = el('li'), a = el('a', '', x.h); if (/^https:\/\/([\w-]+\.)*(bea|census|federalreserve)\.gov\//.test(x.url)) { a.href = x.url; a.rel = 'noopener'; a.target = '_blank'; }
      li.append(el('time', '', x.src + ' · ' + H.md(x.t) + ', ' + clock(x.t.slice(11, 16))), a); if (x.x && x.x.slice(0, 40) !== x.h.slice(0, 40)) li.append(el('p', '', x.x)); la.append(li);
    }
    const rk = DOC.getElementById('hlRank'), mx = top.loud;
    for (const k of j.kinds) {
      const li = el('li'), i = el('i'); i.style.setProperty('--x', String(k.loud / mx)); i.style.setProperty('--one', String(1 / mx));
      li.append(el('b', '', k.name), el('span', '', pts(k) + ' points' + (k.n < 20 ? ', only ' + k.n : '')), el('em', '', times(k.loud)), i); rk.append(li);
    }
    const c = by.cpi, m = j.base, g = j.kinds.reduce((a, k) => [a[0] + k.go, a[1] + k.go_n], [0, 0]);
    if (c) put('mean', 'A stop that is normal on a quiet morning is tiny on CPI morning: the last ' + c.near_n + ' went about ' + pts(c) + ' points from high to low in 5 minutes, and one in ten is ' + times(c.hi) + ' a normal one. The next hour is usually ' + times(c.after) + ' as wide too.');
    const q = j.loud_check; if (q && q.n) put('est', 'How good is "about N points"? Checked on ' + q.n + ' loud releases using only the ones before each: the real move was between half and double the estimate ' + Math.round(q.ok / q.n * 100) + '% of the time, and more than double it ' + Math.round(q.over / q.n * 100) + '%. Guessing a normal quiet day would fit ' + Math.round(q.plain / q.n * 100) + '%.');
    put('go', 'Does the first move keep going? On all releases the next 55 minutes went the same way ' + g[0] + ' of ' + g[1] + ' times (' + Math.round(g[0] / g[1] * 100) + '%). A coin gives 50%. The size is known in advance, the direction is not.');
    put('base', 'For comparison: ' + H.int(m.n) + ' quiet minutes with nothing on this list were twice as wide as normal ' + Math.round(m.x2 / m.n * 100) + '% of the time.');
  },
  build(ctx, { j, by }) {
    const { lite, still, tag, scrub } = ctx, ev = j.events, scene = new THREE.Scene(); scene.background = new THREE.Color(0x000101);
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 90), t0 = dayN(ev[0].d), t1 = dayN(ev[ev.length - 1].d), X = (d) => (dayN(d) - t0) / (t1 - t0) * 2 * W - W;
    const Z = []; let z = 0; j.kinds.forEach((k, i) => { const h = 0.17 + 0.026 * k.hi; if (i) z -= h; Z.push(z); z -= h; }); const mid = z / 2; Z.forEach((v, i) => { Z[i] = v - mid; });
    const target = new THREE.Vector3(0, 0.25, 0), first = !still && (!window.OlyOnce || window.OlyOnce.first('headlines.land'));
    let calm = false; try { calm = matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { /* */ }
    const U = { uNow: { value: first && !calm ? -0.02 : 1.05 }, uKind: { value: -1 }, uDim: { value: 0 }, uT: { value: 0 } };
    const pos = ev.map((e) => new THREE.Vector3(X(e.d), 0, Z[by[e.k].i])), tm = ev.map((e) => (dayN(e.d) - t0) / (t1 - t0)), rad = ev.map((e) => K * Math.max(0.35, e.loud));
    const cu = new THREE.Color(0x2fe0a4), cd = new THREE.Color(0xff4f86), cn = new THREE.Color(0x9fb0c0), c = new THREE.Color();
    const SLIM = (2 * W / ((t1 - t0) / 30.4) * 0.44).toFixed(4);          // half a month: a dome never covers its neighbour (claims are weekly: a third), its height is the loudness
    const VAR = 'attribute vec4 aP; attribute vec3 aC; attribute vec2 aK; uniform float uNow; uniform float uKind; uniform float uDim; varying vec3 vC; varying float vL; varying float vA; float born(){ return clamp((uNow - aK.x) / 0.022, 0.0, 1.0); } float slot(){ return ' + SLIM + ' * mix(1.0, 0.3, step(abs(aK.y - ' + by.claims.i + '.0), 0.5)); } float dim(){ return mix(1.0, 0.055, uDim * step(0.5, abs(aK.y - uKind))); }\n';
    const inst = (g, list) => {
      const ig = new THREE.InstancedBufferGeometry(); ig.index = g.index; ig.setAttribute('position', g.getAttribute('position')); ig.instanceCount = list.length;
      const p = new Float32Array(list.length * 4), q = new Float32Array(list.length * 3), k = new Float32Array(list.length * 2);
      list.forEach((i, n) => { p.set([pos[i].x, 0, pos[i].z, rad[i]], n * 4); c.copy(ev[i].p5 > 0 ? cu : ev[i].p5 < 0 ? cd : cn); q.set([c.r, c.g, c.b], n * 3); k.set([tm[i], by[ev[i].k].i], n * 2); });
      ig.setAttribute('aP', new THREE.InstancedBufferAttribute(p, 4)); ig.setAttribute('aC', new THREE.InstancedBufferAttribute(q, 3)); ig.setAttribute('aK', new THREE.InstancedBufferAttribute(k, 2)); return ig;
    };
    const add = (g, m) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; scene.add(o); return o; };
    /* the domes: a thin shell of light, brightest where it turns away from you and where it meets the ground */
    const dome = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, depthTest: false,
      vertexShader: VAR + `varying vec3 vN; varying vec3 vV; varying float vS; void main(){ float b = born(); vS = smoothstep(0.2, 1.1, aP.w); float s = aP.w * (1.0 - pow(1.0 - b, 3.0)) * (1.0 + 0.16 * sin(b * 3.1416)); float r = min(s, slot()); vec3 p = position * vec3(r, s, r) + vec3(aP.x, 0.0, aP.z);
        vec4 m = modelViewMatrix * vec4(p, 1.0); vN = normalize(normalMatrix * (position / max(vec3(r, s, r), vec3(0.0001)))); vV = normalize(-m.xyz); vC = aC; vL = position.y; vA = dim() * step(0.001, b) * (1.0 + 2.2 * (1.0 - b)); gl_Position = projectionMatrix * m; }`,
      fragmentShader: `varying vec3 vC; varying float vL; varying float vA; varying vec3 vN; varying vec3 vV; varying float vS; void main(){ float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.4);
        float foot = pow(1.0 - vL, 7.0); float a = min(1.0, mix(0.10, 0.20, vS) + f * 0.8 + foot * 0.2) * min(1.0, vA); vec3 k = vC * (0.34 + f * 0.75) + vec3(1.0) * f * f * 0.22; gl_FragColor = vec4(k * max(1.0, vA * 0.7), a); }` });
    const bigI = [], smallI = []; ev.map((e, i) => i).sort((a, b) => pos[a].z - pos[b].z || rad[b] - rad[a]).forEach((i) => (ev[i].loud >= 3 ? bigI : smallI).push(i));      // far rows first, so the glass overlaps the right way
    /* the footprint: a soft ring on the ground */
    const flat = new THREE.PlaneGeometry(2, 2); flat.rotateX(-Math.PI / 2);
    add(inst(flat, ev.map((e, i) => i)), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
      vertexShader: VAR + `varying vec2 vQ; void main(){ float b = born(); vQ = position.xz * 1.6; vec3 p = position * min(aP.w, slot() * 2.0) * 1.6; p += vec3(aP.x, 0.002, aP.z); vC = aC; vL = b; vA = dim() * step(0.001, b); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
      fragmentShader: 'varying vec3 vC; varying float vL; varying float vA; varying vec2 vQ; void main(){ float d = length(vQ); float in1 = exp(-d * d * 2.2) * 0.035 * vL; float w = exp(-pow((d - vL * 1.5) * 9.0, 2.0)) * (1.0 - vL) * 0.9; gl_FragColor = vec4(vC * (in1 + w) * vA, 1.0); }' }));
    add(inst(new THREE.SphereGeometry(1, 16, 5, 0, Math.PI * 2, 0, Math.PI / 2), smallI), dome);
    add(inst(new THREE.SphereGeometry(1, lite ? 24 : 40, lite ? 8 : 14, 0, Math.PI * 2, 0, Math.PI / 2), bigI), dome);
    /* the fall: a streak of light that lands the moment its release does */
    const line = new THREE.PlaneGeometry(1, 1); line.translate(0, 0.5, 0);
    const fall = add(inst(line, bigI), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: VAR + 'void main(){ float a = clamp((uNow - aK.x + 0.03) / 0.03, 0.0, 1.0); float gone = step(1.0, a) + step(a, 0.0); vec4 m = modelViewMatrix * vec4(aP.x, (1.0 - a) * 5.0 + position.y * 1.6, aP.z, 1.0); m.x += position.x * 0.02; vC = aC; vL = position.y; vA = dim() * (1.0 - min(1.0, gone)); gl_Position = projectionMatrix * m; }',
      fragmentShader: 'varying vec3 vC; varying float vL; varying float vA; void main(){ gl_FragColor = vec4((vC + 0.4) * vA * (1.0 - vL), 1.0); }' }));
    /* the ground: one thin line per kind, a tick per year */
    const gp = [], gc = [], seg = (a, b, x1, y1, k) => { gp.push(a, 0, b, x1, 0, y1); gc.push(k, k, k, k, k, k); };
    Z.forEach((v) => seg(-W - 0.1, v, W + 0.1, v, 0.07)); const years = []; for (let y = +ev[0].d.slice(0, 4) + 1; y <= +ev[ev.length - 1].d.slice(0, 4); y++) { const x = X(y + '-01-01'); years.push([y, x]); seg(x, Z[0] + 0.5, x, Z[Z.length - 1] - 0.2, 0.05); }
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(gp, 3)); lg.setAttribute('color', new THREE.Float32BufferAttribute(gc, 3));
    scene.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })));
    /* labels */
    const tags = [], rows = j.kinds.map((k, i) => { const t = { el: tag(k.name, '#B9C6D2'), p: new THREE.Vector3(-W - 0.1, 0, Z[i]), hide: true, k: k.id }; tags.push(t); return t; });
    for (const [y, x] of years) if (y % 2 === 0) tags.push({ el: tag('<i>' + y + '</i>', '#6E7B88'), p: new THREE.Vector3(x, 0, Z[0] + 0.75) });
    const best = { el: tag('<b></b>', '#fff'), p: new THREE.Vector3() }; tags.push(best);
    let kind = '';
    const crown = () => {
      let b = -1; ev.forEach((e, i) => { if ((!kind || e.k === kind) && tm[i] <= U.uNow.value + 0.001 && (b < 0 || e.loud > ev[b].loud)) b = i; });
      best.hide = b < 0; if (b < 0) return; const s = by[ev[b].k].name + ' ' + H.md(ev[b].d) + ', ' + ev[b].d.slice(0, 4) + ': ' + times(ev[b].loud);
      if (s !== best.s) { best.s = s; best.el.querySelector('b').textContent = s; best.w = null; best.p.set(pos[b].x, rad[b] + 0.05, pos[b].z); }
    };
    const label = () => { const show = kind ? [by[kind].i] : [0, 1, 2, 3, 8, rows.length - 1]; rows.forEach((r, i) => { r.hide = !show.includes(i); }); };
    label();
    pickKind = (id) => { kind = id; if (id) U.uKind.value = by[id].i; label(); best.s = ''; crown(); if (still) { U.uDim.value = id ? 1 : 0; ctx.redraw(); } };
    const N = 120, fmt = (i) => { const d = new Date((t0 + (t1 - t0) * i / (N - 1)) * 864e5); return H.MON[d.getUTCMonth()] + ' ' + d.getUTCFullYear(); };
    let intro = U.uNow.value < 0, to = 1.05; const sc = scrub({ label: 'Replay', n: N, walk: true, fmt, on: (i) => { intro = false; to = i >= N - 1 ? 1.05 : i / (N - 1); if (still) { U.uNow.value = to; crown(); ctx.redraw(); } } });
    crown();
    const picks = () => ev.map((e, i) => [e, i]).filter(([e, i]) => (!kind || e.k === kind) && tm[i] <= U.uNow.value && (kind || e.loud >= 2)).map(([e, i]) => ({ p: new THREE.Vector3(pos[i].x, rad[i] * 0.75, pos[i].z), color: e.p5 >= 0 ? UP : DN,
      kick: wd(e.d) + ' ' + H.md(e.d) + ', ' + e.d.slice(0, 4) + ' · ' + clock(e.t) + ' ET', title: by[e.k].name, note: [e.note, e.with ? 'Same minute: ' + e.with.map((w) => (by[w] || { name: w }).name).join(', ') : ''].filter(Boolean).join('. ') || by[e.k].what,
      rows: [['High to low, 5 minutes', H.pts(e.pts, 0) + ' points'], ['Against normal', times(e.loud)], ['Net, after 5 minutes', sgn(e.p5) + '%'], ['Net, after an hour', sgn(e.p60) + '%']] }));
    let acc = 0;
    const frame = { w: W + 0.75, h: 4.4 };
    return { scene, camera, target, tags, picks, frame, resize(w) { frame.w = w >= 900 ? W + 1.9 : W + 0.75; frame.h = w >= 900 ? 5.2 : 4.4; }, passes: [new Grade({ exposure: 1.5, vignette: 0.24, sat: 1.12 })],
      update(t, dt) {
        const n = U.uNow; if (intro) { n.value += dt / 2.6; if (n.value >= 1.05) { n.value = 1.05; intro = false; } } else if (n.value !== to) { const d = to - n.value; n.value = Math.abs(d) < 0.003 ? to : n.value + d * (1 - Math.exp(-dt * 10)); }
        const w = kind ? 1 : 0; U.uDim.value += (w - U.uDim.value) * (1 - Math.exp(-dt * 8)); fall.visible = intro || n.value !== to || to < 1;
        acc += dt; if (acc > 0.12) { acc = 0; crown(); }
      } };
  },
};
boot(hub);
