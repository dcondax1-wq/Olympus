/* Ironfold's hero: a barbell in a rack. The slider sets a weight, the right plates slide on, and the bar bends the way a loaded bar does. */
import { make, loop, trs, lathe, boxGeo, rgb } from '../gl.js?v=1';
const $ = id => document.getElementById(id), calm = window.site.calm;
/* lb: [colour, thickness m, radius m] */
const P = { 45: ['#1746c9', .058, .225], 25: ['#147a3d', .042, .225], 10: ['#e9ebe6', .03, .15], 5: ['#c8171f', .022, .115], 2.5: ['#2a2c30', .017, .09] };
const side = lb => { let r = (lb - 45) / 2, o = []; for (const p of [45, 25, 10, 5, 2.5]) while (r >= p - .01) { o.push(p); r -= p; } return o; };
const slider = $('w'), box = $('w2');

function sets(lb) {
  const r5 = v => Math.max(45, Math.round(v / 5) * 5), plan = [[45, 10], [r5(lb * .4), 5], [r5(lb * .6), 4], [r5(lb * .8), 2], [lb, 5]].filter((s, i, a) => i === a.length - 1 || (s[0] < lb && (i === 0 || s[0] > a[i - 1][0])));
  $('sets').replaceChildren(...plan.map(([w, n], i) => {
    const tr = document.createElement('tr'), a = document.createElement('td'), b = document.createElement('td'), c = document.createElement('td'), d = document.createElement('div'), s = side(w); d.className = 'pl';
    a.textContent = w + ' lb'; b.textContent = i === plan.length - 1 ? '3 sets of ' + n : n + ' reps';
    s.forEach(p => { const e = document.createElement('i'); e.style.cssText = `height:${P[p][2] * 190}px;background:${p === 2.5 ? '#75797f' : P[p][0]};${p === 10 ? 'box-shadow:0 0 0 1px #8c918e' : ''}`; d.append(e); });
    const t = document.createElement('span'); t.textContent = s.length ? s.join(', ') : 'empty bar'; t.style.marginLeft = s.length ? '10px' : 0; d.append(t); c.append(d); tr.append(a, b, c); return tr;
  }));
}
let plates = [], bounce = 0, vel = 0, load = 0, kick = () => {};
function set(lb, quiet) {
  lb = Math.min(495, Math.max(45, Math.round((+lb || 45) / 5) * 5)); slider.value = lb; if (window.site.fill) window.site.fill(slider);
  $('lb').textContent = lb; const s = side(lb); $('side').textContent = s.length ? 'Each side: ' + s.join(', ') : 'Just the bar'; slider.setAttribute('aria-valuetext', lb + ' pounds'); sets(lb);
  let same = 0; const live = plates.filter(p => !p.out); while (same < s.length && live[same] && live[same].w === s[same]) same++;
  live.slice(same).forEach(p => p.out = true);
  let x = .018; s.forEach((w, i) => { const t = P[w][1]; if (i < same) live[i].to = x; else plates.push({ w, to: x, x: quiet ? x : .62 + (i - same) * .2, v: 0, hit: quiet }); x += t + .003; });
  load = lb; kick();
}
slider.addEventListener('input', () => { box.value = slider.value; set(slider.value); });
box.addEventListener('change', () => { set(box.value); box.value = slider.value; });

