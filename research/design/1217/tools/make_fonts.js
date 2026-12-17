// Builds research/design/1217/fonts.html: the Board home (d1) rendered in six professional fonts side by side.
// It captures d1's live Home markup with Playwright, so the comparison is the real screen, then writes one static,
// self-contained page (d1's CSS + the kit's icons and emblem; Google Fonts for the six families).
// Usage (repo root): node research/design/1217/tools/make_fonts.js
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');

const FONTS = [
  { id: 'inter', name: 'Inter', css: '"Inter"', q: 'Inter:opsz,wght@14..32,400..700', used: 'Board (1)',
    say: 'Made for screens. Neutral, very clear numbers, the closest to the iPhone\'s own font.' },
  { id: 'jakarta', name: 'Plus Jakarta Sans', css: '"Plus Jakarta Sans"', q: 'Plus+Jakarta+Sans:wght@400;500;600;700', used: 'Glance (2)',
    say: 'Warm and modern, a little rounder. Feels like a private bank.' },
  { id: 'manrope', name: 'Manrope', css: '"Manrope"', q: 'Manrope:wght@400;500;600;700', used: 'Sections (3)',
    say: 'Clean and confident. Wider letters; big numbers look strong.' },
  { id: 'source', name: 'Source Sans 3', css: '"Source Sans 3"', q: 'Source+Sans+3:wght@400;500;600;700', used: 'Desk (4)',
    say: 'Adobe\'s reading font. Friendly, slightly narrow, easy on long lists.' },
  { id: 'plex', name: 'IBM Plex Sans', css: '"IBM Plex Sans"', q: 'IBM+Plex+Sans:wght@400;500;600;700', used: '',
    say: 'Corporate and exact. A touch more technical than the others.' },
  { id: 'figtree', name: 'Figtree', css: '"Figtree"', q: 'Figtree:wght@400;500;600;700', used: '',
    say: 'Simple geometric shapes, open and friendly, very legible.' },
  { id: 'system', name: 'SF Pro (iPhone)', css: '-apple-system,"SF Pro Text","SF Pro Display",system-ui', q: '', used: '',
    say: 'The iPhone\'s own font, free and native. It shows for real only on Apple devices; elsewhere you see a stand-in.' }
];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await page.goto('file://' + path.join(ROOT, 'd1.html') + '?shot=1');
  await page.waitForTimeout(400);
  const home = await page.evaluate(() => {
    const h = document.querySelector('#home').cloneNode(true);
    h.querySelectorAll('.oe').forEach(o => { o.innerHTML = ''; o.removeAttribute('data-done'); o.classList.remove('oe-turn'); });
    h.querySelectorAll('[data-open]').forEach(b => { b.removeAttribute('data-open'); b.setAttribute('tabindex', '-1'); });
    h.querySelectorAll('button').forEach(b => { b.setAttribute('tabindex', '-1'); b.setAttribute('aria-hidden', 'true'); });
    return h.innerHTML;
  });
  await browser.close();

  const d1 = fs.readFileSync(path.join(ROOT, 'd1.html'), 'utf8');
  const css = d1.match(/<style>([\s\S]*?)<\/style>/)[1];
  const kitjs = fs.readFileSync(path.join(ROOT, '_kit/kit.js'), 'utf8');
  const families = FONTS.filter(f => f.q).map(f => 'family=' + f.q).join('&');

  const panels = FONTS.map(f => `
    <figure class="fp" id="f-${f.id}">
      <figcaption>
        <h2>${f.name}</h2>
        <p>${f.say}</p>
        <p class="nums" style="font-family:${f.css.replace(/"/g, "'")},sans-serif">+$2,745 · $1,447 to pass · NQ 26,731.50</p>
        ${f.used ? `<p class="used">Used in ${f.used}</p>` : ''}
      </figcaption>
      <div class="phone" style="--font:${f.css.replace(/"/g, "'")},sans-serif" aria-hidden="true">
        <div class="screen home">${home}</div>
      </div>
    </figure>`).join('\n');

  const out = `<!doctype html>
<html lang="en" data-theme="light" class="has-statusbar">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#E4E6EA">
<meta name="description" content="The same Olympus home screen in six professional fonts, side by side.">
<title>Fonts: Olympus preview</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?${families}&display=swap" rel="stylesheet">
<style>
${css}
/* ===== fonts page ===== */
html,body{height:auto}
body{background:#E4E6EA;font-family:Inter,system-ui,sans-serif;color:#1F242B}
.wrap{max-width:1320px;margin:0 auto;padding:28px 16px 64px}
.intro{max-width:720px;margin:0 0 28px}
.intro h1{font-size:34px;line-height:40px;letter-spacing:-.025em;margin:0 0 10px}
.intro p{font-size:17px;line-height:1.55;margin:0 0 10px;color:#39404A}
.intro a{color:#1D5BD6;font-weight:600}
.quick{margin:0 0 44px}
.quick > h2,.all-h{font-size:24px;line-height:30px;letter-spacing:-.02em;margin:0 0 6px}
.all-h{margin:0 0 18px}
.qc-p{font-size:15px;color:#4A515B;margin:0 0 12px}
.qc-chips{position:sticky;top:0;z-index:10;display:flex;gap:8px;overflow-x:auto;padding:10px 0;margin:0 0 14px;background:#E4E6EA;scrollbar-width:none}
.qc-chips::-webkit-scrollbar{display:none}
.qc-chips button{flex:none;min-height:44px;padding:0 16px;border-radius:999px;border:1px solid #C9CED5;background:#fff;color:#1F242B;font:600 15px/1 Inter,system-ui,sans-serif}
.qc-chips button[aria-pressed="true"]{background:#1F242B;color:#fff;border-color:#1F242B}
.qc-chips button:focus-visible{outline:3px solid #1D5BD6;outline-offset:2px}
.qc-phone{margin:0 auto}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(390px,100%),1fr));gap:40px 28px;justify-items:center}
.fp{margin:0;width:390px;max-width:100%}
.fp figcaption{min-height:132px;margin-bottom:14px}
.fp figcaption h2{font-size:22px;line-height:28px;margin:0 0 4px;letter-spacing:-.01em}
.fp figcaption p{font-size:15px;line-height:21px;margin:0 0 6px;color:#4A515B}
.fp figcaption .nums{font-size:19px;color:#111418;font-weight:600;font-variant-numeric:tabular-nums}
.fp figcaption .used{display:inline-block;font-size:13px;font-weight:600;color:#1D5BD6;background:#fff;border-radius:999px;padding:3px 10px;margin:0}
.phone{position:relative;width:390px;max-width:100%;height:760px;overflow:hidden;border-radius:44px;background:var(--canvas);color:var(--ink);
  box-shadow:0 0 0 10px #1C1F23,0 0 0 11px #3A3F46,0 30px 60px -24px rgba(16,24,40,.35);font-family:var(--font)}
.phone .screen{position:absolute;inset:0;overflow:hidden;padding-top:49px}
.phone .home{font-family:var(--font)}
.phone::after{content:"";position:absolute;left:0;right:0;bottom:0;height:90px;background:linear-gradient(to bottom,rgba(241,242,244,0),var(--canvas));pointer-events:none}
.phone .statusbar{position:absolute;z-index:5}
.phone .homebar{display:none!important}
.phone *{font-family:inherit}
.phone .statusbar{font-family:-apple-system,"SF Pro Text",Inter,sans-serif}
@media (max-width:440px){ .phone{border-radius:28px;box-shadow:0 0 0 6px #1C1F23} .grid{gap:36px} }
@media (min-width:600px){ .stage{display:block} }
</style>
</head>
<body>
<main class="wrap">
  <header class="intro">
    <h1>Pick a font</h1>
    <p>The same Home screen, the same numbers, six professional typefaces. Look at three things: how the big numbers read, how the small grey lines read, and which one feels calm and expensive to you.</p>
    <p>My pick: <b>Inter</b> (clearest numbers, closest to the iPhone's own font, looks the same on the PC). Close second: <b>Plus Jakarta Sans</b> if you want it warmer. Every direction can wear any of these; add <b>?font=jakarta</b> (or manrope, source, plex, figtree, system) to any preview link to try it.</p>
    <p><a href="index.html">Back to the overview</a></p>
  </header>
  <section class="quick" aria-labelledby="qc-h">
    <h2 id="qc-h">Tap to compare</h2>
    <p class="qc-p">One screen, your eyes stay put; tap a name and only the font changes.</p>
    <div class="qc-chips" role="group" aria-label="Font">
      ${FONTS.map((f, i) => `<button type="button" data-f="${f.css.replace(/"/g, "'")}" aria-pressed="${i === 0}">${f.name}</button>`).join('')}
    </div>
    <div class="phone qc-phone" id="qc-phone" style="--font:${FONTS[0].css.replace(/"/g, "'")},sans-serif" aria-hidden="true">
      <div class="screen home">${home}</div>
    </div>
  </section>
  <h2 class="all-h">All of them side by side</h2>
  <div class="grid">
${panels}
  </div>
</main>
<script>
${kitjs}
kit.fillEmblems();
document.querySelector('.qc-chips').addEventListener('click', function (e) {
  var b = e.target.closest('button'); if (!b) return;
  document.querySelectorAll('.qc-chips button').forEach(function (x) { x.setAttribute('aria-pressed', x === b); });
  document.getElementById('qc-phone').style.setProperty('--font', b.dataset.f + ',sans-serif');
});
document.querySelectorAll('.phone').forEach(function (p) { kit.statusBar(p); });
</script>
</body>
</html>
`;
  fs.writeFileSync(path.join(ROOT, 'fonts.html'), out);
  console.log('wrote fonts.html', out.length);
})();
