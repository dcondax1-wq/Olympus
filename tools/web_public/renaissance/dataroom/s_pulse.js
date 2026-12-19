/* 01 Pulse (reference edit: the white starburst over a curtain of teal data fibers, 0-1.2 s).
 * REAL DATA: one ray per hour of the newest 24 h of NQ 1-minute bars (nq/dataroom.json nq1): ray length = that hour's range in points,
 * ray width = its volume. Fibers = every 1-minute bar of those 24 h converging on the burst: teal = the minute closed up, red = down,
 * brightness = its volume. Labels = the biggest hour and the newest hour. */
import { panelWall } from './panels.js?v=2';

export default {
  id: 'pulse', kicker: 'NQ / The last 24 hours', title: 'Pulse', accent: 'cyan',
  hud(D) {
    const hrs = hours(D);
    if (!hrs.length) return { caption: 'waiting for data', nums: [] };
    const big = hrs.reduce((a, b) => (b.range > a.range ? b : a));
    const px = D.price, chg = px != null && D.priceRef != null ? px - D.priceRef : null;   // vs the session right before the price's own
    const tot = hrs.reduce((a, b) => a + b.vol, 0);
    return {
      caption: `Each ray is one hour of NQ: longer = a bigger move, thicker = more contracts. Biggest hour: ${D.H.et(big.t)} ET, ${Math.round(big.range)} points.`,
      nums: [
        { v: D.H.pts(px), k: D.priceLive ? 'NQ live' : 'NQ last', tone: 'acc' },
        { v: chg == null ? '—' : (chg > 0 ? '+' : '') + Math.round(chg), k: 'pts vs close', tone: chg == null ? '' : chg >= 0 ? 'up' : 'down' },
        { v: tot >= 1e6 ? (tot / 1e6).toFixed(2) + 'M' : D.H.int(tot), k: 'volume 24h' },
      ],
    };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, ctx.w / ctx.h, 0.1, 100);
    camera.position.set(0, 0, 9);
    const root = new THREE.Group(); root.position.y = 0.9; scene.add(root);
    const hrs = hours(D), n = Math.max(1, hrs.length);
    const maxR = Math.max(1, ...hrs.map((h) => h.range)), maxV = Math.max(1, ...hrs.map((h) => h.vol));

    /* the rays: one instanced soft capsule each (SDF in the fragment shader) */
    const geo = new THREE.PlaneGeometry(1, 1, 1, 1); geo.translate(0.5, 0, 0);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uT: { value: 0 }, uCyan: { value: 1 } },
      vertexShader: `attribute vec4 aRay; /* angle, len, width, delay */ varying vec2 vP; varying float vL; varying float vW; varying float vG; uniform float uT;
        void main(){ float g = clamp((uT - aRay.w) / .55, 0., 1.); g = 1. - pow(1. - g, 3.); vG = g;
          float L = aRay.y * mix(.05, 1., g); float Wd = aRay.z * mix(.4, 1., g);
          vec3 p = position; vP = vec2(p.x * L, p.y * Wd); vL = L; vW = Wd; float off = .24 * g;
          float c = cos(aRay.x), s = sin(aRay.x); vec2 q = vec2((vP.x + off) * c - vP.y * s, (vP.x + off) * s + vP.y * c);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(q, 0., 1.); }`,
      fragmentShader: `varying vec2 vP; varying float vL; varying float vW; varying float vG; uniform float uCyan;
        void main(){ float r = vW * .5; vec2 a = vec2(r, 0.), b = vec2(max(r, vL - r), 0.);
          vec2 pa = vP - a, ba = b - a; float h = clamp(dot(pa, ba) / max(1e-4, dot(ba, ba)), 0., 1.);
          float d = length(pa - ba * h) - r;
          float body = 1. - smoothstep(-.02, .012, d), rim = (1. - smoothstep(0., .03, abs(d + .012)));
          vec3 white = vec3(.92, .95, .97), cyan = vec3(.35, .95, 1.);
          float along = clamp(vP.x / max(.01, vL), 0., 1.);
          vec3 col = mix(white, cyan, uCyan * (1. - along * .6));
          float al = (body * .2 + rim * .24) * vG * smoothstep(0., .18, along);
          gl_FragColor = vec4(col, al); }`,
      transparent: true, depthWrite: false, blending: THREE.NormalBlending, side: THREE.DoubleSide,
    });
    const rays = new THREE.InstancedMesh(geo, mat, n);
    const aRay = new Float32Array(n * 4), I = new THREE.Matrix4();
    hrs.forEach((h, i) => {
      const ang = Math.PI / 2 - (i / n) * Math.PI * 2;
      aRay[i * 4] = ang; aRay[i * 4 + 1] = 0.42 + 0.98 * Math.pow(h.range / maxR, 1.3);
      aRay[i * 4 + 2] = 0.08 + 0.12 * Math.pow(h.vol / maxV, 0.7); aRay[i * 4 + 3] = 0.08 + (i % 7) * 0.045;
      rays.setMatrixAt(i, I);
    });
    if (!hrs.length) { aRay[1] = 0; }
    geo.setAttribute('aRay', new THREE.InstancedBufferAttribute(aRay, 4));
    rays.frustumCulled = false; root.add(rays);

    /* the core glow */
    const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: H.glowTex(), color: 0x9ff4ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    core.scale.set(0.8, 0.8, 1); root.add(core);

    /* the fiber curtain: every minute converging on the burst */
    const m1 = D.nq1 || [], step = lite ? 2 : 1, nf = Math.floor(m1.length / step);
    const fp = new Float32Array(nf * 6), fc = new Float32Array(nf * 6), rnd = H.rng(17);
    const mv = Math.max(1, ...m1.map((b) => b.v));
    const teal = new THREE.Color(0x2fd8e0), red = new THREE.Color(0x9a2440), wht = new THREE.Color(0xe8f6ff);
    for (let k = 0; k < nf; k++) {
      const b = m1[k * step], up = b.c >= b.o, a = Math.PI / 2 - (k / nf) * Math.PI * 2 + (rnd() - 0.5) * 0.05;
      const R = 7 + rnd() * 6, r0 = 0.04 + rnd() * rnd() * 0.7, bend = (rnd() - 0.5) * 0.35;   // they meet in the burst's eye
      fp[k * 6] = Math.cos(a) * R; fp[k * 6 + 1] = Math.sin(a) * R * 1.25; fp[k * 6 + 2] = -2 - rnd() * 3;
      fp[k * 6 + 3] = Math.cos(a + bend) * r0; fp[k * 6 + 4] = Math.sin(a + bend) * r0; fp[k * 6 + 5] = -0.5;
      const w = 0.18 + 0.82 * Math.pow(b.v / mv, 0.6), col = rnd() < 0.08 ? wht : up ? teal : red;
      fc[k * 6] = col.r * w * 0.25; fc[k * 6 + 1] = col.g * w * 0.25; fc[k * 6 + 2] = col.b * w * 0.25;
      fc[k * 6 + 3] = col.r * w; fc[k * 6 + 4] = col.g * w; fc[k * 6 + 5] = col.b * w;
    }
    const fib = H.lines(fp, fc, { opacity: 0.4 }); fib.position.y = 0.9; scene.add(fib);

    /* faint HUD grid far behind */
    const gp = [], G = 16;
    for (let i = -G; i <= G; i++) { gp.push(i, -G, -8, i, G, -8, -G, i, -8, G, i, -8); }
    const grid = H.lines(new Float32Array(gp), 0x1d2b30, { opacity: 0.5 }); scene.add(grid);

    /* drifting dust */
    const nd = lite ? 300 : 900, dp = new Float32Array(nd * 3);
    for (let i = 0; i < nd; i++) { dp[i * 3] = (rnd() - 0.5) * 22; dp[i * 3 + 1] = (rnd() - 0.5) * 30; dp[i * 3 + 2] = -1 - rnd() * 6; }
    const dust = H.points(dp, 0x7fdfff, 1.6, { opacity: 0.35 }); scene.add(dust);

    /* the dashboard wall behind the burst (the reference's cards): every value from the room's data */
    const wall = panelWall(ctx, camera, cards(D, H, hrs), { z0: 8.4 }); scene.add(wall.group);

    /* the boxed numbers riding the wires (the reference's "537" tags): the 12 busiest minutes, contracts traded */
    const tags = [];
    if (m1.length) {
      const top = m1.map((b, i) => [b.v, i]).sort((a, b) => b[0] - a[0]).slice(0, lite ? 6 : 12);
      for (const [v, i] of top) {
        const k = Math.floor(i / step); if (k >= nf) continue;
        const ox = fp[k * 6], oy = fp[k * 6 + 1], oz = fp[k * 6 + 2], ix = fp[k * 6 + 3], iy = fp[k * 6 + 4];
        let f = 1; if (Math.abs(ox) > 1.8) f = Math.min(f, 1.8 / Math.abs(ox)); if (Math.abs(oy + 0.9) > 3.3) f = Math.min(f, 3.3 / Math.abs(oy + 0.9));
        f *= 0.55 + 0.4 * rnd();
        const tt = H.textTex(H.int(v), { px: 22, weight: 600, color: '#dff6fa', bg: 'rgba(4,10,13,.85)', border: 'rgba(160,220,230,.55)', pad: 5 });
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tt.tex, transparent: true, depthWrite: false, opacity: 0 }));
        const hh = 0.12; sp.scale.set(hh * tt.aspect, hh, 1);
        sp.position.set(ix + (ox - ix) * f, iy + (oy - iy) * f + 0.9, -0.5 + (oz + 0.5) * f); scene.add(sp); tags.push({ sp, d: 0.4 + tags.length * 0.07 });
      }
    }

    /* labels: the biggest hour + the newest hour */
    const L = [];
    if (hrs.length) {
      const bi = hrs.reduce((a, h, i) => (h.range > hrs[a].range ? i : a), 0), last = hrs.length - 1;
      for (const [i, txt] of [[bi, `${H.et(hrs[bi].t)} · ${Math.round(hrs[bi].range)} pts`], [last, `${H.et(hrs[last].t)} · ${H.pts(hrs[last].c)}`]]) {
        if (i === bi && i === last && L.length) continue;
        L.push({ i, h: ctx.label(txt, { side: Math.cos(aRay[i * 4]) < 0 ? 'left' : 'right' }) });
      }
    }
    const tmp = new THREE.Vector3();
    return {
      scene, camera, bloom: { strength: 0.75, radius: 0.5, threshold: 0.5 },
      resize() { wall.layout(); },
      dispose() { wall.dispose(); },
      update(t) {
        wall.update(t);
        for (const g of tags) g.sp.material.opacity = 0.8 * H.smooth(g.d, g.d + 0.3, t);
        mat.uniforms.uT.value = t;
        mat.uniforms.uCyan.value = Math.max(0, 1 - t / 1.6);
        root.rotation.z = -t * 0.07;
        const s = 1 + 0.03 * Math.sin(t * 1.3);
        root.scale.set(s, s, 1);
        core.material.opacity = 0.12 + 0.6 * Math.max(0, 1 - t / 1.0) + 0.04 * Math.sin(t * 2.1);
        fib.rotation.z = -t * 0.02; fib.material.opacity = 0.25 + 0.2 * H.smooth(0, 1, t);
        dust.position.y = (t * 0.25) % 2; dust.rotation.z = t * 0.01;
        camera.position.z = 8.4 - 0.6 * H.easeOut(t / 2.5);
        for (const l of L) {
          const a = aRay[l.i * 4] + root.rotation.z, len = (aRay[l.i * 4 + 1] + 0.24) * s * H.easeOut((t - aRay[l.i * 4 + 3]) / 0.55);
          l.h.v.copy(tmp.set(Math.cos(a) * len, Math.sin(a) * len + root.position.y, 0)); l.h.show(t > 0.7);
        }
      },
    };
  },
};

