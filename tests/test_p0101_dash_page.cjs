/* DASH in a real browser (2027-01-01): the hidden reader (jarvis/dash/reader.js) and the ear (jarvis/extra/dash.js), then the real JARVIS page.
 *   NODE_PATH=$(npm root -g) node tests/test_p0101_dash_page.cjs          about 40 seconds, no outside host, nothing of his is printed */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', 'tools', 'web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
let ok = 0, bad = 0; const t = (name, v, more) => { if (v) { ok++; console.log('ok   ' + name); } else { bad++; console.log('FAIL ' + name + (more === undefined ? '' : ' :: ' + JSON.stringify(more).slice(0, 400))); } };
(async () => {
  const writes = []; const srv = http.createServer((q, r) => { if (q.method !== 'GET' && q.method !== 'HEAD') writes.push(q.method + ' ' + q.url); let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); r.setHeader('Last-Modified', fs.statSync(f).mtime.toUTCString()); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}/`, b = await chromium.launch();
  const open = async () => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, hasTouch: true, timezoneId: 'America/New_York', serviceWorkers: 'block' }), away = []; await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => { away.push(q.request().url()); return q.abort(); }); const p = await c.newPage(), errs = []; p.on('pageerror', (e) => errs.push(String(e).slice(0, 200))); return { c, p, away, errs }; };

  const reader = async () => {
    const { c, p, away } = await open(); await p.goto(base + 'jarvis/shortcuts.html'); await p.waitForFunction(() => localStorage.getItem('jarvis.siri.v1'), null, { timeout: 15000 }).catch(() => {});          // this page writes its own code once; on a busy machine that came after the list below and was taken for a trace of the reader
    const keys = () => p.evaluate(() => Object.keys(localStorage).sort().join()), had = await keys();
    const read = (x) => p.evaluate(async (y) => { const m = await import('/jarvis/dash/reader.js'); const r = await m.readLive(y, { ms: 12000 }); return { ok: r.ok, lead: r.lead, title: r.title, n: r.numbers.length, labels: r.numbers.slice(0, 30).map((z) => z.label + ' = ' + z.value), at: r.at, ms: r.ms, files: r.files.length }; }, x);
    const shown = async (x, sel) => { const q = await c.newPage(); await q.setViewportSize({ width: 1180, height: 900 }); await q.goto(base + x + '?peek=1&still=1&oly-tier=off'); await q.waitForFunction(() => window.HUB && window.HUB.ready, null, { timeout: 20000 }); await q.waitForTimeout(700); const v = await q.evaluate((s) => document.querySelector(s).innerText.replace(/\s+/g, ' ').trim(), sel); await q.close(); return v; };
    for (const h of ['rates', 'vol', 'gamma']) { const x = `renaissance/hubs/${h}.html`, [r, v] = await Promise.all([read(x), shown(x, '.hub-one')]); t(`${h}: he reads the takeaway that stands on the page`, r.ok && r.lead.length > 20 && v.includes(r.lead.slice(0, 40)), [r.lead, v]); t(`${h}: the time of its numbers is known`, r.at > Date.parse('2026-11-01') && r.at < Date.now() + 864e5 && r.files > 0, r.at); }
    const s = await read('renaissance/hubs/stress.html'); t('no broken caption among the numbers', !s.labels.some((l) => /undefined|^of \d|, days = \d$|…/.test(l)), s.labels);
    const pv = await read('renaissance/mffu.html'); t('a page that is no hub is read too', pv.ok && pv.n > 1, pv.title);
    const gone = await read('renaissance/hubs/no-such-page.html'); t('a page that is not there gives no numbers', !gone.ok || gone.n === 0, gone);
    t('reading leaves no trace in his storage', (await keys()) === had, [had, await keys()]); t('no frame is left behind', await p.evaluate(() => document.querySelectorAll('iframe').length) === 0);
    t('a foreign address is refused', await p.evaluate(async () => { const m = await import('/jarvis/dash/reader.js'); return m.readLive('https://example.com/', { ms: 500 }).then(() => false, () => true); }));
    t('reading sends nothing', writes.length === 0, writes); t('reading asks no AI', !away.some((u) => /groq|openrouter|generativelanguage|anthropic/.test(u)), away.length); await c.close();
  };

  const ear = async () => {
    const { c, p } = await open(); await p.goto(base + 'jarvis/shortcuts.html');
    await p.evaluate(async () => { window.JHANDS = { got: [], add(x) { this.got.push(x); return true; } }; window.JLIVE_TALK = { on: true }; const m = await import('/jarvis/extra/dash.js'); window.D = m.create({ ask: async () => null }); await window.JDASH.load(); });
    const hear = (x) => p.evaluate(async (y) => { const t0 = performance.now(), r = await window.D.hear(y, {}); return r ? { ...r, ms: performance.now() - t0, visual: r.visual ? r.visual.kind : '', open: r.openRequest ? r.openRequest.href : '' } : null; }, x);
    const tools = await p.evaluate(() => window.JHANDS.got.map((x) => [x.name, !!x.private, typeof x.run])); t('seven tools stand in the one list', tools.length === 7 && tools.every((x) => x[2] === 'function'), tools); t('his own pages are a private tool', tools.filter((x) => x[1]).map((x) => x[0]).sort().join() === 'compare_accounts,read_my_page', tools);
    let r = await hear('what does the gamma page say'); t('read: the takeaway, where from, a door', r && r.intent === 'dash_read' && /Gamma field, /.test(r.from) && /hubs\/gamma/.test(r.links[0].href) && !r.private, r);
    r = await hear('how old is that'); t('how old is that', r && /^The numbers on Gamma field are from /.test(r.text), r);
    r = await hear('compare the mood and the stress page'); t('compare: both pages, both times', r && r.intent === 'dash_compare' && /Market mood:[\s\S]*Stress:/.test(r.text) && r.from.split('|').length === 2, r);
    r = await hear('compare my accounts'); t('accounts: a table, private', r && r.private && r.visual === 'table', r && r.intent);
    r = await hear('which page shows margin debt'); t('which page', r && /^Borrowed money/.test(r.text), r);
    r = await hear('open it'); t('open it: the page just named', r && /hubs\/margin/.test(r.open), r);
    r = await hear('which page shows penguins'); t('nothing found is said so', r && r.intent === 'dash_none', r);
    const s = await p.evaluate(() => { const Q = ['margin debt', 'bitcoin weekend', 'payout', 'jobs', 'insiders', 'chips', 'volatility', 'leads', 'rate cut', 'overnight gap']; const t0 = performance.now(); let n = 0; for (const q of Q) n += window.JDASH.search(q, 6).length > 0; return { n, ms: performance.now() - t0 }; }); t(`ten searches over every page in ${Math.round(s.ms)} ms`, s.n === 10 && s.ms < 1000, s);
    r = await p.evaluate(async () => { const x = window.JHANDS.got.find((y) => y.name === 'read_dashboard'); return x.run({ page: 'mffu center' }, {}); }); t('the open tool refuses his own page', r && r.ok === false && /read_my_page/.test(r.text), r); await c.close();
  };

  const real = async () => {
    const { c, p, errs, away } = await open(); await p.goto(base + 'renaissance/more.html'); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus && window.JDASH, null, { timeout: 60000, polling: 200 }); await p.evaluate(() => window.JDASH.load());
    const ask = async (x) => { const q = p.locator('#q'), was = await p.evaluate(() => document.getElementById('ansa').textContent); await q.fill(x); await q.press('Enter'); await p.waitForFunction((w) => { const a = document.getElementById('ans'), e = document.getElementById('ansa').textContent; return e && e !== w && a.dataset.busy !== '1'; }, was, { timeout: 30000, polling: 150 }).catch(() => 0); await p.waitForTimeout(500); return p.evaluate(() => document.getElementById('ansa').textContent.replace(/\s+/g, ' ')); };
    const n0 = away.length; let a = await ask('what does the rates page say'); t('on his screen: he reads the rates page', /Fed decision|yield/i.test(a), a); a = await ask('compare my accounts'); t('on his screen: his accounts side by side', /room/.test(a) && /\$/.test(a), a.slice(0, 60)); t('his accounts go to no AI', !away.slice(n0).some((u) => /groq|openrouter|generativelanguage|anthropic/.test(u)), away.length - n0);
    a = await ask('how stressed is credit right now'); t('on his screen: a market question without a page name', /stress/i.test(a) && !/heavy/i.test(a), a.slice(0, 120));
    a = await ask('search everything for bitcoin'); t('on his screen: one search over everything', /pages?/.test(a) && /Bitcoin clock|Crypto pulse/.test(a), a.slice(0, 160));
    await p.locator('#q').fill('open the yield curve page'); await p.locator('#q').press('Enter'); await p.waitForURL(/hubs\/rates/, { timeout: 20000 }).catch(() => 0); t('on his screen: open goes there by itself', /hubs\/rates/.test(p.url()), p.url().replace(base, '')); t('no page error', errs.length === 0, errs.slice(0, 3)); await c.close();
  };
  for (const r of await Promise.allSettled([reader(), ear(), real()])) if (r.status === 'rejected') t('a part did not finish', false, String(r.reason).slice(0, 300));
  await b.close(); srv.close(); console.log(`${ok} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
