// node rec.js <page.html> <out.mp4|stills-dir> [--stills t1,t2,...] [--fps 60] [--secs 7] [--from 0] [--speed 1] [--root ../web_public] [--size 1080x1920]
// --root serves another folder (the site: node rec.js 'renaissance/dataroom.html?rec=1' room.mp4 --root ../web_public --secs 35)
// Serves this folder, drives window.F(t) frame by frame (exact timing, no real-time playback) and pipes PNGs to ffmpeg.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');
const [, , pageName, out, ...rest] = process.argv;
const opt = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const fps = +opt('--fps', 60), secs = +opt('--secs', 7), stills = opt('--stills', null);
const size = (opt('--size', '1080x1920')).split('x').map(Number), scale = +opt('--scale', 1);
const dir = path.resolve(__dirname, opt('--root', '.')), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, s) => {
  const f = path.join(dir, decodeURIComponent(q.url.split('?')[0]));
  if (!fs.existsSync(f) && f.endsWith('three.module.min.js')) {   // in the repo: use the site's own three.js copy
    s.writeHead(200, { 'content-type': 'text/javascript' });
    return fs.createReadStream(path.join(dir, '..', 'web_public', 'jarvis', 'three.module.min.js')).pipe(s);
  }
  if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s);
});
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: size[0], height: size[1] }, deviceScaleFactor: scale, timezoneId: opt('--tz', 'America/New_York') });   // the owner's clock
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  await p.goto(`http://127.0.0.1:${port}/${pageName}`);
  await p.waitForFunction(() => window.READY === true, null, { timeout: 60000 }).catch(() => {});
  if (errs.length) { console.error('page errors:', errs); }
  const t0 = Date.now();
  if (stills) {
    fs.mkdirSync(out, { recursive: true });
    for (const t of stills.split(',').map(Number)) {
      await p.evaluate((t) => window.F(t), t);
      await p.screenshot({ path: path.join(out, `${path.basename(pageName.split('?')[0], '.html')}_${t.toFixed(2)}.png`) });
    }
  } else {
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(fps * secs), from = +opt('--from', 0), speed = +opt('--speed', 1);   // --from: start at that time (s); --speed 0.5 = slow motion
    for (let i = 0; i < n; i++) {
      await p.evaluate((t) => window.F(t), from + (i / fps) * speed);
      const png = await p.screenshot({ type: 'png' });
      if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
      if (i % 60 === 0) console.log(`${pageName}: frame ${i}/${n} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
    }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  console.log(`${pageName}: done in ${((Date.now() - t0) / 1000).toFixed(0)} s`, errs.length ? errs : '');
  await b.close(); srv.close();
})();
