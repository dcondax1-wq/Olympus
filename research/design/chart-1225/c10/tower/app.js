/* The tower, part 3: the page. Fingers, story, words. look.set(state), look.feed(a day in the chartdata.js shape) */
(function () {
  'use strict';
  const C = TOWER, { clock, px, fmt, usd, TFS, SHORT, NAMES } = C, $ = id => document.getElementById(id), Q = new URLSearchParams(location.search);
  const P = PLANNER.open(TOWER_PLANS.doc, TOWER_PLANS.state), KEYS = Object.keys(TOWER_DATA), DAY = {};
  const day = k => DAY[k] || (DAY[k] = new C.Day({ ...TOWER_DATA[k], isLast: k === KEYS[0] }, P));
  const scene = new TowerScene($('gl'), $('tx')), calm = matchMedia('(prefers-reduced-motion: reduce)').matches || Q.has('still') || Q.get('s') === 'still';
  const cl = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, t) => a + (b - a) * t;
  let D = day(KEYS[0]), T = D.end, W = 0, H = 0, dirty = true, raf = 0, prev = 0, playing = false, speed = 300 * 4, story = null, hold = null, user = null, planPick = null;
  const S = { open: 2, o: [0, 0, 1, 0], span: 5 * 3600, tR: 0, lo: 0, hi: 0, fut: .3, seg: {}, w: {}, planA: 0, follow: true, zoomed: false }; let plan = null, shownPlan = null, beams = [], votes = null, info = {};
  const wide = () => W > 900;

  // ---- where everything wants to be
  function levelsNow() { const L = D.levels(T), pr = D.price(T); let f = user && L.find(l => l.id === user); if (!f) { if (plan && plan.px != null) { f = L.find(l => Math.abs(l.px - plan.px) < .01) || { id: 'plan' + plan.px, name: C.cap(plan.level.replace(/^the /, '')), px: plan.px, from: D.t0 }; } else { const vis = L.filter(l => l.px > S.lo && l.px < S.hi), n = (vis.length ? vis : L).slice().sort((a, b) => Math.abs(a.px - pr) - Math.abs(b.px - pr))[0], old = L.find(l => l.id === S.focus); f = old && n && Math.abs(old.px - pr) < Math.abs(n.px - pr) * 1.6 + 6 ? old : n; } } S.focus = f && f.id; return { L: f && !L.includes(f) ? L.concat(f) : L, f }; }
  function goals() {
    const list = D.plans(T).filter(m => m.entry != null && m.stop != null && m.target != null && m.code !== 'deep' && m.code !== 'nogoal' && m.state !== 'cancelled');
    plan = list.find(m => m.id === planPick) || list.filter(m => m.state !== 'waiting' || m.next || Math.abs(m.px - D.price(T)) < 70)[0] || null; info.list = list;
    if (plan) shownPlan = plan; const fut = S.span <= 2700 ? .16 : plan ? (plan.state === 'won' || plan.state === 'lost' ? .2 : wide() ? .26 : .33) : .14, g = { fut };
    if (S.follow) g.tR = Math.min(T, D.end) + S.span * fut; else g.tR = S.tR; const a = g.tR - S.span; let lo = 1e9, hi = -1e9; for (let i = Math.max(0, D.idx(a) - 1), n = D.idx(T); i < n; i++) { const m = D.min[i]; if (m.t > g.tR) break; lo = Math.min(lo, m.l); hi = Math.max(hi, m.h); } if (hi < lo) { lo = D.lo; hi = D.hi; }
    const base = hi - lo; if (plan && S.follow) for (const p of S.span < 5400 ? [] : [plan.entry, plan.stop, plan.target, plan.px]) { if (p < lo && lo - p < base * .9) lo = p; if (p > hi && p - hi < base * .9) hi = p; }
    const n = levelsNow().f; if (n && S.follow) { if (n.px > hi && n.px - hi < base * .35) hi = n.px; if (n.px < lo && lo - n.px < base * .35) lo = n.px; } const pad = Math.max(3, (hi - lo) * .1); g.lo = lo - pad; g.hi = hi + pad; if (S.pz) { const m = S.pm == null ? D.price(T) : S.pm, h = (g.hi - g.lo) * S.pz / 2; g.lo = m - h; g.hi = m + h; } return g;
  }
  function layout() {
    const big = wide(), top = big ? 100 : 124, bot = big ? H - 112 : H - 226, cap = 22, x0 = big ? 90 : 14, x1 = big ? W - 510 : W - 90, sum = S.o.reduce((a, b) => a + b, 0), tm = 20;
    const fhO = big ? 60 : 44, fhC = big ? 18 : 13, fhT = big ? 24 : 18, av = bot - top - tm, hc = big ? 62 : 47; let V = av - 4 * cap - 3 * (hc + fhC) - fhO; const eq = (av - 4 * cap - 4 * fhT) / 4; const sq = cl(sum, 0, 1);
    let y = top; const floors = S.o.map(o => { const hp0 = mix(eq, hc, sq), fh0 = mix(fhT, fhC, sq), k = o, hp = mix(hp0, V, k), fh = mix(fh0, fhO, k); y += cap + hp; const f = { yb: y, hp, o, fh }; y += fh + tm * k; return f; });
    scene.solve({ f: mix(900, 1700, sq) * (big ? 2.2 : 1), x0, x1, V, floors, tL: S.tR - S.span, span: S.span, pLo: S.lo, pHi: S.hi });
  }
  // ---- one frame
  function step(dt) {
    let busy = false; const to = (o, k, g, r, e) => { const d = g - o[k]; if (Math.abs(d) > e) { o[k] += d * (1 - Math.exp(-dt * r)); busy = true; } else o[k] = g; };
    if (playing) { const t1 = D.end; T = Math.min(t1, T + dt * speed); busy = true; if (T >= t1) { stop(); if (story) story.done = true; } }
    const G = goals(); to(S, 'fut', G.fut, 4, .001); if (S.follow) { if (playing || busy) to(S, 'tR', G.tR, 7, 1); else to(S, 'tR', G.tR, 7, 1); } to(S, 'lo', G.lo, 6, .05); to(S, 'hi', G.hi, 6, .05);
    for (let i = 0; i < 4; i++) to(S.o, i, i === S.open ? 1 : 0, 7, .002);
    const { L, f } = levelsNow(); votes = f ? D.votes(f.px, T) : null; info.f = f; for (const l of L) if (S.w[l.id] === undefined) S.w[l.id] = 0; beams = L.map(l => { const me = f && l.id === f.id; to(S.w, l.id, me ? 1 : 0, 8, .004); const V = me ? votes : null, s = S.seg[l.id] || (S.seg[l.id] = [1, 1, 1]); if (V) for (let i = 0; i < 3; i++) to(s, i, V[i].v === V[i + 1].v ? 1 : 0, 9, .004); return { l, k: S.w[l.id], seg: s }; });
    to(S, 'planA', plan && S.span > 2700 ? 1 : 0, 5, .004); return busy;
  }
  function frame(now) {
    raf = 0; const dt = Math.min(.05, (now - prev) / 1000 || .016); prev = now; if (document.hidden) return; perf(now); if (story) storyStep(dt); const busy = step(dt); render(); if (busy || (story && !story.over)) kick(); else slow = 0;
  }
  function render() { layout(); const m = S.planA > .01 ? shownPlan : null; if (hold) hold.bars = TFS.map(f => barAt(f, hold.t)); scene.draw(D, { T, price: D.price(T), beams, votes, plan: m, planA: S.planA, hold }); words(); mini(); }
  function kick() { if (!raf) raf = requestAnimationFrame(frame); }
  function settle() { for (let i = 0; i < 90; i++) step(.05); render(); }
  let slow = 0, lastF = 0; function perf(n) { const d = n - lastF; lastF = n; if (d > 24 && d < 120) slow++; else slow = Math.max(0, slow - .5); if (slow > 24 && scene.q > .6 && !Q.has('dpr')) { scene.q = Math.max(.6, scene.q - .15); slow = 0; scene.size(W, H, dpr()); } }
  const dpr = () => +Q.get('dpr') || Math.min(2, devicePixelRatio || 1);
  function barAt(f, t) { const L = D.bars(f, T); return L.find(b => t >= b.t && t < b.end) || null; }

  // ---- words
  let kHead = '', kMat = '', kCard = '';
  const set = (id, h) => { $(id).innerHTML = h; };
  function words() {
    const pr = D.price(T), end = T >= D.end, h = fmt(pr) + '|' + (end ? 'Closed' : playing ? 'Replay' : 'Paused') + Math.floor(T / 60) + D.day; if (h !== kHead) { kHead = h; $('last').textContent = fmt(pr); $('when').textContent = `${end ? 'Recorded to' : playing ? 'Replay,' : 'Paused,'} ${clock(T)} ET`; $('day').textContent = C.dshort(D.day); }
    const f = info.f, mt = D.matters(T, f), mm = hold ? spot() : `<b>${mt[0]}</b> ${mt[1]} ${mt[2]}`; if (mm !== kMat) { kMat = mm; set('matters', mm); }
    let c; if (hold) c = readerCard(); else if (plan) c = planCard(plan); else c = f ? `<div class="h"><b>${f.name} ${px(f.px)}</b></div>${D.voteWords(f.px, T)} ATLAS has no plan here.<div class="n">${around(f)}</div>` : ''; if (wide() && !hold && c) c += '<div class="four">' + table(TFS.map(f => { const B = D.bars(f, T); return B[B.length - 1]; }), S.open, 'Now') + `<div class="n">${around()}</div></div>`; if (c !== kCard) { kCard = c; set('card', c); }
  }
  const pt = d => `${px(Math.round(d * 4) / 4)} ${d === 1 ? 'point' : 'points'}`;
  function around(f) { const { up, dn } = D.nearest(T), pr = D.price(T), bits = [], w = l => `${l.name} ${px(l.px)}, ${pt(Math.abs(l.px - pr))}`; if (up) bits.push('Above: ' + w(up)); if (dn) bits.push('Below: ' + w(dn)); return bits.join('.<br>') + '.'; }
  const badge = () => P.badge(Math.floor(Date.now() / 1000));
  function planCard(m) {
    const st = m.next ? 'Next session' : { waiting: 'Waiting', close: 'Close now', on: 'On', won: 'Won', lost: 'Lost' }[m.state], pts = Math.abs(m.target - m.entry), rp = Math.abs(m.entry - m.stop), hi = m.hist;
    return `<div class="h"><b>ATLAS, ${m.side === 'long' ? 'buy' : 'sell'}. ${st}</b><span>${badge()}</span></div>${m.when.replace(/5-minute/g, '<span class="nb">5-minute</span>')} <div class="n">${px(Math.round(rp * 4) / 4)} points for ${px(Math.round(pts * 4) / 4)}. ${hi ? `Won ${hi.won} of ${hi.n}, ${hi.avg < 0 ? '' : '+'}${usd(Math.round(hi.avg))} a trade.` : ''}</div>`;
  }
  const table = (B, i0, head) => `<table><tr><th>${head}</th><th>open</th><th>high</th><th>low</th><th>close</th></tr>${B.map((b, i) => `<tr class="${i === i0 ? 'on' : ''}"><td>${SHORT[i]}</td>${b ? [b.o, b.h, b.l, b.c].map(v => `<td>${px(v)}</td>`).join('') : '<td></td><td></td><td></td><td></td>'}</tr>`).join('')}</table>`;
  const flow = i => { const b = hold.bars[i === 3 ? 2 : i], f = i === 3 ? '5m' : SHORT[i], own = hold.bars[i]; return `${b && b.rec ? `${f}: bought ${fmt(b.b, 0)}, sold ${fmt(b.s, 0)} NQ` : 'Bought and sold not recorded'}. ${own ? fmt(own.v, 0) + ' ' + D.unit + (i === 3 ? ' in 1m.' : ' in all.') : ''}`; };
  function spot() { const p = Math.round(hold.p * 4) / 4, n = levelsNow().L.slice().sort((a, b) => Math.abs(a.px - p) - Math.abs(b.px - p))[0], d = n ? Math.abs(n.px - p) : 0; return `<b>${px(p)}${n ? d ? ` is ${pt(d)} ${n.px > p ? 'under' : 'above'} ${C.low(n.name)}` : ` is ${C.low(n.name)}` : ''}.</b> ${plan ? (plan.tOn ? `ATLAS ${plan.side === 'long' ? 'bought' : 'sold'} ${px(plan.entry)} here on paper.`.replace(' here', '') : `ATLAS would ${plan.side === 'long' ? 'buy' : 'sell'} near ${px(plan.entry)}.`) : 'ATLAS has no plan here.'}`; }
  function readerCard() { return table(hold.bars, hold.i, clock(hold.t)) + `<div class="n">${flow(hold.i)}</div>`; }
  // ---- the foundation: the whole day, its sessions and news, the lit part = what the floors show
  function mini() {
    const cv = $('mini'), w = cv.clientWidth, h = cv.clientHeight, r = dpr(); if (!w) return; if (cv.width !== Math.round(w * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); } const g = cv.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h);
    const t0 = D.t0, t1 = Math.max(D.end, D.close), X = t => (t - t0) / (t1 - t0) * w, y0 = 4, y1 = 34, Y = p => y1 - (p - D.lo) / (D.hi - D.lo) * (y1 - y0); info.X = [t0, t1];
    const a = X(Math.max(t0, S.tR - S.span)), b = X(Math.min(t1, S.tR)); g.fillStyle = 'rgba(110,170,240,.14)'; g.beginPath(); g.roundRect(a, 0, Math.max(4, b - a), 38, 5); g.fill();
    for (const [s, e, n, c] of [[t0, D.london, 'Asia', '#4e5f7a'], [D.london, D.ny, 'London', '#6f8fbd'], [D.ny, D.close, 'New York', '#a9d9ff']]) { g.fillStyle = c; g.fillRect(X(s) + 1, 39, X(e) - X(s) - 2, 2); g.fillStyle = '#a3b3cb'; g.font = '500 13px Inter,-apple-system,system-ui,sans-serif'; g.textAlign = 'center'; g.fillText(n, (X(s) + X(e)) / 2, 53); }
    g.lineWidth = 1; const L = D.tf[5]; for (const q of L) { const past = q.t < T; g.strokeStyle = past ? (q.c >= q.o ? '#8fd6ff' : '#a98bff') : '#33425a'; g.beginPath(); const x = X(q.t + 150); g.moveTo(x, Y(q.h)); g.lineTo(x, Math.max(Y(q.l), Y(q.h) + 1)); g.stroke(); }
    for (const [t] of D.news) { g.fillStyle = '#fff'; const x = X(t); g.beginPath(); g.moveTo(x, 36); g.lineTo(x + 4, 40); g.lineTo(x, 44); g.lineTo(x - 4, 40); g.fill(); } const x = X(Math.min(T, D.end)); g.fillStyle = '#fff'; g.fillRect(x - 1, 0, 2, 40);
  }
  // ---- play, story
  const ICO = ['M7 4l13 8-13 8z', 'M6 4h4v16H6zM14 4h4v16h-4z'];
  function start() { if (T >= D.end) T = D.ny - 1800; playing = true; S.follow = true; $('ico').setAttribute('d', ICO[1]); kick(); }
  function stop() { playing = false; $('ico').setAttribute('d', ICO[0]); }
  function hand() { if (story) { story = null; } }
  function openFloor(i) { S.open = i; $('fit').textContent = i < 0 ? 'Open' : 'Tower'; kick(); }
  function setDay(k, t) { D = day(k); T = t == null ? D.end : t; user = planPick = hold = null; S.follow = true; S.w = {}; S.seg = {}; S.focus = null; shownPlan = null; S.planA = 0; S.pz = 0; settle(); kick(); }
  function storyStep(dt) { const s = story; s.t += dt; const at = (t, f) => { if (s.t >= t && !(s['x' + t])) { s['x' + t] = 1; f(); } }; at(1.8, () => { T = D.ny - 600; speed = 300 * 3.2; start(); }); at(7.5, () => openFloor(2)); if (s.done && !s.end) s.end = s.t; if (s.end) { s.over = true; story = null; speed = 1200; } }
  // ---- fingers
  const el = $('tx'), pts = new Map(); let g0 = null, tap = null, lastTap = 0, timer = 0;
  const pos = e => [e.clientX, e.clientY];
  el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); pts.set(e.pointerId, pos(e)); $('days').hidden = true; hand(); clearTimeout(timer); const p = pos(e); if (pts.size === 1) { g0 = { p, tR: S.tR, mode: null, open: S.open, o: S.o.slice() }; tap = p; timer = setTimeout(() => { if (g0 && !g0.mode) { stop(); g0.mode = 'hold'; holdAt(p); } }, 260); } else if (pts.size === 2) { hold = null; const [a, b] = [...pts.values()], q = scene.inv((a[0] + b[0]) / 2, 0); g0 = { mode: 'pinch', d: Math.hypot(a[0] - b[0], a[1] - b[1]), span: S.span, t: q.t, fx: ((a[0] + b[0]) / 2 - scene.view.x0) / scene.PW }; tap = null; } });
  function holdAt(p) { const q = scene.inv(p[0], p[1] - (g0 && g0.touch ? 0 : 0)); hold = { ...q, t: cl(q.t, D.t0, Math.min(T, D.end) - 1) }; S.moved = 1; kick(); }
  el.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId) || !g0) return; pts.set(e.pointerId, pos(e)); const p = pos(e);
    if (g0.mode === 'pinch' && pts.size === 2) { const [a, b] = [...pts.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); zoom(cl(g0.span * g0.d / Math.max(20, d), 11 * 60, (D.end - D.t0) * 1.5), g0.t, g0.fx); return; }
    const dx = p[0] - g0.p[0], dy = p[1] - g0.p[1]; if (g0.mode === 'hold') return holdAt(p); if (!g0.mode && Math.hypot(dx, dy) > 9) { clearTimeout(timer); tap = null; g0.mode = Math.abs(dx) > Math.abs(dy) ? 'pan' : 'lift'; }
    if (g0.mode === 'pan') { S.follow = false; S.tR = cl(g0.tR - dx / scene.PW * S.span, D.t0 + S.span * .3, D.end + S.span * .6); kick(); }
    if (g0.mode === 'lift') { const n = cl(g0.open + Math.round(-dy / 74), -1, 3); if (n !== S.open) openFloor(n); }
  });
  const up = e => { pts.delete(e.pointerId); clearTimeout(timer); if (hold) { hold = null; kick(); } if (tap && g0 && !g0.mode && e.type === 'pointerup') { const n = performance.now(); if (n - lastTap < 300) { fit(); lastTap = 0; } else { lastTap = n; tapAt(tap); } } tap = null; if (!pts.size) g0 = null; else g0 = { p: [...pts.values()][0], tR: S.tR, mode: null, open: S.open }; };
  el.addEventListener('pointerup', up); el.addEventListener('pointercancel', up);
  function tapAt(p) { const q = scene.inv(p[0], p[1]); if (q.i !== S.open) { openFloor(q.i); return; } const F = scene.F[q.i]; let best = null, bd = 16; for (const l of D.levels(T)) { const y = scene.at(q.i, T, l.px)[1], d = Math.abs(y - p[1]); if (l.px > S.lo && l.px < S.hi && d < bd) { bd = d; best = l; } } user = best && best.id !== user ? best.id : null; kick(); }
  function zoom(sp, t, fx) { S.span = sp; const now = Math.min(T, D.end); if (S.follow && t > now - sp * .5) S.tR = now + sp * S.fut; else { S.follow = false; S.tR = t + (1 - fx) * sp; } S.zoomed = true; kick(); }
  function fit() { S.span = wide() ? 6.5 * 3600 : 4.5 * 3600; S.follow = true; user = planPick = null; kick(); }
  el.addEventListener('wheel', e => { e.preventDefault(); hand(); const q = scene.inv(e.clientX, e.clientY); zoom(cl(S.span * Math.exp(e.deltaY * .0015), 660, (D.end - D.t0) * 1.5), q.t, (e.clientX - scene.view.x0) / scene.PW); }, { passive: false });
  addEventListener('keydown', e => { const k = e.key; if (k === ' ' && e.target.tagName !== 'BUTTON') $('play').click(); else if (k === 'ArrowUp') openFloor(cl(S.open - 1, -1, 3)); else if (k === 'ArrowDown') openFloor(cl(S.open + 1, -1, 3)); else if (k === 'ArrowLeft' || k === 'ArrowRight') { hand(); stop(); T = cl(T + (k === 'ArrowLeft' ? -300 : 300), D.t0 + 300, D.end); S.follow = true; kick(); } });
  $('play').onclick = () => { hand(); playing ? (stop(), kick()) : start(); }; $('fit').onclick = () => { hand(); openFloor(S.open < 0 ? 2 : -1); };
  const scrub = e => { const r = $('map').getBoundingClientRect(), [a, b] = info.X; hand(); stop(); T = cl(a + (e.clientX - r.left) / r.width * (b - a), D.t0 + 300, D.end); S.follow = true; kick(); }; $('map').addEventListener('pointerdown', e => { $('map').setPointerCapture(e.pointerId); scrub(e); }); $('map').addEventListener('pointermove', e => { if (e.buttons) scrub(e); });
  const NOTE = k => { const L = (P.day(k, 1e12) || []).filter(m => m.state === 'won' || m.state === 'lost'); return k === KEYS[0] ? 'Newest session. No trade; Monday is planned.' : L.map(m => `ATLAS ${m.state} ${usd(Math.round(Math.abs(m.usd)))}`).join(', '); };
  $('day').onclick = () => { const d = $('days'); hand(); d.hidden = !d.hidden; d.innerHTML = KEYS.map(k => `<button data-k="${k}" class="${k === D.day ? 'on' : ''}">${C.dow(k)}, ${C.dshort(k).slice(4)}<small>${NOTE(k)}</small></button>`).join(''); };
  $('days').onclick = e => { const b = e.target.closest('button'); if (!b) return; $('days').hidden = true; stop(); const k = b.dataset.k, tr = P.day(k, 1e12).filter(m => m.tOn && (m.state === 'won' || m.state === 'lost')).pop(); openFloor(2); fit(); setDay(k, tr ? tr.tOn - 2700 : null); if (!calm && tr) { speed = 600; start(); } };
  document.addEventListener('visibilitychange', () => { prev = performance.now(); if (!document.hidden) kick(); });
  function size() { W = innerWidth; H = innerHeight; scene.size(W, H, dpr()); render(); kick(); } scene.onrestore = () => kick(); addEventListener('resize', size);

  const at = (k, hm) => { const [h, m] = hm.split(':'); return day(k).t0 + 6 * 3600 + h * 3600 + m * 60; };
  const ST = { still: () => { S.open = -1; }, tower: () => { S.open = -1; }, calm: () => {}, plan: ['2026-12-04', '10:14'], on: ['2026-12-04', '10:45'], won: ['2026-12-04', '12:00'], lost: ['2026-12-08', '11:20'], breaks: ['2026-12-23', '10:24'], wide: () => { S.span = (D.end - D.t0) * 1.5; }, close: () => { S.span = 17 * 60; }, minute: () => { S.open = 3; S.span = 70 * 60; } };
  function setState(s) { story = null; stop(); hold = null; openFloor(2); S.span = wide() ? 6.5 * 3600 : 4.5 * 3600; const q = ST[s]; if (Array.isArray(q)) setDay(q[0], at(...q)); else { D = day(KEYS[0]); T = D.end; user = planPick = null; S.follow = true; if (q) q(); } if (Q.get('floor')) S.open = +Q.get('floor'); openFloor(S.open); settle(); kick(); }
  window.look = { set: setState, feed(raw) { DAY.feed = new C.Day(raw, null); D = DAY.feed; T = D.end; settle(); }, state: S, get day() { return D; }, get T() { return T; }, scene, seek(k, hm) { setDay(k, at(k, hm)); }, open: openFloor, hold(x, y) { g0 = null; holdAt([x, y]); render(); } };
  W = innerWidth; H = innerHeight; scene.size(W, H, dpr()); setState(Q.get('s') || 'still'); if (!calm && !Q.get('s')) { story = { t: 0 }; prev = performance.now(); kick(); }
})();
