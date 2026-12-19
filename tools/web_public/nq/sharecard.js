// SHARE CARD (day-sharecard 2026-11-27; owner: "when we have good days I want a sick image to post on insta that shows daily PNL").
// Pure model + canvas drawing, no network, no storage. share.html gathers the day (live: the PC's post through livecore.js; a past day:
// replay/<day>.json, the bots' BACKTEST twins = stamped "BACKTEST" on the card) and calls:
//   const M = cardModel(src);            // src = { day, total, accounts: [{ name, usd, balance }], trades: [{ name, side, usd, r, t, xt, entry, exit }],
//                                         //         streak: { kind: 'W'|'L', n }, week, bars: [[t, o, h, l, c], ...], source: 'live'|'backtest' }
//   draw(canvas, M, { size: 'post'|'story', style: 'prime'|'neon'|'clean'|'vault', hideBalances, hideUsd })   (prime = the default since day-cardfx 12-01)
//   textOf(M, opts) -> every string the card draws (tests: no account number / firm id ever reaches the image)
// Names only: "Zlarior 50K", "ATLAS 25K funded"; any 4+ digit run, firm prefix id or e-mail is cut before drawing.
export const SIZES = { post: [1080, 1350], story: [1080, 1920] };
export const STYLES = ['prime', 'neon', 'clean', 'vault'];
const C = { bg: '#000000', card: '#121519', line: '#2f3236', line2: '#3c3f43', glow: '#7a7d81', gold: '#4baff1', mint: '#77db89', red: '#ff5d6c', ink: '#eef1f5', dim: '#9fa2a6', faint: '#676a6e' };
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/** a display name with nothing that identifies an account: digits runs >= 4, firm-id prefixes, e-mails, "#123456" go */
export function cleanName(s) {
  let t = String(s || '').replace(/\S+@\S+/g, '')
    .replace(/\b[A-Z]{2,8}[-_]?\d{4,}\w*\b/gi, '')          // firm-prefixed ids (letters + 4 or more digits)
    .replace(/\.{2,}\s*\d+/g, '')                          // "...7316"
    .replace(/#?\b\d{4,}\b/g, '').replace(/#\s*$/, '').replace(/\s{2,}/g, ' ').trim();
  t = t.replace(/^[-·:,]+|[-·:,]+$/g, '').trim();
  return t.slice(0, 26) || 'Account';
}
export const usd = (v, sign = true) => (num(v) === null ? '-' : `${sign ? (v > 0 ? '+' : v < 0 ? '−' : '') : v < 0 ? '−' : ''}$${Math.abs(Math.round(v)).toLocaleString('en-US')}`);
export const rr = (v) => (num(v) === null ? '-' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}R`);
export function niceDate(day) {
  try { return new Date(`${day}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }); } catch (_) { return day; }
}

export function cardModel(src) {
  const S = src && typeof src === 'object' ? src : {};
  const trades = (Array.isArray(S.trades) ? S.trades : []).filter((t) => t && num(t.usd) !== null)
    .map((t) => ({ ...t, name: cleanName(t.name) })).sort((a, b) => (a.t || 0) - (b.t || 0));
  const accounts = (Array.isArray(S.accounts) ? S.accounts : []).filter((a) => a && num(a.usd) !== null && Math.round(a.usd) !== 0)
    .map((a) => ({ name: cleanName(a.name), usd: a.usd, balance: num(a.balance) })).sort((a, b) => b.usd - a.usd).slice(0, 4);
  const total = num(S.total) ?? trades.reduce((s, t) => s + t.usd, 0);
  const wins = trades.filter((t) => Math.round(t.usd) > 0).length, losses = trades.filter((t) => Math.round(t.usd) < 0).length;
  const rs = trades.map((t) => num(t.r)).filter((x) => x !== null);
  const st = S.streak && num(S.streak.n) ? S.streak : null;
  return {
    day: S.day || '', date: niceDate(S.day || ''), total, green: total > 0, flat: Math.abs(total) < 0.5,   /* day-appqa: $0 is not a red day */ source: S.source === 'backtest' ? 'backtest' : 'live',
    accounts, trades, ...(S.nt && !trades.length && accounts.length   // 12-01: NinjaTrader's per-account $ (hand closes): count green / red accounts
      ? { n: accounts.length, unit: 'account', wins: accounts.filter((a) => Math.round(a.usd) > 0).length, losses: accounts.filter((a) => Math.round(a.usd) < 0).length,
          emoji: accounts.map((a) => (Math.round(a.usd) > 0 ? '✅' : Math.round(a.usd) < 0 ? '❌' : '➖')).join('') }
      : { n: trades.length, unit: 'trade', wins, losses, emoji: trades.map((t) => (Math.round(t.usd) > 0 ? '✅' : Math.round(t.usd) < 0 ? '❌' : '➖')).join('') }),
    r: rs.length ? rs.reduce((s, x) => s + x, 0) : null,
    streak: st ? `${st.n} ${st.kind === 'W' ? 'win' : 'loss'}${st.n === 1 ? '' : st.kind === 'W' ? 's' : 'es'} in a row` : null,
    week: num(S.week), bars: Array.isArray(S.bars) ? S.bars.filter((b) => Array.isArray(b) && b.length >= 5 && b.every((x) => num(x) !== null)) : [],
  };
}

