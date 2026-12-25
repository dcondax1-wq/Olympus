// node shot.js OUT_DIR name,query,w,h,dpr[,waitMs] ...
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const j of process.argv.slice(3)) { const [n, q, w, h, d, ms = 700] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', (m) => /ReadPixels/.test(m.text()) || console.log(n, m.text())); p.on('pageerror', (e) => console.log(n, 'ERR', e.message, e.stack.split('\n')[1]));
    await p.goto('file://' + __dirname + '/index.html?' + q); await p.waitForTimeout(+ms); await p.screenshot({ path: `${process.argv[2]}/${n}.jpg`, type: 'jpeg', quality: 88 }); await p.close(); } await b.close(); })();
