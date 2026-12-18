/* 08 Every trade (reference edit, 5.6-6.0 s: "ENGINEERING // FOR SWARMS" - a red tree: one boxed node up top, smooth bundles of red hairs
 * curving down to the next row of boxes, straight red lines fanning out from there into a wide field of little glyphs (white, grey, pink,
 * red) lying on the ground in perspective, tiny HUD tags (one cyan), light running down the branches, a slow camera drift).
 * REAL DATA (trading/trades.json, nq/dataroom.json, the PC's live report):
 *   root   = NQ (the box carries D.price and the trade counts per source: backtest / paper / live);
 *   level 2 = the two bots (Zlarior = LIT, ATLAS); every hair of a bot's red bundle is one of its trades;
 *   level 3 = the 5 prop accounts (trades.json accts names; the value under each is its live profit from the PC when it matches by name,
 *            else its live trade count); one hair from the bot down to the account per live trade the bot took there;
 *   leaves  = every trade (source from the id prefix live. / paper. / backtest.): one glyph each on the ground, grouped left to right
 *            LIT backtest (oldest at the left tip) -> LIT paper + live -> ATLAS live -> ATLAS backtest (oldest at the right tip), so the
 *            newest trades meet in the middle. Glyph colour: won = white (big wins) / pale pink (small wins), lost = red, flat = grey;
 *            glyph size + its stem height = |R|; live + paper bright, backtest dim. Faint ground lines join each trade to the bot's next one.
 * Motion: each trade's light runs from NQ down its bot's bundle (and its account's hair) and down its fan line to its glyph, which
 * flashes on arrival - live + paper trades replay every 9 s, the backtest every 24 s, in date order. Labels: the best and the worst live
 * trade by booked $ (+R and date). No hidden bot, no account id is ever drawn. Missing trades file = the tree alone + "waiting for data". */
const MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace';
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const dayWord = (d) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d || '')); return m ? `${MON[+m[2] - 1]} ${+m[3]}` : ''; };
const rTxt = (r) => (r > 0 ? '+' : r < 0 ? '−' : '') + Math.abs(r).toFixed(Math.abs(r) >= 10 ? 0 : 1) + 'R';

