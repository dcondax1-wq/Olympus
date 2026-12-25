/* The cockpit, part 4: the instruments. Each one answers a trader's question; a tap opens it over the whole panel with the exact numbers. */
(function (G) {
  'use strict';
  const C = G.C, cl = G.cl, tx = G.text, TAU = Math.PI * 2;
  const wrap = (c, s, w, f) => { c.font = f; const out = []; let l = ''; for (const q of s.split(' ')) { const n = l ? l + ' ' + q : q; if (c.measureText(n).width > w && l) { out.push(l); l = q; } else l = n; } if (l) out.push(l); return out; }; G.wrap = wrap;
  const arc = (c, x, y, r, a, b, w, col) => { c.beginPath(); c.arc(x, y, r, a, b); c.lineWidth = w; c.strokeStyle = col; c.stroke(); };
  const needle = (c, x, y, a, r, tail, col = '#fff') => { c.save(); c.translate(x, y); c.rotate(a); c.fillStyle = 'rgba(0,0,0,.5)'; c.beginPath(); c.moveTo(-tail, 3); c.lineTo(r, 3); c.lineTo(-tail, 6); c.fill(); c.fillStyle = col; c.beginPath(); c.moveTo(-tail, -2.6); c.lineTo(r - 5, -1.1); c.lineTo(r, 0); c.lineTo(r - 5, 1.1); c.lineTo(-tail, 2.6); c.closePath(); c.fill(); c.restore(); };
  const hub = (c, x, y, r) => { const g = c.createRadialGradient(x - r * .3, y - r * .4, 0, x, y, r); g.addColorStop(0, '#5d6b7d'); g.addColorStop(1, '#161c25'); c.fillStyle = g; c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill(); };

  /* 1. speed: how fast price moves against a normal minute at this hour. Straight up = normal, left = slower, right = faster (3 times at the stop) */
  function speed(c, b, D, big) {
    const x = b.x + b.w / 2, y = b.y + (big ? 112 : b.h / 2), R = big ? 78 : Math.min(b.w, b.h) / 2 - 5, U = -Math.PI / 2, H = Math.PI * .75, A = v => U + (v < 1 ? (Math.max(0, v) - 1) * H : (Math.min(3, v) - 1) / 2 * H), s = D.speed;
    arc(c, x, y, R - 3.5, A(.75), A(1.25), 5, 'rgba(210,228,248,.30)');
    if (Math.abs(D.nx - 1) > .02) arc(c, x, y, R - 3.5, A(Math.min(1, D.nx)), A(Math.max(1, D.nx)), 5, s.x > 1 ? C.ice : 'rgba(150,172,200,.85)');
    for (const v of [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1, 1.2, 1.4, 1.6, 1.8, 2, 2.2, 2.4, 2.6, 2.8, 3]) { const mj = v === 0 || v === 1 || v === 2 || v === 3 || v === .5, a = A(v), r1 = R - 8, r2 = r1 - (mj ? 8 : 3.5); c.strokeStyle = mj ? '#e9f1fb' : 'rgba(170,190,215,.6)'; c.lineWidth = v === 1 ? 2.6 : mj ? 1.8 : 1; c.beginPath(); c.moveTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); c.lineTo(x + Math.cos(a) * r2, y + Math.sin(a) * r2); c.stroke(); if (v === .5 || v === 2) tx(c, v === 2 ? '2' : '\u00bd', x + Math.cos(a) * (R - 25), y + Math.sin(a) * (R - 25) + 5, { al: 'center', c: '#dbe7f4' }); }
    needle(c, x, y, A(D.nx), R - 13, 11); hub(c, x, y, 6);
    tx(c, s.x.toFixed(1) + 'x', x, y + (big ? 42 : 31), { al: 'center', s: big ? 22 : 18, b: 1 }); if (!big) tx(c, 'speed', x, y + 47, { al: 'center', c: C.dim });
    if (big) { const yy = detail(c, b, D, 'Speed', y + 76, [`The last 5 minutes moved ${s.pm.toFixed(1)} points a minute. Normal at this hour: ${s.nm.toFixed(1)}, the middle of the ${D.day.normal.n} sessions before.`]);
      const g = []; for (let i = 23; i >= 0; i--) { const t = Math.min(D.T, D.day.tLast) - i * 300; if (t > D.day.t0 + 600) g.push(D.day.speed(t)); } strip(c, b, yy + 2, g.map(q => q.pm), g.map(q => q.nm), 'Last 2 hours, points a minute. White line: normal.'); }
  }
  /* a small column chart along the foot of an opened instrument */
  function strip(c, b, y0, v, n, words, sign) {
    const x0 = b.x + 16, w = b.w - 32, y1 = b.y + b.h - 32, h = y1 - y0 - 6; tx(c, words, x0, b.y + b.h - 13, { c: C.dim }); if (h < 18 || !v.length) return; const m = Math.max(...v.map(Math.abs), ...(n || [0])) || 1, s = w / v.length, z = sign ? y1 - h / 2 : y1;
    v.forEach((q, i) => { const k = q / m * (sign ? h / 2 : h); c.fillStyle = sign && q < 0 ? C.vio2 : i === v.length - 1 ? '#e6f5ff' : sign ? C.ice : 'rgba(110,185,235,.7)'; c.fillRect(x0 + i * s + s * .14, Math.min(z, z - k), s * .72, Math.max(1, Math.abs(k))); });
    if (n) { c.beginPath(); n.forEach((q, i) => c.lineTo(x0 + (i + .5) * s, z - q / m * h)); c.strokeStyle = '#fff'; c.lineWidth = 1.5; c.setLineDash([4, 3]); c.stroke(); c.setLineDash([]); }
  }
  function detail(c, b, D, title, y, lines) { tx(c, title, b.x + 16, b.y + 26, { s: 16, b: 1 }); for (const l of lines) for (const q of wrap(c, l, b.w - 32, G.font(14))) { tx(c, q, b.x + 16, y, { s: 14, c: '#d5e1ef' }); y += 20; } return y; }

  /* 2. radar: price in the middle, the nearest levels ahead above and below, distance on the rings */
  function radar(c, b, D, big) {
    const AR = big ? D.around : D.around.filter(l => Math.abs(l.d) < 1000), up = AR.filter(l => l.d > 0).reverse(), dn = AR.filter(l => l.d <= 0), n = big ? 6 : 3, U = up.slice(0, n), N = dn.slice(0, n), x = b.x + 20, y = b.y + b.h / 2, R = big ? 82 : Math.min(b.h / 2 - 5, 66), rs = big ? [50, 100, 200, 400] : [25, 100, 250], mx = rs[rs.length - 1], f = d => R * Math.sqrt(Math.min(1.06, Math.abs(d) / mx));
    c.save(); c.beginPath(); c.moveTo(x, y); c.arc(x, y, R, -Math.PI * .46, Math.PI * .46); c.closePath(); const g = c.createRadialGradient(x, y, 0, x, y, R); g.addColorStop(0, 'rgba(90,165,220,.26)'); g.addColorStop(1, 'rgba(90,165,220,.04)'); c.fillStyle = g; c.fill(); c.restore();
    for (const r of rs) { arc(c, x, y, f(r), -Math.PI * .46, Math.PI * .46, 1, 'rgba(150,195,235,.38)'); }
    c.strokeStyle = 'rgba(150,195,235,.22)'; c.lineWidth = 1; c.beginPath(); for (const a of [-.46, -.23, 0, .23, .46]) { c.moveTo(x + 8 * Math.cos(a * Math.PI), y + 8 * Math.sin(a * Math.PI)); c.lineTo(x + R * Math.cos(a * Math.PI), y + R * Math.sin(a * Math.PI)); } c.stroke();
    if (D.ping != null && D.ping < 1) arc(c, x, y, Math.max(1, R * D.ping), -Math.PI * .46, Math.PI * .46, 1.6, `rgba(225,242,255,${.8 * (1 - D.ping)})`);
    const rh = big ? 20 : (b.h - 10) / 6.6, xr = b.x + b.w - 11, xl = x + R + (big ? 16 : 9);
    const row = (l, i, s) => { const yy = y + s * (rh * (i + .5) + rh * .3), a = s * Math.PI * (.10 + .32 * (i + .5) / n), r = f(l.d), bx = x + Math.cos(a) * r, by = y + Math.sin(a) * r, near = Math.abs(l.d) < 20 && !l.taken; c.strokeStyle = 'rgba(170,205,240,.26)'; c.lineWidth = 1; c.beginPath(); c.moveTo(bx + 5, by); c.lineTo(xl - 12, yy); c.lineTo(xl - 4, yy); c.stroke();
      c.beginPath(); c.arc(bx, by, near ? 4.4 : 3.2, 0, TAU); if (l.taken) { c.fillStyle = '#05080d'; c.fill(); c.strokeStyle = '#a9bdd4'; c.lineWidth = 1.3; c.stroke(); } else { c.fillStyle = near ? '#fff' : C.ice; c.fill(); }
      const p = (l.d > 0 ? '+' : '-') + G.pts(l.d); tx(c, big ? (l.taken ? l.short : l.name) + (l.taken ? `, swept ${G.clock(l.taken, false)}` : '') : l.short, xl, yy + 4.5, { c: l.taken ? '#93a3b8' : near ? '#fff' : C.txt }); tx(c, p, xr, yy + 4.5, { al: 'right', b: 1, c: l.taken ? '#a8b8cb' : '#fff' }); };
    U.forEach((l, i) => row(l, i, -1)); N.forEach((l, i) => row(l, i, 1));
    c.fillStyle = '#fff'; c.beginPath(); c.moveTo(x + 7, y); c.lineTo(x - 5, y - 5); c.lineTo(x - 2, y); c.lineTo(x - 5, y + 5); c.fill();
    if (big) { tx(c, 'Levels around the price', b.x + 16, b.y + 24, { s: 16, b: 1 }); tx(c, 'Points away. Rings: 50, 100, 200, 400.', b.x + 16, b.y + b.h - 13, { c: C.dim }); }
  }

  /* 3. the balance: contracts sold on the left pan, bought on the right */
  function balance(c, b, D, big) {
    const f = D.fight, x = b.x + b.w / 2, y = b.y + (big ? 66 : 29), L = big ? 96 : b.w / 2 - 24, a = D.tilt, dx = Math.cos(a) * L, dy = Math.sin(a) * L;
    c.strokeStyle = 'rgba(170,190,215,.4)'; c.lineWidth = 1; for (let i = -4; i <= 4; i++) { const q = i * .075; for (const s of [-1, 1]) { const r = L + 13; c.beginPath(); c.moveTo(x + s * Math.cos(q) * r, y + Math.sin(q) * r); c.lineTo(x + s * Math.cos(q) * (r + (i ? 3 : 7)), y + Math.sin(q) * (r + (i ? 3 : 7))); c.stroke(); } }
    c.fillStyle = 'rgba(120,140,165,.5)'; c.beginPath(); c.moveTo(x, y); const fh = big ? 34 : f ? 19 : 9; c.lineTo(x + 7, y + fh); c.lineTo(x - 7, y + fh); c.fill();
    c.strokeStyle = f ? '#eef6ff' : 'rgba(150,165,185,.5)'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(x - dx, y - dy); c.lineTo(x + dx, y + dy); c.stroke();
    const r = v => (big ? 26 : 12) * Math.sqrt(v / Math.max(1, Math.max(f.bought, f.sold)));
    if (f) { const r1 = r(f.sold), r2 = r(f.bought); c.lineWidth = 2; c.strokeStyle = C.vio; c.fillStyle = 'rgba(88,54,180,.75)'; c.beginPath(); c.arc(x - dx, y - dy, r1, 0, TAU); c.fill(); c.stroke(); c.fillStyle = C.ice; c.beginPath(); c.arc(x + dx, y + dy, r2, 0, TAU); c.fill(); }
    hub(c, x, y, 4.5); const yb = b.y + b.h;
    if (!big) { if (f) { tx(c, G.int(f.sold), b.x + 9, yb - 24, { b: 1, c: '#d6c6ff' }); tx(c, G.int(f.bought), b.x + b.w - 9, yb - 24, { al: 'right', b: 1, c: '#c6ecff' }); tx(c, 'sold', b.x + 9, yb - 9, { c: C.dim }); tx(c, 'bought', b.x + b.w - 9, yb - 9, { al: 'right', c: C.dim }); } else { tx(c, 'Bought and sold', x, yb - 24, { al: 'center', c: C.dim }); tx(c, 'not recorded', x, yb - 9, { al: 'center', c: C.dim }); } return; }
    if (!f) { detail(c, b, D, 'Bought against sold', b.y + 150, ['The recording has bought and sold only from 9:30 AM, and only for Dec 22 and 23. Here there is volume, but no sides.']); return; }
    tx(c, 'Bought against sold', b.x + 16, b.y + 26, { s: 16, b: 1 }); let yy = b.y + 118; const line = (n, q) => { if (!q) return; tx(c, n, b.x + 16, yy, { s: 14, c: C.dim }); tx(c, G.int(q.sold), b.x + b.w * .56, yy, { s: 14, al: 'right', c: '#d6c6ff' }); tx(c, G.int(q.bought), b.x + b.w * .77, yy, { s: 14, al: 'right', c: '#c6ecff' }); tx(c, (q.d > 0 ? '+' : '-') + G.int(Math.abs(q.d)), b.x + b.w - 16, yy, { s: 14, al: 'right', b: 1 }); yy += 22; };
    tx(c, 'sold', b.x + b.w * .56, yy, { al: 'right', c: C.dim }); tx(c, 'bought', b.x + b.w * .77, yy, { al: 'right', c: C.dim }); tx(c, 'more', b.x + b.w - 16, yy, { al: 'right', c: C.dim }); yy += 20; line('Last bar', D.f1); line('Last 3 bars', D.fight); line('Last hour', D.f12); line('Since 9:30', D.fday);
    strip(c, b, yy - 6, D.fday ? D.fday.bars.slice(-36).map(q => q.bought - q.sold) : [], null, 'Bought minus sold, closed 5-minute bars, NQ contracts.', 1);
  }

  /* 4. fuel: how much of a normal day's range is used */
  function range(c, b, D, big) {
    const r = D.range, x = b.x + b.w / 2, y = b.y + (big ? 122 : b.h - 27), R = big ? 84 : Math.min(b.w / 2 - 10, b.h - 36), A = v => Math.PI + cl(v, 0, 1.5) / 1.5 * Math.PI, u = r.r / r.day, w = big ? 12 : 7;
    arc(c, x, y, R, Math.PI, TAU, w, 'rgba(130,160,195,.2)'); arc(c, x, y, R, Math.PI, A(D.nr), w, C.ice2);
    for (let i = 0; i <= 12; i++) { const a = A(i / 8), m = i % 4 === 0; c.strokeStyle = m ? '#dfeaf7' : 'rgba(170,190,215,.5)'; c.lineWidth = m ? 1.6 : 1; c.beginPath(); c.moveTo(x + Math.cos(a) * (R - w / 2 - 2), y + Math.sin(a) * (R - w / 2 - 2)); c.lineTo(x + Math.cos(a) * (R - w / 2 - (m ? 8 : 5)), y + Math.sin(a) * (R - w / 2 - (m ? 8 : 5))); c.stroke(); }
    const an = A(r.now / r.day); c.fillStyle = '#fff'; c.save(); c.translate(x + Math.cos(an) * (R + w / 2 + 1), y + Math.sin(an) * (R + w / 2 + 1)); c.rotate(an); c.beginPath(); c.moveTo(0, 0); c.lineTo(7, -4); c.lineTo(7, 4); c.fill(); c.restore();
    tx(c, Math.round(u * 100) + '%', x, y - (big ? 10 : 1), { al: 'center', s: big ? 26 : 16, b: 1 });
    if (!big) { tx(c, `of a normal day`, x, b.y + b.h - 9, { al: 'center', c: C.dim }); return; }
    tx(c, 'Range used today', b.x + 16, b.y + 26, { s: 16, b: 1 }); detail(c, b, D, '', y + 32, [`${G.fmt(r.lo)} to ${G.fmt(r.hi)}: ${G.pts(r.r)} points so far.`, `By this time a normal day has used ${G.pts(r.now)} (the white mark). A whole normal day: ${G.pts(r.day)}, the middle of ${D.day.normal.n} sessions.`]); rail(c, b, D);
  }

  /* 5. the clock: time left in the bar */
  function clock(c, b, D, big) {
    const x = b.x + b.w / 2, y = b.y + (big ? 106 : b.h / 2 - 8), R = big ? 70 : Math.min(b.h / 2 - 12, 36), s = D.tf * 60, left = D.closed ? 0 : s - ((D.T % s) + s) % s, f = left / s; const N = big ? 60 : 30;
    for (let i = 0; i < N; i++) { const q = (i + .5) / N, a = -Math.PI / 2 + q * TAU, on = 1 - q <= f + .5 / N ? 1 : 0; c.strokeStyle = on ? (f < .2 ? '#fff' : C.ice) : 'rgba(140,165,195,.24)'; c.lineWidth = big ? 3 : 2.4; c.beginPath(); c.moveTo(x + Math.cos(a) * R, y + Math.sin(a) * R); c.lineTo(x + Math.cos(a) * (R - (big ? 10 : 6)), y + Math.sin(a) * (R - (big ? 10 : 6))); c.stroke(); }
    const t = Math.ceil(left), str = D.closed ? 'Closed' : t >= 3600 ? '60:00' : Math.floor(t / 60) + ':' + String(t % 60).padStart(2, '0'); tx(c, str, x, y + (big ? 10 : 5), { al: 'center', b: 1, s: D.closed ? (big ? 24 : 13) : big ? 32 : str.length > 4 ? 13 : 16 });
    if (!big) { tx(c, D.closed ? 'recording ended' : 'to bar close', x, b.y + b.h - 9, { al: 'center', c: C.dim }); return; }
    const nx = D.day.news.map(n => `${G.clock(n[0])} ${n[1]}`); detail(c, b, D, 'Clock', y + R + 28, [D.closed ? `The recording stops at ${G.clock(D.day.tLast)}.` : `This ${D.tf === 60 ? '1-hour' : D.tf + '-minute'} bar closes at ${G.clock(D.T + left)}. ${D.sess === 'After hours' ? 'After hours.' : D.sess + ' session.'}`, nx.length ? `News that day: ${nx.join(', ')}.` : 'No big news listed for this day in our calendar.']); hours(c, b, D);
  }

  /* 6. ATLAS: the plan in plain words */
  const ST = { waiting: 'waiting', close: 'close to a trade', on: 'in the trade', won: 'won', lost: 'lost', cancelled: 'plan dropped' };
  function plan(c, b, D, big) {
    const m = D.plan, x = b.x + 12, w = b.w - 24; let y = b.y + 20; const badge = D.badge; 
    if (!m) { tx(c, 'ATLAS', x, y, { b: 1 }); tx(c, badge, b.x + b.w - 12, y, { al: 'right', c: C.dim }); tx(c, 'No plan right now. It waits for price to reach a level', x, y + 24, { c: '#d5e1ef' }); tx(c, 'in its hours, 2:00 AM to noon.', x, y + 42, { c: '#d5e1ef' }); return; }
    const lit = m.state === 'on' || m.state === 'won' ? C.ice : m.state === 'lost' ? C.vio2 : m.state === 'close' ? '#fff' : 'rgba(150,170,195,.8)'; c.beginPath(); c.arc(x + 5, y - 4.5, 5, 0, TAU); if (m.state === 'waiting' || m.state === 'cancelled') { c.strokeStyle = lit; c.lineWidth = 1.6; c.stroke(); } else { c.fillStyle = lit; c.fill(); }
    tx(c, `ATLAS, ${!m.odds && m.state !== 'cancelled' && !m.tOn ? 'no trade as it stands' : ST[m.state]}`, x + 17, y, { b: 1, s: big ? 16 : 13 }); const slim = b.w < 340 || big; if (!slim) tx(c, badge, b.x + b.w - 12, y, { al: 'right', c: C.dim }); else tx(c, badge + (big && D.nPlans > 1 ? ` Plan ${D.pi + 1} of ${D.nPlans}, tap for the next.` : ''), x, b.y + b.h - 13, { c: C.dim });
    const fs = big ? 15 : 13, lh = big ? 21 : 17, rec = m.hist ? `Won ${m.hist.won} of ${m.hist.n} since ${m.hist.since.slice(0, 4)}, ${m.hist.avg < 0 ? '-' : '+'}$${Math.abs(Math.round(m.hist.avg))} a trade after costs.` : ''; y += lh + 2;
    const text = (m.future ? 'Next session, Monday. ' : '') + m.when, ls = wrap(c, text, w, G.font(fs)), mxl = big ? 9 : Math.max(2, Math.floor((b.h - 45) / lh)); ls.slice(0, mxl).forEach((l, i) => { tx(c, i === mxl - 1 && ls.length > mxl ? l.replace(/.{3}$/, '...') : l, x, y, { s: fs }); y += lh; });
    if (!big) { for (const l of wrap(c, rec, w, G.font(13))) { if (y < b.y + b.h - (slim ? 26 : 4)) tx(c, l, x, y, { c: C.dim }); y += lh; } if (slim && m.entry != null && m.target != null && y < b.y + b.h - 66) { y += 5; for (const [k, q, col] of [['Entry', m.entry, C.txt], ['Goal', m.target, '#c6ecff'], ['Stop', m.stop, '#d6c6ff']]) { if (y > b.y + b.h - 28) break; tx(c, k, x, y, { c: C.dim }); tx(c, G.fmt(q), x + 52, y, { b: 1, c: col }); y += 17; } } return; }
    y += 6; const kv = (k, v, col) => { tx(c, k, x, y, { s: 14, c: C.dim }); tx(c, v, x + 74, y, { s: 14, b: 1, c: col || C.txt }); y += 21; }, ab = m.about ? 'about ' : '';
    if (m.entry != null) { kv('Entry', ab + G.fmt(m.entry)); if (m.stop != null) kv('Stop', `${ab}${G.fmt(m.stop)}, ${G.pts(m.entry - m.stop)} points, -$${m.risk}`, '#d6c6ff'); if (m.target != null) kv('Goal', `${ab}${G.fmt(m.target)}, ${G.pts(m.target - m.entry)} points, +$${m.win}`, '#c6ecff'); }
    y += 4; for (const l of wrap(c, m.odds ? m.odds.text + ' Dollars are for one micro contract.' : rec, w, G.font(14))) { tx(c, l, x, y, { s: 14, c: '#d5e1ef' }); y += 20; }
    if (!m.future && y < b.y + b.h - 72) steps(c, b, D, m, x, w);
  }
  /* today's low to high as a rail, with what sits on it */
  function rail(c, b, D) {
    const r = D.range, x0 = b.x + 22, w = b.w - 44, y = b.y + b.h - 50, X = q => x0 + (q - r.lo) / Math.max(1, r.hi - r.lo) * w, p = D.day.profile(D.T), px = D.day.price(D.T); c.fillStyle = 'rgba(130,160,195,.22)'; c.fillRect(x0, y - 3, w, 6); c.fillStyle = 'rgba(90,170,230,.65)'; const a = X(Math.max(r.lo, p.a)), z = X(Math.min(r.hi, p.b)); c.fillRect(a, y - 3, z - a, 6); c.fillStyle = '#fff'; c.fillRect(X(px) - 1.5, y - 10, 3, 20);
    c.strokeStyle = C.ice; c.lineWidth = 1.6; c.beginPath(); c.moveTo(X(p.top), y - 7); c.lineTo(X(p.top), y + 7); c.stroke(); tx(c, `Value area ${G.fmt(p.a, 0)} to ${G.fmt(p.b, 0)}, 70% of the volume.`, b.x + 16, b.y + b.h - 13, { c: C.dim }); tx(c, 'low', x0 - 6, y - 12, { c: C.dim }); tx(c, 'high', x0 + w + 6, y - 12, { al: 'right', c: C.dim });
  }
  /* the 23 trading hours as one rail: sessions, news, now */
  function hours(c, b, D) {
    const x0 = b.x + 16, w = b.w - 32, y = b.y + b.h - 40, X = m => x0 + m / 1380 * w; for (const [n, a, z, al] of [['Asia', 0, 480, .3], ['London', 480, 930, .5], ['New York', 930, 1320, .85]]) { c.fillStyle = `rgba(150,195,235,${al})`; c.fillRect(X(a) + 1, y, X(z) - X(a) - 2, 5); tx(c, n, X(a) + 1, y + 22, { c: C.dim }); } for (const n of D.day.news) { const x = X((n[0] - D.day.t0) / 60); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(x, y - 9); c.lineTo(x + 4, y - 5); c.lineTo(x, y - 1); c.lineTo(x - 4, y - 5); c.fill(); } c.fillStyle = '#fff'; c.fillRect(X(Math.min(1380, (D.T - D.day.t0) / 60)) - 1, y - 6, 2, 17);
  }
  /* what happened to this plan so far */
  const SW = { waiting: 'watching', close: 'close', on: 'bought or sold', won: 'won', lost: 'lost', cancelled: 'dropped' };
  function steps(c, b, D, m, x, w) {
    const L = []; for (const s of m.steps) if (!L.length || L[L.length - 1].state !== s.state) L.push(s); const K = L.slice(-4), y = b.y + b.h - 58, s = w / Math.max(2, K.length); c.strokeStyle = 'rgba(150,190,230,.4)'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x + 5, y); c.lineTo(x + 5 + s * (K.length - 1), y); c.stroke(); K.forEach((q, i) => { const X = x + 5 + i * s; c.fillStyle = i === K.length - 1 ? '#fff' : C.ice2; c.beginPath(); c.arc(X, y, 4.5, 0, TAU); c.fill(); tx(c, G.clock(q.t - G.EST, false), X + 9, y - 8, { c: C.dim }); tx(c, q.state === 'on' ? (m.side === 'long' ? 'bought' : 'sold') : SW[q.state], X - 5, y + 21, { c: C.txt }); });
  }
  G.GAUGE = { speed, radar, balance, range, clock, plan };
})(window.CP = window.CP || {});