/* the wall's cards (design px on a 390 x 844 screen, origin = centre): top strip of mini charts, two typed cards behind the burst, a
 * banner, three dim cards under the caption. Values only from D; a missing source = its card left out, never a made-up value. */
function cards(D, H, hrs) {
  const T = '#2fd8e0', R = '#c23a5a', G = '#3ee08f', GOLD = '#4ab7ff', out = [];
  const M = (v) => (v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1e3 ? (v / 1e3).toFixed(1) + 'K' : String(Math.round(v)));
  const usd = (v, sign) => (v < 0 ? '−' : sign ? '+' : '') + '$' + Math.abs(Math.round(v)).toLocaleString('en-US');
  if (hrs.length) {
    const tot = hrs.reduce((a, h) => a + h.vol, 0), pk = hrs.reduce((a, b) => (b.vol > a.vol ? b : a));
    out.push({ x: -136, y: 320, w: 88, h: 78, z: -2.6, kind: 'bars', title: 'nq.vol/hr', tag: '24h', delay: 0.05,
      rows: [['total', M(tot)], ['peak', H.et(pk.t)]], bars: hrs.map((h) => ({ v: h.vol, c: h.c >= h.o ? T : R })) });
  }
  const es = D.es5 || [];
  if (es.length > 10) {
    let lo = Infinity, hi = -Infinity; for (const b of es) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
    const per = Math.ceil(es.length / 30), bars = [];
    for (let i = 0; i < es.length; i += per) { const g = es.slice(i, i + per), c = g[g.length - 1].c; bars.push({ v: c - lo + (hi - lo) * 0.08, c: c >= g[0].o ? T : R }); }
    out.push({ x: -45, y: 320, w: 88, h: 78, z: -2.6, kind: 'bars', title: 'es.5m', tag: '3 sess', delay: 0.12,
      rows: [['ES', H.pts(es[es.length - 1].c)], ['range', Math.round(hi - lo) + ' pts']], bars });
  }
  const vx = D.daily && D.daily.vix && D.daily.vix.rows ? D.daily.vix.rows.slice(-20) : [];
  if (vx.length) {
    const mk = D.brief && D.brief.market, band = mk && mk.vix && mk.vix.band;
    out.push({ x: 46, y: 320, w: 88, h: 78, z: -2.6, kind: 'bars', title: 'vix.1d', tag: '20d', delay: 0.19,
      rows: [['VIX', Number(vx[vx.length - 1][1]).toFixed(2)], ['band', band || '—']], bars: vx.map((r) => ({ v: r[1], c: GOLD })) });
  }
  const A = D.accounts || [], live = D.live, ops = live && live.ops;
  if (A.length) {
    out.push({ x: 137, y: 320, w: 88, h: 78, z: -2.6, kind: 'bars', title: 'accounts', tag: 'live', delay: 0.26,
      rows: [['bots', ops && ops.armed ? ops.armed.text : '—'], ['pc', live && live.pc ? live.pc.label : '—']],
      bars: A.map((a) => ({ v: a.profit || 0, c: (a.profit || 0) >= 0 ? G : R })) });
    out.push({ x: 110, y: 150, w: 146, h: 26 + 10.5 * A.length, z: -1.6, kind: 'kv', head: 'rgba(56,232,255,.82)', title: 'accounts.live', tag: 'PC', delay: 0.42,
      rows: A.map((a) => [a.name, usd(a.profit || 0, a.kind !== 'funded'), (a.profit || 0) >= 0 ? 'up' : 'down']) });
  }
  const lv = (D.levels || []).slice(0, 7);
  if (lv.length) {
    const day = D.room && D.room.ref_day ? D.room.ref_day.slice(5).replace('-', '/') : '';
    out.push({ x: -110, y: 40, w: 146, h: 26 + 10.5 * lv.length, z: -1.6, kind: 'kv', head: 'rgba(56,232,255,.82)', title: 'levels.json', tag: day, delay: 0.34,
      rows: lv.map((l) => [String(l.k || '').toUpperCase(), H.pts(l.px), /poc/i.test(l.k) ? 'acc' : ''] ) });
  }
  // the app-open film (?rec=1, tools/films/reel2.py) is data and design only (owner 12-18 "don't have any of my accounts through it"):
  // no bot status line and no bot events in it, the banner reads 'bars as of'
  const FILM = /[?&]rec(=|&|$)/.test(location.search);
  const ev = !FILM && live && live.events ? live.events.filter((e) => e && e.title) : [];
  const ban = !FILM && ops && ops.has ? ops.text + (ev[0] ? ` → next ${ev[0].dayWord.toLowerCase()} ${ev[0].at}: ${ev[0].title}` : '') : D.asof ? `bars as of ${D.asof}` : '';
  if (ban) out.push({ x: 0, y: -80, w: 356, h: 20, z: -1, kind: 'banner', title: ban, delay: 0.55, op: 0.9 });
  const ref = (D.sessions || []).find((s) => D.room && s.d === D.room.ref_day);
  if (ref) out.push({ x: -124, y: -176, w: 130, h: 76, z: -2.2, kind: 'kv', title: 'session', tag: ref.d.slice(5).replace('-', '/'), delay: 0.62, op: 0.3,
    rows: [['RTH open', H.pts(ref.rth_o)], ['RTH high', H.pts(ref.rth_h)], ['RTH low', H.pts(ref.rth_l)], ['RTH close', H.pts(ref.rth_c)], ['IB', `${Math.round(ref.ib_l)}–${Math.round(ref.ib_h)}`]] });
  const mk = D.brief && D.brief.market;
  if (mk && mk.atr_pts) out.push({ x: 18, y: -196, w: 122, h: 58, z: -2.2, kind: 'kv', title: 'risk', tag: 'pts', delay: 0.7, op: 0.28,
    rows: [['ATR 14d', Math.round(mk.atr_pts) + ''], ['VIX move/day', mk.vix && mk.vix.day_move_pts ? Math.round(mk.vix.day_move_pts) + '' : '—'], ['VXN move/day', mk.vxn && mk.vxn.day_move_pts ? Math.round(mk.vxn.day_move_pts) + '' : '—']] });
  if (ev.length) out.push({ x: 140, y: -170, w: 124, h: 70, z: -2.2, kind: 'kv', title: 'next', tag: 'ET', delay: 0.78, op: 0.28,
    rows: ev.slice(0, 4).map((e) => [`${e.wd} ${e.at}`, e.title]) });
  return out;
}
/* hours of the newest 24 h of 1-minute bars: [{t, range, vol, c}] */
function hours(D) {
  const m = D.nq1 || []; if (!m.length) return [];
  const out = new Map();
  for (const b of m) {
    const k = Math.floor(b.t / 3600) * 3600; let h = out.get(k);
    if (!h) { h = { t: k, o: b.o, hi: b.h, lo: b.l, vol: 0, c: b.c }; out.set(k, h); }
    h.hi = Math.max(h.hi, b.h); h.lo = Math.min(h.lo, b.l); h.vol += b.v; h.c = b.c;
  }
  return [...out.values()].sort((a, b) => a.t - b.t).map((h) => ({ t: h.t, o: h.o, range: h.hi - h.lo, vol: h.vol, c: h.c }));
}
