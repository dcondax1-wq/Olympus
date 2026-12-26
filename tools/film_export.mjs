/* Film kit clips from the PC or the cloud (agency/kit/film): every frame drawn in Chromium, joined by ffmpeg into an mp4 that loops without a seam.
     node tools/film_export.mjs water blue                         -> tools/web_public/agency/kit/film/clips/water-blue.mp4 + .webp
     node tools/film_export.mjs steel rotor --size 1080x1920 --fps 30 --samples 4 --out /tmp/x      (a client reel, no words: add those in the studio)
   Needs playwright and ffmpeg. Nothing is uploaded. */
import { createRequire } from 'node:module'; import { spawn, execFileSync } from 'node:child_process'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), 'web_public/agency/kit/film');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; }, [scene, look] = process.argv.slice(2);
if (!scene || scene.startsWith('--')) { console.error('usage: node tools/film_export.mjs <scene> <look> [--size WxH] [--fps 24] [--samples 1] [--zoom 1] [--crf 27] [--out dir]'); process.exit(2); }
const need = m => { for (const b of [import.meta.url, '/opt/node-tools/node_modules/']) try { return createRequire(b)(m); } catch (e) { /* next */ } throw new Error(m + ' is not installed'); }, { chromium } = need('playwright');
const [w, h] = arg('size', '540x676').split('x').map(Number), fps = +arg('fps', 24), out = arg('out', path.join(dir, 'clips'));
const server = http.createServer((q, r) => { const f = path.join(dir, path.normalize(q.url.split('?')[0])); if (q.url === '/') { r.setHeader('content-type', 'text/html'); return r.end('<body>'); } if (!f.startsWith(dir) || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', 'text/javascript'); r.end(fs.readFileSync(f)); }).listen(0, '127.0.0.1');
await new Promise(r => server.once('listening', r)); const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const page = await browser.newPage(); await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const info = await page.evaluate(async ([scene, look, w, h, samples, zoom]) => { const F = await import('/film.js'), s = await F.loadScene(scene), k = look && s.looks[look] ? look : Object.keys(s.looks)[0], cv = document.createElement('canvas'); cv.width = w; cv.height = h; const P = F.createPainter(cv);
    window.shot = async (p, type, q) => { P.draw(s, s.looks[k], p, { samples, zoom }); const b = await new Promise(r => cv.toBlob(r, type, q)), a = new Uint8Array(await b.arrayBuffer()); let t = ''; for (let i = 0; i < a.length; i += 32768) t += String.fromCharCode(...a.subarray(i, i + 32768)); return btoa(t); }; return { loop: s.loop, still: s.still, look: k }; }, [scene, look, w, h, +arg('samples', 1), +arg('zoom', 1)]);
  fs.mkdirSync(out, { recursive: true }); const base = path.join(out, `${scene}-${info.look}`), n = Math.round(info.loop * fps); const t0 = Date.now();
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(fps), '-i', '-', '-an', '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-vf', 'scale=in_range=pc:out_range=tv', '-crf', arg('crf', '27'), '-preset', 'slow', '-movflags', '+faststart', base + '.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] }), end = new Promise((r, j) => ff.on('close', c => c ? j(new Error('ffmpeg ' + c)) : r()));
  for (let i = 0; i < n; i++) if (!ff.stdin.write(Buffer.from(await page.evaluate(p => shot(p, 'image/jpeg', .97), i / n), 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
  ff.stdin.end(); await end; fs.writeFileSync(base + '.webp', Buffer.from(await page.evaluate(p => shot(p, 'image/webp', .8), info.still), 'base64'));
  console.log(`${scene}-${info.look}: ${n} frames, ${info.loop} s, mp4 ${Math.round(fs.statSync(base + '.mp4').size / 1000)} KB, picture ${Math.round(fs.statSync(base + '.webp').size / 1000)} KB, ${Math.round((Date.now() - t0) / 1000)} s to draw`);
} finally { await browser.close(); server.close(); }
