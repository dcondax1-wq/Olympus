// node shoot.js outDir name,query,w,h,dpr ...    pictures of still states
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const j of process.argv.slice(3)) { const [name, s, w = 402, h = 874, d = 1] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => /ReadPixels|GPU stall/.test(m.text()) || console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.stack.slice(0, 400)));
    await p.goto('file://' + __dirname + '/index.html?still&' + s); await p.waitForTimeout(700); await p.screenshot({ path: `${process.argv[2]}/${name}`, ...(name.endsWith('jpg') ? { type: 'jpeg', quality: 88 } : {}) }); await p.close(); } await b.close(); })();
