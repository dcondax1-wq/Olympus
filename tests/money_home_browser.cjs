/* The Money home screen in a phone-size browser (node Playwright). Run by tests/test_money_home.py; prints one JSON list of [name, ok, detail].
 * Serves tools/web_public from a local port, answers nothing off that origin, writes nothing. */
const { chromium } = require('./_still.cjs'), http = require('http'), fs = require('fs'), path = require('path');
const W = path.join(__dirname, '..', 'tools', 'web_public'), OUT = [];
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.mp4': 'video/mp4', '.svg': 'image/svg+xml' };
const check = (n, ok, d) => OUT.push([n, !!ok, ok ? '' : JSON.stringify(d === undefined ? null : d).slice(0, 500)]);
const now = (over) => ({ v: 1, updated: '2026-12-25T09:00:00-05:00', hold: { until: '2027-01-05' },
  now: [['ATLAS (Builder 25K)', '$429 profit (MFFU counts from $0), $546.04 of room. First payout: $250 at $1,350 ($921 to go). Then $1,000 at $2,100. [PC last report, Dec 23 15:11 ET]', 'funded']],
  week: [{ date: '2026-12-28', what: 'Monday, by 2:45 PM ET (before 3:15 PM ET is the last moment): x', why: 'MFFU can close an account after 7 days without a trade. Last day Mon Dec 28.' }],
  ladder: [{ id: 'atlas_funded', date: '2026-11-17', status: 'done' }, { id: 'pay1', status: 'next', what: 'First payout: fixture', detail: 'x. If ATLAS trades again from Jan 5: about 39 in 100 to get there by Jan 31 in a 2026-like market, 9 in 100 in a 2021-25-like one; account lost first: 11 and 32 in 100.' }], ...over });
const TRUTH = { v: 1, asof: '2026-12-25T09:00:00', realized: { state: 'ok', total: 700, items: [{ date: '2026-12-02', usd: 700 }] },
  spent: { state: 'ok', confirmed_total: 120, items: [{ date: '2026-12-03', what: 'Fixture eval', usd: 120 }], drafts: [{ date: '2026-12-04', what: 'Fixture draft eval', usd: 55.5 }], draft_total: 55.5, questions: [] },
  open: { state: 'ok', total: 4321, items: [{ name: 'ATLAS', stage: 'funded', profit: 4321 }] }, projections: [{ id: 'atlas_month', label: 'ESTIMATE: fixture a month', usd: 382, range: { bad_market: -2, good_market: 568 }, asof: '2026-11-16' }] };
const WEEK = { weeks: [{ current: true, clock: [{ name: 'ATLAS 25K', due: '2026-12-27', hard: '2026-12-28' }, { name: 'Rapid EOD 25K', due: '2026-12-27', hard: '2026-12-28' }, { name: 'Zlarior 50K', due: '2026-12-28', hard: '2026-12-29' }], accounts: [{ name: 'ATLAS', now: '$50,012' }] }] };
function serve(over) {
  return new Promise((r) => { const s = http.createServer((q, a) => {
    const u = q.url.split('?')[0]; if (u in over) { if (over[u] == null) { a.statusCode = 404; return a.end(); } a.setHeader('content-type', 'application/json'); return a.end(JSON.stringify(over[u])); }
    fs.readFile(path.join(W, u), (e, d) => { if (e) { a.statusCode = 404; return a.end(); } a.setHeader('content-type', TYPE[path.extname(u)] || 'application/octet-stream'); a.end(d); });
  }).listen(0, '127.0.0.1', () => r([s, `http://127.0.0.1:${s.address().port}/renaissance/money.html?intro=0`])); });
}
async function phone(br, o = {}) {
  const c = await br.newContext({ viewport: { width: o.w || 402, height: o.h || 874 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true, acceptDownloads: true, reducedMotion: o.calm ? 'reduce' : 'no-preference' });
  await c.route((u) => u.hostname !== '127.0.0.1', (r) => r.abort());
  const p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(String(e))); await p.clock.setFixedTime(new Date('2026-12-25T15:00:00Z')); return p;
}
const T = (p, id) => p.evaluate((i) => { const e = document.getElementById(i); return e ? e.textContent.trim() : null; }, id);
const lit = (p) => p.evaluate(() => { const c = document.querySelector('#coin canvas'); if (!c || !c.width) return -1; const d = c.getContext('2d').getImageData(0, 0, c.width, Math.round(c.height * .6)).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 110 && d[i] > 150) n++; return n; });

