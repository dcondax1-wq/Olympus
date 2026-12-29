/* Data hub "Day DNA" (wave 12-26, lane d-heart). One market day as a double helix, top = the first minutes, bottom = the last. The blue strand
 * carries the highs, the violet one the lows. A ball's area IS the share of days whose high (low) was made in that rung (nq/hubs/daydna.json);
 * the thin ring round it is the size the same days give when every 5-minute bar goes up or down by a coin toss. The slider walks through
 * the day: rungs behind it are lit, and the sheet says how many days had an end in by then. No price is shown. */
import { boot, json, put, oneLine, scrub, H, THREE } from './hubs.js?v=12';
import { GLSL, polish, lines, filmed } from './filmkit.js?v=6';

const TAU = Math.PI * 2, HT = 60, RAD = 9.5, HI = 0x5CCBFF, LO = 0xB57BFF;
const size = (p) => 0.62 * Math.sqrt(Math.max(0, p));                            // area = share: 22% -> 2.9, 1.5% -> 0.76
const WDL = ['Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays'];
const mins = (m) => { const t = (m + 1080) % 1440, h = Math.floor(t / 60); return ((h + 11) % 12 + 1) + ':' + String(t % 60).padStart(2, '0') + (t < 720 ? ' AM' : ' PM'); };
const r0 = (x) => Math.round(x);
const DIST = ['Under 5%', '5 to 15%', '15 to 30%', '30 to 50%', 'Over 50%'];

/** the shares of one view (all days or one weekday) and how many days already had an end in by each rung */
export function view(D, wd) {
  const hi = wd == null ? D.hi : D.wd.hi[wd], lo = wd == null ? D.lo : D.wd.lo[wd], n = wd == null ? D.n : D.wd.n[wd];
  let a = 0, b = 0; const cumH = hi.map((x) => (a += x)), cumL = lo.map((x) => (b += x));
  return { hi, lo, n, cumH, cumL };
}
/** the row of the hold table for the end of rung i: the newest checked time not later than it */
export function holdRow(D, i) { const m = D.m[i] + D.step; let r = null; for (const x of D.hold) if (x.m <= m) r = x; return r; }

const S = { k: 'rth', wd: null, i: 4, side: 0 };

