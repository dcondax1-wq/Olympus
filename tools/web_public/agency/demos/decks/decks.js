/* Long Supper: pull the tape, the deck grows. Rendered frames on a canvas, the tape drawn along the real edge of the deck. */
(() => {
const $ = s => document.querySelector(s), pin = $('#pin'), hero = $('#hero'), cv = $('#yard'), ctx = cv.getContext('2d'), knob = $('#tape'), feet = $('#feet'), cap = $('#cap');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, tall = matchMedia('(max-aspect-ratio: 1/1)'), v = tall.matches ? 'phone' : 'wide', b = `p/${v}-`;
const LAST = 42, STEP = 2, N = LAST / STEP, FT = .4757, MAX = 20, POS = v === 'phone' ? [.5, .3] : [.5, .4];
const frames = new Array(N + 1); let tape = null, want = 0, cur = 0, shown = -1, W = 0, H = 0, R = 1, fit = [0, 0, 1, 1], held = false, touched = false, raf = 0, seen = true, end = null;
const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => (i.decode ? i.decode().catch(() => {}) : Promise.resolve()).then(() => ok(i)); i.onerror = no; i.src = src; });
const CAPS = [[0, 'Pull the tape.'], [2, 'Room for your boots.'], [6, 'Coffee, standing up.'], [9, 'Dinner for two, outside.'], [12, 'A roof of beams for the hot days.'], [16.500, 'Chairs nobody wants to leave.'], [19.600, 'Lights on. You live out here now.']];
function size() { W = pin.clientWidth; H = pin.clientHeight; R = Math.min(devicePixelRatio || 1, 2); cv.width = W * R; cv.height = H * R; const ia = v === 'phone' ? .5 : 1.6, w = Math.max(W, H * ia), h = w / ia; fit = [(W - w) * POS[0], (H - h) * POS[1], w, h]; shown = -1; wake(); }
const pt = (x, y) => [fit[0] + x * fit[2], fit[1] + y * fit[3]];
function edge(ft) { const f = Math.min(tape.length - 1.001, Math.max(0, ft * 4)), i = Math.floor(f), k = f - i, a = tape[i], c = tape[i + 1]; const m = j => a[j] + (c[j] - a[j]) * k; return [pt(m(0), m(1)), pt(m(2), m(3))]; }
const near = i => { for (let d = 0; d <= N; d++) { if (frames[i - d]) return frames[i - d]; if (frames[i + d]) return frames[i + d]; } return null; };
function paint() {
  ctx.setTransform(R, 0, 0, R, 0, 0); const f = cur / MAX * N, i = Math.floor(f + 1e-6), k = f - i, a = near(i), c = near(Math.min(N, i + 1)); if (!a) return;
  const put = (im, al) => { ctx.globalAlpha = al; ctx.drawImage(im, fit[0], fit[1], fit[2], fit[3]); };
  put(a, 1); if (k > .8 && c && c !== a) put(c, Math.min(1, (k - .8) / .18)); ctx.globalAlpha = 1;
  if (!tape) return;
  // the blade
  const dusk = cur / MAX, n = Math.max(1, Math.ceil(cur * 4)); ctx.beginPath(); const L = [], Q = []; for (let j = 0; j <= n; j++) { const e = edge(Math.min(cur, j / 4)); L.push(e[0]); Q.push(e[1]); }
  L.forEach((p, j) => j ? ctx.lineTo(...p) : ctx.moveTo(...p)); Q.slice().reverse().forEach(p => ctx.lineTo(...p)); ctx.closePath(); ctx.save(); ctx.shadowColor = 'rgba(0,0,0,.45)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 5; ctx.fillStyle = `rgb(${255 - 40 * dusk | 0},${212 - 62 * dusk | 0},${20 + 10 * dusk | 0})`; ctx.fill(); ctx.restore();
  ctx.strokeStyle = ctx.fillStyle = '#16170f';
  for (let j = 1; j / 4 <= cur; j++) { const e = edge(j / 4), w = Math.hypot(e[1][0] - e[0][0], e[1][1] - e[0][1]), full = j % 4 === 0, l = full ? 1 : j % 2 ? .3 : .5; ctx.lineWidth = Math.max(.6, w * (full ? .06 : .035)); ctx.beginPath(); ctx.moveTo(...e[1]); ctx.lineTo(e[1][0] + (e[0][0] - e[1][0]) * l, e[1][1] + (e[0][1] - e[1][1]) * l); ctx.stroke();
    if (full && w > 13 && j / 4 < cur - .4) { const e2 = edge(j / 4 + .8), q = (o) => [(o[1][0] - o[0][0]) / w, (o[1][1] - o[0][1]) / w]; const x = q(e), y = [(e2[0][0] - e[0][0]) / w, (e2[0][1] - e[0][1]) / w], s = w * .62; const t = ctx.getTransform(); ctx.transform(x[0], x[1], y[0] / Math.hypot(...y), y[1] / Math.hypot(...y), e[0][0] + x[0] * w * .08, e[0][1] + x[1] * w * .08); ctx.fillStyle = (j / 4) % 4 ? '#16170f' : '#cf2417'; ctx.font = `700 ${s}px Ins,sans-serif`; ctx.textBaseline = 'top'; ctx.fillText(j / 4, 0, s * .12); ctx.setTransform(t); ctx.fillStyle = '#16170f'; } }
}
function place() { if (!tape) return; const e = edge(cur), k = v === 'phone' ? .74 + .3 * cur / MAX : .62 + .42 * cur / MAX; knob.style.transform = `translate(${(e[0][0] + e[1][0]) / 2}px,${(e[0][1] + e[1][1]) / 2}px) scale(${k.toFixed(3)})`; const f = Math.round(cur); feet.textContent = f + ' ft'; knob.setAttribute('aria-valuenow', f); knob.setAttribute('aria-valuetext', f + ' feet'); let c = CAPS[0][1]; for (const [a, t] of CAPS) if (cur >= a) c = t; if (cap.textContent !== c) cap.textContent = c; }
let last = 0; function tick(ms) { raf = 0; const dt = Math.min(.05, (ms - last) / 1000 || .016); last = ms; if (!seen) return; const d = want - cur; cur = Math.abs(d) < .01 ? want : cur + d * (1 - Math.exp(-dt * (held ? 18 : 6))); if (cur !== shown) { paint(); place(); shown = cur; } if (cur !== want) raf = requestAnimationFrame(tick); }
const wake = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(tick); } };
const to = f => { want = Math.min(MAX, Math.max(0, f)); if (!held) want = Math.round(want / MAX * N) / N * MAX; wake(); }; // at rest the deck stands on a whole frame, never between two
function nearest(x, y) { let best = 0, bd = 1e9; for (let f = 0; f <= MAX; f += .1) { const e = edge(f), d = Math.hypot((e[0][0] + e[1][0]) / 2 - x, ((e[0][1] + e[1][1]) / 2 - y) * 1.4); if (d < bd) { bd = d; best = f; } } return best; }
const xy = e => { const r = pin.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; }; let off = [0, 0];
const grab = (el, e) => { if (!tape) return; held = touched = true; knob.classList.remove('idle'); el.setPointerCapture(e.pointerId); const p = xy(e), c = edge(cur); off = [(c[0][0] + c[1][0]) / 2 - p[0], (c[0][1] + c[1][1]) / 2 - p[1]]; };
knob.addEventListener('pointerdown', e => { e.stopPropagation(); grab(knob, e); });
pin.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse' && e.button === 0) grab(pin, e); }); // with a mouse the whole yard pulls; a finger on the yard scrolls, and that pulls too
for (const el of [knob, pin]) { el.addEventListener('pointermove', e => { if (held) { const p = xy(e); to(nearest(p[0] + off[0], p[1] + off[1])); } }); for (const n of ['pointerup', 'pointercancel']) el.addEventListener(n, () => { if (held) { held = false; to(want); } }); }
knob.addEventListener('keydown', e => { const k = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1, PageDown: 4, PageUp: -4 }[e.key]; if (k) { e.preventDefault(); touched = true; to(Math.round(want) + k); } if (e.key === 'End' || e.key === 'Home') { e.preventDefault(); touched = true; to(e.key === 'End' ? MAX : 0); } });
let ls = 0; addEventListener('scroll', () => { const r = hero.offsetHeight - pin.offsetHeight; if (r < 40 || held) return; const down = scrollY > ls; ls = scrollY; const f = Math.min(1, scrollY / r * 1.2) * MAX; if (down && f > want) { touched = true; to(f); } }, { passive: true });
let atBook = false; const bar = () => $('.bar').classList.toggle('on', !seen && !atBook);
new IntersectionObserver(es => { seen = es[0].isIntersecting; bar(); if (seen) wake(); }).observe(pin);
new IntersectionObserver(es => { atBook = es[0].isIntersecting; bar(); }, { rootMargin: '0px 0px -25% 0px' }).observe($('#book'));
let rs; addEventListener('resize', () => { clearTimeout(rs); rs = setTimeout(() => { if (tall.matches !== (v === 'phone')) return location.reload(); size(); }, 120); });
(async () => {
  const [st, tp] = await Promise.all([load(b + 'start.webp'), fetch(b + 'tape.json').then(r => r.json())]); frames[0] = st; tape = tp; size(); if (!calm) knob.classList.add('idle');
  // every third frame first, so an early pull already works; the ones between wait for the first sign of a person (keeps the first view light)
  const order = []; let coarse = 0; for (const s of [6, 3, 1]) { for (let i = N; i > 0; i -= s) if (!order.includes(i)) order.push(i); if (s === 3) coarse = order.length; }
  const awake = new Promise(r => { for (const n of ['pointerdown', 'pointermove', 'keydown', 'scroll', 'touchstart']) addEventListener(n, r, { once: true, passive: true }); });
  let q = 0; const work = async () => { while (q < order.length) { if (q >= coarse) await awake; if (q >= order.length) return; const i = order[q++]; try { frames[i] = await load(i === N ? b + 'end.webp' : `${b}${String(i * STEP).padStart(2, '0')}.webp`); shown = -1; if (cur !== want || i / N * MAX - cur < 1) wake(); } catch (e) {} } };
  setTimeout(() => { if (!touched && !calm && scrollY < 10) to(4.3); }, 1300); await Promise.all([work(), work(), work(), work()]);
})().catch(() => {});   // a lost picture or a page left while loading: the still stays

