// node tools/shot.js OUTDIR name:state:WxH[:dpr[:query]] ...   (stills through a plain file:// page)
const { chromium } = require('playwright'); const path = require('path');
(async () => { const out = process.argv[2], b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  await Promise.all(process.argv.slice(3).map(async a => { const [n, s, wh, d, q] = a.split(':'), [w, h] = wh.split('x').map(Number); const p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: +(d || 1) });
    p.on('pageerror', e => console.log(n, 'ERR', e.message)); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log(n, m.text().slice(0, 300)); });
    await p.goto('file://' + path.resolve(__dirname, '../index.html') + '?s=' + s + '&t=11' + (q ? '&' + q : '')); await p.waitForFunction('window.riverReady||window.riverError', null, { timeout: 60000 });
    await p.evaluate(() => { const A = window.look && look.app; if (A) { A.frozen = true; look.frame(0); } }); const e = await p.evaluate('window.riverError'); if (e) console.log(n, e);
    await p.screenshot({ path: `${out}/${n}.jpg`, type: 'jpeg', quality: 90 }); await p.close(); })); await b.close(); })();