/** everything in the sheet: it needs the numbers only, so it works on a phone that cannot draw the 3D view */
function sheet(D) {
    const $ = (id) => document.getElementById(id); let sc = null;
    const wdBox = $('wd'); ['All days', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri'].forEach((t, i) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.dataset.v = i - 1; b.setAttribute('aria-pressed', String(i === 0)); if (i === 0) b.style.flex = '1.7 1 0'; wdBox.appendChild(b); });
    const chips = (box, fn) => box.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; for (const x of box.children) x.setAttribute('aria-pressed', String(x === b)); fn(b.dataset.v); });
    const hold = () => {
      const o = D[S.k], r = holdRow(o, S.i), box = $('hold'); box.textContent = '';
      if (!r) { put('holdN', 'Too early in the day: move the slider on.'); return; }
      r.real[S.side].forEach(([a, n], k) => {
        const d = document.createElement('div'), p = n ? 100 * a / n : 0, l = r.luck[S.side][k];
        d.innerHTML = '<span></span><span class="dh-tr"><i></i></span><span></span>'; d.children[0].textContent = DIST[k];
        if (n >= 30) { d.querySelector('i').style.width = p + '%'; if (S.side) d.querySelector('i').style.background = 'var(--dh-lo)'; d.children[2].textContent = r0(p) + '% of ' + n; } else d.children[2].textContent = 'only ' + n + ' days';
        if (l != null) { const u = document.createElement('u'); u.style.left = l + '%'; d.children[1].appendChild(u); }
        box.appendChild(d);
      });
      put('holdN', 'At ' + r.t + ', by how far price stands from the ' + (S.side ? 'low' : 'high') + ' so far. A usual day here is ' + H.int(o.size) + ' points now (the last 20): 5% of it is ' + H.int(o.size * 0.05) + '. The upright line is the coin-toss answer: where the bar ends on it, there is no edge.');
    };
    const twin = () => {
      const o = D[S.k], w = view(o, S.wd), n = o.hi.length, W = 340, L = 0, bw = (W - L) / n, mid = 92, mx = Math.max(...w.hi, ...w.lo, ...o.luck_hi), y = (v) => 78 * v / mx; let s = '';
      for (let i = 0; i < n; i++) { const x = L + i * bw; s += '<rect class="h" x="' + (x + 0.6).toFixed(1) + '" width="' + (bw - 1.2).toFixed(1) + '" y="' + (mid - 1 - y(w.hi[i])).toFixed(1) + '" height="' + y(w.hi[i]).toFixed(1) + '"/><rect class="l" x="' + (x + 0.6).toFixed(1) + '" width="' + (bw - 1.2).toFixed(1) + '" y="' + (mid + 1) + '" height="' + y(w.lo[i]).toFixed(1) + '"/>'; }
      const ln = (a, g) => 'M' + a.map((v, i) => (L + i * bw).toFixed(1) + ' ' + (mid + g * (1 + y(v))).toFixed(1) + 'H' + (L + (i + 1) * bw).toFixed(1)).join('L');
      s += '<path class="u" d="' + ln(o.luck_hi, -1) + '"/><path class="u" d="' + ln(o.luck_lo, 1) + '"/><text x="0" y="190">' + o.t[0] + '</text><text x="' + W + '" y="190" text-anchor="end">' + mins(o.m[n - 1] + o.step) + '</text><text class="on" x="' + W / 2 + '" y="12" text-anchor="middle">Highs</text><text class="on" x="' + W / 2 + '" y="174" text-anchor="middle">Lows</text><text x="' + W / 2 + '" y="190" text-anchor="middle">Line = coin toss</text>';
      $('twin').innerHTML = '<svg viewBox="0 0 ' + W + ' 196" role="img" aria-label="Share of highs and lows by time of day against coin-toss days">' + s + '</svg>';
    };
    /* the newest days, one line each: where the high and the low were made */
    const last = () => {
      const o = D[S.k], n = o.hi.length, W = 340, x0 = 52, bw = (W - x0) / n, L = [...o.last].reverse(), rh = 18; let s = '';
      L.forEach((d, i) => { const y = 10 + i * rh, a = x0 + (d.hi + 0.5) * bw, b = x0 + (d.lo + 0.5) * bw, same = d.hi === d.lo ? 3.5 : 0;
        s += '<text x="0" y="' + (y + 4.5) + '">' + H.md(d.d) + '</text><path class="g" d="M' + x0 + ' ' + y + 'H' + W + '"/><path class="k" d="M' + a.toFixed(1) + ' ' + y + 'H' + b.toFixed(1) + '"/><circle class="h" cx="' + (a - same).toFixed(1) + '" cy="' + y + '" r="5"/><circle class="l" cx="' + (b + same).toFixed(1) + '" cy="' + y + '" r="5"/>'; });
      const y = L.length * rh + 14; s += '<text x="' + x0 + '" y="' + y + '">' + o.t[0] + '</text><text x="' + W + '" y="' + y + '" text-anchor="end">' + mins(o.m[n - 1] + o.step) + '</text>';
      $('last').innerHTML = '<svg viewBox="0 0 ' + W + ' ' + (y + 6) + '" role="img" aria-label="When the last ' + L.length + ' days made their high and low">' + s + '</svg>';
    };
    const by = () => { const o = D[S.k]; return S.wd == null ? o.by.one : o.wd.one[S.wd]; };
    const show = () => {
      const o = D[S.k], w = view(o, S.wd), i = S.i, end = mins(o.m[i] + o.step), one = by()[i], who = S.wd == null ? 'days' : WDL[S.wd];
      put('big', r0(one) + '%'); put('asof', 'high or low in by ' + end);
      const last = i === o.hi.length - 1;
      oneLine(last ? 'The last ' + o.step + ' minutes still made the high on ' + r0(w.hi[i]) + ' and the low on ' + r0(w.lo[i]) + ' of 100 ' + who + '.'
        : 'By ' + end + ', ' + r0(one) + ' of 100 ' + who + ' had already made their high or their low. Coin-toss days: ' + r0(o.by_luck.one[i]) + '.');
      put('both', r0(S.wd == null ? o.by.both[i] : o.wd.both[S.wd][i]) + '%'); put('bothK', 'had both ends in'); put('luck', r0(o.by_luck.one[i]) + '%'); put('luckK', 'one end in, coin toss'); put('n', H.int(w.n)); put('nK', S.wd == null ? 'days counted' : WDL[S.wd] + ' counted');
      hold(); if (S.paint) S.paint(w, o, i);
    };
    const slider = () => {
      const old = document.querySelector('.hub-scrub'), o = D[S.k]; if (old) old.remove();
      S.sc = sc = scrub({ label: 'Walk through the day', n: o.hi.length, value: S.i, walk: true, fmt: (i) => mins(o.m[i] + o.step), on: (i) => { S.i = i; show(); } });
      const one = document.querySelector('.hub-card > .hub-one'), el = document.querySelector('.hub-scrub'); if (one && el) one.after(el);
    };
    S.i = D.rth.t.indexOf('10:15 AM'); oneLine(D.headline); slider(); show(); twin(); last();
    chips($('span'), (v) => { S.k = v; const t = v === 'rth' ? '10:15 AM' : '10:00 AM'; S.i = D[v].t.indexOf(t); if (S.swap) S.swap(v); slider(); show(); twin(); last(); });
    chips(wdBox, (v) => { S.wd = +v < 0 ? null : +v; show(); twin(); });
    chips($('side'), (v) => { S.side = +v; hold(); });
    S.show = show;
}

