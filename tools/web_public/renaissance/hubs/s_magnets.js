/* Data hub magnets (wave 12-26, lane d-profile): old NQ highs, lows and gaps drawn as the field lines of a magnet.
 * The wire is NQ's weekly close, left to right October 2021 to today (nq/hubs/magnets.json, tools/hubs/magnets_build.py). A loop leaves it at the price and day
 * a level was made and lands on the day price came back to that price: the wider the loop, the longer the wait. Highs open to one side, lows to the other.
 * A line that never closes has not been traded back to: it runs on to today and ends in a bright bead. The question the page answers: do old levels pull? */
import { boot, json, put, H, THREE } from './hubs.js?v=10';
import { GLSL, lines, segs, filmed } from './filmkit.js?v=4';
import { el, pairs, pct, reg, day, ask, firstOpen } from './price_kit.js?v=1';

reg('magnets');
const NAME = ['Day high', 'Day low', 'New York gap', 'Weekend gap', 'Busiest price'], KEY = { high: 0, low: 1, gap: 2, week: 3, poc: 4 };
const COL = ['#6FE9F0', '#FF8FA6', '#A99BFF', '#A99BFF', '#8FB8FF'];
const PHONE = innerWidth < 900, LX = 120, HY = 58;
const pts = (o) => H.pts(Math.abs(o.pts), Math.abs(o.pts) < 100 ? 2 : 0) + (o.pts > 0 ? ' up' : ' down');
const inWeek = (o) => pct(o.p[1]);

