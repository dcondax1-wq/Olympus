/* The front line, part 4: the page. Clock, camera, fingers, words. look.set(state), look.setDay(day or shared feed) */
(function () {
  'use strict';
  const M = FrontModel, I = FrontInk, { clamp, mix, f0, f2, px, hm, cap } = M, $ = (i) => document.getElementById(i), qs = new URLSearchParams(location.search);
  const P = PLANNER.open(FRONT_PLANS.doc, FRONT_PLANS.state), DAYS = Object.keys(FRONT_DATA).sort(), cache = {}, reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const ground = new FrontGround($('gl')), ink = $('ink').getContext('2d'), ropeC = $('rope').getContext('2d'), mini = $('mini').getContext('2d');
  let day, T, play = false, tour = null, follow = true, mode = 'hours', raf = 0, lastMs = 0, dirty = true, dpr = Math.min(2, devicePixelRatio || 1), gq = 1, slow = 0;
  const L = {}, cam = { right: 0, kx: .02, lo: 0, hi: 1, sy: 1, dy: 0, snap: true }, fx = { hit: null, planUid: null, planMs: 0, closedMs: -1e9, n: 0, rope: [0, 0, 0] }, ui = { pick: null, read: null, info: null, more: false, html: '' };
  const still = qs.get('s') === 'still' || qs.has('still') || reduce, badge = P.badge(Date.now() / 1000);

  function size() {
    const r = $('map').getBoundingClientRect(), w = $('war').getBoundingClientRect(), k = $('seek').getBoundingClientRect(), fit = (c, x, y) => { c.canvas.width = Math.round(x * dpr); c.canvas.height = Math.round(y * dpr); c.setTransform(dpr, 0, 0, dpr, 0, 0); }, big = r.width > 700;
    Object.assign(L, { W: r.width, H: r.height, xR: r.width - (big ? 66 : 56), top: 4, bot: r.height - 104, shelf: big ? 96 : 38 }); L.s0 = L.bot + 6; L.s1 = L.s0 + 54; L.c0 = L.s1 + 3; fit(ink, r.width, r.height);
    const cs = getComputedStyle($('war')); L.rw = w.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight); L.rh = w.height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom); fit(ropeC, L.rw, L.rh); L.mw = k.width; L.mh = k.height; fit(mini, L.mw, L.mh); cam.snap = true; need();
  }
  function setDay(d) {
    day = typeof d === 'string' ? cache[d] || (cache[d] = new M.Day(FRONT_DATA[d], P)) : new M.Day(d, d.bars && d.mock ? P : null); ground.load(day); fx.n = -1; ui.pick = ui.read = ui.info = null; day.moments = moments(); $('dayn').textContent = M.date(day.day).slice(0, 3) + ' ' + day.day.slice(8).replace(/^0/, ''); T = day.t1; cam.snap = true; follow = true; cam.sy = 1; cam.dy = 0; words(); need();
  }
  /** when something happens that day: a wall breaks after the bell, a plan starts or ends */
  function moments() { const X = []; for (const l of day.levels) if (l.taken && l.taken >= day.open - 60) X.push(l.taken); for (const p of day.plans(day.t1)) if (p.on != null) X.push(p.on - 420, p.on, p.end || p.on); return X.sort((a, b) => a - b); }
  const startT = () => { const f = day.plans(day.t1).filter((p) => p.on != null).map((p) => p.on - 2700); return Math.min(day.open + 60, ...f); };

  // ---- which plan leads
  function planSet() {
    const end = T >= day.t1 - 1, nx = end ? day.next() : null, late = nx && nx.day > day.day && day.day === DAYS[DAYS.length - 1];
    if (late) return { list: nx.mock.filter((m) => m.alive), nx };
    return { list: day.plans(T).filter((p) => p.alive || (p.on != null && T - p.end < 2400)), nx: null };
  }
  function lead(set) {
    const last = day.at(T).last; let best = null, bs = -1; for (const p of set.list) { if (ui.pick === p.uid) return p; const g = Math.abs(p.px - last); let q = p.state === 'on' ? 9 : !p.alive ? 7 : (p.ready ? 2 : 0) + (/swept|signal/.test(p.code) ? 3 : 0) + 60 / (60 + g); if (q > bs) { bs = q; best = p; } } return best;
  }

  // ---- camera
  const spanFor = (m) => m === 'day' ? day.t1 - day.t0 : m === 'close' ? 300 * Math.max(2.6, (L.xR - 60) / 98) : clamp(day.flow0 != null && T > day.flow0 ? T - day.flow0 + 2100 : 1e9, 300 * (L.W > 700 ? 36 : 16), 300 * (L.W > 700 ? 78 : 39));
  function future(focus) { return mode === 'close' ? L.shelf + 6 : focus && (focus.alive || T - focus.end < 2400) ? L.shelf + (L.W > 700 ? 190 : 74) : L.shelf + 16; }
  function setMode(m, quick) { mode = m; follow = true; cam.sy = 1; cam.dy = 0; cam.kxTo = null; if (quick) cam.snap = true; marks(); need(); }
  function marks() { for (const b of $('zoom').children) { const on = b.dataset.z === mode; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); } }
  function camera(dt, focus) {
    const k = cam.snap ? 1 : 1 - Math.exp(-dt * 5), st = day.at(T); if (follow) { cam.fut = cam.snap || cam.fut == null ? future(focus) : mix(cam.fut, future(focus), k); const kx = (L.xR - cam.fut - 6) / spanFor(mode); cam.off = Math.abs(cam.kx / kx - 1) > .002 && k < 1; cam.kx = Math.exp(mix(Math.log(cam.kx), Math.log(kx), k)); cam.right = st.lastT + cam.fut / cam.kx; }
    const kx = cam.kx, t0 = cam.right - L.xR / kx, bw5 = 300 * kx, tf = bw5 >= 4.2 ? 5 : bw5 * 3 >= 4.6 ? 15 : 60, G = day.group(T, tf); let lo = 1e9, hi = -1e9; for (const b of G) if (b.t + tf * 60 > t0 && b.t < cam.right) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); }
    if (lo > hi) { lo = cam.lo; hi = cam.hi; } else { const r = Math.max(hi - lo, 24); if (focus && focus.alive && focus.ready && mode !== 'close' && cam.right > st.lastT) { const c = (st.last + (lo + hi) / 2) / 2, m = r * (mode === 'close' ? .2 : .75); for (const p of [focus.stop, focus.target, focus.entry]) { lo = Math.min(lo, Math.max(p, lo - m)); hi = Math.max(hi, Math.min(p, hi + m)); } }
      const H = L.bot - L.top, pad = (hi - lo) * 38 / Math.max(60, H - 76); lo -= pad; hi += pad; }
    cam.lo = mix(cam.lo, lo, k); cam.hi = mix(cam.hi, hi, k); const moving = Math.abs(cam.lo - lo) + Math.abs(cam.hi - hi) > .15 || (follow && cam.off) || (follow && Math.abs(cam.fut - future(focus)) > .3);
    const mid = (cam.lo + cam.hi) / 2 + cam.dy, half = (cam.hi - cam.lo) / 2 / cam.sy, top = mid + half, ky = (L.bot - L.top) / (2 * half); cam.snap = false;
    return { G, tf, moving, V: { t0, kx, ky, top, x: (t) => (t - t0) * kx, y: (p) => L.top + (top - p) * ky, t: (x) => t0 + x / kx, p: (y) => top - (y - L.top) / ky, brick: ((-t0 * kx) % 13 + 13) % 13 } };
  }

  // ---- one picture
  function frame(ms) {
    raf = 0; const dt = Math.min(.05, (ms - (lastMs || ms)) / 1000); lastMs = ms; if (document.hidden) { lastMs = 0; return; }
    let live = clock(dt, ms); const st = day.at(T), set = planSet(), focus = lead(set), now = still ? 1e12 : ms;
    if (fx.n !== st.n) { if (fx.n === st.n - 1 && play) fx.closedMs = ms; fx.n = st.n; fx.closedT = st.n ? day.bars[st.n - 1].t : 0; words(focus, set); }
    if ((focus && focus.uid + focus.state) !== fx.planUid) { const fresh = !fx.planUid || !focus || fx.planUid.indexOf(focus.uid) !== 0; fx.planUid = focus ? focus.uid + focus.state : null; if (fresh) fx.planMs = ms; words(focus, set); }
    if (play && ms - (fx.nowMs || 0) > 300) { fx.nowMs = ms; const t = day.now(T); if (fx.now !== t) $('now').textContent = fx.now = t; }
    const C = camera(dt, focus), V = C.V, e3 = (x) => 1 - Math.pow(1 - clamp(x, 0, 1), 3), pin = still ? 1 : e3((ms - fx.planMs) / 1000), gr = still ? 1 : e3((ms - fx.closedMs) / 420), prof = day.profile(T), flow = !!prof.tot;
    const step = I.nice(Math.max(8, ground.peak / 30)), E = edges(C.G, st, C.tf); let hit = null; if (fx.hit) { const k = (ms - fx.hit.ms) / 1300; if (k >= 1) fx.hit = null; else { hit = [V.x(fx.hit.t), V.y(fx.hit.px), k, fx.hit.up ? 2 : 1]; live = true; } }
    const bw = C.tf * 60 * V.kx; ground.draw({ W: L.W, H: L.H, dpr: dpr * gq, slot0: (V.t0 - day.t0) / 300, x0: 0, slotPx: 300 * V.kx, pTop: V.top, yTop: L.top, perPx: 1 / V.ky, top: L.top, bot: L.bot, right: L.xR, step, now: (st.lastT - day.t0) / 300, closed: st.n ? (day.bars[st.n - 1].t - day.t0) / 300 + 1 : 0, edges: E, dim: bw >= 76 ? .38 : 1, hit });
    const s = { L, day, T, V, st, tf: C.tf, G: C.G, walls: day.walls(T), focus, fair: day.fairAt(T), prof, flow, step, planIn: pin, read: ui.read, grow: (b) => (fx.closedT >= b.t && fx.closedT < b.t + C.tf * 60 ? (C.tf === 5 ? gr : 1) : 1) };
    I.ink(ink, s); shot = s; const tg = day.tug(T), tt = [tg.bar, tg.hour, tg.day]; I.rope(ropeC, L.rw, L.rh, [{ name: 'Last bar', v: tt[0], k: .4 + .6 * gr }, { name: L.rw > 330 ? 'This hour' : 'This hour', v: tt[1], k: 1 }, { name: 'The day', v: tt[2], k: 1 }]); drawMini(st); head(st);
    dirty = false; if (live || C.moving || pin < 1 || gr < 1) need(); else lastMs = 0;
    if (dt > 0 && (play || tour)) { slow = slow * .95 + dt * 1000 * .05; if (slow > 24 && gq > .5) { gq = Math.max(.5, gq - .25); slow = 14; } }
  }
  let shot = null; const eb = {}; function edges(G, st, tf) { const n = day.slots; if (!eb.a || eb.a.length !== n * 4) eb.a = new Float32Array(n * 4); const A = eb.a; let j = 0, g = null; for (let i = 0; i < n; i++) { const t = day.t0 + i * 300; while (j < G.length && G[j].t <= t) g = G[j++]; if (!g) g = G[0]; if (!g) break; A[i * 4] = g.l; A[i * 4 + 1] = g.h; A[i * 4 + 2] = day.flow0 != null && t >= day.flow0 ? 1 : 0; } return A; }
  function need() { dirty = true; if (!raf) raf = requestAnimationFrame(frame); }

  // ---- the clock: the replay runs fast through quiet hours and slows down where something happens
  function clock(dt, ms) {
    if (tour && tour.wait) { if (ms > tour.wait) { tour.wait = 0; tour.from = T; tour.to = startT(); tour.ms = ms; } return true; }
    if (tour && tour.ms) { const k = clamp((ms - tour.ms) / 1700, 0, 1), e = k * k * (3 - 2 * k); T = mix(tour.from, tour.to, e); if (k >= 1) { tour.ms = 0; setPlay(true); } return true; }
    if (!play) return false; let near = 1e9; for (const m of day.moments) { const d = T - m; near = Math.min(near, d < 0 ? -d * .8 : d); }
    const base = T < day.open - 300 ? 2800 : 640, v = mix(190, base, clamp((near - 200) / 1500, 0, 1)); const t0 = T; T = Math.min(day.t1, T + v * dt);
    for (const w of day.levels) if (w.taken != null && w.taken + 30 > t0 && w.taken + 30 <= T && !w.dup) fx.hit = { t: w.taken, px: w.px, ms, up: w.side === 'above' };
    if (T >= day.t1) { setPlay(false); tour = null; } return true;
  }
  function setPlay(on) { play = on; $('play').classList.toggle('on', on); $('play').setAttribute('aria-label', on ? 'Pause' : 'Play the day'); need(); }
  function seek(t) { tour = null; T = clamp(t, day.t0 + 600, day.t1); fx.hit = null; follow = true; ui.read = ui.info = null; need(); }

  // ---- words
  let hk = ''; function head(st) { const a = f2(st.last), full = T >= day.t1, b = `${full ? 'NQ closed' : 'NQ replay'}, ${M.date(day.day)}, ${hm(st.lastT)} ET`; if (hk !== a + b) { hk = a + b; $('px').textContent = f2(Math.round(st.last * 4) / 4); $('sub').textContent = b; } }
  const SAY = { waiting: 'Waiting', close: 'Near', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'No trade' };
  const esc = (x) => String(x).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  function words(focus, set) {
    if (!set) { set = planSet(); focus = lead(set); } $('now').textContent = day.now(T); let h = '';
    if (ui.read) h = readHtml(ui.read.info, ui.read.px);
    else if (ui.info) h = ui.info;
    else if (focus) { const p = focus, n = set.list.length, o = p.odds; h = `<div class="t"><span class="st ${p.side} ${p.state}">${p.next ? new Date(set.nx.day + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' }) : SAY[p.state]}</span>ATLAS, ${p.dr > 0 ? 'buy' : 'sell'}${n > 1 ? `, ${set.list.indexOf(p) + 1} of ${n}` : ''}<i>${esc(badge)}</i></div><p>${esc(p.when)}</p>`;
      const rec = o ? (o.ok ? `Won ${o.won} of ${o.n}: ${Math.abs(Math.round(o.per1 * 100))} cents ${o.per1 < 0 ? 'lost' : 'made'} per $1 risked, after costs.` : o.text) : p.ready ? '' : p.alive ? 'The rules would skip it as it stands, so no roads are drawn.' : ''; h += `<small>${esc(rec)}</small>`; if (ui.more || L.W > 700) h += `<small>${p.stop != null && p.target != null ? `Stop ${M.pts(Math.abs(p.entry - p.stop))} points away, goal ${M.pts(Math.abs(p.target - p.entry))} points, for 1 micro. ` : ''}${p.hist ? esc(p.hist.note) : ''}</small>`; }
    else { const all = day.plans(T), c = all.filter((p) => p.state === 'cancelled'), d = all.filter((p) => p.usd != null).pop(); h = `<div class="t">ATLAS<i>${esc(badge)}</i></div><p>${d ? `${esc(cap(d.state))} ${d.usd < 0 ? '−' : '+'}$${f0(Math.abs(d.usd))} at ${hm(d.end)}. No new plan right now.` : c.length ? `No plan stands right now. ${c.length} set up so far, none passed the rules.` : 'No plan yet. ATLAS waits for price to reach a wall.'}</p>${c.length ? `<small>${esc(c[c.length - 1].when)}</small>` : ''}`; }
    if (L.W > 700 && !ui.read) h += wallList();
    if (h !== ui.html) { ui.html = h; $('plan').innerHTML = h; $('plan').classList.toggle('more', ui.more); }
  }
  function wallList() { const last = day.at(T).last, W = day.walls(T).filter((w) => w.side), pickW = (X) => X.filter((w, i) => i < 3 || (!w.taken && X.slice(3, i).filter((q) => !q.taken).length < 2)), a = pickW(W.filter((w) => w.px >= last).reverse()).reverse(), b = pickW(W.filter((w) => w.px < last)), row = (w) => `<tr class="${w.taken ? 'x' : ''}"><td>${esc(w.name)}</td><td>${px(w.px)}</td><td>${w.px >= last ? '+' : '−'}${f0(Math.abs(w.px - last))}</td><td>${w.taken ? 'broke ' + hm(w.taken) : w.held.length ? `held ${w.held.length}x` : 'not tested'}</td></tr>`;
    return `<table>${a.map(row).join('')}<tr class="n"><td>Price now</td><td>${px(Math.round(last * 4) / 4)}</td><td></td><td></td></tr>${b.map(row).join('')}</table>`; }
  function readHtml(i, p) {
    const b = i.b, q = (n, v, c) => `<div class="${c || ''}"><span>${n}</span><b>${v}</b></div>`; if (!b) return `<div class="t">${px(Math.round(p * 4) / 4)}<i>nothing traded here yet</i></div>${nearWords(i)}`;
    const t = shot.tf === 5 ? hm(b.t) : `${hm(b.t)}, ${shot.tf === 60 ? '1 hour' : '15 min'}`, pl = i.plans.filter((x) => x.alive && x.ready).sort((a, c) => Math.abs(a.px - p) - Math.abs(c.px - p))[0]; let say = '';
    if (pl) { const usd = (p - pl.entry) * pl.dr * 2, w = pl.dr > 0 ? 'buy' : 'sell'; say = `ATLAS then: ${w} ${px(pl.entry)}${pl.state === 'on' ? '' : ' if the wall turns it'}. Here that is ${usd < 0 ? '−' : '+'}$${f0(Math.abs(usd))}.`; } else say = 'ATLAS had no plan standing then.';
    return `<div class="t">${t}<i>at ${px(Math.round(p * 4) / 4)}: ${i.row ? `${f0(i.row[0])} bought, ${f0(i.row[1])} sold` : 'no trades'}</i></div><div class="r">${q('Open', px(b.o))}${q('High', px(b.h))}${q('Low', px(b.l))}${q('Close', px(b.c))}${b.b == null ? q('Volume', f0(b.v)) + q('Bought', 'not kept') + q('Sold', 'not kept') + q('Net', 'not kept') : q('Bought', f0(b.b), 'b') + q('Sold', f0(b.s), 's') + q('Net', (b.d > 0 ? '+' : b.d < 0 ? '−' : '') + f0(Math.abs(b.d)), b.d > 0 ? 'b' : 's') + q('Volume', f0(b.v))}</div><small>${nearWords(i)} ${esc(say)}</small>`; }
  const nearWords = (i) => i.near ? `${M.pts(Math.abs(i.near.g))} points ${i.near.g < 0 ? 'under' : 'over'} ${esc(M.low(i.near.w.name))}.` : '';
  function wallHtml(w) { const l = [w, ...w.also], h = w.held; return `<div class="t">${esc(l.map((x) => x.name).join(', '))}<i>${px(w.px)}</i></div><p>${!w.side ? `Known since ${hm(w.from)}. A price to remember, not a wall.` : `Standing since ${hm(w.from)}. ${h.length ? `It turned price back ${h.length === 1 ? 'once' : h.length + ' times'} (${h.slice(-3).map((t) => hm(t)).join(', ')}).` : 'Price has not tested it.'} ${w.taken ? `It broke at ${hm(w.taken)}.` : 'It has not broken.'}`}</p><small>Turned back = came within 6 points without trading through it.</small>`; }

  const howHtml = () => `<div class="t">How to read it</div><p>Under the price: what was bought there today. Over it: what was sold. One height line is ${f0(shot.step)} contracts. A triangle = buyers won that bar, a half round = sellers did. Brick lines are walls.</p>`;

  function drawMini(st) { const g = mini, W = L.mw, H = L.mh, a = 10, b = W - 10, X = (t) => a + (t - day.t0) / (day.t1 - day.t0) * (b - a), Y = (p) => H - 11 - (p - day.lo) / (day.hi - day.lo) * (H - 22); g.clearRect(0, 0, W, H); const line = (n, c, w) => { g.beginPath(); for (let i = 0; i < n; i += 2) { const q = day.bars[i]; i ? g.lineTo(X(q.t + 300), Y(q.c)) : g.moveTo(X(q.t + 300), Y(q.c)); } g.strokeStyle = c; g.lineWidth = w; g.stroke(); };
    line(day.bars.length, 'rgba(150,172,205,.4)', 1.2); g.save(); g.beginPath(); g.rect(0, 0, X(st.lastT), H); g.clip(); line(day.bars.length, '#a9ddff', 1.7); g.restore(); for (const p of day.plans(day.t1)) if (p.on != null) { g.fillStyle = 'rgba(244,248,255,.8)'; g.fillRect(X(p.on), H - 6, Math.max(2, X(p.end) - X(p.on)), 2); } const x = X(st.lastT); g.fillStyle = '#fff'; g.beginPath(); g.roundRect(x - 1.5, 7, 3, H - 14, 1.5); g.fill(); }

  // ---- fingers
  const pts = new Map(), map = $('map'); let g0 = null, holdT = 0, tapMs = 0, moved = 0; const at = (e) => { const r = map.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const free = () => { if (!shot) return; if (tour) { tour = null; } if (follow) { follow = false; mode = ''; marks(); } };
  function read(x, y) { const V = shot.V, y1 = clamp(y, L.top, L.bot), x1 = clamp(x, 0, Math.min(L.xR, V.x(shot.st.lastT)) - 1), p = V.p(y1); ui.read = { x: x1, y: y1, px: p, info: day.spot(V.t(x1), p, T, shot.tf) }; words(); need(); }
  map.addEventListener('pointerdown', (e) => { map.setPointerCapture(e.pointerId); const q = at(e); pts.set(e.pointerId, q); moved = 0; clearTimeout(holdT); if (pts.size === 1) { g0 = { q, right: cam.right, dy: cam.dy, sy: cam.sy, axis: q[0] > L.xR }; if (!g0.axis) holdT = setTimeout(() => { if (moved < 8 && pts.size === 1) { if (play) setPlay(false); tour = null; read(...pts.values().next().value); } }, 230); } else if (pts.size === 2) { ui.read = null; grab(); words(); } });
  function grab() { const [a, b] = [...pts.values()]; const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g0 = { two: true, d: Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])), kx: cam.kx, t: shot.V.t(m[0]), m, dy: cam.dy }; }
  map.addEventListener('pointermove', (e) => { if (!pts.has(e.pointerId)) { if (e.pointerType === 'mouse' && L.W > 700) { const q = at(e); if (q[0] < L.xR && q[1] < L.bot && !play && !tour) read(...q); else if (ui.read) { ui.read = null; words(); need(); } } return; } const q = at(e); pts.set(e.pointerId, q); if (!g0) return;
    if (g0.two && pts.size === 2) { free(); const [a, b] = [...pts.values()], d = Math.max(20, Math.hypot(a[0] - b[0], a[1] - b[1])), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; zoomAt(g0.kx * d / g0.d, m[0], g0.t); moved = 99; need(); return; }
    moved = Math.max(moved, Math.hypot(q[0] - g0.q[0], q[1] - g0.q[1])); if (ui.read && e.pointerType !== 'mouse' || ui.read && pts.size && !g0.pan) { read(...q); return; } if (moved < 8) return; clearTimeout(holdT); g0.pan = true;
    if (g0.axis) { cam.sy = clamp(g0.sy * Math.exp((g0.q[1] - q[1]) / 160), .5, 12); need(); return; } free(); cam.right = g0.right - (q[0] - g0.q[0]) / cam.kx; if (cam.sy > 1.02) cam.dy = g0.dy + (q[1] - g0.q[1]) / shot.V.ky; bound(); need(); });
  const up = (e) => { if (!pts.delete(e.pointerId)) return; clearTimeout(holdT); if (ui.read) { if (e.pointerType !== 'mouse') ui.read = null; words(); need(); } else if (moved < 8 && e.type === 'pointerup') tap(at(e), e.timeStamp); g0 = null; if (pts.size === 1) { const q = [...pts.values()][0]; g0 = { q, right: cam.right, dy: cam.dy, sy: cam.sy, pan: true }; moved = 99; } };
  map.addEventListener('pointerup', up); map.addEventListener('pointercancel', up); map.addEventListener('pointerleave', () => { if (ui.read && !pts.size) { ui.read = null; words(); need(); } });
  map.addEventListener('wheel', (e) => { e.preventDefault(); free(); const q = at(e); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { cam.right += e.deltaX / cam.kx; bound(); } else zoomAt(cam.kx * Math.exp(-e.deltaY * .0016), q[0], shot.V.t(q[0])); need(); }, { passive: false });
  function bound() { cam.right = clamp(cam.right, day.t0 + 120 / cam.kx, T + (L.xR - 60) / cam.kx); }
  function zoomAt(kx, x, t) { cam.kx = clamp(kx, (L.xR - 60) / (day.t1 - day.t0), 170 / 300); cam.right = t + (L.xR - x) / cam.kx; bound(); }
  function tap(q, ms) {
    if (ms - tapMs < 320) { tapMs = 0; ui.info = null; setMode('hours'); words(); return; } tapMs = ms; const h = shot.hits.filter((r) => q[0] > r.x && q[0] < r.x + r.w && q[1] > r.y && q[1] < r.y + r.h).sort((a, b) => Math.abs(a.y + a.h / 2 - q[1]) - Math.abs(b.y + b.h / 2 - q[1]))[0], pr = shot.prof; if (tour) { tour = null; setPlay(false); }
    ui.info = !h ? null : h.how ? howHtml() : h.wall ? wallHtml(h.wall) : h.news ? `<div class="t">News at ${hm(h.news[0])}</div><p>${h.news[1].map((n) => esc(n[0])).join('. ')}.</p>` : `<div class="t">Most traded price<i>${px(pr.poc)}</i></div><p>${f0(pr.max)} contracts between ${px(pr.poc)} and ${px(pr.poc + 2)}. The value area, ${px(pr.va[0])} to ${px(pr.va[1])}, holds 70 of every 100 contracts so far.</p><small>${day.flow0 === day.t0 ? 'Counted since 6 PM.' : `Counted since ${hm(day.flow0)}, when this recording begins.`}</small>`;
    if (!h) { const pl = planSet().list.find((p) => Math.abs(shot.V.y(p.entry) - q[1]) < 22 && q[0] > shot.V.x(shot.st.lastT) - 10); if (pl) ui.pick = pl.uid; } words(); need(); }
  $('plan').addEventListener('click', () => { if (ui.info) ui.info = null; else { const s = planSet().list; if (s.length > 1) { const i = s.findIndex((p) => p === lead({ list: s }) || p.uid === (lead({ list: s }) || {}).uid); ui.pick = s[(i + 1) % s.length].uid; } else ui.more = !ui.more; } words(); need(); });
  const sk = $('seek'), sAt = (e) => { const r = sk.getBoundingClientRect(); seek(day.t0 + clamp((e.clientX - r.left - 10) / (r.width - 20), 0, 1) * (day.t1 - day.t0)); }; let sd = false;
  sk.addEventListener('pointerdown', (e) => { sk.setPointerCapture(e.pointerId); sd = true; setPlay(false); sAt(e); }); sk.addEventListener('pointermove', (e) => sd && sAt(e)); for (const n of ['pointerup', 'pointercancel']) sk.addEventListener(n, () => { sd = false; });
  sk.addEventListener('keydown', (e) => { const d = { ArrowRight: 300, ArrowLeft: -300, PageUp: 3600, PageDown: -3600 }[e.key]; if (d) { e.preventDefault(); setPlay(false); seek(T + d); } });
  $('play').onclick = () => { if (tour) { tour = null; if (!play) { T = T >= day.t1 ? startT() : T; setPlay(true); return; } } if (!play && T >= day.t1 - 1) { T = startT(); follow = true; if (!mode) mode = 'hours', marks(); } ui.info = null; setPlay(!play); words(); };
  $('zoom').onclick = (e) => { const z = e.target.dataset.z; if (z) { ui.info = null; setMode(z); } };
  $('days').onclick = () => { const m = $('menu'); m.hidden = !m.hidden; if (!m.hidden) m.innerHTML = DAYS.slice().reverse().map((d) => { const D = cache[d] || (cache[d] = new M.Day(FRONT_DATA[d], P)), t = D.plans(D.t1).filter((p) => p.usd != null); return `<button data-d="${d}" class="${d === day.day ? 'on' : ''}">${M.date(d)}<small>${t.length ? t.map((p) => `ATLAS ${p.state} ${p.usd < 0 ? '−' : '+'}$${f0(Math.abs(p.usd))}`).join(', ') : 'ATLAS: no trade'}${D.news.length ? ', big news' : ''}</small></button>`; }).join('') + '<button data-how="1">How to read it</button>'; };
  $('menu').onclick = (e) => { const b = e.target.closest('button'); if (!b) return; $('menu').hidden = true; tour = null; if (b.dataset.how) { setPlay(false); ui.info = howHtml(); words(); return; } setDay(b.dataset.d); setMode('hours', true); if (!still) { T = startT(); setPlay(true); } };
  document.addEventListener('pointerdown', (e) => { if (!e.target.closest('#menu,#days')) $('menu').hidden = true; });
  document.addEventListener('visibilitychange', () => { lastMs = 0; if (!document.hidden) need(); }); addEventListener('resize', size); if (window.ResizeObserver) new ResizeObserver(size).observe(map);

  // ---- states
  const on = (d) => (cache[d] || (cache[d] = new M.Day(FRONT_DATA[d], P))).plans(1e12).filter((p) => p.on != null);
  function set(s) {
    tour = null; setPlay(false); const go = (d, t, z) => { setDay(d); if (t) T = t; setMode(z || 'hours', true); words(); }; const w = on('2026-12-22'), a = w.find((p) => p.usd > 0), b = w.find((p) => p.usd < 0);
    if (s === 'plan') go('2026-12-22', a.on - 200); else if (s === 'on') go('2026-12-22', a.on + 150); else if (s === 'won') go('2026-12-22', a.end + 60); else if (s === 'lost') go('2026-12-22', b.end + 60); else if (s === 'wide') go('2026-11-20', null, 'day'); else if (s === 'close') go('2026-12-23', null, 'close'); else go('2026-12-23');
  }
  window.look = { set, setDay: (d) => { setDay(d); setMode('hours', true); }, seek, get state() { return shot; }, model: () => day, planner: P };
  setDay(qs.get('d') && FRONT_DATA[qs.get('d')] ? qs.get('d') : DAYS[DAYS.length - 1]); size(); marks(); const s0 = qs.get('s'); if (s0 && s0 !== 'still') set(s0);
  if (qs.get('t')) { const [h, m] = qs.get('t').split(':'); T = day.d0 + h * 3600 + m * 60; words(); } if (qs.get('z')) setMode(qs.get('z'), true);
  if (!still && !s0 && !qs.has('t')) tour = { wait: performance.now() + 2600 }; need();
})();
