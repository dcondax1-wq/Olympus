/* Glossworks demo: rub the hood. Two of our own renders of one car (agency/demos_art/detailer.py): dull and swirled underneath, corrected and
   coated on top; the finger paints a soft mask that lets the polished one through. Loaded by lazy3d.js after first paint. */
const D = document, pct = D.getElementById('pct'), note = D.querySelector('[data-note-for="finish"]');
const picks = () => window.DEMO_PICKS || {};
const pair = p => Promise.all([window.demoPic(p + '_before.webp'), window.demoPic(p + '_after.webp')]);
let dull, shine, last = null, sweep = null, done = false, W = 1, H = 1, dirty = true;
const mask = D.createElement('canvas'), mc = mask.getContext('2d', { willReadFrequently: true });
const top = D.createElement('canvas'), tc = top.getContext('2d');
mask.width = 192; mask.height = 240;                               // a small mask: soft edges, cheap to read
const cells = new Uint8Array(12 * 15); let hit = 0;

function reset(full) { mc.clearRect(0, 0, 192, 240); if (full) { mc.fillStyle = '#fff'; mc.fillRect(0, 0, 192, 240); } cells.fill(full ? 1 : 0); hit = full ? cells.length : 0; done = !!full; last = null; dirty = true; meter(); }
function meter() { const hood = 12 * 9, n = Math.min(1, Math.max(0, hit - (done ? 0 : 0)) / hood); pct.textContent = Math.round((done ? 1 : n) * 100) + '%'; }
function dab(x, y, r) {
  const X = x * 192, Y = y * 240, g = mc.createRadialGradient(X, Y, 0, X, Y, r); g.addColorStop(0, 'rgba(255,255,255,.75)'); g.addColorStop(.55, 'rgba(255,255,255,.45)'); g.addColorStop(1, 'rgba(255,255,255,0)');
  mc.fillStyle = g; mc.fillRect(X - r, Y - r, r * 2, r * 2); dirty = true;
  for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const a = Math.floor(x * 12 + i * .8), b = Math.floor(y * 15 + j * .8); if (a >= 0 && a < 12 && b >= 6 && b < 15 && !cells[b * 12 + a]) { cells[b * 12 + a] = 1; hit++; } }
}
function stroke(x, y, r = 31) { if (!last) last = [x, y]; const d = Math.hypot((x - last[0]) * 192, (y - last[1]) * 240), n = Math.max(1, Math.ceil(d / 6)); for (let i = 1; i <= n; i++) dab(last[0] + (x - last[0]) * i / n, last[1] + (y - last[1]) * i / n, r); last = [x, y]; meter(); }

const art = window.demoArt({
  free: false,
  ready: pair(picks().paint || 'red').then(a => { [dull, shine] = a; }),
  size(w, h, k) { W = w; H = h; top.width = Math.round(w * k); top.height = Math.round(h * k); dirty = true; },
  drag(x, y, phase) {
    if (phase === 'up') { last = null; if (!done && hit > 12 * 9 * .82) finish(); return; }
    if (phase === 'down') { sweep = null; last = null; if (done) { choose('touch'); reset(false); } }
    stroke(x, y);
  },
  draw(c, w, h, t, dt, api) {
    if (sweep) {                                                   // the machine's own pass: to teach the gesture, or to finish the job
      sweep.t = Math.min(1, sweep.t + dt / sweep.s); const k = sweep.t, e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2; sweep.at(e);
      if (k >= 1) { const s = sweep; sweep = null; last = null; if (s.end) s.end(); }
    }
    if (dirty) { tc.globalCompositeOperation = 'copy'; tc.imageSmoothingQuality = 'high'; tc.drawImage(mask, 0, 0, top.width, top.height); tc.globalCompositeOperation = 'source-in'; tc.drawImage(shine, 0, 0, top.width, top.height); dirty = false; }
    c.drawImage(dull, 0, 0, w, h); c.drawImage(top, 0, 0, w, h);
    return !!sweep;
  },
});
function choose(v) { D.querySelectorAll('[data-group="finish"] .pick').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.value === v))); picks().finish = v; }
function finish() {
  const end = () => { reset(true); choose('after'); if (note) note.textContent = 'That took you ten seconds. On a real car it takes us four hours. Book the bay.'; };
  if (!art || art.reduce) { end(); if (art) art.kick(); return; }
  sweep = { t: 0, s: .7, at: e => { const y = 1.1 - 1.2 * e; for (let x = 0; x <= 1; x += .12) dab(x, y, 46); }, end }; art.kick();
}
function hint() { if (!art || art.reduce || !art.auto) return; sweep = { t: 0, s: 1.25, at: e => stroke(.16 + .70 * e, .74 - .17 * Math.sin(e * 3.14159) + .06 * e, 29) }; art.kick(); }
window.addEventListener('demo3d', () => { if (hit === 0 && picks().finish === 'touch') hint(); }, { once: true });
window.addEventListener('demo:pick', e => {
  const d = e.detail || {}; if (!art) return;
  if (d.group === 'finish') { sweep = null; if (d.value === 'after') { finishFrom(); } else { reset(false); if (d.value === 'touch') hint(); } art.kick(); }
  if (d.group === 'paint') pair(d.value).then(a => { if (picks().paint !== d.value) return; [dull, shine] = a; dirty = true; art.kick(); }, () => {});
});
function finishFrom() { if (art.reduce) { reset(true); return; } sweep = { t: 0, s: .8, at: e => { const y = 1.1 - 1.2 * e; for (let x = 0; x <= 1; x += .12) dab(x, y, 46); }, end: () => reset(true) }; }
