// node shoot.js outDir name,query,w,h,dpr[,js] ...   still pictures of any state
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const j of process.argv.slice(3)) { const [name, q, w, h, d, js] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => /ReadPixels|GPU stall/.test(m.text()) || console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.stack));
    await p.goto('file://' + __dirname + `/index.html?dpr=${d}&still&${q}`); await p.waitForTimeout(500); if (js) { await p.evaluate(js.replace(/;/g, ',')); await p.waitForTimeout(500); } await p.screenshot({ path: `${process.argv[2]}/${name}.${/jpg/.test(name) ? '' : 'png'}`.replace(/\.$/, ''), timeout: 60000 }); await p.close(); } await b.close(); })();
