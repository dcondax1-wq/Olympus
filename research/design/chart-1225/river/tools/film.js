// node tools/film.js OUTDIR WxH t1,t2,...   frames of the self-telling story at those seconds (simulated clock)
const { chromium } = require('playwright'); const path = require('path');
(async () => { const [, , out, wh, ts] = process.argv, [w, h] = wh.split('x').map(Number), b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('file://' + path.resolve(__dirname, '../index.html')); await p.waitForFunction('window.riverReady'); await p.evaluate(() => { look.app.frozen = true; look.story(); look.app.time = 3; }); let t = 0;
  for (const u of ts.split(',').map(Number)) { let r; const n = Math.max(1, Math.ceil(u - t));   // a second at a time, waiting for the GPU, so a long gap cannot pile up frames
    for (let k = 0; k < n; k++) r = await p.evaluate((d) => { for (let i = 0; i < 6; i++) look.frame(d); const g = document.querySelector('canvas').getContext('webgl2'); if (g) g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); const A = look.app; return [look.core.hm(A.T), A.plan && A.plan.id, A.plan && A.plan.state, A.mode]; }, (u - t) / n / 6); t = u; console.log(u, r.join(' ')); await p.screenshot({ path: `${out}/f${String(u).padStart(3, '0')}.jpg`, type: 'jpeg', quality: 85 }); }
  await b.close(); })();
