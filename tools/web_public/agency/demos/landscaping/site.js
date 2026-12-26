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

/* one garden, twelve months */
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const plot = $('.plot');
if (plot) {
  const YEAR = [
    ['Shape is all you have. Make it good.', 'Bare branches, round evergreens and a clean path carry the garden now.', ['Knock heavy snow off the hedges', 'Prune the apple and the plum', 'Order plants while there is choice']],
    ['The quiet month for big cuts', 'Nothing has leaves, so you can see every branch that crosses.', ['Shape trees while they sleep', 'Cut last year\'s grasses to the ground', 'Check the fence after the wind']],
    ['Everything starts under the soil', 'Green tips first, then daffodils. Keep off the wet lawn.', ['Feed the beds with compost', 'Rake out moss and thatch', 'Plant anything with bare roots']],
    ['Blossom, for about ten days', 'The cherry does all the work. We put it where you see it from the kitchen.', ['First mow, blades set high', 'Cut clean edges on every bed', 'Two inches of mulch before the weeds']],
    ['The month it all fills in', 'Bare soil disappears. If it hasn\'t, that\'s where we plant.', ['Plant after the last frost', 'Stake tall flowers before they fall', 'Mow once a week from now']],
    ['The easy month', 'Everything flowers at once. Sit on the bench.', ['Cut back what has finished', 'Water new plants deep, twice a week', 'Trim the hedges, after the birds leave']],
    ['Shade earns its keep', 'Under the tree it can be ten degrees cooler than on the patio.', ['Water early, before 8 am', 'Let the lawn grow longer', 'Take off dead flowers for a second round']],
    ['Tired, unless you planned for it', 'Most gardens sag here. Grasses and coneflowers are why ours don\'t.', ['Check watering, not guess it', 'Order bulbs for spring', 'Leave the seed heads for birds']],
    ['The best month to plant', 'Warm soil, cool air, more rain. Roots get a head start on next year.', ['Move and divide big clumps', 'Seed the thin parts of the lawn', 'Plant trees and shrubs']],
    ['Color, one last time', 'We choose trees for this month as much as for spring.', ['Leaves off the lawn, onto the beds', 'Bulbs in the ground', 'Last feed for the lawn']],
    ['Put it to bed', 'The grasses go copper and hold their shape until the snow.', ['Drain hoses and outdoor faucets', 'Wrap young trunks', 'Sharpen everything']],
    ['Lights, berries, frost', 'Five warm lights do more than fifty bright ones.', ['Light the tree from below', 'Cut holly for the door', 'Walk round and plan the spring']]];
  // where each picture is at its fullest
  const KEYS = [['winter', .4], ['spring', 3.6], ['summer', 6.4], ['autumn', 9.8], ['winter', 12.4]], SKY = { light: { winter: [221, 230, 240], spring: [245, 222, 230], summer: [214, 233, 206], autumn: [247, 219, 200] }, dark: { winter: [22, 32, 46], spring: [20, 44, 34], summer: [16, 40, 26], autumn: [52, 28, 18] } };
  const im = {}; for (const k of ['spring', 'summer', 'autumn', 'winter']) { const i = im[k] = new Image(); i.alt = ''; i.dataset.k = k; plot.prepend(i); }
  im.spring.fetchPriority = 'high'; im.spring.src = 'spring.webp'; const more = () => { for (const k in im) if (!im[k].src) im[k].src = k + '.webp'; }; document.readyState === 'complete' ? more() : addEventListener('load', more);
  const range = $('#m'), letters = $('.letters'), cv = $('canvas', plot), c = cv.getContext('2d');
  MONTHS.forEach((m) => letters.append(Object.assign(document.createElement('span'), { textContent: m[0] })));
  let shown = -1, now = 3.5, to = 3.5, id = 0, mood = { a: 'spring', b: 'spring', t: 0 };
  const paint = () => {
    const m = now < .4 ? now + 12 : now; let i = 0; while (i < 3 && m >= KEYS[i + 1][1]) i++;
    const [a, x] = KEYS[i], [b, y] = KEYS[i + 1], raw = clamp((m - x) / (y - x), 0, 1), t = clamp((raw - .22) / .56, 0, 1), s = t * t * (3 - 2 * t); mood = { a, b, t: s };
    for (const k in im) { im[k].style.opacity = k === a ? clamp((1 - s) / .3, 0, 1) : k === b ? s : 0; im[k].style.zIndex = k === b ? 2 : 1; }
    const S = SKY[root.dataset.theme]; root.style.setProperty('--sky', `rgb(${S[a].map((v, j) => Math.round(lerp(v, S[b][j], s)))})`);
    const mi = Math.min(11, Math.floor(now)); if (mi !== shown) { shown = mi; $('.mon').textContent = MONTHS[mi]; range.setAttribute('aria-valuetext', MONTHS[mi]); $$('span', letters).forEach((e, j) => e.classList.toggle('on', j === mi)); const [h, see, jobs] = YEAR[mi]; $('.monthly h2').textContent = h; $('.see').textContent = see; $('.monthly .jobs').innerHTML = jobs.map((j) => `<li>${j}</li>`).join(''); }
  };
  const run = () => { id = 0; const g = to - now; now = calm.matches || Math.abs(g) < .01 ? to : now + g * .2; paint(); if (now !== to) id = requestAnimationFrame(run); };
  range.addEventListener('input', () => { to = +range.value; if (!id) id = requestAnimationFrame(run); });
  letters.addEventListener('click', (e) => { const i = [...letters.children].indexOf(e.target); if (i >= 0) { range.value = to = i + .5; if (!id) id = requestAnimationFrame(run); } });
  addEventListener('themechange', paint); range.value = now = to = 3.5; paint();
  // petals, leaves or snow: only what that month really drops
  let W, H; const size = () => { const R = Math.min(2, devicePixelRatio || 1); W = plot.clientWidth; H = plot.clientHeight; cv.width = W * R; cv.height = H * R; c.setTransform(R, 0, 0, R, 0, 0); }; size(); new ResizeObserver(size).observe(plot);
  const KIND = { spring: ['#ee9fba', '#f6c6d6'], autumn: ['#cf4a20', '#e2702f'], winter: ['#ffffff', '#f2f7ff'] }, P = [], trees = [[.24, .22, .17], [.60, .14, .13]]; let debt = 0;
  if (!calm.matches) loop(plot, (dt) => {
    const near = mood.t > .5 ? mood.b : mood.a, power = Math.abs(mood.t - .5) * 2, k = KIND[near];
    if (k) { debt += dt * (near === 'winter' ? 26 : 5) * power; while (debt > 1) { debt--; const s = near === 'winter', q = trees[Math.random() < .6 ? 0 : 1]; P.push({ n: near, s, x: s ? (.05 + Math.random() * .9) * W : (q[0] + (Math.random() - .5) * 2 * q[2]) * W, y: s ? 0 : (q[1] + Math.random() * .16) * H, g: s ? 0 : 0, r: s ? 1.2 + Math.random() * 2 : W * .0056 * (.8 + Math.random() * .5), w: Math.random() * 7, v: s ? H * (.12 + Math.random() * .08) : H * (.07 + Math.random() * .04), c: k[Math.random() * 2 | 0], a: 0, end: s ? 0 : 0 }); } }
    c.clearRect(0, 0, W, H);
    for (let i = P.length; i--;) { const p = P[i]; p.a += dt; p.y += p.v * dt; p.x += Math.sin(p.a * 1.7 + p.w) * W * .022 * dt + W * .008 * dt; if (!p.f) p.f = p.s ? H * (.62 + Math.random() * .3) - Math.abs(p.x / W - .42) * H * .5 : p.y + H * (.34 + Math.random() * .16); if (p.n !== near) p.a = Math.min(p.a, .3) - dt * 2; if (p.y > p.f || p.a < 0) { P.splice(i, 1); continue; } c.globalAlpha = Math.min(1, p.a * 3, (p.f - p.y) / (H * .04)); c.fillStyle = p.c; c.beginPath(); if (p.s) c.arc(p.x, p.y, p.r, 0, 7); else c.ellipse(p.x, p.y, p.r, p.r * (.25 + .75 * Math.abs(Math.sin(p.a * 2.6 + p.w))) * .7, p.a * 1.4 + p.w, 0, 7); c.fill(); }
    c.globalAlpha = 1;
  });
}
const plants = $('.plants');
if (plants) {
  const P = [['Witch hazel', [10, 0, 1], '#d0572e', 'Spidery flowers in the cold'], ['Hellebore', [1, 2, 3], '#8d4a78', 'Flowers through snow, likes shade'], ['Daffodil', [2, 3], '#f08a6a', 'Plant once, comes back for years'], ['Cherry tree', [3], '#e58fb0', 'Ten days, worth it'], ['Peony', [4, 5], '#d8487e', 'Huge, for three weeks'], ['Catmint', [4, 5, 6, 7, 8], '#7d79cf', 'Months of blue, bees love it'], ['Hydrangea', [5, 6, 7, 8], '#5f8fd8', 'For the shady side'], ['Coneflower', [6, 7, 8], '#c65a93', 'Needs almost nothing'], ['Feather grass', [6, 7, 8, 9, 10, 11], '#b58a72', 'Moves in the wind, stands all winter'], ['Aster', [8, 9], '#8a63c9', 'Starts when others stop'], ['Red maple', [9, 10], '#c8341f', 'The big finish'], ['Winterberry', [10, 11, 0], '#d3222f', 'Red berries on bare twigs'], ['Red dogwood', [11, 0, 1, 2], '#a8262d', 'Stems glow against snow'], ['Boxwood ball', [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], '#4d8a5a', 'Green in every month']];
  const on = new Set([3, 6]), bars = $('.months'), short = (L) => { const a = [...L].sort((x, y) => x - y); if (L.length === 12) return 'All year'; return `${MONTHS[L[0]].slice(0, 3)}${L.length > 1 ? ' to ' + MONTHS[L[L.length - 1]].slice(0, 3) : ''}`; };
  bars.innerHTML = MONTHS.map((m) => `<li><i></i>${m[0]}</li>`).join('');
  const draw = () => { const n = Array(12).fill(0); $$('i', bars).forEach((el, m) => { const L = [...on].filter((k) => P[k][1].includes(m)); n[m] = L.length; const have = [...el.children].map((x) => +x.dataset.k); [...el.children].forEach((x) => { if (!L.includes(+x.dataset.k)) x.remove(); }); L.forEach((k) => { if (!have.includes(k)) { const b = document.createElement('b'); b.dataset.k = k; b.style.background = P[k][2]; el.append(b); } }); }); const full = n.filter(Boolean).length, gap = n.map((v, i) => v ? '' : MONTHS[i]).filter(Boolean); $('.score').textContent = full === 12 ? 'Something to look at in all 12 months.' : `${full} of 12 months. Bare: ${gap.length > 3 ? gap.slice(0, 3).map((g) => g.slice(0, 3)).join(', ') + ' and more' : gap.map((g) => g.slice(0, 3)).join(', ')}.`; if (on.size) carry('Plants I have or want: ' + [...on].map((k) => P[k][0].toLowerCase()).join(', ')); };
  P.forEach(([n, L, col, why], k) => { const b = document.createElement('button'); b.type = 'button'; b.style.setProperty('--c', col); b.setAttribute('aria-pressed', on.has(k)); b.innerHTML = `<i class="dot" aria-hidden="true"></i><b>${n}</b><span>${short(L)}. ${why}.</span>`; b.addEventListener('click', () => { on.has(k) ? on.delete(k) : on.add(k); b.setAttribute('aria-pressed', on.has(k)); draw(); }); plants.append(b); }); draw();
}
const sq = $('#sq');
if (sq) {
  const T = [['Mow', 38, .0105, 'Mow, edge and blow, every week from April to October.'], ['Keep', 72, .0215, 'Everything in Mow, plus beds weeded, hedges trimmed and leaves gone.'], ['Love', 120, .0365, 'Everything in Keep, plus new plants each season and four check-ups with the designer.']];
  const go = () => { const v = +sq.value; $('.size output').textContent = v.toLocaleString('en-US') + ' sq ft'; $('.like').textContent = v < 2500 ? 'Smaller than a tennis court.' : v < 5500 ? 'About one to two tennis courts.' : v < 9000 ? 'About two to three tennis courts.' : 'Three tennis courts or more.'; $('.tiers').innerHTML = T.map(([n, b, k, d]) => `<div><h2>${n}</h2><strong>$${Math.round((b + v * k) / 5) * 5} <small>a month</small></strong><p>${d}</p></div>`).join(''); carry(`Garden is about ${v.toLocaleString('en-US')} sq ft`); };
  sq.addEventListener('input', go); go();
}
