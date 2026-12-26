/* Wallet (wave 12-26, d-consumer). One long wallet with a bank card for every quarter since 1991, the newest in front. How far a card stands out
 * of the leather is the share of card loans paid 30 or more days late; the colour of its edge is how much people saved: ice blue = more than
 * normal, coral = less. The front card carries the quarter's own figures. Walk back and the newer cards fold away.
 * Data: nq/hubs/wallet.json (BEA, Federal Reserve, US Census, NQ futures; tools/hubs/wallet_build.py). Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=8';
import { Grade, studio } from './film.js?v=1';
import { table, line, years, sign, box } from './shopkit.js?v=1';

const CW = 1.86, CH = 1.17, DZ = 0.085, IN = '#8FD8FF', OUT = '#FF9A8F';
const qn = (q) => H.MON[+q.slice(5, 7) - 1] + ' to ' + H.MON[+q.slice(5, 7) + 1] + ' ' + q.slice(0, 4), mn = (m) => H.MON[+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4), short = (q) => 'Q' + (Math.floor((+q.slice(5, 7) - 1) / 3) + 1) + ' ' + q.slice(0, 4);
const pc = (v, d = 1) => (v == null ? '—' : sign(v, d, '%'));

const hub = {
  id: 'wallet', still: 9, clear: 0x000000,
  bloom: { strength: 0.35, radius: 0.55, threshold: 0.95 },
  orbit: { yaw: -0.56, pitch: 0.36, dist: 11, minPitch: 0.1, maxPitch: 1.2, drift: 0.05 },
  oneK: 'Now',
  one({ r, C }) { const n = r.now, L = C[C.length - 1]; return 'People save little, ' + n.save.toFixed(2) + ' of every 100 dollars they take home against a normal ' + n.norm.toFixed(2) + ', but they still pay their cards: ' + L.late.toFixed(1) + '% is late, in ' + n.peak[0].slice(0, 4) + ' it was ' + n.peak[1].toFixed(1) + '%.'; },
  async data() {
    const r = await json('../../nq/hubs/wallet.json').catch(() => { throw new Error('the shopper figures did not load. Check the signal and open this page again.'); });
    const C = (r.cards || []).map((a) => Object.fromEntries(r.cols.map((c, i) => [c, a[i]]))); if (C.length < 50) throw new Error('the shopper figures are not on file yet');
    return { r, C };
  },
  text({ r, C }) {
    const n = r.now, st = r.study, L = C[C.length - 1], Y = C[C.length - 5], s = r.series, last = (k, b = 0) => { const m = Object.keys(s[k]).sort(); return s[k][m[m.length - 1 - b]]; }, top = C.reduce((a, b) => (b.debt > a.debt ? b : a));
    put('span', 'to ' + mn(r.asof)); put('big', '$' + n.save.toFixed(2));
    put('cap', r.headline + ' Every card is one quarter, the newest in front, back to 1991. The higher a card stands out of the wallet, the more card loans were paid 30 days late or more. A coral edge means people saved less than normal then, a blue edge means more.');
    box('wlNow').append(table(['', 'Now', 'A year ago'], [
      { c: [['Saved', 'of $100 take-home pay, ' + mn(r.asof)], '$' + n.save.toFixed(2), '$' + last('save', 12).toFixed(2)] },
      { c: [['Paid late', 'share of card loans, ' + short(L.q)], L.late.toFixed(2) + '%', Y.late.toFixed(2) + '%'] },
      { c: [['Card debt', mn(n.debt_m)], '$' + H.int(n.debt) + ' billion', '$' + H.int(last('debt', 12)) + ' billion'] },
      { c: [['Shop sales', 'in ' + mn(n.sales_m) + ', first estimate'], '$' + H.int(n.sales) + ' billion', '$' + H.int(last('sales', 12)) + ' billion'] }]));
    put('nowN', 'Shop sales ' + (Math.abs(n.sales_mo) < 0.05 ? 'did not grow' : n.sales_mo > 0 ? 'rose ' + n.sales_mo.toFixed(1) + '%' : 'fell ' + Math.abs(n.sales_mo).toFixed(1) + '%') + ' from the month before and are ' + pc(n.sales_yr) + ' on the year. That is money spent, so higher prices count as growth.');
    const m = years(C.map((c) => c.q), 10);
    line(box('wlLine'), { v: C.map((c) => c.late), name: 'Card loans paid late', last: L.late.toFixed(2) + '%', zero: 0, label: 'Late share from ' + C[0].late + '% in 1991 to ' + L.late + '% now' });
    line(box('wlLine'), { v: C.map((c) => c.debt), cls: 'b', name: 'Card debt, share of a year’s pay', last: L.debt.toFixed(1) + '%', zero: 0, marks: m, h: 132, label: 'Card debt from ' + C[0].debt + '% of a year of take-home pay in 1991 to ' + L.debt + '% now' });
    put('lineN', 'Card debt is a record in dollars, or close to it, but pay grew faster: it is ' + L.debt.toFixed(1) + '% of a year of take-home pay, against ' + top.debt.toFixed(1) + '% at the top in ' + top.q.slice(0, 4) + '.');
    const v = st.save;
    put('find', 'Not on the day, and only maybe over months. After saving rose for 3 months NQ was higher 3 months later ' + v.up.up + '% of the time (' + v.up.n + ' months), after it fell ' + v.dn.up + '% (' + v.dn.n + '), any month ' + v.all.up + '%.');
    const row = (n1, sub, q, d) => ({ hot: q === v, c: [[n1, sub], [q.up.up + '%', pc(q.up.avg, d) + ', ' + q.up.n], [q.dn.up + '%', pc(q.dn.avg, d) + ', ' + q.dn.n], q.all.up + '%', q.p.toFixed(2)] });
    box('wlTab').append(table(['NQ after', 'Rose', 'Fell', 'Any', 'Luck'], [row('Shop sales', '8:30 AM to 4 PM that day', st.sales, 2), row('Saving', 'over 3 months, then 3 months of NQ', v, 1), row('Late payments', 'on the quarter, then 3 months of NQ', st.late, 1)]));
    put('findN', 'Share of times NQ was higher; under it the average move and how many. Luck = how often the same figures on the wrong dates split NQ as well. After allowing for four looks the saving one is ' + v.holm.toFixed(2) + ', and it needs to be under 0.05. Its months overlap: there are only ' + v.apart.n + ' separate stretches, and on those luck is ' + v.apart.p.toFixed(2) + '. On shop sales mornings the first 15 minutes run ' + st.size.day.toFixed(0) + ' points, on the days around them ' + st.size.near.toFixed(0) + ' (' + st.size.n + ' reports).');
    put('next', (st.next ? H.md(st.next) + ', 8:30 AM New York time: shop sales for the month before. ' : '') + 'Saving and pay come out near the end of each month, card debt in the first week or so, and late payments about seven weeks after a quarter ends.');
    put('means', 'The shopper is slow background, not a trade. Low saving with few late payments says people are spending most of what they earn and still paying. What would change the picture is late payments climbing for several quarters, as from 2006 to 2009.');
    put('cannot', 'One number for a whole country hides who is struggling. Late payments arrive months late. The sales figures here are today’s corrected ones, not what traders saw that morning, and no free record of Wall Street’s forecasts exists. NQ prices on file start in October 2021.');
    put('src', 'Source: ' + r.src + '. The late rate covers all US commercial banks, 30 days or more.');
  },
  build(ctx, { r, C }) {
    const scene = new THREE.Scene(), phone = innerWidth < 900, camera = new THREE.PerspectiveCamera(phone ? 34 : 30, 1, 0.1, 200), n = C.length, norm = r.now.norm;
    scene.environment = studio(ctx.renderer, { key: 0xe8f0ff, keyK: 8, rim: 0x9fc0ff, rimK: 9, fill: 0x6f86b0, fillK: 1.4, roomK: 0.8 });
    const rise = (v) => v * 0.27, SIT = -CH + 0.14, POCKET = 0.0;           // a card at 0% late would only show its top edge
    const tone = (sv) => { const k = H.clamp((sv - norm) / 3.2, -1, 1), a = new THREE.Color(0.55, 0.60, 0.72), b = k > 0 ? new THREE.Color(0.10, 0.62, 1.35) : new THREE.Color(1.5, 0.24, 0.16); return a.lerp(b, Math.pow(Math.abs(k), 0.7)); };
    /* one card: rounded, thin, a real edge. aE = 1 on the edge, so the edge can glow in the card's colour */
    const rr = (w, h, q) => { const s = new THREE.Shape(), x = -w / 2; s.moveTo(x + q, 0); s.lineTo(x + w - q, 0); s.quadraticCurveTo(x + w, 0, x + w, q); s.lineTo(x + w, h - q); s.quadraticCurveTo(x + w, h, x + w - q, h); s.lineTo(x + q, h); s.quadraticCurveTo(x, h, x, h - q); s.lineTo(x, q); s.quadraticCurveTo(x, 0, x + q, 0); return s; };
    const geo = new THREE.ExtrudeGeometry(rr(CW, CH, 0.11), { depth: 0.026, bevelEnabled: true, bevelThickness: 0.004, bevelSize: 0.004, bevelSegments: 1, curveSegments: 8 });
    { const nn = geo.attributes.normal, e = new Float32Array(nn.count); for (let i = 0; i < nn.count; i++) e[i] = Math.abs(nn.getZ(i)) < 0.9 ? 1 : 0; geo.setAttribute('aE', new THREE.BufferAttribute(e, 1)); }
    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.34, metalness: 0.25, envMapIntensity: 0.9 }), sel = { value: -1 };
    mat.onBeforeCompile = (s) => {
      s.uniforms.uSel = sel;
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aE; varying float vE; varying vec2 vC; varying float vOn; uniform float uSel;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvE = aE; vC = position.xy; vOn = float(gl_InstanceID) == uSel ? 1. : 0.;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vE; varying vec2 vC; varying float vOn;')
        /* a dark card with a hint of its colour, brighter towards the top; the thin edge carries the light */
        .replace('#include <color_fragment>', '#include <color_fragment>\nvec3 tint = diffuseColor.rgb; float upk = smoothstep(0., ' + CH.toFixed(2) + ', vC.y); diffuseColor.rgb = mix(vec3(.018, .021, .028) + tint * .035 * upk, vec3(.05), vE);')
        .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += tint * (vE * (.95 + 1.6 * vOn) * (.25 + .75 * upk) + .030 * upk * upk + .10 * vOn * upk);');
    };
    const cards = new THREE.InstancedMesh(geo, mat, n); cards.frustumCulled = false; scene.add(cards);
    C.forEach((c, i) => cards.setColorAt(i, tone(c.save)));
    /* the wallet: soft black leather with a seam, open at the top */
    const len = n * DZ + 0.5, leather = new THREE.MeshStandardMaterial({ color: 0x0b0d12, roughness: 0.62, metalness: 0.05, envMapIntensity: 1.1 });
    leather.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL = (modelMatrix * vec4(position, 1.)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vL; float lh(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
        float cell(vec2 p){ vec2 i = floor(p), f = fract(p); float d = 1.; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 g = vec2(x, y); vec2 o = vec2(lh(i + g), lh(i + g + 7.3)); d = min(d, length(g + o - f)); } return d; }`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        vec2 lp = abs(vNormal.x) > .7 ? vL.zy : vL.xy + vL.zz * .7; lp *= 26.; float c0 = cell(lp); normal = normalize(normal + .28 * vec3(cell(lp + vec2(.12, 0.)) - c0, cell(lp + vec2(0., .12)) - c0, 0.) / .12);`);
    };
    const wal = new THREE.Group(); scene.add(wal);
    const slab = (w, h, d, x, y, z) => { const g = new THREE.ExtrudeGeometry(rr(w, h, 0.08), { depth: d, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.03, bevelSegments: 4, curveSegments: 6 }); const m = new THREE.Mesh(g, leather); m.position.set(x, y, z); wal.add(m); return m; };
    const HT = 1.2; slab(CW + 0.34, HT - 0.1, 0.05, 0, POCKET - HT + 0.02, 0.10);
    for (const s of [-1, 1]) { const m = slab(len, HT, 0.05, s * (CW / 2 + 0.13), POCKET - HT, -len / 2 + 0.12); m.rotation.y = Math.PI / 2; m.position.x -= 0.025; }
    /* the stitching along the front and the sides */
    { const g = new THREE.CapsuleGeometry(0.0075, 0.045, 3, 6), sm = new THREE.MeshStandardMaterial({ color: 0x8fa6d8, roughness: 0.7, envMapIntensity: 0.7 }), O = new THREE.Object3D(), pts = [];
      for (let x = -CW / 2 - 0.08; x <= CW / 2 + 0.081; x += 0.085) pts.push([x, POCKET - 0.14, 0.19, 0]);
      for (const s of [-1, 1]) for (let z = 0.04; z > -len + 0.2; z -= 0.085) pts.push([s * (CW / 2 + 0.215), POCKET - 0.08, z, 1]);
      const st = new THREE.InstancedMesh(g, sm, pts.length); pts.forEach((p, i) => { O.position.set(p[0], p[1], p[2]); O.rotation.set(p[3] ? Math.PI / 2 : 0, 0, p[3] ? 0 : Math.PI / 2); O.updateMatrix(); st.setMatrixAt(i, O.matrix); }); wal.add(st); }
    /* the ground: light that falls off, so the wallet stands on something */
    const ground = new THREE.Mesh(new THREE.CircleGeometry(40, 48).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, vertexShader: 'varying vec3 vW; void main(){ vW = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `varying vec3 vW; void main(){ vec2 a = abs(vec2(vW.x, vW.z + ${(len / 2 - 0.1).toFixed(2)})) - vec2(${(CW / 2 + 0.2).toFixed(2)}, ${(len / 2).toFixed(2)}); float d = length(max(a, 0.)); float s = 1. - .85 * exp(-d * 2.6); gl_FragColor = vec4(vec3(.0105, .0125, .0175) * s * exp(-d * .20), 1.); }` }));
    ground.position.y = POCKET - HT - 0.03; scene.add(ground);

    /* the front card's own print: figures of the chosen quarter, chip, stripe-free front like a real card */
    const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 644; const g2 = cv.getContext('2d'), tex = new THREE.CanvasTexture(cv); tex.anisotropy = 8;
    const print = (c) => {
      g2.clearRect(0, 0, 1024, 644); g2.fillStyle = '#EAF0FF'; g2.textBaseline = 'alphabetic';
      g2.font = '600 58px Inter, system-ui, sans-serif'; g2.fillText(short(c.q), 64, 110);
      g2.font = '500 34px Inter, system-ui, sans-serif'; g2.fillStyle = '#A9B6D6'; g2.textAlign = 'right'; g2.fillText('paid late', 960, 74); g2.fillStyle = '#EAF0FF'; g2.font = '600 64px Inter, system-ui, sans-serif'; g2.fillText(c.late.toFixed(2) + '%', 960, 142); g2.textAlign = 'left';
      const x = 64, y = 196, w = 128, h = 98; g2.fillStyle = '#AEB9D2'; g2.beginPath(); g2.roundRect(x, y, w, h, 18); g2.fill(); g2.strokeStyle = '#3B455F'; g2.lineWidth = 4; g2.beginPath(); g2.roundRect(x + 40, y + 24, 48, 50, 10); for (const k of [0.33, 0.67]) { g2.moveTo(x, y + h * k); g2.lineTo(x + 40, y + h * k); g2.moveTo(x + 88, y + h * k); g2.lineTo(x + w, y + h * k); } g2.stroke();
      g2.fillStyle = '#A9B6D6'; g2.font = '500 34px Inter, system-ui, sans-serif'; g2.fillText('saved of $100', 64, 420); g2.fillText('card debt, of a year’s pay', 470, 420);
      g2.fillStyle = '#EAF0FF'; g2.font = '600 72px Inter, system-ui, sans-serif'; g2.fillText('$' + c.save.toFixed(2), 64, 500); g2.fillText(c.debt.toFixed(1) + '%', 470, 500); tex.needsUpdate = true;
    };
    const face = new THREE.Mesh(new THREE.PlaneGeometry(CW * 0.98, CH * 0.98).translate(0, CH / 2, 0), new THREE.MeshBasicMaterial({ map: tex, transparent: true, color: new THREE.Color(0.62, 0.62, 0.62), depthWrite: false })); scene.add(face);
    print(C[n - 1]); if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => print(C[Math.round(goal)]));

    const O = new THREE.Object3D(); let goal = n - 1, cur = n - 1, key = '';
    const LIFT = 0.86;                                                        // the chosen card is pulled up so its print can be read
    const baseY = (i) => SIT + rise(C[i].late), zAt = (i) => (i - cur) * DZ;
    const seat = (t) => {
      for (let i = 0; i < n; i++) {
        const age = n - 1 - i, up = H.ease((t - 0.15 - age * 0.011) / 0.75), k = i - cur;
        O.rotation.set(0, 0, 0); O.scale.set(1, 1, 1);
        if (k > 0.02) { const f = H.clamp(k, 0, 1); O.position.set(0, baseY(i) - f * 1.6, 0.02 + f * 0.05); if (f >= 1) O.scale.setScalar(0.0001); }
        else O.position.set(0, baseY(i) - (1 - up) * (0.5 + rise(C[i].late)), zAt(i));
        O.updateMatrix(); cards.setMatrixAt(i, O.matrix);
      }
      cards.instanceMatrix.needsUpdate = true;
    };
    const T = (h, c, s) => ctx.tag('<span class="dc-tag">' + h + '</span>', c, s), now = T('<b></b><i></i>', IN), nb = now.querySelector('b'), ni = now.querySelector('i');
    const tags = [{ el: now, p: new THREE.Vector3(), key: true }], peak = C.reduce((a, c, i) => (c.late > C[a].late ? i : a), 0), low = C.reduce((a, c, i) => (c.late < C[a].late ? i : a), 0);
    for (const [i, w] of [[peak, 'late'], [low, 'late']]) tags.push({ el: T('<b>' + C[i].q.slice(0, 4) + '</b><i>' + C[i].late.toFixed(1) + '% ' + w + '</i>', C[i].save < norm ? OUT : IN), p: new THREE.Vector3(), i });
    { const i = C.findIndex((c) => c.q.slice(0, 4) === '1997'); tags.push({ el: T('<b>1997</b><i>' + C[i].late.toFixed(1) + '% late</i>', C[i].save < norm ? OUT : IN), p: new THREE.Vector3(), i }); }
    const label = (t) => { const i = Math.round(cur), c = C[i]; if (label.i !== i) { label.i = i; nb.textContent = short(c.q); ni.textContent = c.late.toFixed(1) + '% late'; now.style.setProperty('--tag-c', c.save < norm ? OUT : IN); tags[0].w = null; print(c); }
      for (const q of tags) { const j = q.key ? cur : q.i, a = Math.round(j); q.p.set(0, baseY(a) + CH + (q.key ? 0.16 : 0.30), q.key ? 0 : zAt(j)); q.hide = t < 2.2 || (!q.key && (j > cur - 6)); } };
    ctx.scrub({ label: 'Walk back', walk: true, n, value: n - 1, fmt: (i) => short(C[i].q), on: (i) => { goal = i; put('big', i === n - 1 ? '$' + r.now.save.toFixed(2) : '$' + C[i].save.toFixed(2)); put('bigK', i === n - 1 ? 'kept of every $100' : 'kept of $100, ' + short(C[i].q)); if (ctx.still) cur = i; if (ctx.redraw) ctx.redraw(); } });
    const one = document.querySelector('.hub-card > .hub-one'), sl = document.querySelector('.hub-card > .hub-scrub'); if (one && sl) one.after(sl);
    const picks = () => C.map((c, i) => ({ kick: qn(c.q), title: c.late.toFixed(2) + '% paid late', color: c.save < norm ? OUT : IN, i, p: new THREE.Vector3(0, baseY(i) + CH, zAt(i)), rows: [['Saved of 100 dollars', c.save.toFixed(1)], ['Card debt, share of a year’s pay', c.debt.toFixed(1) + '%']], note: 'Normal saving over 30 years is ' + norm.toFixed(1) + ' of 100.' })).filter((q) => q.i <= cur + 0.2);
    let live = true;
    return {
      scene, camera, target: phone ? new THREE.Vector3(0, 0.25, -2.6) : new THREE.Vector3(0, 0.2, -3.2), tags, picks, passes: [new Grade({ exposure: 1.7, vignette: 0.3 })], frame: phone ? { w: 1.9, h: 2.0 } : { w: 3.6, h: 2.0 },
      onPick: (it) => { sel.value = it ? it.i : -1; },
      update(t, dt) {
        cur += (goal - cur) * (dt ? 1 - Math.exp(-dt * 7) : 1); if (Math.abs(goal - cur) < 0.01) cur = goal;
        const k = cur + '|' + Math.min(t, 3.2); if (k !== key) { key = k; seat(t); }
        const i = Math.round(cur); face.position.set(0, baseY(i) + 0.005 - (1 - H.ease((t - 0.15) / 0.75)) * (0.5 + rise(C[i].late)), zAt(i) + 0.033); face.material.opacity = H.clamp(1 - Math.abs(cur - i) * 3, 0, 1); label(t);
      },
    };
  },
};
boot(hub);
