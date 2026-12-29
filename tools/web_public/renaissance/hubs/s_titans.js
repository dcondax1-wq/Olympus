/* Titans (wave 12-26, d-mega). A cutaway: each giant company is a glass tower. Height = a year of sales, the lit floors at the bottom = what
 * it kept (net income), the glowing foundation under the ground = what it spent on buildings and equipment. One scale for everything, a floor
 * line every 25 billion dollars. The slider walks the quarters from 2017. Data: nq/hubs/titans.json (tools/hubs/titans_build.py, SEC filings). */
import { boot, json, put, H, THREE } from './hubs.js?v=11';
import { GLSL, polish, lines, segs, filmed, labelsOn } from './filmkit.js?v=5';

const K = 0.125, FLOOR = 25, S = 6.4;            // scene units per billion; billions per floor; half width of a tower
const bn = (x) => (x == null ? '—' : Math.abs(x) >= 100 ? H.int(x) : H.pts(x, Math.abs(x) < 10 ? 1 : 0)).replace('-', '−');
const usd = (x) => (x >= 1000 ? '$' + H.pts(x / 1000, 2) + ' trillion' : '$' + H.int(x) + ' billion');
const qn = (s) => H.MON[+s.slice(5, 7) - 1] + ' ' + s.slice(0, 4);
const ch = (a, b) => (a == null || b == null || b <= 0 ? null : Math.round((a / b - 1) * 100));
const pc = (x) => (x == null ? '' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x) + '%');

function table(d, i) {
  const tb = document.getElementById('tiRows'); tb.textContent = '';
  const last = i === d.qs.length - 1; put('listK', (last ? 'The newest year' : 'The year to ' + qn(d.qs[i])) + ', company by company');
  for (const c of d.cos.filter((x) => x.q[i]).sort((a, b) => b.q[i][0] - a.q[i][0])) {
    const v = c.q[i], y = last ? c.y : (c.q[i - 4] || null), tr = document.createElement('tr');
    const cell = (cls, x, k) => { const td = document.createElement('td'), sm = document.createElement('small'); td.className = cls; td.append(bn(x)); const g = y ? ch(x, y[k]) : null; sm.textContent = g == null ? '\u00a0' : g > 999 ? 'over 10x' : pc(g); td.append(sm); tr.append(td); };
    const n = document.createElement('td'), e = document.createElement('small'); n.append(c.name); e.textContent = 'to ' + H.md(v[4]); n.append(e); tr.append(n); cell('', v[0], 0); cell('p', v[1], 1); cell('c', v[2], 2); tb.append(tr);
  }
}
function head(d, i) { put('big', usd(d.tot[i][0]).replace(' trillion', 'T').replace(' billion', 'B')); put('asof', 'sold in the year to ' + qn(i === d.qs.length - 1 ? d.qs[i] : d.qs[i])); table(d, i); }

