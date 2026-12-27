/* GOALS: the road picture (canvas). One road that runs to the horizon: its near end is the goal's first day, its far end the finish. Blue = done, the light bar
 * across it = today, thin lines = months, dots = milestones. Drawn from the goal's own numbers; it fills once when it opens and then stands still.
 * The words around it are normal page text (labels() says where they go), never painted. */
const Z = 2.1, S1 = 1 / (1 + Z), TAU = Math.PI * 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const LOW = 4;   // the first days sit a little up the road, else today and he would be off the picture
const seen = new Set();   // the fill plays once per goal and app open

/** where the road is at u (0 first day .. 1 finish) in a picture of W x H: { x, y, w (half width), s (nearness) } */
export function point(u, W, H) {   // w is measured level across, so it grows where the road runs sideways
  const p = at(u, W, H), q = at(u + 0.004, W, H), dy = Math.abs(q.y - p.y) || 0.001; return { ...p, w: p.w * clamp(Math.hypot(q.x - p.x, dy) / dy, 1, 1.45) };
}
function at(u, W, H) {
  const s = 1 / (1 + u * Z), n = (s - S1) / (1 - S1), wide = Math.min(W, 620), top = H * 0.2, low = H + 6;
  return { x: W / 2 + Math.sin(u * TAU * 0.86 - 0.5) * wide * 0.3 * Math.pow(s, 0.8) * (1 - 0.55 * u * u) + (u - 0.5) * wide * 0.06, y: top + (low - top) * n, w: wide * 0.135 * s, s };
}
/** words beside the road, the important ones first; one that would touch another is left out: [{ ...item, x, y, side }] */
export function labels(items, W, H) {
  const out = [];
  for (const it of items) {
    const p = point(clamp(it.at, LOW, 100) / 100, W, H), gap = Math.max(it.gap || 12, it.over ? p.w * it.over + 9 : 0), y = clamp(p.y, 16, H - 16), wid = (it.wide || 60) + 14, L = p.x - p.w - gap, R = W - p.x - p.w - gap, tall = it.tall || 20;
    for (const side of it.side ? [it.side] : R >= L ? ['r', 'l'] : ['l', 'r']) {
      if ((side === 'r' ? R : L) < wid) continue; const x0 = side === 'r' ? p.x + p.w + gap : p.x - p.w - gap - wid, box = [x0, y - tall / 2, x0 + wid, y + tall / 2];
      if (out.some((o) => box[0] < o.box[2] && box[2] > o.box[0] && box[1] < o.box[3] && box[3] > o.box[1])) continue;
      if (road(box, W, H)) continue;
      out.push({ ...it, x: side === 'r' ? x0 : W - (x0 + wid), y, side, box }); break;
    }
  }
  return out;
}
/** does the road itself run through this box? */
function road(b, W, H) { for (let i = 0; i <= 60; i++) { const p = point(i / 60, W, H); if (p.y > b[1] - 1 && p.y < b[3] + 1 && p.x + p.w > b[0] + 4 && p.x - p.w < b[2] - 4) return true; } return false; }

