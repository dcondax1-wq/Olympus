/* node film.js out.jpg day [w h] : a contact sheet of the film, three frames a scene, for the eyes */
const { chromium } = require('playwright'), path = require('path'); const [, , out, day, w, h] = process.argv;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), W = +(w || 402), H = +(h || 874), p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); p.on('pageerror', (e) => console.log(e.message));
  await p.goto('file://' + path.join(__dirname, 'index.html') + '?still&d=' + day); await p.waitForFunction('look.ready'); const n = await p.evaluate(() => look.state().scenes.length), im = [];
  for (let k = 0; k < n; k++) for (const u of [0.12, 0.5, 0.9]) {
    await p.evaluate(([k, u]) => { const s = look.state().scenes, e = k + 1 < s.length ? s[k + 1][2] : look.state().len; look.set({ f: s[k][2] + (e - s[k][2]) * u }); }, [k, u]); await p.waitForTimeout(40);
    im.push((await p.screenshot({ type: 'jpeg', quality: 80 })).toString('base64'));
  }
  const cols = W > 900 ? 6 : 12, q = await b.newPage({ viewport: { width: 2000, height: 100 } });
  await q.setContent('<body style="margin:0;background:#333;display:grid;grid-template-columns:repeat(' + cols + ',1fr);gap:3px">' + im.map((x) => '<img style="width:100%" src="data:image/jpeg;base64,' + x + '">').join('')); await q.waitForTimeout(200); await q.screenshot({ path: out, fullPage: true, type: 'jpeg', quality: 85 }); await b.close();
})();
