/* HOME C's page checks, started by tests/test_home_c.py (HC_ORIGIN = the local copy of the site). One '@@@ {json}' line per check.
 * The parts run side by side, each in its own phone-sized context; anything off the local site is refused. */
const { chromium } = require('playwright');
const O = process.env.HC_ORIGIN, PAGES = JSON.parse(process.env.HC_PAGES), TAPS = process.env.HC_TAPS, URL0 = O + '/renaissance/home-c.html?intro=0';
const check = (name, ok, info) => console.log('@@@ ' + JSON.stringify({ name, ok: !!ok, info: info === undefined ? '' : info }));
const READY = () => window.HOMEC && window.HOMEC.ready() && document.querySelector('#wnow b').textContent !== 'Checking your day';
const gold = async (p, w) => { const g = await p.evaluate(`(${process.env.HC_GOLD})()`); check('no gold (' + w + ')', !g.length, g.slice(0, 3)); };
const NEAR = { timeout: 20000 };
const lum = (c) => { const f = c.map((v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };

async function open(br, { w = 402, h = 874, calm = false, st = {}, url = URL0 } = {}) {
  const c = await br.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, timezoneId: 'America/New_York', reducedMotion: calm ? 'reduce' : 'no-preference' });
  const p = await c.newPage(), errs = [];
  p.on('pageerror', (e) => { if (!/ViewTransition opt-in/.test(String(e))) errs.push(String(e)); });
  await p.route((u) => !u.href.startsWith(O), (r) => r.abort());
  await p.addInitScript((o) => { for (const k in o) if (localStorage.getItem(k) == null) localStorage.setItem(k, o[k]); }, st);
  await p.goto(url, { waitUntil: 'load' });
  return { c, p, errs };
}
const settle = async (p) => { await p.waitForFunction(READY, null, { timeout: 30000 }); await p.waitForTimeout(900); };

/* the words over the picture: the picture is shot without them, then each word's colour is held against the 95th-percentile brightness behind it */
async function contrast(p) {
  const T = await p.evaluate(() => [...document.querySelectorAll('#wname, #sayK, #sayL, #sayS, #back, #far span, #far b, #marks a:not([hidden]) span, #marks a:not([hidden]) b')].filter((n) => n.textContent && n.offsetParent).map((n) => { const g = document.createRange(); g.selectNodeContents(n); const r = g.getBoundingClientRect(); return { t: n.textContent, c: getComputedStyle(n).color.match(/[\d.]+/g).slice(0, 3).map(Number), r: [r.left, r.top, r.width, r.height] }; }));
  const s = await p.addStyleTag({ content: '#hero h1, #hero a *, #hero p, #back { color: transparent !important; text-shadow: none !important }' }); await p.waitForTimeout(120);
  const img = (await p.screenshot()).toString('base64'); await s.evaluate((n) => n.remove());
  const B = await p.evaluate(async ([b64, rs]) => { const i = new Image(); i.src = 'data:image/png;base64,' + b64; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0); const k = i.width / innerWidth;
    return rs.map((r) => { const d = x.getImageData(...r.map((v) => Math.max(1, Math.round(v * k)))).data, a = []; for (let j = 0; j < d.length; j += 4) a.push([d[j], d[j + 1], d[j + 2]]); a.sort((m, n) => (.21 * m[0] + .72 * m[1] + .07 * m[2]) - (.21 * n[0] + .72 * n[1] + .07 * n[2])); return [a[Math.floor(a.length * .05)], a[Math.floor(a.length * .95)]]; }); }, [img, T.map((x) => x.r)]);
  return T.map((x, i) => { const f = lum(x.c); return [Math.round(10 * Math.min(...B[i].map((b) => { const v = lum(b); return (Math.max(f, v) + .05) / (Math.min(f, v) + .05); }))) / 10, x.t]; }).sort((a, b) => a[0] - b[0]);
}