/** every string the card will draw, in order (also the test's privacy surface) */
export function textOf(M, opts) {
  const o = opts || {}, out = [];
  out.push('OLYMPUS · NQ', M.date);
  out.push(o.hideUsd ? (M.r !== null ? rr(M.r) : (M.green ? 'GREEN DAY' : M.flat ? 'FLAT DAY' : 'RED DAY')) : usd(M.total));
  out.push(o.hideUsd ? 'day result in R' : 'day P&L');
  if (M.source === 'backtest') out.push('BACKTEST · not a live result');
  for (const a of M.accounts) {
    out.push(a.name);
    out.push(o.hideUsd ? (a.usd > 0 ? 'green' : 'red') : usd(a.usd));
    if (!o.hideBalances && !o.hideUsd && a.balance !== null) out.push(`balance ${usd(a.balance, false)}`);
  }
  out.push(M.unit === 'account' ? `${M.wins}/${M.n} accounts green` : `${M.n} ${M.unit || 'trade'}${M.n === 1 ? '' : 's'}`, M.emoji || '—');
  if (M.r !== null && !o.hideUsd) out.push(rr(M.r));
  if (M.streak) out.push(M.streak);
  if (M.week !== null) out.push(o.hideUsd ? (M.week > 0 ? 'week green' : 'week red') : `week ${usd(M.week)}`);
  return out.filter((x) => x !== null && x !== undefined && x !== '');
}

// ------------------------------------------------------------------------------------------------ drawing
function rrect(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
const FONT = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif';
function font(px, w = 700) { return `${w} ${px}px ${FONT}`; }

const THEME = {
  neon: { bg: (g, W, H) => { g.fillStyle = C.bg; g.fillRect(0, 0, W, H); const rg = g.createRadialGradient(W * 0.5, H * 0.18, 10, W * 0.5, H * 0.18, W * 0.95);
      rg.addColorStop(0, 'rgba(122, 125, 129, .55)'); rg.addColorStop(0.45, 'rgba(122, 125, 129, .12)'); rg.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = rg; g.fillRect(0, 0, W, H);
      g.strokeStyle = 'rgba(122, 125, 129, .10)'; g.lineWidth = 1; for (let y = 0; y < H; y += 54) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); } },
    panel: 'rgba(18, 21, 25, .82)', edge: C.line2, glow: 22, big: C.gold },
  clean: { bg: (g, W, H) => { const lg = g.createLinearGradient(0, 0, 0, H); lg.addColorStop(0, '#0f1012'); lg.addColorStop(1, '#000'); g.fillStyle = lg; g.fillRect(0, 0, W, H); },
    panel: 'rgba(18, 21, 25, .95)', edge: C.line, glow: 0, big: C.ink },
  vault: { bg: (g, W, H) => { g.fillStyle = '#040507'; g.fillRect(0, 0, W, H); const lg = g.createLinearGradient(0, 0, W, H); lg.addColorStop(0, 'rgba(60, 63, 67, .42)');
      lg.addColorStop(0.5, 'rgba(122, 125, 129, .08)'); lg.addColorStop(1, 'rgba(47, 50, 54, .30)'); g.fillStyle = lg; g.fillRect(0, 0, W, H);
      g.strokeStyle = 'rgba(75,175,241,.35)'; g.lineWidth = 3; rrect(g, 24, 24, W - 48, H - 48, 40); g.stroke(); g.strokeStyle = 'rgba(75,175,241,.12)'; g.lineWidth = 1; rrect(g, 40, 40, W - 80, H - 80, 30); g.stroke(); },
    panel: 'rgba(15, 16, 18, .9)', edge: 'rgba(75,175,241,.45)', glow: 14, big: C.gold },
};