const hub = {
  id: 'magnets', still: 8, clear: 0x010205,
  bloom: { strength: 0.42, radius: 0.7, threshold: 0.4 },
  orbit: { yaw: PHONE ? 0.86 : 0.5, pitch: PHONE ? 0.24 : 0.2, dist: PHONE ? 176 : 142, minPitch: -0.2, maxPitch: 1.45, minDist: 50, maxDist: 300, drift: 0.09 },
  async data() { const d = await json('../../nq/hubs/magnets.json'); if (!d.wire || !d.wire.length) throw new Error('no price line in magnets.json'); return d; },
  one: (d) => d.one,
  text(d) {
    const w = d.pool[1], c = d.open.reduce((a, b) => (Math.abs(b.pts) < Math.abs(a.pts) ? b : a)), lg = d.longest, by = (h) => (h === 1 ? 'Next session' : h === 5 ? 'One week' : h === 20 ? 'One month' : h === 60 ? 'Three months' : 'One year');
    put('big', pct(w[1])); put('asof', day(d.asof));
    put('near', pts(c)); put('nearK', 'Closest untouched'); put('open', H.int(d.open_n) + ' of ' + H.int(d.levels)); put('long', H.int(lg.w) + ' sessions'); put('longK', 'Longest wait');
    const same = Math.abs(w[1] - w[2]) <= d.pm;
    put('mean1', (same ? 'No. ' : 'Yes, a little. ') + 'Within a week price was back at an old high or low ' + (w[1] * 100).toFixed(1) + '% of the time. A price just as far on the other side, where nothing had happened, was reached ' + (w[2] * 100).toFixed(1) + '% of the time.');
    pairs(document.getElementById('mgPool'), d.pool.map((r) => ({ k: by(r[0]), n: 'n ' + H.int(r[3]), a: r[1], b: r[2] })), ['Old high or low', 'Same distance, other side', 1]);
    pairs(document.getElementById('mgKinds'), Object.values(d.kinds).map((k) => ({ k: k.name, n: 'n ' + H.int(k.back[1][3]), a: k.back[1][1], b: k.back[1][2] })), ['Back within a week', 'Same distance, other side', 1]);
    const A = d.ages, any = A.some((r) => Math.abs(r[1] - r[2]) > r[4]);
    put('mean2', (any ? 'One age group stands out below. ' : 'No. ') + 'Every evening since 2022, each untouched high and low up to three usual days away was checked: was it reached in the next week, against how often price goes that far that way.');
    pairs(document.getElementById('mgAges'), A.map((r) => ({ k: r[0][0].toUpperCase() + r[0].slice(1), n: '±' + Math.round(r[4] * 100) + ' points', a: r[1], b: r[2] })), ['Untouched level', 'Any price that far']);
    put('mean3', 'Use an old high or low as a place on the map, not as a reason for a trade. Distance sets the odds: over the next week NQ reached a price half a usual day above it ' + pct(d.grid.up[5][1]) + ' of the time, one day above ' + pct(d.grid.up[10][1]) + ', two days above ' + pct(d.grid.up[20][1]) + '.' + (same && !any ? ' Its age and its name changed nothing we could measure.' : ''));
    put('src', d.src + '. ' + H.int(d.levels) + ' levels over ' + H.int(d.sessions) + ' sessions, ' + day(d.since) + ' to ' + day(d.asof) + '. A usual day is the average range of the last 20 sessions, ' + H.int(d.adr) + ' points now.');
    const odds = (px) => { const x = Math.min(8, Math.abs(px - d.now) / d.adr) / d.grid.step, a = Math.floor(x), G = px >= d.now ? d.grid.up : d.grid.dn, g = G[a], h = G[Math.min(G.length - 1, a + 1)]; return g.map((v, i) => v + (h[i] - v) * (x - a)); };
    ask(document.getElementById('mgAsk'), d.now + Math.round(d.adr / 50) * 25, 25, (v) => { const p = odds(v), m = Math.abs(v - d.now);
      return [pct(p[0]) + ' next session, ' + pct(p[1]) + ' in a week', H.int(m) + ' points ' + (v >= d.now ? 'up' : 'down') + ' is ' + (m / d.adr).toFixed(1) + ' usual days. Within a month: ' + pct(p[2]) + '. That is how often NQ went that far that way since 2021 (n ' + H.int(d.grid_n[1]) + '), counted from the last close.']; });
    const ul = document.getElementById('mgList'); if (!ul) return;
    const near = [...d.open.filter((o) => o.pts > 0).slice(-4), null, ...d.open.filter((o) => o.pts < 0).slice(0, 4)];
    for (const o of near) {
      const li = el('li', o ? '' : 'now');
      if (!o) li.append(el('b', '', H.pts(d.now)), el('b', '', 'price now'));
      else li.append(el('b', '', H.pts(o.px)), el('b', '', inWeek(o)), el('span', '', NAME[KEY[o.k]] + ' · ' + H.md(o.d) + ' · ' + pts(o)), el('span', '', 'within a week'));
      ul.append(li);
    }
  },
  build(ctx, d) {
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, 1, 0.5, 1500), N = d.sessions;
    const ys = d.wire.map((w) => w[1]).concat(d.loops.map((l) => l[3])), lo = Math.min(...ys), hi = Math.max(...ys);
    const X = (t) => (t / (N - 1) - 0.5) * LX, Y = (p) => ((p - lo) / (hi - lo) - 0.5) * HY;
    const C = COL.map((c) => new THREE.Color(c));

    const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 32, 16), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: GLSL + 'varying vec3 vD; void main(){ vec3 d = normalize(vD); vec3 c = vec3(.0004,.0011,.0022) + vec3(.0010,.0042,.0065) * exp(-d.y * d.y * 9.); gl_FragColor = vec4(film(c), 1.); }' })); scene.add(sky);

    /* the loops: one ribbon of light each. A half ellipse at the level's price, from its day to the day price came back; the wait is its width */
    const SEG = ctx.lite ? 22 : 40, L = d.loops, nS = L.length * SEG, sg = new Float32Array(nS * 6), cl = new Float32Array(nS * 6), len = new Float32Array(nS), c = new THREE.Color(); let q = 0;
    const rnd = H.rng(1226), side = (k) => (k === 0 ? 1 : k === 1 ? -1 : 0), pt = (l, u, tilt) => {
      const [k, t, w, p, open] = l, x0 = X(t), x1 = X(Math.min(N - 1, t + w)), W = (x1 - x0) / 2, R = 1.5 + 7.2 * Math.sqrt(w / 20) , y0 = Y(p);
      if (open) { const a = u, z = side(k) || (tilt > 0 ? 1 : -1) * 0.5; const s = 1 - Math.exp(-a * 5); return [x0 + (x1 - x0) * a, y0, z * R * 0.55 * s * (1 - a * a * 0.9)]; }
      const a = Math.PI * u, s = Math.sin(a), dir = side(k), th = dir ? tilt : tilt + (k === 2 || k === 4 ? Math.PI / 2 : -Math.PI / 2);
      return [x0 + W * (1 - Math.cos(a)), y0 + s * R * Math.sin(th) * 0.55, (dir || 1) * s * R * Math.cos(th)];
    };
    const tilts = L.map((l) => (rnd() - 0.5) * 1.5);
    L.forEach((l, i) => { const open = l[4], w = l[2], b = open ? 0.75 : 0.10 + 0.34 * Math.min(1, w / 160); let a = pt(l, 0, tilts[i]);
      for (let s = 1; s <= SEG; s++) { const e = pt(l, s / SEG, tilts[i]); sg.set([...a, ...e], 6 * q); len[q] = l[1] + (s / SEG) * w;
        for (let v = 0; v < 2; v++) { const u = (s - 1 + v) / SEG, k = open ? b * (0.25 + 0.75 * u) : b * (0.45 + 0.55 * Math.abs(2 * u - 1)); c.copy(C[l[0]]).multiplyScalar(k); cl.set([c.r, c.g, c.b], 6 * q + 3 * v); } a = e; q++; } });
    /* drawn in the order time ran, so the field can grow day by day */
    const ord = Array.from({ length: nS }, (_, i) => i).sort((a, b) => len[a] - len[b]), sg2 = new Float32Array(nS * 6), cl2 = new Float32Array(nS * 6), len2 = new Float32Array(nS);
    ord.forEach((j, i) => { sg2.set(sg.subarray(6 * j, 6 * j + 6), 6 * i); cl2.set(cl.subarray(6 * j, 6 * j + 6), 6 * i); len2[i] = len[j]; });
    const field = lines(sg2, cl2, 1.3, { a: PHONE ? 0.86 : 0.95 }); field.m.vertexShader = field.m.vertexShader.replace('(position.x * 2. - 1.) * .5', '0.');      /* no overlap at the joints: additive ends would bead */
    field.mesh.renderOrder = 2; scene.add(field.mesh);
    const upTo = (t) => { let a = 0, b = nS; while (a < b) { const m = (a + b) >> 1; if (len2[m] <= t) a = m + 1; else b = m; } return a; };

    /* the wire: price itself, white hot */
    const wp = new Float32Array(d.wire.length * 3); d.wire.forEach((w, i) => wp.set([X(w[0]), Y(w[1]), 0], 3 * i));
    const wire = lines(segs(wp), new THREE.Color(0xc4f4f8), PHONE ? 1.9 : 2, { a: 1, solid: true }); wire.mesh.renderOrder = 4; scene.add(wire.mesh);
    const glow = lines(segs(wp), new THREE.Color(0x1c6f78), 9, { a: PHONE ? 0.36 : 0.42 }); glow.mesh.renderOrder = 3; scene.add(glow.mesh);

    /* filings: small lights that drift along the loops, from the level toward the day it was reached */
    const NF = ctx.lite ? 120 : 340, fp = new Float32Array(NF * 3), fc = new Float32Array(NF * 3), longs = L.map((l, i) => i).filter((i) => L[i][2] >= 12), fs = Array.from({ length: NF }, () => { const i = longs[Math.floor(rnd() * longs.length)]; return [i, rnd(), 0.02 + 0.05 * rnd()]; });
    fs.forEach((f, i) => { c.copy(C[L[f[0]][0]]); fc.set([c.r, c.g, c.b], 3 * i); });
    const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(fp, 3)); fg.setAttribute('color', new THREE.BufferAttribute(fc, 3));
    const fm = new THREE.Points(fg, new THREE.PointsMaterial({ size: 0.75, map: ctx.glowTexture(64, 0.3), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); fm.frustumCulled = false; fm.renderOrder = 5; scene.add(fm);

    /* today: a pane of light the untouched lines reach, one bead a level */
    const tags = [], picks = [], xN = X(N - 1);
    const openL = d.open.map((o) => ({ o, p: new THREE.Vector3(xN + 0.5, Y(o.px), 0) }));
    const bg = new THREE.BufferGeometry(), bp = new Float32Array(openL.length * 3), bc = new Float32Array(openL.length * 3);
    openL.forEach((b, i) => { bp.set([b.p.x, b.p.y, b.p.z], 3 * i); c.copy(C[KEY[b.o.k]]); bc.set([c.r, c.g, c.b], 3 * i); });
    bg.setAttribute('position', new THREE.BufferAttribute(bp, 3)); bg.setAttribute('color', new THREE.BufferAttribute(bc, 3));
    const beads = new THREE.Points(bg, new THREE.PointsMaterial({ size: 3, map: ctx.glowTexture(64, 0.3), vertexColors: true, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending })); beads.renderOrder = 6; scene.add(beads);
    const np = new THREE.Vector3(xN, Y(d.now), 0), halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: ctx.glowTexture(), color: 0xeaffff, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending })); halo.scale.setScalar(7); halo.position.copy(np); halo.renderOrder = 6; scene.add(halo);
    tags.push({ key: 1, el: ctx.tag('<b>Now</b> <i>' + H.pts(d.now) + '</i>', '#EAFFFF', 'r'), p: np.clone().add(new THREE.Vector3(0, 0.4, 0)) });
    const by = [...openL].sort((a, b) => Math.abs(a.o.pts) - Math.abs(b.o.pts)), show = new Set(PHONE ? [...by.filter((b) => b.o.pts > 0).slice(0, 3), ...by.filter((b) => b.o.pts < 0).slice(0, 3)] : by);
    for (const b of openL) {
      const o = b.o, k = KEY[o.k];
      if (show.has(b)) tags.push({ el: ctx.tag('<b>' + H.int(o.px) + '</b> <i>' + NAME[k] + ' ' + H.md(o.d) + '</i>', COL[k], 'r'), p: b.p });
      picks.push({ p: b.p, kick: NAME[k] + ', untouched', title: H.pts(o.px), color: COL[k], rows: [['Made', day(o.d)], ['Away', pts(o) + ' (' + o.days.toFixed(1) + ' usual days)'], ['Next session', pct(o.p[0])], ['Within a week', pct(o.p[1])], ['Within a month', pct(o.p[2])]].concat(Math.abs(o.printed - o.px) > 1 ? [['Printed that day', H.pts(o.printed)]] : []), note: 'The odds are for any price this far away, this way, since 2021. The level adds nothing we could measure.' });
    }
    const lg = d.longest, li = L.findIndex((l) => !l[4] && l[2] === lg.w && l[0] === KEY[lg.k]);
    if (li >= 0) { const m = pt(L[li], 0.5, tilts[li]), p = new THREE.Vector3(...m); tags.push({ key: 1, el: ctx.tag('<b>' + H.int(lg.w) + ' sessions</b> <i>longest wait</i>', COL[KEY[lg.k]]), p });
      picks.push({ p, kick: 'Longest wait', title: H.pts(lg.px), color: COL[KEY[lg.k]], rows: [['Level', NAME[KEY[lg.k]]], ['Made', day(lg.d)], ['Came back', day(lg.back)], ['Waited', H.int(lg.w) + ' sessions']], note: lg.d === '2021-11-22' ? 'The high before the 2022 fall. It took that long to trade there again on the joined chart.' : '' }); }
    for (const [t, y] of d.years) tags.push({ el: ctx.tag('<i>' + y + '</i>', '#7FE3E8'), p: new THREE.Vector3(X(t), -HY / 2 - 3, 0) });

    /* the slider: the field as it stood in any week */
    let T = N - 1, goal = N - 1; const W = d.wire, wkName = (i) => { const t = W[i][0]; let y = 2021, a = 0, b = N - 1; for (let j = 0; j < d.years.length; j++) if (d.years[j][0] <= t) { y = d.years[j][1]; a = d.years[j][0]; b = (d.years[j + 1] || [a + 252])[0]; } if (y === 2021) { const m = 9.6 + (t / d.years[0][0]) * 2.4; return H.MON[Math.min(11, Math.floor(m))] + ' 2021'; } return H.MON[Math.min(11, Math.floor(12 * (t - a) / Math.max(250, b - a)))] + ' ' + y; };
    ctx.scrub({ label: 'Watch it build', walk: true, n: W.length, value: W.length - 1, fmt: (i) => wkName(i) + ' · ' + H.int(W[i][1]), on: (i) => { goal = i >= W.length - 1 ? N - 1 : W[i][0]; if (ctx.redraw) ctx.redraw(); } });
    const intro = !ctx.still && firstOpen('magnets'); let t0 = null;
    return filmed({ scene, camera, target: PHONE ? new THREE.Vector3(8, 0, 0) : new THREE.Vector3(0, -2, 0), tags, picks,
      update(t, dt) {
        if (t0 == null) t0 = t; const k = intro ? H.smooth(0.2, 2.8, t - t0) : 1;
        T = dt ? T + (goal - T) * (1 - Math.exp(-dt * 9)) : goal; const at = Math.min(T, k * (N - 1)), full = at > N - 2;
        field.count(upTo(full ? 1e9 : at)); const nw = Math.max(1, Math.min(W.length - 1, Math.ceil(at / 5))); wire.count(nw); glow.count(nw);
        beads.material.opacity = full ? 1 : 0; halo.material.opacity = full ? 0.9 : 0.5; if (full) halo.position.copy(np); else halo.position.set(X(W[nw][0]), Y(W[nw][1]), 0);
        for (const g of tags) g.hide = !full;
        const w = [0, 0, 0]; for (let i = 0; i < NF; i++) { const f = fs[i], l = L[f[0]], u = (f[1] + t * f[2]) % 1; if (l[1] + u * l[2] > at + 1) { fp.set([0, -999, 0], 3 * i); continue; } fp.set(pt(l, u, tilts[f[0]]), 3 * i); } fg.attributes.position.needsUpdate = true;
      } }, { redraw: ctx.redraw, dist: PHONE ? 176 : 142, hw: PHONE ? 46 : 64, hh: 37 });
  },
};
boot(hub);
