// node shoot.js outDir name,state,w,h,dpr[,waitMs[,js to run]] ...
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const j of process.argv.slice(3)) { const [name, s, w, h, d, wait = 0, ...js] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => /ReadPixels|GPU stall/.test(m.text()) || console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.stack));
    await p.goto('file://' + __dirname + `/index.html?dpr=${d}${s ? '&s=' + s : ''}`); await p.waitForFunction(() => window.look, null, { timeout: 8000 }).catch(() => {}); if (js.length) console.log(name, await p.evaluate(js.join(','))); if (s) await p.evaluate(() => look.settle()); await p.waitForTimeout(+wait || 400); await p.screenshot({ path: `${process.argv[2]}/${name}.png`, timeout: 60000 }); await p.close(); }
  await b.close(); })();
