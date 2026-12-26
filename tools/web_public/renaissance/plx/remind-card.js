/* Today as a picture for the lock screen (wave 12-26, p-remind), drawn on this phone. The top third stays black for the clock, the bottom for the
 * phone's own buttons. d = remind-core.js dayCard(). */
export const W = 1206, H = 2622;   // iPhone 16 Pro; a taller or shorter phone crops the empty parts
const FONT = 'Inter, -apple-system, "SF Pro Text", "Segoe UI", Roboto, Arial, sans-serif';
function wrap(g, text, width, max) {
  const out = []; let cur = ''; for (const w of String(text).split(/\s+/)) { const t = cur ? cur + ' ' + w : w; if (g.measureText(t).width <= width) { cur = t; continue; } if (cur) out.push(cur); cur = w; if (out.length === max) break; }
  if (out.length < max && cur) out.push(cur); else if (out.length === max) { let l = out[max - 1]; while (l && g.measureText(l + '…').width > width) l = l.slice(0, -1); out[max - 1] = l.trimEnd() + '…'; }
  return out.map((l) => { if (g.measureText(l).width <= width) return l; while (l && g.measureText(l + '…').width > width) l = l.slice(0, -1); return l + '…'; });
}
export function draw(d) {
  const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d'), x = 96, w = W - 192, end = H - 420; let y = 960;
  g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.textBaseline = 'alphabetic';
  g.fillStyle = '#F5F6F7'; g.font = `650 62px ${FONT}`; g.fillText(d.title, x, y); y += 26;
  if (d.sub) { g.fillStyle = '#9FD0F5'; g.font = `500 44px ${FONT}`; for (const l of wrap(g, d.sub, w, 2)) { y += 58; g.fillText(l, x, y); } }
  y += 44; g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(x, y, w, 2); y += 22;
  let left = d.more; const col = d.rows.some((r) => r.time) ? 236 : 56;
  d.rows.forEach((r, i) => {
    g.font = `500 46px ${FONT}`; const L = wrap(g, r.text, w - col, 2), need = 34 + L.length * 58; if (y + need > end - 70) { left += 1; return; } if (left > d.more) return;
    const y0 = y + 66; if (r.time) { g.fillStyle = '#9FD0F5'; g.font = `600 40px ${FONT}`; g.fillText(r.time, x, y0); } else { g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 3; g.beginPath(); g.roundRect(x + 2, y0 - 34, 36, 36, 9); g.stroke(); }
    g.fillStyle = '#F5F6F7'; g.font = `500 46px ${FONT}`; L.forEach((l, k) => g.fillText(l, x + col, y0 + k * 58)); y += need; if (i < d.rows.length - 1) { g.fillStyle = 'rgba(255,255,255,.10)'; g.fillRect(x + col, y + 6, w - col, 2); }
  });
  if (!d.rows.length) { g.fillStyle = '#A9AFB7'; g.font = `500 46px ${FONT}`; g.fillText('Nothing planned. The day is yours.', x, y + 66); y += 92; }
  if (left) { g.fillStyle = '#A9AFB7'; g.font = `500 40px ${FONT}`; g.fillText(`and ${left} more`, x + col, y + 66); }
  return c;
}
export const blob = (c) => new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error('no picture'))), 'image/png'));