const rig = $('rig'), cv = document.createElement('canvas'), g = make(cv);
if (g) {
  cv.setAttribute('aria-hidden', 'true'); rig.append(cv);
  /* the lettering on a plate face */
  const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d'); x.translate(512, 512);
  const letter = () => { x.clearRect(-512, -512, 1024, 1024); x.fillStyle = x.strokeStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '78px Dela, Arial Black';
    [['IRONFOLD', 0], ['STRENGTH', Math.PI]].forEach(([t, o]) => [...t].forEach((ch, i) => { x.save(); x.rotate(o + (i - (t.length - 1) / 2) * .235); x.fillText(ch, 0, -366); x.restore(); }));
    x.lineWidth = 7; x.beginPath(); x.arc(0, 0, 446, 0, 7); x.stroke(); g.face(c); kick(); };
  letter(); if (document.fonts) document.fonts.load('78px Dela').then(letter, () => {});
  const plate = {}; for (const w in P) { const [, t, r] = P[w], k = .16 / 1, h = t / 2;   // radius 1 profile, thickness real
    plate[w] = g.mesh(lathe([[-h, .11], [-h * .8, .115], [-h * .8, .27], [-h * .45, .3], [-h * .45, .56], [-h * .95, .6], [-h, .97], [-h * .7, 1], [h * .7, 1], [h, .97], [h * .95, .6], [h * .45, .56], [h * .45, .3], [h * .8, .27], [h * .8, .115], [h, .11]].map(p => [p[0], p[1] * 1]), 72)); }
  const rod = g.mesh(lathe([[-.5, 0], [-.5, 1], [.5, 1], [.5, 0]], 28)), slv = g.mesh(lathe([[0, 0], [0, 1.55], [.016, 1.55], [.016, 1], [.4, 1], [.405, .9], [.405, 0]], 40)), bx = g.mesh(boxGeo());
  const steel = rgb('#c9ced3'), black = rgb('#1c1d20'), red = rgb('#c8171f'), floor = rgb('#17181b');
  const droop = (X, k) => { const a = Math.abs(X), h = .5; return a > h ? -k * (a - h) * (a - h) * 1.5 : k * (h * h - a * a) * .32; };
  let first = true;
  const step = dt => {
    let go = false;
    for (const p of plates) {
      if (p.out) { p.v += 9 * dt; p.x += p.v * dt * (calm ? 99 : 1); if (p.x > .75) p.gone = true; go = true; }
      else if (Math.abs(p.x - p.to) > .0004) { if (calm) p.x = p.to; p.v -= 16 * dt; p.x += p.v * dt; if (p.x <= p.to) { p.x = p.to; if (!p.hit && !calm) vel -= Math.min(1.2, -p.v) * (p.w / 45) * .55; p.hit = true; p.v = 0; } go = true; }
    }
    plates = plates.filter(p => !p.gone);
    const goal = .05 + (load - 45) / 450 * .42, acc = (goal - bounce) * 260 - vel * 5.5; if (calm || first) { bounce = goal; vel = 0; } else { vel += acc * dt * .5; bounce += vel * dt; }
    if (Math.abs(goal - bounce) > .0006 || Math.abs(vel) > .004) go = true;
    const wide = cv.width > cv.height, items = [], Y = 1.24, seg = 26, L = 1.31;
    for (let i = 0; i < seg; i++) { const a = -L / 2 + L * i / seg, b = a + L / seg, ya = droop(a, bounce), yb = droop(b, bounce); items.push({ g: rod, m: trs([(a + b) / 2, Y + (ya + yb) / 2, 0], [L / seg * 1.05, .0142, .0142], 0, 0, Math.atan2(yb - ya, L / seg)), c: steel, r: .28 + (i % 13 < 10 ? .12 : 0), k: 1 }); }
    for (const s of [1, -1]) {
      const x0 = L / 2, y0 = droop(x0, bounce), sl = Math.atan2(droop(x0 + .01, bounce) - y0, .01), cs = Math.cos(sl), sn = Math.sin(sl), at = d => [s * (x0 + d * cs), Y + y0 + d * sn, 0];
      items.push({ g: slv, m: trs(at(0), [s, .025, .025], 0, 0, s * sl), c: steel, r: .2, k: 1 });
      for (const p of plates) { const [col, t, r] = P[p.w]; items.push({ g: plate[p.w], m: trs(at(p.x + t / 2), [1, r, r], 0, 0, s * sl), c: rgb(col), r: .46, t: p.w >= 25 ? 1 : 0 }); }
      const u = s * .5; items.push({ g: bx, m: trs([u, 1.15, -.075], [.075, 2.3, .075]), c: black, r: .42 }, { g: bx, m: trs([u, 1.15, -.72], [.075, 2.3, .075]), c: black, r: .42 }, { g: bx, m: trs([u, .06, -.4], [.075, .075, 1.1]), c: black, r: .42 },
        { g: bx, m: trs([u, 1.205, 0], [.06, .035, .11]), c: red, r: .4 }, { g: bx, m: trs([u, 1.245, .05], [.06, .07, .016]), c: red, r: .4 }, { g: bx, m: trs([u, 2.26, -.4], [.075, .075, .72]), c: black, r: .42 });
      for (let i = 0; i < 15; i++) items.push({ g: bx, m: trs([u + s * .0381, .5 + i * .115, -.075], [.002, .02, .02]), c: rgb('#8b9096'), r: .6 });
    }
    items.push({ g: bx, m: trs([0, 2.26, -.075], [1, .075, .075]), c: black, r: .42 }, { g: bx, m: trs([0, -.02, 0], [30, .04, 30]), c: rgb('#101113'), r: .85 }, { g: bx, m: trs([0, .012, 0], [2.6, .03, 2.2]), c: rgb('#1d1f22'), r: .9 });
    const F = getComputedStyle(rig).getPropertyValue('--floor').trim() || '#17181b', bg = rgb(F);
    g.draw(wide ? { items, eye: [2.5, 1.6, 1.5], at: [.5, 1.17, -.05], fov: 30, shift: Math.min(.42, .3 + (cv.width / cv.height - 1.4) * .2), lift: .08, focus: [.3, 1.1, 0], span: 2, sun: [.55, 1, .62], sunC: [4.4, 4.2, 4], sky: [.5, .55, .62], gnd: [.06, .06, .07], bg, fog: [1.6, 4.6], soft: 1.6 }
      : { items, eye: [2.35, 1.55, 1.2], at: [.62, 1.2, -.02], fov: 29, focus: [.3, 1.1, 0], span: 2, sun: [.55, 1, .62], sunC: [4.4, 4.2, 4], sky: [.5, .55, .62], gnd: [.06, .06, .07], bg, fog: [1.6, 4.6], soft: 1.6 });
    if (first) { first = false; rig.classList.add('on'); } return go;
  };
  cv.addEventListener('gl:lost', () => window.site.still(rig)); kick = loop(rig, cv, step); addEventListener('site:theme', () => setTimeout(kick, 30)); window.rigStep = step;
}
if (!g) window.site.still(rig);
set(225, true);
/* once per visit the bar loads itself, so a visitor sees what the slider does */
if (g && !calm && !/[?&]still/.test(location.search)) { plates = []; set(225); }
