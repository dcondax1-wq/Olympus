/* Lantern & Thyme demo: carry the lantern across the table. Each dish is five of our own renders (agency/demos_art/restaurant.py) with the lantern in
   five places on an arc; the finger's place picks the two nearest and blends them, so light, shadow and shine all move. Loaded by lazy3d.js. */
const src = (d, i) => window.demoPic(`${d}_${i}.webp`);
const N = 5, STEAM = { pizza: 1, pasta: 1, tiramisu: 0 };
let dish = (window.DEMO_PICKS || {}).dish || 'pizza', set = [], old = null, fade = 1, pos = 1, want = 1, held = false, moved = false, born = 0;
function load(d) { const a = new Array(N).fill(null); a.d = d; [1, 2, 3, 0, 4].forEach(i => src(d, i).then(p => { a[i] = p; if (art) art.kick(); }, () => {})); return a; }

const puff = document.createElement('canvas'); puff.width = puff.height = 128;
{ const c = puff.getContext('2d'), g = c.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,236,214,.55)'); g.addColorStop(.5, 'rgba(255,232,208,.16)'); g.addColorStop(1, 'rgba(255,230,205,0)'); c.fillStyle = g; c.fillRect(0, 0, 128, 128); }
const steam = Array.from({ length: 12 }, (_, i) => ({ t: i / 12, x: Math.random(), s: Math.random() }));

function near(a, i) { for (let k = 0; k < N; k++) { if (a[i - k]) return a[i - k]; if (a[i + k]) return a[i + k]; } return null; }
function table(c, w, h, a, alpha) {
  const lo = Math.max(0, Math.min(N - 1, Math.floor(pos))), hi = Math.min(N - 1, lo + 1), f = pos - lo, A = near(a, lo), B = near(a, hi); if (!A) return;
  c.globalAlpha = alpha; c.drawImage(A, 0, 0, w, h);
  if (B && B !== A && f > .004) { c.globalAlpha = alpha * f * f * (3 - 2 * f); c.drawImage(B, 0, 0, w, h); }
  c.globalAlpha = 1;
}
let art = null;
art = window.demoArt({
  ready: src(dish, 1).then(() => { set = load(dish); set[1] = null; return src(dish, 1).then(p => { set[1] = p; }); }),
  drag(x, y, phase) { held = phase !== 'up'; moved = true; if (held) want = Math.max(0, Math.min(N - 1, (x - .10) / .80 * (N - 1))); else want = Math.round(want * 2) / 2 === want ? want : Math.round(want); },
  draw(c, w, h, t, dt, api) {
    if (!born) born = t;
    if (!moved && api.auto && set[2] && set[3] && t - born > .5) want = t - born < 2.4 ? 3 : 1;       // once: it swings over and back
    pos += (want - pos) * (api.reduce ? 1 : 1 - Math.exp(-dt * (held ? 16 : 4.2)));
    table(c, w, h, set, 1);
    if (old && fade < 1) { fade = api.reduce ? 1 : Math.min(1, fade + dt / .45); table(c, w, h, old, 1 - fade); } else old = null;
    if (!api.reduce) {
      c.globalCompositeOperation = 'lighter';
      if (STEAM[dish]) for (const s of steam) { s.t += dt * .13; if (s.t > 1) { s.t -= 1; s.x = Math.random(); }
        const k = s.t, lit = .5 + .5 * Math.cos((s.x - pos / (N - 1)) * 1.6), r = w * (.10 + .22 * k);
        c.globalAlpha = .26 * Math.sin(k * Math.PI) * lit; c.drawImage(puff, w * (.34 + .32 * s.x + .05 * Math.sin(t * .8 + s.s * 6 + k * 5)) - r / 2, h * (.60 - .42 * k) - r * .8, r, r * 1.6); }
      c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
      const n = Math.sin(t * 9.1) * Math.sin(t * 5.3 + 1) * .5 + Math.sin(t * 2.3) * .5;               // the candle breathes a little
      c.fillStyle = `rgba(4,6,5,${(.045 + .035 * n).toFixed(3)})`; c.fillRect(0, 0, w, h);
      return true;
    }
    return Math.abs(want - pos) > .003 || fade < 1;
  },
});
window.addEventListener('demo:pick', e => { if (!e.detail || e.detail.group !== 'dish' || e.detail.value === dish) return; const d = e.detail.value;
  src(d, Math.round(pos) === 3 ? 3 : 1).then(() => { if ((window.DEMO_PICKS || {}).dish !== d) return; old = set; fade = 0; dish = d; set = load(d); if (art) art.kick(); }, () => {}); });
