/* Shared behaviour: light / dark, the menu, "open now", the booking form, and a preview with a client's own name (?biz=&town=&phone=). */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement, calm = matchMedia('(prefers-reduced-motion: reduce)');
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), lerp = (a, b, t) => a + (b - a) * t;
const keep = { get(k) { try { return sessionStorage.getItem(k); } catch { return null; } }, set(k, v) { try { sessionStorage.setItem(k, v); } catch { /* private window */ } } };

const barTint = () => { const m = $$('meta[name="theme-color"]'); m.slice(1).forEach((x) => x.remove()); m[0].removeAttribute('media'); m[0].content = getComputedStyle($('.sample') || $('.top')).backgroundColor; };   // the phone's own bar takes the colour of the top strip
barTint();
$$('[data-theme-btn]').forEach((b) => b.addEventListener('click', () => {
  const t = root.dataset.theme === 'dark' ? 'light' : 'dark';
  root.dataset.theme = t; try { localStorage.setItem('site.theme', t); } catch { /* */ }
  barTint(); dispatchEvent(new Event('themechange'));
}));

const sheet = $('#menu');
if (sheet) {
  $('.burger').addEventListener('click', () => sheet.showModal());
  sheet.addEventListener('click', (e) => { if (e.target.closest('a, [data-close]')) sheet.close(); });
}

// the hours in the footer say what is true right now, on the visitor's own clock
const hoursEl = $('.hours');
if (hoursEl) {
  const H = JSON.parse(hoursEl.dataset.hours), names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const clock = (h) => { const m = Math.round(h % 1 * 60), k = Math.floor(h); return `${k % 12 || 12}${m ? ':' + String(m).padStart(2, '0') : ''} ${k < 12 ? 'am' : 'pm'}`; };
  const now = new Date(), d = now.getDay(), t = now.getHours() + now.getMinutes() / 60, today = H[d];
  let say;
  if (today && t >= today[0] && t < today[1]) say = `Open now, until ${clock(today[1])}`;
  else if (today && t < today[0]) say = `Closed now, opens at ${clock(today[0])}`;
  else { let k = 1; while (k < 8 && !H[(d + k) % 7]) k++; say = `Closed now, opens ${k === 1 ? 'tomorrow' : names[(d + k) % 7]} at ${clock(H[(d + k) % 7][0])}`; }
  $$('[data-open]').forEach((e) => { e.textContent = say; });
  $$('dt', hoursEl).forEach((e) => { if (e.dataset.days.split(',').includes(String(d))) e.classList.add('now'); });
}

// their own name on the sample: ?biz=Name&town=Town&phone=5551234567
const ask = new URLSearchParams(location.search), clean = (v, n) => (v || '').replace(/[<>{}]/g, '').trim().slice(0, n);
const biz = clean(ask.get('biz') || ask.get('name'), 40), town = clean(ask.get('town') || ask.get('city'), 30), ten = (ask.get('phone') || ask.get('tel') || '').replace(/\D/g, '').replace(/^1(?=\d{10}$)/, ''), tel = ten.length === 10 ? `(${ten.slice(0, 3)}) ${ten.slice(3, 6)}-${ten.slice(6)}` : '';
if (biz) {
  $$('[data-biz]').forEach((e) => { e.textContent = biz; });
  if ($('.sample')) $('.sample').textContent = `A sample made for ${biz}. The prices, hours and wording are examples.`;
  document.title = `${biz} · sample site`;
}
if (town) $$('[data-town]').forEach((e) => { e.textContent = town; });
if (tel) $$('a[href^="tel:"]').forEach((e) => { e.href = 'tel:+1' + ten; if (/\d{3}/.test(e.textContent)) e.textContent = tel; });
if (biz || town || tel) $$('a[href]').forEach((a) => { const h = a.getAttribute('href'); if (/^[\w-]*\.html/.test(h) || h === './') { const [p, x] = h.split('#'); a.href = p + location.search + (x ? '#' + x : ''); } });