async function main(br) {
  const { c, p, errs } = await open(br); await settle(p);
  const got = await p.evaluate(() => [...document.querySelectorAll('#wall a')].map((a) => a.getAttribute('href')));
  check(`all ${PAGES.length} pages of rooms.js are linked`, JSON.stringify(got) === JSON.stringify(PAGES), [got.length, PAGES.length]);
  check('chart, Spider Picks, bot light, theme button, search and the seven places are there', await p.evaluate(() => ['#wchart', '#pfcard', '[data-botlight]', '.thm-btn', '#wfind'].every((s) => document.querySelector(s)) && document.querySelectorAll('#dock a').length === 8));
  const taps = await p.evaluate(`(${TAPS})()`); check('taps 44 px or more', !taps.length, taps.slice(0, 4));
  check('no sideways scroll', await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  const small = await p.evaluate(() => [...document.querySelectorAll('body *')].filter((n) => n.offsetParent && [...n.childNodes].some((k) => k.nodeType === 3 && k.textContent.trim()) && parseFloat(getComputedStyle(n).fontSize) < 13 && !n.closest('.sr-only')).map((n) => n.textContent.trim().slice(0, 30)));
  check('no words under 13 px', !small.length, small.slice(0, 5));

  const top = await p.evaluate(() => [document.querySelectorAll('#marks a:not([hidden])').length, document.querySelectorAll('#dock a')[1].getBoundingClientRect().bottom, document.querySelector('#wnow').textContent]);
  check('first screen: three labels at most, the first row of places whole, and no word that the keep-alive runs by itself', top[0] <= 3 && top[1] <= 874 && !/Keep-alive is on/.test(top[2]), top);
  await p.locator('#findgo').tap(); check('the search button opens the search', await p.evaluate(() => document.activeElement.id === 'wfind')); await p.evaluate(() => document.activeElement.blur()); await p.waitForTimeout(700); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(400);
  await gold(p, 'dark');

  /* a real finger: drag ahead, look, let go */
  const cdp = await c.newCDPSession(p), touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
  await touch('touchStart', 60, 380); for (let i = 1; i <= 12; i++) { await touch('touchMove', 60 + i * 18, 380); await p.waitForTimeout(25); }
  await p.waitForFunction(() => HOMEC.offset() > 24 * 36e5, null, NEAR).catch(() => {});
  const a = await p.evaluate(() => [HOMEC.offset() / 36e5, document.querySelector('#sayK').textContent]);
  await touch('touchEnd'); await p.waitForFunction(() => HOMEC.offset() === 0, null, NEAR).catch(() => {});
  check('a finger on the picture looks days ahead, letting go returns to now', a[0] > 24 && a[1] === 'Looking ahead' && await p.evaluate(() => HOMEC.offset() === 0 && document.querySelector('#sayK').textContent !== 'Looking ahead'), a);
  check('the drag opened no page and did not scroll', /home-c/.test(p.url()) && await p.evaluate(() => scrollY) === 0);
  await touch('touchStart', 200, 600); for (let i = 1; i <= 10; i++) { await touch('touchMove', 200, 600 - i * 30); await p.waitForTimeout(16); } await touch('touchEnd'); await p.waitForTimeout(500);
  check('a finger up the picture still scrolls the page', await p.evaluate(() => scrollY > 100 && HOMEC.offset() === 0), await p.evaluate(() => [scrollY, HOMEC.offset()])); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(300);
  await p.locator('#days button').nth(3).tap(); await p.waitForFunction(() => HOMEC.offset() > 40 * 36e5, null, NEAR).catch(() => {}); await p.waitForTimeout(1500);
  check('a tapped day stays, with a way back', await p.locator('#back').isVisible() && await p.locator('#days button').nth(3).getAttribute('aria-current') === 'date');
  const C = await contrast(p); check('words over the picture 4.5:1 or better (3 days ahead)', C[0][0] >= 4.5, C.slice(0, 5));
  await p.locator('#back').tap(); await p.waitForFunction(() => HOMEC.offset() === 0, null, NEAR).catch(() => {}); check('Back to now returns', await p.locator('#back').isHidden());

  await p.fill('#wfind', 'payout'); await p.locator('#wres a').first().click(); await p.waitForURL(/payouts/); await p.goBack({ waitUntil: 'load' }); await settle(p);
  check('Back = the search as he left it', await p.inputValue('#wfind') === 'payout' && await p.locator('#wres a').count() > 0);
  check('0 page errors', !errs.length, errs.slice(0, 3)); await c.close();
}
const ST = { 'ren.theme': 'light', 'ren.planner.v2': JSON.stringify({ kind: 'olympus-planner', v: 2, events: [{ id: 'e', title: 'Gym', cal: 'fitness', day: '2026-12-01', start: '07:00', end: '07:30', repeat: 'daily' }, { id: 'f', title: 'Client call', cal: 'business', day: '2026-12-01', start: '15:00', end: '15:30', repeat: 'daily' }], prefs: {} }) };
async function light(br) {   /* his own things on the line (made up), a small phone, light, #trading */
  const { c, p, errs } = await open(br, { w: 375, h: 667, st: ST, url: URL0 + '#trading' }); await settle(p);
  check('#trading opens that list', await p.evaluate(() => document.querySelector('#all-trading').open && scrollY > 300)); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(500);
  const C = await contrast(p); check('words over the picture 4.5:1 or better (now, small phone, light)', C[0][0] >= 4.5, C.slice(0, 5));
  await gold(p, 'light');
  const b = await p.evaluate(() => document.querySelector('#wnow').getBoundingClientRect().bottom); check('the next thing is on the first screen of a small phone', b <= 667, b);
  await p.locator('#marks a:not([hidden])').first().tap(); await p.waitForURL(/planner/, { timeout: 10000 }).catch(() => {});
  check('a tap on a label opens its page; 0 errors in light', /planner/.test(p.url()) && !errs.length, [p.url(), errs.slice(0, 2)]); await c.close();
}
async function still(br) {
  const { c, p, errs } = await open(br, { calm: true, st: ST }); await settle(p);
  const R = await p.evaluate(() => { const k = document.querySelector('#view canvas'), d = k.getContext('2d').getImageData(0, 0, k.width, k.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 200) n++; return [n, !!document.querySelector('#view video'), document.querySelectorAll('#marks a:not([hidden])').length]; });
  await p.locator('#days button').nth(2).tap(); await p.waitForTimeout(200);
  check('Reduce Motion: the line and its labels, no video, a day tap jumps there', R[0] > 2000 && !R[1] && R[2] > 0 && await p.evaluate(() => HOMEC.offset() > 0) && !errs.length, [R, errs.slice(0, 2)]); await c.close();
}
async function film(br) {
  const { c, p, errs } = await open(br, { url: URL0.replace('intro=0', 'intro=1&reel=0') }), up = await p.evaluate(() => !document.getElementById('forge').hidden);
  const at = () => p.evaluate(() => { const v = document.querySelector('#view'); return new DOMMatrix(getComputedStyle(v).transform).m42 / innerHeight; }), y0 = await at();   /* 443 of the film's 2348 lines */
  for (let i = 0; i < 3; i++) { await p.mouse.click(200, 400); await p.waitForTimeout(120); }
  const gone = await p.waitForFunction(() => document.getElementById('forge').hidden && !document.documentElement.classList.contains('forge-on'), null, NEAR).then(() => true, () => false); await p.waitForTimeout(1500);
  check('the picture waits where the film ends, then glides to its place', Math.abs(y0 - 443 / 2348) < .002 && Math.abs(await at()) < .001, [y0, await at()]);
  check('the opening film covers the page, then leaves it at the top with the loop running', up && gone && /home-c/.test(p.url()) && !errs.length && await p.evaluate(() => scrollY === 0 && !document.querySelector('#view video').paused), [up, gone, p.url(), errs.slice(0, 2)]); await c.close();
}
(async () => {
  const br = await chromium.launch(); let bad = 0;
  await Promise.all([main, light, still, film].map((f) => f(br).catch((e) => { bad = 1; check(f.name + ' ran', false, String(e).slice(0, 500)); })));
  /* speed alone, nothing beside it: the time the page's own drawing takes per frame */
  const { c, p } = await open(br); await settle(p);
  const ms = await p.evaluate(() => new Promise((ok) => { let n = 0, last = performance.now(), a = []; (function f(t) { a.push(t - last); last = t; if (++n < 90) requestAnimationFrame(f); else ok(a.slice(5).sort((x, y) => x - y)[42]); })(last); }));
  console.log('median frame ' + ms.toFixed(1) + ' ms on this machine\'s software renderer (a real iPhone was not measured)'); await c.close();
  await br.close(); process.exit(bad);
})();