export default {
  id: 'tree', kicker: 'Bots / Trades by account', title: 'Every trade', accent: 'red', reelAt: 1.6,
  hud(D) {
    const H = D.H, M = model(D, H);
    if (!M.n) return { caption: 'Every trade the bots took, as one tree: waiting for data.', nums: [] };
    const lv = M.src.live, bt = M.src.backtest;
    const liveTxt = lv.n ? `Live: ${lv.win} of ${lv.n} won, ${rTxt(lv.r)} net` : 'Live: none yet';   // R, never $: no account money in a film (owner 12-18)
    const btTxt = bt.n ? `; backtest: ${H.int(bt.n)} trades, ${rTxt(bt.r)}` : '';
    return {
      caption: `One dot per trade, under the bot and account that took it: white won, red lost, the bright ones are live. ${liveTxt}${btTxt}.`,
      nums: [
        { v: H.int(M.n), k: 'trades', tone: 'acc' },
        { v: lv.n ? `${lv.win}/${lv.n}` : '—', k: 'live wins' },
        { v: lv.n ? rTxt(lv.r) : '—', k: 'live net', tone: !lv.n ? '' : lv.r >= 0 ? 'up' : 'down' },
      ],
    };
  },
  build(ctx) {
    const { THREE, H, D, lite } = ctx;
    const M = model(D, H);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(50, ctx.w / ctx.h, 0.1, 200);
    const G = new THREE.Group(); scene.add(G);            // lines, glyphs: design units; G.scale.x widens the tree on wide screens
    const rnd = H.rng(808);
    const L = { zD: -2.9, yRoot: 7.05, yBot: 5.62, xBot: 1.42, yBus: 4.86, yG: 3.55 };
    const RED = [1.0, 0.05, 0.18], HOT = [1.0, 0.14, 0.32], WHITE = [0.96, 0.95, 0.97], PINK = [1.0, 0.62, 0.74], GREY = [0.5, 0.5, 0.53];
    const U = { uT: { value: 0 }, uRes: { value: new THREE.Vector2(ctx.w, ctx.h) }, uIn: { value: 0 } };
    const mats = [];

    /* ---------------------------------------------------------------- where everything sits */
    const nb = Math.max(1, M.bots.length);
    const botX = (i) => (nb === 1 ? 0 : -L.xBot + (2 * L.xBot * i) / (nb - 1));
    const na = M.accts.length, accX = (i) => (na === 1 ? 0 : -2.05 + (4.1 * i) / (na - 1));
    const rootB = new THREE.Vector3(0, L.yRoot - 0.36, L.zD);              // the root box's foot
    const botTop = (i) => new THREE.Vector3(botX(i), L.yBot + 0.3, L.zD), botFoot = (i) => new THREE.Vector3(botX(i), L.yBot - 0.3, L.zD);
    const botBus = (i) => new THREE.Vector3(botX(i), L.yBus, L.zD), accP = (i) => new THREE.Vector3(accX(i), L.yBus, L.zD);

    /* the field: the reference's diamond of glyphs on the ground (top tip under the bus, widest row, bottom tip above the HUD), one
     * lattice slot per trade, sorted left to right by the angle seen from the top tip; trades go in group order, so each group is a wedge */
    const F = { zt: -2.75, zm: 0.3, zb: 2.2, hw: 2.1 };
    F.ax = F.zt - 0.6;                                                   // the wedges' apex, just behind the top tip
    const slots = fieldSlots(M.n, F, rnd);
    const gk = H.clamp(Math.sqrt(325 / Math.max(1, M.n)), 0.55, 1.15);  // glyph size follows the lattice spacing
    const dots = M.order.map((tr, i) => {
      const s = slots[i], hgt = 0.07 + 0.035 * Math.min(8.5, Math.abs(tr.r));
      return { tr, a: s.a, x: s.x, z: s.z, y: L.yG + hgt };
    });
    const dotOf = new Map(dots.map((d) => [d.tr, d]));

    /* replay clock: live + paper every 9 s, backtest every 24 s, both in date order (pure function of t) */
    const quick = M.order.filter((x) => x.src !== 'backtest').sort((a, b) => a.t - b.t), slow = M.order.filter((x) => x.src === 'backtest').sort((a, b) => a.t - b.t);
    const PQ = 9, PS = 24;
    quick.forEach((x, i) => { x.P = PQ; x.tau = 0.35 + (i * PQ) / Math.max(1, quick.length); });
    slow.forEach((x, i) => { x.P = PS; x.tau = -11 + (i * PS) / Math.max(1, slow.length); });

    /* ---------------------------------------------------------------- 1. the red bundles: NQ -> bot, one hair per trade */
    const hairSeg = lite ? 12 : 22, liveSeg = lite ? 8 : 12;
    const nHair = M.order.filter((x) => !lite || x.src !== 'backtest' || x.i % 2 === 0).length;
    const nLiveHair = M.order.filter((x) => x.src === 'live' && x.acct).length;
    const FB = fatBuf(nHair * hairSeg + nLiveHair * liveSeg + 64);
    const bez = (p0, p1, p2, p3, k, out) => { const u = 1 - k; out.x = u * u * u * p0.x + 3 * u * u * k * p1.x + 3 * u * k * k * p2.x + k * k * k * p3.x; out.y = u * u * u * p0.y + 3 * u * u * k * p1.y + 3 * u * k * k * p2.y + k * k * k * p3.y; out.z = p0.z; return out; };
    const A = new THREE.Vector3(), B = new THREE.Vector3();
    for (const tr of M.order) {
      if (lite && tr.src === 'backtest' && tr.i % 2) continue;
      const bi = tr.bi, sg = botX(bi) < 0 ? -1 : botX(bi) > 0 ? 1 : 0, bright = (tr.src === 'backtest' ? 0.085 : 0.26) * (lite ? 1.5 : 1);
      const wisp = rnd() < 0.12 ? 2.1 : 1, w1 = (rnd() - 0.5) * wisp, w2 = (rnd() - 0.5) * wisp, w3 = (rnd() - 0.5), w4 = rnd();
      /* the reference's umbrella: a tight neck under the root, then each bundle sweeps out on a convex arc that steepens into its box */
      const p0 = new THREE.Vector3(w1 * 0.05, rootB.y + 0.03, L.zD);
      const p1 = new THREE.Vector3(sg * (0.5 + 0.12 * w4) + w2 * 0.07, rootB.y - 0.06 - 0.07 * w3, L.zD);
      const p2 = new THREE.Vector3(botX(bi) - sg * 0.12 + w2 * 0.26, botTop(bi).y + 0.44 + 0.12 * w1, L.zD);
      const p3 = new THREE.Vector3(botX(bi) + w3 * 0.3, botTop(bi).y - 0.02, L.zD);
      const c = tr.win ? HOT : RED;
      for (let s = 0; s < hairSeg; s++) {
        bez(p0, p1, p2, p3, s / hairSeg, A); bez(p0, p1, p2, p3, (s + 1) / hairSeg, B);
        FB.push(A.x, A.y, A.z, B.x, B.y, B.z, s / hairSeg, (s + 1) / hairSeg, c, bright, tr.tau, tr.P, 0);
      }
    }
    /* bot -> account: one hair per live trade the bot took on that account */
    for (const tr of M.order) {
      if (tr.src !== 'live' || tr.acct == null) continue;
      const f = botFoot(tr.bi), to = accP(tr.acct), j = (rnd() - 0.5);
      const p0 = new THREE.Vector3(f.x + j * 0.06, f.y, L.zD), p1 = new THREE.Vector3(f.x + j * 0.1, f.y - 0.26, L.zD);
      const p2 = new THREE.Vector3(to.x + j * 0.08, to.y + 0.36, L.zD), p3 = new THREE.Vector3(to.x + j * 0.03, to.y + 0.02, L.zD);
      for (let s = 0; s < liveSeg; s++) {
        bez(p0, p1, p2, p3, s / liveSeg, A); bez(p0, p1, p2, p3, (s + 1) / liveSeg, B);
        FB.push(A.x, A.y, A.z, B.x, B.y, B.z, s / liveSeg, (s + 1) / liveSeg, tr.win ? HOT : RED, 0.42, tr.tau, tr.P, 1);
      }
    }
    /* the bus line under the boxes + each bot's short drop onto it */
    FB.push(-3.2, L.yBus, L.zD, 3.2, L.yBus, L.zD, 0, 1, RED, 0.16, 0, 0, 2);
    M.bots.forEach((b, i) => { const f = botFoot(i), u = botBus(i); FB.push(f.x, f.y, f.z, u.x, u.y, u.z, 0, 1, RED, 0.55, 0, 0, 2); });
    const hairs = new THREE.Mesh(FB.geo(THREE), fatMat(THREE, U, 'hair', 0.75)); hairs.frustumCulled = false; G.add(hairs); mats.push(hairs.material);

    /* ---------------------------------------------------------------- 2. the fans: account / bot -> every trade's glyph */
    const FF = fatBuf(M.n + 8);
    for (const d of dots) {
      const tr = d.tr, o = tr.src === 'live' && tr.acct != null ? accP(tr.acct) : botBus(tr.bi);
      const c = tr.win ? HOT : RED;
      const base = tr.src === 'backtest' ? 0.055 : 0.3, delay = tr.src === 'live' && tr.acct != null ? 0.78 : 0.55;
      FF.push(o.x, o.y, o.z, d.x, d.y, d.z, 0, 1, c, base, tr.tau, tr.P, delay);
    }
    const fans = new THREE.Mesh(FF.geo(THREE), fatMat(THREE, U, 'fan', 0.7)); fans.frustumCulled = false; G.add(fans); mats.push(fans.material);

    /* ---------------------------------------------------------------- 3. the ground: stems, the trade-to-trade path, faint arcs */
    const gp = [], gc = [];
    const seg = (x0, y0, z0, x1, y1, z1, c0, c1) => { gp.push(x0, y0, z0, x1, y1, z1); gc.push(...c0, ...(c1 || c0)); };
    const mul = (c, k) => [c[0] * k, c[1] * k, c[2] * k];
    /* stems (the reference's pins): only the trades that moved 1.5R or more stand on one; height = |R| */
    for (const d of dots) {
      if (Math.abs(d.tr.r) < 1.5) continue;
      const k = d.tr.src === 'backtest' ? 0.3 : 0.62;
      seg(d.x, L.yG, d.z, d.x, d.y - 0.03, d.z, mul(GREY, k * 0.3), mul(GREY, k));
    }
    /* the short grey strokes between the glyphs: a tail from a live / paper trade toward the bot's previous one, and a teal tail where
     * the backtest won twice in a row (a streak); every other pair stays bare, like the reference */
    for (let i = 1; i < dots.length; i++) {
      const a = dots[i - 1], b = dots[i];
      if (a.tr.bot !== b.tr.bot || (a.tr.src === 'backtest') !== (b.tr.src === 'backtest')) continue;
      const both = a.tr.win && b.tr.win, bt = a.tr.src === 'backtest';
      if (bt && !both) continue;
      const dx = a.x - b.x, dz = a.z - b.z, dl = Math.hypot(dx, dz), f = Math.min(1, (bt ? 0.17 : 0.3) / Math.max(1e-6, dl));
      const c = both ? [0.1, 0.62, 0.66] : [0.38, 0.4, 0.45], k = bt ? 0.55 : 1;
      seg(b.x, L.yG, b.z, b.x + dx * f, L.yG, b.z + dz * f, mul(c, k), mul(c, k * 0.12));
    }
    /* the ground grid under the swarm: a few faint rows across the diamond and the dim lines between the groups (wedge edges) */
    const inD = (x, z) => (z < F.zm ? (z - F.zt) / (F.zm - F.zt) : (F.zb - z) / (F.zb - F.zm)) - Math.abs(x) / F.hw;
    const ROW = [0.1, 0.035, 0.06], mg = 0.18;
    for (const f of lite ? [0.3, 0.62] : [0.22, 0.45, 0.68, 0.86]) {
      const z = F.zt + (F.zb - F.zt) * f, wz = (z < F.zm ? (z - F.zt) / (F.zm - F.zt) : (F.zb - z) / (F.zb - F.zm)) * F.hw + mg * 0.6;
      seg(-wz, L.yG, z, 0, L.yG, z, [0, 0, 0], ROW); seg(0, L.yG, z, wz, L.yG, z, ROW, [0, 0, 0]);
    }
    for (const a of M.cuts.map((k) => (k > 0 && k < dots.length ? (dots[k - 1].a + dots[k].a) / 2 : null)).filter((x) => x != null)) {
      const sx = Math.sin(a), sz = Math.cos(a), CS = 24, L1 = (F.zb - F.ax + 0.4) / Math.max(0.3, sz);
      for (let s = 0; s < CS; s++) {
        const l0 = (L1 * s) / CS, l1 = (L1 * (s + 1)) / CS, x0 = sx * l0, z0 = F.ax + sz * l0, x1 = sx * l1, z1 = F.ax + sz * l1;
        if (inD(x0, z0) < -0.04 || inD(x1, z1) < -0.04) continue;
        const k0 = 0.22 * (1 - s / CS), k1 = 0.22 * (1 - (s + 1) / CS);
        seg(x0, L.yG, z0, x1, L.yG, z1, mul([0.9, 0.16, 0.32], k0), mul([0.9, 0.16, 0.32], k1));
      }
    }
    const ground = H.lines(new Float32Array(gp), new Float32Array(gc), { opacity: 1 }); G.add(ground);
    ground.material.opacity = 0;

    /* ---------------------------------------------------------------- 4. the glyphs (one per trade) + node sparks */
    const n = dots.length, gpos = new Float32Array(Math.max(1, n) * 3), gcol = new Float32Array(Math.max(1, n) * 3), gsz = new Float32Array(Math.max(1, n)), gd = new Float32Array(Math.max(1, n) * 4);
    /* the reference's field is mostly grey glyphs with white / pink / red accents: the backtest is the grey crowd (muted white = won,
     * muted red = lost), live + paper are the bright accents (white / pink won, red lost) */
    dots.forEach((d, i) => {
      const tr = d.tr, bt = tr.src === 'backtest';
      const c = bt ? (tr.win ? (tr.r >= 2 ? [0.8, 0.8, 0.84] : [0.6, 0.57, 0.62]) : tr.r < 0 ? [0.62, 0.17, 0.27] : [0.36, 0.36, 0.39])
        : tr.win ? (tr.r >= 2 ? WHITE : PINK) : tr.r < 0 ? RED : GREY;
      const k = bt ? 0.82 : 1.25;
      gpos.set([d.x, d.y, d.z], i * 3); gcol.set(mul(c, k), i * 3);
      gsz[i] = (bt ? 5.2 : 7.4) * gk * (0.84 + 0.16 * Math.sqrt(Math.min(8.5, Math.abs(tr.r))));
      gd.set([tr.tau, tr.P, tr.src === 'live' && tr.acct != null ? 0.78 : 0.55, (i * 0.618) % 1], i * 4);
    });
    const glyphs = glyphPoints(THREE, H, U, gpos, gcol, gsz, gd); G.add(glyphs); mats.push(glyphs.material);
    const sp = [], sc = [];
    M.accts.forEach((a, i) => { const p = accP(i); sp.push(p.x, p.y, p.z); sc.push(1, 0.3, 0.45); });
    M.bots.forEach((b, i) => { const p = botBus(i); sp.push(p.x, p.y, p.z); sc.push(1, 0.42, 0.55); });
    const sparks = H.points(new Float32Array(sp.length ? sp : [0, 0, 0]), new Float32Array(sc.length ? sc : [0, 0, 0]), 7, { opacity: 0 }); G.add(sparks);

    /* the newest live trade: a slow ring on its glyph ("now") */
    const newest = M.order.filter((x) => x.src === 'live').sort((a, b) => b.t - a.t)[0];
    const ring = new THREE.Sprite(new THREE.SpriteMaterial({ map: ringTex(THREE), color: 0xff4a74, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, opacity: 0 }));
    if (newest) { const d = dotOf.get(newest); ring.position.set(d.x, d.y, d.z); } else ring.visible = false;
    G.add(ring);

    /* ---------------------------------------------------------------- 5. the boxes and tags (canvas text on sprites) */
    const tags = [];
    const tag = (canvas, wx, x, y, z, delay, op = 1) => {
      const tex = new THREE.CanvasTexture(canvas); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; tex.minFilter = THREE.LinearMipmapLinearFilter;
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, depthTest: false, opacity: 0 }));
      s.scale.set(wx, (wx * canvas.height) / canvas.width, 1); s.renderOrder = 10; scene.add(s);
      const o = { s, x, y, z, delay, op }; tags.push(o); return o;
    };
    const price = D.price != null && isFinite(D.price) ? H.pts(D.price) : '—';
    tag(card({ w: 186, h: 50, title: `NQ  ${price}`, sub: M.n ? `${H.int(M.n)} trades · ${M.bots.length} bots · ${M.accts.length} accounts` : 'waiting for data',
      tabs: [['BACKTEST', M.src.backtest.n], ['PAPER', M.src.paper.n], ['LIVE', M.src.live.n]], on: 2 }), 2.55, 0, L.yRoot, L.zD, 0);
    M.bots.forEach((b, i) => {
      tag(card({ w: 98, h: 44, title: b.label, sub: `${H.int(b.n)} trades · ${b.n ? Math.round((100 * b.win) / b.n) : 0}% won`,
        value: b.live ? `live ${rTxt(b.liveR)}` : `backtest ${rTxt(b.btR)}`, tone: b.live ? (b.liveR >= 0 ? 'up' : 'down') : '' }), 1.36, botX(i), L.yBot, L.zD, 0.22 + 0.06 * i);
    });
    M.accts.forEach((a, i) => {
      const acc = matchAcct(D.accounts, a), v = acc && isFinite(acc.profit) ? H.usd(acc.profit, acc.kind !== 'funded') : `${a.n} live`;
      tag(mini(a.name.toUpperCase(), v, acc ? ((acc.profit || 0) >= 0 ? 'up' : 'down') : ''), 1.02, accX(i), L.yBus - 0.3, L.zD, 0.4 + 0.05 * i);
    });
    /* the wing tags (the reference's cyan tag left, red tag right): each bot's backtest wing */
    M.bots.forEach((b, i) => {
      const wing = dots.filter((d) => d.tr.bi === i && d.tr.src === 'backtest');
      if (!wing.length) return;
      /* like the reference: cyan on the left at the widest row, red on the right below it (on the wing's nearest glyph), so the two
       * live-trade labels in the middle band stay clear of them */
      const want = i === 0 ? [-F.hw * 0.6, F.zm + 0.05] : [F.hw * 0.42, F.zm + 0.85];
      const pick = wing.reduce((a, d) => (Math.hypot(d.x - want[0], d.z - want[1]) < Math.hypot(a.x - want[0], a.z - want[1]) ? d : a));
      const txt = `${b.short} BACKTEST ${b.bt.n} · ${b.bt.n ? Math.round((100 * b.bt.win) / b.bt.n) : 0}% WON`;
      tag(chip(txt, i === 0 ? 'cyan' : 'red'), i === 0 ? 1.55 : 1.62, pick.x, L.yG + 0.42, pick.z, 0.6 + 0.1 * i, 0.92);
    });

    /* ---------------------------------------------------------------- labels: best + worst live trade by booked $ */
    const LB = [];
    const liveT = M.order.filter((x) => x.src === 'live');
    if (liveT.length) {
      const best = liveT.reduce((a, b) => (b.usd > a.usd ? b : a)), worst = liveT.reduce((a, b) => (b.usd < a.usd ? b : a));
      /* both sit in the live strip down the middle: the best reads to the right, the worst to the left, clear of the wing tags */
      for (const [tr, cls, side] of [[best, '', 'right'], [worst, 'is-dim', 'left']]) {
        if (tr === worst && worst === best) continue;
        const d = dotOf.get(tr), txt = `${H.usd(tr.usd, true)} · ${rTxt(tr.r)} · ${dayWord(tr.day)}`;
        LB.push({ d, side, h: ctx.label(txt, { side, cls }) });
      }
    }
    for (const l of LB) l.h.show(false);

    /* ---------------------------------------------------------------- camera + wide screens */
    let kx = 1, W0 = ctx.w;
    const PV = new THREE.Vector3();
    const EYE = new THREE.Vector3(0, 9.7, 9.1), TGT = new THREE.Vector3(0, 3.05, -1.0);
    function layout(w, h) {
      U.uRes.value.set(w, h); W0 = w;
      kx = Math.max(1, Math.min(1.4, w / h / 0.62));   // the reference's diamond proportions on wide screens
      G.scale.x = kx;
      for (const o of tags) o.s.position.set(o.x * kx, o.y, o.z);
    }
    layout(ctx.w, ctx.h);

    return {
      scene, camera, bloom: { strength: 1.0, radius: 0.5, threshold: 0.2 },
      resize(w, h) { layout(w, h); },
      dispose() { for (const m of mats) H._px.delete(m); },
      update(t) {
        U.uT.value = t; U.uIn.value = H.smooth(0, 0.9, t);
        hairs.material.uniforms.uReveal.value = H.easeOut(t / 0.75);
        fans.material.uniforms.uReveal.value = H.easeOut((t - 0.35) / 0.6);
        ground.material.opacity = 0.9 * H.smooth(0.15, 0.8, t);
        sparks.material.uniforms.uOpacity.value = H.smooth(0.3, 0.7, t) * (0.85 + 0.15 * Math.sin(t * 3.1));
        for (const o of tags) o.s.material.opacity = o.op * H.smooth(o.delay, o.delay + 0.3, t);
        if (newest) { const k = (t * 0.55) % 1; ring.material.opacity = 0.9 * (1 - k) * H.smooth(0.6, 1.0, t); const s = 0.12 + 0.55 * k; ring.scale.set(s, s, 1); }
        /* the drift: a slow sway and push-in around the tree */
        const sw = Math.sin(t * 0.17), sv = Math.sin(t * 0.11 + 1.3), push = 1 - 0.045 * H.easeInOut(t / 7);
        camera.position.set(EYE.x + 0.55 * sw, TGT.y + (EYE.y - TGT.y) * push + 0.12 * sv, TGT.z + (EYE.z - TGT.z) * push);
        camera.lookAt(TGT.x + 0.12 * sw, TGT.y, TGT.z); camera.updateMatrixWorld();
        /* a label reads to its own side unless it would run off the screen there (~180 px of text): then it flips */
        for (const l of LB) {
          l.h.v.set(l.d.x * kx, l.d.y + 0.03, l.d.z); l.h.show(t > 0.9);
          const sx = (PV.copy(l.h.v).project(camera).x + 1) * 0.5 * W0;
          const left = l.side === 'left' ? sx > 186 : sx > W0 - 186;
          if (l.left !== left) { l.left = left; l.h.el.classList.toggle('is-left', left); }
        }
      },
    };
  },
};

