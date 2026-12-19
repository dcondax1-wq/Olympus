// node rec_vt.js <page.html?query> <out.mp4|stills-dir> [--stills t1,t2,...] [--fps 60] [--secs 3] [--from 0] [--speed 1]
//                [--root ../web_public] [--size 402x874] [--scale 2.68657] [--hide 'css selectors']
// Like rec.js, but for pages that have NO window.F(t) (the Data hubs, renaissance/hubs/*.html): VIRTUAL TIME. Before any page script
// runs, performance.now / Date.now / requestAnimationFrame are replaced by a clock this script moves by exactly 1/fps per frame, so a
// slow software-GL browser still films a smooth 60 fps clip (12-19, the app-open film's new slides). --hide: chrome to hide (CSS).
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');
const [, , pageName, out, ...rest] = process.argv;
const opt = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const fps = +opt('--fps', 60), secs = +opt('--secs', 3), stills = opt('--stills', null), from = +opt('--from', 0), speed = +opt('--speed', 1);
const size = opt('--size', '402x874').split('x').map(Number), scale = +opt('--scale', 2.68657);
const hide = opt('--hide', '');
const dir = path.resolve(__dirname, opt('--root', '../web_public'));
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css',
  '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webmanifest': 'application/json' };
const srv = http.createServer((q, s) => {
  const f = path.join(dir, decodeURIComponent(q.url.split('?')[0]));
  if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s);
});
const CLOCK = () => {                     // runs in the page before its own scripts
  let now = 1000; const q = []; const D0 = 1797670000000;   // a fixed date so every take is the same
  performance.now = () => now;
  Date.now = () => D0 + now;
  window.requestAnimationFrame = (cb) => { q.push(cb); return q.length; };
  window.cancelAnimationFrame = () => {};
  window.__vt = (ms) => { const end = now + ms; while (now < end) { now = Math.min(end, now + 1000 / 60); const cbs = q.splice(0); for (const cb of cbs) { try { cb(now); } catch (e) { console.error(String(e)); } } } };
};
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: size[0], height: size[1] }, deviceScaleFactor: scale, timezoneId: 'America/New_York', colorScheme: 'dark' });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  await p.addInitScript(CLOCK);
  await p.goto(`http://127.0.0.1:${srv.address().port}/${pageName}`, { waitUntil: 'load' });
  if (hide) await p.addStyleTag({ content: `${hide}{display:none!important}` });
  await new Promise((r) => setTimeout(r, 1500));            // module scripts, JSON and textures arrive in real time
  for (let i = 0; i < 6; i++) { await p.evaluate(() => window.__vt(1000 / 60)); await new Promise((r) => setTimeout(r, 250)); }
  await p.evaluate((ms) => window.__vt(ms), from * 1000);  // to the start (the scene's own build-up plays out unseen)
  if (errs.length) console.error('page errors:', errs.slice(0, 5));
  const t0 = Date.now();
  if (stills) {
    fs.mkdirSync(out, { recursive: true });
    let at = 0;
    for (const t of stills.split(',').map(Number)) {
      await p.evaluate((ms) => window.__vt(ms), Math.max(0, t - at) * 1000); at = t;
      await p.screenshot({ path: path.join(out, `${path.basename(pageName.split('?')[0], '.html')}_${t.toFixed(2)}.png`) });
    }
  } else {
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(fps * secs);
    for (let i = 0; i < n; i++) {
      if (i) await p.evaluate((ms) => window.__vt(ms), (1000 / fps) * speed);
      const png = await p.screenshot({ type: 'png' });
      if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
      if (i % 60 === 0) console.log(`${pageName}: frame ${i}/${n} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
    }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  console.log(`${pageName}: done in ${((Date.now() - t0) / 1000).toFixed(0)} s`, errs.length ? errs.slice(0, 3) : '');
  await b.close(); srv.close();
})();