const HUB = {
  id: 'daydna', still: 5, bloom: { strength: 0.5, radius: 0.65, threshold: 0.42 },
  orbit: { yaw: 0.35, pitch: 0.06, dist: 120, minPitch: -0.7, maxPitch: 0.9, minDist: 35, maxDist: 220, drift: 0.06, spin: 0.09 },
  data: () => json('../../nq/hubs/daydna.json').catch(() => { document.body.classList.add('dh-nodata'); throw new Error('the nightly file has not reached this phone yet'); }),

  text(D) {
    const R = D.rth, F = D.full, i = R.t.indexOf('10:15 AM');
    put('where', 'NQ days to ' + H.md(D.asof_et));
    put('span', H.int(R.n) + ' days to ' + H.md(D.asof_et) + ', ' + D.asof_et.slice(0, 4));
    put('src', 'Source: ' + D.source + ', ' + R.from + ' to ' + R.to + '. ' + D.notes.join(' ') + ' Coin-toss days: the same bars, 20 copies of each day, only the direction is random.');
    put('meanLine', 'An early high or low is normal, not a signal: ' + r0(R.by.one[i]) + ' in 100 days have one end in by 10:30 AM, and coin-toss days give ' + r0(R.by_luck.one[i]) + '. Both ends in by 10:30 is rare (' + r0(R.by.both[i]) + ' in 100), so the day almost always still has a new high or a new low to make. The last 15 minutes made the high on ' + r0(R.hi[R.hi.length - 1]) + ' in 100 days and the low on ' + r0(R.lo[R.lo.length - 1]) + '.');
    const w = F.wd.top;
    put('wdLine', 'In regular hours, no: the biggest weekday gap is ' + R.wd.gap + ' points of 100, and shuffled weekdays give one that big ' + r0(100 * R.wd.p) + ' times in 100. That is luck. ' +
      (F.wd.p < 0.05 ? 'Over the full 23 hours there is one real difference: ' + WDL[w.w] + ' made the ' + w.side + ' of the day in the ' + w.t + ' half hour ' + r0(w.share) + ' times in 100, all days ' + r0(w.all) + (w.w === 0 ? '. That is the Sunday evening open after the weekend.' : '.') : 'The full 23 hours show no real difference either.'));
    sheet(D);
  },

  build(ctx, D) {
    const { tag, lite } = ctx, scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, 0.5, 900), root = new THREE.Group(); scene.add(root);
    const cH = new THREE.Color(HI), cL = new THREE.Color(LO), rnd = H.rng(77);
    const time = { value: 0 };

    /* the balls: polished glass-metal, lit from inside once the slider has passed them */
    const ballMat = () => { const m = polish({ color: 0xffffff, metal: 0.25, rough: 0.22, tint: 0xcfe6ff, emi: 0xffffff, emiK: 0.5 }); return m; };
    const make = (key) => {
      const d = D[key], n = d.hi.length, turns = key === 'rth' ? 2.6 : 3.6, g = new THREE.Group();
      const pos = (i, side) => { const y = HT / 2 - HT * (i + 0.5) / n, a = TAU * turns * (i + 0.5) / n + (side ? Math.PI : 0); return new THREE.Vector3(Math.cos(a) * RAD, y, Math.sin(a) * RAD); };
      /* the two strands */
      const strand = (side, c) => {
        const pts = []; for (let j = 0; j <= 260; j++) { const x = j / 260 * (n - 1); pts.push(pos(x, side)); }
        const tg = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 420, 0.42, lite ? 8 : 12);
        const m = new THREE.ShaderMaterial({ uniforms: { uC: { value: c }, uT: time, uCut: { value: 0 } },
          vertexShader: 'varying vec3 vW; varying vec3 vN; varying float vS; void main(){ vS = uv.x; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }',
          fragmentShader: GLSL + `uniform vec3 uC; uniform float uT; uniform float uCut; varying vec3 vW; varying vec3 vN; varying float vS;
            void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float nv = max(dot(n, V), 0.), on = 1. - smoothstep(uCut - .004, uCut + .004, vS);
              float head = exp(-pow((vS - uCut) * 60., 2.)); vec3 b = uC * uC;
              vec3 c = b * (.05 + .30 * max(dot(n, vec3(-.55,.72,.42)), 0.)) + studio(reflect(-V, n), uC, .18) * (.06 + .5 * pow(1. - nv, 4.)) * mix(.5, 1., on);
              c += b * on * (.55 + .25 * pow(.5 + .5 * sin(vS * 60. - uT * 1.2), 8.)) + mix(uC, vec3(1.), .7) * head * .9;
              float fog = smoothstep(175., 95., length(cameraPosition - vW)); gl_FragColor = vec4(film(c * mix(.45, 1., fog)), 1.); }` });
        const mesh = new THREE.Mesh(tg, m); g.add(mesh); return m;
      };
      const sm = [strand(0, cH), strand(1, cL)];
      /* the rungs: a rod from strand to strand, half blue, half violet */
      const rod = new THREE.CylinderGeometry(0.13, 0.13, 1, 8), rods = new THREE.InstancedMesh(rod, polish({ color: 0xffffff, metal: 0.1, rough: 0.3, tint: 0xbfd6ff, emi: 0xffffff, emiK: 0.35 }), n * 2); g.add(rods);
      const balls = new THREE.InstancedMesh(new THREE.SphereGeometry(1, lite ? 24 : 40, lite ? 16 : 28), ballMat(), n * 2); g.add(balls);
      /* the coin-toss size: a thin ring that always faces the camera */
      const rg = new THREE.RingGeometry(0.965, 1, 72), rm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uPx: { value: 0.05 } },
        vertexShader: 'uniform float uPx; attribute float aIn; varying float vA; void main(){ vec4 c = modelViewMatrix * instanceMatrix * vec4(0.,0.,0.,1.); float r = length(instanceMatrix[0].xyz); vec2 d = normalize(position.xy); float e = length(position.xy) > .98 ? r + uPx : r - uPx * .2; c.xy += d * e; c.z += r * .2; vA = smoothstep(-175., -95., c.z); gl_Position = projectionMatrix * c; }',
        fragmentShader: 'varying float vA; void main(){ gl_FragColor = vec4(vec3(.92,.95,1.), .30 + .55 * vA); }' });
      const rings = new THREE.InstancedMesh(rg, rm, n * 2); rings.renderOrder = 4; rings.frustumCulled = false; g.add(rings);
      const mt = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), P = [[], []];
      for (let i = 0; i < n; i++) for (const s of [0, 1]) {
        const a = pos(i, s); P[s].push(a); const mid = new THREE.Vector3(0, a.y, 0).add(a).multiplyScalar(0.5); q.setFromUnitVectors(up, v.set(a.x, 0, a.z).normalize());
        mt.compose(mid, q, new THREE.Vector3(1, RAD, 1)); rods.setMatrixAt(i * 2 + s, mt);
        const l = size((s ? d.luck_lo : d.luck_hi)[i]); mt.compose(a, q.identity(), one.clone().multiplyScalar(l)); rings.setMatrixAt(i * 2 + s, mt);
      }
      const now = new Float32Array(n * 2);
      return { d, n, g, P, balls, rods, rings, sm, now, lit: new Float32Array(n * 2) };
    };
    const V = { rth: make('rth'), full: make('full') }; root.add(V.rth.g, V.full.g); V.full.g.visible = false;

    /* a quiet dust round the molecule */
    const nd = lite ? 160 : 420, dp = new Float32Array(nd * 3); for (let i = 0; i < nd; i++) { const a = rnd() * TAU, r = 16 + rnd() * 34; dp.set([Math.cos(a) * r, (rnd() - 0.5) * HT * 1.5, Math.sin(a) * r], i * 3); }
    const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3));
    const dust = new THREE.Points(dg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'void main(){ vec4 p = modelViewMatrix * vec4(position, 1.); gl_PointSize = 260. / -p.z; gl_Position = projectionMatrix * p; }',
      fragmentShader: 'void main(){ float a = smoothstep(.5, .0, length(gl_PointCoord - .5)); gl_FragColor = vec4(vec3(.35,.5,.75) * a * .35, 1.); }' })); scene.add(dust);

    /* labels: the picked rung's two shares, and the clock down the side with 'Labels' */
    const tH = { el: tag('<b></b> <i></i>', '#8FDCFF'), p: new THREE.Vector3(), key: true }, tL = { el: tag('<b></b> <i></i>', '#CDA6FF', 'r'), p: new THREE.Vector3(), key: true }, tags = [tH, tL];
    const marks = { rth: ['9:30 AM', '10:30 AM', '12:00 PM', '2:00 PM', '3:45 PM'], full: ['6:00 PM', '3:00 AM', '8:30 AM', '9:30 AM', '4:30 PM'] };
    for (const k of ['rth', 'full']) for (const t of marks[k]) { const i = D[k].t.indexOf(t); if (i >= 0) tags.push({ el: tag('<b></b>'.replace('></', '>' + t + '</'), '#F4F6F8'), at: k, p: new THREE.Vector3(0, V[k].P[0][i].y, 0) }); }

    const mt = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(), col = new THREE.Color();
    const paint = (k) => {
      const o = V[S.k], w = view(o.d, S.wd); let move = false;
      for (let i = 0; i < o.n; i++) for (const s of [0, 1]) {
        const j = i * 2 + s, to = size((s ? w.lo : w.hi)[i]), lt = i < S.i ? 0.75 : i === S.i ? 1.5 : 0.13;
        o.now[j] += (to - o.now[j]) * k; o.lit[j] += (lt - o.lit[j]) * k; if (Math.abs(to - o.now[j]) > 0.004 || Math.abs(lt - o.lit[j]) > 0.004) move = true;
        mt.compose(o.P[s][i], q.identity(), sv.setScalar(Math.max(0.02, o.now[j]))); o.balls.setMatrixAt(j, mt);
        col.copy(s ? cL : cH); col.multiply(s ? cL : cH).multiplyScalar(0.10 + o.lit[j]); o.balls.setColorAt(j, col); col.multiplyScalar(0.55); o.rods.setColorAt(j, col);
      }
      o.balls.instanceMatrix.needsUpdate = o.balls.instanceColor.needsUpdate = o.rods.instanceColor.needsUpdate = true;
      const cut = S.i / (o.n - 1); for (const m of o.sm) m.uniforms.uCut.value += (cut - m.uniforms.uCut.value) * k;
      return move;
    };
    let busy = true;
    S.paint = (w, o, i) => {
      tH.el.querySelector('b').textContent = 'High ' + H.pts(w.hi[i], 1) + '%'; tH.el.querySelector('i').textContent = '';
      tL.el.querySelector('b').textContent = 'Low ' + H.pts(w.lo[i], 1) + '%'; tL.el.querySelector('i').textContent = ''; tH.w = tL.w = null;
      for (const g of tags) if (g.at) g.off = g.at !== S.k;
      busy = true; if (ctx.still) { paint(1); ctx.redraw(); }
    };
    S.swap = (v) => { V.rth.g.visible = v === 'rth'; V.full.g.visible = v === 'full'; V[v].now.fill(0); };
    S.show(); paint(1);

    const wp = new THREE.Vector3();
    const B = {
      scene, camera: cam, target: new THREE.Vector3(0, 0, 0), tags,
      picks: () => { const o = V[S.k], w = view(o.d, S.wd), out = []; for (let i = 0; i < o.n; i++) for (const s of [0, 1]) { const p = o.P[s][i], v = (s ? w.lo : w.hi)[i], l = (s ? o.d.luck_lo : o.d.luck_hi)[i];
        out.push({ p, title: (s ? 'Low' : 'High') + ' made ' + o.d.t[i] + ' to ' + mins(o.d.m[i] + o.d.step), kick: S.wd == null ? 'All days' : WDL[S.wd], color: s ? '#B57BFF' : '#5CCBFF', i,
          rows: [['Share of days', H.pts(v, 1) + '%'], ['Coin-toss days', H.pts(l, 1) + '%'], ['Days', r0(v * w.n / 100) + ' of ' + H.int(w.n)]], note: Math.abs(v - l) < 196 * Math.sqrt(l / 100 * (1 - l / 100) / w.n) ? 'Inside what luck gives.' : 'Outside what luck gives for one ball. With ' + o.n * 2 + ' balls, a few land there anyway.' }); } return out; },
      onPick(it) { if (it) { S.i = it.i; S.sc.value(it.i); S.show(); } },
      update(t, dt) {
        time.value = t; if (busy) busy = paint(dt ? 1 - Math.exp(-dt * 7) : 1);
        const o = V[S.k]; tH.p.copy(o.P[0][S.i]); tL.p.copy(o.P[1][S.i]);
        /* the two labels stand outside the molecule, each on the side its ball is on */
        for (const [g, s] of [[tH, 0], [tL, 1]]) { wp.copy(g.p).applyMatrix4(cam.matrixWorldInverse); const left = wp.x < 0; if (g.left !== left) { g.left = left; g.el.classList.toggle('is-r', left); } g.p.addScaledVector(wp.set(1, 0, 0).applyQuaternion(cam.quaternion), (left ? -1 : 1) * (o.now[S.i * 2 + s] + 0.8)); }
        for (const g of tags) g.hide = !!g.off;
        o.rings.material.uniforms.uPx.value = 0.055;
      },
    };
    return filmed(B, { hw: 14.5, hh: HT / 2 + (innerWidth < 900 ? 2 : 3.6), dist: 120, redraw: ctx.redraw });
  },
};
export default HUB;
if (typeof document !== 'undefined' && document.getElementById('hubGl')) boot(HUB);
