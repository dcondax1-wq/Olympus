// The quality group's end-to-end check (wave 12-26, q-cap): every page in renaissance/rooms.js, opened for real.
//   node tests/test_w26_q_cap.mjs                    phone dark + desktop light (the two extremes)
//   node tests/test_w26_q_cap.mjs --full             all four: phone / desktop x dark / light
//   options: --pages a,b   --out FILE.json (every row)   --shots DIR   --jobs 3   --root DIR (another checkout's tools/web_public)
// Red when a page: throws, asks this site for a file that is not there, scrolls sideways, or shows (almost) nothing.
// Nothing leaves the machine: ntfy answers empty, every other host is refused, so those refusals are not counted.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('./_still.cjs')); } catch (e) { console.log('SKIP: playwright is not installed here (not a page bug)'); process.exit(0); }
const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1]; };
const has = (k) => process.argv.includes(k);
const ROOT = path.resolve(arg('--root', path.join(path.dirname(fileURLToPath(import.meta.url)), '..')));
const WEB = path.join(ROOT, 'tools', 'web_public');
// written by the publish step, not in the repo (checked on the live site 12-26: all there), or only ever on the owner's PC (my_leads)
// kalshi.json + money/scoreboard.json: optional files of his own hosts; without them the page says so (olympus/quiet-net.js, ledger.js `own`)
const BUILT = /^\/(home\.json|money\/(truth|scoreboard)\.json|kalshi\/kit\.json|kalshi\.json|agency\/my_leads\.json)$/;
const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp',
  png: 'image/png', jpg: 'image/jpeg', mp4: 'video/mp4', woff2: 'font/woff2', webmanifest: 'application/manifest+json', ico: 'image/x-icon', txt: 'text/plain', csv: 'text/csv', mp3: 'audio/mpeg' };

export function roomPages(web = WEB) {
  const src = fs.readFileSync(path.join(web, 'renaissance', 'rooms.js'), 'utf8');
  const out = [];
  for (const m of src.matchAll(/"href":\s*"([^"]+)"/g)) {
    if (/^[a-z]+:/i.test(m[1])) continue;
    let p = path.posix.normalize(path.posix.join('renaissance', m[1].replace(/[?#].*$/, '')));
    if (p.endsWith('/') || !path.posix.extname(p)) p = path.posix.join(p, 'index.html');
    if (!out.includes(p)) out.push(p);
  }
  return out;
}

function serve() {
  const srv = http.createServer((q, r) => {
    let p; try { p = decodeURIComponent(new URL(q.url, 'http://x').pathname); } catch (e) { r.writeHead(400); return r.end(); }
    let f = path.join(WEB, p);
    if (!f.startsWith(WEB)) { r.writeHead(403); return r.end(); }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
    if (!fs.existsSync(f)) { r.writeHead(404); return r.end('no'); }
    r.writeHead(200, { 'content-type': TYPES[path.extname(f).slice(1)] || 'application/octet-stream', 'cache-control': 'no-store' });
    fs.createReadStream(f).pipe(r);
  });
  return new Promise((ok) => srv.listen(0, '127.0.0.1', () => ok(srv)));
}

const VIEWS = { phone: { viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true }, desk: { viewport: { width: 1440, height: 900 } } };

async function main() {
  const pages = arg('--pages') ? arg('--pages').split(',') : roomPages();
  const modes = has('--full') ? [['phone', 'dark'], ['phone', 'light'], ['desk', 'dark'], ['desk', 'light']] : [['phone', 'dark'], ['desk', 'light']];
  const shots = arg('--shots'); if (shots) fs.mkdirSync(shots, { recursive: true });
  const srv = await serve(), base = `http://127.0.0.1:${srv.address().port}/`, t0 = Date.now();
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--mute-audio'] });
  const jobs = pages.flatMap((p) => modes.map((m) => [p, ...m])), rows = [];
  async function one([page, view, theme]) {
    const row = { page, view, theme, bad: [] };
    const ctx = await b.newContext({ ...VIEWS[view], reducedMotion: 'reduce', serviceWorkers: 'block' });
    await ctx.addInitScript((t) => { try { localStorage.setItem('ren.theme', t); } catch (e) {} }, theme);
    await ctx.route((u) => !u.href.startsWith(base) && /^https?:/.test(u.protocol), (r) => (/ntfy\.sh/.test(r.request().url())
      ? r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{}' }) : r.abort()));
    const p = await ctx.newPage(), seen = new Set();
    const bad = (s) => { s = s.replaceAll(base, '/').slice(0, 220); if (!seen.has(s)) { seen.add(s); row.bad.push(s); } };
    p.on('pageerror', (e) => {
      const m = e.message.split('\n')[0];
      if (/'serviceWorker' property from 'Navigator'.*sandboxed/.test(m)) return;   // Playwright's own worker blocker inside a sandboxed preview frame, not the page
      bad('throws: ' + m);
    });
    p.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource|net::ERR|CORS policy|ERR_FAILED/.test(m.text())) bad('console: ' + m.text().split('\n')[0]); });
    p.on('response', (r) => { if (r.status() >= 400 && r.url().startsWith(base) && !/favicon\.ico/.test(r.url()) && !BUILT.test(new URL(r.url()).pathname)) bad(`missing file (${r.status()}): ${r.url().replace(/\?.*$/, '')}`); });
    try {
      await p.goto(base + page, { waitUntil: 'load', timeout: 30000 });
      await p.waitForTimeout(1500);
      const s = await p.evaluate(() => ({ over: Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0) - window.innerWidth,
        clip: [document.documentElement, document.body].some((e) => e && /hidden|clip/.test(getComputedStyle(e).overflowX)),
        text: (document.body ? document.body.innerText : '').trim().length, canvas: document.querySelectorAll('canvas,video,iframe').length, url: location.pathname }));
      Object.assign(row, { text: s.text, url: s.url });
      if (s.over > 1 && !s.clip) bad(`scrolls sideways by ${s.over}px`);
      if (s.text < 20 && !s.canvas) bad(`almost empty (${s.text} characters)`);
      if (shots) await p.screenshot({ path: path.join(shots, `${page.replace(/[^a-z0-9]+/gi, '_')}-${view}-${theme}.png`) });
    } catch (e) { bad('did not open: ' + e.message.split('\n')[0]); }
    await ctx.close(); rows.push(row);
  }
  await Promise.all(Array.from({ length: Number(arg('--jobs', 3)) }, async () => { while (jobs.length) await one(jobs.shift()); }));
  await b.close(); srv.close();
  rows.sort((x, y) => (x.page + x.view + x.theme).localeCompare(y.page + y.view + y.theme));
  if (arg('--out')) fs.writeFileSync(arg('--out'), JSON.stringify(rows, null, 1));
  const red = rows.filter((r) => r.bad.length);
  for (const r of red) console.log(`[RED] ${r.page} ${r.view} ${r.theme}: ${r.bad.join(' | ')}`);
  console.log(`quality sweep: ${rows.length - red.length}/${rows.length} page views clean (${pages.length} pages, ${Math.round((Date.now() - t0) / 1000)} s)`);
  process.exit(red.length ? 1 : 0);
}
main();
