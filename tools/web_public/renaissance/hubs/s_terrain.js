/* Hub 01 · Market terrain (day-1218-hubs). The last three NQ sessions (nq/dataroom.json nq5, 5-minute bars) as mountain ridges, newest in
 * front: a crest's height IS the close at that minute of the session (6 PM to 5 PM ET), the slopes fall away from it; the contour lines
 * are a price grid (every 50 points, bold every 250). Key levels (dataroom.json levels) are glass planes cutting through the ridges, the
 * volume profile (dataroom.json vp, 5 days) stands as glowing bars on the right. Look: dusk desert, graphite rock, one warm key light.
 * Focal point: the last close, a beam at the end of the front ridge. Nothing here is typed in. */
import { boot, json, put, H, THREE } from './hubs.js?v=4';

const WX = 150, GAP = 26, SIG = 9, F = 3, RISE = 58;
const SIDE = { buy: '#5EE6D0', sell: '#FF7A8C', mid: '#EAF0F4' };
const KEEP = ['pdh', 'vah', 'poc', 'val', 'pdl'];

function etDay(t) {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(t * 1000));
  const g = (k) => (p.find((x) => x.type === k) || {}).value;
  return g('year') + '-' + g('month') + '-' + g('day');
}

const hub = {
  id: 'terrain', still: 9, clear: 0x020203,
  bloom: { strength: 0.85, radius: 0.5, threshold: 0.42 },
  orbit: { yaw: 0.98, pitch: 0.52, dist: 240, minPitch: 0.12, maxPitch: 1.2, drift: 0.14 },
  scout: { match: /^NQ WEEK/, prefer: /This week NQ|weekday/i },
  one({ d }) {                                              // day-1219-hubplus: today in one line, from the sessions on the page
    const S = d.sessions || [], a = S[S.length - 1], b = S[S.length - 2]; if (!a) return '';
    const rg = a.h - a.l, prev = S.slice(-21, -1), avg = prev.reduce((x, q) => x + (q.h - q.l), 0) / Math.max(1, prev.length);
    const ch = b ? a.c - b.c : a.c - a.o, pct = b ? (100 * ch) / b.c : 0, at = (a.c - a.l) / Math.max(1, rg);
    return H.md(a.d) + ': NQ ' + (ch >= 0 ? '+' : '−') + H.int(Math.abs(ch)) + ' pts (' + (pct >= 0 ? '+' : '−') + Math.abs(pct).toFixed(1) + '%) to ' + H.int(a.c)
      + ', a ' + H.int(rg) + '-pt day, ' + (rg / Math.max(1, avg)).toFixed(1) + 'x its ' + prev.length + '-day normal; closed ' + (at > 0.8 ? 'near the high.' : at < 0.2 ? 'near the low.' : 'mid-range.');
  },
  async data() {
    const d = await json('../../nq/dataroom.json');
    const b = d.nq5; if (!b || !b.t || !b.t.length) throw new Error('nq/dataroom.json has no 5-minute bars');
    const groups = new Map();
    for (let i = 0; i < b.t.length; i++) {
      const k = etDay(b.t[i] + 21600);                       // a session opens 6 PM ET and belongs to the next day
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(i);
    }
    const ses = [...groups.entries()].filter(([, ix]) => ix.length >= 40).slice(-3).reverse().map(([day, ix]) => {
      const t0 = b.t[ix[0]];
      return { day, t: ix.map((i) => b.t[i] - t0), c: ix.map((i) => b.c[i]), h: Math.max(...ix.map((i) => b.h[i])), l: Math.min(...ix.map((i) => b.l[i])) };
    });
    return { d, ses };
  },
  text({ d, ses }) {
    const s0 = ses[0], sx = (d.sessions || []).find((x) => x.d === s0.day) || {};
    put('big', H.pts(d.last));
    put('asof', 'last · ' + String(d.asof_et || '').replace(/^\d{4}-(\d{2})-(\d{2})/, (m, mo, dd) => H.MON[+mo - 1] + ' ' + (+dd)));
    put('sess', ses.map((s) => H.md(s.day)).join(' · '));
    put('range', H.pts((sx.h ?? s0.h) - (sx.l ?? s0.l)) + ' pts');
    put('rangeK', H.md(s0.day) + ' range');
    const lv = Object.fromEntries((d.levels || []).map((x) => [x.k, x.px]));
    put('poc', H.pts(lv.poc)); put('va', lv.val && lv.vah ? H.int(lv.val) + '–' + H.int(lv.vah) : '—');
  },
  build(ctx, { d, ses }) {
    const { renderer } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, 1, 1, 3000);
    const vp = d.vp || { lo: 0, step: 0, vol: [] };
    let pmin = Math.min(...ses.map((s) => s.l)), pmax = Math.max(...ses.map((s) => s.h));
    if (vp.vol.length) { pmin = Math.min(pmin, vp.lo); pmax = Math.max(pmax, vp.lo + vp.step * vp.vol.length); }
    const K = RISE / Math.max(1, pmax - pmin), yOf = (p) => F + (p - pmin) * K;
    const zOf = (s) => -s * GAP + GAP;                       // newest at z = +GAP (front), oldest at -GAP
    const SPAN = 23 * 3600;
    const closeAt = (s, f) => {                              // the close at a fraction of the session (bars are 5 minutes apart)
      const tt = f * SPAN, t = s.t; let j = 0;
      while (j < t.length - 2 && t[j + 1] < tt) j++;
      if (tt <= t[0]) return s.c[0]; if (tt >= t[t.length - 1]) return s.c[s.c.length - 1];
      const k = (tt - t[j]) / Math.max(1, t[j + 1] - t[j]); return s.c[j] + (s.c[j + 1] - s.c[j]) * H.clamp(k, 0, 1);
    };

    /* sky: dark at the top, a low warm band at the horizon */
    const sky = new THREE.Mesh(new THREE.SphereGeometry(1400, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `varying vec3 vD; void main(){ float y = vD.y; vec3 top = vec3(0.004,0.006,0.012); vec3 hor = vec3(0.16,0.075,0.03);
        vec3 c = mix(hor, top, pow(clamp(y*2.2+0.08,0.0,1.0), 0.55)); c *= smoothstep(-0.25, 0.02, y); gl_FragColor = vec4(c,1.0); }`,
    }));
    scene.add(sky);

    /* the terrain: a height field, ridge crests = the closes */
    const NX = ctx.lite ? 180 : 260, NZ = ctx.lite ? 90 : 140, Z0 = GAP + 22, Z1 = -GAP - 26;
    const geo = new THREE.PlaneGeometry(WX, Z0 - Z1, NX - 1, NZ - 1); geo.rotateX(-Math.PI / 2); geo.translate(0, 0, (Z0 + Z1) / 2);
    const pos = geo.attributes.position, crest = ses.map((s) => { const a = new Float32Array(NX); for (let i = 0; i < NX; i++) a[i] = yOf(closeAt(s, i / (NX - 1))); return a; });
    for (let v = 0; v < pos.count; v++) {
      const ix = v % NX, z = pos.getZ(v);
      let y = 0;
      for (let s = 0; s < ses.length; s++) { const dz = z - zOf(s), g = Math.exp(-(dz * dz) / (2 * SIG * SIG)); y = Math.max(y, crest[s][ix] * g); }
      const ex = Math.min(1, (WX / 2 - Math.abs(pos.getX(v))) / 6);   // the field rounds off at its ends
      pos.setY(v, y * (0.35 + 0.65 * H.clamp(ex, 0, 1)));
    }
    geo.computeVertexNormals();
    const tMat = new THREE.ShaderMaterial({
      extensions: { derivatives: true },
      uniforms: { uKey: { value: new THREE.Vector3(-0.55, 0.42, -0.72).normalize() }, uPmin: { value: pmin }, uK: { value: K }, uF: { value: F }, uRise: { value: 0 },
        uTr: { value: new THREE.Vector3() }, uTrA: { value: 0 } },          // day-1219: the tracer's light on the ground + the same clock time on all 3 days
      vertexShader: `uniform float uRise; varying vec3 vW; varying vec3 vN; varying float vY;
        void main(){ vec3 p = position; vY = p.y; p.y *= uRise; vec4 w = modelMatrix * vec4(p,1.0); vW = w.xyz; vN = normalize(mat3(modelMatrix) * normal);
          gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform vec3 uKey; uniform float uPmin; uniform float uK; uniform float uF; uniform float uRise; uniform vec3 uTr; uniform float uTrA; varying vec3 vW; varying vec3 vN; varying float vY;
        float grid(float v){ float f = abs(fract(v - 0.5) - 0.5) / max(fwidth(v), 1e-4); return 1.0 - min(f, 1.0); }
        void main(){
          vec3 n = normalize(vN); vec3 V = normalize(cameraPosition - vW);
          float h = clamp(vY / ${RISE.toFixed(1)}, 0.0, 1.0);
          float dif = max(dot(n, uKey), 0.0); float hemi = 0.5 + 0.5 * n.y;
          vec3 rock = mix(vec3(0.030,0.032,0.038), vec3(0.085,0.072,0.064), h);
          vec3 col = rock * (0.55 + 0.6 * hemi) + vec3(1.0,0.56,0.26) * dif * (0.07 + 0.32 * h);
          float rim = pow(1.0 - max(dot(n, V), 0.0), 4.0); col += vec3(1.0,0.62,0.32) * rim * 0.10 * (0.3 + h);
          float pr = uPmin + (vY - uF) / uK; float on = smoothstep(0.6, 3.0, vY) * uRise;
          col += vec3(1.0,0.66,0.36) * (grid(pr / 50.0) * 0.045 + grid(pr / 250.0) * 0.26) * on;
          vec2 dq = vW.xz - uTr.xz; float pool = exp(-dot(dq, dq) / 90.0); float slice = exp(-pow((vW.x - uTr.x) * 0.9, 2.0)) * smoothstep(0.5, 4.0, vY);
          col += vec3(1.0, 0.6, 0.28) * (pool * 1.1 + slice * 0.38) * uTrA * (0.35 + 0.65 * h);
          float d = length(cameraPosition - vW); float fg = 1.0 - exp(-pow(d * 0.0023, 2.0));
          col = mix(col, vec3(0.07,0.035,0.016), fg * 0.85);
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    const terrain = new THREE.Mesh(geo, tMat); scene.add(terrain);

    /* the crests: the real close path of each session, lit */
    const crests = ses.map((s, si) => {
      const n = s.t.length, a = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { a[3 * i] = -WX / 2 + (s.t[i] / SPAN) * WX; a[3 * i + 1] = yOf(s.c[i]) + 0.25; a[3 * i + 2] = zOf(si); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(a, 3));
      const m = new THREE.LineBasicMaterial({ color: si === 0 ? 0xdcf1ff : si === 1 ? 0xffa45c : 0xc0743a, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
      const l = new THREE.Line(g, m); scene.add(l); return { l, m, a, n, si };
    });

    /* key levels: glass planes with a bright edge */
    const lv = (d.levels || []).filter((x) => KEEP.includes(x.k)), planes = [], tags = [];
    const zf = Z0 - 4, zb = Z1 + 4, xr = WX / 2 + 4;
    for (const L of lv) {
      const y = yOf(L.px), col = new THREE.Color(SIDE[L.side] || SIDE.mid);
      const pm = new THREE.Mesh(new THREE.PlaneGeometry(WX + 8, zf - zb), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
      pm.rotation.x = -Math.PI / 2; pm.position.set(0, y, (zf + zb) / 2); scene.add(pm);
      const eg = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-xr, y, zf), new THREE.Vector3(xr, y, zf), new THREE.Vector3(xr, y, zb)]);
      const em = new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
      scene.add(new THREE.Line(eg, em));
      const el = ctx.tag('<b>' + L.k.toUpperCase() + '</b> <i>' + H.pts(L.px) + '</i>', SIDE[L.side] || SIDE.mid);
      const g = { el, p: new THREE.Vector3(-WX * 0.18, y, zf), hide: true }; tags.push(g);
      planes.push({ pm, em, g });
    }

    /* volume profile: 5 days of volume at each 5-point price, as glowing bars on the right */
    let vpm = null; const vmax = Math.max(1, ...vp.vol), nb = vp.vol.length;
    if (nb) {
      vpm = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.88 }), nb);
      const c = new THREE.Color(), lo = new THREE.Color(0x0b141c), hi = new THREE.Color(0x2e86b8), top = new THREE.Color(0x9ad7ff);
      let poc = 0; for (let i = 1; i < nb; i++) if (vp.vol[i] > vp.vol[poc]) poc = i;
      for (let i = 0; i < nb; i++) { const k = vp.vol[i] / vmax; c.copy(lo).lerp(hi, Math.pow(k, 0.8)); if (i === poc) c.copy(top); vpm.setColorAt(i, c); }
      vpm.instanceColor.needsUpdate = true; scene.add(vpm);
      vpm.userData = { poc };
    }
    const VX = -WX / 2 - 9, VZ = Z1 + 2, VL = 40, m4 = new THREE.Matrix4(), qd = new THREE.Quaternion(), sc = new THREE.Vector3(), ps = new THREE.Vector3();
    const vpGrow = (k) => {
      if (!vpm) return;
      for (let i = 0; i < nb; i++) {
        const L = Math.max(0.05, (vp.vol[i] / vmax) * VL * k), y = yOf(vp.lo + (i + 0.5) * vp.step);
        sc.set(5, Math.max(0.12, vp.step * K * 0.72), L); ps.set(VX, y, VZ + L / 2); m4.compose(ps, qd, sc); vpm.setMatrixAt(i, m4);
      }
      vpm.instanceMatrix.needsUpdate = true;
    };
    vpGrow(0);
    if (vpm) { const p = vpm.userData.poc; tags.push({ el: ctx.tag('<b>Volume</b> <i>5 days</i>', '#6AB8FF', 'r'), p: new THREE.Vector3(VX, yOf(vp.lo + (p + 0.5) * vp.step), VZ + (vp.vol[p] / vmax) * VL + 1.5), hide: true }); }

    /* the focal point: the last close, a beam of light at the end of the front ridge */
    const s0 = crests[0], lx = s0.a[3 * (s0.n - 1)], ly = s0.a[3 * (s0.n - 1) + 1], lz = s0.a[3 * (s0.n - 1) + 2];
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 90, 10, 1, true), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying float vY; void main(){ vY = position.y / 90.0 + 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uA; varying float vY; void main(){ float a = pow(1.0 - vY, 2.2) * uA; gl_FragColor = vec4(vec3(0.66, 0.86, 1.00) * a, a); }',
    }));
    beam.position.set(lx, ly + 45, lz); scene.add(beam);
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xa8dcff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0 }));
    halo.position.set(lx, ly, lz); scene.add(halo);
    tags.push({ el: ctx.tag('<b>Last</b> <i>' + H.pts(d.last) + ' · ' + H.md(ses[0].day) + '</i>', '#BCE4FF'), p: new THREE.Vector3(lx, ly + 6, lz), hide: true });

    /* a tracer replays the newest session along its crest */
    const TR = 28, tra = new Float32Array(TR * 3), trc = new Float32Array(TR * 3), tg = new THREE.BufferGeometry();
    tg.setAttribute('position', new THREE.BufferAttribute(tra, 3)); tg.setAttribute('color', new THREE.BufferAttribute(trc, 3));
    const tm = new THREE.PointsMaterial({ size: 3.2, map: ctx.glowTexture(64), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true });
    const tracer = new THREE.Points(tg, tm); scene.add(tracer);

    /* session names on the ridges */
    ses.forEach((s, si) => { if (si) tags.push({ el: ctx.tag('<i>' + H.md(s.day) + '</i>', '#C98A55', 'r'), p: new THREE.Vector3(WX / 2 - 3, yOf(s.c[s.c.length - 1]) + 4, zOf(si)), hide: true }); });

    /* day-1219-hubplus: tap a ridge (every half hour of each session) or a level for its card; the slider replays the newest session */
    const etHM = (sec) => { const m = Math.round(sec / 60) + 18 * 60; const h = Math.floor(m / 60) % 24, mm = m % 60; return (h % 12 || 12) + ':' + String(mm).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
    const picks = [];
    crests.forEach((c) => {
      const s = ses[c.si], o = s.c[0];
      for (let i = 0; i < c.n; i += 6) {
        const ch = s.c[i] - o;
        picks.push({ p: new THREE.Vector3(c.a[3 * i], c.a[3 * i + 1], c.a[3 * i + 2]), kick: 'Session ' + H.md(s.day), title: etHM(s.t[i]) + ' ET', color: c.si === 0 ? '#DCF1FF' : '#FFA45C',
          rows: [['Price', H.pts(s.c[i])], ['From the open', (ch >= 0 ? '+' : '−') + H.pts(Math.abs(ch)) + ' pts'], ['Session range', H.pts(s.h - s.l) + ' pts']] });
      }
    });
    planes.forEach((pl, i) => { const L = lv[i]; picks.push({ p: pl.g.p, kick: 'Key level', title: L.label || L.k.toUpperCase(), color: SIDE[L.side] || SIDE.mid,
      rows: [['Price', H.pts(L.px)], ['From last', ((L.px - d.last) >= 0 ? '+' : '−') + H.pts(Math.abs(L.px - d.last)) + ' pts']],
      note: L.side === 'buy' ? 'Above price: buy stops rest here.' : L.side === 'sell' ? 'Below price: sell stops rest here.' : '' }); });
    let held = -1;
    const scr = (ctx.scrub || (() => null))({ label: 'Replay ' + H.md(ses[0].day), n: s0.n, value: s0.n - 1,
      fmt: (i) => etHM(ses[0].t[i]) + ' · ' + H.int(ses[0].c[i]),
      on: (i, h) => { held = h ? i : -1; if (ctx.redraw) ctx.redraw(); } });
    void scr;

    const target = new THREE.Vector3(-4, RISE * 0.3, 0);
    return {
      scene, camera, target, tags, picks,
      fit: (a) => (a < 0.7 ? 1.0 : a < 1.1 ? 0.95 : 0.8),
      shift: (a) => (a < 0.8 ? 0.13 : 0),
      update(t) {
        const r = H.ease(t / 2.6); tMat.uniforms.uRise.value = 0.03 + 0.97 * r;
        crests.forEach((c) => { c.m.opacity = H.smooth(1.6 + c.si * 0.25, 2.8 + c.si * 0.25, t) * (c.si === 0 ? 1 : 0.6); });
        planes.forEach((p, i) => { const k = H.smooth(2.0 + i * 0.18, 3.0 + i * 0.18, t); p.pm.material.opacity = 0.055 * k; p.em.opacity = 0.85 * k; p.g.hide = k < 0.5; });
        const vk = H.ease((t - 2.2) / 1.6); if (vk < 1.001 && vk > 0) vpGrow(vk); else if (t > 4 && !vpm?.userData.done && vpm) { vpGrow(1); vpm.userData.done = true; }
        for (const g of tags) if (!planes.some((p) => p.g === g) && t > 3.2) g.hide = false;
        const pulse = 0.5 + 0.5 * Math.sin(t * 2.2);
        beam.material.uniforms.uA.value = H.smooth(2.6, 3.6, t) * (0.32 + 0.14 * pulse);
        halo.material.opacity = H.smooth(2.6, 3.6, t) * (0.75 + 0.25 * pulse); const hs = 9 + 2.5 * pulse; halo.scale.set(hs, hs, 1);
        // the tracer: 10 s along the newest crest, then again (it starts where the session starts)
        const T = 10, n = s0.n, k = held >= 0 ? Math.max(0.0001, held / (n - 1)) : ((t - 3.6) % T + T) % T / T, on = held >= 0 || t > 3.6 ? 1 : 0;
        if (held < 0 && scr && on) scr.value(k * (n - 1));
        for (let j = 0; j < TR; j++) {
          const f = Math.max(0, k - j * 0.0025), x = f * (n - 1), i0 = Math.floor(x), i1 = Math.min(n - 1, i0 + 1), u = x - i0;
          for (let q = 0; q < 3; q++) tra[3 * j + q] = s0.a[3 * i0 + q] + (s0.a[3 * i1 + q] - s0.a[3 * i0 + q]) * u;
          tra[3 * j + 1] += 0.4; const a = on * Math.pow(1 - j / TR, 1.6) * (held >= 0 ? 1 : H.smooth(0, 0.04, k) * (1 - H.smooth(0.96, 1, k)));
          trc[3 * j] = a; trc[3 * j + 1] = a * 0.86; trc[3 * j + 2] = a * 0.66;
        }
        tg.attributes.position.needsUpdate = true; tg.attributes.color.needsUpdate = true;
        tMat.uniforms.uTr.value.set(tra[0], tra[1], tra[2]); tMat.uniforms.uTrA.value = on * (held >= 0 ? 1 : H.smooth(0, 0.04, k) * (1 - H.smooth(0.96, 1, k)));
      },
    };
  },
};
boot(hub);