export function draw(canvas, M, opts) {
  const o = { size: 'post', style: 'prime', ...(opts || {}) };
  const [W, H] = SIZES[o.size] || SIZES.post;
  canvas.width = W; canvas.height = H;
  if (o.style === 'prime' || !THEME[o.style]) return drawPrime(canvas, M, o, W, H);
  const g = canvas.getContext('2d'), T = THEME[o.style] || THEME.neon, story = o.size === 'story';
  const up = M.green, money = up ? C.mint : M.flat ? C.gold : C.red, pad = 72;
  T.bg(g, W, H);
  g.textBaseline = 'alphabetic';
  // brand + date
  let y = story ? 170 : 118;
  g.fillStyle = C.gold; g.font = font(34, 800); g.textAlign = 'left'; g.fillText('OLYMPUS · NQ', pad, y);
  g.fillStyle = C.dim; g.font = font(32, 600); g.textAlign = 'right'; g.fillText(M.date, W - pad, y);
  if (M.source === 'backtest') { y += 54; g.fillStyle = C.gold; g.font = font(28, 800); g.textAlign = 'left'; g.fillText('BACKTEST · not a live result', pad, y); }
  // the big number
  y += story ? 270 : 210;
  const big = o.hideUsd ? (M.r !== null ? rr(M.r) : (M.green ? 'GREEN DAY' : M.flat ? 'FLAT DAY' : 'RED DAY')) : usd(M.total);
  g.textAlign = 'center';
  let fs = story ? 230 : 196; g.font = font(fs, 900);
  while (g.measureText(big).width > W - 2 * pad && fs > 90) { fs -= 8; g.font = font(fs, 900); }
  if (T.glow) { g.shadowColor = up ? 'rgba(119,219,137,.85)' : M.flat ? 'rgba(75,175,241,.6)' : 'rgba(255,93,108,.8)'; g.shadowBlur = T.glow * 2.4; }
  const grd = g.createLinearGradient(0, y - fs, 0, y); grd.addColorStop(0, o.style === 'clean' ? C.ink : C.gold); grd.addColorStop(1, money);
  g.fillStyle = grd; g.fillText(big, W / 2, y);
  g.shadowBlur = 0; g.shadowColor = 'transparent';
  y += 80; g.fillStyle = C.dim; g.font = font(34, 600); g.fillText(o.hideUsd ? 'day result in R' : 'day P&L', W / 2, y);
  // the chart of the day
  const hasBars = Array.isArray(M.bars) && M.bars.length > 1;
  const chH = hasBars ? (story ? 700 : 300) : (story ? 260 : 150); y += 34;
  panel(g, T, pad, y, W - 2 * pad, chH);
  chart(g, M, pad + 24, y + 24, W - 2 * pad - 48, chH - 48);
  y += chH + 36;
  // accounts
  const rowH = 84, nAcc = Math.min(M.accounts.length, story ? 4 : 3);
  if (nAcc) {
    panel(g, T, pad, y, W - 2 * pad, nAcc * rowH + 28);
    M.accounts.slice(0, nAcc).forEach((a, i) => {
      const yy = y + 34 + i * rowH + 30;
      g.textAlign = 'left'; g.fillStyle = C.ink; g.font = font(38, 700); g.fillText(a.name, pad + 32, yy);
      if (!o.hideBalances && !o.hideUsd && a.balance !== null) { g.fillStyle = C.faint; g.font = font(26, 600); g.fillText(`balance ${usd(a.balance, false)}`, pad + 32, yy + 32); }
      g.textAlign = 'right'; g.fillStyle = a.usd > 0 ? C.mint : C.red; g.font = font(42, 800);
      g.fillText(o.hideUsd ? (a.usd > 0 ? 'green' : 'red') : usd(a.usd), W - pad - 32, yy);
    });
    y += nAcc * rowH + 28 + 30;
  }
  // stats row
  const stats = [[`${M.n}`, `${M.unit || 'trade'}${M.n === 1 ? '' : 's'}`], [M.emoji || '—', M.unit === 'account' ? `${M.wins} green · ${M.losses} red` : `${M.wins} won · ${M.losses} lost`]];
  if (M.r !== null && !o.hideUsd) stats.push([rr(M.r), 'R multiple']);
  if (M.week !== null) stats.push([o.hideUsd ? (M.week > 0 ? '▲' : '▼') : usd(M.week), 'this week']);
  const sw = (W - 2 * pad - (stats.length - 1) * 18) / stats.length;
  stats.forEach(([v, k], i) => {
    const x = pad + i * (sw + 18);
    panel(g, T, x, y, sw, 150);
    g.textAlign = 'center'; g.fillStyle = i === 0 ? C.gold : C.ink; let f2 = 54; g.font = font(f2, 800);
    while (g.measureText(v).width > sw - 24 && f2 > 26) { f2 -= 4; g.font = font(f2, 800); }
    g.fillText(v, x + sw / 2, y + 78); g.fillStyle = C.dim; g.font = font(26, 600); g.fillText(k, x + sw / 2, y + 122);
  });
  y += 150 + 46;
  if (M.streak) { g.textAlign = 'center'; g.fillStyle = up ? C.mint : C.dim; g.font = font(36, 700); g.fillText(`🔥 ${M.streak}`, W / 2, y); }
  // foot
  g.textAlign = 'center'; g.fillStyle = C.faint; g.font = font(26, 600);
  g.fillText('MNQ futures · prop evaluation accounts · not advice', W / 2, H - (story ? 120 : 56));
  return { W, H };
}

function panel(g, T, x, y, w, h) {
  g.save(); g.fillStyle = T.panel; rrect(g, x, y, w, h, 28); g.fill();
  g.strokeStyle = T.edge; g.lineWidth = 2; g.stroke();
  if (T.glow) { g.shadowColor = 'rgba(122, 125, 129, .45)'; g.shadowBlur = T.glow; g.stroke(); }
  g.restore();
}

