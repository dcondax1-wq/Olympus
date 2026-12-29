const $ = s => document.querySelector(s), calm = matchMedia('(prefers-reduced-motion: reduce)').matches
const w = $('.pic input'); w.addEventListener('input', () => w.parentElement.style.setProperty('--x', w.value + '%'))
new IntersectionObserver(e => document.body.classList.toggle('past', !e[0].isIntersecting), { rootMargin: '-100px 0px 0px' }).observe($('.flood'))
// about 3,000 gallons a year at a drip a second (EPA WaterSense); a bath is about 36
const d = $('#d'), big = $('.big b'), tubs = $('.tubs')
const calc = () => { const g = Math.round(d.value / 60 * 3000 / 10) * 10, b = Math.round(g / 36); big.textContent = g.toLocaleString('en-US'); tubs.textContent = `${+d.value === 60 ? 'One drip a second.' : d.value + ' drips a minute.'} That's ${b} baths nobody took. The repair is $140.`; d.setAttribute('aria-valuetext', d.value + ' drips a minute') }
d.addEventListener('input', calc); calc()
// the drip itself
const c = $('.tap canvas'), x = c.getContext('2d'); let on = false, drops = [], rings = [], next = 0, W, H, R
const fit = () => { R = Math.min(devicePixelRatio || 1, 2); W = c.clientWidth; H = c.clientHeight; c.width = W * R; c.height = H * R; x.setTransform(R, 0, 0, R, 0, 0) }
function spout() {
  const X = W * .5, y = H * .26, r = Math.min(W * .085, 40), g = x.createLinearGradient(X - r, 0, X + r, 0); [[0, '#4b1f10'], [.18, '#c97048'], [.32, '#ffe0c8'], [.46, '#cf7b52'], [.8, '#6a2a14'], [1, '#b7603a']].forEach(s => g.addColorStop(...s)); x.fillStyle = g
  x.fillRect(X - r, -2, 2 * r, y); x.beginPath(); x.roundRect(X - r * 1.22, y - r * .7, r * 2.44, r * .9, 6); x.fill(); x.fillStyle = '#3a160a'; x.beginPath(); x.ellipse(X, y + r * .2, r * 1.05, r * .16, 0, 0, 7); x.fill(); return [X, y + r * .28, r]
}
const drop = (X, y, r, s) => { const g = x.createRadialGradient(X - r * .3, y - r * .2, r * .1, X, y, r * 1.2); g.addColorStop(0, '#f2fffe'); g.addColorStop(.45, '#4fb4b6'); g.addColorStop(1, '#0b5a63'); x.fillStyle = g; x.beginPath(); x.moveTo(X, y - r * s); x.bezierCurveTo(X + r * .35, y - r * .9, X + r, y - r * .3, X + r, y + r * .15); x.arc(X, y + r * .15, r, 0, Math.PI); x.bezierCurveTo(X - r, y - r * .3, X - r * .35, y - r * .9, X, y - r * s); x.fill() }
let t0 = 0; function frame(t) {
  const dt = Math.min(.04, (t - t0) / 1000); t0 = t; x.clearRect(0, 0, W, H); const F = H * .84, per = 60 / d.value; next += dt / per
  x.fillStyle = 'rgba(11,74,82,.16)'; x.beginPath(); x.ellipse(W / 2, F, W * .34, H * .055, 0, 0, 7); x.fill()
  rings = rings.filter(q => (q.a += dt) < 1.5); for (const q of rings) { x.strokeStyle = `rgba(255,255,255,${.9 * (1 - q.a / 1.5)})`; x.lineWidth = 3 * (1 - q.a / 1.5) + .5; x.beginPath(); x.ellipse(W / 2, F, W * .3 * q.a / 1.5 + 4, (W * .3 * q.a / 1.5 + 4) * .17, 0, 0, 7); x.stroke() }
  const [X, y, r] = spout(), k = Math.min(1, next); drop(X, y + r * .42 * k * k, r * .42 * k + 1, 1.2 + k * .5)
  if (next >= 1) { next = 0; drops.push({ y: y + r * .5, v: 0 }) }
  drops = drops.filter(o => { o.v += 1500 * dt; o.y += o.v * dt; if (o.y > F) { rings.push({ a: 0 }); return false } drop(X, o.y, r * .4, 1.6 + o.v / 900); return true })
  if (on && !calm) requestAnimationFrame(frame)
}
fit(); addEventListener('resize', fit); next = .8; new IntersectionObserver(e => { const was = on; on = e[0].isIntersecting; if (on && !was) requestAnimationFrame(frame) }).observe(c)
// the river
const up = innerWidth < 700, path = up ? 'M120 -20C40 90 300 120 270 230S60 330 110 450 310 560 250 690' : 'M-20 120C120 60 210 250 360 230S560 90 700 150 860,360 1010,330 1130 220 1230 260', towns = up ? [['Upper Falls', 107, 42, 1], ['Tannery Bend', 258, 160, -1], ['Millbrook', 226, 298, -1], ['Ferry Landing', 104, 400, 1], ['Low Bridge', 180, 520, 1], ['Harbor Point', 262, 640, -1]] : [['Upper Falls', 95, 128, -34], ['Tannery Bend', 300, 226, 62], ['Millbrook', 512, 178, -40], ['Ferry Landing', 706, 153, -36], ['Low Bridge', 880, 292, 62], ['Harbor Point', 1070, 312, -52]]
if (up) $('.river svg').setAttribute('viewBox', '0 0 390 670')
$('.river svg').innerHTML = `<path d="${path}" fill="none" stroke="#7fd0cb" stroke-width="74" stroke-linecap="round"/><path d="${path}" fill="none" stroke="#a9e2de" stroke-width="30" stroke-linecap="round"/>` + towns.map(([n, a, b, o], i) => `<circle cx="${a}" cy="${b}" r="${i === 2 ? 20 : 11}" fill="${i === 2 ? '#c4200f' : '#fff'}" stroke="${i === 2 ? '#fff' : '#0b4a52'}" stroke-width="5"/><text x="${up ? a + o * 48 : a}" y="${up ? b + 7 : b + o}" text-anchor="${up ? (o > 0 ? 'start' : 'end') : 'middle'}">${n}${i === 2 && !up ? ', the shop' : ''}</text>`).join('')
const f = $('.book form'), say = { 'On the floor': 'Close the main valve first, then call. We leave right away.', 'In the ceiling': 'Put a bucket under it and stay out from below the wet spot. Then call.', 'Not coming out': 'Ask a neighbor first: if theirs is off too, it is the city. If not, it is us.', 'Not going down': 'Please skip the drain cleaner, it eats old pipe. We come with a cable.', 'Cold when it should be hot': 'Have a look at the sticker on the heater and read us the numbers. We tell you how old it is.', 'Nowhere yet': 'The best time to call. We find your shutoff and check it for $85.' }
f.firstElementChild.insertAdjacentHTML('beforeend', Object.keys(say).map((k, i) => `<label><input type="radio" name="w" value="${k}"${i ? '' : ' checked'}><span>${k}</span></label>`).join(''))
const tell = () => { f.querySelector('.out').textContent = say[f.w.value] }; f.addEventListener('change', tell); f.addEventListener('submit', e => e.preventDefault()); tell()