async function main(br) {
  const [s, url] = await serve({ '/business/goals.json': now(), '/nq/week_review.json': WEEK, '/money/truth.json': TRUTH }), p = await phone(br, { calm: true });
  await p.goto(url); await p.waitForTimeout(700);
  const h = { k: await T(p, 'hK'), n: await T(p, 'hNum'), s: await T(p, 'hSub'), nT: await T(p, 'nT') };
  check('b. hero: $921 to go, $429 of $1,350, $250 comes out, $200 is his; the next date under it', h.n === '$921 to go' && /\$429 of \$1,350/.test(h.s) && /\$250 comes out and \$200 is yours/.test(h.s) && h.nT === '2 accounts need a trade by Dec 28' && await T(p, 'nS') === 'Start the bot by 2:45 PM ET.', h);
  check('b. the slider starts at its own pace ($429 over the weeks since Nov 17) and counts trading days from Jan 5', await T(p, 'wkDate') === 'Mon Mar 22' && await T(p, 'wkUsd') === '$85' && /if trading restarts Jan 5$/.test(await T(p, 'wkIf')), [await T(p, 'wkDate'), await T(p, 'wkUsd')]);
  check('b. the tested odds stand under the date, above the slider and the tab bar; the lose-first number is in the fold', (await Promise.all(['odJ0', 'odJ1', 'odL0', 'odL1'].map((i) => T(p, i)))).join() === '39,9,11,32' && await T(p, 'odBox') === 'Tested chance of a payout by Jan 31: 39 in 100 in a market like 2026, 9 in 100 like 2021-25' && await p.evaluate(() => { const q = (i) => document.getElementById(i).getBoundingClientRect(); return q('odBox').top >= q('wkDate').bottom - 1 && q('odBox').bottom <= q('wk').top + 1 && q('wk').bottom <= document.querySelector('.tabbar').getBoundingClientRect().top; }), await T(p, 'odBox'));
  const b0 = await p.locator('#wk').boundingBox(), l0 = await lit(p);
  await p.touchscreen.tap(b0.x + b0.width - 15, b0.y + b0.height / 2); await p.waitForTimeout(150);
  const fast = [await T(p, 'wkUsd'), await T(p, 'wkDate'), await T(p, 'odBox')];
  check('b. a finger on the far end: about $600 a week, a January date, the odds still there', Number(fast[0].slice(1)) >= 580 && /Jan/.test(fast[1]) && /by Jan 31: 39 in 100/.test(fast[2]), fast);
  check('b. the weeks on the ring follow the slider (other pixels)', l0 > 0 && await lit(p) !== l0, l0);
  await p.click('#wkOwn'); check('b. one tap brings its own pace back', await T(p, 'wkDate') === 'Mon Mar 22');
  const cash = [await T(p, 'oIn'), await T(p, 'oOut'), await T(p, 'oNet'), await T(p, 'cashN'), await T(p, 'simT')];
  check('b. real cash $700 in, $120 out, $580 net; sim profit never in it and said so', cash[0] === '$700' && cash[1] === '$120' && cash[2] === '$580' && /sim profit, not cash/.test(cash[3]) && /3:11 PM ET/.test(cash[3]) && await T(p, 'evN') === 'Evals so far: $120 spent, $700 paid out.' && cash[4] === '+$4,321', cash);
  await p.evaluate(() => localStorage.setItem('ren.personal.home', JSON.stringify({ bills7: 2, late: 1 }))); await p.reload(); await p.waitForTimeout(600);
  check('b. a late bill on the Personal page comes first', await T(p, 'bSum') === '1 late, 2 due in 7 days', await T(p, 'bSum')); await p.evaluate(() => localStorage.removeItem('ren.personal.home')); await p.reload(); await p.waitForTimeout(600);
  /* one-tap add, edit, delete, undo, export, import */
  await p.click('#bills .mo-plus'); await p.waitForTimeout(100);
  check('b. + on Bills opens its form with the cursor in it', await p.evaluate(() => document.activeElement.id === 'rLab' && document.getElementById('fRec').offsetHeight > 0));
  await p.fill('#rLab', 'Rent'); await p.fill('#rUsd', '1450'); await p.fill('#rDay', '1'); const f3 = await p.evaluate(() => [...document.querySelectorAll('#fRec input, #fRec select')].filter((e) => e.checkVisibility()).map((e) => e.id).join()), says = await T(p, 'rMore'); check('b. a bill asks three things; the folded rest says what it will save', f3 === 'rLab,rUsd,rDay' && says === 'Personal bill, since Dec 2026. Change', [f3, says]); await p.click('#fRec [type=submit]');
  check('b. the bill shows folded: what, how much, when', await T(p, 'bSum') === 'Rent $1,450, Jan 1' && /1,450 a month/.test(await T(p, 'bMonth')), await T(p, 'bSum'));
  await p.click('#income .mo-plus'); await p.fill('#inLab', 'fixture job'); await p.selectOption('#inSrc', 'mercury'); await p.fill('#inUsd', '1234'); await p.click('#fIn [type=submit]');
  await p.reload(); await p.waitForTimeout(600); await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; }));
  const l = await T(p, 'iList'), x = await T(p, 'xList');
  check('b. entries survive a reload, "entered by you"; the payout is apart; the draft is not counted', /fixture job/.test(l) && /entered by you/.test(l) && /MFFU payout \$700/.test(l) && /waiting for your yes, not counted/.test(x), [l, x]);
  await p.fill('#pJob', '2000'); await p.click('#fPlan [type=submit]');
  check('b. Freedom: need $2,857; sim and estimates not counted', /\$2,857/.test(await T(p, 'fNeed')) && /fixture a month/.test(await T(p, 'fNot')) && /ESTIMATE/.test(await T(p, 'oProj')));
  await p.click('#iList .xbtn'); const gone = !/fixture job/.test(await T(p, 'iList')); await p.click('#toastUndo');
  check('b. delete, then Undo brings it back', gone && /fixture job/.test(await T(p, 'iList')));
  const [dl] = await Promise.all([p.waitForEvent('download'), p.click('#kExp')]); const ex = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
  check('b. export holds the entries', ex.kind === 'olympus-money-entries' && ex.income.length === 1 && ex.recur.length === 1);
  await p.fill('#kTxt', '{"kind":"other"}'); await p.click('#kImp'); check('b. a foreign file is refused', /not an Olympus money export/.test(await T(p, 'kMsg')));
  check('b. the full road (floor, next payout) draws inside its fold', await p.evaluate(() => { const c = document.querySelector('#road canvas'); return !!c && c.width > 100 && /closes/.test(document.getElementById('road').innerText); }));
  /* everything open: sizes */
  const z = await p.evaluate(() => { const v = (e) => e.offsetWidth && getComputedStyle(e).visibility !== 'hidden';
    const small = [...document.querySelectorAll('main *')].filter((e) => v(e) && !e.closest('svg,.sr-only,[data-botlight]') && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 13).map((e) => e.className + ':' + e.textContent.slice(0, 20));
    const taps = [...document.querySelectorAll('main button, main summary, main a, main select, main input:not([type=checkbox]):not(.sr-only)')].filter(v).filter((e) => { const r = e.getBoundingClientRect(); return r.height < 43.5 && !e.closest('[data-botlight]'); }).map((e) => e.id + '.' + e.className + ':' + e.textContent.slice(0, 20));
    return { small: small.slice(0, 6), taps: taps.slice(0, 6) }; });
  check('b. with every fold open: text 13 px or more, taps 44 px or more', !z.small.length && !z.taps.length, z);
  const late = await p.evaluate(async () => { const E = [...document.querySelectorAll('main *')].slice(0, 400), snap = () => E.map((e) => { const c = getComputedStyle(e); return c.backgroundColor + c.color + c.borderTopColor; }); document.startViewTransition = undefined; window.OlyTheme.toggle(); const a = snap(); await new Promise((r) => setTimeout(r, 700)); const b = snap(); return a.filter((q, i) => q !== b[i]).length; });
  check('b. light / dark changes every colour at once', late <= 2, late); check('b. no page error', !p.errs.length, p.errs); await p.context().close();

  const m = await phone(br); await m.goto(url); await m.waitForTimeout(2600);
  const a = await m.evaluate(() => { const v = document.querySelector('#coin video'); return { still: document.querySelector('#coin img').naturalWidth, n: document.querySelectorAll('video').length, src: v && v.src, play: v ? !v.paused : null, num: document.getElementById('hNum').textContent }; });
  check('b. with motion: the still is there, one loop only, the number finished its roll at $921', a.still > 1000 && a.n <= 1 && a.num === '$921 to go', a);
  const rest = await m.evaluate(async () => { const P = CanvasRenderingContext2D.prototype, was = P.clearRect; let n = 0; P.clearRect = function (...a) { n++; return was.apply(this, a); }; const w = (t) => new Promise((r) => setTimeout(r, t)); await w(500); const still = n; const s = document.getElementById('wk'); s.value = 300; s.dispatchEvent(new Event('input')); await w(200); P.clearRect = was; return [still, n]; });
  check('b. at rest the ring is not redrawn; the slider redraws it', rest[0] === 0 && rest[1] > 0, rest);
  await m.evaluate(() => scrollTo(0, 1500)); await m.waitForTimeout(400); check('b. off screen the loop sleeps', await m.evaluate(() => { const v = document.querySelector('#coin video'); return !v || v.paused; })); check('b. no page error with motion', !m.errs.length, m.errs); await m.context().close();
  await Promise.all([[320, 568], [375, 667], [390, 844], [430, 932], [768, 1024], [1440, 900]].map(async ([w, hh]) => { const q = await phone(br, { w, h: hh, calm: true }); await q.goto(url); await q.waitForTimeout(700);
    const g = await q.evaluate(() => ({ sw: document.documentElement.scrollWidth, cut: [...document.querySelectorAll('#hNum, .mo-cash b, #wkDate')].filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.id) })); check(`b. ${w} x ${hh}: nothing sideways, no number cut`, g.sw <= w && !g.cut.length && !q.errs.length, g); await q.context().close(); }));
  s.close();
}
async function edges(br) {
  const run = async (name, over, fn) => { const [s, url] = await serve({ '/money/truth.json': null, '/nq/week_review.json': null, ...over }), p = await phone(br, { calm: true }); await p.goto(url); await p.waitForTimeout(700); const r = await fn(p); check(name, r === true && !p.errs.length, [r, p.errs]); await p.context().close(); s.close(); };
  await run('c. no plan file: said plainly, no slider, no made-up number, the entries still work', { '/business/goals.json': null }, async (p) => (await T(p, 'hNum') === 'The plan file did not load' && await p.locator('#when').isHidden() && await p.locator('#next').isHidden() && /did not load/.test(await T(p, 'lead')) && await T(p, 'oOut') === '\u2014' && /did not load/.test(await T(p, 'evN'))) || await T(p, 'hNum'));
  const neg = now(); neg.now[0][1] = '-$120 profit (MFFU counts from $0), $80 of room. First payout: $250 at $1,350 ($1,470 to go). [PC last report, Jan 8 15:11 ET]'; neg.updated = '2027-01-09';
  await run('c. a loss: $1,470 to go, no "own pace", an empty ring', { '/business/goals.json': neg }, async (p) => (await T(p, 'hNum') === '$1,470 to go' && await T(p, 'simT') === 'ATLAS \u2212$120' && await p.locator('#wkOwn').isHidden() && /\u2212\$120 of/.test(await T(p, 'hSub'))) || await T(p, 'hSub'));
  const w = now(); w.ladder[1].detail = 'If ATLAS trades: new words.'; await run('c. no odds file: said, no table, the next date of the plan instead of the clock', { '/business/goals.json': w }, async (p) => (await p.locator('#odds').isHidden() && /only arithmetic/.test(await T(p, 'odBox')) && await T(p, 'nT') === 'Next date: Mon Dec 28') || await T(p, 'odBox'));
  const d = now(); d.now[0][1] = d.now[0][1].replace('$429', '$1,360').replace('($921 to go)', '($0 to go)'); await run('c. reached: says so, the slider is gone', { '/business/goals.json': d }, async (p) => (await T(p, 'hNum') === 'Reached' && await p.locator('#when').isHidden()) || await T(p, 'hNum'));
}
(async () => { const br = await chromium.launch(); try { await Promise.all([main(br), edges(br)]); } catch (e) { check('the browser run finished', false, String(e)); } await br.close(); console.log(JSON.stringify(OUT)); })();
