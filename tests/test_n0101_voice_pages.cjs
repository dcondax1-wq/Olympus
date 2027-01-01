/* ONE VOICE ON EVERY PAGE, HEARD (2026-12-31). He was mute for six hours while every test listened to a meter; this one listens where the sound leaves the page, on every
   page that speaks, and for what an iPhone does to the sound: a call, a locked screen, a speaker whose clock stands still, no touch yet.
   The voice engine is a stand-in that hums (fixtures/humming_voice.js).   NODE_PATH=$(npm root -g) node tests/test_n0101_voice_pages.cjs [pages|tap|sheet]   (no part = all) */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { hum } = require('./fixtures/humming_voice.js');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), T = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', json: 'application/json', css: 'text/css', svg: 'image/svg+xml', wasm: 'application/wasm', webp: 'image/webp', woff2: 'font/woff2' };
let n = 0, bad = 0; const ok = (name, c, x) => { n++; if (!c) bad++; console.log(`[${c ? 'PASS' : 'FAIL'}] ${name}${c ? '' : '  -> ' + JSON.stringify(x === undefined ? '' : x).slice(0, 500)}`); };
/* every context of the page gets an ear beside its speaker; window.heard = the loudest sample since it was last set to 0. window.call(how) = what a phone call does */
const PROBE = () => {
  const C = AudioNode.prototype.connect, ears = []; window.heard = 0; window.ctxs = [];
  AudioNode.prototype.connect = function (to, ...a) { if (to instanceof AudioDestinationNode && !(to.context instanceof OfflineAudioContext)) { let e = ears.find((x) => x.context === to.context); if (!e) { e = to.context.createAnalyser(); e.fftSize = 2048; ears.push(e); window.ctxs.push(to.context); } C.call(this, e); } return C.call(this, to, ...a); };
  const b = new Float32Array(2048); setInterval(() => { for (const e of ears) { if (e.context.state !== 'running') continue; e.getFloatTimeDomainData(b); for (const x of b) if (Math.abs(x) > window.heard) window.heard = Math.abs(x); } }, 30);
  const AC = window.AudioContext, st = Object.getOwnPropertyDescriptor(BaseAudioContext.prototype, 'state'), ct = Object.getOwnPropertyDescriptor(BaseAudioContext.prototype, 'currentTime'), res = AC.prototype.resume, sus = AC.prototype.suspend, cut = new Map(); let mayWake = true;
  Object.defineProperty(BaseAudioContext.prototype, 'state', { get() { const k = cut.get(this); return k === 'call' ? 'interrupted' : typeof k === 'number' ? 'running' : st.get.call(this); } });
  Object.defineProperty(BaseAudioContext.prototype, 'currentTime', { get() { const k = cut.get(this); return typeof k === 'number' ? k : ct.get.call(this); } });
  AC.prototype.resume = function () { if (cut.get(this) === 'call') { if (!mayWake && !(window.inTap)) return Promise.reject(new Error('no gesture')); cut.delete(this); } return typeof cut.get(this) === 'number' ? Promise.resolve() : res.call(this); };
  for (const k of ['touchend', 'click']) addEventListener(k, () => { window.inTap = true; setTimeout(() => { window.inTap = false; }, 0); }, true);
  /** 'call': interrupted, only a tap wakes it. 'frozen': it says running and its clock stands still, for good */
  window.call = (how) => { mayWake = false; for (const c of window.ctxs) if (st.get.call(c) !== 'closed') { cut.set(c, how === 'call' ? 'call' : ct.get.call(c)); sus.call(c); } };
};
const SEEN = () => { try { sessionStorage.setItem('ren.forge', '1'); sessionStorage.setItem('olympus.home.v1', '1'); ['trading', 'data', 'money', 'planner', 'more', 'jarvis', 'agency'].forEach((k) => { sessionStorage.setItem('oly.once.intro:' + k, '1'); sessionStorage.setItem('oly.intro.' + k, '1'); }); } catch (e) { /* */ }
  const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; };
