/* HOME-WAVE PICTURES: every home screen at 402 x 874 from a site folder. Nothing leaves the machine except reads of missing data files with --live.
 *   node tools/hs_shots.cjs --web tools/web_public --out DIR [--pages home,trading] [--themes dark,light] [--full] [--live] [--scale 2] [--film]
 *   --film: a recording instead (film end -> page -> its new feature used by a finger -> scroll, about 9 s) as DIR/<page>.mp4. Prints page errors, sideways scroll, small text, small taps, outlined boxes. */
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
// what a finger does on each page to show its new thing: drag [selector, from x, to x (0..1 of the element), y (0..1)] or tap a selector
const DEMO = { trading: { drag: ['#nqLine', .92, .3, .5] }, data: { drag: ['#dtView', .25, .8, .5] }, planner: { drag: ['#dwDrag', .45, .8, .6] }, money: { drag: ['#wk', .17, .55, .5] },
  jarvis: { tap: '#briefBtn,[data-brief],.jb-go' }, agency: { drag: ['.ab-card,#ab-deck', .3, 1.1, .5] }, personal: { drag: ['#pWeek', .1, .9, .5] }, 'home-b': { drag: ['main', .85, .1, .45] }, 'home-c': { drag: ['#view', .14, .8, .75] } };
async function demo(P, cx, pg, t0, marks) {
  const c = await cx.newCDPSession(P), pt = (x, y) => [{ x: Math.round(x), y: Math.round(y) }], touch = (type, x, y) => c.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : pt(x, y) });
  await P.evaluate(() => { const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:-60px;top:0;width:44px;height:44px;margin:-22px;border-radius:50%;background:rgba(255,255,255,.35);box-shadow:0 0 0 1.5px rgba(255,255,255,.7);z-index:2147483647;pointer-events:none;opacity:0;transition:opacity .15s';
    document.documentElement.append(d); const m = e => { const t = e.touches[0]; if (t) { d.style.left = t.clientX + 'px'; d.style.top = t.clientY + 'px'; d.style.opacity = 1; } else d.style.opacity = 0; }; ['touchstart', 'touchmove', 'touchend', 'touchcancel'].forEach(n => addEventListener(n, m, { capture: true, passive: true })); });
  await P.waitForFunction(() => document.documentElement.classList.contains('oly-intro-on'), null, { timeout: 4000 }).catch(() => 0);
  await P.waitForFunction(() => !document.documentElement.classList.contains('oly-intro-on'), null, { timeout: 15000 }).catch(() => console.log(pg, 'film did not end'));
  marks.end = (Date.now() - t0) / 1000; await P.waitForTimeout(1200);
  const swipe = async (x0, y0, x1, y1, n, keep) => { await touch('touchStart', x0, y0); for (let i = 1; i <= n; i++) { const k = i / n, e = k * k * (3 - 2 * k); await touch('touchMove', x0 + (x1 - x0) * e, y0 + (y1 - y0) * e); await P.waitForTimeout(25); } await P.waitForTimeout(keep || 0); await touch('touchEnd'); };
  const d = DEMO[pg] || {}, sel = d.tap || (d.drag && d.drag[0]), el = sel && P.locator(sel).first(); let used = false;
  if (el && await el.count()) { let b = await el.boundingBox(); if (b && b.y + b.height * .5 > 760) { await swipe(200, 640, 200, 640 - Math.min(520, b.y - 380), 22, 60); await P.waitForTimeout(500); b = await el.boundingBox(); }
    if (b) { used = true; if (d.tap) { await swipe(b.x + b.width / 2, b.y + b.height / 2, b.x + b.width / 2, b.y + b.height / 2, 1); } else await swipe(b.x + b.width * d.drag[1], b.y + b.height * d.drag[3], b.x + b.width * d.drag[2], b.y + b.height * d.drag[3], 45, 350); } }
  if (sel && !used) console.log(pg, 'its feature was not found:', sel);
  await P.waitForTimeout(900); for (let i = 0; i < 2; i++) { await swipe(330, 660, 330, 250, 22, 60); await P.waitForTimeout(450); }
}
srv.listen(0, '127.0.0.1', async () => {
  const base = `http://127.0.0.1:${srv.address().port}/renaissance/`; const br = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  for (const th of String(A.themes || 'dark').split(',')) for (const pg of pages) {
    const film = !!A.film; const cx = await br.newContext({ viewport: { width: 402, height: 874 }, deviceScaleFactor: +(A.scale || 2), hasTouch: true, isMobile: true, colorScheme: th, timezoneId: 'America/New_York', serviceWorkers: 'block', ...(film ? { recordVideo: { dir: OUT, size: { width: 402, height: 874 } } } : {}) });
    await cx.route(u => u.hostname !== '127.0.0.1', x => x.abort()); await cx.addInitScript(t => { try { localStorage.setItem('ren.theme', t); } catch (e) { /* */ } }, th);
    const P = await cx.newPage(), errs = []; P.on('pageerror', e => errs.push(e.message.slice(0, 140)));
    const f = MAP[pg] || pg, t0 = Date.now(), marks = {};
    try {
      await P.goto(base + f + '.html?intro=' + (film ? '1' : '0') + '&welcome=0', { waitUntil: 'load', timeout: 45000 });
      if (film) await demo(P, cx, pg, t0, marks);
      else { await P.waitForTimeout(+(A.wait || 3500)); await P.screenshot({ path: `${OUT}/${pg}-${th}.png` }); const a = await P.evaluate(audit); console.log(pg, th, JSON.stringify({ ...a, errs }));
        if (A.full) { await P.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); }); await P.waitForTimeout(500); await P.screenshot({ path: `${OUT}/${pg}-${th}-full.png`, fullPage: true }); } }
    } catch (e) { console.log(pg, th, 'FAILED', e.message.slice(0, 200)); }
    const v = P.video(); await cx.close(); if (v) { const w = `${OUT}/${pg}.webm`; fs.renameSync(await v.path(), w); console.log(pg, 'film ended at', marks.end, 's, page errors', JSON.stringify(errs));
      require('child_process').execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(Math.max(0, (marks.end || 0) - 3)), '-i', w, '-t', '9.5', '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', `${OUT}/${pg}.mp4`]); fs.unlinkSync(w); }
  }
  await br.close(); srv.close();
});
