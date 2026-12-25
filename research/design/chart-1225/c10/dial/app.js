/* Day dial, part 4: the page. Camera, fingers, the story, words around the chart. */
(function (G) {
  'use strict';
  const $ = id => document.getElementById(id), { fmt, clock, pts, cl, ss, mix, SESS } = G, Q = new URLSearchParams(location.search), still = Q.has('still') || Q.get('s') === 'still', calmed = matchMedia('(prefers-reduced-motion: reduce)');
  const PL = PLANNER.open(DIAL_PLANS.doc, DIAL_PLANS.state), chart = new G.Dial($('light'), $('words')), cache = {};
  const S = { T: 0, play: false, story: null, u: 0, tu: 0, ft: 0, fsx: 0, follow: true, read: null, focus: null, pick: null, dirty: true, hist: [] };
  let D, W, H, lay, dpr = Math.min(2, devicePixelRatio || 1), slow = 0, seamEnd = false, seamFrom = null;
  if (Q.get('dpr')) dpr = +Q.get('dpr');
  const day = i => cache[i] || (cache[i] = new G.Day(DIAL_DATA[i], PL)), calm = () => still || calmed.matches;

  function layout() {
    W = innerWidth; H = $('pad').clientHeight || innerHeight; const wide = W >= 900, low = H < 800;
    if (wide) { const R = Math.min((W - 520) / 2, (H - 190) / 2), cx = 50 + (W - 500) / 2; lay = { cx, cy: 76 + R + (H - 190 - 2 * R) / 2, R, fs: 15, f: 1.35, flat: { x0: 28, x1: W - 540, y0: 84, y1: H - 110 } }; put($('near'), 160); put($('card'), 250, H - 350); put(document.querySelector('footer'), H - 84); }
    else { const need = low ? 205 : 222, R = Math.min(W / 2 - 5.5, (H - 34 - 46 - need - 56 - 112) / 2), top = 110, end = H - 34 - 46 - need - 56; lay = { cx: W / 2, cy: top + (end - top) / 2, R, fs: R < 170 ? 12.99 : 13, f: 1, flat: { x0: 8, x1: W - 76, y0: 110, y1: end - 4 } }; put($('near'), end + 6); put($('card'), end + 58, need); put(document.querySelector('footer'), H - 34 - 46); }
    lay.flat.ax = lay.flat.x0 + (lay.flat.x1 - lay.flat.x0) * .67; chart.size(W, H, dpr, lay); mini(); S.dirty = true;
  }
  function put(e, top, h) { e.style.top = top + 'px'; if (h) e.style.height = h + 'px'; }
  const fw = () => lay.flat.x1 - lay.flat.x0, fitSx = () => fw() / (6.9 * 3600), minSx = () => fw() / 84000, maxSx = () => 130 / 300;

  function setDay(i, T) {
    D = day(i); S.i = i; chart.setDay(D); S.T = T == null ? D.tLast : T; S.focus = null; S.read = null; S.snap = true; S.ft = S.T; S.fsx = fitSx(); S.follow = true; S.hist = PL.day(D.day, Infinity);
    $('day').firstChild.textContent = G.date(D.t1); [...$('days').children].forEach((e, k) => e.setAttribute('aria-selected', k === i)); mini(); S.dirty = true;
  }
  const plansAt = T => { if (T >= D.tLast && S.i === 0) { const n = PL.next(); return n ? D.next().mock.sort((a, b) => Math.abs(a.px - D.price(T)) - Math.abs(b.px - D.price(T))) : []; } const o = { on: 0, close: 1, won: 2, lost: 2, waiting: 3, cancelled: 4 }; return D.plans(T).filter(p => p.state !== 'cancelled' || T - p.tEnd < 600).sort((a, b) => o[a.state] - o[b.state] || Math.abs(a.px - D.price(T)) - Math.abs(b.px - D.price(T))); };

  // ------------------------------------------------------------------------------------------------ words
  const icons = { play: '<svg width="20" height="22" viewBox="0 0 20 22"><path d="M3 2.6v16.8a1.2 1.2 0 0 0 1.8 1L18 12a1.2 1.2 0 0 0 0-2L4.800 1.600A1.200 1.200 0 0 0 3 2.600z" fill="currentColor"/></svg>', pause: '<svg width="20" height="22" viewBox="0 0 20 22"><path d="M4 2h4v18H4zM12 2h4v18h-4z" fill="currentColor"/></svg>',
    flat: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M3 5h18M3 19h18M7 9v7M12 8v5M17 10v6"/></svg>', dial: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 8V1.800"/></svg>' };
  const set = (e, h) => { if (e._h !== h) { e._h = h; e.innerHTML = h; } }, kind = p => PL.doc.kinds[p.kind] ? PL.doc.kinds[p.kind].name : p.kind;
  const state = p => p.state === 'on' ? ['on', 'In the trade'] : p.state === 'won' ? ['won', p.usd < 1 ? 'Out at even' : 'Won +$' + Math.round(p.usd)] : p.state === 'lost' ? ['lost', 'Lost -$' + Math.round(-p.usd)] : p.state === 'cancelled' ? ['', 'Dropped'] : p.state === 'close' ? ['', 'Close now'] : ['', p.next ? 'Next: ' + new Date(PL.next().day + 'T12:00Z').toLocaleDateString('en-US', { weekday: 'long', timeZone: 'UTC' }) : 'Waiting'];
  function planCard(L) {
    const p = L.find(q => q.id === S.focus) || L[0], bad = PL.badge(Date.now() / 1000), more = L.length > 1 ? `<button id="next">Plan ${L.indexOf(p) + 1} of ${L.length} ›</button>` : '';
    if (!p) { const done = S.hist.map(q => q.steps[q.steps.length - 1]).length, seen = PL.day(D.day, S.T + G.EST), tr = seen.filter(q => q.state === 'won' || q.state === 'lost');
      return `<div class="h">ATLAS<i></i><span class="st">No plan now</span></div><p>${seen.length ? `So far today it watched ${seen.length} setup${seen.length > 1 ? 's' : ''}. ${tr.length ? tr.map(q => `${kind(q)}: ${state(q)[1].toLowerCase().replace('won', 'won').replace('lost', 'lost')}`).join('. ') + '.' : 'None became a trade.'}` : 'It has not found a level worth watching yet.'}</p>${news()}<div class="foot">${bad}</div>`; }
    const [c, w] = state(p), dr = p.side === 'long' ? 1 : -1, ok = p.entry != null && p.target != null && p.stop != null && p.state !== 'cancelled', rp = ok ? (p.entry - p.stop) * dr : 0, gp = ok ? (p.target - p.entry) * dr : 0, ab = p.about ? 'about ' : '';
    let h = `<div class="h">ATLAS, ${kind(p)}<i></i><span class="st ${c}">${w}</span></div><p>${p.when}</p>`;
    if (ok) h += `<div class="rail"><div class="r" style="flex:${rp}"><b>$${p.risk}</b>risk, ${pts(rp)} pts</div><div class="g" style="flex:${gp}">goal, ${pts(gp)} pts<b>$${p.win}</b></div></div>`;
    if (p.odds) { const o = p.odds, a = p.hist && p.hist.avg; h += o.ok ? `<div class="odds"><div class="bal"><u style="width:${o.won / o.n * 100}%"></u><s></s></div><span>This setup reached its goal side <b>${o.won} of ${o.n}</b> times, ${a < 0 ? '-' : '+'}$${Math.abs(Math.round(a))} a trade after costs.</span></div>`.replace('reached its goal side', 'won') : `<div class="odds">${o.text}</div>`; }
    return h + `<div class="foot">${bad}<i></i>${more}</div>`;
  }
  const news = () => `<p>${D.news.length ? D.news.map(n => `${clock(n.t)}: ${n.name.replace(/\s*\(.*\)/, '')}.`).join(' ') : 'No big scheduled news in the calendar file for this day.'}</p>`;
  function readCard(r) {
    const n = x => x.toLocaleString('en-US'), p = r.plans.find(q => q.entry != null && q.state !== 'cancelled');
    return `<div class="h">${clock(r.t)} to ${clock(r.t + (chart.tfNow || 5) * 60)}<i></i><span class="st">${fmt(r.at)}</span></div><div class="grid"><span>Open<b>${fmt(r.o)}</b></span><span>High<b>${fmt(r.h)}</b></span><span>Low<b>${fmt(r.l)}</b></span><span>Close<b>${fmt(r.c)}</b></span></div>
      <div class="grid two">${r.rec ? `<span>Bought (NQ)<b>${n(r.bought)}</b></span><span>Sold (NQ)<b>${n(r.sold)}</b></span>` : '<span>Bought<b>not recorded</b></span><span>Sold<b>not recorded</b></span>'}<span>Volume (MNQ)<b>${n(Math.round(r.v))}</b></span></div>
      <p style="margin:0">${r.near ? `${pts(r.gap)} points ${r.gap >= 0 ? 'under' : 'above'} ${G.the(r.near.name)}. ` : ''}${p ? `ATLAS then: ${state(p)[1].toLowerCase()}, $${p.risk} risk for $${p.win}.` : 'ATLAS had no plan here.'}</p>`;
  }
  function paper(L) {
    const T = S.T, px = D.price(T), { up, dn } = D.near(px, T);
    set($('say'), D.say(T, S.plans));
    const col = (l, d) => l ? `<b>${d ? '▼' : '▲'} ${Math.abs(l.px - px) >= 1000 ? fmt(Math.abs(l.px - px), 0) : pts(l.px - px)} pts</b><span>${l.name.replace("First half hour's", 'First 30 min')}</span>` : `<b>${d ? '▼' : '▲'} open</b><span>No level ${d ? 'below' : 'above'}</span>`;
    let bo = 0, so = 0; for (const b of D.tf[5]) if (b.rec && b.t + 300 <= T) { bo += b.bought; so += b.sold; } const f = bo + so ? bo / (bo + so) : null;
    set($('near'), `<div>${col(up)}</div><div>${f == null ? '<b>Bought / sold</b><span>' + (Object.keys(D.flow).length ? 'from 9:30 AM' : 'not recorded') + '</span>' : `<b>${(f * 100).toFixed(1)}% bought</b><div class="bal"><u style="width:${f * 100}%"></u><s></s></div><span>since 9:30 AM</span>`}</div><div>${col(dn, 1)}</div>`);
    set($('card'), S.read ? readCard(S.read) : planCard(L));
    set($('play'), S.play ? icons.pause : icons.play); $('play').setAttribute('aria-label', S.play ? 'Pause' : 'Play'); const fl = S.tu > .5; set($('roll'), fl ? icons.dial : icons.flat); $('roll').setAttribute('aria-label', fl ? 'Roll up into the dial' : 'Unroll into the flat chart');
    const tf = chart.tfNow || 15; set($('tf'), tf === 60 ? '1 hour' : tf + ' min'); $('tf').setAttribute('aria-label', 'Bar size, now ' + tf + ' minutes');
  }
  /* the scrub strip: the day as a thread, sessions brighter, news as ticks */
  function mini() {
    if (!D) return; const c = $('mini'), w = c.clientWidth, h = c.clientHeight, r = Math.min(3, devicePixelRatio || 1); if (c.width !== Math.round(w * r)) { c.width = Math.round(w * r); c.height = Math.round(h * r); } const g = c.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, w, h);
    const x = t => 9 + (t - D.t0) / (D.t1 - D.t0) * (w - 18), y = h / 2; g.lineCap = 'round'; const ln = (a, b, col, wd) => { g.strokeStyle = col; g.lineWidth = wd; g.beginPath(); g.moveTo(a, y); g.lineTo(b, y); g.stroke(); };
    ln(x(D.t0), x(D.t1), 'rgba(140,165,200,.28)', 2); for (const [n, a, b] of SESS) ln(x(D.t0 + a * 3600), x(D.t0 + b * 3600), n === 'New York' ? 'rgba(235,245,255,.42)' : n === 'London' ? 'rgba(130,212,255,.4)' : 'rgba(155,115,255,.5)', 3);
    ln(x(D.t0), x(S.T), 'rgba(225,240,255,.85)', 2); for (const n of D.news) { g.fillStyle = '#fff'; g.fillRect(x(n.t) - .75, y - 9, 1.5, 18); }
    for (const q of S.hist) if (q.tOn && q.tOn - G.EST <= S.T) { g.fillStyle = '#cfeaff'; g.beginPath(); g.arc(x(q.tOn - G.EST), y - 10, 2, 0, 7); g.fill(); }
    g.fillStyle = '#f2f8ff'; g.beginPath(); g.arc(x(S.T), y, 7, 0, 7); g.fill(); const k = $('scrub'); if (document.activeElement !== k || !S.drag) k.value = (S.T - D.t0) / (D.t1 - D.t0); k.setAttribute('aria-valuetext', clock(S.T));
  }

  // ------------------------------------------------------------------------------------------------ the loop
  const e3 = v => v < .5 ? 4 * v * v * v : 1 - Math.pow(-2 * v + 2, 3) / 2; let prev = 0, raf = 0;
  function rate() { const h = (S.T - D.t0) / 3600, live = S.plans && S.plans.some(p => p.state === 'on'); return live ? 340 : h < 2 ? 5200 : h < 15.2 ? 4300 : h < 18 ? 640 : 1300; }
  function frame(now) {
    raf = requestAnimationFrame(frame); const dt = Math.min(.05, (now - prev) / 1000 || .016), gap = now - prev; prev = now; let ani = false;
    if (S.story) ani = story(dt) || ani;
    if (S.play) { S.T = Math.min(D.tLast, S.T + (S.rate = mix(S.rate || 0, rate(), 1 - Math.exp(-dt * 3))) * dt); if (S.T >= D.tLast) { S.play = false; S.rate = 0; if (S.story) S.story = { k: 'end', t: 0 }; } if (S.follow) S.ft = S.T; ani = true; }
    if (Math.abs(S.tu - S.u) > .0005) { const k = calm() ? 1 : dt / 1.15; if (S.from == null || S.to !== S.tu) { S.from = S.u; S.to = S.tu; S.p = 0; } if (!S.pinch) { S.p = Math.min(1, S.p + k); S.u = mix(S.from, S.to, e3(S.p)); } ani = true; } else { S.u = S.tu; S.from = null; }
    if (!ani && !S.dirty && !S.easing) return; S.dirty = false;
    if (S.follow) S.ft = S.T - cl((S.fsx * 300 - 40) / 60, 0, 1) * 300; const C = chart.cam; if (S.u < .002) seamFrom = null; if (S.u < .002 || seamFrom == null) seamFrom = S.ft - D.t0 > 43200; const w = ss(0, .8, S.u); C.u = S.u; C.t = mix(chart.seam(seamFrom), S.ft, w); C.sx = Math.exp(mix(Math.log(chart.sx0), Math.log(S.fsx), ss(.1, 1, S.u))); chart.lean = .6 + (S.T - D.t0) / 82800 * 1.6;
    S.plans = plansAt(S.T); chart.plansNow = S.plans; const [lo, hi] = chart.want(S.T), g = S.snap || calm() ? 1 : 1 - Math.exp(-dt * (S.u > .01 && S.u < .99 ? 14 : 7)); C.lo = C.hi ? mix(C.lo, lo, g) : lo; C.hi = C.hi ? mix(C.hi, hi, g) : hi; S.easing = Math.abs(C.lo - lo) + Math.abs(C.hi - hi) > (hi - lo) * .0008; S.snap = false;
    const f = S.plans.find(p => p.id === S.focus) || S.plans[0]; if (S.hold) readAt(S.hold);
    chart.draw(S.T, { plans: S.plans, focus: f && f.id, read: S.read && { t: S.read.t, p: S.read.at, bar: S.read }, still: calm(), lit: S.T >= D.tLast && S.u < .5 && !S.play });
    paper(S.plans); mini();
    if (ani && gap > 24 && gap < 200 && !Q.get('dpr')) { if (++slow > 40 && dpr > 1.25) { dpr = Math.max(1.25, dpr - .25); slow = 0; layout(); } } else slow = Math.max(0, slow - 1);
  }
  /* the opening: the finished day, the hand sweeps back, the day plays, New York unrolls flat, then it rolls up again */
  function story(dt) {
    const s = S.story; s.t += dt;
    if (s.k === 'show' && s.t > 2.2) { s.k = 'back'; s.t = 0; s.T = S.T; }
    else if (s.k === 'back') { const q = Math.min(1, s.t / 1.7); S.T = mix(s.T, D.t0 + 900, e3(q)); S.ft = S.T; if (q >= 1) { S.story = { k: 'run', t: 0 }; S.play = true; } return true; }
    else if (s.k === 'run') { const h = (S.T - D.t0) / 3600; S.tu = h > 15.35 && h < 18.2 ? 1 : 0; }
    else if (s.k === 'end') { S.tu = 0; if (s.t > 1.5) S.story = null; }
    return s.k !== 'show';
  }
  const mine = () => { if (S.story) { S.story = null; S.T = Math.max(D.t0 + 60, S.T); if (S.tu !== S.u) S.tu = Math.round(S.tu); } S.dirty = true; };
  const roll = (flat, t) => { mine(); S.tu = flat ? 1 : 0; if (flat) { S.fsx = fitSx(); if (t != null && t < S.T - 5400) { S.ft = cl(t, D.t0, S.T); S.follow = false; } else { S.ft = S.T; S.follow = true; } } };
  const seek = (T, keep) => { mine(); S.play = false; S.T = cl(T, D.t0 + 60, D.tLast); if (!keep) S.read = null; if (S.follow || S.tu < .5) S.ft = S.T; S.dirty = true; };

  // ------------------------------------------------------------------------------------------------ fingers
  const pad = $('pad'), P = new Map(); let g = null;
  function readAt([x, y]) { const V = chart.V, [X, Y] = G.unbend(V, x, y), r = D.read(cl(V.T(X), D.t0, S.T - 1), S.T, chart.tfNow || 5); if (r) { r.at = Math.round(cl(V.P(Y), chart.cam.lo, chart.cam.hi) * 4) / 4; S.read = r; } }
  const offHold = () => { clearTimeout(g && g.h); S.hold = null; S.read = null; S.dirty = true; };
  pad.addEventListener('pointerdown', e => {
    pad.setPointerCapture(e.pointerId); P.set(e.pointerId, [e.clientX, e.clientY]); $('days').hidden = true; $('day').setAttribute('aria-expanded', false); S.read = null; S.hold = null;
    if (P.size === 1) { const [X] = G.unbend(chart.V, e.clientX, e.clientY); g = { x: e.clientX, y: e.clientY, X, T: S.T, ft: S.ft, mode: 0, t: performance.now(), flat: S.u > .5 }; g.h = setTimeout(() => { if (g && !g.mode && P.size === 1) { mine(); S.play = false; g.mode = 'read'; S.hold = [g.x, g.y]; } }, 260); }
    else if (P.size === 2) { offHold(); mine(); const [a, b] = [...P.values()], [X] = G.unbend(chart.V, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); g = { mode: 'pinch', d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, u: S.u, sx: S.fsx, T: cl(chart.V.T(X), D.t0, S.T), mx: (a[0] + b[0]) / 2 }; if (g.u < .5) { S.fsx = fitSx(); g.sx = S.fsx; } }
  });
  pad.addEventListener('pointermove', e => {
    if (!P.has(e.pointerId)) { if (e.pointerType === 'mouse' && !S.story && !S.play) { S.read = null; const V = chart.V, [, Y] = G.unbend(V, e.clientX, e.clientY); S.hold = Y > V.B.d0 && Y < V.B.v1 ? [e.clientX, e.clientY] : null; S.dirty = true; } return; }
    P.set(e.pointerId, [e.clientX, e.clientY]); if (!g) return; S.dirty = true;
    if (g.mode === 'pinch') { if (P.size < 2) return; const [a, b] = [...P.values()], q = Math.hypot(a[0] - b[0], a[1] - b[1]) / g.d; S.pinch = true; S.follow = false;
      if (g.u < .5) { S.u = S.tu = calm() ? +(q > 1.3) : cl((q - 1.04) / .9, 0, 1); S.ft = g.T; if (q > 1.94) S.fsx = Math.min(maxSx(), g.sx * q / 1.94); }
      else { const s = g.sx * q; S.fsx = cl(s, minSx(), maxSx()); const mx = (a[0] + b[0]) / 2; S.ft = cl(g.T - (mx - lay.flat.ax) / S.fsx, D.t0, D.t1); S.u = S.tu = calm() ? +(s > minSx() * .7) : cl((s / minSx() - .45) / .5, 0, 1); } return; }
    const dx = e.clientX - g.x, dy = e.clientY - g.y; if (g.mode === 'read') { S.hold = [e.clientX, e.clientY]; return; }
    if (!g.mode && Math.hypot(dx, dy) > 8) { clearTimeout(g.h); mine(); g.mode = g.flat ? 'pan' : 'turn'; const [X] = G.unbend(chart.V, e.clientX, e.clientY); g.X = X; g.T = S.T; g.ft = S.ft; g.x = e.clientX; g.sum = 0; return; }
    if (g.mode === 'pan') { S.follow = false; S.ft = cl(g.ft - (e.clientX - g.x) / S.fsx, D.t0 + 1800, Math.min(D.t1, S.T + 3 * 3600)); }
    if (g.mode === 'turn') { const c = [lay.cx, lay.cy]; if (Math.hypot(e.clientX - c[0], e.clientY - c[1]) < 26) return; const [X] = G.unbend(chart.V, e.clientX, e.clientY); let d = X - g.X; const full = 2 * Math.PI / chart.V.k; if (d > full / 2) d -= full; if (d < -full / 2) d += full; g.X = X; g.T = cl(g.T + d / chart.V.sx, D.t0 + 60, D.tLast); seek(g.T); }
  });
  const up = e => {
    if (!P.delete(e.pointerId) || !g) return; clearTimeout(g.h);
    if (g.mode === 'pinch') { if (P.size === 0) { S.pinch = false; if (S.u > 0 && S.u < 1) S.tu = g.u < .5 ? +(S.u > .3) : +(S.u > .75); S.from = null; g = null; } return; }
    if (g.mode === 'read') { offHold(); g = null; return; }
    if (!g.mode && e.type === 'pointerup') tap(e.clientX, e.clientY); g = null; S.dirty = true;
  };
  pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', up); pad.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse' && !P.size) { S.hold = S.read = null; S.dirty = true; } });
  let lt = 0;
  function tap(x, y) {
    const V = chart.V, [X, Y] = G.unbend(V, x, y), now = performance.now(), dbl = now - lt < 320; lt = now; S.hold = S.read = null;
    if (Y > V.B.d0 && Y < V.B.v1 + 16) { const tol = S.u > .5 ? 14 : 7; let hit = null, m = tol; for (const p of S.plans) for (const v of [p.px, p.entry, p.target, p.stop]) if (v != null && X > V.x((p.tOn || S.T) - 900)) { const d = Math.abs(V.y(v) - Y); if (d < m) { m = d; hit = p; } } if (hit && S.plans.length > 1 && hit.id !== S.focus && !dbl) { mine(); S.focus = hit.id; return; } }
    if (S.u < .5) { if (Y > V.B.v1 + 24) return; roll(true, Y < V.B.d0 - 6 ? null : V.T(X)); lt = 0; } else if (dbl) { mine(); S.fsx = fitSx(); S.ft = S.T; S.follow = true; }
  }
  pad.addEventListener('wheel', e => { e.preventDefault(); mine(); if (S.u < .5) { if (e.deltaY < 0) roll(true, chart.V.T(G.unbend(chart.V, e.clientX, e.clientY)[0])); return; } const V = chart.V, t = V.T(e.clientX - V.ox), s = S.fsx * Math.exp(-e.deltaY * .0016); if (s < minSx() * .9) return roll(false); S.fsx = cl(s, minSx(), maxSx()); S.follow = false; S.ft = cl(t - (e.clientX - lay.flat.ax) / S.fsx, D.t0, D.t1); }, { passive: false });
  addEventListener('keydown', e => { if (e.target.closest && e.target.closest('button,input,li')) return; const k = { ArrowLeft: -300, ArrowRight: 300 }[e.key]; if (k) seek(S.T + k); else if (e.key === ' ') { e.preventDefault(); $('play').click(); } else if (e.key === 'Enter') roll(S.tu < .5); });
  $('play').onclick = () => { const on = S.play || !!S.story; mine(); S.play = !on; S.rate = 0; if (S.play) { S.read = null; S.follow = true; if (S.T >= D.tLast - 60) S.T = D.t0 + 60; } };
  $('roll').onclick = () => roll(S.tu < .5); $('tf').onclick = () => { mine(); const t = chart.tfNow || 15; chart.tf = t === 5 ? 15 : t === 15 ? 60 : 5; };
  $('scrub').addEventListener('input', e => { S.drag = true; S.follow = true; seek(D.t0 + e.target.value * (D.t1 - D.t0)); }); $('scrub').addEventListener('change', () => { S.drag = false; });
  $('card').addEventListener('click', e => { if (!e.target.closest('#next')) return; mine(); const i = Math.max(0, S.plans.findIndex(p => p.id === S.focus)); S.focus = S.plans[(i + 1) % S.plans.length].id; });
  $('days').innerHTML = DIAL_DATA.map((d, i) => { const R = PL.day(d.day, Infinity).filter(q => q.state === 'won' || q.state === 'lost'); return `<li role="option" tabindex="0" data-i="${i}"><b>${d.name}, ${G.date(d.t1).slice(4)}</b><span>${R.length ? R.map(q => (q.usd < 0 ? '-$' : '+$') + Math.round(Math.abs(q.usd))).join(' and ') + ' for ATLAS' : 'ATLAS took nothing'}</span></li>`; }).join('');
  const pickDay = e => { const l = e.target.closest('li'); if (!l) return; mine(); $('days').hidden = true; $('day').setAttribute('aria-expanded', false); S.play = false; setDay(+l.dataset.i); if (!calm()) { S.tu = 0; S.story = { k: 'show', t: 1.2 }; } };
  $('days').onclick = pickDay; $('days').onkeydown = e => { if (e.key === 'Enter') pickDay(e); }; $('day').onclick = () => { const o = $('days').hidden; $('days').hidden = !o; $('day').setAttribute('aria-expanded', o); };
  addEventListener('resize', layout); document.addEventListener('visibilitychange', () => { cancelAnimationFrame(raf); if (!document.hidden) { prev = performance.now(); S.dirty = true; raf = requestAnimationFrame(frame); } }); chart.L.onback = () => { S.dirty = true; };

  // ------------------------------------------------------------------------------------------------ states
  const at = (i, h) => setDay(i, D0(i) + h * 3600), D0 = i => DIAL_DATA[i].t0;
  const STATES = { still: () => setDay(0), calm: () => setDay(0), open: () => { at(0, 16.4); S.tu = 1; }, flat: () => { setDay(0); S.tu = 1; }, plan: () => { at(1, 16.23); S.tu = 1; }, on: () => { at(1, 16.29); S.tu = 1; }, won: () => { at(1, 16.36); S.tu = 1; }, lost: () => { at(1, 10.9); S.tu = 1; }, ondial: () => at(1, 10.4), close: () => { at(1, 16.5); S.tu = 1; S.fsx = 100 / 300; }, lost2: () => { at(2, 17.6); S.tu = 1; }, news: () => { at(3, 14.8); } };
  function to(s) { S.story = null; S.play = false; S.read = null; (STATES[s] || STATES.still)(); if (s !== 'still' && s !== 'calm' && !STATES[s]) return; S.u = S.tu; if (S.tu) { const k = S.fsx; S.fsx = k; } S.snap = true; S.dirty = true; }
  window.look = { set: to, state: S, chart, get day() { return D; }, setData: f => { D = new G.Day(f, null); cache.live = D; chart.setDay(D); S.T = D.tLast; S.snap = S.dirty = true; } };
  layout(); setDay(0); const s0 = Q.get('s'); if (s0) { S.tu = 0; to(s0); } else if (!calm()) S.story = { k: 'show', t: 0 };
  if (Q.get('u')) S.u = S.tu = +Q.get('u'); frame(performance.now());
})(window.Dial);
