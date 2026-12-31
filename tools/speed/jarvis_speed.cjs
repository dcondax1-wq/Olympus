/* Where JARVIS's time goes, on the real page (renaissance/more.html), in under a minute.
 *   node tools/speed/jarvis_speed.cjs [--root DIR] [--net 4g|fast|off] [--cpu N] [--ask all|none|"a question"] [--gl on|off] [--visits 2] [--early "a question"] [--real] [--limit 100] [--json FILE]
 * It serves the site itself (compressed like the real host), opens the page as a phone and prints:
 *   start      the page can answer / the engine is there / it is mounted; files and KB over the air; main-thread blocks over 50 ms
 *   questions  for each: first sign on the screen, the whole answer, every file it waited for, the longest block of the picture
 * --net   4g = 60 ms a request, 12 Mbit/s; fast = none (default: only this machine)      --cpu 4 = four times slower than this machine
 * --gl off   the reactor is not drawn. This machine has no graphics chip, so drawing it costs most of the processor (a phone's chip does it aside): off shows JARVIS's own time, on the worst case
 * --plane     no signal at all before the questions: the page is opened again from the phone alone
 * --far hang  outside hosts take the question and never answer (a bad signal): the worst case for a question
 * --real  outside hosts are really asked; without it they fail at once, so two runs can be compared
 * Compare two versions with --root (a git worktree of the old one). Seconds depend on the machine: only the same machine compares. */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib'), os = require('os');
const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i < 0 ? d : process.argv[i + 1] && !process.argv[i + 1].startsWith('--') ? process.argv[i + 1] : true; };
const ROOT = path.join(path.resolve(arg('root', path.join(__dirname, '../..'))), 'tools/web_public'), CPU = +arg('cpu', 1), NET = arg('net', 'fast'), REAL = !!arg('real', false), FAR = arg('far', 'off'), ASK = arg('ask', 'all'), VISITS = +arg('visits', 2), EARLY = arg('early', '');
const QUESTIONS = ['Hey Jarvis, you up?', 'How are my accounts?', 'How did I do this month?', 'What did I miss today?', 'Run me through tomorrow', 'How is ATLAS doing?', 'Show my tasks', 'Add a task: call the printer tomorrow at 3',
  'What time is it in Tokyo?', 'What is 18 percent of 2400?', 'Why did I lose the last 12 trades?', 'What was my best day?', 'How far am I from a payout?', 'What are my rules?', 'When does the market open?', 'Is the bot running?',
  'What should I do right now?', 'Give me my briefing', 'What is on my calendar tomorrow?', 'How much have I spent on evals?', 'Remember that Maya prefers green', 'What do you remember about Maya?', 'Open the money page', 'How are you feeling tonight?', 'What is my win rate?'];
const T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.zip': 'application/zip', '.py': 'text/x-python', '.webmanifest': 'application/manifest+json' };
const packed = new Map(), wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
function serve(q, r, hits) {
  let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u);
  if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; hits.push({ u, b: 0, miss: true }); return r.end(); }
  const ext = path.extname(f), squeeze = /\.(html|m?js|json|css|svg|wasm|py)$/.test(f) && /gzip/.test(q.headers['accept-encoding'] || ''), key = f + squeeze; let b = packed.get(key); if (!b) { b = fs.readFileSync(f); if (squeeze) b = zlib.gzipSync(b, { level: 6 }); packed.set(key, b); }
  const tag = `"${b.length}-${fs.statSync(f).mtimeMs}"`; r.setHeader('ETag', tag); r.setHeader('Cache-Control', 'max-age=600'); r.setHeader('Content-Type', T[ext] || 'application/octet-stream');
  if (q.headers['if-none-match'] === tag) { r.statusCode = 304; hits.push({ u, b: 0 }); return r.end(); }
  if (squeeze) r.setHeader('Content-Encoding', 'gzip'); r.setHeader('Content-Length', b.length); hits.push({ u, b: b.length }); r.end(b);
}
const INIT = () => { window.__t = {}; window.__long = []; const t0 = performance.timeOrigin; try { new PerformanceObserver((l) => l.getEntries().forEach((e) => window.__long.push([Math.round(e.startTime), Math.round(e.duration)]))).observe({ type: 'longtask', buffered: true }); } catch (e) { /* older */ }
  const seen = (k) => { if (!window.__t[k]) window.__t[k] = Math.round(performance.now()); }; addEventListener('jarvis:smart', () => seen('smart')); addEventListener('olympus:os', () => seen('engine')); addEventListener('olympus:load', (e) => { seen('begun'); if (e.detail && e.detail.up) window.__t.how = [e.detail.ms, e.detail.from, JSON.stringify(e.detail.laps || {})].join(' '); });
  const E = localStorage.getItem('speed.early'); if (E) { const go = async () => { if (window.__early) return; const t = performance.now(); window.__early = {}; const r = await window.JARVIS_SMART.ask(E); window.__early = { asked: Math.round(t), ms: Math.round(performance.now() - t), text: String(r && r.text || '').slice(0, 90) }; }; addEventListener('jarvis:smart', go); }
  const tick = setInterval(() => { if (window.JARVIS_SMART) seen('smart'); if (window.OS) seen('engine'); if (window.JARVIS_SMART && window.JARVIS_SMART.plus) { seen('mounted'); clearInterval(tick); } }, 20); };