const PAL = {
  dark: { sky: ['#0F1A25', '#17181B'], land: '#14202B', ridge: '#1B2B39', road: ['#2E343C', '#22262C'], edge: '#59636F', dash: '#7D8896', lit: ['#2F74AC', '#7DBBEA'], glow: 'rgba(91,168,226,.55)', gate: 'rgba(200,214,230,.30)', now: '#ECEEF1', dot: '#17181B', done: '#4FA46C', ring: '#A9B4C0', gap: '#DC863B', flag: '#8EC1EC', bead: '#FFFFFF' },
  light: { sky: ['#DCEAF6', '#FFFFFF'], land: '#EEF4F9', ridge: '#D3E2EF', road: ['#C3CBD4', '#D9DEE4'], edge: '#8D97A3', dash: '#FFFFFF', lit: ['#2C6795', '#6EA9D6'], glow: 'rgba(50,109,152,.32)', gate: 'rgba(40,56,72,.26)', now: '#111111', dot: '#FFFFFF', done: '#3F6B4F', ring: '#5C6672', gap: '#D27625', flag: '#24557A', bead: '#FFFFFF' },
};
function strip(g, a, b, W, H, k, grow) {   // the road between a and b as one shape; k = share of its width
  const N = Math.max(2, Math.ceil((b - a) * 90)), L = [], R = [];
  for (let i = 0; i <= N; i++) { const u = a + ((b - a) * i) / N, p = point(u, W, H), w = p.w * k + (grow || 0) * p.s; L.push([p.x - w, p.y]); R.push([p.x + w, p.y]); }
  g.beginPath(); L.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); R.reverse().forEach((p) => g.lineTo(p[0], p[1])); g.closePath();
}
function paint(cv, W, H, d, dark, part) {
  const r = Math.min(3, window.devicePixelRatio || 1); if (cv.width !== Math.round(W * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
  const g = cv.getContext('2d'), P = PAL[dark ? 'dark' : 'light'], hy = H * 0.2; g.setTransform(r, 0, 0, r, 0, 0); g.clearRect(0, 0, W, H);
  let f = g.createLinearGradient(0, 0, 0, H * 0.5); f.addColorStop(0, P.sky[0]); f.addColorStop(1, P.sky[1]); g.fillStyle = f; g.fillRect(0, 0, W, H);
  const fin = point(1, W, H); f = g.createRadialGradient(fin.x, hy, 2, fin.x, hy, W * 0.42); f.addColorStop(0, P.glow); f.addColorStop(1, P.glow.replace(/[\d.]+\)$/, '0)')); g.globalAlpha = 0.55; g.fillStyle = f; g.fillRect(0, 0, W, H * 0.7); g.globalAlpha = 1;
  for (const [h, c, q] of [[0.085, P.ridge, 1.7], [0.05, P.land, 2.9]]) { g.fillStyle = c; g.beginPath(); g.moveTo(0, hy + 14); for (let x = 0; x <= W + 6; x += 6) g.lineTo(x, hy + 8 - H * h * (0.55 + 0.45 * Math.sin(x * 0.011 * q + q * 2) * Math.cos(x * 0.0047 * q + 1)) * (0.35 + 0.65 * Math.min(1, Math.abs(x - fin.x) / (W * 0.3)))); g.lineTo(W + 6, hy + 14); g.closePath(); g.fill(); }
  f = g.createLinearGradient(0, hy, 0, H); f.addColorStop(0, P.land); f.addColorStop(1, dark ? '#17181B' : '#FFFFFF'); g.fillStyle = f; g.fillRect(0, hy + 8, W, H);
  /* the road */
  g.fillStyle = P.edge; strip(g, -0.07, 1, W, H, 1, 2.2); g.fill();
  f = g.createLinearGradient(0, hy, 0, H); f.addColorStop(0, P.road[0]); f.addColorStop(1, P.road[1]); g.fillStyle = f; strip(g, -0.07, 1, W, H, 1); g.fill();
  const pct = d.pct == null ? 0 : (clamp(d.pct, 0, 100) / 100) * part;
  if (pct > 0.004) { g.save(); g.shadowColor = P.glow; g.shadowBlur = 18; f = g.createLinearGradient(0, H, 0, hy); f.addColorStop(0, P.lit[0]); f.addColorStop(1, P.lit[1]); g.fillStyle = f; strip(g, -0.07, pct, W, H, 0.9); g.fill(); g.restore(); }
  if (d.behind && part > 0.98) { g.globalAlpha = 0.34; g.fillStyle = P.gap; strip(g, pct, Math.max(pct, d.time / 100), W, H, 0.9); g.fill(); g.globalAlpha = 1; }   // the stretch between him and today
  /* the middle line, shorter and thinner with distance */
  for (let u = 0.012; u < 0.985; u += 0.021 + 0.018 * u) { const lit = u < pct; g.globalAlpha = lit ? 0.75 : 0.9; g.fillStyle = lit ? '#FFFFFF' : P.dash; strip(g, u, Math.min(0.99, u + 0.0105 + 0.004 * u), W, H, 0.035, 0.5); g.fill(); } g.globalAlpha = 1;
  const across = (u, k, c, th) => { const p = point(u, W, H); g.strokeStyle = c; g.lineWidth = th; g.lineCap = 'round'; g.beginPath(); g.moveTo(p.x - p.w * k, p.y); g.lineTo(p.x + p.w * k, p.y); g.stroke(); return p; };
  for (const u of d.gates) across(u / 100, 1.06, P.gate, 1.4);
  for (const s of d.stops) { const p = point(s.at / 100, W, H), q = Math.max(3.2, 7 * p.s); g.beginPath(); g.arc(p.x + p.w * 1.02, p.y, q, 0, TAU); g.fillStyle = s.done ? P.done : P.dot; g.fill(); g.lineWidth = 2; g.strokeStyle = s.done ? '#FFFFFF' : P.ring; g.stroke(); }
  if (d.time != null) across(clamp(d.time, LOW, 100) / 100, 1.22, P.now, 3);
  /* the finish: a mast with a ring of light */
  const mh = H * 0.115; g.strokeStyle = P.flag; g.lineWidth = 2.4; g.beginPath(); g.moveTo(fin.x, fin.y); g.lineTo(fin.x, fin.y - mh); g.stroke(); g.fillStyle = P.flag; g.beginPath(); g.moveTo(fin.x + 1, fin.y - mh); g.lineTo(fin.x + 19, fin.y - mh + 6); g.lineTo(fin.x + 1, fin.y - mh + 12); g.closePath(); g.fill();
  if (d.pct != null) { const p = point(clamp(pct, LOW / 100, 1), W, H), q = Math.max(6, 13 * p.s); g.save(); g.shadowColor = P.lit[1]; g.shadowBlur = 16; g.fillStyle = P.lit[0]; g.beginPath(); g.arc(p.x, p.y, q + 3, 0, TAU); g.fill(); g.restore(); g.fillStyle = P.bead; g.beginPath(); g.arc(p.x, p.y, q, 0, TAU); g.fill(); g.fillStyle = P.lit[0]; g.beginPath(); g.arc(p.x, p.y, q * 0.46, 0, TAU); g.fill(); }
}
/** put a road into box (a positioned element): d = { id, pct, time, gates: [at], stops: [{ at, done }], words: [{ at, text, cls, wide, side }] } */
export function show(box, d, api) {
  const h = api.ui.h, cv = h('canvas', { 'aria-hidden': 'true' }), W0 = () => box.clientWidth, H0 = () => box.clientHeight; let raf = 0, lw = 0, tags = []; box.append(cv);
  const place = (W, H) => { tags.forEach((t) => t.remove()); tags = labels(d.words, W, H).map((l) => h('span', { class: 'gr-w ' + l.cls + (l.side === 'l' ? ' l' : ''), style: `${l.side === 'l' ? 'right' : 'left'}:${Math.round(l.x)}px;top:${Math.round(l.y)}px`, text: l.text })); box.append(...tags); };
  const draw = (part) => { const W = W0(), H = H0(); if (!W || !H) return; if (W !== lw) { lw = W; place(W, H); } paint(cv, W, H, d, api.dark(), part); };
  const still = () => { cancelAnimationFrame(raf); draw(1); };
  const ro = new ResizeObserver(() => { if (W0() && W0() !== lw) still(); }); ro.observe(box);
  api.signal.addEventListener('abort', () => { ro.disconnect(); cancelAnimationFrame(raf); }, { once: true }); api.bus.on('theme', still);
  if (seen.has(d.id) || api.calm() || !d.pct) { seen.add(d.id); draw(1); return; }
  seen.add(d.id); let t0 = 0; draw(0.001); const step = (t) => { if (!box.isConnected) return; t0 = t0 || t; const k = Math.min(1, (t - t0) / 900); draw(1 - Math.pow(1 - k, 3)); if (k < 1) raf = requestAnimationFrame(step); }; raf = requestAnimationFrame(step);
}