// the form: says what is missing next to the field, never sends anything from a sample
const form = $('form.form');
if (form) {
  const carried = keep.get('site.note:' + location.pathname.split('/').slice(-2)[0]), about = form.elements.about;
  if (carried && about && !about.value) about.value = carried;
  const day = form.elements.day;
  if (day) { const n = new Date(); n.setMinutes(n.getMinutes() - n.getTimezoneOffset()); day.min = n.toISOString().slice(0, 10); }
  const bad = (f) => f.required && !f.value.trim() ? f.dataset.miss : f.name === 'phone' && f.value.replace(/\D/g, '').length < 10 ? 'We need all 10 digits to call you back.' : f.name === 'day' && closed(f.value) ? `We are closed on ${closed(f.value)}s. Pick another day.` : '';
  const closed = (v) => { const h = $('.hours'), d = v && h ? new Date(v + 'T12:00') : null; return d && !JSON.parse(h.dataset.hours)[d.getDay()] ? d.toLocaleDateString('en-US', { weekday: 'long' }) : ''; };
  const show = (f) => { const m = bad(f), e = $('#' + f.id + '-e'); if (!e) return m; e.textContent = m; m ? f.setAttribute('aria-invalid', 'true') : f.removeAttribute('aria-invalid'); return m; };
  form.addEventListener('input', (e) => { if (e.target.getAttribute('aria-invalid')) show(e.target); });   // never on blur: the button would move away from under the finger
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const wrong = [...form.elements].filter((f) => f.name && show(f));
    if (wrong[0]) return wrong[0].focus();
    if (form.hasAttribute('data-live')) return form.submit();                  // a client's real site: the host's own form inbox takes it
    const done = $('.done'); $('[data-first]').textContent = form.elements.name.value.trim().split(' ')[0];
    form.hidden = true; done.hidden = false; $('h2', done).focus(); done.scrollIntoView({ block: 'center' });
  });
  if (form.hasAttribute('data-live') && /[?&]sent/.test(location.search)) { form.hidden = true; $('.done').hidden = false; }
  $('[data-again]').addEventListener('click', () => { form.hidden = false; $('.done').hidden = true; form.elements.name.focus(); });
}
const carry = (text) => keep.set('site.note:' + location.pathname.split('/').slice(-2)[0], text);

// run a loop only while the thing is on screen, the tab is open and motion is welcome
const loop = (el, step) => {
  let id = 0, on = false, last = 0;
  const tick = (t) => { const dt = Math.min(.05, (t - last) / 1000 || .016); last = t; id = 0; if (step(dt, t / 1000) !== false && on) id = requestAnimationFrame(tick); };
  const wake = () => { if (on && !id && !document.hidden) { last = performance.now(); id = requestAnimationFrame(tick); } };
  new IntersectionObserver(([x]) => { on = x.isIntersecting; on ? wake() : (cancelAnimationFrame(id), id = 0); }).observe(el);
  document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(id); id = 0; } else wake(); });
  return wake;
};

