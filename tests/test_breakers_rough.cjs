/* ROUGH CONDITIONS (BREAKERS, 2026-12-31): a slow phone, no signal, the app killed halfway, two talks at once, storage full. The real page and the engine inside it.
 *   node tests/test_breakers_rough.cjs [slow|offline|killed|two|full] [--show]
 * The one rule: what he was told is saved is there next time, or he is told it is not. */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.join(__dirname, '../tools/web_public'), SHOW = process.argv.includes('--show'), only = process.argv.slice(2).filter((x) => !x.startsWith('--'));
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
let bad = 0, n = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok || more === undefined ? '' : ' | ' + JSON.stringify(more).slice(0, 700)}`); };
const FRUIT = ['mango', 'kiwi', 'papaya', 'guava', 'lychee', 'quince', 'apricot', 'nectarine', 'persimmon', 'tamarind', 'mulberry', 'plantain'];
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, dirs = [];
  const phone = async (dir) => { if (!dir) { dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rough-')); dirs.push(dir); }
    const c = await chromium.launchPersistentContext(dir, { viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, serviceWorkers: 'block', args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
    await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => q.abort()); await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); }); return { c, dir }; };
  const open = async (c, p) => { p = p || await c.newPage(); const t = Date.now(); await p.goto(base + '/renaissance/more.html', { timeout: 120000 }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 120000, polling: 100 }); return { p, up: Date.now() - t }; };
  const ask = (p, q, ms = 20000) => Promise.race([p.evaluate(async (x) => { const t = performance.now(); try { const r = (await window.JARVIS_SMART.ask(x)) || {}; return { ms: Math.round(performance.now() - t), text: String(r.text || '') }; } catch (e) { return { ms: 0, text: 'ERROR ' + e.message }; } }, q), new Promise((f) => setTimeout(() => f({ ms, text: 'NO ANSWER' }), ms))]);
  const titles = (p) => p.evaluate(async () => { const r = await window.OS.get('sync'); return r.records.filter((x) => !x.gone && ['task', 'memory'].includes(x.kind)).map((x) => String(x.data.title || x.data.text || JSON.stringify(x.data))).join(' | ').toLowerCase(); });
  const QUICK = ['add a task water the basil', 'what time is it', 'show my tasks', 'whats 40 times 3', 'remember that the shed code is 4412', 'whats the shed code', 'set a timer for 5 minutes', 'what do i have tomorrow', 'add milk to my grocery list', 'whats on my grocery list'];
  const run = async (name, f) => { if (only.length && !only.includes(name)) return; try { await f(); } catch (e) { is(`${name}: ran to the end`, false, String(e).slice(0, 300)); } };

  await run('slow', async () => {
    const { c } = await phone(), p = await c.newPage(), cdp = await c.newCDPSession(p); await open(c, p); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 6 });
    const { up } = await open(c, p); const R = []; for (const q of QUICK) R.push({ q, ...(await ask(p, q, 30000)) });
    const slow = R.filter((x) => x.ms > 3000 || /^(NO ANSWER|ERROR)/.test(x.text)), ms = R.map((x) => x.ms).sort((a, b) => a - b);
    console.log(`   6 times slower processor: second open ${(up / 1000).toFixed(1)} s, answers middle ${ms[5]} ms, worst ${ms[9]} ms`);
    is('slow phone: ready again within 30 s', up < 30000, up); is('slow phone: every everyday answer within 3 s', !slow.length, slow.map((x) => [x.q, x.ms])); await c.close();
  });

  await run('offline', async () => {
    const { c, dir } = await phone(), { p } = await open(c); await p.waitForTimeout(2500); await c.setOffline(true);
    const R = []; for (const q of [...QUICK, 'what do i remember about the shed', 'who am i meeting friday', 'add a task sweep the porch', 'how much is 15 percent of 280']) R.push({ q, ...(await ask(p, q)) });
    const hung = R.filter((x) => /^(NO ANSWER|ERROR)/.test(x.text) || !x.text.trim()), blame = R.filter((x) => /no signal|no internet|offline|could not reach/i.test(x.text));
    is('no signal: everything is answered', !hung.length, hung); is('no signal: his own things never blame the signal', !blame.length, blame.map((x) => [x.q, x.text.slice(0, 80)]));
    const weather = await ask(p, 'whats the weather in Austin'); is('no signal: the weather says in words that it cannot be read', /signal|internet|offline|reach|connect/i.test(weather.text), weather.text.slice(0, 200));
    await p.waitForTimeout(1500); await c.close(); const B = await phone(dir), r = await open(B.c), T2 = await titles(r.p); is('no signal: what he added is there after closing', /basil/.test(T2) && /porch/.test(T2), T2.slice(0, 300)); await B.c.close();
  });

  await run('killed', async () => {
    let { c, dir } = await phone(), { p } = await open(c); const told = [], lost = [], waits = [0, 0, 50, 120, 200, 400];
    for (let k = 0; k < waits.length; k++) {
      const r = await ask(p, `add a task buy ${FRUIT[k]}`); if (/added|saved|got it|noted/i.test(r.text)) told.push({ f: FRUIT[k], wait: waits[k] });
      await p.waitForTimeout(waits[k]); await c.close(); ({ c } = await phone(dir)); ({ p } = await open(c));
      const T2 = await titles(p); for (const x of told) if (!T2.includes(x.f) && !lost.some((y) => y.f === x.f)) lost.push(x);
    }
    console.log(`   killed ${waits.length} times right after "added": told ${told.length}, lost ${lost.length} ${lost.map((x) => `${x.f} (killed ${x.wait} ms after)`).join(', ')}`);
    is('killed: nothing he was told is added gets lost, even killed at once', told.length >= 4 && !lost.length, { told: told.length, lost });
    ask(p, 'add a task buy a long list of things for the garden shed').catch(() => 0); await p.waitForTimeout(30); await c.close(); ({ c } = await phone(dir)); ({ p } = await open(c));      // killed in the middle of answering
    const r = await ask(p, 'show my tasks'); is('killed in the middle of a sentence: it opens and answers', !!r.text && !/^(NO ANSWER|ERROR)/.test(r.text) && !/broken|damaged|could not open/i.test(r.text), r.text.slice(0, 200)); await c.close();
  });

  await run('two', async () => {
    let { c, dir } = await phone(); const A = (await open(c)).p, B = (await open(c)).p, told = [];
    for (let k = 0; k < 8; k++) { const r = await ask(k % 2 ? B : A, `add a task buy ${FRUIT[k]}`); if (/added|saved|got it|noted/i.test(r.text)) told.push(FRUIT[k]); await A.waitForTimeout(700); }
    await A.waitForTimeout(2000); await c.close(); ({ c } = await phone(dir)); const p = (await open(c)).p, T2 = await titles(p), lost = told.filter((f) => !T2.includes(f));
    console.log(`   two talks at once: told ${told.length}, lost ${lost.length}`); is('two talks at once: both keep what they were told', told.length >= 6 && !lost.length, { told: told.length, lost }); await c.close();
  });

  await run('full', async () => {
    let { c, dir } = await phone(), { p } = await open(c); await ask(p, 'add a task buy mango'); await p.waitForTimeout(1500); await c.close();
    ({ c } = await phone(dir)); p = await c.newPage(); const cdp = await c.newCDPSession(p); await cdp.send('Storage.overrideQuotaForOrigin', { origin: base, quotaSize: 1 }); await open(c, p);      // full before the app opens its storage
    const notices = []; p.on('console', (m) => notices.push(m.text())); await p.evaluate(() => { window.__n = []; ['jarvis:notice', 'jarvis:words', 'jarvis:reply'].forEach((e) => addEventListener(e, (x) => window.__n.push(JSON.stringify(x.detail || '').slice(0, 300)))); });
    const said = []; for (const f of ['kiwi', 'papaya', 'guava']) { said.push((await ask(p, `add a task buy ${f}`)).text); await p.waitForTimeout(900); }
    const seen = await p.evaluate(() => window.__n.join(' ') + ' ' + document.body.innerText), warned = /(?:storage|space|room) (?:is )?(?:full|low)|no (?:more )?(?:room|space)|not (?:be )?saved|could not (?:be )?sav|cannot (?:save|keep)|will not (?:be )?(?:saved|kept)/i.test(said.join(' ') + ' ' + seen);
    await c.close(); ({ c } = await phone(dir)); ({ p } = await open(c)); const T2 = await titles(p), kept = ['kiwi', 'papaya', 'guava'].filter((f) => T2.includes(f)).length;
    console.log(`   storage full: said "${said[0].slice(0, 90)}", kept ${kept}/3, warned: ${warned}`); if (SHOW) console.log('  ', said, notices.slice(0, 6));
    is('storage full: what was saved before is still there', T2.includes('mango'), T2.slice(0, 200)); is('storage full: it is either kept or he is told it was not', kept === 3 || warned, { kept, warned, said: said[0].slice(0, 120) });
    const r = await ask(p, 'show my tasks'); is('storage full: it still opens and answers after', !!r.text && !/^(NO ANSWER|ERROR)/.test(r.text), r.text.slice(0, 160)); await c.close();
  });

  console.log(`${n - bad}/${n}`); srv.close(); for (const d of dirs) fs.rmSync(d, { recursive: true, force: true }); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