/* ------------------------------------------------------------------------------------------------ data */
/* the trades as the tree holds them: [{ src, bot, bi, acct (index into accts or null), r, usd, day, t, win }], bots, accounts, totals */
function model(D, H) {
  const T = D && D.trades && Array.isArray(D.trades.trades) ? D.trades.trades : [];
  const AC = D && D.trades && D.trades.accts && typeof D.trades.accts === 'object' ? D.trades.accts : {};
  const hid = (x) => H.hidden(x);
  const rows = [];
  for (const x of T) {
    if (!x || hid(x.bot) || hid(x.id) || hid(x.acct) || hid(x.ak)) continue;
    const m = /^(live|paper|backtest)\./.exec(String(x.id || '')), src = m ? m[1] : /^(live|paper|backtest)$/.test(x.src) ? x.src : null;
    const r = +x.r, bot = String(x.bot || '').toUpperCase();
    if (!src || !bot || !isFinite(r)) continue;
    rows.push({ src, bot, r, usd: isFinite(+x.usd) ? +x.usd : 0, day: x.day, t: +x.t || 0, ak: x.ak ? String(x.ak) : null, an: x.an, win: r > 0 });
  }
  /* bots: LIT (Zlarior) first, then ATLAS, then any other shown bot */
  const RANK = (b) => (b === 'LIT' ? 0 : b === 'ATLAS' ? 1 : 2);
  const botNames = [...new Set(rows.map((x) => x.bot))].sort((a, b) => RANK(a) - RANK(b) || a.localeCompare(b));
  const zl = (D && D.botName) || 'Zlarior';
  const bots = botNames.map((b) => ({ id: b, label: b === 'LIT' ? `${zl.toUpperCase()} · LIT` : b, short: b === 'LIT' ? 'LIT' : b, n: 0, win: 0, live: 0, liveR: 0, btR: 0, bt: { n: 0, win: 0 } }));
  /* accounts: the file's own list (name + home bot), then any account a live trade names */
  const accts = [];
  const seen = new Map();
  const addAcct = (k, name, bot) => { if (!k || seen.has(k) || hid(k) || hid(name)) return; seen.set(k, accts.length); accts.push({ k, name: String(name || k).slice(0, 24), bot: String(bot || '').toUpperCase(), from: '', n: 0 }); };
  for (const [k, a] of Object.entries(AC)) if (a) { addAcct(k, a.name, a.bot); const o = accts[seen.get(k)]; if (o) o.from = String(a.from || ''); }
  for (const x of rows) if (x.src === 'live' && x.ak) addAcct(x.ak, x.an, x.bot);
  const keep = new Set(rows.filter((x) => x.src === 'live' && x.ak).map((x) => x.ak));
  const shown = accts.filter((a) => keep.has(a.k)).sort((a, b) => RANK(a.bot) - RANK(b.bot) || a.from.localeCompare(b.from) || a.name.localeCompare(b.name));
  const ai = new Map(shown.map((a, i) => [a.k, i]));
  for (const x of rows) {
    x.bi = botNames.indexOf(x.bot); x.acct = x.src === 'live' && x.ak && ai.has(x.ak) ? ai.get(x.ak) : null;
    const b = bots[x.bi]; b.n++; if (x.win) b.win++;
    if (x.src === 'live') { b.live++; b.liveR += x.r; if (x.acct != null) shown[x.acct].n++; }
    if (x.src === 'backtest') { b.btR += x.r; b.bt.n++; if (x.win) b.bt.win++; }
  }
  /* left to right: first bot's backtest (oldest at the tip) -> its paper -> its live (by account) -> the other bots' live -> their
   * backtest (newest first, oldest at the far tip). The newest trades meet in the middle. */
  const by = (f) => rows.filter(f);
  const acctOrd = (a, b) => (a.acct == null ? -1 : a.acct) - (b.acct == null ? -1 : b.acct) || a.t - b.t;
  const order = [], cuts = [];
  const put = (list) => { if (list.length) { if (order.length) cuts.push(order.length); order.push(...list); } };
  if (botNames.length) {
    put(by((x) => x.bi === 0 && x.src === 'backtest').sort((a, b) => a.t - b.t));
    put([...by((x) => x.bi === 0 && x.src === 'paper').sort((a, b) => a.t - b.t), ...by((x) => x.bi === 0 && x.src === 'live').sort(acctOrd)]);
    for (let i = 1; i < botNames.length; i++) put(by((x) => x.bi === i && x.src !== 'backtest').sort(acctOrd));
    for (let i = botNames.length - 1; i >= 1; i--) put(by((x) => x.bi === i && x.src === 'backtest').sort((a, b) => b.t - a.t));
  }
  order.forEach((x, i) => { x.i = i; });
  const src = {};
  for (const s of ['live', 'paper', 'backtest']) {
    const l = rows.filter((x) => x.src === s);
    src[s] = { n: l.length, win: l.filter((x) => x.win).length, usd: l.reduce((a, x) => a + x.usd, 0), r: l.reduce((a, x) => a + x.r, 0) };
  }
  return { n: order.length, order, bots, accts: shown, src, cuts };
}

