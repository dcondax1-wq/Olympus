/* The Agency tab in a real browser (renaissance/agency.html). node tests/test_agency_one.cjs   (about 1 minute; no network: the weather is
 * a made-up answer, every other outside address is refused). Run by tests/test_agency_one.py. Shop names here are made up. */
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), CFG = JSON.parse(fs.readFileSync(path.join(WEB, 'renaissance/agency_one.json')));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.mp4': 'video/mp4', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.webmanifest': 'application/json' };
const BOT = { v: 1, kind: 'agency-bot', made: '2026-12-28T03:15:21Z', money: { collected: 0, mrr: 0, clients: 0 }, goal_month: 5000, top: [], queue: [['Placeholder Heating & Air', 'HVAC', 'none'], ['Example Mechanical Heating and Cooling Services', 'HVAC', 'down'], ['Not This Roof', 'roofing', 'none'], ['Demo Air', 'HVAC', 'none'], ['Test Furnace', 'HVAC', 'none']].map(([name, trade, site], i) => ({ id: 't' + i, name, town: 'Frederick', trade, site, score: 100 - i })) };
const SKY = { current: { temperature_2m: 27, weather_code: 2 }, daily: { time: ['2026-12-29', '2026-12-30', '2026-12-31', '2027-01-01'], temperature_2m_min: [30, 22, 25, 14], temperature_2m_max: [44, 41, 35, 28] } };
let bad = 0; const check = (name, ok, info) => { if (!ok) bad++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${name}${ok ? '' : '  ' + JSON.stringify(info ?? '').slice(0, 300)}`); };

(async () => {
  const srv = http.createServer((q, r) => {
    const u = decodeURIComponent(new URL(q.url, 'http://x').pathname);
    if (u === '/renaissance/agency_bot.json') { r.writeHead(200, { 'Content-Type': 'application/json' }); return r.end(JSON.stringify(BOT)); }
    const f = path.join(WEB, u.endsWith('/') ? u + 'index.html' : u); if (!f.startsWith(WEB)) { r.writeHead(403); return r.end(); }
    fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(e ? '' : d); });
  });
  await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const O = `http://127.0.0.1:${srv.address().port}`;
  const two = await Promise.all([0, 1].map(() => chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }))); let turn = 0;      // two browsers: the drawing is done by one thread in each
  const br = { newContext: (o) => two[turn++ % 2].newContext(o), close: () => Promise.all(two.map((b) => b.close())) };
  async function open(o = {}) {
    const w = o.w || 390, ctx = await br.newContext({ viewport: { width: w, height: o.h || 844 }, hasTouch: w < 1000, isMobile: w < 700, serviceWorkers: 'block', reducedMotion: o.calm ? 'reduce' : 'no-preference' }), errs = [], off = [];
    await ctx.addInitScript((s) => { for (const [k, v] of Object.entries(s)) if (localStorage.getItem(k) == null) localStorage.setItem(k, v); }, o.store || {});
    if (o.flat) await ctx.addInitScript(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; });
    await ctx.route((u) => u.origin !== O, (r) => { const u = r.request().url(); if (u.includes('open-meteo') && !o.dry) return r.fulfill({ json: SKY }); if (!/open-meteo|fonts\.g|ntfy/.test(u)) off.push(u); return r.abort(); });
    if (o.nobot) await ctx.route('**/agency_bot.json*', (r) => r.fulfill({ status: 404, body: '' }));
    if (o.route) await o.route(ctx);
    const p = await ctx.newPage(); p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource|net::ERR/.test(m.text())) errs.push(m.text()); });
    await p.clock.install({ time: new Date(o.at || '2026-12-29T14:20:00Z') }); await p.goto(O + '/renaissance/agency.html', { waitUntil: 'load' });
    await p.waitForFunction(() => document.getElementById('a1-open').textContent, null, { timeout: 30000 }); await p.clock.runFor(1200);
    return { p, errs, off, t: (i) => p.evaluate((x) => document.getElementById(x).textContent, i), x: () => ctx.close(), fits: () => p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), nums: () => p.evaluate(() => [...document.querySelectorAll('#a1-run dd')].map((e) => e.textContent).join()) };
  }
  const NAME = 'Placeholder Heating & Air', WHY = 'It drops to 14\u00b0 Thursday night, and they have no website.';
  const look = async ([w, h, th]) => {
    const { p, errs, off, t, x, fits } = await open({ w, h, store: { 'ren.theme': th } }), at = `${w}x${h} ${th}`;
    const low = await p.evaluate(() => [Math.max(...['a1-why', 'a1-go', 'a1-day'].map((i) => document.getElementById(i).getBoundingClientRect().bottom)), document.querySelector('.tabbar').getBoundingClientRect().top]);
    check(`c. ${at}: the first screen says who and why, and holds the button`, await t('a1-name') === NAME && await t('a1-k') === 'Call first' && await t('a1-why') === WHY && low[0] <= low[1], [await t('a1-name'), await t('a1-why'), low]);
    check(`c. ${at}: no page errors, nothing wider than the screen, no other host`, !errs.length && await fits() && !off.length && await p.evaluate(() => document.documentElement.dataset.scheme) === th, [errs, off]);
    const small = await p.evaluate(() => [...document.querySelectorAll('main button, main a[href]')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.height < 43.5 || r.width < 43.5) && !e.closest('blockquote'); }).map((e) => e.id || e.className));
    check(`c. ${at}: every tap is 44 px`, !small.length, small);
    await x();
  };
  const J = [[390, 844], [375, 667], [820, 1180], [1440, 900], [1280, 720]].flatMap(([w, h]) => ['dark', 'light'].map((th) => () => look([w, h, th])));

  J.push(async () => { const { p, errs, t, x, fits, nums } = await open(), marks = () => p.evaluate(() => JSON.parse(localStorage.getItem('agency.leads.status.v1')));
    check('c. 0 is 0, everywhere', await t('a1-day') === '0 of 10 calls today' && await nums() === '0,0,0,0' && await t('a1-mrr') === '$0', await nums());
    check('c. only this trade', !(await p.evaluate(() => document.querySelector('main').textContent)).includes('Roof') && (await t('a1-list-s')).startsWith('4 to call now'), await t('a1-list-s'));
    const b = await p.locator('#a1-dial').boundingBox(), cx = b.x + b.width / 2, cy = b.y + b.height / 2, r = b.width / 2 * .94;
    await p.mouse.move(cx + r, cy); await p.mouse.down(); for (let i = 1; i < 9; i++) await p.mouse.move(cx + r * Math.cos(i * .0628), cy + r * Math.sin(i * .0628)); await p.mouse.up();
    check('c. turning the ring two clicks picks the third shop, and opens nothing', await t('a1-name') === 'Demo Air' && await t('a1-k') === '3 of 4' && !await p.locator('dialog[open]').count(), [await t('a1-name'), await t('a1-k')]);
    await p.focus('#a1-dial'); await p.keyboard.press('ArrowLeft'); const two = await t('a1-name'); await p.keyboard.press('End'); const end = await t('a1-name'); await p.keyboard.press('ArrowRight');
    check('c. the arrow keys turn it too, and it stops at the end', two.startsWith('Example') && end === 'Test Furnace' && await t('a1-name') === end && await p.locator('#a1-next').isDisabled(), [two, end]);
    await p.keyboard.press('Home'); await p.click('#a1-next'); const n1 = await t('a1-name'); await p.click('#a1-prev'); check('c. the two arrows work', n1.startsWith('Example') && await t('a1-name') === NAME);
    await p.locator('#a1-glass').tap();
    check('c. a tap on the glass opens the call: the words, the number search, how it went', await p.locator('#a1-call[open]').count() && (await t('ac-read')).includes(NAME) && (await p.locator('#ac-do a').getAttribute('href')).startsWith('https://www.google.com/search?q=Placeholder%20Heating') && await p.locator('#ac-res button').count() === 4, await t('ac-read'));
    await p.click('#ac-back details:first-of-type summary'); check('c. what to say back opens', (await p.locator('#ac-back details[open] p').textContent()) === CFG.back_at[0].you);
    await p.click('#ac-res [data-k=none]'); await p.clock.runFor(900);
    check('c. one tap logs it: the day counts one, the next shop is up, the other pages know', await t('a1-day') === '1 of 10 calls today' && (await t('a1-name')).startsWith('Example') && (await marks()).t0.s === 'called', [await t('a1-day'), await t('a1-name')]);
    await p.click('#a1-note button'); check('c. undo takes it back whole', await t('a1-day') === '0 of 10 calls today' && await t('a1-name') === NAME && await marks() === null && !await p.isVisible('#a1-note'));
    await p.click('#a1-go'); await p.click('#ac-res [data-k=show]');
    check("c. 'Wants to see it' goes straight to the sample", await p.locator('#a1-call[open]').count() && (await p.locator('#ac-do a').getAttribute('href')).endsWith(`/agency/demos/${CFG.sample.id}/`) && await p.locator('#ac-res [data-k=sent]').count() === 1);
    await p.click('#ac-res [data-k=yes]');
    check('c. they signed: one client, and the next step is the closing room', await nums() === '1,1,1,1' && await p.locator('#a1-note a').getAttribute('href') === '../agency/offers/close.html' && await t('a1-mrr') === '$' + CFG.offer.monthly, [await nums(), await t('a1-mrr')]);
    await p.click('#a1-go'); await p.click('#ac-never'); const left = await t('a1-list-s'); await p.reload({ waitUntil: 'load' }); await p.waitForFunction(() => document.getElementById('a1-open').textContent);
    check("c. 'Never call them again' holds after a reload", left.startsWith('2 to call now') && await t('a1-name') === 'Demo Air' && (await marks()).t1.s === 'dnc', [left, await t('a1-name')]);
    await p.click('#a1-list-btn'); check('c. the list shows everyone and where they stand', await p.locator('#al-rows .hs-row').count() === 4 && /Do not call/.test(await t('al-rows')) && /Client/.test(await t('al-rows')), await t('al-rows'));
    await p.click('#al-form button[type=submit]'); const err = await t('al-err'); await p.fill('#al-text', 'North Fake Air, Frederick, (301) 555-0142, no website\nOther Fake Heat, Urbana'); await p.click('#al-form button[type=submit]');
    check('c. his own list takes over, and an empty one is refused in words', err.includes('No shop found') && await t('a1-name') === 'North Fake Air' && (await t('a1-list-s')).includes('only on this phone'), [err, await t('a1-name')]);
    await p.click('#a1-go'); check('c. a number he pasted is one tap away in calling hours', await p.locator('#ac-do a').getAttribute('href') === 'tel:+13015550142'); await p.click('#a1-call [data-close]');
    await p.click('#a1-list-btn'); await p.click('#al-public'); check("c. and the bot's list comes back", await t('a1-name') === 'Demo Air', await t('a1-name'));
    await p.click('#a1-open-words button'); await p.fill('#a1-me-t', 'Sam'); await p.click('#a1-me button'); check('c. his first name goes into the words', (await t('a1-open-words')).includes('My name is Sam.') && !await p.isVisible('#a1-me'));
    await p.click('#a1-practice'); check('c. practice shows the words and logs nothing', (await t('ac-when')).includes('Practice') && !await p.isVisible('#ac-res') && await p.locator('#ac-do button').count() === 1); await p.keyboard.press('Escape');
    check('c. no page errors through all of it', !errs.length && await fits(), errs); await x(); });

  J.push(async () => { const { p, t, x } = await open({ at: '2026-12-29T03:30:00Z', dry: 1 }); await p.click('#a1-go');
    check('c. at night: it says when calls open, no dialler, and a call he made can still be logged', await t('a1-open') === 'Calls open tomorrow 8 am' && (await t('ac-when')).includes('Calls open tomorrow 8 am') && !await p.locator('#ac-do a[href^=tel]').count() && !await p.isVisible('#ac-res') && await p.isVisible('#ac-late'), [await t('a1-open'), await t('ac-when')]);
    await p.click('#ac-late'); check('c. (the four answers appear)', await p.isVisible('#ac-res')); check('c. no weather: the page does not mention any', !(await p.evaluate(() => document.querySelector('main').textContent)).includes('\u00b0') && (await t('a1-why')).startsWith('They have no website.'), await t('a1-why')); await x(); });
  J.push(async () => { const { t, x } = await open({ at: '2027-01-02T03:30:00Z' }); check('c. Sundays are left out: Friday night points to Saturday, and only where the rules allow', /^Calls open tomorrow 8 am$/.test(await t('a1-open')), await t('a1-open')); await x(); });
  J.push(async () => { const { t, x } = await open({ at: '2027-01-03T16:00:00Z' }); check('c. on a Sunday no calls: Monday 8 am', await t('a1-open') === 'Calls open tomorrow 8 am', await t('a1-open')); await x(); });
  J.push(async () => { const { t, x, errs } = await open({ store: { 'agency.calls.v1': '{broken' } }); check('c. a do-not-call list that cannot be read stops everything', await t('a1-k') === 'Stopped' && !errs.length, [await t('a1-k'), errs]); await x(); });
  J.push(async () => { const { p, t, x, errs } = await open({ nobot: 1 }); await p.click('#a1-go'); check('c. no bot file: an honest empty dial that asks for his list', await t('a1-name') === 'Add your list' && await p.locator('#a1-list[open]').count() === 1 && !errs.length, [await t('a1-name'), errs]); await x(); });
  J.push(async () => { const { p, t, x, errs } = await open({ calm: 1 }), n = () => p.evaluate(() => document.getAnimations().length), a = await n(); await p.click('#a1-next'); check('c. reduced motion: it works and nothing moves', a === 0 && await n() === 0 && (await t('a1-name')).startsWith('Example') && !errs.length, [a, errs]); await x(); });
  J.push(async () => { const { p, t, x, errs } = await open({ flat: 1 }); await p.click('#a1-next'); check('c. a phone without WebGL: the plain dial, every button works', (await t('a1-name')).startsWith('Example') && !await p.locator('#a1-cv.on').count() && !errs.length, errs); await x(); });
  J.push(async () => { const { p, x, errs } = await open({ store: { 'ren.theme': 'dark' } }), sch = () => p.evaluate(() => document.documentElement.dataset.scheme);
    const a = await sch(); await p.click('.thm-slot button'); await p.clock.runFor(600); const b = await sch(); check('c. the light / dark button turns the whole page, and the wall with it', a === 'dark' && b === 'light' && await p.locator('#a1-cv.on').count() === 1 && !errs.length, [a, b, errs]); await x(); });
  J.push(async () => { const { p, x } = await open(), errs = []; p.on('pageerror', (e) => errs.push(e.message)); await p.click('.a1-doors a[href="agency-all.html"]'); await p.waitForURL('**/agency-all.html'); await p.waitForFunction(() => /[0-9]/.test(document.getElementById('ab-status-main').textContent), null, { timeout: 20000 }).catch(() => 0);
    check('c. the quiet door opens the tab before, whole, and its back arrow leads here', await p.locator('#ab-deck').count() === 1 && await p.locator('.hs-back').getAttribute('href') === 'agency.html' && await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1) && !errs.length, errs); await x(); });
  J.push(async () => { const ctx = await br.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }), errs = []; await ctx.route((u) => u.origin !== O, (r) => r.abort()); const p = await ctx.newPage(); p.on('pageerror', (e) => errs.push(e.message));
    await p.goto(O + '/renaissance/agency.html?intro=1', { waitUntil: 'commit' }); const on = await p.waitForFunction(() => document.querySelector('.oly-intro.is-on'), null, { timeout: 9000 }).then(() => 1, () => 0), early = await p.locator('#a1-cv.on').count(), ready = await p.waitForFunction(() => document.getElementById('a1-go').onclick && document.getElementById('a1-open').textContent && !document.querySelector('#a1-cv.on'), null, { timeout: 6000, polling: 30 }).then(() => 1, () => 0); await p.waitForFunction(() => document.getElementById('a1-name') && document.getElementById('a1-name').textContent && !document.querySelector('.oly-intro'), null, { timeout: 12000 });
    const f = p.frames().length; check('c. the page draws its own dial only under the last, still picture, so the intro never stutters', early === 0, early); check('c. the buttons and the calling hours are ready before the dial is drawn', ready === 1, ready); check('c. the intro plays and hands the page back with nothing left over', on === 1 && f === 1 && await p.locator('#a1-cv.on').count() === 1 && !errs.length, [on, f, errs]); await ctx.close(); });
  J.push(async () => { const { p, x, errs } = await open(), cdp = await p.context().newCDPSession(p), r = await p.locator('#a1-glass').boundingBox(), X = r.x + r.width / 2, Y = r.y + r.height / 2;
    await p.evaluate(() => { window.__in = 0; document.getElementById('a1-call').addEventListener('click', () => __in++, true); });
    const press = async (path) => { await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: X, y: Y }] }); for (const [dx, w] of path) { await new Promise((g) => setTimeout(g, w)); if (dx) await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: X + dx, y: Y }] }); } await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await p.waitForTimeout(400); return p.locator('#a1-call[open]').count(); };
    const slow = await press([[0, 1000]]), inside = await p.evaluate(() => __in); if (slow) await p.click('#a1-call [data-close]'); const was = await p.locator('#a1-name').textContent(), slide = await press([[-20, 30], [-60, 30], [-90, 30]]);
    check('c. a slow press on the glass opens the call too, and the finger never presses anything on the sheet that opens', slow === 1 && inside === 0, [slow, inside]);
    check('c. a slide on the glass picks the next shop and opens nothing', slide === 0 && await p.locator('#a1-name').textContent() !== was && !errs.length, [slide, was, errs]); await x(); });
  J.push(async () => { const { p, t, x, errs } = await open({ route: (c) => c.route('**/top100core.js*', (r) => r.abort()) });
    check('c. the do-not-call check cannot load: nobody is shown, no number to press, and it says why', await t('a1-k') === 'Stopped' && /do-not-call/.test(await t('a1-why')) && !(await p.evaluate(() => document.querySelector('.a1-hero, main').textContent)).includes(NAME) && !await p.locator('a[href^="tel:"]').count() && !errs.length, [await t('a1-k'), await t('a1-name'), await t('a1-why'), errs]); await x(); });
  J.push(async () => { const { p, t, x } = await open({ store: { 'agency.calls.v1': JSON.stringify({ leads: [{ id: 'z', name: NAME, stage: 'dnc', optout: true }] }) }, route: async (c) => { await c.route('**/top100core.js*', async (r) => { await new Promise((g) => setTimeout(g, 1500)); await r.continue(); });
      await c.addInitScript(() => { window.__names = []; new MutationObserver(() => { const n = document.getElementById('a1-name'); if (n && n.textContent && __names.at(-1) !== n.textContent) __names.push(n.textContent); }).observe(document, { subtree: true, childList: true, characterData: true }); }); } });
    const seen = await p.evaluate(() => __names); check('c. a shop that said never call is not shown for even a moment, however slow the check loads', !seen.includes(NAME) && (await t('a1-name')).startsWith('Example'), seen); await x(); });
  // the parts do not depend on each other: four at a time
  J.unshift(J.splice(10, 1)[0]); await Promise.all([0, 1, 2, 3].map(async () => { while (J.length) await J.shift()(); }));
  await br.close(); srv.close(); console.log('DONE'); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