const hub = {
  id: 'titans', still: 14, clear: 0x020405,
  bloom: { strength: 0.4, radius: 0.5, threshold: 0.6 },
  orbit: { yaw: 0.3, pitch: 0.1, dist: 260, minPitch: 0.02, maxPitch: 1.2, drift: 0.05 },
  data: () => json('../../nq/hubs/titans.json'),
  text(d) {
    const n = d.qs.length - 1, t = d.tot[n], y = d.yoy, i0 = d.qs.indexOf('2019-12-31'), t0 = d.tot[i0]; put('one', d.headline); head(d, n);
    const top3 = d.spend.slice(0, 3), s3 = top3.reduce((a, x) => a + x[1], 0);
    put('means', `These companies are more than half of NQ, so their money is NQ's money. In a year sales rose ${Math.round(y.s)}%, what they kept ${Math.round(y.p)}%, and NQ ${d.nq_year == null ? 'has no figure' : pc(Math.round(d.nq_year))} over the same time. `
      + `${top3.map((x) => x[0]).join(', ')} alone spent ${usd(s3)} on building. Part of that money buys chips and servers from other giants on this page, so a cut could hurt both sides of the index. Building now takes ${Math.round(t[2] / t[0] * 100)} cents of every dollar sold, against ${Math.round(t0[2] / t0[0] * 100)} at the end of 2019.`);
    put('cannot', `Whether the stocks are cheap, or what they do next: these are past results, filed weeks after a quarter ends. What was kept can include one-time gains on investments, and rented data centers are not in the spending. `
      + d.missing.map((m) => m.name + ' is not here (' + m.why + ').').join(' ') + ' Companies close their books on different dates, up to about three months apart.');
    put('source', d.source);
    document.body.classList.add('has-one');
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 1, 1400), n = d.qs.length, tags = [], T = [];
    /* tall ones at the back in the middle, small ones in front: every tower is seen */
    const order = d.cos.map((c, i) => [i, (c.q[n - 1] || [0])[0]]).sort((a, b) => b[1] - a[1]).map((x) => x[0]);
    const place = order.map((_, r) => (r < 4 ? [[9.5, -9.5, -28.5, 28.5][r], -20] : r < 9 ? [[19, -19, 0, -38, 38][r - 4], 1] : [[-48, 60, -31, 44][r - 9] ?? 60 + (r - 12) * 17, 20]));      // the front four stand clear of the deep foundations behind them

    const box = new THREE.BoxGeometry(2 * S, 1, 2 * S);
    const vert = 'varying vec3 vW; varying vec3 vN; varying vec3 vL; void main(){ vL = position; vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vN = normal; gl_Position = projectionMatrix * viewMatrix * w; }';
    const F = (FLOOR * K).toFixed(4);
    const face = `varying vec3 vW; varying vec3 vN; varying vec3 vL; uniform float uSeed; uniform float uSel;
      float line(float x, float w){ float f = fwidth(x); float d = abs(fract(x - .5) - .5); return smoothstep(w + f, w, d) * smoothstep(1.2, .35, f); }`;
    const towerM = (seed) => new THREE.ShaderMaterial({ uniforms: { uSeed: { value: seed }, uSel: { value: 0 }, uH: { value: 1 }, uP: { value: 0 } }, vertexShader: vert,
      fragmentShader: GLSL + face + `uniform float uH; uniform float uP;
        void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float up = step(.5, n.y), u = abs(n.x) > .5 ? vL.z : vL.x, y = vW.y; vec3 tint = vec3(.55,.72,.9);
          float nv = max(dot(n, V), 0.); vec3 col = vec3(.010,.016,.024) + studio(reflect(-V, n), tint, .16) * (.10 + .55 * pow(1. - nv, 4.));
          vec2 cell = vec2(u / ${(S / 4).toFixed(3)}, y / (${F} / 3.)); vec2 id = floor(cell), f = fract(cell); float px = max(fwidth(cell.x), fwidth(cell.y));
          float win = smoothstep(.12, .2, f.x) * smoothstep(.88, .8, f.x) * smoothstep(.2, .3, f.y) * smoothstep(.86, .76, f.y); win = mix(win, .42, smoothstep(.25, .7, px));
          float r = h21(id + uSeed * 17. + n.xz * 31.), lit = step(y, uP) * (1. - up);
          col += lit * win * vec3(.12,.80,.70) * (.45 + .75 * r) ; col += lit * vec3(.004,.05,.045);
          col += (1. - lit) * (1. - up) * win * vec3(.10,.14,.19) * (.2 + .8 * step(.55, r));
          float fl = line(y / ${F}, .02) * (1. - up); col += fl * (lit > .5 ? vec3(.10,.42,.38) : vec3(.10,.13,.17));
          float edge = smoothstep(${(S - .28).toFixed(2)}, ${S.toFixed(2)}, abs(u)) * (1. - up); col += edge * mix(vec3(.22,.29,.38), vec3(.2,.85,.75), lit) * .6;
          float cap = smoothstep(.7, .0, abs(y - uP)) * step(.4, uP) * (1. - up); col += cap * vec3(.35,1.,.9) * .7;
          float e2 = max(smoothstep(${(S - .3).toFixed(2)}, ${S.toFixed(2)}, abs(vL.x)), smoothstep(${(S - .3).toFixed(2)}, ${S.toFixed(2)}, abs(vL.z))); col += up * (e2 * vec3(.75,.88,1.) * .8 + vec3(.02,.03,.04));
          col *= 1. + uSel * .8; gl_FragColor = vec4(film(col), 1.); }` });
    const rootM = (seed) => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.FrontSide, blending: THREE.AdditiveBlending, uniforms: { uSeed: { value: seed }, uSel: { value: 0 }, uD: { value: 1 } }, vertexShader: vert,
      fragmentShader: GLSL + face + `uniform float uD; void main(){ vec3 n = normalize(vN), V = normalize(cameraPosition - vW); float side = 1. - abs(n.y), u = abs(n.x) > .5 ? vL.z : vL.x, y = -vW.y; float t = clamp(y / uD, 0., 1.);
          float pile = smoothstep(.34, .20, abs(fract(u / ${(S / 2).toFixed(2)}) - .5)); float fl = line(y / ${F}, .03); float edge = smoothstep(${(S - .3).toFixed(2)}, ${S.toFixed(2)}, abs(u));
          vec3 c = vec3(1.,.34,.12) * (side * (pile * (.16 + .34 * t) + .05 + fl * .35 + edge * .5) + (1. - side) * .5); gl_FragColor = vec4(c * (1. + uSel * .6), 1.); }` });
    order.forEach((ci, r) => {
      const c = d.cos[ci], [x, z] = place[r], tw = new THREE.Mesh(box, towerM(r + 1)), rt = new THREE.Mesh(box, rootM(r + 1)); rt.renderOrder = 3; tw.position.set(x, 0, z); rt.position.set(x, 0, z); scene.add(tw, rt);
      const el = ctx.tag('<b>' + c.name + '</b> <i></i>', '#DCE8F4'), tg = { el, p: new THREE.Vector3(x, 0, z), key: r < 4, own: true, hide: true }; tags.push(tg);
      const rl = ctx.tag('<b>' + c.name + '</b> <i></i>', '#FF9468'), rg = { el: rl, p: new THREE.Vector3(x > 25 ? x + S : x > 0 ? x - S * 1.6 : x, 0, z), own: true, hide: true }; rl.classList.add('ti-root'); tags.push(rg);      // whose foundation this is: the deepest three; on a phone the deepest one (three ran into each other and under the JARVIS button)
      T.push({ c, x, z, rg, rnum: rl.querySelector('i'), tw, rt, tg, num: el.querySelector('i'), v: [0, 0, 0], to: [0, 0, 0], r });
    });
    /* the ground: a thin dark glass sheet with a hairline grid; light spills round each foot */
    const G = new THREE.Mesh(new THREE.PlaneGeometry(320, 320), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: { uF: { value: T.map((q) => new THREE.Vector4(q.x, q.z, 0, 0)) } },
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: GLSL + `varying vec3 vW; uniform vec4 uF[${T.length}]; void main(){ vec2 p = vW.xz; float r = length(p * vec2(.9, 1.)); float fade = exp(-r * r / 4600.); vec2 g = abs(fract(p / 9.5 - .5) - .5), w = fwidth(p / 9.5); float l = max(smoothstep(w.x * 1.4, 0., g.x), smoothstep(w.y * 1.4, 0., g.y)) * smoothstep(.6, .1, max(w.x, w.y));
          vec3 c = vec3(.10,.14,.18) * l; for (int i = 0; i < ${T.length}; i++) { vec2 q = abs(p - uF[i].xy) - ${S.toFixed(1)}; float e = length(max(q, 0.)); c += vec3(.10,.75,.66) * uF[i].z * exp(-e * .35) * .30 + vec3(1.,.36,.14) * uF[i].w * exp(-e * .5) * .16; }
          gl_FragColor = vec4(film(c * fade), (.42 + l * .2) * fade); }` }));
    G.rotation.x = -Math.PI / 2; G.renderOrder = 2; scene.add(G);

    let at = -1, picked = null, held = false;
    const setQ = (i) => {
      i = H.clamp(i, 0, n - 1); if (i === at) return; at = i;
      for (const q of T) { const v = q.c.q[i]; q.to = v ? [Math.max(0, v[0]) * K, Math.max(0, v[1]) * K, Math.max(0, v[2] || 0) * K] : [0, 0, 0]; q.has = !!v; q.num.textContent = v ? '$' + bn(v[0]) + 'B' : ''; q.tg.w = null; }
      const deep = T.map((q) => q.to[2]).sort((a, b) => b - a)[innerWidth < 900 ? 0 : 2]; for (const q of T) { q.deep = q.to[2] > 2 && q.to[2] >= deep; q.rnum.textContent = '$' + bn(q.to[2] / K) + 'B'; q.rg.key = q.deep; q.rg.w = null; }
      head(d, i);
    };
    const pose = () => {
      const f = G.material.uniforms.uF.value;
      T.forEach((q, i) => {
        const [h, p, c] = q.v; q.tw.visible = h > .05; q.tw.scale.y = Math.max(.05, h); q.tw.position.y = h / 2; q.tw.material.uniforms.uP.value = p; q.tw.material.uniforms.uSel.value = picked === i ? 1 : 0;
        q.rt.visible = c > .05; q.rt.scale.y = Math.max(.05, c); q.rt.position.y = -c / 2; q.rt.material.uniforms.uD.value = Math.max(.1, c); q.rt.material.uniforms.uSel.value = picked === i ? 1 : 0;
        q.tg.p.y = h + 1; q.rg.p.y = -c - 1; q.rg.p.z = q.z + S; f[i].z = Math.min(1, p / 12); f[i].w = Math.min(1, c / 8);
      });
    };
    const snap = () => { for (const q of T) q.v = q.to.slice(); pose(); };
    const scr = ctx.scrub({ label: 'Year ending', walk: true, n, value: n - 1, fmt: (i) => qn(d.qs[i]), on: (i) => { held = true; setQ(i); if (ctx.still) { snap(); ctx.redraw(); } } });
    const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, go = !ctx.still && !calm && !(window.OlyOnce && window.OlyOnce.instant); setQ(go ? 0 : n - 1); if (!go) snap();
    const picks = () => T.filter((q) => q.has).map((q) => {
      const v = q.c.q[at], y = at === n - 1 ? q.c.y : (q.c.q[at - 4] || null), w = (x, k) => (x == null ? 'not filed' : bn(x) + ' billion' + (y && ch(x, y[k]) != null ? ' (' + pc(ch(x, y[k])) + ')' : ''));
      return { i: T.indexOf(q), at: () => new THREE.Vector3(q.x, q.v[0] * .6, q.z), kick: 'US dollars, year to ' + H.md(v[4]) + ', ' + v[4].slice(0, 4), title: q.c.name, color: '#6FE3D2',
        rows: [['Sold', w(v[0], 0)], ['Kept', w(v[1], 1)], ['Building', w(v[2], 2)], ['Research', w(v[3], 3)]], note: v[0] > 0 && v[1] != null ? (v[1] >= 0 ? 'Keeps ' + Math.round(v[1] / v[0] * 100) + ' cents of every dollar it sells.' : 'Lost money that year.') : '' };
    });
    return filmed({
      scene, camera, target: new THREE.Vector3(0, 34, 0), tags, picks, onPick(it) { picked = it ? it.i : null; },
      update(t, dt) {
        if (!held && go) { const i = Math.min(n - 1, Math.max(0, Math.floor((t - .6) / 5 * n))); if (i !== at) { setQ(i); if (scr) scr.value(i); } }      // once on opening: 2017 to now in five seconds
        const k = dt ? 1 - Math.exp(-dt * 8) : 1; for (const q of T) for (let j = 0; j < 3; j++) q.v[j] += (q.to[j] - q.v[j]) * k;
        pose(); const more = labelsOn(); for (const q of T) { q.tg.hide = !q.has || !(more || q.tg.key); q.rg.hide = !q.has || !q.deep; }
      },
    }, { redraw: ctx.redraw, dist: 260, hw: 61, hh: 74 });
  },
};
boot(hub);