/* the PC's account for a trades.json account, by name only (50K / Rapid / ATLAS / #2 must all agree; a tie = no match) */
function matchAcct(list, a) {
  if (!Array.isArray(list) || !list.length) return null;
  const f = (s) => { s = String(s || ''); return [/50\s*k/i.test(s), /rapid/i.test(s), /atlas/i.test(s), /#\s*2/.test(s)].map(Number).join(''); };
  const want = f(a.name), hit = list.filter((x) => x && f(x.name) === want);
  return hit.length === 1 ? hit[0] : null;
}

/* the diamond lattice (a staggered grid on the ground, slightly jittered like the reference's swarm): the n slots deepest inside the
 * diamond, sorted left to right by their angle seen from the apex behind the top tip */
function fieldSlots(n, F, rnd) {
  if (!n) return [];
  const area = F.hw * (F.zb - F.zt);
  let dx = Math.sqrt(area / (n * 1.1 * 1.35)), out = [];
  for (let tries = 0; tries < 12; tries++, dx *= 0.93) {
    const dz = dx * 1.35; out = [];
    for (let r = 0, z = F.zt + dz * 0.5; z < F.zb; r++, z += dz) {
      const wz = z < F.zm ? (z - F.zt) / (F.zm - F.zt) : (F.zb - z) / (F.zb - F.zm);
      for (let x = -F.hw - dx + (r % 2) * dx * 0.5; x <= F.hw + dx; x += dx) {
        const jx = x + (rnd() - 0.5) * dx * 0.34, jz = z + (rnd() - 0.5) * dz * 0.3, d = wz - Math.abs(jx) / F.hw;
        if (d > -0.02) out.push({ x: jx, z: jz, d });
      }
    }
    if (out.length >= n) break;
  }
  while (out.length < n) out.push({ x: 0, z: F.zm, d: -1 });            // never short of a slot (a huge file packs the middle)
  const pick = out.sort((p, q) => q.d - p.d).slice(0, n);
  for (const p of pick) p.a = Math.atan2(p.x, p.z - F.ax);
  return pick.sort((p, q) => p.a - q.a);
}

/* ------------------------------------------------------------------------------------------------ drawing */
/* fat lines: one quad per segment, width in css px in the vertex shader (crisp on any dpr); attributes per vertex */
function fatBuf(cap) {
  const V = cap * 4, P = new Float32Array(V * 3), O = new Float32Array(V * 3), S = new Float32Array(V * 2), K = new Float32Array(V), C = new Float32Array(V * 3), Dd = new Float32Array(V * 4), I = new Uint32Array(cap * 6);
  let n = 0;
  return {
    push(ax, ay, az, bx, by, bz, k0, k1, c, bright, tau, per, kind) {
      if (n >= cap) return;
      const v = n * 4;
      for (let j = 0; j < 4; j++) {
        const atB = j >= 2, o = v + j;
        P[o * 3] = atB ? bx : ax; P[o * 3 + 1] = atB ? by : ay; P[o * 3 + 2] = atB ? bz : az;
        O[o * 3] = atB ? ax : bx; O[o * 3 + 1] = atB ? ay : by; O[o * 3 + 2] = atB ? az : bz;
        S[o * 2] = j & 1 ? 1 : -1; S[o * 2 + 1] = atB ? 1 : 0; K[o] = atB ? k1 : k0;
        C[o * 3] = c[0]; C[o * 3 + 1] = c[1]; C[o * 3 + 2] = c[2];
        Dd[o * 4] = bright; Dd[o * 4 + 1] = tau; Dd[o * 4 + 2] = per; Dd[o * 4 + 3] = kind;
      }
      I.set([v, v + 1, v + 2, v + 1, v + 3, v + 2], n * 6); n++;
    },
    geo(THREE) {
      const g = new THREE.BufferGeometry(), v = n * 4;
      g.setAttribute('position', new THREE.BufferAttribute(P.subarray(0, v * 3), 3)); g.setAttribute('aO', new THREE.BufferAttribute(O.subarray(0, v * 3), 3));
      g.setAttribute('aS', new THREE.BufferAttribute(S.subarray(0, v * 2), 2)); g.setAttribute('aK', new THREE.BufferAttribute(K.subarray(0, v), 1));
      g.setAttribute('aC', new THREE.BufferAttribute(C.subarray(0, v * 3), 3)); g.setAttribute('aD', new THREE.BufferAttribute(Dd.subarray(0, v * 4), 4));
      g.setIndex(new THREE.BufferAttribute(I.subarray(0, n * 6), 1)); return g;
    },
  };
}
/* kind 'hair': the bundles (aD.w 0 = NQ->bot hair, 1 = bot->account hair, 2 = static bus); a trade's light runs down it at its replay time.
 * kind 'fan': a fan line drawn from its node to the glyph when its trade replays (aD.w = when the light leaves the node). */
function fatMat(THREE, U, kind, w) {
  const vs = `attribute vec3 aO; attribute vec2 aS; attribute float aK; attribute vec3 aC; attribute vec4 aD;
    uniform vec2 uRes; uniform float uW; varying float vK; varying float vS; varying vec3 vC; varying vec4 vD;
    void main(){ vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.), o = projectionMatrix * modelViewMatrix * vec4(aO, 1.);
      vec2 d = (o.xy / o.w - p.xy / p.w) * uRes; if (aS.y > .5) d = -d; float l = length(d); d = l > 1e-5 ? d / l : vec2(1., 0.);
      p.xy += vec2(-d.y, d.x) * aS.x * uW * 2. / uRes * p.w; gl_Position = p; vK = aK; vS = aS.x; vC = aC; vD = aD; }`;
  const fsHair = `uniform float uT; uniform float uReveal; uniform float uIn; varying float vK; varying float vS; varying vec3 vC; varying vec4 vD;
    void main(){ if (vK > uReveal) discard; float edge = 1. - smoothstep(.35, 1., abs(vS));
      float a = vD.x;
      if (vD.w < 1.5) { float ph = mod(uT - vD.y, max(.01, vD.z)); float s = vD.w < .5 ? 0. : .5, dur = vD.w < .5 ? .5 : .28;
        float h = (ph - s) / dur; float e = (vK - h) * 9.; a += exp(-e * e) * step(-.2, h) * step(h, 1.2) * 1.7; }
      a *= edge * mix(.55, 1., uIn); gl_FragColor = vec4(vC * a, a); }`;
  const fsFan = `uniform float uT; uniform float uReveal; uniform float uIn; varying float vK; varying float vS; varying vec3 vC; varying vec4 vD;
    void main(){ float edge = 1. - smoothstep(.35, 1., abs(vS)); float ph = mod(uT - vD.y, max(.01, vD.z)) - vD.w;
      float h = ph / .6, on = step(0., ph) * step(vK, h);
      float glow = on * (h < 1. ? 1. : exp(-(ph - .6) / 2.4));
      float e = (vK - h) * 10.; float head = exp(-e * e) * step(0., ph) * step(h, 1.15);
      float base = vD.x * step(vK, uReveal) * mix(1.15, .55, vK);
      float a = (base + glow * .55 * mix(1.1, .5, vK) + head * 1.6) * edge;
      gl_FragColor = vec4(vC * a, a); }`;
  return new THREE.ShaderMaterial({
    uniforms: { uT: U.uT, uRes: U.uRes, uIn: U.uIn, uW: { value: w }, uReveal: { value: 0 } },
    vertexShader: vs, fragmentShader: kind === 'fan' ? fsFan : fsHair,
    transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
  });
}

/* the trade glyphs: a little rounded head with two eyes (the reference's swarm icons), flashing when the trade's light arrives */
function glyphPoints(THREE, H, U, pos, col, size, dat) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aC', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aSz', new THREE.BufferAttribute(size, 1)); g.setAttribute('aD', new THREE.BufferAttribute(dat, 4));
  const m = new THREE.ShaderMaterial({
    uniforms: { uT: U.uT, uIn: U.uIn, uPx: { value: 1 } },
    vertexShader: `attribute vec3 aC; attribute float aSz; attribute vec4 aD; uniform float uT; uniform float uIn; uniform float uPx;
      varying vec3 vC; varying float vF; varying float vA;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv;
        float ph = mod(uT - aD.x, max(.01, aD.y)) - aD.z - .6; float f = step(0., ph) * exp(-ph / .45);
        float pop = clamp((uT - .2 - aD.w * .7) / .25, 0., 1.);
        vF = f; vA = pop; vC = aC;
        gl_PointSize = max(1., aSz * uPx * (12.5 / max(1., -mv.z)) * (1. + .7 * f) * mix(.4, 1., pop)); }`,
    fragmentShader: `varying vec3 vC; varying float vF; varying float vA;
      void main(){ vec2 p = gl_PointCoord * 2. - 1.; p.y = -p.y;
        vec2 q = abs(p - vec2(0., .02)); float d = pow(pow(q.x, 3.) + pow(q.y * 1.15, 3.), 1. / 3.);
        float body = 1. - smoothstep(.62, .8, d);
        float eye = 1. - smoothstep(.1, .19, length(vec2(abs(p.x) - .27, p.y - .06)));
        float mouth = (1. - smoothstep(.04, .1, abs(p.y + .3))) * step(abs(p.x), .2);
        float a = body * (1. - .82 * max(eye, mouth * .7));
        float halo = exp(-dot(p, p) * 2.6) * vF * .9;
        vec3 c = vC * (1. + vF * 1.4) + vec3(1., .5, .65) * vF * .5;
        float al = (a + halo) * vA; gl_FragColor = vec4(c * al, al); }`,
    transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
  });
  H._px.add(m);
  const p = new THREE.Points(g, m); p.frustumCulled = false; return p;
}