/* hair: thousands of single strands, on a headline you can shave and on a head you can style */
const css = (n) => getComputedStyle(root).getPropertyValue(n).trim();
const rnd = (seed) => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const mixHex = (a, b, t) => { const p = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), x = p(a), y = p(b); return `rgb(${x.map((v, i) => Math.round(lerp(v, y[i], t)))})`; };
const floor = $('.floor');
if (floor) {
  const cv = $('canvas', floor), c = cv.getContext('2d'), clip = $('.clip'), hint = $('.hint'), again = $('.again');
  const hairCv = document.createElement('canvas'), h = hairCv.getContext('2d'), base = document.createElement('canvas'), b = base.getContext('2d');
  let W, H, R, S = [], left = 0, total = 1, fall = [], dirty = true, id = 0, done = false, ground = [], blade = 40, mine = false;
  const at = { x: 0, y: 0, px: 0, py: 0, a: 0 };
  const tone = () => { const k = css('--hair'), bg = css('--bg'); return [k, mixHex(k, bg, .10), mixHex(k, bg, .2), mixHex(k, bg, .32)]; };
  let T = tone();
  function grow() {
    R = Math.min(2, devicePixelRatio || 1); W = floor.clientWidth; H = floor.clientHeight;
    for (const x of [cv, hairCv, base]) { x.width = W * R; x.height = H * R; } for (const x of [c, h, b]) { x.setTransform(R, 0, 0, R, 0, 0); x.lineCap = 'round'; }
    const lines = ["YOU'RE", 'DUE.'], pad = Math.max(20, (W - 1200) / 2 > 40 ? (W - 1200) / 2 : W < 800 ? 20 : 40);
    b.clearRect(0, 0, W, H); b.fillStyle = css('--letter'); b.textBaseline = 'alphabetic';
    const fit = (t) => { b.font = '100px "Bowlby One", "Arial Black"'; return 100 * (W - pad * 2) / b.measureText(t).width; };
    const sz = lines.map(fit); if (lines[1]) sz[1] = Math.min(sz[1], (H - 74) - sz[0] * .92); let y = 26; const boxes = [];
    if (W >= 800) sz[0] = sz[1] = Math.min(sz[0], (H - 84) / 1.6);
    lines.forEach((t, i) => { b.font = `${sz[i]}px "Bowlby One", "Arial Black"`; y += sz[i] * .74; b.fillText(t, pad - sz[i] * .03, y); boxes.push([y - sz[i] * .74, y, b.measureText(t).width]); y += sz[i] * .10; });
    const d = b.getImageData(0, 0, W * R, H * R).data, on = (x, yy) => x > 0 && yy > 0 && x < W && yy < H && d[((Math.floor(yy * R) * W * R + Math.floor(x * R)) * 4) + 3] > 120;
    const r = rnd(7), step = Math.sqrt(W * H / (W < 800 ? 15500 : 30000)), len = Math.max(17, W < 800 ? W * .052 : 25); S = []; ground = []; fall = []; done = false;
    for (let gy = 0; gy < H; gy += step) for (let gx = 0; gx < W; gx += step) { const x = gx + r() * step, yy = gy + r() * step; if (!on(x, yy)) continue; const n = Math.sin(x * .013 + 1) + Math.cos(yy * .017 + x * .004); S.push({ x, y: yy, a: 1.5 + n * .62 + (r() - .5) * .7, l: len * (.65 + r() * .6), k: (r() - .5) * .9, t: Math.floor(r() * 4), on: true }); }
    left = total = S.length; blade = clip.offsetWidth * .5; dirty = true; patchR = null;
    at.x = at.px = W * (W < 800 ? .74 : .62); at.y = at.py = boxes[boxes.length - 1][1] - 10; grow.first = boxes[0];
  }
  const strand = (g, x, y, a, l, k) => { const ex = x + Math.cos(a + k * .5) * l, ey = y + Math.sin(a + k * .5) * l; g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a - k * .5) * l * .55, y + Math.sin(a - k * .5) * l * .55, ex, ey); };
  // only the patch that was just cut is drawn again, so a phone keeps up with the finger
  let patchR = null; const REACH = 44;
  const hairDraw = () => {
    const q = patchR; patchR = null; dirty = false; h.save();
    if (q) { h.beginPath(); h.rect(q[0], q[1], q[2] - q[0], q[3] - q[1]); h.clip(); h.clearRect(q[0], q[1], q[2] - q[0], q[3] - q[1]); } else h.clearRect(0, 0, W, H);
    h.lineWidth = W < 800 ? 1.35 : 1.6; const near = q ? S.filter((s) => s.on && s.x > q[0] - REACH && s.x < q[2] + REACH && s.y > q[1] - REACH && s.y < q[3] + REACH) : S.filter((s) => s.on);
    for (let t = 3; t >= 0; t--) { h.strokeStyle = T[t]; h.beginPath(); for (const s of near) if (s.t === t) strand(h, s.x, s.y, s.a, s.l, s.k); h.stroke(); }
    h.restore();
  };
  const cutAt = (s) => { if (dirty && !patchR) return; const p = patchR || (patchR = [1e9, 1e9, -1e9, -1e9]); p[0] = Math.min(p[0], s.x - REACH); p[1] = Math.min(p[1], s.y - REACH); p[2] = Math.max(p[2], s.x + REACH); p[3] = Math.max(p[3], s.y + REACH); };
  const drop = (s, vx = 0) => { cutAt(s); s.on = false; left--; dirty = true; if (fall.length < 900) fall.push({ x: s.x, y: s.y, a: s.a, l: s.l, k: s.k, t: s.t, vx: vx * .22 + (Math.random() - .5) * 60, vy: -30 - Math.random() * 60, w: (Math.random() - .5) * 7, g: H - 5 - Math.random() * 16 }); };
  const cutLine = (x0, y0, x1, y1) => { const n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 10)); for (let i = 1; i <= n; i++) { const x = lerp(x0, x1, i / n), y = lerp(y0, y1, i / n); for (const s of S) if (s.on && Math.abs(s.x - x) < blade && s.y > y - 12 && s.y < y + 34) drop(s, (x1 - x0) * 14); } check(); };
  const check = () => { if (!done && left / total < .1) { done = true; for (const s of S) if (s.on) drop(s); hint.textContent = "Much better. Now the real one."; again.textContent = 'Grow it back'; } };
  const move = (x, y) => { at.x = clamp(x, 0, W); at.y = clamp(y, 6, H - 20); cutLine(at.px, at.py, at.x, at.y); at.a = clamp((at.x - at.px) * .8, -14, 14); at.px = at.x; at.py = at.y; wake(); };
  const paint = () => { if (dirty) hairDraw(); c.clearRect(0, 0, W, H); c.drawImage(base, 0, 0, W, H); c.drawImage(hairCv, 0, 0, W, H); c.lineWidth = 1.5; for (let t = 0; t < 4; t++) { c.strokeStyle = T[t]; c.beginPath(); for (const f of ground) if (f.t === t) strand(c, f.x, f.y, f.a, f.l, f.k); for (const f of fall) if (f.t === t) strand(c, f.x, f.y, f.a, f.l, f.k); c.stroke(); } clip.style.transform = `translate3d(${at.x - clip.offsetWidth / 2}px, ${at.y - 6}px, 0) rotate(${at.a.toFixed(1)}deg)`; clip.style.transformOrigin = '50% 4%'; };
  let last = 0; const step = (t) => { id = 0; const dt = Math.min(.04, (t - last) / 1000 || .016); last = t; at.a *= .86; for (let i = fall.length; i--;) { const f = fall[i]; f.vy += 1500 * dt; f.x += f.vx * dt; f.y += f.vy * dt; f.a += f.w * dt; if (f.y > f.g) { f.y = f.g; f.a = (Math.random() - .5) * .8 + (Math.random() < .5 ? 0 : Math.PI); fall.splice(i, 1); if (ground.length < 700) ground.push(f); } } paint(); if (fall.length || Math.abs(at.a) > .1 || film) id = requestAnimationFrame(step); };
  const wake = () => { if (!id) { last = performance.now(); id = requestAnimationFrame(step); } };
  // one finger, one pair of clippers: up and down still scrolls the page
  const spot = (e) => { const r = floor.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top - (e.pointerType === 'touch' ? 34 : 0)]; };
  let down = false, film = 0;
  floor.addEventListener('pointerdown', (e) => { stopFilm(); down = mine = true; [at.px, at.py] = spot(e); at.x = at.px; at.y = at.py; if (e.pointerType !== 'touch') floor.setPointerCapture(e.pointerId); move(at.x, at.y); });
  floor.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && !down) { if (film) return; [at.x, at.y] = spot(e); at.px = at.x; at.py = at.y; return wake(); } if (down) move(...spot(e)); });
  ['pointerup', 'pointercancel'].forEach((n) => addEventListener(n, () => { down = false; }));
  const stopFilm = () => { cancelAnimationFrame(film); film = 0; };
  const pass = (pts, ms, end) => { stopFilm(); const t0 = performance.now(), L = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])), sum = L.reduce((x, y) => x + y, 0); const f = (t) => { let k = clamp((t - t0) / ms, 0, 1); const q = k; let s = q * sum, i = 0; while (i < L.length - 1 && s > L[i]) s -= L[i++]; const u = clamp(s / (L[i] || 1), 0, 1); move(lerp(pts[i][0], pts[i + 1][0], u), lerp(pts[i][1], pts[i + 1][1], u)); film = q < 1 && !done ? requestAnimationFrame(f) : 0; if (!film && end) end(); }; [at.px, at.py] = pts[0]; film = requestAnimationFrame(f); wake(); };
  again.addEventListener('click', () => {
    if (done) { stopFilm(); grow(); paint(); again.textContent = 'Shave it all'; hint.textContent = 'Drag the clippers across.'; return; }
    if (calm.matches) { for (const s of S) if (s.on) { s.on = false; left--; } dirty = true; patchR = null; fall = []; check(); return paint(); }
    const pts = []; let y = 24, dir = 1; while (y < H - 40) { pts.push([dir > 0 ? 0 : W, y], [dir > 0 ? W : 0, y]); y += 40; dir *= -1; } pass(pts, 2600);
  });
  let seen = 0; const start = () => { grow(); T = tone(); paint(); if (!calm.matches && !keep.get('chair4') && !mine) { keep.set('chair4', 1); setTimeout(() => { if (mine) return; const [t, bt] = grow.first, x = W * .17, mid = (t + bt) / 2; pass([[W * .74, at.y], [x + blade, bt - 6], [x, mid], [x, t - 10]], 1500, () => { at.y = at.py = t; }); }, 800); } };
  document.fonts.load('40px "Bowlby One"').then(start, start);
  addEventListener('resize', () => { if (floor.clientWidth !== W) { clearTimeout(seen); seen = setTimeout(() => { grow(); paint(); }, 150); } });
  addEventListener('themechange', () => { T = tone(); const was = S; grow(); if (was.length === S.length) S.forEach((s, i) => { s.on = was[i].on; }); left = S.filter((s) => s.on).length; done = left === 0; dirty = true; patchR = null; paint(); });
}
const groups = $('.groups');
if (groups) {
  const O = { sides: ['Sides', ['0', '1', '2', '3', '4']], fade: ['Fade', ['None', 'Low', 'High']], top: ['Top', ['4', '6', '8', 'Scissors']], neck: ['Neck', ['Square', 'Round', 'Faded']] };
  const pick = { sides: '2', fade: 'Low', top: 'Scissors', neck: 'Square' }, MM = { 0: .8, 1: 3, 2: 6, 3: 10, 4: 13, 6: 19, 8: 25, Scissors: 44 }, WORD = ['zero', 'one', 'two', 'three', 'four', '', 'six', '', 'eight'];
  const cv = $('.head canvas'), c = cv.getContext('2d');
  // the head: a plain side view in a 400 x 400 box
  const face = new Path2D('M300 400C296 372 292 352 297 330C330 296 345 246 340 190C334 104 270 44 192 46C124 48 84 92 80 146C79 160 74 170 70 184C66 196 40 232 40 242C40 252 58 252 60 258C62 264 54 270 54 276C54 282 62 284 62 288C62 294 56 298 58 304C60 312 66 312 66 322C66 340 78 352 104 350C130 348 150 344 160 354C168 364 168 384 164 400Z');
  const ear = new Path2D('M206 196C222 184 242 194 240 214C239 230 228 236 224 248C220 258 206 258 204 246C202 232 200 206 206 196Z');
  const g = document.createElement('canvas').getContext('2d'); g.canvas.width = g.canvas.height = 400;
  const scalp = new Path2D('M82 138C96 142 118 146 136 160C152 172 158 190 172 196C182 200 190 204 192 216L194 250L204 252C214 262 226 258 232 246C246 238 250 268 256 292C262 312 284 326 297 330C330 296 345 246 340 190C334 104 270 44 192 46C124 48 86 92 82 138Z');
  const hairs = [], r = rnd(3); for (let i = 0; i < 26000 && hairs.length < 7600; i++) { const x = 60 + r() * 300, y = 30 + r() * 310; if (!g.isPointInPath(scalp, x, y) || g.isPointInPath(ear, x, y)) continue; const nx = x - 206, ny = y - 200, d = Math.hypot(nx, ny) || 1; hairs.push({ x, y, nx: nx / d, ny: ny / d, r: .75 + r() * .5, j: (r() - .5) * .6, t: Math.floor(r() * 3) }); }
  const now = { sides: 6, top: 44, fade: .5, neck: 0 }; let id = 0;
  const target = () => ({ sides: MM[pick.sides], top: MM[pick.top], fade: { None: 0, Low: .5, High: 1 }[pick.fade], neck: { Square: 0, Round: .5, Faded: 1 }[pick.neck] });
  const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const draw = () => {
    const w = cv.clientWidth, R = Math.min(2, devicePixelRatio || 1); if (cv.width !== Math.round(w * R)) cv.width = cv.height = Math.round(w * R);
    const k = cv.width / 400; c.setTransform(k, 0, 0, k, 0, 0); c.clearRect(0, 0, 400, 400); c.lineCap = 'round'; c.fillStyle = css('--letter'); c.fill(face); c.fillStyle = '#0002'; c.fill(ear);
    const hc = css('--hair'), T = [hc, mixHex(hc, css('--card'), .14), mixHex(hc, css('--card'), .28)]; c.lineWidth = 1.05;
    for (let t = 2; t >= 0; t--) { c.strokeStyle = T[t]; c.beginPath(); for (const s of hairs) { if (s.t !== t) continue;
      const line = 118 + (s.x - 200) * .16, up = 1 - smooth(line - 16, line + 26, s.y); let mm = lerp(now.sides, now.top * (.72 + .28 * smooth(330, 120, s.x)), up);
      const edge = lerp(300, 205, now.fade), low = smooth(edge + 8, edge - 78, s.y - (s.x - 260) * .18); if (now.fade > .02) mm *= lerp(1, low, Math.min(1, now.fade * 2));
      const nape = s.x > 250 && s.y > 268; if (nape) { const ed = smooth(330, 276, s.y); mm *= lerp(1, ed, now.neck > .5 ? 1 : 0); if (now.neck > .1 && now.neck < .9 && (s.x - 292) ** 2 + (s.y - 300) ** 2 > 900 && s.y > 312) continue; }
      if (mm < .35) continue; const L = Math.min(62, mm * 1.42) * s.r, wild = up * .5, bx = s.nx * (.35 + wild) + .30 + s.j, by = s.ny * (.35 + wild) + .62 - up * .95 + s.j * .4, q = Math.hypot(bx, by) || 1, dx = bx / q, dy = by / q;
      c.moveTo(s.x, s.y); c.quadraticCurveTo(s.x + dx * L * .6, s.y + dy * L * .6 - up * L * .12, s.x + dx * L + up * L * .22, s.y + dy * L + up * L * .20); } c.stroke(); }
  };
  const go = () => { id = 0; const t = target(); let more = false; for (const k in now) { const g = t[k] - now[k]; if (calm.matches || Math.abs(g) < .02) now[k] = t[k]; else { now[k] += g * .2; more = true; } } draw(); if (more) id = requestAnimationFrame(go); };
  const say = () => { const f = { None: '', Low: ', low fade', High: ', high fade' }[pick.fade], top = pick.top === 'Scissors' ? 'scissors on top' : `${WORD[pick.top]} on top`; const s = `${WORD[pick.sides][0].toUpperCase() + WORD[pick.sides].slice(1)} on the sides${f}, ${top}, ${pick.neck.toLowerCase()} at the neck.`; $('blockquote').textContent = `“${s}”`; carry(s); };
  for (const [k, [name, opts]] of Object.entries(O)) { const f = document.createElement('fieldset'); f.innerHTML = `<legend>${name}</legend><div class="row">${opts.map((o) => `<button type="button" aria-pressed="${pick[k] === o}">${o}</button>`).join('')}</div>`; f.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; pick[k] = b.textContent; $$('button', f).forEach((x) => x.setAttribute('aria-pressed', x === b)); say(); if (!id) id = requestAnimationFrame(go); }); groups.append(f); }
  Object.assign(now, target()); draw(); say(); addEventListener('resize', draw); addEventListener('themechange', draw);
  const pole = $('.pole'); if (pole && !calm.matches) addEventListener('scroll', () => { pole.style.backgroundPositionY = (scrollY * -.35).toFixed(1) + 'px'; }, { passive: true });
}
const patch = $('.patch');
if (patch) {
  const G = [[0, '1/16 inch', 1.5], [1, '1/8 inch', 3], [2, '1/4 inch', 6], [3, '3/8 inch', 10], [4, '1/2 inch', 13], [5, '5/8 inch', 16], [6, '3/4 inch', 19], [7, '7/8 inch', 22], [8, '1 inch', 25]], all = [];
  G.forEach(([n, inch, mm]) => { const d = document.createElement('div'); d.innerHTML = `<canvas role="img" aria-label="Hair at ${mm} mm"></canvas><b>${n}</b><span>${inch}</span>`; patch.append(d); const cv = $('canvas', d); all.push(() => { const w = cv.clientWidth, R = Math.min(2, devicePixelRatio || 1); cv.width = w * R; cv.height = 118 * R; const c = cv.getContext('2d'); c.setTransform(R, 0, 0, R, 0, 0); c.fillStyle = css('--letter'); c.fillRect(0, 108, w, 10); c.lineCap = 'round'; c.lineWidth = 1.5; const r = rnd(n + 1), hc = css('--hair'), T = [hc, mixHex(hc, css('--card'), .3)]; for (let t = 1; t >= 0; t--) { c.strokeStyle = T[t]; c.beginPath(); for (let i = 0; i < w * .8; i++) { const x = r() * w, L = mm * 4.02 * (.9 + r() * .14), a = -1.571 + (r() - .5) * .22 + .1; c.moveTo(x, 109); c.quadraticCurveTo(x + Math.cos(a) * L * .5, 109 + Math.sin(a) * L * .55, x + Math.cos(a) * L + L * .10, 109 + Math.sin(a) * L * .97); } c.stroke(); } }); });
  const go = () => all.forEach((f) => f()); go(); addEventListener('resize', go); addEventListener('themechange', go);
}
