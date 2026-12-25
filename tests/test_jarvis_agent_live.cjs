// The JARVIS tab with its AI brain in a real browser (owner 2026-12-25): node tests/test_jarvis_agent_live.cjs  (~20 s)
//   no key = the basic brain, nothing sent; a refused key is not kept; a good key is tested and kept; an open question gets the AI's words, streamed
//   and as events; a private question sends nothing; the key goes only to its own provider; forget = gone; no page errors.
// No network: only the local port and a FAKE Groq answered here. Needs the preinstalled Playwright (SKIP without it).
'use strict';
const http = require('http'), fs = require('fs'), path = require('path');
let pw; try { pw = require('playwright'); } catch (e) { console.log('SKIP: no playwright for node here'); process.exit(0); }
const ROOT = path.join(__dirname, '..', 'tools', 'web_public'), MT = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', woff2: 'font/woff2' };
const GOOD = 'gsk_test_good_0123456789abcdef', BAD = 'gsk_test_bad_0123456789abcdef';
let ok = 0, bad = 0; const check = (n, c, info) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + JSON.stringify(info === undefined ? null : info).slice(0, 500)}`); };
(async () => {
  const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MT[f.split('.').pop()] || 'application/octet-stream' }); r.end(b); }); });
  await new Promise((g) => srv.listen(0, '127.0.0.1', g)); const O = 'http://127.0.0.1:' + srv.address().port, br = await pw.chromium.launch(), calls = [], off = [], errs = [];
  const c = await br.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }), cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'POST, OPTIONS' };
  await c.route('**/*', (r) => {
    const q = r.request(), u = q.url(); if (u.startsWith(O)) return r.continue(); if (!u.startsWith('https://api.groq.com/')) { off.push(u); return r.abort(); }
    if (q.method() === 'OPTIONS') return r.fulfill({ status: 204, headers: cors }); const auth = q.headers().authorization || ''; calls.push({ u, auth, body: q.postData() || '' });
    if (auth.includes(BAD)) return r.fulfill({ status: 401, headers: cors, contentType: 'application/json', body: JSON.stringify({ error: { message: 'Invalid API Key', code: 'invalid_api_key' } }) });
    const L = ['MOCK-SMART: pick one client. ', 'Call them today. ', 'Then rest.'].map((t) => ({ choices: [{ index: 0, delta: { content: t } }] })).concat([{ choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] }]);
    return r.fulfill({ status: 200, headers: cors, contentType: 'text/event-stream', body: L.map((x) => 'data: ' + JSON.stringify(x) + '\n\n').join('') + 'data: [DONE]\n\n' });
  });
  await c.addInitScript(() => { try { sessionStorage.setItem('oly.intro.off', '1'); localStorage.setItem('jarvis.speak', 'off'); } catch (e) { /* */ } window.__w = []; window.__s = []; addEventListener('jarvis:words', (e) => window.__w.push(e.detail)); addEventListener('jarvis:step', (e) => window.__s.push(e.detail)); });
  const p = await c.newPage(); p.on('pageerror', (e) => errs.push(String(e))); await p.goto(O + '/renaissance/more.html');
  await p.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.status().brain === 'brain', null, { timeout: 30000 });
  const ask = (q) => p.evaluate((x) => window.JARVIS_SMART.ask(x).then((r) => ({ text: r.text, src: r.src, smart: r.smart, steps: r.steps, follow: r.follow })), q), st = () => p.evaluate(() => window.JARVIS_SMART.status());
  await ask('tell me something nice'); check('no key: nothing is sent', calls.length === 0 && !(await st()).smart.active);
  await p.evaluate(() => { document.getElementById('setBox').open = true; }); await p.click('#bpill');
  const msg = (rx) => p.waitForFunction((s) => new RegExp(s, 'i').test(document.getElementById('bmsg').textContent), rx, { timeout: 20000 });
  await p.fill('#bkey', BAD); await p.click('#bsave'); await msg('refused'); check('a refused key is said and not kept', !(await p.evaluate(() => localStorage.getItem('jarvis.smart') || '')).includes(BAD));
  await p.fill('#bkey', GOOD); await p.click('#bsave'); await msg('Saved'); const s = await st(); check('a good key is kept, the brain is on', s.smart.active && s.ready && s.keys.some((k) => k.provider === 'groq' && k.hasKey) && !JSON.stringify(s).includes(GOOD), s);
  const n = calls.length, r = await ask('what do you think I should focus on to grow the business'); check('an open question: the AI\'s words', /MOCK-SMART/.test(r.text) && r.smart && calls.length > n, r);
  const w = await p.evaluate(() => window.__w); check('the words arrive as events too, the last one done', w.length >= 1 && w[w.length - 1].done, w);
  const m = calls.length, b = await ask('what bills are due?'); check('a private question sends nothing', calls.length === m && b.text, b);
  await ask('buy 2 NQ now'); check('an order is refused before any model hears it', calls.length === m, calls.slice(m).map((x) => x.body.slice(-200)));
  check('the key only to Groq, only as the Bearer header', calls.every((x) => /^Bearer gsk_test_/.test(x.auth) && !x.u.includes('gsk_') && !x.body.includes('gsk_')) && !off.some((u) => u.includes('gsk_')));
  await p.click('#bforget'); check('forget: gone from this phone', !(await p.evaluate(() => JSON.stringify({ ...localStorage }))).includes(GOOD) && !(await st()).smart.active);
  check('no page errors', !errs.length, errs);
  await br.close(); srv.close(); console.log(`\n${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL ' + e.message); process.exit(1); });
