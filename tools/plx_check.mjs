/* Checks one planner part in the workshop (tools/web_public/renaissance/plx/dev.html) and takes its pictures.
 *   node tools/plx_check.mjs focus                 phone + desktop, dark + light, full + empty, each place and its page
 *   node tools/plx_check.mjs focus --out DIR --now 2026-12-26T09:30 --quick (phone only)
 * Prints every fault (taps under 44 px, text under 13 px, contrast, names, sideways scroll, errors, slow mounts). Exit 1 when there is one.
 * No network: every request off the local port is refused. */
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import os from 'os'; import { fileURLToPath } from 'url';
const { chromium } = createRequire('/opt/')('playwright');
const arg = process.argv.slice(2), opt = (n, d) => { const i = arg.indexOf('--' + n); return i < 0 ? d : arg[i + 1]; }, id = arg[0] && !arg[0].startsWith('--') ? arg[0] : 'sample';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), 'web_public'), out = path.resolve(opt('out', path.join(os.tmpdir(), 'plx-' + id.replace(/[^a-z0-9-]/g, '_')))), now = opt('now', '');
fs.mkdirSync(out, { recursive: true });
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.mp4': 'video/mp4' };
const srv = http.createServer((q, r) => { const f = path.normalize(path.join(root, decodeURIComponent(q.url.split('?')[0]))); if (!f.startsWith(root) || !fs.existsSync(f) || !fs.statSync(f).isFile()) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); fs.createReadStream(f).pipe(r); });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`;
const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
const SCREENS = [['phone', 402, 874]].concat(arg.includes('--quick') ? [] : [['desk', 1440, 900]]);
async function shot(name, w, ht, theme, data) {
  const c = await br.newContext({ viewport: { width: w, height: ht }, deviceScaleFactor: 2, isMobile: w < 600, hasTouch: w < 600, timezoneId: 'America/New_York' }), said = [];
  await c.route('**/*', (r) => (r.request().url().startsWith(base) ? r.continue() : r.abort())); const p = await c.newPage();
  p.on('pageerror', (e) => said.push('page error: ' + e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/ERR_FAILED/.test(m.text())) said.push('console: ' + m.text()); });
  const go = async (hash, tag) => {
    await p.goto(`${base}/renaissance/plx/dev.html?m=${id}&panel=0&theme=${theme}&data=${data}${now ? '&now=' + now : ''}&r=${tag}${hash}`);
    await p.waitForFunction(() => window.PLX_READY && window.PLX_READY(), null, { timeout: 12000 }).catch(() => said.push('it was not ready after 12 s')); await p.waitForTimeout(500);
    const f = path.join(out, `${name}-${theme}-${data}-${tag}.png`); await p.screenshot({ path: f, fullPage: true });
    const L = (await p.evaluate(() => window.PLX_CHECK().map((x) => x.t))).concat(said.splice(0)); bad += L.length;
    console.log(`${L.length ? 'FAULTS' : 'ok    '} ${path.basename(f)}`); [...new Set(L)].slice(0, 25).forEach((t) => console.log('   - ' + t));
  };
  await go('#daily', 'daily'); const P = await p.evaluate(() => window.OlyPlx.parts()), at = new Set(P.flatMap((x) => x.slots.map((s) => s.split('-')[0])));
  if (!at.has('today')) fs.rmSync(path.join(out, `${name}-${theme}-${data}-daily.png`), { force: true });
  for (const [k, h] of [['week', 'weekly'], ['goals', 'goals'], ['later', 'tasks'], ['more', 'more']]) if (at.has(k)) await go('#' + h, h);
  for (const x of P) if (x.page) await go('#x/' + x.id, 'page-' + x.id);
  await c.close();
}
const jobs = []; for (const [n, w, ht] of SCREENS) for (const th of ['dark', 'light']) for (const d of ['normal', 'empty']) jobs.push([n, w, ht, th, d]);
await Promise.all([0, 1].map(async () => { while (jobs.length) await shot(...jobs.shift()); }));
await br.close(); srv.close(); console.log(`\n${bad ? bad + ' faults' : 'No faults'}. Pictures: ${out}`); process.exit(bad ? 1 : 0);