let _ring = null;
function ringTex(THREE) {
  if (_ring) return _ring;
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  g.strokeStyle = 'rgba(255,255,255,.95)'; g.lineWidth = 5; g.beginPath(); g.arc(64, 64, 52, 0, Math.PI * 2); g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.25)'; g.lineWidth = 14; g.beginPath(); g.arc(64, 64, 52, 0, Math.PI * 2); g.stroke();
  _ring = new THREE.CanvasTexture(c); return _ring;
}

/* the boxes: dark card, red hairline border, red title, grey line, white value or a row of tabs (one lit, like the reference) */
function card(o) {
  const S = 3, c = document.createElement('canvas'); c.width = o.w * S; c.height = o.h * S;
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle'; g.textAlign = 'center';
  g.fillStyle = 'rgba(12,4,7,.88)'; g.fillRect(0, 0, o.w, o.h);
  g.strokeStyle = 'rgba(255,48,92,.8)'; g.lineWidth = 0.8; g.strokeRect(0.5, 0.5, o.w - 1, o.h - 1);
  g.fillStyle = 'rgba(255,48,92,.9)'; g.fillRect(0, 0, 3, 1); g.fillRect(o.w - 3, o.h - 1, 3, 1);
  const cx = o.w / 2;
  g.font = `700 8.6px ${MONO}`; g.fillStyle = '#ff3d68'; g.fillText(fit(g, o.title, o.w - 8), cx, 9.5);
  g.font = `500 6.4px ${MONO}`; g.fillStyle = '#8c8c92'; g.fillText(fit(g, o.sub || '', o.w - 8), cx, 20);
  if (o.tabs) {
    const n = o.tabs.length, tw = (o.w - 16) / n;
    o.tabs.forEach(([k, v], i) => {
      const x = 8 + i * tw, on = i === o.on;
      g.fillStyle = on ? '#ff2d5a' : 'rgba(255,255,255,.06)'; g.fillRect(x + 2, 29, tw - 4, 13);
      g.strokeStyle = on ? '#ff2d5a' : 'rgba(255,255,255,.14)'; g.lineWidth = 0.6; g.strokeRect(x + 2.3, 29.3, tw - 4.6, 12.4);
      g.font = `600 6px ${MONO}`; g.fillStyle = on ? '#fff' : '#9a9aa0'; g.fillText(fit(g, `${k} ${v}`, tw - 6), x + tw / 2, 35.8);
    });
  } else if (o.value) {
    g.font = `700 8.4px ${MONO}`; g.fillStyle = o.tone === 'up' ? '#7dffb8' : o.tone === 'down' ? '#ff6b86' : '#f4f6f8'; g.fillText(fit(g, o.value, o.w - 8), cx, 32.5);
  }
  return c;
}
function mini(name, value, tone) {
  const S = 3, w = 92, h = 26, c = document.createElement('canvas'); c.width = w * S; c.height = h * S;
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle'; g.textAlign = 'center';
  g.font = `600 8.6px ${MONO}`; g.fillStyle = '#c4c4ca'; g.fillText(fit(g, name, w - 2), w / 2, 6.5);
  g.font = `700 9.4px ${MONO}`; g.fillStyle = tone === 'up' ? '#7dffb8' : tone === 'down' ? '#ff6b86' : '#f4f6f8'; g.fillText(fit(g, value, w - 2), w / 2, 18.5);
  return c;
}
function chip(text, kind) {
  const S = 3, c = document.createElement('canvas'), g0 = c.getContext('2d'); g0.font = `700 6.4px ${MONO}`;
  const w = Math.ceil(g0.measureText(text).width + 12), h = 12; c.width = w * S; c.height = h * S;
  const g = c.getContext('2d'); g.scale(S, S); g.textBaseline = 'middle';
  if (kind === 'cyan') { g.fillStyle = 'rgba(6,30,36,.9)'; g.fillRect(0, 0, w, h); g.strokeStyle = 'rgba(56,232,255,.85)'; g.lineWidth = 0.8; g.strokeRect(0.5, 0.5, w - 1, h - 1); g.fillStyle = '#8ff3ff'; }
  else { g.fillStyle = 'rgba(232,30,72,.92)'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; }
  g.font = `700 6.4px ${MONO}`; g.fillText(text, 6, h / 2 + 0.4);
  return c;
}
function fit(g, s, maxW) { s = String(s); if (g.measureText(s).width <= maxW) return s; while (s.length > 1 && g.measureText(s + '…').width > maxW) s = s.slice(0, -1); return s + '…'; }
