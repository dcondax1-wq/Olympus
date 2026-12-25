/* The two pictures of melt.html, drawn as canvases 760 x 1552 (a phone screen).
 *   before(kind, shop)  'none' = what a customer finds when the shop has no website, 'old' = a sample site from 2011 with their name,
 *                       'photo' = the picture of their own site the owner picked
 *   after(shop, art)    the new site: their name on our own demo art (demos/), the words of their trade
 * Nothing about the shop is made up: no phone number, price, rating, years or reviews; only the name, the trade and the town that were typed or
 * came from our own list. */
export const W = 760, H = 1552;
const D = document, F = (w, s) => `${w} ${s}px Inter,-apple-system,"SF Pro Display",Helvetica,Arial,sans-serif`, T = (s, w) => `${w || ''} ${s}px "Times New Roman",Times,serif`;
export const TRADES = [
  { id: 'roofer', t: 'Roofer', art: 'demos/roofer/slate.webp', y: .32, h: ['A roof you', 'can trust.'], s: 'Repairs, new roofs and storm checks.', b: 'Book a visit', r: ['Roof repair', 'New roof', 'Storm check'], c: ['#FFB7A6', '#2A0A05'], demo: 'demos/roofer/' },
  { id: 'hvac', t: 'Heating and air', art: 'demos/roofer/slate.webp', y: .32, night: 1, h: ['Warm by', 'tonight?'], s: 'Heating, cooling and yearly tune-ups.', b: 'Ask for a visit', r: ['Heating', 'Cooling', 'Tune-up'], c: ['#FFC08A', '#2A1200'] },
  { id: 'plumber', t: 'Plumber', art: 'demos/roofer/slate.webp', y: .32, night: 1, h: ['Got a leak?', 'Tap here.'], s: 'Leaks, drains and water heaters.', b: 'Get help', r: ['Leaks', 'Drains', 'Water heaters'], c: ['#8FD0FF', '#04182A'] },
  { id: 'restaurant', t: 'Restaurant', art: 'demos/restaurant/pasta_2.webp', y: .5, h: ['Dinner is', 'waiting.'], s: 'See the menu, book a table, order to go.', b: 'Book a table', r: ['Menu', 'Order to go', 'Private events'], c: ['#FFC08A', '#2A1200'], demo: 'demos/restaurant/' },
  { id: 'detailer', t: 'Car detailer', art: 'demos/detailer/red_after.webp', y: .5, h: ['Make it', 'shine again.'], s: 'Washes, full details and coatings.', b: 'Book a wash', r: ['Hand wash', 'Full detail', 'Coating'], c: ['#FF9A8C', '#2A0705'], demo: 'demos/detailer/' },
  { id: 'barber', t: 'Barber or salon', pole: 1, h: ['Fresh cut', 'today?'], s: 'Pick a time. No phone calls.', b: 'Book a chair', r: ['Cut', 'Cut and beard', 'Hot shave'], c: ['#FF9A8C', '#2A0705'] },
  { id: 'other', t: 'Other', glow: 1, h: ['Easy to find.', 'Easy to book.'], s: 'What you do, when you are open, one tap to call.', b: 'Get in touch', r: ['What we do', 'Hours', 'Directions'], c: ['#FFC9BF', '#2A0A05'] }];
export const tradeOf = (s) => { const x = String(s || '').toLowerCase(), k = [['roofer', /roof/], ['plumber', /plumb|drain/], ['hvac', /hvac|heat|\bair\b|cool/], ['restaurant', /restau|pizza|cafe|food|bakery|\bbar\b|diner/], ['detailer', /detail|car wash|auto|lube|garage/], ['barber', /barber|salon|hair|nail|\bspa\b/]].find((r) => r[1].test(x)); return TRADES.find((t) => t.id === (k ? k[0] : x)) || TRADES[TRADES.length - 1]; };
const cv = () => { const c = D.createElement('canvas'); c.width = W; c.height = H; return c; };
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
/** text no wider than w: smaller first, then cut */
function line(g, t, x, y, w, f, s, min) { let z = s; g.font = f(z); while (g.measureText(t).width > w && z > (min || s * .55)) { z -= 1; g.font = f(z); } let u = t; while (g.measureText(u).width > w && u.length > 3) u = u.slice(0, -2).trimEnd() + '…'; g.fillText(u, x, y); return g.measureText(u).width; }
const nameOf = (s) => (s.name || 'Your shop').trim();