/* the plan, true to scale */
const svg = $('#draw'), cor = $('#corner'), S = 24, OX = 56, OY = 74; let pw = 16, pd = 14; const nf = new Intl.NumberFormat('en-US');
const rect = (x, y, w, h, a) => `<rect x="${OX + x * S}" y="${OY + y * S}" width="${w * S}" height="${h * S}" ${a}/>`;
const chair = (x, y, r) => `<g transform="translate(${OX + x * S} ${OY + y * S}) rotate(${r})"><rect x="-19" y="-17" width="38" height="36" rx="5" fill="#20372a"/><rect x="-19" y="-21" width="38" height="9" rx="4" fill="#0f1d15"/></g>`;
function plan() {
  let s = `<rect width="640" height="${OY}" fill="#fff"/><rect x="0" y="${OY - 12}" width="640" height="12" fill="#16170f"/><rect x="${OX + 60}" y="${OY - 12}" width="190" height="12" fill="#9fc3cf"/><text x="${OX + 155}" y="${OY - 24}" text-anchor="middle" font-size="18">your back door</text>`;
  s += rect(0, 0, pw, pd, 'fill="#b8743f"'); for (let y = .46; y < pd; y += .46) s += `<path d="M${OX} ${OY + y * S}h${pw * S}" stroke="#7d4a24" stroke-width="1.2"/>`;
  s += rect(1.5, pd, Math.max(3, pw - 3), .9, 'fill="#9a5d30"') + rect(1.5, pd + .9, Math.max(3, pw - 3), .9, 'fill="#87502a"');
  const has = []; if (pd >= 8 && pw >= 8) { has.push('a table for two'); if (pw >= 12 && pd >= 11) { has[0] = 'a table for six'; s += rect(2.6, 4, 6, 3.1, 'fill="#eadfc9" rx="6"') + [3.7, 5.6, 7.5].map(x => chair(x, 3.2, 0) + chair(x, 7.9, 180)).join(''); } else s += rect(2.6, 3.4, 2.6, 2.6, 'fill="#eadfc9" rx="6"') + chair(1.7, 4.7, -90) + chair(6.1, 4.7, 90); }
  if (pw >= 15 && pd >= 8) { has.push('a grill'); s += rect(pw - 4.7, 1, 3.6, 2, 'fill="#23241d" rx="6"') + rect(pw - 4.3, 1.3, 2.8, 1.3, 'fill="#5b5c52" rx="8"'); }
  if (pw >= 18 && pd >= 12) { has.push('two deep chairs'); s += chair(pw - 3.8, pd - 4.6, -35) + chair(pw - 1.8, pd - 3.2, -65); } if (pd >= 17 && pw >= 14) { has.push('a daybed'); s += rect(1.6, pd - 5.4, 6.3, 3.2, 'fill="#f3efe4" rx="8"') + rect(1.9, pd - 5.1, 1.4, 2.6, 'fill="#cfd9c4" rx="8"'); }
  s += `<g font-size="22" font-weight="700" fill="#16170f"><text x="${OX + pw * S / 2}" y="${OY + (pd + 1.8) * S + 28}" text-anchor="middle">${pw} ft</text><text x="${OX - 26}" y="${OY + pd * S / 2}" text-anchor="middle" transform="rotate(-90 ${OX - 26} ${OY + pd * S / 2})">${pd} ft</text></g>`;
  svg.innerHTML = s; cor.style.left = (OX + pw * S) / 6.4 + '%'; cor.style.top = (OY + pd * S) / 6 + '%';
  const a = pw * pd; $('#p-size').textContent = `${pw} by ${pd} feet`; $('#p-area').textContent = nf.format(a) + ' square feet'; $('#p-boards').textContent = `${Math.ceil(pd * 12 / 5.625)} rows`; $('#p-foot').textContent = (Math.ceil(pw / 8) + 1) * Math.max(1, Math.ceil(pd / 12)); $('#p-days').textContent = a < 130 ? '3 days' : a < 260 ? '4 days' : a < 340 ? '5 days' : '7 days';
  $('#p-fits').textContent = has.length ? 'Room for ' + (has.length > 1 ? has.slice(0, -1).join(', ') + ' and ' + has.at(-1) : has[0]) + '.' : 'Room to stand and look at the garden.'; $('#carry').textContent = `Free, about an hour. We bring your ${pw} by ${pd} drawing along.`;
}
const setp = (w, d) => { const a = Math.min(22, Math.max(6, Math.round(w))), c = Math.min(18, Math.max(6, Math.round(d))); if (a !== pw || c !== pd) { pw = a; pd = c; plan(); } };
let cd = false; cor.addEventListener('pointerdown', e => { cd = true; cor.setPointerCapture(e.pointerId); }); cor.addEventListener('pointermove', e => { if (!cd) return; const r = svg.getBoundingClientRect(), k = 640 / r.width; setp(((e.clientX - r.left) * k - OX) / S, ((e.clientY - r.top) * k - OY) / S); }); for (const n of ['pointerup', 'pointercancel']) cor.addEventListener(n, () => { cd = false; });
cor.addEventListener('keydown', e => { const k = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] }[e.key]; if (k) { e.preventDefault(); setp(pw + k[0], pd + k[1]); } }); plan();
$('#f').addEventListener('submit', e => { e.preventDefault(); $('#ok').textContent = `${new FormData(e.target).get('t')}, a ${pw} by ${pd} deck. This is a sample, so nothing was sent. On your site this lands on your phone.`; });
})();