function chart(g, M, x, y, w, h) {
  const B = M.bars;
  if (B.length < 3) { g.textAlign = 'center'; g.fillStyle = C.faint; g.font = font(30, 600); g.fillText('chart of the day not available', x + w / 2, y + h / 2); return; }
  let lo = Infinity, hi = -Infinity;
  for (const b of B) { lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]); }
  for (const t of M.trades) for (const p of [t.entry, t.exit]) if (num(p) !== null) { lo = Math.min(lo, p); hi = Math.max(hi, p); }
  const padP = (hi - lo) * 0.06 || 1; lo -= padP; hi += padP;
  const t0 = B[0][0], t1 = B[B.length - 1][0] + 300;
  const X = (t) => x + w * (t - t0) / Math.max(1, t1 - t0), Y = (p) => y + h * (1 - (p - lo) / (hi - lo));
  const cw = Math.max(1.5, (w / B.length) * 0.62);
  // area under closes
  g.save();
  const ag = g.createLinearGradient(0, y, 0, y + h); ag.addColorStop(0, 'rgba(122, 125, 129, .35)'); ag.addColorStop(1, 'rgba(122, 125, 129, 0)');
  g.beginPath(); g.moveTo(X(B[0][0]), y + h); for (const b of B) g.lineTo(X(b[0] + 150), Y(b[4])); g.lineTo(X(B[B.length - 1][0] + 150), y + h); g.closePath(); g.fillStyle = ag; g.fill();
  for (const b of B) {
    const upb = b[4] >= b[1], cx = X(b[0] + 150);
    g.strokeStyle = upb ? 'rgba(119,219,137,.75)' : 'rgba(255,93,108,.7)'; g.lineWidth = Math.max(1, cw * 0.18);
    g.beginPath(); g.moveTo(cx, Y(b[2])); g.lineTo(cx, Y(b[3])); g.stroke();
    g.fillStyle = upb ? C.mint : C.red; g.globalAlpha = 0.85;
    g.fillRect(cx - cw / 2, Y(Math.max(b[1], b[4])), cw, Math.max(1.5, Math.abs(Y(b[1]) - Y(b[4]))));
    g.globalAlpha = 1;
  }
  // entries / exits
  for (const t of M.trades) {
    if (num(t.t) === null || num(t.entry) === null || t.t < t0 - 600 || t.t > t1 + 600) continue;
    const ex = X(t.t), ey = Y(t.entry), win = t.usd > 0;
    if (num(t.xt) !== null && num(t.exit) !== null) {
      g.strokeStyle = win ? C.mint : C.red; g.lineWidth = 4; g.setLineDash([12, 10]);
      g.beginPath(); g.moveTo(ex, ey); g.lineTo(X(t.xt), Y(t.exit)); g.stroke(); g.setLineDash([]);
      g.fillStyle = win ? C.mint : C.red; g.shadowColor = g.fillStyle; g.shadowBlur = 16;
      g.beginPath(); g.arc(X(t.xt), Y(t.exit), 12, 0, Math.PI * 2); g.fill(); g.shadowBlur = 0;
    }
    g.fillStyle = C.gold; g.shadowColor = C.gold; g.shadowBlur = 18;
    g.beginPath(); const up_ = !/short/i.test(t.side || '');
    if (up_) { g.moveTo(ex, ey - 22); g.lineTo(ex + 16, ey + 8); g.lineTo(ex - 16, ey + 8); } else { g.moveTo(ex, ey + 22); g.lineTo(ex + 16, ey - 8); g.lineTo(ex - 16, ey - 8); }
    g.closePath(); g.fill(); g.shadowBlur = 0;
  }
  g.restore();
}