export function before(kind, s, img) {
  const c = cv(), g = c.getContext('2d'); if (kind === 'photo' && img) { const k = Math.max(W / img.width, 0), h = img.height * k; g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.drawImage(img, 0, 0, W, h); if (h < H) { g.fillStyle = '#e9e9ec'; g.fillRect(0, h, W, H - h); } return c; }
  return kind === 'old' ? old(c, g, s) : none(c, g, s);
}
function none(c, g, s) {                                              // nobody's search page in particular
  const n = nameOf(s), sub = [s.trade.id === 'other' ? '' : s.trade.t, s.town].filter(Boolean).join(' · '); g.fillStyle = '#f3f4f6'; g.fillRect(0, 0, W, H);
  g.fillStyle = '#fff'; rr(g, 36, 92, W - 72, 92, 46); g.fill(); g.strokeStyle = '#d5d8de'; g.lineWidth = 2; g.stroke(); g.strokeStyle = '#7b8290'; g.lineWidth = 5; g.beginPath(); g.arc(86, 134, 14, 0, 7); g.moveTo(97, 146); g.lineTo(108, 158); g.stroke();
  g.fillStyle = '#1f2430'; line(g, (n + ' ' + (s.town || '')).trim(), 132, 150, W - 210, (z) => F(450, z), 34);
  g.fillStyle = '#fff'; rr(g, 36, 226, W - 72, 520, 30); g.fill(); g.fillStyle = '#151923'; line(g, n, 76, 314, W - 152, (z) => F(700, z), 50); if (sub) { g.fillStyle = '#626a79'; line(g, sub, 76, 364, W - 152, (z) => F(450, z), 30); }
  g.fillStyle = '#e4e7ec'; rr(g, 76, 408, W - 152, 176, 20); g.fill(); g.strokeStyle = '#b4bac6'; g.lineWidth = 5; g.beginPath(); g.moveTo(W / 2 - 40, 522); g.lineTo(W / 2 - 40, 480); g.lineTo(W / 2, 452); g.lineTo(W / 2 + 40, 480); g.lineTo(W / 2 + 40, 522); g.closePath(); g.stroke(); g.fillStyle = '#7b8290'; g.font = F(500, 24); g.textAlign = 'center'; g.fillText('No photos', W / 2, 560);
  g.textAlign = 'left'; g.fillStyle = '#fbe4e2'; rr(g, 76, 616, W - 152, 92, 46); g.fill(); g.fillStyle = '#a3261c'; g.font = F(600, 34); g.textAlign = 'center'; g.fillText('No website', W / 2, 674); g.textAlign = 'left';
  g.fillStyle = '#151923'; g.font = F(650, 34); g.fillText('Others nearby', 40, 830);
  for (let i = 0; i < 4; i++) { const y = 866 + i * 168; g.fillStyle = '#fff'; rr(g, 36, y, W - 72, 146, 26); g.fill(); g.fillStyle = '#cfd4dc'; rr(g, 68, y + 40, 240 + (i * 67) % 90, 26, 13); g.fill(); g.fillStyle = '#e4e7ec'; rr(g, 68, y + 84, 170 + (i * 41) % 70, 20, 10); g.fill(); g.fillStyle = '#e3edff'; rr(g, W - 272, y + 40, 200, 68, 34); g.fill(); g.fillStyle = '#1c4fb8'; g.font = F(600, 28); g.textAlign = 'center'; g.fillText('Website', W - 172, y + 84); g.textAlign = 'left'; }
  return c;
}
function old(c, g, s) {
  const n = nameOf(s); g.fillStyle = '#d9d6c8'; g.fillRect(0, 0, W, H); g.fillStyle = '#2b3f8f'; g.fillRect(0, 0, W, 196); g.fillStyle = '#fff'; line(g, n.toUpperCase(), 26, 122, W - 52, (z) => T(z, 'bold'), 54, 24); g.font = T(28, 'italic'); g.fillText('Welcome to our web site!!', 28, 168);
  g.fillStyle = '#b9b5a2'; g.fillRect(0, 196, W, 54); g.fillStyle = '#1a1acc'; g.font = T(25, 'bold'); ['Home', 'About Us', 'Prices', 'Photos', 'Links', 'Guestbook'].forEach((t, i) => g.fillText(t, 24 + i * 122, 232));
  g.fillStyle = '#8d8a80'; g.fillRect(28, 284, 330, 250); g.fillStyle = '#a7a498'; g.fillRect(40, 296, 306, 226); g.fillStyle = '#6f6c62'; g.font = T(24); g.fillText('shop_photo_3.jpg', 108, 420);
  g.fillStyle = '#222'; g.font = T(27); ['We are a local business', s.town ? 'located in ' + s.town + '.' : 'located in your area.', 'Please call us during', 'business hours to make', 'an appointment. We will', 'call you back.'].forEach((t, i) => line(g, t, 384, 314 + i * 38, W - 404, (z) => T(z), 27));
  g.fillStyle = '#b3121f'; line(g, '*** PLEASE CALL FOR PRICES ***', 90, 612, W - 180, (z) => T(z, 'bold'), 36); g.strokeStyle = '#777'; g.lineWidth = 2; for (let i = 0; i < 6; i++) { g.strokeRect(28, 650 + i * 62, 470, 62); g.strokeRect(498, 650 + i * 62, 234, 62); } g.fillStyle = '#222'; [...s.trade.r, 'Other services', 'Weekends', 'Holidays'].forEach((r, i) => { g.font = T(29); g.fillText(r, 46, 691 + i * 62); g.fillText('call us', 520, 691 + i * 62); });
  g.fillStyle = '#444'; ['Hours: call first', 'Directions: turn left at the light, second door', 'Parking in back'].forEach((t, i) => line(g, t, 28, 1090 + i * 46, W - 56, (z) => T(z), 29)); g.fillStyle = '#1a1acc'; g.font = T(29); g.fillText('Click here to email us', 28, 1250); g.fillStyle = '#777'; g.font = T(23); g.fillText('Best viewed in 800x600. Last updated 2011.', 28, 1420); return c;
}

