/* JARVIS's engine inside the phone's page: starts, answers, works, remembers after the page was closed, and never freezes the page. node tests/test_pocket.cjs */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../tools/web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.zip': 'application/zip' };
let bad = 0, n = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' | ' + JSON.stringify(more).slice(0, 400)}`); };
(async () => {
  const log = [], srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/blank.html') { r.setHeader('Content-Type', 'text/html'); return r.end('<!doctype html><title>x</title><button>x</button>'); }
    const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const base = `http://127.0.0.1:${srv.address().port}`, dir = fs.mkdtempSync('/tmp/pocket-'), open = async () => { const c = await chromium.launchPersistentContext(dir, { viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true }), p = await c.newPage();
    await c.route('https://api.groq.com/**', async (q) => { const R = q.request(); if (R.method() !== 'OPTIONS') log.push([R.headers().authorization, R.postDataJSON()]); await q.fulfill({ status: 200, headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*' }, contentType: 'application/json', body: JSON.stringify({ choices: [{ message: { content: 'Hi Maya! Welcome.' } }] }) }); }); await p.goto(base + '/blank.html'); return [c, p]; };
  let [c, p] = await open(); const errs = []; p.on('pageerror', (e) => errs.push(String(e)));
  await p.evaluate((u) => { localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'groq', keys: { groq: 'gsk_test_key_for_this_test_only' } })); window.U = u; }, base);
  const boot = await p.evaluate(async () => {
    const t = performance.now(); let worst = 0, last = t, live = true; (function f() { const x = performance.now(); worst = Math.max(worst, x - last); last = x; if (live) requestAnimationFrame(f); })();
    const m = await import('/jarvis/pocket/pocket.js'), seen = []; m.hear((e) => seen.push(e.ev)); const OS = window.OS = await m.pocket(); const up = performance.now() - t; await new Promise((r) => setTimeout(r, 300)); live = false; return { ok: !!OS, tools: OS && OS.tools, up: Math.round(up), worst: Math.round(worst), seen: [...new Set(seen)] };
  });
  is('it starts', boot.ok && boot.tools > 150, boot); is('the page stays smooth while it starts', boot.worst < 250, boot); console.log('  ', JSON.stringify(boot));
  const say = (t) => p.evaluate((x) => window.OS.say(x), t), get = (x) => p.evaluate((y) => window.OS.get(y), x);
  let r = await say('Add a task: call the printer tomorrow at 3'); is('it does what he says', r.ok && /call the printer/i.test(r.say), r);
  r = await say('What time is it in Tokyo?'); is('time zones work', /Tokyo/.test(r.say) && /\d:\d\d/.test(r.say), r);
  r = await say('Remember that Maya prefers green'); is('it remembers', r.ok, r);
  r = await p.evaluate(async () => { const t = performance.now(); await window.OS.say('Show my tasks'); return performance.now() - t; }); is('a simple answer comes in under 150 ms', r < 150, r); console.log('   answer', Math.round(r), 'ms');
  r = await get('status'); is('the status is there', r.ok && r.missions, r); is('no part is broken', !Object.keys(r.broken).filter((k) => !/video|gpt/.test(k)).length, r.broken);
  r = await say('Write a warm two line welcome for a new client'); const sent = log[log.length - 1] || []; is('his own AI key answers, and only that provider gets it', /Hi Maya/.test(r.say) && sent[0] === 'Bearer gsk_test_key_for_this_test_only' && /welcome/.test(JSON.stringify(sent[1])), [r, sent]);
  r = await say('What is my rent and my bank account password hunter22'); is('private words are not sent to the AI', !/Hi Maya/.test(r.say || ''), r);
  await p.evaluate(() => window.OS.run('timer_start', { minutes: 1 })).catch(() => null); await p.waitForTimeout(700);
  await c.close(); [c, p] = await open(); await p.evaluate(async () => { window.OS = await (await import('/jarvis/pocket/pocket.js')).pocket(); });
  r = await say('Show my tasks'); is('it still knows after the page was closed', /call the printer/i.test(JSON.stringify(r)), r); r = await say('What do you remember about Maya?'); is('memory stays too', /green/i.test(JSON.stringify(r)), r);
  r = await say('Clean my downloads'); is('what a phone cannot do is said in words', !/Traceback|Error:/.test(JSON.stringify(r)), r);
  const key = await p.evaluate(async () => { const r = await window.OS.get('find?q=gsk_test'); return JSON.stringify(r); }); is('the AI key is never written into the records', !/gsk_test/.test(key), key);
  is('no page errors', !errs.length, errs); console.log(`${n - bad}/${n}`); await c.close(); srv.close(); fs.rmSync(dir, { recursive: true, force: true }); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', e); process.exit(1); });
