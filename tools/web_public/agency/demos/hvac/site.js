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

/* one house, one thermostat, six rooms that don't agree */
const house = $('.house');
if (house) {
  const G = {"vents":{"Living room":[0.2748,0.7421],"Kitchen":[0.6027,0.7305],"Bedroom":[0.1242,0.4286],"Bath":[0.4701,0.4163],"Office":[0.706,0.4079],"Basement":[0.3027,0.8216]},"rooms":{"Living room":[[0.1364,0.5248],[0.4855,0.7594]],"Kitchen":[[0.4855,0.5124],[0.7711,0.7492]],"Bedroom":[[0.1364,0.266],[0.3797,0.4867]],"Bath":[[0.3797,0.2574],[0.5278,0.4815]],"Office":[[0.5278,0.2521],[0.7711,0.4728]],"Basement":[[0.1364,0.8012],[0.7711,0.9551]]},"duct":[[0.1806,0.8007],[0.6883,0.7827]],"furnace":[0.4945,0.8576],"cond":[0.8686,0.7309],"thermo":[0.4126,0.558]};
  const OFF = { 'Living room': 0, Kitchen: 3, Bedroom: -5, Bath: -2, Office: -9, Basement: 2 }, FLOW = { 'Living room': 1, Kitchen: 1.35, Bedroom: .4, Bath: .7, Office: .12, Basement: 1.1 };
  const more = () => $$('[data-src]', house).forEach((i) => { i.src = i.dataset.src; }); document.readyState === 'complete' ? more() : addEventListener('load', more);   // the cold and the hot picture come after the page
  const tags = $('.tags'), el = {}, range = $('#t'), sw = $('.bal'), deg = $('.deg'), cv = $('canvas', house), c = cv.getContext('2d');
  for (const [n, [[x0, y0], [x1]]] of Object.entries(G.rooms)) { const s = el[n] = document.createElement('span'); s.style.left = (x0 + x1) / 2 * 100 + '%'; s.style.top = (y0 + .018) * 100 + '%'; tags.append(s); }
  let set = 68, bal = 0, balTo = 0, shown = 68, id = 0;
  const mix = (a, b, t) => a.map((v, i) => Math.round(lerp(v, b[i], t)));
  const paint = () => {
    const dark = root.dataset.theme === 'dark', k = (shown - 70) / 15;
    const [cold, mild, hot] = dark ? [[9, 26, 48], [16, 24, 28], [52, 19, 11]] : [[190, 216, 244], [233, 238, 240], [250, 205, 189]];
    root.style.setProperty('--air', `rgb(${mix(mild, k < 0 ? cold : hot, Math.min(1, Math.abs(k)))})`);
    house.style.setProperty('--c', clamp(-k, 0, 1).toFixed(3)); house.style.setProperty('--h', clamp(k, 0, 1).toFixed(3));
    root.style.setProperty('--w', lerp(56, 142, clamp((shown - 55) / 30, 0, 1)).toFixed(1));
    deg.textContent = Math.round(shown) + '°';
    for (const n in el) { const d = OFF[n] * (1 - bal); el[n].textContent = Math.round(shown + d) + '°'; el[n].className = d <= -3.5 ? 'off' : d >= 2.5 ? 'over' : ''; }
  };
  const run = () => { id = 0; const a = set - shown, b = balTo - bal; if (calm.matches) { shown = set; bal = balTo; } else { shown = Math.abs(a) < .05 ? set : shown + a * .18; bal = Math.abs(b) < .004 ? balTo : bal + b * .07; } paint(); if (shown !== set || bal !== balTo) id = requestAnimationFrame(run); };
  const go = () => { if (!id) id = requestAnimationFrame(run); $('.why').textContent = balTo ? `Every room now sits at ${set}°. Same furnace, the air just goes where it should.` : `The office is 9° colder than the hall where the thermostat hangs. Turning it up only cooks the kitchen.`; };
  range.addEventListener('input', () => { set = +range.value; go(); });
  sw.addEventListener('click', () => { balTo = balTo ? 0 : 1; sw.setAttribute('aria-checked', !!balTo); go(); carry(balTo ? 'One room is always off, please balance the air' : ''); });
  addEventListener('themechange', paint); paint(); go();
  // the air itself: soft streaks out of each vent, as many as that room really gets
  let W = 0, H = 0; const P = [];
  const size = () => { const r = Math.min(2, devicePixelRatio || 1); W = house.clientWidth; H = house.clientHeight; cv.width = W * r; cv.height = H * r; c.setTransform(r, 0, 0, r, 0, 0); c.lineCap = 'round'; };
  size(); new ResizeObserver(size).observe(house);
  const names = Object.keys(G.vents), debt = {};
  if (!calm.matches) loop(house, (dt) => {
    c.clearRect(0, 0, W, H);
    for (const n of names) { const f = lerp(FLOW[n], .85, bal); debt[n] = (debt[n] || 0) + f * dt * 17; while (debt[n] > 1) { debt[n]--; const [x, y] = G.vents[n], up = n === 'Basement' ? 1 : -1, [[x0], [x1]] = G.rooms[n]; P.push({ x: x * W, y: y * H, vx: ((x0 + x1) / 2 - x) * W * (.5 + Math.random() * .7) + (Math.random() - .5) * 14, vy: up * W * (.05 + Math.random() * .06), a: 0, life: 1.7 + Math.random(), s: Math.random() * 9, b: G.rooms[n] }); } }
    const heat = shown >= 70; c.lineWidth = Math.max(2.2, W / 210); c.strokeStyle = heat ? '#ff5a2c' : '#2f8dff';
    for (let i = P.length; i--;) { const p = P[i]; p.a += dt; if (p.a > p.life) { P.splice(i, 1); continue; } p.vx *= 1 - dt * .5; const wob = Math.sin(p.a * 2.6 + p.s) * 7, dx = (p.vx + wob) * dt, dy = p.vy * dt; p.x = clamp(p.x + dx, p.b[0][0] * W + 4, p.b[1][0] * W - 4); p.y = clamp(p.y + dy, p.b[0][1] * H + 6, p.b[1][1] * H); const q = p.a / p.life; c.globalAlpha = Math.sin(q * Math.PI) * .42; c.beginPath(); c.moveTo(p.x, p.y); c.quadraticCurveTo(p.x - dx * 9, p.y - dy * 9, p.x - dx * 15, p.y - dy * 18); c.stroke(); }
    c.globalAlpha = 1;
  });
  const C = [['Thermostat', 'Set to heat, five degrees above the room. Blank screen? New batteries.'], ['Breaker', 'Find the one marked furnace. Flip it fully off, then on, once.'], ['Filter', 'Slide it out and hold it to a light. If no light comes through, run without it for an hour.'], ['Switch by the furnace', 'It looks like a light switch, often gets bumped. It should be up.']], on = new Set();
  C.forEach(([t, d], i) => { const li = document.createElement('li'); li.innerHTML = `<button type="button" aria-pressed="false"><i aria-hidden="true">${i + 1}</i><b>${t}</b><span>${d}</span></button>`; const b = li.firstChild; b.addEventListener('click', () => { on.has(i) ? on.delete(i) : on.add(i); b.setAttribute('aria-pressed', on.has(i)); say(); }); $('.checks').append(li); });
  const say = () => { $('.res').textContent = on.size === 4 ? 'All four checked and still cold? That one is for us.' : on.size ? `${4 - on.size} to go. Tap each one you have tried.` : 'Tap each one once you have tried it.'; if (on.size) carry('No heat. Already checked: ' + [...on].map((i) => C[i][0].toLowerCase()).join(', ')); }; say();
}
const signs = $('.signs');
if (signs) {
  const S = { heat: [['Nothing happens at all', 'No power to the furnace, or the thermostat.', 'Tonight if it is freezing. Pipes can burst below 20°F outside.', '$95 to $260'], ['It runs but blows cold air', 'The burner is not lighting, often a dirty flame sensor.', 'A day, with space heaters kept away from curtains.', '$140 to $320'], ['It starts, then stops, over and over', 'A clogged filter, or it is too big for the house.', 'A few days. Change the filter first.', '$95 to $280'], ['Banging when it starts', 'Gas lighting late. Turn it off.', 'It should not wait. Call us today.', '$150 to $390']], cool: [['It runs but the air is warm', 'Low on refrigerant, or a dirty coil outside.', 'Yes, but turn it off so it does not ice up.', '$160 to $480'], ['Ice on the pipes', 'Not enough air moving across the coil. Often the filter.', 'Turn cooling off, fan on, and let it melt for 3 hours.', '$95 to $420'], ['Water on the floor', 'The drain line is blocked.', 'A day, with a bucket. Turn it off.', '$120 to $210'], ['The outside unit only hums', 'A worn capacitor, a part the size of a can of soda.', 'Yes. Turn it off so the motor does not burn out.', '$170 to $290']] };
  const draw = (m) => { signs.innerHTML = S[m].map((s, i) => `<details${i ? '' : ' open'}><summary>${s[0]}</summary><dl><div><dt>Usually</dt><dd>${s[1]}</dd></div><div><dt>Can it wait?</dt><dd>${s[2]}</dd></div><div><dt>The fix tends to cost</dt><dd>${s[3]}</dd></div></dl></details>`).join(''); $$('.modes button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.m === m)); };
  $$('.modes button').forEach((b) => b.addEventListener('click', () => draw(b.dataset.m))); draw('heat');
}
const calc = $('.calc');
if (calc) {
  const a = $('#age'), f = $('#fix'), usd = (n) => '$' + n.toLocaleString('en-US');
  const go = () => { const A = +a.value, F = +f.value, s = A * F, o = $$('output', calc); o[0].textContent = A + (A === 1 ? ' year' : ' years'); o[1].textContent = usd(F); $('.sum').textContent = `${A} × ${usd(F)} = ${usd(s)}`; $('.bar i').style.transform = `scaleX(${clamp(s / 10000, .01, 1)})`; $('.ans').style.setProperty('--c1', s > 5000 ? '#e8603a' : '#3f93f0');
    const [h, t] = s <= 3500 ? ['Repair it', 'The part is worth it. A yearly tune-up keeps it that way.'] : s <= 6500 ? ['Close call', 'Ask what else is worn. If this is the second repair in two years, we would lean to a new one.'] : ['Price a new one', 'You would be putting good money into an old machine. Get the price of a new one before you say yes to the repair.']; $('.ans h2').textContent = h; $('.so').textContent = t; carry(`System is ${A} years old, repair quoted at ${usd(F)}`); };
  a.addEventListener('input', go); f.addEventListener('input', go); go();
}
