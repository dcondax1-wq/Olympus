// node shoot.js outDir name,state,w,h,dpr[,extra query] ...
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const j of process.argv.slice(3)) { const [n, s, w, h, d, x = ''] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => /ReadPixels|GPU stall/.test(m.text()) || console.log(n, m.text())); p.on('pageerror', e => console.log(n, 'ERR', e.message)); await p.goto(`file://${__dirname}/index.html?s=${s}&still&dpr=${d}${x}`); await p.waitForTimeout(700); await p.screenshot({ path: `${process.argv[2]}/${n}.png` }); await p.close(); } await b.close(); })();
