// node rec.js <page.html> <out.mp4|stills-dir> [--stills t1,t2,...] [--fps 60] [--secs 7]
// Serves this folder, drives window.F(t) frame by frame (exact timing, no real-time playback) and pipes PNGs to ffmpeg.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const http = require('http'), fs = require('fs'), path = require('path');
const [, , pageName, out, ...rest] = process.argv;
const opt = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const fps = +opt('--fps', 60), secs = +opt('--secs', 7), stills = opt('--stills', null);
const dir = __dirname, types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
const srv = http.createServer((q, s) => {
  const f = path.join(dir, decodeURIComponent(q.url.split('?')[0]));
  if (!fs.existsSync(f) && f.endsWith('three.module.min.js')) {   // in the repo: use the site's own three.js copy
    s.writeHead(200, { 'content-type': 'text/javascript' });
    return fs.createReadStream(path.join(dir, '..', 'web_public', 'jarvis', 'three.module.min.js')).pipe(s);
  }
  if (!f.startsWith(dir) || !fs.existsSync(f)) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s);
});
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const port = srv.address().port;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  await p.goto(`http://127.0.0.1:${port}/${pageName}`);
  await p.waitForFunction(() => window.READY === true, null, { timeout: 60000 }).catch(() => {});
  if (errs.length) { console.error('page errors:', errs); }
  const t0 = Date.now();
  if (stills) {
    fs.mkdirSync(out, { recursive: true });
    for (const t of stills.split(',').map(Number)) {
      await p.evaluate((t) => window.F(t), t);
      await p.screenshot({ path: path.join(out, `${path.basename(pageName, '.html')}_${t.toFixed(2)}.png`) });
    }
  } else {
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'png', '-i', '-',
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n = Math.round(fps * secs);
    for (let i = 0; i < n; i++) {
      await p.evaluate((t) => window.F(t), i / fps);
      const png = await p.screenshot({ type: 'png' });
      if (!ff.stdin.write(png)) await new Promise((r) => ff.stdin.once('drain', r));
      if (i % 60 === 0) console.log(`${pageName}: frame ${i}/${n} (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
    }
    ff.stdin.end(); await new Promise((r) => ff.on('close', r));
  }
  console.log(`${pageName}: done in ${((Date.now() - t0) / 1000).toFixed(0)} s`, errs.length ? errs : '');
  await b.close(); srv.close();
})();
