/* the browser half of tests/test_home_a.py: node tests/home_a_page_check.js <site folder>. One JSON line per check: [name, ok, info] */
const { chromium } = require('./_still.cjs'), http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.resolve(process.argv[2] || 'tools/web_public'), IDS = ['trading', 'chart', 'data', 'jarvis', 'obsidian', 'planner', 'money', 'agency', 'personal'];
const say = (n, ok, info) => console.log(JSON.stringify([n, !!ok, info === undefined ? '' : info]));
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', svg: 'image/svg+xml', mp4: 'video/mp4', woff2: 'font/woff2' };
const srv = http.createServer((q, r) => {
  const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); let b; try { b = fs.readFileSync(f); } catch (e) { r.writeHead(404); return r.end(); }
  const h = { 'content-type': T[f.split('.').pop()] || 'application/octet-stream', 'accept-ranges': 'bytes' }, m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || '');
  if (m) { const s = +m[1], e = m[2] ? +m[2] : b.length - 1; r.writeHead(206, { ...h, 'content-range': `bytes ${s}-${e}/${b.length}` }); r.end(b.subarray(s, e + 1)); } else { r.writeHead(200, h); r.end(b); }
});
const audit = () => {
  const V = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; }, S = (e) => { const r = e.getBoundingClientRect(); return r.height < 43.5 || r.width < 43.5; };
  return { side: document.documentElement.scrollWidth - innerWidth, tiles: [...document.querySelectorAll('.hs-tile')].map((a) => [a.dataset.id, a.querySelector('span').textContent, a.getAttribute('href')]),
    taps: [...document.querySelectorAll('.hs a[href], .hs button, .hs summary, .hs input')].filter((e) => V(e) && S(e)).map((e) => e.outerHTML.slice(0, 80)) };
};
const vids = () => [...document.querySelectorAll('video')].filter((v) => !v.paused && v.readyState > 1).map((v) => v.currentSrc.split('/').pop().split('?')[0]);
srv.listen(0, '127.0.0.1', async () => {
  const url = `http://127.0.0.1:${srv.address().port}/renaissance/home.html`, b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), errs = [];
  const page = async (w = 402, theme = 'dark', k = {}) => {
    const c = await b.newContext({ viewport: { width: w, height: 874 }, hasTouch: true, serviceWorkers: 'block', timezoneId: 'America/New_York', ...k });
    await c.route((u) => u.hostname !== '127.0.0.1', (r) => r.abort()); await c.addInitScript((t) => { try { localStorage.setItem('ren.theme', t); } catch (e) { /* */ } }, theme);
    const p = await c.newPage(); p.on('pageerror', (e) => errs.push(e.message.slice(0, 200))); return p;
  };
  const main = async () => {
    const p = await page(); await p.goto(url + '?intro=0'); await p.waitForFunction(() => window.WALLET && WALLET.ready(), null, { timeout: 15000 }); await p.waitForTimeout(1500);
    const a = await p.evaluate(audit);
    say('c. nine tiles in order, each with one fact and a real page', a.tiles.map((t) => t[0]).join() === IDS.join() && a.tiles.every((t) => t[1] && !/undefined|NaN|null/.test(t[1]) && fs.existsSync(path.join(WEB, 'renaissance', t[2].split('?')[0]))), a.tiles);
    say('c. every tap is 44 px or more', !a.taps.length, a.taps);
    const body = await p.evaluate(() => document.querySelector('.hs').innerText); say('c. the PC start file, the phrase and the word FOMC are never on the page; the kicker is a day, not a clock', !/FOMC|START_BOT|phrase|\.bat/i.test(body) && /^\w{3}.\w{3}.\d{1,2}$/.test(await p.innerText('#wdate')), await p.innerText('#wdate'));
    const ck = await p.evaluate(() => WALLET.clocksOf([{ nm: 'ATLAS 25K', hard: '2026-12-30' }], [{ name: 'ATLAS 25K', hard: '2026-12-28' }, { name: 'Rapid EOD 25K', hard: '2026-12-28' }, { name: 'rapid2', hard: '2026-12-29' }, { name: 'Zlarior 50K', hard: '2026-12-29' }, { name: 'Zlarior 25K #2', hard: '2026-12-20' }], '2026-12-25').map((c) => c.d + ' ' + c.n));
    say('c. the 7-day clocks: accounts by last day, the PC post wins over the week file, a past day is not shown', ck.join() === '2026-12-28 1,2026-12-29 2,2026-12-30 1', ck);
    say('c. nothing says a trade happens by itself', !/by itself|keep-alive (on|does)/i.test(body));
    const up = await p.locator('#haUpL .hs-row').count(); say('c. Coming up shows two or three rows, or is folded away', up >= 2 && up <= 3 || await p.evaluate(() => document.querySelector('#haUp').hidden), up);
    const v0 = await p.evaluate(vids); await p.evaluate(() => document.querySelector('#card-planner').scrollIntoView({ block: 'center' })); await p.waitForTimeout(1500); const v1 = await p.evaluate(vids);
    say('c. one video at a time: the summit, then the tile in the middle', v0.join() === 'hs-home-peak.mp4' && v1.length === 1 && /^hs-home-a-/.test(v1[0]), [v0, v1]);
    await p.fill('#wfind', 'payout'); const n = await p.locator('#wres a').count(); await p.fill('#wfind', 'zzqq'); const none = await p.innerText('#wres'); await p.fill('#wfind', '');
    say('c. find: a word finds pages, nonsense says so, empty closes it', n > 0 && /Nothing called/.test(none) && await p.evaluate(() => document.querySelector('#wres').hidden), [n, none]);
    const d = await p.evaluate(() => WALLET.diffOf({ acc: { A: 400 }, dec: 1, ag: 30 }, { acc: { A: 460, B: 10 }, dec: 2, ag: 28 }).map((x) => x.v)), same = await p.evaluate(() => WALLET.diffOf({ acc: { A: 1 }, dec: 1, ag: 3 }, { acc: { A: 1 }, dec: 1, ag: 3 }).length);
    say('c. since you last looked: a balance, a decision, drafts; a new account is not a gain; the same = nothing', d.join('|') === '+$60||\u22122' && same === 0, d);
    await p.evaluate(() => localStorage.setItem('oly.home.seen.v1', JSON.stringify({ t: 1, acc: {}, dec: 0, ag: 1 }))); await p.reload(); await p.waitForFunction(() => window.WALLET && WALLET.ready(), null, { timeout: 15000 }); await p.waitForTimeout(1500);
    const nw = await p.evaluate(() => [document.querySelector('#haNew').hidden, document.querySelector('#haNewL').innerText]); say('c. a real change since the last visit is shown', nw[0] === false && /Agency drafts/.test(nw[1]), nw);
    await p.click('#card-money'); await p.waitForLoadState('load'); const at = p.url(); await p.goBack(); await p.waitForTimeout(1500);
    const y = await p.evaluate(() => scrollY); say('c. a tile opens its page; Back returns to the same place, not the top', /money\.html/.test(at) && y > 100, [at, y]);
    await p.context().close();
  };
  const plan = async () => {
    const p = await page(); await p.clock.install({ time: new Date('2026-12-28T10:00:00-05:00') });
    await p.route('**/business/decisions.json*', (r) => r.fulfill({ json: { v: 1, updated: '2026-12-27', items: [], todo: [{ id: 't', ask: true, what: 'ATLAS back on, yes or no?', by: 'Sun Jan 3', until: '2027-01-05' }] } }));   // the owner's real list may have no open question
    await p.goto(url + '?intro=0'); await p.waitForFunction(() => window.WALLET && WALLET.ready(), null, { timeout: 20000, polling: 200 }); await p.waitForTimeout(1200);
    const f = () => p.evaluate(() => [WALLET.card('planner').fact, WALLET.card('trading').fact]), empty = await f(), set = (ev, tk) => p.evaluate(([e, t]) => { localStorage.setItem('ren.planner.v2', JSON.stringify({ kind: 'olympus-planner', v: 2, events: e })); localStorage.setItem('ren.planner.tasks', JSON.stringify(t)); }, [ev, tk]);
    const D = '2026-12-28', go = async () => { await p.reload(); await p.waitForFunction(() => window.WALLET && WALLET.ready(), null, { timeout: 20000, polling: 200 }); await p.waitForTimeout(1200); return (await f())[0]; };
    await set([{ id: 'a', title: 'Early', day: D, start: '08:00', end: '09:00' }, { id: 'b', title: 'Gym', day: D, start: '11:30', end: '12:30' }], [{ text: 'Call the bank' }]); const next = await go();
    await set([{ id: 'a', title: 'Work', day: '2026-12-21', start: '09:30', end: '12:00', repeat: 'weekly' }], []); const on = await go();
    await set([{ id: 'a', title: 'Early', day: D, start: '08:00', end: '09:00' }], []); const over = await go(); await set([], [{ text: 'call the bank' }]); const task = await go();
    say("c. Planner tile: nothing planned yet, the next block, the one running, nothing more, else today's first task", [empty[0], next, on, over, task].join('|') === 'Nothing planned yet|11:30 AM Gym|Now: Work|Nothing more today|Call the bank', [empty, next, on, over, task]);
    say('c. Trading tile: the open trading decision', /^ATLAS .*\?$/.test(empty[1]), empty[1]);
    const two = () => p.evaluate(() => ['chart', 'obsidian'].map((id) => { const c = WALLET.card(id), a = document.querySelector(`.ha-tile[data-id="${id}"], [data-id="${id}"] a, a[data-id="${id}"]`); return [c.fact, a ? (a.getAttribute('href') || '') : '']; })), first = await two();
    await p.evaluate(() => localStorage.setItem('jarvis.vault', JSON.stringify({ repo: 'me/made-up-vault', token: 'made-up-key', branch: 'main' }))); await go(); const keyed = await two();
    say('c. Chart and Obsidian boxes: a fact each; Obsidian says connect once, then your second brain', !!first[0][0] && first[1][0] === 'Connect it once' && keyed[1][0] === 'Your second brain' && /second-brain\.html$/.test(keyed[1][1]), [first, keyed]); await p.context().close();
  };
  const width = async ([w, th]) => {
    const p = await page(w, th); await p.goto(url + '?intro=0#data'); await p.waitForTimeout(1800); const a = await p.evaluate(audit), o = await p.evaluate(() => [document.querySelector('#pages-data').open, document.documentElement.dataset.scheme]);
    say(`c. ${w} px ${th}: no sideways scroll, 44 px taps, #data opens Data's pages`, a.side <= 0 && !a.taps.length && o[0] && o[1] === th, [a.side, a.taps, o]); if (process.argv[3]) { await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(300); await p.screenshot({ path: `${process.argv[3]}/w${w}.png` }); } await p.context().close();
  };
  const calm = async () => { const p = await page(402, 'dark', { reducedMotion: 'reduce' }); await p.goto(url + '?intro=0'); await p.waitForTimeout(1500); const v = await p.evaluate(vids); say('c. reduced motion: the picture stays still', !v.length, v); await p.context().close(); };
  const film = async () => {
    const p = await page(); await p.goto(url + '?intro=1'); await p.waitForFunction(() => document.documentElement.classList.contains('forge-on'), null, { timeout: 8000 }); const during = await p.evaluate(() => document.documentElement.className);
    await p.waitForFunction(() => !document.documentElement.classList.contains('forge-on'), null, { timeout: 60000 }); await p.waitForTimeout(2600);
    const o = await p.evaluate(() => ({ c: document.documentElement.className, fly: document.querySelectorAll('.ha-fly').length, op: ['.hs-say', '.hs-next', '.ha-body', '#wname', '#haView'].map((s) => getComputedStyle(document.querySelector(s)).opacity) }));
    say('c. the whole film plays, then the page is there: nothing left hidden, the flying word is gone', /ha-rest/.test(during) && !/ha-/.test(o.c) && !o.fly && o.op.every((x) => x === '1'), [during, o]); await p.context().close();
  };
  let bad = 0; const safe = (n, f) => f().catch((e) => { bad = 1; say('c. ' + n, false, e.message.slice(0, 300)); });
  await safe('main', main); await Promise.all([safe('film', film), (async () => { for (const w of [[320, 'light'], [402, 'light'], [768, 'dark'], [1280, 'light']]) await safe('width', () => width(w)); await safe('calm', calm); await safe('plan', plan); })()]);
  say('c. no page error anywhere', !errs.length, errs); await b.close(); srv.close(); process.exit(bad);
});
