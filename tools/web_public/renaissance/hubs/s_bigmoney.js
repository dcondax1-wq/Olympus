/* Big money (wave 12-26, d-cot). Who is long and who is short Nasdaq futures, week by week, as four icebergs in one dark sea: the ice above
 * the water is every contract that group holds long, the ice under the water every contract it holds short, to one scale. Time runs away
 * from you; the cut face in front is the chosen week. So a berg that rides high is a group leaning long, one that hangs deep leans short.
 * Data: nq/hubs/bigmoney.json (CFTC; tools/hubs/bigmoney_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { Grade } from './film.js?v=1';

const DOC = document, HS = innerWidth < 900 ? 6.9 : 5.4, DEP = 26, PITCH = 3.3, K = 26;
const SHORT = { am: 'Managers', lev: 'Hedge', dl: 'Dealers', sm: 'Small' };
const WHO = { am: 'Pension and mutual funds, mostly long to own the index', lev: 'Fast money: trend funds, spreads, index arbitrage', dl: 'Banks on the other side of their clients', sm: 'Everybody too small to report' };
const UPC = '#7CF0C8', DNC = '#FF9A8F';
const k1 = (v) => (v >= 0 ? '+' : '−') + (Math.abs(v) / 1000).toFixed(Math.abs(v) < 9950 ? 1 : 0) + 'k';
const sg = (v) => (v >= 0 ? '+' : '−') + H.int(Math.abs(v));
const pc = (v) => (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%';
const el = (t, c, x) => { const e = DOC.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const table = (head, rows) => { const t = el('table', 'dc-t'), h = el('tr'); head.forEach((x) => h.append(el('th', '', x))); t.append(h);
  for (const r of rows) { const tr = el('tr', r.hot ? 'is-hot' : ''); r.c.forEach((x) => { const td = el('td'); if (x instanceof Node) td.append(x); else if (Array.isArray(x)) { td.append(DOC.createTextNode(x[0])); if (x[1]) td.append(el('small', '', x[1])); if (x[2]) td.className = x[2]; } else td.textContent = x; tr.append(td); }); t.append(tr); } return t; };

const ICE = `
float h31(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float n3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.-2.*f);
  return mix(mix(mix(h31(i), h31(i+vec3(1,0,0)), f.x), mix(h31(i+vec3(0,1,0)), h31(i+vec3(1,1,0)), f.x), f.y), mix(mix(h31(i+vec3(0,0,1)), h31(i+vec3(1,0,1)), f.x), mix(h31(i+vec3(0,1,1)), h31(i+vec3(1,1,1)), f.x), f.y), f.z); }
`;
const hub = {
  id: 'bigmoney', still: 9, clear: 0x010406,
  bloom: { strength: 0.22, radius: 0.55, threshold: 0.9 },
  orbit: { yaw: innerWidth < 900 ? 0.24 : 0.34, pitch: 0.13, dist: 24, minPitch: 0.02, maxPitch: 1.0, drift: 0.05 },
  oneK: 'This week',
  one({ r }) { return r.headline; },
  async data() {
    const r = await json('../../nq/hubs/bigmoney.json');
    if (!r.weeks || r.weeks.length < 60 || !r.groups) throw new Error('the weekly report is not on file yet');
    return { r };
  },
  text({ r }) {
    const g = Object.fromEntries(r.groups.map((x) => [x.k, x]));
    put('span', 'positions of ' + H.md(r.asof) + ', ' + r.asof.slice(0, 4));
    put('big', sg(g.am.net)); put('bigK', 'contracts, asset managers net');
    put('cap', 'Ice above the water is contracts held long, ice below is contracts held short, all to one scale. Time runs away from you: three years, the cut face in front is the week on the slider. A group whose ice is mostly above the water is betting on higher prices, or hedging something that needs them.');
    const who = DOC.getElementById('bmWho');
    who.append(table(['', 'Net', 'Week', 'In 3 years'], r.groups.map((x) => { const q = el('span', 'bm-g'), i = el('i'); i.style.left = (x.rank == null ? 50 : x.rank) + '%'; q.append(i); q.setAttribute('role', 'img'); q.setAttribute('aria-label', x.rank + ' of 100');
      const w = el('div'); w.append(q, el('small', '', x.rank + ' of 100')); return { c: [[x.name, Math.round(x.long / 1000) + 'k long, ' + Math.round(x.short / 1000) + 'k short'], [sg(x.net), '', x.net >= 0 ? 'up' : 'dn'], sg(x.chg), w] }; })));
    const A = [], add = (x, side, nm) => { const a = x.after.nq && x.after.nq[side + '_w4']; if (a && a.n) A.push({ p: a.p, c: [[x.name, nm], [String(a.n), a.ep + ' spells'], a.up + '%', pc(a.avg), a.p.toFixed(2)] }); };
    r.groups.forEach((x) => { add(x, 'hi', 'crowded long'); add(x, 'lo', 'crowded short'); });
    const b = g.am.after.nq.hi_w4, low = Math.min(...A.map((x) => x.p)), any = low < 0.05 / r.tests, near = A.find((x) => x.p === low);
    DOC.getElementById('bmAfter').append(table(['', 'Weeks', 'NQ up', 'Average', 'Luck'], A.concat({ hot: true, c: [['Every week', 'the base rate'], String(b.n0), b.up0 + '%', pc(b.avg0), ''] })));
    put('crowd', any ? 'One crowded reading did beat plain luck over the next four weeks. See the last column.' : 'No crowded reading beat plain luck. NQ rose in ' + b.up0 + '% of all four-week stretches anyway, and being at an extreme did not change that by more than chance.');
    put('crowdN', 'Crowded = the net position is in the top or bottom tenth of the 3 years up to that week. NQ is measured for four weeks from the first close after the report could be read. Luck = how often a random shift of the same signal does as well: under 0.05 would be interesting once, but ' + r.tests + ' looks were made, so one near 0.05 is expected from luck. A spell is one crowded period; few spells means little proof. ' + (near ? 'The closest was ' + near.c[0][0].toLowerCase() + ' ' + near.c[0][1] + ' (' + near.c[3] + ', luck ' + near.p.toFixed(2) + '), on only ' + near.c[1][1] + '. ' : '') + 'The same rule was run on S&P 500 futures: too few crowded weeks there to confirm any of it.');
    const S = DOC.getElementById('bmSame');
    r.groups.slice().sort((x, y) => y.same.r - x.same.r).forEach((x) => { const d = el('div', 'bm-s'), s = el('span'), i = el('i', x.same.r < 0 ? 'is-neg' : ''), w = Math.abs(x.same.r) * 50; i.style.width = w + '%'; i.style.left = (x.same.r < 0 ? 50 - w : 50) + '%'; s.append(i); d.append(el('div', '', x.name), s, el('b', '', (x.same.r < 0 ? '−' : '+') + Math.abs(x.same.r).toFixed(2))); S.append(d); });
    put('sameN', 'Right = the group bought in weeks NQ rose (it chases). Left = it sold into the rise (it fades). 0 = no link, 1 = always. ' + g.am.same.n + ' weeks. It describes the same week, so it is not a forecast.');
    const x = r.groups.filter((q) => q.rank != null && (q.rank >= r.rule.hi || q.rank <= r.rule.lo));
    put('means', (x.length ? x.map((q) => q.name).join(' and ') + (x.length > 1 ? ' are' : ' are') + ' at a 3-year extreme now. ' : 'Nobody is at a 3-year extreme now. ') + 'Either way it is background, not a signal: on these numbers there is no reason to trade NQ up or down because of this report.');
    put('cannot', 'The count is taken on a Tuesday and published on Friday afternoon, so it is always at least three days old. It shows futures only: a fund that is short here may own the same stocks elsewhere. It says nothing about one day or one trade.');
    put('src', 'Source: ' + r.src + ', positions of ' + r.asof + '. NQ futures daily closes to ' + r.nq_to + '. Weeks the CFTC published late in 2023 and 2025 are left out.');
  },
  build(ctx, { r }) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 1, 0.1, 400);
    const W = r.weeks, n = W.length, G = r.groups, U = { uT: { value: 0 }, uUp: { value: 0 }, uCut: { value: 0 } };
    let mx = 1; for (const w of W) for (let g = 0; g < 4; g++) mx = Math.max(mx, w[2 + 2 * g], w[3 + 2 * g]);
    const y = (v) => v / mx * HS, dz = DEP / (n - 1), X = (g) => (g - 1.5) * PITCH;

    /* night over a cold sea: one shader sky, the light comes from low behind the ice */
    const sky = new THREE.Mesh(new THREE.SphereGeometry(180, 32, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: 'varying vec3 vD; void main(){ float h = normalize(vD).y; vec3 up = mix(vec3(.012,.040,.052), vec3(.0008,.0022,.0045), smoothstep(-.02, .30, h)); vec3 dn = mix(vec3(.0025,.020,.026), vec3(.0002,.0012,.002), smoothstep(0., -.42, h)); gl_FragColor = vec4(h > 0. ? up : dn, 1.); }' }));
    sky.renderOrder = -5; scene.add(sky);

    /* one berg: rings of K points around each week. aH = 0 at the water, +1 crest, -1 keel. The crest and the keel are the exact counts. */
    const iceMat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...U, uSel: { value: -1 } },
      vertexShader: `attribute float aG; uniform float uUp; uniform float uCut; varying vec3 vW; varying vec3 vL; varying float vG; void main(){ vec3 p = position; vL = p; p.y *= uUp; p.z += uCut; vG = aG; vec4 w = modelMatrix * vec4(p, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: ICE + `uniform float uT; uniform float uSel; varying vec3 vW; varying vec3 vL; varying float vG;
        void main(){ if (vW.z > .001) discard;
          vec3 V = normalize(cameraPosition - vW), n = normalize(cross(dFdx(vW), dFdy(vW))); if (dot(n, V) < 0.) n = -n;
          float g = n3(vL * vec3(3.2, 2.2, 1.6)), f = n3(vL * vec3(11., 7., 6.)); n = normalize(n + (vec3(g, f, n3(vL * 5.)) - .5) * .5);
          vec3 L = normalize(vec3(-.55, .62, .56)); float d = max(dot(n, L), 0.), rim = pow(1. - max(dot(n, V), 0.), 3.), sp = pow(max(dot(n, normalize(L + V)), 0.), 60.);
          float age = clamp(-vW.z / ${DEP.toFixed(1)}, 0., 1.), fog = exp(-age * 2.1);
          vec3 c;
          if (vW.y > 0.) { float snow = smoothstep(.15, .75, n.y); vec3 body = mix(vec3(.10,.34,.42), vec3(.70,.86,.92), .35 + .65 * snow);
            c = body * (d * .95 + .10) + vec3(.10,.42,.50) * rim * .8 + vec3(1.) * sp * .7; c += vec3(.03,.22,.25) * exp(-vW.y * 2.4); }
          else { float dp = -vW.y, ca = pow(1. - abs(2. * n3(vec3(vW.x * 2.2 + uT * .12, vW.y * .7, vW.z * 2.2 - uT * .1)) - 1.), 6.);
            vec3 body = mix(vec3(.05,.62,.66), vec3(.012,.13,.22), smoothstep(0., 4.2, dp));
            c = body * (.30 + .55 * max(dot(n, normalize(vec3(-.3, .9, .4))), 0.) + .25 * g) + vec3(.10,.55,.58) * (rim * .55 + ca * .5 * exp(-dp * .8)); }
          c *= uSel < 0. ? 1. : mix(.28, 1.12, 1. - step(.5, abs(uSel - vG)));
          c = mix(vW.y > 0. ? vec3(.012,.040,.052) : vec3(.0025,.020,.026), c, fog); gl_FragColor = vec4(c, 1.); }` });
    const rnd = H.rng(1226), prof = []; for (let k = 0; k < K; k++) prof.push(rnd());
    const ring = (g, i) => {                                       // the outline of one week, from the crest round to the keel and back
      const up = y(W[i][2 + 2 * g]), dn = y(W[i][3 + 2 * g]), out = [];
      for (let k = 0; k < K; k++) { const a = k / K * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), top = c > 0, e = Math.abs(c);
        const j = 0.82 + 0.36 * prof[k] + 0.16 * Math.sin(i * 0.21 + k * 1.7 + g * 2) , w = (top ? 0.78 : 1.02) * Math.pow(Math.abs(s), top ? 1.15 : 0.8) * j;
        out.push([Math.sign(s) * w, top ? up * Math.pow(e, 1.05) : -dn * Math.pow(e, 0.92)]); }
      return out; };
    const P = [], A = [], I = [];
    for (let g = 0; g < 4; g++) { const b = P.length / 3;
      for (let i = 0; i < n; i++) for (const q of ring(g, i)) { P.push(X(g) + q[0], q[1], -(n - 1 - i) * dz); A.push(g); }
      for (let i = 0; i < n - 1; i++) for (let k = 0; k < K; k++) { const a = b + i * K + k, c = b + i * K + (k + 1) % K; I.push(a, c, a + K, c, c + K, a + K); } }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('aG', new THREE.Float32BufferAttribute(A, 1)); geo.setIndex(I);
    const ice = new THREE.Mesh(geo, iceMat); ice.frustumCulled = false; scene.add(ice);

    /* the cut face: the chosen week, clear old ice with its layers showing; the colour at the water says long (mint) or short (coral) */
    const faces = [];
    for (let g = 0; g < 4; g++) {
      const fg = new THREE.BufferGeometry(), pos = new Float32Array((K + 1) * 3), rr = new Float32Array(K + 1).fill(1); rr[K] = 0; const ix = []; for (let k = 0; k < K; k++) ix.push(K, k, (k + 1) % K);
      fg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); fg.setAttribute('aR', new THREE.BufferAttribute(rr, 1)); fg.setIndex(ix);
      const u = { uC: { value: new THREE.Color(UPC) }, uDim: { value: 1 } };
      const m = new THREE.Mesh(fg, new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { ...U, ...u },
        vertexShader: 'attribute float aR; uniform float uUp; varying float vR; varying vec3 vP; void main(){ vec3 p = position; p.y *= uUp; vP = p; vR = aR; gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }',
        fragmentShader: ICE + `uniform vec3 uC; uniform float uDim; varying float vR; varying vec3 vP;
          void main(){ float lay = n3(vec3(vP.x * .8, vP.y * 7. + n3(vP * 1.3) * 2., 3.)), fr = n3(vP * 14.), e = smoothstep(.80, 1., vR);
            vec3 up = mix(vec3(.13,.40,.48), vec3(.50,.76,.84), lay * .55 + .25 * vR), dn = mix(vec3(.03,.42,.47), vec3(.010,.13,.21), smoothstep(0., 4.6, -vP.y)) * (.62 + .5 * lay);
            vec3 c = (vP.y > 0. ? up * .62 : dn) + fr * .012; c += e * (vP.y > 0. ? vec3(.38,.56,.62) : vec3(.04,.40,.44)) * .7;
            c = mix(c, uC * uC * 1.15, exp(-abs(vP.y) * 5.) * .75); gl_FragColor = vec4(c * uDim, 1.); }` }));
      m.position.set(X(g), 0, 0.012); m.frustumCulled = false; m.userData = u; scene.add(m); faces.push(m);
    }
    /* the sea: clear in front like a split-shot photo, it closes over the ice far away */
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(700, 380, 1, 1), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: U,
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: ICE + `uniform float uT; varying vec3 vW;
        void main(){ vec2 p = vW.xz; float a = n3(vec3(p * 1.5 + vec2(uT * .16, 0.), uT * .18)), b = n3(vec3(p * 4.2 - vec2(0., uT * .22), uT * .25)); vec3 V = cameraPosition - vW; float far = length(V); V /= far;
          vec3 n = normalize(vec3((a - .5) * .34 + (b - .5) * .16, 1., (b - .5) * .34 + (a - .5) * .12)); float fr = .03 + .97 * pow(1. - max(abs(dot(n, V)), 0.), 5.);
          vec3 R = reflect(-V, n), sk = mix(vec3(.016,.052,.066), vec3(.001,.004,.008), smoothstep(0., .4, abs(R.y))); float gl = pow(max(dot(R, normalize(vec3(-.35, .30, -.9))), 0.), 180.);
          float ed = smoothstep(.10, 0., -vW.z); vec3 c = sk + vec3(.7,.95,1.) * gl * .8 + vec3(.25,.75,.80) * ed * .55; float al = clamp(fr * .85 + .16 + gl + ed * .5, 0., .93);
          vec3 hz = vec3(.012,.040,.052); float k = smoothstep(26., 74., far); gl_FragColor = vec4(mix(c, hz, k), mix(al, 1., k)); }` }));
    sea.rotation.x = -Math.PI / 2; sea.position.set(0, 0, -190); sea.renderOrder = 4; scene.add(sea);

    const tags = G.map((g, k) => { const e = ctx.tag('<span class="dc-tag"><b>' + SHORT[g.k] + '</b><i></i></span>', UPC, ''); return { el: e, i: e.querySelector('i'), key: true, hide: true, p: new THREE.Vector3(X(k), 0, 0) }; });
    let cur = n - 1, to = n - 1, sel = -1, shown = -1;
    const face = (f) => {                                           // the week may lie between two reports while it glides: the face follows, the words wait for the real week
      const i0 = Math.min(n - 2, Math.floor(f)), t = f - i0;
      for (let g = 0; g < 4; g++) { const a = ring(g, i0), b = ring(g, i0 + 1), p = faces[g].geometry.attributes.position; let my = 0;
        for (let k = 0; k < K; k++) { const px = a[k][0] + (b[k][0] - a[k][0]) * t, py = a[k][1] + (b[k][1] - a[k][1]) * t; p.setXYZ(k, px, py, 0); my = Math.max(my, py); }
        p.setXYZ(K, 0, 0, 0); p.needsUpdate = true; tags[g].p.y = my + 1.0; }
      const i = Math.round(f); if (i === shown) return; shown = i;
      for (let g = 0; g < 4; g++) { const net = W[i][2 + 2 * g] - W[i][3 + 2 * g], c = net >= 0 ? UPC : DNC; tags[g].i.textContent = k1(net); tags[g].el.style.setProperty('--tag-c', c); tags[g].w = null; faces[g].userData.uC.value.set(c); }
    };
    face(cur);
    const picks = () => { const i = Math.round(to), w = W[i], q = i > 0 ? W[i - 1] : null, px = r.price && r.price[i];
      return G.flatMap((g, k) => { const L = w[2 + 2 * k], S = w[3 + 2 * k], net = L - S, it = { kick: 'Week of ' + H.md(w[0]) + ', ' + w[0].slice(0, 4), title: g.name, color: net >= 0 ? UPC : DNC, k,
        rows: [['Long', H.int(L)], ['Short', H.int(S)], ['Net', sg(net)]].concat(q ? [['Change', sg(net - (q[2 + 2 * k] - q[3 + 2 * k]))]] : [], g.ranks[i] != null ? [['In 3 years', g.ranks[i] + ' of 100']] : [], px ? [['NQ then', H.int(px)]] : []), note: WHO[g.k] + '.' };
        return [0.62, 0.15, -0.35, -0.75].map((f) => ({ ...it, p: new THREE.Vector3(X(k), f > 0 ? y(L) * f : y(S) * f, 0) })); }); };
    const sc = ctx.scrub({ label: 'Week', walk: true, n, value: n - 1, fmt: (i) => H.md(W[i][0]) + ' ' + W[i][0].slice(0, 4), on: (i) => { to = i; if (ctx.still) { cur = to; U.uCut.value = (n - 1 - cur) * dz; face(cur); } if (ctx.redraw) ctx.redraw(); } });
    const one = DOC.querySelector('.hub-card > .hub-one'), sl = DOC.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    void sc;
    return {
      scene, camera, target: new THREE.Vector3(0, 0.1, -1), tags, picks, passes: [new Grade({ exposure: 1.5, vignette: 0.3, sat: 1.04 })], frame: { w: 6.7, h: HS + 0.6 },
      onPick: (it) => { sel = it ? it.k : -1; iceMat.uniforms.uSel.value = sel; faces.forEach((f, g) => { f.userData.uDim.value = sel < 0 || sel === g ? 1 : 0.3; }); },
      update(t, dt) {
        U.uT.value = t; U.uUp.value = Math.max(0.001, H.ease((t - 0.2) / 1.6));
        if (Math.abs(to - cur) > 0.002) { cur += (to - cur) * (dt ? 1 - Math.exp(-dt * 9) : 1); if (Math.abs(to - cur) < 0.01) cur = to; face(cur); }
        U.uCut.value = (n - 1 - cur) * dz;
        for (const g of tags) g.hide = t < 1.6;
      },
    };
  },
};
boot(hub);
