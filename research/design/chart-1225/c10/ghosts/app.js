/* Ghost days, part 3: the page. State, fingers, words, the little story. Nothing here places, arms or sizes anything. */
(function (G) {
  'use strict';
  const $ = id => document.getElementById(id), Q = new URLSearchParams(location.search), calm = Q.get('s') === 'still' || Q.has('still') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const D = new G.Draw($('cv')), P = PLANNER.open(GHOST_PLANS.doc, GHOST_PLANS.state), score = GHOST_SCORE, days = {}, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), esc = t => String(t).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
  const st = { day: null, T: 990, held: null, sp: 4, pan: 0, tf: 5, tab: 'ghosts', ghost: null, planId: null, playing: false, cross: null, lo: 0, hi: 1, zoomY: 1, speed: 15 };
  let lib, W = 0, H = 0, wide = false, dpr = 2, fades = [], casts = new Map(), dirty = true, last = 0, raf = 0, story = false, sheetOpen = false;
  const day = () => st.day, kNow = () => clamp(Math.floor(st.T / 5 + 1e-6), 0, 276), tip = () => Math.min(st.T, day().end);
  function castAt(k) { const key = day().day + k; if (!casts.has(key)) { if (casts.size > 600) casts.clear(); casts.set(key, lib ? G.cast(lib, day().day, day().close, k, day().norm) : null); } return casts.get(key); }
  const box = () => { const top = wide ? 112 : 132, vol = wide ? 60 : 34, del = wide ? 44 : 26, bottom = wide ? H - 96 : 570; return { x: wide ? 24 : 0, y: top, w: (wide ? W - 404 - 24 : W) - 58, h: bottom - top - 20 - vol - del - 50, vol, del }; };

  /* the plan worth showing: the one asked for, else a running one, else the nearest still waiting, else one that ended in the last 90 minutes */
  function thePlan(all) {
    const T = st.T, px = day().price(T), ok = p => p.entry != null && p.stop != null, near = p => Math.abs(p.entry - px); let p = all.find(q => q.id === st.planId);
    return p || all.find(q => q.state === 'on') || all.filter(q => (q.state === 'won' || q.state === 'lost') && T - q.out < 90).pop() || all.filter(q => (q.state === 'waiting' || q.state === 'close') && ok(q) && q.target != null).sort((a, b) => near(a) - near(b))[0] || null;
  }
  function scene() {
    const d = day(), T = tip(), kn = kNow(), k = st.held ?? Math.min(kn, G.NB + 12), c = castAt(k), px = d.price(T), from = c ? d.by[k - 1] ? d.by[k - 1].c : px : px, tally = c && G.tally(lib, c, from), plans = d.plans(T), plan = thePlan(plans), lv = d.levels(T);
    const alive = lv.filter(l => l.taken == null && (l.id !== 'open' || T > 945)), up = alive.filter(l => l.px >= px).sort((a, b) => a.px - b.px)[0], dn = alive.filter(l => l.px < px).sort((a, b) => b.px - a.px)[0]; if (up) up.near = true; if (dn) dn.near = true;
    const vw = []; for (const b of d.b5) { const t = Math.min((b.i + 1) * 5, T); if (b.i * 5 >= T) break; if (st.held != null && b.i >= k) break; vw.push([t / 5, d.vwap(t)]); }
    return { box: box(), day: d, T, k, cast: c, from, tally, lib, bars: d.bars(T, st.tf), b5: d.bars(T, 5), px, sp: st.sp, pan: st.pan, tf: st.tf, held: st.held != null, plans, plan, levels: lv, up, dn, vwap: vw, profile: d.profile(T), news: d.news.filter(n => n.m <= T), tab: st.tab, ghost: st.ghost, fades, cross: st.cross, playing: st.playing, ranges: { Asia: span(d, 0, 480, T), London: span(d, 480, 930, T), 'New York': span(d, 930, 1380, T) }, lo: st.lo, hi: st.hi };
  }
  const span = (d, a, b, T) => { let h = -1e9, l = 1e9; for (const q of d.b5) if (q.i * 5 >= a && q.i * 5 < b && q.i * 5 + 5 <= T) { h = Math.max(h, q.h); l = Math.min(l, q.l); } return h > l ? Math.round(h - l) : 0; };
  function range(s) {
    const L = D.layout(s), i0 = L.inv(L.x), i1 = L.inv(L.x + L.w); let lo = 1e9, hi = -1e9; const add = v => { if (v < lo) lo = v; if (v > hi) hi = v; };
    for (const b of s.b5) if (b.i + 1 > i0 && b.i < i1) { add(b.h); add(b.l); } const near = s.sp >= 34;
    if (L.ghosts && L.seam < L.x + L.w - 30 && !near) { const t = s.tally.mv; const c0 = lo, c1 = hi, m = (hi - lo) * .95; add(Math.max(c0 - m, s.from + G.quant(t, .05))); add(Math.min(c1 + m, s.from + G.quant(t, .95))); if (s.ghost != null) { const g = s.cast.list.find(q => q.d === s.ghost); if (g) { add(s.from + G.at(lib, s.cast, g, G.NB - 1, 0)); } } }
    if (s.plan && st.tab === 'plan' && !near && s.plan.target != null) { add(s.plan.stop); add(s.plan.entry); if (Math.abs(s.plan.target - s.px) < 2.2 * (hi - lo)) add(s.plan.target); if (s.plan.odds) { const m = (hi - lo) * .17, a = [s.plan.stop, s.plan.target]; add(Math.min(...a) - m); if (Math.max(...a) < hi) add(Math.max(...a) + m); } }   // room for the words beyond the stop and the goal
    if (near && L.ghosts) { const j = Math.min(G.NB, s.k + L.ahead) - 1, v = s.cast.list.map(g => G.at(lib, s.cast, g, j, s.from)); add(Math.max(lo - 12, G.quant(v, .3))); add(Math.min(hi + 12, G.quant(v, .7))); } const pad = (hi - lo) * .05 + 1, m = (hi + lo) / 2, h = ((hi - lo) / 2 + pad) * st.zoomY; return [m - h, m + h];
  }

  /* ---- words ---- */
  const pts = v => { const n = Math.abs(Math.round(v)); return `${n} point${n === 1 ? '' : 's'}`; }, low = n => /^(Mon|Tue|Wed|Thu|Fri|New|Asia|London)/.test(n) ? n : n[0].toLowerCase() + n.slice(1), the = n => /^Last/.test(n) ? low(n) : /'s /.test(n) && !/^(First|Last)/.test(n) ? n : 'the ' + low(n);
  function matter(s) {
    const out = [], b = s.b5.filter(x => !x.live).slice(-3), u = s.up && s.up.px - s.px, d = s.dn && s.px - s.dn.px, near = s.up && (!s.dn || u <= d) ? s.up : s.dn;
    if (near) { const v = near === s.up ? u : d; out.push(v < 1 ? `Price is at ${the(near.name)}.` : `Price is ${pts(v)} ${near === s.up ? 'under' : 'above'} ${the(near.name)}.`); }
    if (b.length === 3) { if (b.every(x => x.d != null)) { const n = b.filter(x => x.d > 0).length; out.push(n === 3 ? 'Buyers won the last 3 bars.' : n === 0 ? 'Sellers won the last 3 bars.' : `Buyers won ${n} of the last 3 bars.`); } else { const n = b.filter(x => x.c > x.o).length; out.push(n === 3 ? 'The last 3 bars closed up.' : n === 0 ? 'The last 3 bars closed down.' : `${n} of the last 3 bars closed up.`); } }
    if (day().end <= s.T && !day().full) return `The recording stops here, at ${G.clock(day().end - 1)}. ` + (near ? out[0] : ''); return out.join(' ');
  }
  const row = k => score.rows.reduce((a, b) => Math.abs(b.k - k) < Math.abs(a.k - k) ? b : a), usd = v => `${v < 0 ? '-' : '+'}$${Math.abs(Math.round(v * 2)).toLocaleString('en-US')}`;
  function ghostsPanel(s) {
    if (!lib) return '<p class="big">Looking through the recorded days...</p>'; if (s.k >= G.NB) { const done = s.plans.filter(p => p.usd != null); return `<p class="big">The day is done.</p><p class="dim">The ghosts end at 4 PM. Move the time back to ask them again.</p><p class="dim" style="margin-top:8px">${done.length ? 'ATLAS mock-ups this session: ' + done.map(p => `${p.side === 'long' ? 'bought' : 'sold'} ${G.fmt(p.entry)}, ${p.usd < 0 ? '-' : '+'}$${Math.abs(Math.round(p.usd))}`).join('; ') + '.' : 'ATLAS took nothing this session.'}</p>`; }
    if (!s.cast) return `<p class="big">Too early to compare.</p><p class="dim">The ghosts come after the first hour of trading, at 7 PM.</p>`;
    const t = s.tally, r = row(s.k), more = t.up >= t.down, n = more ? t.up : t.down; let head, sub;
    if (s.ghost != null) { const g = s.cast.list.find(q => q.d === s.ghost), v = G.at(lib, s.cast, g, G.NB - 1, 0); head = `${G.date(g.day, true)}`; sub = `<span class="${v > 0 ? 'up' : 'dn'}">${G.signed(v)} points by 4 PM</span>`; }
    else { head = t.up === t.down ? `${t.up} higher, ${t.down} lower` : `${n} of 20 closed ${more ? 'higher' : 'lower'}`; sub = `middle ${G.signed(t.mid)} pts`; }
    let foot;
    if (s.ghost != null) { const g = s.cast.list.find(q => q.d === s.ghost); foot = `Number ${g.rank + 1} of 20 in likeness, out of ${s.cast.n.toLocaleString('en-US')} earlier days. Its moves are resized to today's normal day.`; }
    else if (s.held && s.T > s.k * 5 + 4) { const mv = s.px - s.from, a = s.tally.mv.filter(v => v > mv).length, fin = s.T >= Math.min(1320, day().end); foot = `Asked at ${G.clock(s.k * 5)}. Since then NQ is ${G.signed(mv) || 0} points; ${a} of the 20 ended above here.` + (fin && t.up !== t.down ? ((mv > 0) === more ? ' The majority had the side right' : ' The majority had the side wrong') + (day().full ? ' this time.' : ' when the recording stops.') : ''); }
    else foot = `Proves very little: at ${r.at} the majority was right ${Math.round(r.pct)}% of the time over ${r.days} days. Always saying "higher": ${Math.round(r.up)}%.`;
    return `<div class="row"><p class="big" style="white-space:nowrap">${head}</p><p style="font-size:15px;white-space:nowrap">${sub}</p></div><canvas id="jury" role="img" aria-label="The move of each of the twenty days by 4 PM"></canvas><p class="dim">${foot}</p>`;
  }
  function planPanel(s) {
    const p = s.plan, off = P.badge(Date.now() / 1000) || 'Mock-up.'; if (!p) { const n = s.plans.length; return `<p class="big">No plan right now.</p><p class="dim">${n ? `ATLAS looked at ${n} setup${n > 1 ? 's' : ''} so far this session; none is open.` : 'ATLAS has not seen one of its setups yet this session.'}</p><p class="dim">${off}</p>`; }
    const name = { waiting: 'Waiting', close: 'Close', on: 'On', won: 'Won', lost: 'Lost', cancelled: 'Cancelled' }[p.state], live = p.state === 'waiting' || p.state === 'close' || p.state === 'on';
    let g = ''; if (live && s.cast && p.target != null && p.odds) { const r = G.through(lib, s.cast, s.from, p, p.state === 'on'); g = p.state === 'on' ? `Ghosts from here: ${r.goal} reach the goal first, ${r.stop} the stop, ${r.open} neither.` : `Ghosts: ${r.got} of 20 come to that price; ${r.goal} then reach the goal, ${r.stop} the stop.`; }
    const h = p.hist, rec = h ? `Its record: won ${h.won} of ${h.n} since ${h.since.slice(0, 4)}, ${Math.abs(h.avg) < .5 ? 'about $0' : (h.avg < 0 ? '-$' : '+$') + Math.abs(Math.round(h.avg))} a trade after costs.` : 'Too few past cases to give odds.';
    return `<p style="margin-bottom:3px"><span class="pill ${p.state}">${name}</span><span class="dim">${off}</span>${s.plans.length > 1 ? `<button id="nextp">Setup ${s.plans.findIndex(q => q.id === p.id) + 1} of ${s.plans.length}</button>` : ''}</p><p style="font-size:15px;line-height:20px;color:#eef4ff">${esc(p.when)}</p><p class="dim" style="margin-top:3px">${rec}</p>${g ? `<p class="dim">${g}</p>` : ''}`;
  }
  function readPanel(s) {
    const x = st.cross, d = day(), L = D.L, i = Math.floor(L.inv(x.x)); const lv = s.levels.filter(l => l.taken == null || l.taken > i * 5).map(l => [Math.abs(l.px - x.p), l]).sort((a, b) => a[0] - b[0])[0], near = lv ? `${pts(lv[0])} ${lv[1].px > x.p ? 'under' : 'above'} ${the(lv[1].name)}` : '';
    if (i >= s.T / 5 && s.cast && i < G.NB) { const v = s.cast.list.map(g => G.at(lib, s.cast, g, i, s.from)), q = p => G.fmt(G.quant(v, p), 0), ab = v.filter(z => z > x.p).length; return `<p class="big" style="margin-bottom:6px">${G.clock(i * 5 + 5)}, still open</p><div class="read"><div><span>Highest</span><b>${q(1)}</b></div><div><span>Middle</span><b>${q(.5)}</b></div><div><span>Lowest</span><b>${q(0)}</b></div><div><span>This price</span><b>${G.fmt(x.p, 0)}</b></div></div><p class="dim" style="margin-top:8px">Half of the ghosts are between ${q(.25)} and ${q(.75)}. ${ab} of 20 are above this price. ${near}.</p>`; }
    const b = (i >= L.k && s.held ? s.b5 : s.bars).filter(q => q.i <= i).pop(); if (!b) return ''; const n = v => Math.round(v).toLocaleString('en-US'), e = Math.min((b.i + b.n) * 5, s.T), pl = d.plans(e).filter(p => !['cancelled'].includes(p.state)).pop(), lvB = d.levels(e).filter(l => l.taken == null || l.taken >= b.i * 5).map(l => [Math.abs(l.px - b.c), l]).sort((a, z) => a[0] - z[0])[0], said = pl ? `ATLAS then: ${{ waiting: 'waiting for', close: 'close to', on: 'in a trade from', won: 'had won from', lost: 'had lost from' }[pl.state]} ${G.fmt(pl.entry ?? pl.px, 0)}.` : 'ATLAS had no plan then.';
    const f = b.d != null; return `<div class="row"><p class="big">${G.clock(b.i * 5)}</p><p class="dim">${b.live ? 'still forming' : `${b.n * 5} minutes`}</p></div><div class="read" style="margin-top:4px"><div><span>Open</span><b>${G.fmt(b.o)}</b></div><div><span>High</span><b>${G.fmt(b.h)}</b></div><div><span>Low</span><b>${G.fmt(b.l)}</b></div><div><span>Close</span><b>${G.fmt(b.c)}</b></div><div><span>${d.unit} traded</span><b>${n(b.v)}</b></div><div><span>Bought${f ? ' (NQ)' : ''}</span><b class="up">${f ? n(b.bought) : 'no record'}</b></div><div><span>Sold${f ? ' (NQ)' : ''}</span><b class="dn">${f ? n(b.sold) : 'no record'}</b></div><div><span>Difference</span><b>${f ? G.signed(b.d) || '0' : 'no record'}</b></div></div><p class="dim" style="margin-top:6px">${lvB ? `Close ${pts(lvB[0])} ${lvB[1].px > b.c ? 'under' : 'above'} ${the(lvB[1].name)}. ` : ''}${said} Value area ${G.fmt(s.profile.lo, 0)} to ${G.fmt(s.profile.hi, 0)}.</p>`;
  }
  function jury(s) {
    const cv = $('jury'); if (!cv || !s.tally) return; const w = cv.clientWidth, h = cv.clientHeight, c = cv.getContext('2d'), L = s.cast.list.map((g, i) => ({ g, v: s.tally.mv[i] })).sort((a, b) => b.v - a.v), m = Math.max(...L.map(q => Math.abs(q.v)), 1), up = Math.max(0, L[0].v), dn = Math.max(0, -L[19].v), z = 7 + (h - 14) * up / (up + dn || 1), sc = (h - 14) / (up + dn || 1), p = w / 20; const key = [s.cast.day, s.cast.k, st.ghost, w, dpr, s.held && Math.round(s.px)].join(); cv._o = L; if (cv._k === key) return; cv._k = key; cv.width = w * dpr; cv.height = h * dpr; c.scale(dpr, dpr);
    c.fillStyle = 'rgba(150,170,220,.35)'; c.fillRect(0, z, w, 1); L.forEach((q, i) => { const x = i * p + p * .2, bw = p * .6, y = z - q.v * sc, f = st.ghost === q.g.d; c.globalAlpha = st.ghost != null && !f ? .35 : 1; if (q.v > 0) { c.fillStyle = f ? '#fff' : '#a9dcff'; c.fillRect(x, y, bw, z - y); } else { c.strokeStyle = f ? '#fff' : '#a57bff'; c.lineWidth = 1.2; c.fillStyle = '#1c1038'; c.fillRect(x, z, bw, y - z); c.strokeRect(x + .6, z + .6, bw - 1.2, Math.max(1, y - z - 1)); } });
    c.globalAlpha = 1; if (s.held && s.T > s.k * 5 + 4) { const y = clamp(z - (s.px - s.from) * sc, 1, h - 2); c.fillStyle = '#fff'; c.fillRect(0, y - .75, w, 1.5); }
  }
  let memo = {}; const put = (id, h) => { if (memo[id] !== h) { memo[id] = h; $(id).innerHTML = h; return true; } };
  const PLAY = '<svg width="18" height="20"><path d="M2 1l15 9-15 9z" fill="#fff"/></svg>', PAUSE = '<svg width="18" height="20"><path d="M2 1h5v18H2zM11 1h5v18h-5z" fill="#fff"/></svg>';
  function words(s) {
    put('price', G.fmt(Math.round(s.px * 4) / 4)); put('when', `${G.date(s.day.day)}, ${G.clock(Math.min(s.T, s.day.end - (s.T >= s.day.end ? 1 : 0)))} ET`); put('matter', esc(matter(s)));
    put('body', st.cross ? readPanel(s) : wide ? ghostsPanel(s) + `<div class="both">${planPanel(s)}</div>` : st.tab === 'plan' ? planPanel(s) : ghostsPanel(s)); if (!st.cross) jury(s);
    put('play', st.playing ? PAUSE : PLAY); $('play').setAttribute('aria-label', st.playing ? 'Pause' : 'Play'); put('hold', st.held != null ? 'Let go' : 'Hold ghosts'); $('hold').className = st.held != null ? 'on' : ''; put('day', G.date(s.day.day).replace(/^\w+, /, ''));
    const f = (s.T - 60) / (day().end - 60) * 100; $('scrub').children[1].style.width = $('scrub').children[2].style.left = clamp(f, 0, 100) + '%'; $('scrub').setAttribute('aria-valuetext', G.clock(s.T));
    document.querySelectorAll('[data-tab]').forEach(b => b.className = b.dataset.tab === st.tab ? 'on' : ''); document.querySelectorAll('[data-tf]').forEach(b => b.className = +b.dataset.tf === st.tf ? 'on' : '');
  }

  /* ---- time ---- */
  function haunt(s, dt) {                                       // ghosts that stay keep still, new ones are drawn in, old ones fade
    const c = s.cast, want = new Map(c ? c.list.map(g => [g.d, g]) : []); let moving = false;
    for (const f of fades) { const g = want.get(f.g.d); f.out = !g; if (g) { f.g = g; f.cast = c; want.delete(f.g.d); } }
    const run = st.playing && st.held == null, born = calm || run ? 1 : 0; for (const g of want.values()) fades.push({ g, cast: c, a: calm ? 1 : 0, grow: born, wait: born ? 0 : g.rank * .035 });   // drawn in when asked; while the day runs they only melt in and out
    for (const f of fades) { if (f.out) f.a -= calm ? 1 : dt * (run ? 2 : 3); else { if (f.wait > 0) { f.wait -= dt; moving = true; continue; } f.a = Math.min(1, f.a + dt * (run ? 2 : 3)); f.grow = Math.min(1, f.grow + dt * .8); } if (f.out || f.a < 1 || f.grow < 1) moving = true; }
    fades = fades.filter(f => !f.out || (f.a > 0 && c)); for (const f of fades) if (f.out && f.cast.k !== s.k) f.cast = { ...f.cast, k: s.k }; s.fades = fades; return moving;
  }
  function tick(t) {
    raf = 0; const dt = Math.min(.05, (t - last) / 1000 || .016); last = t; let go = false;
    if (st.playing) { st.T += dt * st.speed; go = true; if (st.T >= day().end) { st.T = day().end; st.playing = false; story = false; } }
    const s = scene(); if (haunt(s, dt)) go = true; const [lo, hi] = range(s), e = calm || !st.hiSet ? 1 : 1 - Math.exp(-dt * 7); st.hiSet = true; st.lo += (lo - st.lo) * e; st.hi += (hi - st.hi) * e; if (Math.abs(lo - st.lo) + Math.abs(hi - st.hi) > .3) go = true; else { st.lo = lo; st.hi = hi; } s.lo = st.lo; s.hi = st.hi;
    D.frame(s); words(s); pace(dt); if (go || dirty) { dirty = false; kick(); }
  }
  const kick = () => { if (!raf && !document.hidden) raf = requestAnimationFrame(tick); }, wake = () => { dirty = true; kick(); };
  let slow = 0; function pace(dt) { slow = slow * .95 + dt * .05; if (slow > .026 && dpr > 1.25 && !Q.has('dpr') && !calm) { dpr = Math.max(1.25, dpr - .25); slow = .016; D.size(W, H, dpr); } }
  document.addEventListener('visibilitychange', () => { last = performance.now(); wake(); });
  function size() { W = innerWidth; H = innerHeight; wide = W >= 900; if (!wide) { $('panel').style.top = ''; } D.size(W, H, dpr); st.hiSet = false; wake(); }
  addEventListener('resize', size);
  function play(on) { st.playing = on ?? !st.playing; if (st.playing && st.T >= day().end - 1) { st.T = st.held != null ? st.held * 5 : 480; } story = false; last = performance.now(); wake(); }
  function open(d, T, held) { st.day = days[d] ||= new G.Day(d, GHOST_DAYS.days[d], P, GHOST_LIB.shown[d]); st.T = T; st.held = held ?? null; st.ghost = st.planId = null; st.pan = 0; fades = []; st.hiSet = false; wake(); }

  /* ---- fingers ---- */
  const cv = $('cv'), F = new Map(); let press = 0, moved = 0, pinch = null, tapT = 0, fling = 0;
  const inBox = y => { const b = box(); return y > b.y - 20 && y < b.y + b.h + b.vol + b.del + 60; }, minSp = () => { const b = box(); return Math.max(.6, b.w * .57 / Math.max(60, Math.min(st.held ?? kNow(), 276))); };
  const cross = e => { const L = D.L, y = clamp(e.y - (e.touch ? 34 : 0), L.y, L.y + L.h); st.cross = { x: clamp(e.x, L.x, L.x + L.w - 1), p: Math.round((st.lo + (L.y + L.h - y) / L.h * (st.hi - st.lo)) * 4) / 4 }; wake(); };
  const limit = () => { const L = D.L, k = st.held ?? kNow(); st.pan = clamp(st.pan, 0, Math.max(0, k * st.sp - L.w * .3)); };
  cv.addEventListener('pointerdown', e => { if (!inBox(e.clientY)) return; cv.setPointerCapture(e.pointerId); const p = { x: e.clientX, y: e.clientY, touch: e.pointerType !== 'mouse' }; F.set(e.pointerId, p); moved = 0; clearTimeout(press); if (st.playing) play(false);
    if (F.size === 1) { p.axis = p.x > D.L.x + D.L.w; p.zy = st.zoomY; p.y0 = p.y; if (!p.axis) press = setTimeout(() => { if (moved < 8) cross(p); }, 260); } if (F.size === 2) { const [a, b] = [...F.values()]; st.cross = null; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), sp: st.sp, i: D.L.inv((a.x + b.x) / 2) }; wake(); } });
  cv.addEventListener('pointermove', e => { const p = F.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x; moved += Math.abs(dx) + Math.abs(e.clientY - p.y); p.x = e.clientX; p.y = e.clientY;
    if (F.size === 2 && pinch) { const [a, b] = [...F.values()], z = Math.hypot(a.x - b.x, a.y - b.y) / pinch.d; zoom(pinch.sp * z, (a.x + b.x) / 2, pinch.i); } else if (p.axis) { st.zoomY = clamp(p.zy * Math.exp((p.y - p.y0) / 160), .3, 4); wake(); } else if (st.cross) cross(p); else if (moved > 8) { clearTimeout(press); st.pan += dx; limit(); wake(); } });
  function zoom(sp, x, i) { st.sp = clamp(sp, minSp() , 150); const L = D.L, k = st.held ?? kNow(); if (i < k) { st.pan = 0; const l2 = D.layout({ box: box(), k, cast: castAt(k), sp: st.sp, pan: 0 }); st.pan = x - l2.X(i); } limit(); wake(); }
  const up = e => { const p = F.get(e.pointerId); if (!p) return; F.delete(e.pointerId); clearTimeout(press); if (F.size < 2) pinch = null; if (st.cross) { st.cross = null; wake(); return; } if (moved < 8 && e.type === 'pointerup') { const t = performance.now(); if (t - tapT < 320) { fit(); tapT = 0; } else { tapT = t; tap(p); } } };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', e => { e.preventDefault(); if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { st.pan -= e.deltaX; limit(); wake(); } else zoom(st.sp * Math.exp(-e.deltaY * .002), e.clientX, D.L.inv(e.clientX)); }, { passive: false });
  function fit() { st.sp = wide ? 9.5 : 5.2; st.pan = 0; st.zoomY = 1; st.ghost = null; wake(); }
  function tap(p) { const L = D.L, s = D.s; if (st.ghost != null) { st.ghost = null; return wake(); } if (!L.ghosts || p.x < L.seam + 12 || p.x > L.x + L.w + 6) return; let best = null, bd = 26; const i = clamp(Math.floor(L.inv(p.x)), L.k, G.NB - 1); for (const g of s.cast.list) { const d = Math.abs(D.Y(G.at(lib, s.cast, g, i, s.from)) - p.y); if (d < bd) { bd = d; best = g; } } st.ghost = best ? best.d : null; if (best) st.tab = 'ghosts'; wake(); }
  $('panel').addEventListener('click', e => { if (e.target.id !== 'nextp') return; const s = D.s, i = s.plans.findIndex(q => q.id === (s.plan && s.plan.id)); st.planId = s.plans[(i + 1) % s.plans.length].id; if (!wide) st.tab = 'plan'; wake(); });
  $('panel').addEventListener('pointerdown', e => { const j = e.target; if (j.id !== 'jury') return; const go = q => { const r = $('jury').getBoundingClientRect(), o = $('jury')._o, g = o && o[clamp(Math.floor((q.clientX - r.left) / r.width * 20), 0, 19)]; if (g) { st.ghost = g.g.d; wake(); } }; const was = st.ghost; go(e); if (was === st.ghost) { st.ghost = null; wake(); } const mv = q => go(q), end = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', end); removeEventListener('pointercancel', end); }; addEventListener('pointermove', mv); addEventListener('pointerup', end); addEventListener('pointercancel', end); });
  document.querySelectorAll('[data-tf]').forEach(b => b.onclick = () => { st.tf = +b.dataset.tf; st.sp = { 5: wide ? 9.5 : 5.2, 15: wide ? 4.2 : 2.6, 60: wide ? 2 : 1.05 }[st.tf]; st.pan = 0; wake(); });
  document.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { st.tab = b.dataset.tab; st.ghost = st.planId = null; wake(); });
  $('play').onclick = () => play(); $('hold').onclick = () => { if (st.held != null) st.held = null; else if (kNow() >= G.FIRST && kNow() < G.NB) st.held = kNow(); st.pan = 0; st.ghost = null; wake(); };
  const sc = $('scrub'), seek = e => { const r = sc.getBoundingClientRect(); let T = 60 + clamp((e.clientX - r.left) / r.width, 0, 1) * (day().end - 60); st.T = T >= day().end - 1 ? day().end : Math.round(T / 5) * 5; if (st.held != null && st.T < st.held * 5) st.held = Math.max(G.FIRST, Math.floor(st.T / 5)); st.playing = false; story = false; limit(); wake(); };
  sc.addEventListener('pointerdown', e => { sc.setPointerCapture(e.pointerId); seek(e); sc.onpointermove = seek; }); sc.addEventListener('pointerup', () => sc.onpointermove = null); sc.addEventListener('pointercancel', () => sc.onpointermove = null);
  sc.addEventListener('keydown', e => { const d = { ArrowRight: 5, ArrowLeft: -5 }[e.key]; if (d) { st.T = clamp(st.T + d, 60, day().end); st.playing = false; wake(); } });

  /* ---- sheets ---- */
  function sheet(html) { const c = $('sheet').firstElementChild; c.innerHTML = html + '<button class="close">Close</button>'; $('sheet').hidden = false; if (st.playing) play(false); c.querySelector('.close').focus({ preventScroll: true }); }
  const shut = () => { $('sheet').hidden = true; }; $('sheet').addEventListener('click', e => { if (e.target.id === 'sheet' || e.target.className === 'close') shut(); const p = e.target.closest('.pick'); if (p) { shut(); const d = p.dataset.d; open(d, 990, 198); st.tab = 'ghosts'; play(true); } });
  addEventListener('keydown', e => { if (e.key === 'Escape') shut(); });
  $('day').onclick = () => sheet('<h2>Recorded days</h2>' + GHOST_DAYS.order.map(d => { const x = days[d] ||= new G.Day(d, GHOST_DAYS.days[d], P, GHOST_LIB.shown[d]), pl = x.plans(x.end), won = pl.filter(p => p.state === 'won'), lost = pl.filter(p => p.state === 'lost'), t = [...won, ...lost].sort((a, b) => a.on - b.on).map(p => `${p.side === 'long' ? 'bought' : 'sold'} ${G.fmt(p.entry, 0)}, ${p.usd < 0 ? '-' : '+'}$${Math.abs(Math.round(p.usd))}`); return `<button class="pick" data-d="${d}">${G.date(d)}<span>${t.length ? 'ATLAS mock-up: ' + t.join('; ') : `ATLAS: no trade, ${pl.length} setups looked at`}${x.news.length ? `. News: ${esc(x.news[0].name)}` : ''}${x.full ? '' : `. Recorded until ${G.clock(x.end - 1)}`}</span></button>`; }).join(''));
  $('proof').onclick = () => { const r = score.rows, m = r[2]; sheet(`<h2>Do look-alike days work? Barely, if at all.</h2><p>For the last ${m.days + 1} full sessions the page asked the same question: which way did most of the 20 ghosts go from here to 4 PM, and was that right?</p><table><tr><th>Asked at</th><th>Ghosts right</th><th>Always "higher"</th><th>20 days picked blind</th></tr>${r.map(x => `<tr><td>${x.at}</td><td>${x.pct.toFixed(1)}%</td><td>${x.up.toFixed(1)}%</td><td>${x.blind.toFixed(1)}%</td></tr>`).join('')}</table><p>A coin gives 50%. With this many days, luck alone moves a number by about ${Math.round(m.margin)} points either way, so no ghost number here beats luck.</p><p>The middle path missed the real close by ${m.miss} points on average at 10:30. Saying "price stays where it is" missed by ${m.still}.</p><p>What the cloud is good for: a feel for how far a day can still go. The real close landed inside the middle half of the ghosts ${m.half}% of the time (a perfect cloud: 50%).</p><p style="font-size:14px;color:#a0aecb">How a ghost is picked: every full session before the shown day is laid over it from 6 PM to that minute, lined up on the price now, sized by its own normal day. The 20 with the smallest average gap stay. Nothing after that minute is used. Days tested: ${G.date(score.frm, true)} to ${G.date(score.to, true)}; ties are left out.</p>`); };

  /* ---- doors ---- */
  const S = { still: () => open('2026-12-23', 990, 198), calm: () => open('2026-12-23', 990), end: () => open('2026-12-23', 1271, 198), plan: () => { open('2026-12-23', 990); st.tab = 'plan'; }, on: () => { open('2026-12-02', 560); st.tab = 'plan'; }, won: () => { open('2026-12-02', 830); st.tab = 'plan'; }, lost: () => { open('2026-12-08', 1330 - 220); st.tab = 'plan'; }, wide: () => { open('2026-12-23', 990); st.sp = minSp(); }, near: () => { open('2026-12-23', 990); st.sp = 92; st.sp = wide ? 112 : 98; }, news: () => open('2026-12-04', 930, 186), full: () => open('2026-12-22', 1380) };
  window.look = { set(k) { if (!S[k]) return false; fit(); st.tab = 'ghosts'; st.playing = false; S[k](); return true; }, st, D, states: Object.keys(S) };
  if (Q.has('dpr')) dpr = +Q.get('dpr'); else dpr = Math.min(2, devicePixelRatio || 1);
  size(); fit(); const ask = Q.get('s'); open('2026-12-23', 990, 198); if (ask && S[ask]) S[ask](); if (Q.get('d') && GHOST_DAYS.days[Q.get('d')]) open(Q.get('d'), +Q.get('t') || 990, Q.has('hold') ? +Q.get('hold') : null);
  G.library(GHOST_LIB).then(l => { lib = l; casts.clear(); window.look.ready = true; wake(); if (!ask && !calm && !Q.get('d')) { story = true; setTimeout(() => { if (story && !st.playing && !document.hidden) { st.playing = true; last = performance.now(); wake(); } }, 3600); } });
  cv.addEventListener('pointerdown', () => { story = false; }, true);
})(window.Ghosts);
