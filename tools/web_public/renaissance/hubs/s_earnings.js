/* Hub 09 · Earnings radar (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").
 * The 8 NQ heavyweights (NVDA MSFT AAPL AMZN AVGO META GOOGL TSLA) on a radar dish: the dish is the coming 13 weeks (today at 12 o'clock,
 * clockwise), each company a glowing body at its next EXPECTED print (the same quarter a year earlier + 52 weeks: expected, never
 * confirmed), its size = how far NQ futures moved on average the session after its prints (nq/hubs/earnings.json, built nightly by
 * tools/hubs/earnings_build.py from SEC 8-K item 2.02 release times + NQ 1h bars). A sweep arm circles; each body pings as it passes.
 * The soonest print stands in a light column. Tap a body (or its chip) for its history: a ring of bars around it, one per print
 * (green NQ up, red down, height = points). NQ points and % only, never a company $ figure; never an account file. */
import { boot, json, put, H, THREE } from './hubs.js?v=6';

const R = 8.2, DAYS = 91, TAU = Math.PI * 2;
/* angle a (0 = today, nearest the camera; clockwise seen from above) at radius r -> world x, z */
const PX = (a, r) => -Math.sin(a) * r, PZ = (a, r) => Math.cos(a) * r;
const COLS = ['#FF5A5F', '#FF8A5B', '#5EBFFF', '#FF6F91', '#FFA3A6', '#FFD3B5', '#F2545B', '#FFB199'];
const ST = { sel: -1, api: null, cos: [], tick: 0 };
const DOC = document;

