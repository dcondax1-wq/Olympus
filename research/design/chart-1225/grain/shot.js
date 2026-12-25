/* node shot.js <out dir> [state ...] : stills of the states on phone and desktop. */
const { chromium } = require('playwright'), path = require('path'); const [out, ...st] = process.argv.slice(2);
(async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  for (const s of st.length ? st : ['plan', 'on', 'won', 'calm', 'wide']) { const [n, dev] = s.split('@'), pc = dev === 'pc'; const p = await b.newPage({ viewport: pc ? { width: 1440, height: 900 } : { width: 402, height: 874 }, deviceScaleFactor: pc ? 1 : 2 }); p.on('pageerror', e => console.log('ERR', e.message)); p.on('console', m => m.type() === 'error' && console.log('LOG', m.text()));
    const [base, k] = n.split('.'); await p.goto('file://' + path.resolve(__dirname, 'index.html') + '?s=' + base); await p.waitForTimeout(700); await p.evaluate(k => { look.freeze(true); if (k) { look.tf(+k); for (let i = 0; i < 90; i++) look.step(1 / 30, false); } look.render(); look.finish(); }, k); await p.screenshot({ path: path.join(out, s.replace('@', '_') + '.png') }); await p.close(); }
  await b.close(); })();