// ------------------------------------------------------------------------------------------------ PRIME (day-cardfx 2026-12-01, the default)
// Owner: "make it cooler" = a premium trading-brand flex post. NQ Summit: near-black, grey outline, bright gold, mint for green, red only for a loss.
// A huge glowing number (gold -> mint), a GREEN DAY / RED DAY / FLAT DAY badge, stat chips, the session price as a glowing area with the
// entries / exits, one bar per account sized by its $, film grain + a light streak, the OLYMPUS wordmark with a candle mark.
// Draws only textOf's strings plus the fixed labels below (PRIME_LABELS: the test's privacy check records every fillText).
export const FOOT = 'MNQ futures · prop evaluation accounts · not advice';
export const PRIME_LABELS = ['OLYMPUS', 'NQ', 'GREEN DAY', 'RED DAY', 'FLAT DAY', 'DAY P&L', 'DAY RESULT IN R', 'SESSION · 5 MIN', 'ACCOUNTS', FOOT];
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`; };
function seeded(seed) { let s = seed >>> 0; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
function bloom(g, x, y, r, col) { const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, col); rg.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = rg; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
/** text with letter spacing (canvas letterSpacing where the browser has it, else letter by letter); align 'left' | 'center' | 'right' */
function spaced(g, s, x, y, sp, align) {
  if (!sp) { g.textAlign = align; g.fillText(s, x, y); return; }
  if ('letterSpacing' in g) {
    g.letterSpacing = `${sp}px`; g.textAlign = align;
    g.fillText(s, align === 'center' ? x + sp / 2 : align === 'right' ? x + sp : x, y); g.letterSpacing = '0px'; return;
  }
  const chars = [...s], ws = chars.map((c) => g.measureText(c).width), tw = ws.reduce((a, b) => a + b, 0) + sp * (chars.length - 1);
  let cx = align === 'center' ? x - tw / 2 : align === 'right' ? x - tw : x;
  g.textAlign = 'left'; chars.forEach((c, i) => { g.fillText(c, cx, y); cx += ws[i] + sp; });
}
function spacedW(g, s, sp) { return g.measureText(s).width + sp * Math.max(0, [...s].length - 1); }
/** the brand mark: three candles (NQ Summit, 2026-12-15: no temple) */
function candles(g, x, y, s, fill) {
  g.fillStyle = fill;
  const cw = s * 0.2, gap = (s - 3 * cw) / 2, bodies = [[0.42, 0.34], [0.16, 0.5], [0.3, 0.28]];
  for (let i = 0; i < 3; i++) {
    const cx = x + i * (cw + gap), [top, h] = bodies[i];
    g.fillRect(cx + cw / 2 - s * 0.025, y + (top - 0.12) * s, s * 0.05, (h + 0.24) * s);
    g.fillRect(cx, y + top * s, cw, h * s);
  }
}
function grain(canvas, g, W, H) {
  let c = null;
  try { c = typeof OffscreenCanvas === 'function' ? new OffscreenCanvas(256, 256) : (canvas.ownerDocument ? canvas.ownerDocument.createElement('canvas') : null); } catch (_) { c = null; }
  if (!c) return;
  c.width = 256; c.height = 256;
  const x = c.getContext('2d'); if (!x || !x.createImageData) return;
  const im = x.createImageData(256, 256), d = im.data, r = seeded(20261201);
  for (let i = 0; i < d.length; i += 4) { const v = 150 + r() * 105; d[i] = v; d[i + 1] = v * 0.96; d[i + 2] = v; d[i + 3] = r() < 0.5 ? r() * 18 : 0; }
  x.putImageData(im, 0, 0);
  const pat = g.createPattern(c, 'repeat'); if (!pat) return;
  g.save(); g.fillStyle = pat; g.fillRect(0, 0, W, H); g.restore();
}
function streak(g, W, H) {
  g.save(); g.globalCompositeOperation = 'lighter';
  g.translate(W * 0.7, H * 0.08); g.rotate(Math.PI * 0.2);
  const L = H * 1.6;
  let lg = g.createLinearGradient(-130, 0, 130, 0); lg.addColorStop(0, 'rgba(122, 125, 129, 0)'); lg.addColorStop(0.5, 'rgba(167, 170, 174, .07)'); lg.addColorStop(1, 'rgba(122, 125, 129, 0)');
  g.fillStyle = lg; g.fillRect(-130, -L * 0.2, 260, L);
  lg = g.createLinearGradient(-9, 0, 9, 0); lg.addColorStop(0, 'rgba(200,233,255,0)'); lg.addColorStop(0.5, 'rgba(200,233,255,.035)'); lg.addColorStop(1, 'rgba(200,233,255,0)');
  g.fillStyle = lg; g.fillRect(-9, -L * 0.2, 18, L);
  g.translate(170, 0); lg = g.createLinearGradient(-40, 0, 40, 0); lg.addColorStop(0, 'rgba(75,175,241,0)'); lg.addColorStop(0.5, 'rgba(75,175,241,.035)'); lg.addColorStop(1, 'rgba(75,175,241,0)');
  g.fillStyle = lg; g.fillRect(-40, -L * 0.2, 80, L);
  g.restore();
}
function pill(g, x, y, w, h, stroke, fill, glowCol) {
  g.save(); rrect(g, x, y, w, h, h / 2); g.fillStyle = fill; g.fill();
  g.lineWidth = 2; g.strokeStyle = stroke; if (glowCol) { g.shadowColor = glowCol; g.shadowBlur = 18; } g.stroke(); g.restore();
}

function drawPrime(canvas, M, o, W, H) {
  const g = canvas.getContext('2d'), story = o.size === 'story', pad = 80;
  const tone = M.green ? C.mint : M.flat ? C.gold : C.red, word = M.green ? 'GREEN DAY' : M.flat ? 'FLAT DAY' : 'RED DAY';
  g.textBaseline = 'alphabetic'; g.shadowBlur = 0; g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  // 1. the room: black, soft light from above, a low glow in the corner, grain, one light streak, a grey frame
  g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
  bloom(g, W * 0.5, H * (story ? 0.24 : 0.22), W * 0.95, 'rgba(122, 125, 129, .40)');
  bloom(g, W * 0.95, H * 0.98, W * 0.75, 'rgba(122, 125, 129, .20)');
  bloom(g, W * 0.02, H * 0.55, W * 0.55, M.green ? 'rgba(119,219,137,.05)' : M.flat ? 'rgba(75,175,241,.05)' : 'rgba(255,93,108,.05)');
  grain(canvas, g, W, H);
  streak(g, W, H);
  g.save(); rrect(g, 22, 22, W - 44, H - 44, 52); g.lineWidth = 2; g.strokeStyle = 'rgba(122, 125, 129, .62)'; g.shadowColor = 'rgba(122, 125, 129, .9)'; g.shadowBlur = 28; g.stroke();
  g.shadowBlur = 0; rrect(g, 34, 34, W - 68, H - 68, 42); g.lineWidth = 1; g.strokeStyle = 'rgba(122, 125, 129, .16)'; g.stroke(); g.restore();
  // 2. brand: the candle mark in a quiet tile, OLYMPUS spaced in gold, NQ in a grey pill; the date on the right
  let y = story ? 236 : 96;
  const tile = 66;
  g.save(); rrect(g, pad, y, tile, tile, 18); g.fillStyle = 'rgba(18, 21, 25, .9)'; g.fill(); g.lineWidth = 2; g.strokeStyle = rgba(C.glow, 0.85); g.shadowColor = C.glow; g.shadowBlur = 20; g.stroke(); g.restore();
  g.save(); g.shadowColor = rgba(C.gold, 0.8); g.shadowBlur = 14; const tg = g.createLinearGradient(0, y + 14, 0, y + tile - 14); tg.addColorStop(0, '#8ad0ff'); tg.addColorStop(1, C.gold);
  candles(g, pad + 15, y + 15, tile - 30, tg); g.restore();
  const by = y + tile / 2 + 13;
  g.fillStyle = C.gold; g.font = font(38, 900); g.save(); g.shadowColor = rgba(C.gold, 0.45); g.shadowBlur = 16; spaced(g, 'OLYMPUS', pad + tile + 22, by, 7, 'left'); g.restore();
  const ow = spacedW(g, 'OLYMPUS', 7), nx = pad + tile + 22 + ow + 18;
  g.font = font(24, 800); const nw = g.measureText('NQ').width + 32;
  pill(g, nx, by - 31, nw, 42, rgba(C.glow, 0.9), 'rgba(122, 125, 129, .16)', 'rgba(122, 125, 129, .7)');
  g.fillStyle = '#cacdd1'; g.textAlign = 'center'; g.fillText('NQ', nx + nw / 2, by - 2);
  g.fillStyle = C.dim; g.font = font(30, 600); g.textAlign = 'right'; g.fillText(M.date, W - pad, by);
  y += tile;
  // 3. the badge row: GREEN DAY (+ BACKTEST when it is one)
  const big = o.hideUsd ? (M.r !== null ? rr(M.r) : word) : usd(M.total);
  const badges = [];
  if (big !== word) badges.push([word, tone]);
  if (M.source === 'backtest') badges.push(['BACKTEST · not a live result', C.gold]);
  y += story ? 92 : 44;
  if (badges.length) {
    g.font = font(26, 800);
    const bw = badges.map(([t]) => spacedW(g, t, t.length > 12 ? 1 : 5) + (t.length > 12 ? 48 : 78)), gap = 16, tot = bw.reduce((a, b) => a + b, 0) + gap * (badges.length - 1);
    let bx = W / 2 - tot / 2;
    badges.forEach(([t, col], i) => {
      const long = t.length > 12;
      pill(g, bx, y, bw[i], 54, rgba(col, 0.9), rgba(col, 0.1), rgba(col, 0.55));
      if (!long) { g.save(); g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 12; g.beginPath(); g.arc(bx + 32, y + 27, 7, 0, Math.PI * 2); g.fill(); g.restore(); }
      g.fillStyle = col; g.font = font(26, 800); spaced(g, t, long ? bx + 24 : bx + 52, y + 37, long ? 1 : 5, 'left');
      bx += bw[i] + gap;
    });
    y += 54;
  }
  // 4. THE number: a soft bloom behind it, two glow passes, then the gold -> mint face (red: light red -> red; flat: gold)
  let fs = story ? 280 : 250; g.font = font(fs, 900);
  while (g.measureText(big).width > W - 2 * pad - 10 && fs > 90) { fs -= 6; g.font = font(fs, 900); }
  y += Math.round(fs * 0.73) + (story ? 70 : 40);
  const tw = g.measureText(big).width;
  bloom(g, W / 2, y - fs * 0.36, Math.max(tw * 0.62, 300), rgba(tone, 0.2));
  g.textAlign = 'center';
  g.save(); g.fillStyle = rgba(tone, 0.55); g.shadowColor = rgba(tone, 0.95); g.shadowBlur = 70; g.fillText(big, W / 2, y); g.shadowBlur = 26; g.fillText(big, W / 2, y); g.restore();
  const face = g.createLinearGradient(W / 2 - tw / 2, y - fs * 0.75, W / 2 + tw / 2, y);
  if (M.green) { face.addColorStop(0, '#6ac3ff'); face.addColorStop(0.42, C.gold); face.addColorStop(1, C.mint); }
  else if (M.flat) { face.addColorStop(0, '#a3daff'); face.addColorStop(1, C.gold); }
  else { face.addColorStop(0, '#ff9ba5'); face.addColorStop(1, C.red); }
  g.fillStyle = face; g.fillText(big, W / 2, y);
  g.save(); g.globalCompositeOperation = 'lighter'; g.lineWidth = 1.5; g.strokeStyle = 'rgba(255,255,255,.16)'; g.strokeText(big, W / 2, y); g.restore();
  y += Math.round(fs * 0.26) + (story ? 46 : 40);
  g.fillStyle = C.dim; g.font = font(28, 700); spaced(g, o.hideUsd ? 'DAY RESULT IN R' : 'DAY P&L', W / 2, y, 9, 'center');
  // 5. owner 12-01 "it doesn't need the accounts": the space goes to a big glowing session chart, then the stat chips under it
  const dots = [...(M.emoji || '')].filter((c) => /[✅❌➖]/.test(c)).slice(0, 8).map((c) => (c === '✅' ? C.mint : c === '❌' ? C.red : C.faint));
  const chips = [{ t: M.unit === 'account' ? `${M.wins}/${M.n} accounts green` : `${M.n} ${M.unit || 'trade'}${M.n === 1 ? '' : 's'}`, c: C.ink, dots }];
  if (M.r !== null && !o.hideUsd) chips.push({ t: rr(M.r), c: C.gold });
  if (M.streak) chips.push({ t: M.streak, c: M.green ? C.mint : C.ink });
  if (M.week !== null) chips.push({ t: o.hideUsd ? (M.week > 0 ? 'week green' : 'week red') : `week ${usd(M.week)}`, c: C.ink });
  const CH = story ? 84 : 76, CF = story ? 38 : 34;
  g.font = font(CF, 800);
  const cws = chips.map((c) => g.measureText(c.t).width + 64 + (c.dots ? c.dots.length * 28 + 10 : 0));
  const rows = [[]]; let rw = 0;
  chips.forEach((c, i) => { if (rw && rw + 18 + cws[i] > W - 2 * pad) { rows.push([]); rw = 0; } rows[rows.length - 1].push(i); rw += (rw ? 18 : 0) + cws[i]; });
  const chipsH = rows.length * CH + (rows.length - 1) * 16;
  const footY = H - (story ? 236 : 64), lineY = footY - 52;
  const hasBars = Array.isArray(M.bars) && M.bars.length >= 3;
  const top = y + (story ? 70 : 44), chipY = lineY - (story ? 70 : 40) - chipsH;
  let chH = hasBars ? chipY - (story ? 60 : 36) - top : 0;
  const cap = story ? 760 : 520;
  const top2 = top + (chH > cap ? (chH - cap) / 2 : 0);
  if (chH > cap) chH = cap;
  if (hasBars && chH > 140) primeChart(g, M, pad - 10, top2, W - 2 * pad + 20, chH);
  let cyy = hasBars && chH > 140 ? chipY : top + Math.max(0, (lineY - top - chipsH) / 2);
  for (const r of rows) {
    const tot = r.reduce((s2, i) => s2 + cws[i], 0) + 18 * (r.length - 1); let cx = W / 2 - tot / 2;
    for (const i of r) {
      const c = chips[i];
      pill(g, cx, cyy, cws[i], CH, 'rgba(122, 125, 129, .75)', 'rgba(18, 21, 25, .85)', 'rgba(122, 125, 129, .55)');
      g.save(); g.fillStyle = c.c; g.font = font(CF, 800); g.textAlign = 'left'; if (c.c !== C.ink) { g.shadowColor = rgba(c.c, 0.6); g.shadowBlur = 14; }
      g.fillText(c.t, cx + 32, cyy + CH / 2 + CF * 0.36); g.restore();
      if (c.dots) { let dx = cx + 32 + (g.font = font(CF, 800), g.measureText(c.t).width) + 26; for (const d of c.dots) { g.save(); g.fillStyle = d; g.shadowColor = d; g.shadowBlur = 14; g.beginPath(); g.arc(dx, cyy + CH / 2, 10, 0, Math.PI * 2); g.fill(); g.restore(); dx += 28; } }
      cx += cws[i] + 18;
    }
    cyy += CH + 16;
  }
  const dl = g.createLinearGradient(pad, 0, W - pad, 0); dl.addColorStop(0, 'rgba(122, 125, 129, 0)'); dl.addColorStop(0.5, 'rgba(122, 125, 129, .7)'); dl.addColorStop(1, 'rgba(122, 125, 129, 0)');
  g.fillStyle = dl; g.fillRect(pad, lineY, W - 2 * pad, 2);
  g.save(); g.fillStyle = C.gold; g.shadowColor = C.gold; g.shadowBlur = 12; g.translate(W / 2, lineY + 1); g.rotate(Math.PI / 4); g.fillRect(-5, -5, 10, 10); g.restore();
  g.fillStyle = C.faint; g.font = font(25, 600); g.textAlign = 'center'; g.fillText(FOOT, W / 2, footY);
  return { W, H };
}

function primeChart(g, M, x, y, w, h) {
  const B0 = M.bars;   // 12-01: a calm, smoothed line (display only: a 5-bar centred mean of the closes), no label, no grid
  const B = B0.map((b, i) => { const w5 = B0.slice(Math.max(0, i - 2), i + 3); const c = w5.reduce((a, r) => a + r[4], 0) / w5.length; return [b[0], b[1], Math.max(b[2], c), Math.min(b[3], c), c]; });
  let lo = Infinity, hi = -Infinity;
  for (const b of B) { lo = Math.min(lo, b[4], b[3]); hi = Math.max(hi, b[4], b[2]); }
  for (const t of M.trades) for (const p of [t.entry, t.exit]) if (num(p) !== null) { lo = Math.min(lo, p); hi = Math.max(hi, p); }
  const padP = (hi - lo) * 0.08 || 1; lo -= padP; hi += padP;
  const t0 = B[0][0], t1 = B[B.length - 1][0];
  const X = (t) => x + w * (t - t0) / Math.max(1, t1 - t0), Y = (p) => y + h * (1 - (p - lo) / (hi - lo));
  g.save();
  const o0 = Y(B[0][1]);   // the session's open: a dashed level
  g.setLineDash([6, 10]); g.strokeStyle = 'rgba(238, 241, 245, .22)'; g.beginPath(); g.moveTo(x, o0); g.lineTo(x + w, o0); g.stroke(); g.setLineDash([]);
  const P = B.map((b) => [X(b[0]), Y(b[4])]);
  const path = () => { g.beginPath(); g.moveTo(P[0][0], P[0][1]); for (let i = 1; i < P.length - 1; i++) { const mx = (P[i][0] + P[i + 1][0]) / 2, my = (P[i][1] + P[i + 1][1]) / 2; g.quadraticCurveTo(P[i][0], P[i][1], mx, my); } g.lineTo(P[P.length - 1][0], P[P.length - 1][1]); };
  path(); g.lineTo(X(t1), y + h); g.lineTo(X(t0), y + h); g.closePath();
  const ag = g.createLinearGradient(0, y, 0, y + h); ag.addColorStop(0, 'rgba(122, 125, 129, .55)'); ag.addColorStop(0.6, 'rgba(122, 125, 129, .12)'); ag.addColorStop(1, 'rgba(122, 125, 129, 0)');
  g.fillStyle = ag; g.fill();
  const lg = g.createLinearGradient(x, 0, x + w, 0); lg.addColorStop(0, '#7a7d81'); lg.addColorStop(0.5, '#acafb3'); lg.addColorStop(0.8, C.gold); lg.addColorStop(1, M.green ? C.mint : M.flat ? C.gold : C.red);
  g.lineJoin = 'round'; g.lineCap = 'round';
  path(); g.strokeStyle = lg; g.lineWidth = 7; g.shadowColor = 'rgba(122, 125, 129, .95)'; g.shadowBlur = 34; g.stroke();
  path(); g.shadowBlur = 0; g.strokeStyle = 'rgba(255,255,255,.55)'; g.lineWidth = 1.4; g.stroke();
  // trades: dashed entry -> exit, a gold arrow at the entry, a glowing dot at the exit
  for (const t of M.trades) {
    if (num(t.t) === null || num(t.entry) === null || t.t < t0 - 600 || t.t > t1 + 600) continue;
    const ex = X(Math.max(t0, Math.min(t1, t.t))), ey = Y(t.entry), col = t.usd > 0 ? C.mint : t.usd < 0 ? C.red : C.gold;
    if (num(t.xt) !== null && num(t.exit) !== null) {
      const xx = X(Math.max(t0, Math.min(t1, t.xt))), xy = Y(t.exit);
      g.strokeStyle = rgba(col, 0.85); g.lineWidth = 3; g.setLineDash([10, 9]); g.beginPath(); g.moveTo(ex, ey); g.lineTo(xx, xy); g.stroke(); g.setLineDash([]);
      g.fillStyle = col; g.shadowColor = col; g.shadowBlur = 22; g.beginPath(); g.arc(xx, xy, 13, 0, Math.PI * 2); g.fill();
      g.shadowBlur = 0; g.fillStyle = '#fff'; g.beginPath(); g.arc(xx, xy, 4.5, 0, Math.PI * 2); g.fill();
    }
    const upA = !/short/i.test(t.side || '');
    g.fillStyle = C.gold; g.shadowColor = C.gold; g.shadowBlur = 20; g.strokeStyle = '#000'; g.lineWidth = 3;
    g.beginPath();
    if (upA) { g.moveTo(ex, ey - 20); g.lineTo(ex + 16, ey + 10); g.lineTo(ex - 16, ey + 10); } else { g.moveTo(ex, ey + 20); g.lineTo(ex + 16, ey - 10); g.lineTo(ex - 16, ey - 10); }
    g.closePath(); g.fill(); g.shadowBlur = 0; g.stroke();
  }
  // the last price: a gold dot with a halo
  const lx = X(t1), ly = Y(B[B.length - 1][4]);
  g.fillStyle = 'rgba(75,175,241,.18)'; g.beginPath(); g.arc(lx, ly, 22, 0, Math.PI * 2); g.fill();
  g.fillStyle = C.gold; g.shadowColor = C.gold; g.shadowBlur = 18; g.beginPath(); g.arc(lx, ly, 9, 0, Math.PI * 2); g.fill();
  g.restore();
}

function primeAccounts(g, A, o, x, y, w, rowH) {
  g.fillStyle = C.faint; g.font = font(22, 800); spaced(g, 'ACCOUNTS', x, y + 22, 4, 'left');
  y += 46;
  const mx = Math.max(1, ...A.map((a) => Math.abs(a.usd)));
  A.forEach((a, i) => {
    const yy = y + i * rowH, col = a.usd > 0 ? C.mint : C.red;
    g.fillStyle = C.ink; g.font = font(36, 700); g.textAlign = 'left'; g.fillText(a.name, x, yy + 36);
    if (!o.hideBalances && !o.hideUsd && a.balance !== null) { const nw = g.measureText(a.name).width; g.fillStyle = C.faint; g.font = font(24, 600); g.fillText(`balance ${usd(a.balance, false)}`, x + nw + 18, yy + 35); }
    g.save(); g.fillStyle = col; g.font = font(40, 800); g.textAlign = 'right'; g.shadowColor = rgba(col, 0.55); g.shadowBlur = 16;
    g.fillText(o.hideUsd ? (a.usd > 0 ? 'green' : 'red') : usd(a.usd), x + w, yy + 37); g.restore();
    const bY = yy + 56, f = Math.max(0.04, Math.abs(a.usd) / mx);
    g.save(); rrect(g, x, bY, w, 12, 6); g.fillStyle = 'rgba(122, 125, 129, .12)'; g.fill();
    const bg = g.createLinearGradient(x, 0, x + w * f, 0);
    if (a.usd > 0) { bg.addColorStop(0, C.gold); bg.addColorStop(1, C.mint); } else { bg.addColorStop(0, '#ff9ba5'); bg.addColorStop(1, C.red); }
    rrect(g, x, bY, Math.max(12, w * f), 12, 6); g.fillStyle = bg; g.shadowColor = rgba(col, 0.8); g.shadowBlur = 16; g.fill(); g.restore();
  });
}

if (typeof window !== 'undefined') window.SHARECARD = { cardModel, draw, textOf, cleanName, SIZES, STYLES, PRIME_LABELS };
