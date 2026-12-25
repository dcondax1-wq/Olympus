/* Northgable Roofing demo: drag the chalk line across the house. Two of our own renders of one house (agency/demos_art/roofer.py): `before` on the
   left of the line with rain falling on it, the new roof in the picked shingle color on the right. Loaded by lazy3d.js after first paint. */
const D = document, stage = D.getElementById('stage'), range = stage.querySelector('input[data-ba]'), tagA = stage.querySelector('.tag.a'), tagB = stage.querySelector('.tag.b');
const pic = id => window.demoPic(id + '.webp');
const pick = () => (window.DEMO_PICKS || {}).shingle || 'charcoal';
let before, after, prev = null, fade = 1, split = 1 - range.value / 100, vel = 0, held = false, intro = 0;
const drops = Array.from({ length: 90 }, () => [Math.random(), Math.random(), .5 + Math.random() * .5]);

function setSplit(x) { split = Math.max(.02, Math.min(.98, x)); range.value = Math.round((1 - split) * 100); range.dispatchEvent(new Event('input', { bubbles: true })); }

const art = window.demoArt({
  ready: Promise.all([pic('before'), pic(pick())]).then(a => { [before, after] = a; }),
  drag(x, y, phase) {
    if (phase === 'down') { held = true; intro = -1; }
    if (phase === 'up') { held = false; return; }
    setSplit(x);
  },
  draw(c, w, h, t, dt, api) {
    // once, on arrival: the line slides in from the right and settles, so the eye learns it moves
    if (intro >= 0 && intro < 1 && !api.reduce && api.auto) { intro = Math.min(1, intro + dt / 1.5); const k = 1 - Math.pow(1 - intro, 4); setSplit(.94 - .46 * k); }
    const X = split * w;
    tagA.style.opacity = X > w - tagA.offsetWidth - 16 ? 0 : 1; tagB.style.opacity = X < tagB.offsetWidth + 16 ? 0 : 1;   // the line never cuts a label
    c.drawImage(before, 0, 0, w, h);
    if (!api.reduce) {                                            // rain, only on the storm's side
      c.save(); c.beginPath(); c.rect(0, 0, X, h); c.clip(); c.lineWidth = 1; c.strokeStyle = 'rgba(214,228,238,.34)'; c.beginPath();
      for (const d of drops) { d[1] += dt * (1.5 + d[2]); if (d[1] > 1.05) { d[1] = -.08; d[0] = Math.random() * 1.1; }
        const x = d[0] * w - d[1] * 22, y = d[1] * h, l = 13 + 16 * d[2]; c.moveTo(x, y); c.lineTo(x - l * .09, y + l); }
      c.stroke(); c.restore();
    }
    c.save(); c.beginPath(); c.rect(X, 0, w - X, h); c.clip();
    if (prev && fade < 1) { c.drawImage(prev, 0, 0, w, h); fade = api.reduce ? 1 : Math.min(1, fade + dt / .35); c.globalAlpha = fade; } else prev = null;
    c.drawImage(after, 0, 0, w, h); c.restore();
    return !api.reduce || fade < 1;
  },
});
// the keyboard (and anything else that moves the range) moves the line too
range.addEventListener('input', () => { split = Math.max(0, Math.min(1, 1 - range.value / 100)); if (art) art.kick(); });
range.addEventListener('keydown', () => { intro = -1; });
let want = pick();
window.addEventListener('demo:pick', e => { if (!e.detail || e.detail.group !== 'shingle') return; want = e.detail.value; const id = want;
  pic(id).then(i => { if (want !== id || i === after) return; prev = after; after = i; fade = 0; intro = -1; if (split > .8) setSplit(.42); if (art) art.kick(); }, () => {}); });
// the other colors, once the page is quiet
setTimeout(() => ['weathered', 'slate', 'terracotta'].forEach(k => pic(k).catch(() => {})), 2500);