const PAGE = '<!doctype html><meta name="viewport" content="width=device-width"><body style="height:800px"><button id="b" style="width:200px;height:80px">talk</button><script type="module">import * as S from "./jarvis/say.js"; window.S = S; window.why = []; window.tell = (t, o) => S.say(t, { ...o, onend: (r) => window.why.push(r.why) });</script>';
(async () => {
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/t.html') { r.writeHead(200, { 'content-type': 'text/html' }); r.end(PAGE); return; } fs.readFile(path.join(WEB, u.endsWith('/') ? u + 'index.html' : u), (e, b) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'content-type': T[u.split('.').pop()] || (u.endsWith('/') ? 'text/html' : 'application/octet-stream') }); r.end(b); }); }); await new Promise((k) => srv.listen(0, '127.0.0.1', k));
  const U = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch(), part = process.argv[2] || '';
  const open = async (url) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, hasTouch: true, isMobile: true, reducedMotion: 'reduce' }); await c.route((u) => u.hostname !== '127.0.0.1' && /^https?:$/.test(u.protocol), (r) => r.abort()); await hum(c, {}); await c.addInitScript(SEEN); await c.addInitScript(PROBE); const p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(String(e).slice(0, 160))); await p.goto(U + url); return p; };
  const heard = (p, ms = 12000) => p.waitForFunction(() => window.heard > 0.02, null, { timeout: ms }).then(() => true, () => false), quiet = async (p) => { await p.waitForTimeout(250); await p.evaluate(() => { window.heard = 0; }); };
  const over = (p) => p.waitForFunction(() => !window.S.busy(), null, { timeout: 15000 });

  const tap = async () => {
    let p = await open('/t.html'); await p.waitForFunction(() => window.S); await p.tap('#b'); await p.evaluate(async () => { S.unlock(); await S.ready(); await tell('The first answer.').done; }); ok('tap: heard before the call', await heard(p, 500));
    await quiet(p); await p.evaluate(() => { window.call('call'); window.why = []; tell('The answer after the call.'); }); await p.waitForFunction(() => window.why.length, null, { timeout: 6000 }).catch(() => {});
    ok('a call took the sound: he does not pretend, the answer waits', await p.evaluate(() => window.why[0] === 'blocked' && S.waiting() === 'The answer after the call.' && window.heard < 0.001), await p.evaluate(() => [window.why, S.waiting(), window.heard]));
    await p.touchscreen.tap(200, 500); ok('the next tap on empty page: he says it, out of the speaker', await heard(p, 4000), await p.evaluate(() => [window.heard, window.why, S.stats().ctx])); await over(p); ok('said once, not again at every tap', await p.evaluate(() => S.waiting() === ''));
    await quiet(p); await p.touchscreen.tap(200, 500); await p.waitForTimeout(700); ok('a later tap says nothing', await p.evaluate(() => window.heard < 0.001));
    await p.evaluate(() => { window.call('call'); tell('An old answer.'); }); await p.waitForFunction(() => S.waiting(), null, { timeout: 6000 }).catch(() => {}); await p.tap('#b'); await p.waitForTimeout(700); ok('he taps a button instead: he has moved on, the old answer is not read', await p.evaluate(() => window.heard < 0.001 && S.waiting() === ''));
    await p.evaluate(() => tell('And the new one.')); ok('and the new answer is heard at once', await heard(p, 4000), await p.evaluate(() => S.stats().ctx)); await over(p);
    await quiet(p); await p.waitForTimeout(700); await p.evaluate(() => window.call('frozen')); await p.evaluate(() => { window.why = []; tell('With a speaker that stands still.'); }); ok('a speaker that says "running" and stands still is thrown away for a new one, without a tap', await heard(p, 5000), await p.evaluate(() => [window.why, window.ctxs.length, S.stats().ctx])); await over(p);
    await quiet(p); const h = p.evaluate(() => tell('This one is cut by a call in the middle of the sentence, and the rest of it is still to come after that.').done); await heard(p, 4000); await p.waitForTimeout(500); await p.evaluate(() => window.call('call')); const r = await h; ok('cut by a call in the middle: it ends as blocked and the rest waits', r.why === 'blocked' && !!(await p.evaluate(() => S.waiting())), r);
    await quiet(p); await p.touchscreen.tap(200, 500); ok('the rest is heard at the next tap', await heard(p, 4000)); ok('no errors on the page', !p.errs.length, p.errs);
    const q = await p.context().newPage(); await q.goto(U + '/t.html'); await q.waitForFunction(() => window.S); await p.evaluate(() => { tell('A long answer that is being read on the first page while he is on the second one. It goes on and on.'); }); await p.waitForTimeout(500); await q.evaluate(() => S.turn(false)); await p.waitForTimeout(400); ok('the speaker switched off on another page: this one is silent too', await p.evaluate(() => !S.busy())); await p.context().close();
  };
  const sheet = async (url) => {
    const p = await open(url); await p.waitForFunction(() => window.JARVIS_ANY && JARVIS_ANY.root && !JARVIS_ANY.root.host.hidden, null, { timeout: 25000 }).catch(() => {}); const t0 = Date.now();
    const up = await p.evaluate(() => { if (!window.JARVIS_ANY || !JARVIS_ANY.open) return false; JARVIS_ANY.open(); return true; }); if (!up) { ok(`${url}: his sheet opens`, false, p.errs); await p.context().close(); return; }
    await p.waitForTimeout(600); const f = p.locator('#jarvis-any input').first(); await f.tap(); await p.waitForTimeout(300); ok(`${url}: silent before he asks`, await p.evaluate(() => window.heard < 0.001)); await f.fill('what time is it'); await f.press('Enter'); const yes = await heard(p, 20000);
    ok(`${url}: a typed question is answered out of the speaker`, yes, await p.evaluate(() => [window.heard, window.__said, window.ctxs.map((c) => c.state), JARVIS_ANY.root.textContent.slice(-300)]).catch(String)); void t0; await p.context().close();
  };
  const own = async (name, url, go) => { const p = await open(url); try { await go(p); ok(`${name}: heard`, await heard(p), [p.errs, await p.evaluate(() => [window.heard, window.__said, window.ctxs.map((c) => c.state)])]); } catch (e) { ok(`${name}: heard`, false, [String(e).slice(0, 300), p.errs]); } await p.context().close(); };
  const pages = () => [
    () => own('the JARVIS page', '/renaissance/more.html?nointro=1', async (p) => { await p.waitForFunction(() => window.JPAGE && window.JARVIS_SMART && window.JARVIS_SMART.ask, null, { timeout: 40000 }); await p.tap('#q'); await p.fill('#q', 'what time is it'); await p.press('#q', 'Enter'); }),
    () => own('the Voice page', '/jarvis/voice.html', async (p) => { await p.locator('#pick .second').first().tap(); }),
    () => own('the Voice page, any sentence', '/jarvis/voice.html', async (p) => { await p.locator('#try .second').tap(); }),
  ];
  try { const jobs = []; if (!part || part === 'tap') jobs.push(tap); if (!part || part === 'pages') jobs.push(...pages()); if (!part || part === 'sheet') jobs.push(...['/renaissance/home.html', '/renaissance/planner.html', '/renaissance/money.html', '/nq/'].map((u) => () => sheet(u)));
    await Promise.all([0, 1, 2].map(async () => { while (jobs.length) await jobs.shift()(); })); } catch (e) { ok('the test ran to its end', false, String((e && e.stack) || e)); }
  console.log(`${n - bad}/${n}`); await b.close(); process.exit(bad ? 1 : 0);
})();
