/* The X-ray, part 4: the page. The clock of the day, the scanner, the hands, the words, the opening film.
   window.look = { set(state), setDay(id, raw), probe() }   states: still, day, close, plan, on, won, lost, play. ?s=<state> opens one without motion. */
(function () {
  'use strict';
  const X = window.XRAY, { cl, sm, mix } = X.u, $ = i => document.getElementById(i), q = new URLSearchParams(location.search), calm = matchMedia('(prefers-reduced-motion:reduce)').matches, want = q.get('s'), frozen = calm || !!want;
  const DATA = window.XRAY_DATA, P = PLANNER.open(DATA.plans, DATA.state), NEXT = P.next(), IDS = Object.keys(DATA.days), days = {}, badge = P.badge(Date.now() / 1000), LAST = IDS[0];
  const day = id => { if (!days[id]) { const d = days[id] = new X.Day(id, DATA.days[id], P); const before = IDS.filter(k => k < id).sort().pop(); if (before && (Date.parse(id) - Date.parse(before)) < 1.5 * 864e5) { const b = day(before); d.prevClose = [b.wd, b.b5[b.b5.length - 1].c]; } } return days[id]; };
  let V; try { V = new X.View($('gl'), $('ink')); } catch (e) { console.error(e); $('now').textContent = 'This phone cannot draw the X-ray.'; return; }
  const LENS = 136, S = { D: day(LAST), tf: 5, T: 0, f: 0, s: 8, A: 100, xf: 180, pc: 0, ppt: 1, plan: null, planA: 0, roads: false, move: 0, flow: null, read: null };
  const to = { f: 0, s: 8, dy: 0 }, born = new Map(), sparks = new Map();
  let W = 0, H = 0, B, dpr = Math.min(2, devicePixelRatio || 1), cap = q.has('dpr') ? +q.get('dpr') : 2, playing = false, film = null, snap = true, dirty = true, clock = 0, pick = 0, planKey = '', shown = null, vf = 0, raf = 0, lively = 0;

  function layout() { W = innerWidth; H = innerHeight; dpr = Math.min(cap, q.has('dpr') ? cap : devicePixelRatio || 1); B = V.size(W, H, dpr); if (!V.wide) $('card').style.top = B.row + 13 + 'px'; const py = (B.sy0 + B.sy1) / 2 - 24; $('play').style.top = py + 'px'; Object.assign($('scrub').style, { top: py + 'px', left: B.sx0 - 8 + 'px', width: B.sx1 - B.sx0 + 16 + 'px' }); snap = true; wake(); }
  const count = () => { const L = S.D.bars(S.tf); let n = L.length; while (n && L[n - 1].t + L[n - 1].len > S.T) n--; return n; };
  const wake = () => { dirty = true; if (!raf && !document.hidden) raf = requestAnimationFrame(tick); };
  function setDay(id, T) { S.D = day(id); S.T = T == null ? S.D.end : T; born.clear(); sparks.clear(); V.keep = {}; pick = 0; to.f = Math.max(0, count() - 1); to.dy = 0; snap = true; S._n = count(); wake(); }

  // ------------------------------------------------------------------ where everything wants to be
  function aim(dt) {
    const n = count(), edge = 1 - sm(1.2, 4, n - 1 - to.f), live = S.T < S.D.end, k = snap ? 1 : 1 - Math.exp(-dt * 7), ks = snap ? 1 : 1 - Math.exp(-dt * 9);
    to.f = cl(to.f, 0, Math.max(0, n - 1)); const f0 = S.f; S.f += (to.f - S.f) * k; if (Math.abs(S.f - to.f) < .002) S.f = to.f;
    S.s += (to.s - S.s) * ks; if (Math.abs(S.s - to.s) < .01) S.s = to.s; const lens = V.wide ? 170 : LENS; S.A = Math.max(0, lens - S.s) * cl(S.s / 3, .75, 1);
    const wide = B.x1 - B.x0, xf = B.x0 + wide * mix(V.wide ? .6 : .52, S.s > 60 ? .5 : V.wide ? .62 : .485, edge); S.xf += (xf - S.xf) * k;
    vf = mix(vf, Math.abs(S.f - f0) / Math.max(dt, .008), .2); S.move = frozen ? 0 : sm(1.5, 26, vf);
    // the plan that belongs to the moment under the scanner
    const L = S.D.bars(S.tf), fb = L[cl(Math.round(to.f), 0, L.length - 1)], atEdge = to.f > n - 1.6, T = atEdge ? S.T : Math.min(S.T, fb.t + fb.len), px = atEdge ? S.D.price(S.T) : fb.c;
    let list = atEdge && !live && S.D.id === LAST ? NEXT.mock : S.D.plans(T, px); if (!atEdge) list = list.filter(m => m.state !== 'cancelled' || m.tEnd > fb.t);
    if (atEdge && !live && S.D.id === LAST) list = list.slice().sort((a, b) => Math.abs(a.px - px) - Math.abs(b.px - px));
    S.list = list; S.focusT = T; S.atEdge = atEdge; if (pick >= list.length) pick = 0; const m = list[pick] || null, key = m ? S.D.id + m.id : '', ok = m && m.entry != null && !(m.state === 'cancelled');
    if (key !== planKey) { lively = clock; S.planA = snap ? 1 : Math.max(0, S.planA - dt * 5); if (S.planA <= 0 || snap) { planKey = key; S.plan = ok ? m : null; } } else { S.plan = ok ? m : null; S.planA = snap ? 1 : Math.min(1, S.planA + dt * 2.2); }
    S.cur = m; S.roads = atEdge && ok && ['waiting', 'close', 'on'].includes(m.state); S.isNext = atEdge && !live && S.D.id === LAST;
    // the price scale: what is on the table, and the plan when it is live
    const Q = V.list(S); if (!Q.N) return; let [h, l] = V.range(S, Q); if (S.plan && S.roads && S.plan.target != null) { const near = Math.abs(S.plan.entry - px) < Math.max(130, (h - l) * 1.2); if (near) { h = Math.max(h, S.plan.target, S.plan.stop, S.plan.entry); l = Math.min(l, S.plan.target, S.plan.stop, S.plan.entry); } }
    if (S.s >= 4) { const g = Q.get(cl(Math.round(S.f), 0, Q.N - 1)), full = h - l, pl = S.plan && (S.roads || S.plan.tOn) && S.plan.target != null && Math.abs(S.plan.entry - px) < 130 ? S.plan : null, gh = pl ? Math.max(pl.target, pl.stop, px) : g.h, gl = pl ? Math.min(pl.target, pl.stop, px) : g.l, goal = Math.max((gh - gl) / .56, full * .55), k = sm(4, 7, S.s); if (goal && goal < full) { const m = (gh + gl) / 2, a = cl(m + goal / 2, l + goal, h), z = a - goal; h = mix(h, Math.max(a, gh), k); l = mix(l, Math.min(z, gl), k); } }   // the opened candle leads: it gets close to half the height
    if (S.s > 40) { const g = Q.get(cl(Math.round(S.f), 0, Q.N - 1)), z = sm(40, 136, S.s); h = mix(h, Math.max(g.h, Math.min(h, g.h + (g.h - g.l) * .3)), z * .8); l = mix(l, Math.min(g.l, Math.max(l, g.l - (g.h - g.l) * .3)), z * .8); }
    const mag = Math.max(1, S.s / 138), room = B.y1 - B.y0 - 44, ppt = room / Math.max(h - l, 14) * mag * mag, half = (h - l) / 2 * (1 - 1 / (mag * mag)); to.dy = cl(to.dy, -half, half); const pc = (h + l) / 2 + to.dy, ky = snap ? 1 : 1 - Math.exp(-dt * 6);
    S.ppt = Math.exp(mix(Math.log(S.ppt), Math.log(ppt), ky)); S.pc += (pc - S.pc) * ky; snap = false;
    return Math.abs(S.f - to.f) > .001 || Math.abs(S.s - to.s) > .01 || Math.abs(S.ppt / ppt - 1) > .0008 || Math.abs(S.pc - pc) * S.ppt > .15 || Math.abs(S.xf - xf) > .1 || S.planA < 1 && !!m || key !== planKey || vf > .3;
  }
  S.dev = b => { const t = born.get(b.t); return t == null ? 1 : cl((clock - t) / .85, 0, 1); };                    // a bar develops once, when it has closed
  S.spark = x => { const t = sparks.get(x.id); return t == null ? 0 : Math.max(0, 1 - (clock - t) / 1.4); };

  // ------------------------------------------------------------------ the loop
  let lt = 0, slow = 0, fast = 0;
  function tick(ts) {
    raf = 0; const dt = lt ? Math.min(.05, (ts - lt) / 1000) : .016; if (lt && !q.has('dpr')) { ts - lt > 24 ? slow++ : fast++; if (slow + fast > 90) { if (slow > 45 && (cap > 1.25 || V.L.glow_)) { if (cap > 1.25) { cap -= .25; layout(); } else V.L.glow_ = 0; } slow = fast = 0; } } lt = ts; clock += dt;
    if (film) film.step(dt); if (playing) play(dt); S.flow = !frozen && S.roads && clock - lively < 9 ? clock * .22 % 1 : null;
    const move = aim(dt); let more = move || playing || film || S.flow != null; born.forEach((t, k) => { if (clock - t > .9) born.delete(k); else more = true; }); sparks.forEach((t, k) => { if (clock - t > 1.5) sparks.delete(k); else more = true; });
    V.draw(S); say(); dirty = false; window.look && (window.look.frames = (window.look.frames || 0) + 1);
    if ((more || dirty) && !document.hidden && !raf) raf = requestAnimationFrame(tick); else lt = 0;
  }
  function advance(sec) {
    const T0 = S.T, n0 = count(), stick = to.f >= n0 - 1.6; S.T = Math.min(S.D.end, S.T + sec); const n = count(); for (let i = n0; i < n; i++) born.set(S.D.bars(S.tf)[i].t, clock); if (n > n0 && stick) to.f = n - 1;
    for (const x of S.D.levels(S.T)) if (x.when && x.when + 60 > T0 && x.when + 60 <= S.T) sparks.set(x.id, clock);
  }
  function play(dt) { advance(dt * 300 / 1.25 * (S.tf / 5)); if (S.T >= S.D.end) { playing = false; btn(); } }
  const btn = () => { const on = playing || film; $('pp').setAttribute('d', on ? 'M7 5h4v14H7zM14 5h4v14h-4z' : 'M8 5l11 7-11 7z'); $('play').setAttribute('aria-label', on ? 'Pause' : 'Play the day'); };

  // ------------------------------------------------------------------ the words
  const put = (id, s) => { const e = $(id); if (e._s !== s) { e._s = s; e.innerHTML = s; } }, money = v => (v < 0 ? '\u2212$' : '$') + X.int(Math.abs(v)), NM = { waiting: 'Waiting', close: 'Close', on: 'Open', won: 'Won', lost: 'Lost', cancelled: 'Dropped' };
  function insideWords(b) {
    const D = S.D, t = D.clock(b.t); if (!b.cells) return `<b>Inside ${t}:</b> its ${Math.round(b.len / 60) === 5 ? 'five ' : ''}1-minute bars`;
    const o = b.over.slice().sort((x, y) => Math.max(y[2], y[3]) - Math.max(x[2], x[3]))[0]; let s = `<b>Most at ${X.fmt(b.most)}</b>`; if (b.stuck) s += '. Heavy, price stuck'; else if (o) s += `. ${o[1] > 0 ? 'Buyers' : 'Sellers'} 3 to 1 at ${X.fmt(o[0])} (${X.int(Math.max(o[2], o[3]))} to ${X.int(Math.min(o[2], o[3]))})`; else s += `. ${b.d >= 0 ? 'Buyers' : 'Sellers'} ahead by ${X.int(Math.abs(b.d))}`; return s;
  }
  function say() {
    const D = S.D, L = D.bars(S.tf), fb = L[cl(Math.round(S.f), 0, L.length - 1)], px = S.atEdge ? D.price(S.T) : fb.c, over = S.T >= D.end;
    put('last', X.fmt(px, 2)); put('when', `${D.wd.slice(0, 3)} ${+D.id.slice(8)}, ${D.clock(S.atEdge ? S.T : fb.t + fb.len)} ET`); if (!S.read) put('now', D.matters(S.focusT, S.tf)); put('inside', S.isNext ? `<b>For ${new Date(NEXT.day + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' })}</b>, from prices up to ${D.wd.slice(0, 3)} ${D.clock(D.end)}` : insideWords(fb));
    const back = !S.atEdge && !film; if ($('latest').hidden === back) $('latest').hidden = !back; if (back) put('latest', `Latest ${X.fmt(D.price(S.T), 2)} \u203a`);
    $('scrub').max = L.length - 1; if (document.activeElement !== $('scrub')) $('scrub').value = Math.round(S.f); $('scrub').setAttribute('aria-valuetext', `${D.clock(fb.t)}, ${X.fmt(fb.c, 2)}`);
    const m = S.cur; $('title').className = m ? m.side : '';
    if (!m) { const mn = ((S.focusT + D.off) / 60) % 1440, awake = mn >= 120 && mn < 720; put('title', over && S.atEdge ? 'The day is done' : awake ? 'No plan right now' : 'ATLAS is asleep'); put('say', over && S.atEdge ? 'Slide back through the day: the scanner opens every candle.' : awake ? 'None of its three setups is near price. It looks again at every 5-minute close.' : 'Its setups only count from 2 AM to noon.'); put('hist', badge); put('next', ''); }
    else { const lv = m.level.replace(/^the /, ''); put('title', `${NM[m.state]}: ${m.side === 'long' ? 'buy' : 'sell'} at ${lv}`); put('say', m.when); const h = m.hist, o = m.odds; put('hist', `${h && o && o.ok ? `Won ${h.won} of ${h.n} since ${h.since.slice(0, 4)}, ${h.avg < 0 ? '\u2212' : '+'}$${Math.round(Math.abs(h.avg))} a trade after costs. ` : o ? o.text + ' ' : ''}${badge}`); put('next', S.list.length > 1 ? `${pick + 1} of ${S.list.length} \u203a` : ''); }
    if (S.read) reader();
  }
  function reader() {
    const r = S.read, D = S.D, b = r.b, L = D.levels(S.T).filter(x => x.side).sort((x, y) => Math.abs(x.px - r.p) - Math.abs(y.px - r.p))[0], c = b.cells && b.cells.find(c => r.p >= c[0] && r.p < c[0] + 2), pl = D.plans(Math.min(S.T, b.t + b.len), b.c).find(m => m.state !== 'cancelled');
    const row = (k, v, w) => `<div${w ? ' class="w"' : ''}><dt>${k}</dt><dd>${v}</dd></div>`, s = row('Open', X.fmt(b.o, 2)) + row('High', X.fmt(b.h, 2)) + row('Low', X.fmt(b.l, 2)) + row('Close', X.fmt(b.c, 2)) + (b.cells ? row('Bought', X.int(b.bought)) + row('Sold', X.int(b.sold)) + row('Here bought', c ? X.int(c[1]) : '0') + row('Here sold', c ? X.int(c[2]) : '0') : row('Contracts', X.int(b.v), 1)) + (L ? row('Nearest level', `${L.name} ${X.fmt(L.px)}, ${X.pts(L.px - r.p)} ${L.px > r.p ? 'above' : 'below'}`, 1) : '') + row('The plan then', pl ? `${NM[pl.state]}: ${pl.side === 'long' ? 'buy' : 'sell'} at ${pl.level.replace(/^the /, '')}` : 'none', 1);
    put('read', s); put('now', `${D.clock(b.t)}, ${S.tf === 60 ? '1-hour' : S.tf + '-minute'} bar, at ${X.fmt(r.p, 2)}${b.cells ? '' : '. Bought and sold were not recorded at this hour.'}`);
  }
  const mode = on => { $('read').hidden = !on; $('plan').hidden = on; $('inside').hidden = on; };

  // ------------------------------------------------------------------ the hands
  const touch = new Map(); let g = null, holdT = 0, lastTap = 0, glide = 0; const ink = $('ink');
  const stop = () => { if (film) { film = null; } playing = false; btn(); wake(); }, z0 = () => V.wide ? 4 : 1.2, FITS = () => V.wide ? 15 : 8;
  function readAt(x, y) { const Q = V.Q, i = cl(Math.round(V.at(S, x)), 0, Q.N - 1), b = Q.get(i), yy = cl(y - (g && g.touch ? 34 : 0), B.y0, B.y1); S.read = { x: V.X(S, i), y: yy, p: Math.round(V.price(S, yy) * 4) / 4, b, i }; S.read.y = V.Y(S, S.read.p); mode(true); wake(); }
  const endRead = () => { if (S.read) { S.read = null; mode(false); wake(); } };
  ink.addEventListener('pointerdown', e => { try { ink.setPointerCapture(e.pointerId); } catch (x) { /* a test's own touch */ } touch.set(e.pointerId, [e.clientX, e.clientY]); $('days').hidden = true; $('day').setAttribute('aria-expanded', 'false'); if (film || playing) stop(); clearTimeout(holdT); glide = 0; endRead(); const p = [...touch.values()];
    if (p.length === 2) { g = { two: 1, d: Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]), s: to.s, mx: (p[0][0] + p[1][0]) / 2 }; return; }
    g = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, f: to.f, dy: to.dy, t: performance.now(), v: 0, touch: e.pointerType !== 'mouse' }; if (e.clientY > B.y0 - 10 && e.clientY < B.v1 + 10) holdT = setTimeout(() => { if (g && !g.two && !g.moved) { g.read = 1; readAt(g.x, g.y); } }, 320); });
  ink.addEventListener('pointermove', e => { if (!touch.has(e.pointerId)) { if (e.pointerType === 'mouse' && !film && !playing && e.clientX < B.x1 && e.clientY > B.y0 && e.clientY < B.y1) { g = null; readAt(e.clientX, e.clientY); } else if (e.pointerType === 'mouse') endRead(); return; } touch.set(e.pointerId, [e.clientX, e.clientY]); if (!g) return; const p = [...touch.values()];
    if (g.two) { if (p.length < 2) return; to.s = cl(g.s * Math.pow(Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]) / g.d, 1.35), z0(), 330); S.s = to.s; wake(); return; }
    if (g.read) { readAt(e.clientX, e.clientY); return; } const dx = e.clientX - g.x0, dy = e.clientY - g.y0; if (!g.moved && Math.hypot(dx, dy) < 7) return; g.moved = 1; clearTimeout(holdT); const per = Math.max(9, S.s); g.v = mix(g.v, (e.clientX - g.x) / Math.max(1, performance.now() - g.t), .4); g.t = performance.now(); g.x = e.clientX; g.y = e.clientY;
    to.f = cl(g.f - dx / per, 0, count() - 1); if (S.s > 138) { to.dy = g.dy + dy / S.ppt; } wake(); });
  const up = e => { if (!touch.delete(e.pointerId)) return; clearTimeout(holdT); if (!g) return; if (g.two) { if (!touch.size) g = null; return; } const now = performance.now(), G = g; g = null; if (G.read) { endRead(); return; }
    if (G.moved) { const per = Math.max(9, S.s); if (Math.abs(G.v) > .15 && now - G.t < 80) to.f = to.f - G.v * 210 / per; to.f = Math.round(cl(to.f, 0, count() - 1)); wake(); return; }
    if (now - lastTap < 320) { lastTap = 0; to.s = to.s > FITS() * 1.6 || to.s < FITS() * .7 ? FITS() : S.D.b5.length ? Math.max(z0(), (B.x1 - B.x0 - 170) / S.D.bars(S.tf).length) : 8; to.dy = 0; wake(); return; } lastTap = now; if (G.y0 > B.y0 && G.y0 < B.v1 && G.x0 < B.x1) { to.f = cl(Math.round(V.at(S, G.x0)), 0, count() - 1); wake(); } };
  ink.addEventListener('pointerup', up); ink.addEventListener('pointercancel', up); ink.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !touch.size) endRead(); });
  ink.addEventListener('wheel', e => { e.preventDefault(); stop(); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) to.f = cl(to.f + e.deltaX / Math.max(9, S.s), 0, count() - 1); else to.s = cl(to.s * Math.exp(-e.deltaY * .0022), z0(), 330); wake(); }, { passive: false });
  addEventListener('keydown', e => { if (e.target !== document.body) return; const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { stop(); to.f = cl(Math.round(to.f) + k, 0, count() - 1); wake(); } else if (e.key === ' ') { e.preventDefault(); $('play').click(); } else if (e.key === '+' || e.key === '=' || e.key === '-') { stop(); to.s = cl(to.s * (e.key === '-' ? .7 : 1.4), z0(), 330); wake(); } });
  $('play').onclick = () => { if (playing || film) { stop(); return; } if (S.T >= S.D.end) { const T = S.D.at('09:15'); setDay(S.D.id, T); } to.f = count() - 1; playing = true; btn(); wake(); };
  $('scrub').oninput = () => { if (film || playing) stop(); const want = +$('scrub').value, L = S.D.bars(S.tf); if (want > count() - 1) { S.T = Math.min(S.D.end, L[Math.min(want, L.length - 1)].t + L[0].len); } to.f = want; wake(); }; $('scrub').onchange = () => $('scrub').blur();
  $('tf').onclick = e => { const v = +e.target.dataset.tf; if (v) { if (film) stop(); setTf(v); } }; const setTf = v => { const t = S.D.bars(S.tf)[cl(Math.round(to.f), 0, S.D.bars(S.tf).length - 1)].t; S.tf = v; const L = S.D.bars(v); to.f = Math.max(0, L.findIndex(b => b.t + b.len > t)); born.clear(); snap = true; tfs(); wake(); }, tfs = () => document.querySelectorAll('#tf button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.tf === S.tf));
  $('latest').onclick = () => { stop(); to.f = count() - 1; to.dy = 0; wake(); };
  $('next').onclick = () => { if (film || playing) stop(); pick = (pick + 1) % Math.max(1, S.list.length); wake(); };
  $('day').onclick = () => { if (film || playing) stop(); const d = $('days'); d.hidden = !d.hidden; $('day').setAttribute('aria-expanded', String(!d.hidden)); if (d.hidden) return; d.innerHTML = IDS.map(id => { const D = day(id), r = D.mocks(D.end).filter(m => m.state === 'won' || m.state === 'lost').map(m => m.usd > 1 ? `won ${money(m.usd)}` : m.usd < 0 ? `lost ${money(-m.usd)}` : 'came out even'), c = D.b5[D.b5.length - 1].c - D.b5[0].o; return `<button data-d="${id}" aria-current="${id === S.D.id}"><b>${D.wd}, ${D.date.slice(5)}</b><span>${c >= 0 ? 'Up' : 'Down'} ${X.pts(c)}. ATLAS mock-ups ${r.length ? r.join(', ') : 'took no trade'}.${D.b5.some(b => b.cells) ? '' : ' No bought / sold recorded.'}</span></button>`; }).join(''); };
  $('days').onclick = e => { const b = e.target.closest('button'); if (!b) return; $('days').hidden = true; $('day').setAttribute('aria-expanded', 'false'); const D = day(b.dataset.d), m = D.mocks(D.end).filter(m => m.tOn).pop(); setDay(b.dataset.d); if (m) to.f = D.bars(S.tf).findIndex(x => x.t + x.len >= m.tOn + 1); snap = true; wake(); };
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; lt = 0; } else wake(); }); addEventListener('resize', layout); addEventListener('orientationchange', layout);
  document.addEventListener('gesturestart', e => e.preventDefault());

  // ------------------------------------------------------------------ the opening film: the scanner sweeps the newest day, leans into a candle, then Tuesday's plan plays
  class Film {
    constructor(A) { this.A = A; this.i = 0; this.t = 0; this.on = false; }
    step(dt) { const a = this.A[this.i]; if (!a) { film = null; btn(); return; } if (!this.on) { this.on = true; a.go && a.go(); } this.t += dt; a.at && a.at(Math.min(1, this.t / a.s)); if (this.t >= a.s) { this.i++; this.t = 0; this.on = false; } }
  }
  const find = (id, hm) => { const D = day(id), t = D.at(hm); return D.bars(5).findIndex(b => b.t === t); };
  function story() {
    const n = day(LAST).b5.length, whole = Math.max(z0(), (B.x1 - B.x0 - 150) / n), best = day(LAST).b5.map((b, i) => [b.over ? b.over.length + b.v / 9000 : 0, i]).sort((a, b) => b[0] - a[0])[0][1];
    film = new Film([
      { s: 1.4, go: () => { S.tf = 5; tfs(); setDay(LAST); to.s = FITS(); } },
      { s: 1.3, go: () => { to.s = whole; to.f = 4; } },
      { s: 7.5, at: k => { to.f = mix(4, n - 1, k * k * (3 - 2 * k)); } },
      { s: 1.6, go: () => { to.f = best; to.s = FITS(); } },
      { s: 5, go: () => { to.s = 138; } },
      { s: 1.4, go: () => { to.s = FITS(); } },
      { s: .5, go: () => { const D = day('2026-12-22'); setDay('2026-12-22', D.at('09:55')); } },
      { s: 11, at: () => { }, go: () => { film.play = true; } },
      { s: 3.5, go: () => { film.play = false; } },
      { s: 1, go: () => { setDay(LAST); to.s = FITS(); } },
    ]); btn();
    const st = film.step.bind(film); film.step = dt => { if (film && film.play) advance(dt * 300 / 1.7); st(dt); };
  }
  function set(s) {
    film = null; playing = false; to.s = FITS(); S.tf = 5; tfs();
    const go = (id, hm, z) => { setDay(id, day(id).at(hm)); if (z) to.s = z; };
    ({ still: () => { setDay(LAST); to.f = find(LAST, '10:15'); }, now: () => setDay(LAST), day: () => { setDay(LAST); to.s = Math.max(z0(), (B.x1 - B.x0 - 150) / S.D.b5.length); to.f = find(LAST, '10:15'); }, close: () => { setDay(LAST); to.f = find(LAST, '10:15'); to.s = 138; }, deep: () => { setDay(LAST); to.f = find(LAST, '10:15'); to.s = 250; }, inside: () => { setDay(LAST); to.f = find(LAST, '09:40'); }, plan: () => go('2026-12-22', '10:12'), on: () => go('2026-12-22', '10:17'), won: () => go('2026-12-22', '10:30'), stuck: () => { setDay(LAST); to.f = find(LAST, '12:45'); }, lost: () => { setDay('2026-12-08'); to.f = find('2026-12-08', '11:00'); }, news: () => { setDay('2026-12-04'); to.f = find('2026-12-04', '08:30'); }, play: () => { go(LAST, '09:25'); playing = true; } }[s] || (() => setDay(LAST)))();
    S.s = to.s; snap = true; btn(); wake();
  }
  layout(); tfs(); set(want || 'still'); aim(0); V.draw(S); say(); snap = true;
  window.look = { set, story, setDayId: id => setDay(id), setDay: (id, raw, planner) => { DATA.days[id] = raw; days[id] = new X.Day(id, raw, planner || raw.planner || P); if (!IDS.includes(id)) IDS.unshift(id); setDay(id); }, probe: () => ({ S, V, to, B, frame: () => { aim(0); V.draw(S); say(); }, day, playing, film }), settle: () => { snap = true; aim(0); snap = true; aim(0); V.draw(S); say(); } };
  if (!frozen) setTimeout(() => { if (!film && !touch.size) story(); wake(); }, 500);
})();
