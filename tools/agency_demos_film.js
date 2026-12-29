// Films one sample site for the gallery (called by tools/agency_demos_build.py --film): node agency_demos_film.js <base url> <demos dir> <id> phone|wide <out dir>
// Opens the page, plays the one gesture its first screen is made for, saves 84 pictures, prints {n, fps, loops, still}.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [, , base, dir, id, key, out] = process.argv;
const FPS = 20, N = 84;                                  // 4.2 seconds; a slider goes there and back, so it loops without a cut
const [w, h, dpr] = key === 'phone' ? [390, 760, 1.65] : [1280, 800, 1];
// a slider (selector, low, high), buttons to press one after another, or a path for the finger in parts of the screen
const ACT = {
  cafe: { press: ['Tulip', 'Leaf', 'Heart'] }, groomer: { press: ['Do it for me'] }, medspa: { wait: 1 }, dentist: { taps: [[0.2, 0.42], [0.72, 0.25]] },
  hvac: { slide: '#t', lo: 60, hi: 78 }, landscaping: { slide: '#m', lo: 1.5, hi: 10.5 }, autorepair: { slide: '#open', lo: 12, hi: 100 },
  gym: { slide: '#w', lo: 135, hi: 405 }, contractor: { slide: '#wk', lo: 1, hi: 16 }, roofer: { slide: '[data-ba]', lo: 12, hi: 88 },
  bakery: { path: [[0.3, 0.72], [0.75, 0.72]] }, restaurant: { path: [[0.22, 0.55], [0.8, 0.45]] },
  barber: { path: [[0.2, 0.24], [0.92, 0.26], [0.2, 0.36], [0.92, 0.38]] }, detailer: { path: [[0.25, 0.45], [0.8, 0.5], [0.25, 0.58], [0.8, 0.66], [0.3, 0.72]] },
};
const slide = ([s, v]) => { const e = document.querySelector(s); if (!e) return; e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await (await b.newContext({ viewport: { width: w, height: h + 52 }, deviceScaleFactor: dpr, colorScheme: 'light' })).newPage();
  await p.goto(base + id + '/', { waitUntil: 'load' });
  await p.waitForTimeout(3500);
  let act = ACT[id] || {};
  try { const g = JSON.parse(fs.readFileSync(path.join(dir, id, 'demo.json'), 'utf8')).gesture; if (Array.isArray(g) && g.length > 1) act = { path: g }; } catch (e) { /* no demo.json */ }
  await p.addStyleTag({ content: '*{user-select:none!important;-webkit-user-select:none!important}' });
  if (key === 'wide' && id === 'detailer') act = { path: act.path.map(([x, y]) => [0.52 + x * 0.33, y]) };
  // the thin "Sample site" line stays out of the picture: the gallery says it once for all
  const top = await p.evaluate(() => { const e = [...document.body.children].find((x) => { const r = x.getBoundingClientRect(); return r.height > 8 && r.height < 70 && r.top < 2 && /sample|demo/i.test(x.textContent); }); return e ? Math.round(e.getBoundingClientRect().bottom) : 0; });
  if (!Object.keys(act).length) {
    const r = await p.evaluate(() => { const e = [...document.querySelectorAll('input[type=range]')].find((x) => { const r = x.getBoundingClientRect(); return r.width > 40 && r.top < innerHeight; }); if (!e) return null; e.setAttribute('data-filmed', ''); return [+e.min || 0, +e.max || 100]; });
    act = r ? { slide: '[data-filmed]', lo: r[0] + 0.1 * (r[1] - r[0]), hi: r[0] + 0.9 * (r[1] - r[0]) } : { path: [[0.2, 0.5], [0.85, 0.5]] };
  }
  let down = false;
  for (let n = 0; n < N; n++) {
    const u = n / N, list = act.press || act.taps, each = list && Math.floor(N / list.length);
    if (act.slide) await p.evaluate(slide, [act.slide, act.lo + (act.hi - act.lo) * (0.5 - 0.5 * Math.cos(2 * Math.PI * u))]);
    else if (act.path && u <= 0.72) {
      const q = (u / 0.72) * (act.path.length - 1), k = Math.min(Math.floor(q), act.path.length - 2), at = [0, 1].map((a) => act.path[k][a] + (act.path[k + 1][a] - act.path[k][a]) * (q - k));
      await p.mouse.move(at[0] * w, top + at[1] * h);
      if (!down) { await p.mouse.down(); down = true; }
    } else if (down) { await p.mouse.up(); down = false; }
    else if (list && n % each === 4 && list[Math.floor(n / each)]) {
      const t = list[Math.floor(n / each)];
      if (act.press) await p.evaluate((name) => { const e = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === name); if (e) e.click(); }, t);
      else await p.mouse.click(t[0] * w, top + t[1] * h);
    }
    await p.screenshot({ path: path.join(out, String(n).padStart(3, '0') + '.jpg'), type: 'jpeg', quality: 92, clip: { x: 0, y: top, width: w, height: h } });
  }
  await b.close();
  console.log(JSON.stringify({ n: N, fps: FPS, loops: !!act.slide, still: act.slide ? Math.round(N * 0.3) : act.path ? Math.round(N * 0.45) : Math.round(N * 0.5) }));
})().catch((e) => { console.error(e.message); process.exit(1); });
