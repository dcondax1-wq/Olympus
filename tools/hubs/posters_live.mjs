// The still picture of a hub, cut from the live phone page itself (lane looks-a, 12-29): the shared frame shows poster-<id>.jpg first and fades the 3D view
// in over it, so both must stand in the same place. This opens the hub as a 390 x 844 phone does, keeps the scale and the free room above the sheet, and only
// draws the scene wider, so the 720 x 794 picture has no bars on the wall and its middle is exactly what the phone shows.
//   node tools/hubs/posters_live.mjs engine,magnets        (then: python -X utf8 tools/hubs/wall_build.py --sync)
// A fresh browser holds nothing of his, so no picture can.
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url'; import { execSync } from 'node:child_process';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), WEB = path.join(ROOT, 'tools/web_public'), HUBS = path.join(WEB, 'renaissance/hubs'), ids = (process.argv[2] || '').split(',').filter(Boolean);
if (!ids.length) { console.log('which hubs? e.g. engine,magnets'); process.exit(1); }
let pw; try { pw = createRequire('/opt/node-tools/node_modules/x.js')('playwright'); } catch { pw = createRequire(path.join(execSync('npm root -g').toString().trim(), 'x.js'))('playwright'); }
const T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', jpg: 'image/jpeg', png: 'image/png', svg: 'image/svg+xml' };
// the runtime, told to fit the scene to a 390 wide phone however wide it draws, and to keep full sharpness
const cut = (s) => { for (const [a, b] of [['2 * f.w / (v.fw * k)', '2 * f.w / (390 * k)'], ['if (S.t < 4 ||', 'if (S.t < 1e9 ||']]) { if (!s.includes(a)) throw new Error('hubs.js changed: ' + a); s = s.replace(a, b); } return s; };
const srv = http.createServer((q, s) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(WEB)) return s.writeHead(403).end(); fs.readFile(f, (e, b) => { s.writeHead(e ? 404 : 200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); s.end(e ? '' : f.endsWith('/hubs/hubs.js') ? cut(b.toString()) : b); }); });
await new Promise((r) => srv.listen(0, '127.0.0.1', r));
const br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
async function one(id) {
  const ctx = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: 'dark' }), p = await ctx.newPage(), url = `http://127.0.0.1:${srv.address().port}/renaissance/hubs/${id}.html?intro=0&tier=full&oly-tier=full&peek=1`;
  try {
    const up = async () => { await p.goto(url); await p.waitForFunction('window.HUB && HUB.ready', null, { timeout: 40000 }); const e = await p.evaluate('HUB.error ? String(HUB.error) : ""'); if (e) throw new Error(e); };
    await up(); await p.waitForTimeout(600); const top = await p.evaluate('document.querySelector(".hub-card").getBoundingClientRect().top'), w = Math.round(top * 720 / 794);
    await p.setViewportSize({ width: Math.max(390, w), height: 844 });
    await p.addInitScript((t) => { const go = () => { const s = document.createElement('style'); s.textContent = `.hub-card{position:fixed!important;left:0!important;right:0!important;top:${t}px!important;bottom:0!important;height:auto!important;max-height:none!important;transform:none!important}.hub-top,.hub-sheet,.hub-tags,.hub-hint,.hub-detail,.hub-sel,.jarvis-fab,.jv-fab,#jarvis-any{visibility:hidden!important}.hub-sheet *{visibility:hidden!important}.hub-stage::after{display:none!important}`; document.head.append(s); }; document.head ? go() : addEventListener('DOMContentLoaded', go); }, top);
    await up(); await p.waitForTimeout(3500);
    const shot = await p.screenshot({ type: 'png', clip: { x: Math.max(0, (390 - w) / 2), y: 0, width: w, height: top } });
    const q = await ctx.newPage(); await q.goto('about:blank');
    const out = Buffer.from(await q.evaluate(async (b) => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'); c.width = 720; c.height = 794; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, 720, 794); return c.toDataURL('image/jpeg', 0.8).split(',')[1]; }, shot.toString('base64')), 'base64');
    if (out.length < 9000) throw new Error('nothing drawn');
    fs.writeFileSync(path.join(HUBS, `poster-${id}.jpg`), out); console.log(`poster ${id}: ${Math.round(out.length / 1024)} KB, ${w} x ${Math.round(top)}`);
  } catch (e) { bad++; console.log(`poster ${id}: left out (${String(e.message || e).split('\n')[0]})`); } finally { await ctx.close(); }
}
const todo = [...ids]; await Promise.all([0, 1].map(async () => { while (todo.length) await one(todo.shift()); }));
await br.close(); srv.close(); process.exit(bad ? 1 : 0);