const LIMIT = setTimeout(() => { console.log('STOPPED: over the time limit'); process.exit(2); }, +arg('limit', 100) * 1000);
(async () => {
  const hits = [], srv = http.createServer((q, r) => serve(q, r, hits)); await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}`, dir = fs.mkdtempSync(path.join(os.tmpdir(), 'jspeed-')), out = { visits: [], questions: [] };
  const c = await chromium.launchPersistentContext(dir, { args: arg('gl', 'on') === 'off' ? ['--disable-gpu', '--disable-3d-apis'] : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'], viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, timezoneId: 'America/New_York' });
  if (!REAL) await c.route((u) => u.hostname !== '127.0.0.1', (q) => { if (FAR !== 'hang') return q.abort(); setTimeout(() => q.abort().catch(() => 0), 20000); }); await c.addInitScript(INIT); const far = []; c.on('request', (q) => { if (!q.url().startsWith(base)) far.push(q.url().slice(0, 160)); });
  const slow = async (p) => { const d = await c.newCDPSession(p); if (CPU > 1) await d.send('Emulation.setCPUThrottlingRate', { rate: CPU }); if (NET === '4g') { await d.send('Network.enable'); await d.send('Network.emulateNetworkConditions', { offline: false, latency: 60, downloadThroughput: 12e6 / 8, uploadThroughput: 5e6 / 8 }); } return d; };
  let p;
  for (let i = 0; i < VISITS; i++) {
    p = await c.newPage(); await slow(p); if (i === 0 && EARLY) { await p.goto(base + '/robots.txt').catch(() => 0); await p.evaluate((x) => localStorage.setItem('speed.early', x), EARLY); } const n0 = hits.length; await p.goto(base + '/renaissance/more.html', { waitUntil: 'commit' }); const up = await p.waitForFunction(() => window.__t.mounted, null, { timeout: 45000 }).then(() => true, () => false);
    const ans = hits.slice(n0); await wait(1500); const L = hits.slice(n0), t = await p.evaluate(() => ({ ...window.__t, long: window.__long, paint: Math.round((performance.getEntriesByName('first-contentful-paint')[0] || {}).startTime || 0), heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : 0, res: performance.getEntriesByType('resource').map((r) => [r.name.replace(location.origin, '').split('?')[0], Math.round(r.startTime), Math.round(r.responseEnd)]) }));
    const before = t.res.filter((r) => r[1] < t.smart), v = { visit: i + 1, up, paint: t.paint, smart: t.smart, engine: t.engine, mounted: t.mounted, files: L.length, kb: Math.round(L.reduce((a, x) => a + x.b, 0) / 1024), filesBeforeAnswer: before.length, long: t.long.filter((x) => x[1] > 50), heap: t.heap, big: L.slice().sort((a, b) => b.b - a.b).slice(0, 12).map((x) => `${x.u} ${Math.round(x.b / 1024)}`), twice: [...L.reduce((m, x) => m.set(x.u, (m.get(x.u) || 0) + 1), new Map())].filter((x) => x[1] > 1).map((x) => x.join(' x')), res: t.res }; out.visits.push(v);
    console.log(`visit ${i + 1}: paint ${v.paint} ms, can answer ${v.smart} ms (${v.filesBeforeAnswer} files), engine ${v.engine} ms, mounted ${v.mounted} ms (begun ${t.begun} ms, took ${t.how}) | ${v.files} files, ${v.kb} KB | blocks > 50 ms: ${v.long.length}, worst ${Math.max(0, ...v.long.map((x) => x[1]))} ms, sum ${v.long.reduce((a, x) => a + x[1], 0)} ms | heap ${v.heap} MB`);
    if (EARLY) console.log('   asked at once:', JSON.stringify(await p.evaluate(async () => { for (let k = 0; k < 100 && !(window.__early || {}).ms; k++) await new Promise((r) => setTimeout(r, 100)); return window.__early; })));
    if (i === 0) await p.waitForFunction(() => { try { return localStorage.getItem('jarvis.engine') === '1'; } catch (e) { return true; } }, null, { timeout: 5000 }).catch(() => 0);      // the engine's picture is on the phone: the next visit is a true second one
    if (i === 0) await Promise.race([p.evaluate(async () => { await navigator.serviceWorker.register('/sw.js', { scope: '/' }); await navigator.serviceWorker.ready; }).catch(() => 0), wait(5000)]); if (i < VISITS - 1) { await wait(1500); await p.close(); }
  }
  if (arg('plane', false)) {
    await wait(9000); await p.evaluate(() => window.JREADY && window.JREADY.ready).catch(() => 0); await c.setOffline(true); srv.closeAllConnections(); srv.close(); const t = Date.now(); await p.reload({ waitUntil: 'commit' }).catch((e) => console.log('   the page itself did not open:', String(e).slice(0, 90)));
    await p.waitForFunction(() => window.__t && window.__t.mounted, null, { timeout: 30000 }).then(() => p.evaluate(() => ({ ...window.__t })), () => p.evaluate(() => ({ ...window.__t }))).then((x) => console.log(`in a plane: can answer ${x.smart} ms, engine ${x.engine} ms, mounted ${x.mounted} ms (${Date.now() - t} ms by the clock)`));
  }
  const Q = ASK === 'none' ? [] : ASK === 'all' ? QUESTIONS : [String(ASK)];
  for (const q of Q) {
    const n0 = hits.length, f0 = far.length, r = await Promise.race([p.evaluate(async (x) => {
      const t = performance.now(), steps = [], g = (e) => steps.push([Math.round(performance.now() - t), (e.detail || {}).text || '']); addEventListener('jarvis:step', g); addEventListener('jarvis:words', g); const n = performance.getEntriesByType('resource').length, l = window.__long.length;
      let r; try { r = await window.JARVIS_SMART.ask(x); } catch (e) { r = { text: 'ERROR ' + e }; } const ms = Math.round(performance.now() - t); removeEventListener('jarvis:step', g); removeEventListener('jarvis:words', g); await new Promise((ok) => setTimeout(ok, 60));
      return { ms, first: steps.length ? steps[0][0] : ms, steps: steps.slice(0, 8), text: String(r && r.text || '').slice(0, 300), intent: r && r.intent, from: r && r.from, res: performance.getEntriesByType('resource').slice(n).map((e) => [e.name.replace(location.origin, '').slice(0, 90), Math.round(e.startTime - t), Math.round(e.responseEnd - t)]), long: window.__long.slice(l).map((e) => e[1]) };
    }, q), wait(12000).then(() => ({ ms: 12000, first: 0, steps: [], text: 'NO ANSWER IN 12 s', res: [], long: [] }))]);
    r.q = q; r.far = far.slice(f0); r.hits = hits.slice(n0).map((x) => x.u); out.questions.push(r);
    console.log(`${String(r.ms).padStart(6)} ms  first ${String(r.first).padStart(5)}  block ${String(Math.max(0, ...r.long)).padStart(4)}  files ${r.res.length} far ${r.far.length}  ${q}  ->  [${r.intent}] ${r.text.replace(/\s+/g, ' ').slice(0, 90)}`);
  }
  if (Q.length > 1) { const s = out.questions.map((x) => x.ms).sort((a, b) => a - b); console.log(`questions: middle ${s[s.length >> 1]} ms, slowest ${s[s.length - 1]} ms, over 500 ms: ${s.filter((x) => x > 500).length} of ${s.length}`); out.heapAfter = await p.evaluate(() => (performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : 0)); console.log(`heap after the questions: ${out.heapAfter} MB`); }
  if (arg('json')) fs.writeFileSync(arg('json'), JSON.stringify(out, null, 1)); clearTimeout(LIMIT); await c.close(); srv.close(); fs.rmSync(dir, { recursive: true, force: true });
})().catch((e) => { console.log('FAIL', e); process.exit(1); });
