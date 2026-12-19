/* Hub 03 · Event clock (day-1218-hubs). The coming high-impact US releases (nq/news_week.json, the bot's own news calendar) on a 3D orbital
 * clock: one turn of the dial = today to the file's last day, one tick a day (Mondays long, weekends dim). Each release is a moon on a
 * pillar of light at its day; the bright hand is now, and a stream of light runs along the dial from now to the next release while the
 * countdown in the sheet runs live (real seconds). Look: black glass dial, champagne metal, warm white light. Focal point: the next moon. */
import { boot, json, put, H, THREE } from './hubs.js?v=5';
import { RoomEnvironment } from '../../olympus/three-addons/RoomEnvironment.js';

const R = 7, DAY = 86400e3;
function etParts(ms) {
  const p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', weekday: 'short' })
    .formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; });
  return p;
}
/** the UTC time of an ET wall clock (DST-safe: two corrections) */
function etMs(date, time) {
  const [y, m, d] = String(date).split('-').map(Number), [hh, mm] = String(time || '00:00').split(':').map(Number);
  const want = Date.UTC(y, m - 1, d, hh || 0, mm || 0); let t = want + 5 * 3600e3;
  for (let i = 0; i < 2; i++) { const p = etParts(t); t += want - Date.UTC(+p.year, +p.month - 1, +p.day, (+p.hour) % 24, +p.minute); }
  return t;
}
const iso = (p) => p.year + '-' + String(p.month).padStart(2, '0') + '-' + String(p.day).padStart(2, '0');
const short = (s) => String(s || '').replace(/\s*\([^)]*\)\s*$/, '');
const clock = (time) => { const [h, m] = String(time || '0:0').split(':').map(Number); return ((h + 11) % 12 + 1) + ':' + String(m).padStart(2, '0') + (h < 12 ? ' AM' : ' PM'); };
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const wd = (date) => { const [y, m, d] = date.split('-').map(Number); return WD[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; };

/* day-1219-hubplus: one plain line on what each kind of release is (shown on its detail card) */
const WHY = [
  [/FOMC|Fed|rate decision/i, 'The Fed: rates and how it reads the economy. Statement days and minutes can swing NQ hard.'],
  [/CPI|consumer inflation/i, 'Consumer prices. Hot inflation lifts rate fears, which weighs on tech.'],
  [/PPI|producer/i, 'Producer prices: an early read on inflation in the pipeline.'],
  [/Payroll|jobs report|NFP/i, 'The monthly jobs report: one of the biggest movers of the month.'],
  [/PCE/i, "The Fed's own favourite inflation gauge."],
  [/GDP/i, 'How fast the economy grew last quarter.'],
  [/Retail/i, 'Shoppers: how much consumers spent last month.'],
  [/ISM|PMI/i, 'Business surveys: is activity growing or shrinking.'],
  [/Claims/i, 'Weekly first-time jobless claims.'],
];
const why = (t) => { for (const [re, s] of WHY) if (re.test(t)) return s; return 'A high-impact US release: price often jumps on the minute it comes out.'; };

const hub = {
  id: 'calendar', still: 8, clear: 0x030303,
  bloom: { strength: 0.9, radius: 0.55, threshold: 0.5 },
  orbit: { yaw: -0.25, pitch: 0.62, dist: 25, minPitch: 0.2, maxPitch: 1.4, drift: 0.12 },
  scout: { match: /^FOMC/, prefer: /New this time|Dropped since/i },
  one({ ev }) {                                             // day-1219-hubplus: today in one line
    const now = Date.now(), nx = ev.find((e) => e.ms > now);
    if (!nx) return 'No big US release before the calendar ends: a quiet window.';
    const days = Math.round((etMs(nx.date, '00:00') - etMs(iso(etParts(now)), '00:00')) / DAY), wk = ev.filter((e) => e.ms > now && e.ms - now < 7 * DAY).length;
    return 'Next: ' + short(nx.title) + ', ' + wd(nx.date) + ' ' + H.md(nx.date) + ' at ' + clock(nx.time) + ' ET (' + (days <= 0 ? 'today' : days === 1 ? 'tomorrow' : 'in ' + days + ' days')
      + '); ' + (wk > 1 ? wk + ' big releases in the next 7 days.' : wk === 1 ? 'the only big one in the next 7 days.' : 'nothing big in the next 7 days.');
  },
  async data() {
    const nw = await json('../../nq/news_week.json');
    const now = Date.now(), today = iso(etParts(now));
    const start = etMs(today, '00:00');
    let end = nw.to ? etMs(nw.to, '23:59') : start + 28 * DAY; if (end - start < 7 * DAY) end = start + 28 * DAY;
    const days = Math.max(7, Math.round((end - start) / DAY));
    const ev = (nw.events || []).filter((e) => e && e.date && e.title).map((e) => ({ ...e, ms: etMs(e.date, e.time) }))
      .filter((e) => e.ms >= now - 3600e3 && e.ms <= end).sort((a, b) => a.ms - b.ms);
    return { nw, ev, start, end, days, today };
  },
  text({ ev, today, nw }) {
    put('span', H.md(today) + ' – ' + H.md(nw.to || ''));
    put('count', String(ev.length)); put('countK', 'Releases to ' + H.md(nw.to || ''));
    const nx = ev.find((e) => e.ms > Date.now());
    if (!nx) { put('big', 'None'); put('bigK', 'no release in the window'); put('next', '—'); put('when', '—'); return; }
    put('next', short(nx.title)); put('nextK', 'Next release'); put('when', wd(nx.date) + ' ' + H.md(nx.date) + ' · ' + clock(nx.time));
    put('bigK', 'to ' + short(nx.title));
    const tick = () => {
      const left = Math.max(0, nx.ms - Date.now()), d = Math.floor(left / DAY), h = Math.floor(left / 3600e3) % 24, m = Math.floor(left / 60e3) % 60, s = Math.floor(left / 1e3) % 60;
      put('big', (d ? d + 'd ' : '') + String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0'));
    };
    tick(); setInterval(tick, 1000);
  },
  build(ctx, { ev, start, days }) {
    const { renderer } = ctx;
    const scene = new THREE.Scene();
    const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose();
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 500);
    const ang = (ms) => ((ms - start) / (days * DAY)) * Math.PI * 2;          // 0 = top of the dial, clockwise
    const at = (a, r, y = 0) => new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);
    const GOLD = 0x8be9ad, tags = [];

    /* a dark room with a warm pool of light under the dial */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(240, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.05,0.035,0.02), vec3(0.004,0.004,0.006), smoothstep(-0.2, 0.5, y)); gl_FragColor = vec4(c,1.0); }',
    })));
    const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec2 vU; void main(){ float r = length(vU); float a = exp(-r*r/60.0) * 0.5; gl_FragColor = vec4(vec3(0.16,0.11,0.06) * a, a); }',
    }));
    floor.rotation.x = -Math.PI / 2; floor.position.y = -1.2; scene.add(floor);

    /* the dial: black glass face, engraved circles, a champagne metal bezel */
    const face = new THREE.Mesh(new THREE.CylinderGeometry(R + 0.6, R + 0.75, 0.5, 128), new THREE.MeshStandardMaterial({ color: 0x060606, metalness: 0.7, roughness: 0.18, envMapIntensity: 0.35 }));
    face.position.y = -0.25; scene.add(face);
    const eng = new THREE.Mesh(new THREE.CircleGeometry(R + 0.5, 128), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; varying vec2 vU; void main(){ float r = length(vU);
        float g = smoothstep(0.03, 0.0, abs(fract(r / 0.9) - 0.5) - 0.48) * 0.08 + smoothstep(0.05, 0.0, abs(r - ${(R - 1.9).toFixed(2)})) * 0.16;
        gl_FragColor = vec4(vec3(0.55, 0.95, 0.70) * g * uA, 1.0); }`,
    }));
    eng.rotation.x = -Math.PI / 2; eng.position.y = 0.011; scene.add(eng);
    const metal = new THREE.MeshStandardMaterial({ color: GOLD, metalness: 1, roughness: 0.28 });
    const bezel = new THREE.Mesh(new THREE.TorusGeometry(R + 0.68, 0.11, 16, 160), metal); bezel.rotation.x = Math.PI / 2; scene.add(bezel);
    const hubM = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.62, 0.36, 48), new THREE.MeshStandardMaterial({ color: 0x3c6e4e, metalness: 1, roughness: 0.5, envMapIntensity: 0.5 })); hubM.position.y = 0.18; scene.add(hubM);

    /* one tick a day: Mondays long and bright, weekends dim */
    const ticks = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.9, roughness: 0.3, emissive: 0x102a1a }), days);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);
    for (let i = 0; i < days; i++) {
      const p = etParts(start + i * DAY + 12 * 3600e3), dow = WD.indexOf(p.weekday), mon = dow === 1, we = dow === 0 || dow === 6;
      const a = ang(start + i * DAY), L = mon ? 0.95 : 0.5;
      q.setFromAxisAngle(up, -a); m4.compose(at(a, R - 0.1 - L / 2, 0.06), q, new THREE.Vector3(mon ? 0.09 : 0.05, 0.06, L)); ticks.setMatrixAt(i, m4);
      c.set(we ? 0x304a3a : mon ? 0xd6ffe5 : GOLD); ticks.setColorAt(i, c);
      if (mon && i > 1) tags.push({ el: ctx.tag('<i>' + H.md(iso(p)) + '</i>', '#7AB991'), p: at(a, R + 1.3, 0.1), hide: true });
    }
    ticks.instanceColor.needsUpdate = true; scene.add(ticks);

    /* now: the hand */
    const now0 = Date.now(), aNow = ang(now0);
    const hand = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.05, R - 0.9), new THREE.MeshBasicMaterial({ color: 0xe6fff0 }));
    hand.geometry.translate(0, 0, -(R - 0.9) / 2 - 0.5); hand.position.y = 0.12; hand.rotation.y = -aNow; scene.add(hand);
    const tip = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xd6ffe5, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    tip.position.copy(at(aNow, R - 0.4, 0.14)); tip.scale.setScalar(1.1); scene.add(tip);
    tags.push({ el: ctx.tag('<b>Now</b>', '#D6FFE5'), p: at(aNow, 2.6, 0.2), hide: true });

    /* the seconds ring: one turn a minute, real time */
    const sec = new THREE.Mesh(new THREE.TorusGeometry(1.25, 0.02, 8, 96), new THREE.MeshBasicMaterial({ color: 0x3c6b4d })); sec.rotation.x = Math.PI / 2; sec.position.y = 0.06; scene.add(sec);
    const secDot = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xb0ffcd, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); secDot.scale.setScalar(0.55); scene.add(secDot);

    /* the releases: moons on pillars of light */
    let sel = -1;
    const moons = [], picks = [], nextI = ev.findIndex((e) => e.ms > now0);
    ev.forEach((e, i) => {
      const a = ang(e.ms), base = at(a, R - 1.9, 0), Hh = i === nextI ? 3.4 : 2.5, nx = i === nextI;
      const pil = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, Hh, 8, 1, true), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uA: { value: 0 } },
        vertexShader: 'varying float vY; void main(){ vY = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: 'uniform float uA; varying float vY; void main(){ float a = (0.25 + 0.75 * vY) * uA; gl_FragColor = vec4(vec3(0.60, 1.00, 0.75) * a, a); }',
      }));
      pil.position.copy(base).setY(Hh / 2); scene.add(pil);
      const moon = new THREE.Mesh(new THREE.SphereGeometry(nx ? 0.42 : 0.3, 48, 32), new THREE.MeshStandardMaterial({ color: 0x0c1a12, metalness: 0.4, roughness: 0.35, emissive: nx ? 0xb0ffcd : 0x5ac782, emissiveIntensity: 0 }));
      moon.position.copy(base).setY(Hh); scene.add(moon);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: nx ? 0xa0ffc3 : 0x4ab973, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.position.copy(moon.position); scene.add(halo);
      const orbit = nx ? new THREE.Mesh(new THREE.TorusGeometry(0.85, 0.012, 6, 96), new THREE.MeshBasicMaterial({ color: 0xb0ffcd, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })) : null;
      if (orbit) { orbit.position.copy(moon.position); orbit.rotation.set(1.2, 0.3, 0); scene.add(orbit); }
      const foot = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0x7affab, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      foot.position.copy(base).setY(0.05); scene.add(foot);
      tags.push({ el: ctx.tag('<b>' + H.md(e.date) + '</b> <i>' + short(e.title) + '</i>', nx ? '#B0FFCD' : '#6AC98D', Math.sin(a) > 0.2 ? 'r' : ''), p: moon.position.clone().add(new THREE.Vector3(0, 1.05, 0)), hide: true });
      moons.push({ pil, moon, halo, orbit, foot, next: nx, i });
      const dd = Math.round((etMs(e.date, '00:00') - start) / DAY);
      picks.push({ p: moon.position, kick: nx ? 'Next release' : 'Release', title: short(e.title), color: nx ? '#B0FFCD' : '#6AC98D', i,
        rows: [['Day', wd(e.date) + ' ' + H.md(e.date)], ['Time', clock(e.time) + ' ET'], ['From today', dd <= 0 ? 'today' : dd === 1 ? 'tomorrow' : dd + ' days']],
        note: why(e.title) });
    });

    /* time left: a stream of light along the dial from now to the next release */
    let flow = null;
    if (nextI >= 0) {
      const a0 = aNow, a1 = ang(ev[nextI].ms), n = 96, pts = [];
      for (let k = 0; k <= n; k++) pts.push(at(a0 + (a1 - a0) * k / n, R - 1.9, 0.08));
      flow = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, 0.045, 6, false), new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uT: { value: 0 }, uA: { value: 0 }, uL: { value: (a1 - a0) * (R - 1.9) } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
        fragmentShader: `uniform float uT; uniform float uA; uniform float uL; varying vec2 vUv; void main(){
          float s = vUv.x * uL; float dash = smoothstep(0.55, 0.0, abs(fract(s / 1.4 - uT * 0.35) - 0.5) * 2.0 - 0.15);
          float a = (0.25 + 0.75 * dash) * uA * (0.55 + 0.45 * vUv.x);
          gl_FragColor = vec4(vec3(0.52, 1.00, 0.69) * a, a); }`,
      }));
      scene.add(flow);
    }

    /* day-1219: a radar sweep turns round the dial (8 s a turn, from now), and ripples ring out from the next release on the glass */
    const nxP = nextI >= 0 ? at(ang(ev[nextI].ms), R - 1.9, 0) : null;
    const radar = new THREE.Mesh(new THREE.RingGeometry(0.7, R - 0.35, 128, 1), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      uniforms: { uS: { value: aNow }, uA: { value: 0 }, uT: { value: 0 }, uN: { value: new THREE.Vector2(nxP ? nxP.x : 0, nxP ? -nxP.z : 0) }, uHasN: { value: nxP ? 1 : 0 } },
      vertexShader: 'varying vec2 vU; void main(){ vU = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uS; uniform float uA; uniform float uT; uniform vec2 uN; uniform float uHasN; varying vec2 vU;
        void main(){ float r = length(vU); float a = atan(vU.x, vU.y); float d = mod(uS - a + 12.566371, 6.283185);
          float trail = exp(-d * 2.2) * 0.42 + smoothstep(0.035, 0.0, d) * 0.7;
          float e = smoothstep(0.7, 1.6, r) * smoothstep(${(R - 0.35).toFixed(2)}, ${(R - 1.3).toFixed(2)}, r);
          float rp = 0.0; if (uHasN > 0.5) { float q = length(vU - uN); for (int k = 0; k < 2; k++) { float ph = fract(uT * 0.32 + float(k) * 0.5); rp += exp(-pow((q - ph * 4.5) * 5.0, 2.0)) * (1.0 - ph) * 0.9; } }
          gl_FragColor = vec4(vec3(0.45, 1.0, 0.62) * (trail * e + rp * smoothstep(${(R - 0.35).toFixed(2)}, ${(R - 0.9).toFixed(2)}, r)) * uA, 1.0); }`,
    }));
    radar.rotation.x = -Math.PI / 2; radar.position.y = 0.035; scene.add(radar);

    return {
      scene, camera, target: new THREE.Vector3(0, 0.6, 0), tags, picks,
      onPick: (it) => { sel = it ? it.i : -1; },
      fit: (a) => (a < 0.7 ? 1.55 : a < 1.1 ? 1.15 : 0.95),
      shift: (a) => (a < 0.8 ? 0.16 : 0),
      update(t) {
        eng.material.uniforms.uA.value = H.ease(t / 1.6);
        radar.material.uniforms.uS.value = aNow + Math.max(0, t - 2.0) * (Math.PI * 2 / 8); radar.material.uniforms.uT.value = t; radar.material.uniforms.uA.value = H.smooth(2.0, 3.0, t);
        const sa = (((Date.now() / 1000) % 60) / 60) * Math.PI * 2;
        secDot.position.copy(at(sa, 1.25, 0.08));
        moons.forEach((m) => {
          const q2 = H.smooth(1.0 + m.i * 0.35, 2.2 + m.i * 0.35, t), pulse = m.next ? 0.5 + 0.5 * Math.sin(t * 2.0) : 0.5;
          m.pil.material.uniforms.uA.value = q2 * (m.next ? 0.9 : 0.5);
          m.moon.material.emissiveIntensity = q2 * (m.next ? 0.9 + 0.3 * pulse : 0.55);
          const on = sel === m.i;
          m.halo.material.opacity = q2 * (on ? 0.85 : m.next ? 0.55 + 0.35 * pulse : 0.3); m.halo.scale.setScalar(on ? 3.0 + 0.4 * Math.sin(t * 4) : m.next ? 2.4 + 0.5 * pulse : 1.4);
          if (on) m.pil.material.uniforms.uA.value = q2;
          m.foot.material.opacity = q2 * 0.5;
          if (m.orbit) { m.orbit.material.opacity = q2 * 0.6; m.orbit.rotation.z = t * 0.5; }
        });
        if (flow) { flow.material.uniforms.uT.value = t; flow.material.uniforms.uA.value = H.smooth(1.8, 3.0, t); }
        for (const g of tags) g.hide = t < 2.4;
      },
    };
  },
};
boot(hub);
