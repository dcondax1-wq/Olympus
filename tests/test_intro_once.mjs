// ONE INTRO PER APP OPEN (owner 2026-12-27: "if I go back, I don't want the intro to play ... it shouldn't pop up again until I close the app and go back in"):
//   node tests/test_intro_once.mjs [--old <folder with the files as they were>]
// A phone without the automation flag taps through the app as he does: Home, a room, back to Home, for the rooms that hide their address (Personal, Memory, the
// live chart), the old folders (hub/, jarvis/) and the plain ones; the Data film once, not after a hub, not after a second tap; every dashboard's film once.
// Then: a short look at another app = no film; 10+ minutes away = the film, and the dashboards' films may play once more.
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url'; import { execSync } from 'node:child_process';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(ROOT, 'tools/web_public'), OLD = process.argv.includes('--old') ? process.argv[process.argv.indexOf('--old') + 1] : '';
let bad = 0; const check = (n, ok, d) => { console.log(`[${ok ? 'PASS' : 'FAIL'}] ${n}${ok ? '' : '  ' + JSON.stringify(d)}`); if (!ok) bad++; };
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { try { pw = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'); } catch { console.log('SKIP: no playwright'); process.exit(0); } }
const type = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', jpg: 'image/jpeg', png: 'image/png', mp4: 'video/mp4', svg: 'image/svg+xml' };
const srv = http.createServer((q, s) => { const rel = decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'), o = OLD && path.join(OLD, rel), f = o && fs.existsSync(o) ? o : path.join(WEB, rel); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': type[f.split('.').pop()] || 'application/octet-stream' }); s.end(e ? '' : b); }); }).listen(0);
await new Promise((r) => srv.once('listening', r));
const base = `http://127.0.0.1:${srv.address().port}/`, br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
// the automation flag off, the hours movable, the film files not needed: a cover on screen = an intro that plays
const HUMAN = `Object.defineProperty(Navigator.prototype, 'webdriver', { configurable: true, get: () => false });
  (() => { const n = Date.now; Date.now = () => n() + (+localStorage.getItem('t.shift') || 0); window.__hid = false; Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid });
  if (window.top === window) addEventListener('DOMContentLoaded', () => { const look = () => { const f = document.getElementById('forge'), up = (f && !f.hidden) || document.querySelector('.oly-intro,.dt-intro'); if (up && !window.__saw) { window.__saw = 1; const k = 't.saw'; localStorage.setItem(k, (localStorage.getItem(k) || '') + location.pathname.split('/').pop() + ' '); } }; look(); new MutationObserver(look).observe(document.documentElement, { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden', 'class'] }); }); })()`;
const c = await br.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }); await c.addInitScript(HUMAN);
await c.route(/\.(mp4|m4a)(\?|$)/, (r) => r.abort()); const p = await c.newPage(); p.setDefaultTimeout(20000);
const saw = async () => { await p.waitForTimeout(900); const s = await p.evaluate(() => { const v = localStorage.getItem('t.saw') || ''; localStorage.removeItem('t.saw'); return v.trim(); }); return s; };
const tap = async (href) => { await p.evaluate((h) => { const a = document.createElement('a'); a.href = h; document.body.append(a); a.click(); }, base + href); await p.waitForLoadState('domcontentloaded'); return saw(); };   // a real link: the browser sends what the page allows
const back = async () => { await p.goBack({ waitUntil: 'domcontentloaded' }); return saw(); };
try {
  await p.goto(base + 'renaissance/home.html', { waitUntil: 'domcontentloaded' }); check('the app opens: the opening film plays', (await saw()) === 'home.html');
  for (const [page, name] of [['renaissance/personal.html', 'Personal'], ['renaissance/memory.html', 'Memory'], ['renaissance/livechart.html', 'the live chart'], ['hub/manual.html', 'the manual (hub/)'], ['jarvis/shortcuts.html', 'the shortcuts (jarvis/)'], ['nq/market.html', 'Market Brain'], ['renaissance/bots.html', 'the bots']]) {
    const a = await tap(page), b = await tap('renaissance/home.html'), d = await back(); await p.goForward({ waitUntil: 'domcontentloaded' }); const e = await saw();
    check(`Home, ${name}, Home, back, forward: no film`, !a && !b && !d && !e, [a, b, d, e]);
  }
  check('Data, first tap: its film', (await tap('renaissance/data.html')) === 'data.html');
  check('a hub, then its Back: no film', !(await tap('renaissance/hubs/terrain.html')) && !(await tap('renaissance/data.html')));
  check('a hub, then the phone\'s back: no film', !(await tap('renaissance/hubs/vol.html')) && !(await back()));
  check('Home, then Data again: no film', !(await tap('renaissance/home.html')) && !(await tap('renaissance/data.html')));
  const first = [], again = []; for (const r of ['trading', 'planner', 'money', 'agency', 'more']) first.push(await tap(`renaissance/${r}.html`)); for (const r of ['trading', 'planner', 'money', 'agency', 'more', 'data']) again.push(await tap(`renaissance/${r}.html`));
  check('the other dashboards: each film on the first tap only', first.filter(Boolean).length >= 4 && again.every((x) => !x), [first, again]);
  await tap('renaissance/home.html');
  const away = (min) => p.evaluate((m) => { window.__saw = 0; window.__hid = true; document.dispatchEvent(new Event('visibilitychange')); localStorage.setItem('t.shift', String((+localStorage.getItem('t.shift') || 0) + m * 6e4)); window.__hid = false; document.dispatchEvent(new Event('visibilitychange')); }, min);
  await away(3); check('three minutes in another app: no film', !(await saw()));
  await away(11); check('eleven minutes away = a new open: the film', (await saw()) === 'home.html');
  await p.waitForTimeout(400); check('and the dashboards may play theirs once more', (await tap('renaissance/data.html')) === 'data.html' && !(await tap('renaissance/home.html')) && !(await tap('renaissance/data.html')));
} finally { await br.close(); srv.close(); }
console.log(bad ? `${bad} failed` : 'all ok'); process.exit(bad ? 1 : 0);
