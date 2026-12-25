// node shoot.js name state w h dpr [waitMs] -> name.png (scratch)
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'] });
  for (const j of process.argv.slice(3)) { const [name, s, w, h, d, wait = 2500, extra = ''] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => m.text().includes('ReadPixels')||console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.message));
    await p.goto('file://' + __dirname + `/index.html?s=${s}&dpr=${d}${extra}`); await p.waitForTimeout(+wait); await p.screenshot({ path: `${process.argv[2]}/${name}.png`, timeout: 120000 }); await p.close(); }
  await b.close(); })();
