// node shoot.js outDir name,state,w,h,dpr[,waitMs[,extra query]] ...   three pages at a time, still states wait only for their drawn frame
const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const jobs = process.argv.slice(3), one = async j => { const [name, s, w, h, d, wait = 0, extra = '&still'] = j.split(','); const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +d }); p.on('console', m => m.text().includes('ReadPixels') || console.log(name, m.text())); p.on('pageerror', e => console.log(name, 'ERR', e.message));
    await p.goto('file://' + __dirname + `/index.html?s=${s}&dpr=${d}${extra}`); await p.waitForFunction(() => window.look && document.getElementById('last').textContent.length > 4); await p.waitForTimeout(+wait || 500); await p.screenshot({ path: `${process.argv[2]}/${name}.png`, timeout: 60000 }); await p.close(); };
  await Promise.all([0, 1, 2].map(async () => { while (jobs.length) await one(jobs.shift()); })); await b.close(); })();