function pole(g, h) { g.save(); g.beginPath(); g.rect(0, 0, W, h); g.clip(); let q = g.createLinearGradient(0, 0, W, h); q.addColorStop(0, '#2a1417'); q.addColorStop(.5, '#7c2f2a'); q.addColorStop(1, '#1a0d12'); g.fillStyle = q; g.fillRect(0, 0, W, h); g.translate(W * .73, h * .44); g.rotate(-.5); for (let i = -12; i < 12; i++) { g.fillStyle = i % 3 === 0 ? 'rgba(255,255,255,.92)' : Math.abs(i % 3) === 1 ? 'rgba(255,112,96,.95)' : 'rgba(42,92,190,.9)'; g.fillRect(-112, i * 76, 224, 50); } const s = g.createLinearGradient(-112, 0, 112, 0); s.addColorStop(0, 'rgba(8,6,9,.96)'); s.addColorStop(.35, 'rgba(8,6,9,.12)'); s.addColorStop(.5, 'rgba(255,255,255,.35)'); s.addColorStop(.62, 'rgba(8,6,9,.05)'); s.addColorStop(1, 'rgba(8,6,9,.97)'); g.fillStyle = s; g.fillRect(-116, -1000, 232, 2000); g.restore(); }
function glow(g, h) { g.fillStyle = '#140a10'; g.fillRect(0, 0, W, h); [[.78, .22, .62, '255,138,120', .95], [.18, .55, .55, '120,86,220', .7], [.62, .78, .5, '255,190,160', .5]].forEach(([x, y, r, c, a]) => { const q = g.createRadialGradient(x * W, y * h, 0, x * W, y * h, r * W); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(0, 0, W, h); }); }
const LIT = [[[168, 597], [325, 608], [330, 730], [172, 710]], [[680, 648], [797, 662], [794, 738], [677, 725]], [[208, 470], [260, 476], [266, 540], [212, 533]]];   // the windows of slate.webp
export function after(s, img) {
  const c = cv(), g = c.getContext('2d'), t = s.trade, A = 980, n = nameOf(s); g.fillStyle = '#090a0d'; g.fillRect(0, 0, W, H);
  if (t.pole) pole(g, A); else if (img && img.width) {
    const k = Math.max(W / img.width, A / img.height), w = img.width * k, h = img.height * k, x = (W - w) * t.y; g.drawImage(img, x, 0, w, h);
    if (t.night) {                                                    // the same house after dark: the lights are on
      g.globalCompositeOperation = 'multiply'; g.fillStyle = '#3d4d86'; g.fillRect(0, 0, W, A); const P = (p) => [x + p[0] * k, p[1] * k];
      LIT.forEach((q) => { const c0 = P([(q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2]), r = Math.hypot(q[2][0] - q[0][0], q[2][1] - q[0][1]) * k * 1.25, z = g.createRadialGradient(c0[0], c0[1], r * .2, c0[0], c0[1], r); z.addColorStop(0, 'rgba(255,160,80,.55)'); z.addColorStop(1, 'rgba(255,130,60,0)'); g.globalCompositeOperation = 'screen'; g.fillStyle = z; g.fillRect(c0[0] - r, c0[1] - r, 2 * r, 2 * r);
        g.save(); g.globalCompositeOperation = 'source-over'; g.beginPath(); q.forEach((p, i) => { const u = P(p); if (i) g.lineTo(...u); else g.moveTo(...u); }); g.closePath(); g.clip(); g.drawImage(img, x, 0, w, h); g.fillStyle = 'rgba(255,176,88,.38)'; g.fillRect(0, 0, W, A); g.restore(); });
      g.globalCompositeOperation = 'source-over';
    }
  } else glow(g, A);
  let q = g.createLinearGradient(0, A * .42, 0, A); q.addColorStop(0, 'rgba(9,10,13,0)'); q.addColorStop(.72, 'rgba(9,10,13,.86)'); q.addColorStop(1, 'rgba(9,10,13,1)'); g.fillStyle = q; g.fillRect(0, A * .42, W, A * .58 + 2); q = g.createLinearGradient(0, 0, 0, 190); q.addColorStop(0, 'rgba(9,10,13,.66)'); q.addColorStop(1, 'rgba(9,10,13,0)'); g.fillStyle = q; g.fillRect(0, 0, W, 190);
  g.fillStyle = '#fff'; line(g, n, 40, 118, W - 210, (z) => F(700, z), 36, 24); g.lineWidth = 5; g.lineCap = 'round'; g.strokeStyle = '#fff'; g.beginPath(); g.moveTo(W - 86, 98); g.lineTo(W - 42, 98); g.moveTo(W - 86, 114); g.lineTo(W - 42, 114); g.stroke();
  g.fillStyle = '#fff'; g.letterSpacing = '-3px'; let z = 100; const w2 = () => { g.font = F(700, z); return Math.max(...t.h.map((x) => g.measureText(x).width)); }; while (w2() > W - 76 && z > 60) z -= 2; t.h.forEach((x, i) => g.fillText(x, 36, 772 + i * z * 1.02 - (100 - z))); g.letterSpacing = '0px';
  g.fillStyle = 'rgba(255,255,255,.84)'; line(g, t.s, 40, 934, W - 80, (y) => F(450, y), 32);
  g.fillStyle = t.c[0]; rr(g, 38, 978, 356, 96, 48); g.fill(); g.fillStyle = t.c[1]; g.textAlign = 'center'; g.font = F(700, 34); g.fillText(t.b, 216, 1038); g.strokeStyle = 'rgba(255,255,255,.42)'; g.lineWidth = 2.5; rr(g, 414, 978, 308, 96, 48); g.stroke(); g.fillStyle = '#fff'; g.fillText('Call', 568, 1038); g.textAlign = 'left';
  t.r.forEach((x, i) => { const y = 1122 + i * 104; g.strokeStyle = 'rgba(255,255,255,.15)'; g.lineWidth = 2; g.beginPath(); g.moveTo(40, y); g.lineTo(W - 40, y); g.stroke(); g.fillStyle = '#fff'; g.font = F(600, 36); g.fillText(x, 40, y + 66); g.strokeStyle = t.c[0]; g.lineWidth = 4.5; g.beginPath(); g.moveTo(W - 64, y + 40); g.lineTo(W - 50, y + 54); g.lineTo(W - 64, y + 68); g.stroke(); });
  g.fillStyle = 'rgba(255,255,255,.7)'; line(g, s.town ? n + ', ' + s.town : n, 40, 1490, W - 80, (y) => F(500, y), 28); return c;
}
