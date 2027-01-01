// THE iPHONE'S APPS ON THE REAL PAGE: node tests/test_p0101_phone_page.cjs [--shots dir]     (own server, a pretend iPhone; no app is opened, every door is written down; about 50 s)
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../tools/web_public'), A = process.argv.slice(2), SHOTS = A.includes('--shots') ? A[A.indexOf('--shots') + 1] : '';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
let bad = 0, n = 0; const ok = (name, v, i) => { n++; if (!v) bad++; console.log((v ? '[PASS] ' : '[FAIL] ') + name + (v ? '' : '  -> ' + JSON.stringify(i).slice(0, 500))); };
const ONLY = A.includes('--only') ? A[A.indexOf('--only') + 1] : '';
// every part in a browser of its own, three at a time: in one browser the software graphics card gives up, and it is slower
if (!ONLY) (async () => {
  const { spawn } = require('child_process'), left = ['one', 'two', 'three', 'four', 'own'], sum = [0, 0]; let red = 0;
  const run = (x) => new Promise((ok2) => { const c = spawn(process.execPath, [__filename, '--only', x, ...A]); let t = ''; c.stdout.on('data', (d) => { t += d; }); c.stderr.on('data', (d) => { t += d; }); c.on('close', (code) => { const m = /(\d+)\/(\d+)\s*$/.exec(t); if (m) { sum[0] += +m[1]; sum[1] += +m[2]; } if (code || !m) red = 1; process.stdout.write(t.replace(/\d+\/\d+\s*$/, '') + (m ? '' : `[FAIL] part ${x} gave no result\n`)); ok2(); }); });
  const worker = async () => { while (left.length) await run(left.shift()); }; await Promise.all([worker(), worker(), worker()]); console.log(`${sum[0]}/${sum[1]}`); process.exit(red);
})(); else (async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1'); await new Promise((k) => srv.on('listening', k));
  const base = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), errs = [], out = [];
  const open = async (hash, seed, dev) => {
    const c = await b.newContext({ ...(dev || devices['iPhone 15 Pro']), ...(dev ? {} : { viewport: { width: 402, height: 874 } }), timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(); p.on('pageerror', (e) => { if (!/serviceWorker/.test(String(e))) errs.push(String(e).slice(0, 200)); });
    await c.route(/^https?:\/\/(?!127)/, (q) => { out.push(q.request().url()); return q.abort(); });
    await c.addInitScript((s) => { window.__jdoors = []; window.open = () => null; window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); try { localStorage.setItem('jarvis.speak', 'off'); for (const k in s) if (localStorage.getItem(k) == null) localStorage.setItem(k, s[k]); } catch (e) { /* no page yet */ } }, seed || {});
    await p.goto(base + '/renaissance/more.html' + (hash || '')); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 60000, polling: 150 }); return p;
  };
  const state = (p) => p.evaluate(() => ({ q: (document.getElementById('ansq') || {}).textContent || '', text: (document.getElementById('ansa') || {}).textContent || '', doors: (window.__jdoors || []).splice(0), btn: [...document.querySelectorAll('a[data-door]')].filter((a) => a.getClientRects().length).map((a) => ({ t: a.textContent, h: a.href, how: a.dataset.how, top: a.getBoundingClientRect().top, bottom: a.getBoundingClientRect().bottom, tall: a.getBoundingClientRect().height })), plate: [...document.querySelectorAll('.jvo')].filter((e) => e.getClientRects().length).map((e) => e.innerText).join(' | '), here: location.pathname }));
  const settle = async (p, before) => { await p.waitForFunction((k) => !document.getElementById('ans') || +(document.getElementById('ans').dataset.n || 0) > k && document.getElementById('ans').dataset.busy !== '1', before, { timeout: 20000, polling: 80 }).catch(() => {}); await p.waitForTimeout(350); return state(p); };
  const count = (p) => p.evaluate(() => +(document.getElementById('ans').dataset.n || 0));
  const type = async (p, t) => { const k = await count(p); await p.evaluate(() => { window.__jdoors.length = 0; }); await p.fill('#q', t); await p.press('#q', 'Enter'); return settle(p, k); };
  /** what the microphone does: the sentence arrives with no finger on the glass */
  const talk = async (p, t) => { const k = await count(p); await p.evaluate((x) => { setTimeout(() => { window.__jdoors.length = 0; window.JPAGE.show(x, null, true); }, 5300); }, t); await p.waitForTimeout(6000); return settle(p, k); };          // a tap counts for five seconds, and so does everything a test does to the page
  const shot = async (p, name) => { if (SHOTS) { await p.waitForTimeout(500); await p.screenshot({ path: path.join(SHOTS, name + '.png') }); } };
  /** other teams open the planner right there, so this page may be gone after it */
  const own = async () => { const q = await open('', {}); await q.waitForFunction(() => window.JPHONE, null, { timeout: 15000, polling: 100 }); await q.evaluate(() => { window.__jdoors = new Proxy([], { set: (t, k, v) => { if (k !== 'length') sessionStorage.setItem('door', String(v)); t[k] = v; return true; } }); }); await q.fill('#q', 'open my planner'); await q.press('#q', 'Enter'); await q.waitForTimeout(5000); const w = await q.evaluate(() => ({ door: sessionStorage.getItem('door'), at: location.pathname, btn: document.querySelectorAll('a[data-door]').length })).catch((e) => ({ door: String(e) })); ok('his own pages are never an app', !w.door && !w.btn, w); await q.context().close(); };
  const one = async () => {
    const p = await open('', {}); await p.waitForFunction(() => window.JPHONE, null, { timeout: 15000, polling: 100 });
    let s = await type(p, 'open spotify'); ok('"open spotify" by hand: the door is taken inside the tap, and JARVIS stays', s.doors.length === 1 && /spotify/.test(s.doors[0]) && /more\.html$/.test(s.here), s); ok('the answer is one short line with one big button on the screen', /^Spotify\.$/.test(s.text) && s.btn.length === 1 && s.btn[0].tall >= 54 && s.btn[0].top > 0 && s.btn[0].bottom < 874, s); await shot(p, 'open');
    s = await type(p, 'put on some Drake'); ok('"put on some Drake" the first time: Spotify or Apple Music, two buttons, no "make a shortcut"', /Spotify or Apple Music/.test(s.text) && s.btn.length === 2 && !s.doors.length && !/shortcut/i.test(s.text + s.plate), s); await shot(p, 'choose');
    await p.evaluate(() => { [...document.querySelectorAll('a[data-door]')].find((a) => /Spotify/.test(a.textContent)).addEventListener('click', (e) => e.preventDefault()); }); await p.click('a[data-door="spotify"]'); s = await type(p, 'play some Kanye'); ok('his tap is his choice: the next song goes there by itself', /Kanye, on Spotify/i.test(s.text) && s.doors.length === 1 && /spotify/.test(s.doors[0]) && /Kanye/i.test(decodeURIComponent(s.doors[0])), s);
    s = await type(p, 'take me to the gym'); ok('"take me to the gym": the way, in Maps', s.doors.length === 1 && /maps\.apple\.com|^maps:/.test(s.doors[0]) && /gym/.test(s.doors[0]), s);
    s = await type(p, 'uber home'); ok('"uber home" without an address: one question, nothing opens', /Where is home/.test(s.text) && !s.doors.length, s); s = await type(p, '12 Example Street, Springfield'); ok('the address stays here and the ride opens', s.doors.length === 1 && /uber/.test(s.doors[0]) && /12%20Example|12\+Example/i.test(s.doors[0]), s);
    s = await talk(p, 'search tiktok for air fryer recipes'); ok('by voice no app jumps: the button stands there, and it is the real link', !s.doors.length && s.btn.length === 1 && /tiktok|snssdk/.test(s.btn[0].h) && /air/.test(s.btn[0].h), s); await shot(p, 'voice');
    await p.evaluate(() => { document.querySelector('a[data-door]').addEventListener('click', (e) => e.preventDefault()); }); await p.click('a[data-door]'); ok('his tap on it opens it', (await state(p)).doors.length === 1, s);
    await p.context().close();
  }, two = async () => {
    const p = await open('', {}); await p.waitForFunction(() => window.JPHONE, null, { timeout: 15000, polling: 100 }); let s;
    s = await type(p, 'lights off'); ok('lights: the Home app in one tap (more in test_p0101_phone_open.cjs)', s.doors.length === 1 && /com\.apple\.home/i.test(s.doors[0]), s);
    s = await type(p, 'open ninjatrader'); ok('NinjaTrader is not opened from here', !s.doors.length && !s.btn.length, s);
    s = await type(p, 'text mom that I am on my way'); ok('a message is not this team', !s.doors.length && !s.btn.length, s);
    const H = await p.evaluate(async () => { const m = await import('../jarvis/hands.js').catch(() => null); if (!m) return null; const r0 = await window.JARVIS_SMART.ask('open tiktok'); const L = window.JHANDS.list().map((t) => t.name); window.__jdoors.length = 0; const a = await window.JHANDS.run('open_app', { app: 'instagram' }, { said: 'what is the weather' }), d1 = window.__jdoors.length, c = await window.JHANDS.run('directions', { to: 'the airport' }, { said: 'how do i get to the airport', by: 'ai' }); return { L, asks: !!a.pending, d1, c: c.text, r0: r0.text }; });
    if (H) { ok('the tools are in the one list', ['open_app', 'play_music', 'directions', 'get_ride', 'run_shortcut'].every((x) => H.L.includes(x)), H); ok('a model that picks an app he never said has to ask; one he said goes', H.asks && !H.d1 && /airport/.test(H.c), H); } else console.log('[SKIP] hands.js (team BRAIN) is not on this branch');
    await p.context().close();
  }, three = async () => {
    let s; const code = 'abcdefgh2345', say = (w, k) => `#${k ? `k=${k}&` : ''}say=${encodeURIComponent(w)}`;
    const q1 = await open(say('open spotify and play drake', code), { 'jarvis.siri.v1': JSON.stringify({ ok: code }) }); s = await settle(q1, 0); ok('"Hey Siri, JARVIS": with his own code the sentence is his', /drake/i.test(s.q) && /Spotify/.test(s.text) && s.btn.length === 1, s); ok('the words are gone from the address', !(await q1.evaluate(() => location.href)).includes('#'), ''); await q1.context().close();
    const q2 = await open(say('open spotify and play drake', code), {}); await q2.waitForSelector('#jsiri', { timeout: 15000 }); s = await state(q2); ok('a code he never saw: asked once, nothing done', !s.doors.length && !s.q, s); await shot(q2, 'siri-first'); await q2.click('#jsiri button'); s = await settle(q2, 0); ok('"Yes, it is mine": done, and kept', /drake/i.test(s.q) && await q2.evaluate((c) => JSON.parse(localStorage.getItem('jarvis.siri.v1')).ok === c, code), s); await q2.context().close();
    const q3 = await open(say('delete all my notes', 'zzzzzzzzzzzz'), { 'jarvis.siri.v1': JSON.stringify({ ok: code }) }); await q3.waitForTimeout(2500); s = await state(q3); ok('a stranger\'s code only fills the field', !s.q && !(await q3.$('#jsiri')) && (await q3.inputValue('#q')) === 'delete all my notes', s); await q3.context().close();

  }, four = async () => {
    const m = await open('', {}, { viewport: { width: 1440, height: 900 }, userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15' }); await m.waitForTimeout(1500); ok('on a computer the phone\'s ways stay out', await m.evaluate(() => !window.JPHONE || !['lights off', 'uber home', 'open spotify', 'take me to the gym', 'set an alarm for 7'].some((x) => window.JPHONE.takes(x))), ''); await m.context().close();
  };
  try {
    const part = (name, f) => f().catch((e) => ok(`${name} ran to its end`, false, String(e)));          // one part that stops never hides the others
    await part(ONLY, { one, two, three, four, own }[ONLY]);
    ok('nothing of his went out', !out.some((u) => /Example|drake|kanye/i.test(decodeURIComponent(u))), out.slice(0, 5)); ok('no page errors', !errs.length, errs);
  } catch (e) { bad++; console.log('[FAIL] stopped: ' + String(e).slice(0, 500)); }
  await b.close(); srv.close(); console.log(`${n - bad}/${n}`);
  process.exit(bad ? 1 : 0);
})();
