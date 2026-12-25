// node shoot.js outDir name,query,w,h,dpr[,waitMs] ...
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), jobs = process.argv.slice(3);
  await Promise.all([0, 1, 2].map(async () => { while (jobs.length) { const [name, q, w = 402, h = 874, d = 1, wait = 300] = jobs.shift().split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => m.text().includes('ReadPixels') || console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.message));
    await p.goto('file://' + __dirname + '/index.html?' + q + '&dpr=' + d); await p.waitForTimeout(+wait); await p.screenshot({ path: `${process.argv[2]}/${name}`, timeout: 60000, ...(name.endsWith('jpg') ? { type: 'jpeg', quality: 86 } : {}) }); await p.close(); } })); await b.close(); })();
