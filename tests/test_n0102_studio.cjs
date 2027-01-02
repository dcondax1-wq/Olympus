// The studio in a real browser (2027-01-02): one bare sentence gives a whole site, he changes it by talking, and everything else he says still goes its own way.
//   NODE_PATH=$(npm root -g) node tests/test_n0102_studio.cjs        about a minute, phone and desk at the same time. Names here are made up.
const fs = require('fs'), path = require('path'), http = require('http'), { chromium } = require('playwright');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.webp': 'image/webp', '.png': 'image/png', '.woff2': 'font/woff2' };
let ok = 0, bad = 0; const is = (c, t) => { if (c) ok++; else { bad++; console.log('FAIL', t); } };
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(WEB)) { r.writeHead(403); return r.end(); } fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); });
  await new Promise((d) => srv.listen(0, '127.0.0.1', d)); const at = `http://127.0.0.1:${srv.address().port}`, b = await chromium.launch();
  const open = async (viewport, mobile) => {
    const x = await b.newContext({ viewport, isMobile: mobile, hasTouch: mobile, serviceWorkers: 'block' }), E = [], out = []; let p = null;
    await x.route((u) => u.origin !== at && !/^(data|blob|about)/.test(u.protocol), (r) => { let own = false; try { own = r.request().frame() !== p.mainFrame(); } catch (e) { own = true; } if (own) out.push(r.request().url()); return r.abort(); });
    p = await x.newPage(); p.on('pageerror', (e) => /serviceWorker/.test(String(e)) || E.push(String(e).slice(0, 200)));
    const go = async () => { await p.goto(`${at}/renaissance/more.html`, { waitUntil: 'load' }); await p.waitForFunction(() => window.JSTUDIO && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 60000, polling: 100 }); await p.waitForTimeout(400); };
    const say = (t) => p.evaluate((t) => { const q = document.querySelector('#q'); q.value = t; q.dispatchEvent(new Event('input', { bubbles: true })); if (q.form) q.form.requestSubmit(); else q.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); }, t);
    const told = () => p.evaluate(() => (document.querySelector('.jst .tx') || {}).textContent || ''), until = (re, ms = 25000) => p.waitForFunction((s) => new RegExp(s, 'i').test((document.querySelector('.jst .tx') || {}).textContent || ''), re, { timeout: ms, polling: 80 }).then(() => true, () => false);
    const soon = (q, ms = 1500) => Promise.race([q.catch(() => null), new Promise((d) => setTimeout(() => d(null), ms))]);
    // the page sits in a closed box inside a box: the newest frame that holds parts is the one he sees
    const frame = async () => { for (let i = 0; i < 40; i++) { for (const f of p.frames().slice(1).reverse()) if ((await soon(f.evaluate(() => document.querySelectorAll('section').length))) > 6) return f; await p.waitForTimeout(200); } return null; };
    return { p, E, out, go, say, told, until, frame };
  };
  const look = (f) => f.evaluate(() => ({ n: document.querySelectorAll('section').length, words: document.body.innerText.split(/\s+/).length, side: document.documentElement.scrollWidth - innerWidth, h1: (document.querySelector('h1') || {}).innerText || '', ground: getComputedStyle(document.body).backgroundColor, form: !!document.querySelector('form'), menu: !!document.querySelector('nav,header'), y: scrollY }));
  const phone = async () => {
    const s = await open({ width: 402, height: 874 }, true); await s.go(); await s.say('build me a website');
    is(await s.until(' is up'), 'phone: one bare sentence makes a site'); is(/did not ask for/.test(await s.told()), 'phone: says what it added'); is(/\?$/.test((await s.told()).trim()), 'phone: one question stays open');
    let f = await s.frame(); is(!!f, 'phone: the page stands in the frame'); if (!f) return; const a = await look(f); is(a.n >= 8, `phone: whole page, ${a.n} parts`); is(a.words >= 500, `phone: real copy, ${a.words} words`); is(a.side <= 0, `phone: no sideways scroll (${a.side})`); is(a.h1.length > 5 && a.form && a.menu, 'phone: headline, form, menu');
    await s.say('make it darker'); is(await s.until('dark'), 'phone: darker answers'); await s.p.waitForTimeout(900); f = await s.frame(); is((await look(f)).ground !== a.ground, 'phone: the ground really changed');
    await s.say('call it Copper Lantern Roofing'); is(await s.until('Copper Lantern'), 'phone: a new name'); await s.p.waitForTimeout(900); f = await s.frame(); is((await f.evaluate(() => document.body.innerText)).includes('Copper Lantern'), 'phone: the name stands on the page');
    await s.say('undo'); is(await s.until('undone'), 'phone: undo'); await s.p.waitForTimeout(900); f = await s.frame(); is(!(await f.evaluate(() => document.body.innerText)).includes('Copper Lantern'), 'phone: the old name is back');
    const before = await s.p.evaluate(() => localStorage.getItem('jarvis.studio')); await s.say('add milk'); await s.p.waitForTimeout(1500); is((await s.p.evaluate(() => localStorage.getItem('jarvis.studio'))) === before, 'phone: "add milk" never touches the page'); is(await s.until('milk', 6000), `phone: and its answer is to be seen (${(await s.told()).slice(0, 80)})`);
    is(await f.evaluate(() => { try { return !parent.document; } catch (e) { return true; } }), 'phone: the page cannot reach out of its frame');
    await s.go(); await s.say('open my website'); is(await s.until('here is'), 'phone: it is back after a reload'); is(!!(await s.frame()), 'phone: and stands again');
    await s.say('close it'); await s.p.waitForTimeout(1200); is(await s.p.evaluate(() => !document.querySelector('.jst.on')), 'phone: closes'); is((await s.p.evaluate(() => document.querySelectorAll('.jst iframe').length)) === 0, 'phone: everything lets go');
    is(!s.E.length, `phone: no errors ${s.E.join(' / ')}`); is(!s.out.length, `phone: the made page fetched nothing from outside ${s.out.slice(0, 3).join(' ')}`);
  };
  const desk = async () => {
    const s = await open({ width: 1440, height: 900 }, false); await s.go(); await s.say('make me a website for a plumber called Cedar Peak in Tampa'); is(await s.until('Cedar Peak is up'), 'desk: a named shop');
    let f = await s.frame(); is(!!f, 'desk: the page stands'); if (!f) return; const a = await look(f); is(a.side <= 0, `desk: no sideways scroll (${a.side})`); const t = await f.evaluate(() => document.body.innerText); is(/Cedar Peak/.test(t) && /Tampa/.test(t), 'desk: name and town are used'); is(!/licensed|since (?:19|20)\d\d|5 stars|\d+ reviews/i.test(t), 'desk: no invented proof');
    await s.say('show me how it works'); is(await s.until('here is "'), 'desk: goes to a part'); await s.p.waitForTimeout(1200); f = await s.frame(); const q = await f.evaluate(() => { const e = document.getElementById('steps'); return e ? { top: e.getBoundingClientRect().top, text: e.innerText } : null; }); is(q && Math.abs(q.top) < 120, `desk: and stands at it (${q && Math.round(q.top)})`); is(q && /when you call|how it works|what happens/i.test(q.text), 'desk: the steps are ours, no old script wrote over them');
    await s.say('show me three looks'); is(await s.until('three looks'), 'desk: three looks'); await s.p.waitForTimeout(600); is((await s.p.evaluate(() => document.querySelectorAll('.jst iframe').length)) >= 3, 'desk: three to see'); await s.say('the second'); is(await s.until(' it is'), 'desk: takes one');
    await s.say('make the flux capacitor purr'); await s.p.waitForTimeout(1500); is(!/is up/.test(await s.told()), 'desk: nonsense makes nothing'); is(!s.E.length, `desk: no errors ${s.E.join(' / ')}`);
  };
  const store = async () => {
    const s = await open({ width: 402, height: 874 }, true); await s.go(); await s.say('make me an online store page'); is(await s.until(' is up'), 'store: a store page is a start');
    await s.say('call it The Useful Shelf'); is(await s.until('useful shelf'), 'store: named'); await s.say('add a product called Rose Candle for 18 dollars'); is(await s.until('rose candle is on the page'), 'store: a product');
    await s.say('the form should ask if they have pets and their budget'); is(await s.until('do you have pets'), 'store: two questions for the form'); await s.say('make the buttons red'); is(await s.until('buttons are red'), 'store: only the buttons'); await s.p.waitForTimeout(1100);
    const f = await s.frame(); is(!!f, 'store: the page stands'); if (!f) return;
    const q = await f.evaluate(async () => { await document.fonts.ready; await new Promise((r) => setTimeout(r, 400)); const e = document.querySelector('#hero h1'), n = document.createTreeWalker(e, 4).nextNode(), cut = []; for (const m of n.textContent.matchAll(/\S+/g)) { const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length); if (new Set([...r.getClientRects()].map((c) => Math.round(c.top))).size > 1) cut.push(m[0]); }
      const F = document.querySelector('#rq'); F.querySelector('[data-q="Do you have pets?"][value="Yes"]').click(); F.querySelector('[data-q="Your budget"]').value = 'about 50'; F.querySelector('[name=who]').value = 'Kim'; F.querySelector('[name=num]').value = '555 0100'; F.requestSubmit(); await new Promise((r) => setTimeout(r, 300));
      return { cut, got: document.querySelector('#gotb').textContent, go: getComputedStyle(F.querySelector('.go')).backgroundColor, first: document.querySelector('#svc li h3').textContent, side: document.documentElement.scrollWidth - innerWidth }; });
    is(!q.cut.length, `store: the big name never breaks inside a word (${q.cut})`); is(/Do you have pets: Yes/.test(q.got) && /Your budget: about 50/.test(q.got) && /Kim/.test(q.got), `store: his questions stand in the request (${q.got.slice(0, 120)})`); is(q.go === 'rgb(196, 40, 31)', `store: the button is red (${q.go})`); is(q.first === 'Rose Candle', `store: his own product stands first (${q.first})`); is(q.side <= 0, 'store: no sideways scroll');
    await s.say('how many sections does it have'); is(await s.until('sections, about'), 'store: answers a question about the page'); const was = await s.p.evaluate(() => localStorage.getItem('jarvis.studio')); await s.say('make my room blue'); await s.p.waitForTimeout(1500); is((await s.p.evaluate(() => localStorage.getItem('jarvis.studio'))) === was, 'store: his room never paints the page'); is(!s.E.length, `store: no errors ${s.E.join(' / ')}`);
  };
  await Promise.all([phone(), desk(), store()].map((x) => x.catch((e) => is(false, String(e).slice(0, 300)))));
  await b.close(); srv.close(); console.log(`${ok} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