function etToday() {
  const p = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
  return p.slice(0, 10);
}
const dayN = (iso) => Date.UTC(+iso.slice(0, 4), +iso.slice(5, 7) - 1, +iso.slice(8, 10)) / 864e5;
/* 16:00 ET on that date, in ms (EST or EDT from the browser's own zone data) */
function at4pm(iso) {
  const y = +iso.slice(0, 4), m = +iso.slice(5, 7) - 1, d = +iso.slice(8, 10);
  const h = +new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour: 'numeric', hourCycle: 'h23' }).format(new Date(Date.UTC(y, m, d, 21)));
  return Date.UTC(y, m, d, 21 - (h - 16));
}
const sgn = (x, d = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + H.pts(Math.abs(x), d);

function countdown() {
  const c = ST.next; if (!c) return;
  const ms = at4pm(c.next) - Date.now();
  if (ms <= 0) { put('big', 'Due'); return; }
  const s = Math.floor(ms / 1000), d = Math.floor(s / 86400), hh = Math.floor(s / 3600) % 24, mm = Math.floor(s / 60) % 60, ss = s % 60;
  const p2 = (x) => String(x).padStart(2, '0');
  put('big', d + 'd ' + p2(hh) + ':' + p2(mm) + ':' + p2(ss));
}

function bars(c) {             /* the history as a small bar strip: one bar per print, up green / down red, height = |points| */
  const h = c.hist.slice(-12), mx = Math.max(1, ...h.map((x) => Math.abs(x.mv))), w = 100 / Math.max(1, h.length);
  return '<svg class="er-bars" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><line x1="0" y1="20" x2="100" y2="20" />' +
    h.map((x, i) => { const v = Math.abs(x.mv) / mx * 19; return '<rect class="' + (x.mv >= 0 ? 'up' : 'dn') + '" x="' + (i * w + w * 0.18).toFixed(2) + '" y="' + (x.mv >= 0 ? 20 - v : 20).toFixed(2) +
      '" width="' + (w * 0.64).toFixed(2) + '" height="' + Math.max(0.6, v).toFixed(2) + '" />'; }).join('') + '</svg>';
}

function select(i) {
  ST.sel = ST.sel === i ? -1 : i;
  DOC.querySelectorAll('.er-chip').forEach((b, k) => b.setAttribute('aria-pressed', String(k === ST.sel)));
  const box = DOC.getElementById('erSel');
  if (box) {
    if (ST.sel < 0) { box.hidden = true; box.innerHTML = ''; }
    else {
      const c = ST.cos[ST.sel], L = c.hist[c.hist.length - 1];
      box.hidden = false;
      box.innerHTML = '<p class="er-sel-h"><b>' + c.tick + '</b> ' + c.name + ' · ' + c.prints + ' prints · NQ up after ' + c.up + '</p>' + bars(c) +
        '<p class="er-sel-l">Avg next-day NQ move <b>±' + H.pts(c.abs_pct, 2) + '%</b> (' + H.int(c.abs_pts) + ' pts) · last ' + H.md(L.d) + ' ' + sgn(L.mv) + ' pts · next ' +
        (c.next ? H.md(c.next) + ' (expected)' : '—') + '</p>';
    }
  }
  if (ST.api) ST.api(ST.sel);
}

const hub = {
  id: 'earnings', still: 9, clear: 0x050102,
  bloom: { strength: 1.0, radius: 0.55, threshold: 0.32 },
  orbit: { yaw: 0, pitch: 1.0, dist: 21, minPitch: 0.25, maxPitch: 1.45, drift: 0.1 },
  scout: { kind: 'business', match: /10-[QK]/, prefer: /Earnings per share/i },
  one({ e, cos }) {                                         // day-1219-hubfix: today in one line, from the prints on the page
    const s = e.summary || {}, up = cos.filter((c) => c.next).sort((a, b) => a.next.localeCompare(b.next));
    const nx = up[0], same = nx ? up.filter((c) => c.next === nx.next).map((c) => c.tick) : [];
    const b = s.base && s.base.abs_pct, x = b ? s.abs_pct / b : 0;
    return (nx ? 'Next print ' + same.join(', ') + ' around ' + H.md(nx.next) + (nx.ahead != null ? ' (in ' + nx.ahead + ' d, expected)' : ' (expected)') + '. ' : '')
      + 'NQ has moved ±' + H.pts(s.abs_pct, 2) + '% the day after a print' + (b ? ', ' + x.toFixed(1) + 'x a normal night (±' + H.pts(b, 2) + '%).' : '.');
  },
  async data() {
    const e = await json('../../nq/hubs/earnings.json');
    const cos = (e.cos || []).filter((c) => c && c.hist && c.hist.length && isFinite(c.abs_pct));
    if (cos.length < 4) throw new Error('nq/hubs/earnings.json has too few companies');
    const today = etToday();
    for (const c of cos) c.ahead = c.next ? Math.max(0, dayN(c.next) - dayN(today)) : null;
    return { e, cos, today };
  },
  text({ e, cos }) {
    ST.cos = cos;
    const s = e.summary || {}, up = cos.filter((c) => c.next).sort((a, b) => a.next.localeCompare(b.next));
    ST.next = up[0] || null;
    const same = up.filter((c) => ST.next && c.next === ST.next.next).map((c) => c.tick);
    put('span', s.prints + ' prints');
    put('bigK', ST.next ? same.join(' · ') + ' · ' + H.md(ST.next.next) + ' (expected)' : 'next print');
    countdown(); ST.tick = setInterval(countdown, 1000);
    const x = s.x_base ? H.pts(s.x_base, 1) + '×' : '';
    put('cap', 'The dish is the next 13 weeks, today at the front, the arm sweeping clockwise. Each light is a company at its next expected print; bigger = NQ moved more the day after its prints'
      + (x ? ' (' + x + ' a normal night)' : '') + '. Tap one for its history.');
    put('pn', '±' + H.pts(s.abs_pct, 2) + '%'); put('pnK', 'NQ after a print');
    put('on', '±' + H.pts(s.base && s.base.abs_pct, 2) + '%'); put('onK', 'NQ other nights');
    const L = s.last; put('last', L ? L.tick + ' ' + sgn(L.mv) : '—'); put('lastK', L ? 'Last print · ' + H.md(L.d) + ' · pts' : 'Last print');
    const row = DOC.getElementById('erChips');
    if (row) {
      row.innerHTML = cos.map((c, i) => '<button type="button" class="er-chip" aria-pressed="false" style="--c:' + COLS[i % 8] + '"><b>' + c.tick + '</b></button>').join('');
      row.querySelectorAll('.er-chip').forEach((b, i) => b.addEventListener('click', () => select(i)));
    }
  },
  build(ctx, { cos }) {
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 400);
    const glow = ctx.glowTexture();

    /* sky: deep red-black, a faint warm horizon */
    scene.add(new THREE.Mesh(new THREE.SphereGeometry(180, 32, 16), new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'varying vec3 vD; void main(){ float y = vD.y; vec3 c = mix(vec3(0.06,0.012,0.012), vec3(0.004,0.002,0.004), smoothstep(-0.1,0.55,y)); gl_FragColor = vec4(c,1.0); }',
    })));

    /* the dish: range rings, one spoke a week, the sweep arm and its fading trail (all in one shader) */
    const U = { uT: { value: 0 }, uA: { value: 0 }, uSw: { value: 0 }, uR: { value: R } };
    const dish = new THREE.Mesh(new THREE.CircleGeometry(R + 0.6, 128), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: `uniform float uA; uniform float uSw; uniform float uR; uniform float uT; varying vec2 vP;
        const float TAU = 6.2831853;
        void main(){
          float r = length(vP); float th = atan(-vP.x, -vP.y); if (th < 0.0) th += TAU;
          float ring = smoothstep(0.035, 0.0, abs(fract(r / (uR / 4.0) + 0.5) - 0.5) * (uR / 4.0));
          float wk = th / (TAU / 13.0); float spoke = smoothstep(0.045, 0.0, abs(fract(wk + 0.5) - 0.5) * (TAU / 13.0) * r) * smoothstep(0.6, 1.4, r);
          float rim = smoothstep(0.06, 0.0, abs(r - uR)) * 1.4;
          float d = mod(uSw - th, TAU);
          float trail = exp(-d * 2.6) * 0.55; float arm = smoothstep(0.035, 0.0, d * max(r, 0.3)) * 1.6;
          float inside = step(r, uR);
          float grain = fract(sin(dot(floor(vP * 18.0), vec2(12.9898, 78.233))) * 43758.5453);
          vec3 base = vec3(0.16, 0.025, 0.03) * (0.6 + 0.4 * grain) * (1.0 - r / uR) * 0.6;
          vec3 c = base + vec3(1.0, 0.35, 0.36) * (ring * 0.22 + spoke * 0.12) + vec3(1.0, 0.45, 0.42) * rim * 0.5;
          c += vec3(1.0, 0.25, 0.28) * trail * inside + vec3(1.0, 0.85, 0.8) * arm * inside;
          c += vec3(1.0, 0.4, 0.4) * exp(-r * 1.6) * 0.35;
          gl_FragColor = vec4(c * uA * inside + vec3(1.0, 0.45, 0.42) * rim * 0.3 * uA, 1.0);
        }`,
    }));
    dish.rotation.x = -Math.PI / 2; scene.add(dish);

    /* a slow outer bezel of ticks: one per day of the 13 weeks */
    {
      const p = [];
      for (let i = 0; i < DAYS; i++) { const a = i / DAYS * TAU, l = i % 7 === 0 ? 0.55 : 0.22; p.push(PX(a, R + 0.15), 0, PZ(a, R + 0.15), PX(a, R + 0.15 + l), 0, PZ(a, R + 0.15 + l)); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
      const m = new THREE.LineBasicMaterial({ color: 0xff7a74, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
      scene.add(new THREE.LineSegments(g, m)); U.bezel = m;
    }

    /* the companies */
    const mx = Math.max(...cos.map((c) => c.abs_pct)), mn = Math.min(...cos.map((c) => c.abs_pct));
    const order = cos.map((c, i) => i).sort((a, b) => (cos[a].ahead ?? 999) - (cos[b].ahead ?? 999));
    const lanes = [3.0, 4.6, 6.2, 7.4, 3.8, 5.4, 6.8];
    const bodies = [], hits = [], tags = [];
    const sphere = new THREE.SphereGeometry(1, 28, 18), barG = new THREE.BoxGeometry(1, 1, 1); barG.translate(0, 0.5, 0);
    const upM = new THREE.MeshBasicMaterial({ color: 0x5cf2a0, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const dnM = new THREE.MeshBasicMaterial({ color: 0xff4d5a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    const ptsMax = Math.max(1, ...cos.flatMap((c) => c.hist.map((h) => Math.abs(h.mv))));
    let lastA = -9, lane = 0;
    order.forEach((ci) => {
      const c = cos[ci], col = new THREE.Color(COLS[ci % 8]);
      const a = (Math.min(DAYS - 3, c.ahead ?? DAYS - 3) / DAYS) * TAU;
      lane = Math.abs(a - lastA) < 0.36 ? lane + 1 : 0; lastA = a;
      const r = lanes[lane % lanes.length];
      const k = (c.abs_pct - mn) / Math.max(1e-6, mx - mn), size = 0.13 + 0.2 * k, y = 0.8 + size * 2;
      const x = PX(a, r), z = PZ(a, r);
      const g = new THREE.Group(); g.position.set(x, 0, z); scene.add(g);
      const core = new THREE.Mesh(sphere, new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(0.9), transparent: true, opacity: 0 }));
      core.scale.setScalar(size); core.position.y = y; g.add(core);
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      halo.scale.setScalar(size * 6); halo.position.y = y; g.add(halo);
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, y, 6, 1, true), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
      stem.position.y = y / 2; g.add(stem);
      const foot = new THREE.Mesh(new THREE.RingGeometry(0.34, 0.4, 40), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      foot.rotation.x = -Math.PI / 2; foot.position.y = 0.02; g.add(foot);
      const ping = new THREE.Mesh(new THREE.RingGeometry(0.9, 1.0, 48), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
      ping.rotation.x = -Math.PI / 2; ping.position.y = 0.03; g.add(ping);
      const hit = new THREE.Mesh(new THREE.SphereGeometry(0.85, 8, 6), new THREE.MeshBasicMaterial({ visible: false }));
      hit.position.y = y; hit.userData.ci = ci; g.add(hit); hits.push(hit);
      /* its history: a ring of bars around the foot, one per print (oldest at 12 o'clock, clockwise) */
      const hist = new THREE.Group(); hist.visible = false; g.add(hist);
      const hs = c.hist.slice(-12);
      hs.forEach((h, j) => {
        const b = new THREE.Mesh(barG, h.mv >= 0 ? upM : dnM), aa = j / hs.length * TAU, rr = 1.25;
        b.position.set(PX(aa, rr), 0, PZ(aa, rr)); b.rotation.y = aa;
        b.scale.set(0.16, 0.08 + Math.abs(h.mv) / ptsMax * 3.2, 0.16); hist.add(b);
      });
      const tg = { el: ctx.tag('<b>' + c.tick + '</b> <i>±' + H.pts(c.abs_pct, 1) + '% · ' + (c.next ? H.md(c.next) : '—') + '</i>', COLS[ci % 8], x < -0.5 ? 'r' : ''),
        p: new THREE.Vector3(x, y + size + 0.35, z), hide: true };
      tags.push(tg);
      bodies.push({ ci, a, g, core, halo, stem, foot, ping, hist, size, y, last: 0, tg });
    });

    /* the soonest print: a column of light */
    const nb = bodies[0];
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 14, 24, 1, true), new THREE.ShaderMaterial({
      uniforms: { uT: U.uT, uA: U.uA, uC: { value: new THREE.Color(COLS[nb.ci % 8]) } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: 'varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
      fragmentShader: 'uniform float uT; uniform float uA; uniform vec3 uC; varying vec2 vU; void main(){ float f = pow(1.0 - vU.y, 2.2); float s = 0.6 + 0.4 * sin(vU.y * 40.0 - uT * 4.0); gl_FragColor = vec4(uC * f * s * 0.45 * uA, 1.0); }',
    }));
    col.position.set(nb.g.position.x, 7, nb.g.position.z); scene.add(col);

    /* today, at 12 o'clock on the rim; the months around the dish */
    const todayB = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xffffff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    todayB.position.set(0, 0.1, R); todayB.scale.setScalar(1.3); scene.add(todayB);
    tags.push({ el: ctx.tag('<b>Today</b>', '#ffffff', ''), p: new THREE.Vector3(0, 0.3, R + 0.7), hide: true });
    {
      const now = new Date(etToday() + 'T12:00:00Z');
      for (let k = 1; k <= 3; k++) {
        const m1 = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + k, 1)), dd = (m1 - now) / 864e5;
        if (dd >= DAYS - 2) break;
        const a = dd / DAYS * TAU;
        tags.push({ el: ctx.tag('<i>' + H.MON[m1.getUTCMonth()] + '</i>', '#ff9b96', ''), p: new THREE.Vector3(PX(a, R + 1.0), 0, PZ(a, R + 1.0)), hide: true, month: true });
      }
    }

    /* embers rising off the dish */
    const N = ctx.lite ? 120 : 260, rnd = H.rng(909), ep = new Float32Array(N * 3), es = new Float32Array(N);
    for (let i = 0; i < N; i++) { const a = rnd() * TAU, r = Math.sqrt(rnd()) * R; ep[i * 3] = PX(a, r); ep[i * 3 + 1] = rnd() * 6; ep[i * 3 + 2] = PZ(a, r); es[i] = 0.2 + rnd() * 0.6; }
    const eg = new THREE.BufferGeometry(); eg.setAttribute('position', new THREE.BufferAttribute(ep, 3));
    const em = new THREE.PointsMaterial({ size: 0.09, map: glow, color: 0xff8a7a, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
    scene.add(new THREE.Points(eg, em));

    /* tap a body: its history ring; the sheet's chips do the same */
    const ray = new THREE.Raycaster(), v2 = new THREE.Vector2();
    const cv = DOC.getElementById('hubGl'); let downAt = null;
    cv.addEventListener('pointerdown', (e) => { downAt = { x: e.clientX, y: e.clientY }; });
    cv.addEventListener('pointerup', (e) => {
      if (!downAt || Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y) > 8) return;
      const r = cv.getBoundingClientRect(); v2.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(v2, camera);
      const h = ray.intersectObjects(hits, false)[0];
      if (h) select(h.object.userData.ci);
    });
    let selT = 0;
    ST.api = () => { selT = 0; };
    const TT = (x) => (x - Math.floor(x / TAU) * TAU);

    return {
      scene, camera, target: new THREE.Vector3(0, 0.6, 0), tags,
      fit: (a) => (a < 0.6 ? 2.35 : a < 0.8 ? 1.75 : a < 1.2 ? 1.2 : 1.05),
      shift: (a) => (a < 0.8 ? 0.22 : 0),
      update(t, dt) {
        const A = H.ease(t / 1.4); U.uT.value = t; U.uA.value = A;
        U.uSw.value = TT(t * 0.7);
        U.bezel.opacity = 0.55 * A; em.opacity = 0.7 * H.smooth(1, 3, t); todayB.material.opacity = A * (0.7 + 0.3 * Math.sin(t * 3));
        const p = eg.attributes.position.array;
        if (dt) { for (let i = 0; i < N; i++) { p[i * 3 + 1] += es[i] * dt * 0.6; if (p[i * 3 + 1] > 6) p[i * 3 + 1] = 0; } eg.attributes.position.needsUpdate = true; }
        selT += dt || 0;
        const anySel = ST.sel >= 0;
        bodies.forEach((b, i) => {
          const rise = H.ease((t - 0.8 - i * 0.12) / 1.1);
          const d = TT(U.uSw.value - b.a), pg = Math.exp(-d * 3.0);
          const isSel = b.ci === ST.sel, dim = anySel && !isSel ? 0.35 : 1;
          b.core.material.opacity = rise * dim;
          b.core.position.y = b.y * rise + Math.sin(t * 1.3 + i) * 0.06;
          b.halo.position.y = b.core.position.y;
          b.halo.material.opacity = rise * dim * (0.55 + 0.45 * pg + (isSel ? 0.3 : 0));
          b.halo.scale.setScalar(b.size * (6 + 4 * pg + (isSel ? 3 : 0)));
          b.stem.material.opacity = 0.45 * rise * dim; b.foot.material.opacity = 0.8 * rise * dim;
          b.ping.material.opacity = 0.9 * pg * rise * dim; b.ping.scale.setScalar(0.4 + (1 - pg) * 1.6);
          b.hist.visible = isSel; if (isSel) b.hist.scale.set(1, H.ease(selT / 0.6), 1);
          b.tg.hide = t < 2.2 || (anySel && !isSel);
        });
        upM.opacity = dnM.opacity = anySel ? 0.85 : 0;
        col.material.uniforms.uA.value = A * H.smooth(1.6, 2.6, t) * (anySel && ST.sel !== nb.ci ? 0.3 : 1);
        for (const g of tags) if (!bodies.some((b) => b.tg === g)) g.hide = t < 2.2;
      },
      dispose() { clearInterval(ST.tick); },
    };
  },
};
boot(hub);
