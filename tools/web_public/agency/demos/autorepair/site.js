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

/* the brake that comes apart, the pad gauge, the job finder and five noises made on the phone */
const stage = $('.stage');
if (stage) {
  const AXIS = [0.1055, 0.0453];                      // one unit along the axle, as a share of the picture
  const P = {                                         // box in the picture, and how far along the axle it slides
    hub: [[0.277, 0.262, 0.361, 0.44], -3.1], pad1: [[0.282, 0.315, 0.145, 0.215], -1.7], rotor: [[0.302, 0.27, 0.398, 0.461], -.4], pad2: [[0.343, 0.345, 0.147, 0.215], 1.7], caliper: [[0.24, 0.277, 0.291, 0.323], 3], wheel: [[0.072, 0.048, 0.853, 0.903], 11],
  };
  const INFO = {
    wheel: ['Wheel and tire', 'Comes off first, so we look at the tire while it is in our hands: tread, sidewall, how evenly it wears.', '$0 to check', '10 minutes', 'Worn on one edge only? That is alignment, not the tire.'],
    caliper: ['Caliper', 'The clamp. When you press the pedal, fluid pushes its pistons and it squeezes the pads.', '$145 each', '1.2 hours', 'The car pulls to one side, or one wheel is much hotter than the others.'],
    pads: ['Brake pads', 'The part that is meant to wear away. Everything else in here lasts longer if these are changed in time.', '$78 a set', '1 hour', 'A thin squeal that stops when you brake. That is a metal tab, put there to warn you.'],
    rotor: ['Rotor', 'The steel plate the pads grab. Air runs through the slots in the middle to keep it cool.', '$82 each', '0.6 hours', 'The pedal shakes under your foot when you slow down from speed.'],
    hub: ['Hub and bearing', 'Holds the wheel on and lets it spin. The shield behind it keeps out road grit.', '$160 each', '1.5 hours', 'A hum that gets louder with speed and changes when you turn.'],
  };
  const rig = document.createElement('div'); rig.className = 'rig'; stage.append(rig);
  const im = {};
  for (const [k, [b]] of Object.entries(P)) { const i = im[k] = new Image(); i.src = k + '.webp'; i.alt = ''; Object.assign(i.style, { left: b[0] * 100 + '%', top: b[1] * 100 + '%', width: b[2] * 100 + '%', height: b[3] * 100 + '%' }); rig.append(i); }
  const range = $('#open'), ease = (t) => t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2;
  let now = 0, to = 0, raf = 0;
  const wide = matchMedia('(min-width: 960px)');
  const draw = () => {
    const S = rig.offsetWidth, k = wide.matches ? .98 : .74;
    for (const [n, [, d]] of Object.entries(P)) {
      const w = n === 'wheel', t = w ? ease(clamp(now / .55, 0, 1)) : ease(clamp((now - .22) / .78, 0, 1));
      const m = d * t * k * S; im[n].style.transform = `translate3d(${(m * AXIS[0]).toFixed(1)}px, ${(m * AXIS[1]).toFixed(1)}px, 0)`;
    }
  };
  const run = () => { raf = 0; const g = to - now; now = Math.abs(g) < .002 || calm.matches ? to : now + g * .16; draw(); if (now !== to) raf = requestAnimationFrame(run); };
  const go = (v) => { to = v; if (!raf) raf = requestAnimationFrame(run); };
  range.addEventListener('input', () => { cancelAnimationFrame(auto); go(range.value / 100); });
  addEventListener('resize', draw);
  let auto = 0;                                       // it opens by itself once, then it is yours
  const film = () => { const t0 = performance.now(); const f = (t) => { const q = clamp((t - t0) / 1900, 0, 1); range.value = ease(q) * 100; now = to = ease(q); draw(); if (q < 1) auto = requestAnimationFrame(f); }; auto = requestAnimationFrame(f); };
  Promise.all(Object.values(im).map((i) => i.decode().catch(() => 0))).then(() => { draw(); if (calm.matches || keep.get('bay4')) { range.value = 100; now = to = 1; draw(); } else { keep.set('bay4', 1); setTimeout(film, 700); } });
  range.addEventListener('pointerdown', () => { cancelAnimationFrame(auto); });
  const tabs = $('.tabs'), part = $('.part');
  const pick = (k, light) => {
    const [n, what, price, time, sign] = INFO[k];
    $$('button', tabs).forEach((b) => b.setAttribute('aria-pressed', b.dataset.k === k));
    $('h2', part).textContent = n; $('.what', part).textContent = what;
    $('dl', part).innerHTML = `<div><dt>Part</dt><dd>${price}</dd></div><div><dt>Labor</dt><dd>${time}</dd></div><div><dt>How you notice</dt><dd>${sign}</dd></div>`;
    for (const x in im) im[x].classList.toggle('dim', !!light && !(k === 'pads' ? x.startsWith('pad') : x === k));
    if (light) { const v = k === 'wheel' ? 0 : 100; if (Math.abs(range.value - v) > 5) { cancelAnimationFrame(auto); range.value = v; go(v / 100); } }
  };
  for (const k in INFO) { const b = document.createElement('button'); b.type = 'button'; b.dataset.k = k; b.textContent = INFO[k][0]; b.addEventListener('click', () => pick(k, b.getAttribute('aria-pressed') !== 'true' || !$('.stage .dim'))); tabs.append(b); }
  pick('pads');

  const mm = $('#mm'), v = $('.verdict');
  const gauge = () => {
    const n = +mm.value, px = n * 200 / 12; $('.mm output').textContent = n % 1 ? n.toFixed(1) : n;
    $('.fr').style.transform = `scaleX(${n / 12})`; $('.padg').setAttribute('transform', `translate(${256 - px} 0)`);
    $('.dim path').setAttribute('d', `M${300 - px} 262v12M300 262v12M${300 - px} 268h${px}`); const t = $('.dim text'); t.setAttribute('x', clamp(300 - px / 2, 40, 380)); t.textContent = n + ' mm';
    const [a, b] = n >= 8 ? ['Plenty left.', 'Nothing to do. We check again at your next oil change.'] : n >= 5 ? ['Fine for now.', 'Usually months of driving. We write it down and compare next time.'] : n >= 3 ? ['Start planning.', 'Book it in the next couple of months, before it gets loud.'] : n > 2 ? ['Change them this month.', 'Below 3 mm they fade faster and get hot.'] : ['Stop putting it off.', 'Under 2 mm you are close to metal on metal, which ruins the rotor and adds $164.'];
    v.textContent = a; v.append(Object.assign(document.createElement('span'), { textContent: b })); v.classList.toggle('stop', n <= 2);
  };
  mm.addEventListener('input', gauge); gauge();
}
const body = $('.jobs tbody');
if (body) {
  const J = [['Oil and filter', '30 min', '$69', 'service'], ['Yearly service', '2 hr', '$210', 'check inspection'], ['Front brake pads', '1 hr', '$208', 'brakes'], ['Front pads and rotors', '1.6 hr', '$456', 'brakes discs'], ['Brake fluid change', '45 min', '$98', 'brakes'], ['Battery, fitted', '20 min', '$185', 'start dead'], ['Two tires, fitted', '45 min', '$240', 'tyres wheels'], ['Alignment', '1 hr', '$110', 'steering pulls wheels'], ['Find a warning light', '45 min', '$95', 'check engine code'], ['Alternator', '2.2 hr', '$530', 'charging battery'], ['Air conditioning refill', '1 hr', '$160', 'ac cold'], ['Timing belt and pump', '5 hr', '$890', 'engine water'], ['Look before you buy', '1 hr', '$120', 'used car inspection']];
  const q = $('#q'), draw = () => { const w = q.value.trim().toLowerCase(), L = J.filter((j) => (j[0] + ' ' + j[3]).toLowerCase().includes(w)); body.innerHTML = L.map((j) => `<tr><td>${j[0]}</td><td>${j[1]}</td><td>${j[2]}</td></tr>`).join(''); $('.jobs').hidden = !L.length; $('.zip').hidden = !!L.length; };
  q.addEventListener('input', draw); draw();
}
const list = $('.noises');
if (list) {
  const N = [['High squeal', 'squeal', 'Thin, steady, often stops when you press the pedal.', 'Keep driving, book it this week', 'ok', 'Brake pads are near the end. A small metal tab is doing this on purpose.'], ['Grinding', 'grind', 'Rough, like a shovel on concrete, when you brake.', 'Stop driving it', 'no', 'The pad is gone and metal is on metal. We can send a tow truck.'], ['Clicking in turns', 'click', 'Tick, tick, tick, faster as you go faster, only when turning.', 'Short trips only, book it now', 'ok', 'Most often a worn joint on the drive shaft.'], ['A hum that grows', 'hum', 'Low, louder with speed, changes when you steer.', 'Book it this week', 'ok', 'A wheel bearing, or a tire worn in patches. We tell them apart in ten minutes.'], ['Clunk over bumps', 'clunk', 'One dull knock each time you hit a bump.', 'Drive gently, book it soon', 'ok', 'Usually a worn link or bushing in the suspension. Cheap if caught early.']];
  let ac, stop = null, an;
  const make = {
    noise() { const b = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; const s = ac.createBufferSource(); s.buffer = b; s.loop = true; return s; },
    filt(type, f, q = 1) { const x = ac.createBiquadFilter(); x.type = type; x.frequency.value = f; x.Q.value = q; return x; },
    gain(v) { const g = ac.createGain(); g.gain.value = v; return g; },
    lfo(f, depth, target) { const o = ac.createOscillator(), g = make.gain(depth); o.frequency.value = f; o.connect(g).connect(target); o.start(); return o; },
  };
  const play = {
    squeal(out) { const o = ac.createOscillator(), o2 = ac.createOscillator(), g = make.gain(.09); o.type = 'triangle'; o.frequency.value = 2950; o2.frequency.value = 4420; o.connect(g); o2.connect(make.gain(.35)).connect(g); g.connect(out); o.start(); o2.start(); return [o, o2, make.lfo(6.5, 40, o.frequency), make.lfo(2.1, .035, g.gain)]; },
    grind(out) { const n = make.noise(), g = make.gain(.5); n.connect(make.filt('bandpass', 640, 1.4)).connect(g).connect(out); n.start(); return [n, make.lfo(11, .34, g.gain), make.lfo(2.6, .12, g.gain)]; },
    hum(out) { const o = ac.createOscillator(), n = make.noise(), g = make.gain(.26); o.type = 'sawtooth'; o.frequency.value = 74; o.connect(make.filt('lowpass', 260)).connect(g); n.connect(make.filt('lowpass', 190)).connect(make.gain(1.2)).connect(g); g.connect(out); o.start(); n.start(); return [o, n, make.lfo(3.4, .12, g.gain), make.lfo(.25, 14, o.frequency)]; },
    hits(out, f, q, gap, dec, vol) { const n = make.noise(), g = make.gain(0); n.connect(make.filt('bandpass', f, q)).connect(g).connect(out); n.start(); let t = ac.currentTime + .05, i = 0; for (; i < 60; i++) { g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0008, t + dec); t += gap(i); } return [n]; },
    click(out) { return play.hits(out, 2300, 3, (i) => .30 - Math.min(.17, i * .012), .045, 1.6); },
    clunk(out) { return play.hits(out, 95, 2.4, (i) => i % 3 === 0 ? .22 : .95, .20, 5); },
  };
  const halt = () => { if (!stop) return; const s = stop; stop = null; s(); };
  N.forEach(([name, key, how, drive, tone, why]) => {
    const li = document.createElement('li');
    li.innerHTML = `<button class="play" type="button" aria-pressed="false" aria-label="Play: ${name}"><svg class="p" viewBox="0 0 24 24"><path d="M6 3l15 9-15 9z"/></svg><svg class="s" viewBox="0 0 24 24"><path d="M5 5h14v14H5z"/></svg></button><h2>${name}</h2><canvas height="40"></canvas><p>${how}</p><p class="drive ${tone}">${drive}</p><p>${why}</p>`;
    const cv = $('canvas', li), b = $('.play', li);
    const wave = (data) => { const w = cv.width = cv.clientWidth * 2, h = cv.height = 80, c = cv.getContext('2d'); c.strokeStyle = getComputedStyle(li).color; c.lineWidth = 2.5; c.beginPath(); for (let x = 0; x <= w; x += 4) { const y = data ? h / 2 + (data[Math.floor(x / w * (data.length - 1))] - 128) / 128 * h * 1.1 : h / 2; x ? c.lineTo(x, clamp(y, 2, h - 2)) : c.moveTo(x, y); } c.stroke(); };
    list.append(li); wave(); addEventListener('themechange', () => wave());
    b.addEventListener('click', () => {
      const mine = b.getAttribute('aria-pressed') === 'true'; halt(); if (mine) return;
      ac = ac || new (window.AudioContext || window.webkitAudioContext)(); ac.resume();
      an = ac.createAnalyser(); an.fftSize = 1024; const out = make.gain(.0001); out.connect(an).connect(ac.destination); out.gain.exponentialRampToValueAtTime(.8, ac.currentTime + .06);
      const parts = play[key](out), data = new Uint8Array(an.fftSize); b.setAttribute('aria-pressed', 'true'); carry('It makes this noise: ' + name.toLowerCase());
      let id = 0; const tick = () => { an.getByteTimeDomainData(data); wave(data); id = requestAnimationFrame(tick); }; tick();
      const timer = setTimeout(halt, 5000);
      stop = () => { clearTimeout(timer); cancelAnimationFrame(id); out.gain.setTargetAtTime(0, ac.currentTime, .03); setTimeout(() => parts.forEach((x) => { try { x.stop(); } catch { /* */ } }), 200); b.setAttribute('aria-pressed', 'false'); wave(); };
    });
  });
}
