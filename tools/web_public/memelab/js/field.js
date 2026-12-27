/* THE LIVING FIELD. One dot per recorded coin. Size = money in the pool, light = how much it traded in its first minutes, red haze = in danger, ash on the floor = dead.
   Canvas 2D with ready-made sprites. It stops when off screen or in a hidden tab; reduced motion = still pictures. */
const TAU = Math.PI * 2, rnd = seed => () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const ease = t => 1 - (1 - t) ** 3, fall = t => t * t * (2.2 - 1.2 * t);
const LIVE = 0, DANGER = 1, DEAD = 2, UNSEEN = 3;

export function field(canvas, data, { onPick, still = false } = {}) {
  const g = canvas.getContext('2d'), P = [], K = data.kinds.length;
  let W = 0, H = 0, dpr = 1, stop = 0, raf = 0, seen = false, moving = 0, art = null, picked = -1, frames = 0, bands = [];
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  function sprite(size, draw) { const c = document.createElement('canvas'); c.width = c.height = size; const x = c.getContext('2d'); x.translate(size / 2, size / 2); draw(x, size / 2); return c; }
  function paint() {
    const light = document.documentElement.getAttribute('data-scheme') === 'light';
    const orb = (hi, mid, lo) => sprite(128, (x, r) => {
      const a = x.createRadialGradient(-r * .34, -r * .38, r * .04, 0, 0, r); a.addColorStop(0, hi); a.addColorStop(.42, mid); a.addColorStop(1, lo);
      x.fillStyle = a; x.beginPath(); x.arc(0, 0, r - 1, 0, TAU); x.fill();
    });
    const halo = (c, k) => sprite(192, (x, r) => { const a = x.createRadialGradient(0, 0, r * .2, 0, 0, r); a.addColorStop(0, `rgba(${c},${k})`); a.addColorStop(.5, `rgba(${c},${k * .3})`); a.addColorStop(1, `rgba(${c},0)`); x.fillStyle = a; x.fillRect(-r, -r, r * 2, r * 2); });
    art = light ? { add: 'source-over', live: orb('#d9efff', '#5aaee6', '#1c74b4'), danger: orb('#ffe0e6', '#dc7590', '#a63a59'), glow: halo('46,140,208', .5), haze: halo('214,52,96', .55), ash: '#b98494', ring: '#0d1b29', unseen: '#8aa0b2', floor: css('--line') }
      : { add: 'lighter', live: orb('#f2fbff', '#6cbcf0', '#174a70'), danger: orb('#ffd3dc', '#c4536f', '#4c1a2a'), glow: halo('120,200,255', .62), haze: halo('240,52,96', .6), ash: '#8a4657', ring: '#ffffff', unseen: '#4a5f72', floor: css('--line') };
  }

  /* where everything lives: one band per kind, the living above, the ash heap on the floor */
  function layout() {
    const r = canvas.getBoundingClientRect(); if (!r.width) return;
    W = r.width; H = r.height; dpr = Math.min(2, devicePixelRatio || 1); canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const n = data.kinds.map(k => Math.sqrt(k.n)), sum = n.reduce((a, b) => a + b, 0), gap = 14, pad = 16, room = W - pad * 2 - gap * (K - 1); let x = pad;   // the canvas is wider than the text by its padding, so no halo is cut
    bands = n.map(v => { const w = room * v / sum, b = { x, w }; x += w + gap; return b; });
    canvas.parentElement.style.setProperty('--bands', bands.map(b => b.w.toFixed(1) + 'px').join(' '));
    const dot = W < 600 ? 2 : 2.6, step = dot * 2 + 1.6, rows = Math.max(...bands.map((b, k) => Math.ceil(data.kinds[k].n / Math.floor(b.w / step)))), top = H - rows * step * 1.02 - 22;
    bands.forEach((b, k) => {
      const mine = data.coins.map((c, i) => [c, i]).filter(([c]) => c[0] === k), R = rnd(97 + k * 31);
      const raw = l => l ? 1 + Math.min(4, Math.max(0, Math.log10(l / 100))) * 1.15 : 1;                          // size steps: every 10 times more money
      const area = mine.reduce((a, [c]) => a + raw(c[3][0]) ** 2 * Math.PI, 0), k2 = Math.min(W < 600 ? 4.6 : 8, Math.sqrt(b.w * top * .5 / area));
      const L = mine.map(([c, i]) => ({ i, c, r: raw(c[3][0]) * k2, x: 0, y: 0 }));
      L.forEach((p, j) => { p.x = b.x + ((j * .7548776662 + .31) % 1) * b.w; p.y = 12 + ((j * .5698402910 + .17) % 1) * (top - 24); });   // spread evenly first, then push apart
      for (let it = 0; it < 110; it++) for (let a = 0; a < L.length; a++) {
        const p = L[a];
        for (let q = a + 1; q < L.length; q++) { const o = L[q], dx = o.x - p.x, dy = o.y - p.y, m = p.r + o.r + 1.5, d2 = dx * dx + dy * dy; if (d2 < m * m) { const d = Math.sqrt(d2) || .01, f = (m - d) / d * .5; p.x -= dx * f; p.y -= dy * f; o.x += dx * f; o.y += dy * f; } }
        p.x = Math.max(b.x + p.r, Math.min(b.x + b.w - p.r, p.x)); p.y = Math.max(p.r + 12, Math.min(top - p.r, p.y));
      }
      const died = L.slice().sort((a, q) => { const f = c => { const s = c[4].indexOf(DEAD); return s < 0 ? 99 : s; }; return f(a.c) - f(q.c) || a.x - q.x; }), per = Math.floor(b.w / step);
      died.forEach((p, j) => { const row = Math.floor(j / per), col = j % per; p.fx = b.x + step / 2 + (row % 2 ? per - 1 - col : col) * step + (b.w - per * step) / 2; p.fy = H - step / 2 - 2 - row * step; });
      for (const p of L) { const o = P[p.i] || (P[p.i] = { ph: R() * TAU, sp: .5 + R() * .7 }); Object.assign(o, { i: p.i, c: p.c, hx: p.x, hy: p.y, fx: p.fx, fy: p.fy, dot, k2, raw, lit: p.c[2] == null ? .18 : Math.min(1, Math.log10(1 + p.c[2]) / 2.3) }); }
    });
    for (const p of P) { Object.assign(p, goal(p, stop)); p.from = null; }
    draw(performance.now());
  }
  const goal = (p, s) => { const st = p.c[4][s], dead = st === DEAD, un = st === UNSEEN; return { st, x: dead ? p.fx : p.hx, y: dead ? p.fy : p.hy, r: dead ? p.dot : un ? p.dot * 1.6 : Math.max(p.dot * 1.5, p.raw(p.c[3][s]) * p.k2) }; };

  function set(s, now) {
    const jump = still || now; stop = s; const t0 = performance.now();
    for (const p of P) { const to = goal(p, s); if (jump) { Object.assign(p, to); p.from = null; continue; }
      const was = p.st; p.from = { x: p.x, y: p.y, r: p.r, st: was }; p.to = to; p.t0 = t0 + (to.st === DEAD && was !== DEAD ? (p.ph / TAU) * 620 : (p.ph / TAU) * 160); p.d = to.st === DEAD && was !== DEAD ? 780 : 460; p.st = to.st; }
    moving = jump ? 0 : t0 + 1500; if (jump) draw(t0); else run();
  }

  function draw(now) {
    if (!art) paint(); frames++;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    g.strokeStyle = art.floor; g.lineWidth = 1; for (const b of bands) { g.beginPath(); g.moveTo(b.x, H - .5); g.lineTo(b.x + b.w, H - .5); g.stroke(); }
    const t = now / 1000;
    for (const p of P) if (p.from) {
      const k = Math.max(0, Math.min(1, (now - p.t0) / p.d)), dying = p.to.st === DEAD && p.from.st !== DEAD, e = ease(k), ey = dying ? fall(k) : e;
      p.x = p.from.x + (p.to.x - p.from.x) * e; p.y = p.from.y + (p.to.y - p.from.y) * ey; p.r = p.from.r + (p.to.r - p.from.r) * e; p.heat = dying ? 1 - k : 0;
      if (k >= 1) { p.from = null; p.heat = 0; }
    }
    const bob = p => still || p.from || p.st > DANGER ? 0 : Math.sin(t * p.sp + p.ph) * 1.6;
    g.globalCompositeOperation = art.add;
    for (const p of P) {
      const y = p.y + bob(p);
      if (p.heat > 0) { g.globalAlpha = p.heat; const s = Math.max(p.r, 6) * 4.4; g.drawImage(art.haze, p.x - s / 2, y - s / 2, s, s); }
      else if (p.st === DANGER) { g.globalAlpha = .85; const s = p.r * 4.2 + 8; g.drawImage(art.haze, p.x - s / 2, y - s / 2, s, s); }
      else if (p.st === LIVE && p.lit > .1) { g.globalAlpha = p.lit * .9; const s = p.r * (2.6 + p.lit * 1.6) + 4; g.drawImage(art.glow, p.x - s / 2, y - s / 2, s, s); }
    }
    g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
    for (const p of P) {
      const y = p.y + bob(p);
      if (p.st === DEAD && !p.from) { g.fillStyle = art.ash; g.fillRect(p.x - p.r, y - p.r, p.r * 2, p.r * 2); }
      else if (p.st === UNSEEN) { g.strokeStyle = art.unseen; g.lineWidth = 1; g.beginPath(); g.arc(p.x, y, p.r, 0, TAU); g.stroke(); }
      else { g.globalAlpha = p.st === LIVE ? .62 + p.lit * .38 : 1; g.drawImage(p.st === LIVE ? art.live : art.danger, p.x - p.r, y - p.r, p.r * 2, p.r * 2); g.globalAlpha = 1; }
    }
    if (picked >= 0 && P[picked]) { const p = P[picked], y = p.y + bob(p); g.strokeStyle = art.ring; g.lineWidth = 2; g.beginPath(); g.arc(p.x, y, p.r + 4, 0, TAU); g.stroke(); }
  }
  function loop(now) { raf = 0; draw(now); if (seen && !document.hidden && !still) raf = requestAnimationFrame(loop); }
  function run() { if (!raf && seen && !document.hidden && !still) raf = requestAnimationFrame(loop); }
  function halt() { if (raf) cancelAnimationFrame(raf); raf = 0; for (const p of P) if (p.from) { Object.assign(p, p.to); p.from = null; p.heat = 0; } if (W) draw(performance.now()); }

  canvas.addEventListener('click', e => {
    const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = -1, bd = 26;
    for (const p of P) { const d = Math.hypot(p.x - x, p.y - y) - p.r; if (d < bd) { bd = d; best = p.i; } }
    picked = best; if (still || !seen) draw(performance.now()); onPick(best < 0 ? null : data.coins[best], best);
  });
  new IntersectionObserver(es => { const was = seen; seen = es[es.length - 1].isIntersecting; if (seen && !was) run(); else if (!seen) halt(); }).observe(canvas);
  document.addEventListener('visibilitychange', () => document.hidden ? halt() : run());
  let rt = 0; new ResizeObserver(() => { const r = canvas.getBoundingClientRect(); if (Math.abs(r.width - W) < 1 && Math.abs(r.height - H) < 1) return; clearTimeout(rt); rt = setTimeout(layout, W ? 120 : 0); }).observe(canvas);
  new MutationObserver(() => { paint(); if (W) draw(performance.now()); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-scheme'] });
  paint(); layout();
  return { set, get running() { return !!raf; }, get frames() { return frames; }, get stop() { return stop; }, at: i => P[i], unpick() { picked = -1; } };
}
