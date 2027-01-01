/* ONE pause date (lead 12-30: the live Home said "until Mon Jan 11", JARVIS and Trading "Mon Feb 1"). Two pauses run at once: the PC's own (its report's "ep",
   until Jan 11) and the one the owner decided (renaissance/trading_state.json, until Feb 1). Every page says the LATER one. All numbers here are made up.
     a. the feed (pc_feed.js), the bot light and the widget: later of the two, both ways round; a PC that names no pause knows better; a past or later start does nothing.
     b. the pages with both dates present: no page writes the earlier date, the ones that speak of the pause write the later one.
   Run: flock /tmp/olympus_browser.lock node tests/test_one_pause_date.cjs [a|b] */
const http = require('http'), fs = require('fs'), path = require('path'), R = path.join(__dirname, '..', 'tools', 'web_public');
let red = 0; const check = (n, ok, d) => { if (!ok) red++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${n}${ok ? '' : ' ' + JSON.stringify(d).slice(0, 400)}`); };
const AT = Date.UTC(2026, 11, 30, 15, 0) / 1000, STATE = { v: 1, pause: { from: '2026-12-22', until: '2027-02-01', keepalive: true }, lit: { from: '2026-12-21', paused: true } };      // Wed Dec 30, 10:00 AM in New York
const post = (x) => ({ v: 1, kind: 'le-live', lite: true, t: AT - 120, price: 26682.25, day_pnl: 0, ep: { until: '2027-01-11', ka: true }, pc: { running: true, position: false, model_state: 'Paused until Mon Jan 11 (keep-alive on)', glance: { bots: [{ id: 'lit', stage: 'armed', wait: '' }] } },
  pc_verdict: { code: 'PAUSED', label: 'PAUSED UNTIL MON JAN 11', level: 'warn', t: AT - 120, reason: 'No new trades until Mon Jan 11.' }, reporter: { t: AT - 120, server: true, nt: true, market_open: true, problems: [] }, ar: { lit: [1, 1], atlas: [1, 1] }, model_state: 'Paused until Mon Jan 11 (keep-alive on)',
  board: { t: AT - 120, data_t: AT - 120, where: 'pc', lit: { id: 'lit', name: 'Zlarior', source: 'PC bot', badge: 'LIVE', balance: 51565, floor: 50079, room: 1486, mll: 2000, to_target: 1435, target_balance: 53000, profit: 1565, today_pnl: 0, status: 'open', trades_today: 0, max_day: 1, waiting: 'Paused', window: { open: false, text: 'no new entries until Mon Jan 11' } },
    atlas: { id: 'atlas', name: 'ATLAS', source: 'PC bot (account B)', badge: 'LIVE', balance: 635, start_balance: 0, floor: -117, room: 752, mll: 1000, profit: 635, today_pnl: 0, status: 'funded', trades_today: 0, max_day: 2, waiting: 'Paused', window: { open: false, text: 'no new entries until Mon Jan 11' } } }, ...x });

function unit() {
  const F = require(path.join(R, 'pc_feed.js')), day = (e) => e && e.label;
  F.setOff(null); check('a. feed: only the PC speaks: its own date', day(F.pauseOf(post(), AT)) === 'Mon Jan 11', F.pauseOf(post(), AT));
  F.setOff(STATE); const p = F.pauseOf(post(), AT); check('a. feed: both run: the later one, Feb 1', day(p) === 'Mon Feb 1' && p.ka === true && p.until === Date.UTC(2027, 1, 1, 5) / 1000, p);
  check('a. feed: the PC pauses longer: the PC\'s', day(F.pauseOf(post({ ep: { until: '2027-03-01', ka: true } }), AT)) === 'Mon Mar 1', 0);
  check('a. feed: a talking PC without a pause knows better', F.pauseOf(post({ ep: null }), AT) === null, 0);
  F.setOff({ pause: { from: '2027-01-04', until: '2027-02-01' } }); check('a. feed: his own pause has not begun: the PC\'s', day(F.pauseOf(post(), AT)) === 'Mon Jan 11', 0);
  F.setOff(STATE); const m = F.entryPause(JSON.parse(JSON.stringify(post())), AT), all = JSON.stringify({ ...m, pc_verdict_pc: 0, model_state_pc: 0 });
  check('a. feed: every sentence of the report says the later date', !/Jan 11/i.test(all) && /PAUSED UNTIL MON FEB 1/.test(all) && /no new entries until Mon Feb 1/.test(all), all.match(/.{30}jan 11.{10}/ig));
  check('a. feed: read twice, still one date', day(F.entryPause(m, AT).ep) === 'Mon Feb 1', m.ep);
  const w = {}; w.window = w; w.document = { addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], currentScript: { src: 'http://x/renaissance/botlight.js' }, readyState: 'loading', hidden: false }; w.navigator = {}; w.location = { href: 'http://x/', search: '' }; w.localStorage = { getItem: () => null, setItem() {} }; w.addEventListener = () => {};
  try { new Function('window', 'document', 'navigator', 'location', 'localStorage', 'self', fs.readFileSync(path.join(R, 'renaissance/botlight.js'), 'utf8')).call(w, w, w.document, w.navigator, w.location, w.localStorage, w); } catch (e) { /* only its rules are needed */ }
  const B = w.BOTLIGHT || {}, mod = B.model; if (!mod) check('a. bot light: its rules load', false, Object.keys(B)); else {
    const a = mod({ ...post(), stand: STATE.pause }, AT - 120, AT, []), b = mod(post(), AT - 120, AT, []); check('a. bot light: the later date; alone the PC\'s', /paused until Mon Feb 1/.test(a.text) && !/Jan 11/.test(a.text + a.aria) && /paused until Mon Jan 11/.test(b.text), [a.text, b.text]); }
  const G = require(path.join(R, 'widget/olympus-widget.js')); G.setOff(STATE); const g = JSON.stringify(G.fromLite(G.parseLite(JSON.stringify({ time: AT, message: JSON.stringify(post()) })), AT));
  check('a. widget: the later date, no earlier one on it', !/Jan 11/i.test(g) && /Feb 1/i.test(g), g.match(/.{40}(Jan 11|Feb 1).{10}/g));
}

const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2', mp4: 'video/mp4' };
async function pages() {
  const { chromium } = require('./_still.cjs'), over = { '/status_feed.json': { ntfy: 'https://ntfy.sh', topic: 'test-topic' }, '/home.json': { v: 1 }, '/renaissance/trading_state.json': STATE, '/pc_off.json': { days: [] } };
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = path.join(R, u); if (over[u]) { r.writeHead(200, { 'content-type': 'application/json' }); return r.end(JSON.stringify(over[u])); } fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[f.split('.').pop()] || 'application/octet-stream' }); r.end(b); }); });
  await new Promise((k) => srv.listen(0, '127.0.0.1', k)); const U = `http://127.0.0.1:${srv.address().port}/`, b = await chromium.launch(), c = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, timezoneId: 'America/New_York', reducedMotion: 'reduce' });
  await c.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => (/^https:\/\/ntfy\.sh\//.test(r.request().url()) ? r.fulfill({ status: 200, contentType: 'application/x-ndjson', body: JSON.stringify({ id: 'x1', time: AT - 120, event: 'message', topic: 'test-topic', message: JSON.stringify(post()) }) + '\n' }) : r.abort()));
  for (const [pg, must] of [['renaissance/home.html?nointro=1', true], ['renaissance/trading.html', true], ['renaissance/planner.html', true], ['renaissance/money.html', false], ['renaissance/more.html', true], ['renaissance/bots.html', true], ['renaissance/today.html', true], ['renaissance/mffu.html', false], ['nq/index.html', false], ['nq/live.html', false], ['nq/accounts.html', false], ['nq/pchealth.html', false], ['widget/glance.html', false]]) {
    const p = await c.newPage(); try { await p.clock.setFixedTime(new Date(AT * 1000)); await p.goto(U + pg, { waitUntil: 'load' }); await p.waitForTimeout(4200);
      const s = await p.evaluate(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), o = []; while (w.nextNode()) { const n = w.currentNode; if (n.data.trim() && !/SCRIPT|STYLE/.test(n.parentElement.tagName)) o.push(n.data.trim()); } for (const e of document.querySelectorAll('[aria-label]')) o.push(e.getAttribute('aria-label')); return o; });
      const early = s.filter((x) => /Jan(uary)? 11\b/i.test(x)), late = s.filter((x) => /Feb(ruary)? 1\b/.test(x)); check(`b. ${pg.split('?')[0]}: ${must ? 'Mon Feb 1, and ' : ''}never the earlier date`, !early.length && (!must || late.length), { early: early.slice(0, 4), late: late.slice(0, 2) }); if (process.env.SAY) console.log('   ', late.slice(0, 4)); } catch (e) { check('b. ' + pg, false, e.message.slice(0, 200)); } await p.close(); }
  await b.close(); srv.close();
}
(async () => { const w = process.argv[2]; if (w !== 'b') unit(); if (w !== 'a') await pages(); console.log(red ? `${red} failed` : 'all good'); process.exit(red ? 1 : 0); })();
