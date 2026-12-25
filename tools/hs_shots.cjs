/* HOME-WAVE PICTURES: every home screen at 402 x 874 from a site folder. Nothing leaves the machine except reads of missing data files with --live.
 *   node tools/hs_shots.cjs --web tools/web_public --out DIR [--pages home,trading] [--themes dark,light] [--full] [--live] [--scale 2] [--film]
 *   --film: a recording instead (film end -> page -> scroll) as DIR/<page>.webm. Prints page errors, sideways scroll, small text, small taps, outlined boxes. */
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const A = {}; process.argv.slice(2).forEach((v, i, a) => { if (v.startsWith('--')) A[v.slice(2)] = a[i + 1] && !a[i + 1].startsWith('--') ? a[i + 1] : true; });
const WEB = path.resolve(A.web || 'tools/web_public'), OUT = A.out || 'shots'; fs.mkdirSync(OUT, { recursive: true });
const MAP = { jarvis: 'more' }; const pages = String(A.pages || 'home,trading,data,jarvis,planner,money,agency,personal').split(',');
const T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', svg: 'image/svg+xml', mp4: 'video/mp4', webm: 'video/webm', woff2: 'font/woff2', webmanifest: 'application/json' };
const LIVE = 'https://dcondax1-wq.github.io/';
const srv = http.createServer(async (q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]).slice(1); let f = path.join(WEB, p); if (!f.startsWith(WEB)) { r.writeHead(403); return r.end(); }
  try { if (fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); } catch (e) { /* */ }
  let b; try { b = fs.readFileSync(f); } catch (e) {
    if (A.live && /\.json$/.test(p)) { try { const x = await fetch(LIVE + p); if (x.ok) b = Buffer.from(await x.arrayBuffer()); } catch (e2) { /* */ } }
    if (!b) { r.writeHead(404); return r.end(); } }
  if (/\.mp4$/.test(p)) { const k = path.join(require('os').tmpdir(), 'hs-vp9-' + b.length + '-' + p.replace(/\W/g, '_') + '.webm');   // this Chromium has no H.264: play a VP9 copy
    if (!fs.existsSync(k)) await new Promise(z => require('child_process').execFile('ffmpeg', ['-v', 'error', '-y', '-i', f, '-an', '-vf', 'scale=804:-2', '-c:v', 'libvpx-vp9', '-deadline', 'realtime', '-cpu-used', '7', '-b:v', '5M', k], z));
    if (fs.existsSync(k)) { b = fs.readFileSync(k); f = 'x.webm'; } }
  const h = { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'accept-ranges': 'bytes' }; const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || '');
  if (m) { const s = +m[1], e = m[2] ? +m[2] : b.length - 1; r.writeHead(206, { ...h, 'content-range': `bytes ${s}-${e}/${b.length}` }); r.end(b.subarray(s, e + 1)); } else { r.writeHead(200, h); r.end(b); }
});
const audit = () => { const o = { small: [], taps: [], boxes: 0, side: document.documentElement.scrollWidth - innerWidth }; const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && +s.opacity > .05; };
  document.querySelectorAll('main *, .hs *').forEach(e => { if (!vis(e)) return; const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && parseFloat(s.fontSize) < 13) o.small.push(e.textContent.trim().slice(0, 24) + ' ' + s.fontSize);
    if (e.matches('a[href],button,summary,select,input:not([type=hidden]),[role=button]') && (r.height < 43.5 || r.width < 43.5)) o.taps.push((e.textContent.trim().slice(0, 20) || e.id || e.className) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
    if (r.width > 120 && r.height > 50 && parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderBottomWidth) > 0 && parseFloat(s.borderLeftWidth) > 0 && !/rgba\(.*, 0\)/.test(s.borderLeftColor)) o.boxes++; });
  o.small = [...new Set(o.small)].slice(0, 6); o.taps = [...new Set(o.taps)].slice(0, 6); o.height = document.documentElement.scrollHeight; return o; };
srv.listen(0, '127.0.0.1', async () => {
  const base = `http://127.0.0.1:${srv.address().port}/renaissance/`; const br = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  for (const th of String(A.themes || 'dark').split(',')) for (const pg of pages) {
    const film = !!A.film; const cx = await br.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: +(A.scale || 2), hasTouch: true, isMobile: true, colorScheme: th, timezoneId: 'America/New_York', serviceWorkers: 'block', ...(film ? { recordVideo: { dir: OUT, size: { width: 402, height: 874 } } } : {}) });
    await cx.route(u => u.hostname !== '127.0.0.1', x => x.abort()); await cx.addInitScript(t => { try { localStorage.setItem('ren.theme', t); } catch (e) { /* */ } }, th);
    const P = await cx.newPage(), errs = []; P.on('pageerror', e => errs.push(e.message.slice(0, 140)));
    const f = MAP[pg] || pg;
    try {
      await P.goto(base + f + '.html?intro=' + (film ? '1' : '0') + '&welcome=0', { waitUntil: 'load', timeout: 45000 });
      if (film) { await P.waitForTimeout(+(A.film === true ? 7000 : A.film)); for (let i = 0; i < 60; i++) { await P.mouse.wheel(0, 12); await P.waitForTimeout(33); } await P.waitForTimeout(700); }
      else { await P.waitForTimeout(+(A.wait || 3500)); await P.screenshot({ path: `${OUT}/${pg}-${th}.png` }); const a = await P.evaluate(audit); console.log(pg, th, JSON.stringify({ ...a, errs }));
        if (A.full) { await P.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); }); await P.waitForTimeout(500); await P.screenshot({ path: `${OUT}/${pg}-${th}-full.png`, fullPage: true }); } }
    } catch (e) { console.log(pg, th, 'FAILED', e.message.slice(0, 200)); }
    const v = P.video(); await cx.close(); if (v) fs.renameSync(await v.path(), `${OUT}/${pg}.webm`);
  }
  await br.close(); srv.close();
});
