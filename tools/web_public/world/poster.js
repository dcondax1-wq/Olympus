// OLYMPUS HQ poster (day-olyworld 2026-12-07): the still night city for the 'off' tier (reduced motion / effects off) and phones without
// WebGL. Painted ONCE on a 2D canvas, from code (no image file): an aerial view down the central avenue to the Gateway ring, towers in
// three hazy layers with lit windows, the orange street grid converging on the portal, the landmarks' lights. Deterministic (seeded).
function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export function paintPoster(c, opts) {
  const g = c.getContext('2d'), W = c.width, H = c.height, R = rng(1207), k = (opts && opts.dpr) || 1;
  const hz = H * 0.3, vx = W * 0.5;                                     // the horizon and the vanishing point (the Gateway)
  // sky + haze
  let gr = g.createLinearGradient(0, 0, 0, H);
  gr.addColorStop(0, '#020309'); gr.addColorStop(0.2, '#0a0f22'); gr.addColorStop(0.3, '#1c2742'); gr.addColorStop(0.42, '#0b1222'); gr.addColorStop(1, '#03050a');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  // the Gateway ring on the horizon, a light filling it
  const rr = W * 0.13;
  gr = g.createRadialGradient(vx, hz - rr * 0.5, 0, vx, hz - rr * 0.5, rr * 2.6);
  gr.addColorStop(0, 'rgba(255,240,210,0.95)'); gr.addColorStop(0.18, 'rgba(255,205,130,0.45)'); gr.addColorStop(0.45, 'rgba(110,150,255,0.14)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H * 0.6);
  g.lineWidth = 4 * k; g.strokeStyle = 'rgba(255,214,140,0.9)'; g.beginPath(); g.arc(vx, hz - rr * 0.5, rr, 0, Math.PI * 2); g.stroke();
  g.lineWidth = 1.5 * k; g.strokeStyle = 'rgba(130,175,255,0.6)'; g.beginPath(); g.arc(vx, hz - rr * 0.5, rr * 1.09, 0, Math.PI * 2); g.stroke();
  // the ground: streets converging on the Gateway (orange), cross streets (amber), the two boulevards
  g.save(); g.globalCompositeOperation = 'lighter';
  for (let i = -14; i <= 14; i++) {
    const x1 = vx + i * W * 0.16, w0 = i === 0 ? 7 : Math.abs(i) % 3 === 1 ? 3 : 1.4;
    gr = g.createLinearGradient(0, hz, 0, H);
    gr.addColorStop(0, 'rgba(255,120,40,0)'); gr.addColorStop(0.4, 'rgba(255,120,40,' + (i === 0 ? 0.55 : 0.3) + ')'); gr.addColorStop(1, 'rgba(255,140,60,' + (i === 0 ? 0.9 : 0.5) + ')');
    g.strokeStyle = gr; g.lineWidth = w0 * k; g.beginPath(); g.moveTo(vx + i * 2 * k, hz); g.lineTo(x1, H); g.stroke();
  }
  for (let j = 1; j < 26; j++) {
    const y = hz + Math.pow(j / 26, 2.2) * (H - hz), a = 0.08 + 0.35 * (j / 26);
    g.strokeStyle = 'rgba(255,150,70,' + a + ')'; g.lineWidth = (j % 4 === 0 ? 2.4 : 1) * k; g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke();
  }
  for (const s of [-1, 1]) { g.strokeStyle = 'rgba(255,130,50,0.75)'; g.lineWidth = 5 * k; g.beginPath(); g.moveTo(vx, hz); g.lineTo(vx + s * W * 1.1, H); g.stroke(); }
  g.restore();
  // towers in three layers: far (small, hazy) to near (tall, dark), each with lit windows
  const layer = (n, y0, y1, hMin, hMax, wMin, wMax, haze, lit) => {
    for (let i = 0; i < n; i++) {
      const t = R(), y = y0 + (y1 - y0) * t, scale = 0.35 + t * 0.9;
      const x = R() * W, bw = (wMin + R() * (wMax - wMin)) * scale * k, bh = (hMin + R() * (hMax - hMin)) * scale * k;
      if (Math.abs(x - vx) < bw * 0.6 + W * 0.04 * scale) continue;                 // the avenue stays open
      const sh = 6 + haze * 14;
      g.fillStyle = 'rgb(' + (sh | 0) + ',' + ((sh + 5) | 0) + ',' + ((sh + 14) | 0) + ')';
      g.fillRect(x - bw / 2, y - bh, bw, bh);
      if (R() < 0.35) { g.fillRect(x - bw * 0.32, y - bh - bh * 0.12, bw * 0.64, bh * 0.12); if (R() < 0.4) g.fillRect(x - 1 * k, y - bh * 1.12 - 16 * k * scale, 2 * k, 16 * k * scale); }
      const cw = Math.max(2, 3.2 * scale * k), ch = Math.max(2, 4 * scale * k);
      for (let yy = y - bh + ch; yy < y - ch; yy += ch * 1.5) for (let xx = x - bw / 2 + cw * 0.5; xx < x + bw / 2 - cw; xx += cw * 1.6) {
        if (R() < lit) { const q = R(); g.fillStyle = q < 0.6 ? 'rgba(200,222,255,' + (0.45 + R() * 0.5) + ')' : q < 0.85 ? 'rgba(120,170,255,0.75)' : 'rgba(255,205,135,0.85)'; g.fillRect(xx, yy, cw * 0.7, ch * 0.6); }
      }
      // the street light on the lower floors
      gr = g.createLinearGradient(0, y - bh * 0.25, 0, y); gr.addColorStop(0, 'rgba(255,120,40,0)'); gr.addColorStop(1, 'rgba(255,120,40,0.18)');
      g.fillStyle = gr; g.fillRect(x - bw / 2, y - bh * 0.25, bw, bh * 0.25);
    }
  };
  layer(170, hz + 4 * k, hz + H * 0.12, 30, 90, 10, 22, 0.9, 0.3);
  layer(90, hz + H * 0.12, hz + H * 0.32, 60, 170, 18, 34, 0.5, 0.26);
  layer(40, hz + H * 0.32, H * 1.08, 120, 300, 30, 52, 0.15, 0.22);
  // Titan: the tallest tower, gold crown, left of the avenue
  const tx = vx - W * 0.16, tb = H * 0.66, th = H * 0.5, tw = W * 0.09;
  g.fillStyle = '#0a1120'; g.beginPath(); g.moveTo(tx - tw / 2, tb); g.lineTo(tx - tw * 0.36, tb - th); g.lineTo(tx + tw * 0.36, tb - th); g.lineTo(tx + tw / 2, tb); g.fill();
  for (let yy = tb - th + 10 * k; yy < tb; yy += 6 * k) for (let xx = -0.4; xx < 0.4; xx += 0.09) if (R() < 0.6) { g.fillStyle = 'rgba(190,220,255,' + (0.4 + R() * 0.5) + ')'; g.fillRect(tx + xx * tw, yy, tw * 0.05, 3 * k); }
  g.strokeStyle = 'rgba(255,200,110,0.95)'; g.lineWidth = 2 * k;
  for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(tx, tb - th + 14 * k + i * 10 * k, tw * (0.42 - i * 0.05), 4 * k, 0, 0, Math.PI * 2); g.stroke(); }
  g.fillStyle = 'rgba(255,230,180,0.95)'; g.fillRect(tx - 1 * k, tb - th - 40 * k, 2 * k, 40 * k);
  gr = g.createRadialGradient(tx, tb - th - 40 * k, 0, tx, tb - th - 40 * k, 40 * k); gr.addColorStop(0, 'rgba(255,220,150,0.9)'); gr.addColorStop(1, 'rgba(255,220,150,0)');
  g.fillStyle = gr; g.fillRect(tx - 40 * k, tb - th - 80 * k, 80 * k, 80 * k);
  // haze over everything far, a vignette
  gr = g.createLinearGradient(0, hz - H * 0.05, 0, hz + H * 0.25); gr.addColorStop(0, 'rgba(28,40,66,0)'); gr.addColorStop(0.35, 'rgba(28,40,66,0.35)'); gr.addColorStop(1, 'rgba(28,40,66,0)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
  gr = g.createRadialGradient(W / 2, H * 0.45, Math.min(W, H) * 0.3, W / 2, H * 0.5, Math.max(W, H) * 0.8); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.7)');
  g.fillStyle = gr; g.fillRect(0, 0, W, H);
}
