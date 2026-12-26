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

/* Latte art with the real geometry of marbling: a drop pushes everything outward (area is kept), a drag pulls it along. Edges stay sharp. */
const cup = $('.scene canvas');
if (cup) {
  const c = cup.getContext('2d'), U = 1000;            // the coffee is a circle of radius 500 in its own units
  let D = [], id = 0, film = 0, own = false;
  const circle = (x, y, r, milk) => { const n = Math.max(28, Math.round(r * 1.1)), p = new Array(n); for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; p[i] = [x + Math.cos(a) * r, y + Math.sin(a) * r]; } return { milk, p }; };
  const push = (x, y, r) => { for (const d of D) for (const q of d.p) { const dx = q[0] - x, dy = q[1] - y, m = dx * dx + dy * dy || 1, k = Math.sqrt(1 + r * r / m); q[0] = x + dx * k; q[1] = y + dy * k; } };
  const even = (d) => { const p = d.p, o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); o.push(a); if (l > 11) { const n = Math.min(6, Math.ceil(l / 9)); for (let k = 1; k < n; k++) o.push([lerp(a[0], b[0], k / n), lerp(a[1], b[1], k / n)]); } } if (o.length > 1500) d.p = o.filter((_, i) => i % 2 === 0); else d.p = o; };
  const drop = (x, y, r, milk = true) => { push(x, y, r); D.push(circle(x, y, r, milk)); D.forEach(even); if (D.length > 46) D.shift(); };
  const pour = (x, y, r) => { if (D.some((d) => d.milk && Math.hypot(d.p[0][0] - x, d.p[0][1] - y) < 260)) drop(x, y, r * .62, false); drop(x, y, r); };
  const swell = (d, x, y, r) => { push(x, y, r); even(d); };
  const pull = (x0, y0, x1, y1, w = 46) => { const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy), n = Math.max(1, Math.ceil(L / 9)); for (let i = 0; i < n; i++) { const cx = x0 + dx * (i + .5) / n, cy = y0 + dy * (i + .5) / n, mx = dx / n * .95, my = dy / n * .95; for (const d of D) for (const q of d.p) { const e = ((q[0] - cx) ** 2 + (q[1] - cy) ** 2) / (w * w); if (e < 7) { const k = Math.exp(-e); q[0] += mx * k; q[1] += my * k; } } } D.forEach(even); };
  const path = (p) => { c.beginPath(); const n = p.length; c.moveTo((p[n - 1][0] + p[0][0]) / 2, (p[n - 1][1] + p[0][1]) / 2); for (let i = 0; i < n; i++) { const a = p[i], b = p[(i + 1) % n]; c.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); } c.closePath(); };
  const draw = (cv = cup, g = c, px = cup.width) => {
    g.setTransform(px / U, 0, 0, px / U, 0, 0); g.clearRect(0, 0, U, U);
    let f = g.createRadialGradient(500, 500, 60, 500, 500, 500); f.addColorStop(0, '#8a4a26'); f.addColorStop(.62, '#7c3f1f'); f.addColorStop(.9, '#63301a'); f.addColorStop(1, '#3d1b10'); g.fillStyle = f; g.fillRect(0, 0, U, U);
    for (const d of D) { path(d.p); if (d.milk) { g.lineWidth = 13; g.strokeStyle = '#b8774d'; g.lineJoin = 'round'; g.stroke(); g.lineWidth = 4; g.strokeStyle = '#e2b793'; g.stroke(); g.fillStyle = '#fff4ea'; } else g.fillStyle = '#7c3f1f'; g.fill(); }
    f = g.createRadialGradient(540, 550, 380, 500, 500, 505); f.addColorStop(0, '#2a0f0600'); f.addColorStop(.8, '#2a0f0633'); f.addColorStop(1, '#2a0f06b8'); g.fillStyle = f; g.fillRect(0, 0, U, U);          // the wall's shade on the surface
    f = g.createLinearGradient(150, 100, 520, 560); f.addColorStop(0, '#2a0f0673'); f.addColorStop(.55, '#2a0f0600'); g.fillStyle = f; g.fillRect(0, 0, U, U);
    g.save(); g.globalCompositeOperation = 'screen'; g.lineCap = 'round'; g.strokeStyle = '#ffffff30'; g.lineWidth = 15; g.beginPath(); g.arc(500, 500, 462, .25, 1.05); g.stroke(); g.restore();
  };
  const paint = () => { if (!id) id = requestAnimationFrame(() => { id = 0; draw(); }); };
  const size = () => { const w = Math.round(cup.clientWidth * Math.min(2.5, devicePixelRatio || 1)); if (cup.width !== w) { cup.width = cup.height = w; draw(); } };
  const stop = () => { clearTimeout(film); film = 0; };
  // recipes: exactly the moves a barista makes
  const R = {
    heart: [['p', 500, 470, 150], ['p', 500, 455, 112], ['p', 500, 445, 78], ['g', 500, 255, 500, 800, 40]],
    tulip: [['p', 500, 660, 100], ['p', 500, 600, 92], ['p', 500, 530, 88], ['p', 500, 440, 84], ['p', 500, 340, 74], ['g', 500, 200, 500, 860, 58]],
    leaf: [...Array.from({ length: 9 }, (_, i) => ['p', 500 + (i % 2 ? 12 : -12), 700 - i * 44, 88 - i * 4.4]), ['g', 500, 190, 500, 850, 40]],
  };
  const play = (name, slow = 1) => { stop(); D = []; paint(); if (name === 'clear') return; const L = R[name]; let i = 0;
    const next = () => { if (i >= L.length) { film = 0; return; } const s = L[i++];
      if (calm.matches) { s[0] === 'p' ? pour(s[1], s[2], s[3]) : pull(s[1], s[2], s[3], s[4], s[5]); draw(); return next(); }
      if (s[0] === 'p') { const n = 7; let k = 0; const first = s[3] / Math.sqrt(n); pour(s[1], s[2], first); const mine = D[D.length - 1]; const grow = () => { if (++k >= n) { film = setTimeout(next, 16 * slow); return; } swell(mine, s[1], s[2], first); paint(); film = setTimeout(grow, 16 * slow); }; paint(); film = setTimeout(grow, 16); }
      else { const n = 26; let k = 0; const f = () => { const y0 = lerp(s[2], s[4], k / n), y1 = lerp(s[2], s[4], ++k / n); pull(s[1], y0, s[3], y1, s[5]); paint(); film = k < n ? setTimeout(f, 16) : setTimeout(next, 16); }; f(); } };
    next(); };
  const spot = (e) => { const r = cup.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * U, (e.clientY - r.top) / r.height * U]; };
  let p = null, hold = 0, mine = null, moved = 0, was = null;
  // the cup fills a phone's screen, so a quick flick up or down still scrolls the page and leaves the milk alone
  const copy = () => D.map((d) => ({ milk: d.milk, p: d.p.map((q) => [q[0], q[1]]) }));
  cup.addEventListener('pointerdown', (e) => { stop(); if (!own) { own = true; } cup.setPointerCapture(e.pointerId); was = { t: e.timeStamp, x: e.clientX, y: e.clientY, D: copy() }; p = spot(e); moved = 0; mine = null; const [x, y] = p; hold = setTimeout(function more() { if (!p || moved > 26) return; if (!mine) { pour(x, y, 42); mine = D[D.length - 1]; } else if (mine.r < 9) swell(mine, x, y, 34); mine.r = (mine.r || 0) + 1; paint(); hold = setTimeout(more, 40); }, 110); });
  cup.addEventListener('pointermove', (e) => { if (!p) return; const q = spot(e), l = Math.hypot(q[0] - p[0], q[1] - p[1]); moved += l; if (moved < 14 || l < 2) return; pull(p[0], p[1], q[0], q[1]); p = q; paint(); });
  const up = (e) => { const dy = e.clientY - was.y; if (p && e.pointerType === 'touch' && e.timeStamp - was.t < 320 && Math.abs(dy) > 70 && Math.abs(dy) > 2 * Math.abs(e.clientX - was.x)) { D = was.D; p = null; clearTimeout(hold); paint(); scrollBy({ top: -Math.sign(dy) * innerHeight * .75, behavior: calm.matches ? 'auto' : 'smooth' }); return; } if (p && moved <= 26 && !mine) pour(p[0], p[1], 78); p = null; clearTimeout(hold); paint(); }; cup.addEventListener('pointerup', up); cup.addEventListener('pointercancel', () => { p = null; clearTimeout(hold); });
  $$('.shapes button').forEach((b) => b.addEventListener('click', () => { own = true; play(b.dataset.s); $('.how').textContent = b.dataset.s === 'clear' ? 'Tap to pour milk. Drag to pull it.' : 'Now drag through it and make it yours.'; }));
  $('[data-save]').addEventListener('click', () => { const s = document.createElement('canvas'); s.width = s.height = 1080; const g = s.getContext('2d'), t = document.createElement('canvas'); t.width = t.height = 1000; draw(t, t.getContext('2d'), 1000); const im = $('.scene img'); g.drawImage(im, 0, 0, im.naturalWidth, im.naturalHeight, -1080 * .62, -1080 * .62, 1080 * 2.24, 1080 * 2.24); g.save(); g.beginPath(); const rr = 1080 * 2.24 * .166; g.arc(540, 540, rr, 0, 7); g.clip(); g.drawImage(t, 540 - rr, 540 - rr, rr * 2, rr * 2); g.restore(); s.toBlob(async (b) => { const f = new File([b], 'my-cup.png', { type: 'image/png' }); try { if (navigator.canShare && navigator.canShare({ files: [f] }) && matchMedia('(pointer: coarse)').matches) { await navigator.share({ files: [f] }); return; } } catch (err) { if (err.name === 'AbortError') return; } const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'my-cup.png'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); $('.how').textContent = 'Saved. Show it at the counter.'; }); });
  size(); new ResizeObserver(size).observe(cup); draw();
  if (keep.get('tile')) play('tulip', 0); else { keep.set('tile', 1); setTimeout(() => { if (!own) play('tulip', 1.4); }, 600); }

  // a normal week at the counter (example figures for the sample)
  const B = { Mon: [55, 90, 70, 40, 30, 45, 40, 25, 20, 15], Tue: [50, 85, 65, 35, 25, 40, 40, 20, 15, 15], Wed: [50, 85, 65, 40, 30, 45, 40, 25, 20, 15], Thu: [55, 90, 70, 40, 30, 45, 45, 25, 20, 20], Fri: [60, 95, 80, 55, 45, 60, 55, 40, 35, 30], Sat: [0, 40, 70, 95, 100, 90, 70, 55, 45, 35], Sun: [0, 0, 55, 85, 100, 90, 65, 45, 30, 0] }, names = Object.keys(B);
  const full = { Mon: 'Monday', Tue: 'Tuesday', Wed: 'Wednesday', Thu: 'Thursday', Fri: 'Friday', Sat: 'Saturday', Sun: 'Sunday' }, hr = (i) => { const h = i + 6; return `${h % 12 || 12} ${h < 12 ? 'am' : 'pm'}`; };
  const week = (d) => { const v = B[d], open = v.filter((x) => x), lo = Math.min(...open), q = v.indexOf(lo); $('.bars').innerHTML = v.map((x, i) => `<div class="${x === lo ? 'q' : x ? '' : 'shut'}"><i style="--v:${Math.max(3, x)}"></i><span>${(i + 6) % 12 || 12}</span></div>`).join(''); $('.best').textContent = `${full[d]}: quietest from ${hr(q)}, busiest around ${hr(v.indexOf(Math.max(...v)))}.`; $$('.days button').forEach((b) => b.setAttribute('aria-pressed', b.textContent === d)); };
  names.forEach((d) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = d; b.setAttribute('aria-label', full[d]); b.addEventListener('click', () => week(d)); $('.days').append(b); }); week(names[(new Date().getDay() + 6) % 7]);
}
const menu = $('.menu');
if (menu) {
  const M = { Coffee: [['Espresso', 'Short and strong', 3.25, 'vn'], ['Flat white', 'Two shots, a little milk', 4.5, 'n'], ['Latte', 'One shot, a lot of milk', 4.75, 'n'], ['Filter', 'A big cup, one free refill', 3.5, 'vn'], ['Iced black', 'Brewed cold overnight', 4.75, 'vn'], ['Hazelnut mocha', 'Our own chocolate and nut syrup', 5.5, '']], 'Not coffee': [['Hot chocolate', 'Dark, not too sweet', 4.5, 'dn'], ['Mint tea', 'Fresh leaves in a glass', 3.5, 'vdn'], ['Lemonade', 'Pressed here, with salt', 4, 'vdn'], ['Decaf anything', 'Same price, same care', 4.5, 'dn']], 'On toast': [['Tomato toast', 'Garlic, good oil, salt', 8, 'vdn'], ['Eggs and greens', 'Soft eggs, whatever is green today', 10.5, 'dn'], ['Ricotta and honey', 'Thick slice, black pepper', 9, 'dn'], ['Almond butter and pear', 'With a pinch of chili', 8.5, 'vd']], 'From the oven': [['Orange bun', 'Out at 7 and 10', 4, 'dn'], ['Banana bread', 'Toasted, with walnuts', 4.25, 'vd'], ['Salt cookie', 'Big enough for two', 3.75, 'dn']] };
  const f = new Set(), n = {}, usd = (x) => '$' + x.toFixed(2);
  const tray = () => { const L = Object.entries(n).filter(([, k]) => k), all = Object.values(M).flat(), sum = L.reduce((s, [k, q]) => s + q * all.find((x) => x[0] === k)[2], 0), q = L.reduce((s, [, k]) => s + k, 0); $('.tray').hidden = !q; $('.tray b').textContent = usd(sum); $('.tray span').textContent = q === 1 ? '1 thing' : q + ' things'; carry(L.map(([k, v]) => `${v} × ${k}`).join(', ')); };
  const draw = () => { menu.innerHTML = Object.entries(M).map(([h, L]) => { const S = L.filter((x) => [...f].every((k) => x[3].includes(k))); return `<section><h2>${h}</h2>${S.map((x) => `<div class="it"><p><b>${x[0]}</b><span>${x[1]}</span></p><em>${usd(x[2])}</em><button type="button" data-k="${x[0]}" class="${n[x[0]] ? 'has' : ''}" aria-label="Add ${x[0]}${n[x[0]] ? ', ' + n[x[0]] + ' so far' : ''}">${n[x[0]] || '+'}</button></div>`).join('') || '<p class="gone">Nothing here fits that. Ask us, we can often swap something.</p>'}</section>`; }).join(''); };
  $$('.filters button').forEach((b) => b.addEventListener('click', () => { const k = b.dataset.f; f.has(k) ? f.delete(k) : f.add(k); b.setAttribute('aria-pressed', f.has(k)); draw(); }));
  menu.addEventListener('click', (e) => { const b = e.target.closest('[data-k]'); if (!b) return; const k = b.dataset.k; n[k] = ((n[k] || 0) + 1) % 10; b.textContent = n[k] || '+'; b.classList.toggle('has', !!n[k]); b.setAttribute('aria-label', `Add ${k}${n[k] ? ', ' + n[k] + ' so far' : ''}`); tray(); });
  draw();
}
