// A picture for every data hub that has none yet (lane d-wall 12-26): opens the hub itself, hides its bars and words, saves renaissance/hubs/poster-<id>.jpg
// (720 x 794, the size hub_posters.py makes) for the wall, search and Flip through. A fresh browser holds nothing of his, so no picture can.
//   node tools/hubs/posters_missing.mjs              every hub page without a picture
//   node tools/hubs/posters_missing.mjs web,mood     these, again
// (other lanes on this machine: flock -w 900 /tmp/olympus_browser.lock node tools/hubs/posters_missing.mjs)
// then: python -X utf8 tools/hubs/wall_build.py --sync   (small copies + wall.json)
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url'; import { execSync } from 'node:child_process';
const WEB = path.join(path.dirname(path.dirname(path.dirname(fileURLToPath(import.meta.url)))), 'tools/web_public'), HUBS = path.join(WEB, 'renaissance/hubs');
const has = (i) => ['jpg', 'webp'].some((x) => fs.existsSync(path.join(HUBS, `poster-${i}.${x}`))), ask = (process.argv[2] || '').split(',').filter(Boolean);
const todo = fs.readdirSync(HUBS).filter((f) => f.endsWith('.html')).map((f) => f.slice(0, -5)).filter((i) => (ask.length ? ask.includes(i) : !has(i)));
if (!todo.length) { console.log('posters: every hub has one'); process.exit(0); }
let pw; try { pw = createRequire(import.meta.url)('playwright'); } catch { pw = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'); }
const T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', jpg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml' };
const srv = http.createServer((q, s) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(WEB)) return s.writeHead(403).end(); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); s.end(e ? '' : b); }); });
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const HIDE = '.hub-top,.hub-sheet,.hub-hint,.hub-fallback,.hub-tags,.hub-detail,.hub-sel,.cr-hud,.cr-say,.cr-sheet,.cr-fail,.jv-fab,.jarvis-fab,.hub-nav,nav.tabbar{display:none!important}.hub-stage::after{display:none!important}';
const br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
async function one(id) {
  const ctx = await br.newContext({ viewport: { width: 360, height: 640 }, deviceScaleFactor: 2, colorScheme: 'dark' }), p = await ctx.newPage();
  try {
    await p.goto(`http://127.0.0.1:${srv.address().port}/renaissance/hubs/${id}.html?intro=0&tier=full&oly-tier=full&poster=1&peek=1`); await p.addStyleTag({ content: HIDE });
    await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 25000 }); const err = await p.evaluate('HUB.error ? String(HUB.error) : ""'); if (err) throw new Error(err); await p.waitForTimeout(3500);
    const out = path.join(HUBS, `poster-${id}.jpg`), shot = await p.screenshot({ type: 'jpeg', quality: 72, clip: { x: 0, y: 60, width: 360, height: 397 } });
    if (shot.length < 9000) throw new Error('nothing drawn');                     // a black square is worse than its name on its colour
    fs.writeFileSync(out, shot); console.log(`poster ${id}: ${Math.round(shot.length / 1024)} KB`);
  } catch (e) { bad++; console.log(`poster ${id}: left out (${String(e.message || e).split('\n')[0]})`); } finally { await ctx.close(); }
}
const q = [...todo]; await Promise.all([0, 1].map(async () => { while (q.length) await one(q.shift()); }));   // two at a time: these scenes are heavy without a graphics card
await br.close(); srv.close(); process.exit(bad ? 1 : 0);
