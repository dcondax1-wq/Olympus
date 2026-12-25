/* The heat wall, part 4: clock, camera, fingers, words. window.look = { set(state), setData(day) } */
(function (G) {
  'use strict';
  const $ = id => document.getElementById(id), { Day, Chart, Wall, fmt, clock, date, cash, cap, STEP, ROW, OFF } = G, Q = new URLSearchParams(location.search), still = matchMedia('(prefers-reduced-motion: reduce)').matches || Q.has('still') || Q.get('s') === 'still';
  const P = G.planner.open(window.HEAT_PLANS.doc, window.HEAT_PLANS.state), RAW = window.HEAT_DATA, DAYS = Object.keys(RAW), chart = new Chart($('chart')), cache = {};
  const cam = { x0: 0, bw: 1, p0: 0, pp: 1 }, goal = { ...cam }, st = { T: 0, play: false, z: 'day', free: false, hold: null, pick: 0, flash: {}, planKey: null, planA: 0, story: null, ref: 0, cref: 0, peak: 0, gl: 2, flow: 0, wallFlash: 0 };
  let wall = new Wall($('wall')), D, L, dpr = 1, need = true, last = 0, raf = 0, slow = 0, seenFast = 0;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), wake = () => { need = true; if (!raf && !document.hidden) { last = 0; raf = requestAnimationFrame(frame); } };

  function layout() {
    const W = innerWidth, H = innerHeight, wide = W >= 900; dpr = Math.min(2, +Q.get('dpr') || devicePixelRatio || 1); const g = wide ? 74 : 68, W0 = wide ? W - 376 : W, top = wide ? 122 : 136, nav = H - 80, cardH = wide ? 0 : W < 390 ? 166 : 148, fh = wide ? 92 : 58, fy = nav - 10 - cardH - fh - (wide ? 10 : 0);
    L = { W, H, W0, wide, x: 0, y: top, w: W0 - g, h: fy - 30 - top, flow: { y: fy, h: fh } }; for (const [id, k] of [['wall', Math.min(dpr, st.gl)], ['chart', dpr]]) { const c = $(id); c.width = Math.round(W * k); c.height = Math.round(H * k); }
    for (const id of ['card', 'read']) $(id).style.top = (wide ? top + 10 : fy + fh + 10) + 'px'; const s = $('scrub'), r = s.getBoundingClientRect(); s.width = r.width * dpr; s.height = r.height * dpr; skyline = null; aim(true); wake();
  }
  function load(day) { D = cache[day] || (cache[day] = new Day(RAW[day], P)); wall.load(D); st.pick = 0; st.planKey = null; st.flash = {}; st.ref = 0; skyline = null; $('day').firstChild.textContent = date(D.midnight).replace(/ (\w+) /, ' $1 '); for (const b of $('days').children) b.setAttribute('aria-current', b.dataset.d === day); }

  /* the plans that count now; after the last bar of the newest day: the next session's */
  function plans() { if (st.T >= D.end && D.day === DAYS[0]) { const n = P.next(); if (n) return n.mock.map(q => ({ ...q, key: 'next' + q.id, next: n, roads: !!(q.odds && q.odds.ok && q.size && q.target != null && q.stop != null) })).sort((a, b) => Math.abs(a.px - D.at(D.end).price) - Math.abs(b.px - D.at(D.end).price)); } return D.plans(st.T); }
  function focus(L) { if (!L.length) return null; return L[st.pick % L.length]; }

  function aim(jump) { // where the camera wants to be
    if (st.free && !jump) return; const T = Math.min(st.T, D.end), n = (T - D.t0) / STEP, w = L.w, S = D.at(T), F = focus(plans()), z = st.z;
    if (z === 'day') { const fut = (L.wide ? .2 : .26) + (F && F.roads ? .1 : 0); goal.bw = w * (1 - fut) / Math.max(n, 60); goal.x0 = 0; } else if (z === 'bars') { goal.bw = L.wide ? 13 : 7.4; const fut = w * (L.wide ? .3 : F && F.roads ? .46 : .36) / goal.bw; goal.x0 = n - (w / goal.bw - fut); } else { goal.bw = L.wide ? 112 : 88; goal.x0 = n - (w - 20) / goal.bw; goal.pp = 14.6 / ROW; const half = L.h / goal.pp / 2, a = S.form || D.bars[Math.max(0, S.n - 1)]; goal.p0 = clamp((a.h + a.l) / 2, S.price - half * .55, S.price + half * .55) - half; }
    if (z !== 'prices') { let lo = 1e9, hi = -1e9; const a = Math.max(0, Math.floor(goal.x0)); for (let i = a; i < S.n; i++) { const b = D.bars[i]; if (b.o == null) continue; lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); } if (S.form) { lo = Math.min(lo, S.form.l); hi = Math.max(hi, S.form.h); }
      if (F && F.roads && F.state !== 'won' && F.state !== 'lost') { const r = Math.max(120, hi - lo), l2 = Math.min(lo, F.stop, F.target, F.entry), h2 = Math.max(hi, F.stop, F.target, F.entry); if (h2 - l2 < r * 1.75) { lo = l2; hi = h2; } } const mid = (lo + hi) / 2, r = Math.max(60, hi - lo); goal.pp = (L.h - 62) / r; goal.p0 = mid - r / 2 - 24 / goal.pp; }
    if (jump) Object.assign(cam, goal);
  }
  const mode = () => cam.bw >= 52 ? 'prices' : cam.bw >= 4 ? 'bars' : 'day';

  let skyline = null;
  function scrub() { // the day as one thin strip of heat: brighter = more traded in those five minutes
    const s = $('scrub'), c = s.getContext('2d'), W = s.width / dpr, H = 44; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H); if (!skyline) { let m = 0; for (const b of D.bars) m = Math.max(m, b.v); skyline = D.bars.map(b => Math.pow(b.v / m, .6)); }
    const n = D.cols, X = i => 7 + (W - 14) * i / n, f = (st.T - D.t0) / STEP; for (let i = 0; i < n; i++) { const h = 3 + 17 * skyline[i]; c.fillStyle = i < f ? `rgba(150,215,255,${.3 + .7 * skyline[i]})` : 'rgba(120,140,180,.26)'; c.fillRect(X(i), 22 - h / 2, Math.max(.8, (W - 14) / n - .1), h); }
    for (const m of D.done(D.end)) { const x = X((m.wOn - D.t0) / STEP), won = m.state === 'won'; c.fillStyle = won ? '#e4f6ff' : '#bfa4ff'; c.beginPath(); won ? c.arc(x, 39, 2.6, 0, 7) : c.rect(x - 2.4, 36.6, 4.8, 4.8); c.fill(); }
    const x = X(clamp(f, 0, n)); c.fillStyle = '#05070f'; c.fillRect(x - 3, 5, 6, 34); c.fillStyle = '#fff'; c.beginPath(); c.roundRect(x - 1.5, 6, 3, 32, 1.5); c.fill(); s.setAttribute('aria-valuenow', Math.round(f / n * 100)); s.setAttribute('aria-valuetext', clock(st.T));
  }

  const set = (id, s) => { const e = $(id); if (e.textContent !== s) e.textContent = s; };
  const WORD = { waiting: 'Waiting', close: 'Near', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'Off' };
  function words(S, L2, F) {
    set('last', fmt(S.price, 2)); set('when', (st.T >= D.end ? 'To ' : '') + clock(Math.min(st.T, D.end)) + ' ET, recorded'); set('matter', D.matter(st.T));
    if (st.hold) return reader(); $('read').hidden = true; $('card').hidden = false; const s = $('state'), badge = P.badge(Date.now() / 1000);
    if (!F) { const d = D.done(st.T), l = d[d.length - 1]; set('state', ''); set('title', 'ATLAS is watching. No plan right now.'); set('say', l ? `Earlier: ${l.state} ${l.usd > 0 ? '+' : ''}${cash(l.usd)} at ${l.level}.` : 'It waits for price to dip through a level and turn back.'); set('hist', ''); set('mock', badge); $('more').hidden = true; return; }
    set('state', F.next ? 'Next' : WORD[F.state]); s.dataset.s = F.state; const act = F.side === 'long' ? 'buy' : 'sell'; set('title', F.next ? `ATLAS ${act}, ${new Date(F.next.day + 'T12:00Z').toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' })}` : L2.length > 1 && !L.wide ? `ATLAS ${act} near ${fmt(F.entry ?? F.px, 0)}` : `ATLAS ${act}, ${F.level}`);
    let say = cap(F.when.replace(/^About \$[\d,]+ at risk for \$[\d,]+[.:] /, '').replace(/^Close now: /, '')); if (F.state === 'on') { const now = (S.price - F.entry) * (F.side === 'long' ? 1 : -1) * 2; say = `In since ${clock(F.wOn)} at ${fmt(F.entry)}: ${now >= 0 ? 'up' : 'down'} ${cash(Math.abs(now))} now. ${D.way(st.T, F)}`; } set('say', say);
    set('hist', F.odds && F.odds.ok ? `Before: won ${F.odds.won} of ${F.odds.n}, ${F.hist.avg >= 0 ? '+' : ''}${cash(F.hist.avg)} a trade after costs.` : F.odds ? F.odds.text : ''); set('mock', badge + ' Dollars are for 1 micro.'); $('more').hidden = L2.length < 2; set('more', `${st.pick % L2.length + 1} of ${L2.length}`);
  }
  /* wide screens have room for the two short lists */
  function side(S) {
    const e = $('side'); if (!L.wide) return; const K = D.known(st.T).map(l => ({ n: l.name, p: l.px, d: l.px - S.price, tk: l.taken })).concat([{ n: 'Fair price', p: Math.round(D.vwap(st.T) * 4) / 4, d: D.vwap(st.T) - S.price }]).sort((a, b) => b.p - a.p), up = K.filter(k => k.d > 0).slice(-4), dn = K.filter(k => k.d <= 0).slice(0, 4), row = k => `<tr><td>${k.n}</td><td>${fmt(k.p, 2)}</td><td>${k.d > 0 ? '+' : '-'}${Math.round(Math.abs(k.d))}</td></tr>`, sh = D.shelves(st.T);
    const s = `<h2>Above and below price</h2><table>${up.map(row).join('')}<tr class="now"><td>Price now</td><td>${fmt(S.price, 2)}</td><td></td></tr>${dn.map(row).join('')}</table><h2>Hot shelves</h2><table>${sh.map(x => `<tr><td>${fmt(x.px)}</td><td>${x.vol.toLocaleString('en-US')} traded</td><td>turned ${x.turned}, through ${x.through}</td></tr>`).join('')}</table>`; if (e._s !== s) e.innerHTML = e._s = s;
  }
  function reader() {
    const h = st.hold, r = h.r, b = r.b, f = v => v == null ? 'none' : fmt(v, 2), n = v => v == null ? 'not recorded' : v.toLocaleString('en-US'); $('card').hidden = true; const e = $('read'); e.hidden = false; const cell = (k, v) => `<div><span>${k}</span>${v}</div>`;
    const near = r.near, d = near && Math.round(Math.abs(near.d) * 4) / 4, side = b && b.rec; let s = b ? cell('Open', f(b.o)) + cell('High', f(b.h)) + cell('Low', f(b.l)) + cell('Close', f(b.c)) : '';
    if (b) s += side ? cell('Bought', n(b.b)) + cell('Sold', n(b.s)) + cell('Bought here', n(r.bought)) + cell('Sold here', n(r.sold)) : cell('Volume', n(Math.round(b.v))) + cell('Here, about', n(r.here)) + cell('Bought', '–') + cell('Sold', '–');
    s += `<p>${b ? `${fmt(r.row, 0)} to ${fmt(r.row + 2, 0)}: ${n(r.sofar)} ${D.unit} traded by then. ` : 'Nothing traded here yet. '}${near ? (d < .25 ? `Right at ${G.low(near.l.name)}. ` : `${fmt(d)} points ${near.d > 0 ? 'above' : 'under'} ${G.low(near.l.name)}. `) : ''}${r.plan ? `ATLAS then: ${WORD[r.plan.state].toLowerCase()}, ${r.plan.side === 'long' ? 'buy' : 'sell'} at ${fmt(r.plan.entry ?? r.plan.px)}.` : 'ATLAS had no plan.'}</p>`; if (e._s !== s) e.innerHTML = e._s = s;
  }

  function frame(ms) {
    raf = 0; const dt = last ? Math.min(.05, (ms - last) / 1000) : 1 / 60, real = last ? ms - last : 16; last = ms; let moving = false; const T0 = st.T;
    if (st.play) { const day = st.T - D.midnight, sp = day < 9.4 * 3600 ? 6200 : plans().some(q => q.state === 'on' && st.T - q.wOn < 1800) ? 130 : 560; st.T = Math.min(D.end, st.T + sp * dt); if (st.story) st.story(); if (st.T >= D.end) { play(false); if (st.auto) { st.z = 'day'; st.free = false; } st.auto = false; } moving = true; }
    if (st.fling && Math.abs(st.fling) > 8) { cam.x0 -= st.fling * dt / cam.bw; goal.x0 = cam.x0; st.fling *= Math.exp(-dt * 4.2); moving = true; bound(); }
    aim(); const k = 1 - Math.exp(-dt * (st.play ? 4.5 : 7)); for (const n of ['bw', 'pp']) cam[n] *= Math.pow(goal[n] / cam[n], k); for (const n of ['x0', 'p0']) cam[n] += (goal[n] - cam[n]) * k; if (Math.abs(goal.bw / cam.bw - 1) > .0008 || Math.abs(goal.pp / cam.pp - 1) > .0008 || Math.abs(goal.x0 - cam.x0) * cam.bw > .15 || Math.abs(goal.p0 - cam.p0) * cam.pp > .15) moving = true;
    for (const l of D.levels) if (l.tk && T0 < l.tk && st.T >= l.tk && st.T - T0 < 900) { st.flash[l.id] = 1; st.wallFlash = 1; } for (const id in st.flash) { st.flash[id] -= dt / 1.6; if (st.flash[id] <= 0) delete st.flash[id]; else moving = true; } st.wallFlash = Math.max(0, st.wallFlash - dt / 1.2);
    moving = render(dt) || moving;
    if (moving && real > 24 && real < 200) { if (++slow > 40 && st.gl > 1) { st.gl = st.gl > 1.5 ? 1.5 : 1; slow = 0; const c = $('wall'); c.width = Math.round(L.W * Math.min(dpr, st.gl)); c.height = Math.round(L.H * Math.min(dpr, st.gl)); } } else slow = Math.max(0, slow - 1);
    need = false; if (moving && !raf && !document.hidden) raf = requestAnimationFrame(frame);
  }
  function render(dt) {
    const S = D.at(st.T), A = D.profile(st.T), V = D.value(A), PLN = plans(), F = focus(PLN), n = (Math.min(st.T, D.end) - D.t0) / STEP; let moving = false, top = V.top;
    const s = Array.from(A).filter(v => v > 0).sort((a, b) => a - b), ref = Math.max(20, s[Math.floor(s.length * .955)] || 0); let cr = []; for (let i = Math.max(0, S.n - 40); i < S.n; i++) for (let r = 0; r < D.rows; r += 3) { const v = D.cT[i * D.rows + r]; if (v) cr.push(v); } cr.sort((a, b) => a - b); const cref = Math.max(8, cr[Math.floor(cr.length * .93)] || 8), ez = (k, v) => { st[k] = !st.ref0 || !st[k] ? v : st[k] + (v - st[k]) * (1 - Math.exp(-dt * 3)); }; ez('ref', ref); ez('cref', cref); ez('peak', top); st.ref0 = 1;
    const key = F ? F.key + (F.state === 'on') : null; if (key !== st.planKey) { st.planKey = key; st.planA = still ? 1 : 0; } if (F && st.planA < 1) { st.planA = Math.min(1, st.planA + dt / 1.1); moving = true; }
    if (st.hold) { const h = st.hold; const c = chart; if (c.P) { h.r = D.read(D.t0 + (cam.x0 + (h.x - L.x) / cam.bw) * STEP, cam.p0 + (L.y + L.h - h.y) / cam.pp, st.T); h.b = h.r.b; h.p = h.r.p; h.t = h.r.t; } }
    const B = L.y + L.h; wall.form(S); wall.draw({ dpr: Math.min(dpr, st.gl), view: [cam.x0, 1 / cam.bw, (cam.p0 - D.p0) / ROW, 1 / (cam.pp * ROW)], box: [L.x, L.y, L.x + L.w, B], now: n, ref: st.ref, cref: st.cref, peak: st.peak, flash: st.wallFlash, val0: (V.lo - D.p0) / ROW, val1: (V.hi - D.p0) / ROW, ray: Math.max(40, (L.w - (n - cam.x0) * cam.bw) * .92), lean: 0, sides: D.hasSides && D.bars[clamp(Math.floor(n) - 1, 0, D.cols - 1)].rec ? 1 : 0, dim: 1 });
    words(S, PLN, F); side(S); chart.draw({ D, T: st.T, S, cam, L, dpr, val: V, focus: F, planA: st.planA, flash: st.flash, hold: st.hold }); scrub(); const m = mode(); for (const b of $('lod').children) b.setAttribute('aria-pressed', b.dataset.z === m); return moving;
  }

  function play(on) { st.play = on && !still; if (on && st.T >= D.end - 1) { st.T = D.midnight + 9.4 * 3600; st.free = false; } $('pp').setAttribute('d', st.play ? 'M7 5h3.6v14H7zM13.4 5H17v14h-3.6z' : 'M8 5l11 7-11 7z'); $('play').setAttribute('aria-label', st.play ? 'Pause' : 'Play'); if (!st.play) st.story = null; wake(); }
  const at = h => D.midnight + h * 3600;
  function show(day, h, z, pick) { play(false); clearTimeout(st.tm); st.auto = false; if (!D || D.day !== day) load(day); st.T = h == null ? D.end : at(h); st.z = z; st.free = false; st.hold = null; st.pick = pick || 0; st.planA = 1; st.ref0 = 0; const F = focus(plans()); st.planKey = F ? F.key + (F.state === 'on') : null; aim(true); wake(); }
  const STATES = { still: () => show(DAYS[0], null, 'day'), calm: () => show(DAYS[0], 12, 'day'), day: () => show(DAYS[0], null, 'day'), bars: () => show(DAYS[0], 11, 'bars'), prices: () => show('2026-12-22', 10.42, 'prices'), plan: () => show('2026-12-22', 10.14, 'bars'), on: () => show('2026-12-22', 10.27, 'bars'), won: () => show('2026-12-22', 10.5, 'bars'), lost: () => show('2026-12-08', 11.4, 'bars'), jobs: () => show('2026-12-04', 10.6, 'bars'), next: () => show(DAYS[0], null, 'bars') };
  /* by itself: the finished day, then the wall heats up again from the evening, then his fingers */
  function story() { show(DAYS[0], null, 'day'); if (still) return; st.tm = setTimeout(() => { st.T = D.t0 + 3600; st.auto = true; st.z = 'day'; play(true); st.story = () => { if (st.T > at(9.3) && st.z === 'day' && !st.free) st.z = 'bars'; }; }, 2600); }

  /* fingers */
  const cv = $('chart'), pt = new Map(); let g0 = null, tapT = 0, tapX = 0, holdTm = 0, vx = 0;
  const bound = () => { cam.bw = clamp(cam.bw, L.w / (D.cols * 1.5), 150); cam.pp = clamp(cam.pp, .15, 14); const n = (st.T - D.t0) / STEP; cam.x0 = clamp(cam.x0, -L.w * .5 / cam.bw, n - L.w * .12 / cam.bw); cam.p0 = clamp(cam.p0, D.lo - L.h * .8 / cam.pp, D.hi - L.h * .2 / cam.pp); Object.assign(goal, cam); };
  const start = () => { const p = [...pt.values()]; g0 = { x: p.reduce((a, q) => a + q.x, 0) / p.length, y: p.reduce((a, q) => a + q.y, 0) / p.length, d: p.length > 1 ? Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) : 0, cam: { ...cam }, moved: false }; };
  const zoom = (x, y, k, base) => { const c = base || cam, u = c.x0 + (x - L.x) / c.bw, p = c.p0 + (L.y + L.h - y) / c.pp, bw = clamp(c.bw * k, L.w / (D.cols * 1.5), 150), pp = clamp(c.pp * k, .15, 14); cam.bw = bw; cam.pp = pp; cam.x0 = u - (x - L.x) / bw; cam.p0 = p - (L.y + L.h - y) / pp; };
  cv.addEventListener('pointerdown', e => { if (e.button) return; clearTimeout(st.tm); $('days').hidden = true; $('day').setAttribute('aria-expanded', false); try { cv.setPointerCapture(e.pointerId); } catch (_) {} pt.set(e.pointerId, { x: e.clientX, y: e.clientY }); st.fling = 0; vx = 0; start(); clearTimeout(holdTm); if (pt.size === 1) { const x = e.clientX, y = e.clientY; holdTm = setTimeout(() => { if (g0 && !g0.moved && pt.size === 1) { st.hold = { x, y: y }; st.wasPlay = st.play; play(false); wake(); } }, 280); } else st.hold = null; });
  cv.addEventListener('pointermove', e => {
    if (!pt.has(e.pointerId)) { if (e.pointerType === 'mouse' && !st.play && e.clientX < L.x + L.w && e.clientY > L.y && e.clientY < L.y + L.h) { st.hold = { x: e.clientX, y: e.clientY }; wake(); } else if (st.hold && e.pointerType === 'mouse') { st.hold = null; wake(); } return; }
    const o = pt.get(e.pointerId), dx = e.clientX - o.x; o.x = e.clientX; o.y = e.clientY; if (st.hold && pt.size === 1 && e.pointerType !== 'mouse') { st.hold.x = clamp(o.x, L.x, L.x + L.w - 1); st.hold.y = clamp(o.y, L.y, L.y + L.h); return wake(); }
    const p = [...pt.values()], x = p.reduce((a, q) => a + q.x, 0) / p.length, y = p.reduce((a, q) => a + q.y, 0) / p.length; if (!g0.moved && Math.hypot(x - g0.x, y - g0.y) < 7 && !(p.length > 1 && Math.abs(Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) - g0.d) > 5)) return; g0.moved = true; clearTimeout(holdTm); st.free = true; st.hold = null; vx = vx * .6 + dx * 60 * .4;
    Object.assign(cam, g0.cam); if (p.length > 1 && g0.d) zoom(g0.x, g0.y, Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) / g0.d, g0.cam); cam.x0 -= (x - g0.x) / cam.bw; cam.p0 += (y - g0.y) / cam.pp; bound(); wake(); });
  const up = e => { if (!pt.has(e.pointerId)) return; pt.delete(e.pointerId); clearTimeout(holdTm); if (st.hold && e.pointerType !== 'mouse') { st.hold = null; if (st.wasPlay) play(true); } else if (!g0.moved && !pt.size) { const n = performance.now(); if (n - tapT < 320 && Math.abs(e.clientX - tapX) < 30) { st.free = false; st.z = mode() === 'prices' ? 'bars' : mode(); if (st.z === 'day' && st.T < D.end) st.z = 'day'; tapT = 0; } else { tapT = n; tapX = e.clientX; } } else if (!pt.size && g0.moved && g0.d === 0) st.fling = still ? 0 : clamp(vx, -2600, 2600); if (pt.size) start(); wake(); };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); cv.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !pt.size && st.hold) { st.hold = null; wake(); } });
  cv.addEventListener('wheel', e => { e.preventDefault(); clearTimeout(st.tm); st.free = true; if (e.ctrlKey || Math.abs(e.deltaY) > Math.abs(e.deltaX)) zoom(e.clientX, e.clientY, Math.exp(-e.deltaY * (e.ctrlKey ? .01 : .0018))); else cam.x0 += e.deltaX / cam.bw; bound(); wake(); }, { passive: false });
  for (const ev of ['gesturestart', 'gesturechange']) document.addEventListener(ev, e => e.preventDefault());
  const sc = $('scrub'), seek = x => { const r = sc.getBoundingClientRect(); st.T = D.t0 + clamp((x - r.left - 7) / (r.width - 14), .004, 1) * D.cols * STEP; if (st.T > D.end - 200) st.T = D.end; st.auto = false; st.free = false; st.pick = 0; wake(); };
  let sd = false; sc.addEventListener('pointerdown', e => { clearTimeout(st.tm); sd = true; sc.setPointerCapture(e.pointerId); play(false); seek(e.clientX); }); sc.addEventListener('pointermove', e => sd && seek(e.clientX)); for (const ev of ['pointerup', 'pointercancel']) sc.addEventListener(ev, () => sd = false);
  sc.addEventListener('keydown', e => { const k = { ArrowLeft: -1, ArrowRight: 1, PageDown: -12, PageUp: 12 }[e.key]; if (!k) return; e.preventDefault(); play(false); st.T = clamp(st.T + k * STEP, D.t0 + STEP, D.end); wake(); });
  $('play').onclick = () => { clearTimeout(st.tm); play(!st.play); }; $('more').onclick = () => { st.pick++; st.free = false; wake(); };
  $('lod').onclick = e => { const z = e.target.dataset.z; if (!z) return; clearTimeout(st.tm); st.auto = false; st.story = null; st.z = z; st.free = false; wake(); };
  const NOTE = { '2026-12-23': 'The newest full session', '2026-12-22': 'One plan lost, one won', '2026-12-08': 'A plan that lost', '2026-12-04': 'Jobs report, a plan that won' }; for (const d of DAYS) { const b = document.createElement('button'); b.dataset.d = d; const D2 = Date.parse(d) / 1000; b.innerHTML = `${date(D2)}<span>${NOTE[d] || ''}</span>`; b.onclick = () => { $('days').hidden = true; show(d, 9.5, 'bars'); if (still) { st.T = D.end; aim(true); } else play(true); }; $('days').append(b); }
  $('day').onclick = () => { const h = $('days').hidden = !$('days').hidden; $('day').setAttribute('aria-expanded', !h); };
  $('wall').addEventListener('webglcontextlost', e => e.preventDefault()); $('wall').addEventListener('webglcontextrestored', () => { wall = new Wall($('wall')); wall.load(D); wake(); });
  addEventListener('resize', layout); document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(raf); raf = 0; } else wake(); });
  /* setData: the shared feed with one-minute bars, in the raw shape of data.js; live later calls it as bars come in */
  window.look = { set: s => (STATES[s] || STATES.still)(), setData: raw => { if (raw.bars) raw = G.fromFeed(raw); RAW[raw.day] = raw; delete cache[raw.day]; if (D && D.day === raw.day) { load(raw.day); st.T = D.end; aim(); wake(); } }, get: () => ({ D, st, cam, L, chart, wall }), tick: () => { aim(); render(1 / 60); }, show };
  load(DAYS[0]); st.T = D.end; layout(); const s = Q.get('s'); if (s && STATES[s]) STATES[s](); else if (Q.get('d')) show(Q.get('d'), +Q.get('h') || null, Q.get('z') || 'bars'); else story();
})(window.HEAT);
