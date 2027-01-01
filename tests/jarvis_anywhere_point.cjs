/* Tap any number (lane j-anywhere, 2026-12-26), in the pre-installed Node Playwright.
     flock -w 900 /tmp/olympus_browser.lock node tests/jarvis_anywhere_point.cjs [one | walk]
   one  : the MFFU page on a phone: marks, the right account and verdict, the file it comes from, never on the number, compare, ask, hold, Done; Personal keeps nothing
   walk : every page he can open, phone and computer: three numbers each, the card stands beside the number and on the screen, no errors, the page is left as it was */
const { chromium } = require('./_still.cjs'), http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), part = process.argv[2] || 'one';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2' };
let bad = 0; const check = (n, ok, got) => { console.log((ok ? '[PASS] ' : '[FAIL] ') + n + (ok ? '' : '   got: ' + JSON.stringify(got || '').slice(0, 1500))); if (!ok) bad++; };
const rooms = JSON.parse(/\/\*ROOMS\*\/([\s\S]*?)\/\*END ROOMS\*\//.exec(fs.readFileSync(path.join(WEB, 'renaissance/rooms.js'), 'utf8'))[1]);
const PAGES = [...new Set(rooms.flatMap((r) => r.items.map((i) => new URL(i.href, 'http://x/renaissance/').pathname.slice(1))).concat('renaissance/home.html'))];
const PHONE = { viewport: { width: 402, height: 874 }, hasTouch: true, isMobile: true }, DESK = { viewport: { width: 1440, height: 900 } };
async function ctx(br, b, o) {
  const cx = await br.newContext(o); cx.outside = []; await cx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => { cx.outside.push(r.request().url()); r.abort(); });
  await cx.addInitScript(() => { try { sessionStorage.setItem('ren.forge', '1'); sessionStorage.setItem('olympus.home.v1', '1'); ['trading', 'data', 'money', 'planner', 'more', 'jarvis', 'agency'].forEach((k) => { sessionStorage.setItem('oly.once.intro:' + k, '1'); sessionStorage.setItem('oly.intro.' + k, '1'); }); } catch (e) { /* */ } const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; });
  return cx;
}
const there = (p) => p.waitForFunction(() => window.JARVIS_ANY && JARVIS_ANY.root && !JARVIS_ANY.root.host.hidden, null, { timeout: 20000 });
const card = (p) => p.evaluate(() => { const r = JARVIS_ANY.root, c = r.querySelector('.pc'), q = r.querySelector('.ring:not(.two)'); if (!c || c.hidden) return null; const a = c.getBoundingClientRect(), b = q.getBoundingClientRect(), g = (s) => { const e = c.querySelector(s); return e ? e.textContent : ''; };
  return { val: g('.val'), lab: g('.lab'), j: g('.j'), what: g('.what'), more: g('.more'), src: g('.src'), file: c.dataset.file || '', gap: Math.round(Math.max(a.left - b.right, b.left - a.right, a.top - b.bottom, b.top - a.bottom)), inside: a.left >= 0 && a.right <= document.documentElement.clientWidth + 1 && a.top >= 0 && a.bottom <= innerHeight + 1 }; });
const spot = (p, v, w) => p.evaluate(async ([v, w]) => { const N = await import('/jarvis/anywhere-numbers.js?v=1'), x = N.numbers(document, { max: 400 }).find((x) => x.value === v && (!w || x.full.includes(w))); if (!x) return null; const r = x.rect(); return [r.left + r.width / 2, r.top + r.height / 2]; }, [v, w || '']);
async function one(br, b) {
  const cx = await ctx(br, b, PHONE), p = await cx.newPage(), errs = []; p.on('pageerror', (e) => errs.push(e.message));
  const acc = JSON.parse(fs.readFileSync(path.join(WEB, 'board/board.json'), 'utf8')).accounts.filter((a) => a.room), usd = (n) => '$' + Math.round(n).toLocaleString('en-US');
  await p.goto(b + 'renaissance/mffu.html'); await there(p); await p.waitForTimeout(700);
  await p.evaluate(() => JARVIS_ANY.open()); await p.waitForFunction(() => JARVIS_ANY.root.querySelector('.num')); await p.waitForTimeout(500);
  await p.evaluate(() => JARVIS_ANY.root.querySelector('.num').click()); await p.waitForTimeout(700);
  const on = await p.evaluate(() => { const r = JARVIS_ANY.root; return [r.host.hasAttribute('data-open'), r.querySelectorAll('.ln').length, r.querySelector('.pill').innerText, document.body.inert]; });
  check('the sheet\'s "Tap a number" closes it and underlines the numbers on the screen', !on[0] && on[1] > 8 && /Tap any number/.test(on[2]) && !on[3], on);
  /* every account's room on the screen: the right account, checked against the PC's report */
  const got = []; for (const a of acc) { const s = await spot(p, usd(a.room)); if (!s || s[1] > 700) continue; await p.mouse.click(s[0], s[1]); await p.waitForTimeout(350); const c = await card(p); got.push([usd(a.room), a.key || a.name, c]); await p.evaluate(() => { const x = JARVIS_ANY.root.querySelector('.pc .x'); if (x) x.click(); }); }
  const board = fs.readFileSync(path.join(WEB, 'board/board.json'), 'utf8');
  check('room: the value, a verdict against the plan, and the PC\'s last report as its file', got.length >= 2 && got.every(([v, , c]) => c && c.val === v && /% of the \$[12],000/.test(c.j) && /still lose/.test(c.what) && /PC's last report/.test(c.src) && c.file === 'board/board.json'), got);
  check('the card never stands on the number and never off the screen', got.every(([, , c]) => c.gap >= 0 && c.inside), got.map((g) => g[2])); void board;
  const href = p.url(); const s0 = await spot(p, usd(acc[0].room)); await p.mouse.click(s0[0], s0[1]); await p.waitForTimeout(300); await p.evaluate(() => scrollBy(0, 120)); await p.waitForTimeout(300); const c1 = await card(p); check('the page still scrolls and the card follows its number', c1 && c1.gap >= 0, c1);
  const y = await p.evaluate(() => scrollY); check('a tap on the page\'s own button only explains, it does not go anywhere', p.url() === href && y > 0, [p.url(), y]);
  await p.evaluate(() => [...JARVIS_ANY.root.querySelectorAll('.pc button')].find((x) => x.textContent === 'Compare').click()); await p.waitForTimeout(200);
  const s2 = await spot(p, usd(acc.find((a) => usd(a.room) !== c1.val && a.key !== 'atlas').room)) || await spot(p, usd(acc.find((a) => usd(a.room) !== c1.val).room)); await p.mouse.click(s2[0], s2[1]); await p.waitForTimeout(300); const c2 = await card(p);
  check('compare: two numbers, the exact difference', c2 && / and /.test(c2.val) && /apart|The same/.test(c2.what), c2);
  await p.keyboard.press('Escape'); await p.waitForTimeout(100); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(250); const k1 = await card(p); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(250); const k2 = await card(p);
  check('keyboard: the arrows walk from number to number', k1 && k2 && (k1.val !== k2.val || k1.lab !== k2.lab), [k1, k2]);
  await p.keyboard.press('Escape'); await p.evaluate(() => scrollTo(0, 0)); await p.waitForTimeout(350); const s3 = await spot(p, usd(acc[0].room)); await p.mouse.click(s3[0], s3[1]); await p.waitForTimeout(400); await p.evaluate(() => JARVIS_ANY.root.querySelector('.pc .ask').click()); await p.waitForFunction(() => JARVIS_ANY.root.host.hasAttribute('data-open') && !JARVIS_ANY.root.querySelector('.r').hidden);
  const say = async (q) => { await p.evaluate((q) => { const r = JARVIS_ANY.root; r.querySelector('input').value = q; r.querySelector('form').requestSubmit(); }, q); await p.waitForFunction((q) => { const r = JARVIS_ANY.root; return r.querySelector('.q').textContent === q && r.querySelector('.a').textContent !== 'Thinking…'; }, q); return p.evaluate(() => JARVIS_ANY.root.querySelector('.a').textContent); };
  const a1 = await say('What moves it?'), a2 = await say('Where does it come from?'); check('ask about it: the sheet knows which number he means', a1.includes(usd(acc[0].room)) && /PC's last report/.test(a2), [a1, a2]);
  const a3 = await say('how much room does ATLAS have on this page'); check('a question that names a number on the page is answered with that number', a3.includes(usd(acc.find((a) => a.key === 'atlas').room)), a3);
  await p.evaluate(() => JARVIS_ANY.close()); await p.waitForTimeout(400);
  /* hold a finger on a number: one card, no lines; let go and tap beside it: gone, and the page is his again */
  const cdp = await cx.newCDPSession(p), sp = await spot(p, usd(acc[0].room)), touch = (type, q) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: q ? [{ x: q[0], y: q[1] }] : [] });
  await touch('touchStart', sp); await p.waitForTimeout(1100); await touch('touchEnd'); await p.waitForTimeout(400); const h = await card(p), n = await p.evaluate(() => JARVIS_ANY.root.querySelectorAll('.ln').length);
  check('hold a finger on a number: its card, no lines', h && h.val === usd(acc[0].room) && n === 0, [h, n]);
  await p.waitForTimeout(500); await p.evaluate(() => JARVIS_ANY.root.querySelector('.pc .x').click()); await p.waitForTimeout(300);
  const end = await p.evaluate(() => { const r = JARVIS_ANY.root; let hit = 0; const d = document.createElement('button'); d.onclick = () => hit++; document.body.append(d); d.click(); d.remove(); return [!!r.querySelector('.pt'), r.host.hasAttribute('data-point'), !!JARVIS_ANY.busy, hit]; });
  check('closing it leaves nothing behind: the page\'s own buttons work again', end.join() === 'false,false,false,1', end);
  const kept = await p.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('jarvis.any.num.v1') || '{}')).length); check('he remembers what the number was, on this phone', kept >= 2, kept);
  await p.evaluate(() => { const o = JSON.parse(localStorage.getItem('jarvis.any.num.v1')); for (const k in o) { o[k].t -= 864e5; if (/room/.test(k)) { o[k].v = '$100'; o[k].n = 100; } } localStorage.setItem('jarvis.any.num.v1', JSON.stringify(o)); JARVIS_ANY.point(); }); await p.waitForTimeout(400);
  const s4 = await spot(p, usd(acc[0].room)); await p.mouse.click(s4[0], s4[1]); await p.waitForTimeout(400); const c4 = await card(p); check('next time: what it was, and how far it moved', c4 && /it was \$100\. Up \$/.test(c4.more), c4);
  /* Personal: he explains, he keeps nothing */
  await p.goto(b + 'renaissance/personal.html'); await there(p); await p.evaluate(() => { const i = document.createElement('p'); i.innerHTML = '<b style="font-size:30px">$98,765</b> rent'; document.querySelector('main').prepend(i); localStorage.removeItem('jarvis.any.num.v1'); JARVIS_ANY.point(); }); await p.waitForTimeout(600);
  const s5 = await spot(p, '$98,765'); let c5 = null; if (s5) { await p.mouse.click(s5[0], s5[1]); await p.waitForTimeout(400); c5 = await card(p); } const k5 = await p.evaluate(() => JSON.stringify(localStorage) + JSON.stringify(sessionStorage));
  check('Personal: explained on the phone, not kept, no file looked up', c5 && c5.src === 'Stayed on this phone' && !k5.includes('98,765'), [s5, c5]);
  /* a page that shows example numbers: said so, and never remembered */
  await p.goto(b + 'renaissance/data.html'); await there(p); await p.evaluate(() => { const m = document.createElement('main'); m.innerHTML = '<a href="home.html"><span>Demo · example numbers</span><p>Balance</p><b style="font-size:30px">$98,765</b></a>'; document.body.prepend(m); m.style.cssText = 'display:block;position:relative;z-index:9;background:#000;padding:200px 20px'; localStorage.removeItem('jarvis.any.num.v1'); JARVIS_ANY.point(); }); await p.waitForTimeout(500);
  const s6 = await spot(p, '$98,765'); await p.mouse.click(s6[0], s6[1]); await p.waitForTimeout(500); const c6 = await card(p).catch(() => null), k6 = await p.evaluate(() => localStorage.getItem('jarvis.any.num.v1') || '');
  check('example numbers: called practice data, not remembered; the link under the number stays shut', c6 && /^Practice data/.test(c6.more) && !k6.includes('98,765') && /data\.html/.test(p.url()), [c6, k6, p.url()]);
  /* words he marked before he tapped the button become the first question */
  await p.goto(b + 'renaissance/data.html'); await there(p); await p.evaluate(() => { const d = document.createElement('p'); d.textContent = 'sell-side liquidity'; document.body.append(d); getSelection().selectAllChildren(d); JARVIS_ANY.open(); }); await p.waitForTimeout(1500);
  const q7 = await p.evaluate(() => { const c = JARVIS_ANY.root.querySelector('.c button:not(.num)'); c.click(); return c.textContent; }); await p.waitForTimeout(1200); const a7 = await p.evaluate(() => JARVIS_ANY.root.querySelector('.a').textContent);
  check('marked words: the first question is about them, answered from the word list', q7 === 'What does “sell-side liquidity” mean?' && a7.startsWith('Liquidity: Stop orders'), [q7, a7]);
  check('nothing was asked of another site', !cx.outside.some((u) => !/ntfy|github|raw\.|fonts/.test(u)), cx.outside.slice(0, 5)); check('no page errors', !errs.length, errs);
}
async function walk(br, b, opt, name) {
  const q = PAGES.slice(), cx = await ctx(br, b, Object.assign({ reducedMotion: 'reduce' }, opt)), fail = []; let n = 0, named = 0, meant = 0, pages = 0, filed = 0;
  await Promise.all([1, 2, 3].map(async () => { let pg; while ((pg = q.shift())) { const p = await cx.newPage(), errs = []; p.on('pageerror', (e) => errs.push(e.message.slice(0, 160)));
    try { await p.goto(b + pg, { waitUntil: 'load' }); await p.waitForTimeout(1500); if (!await p.evaluate(() => !!(window.JARVIS_ANY && JARVIS_ANY.root))) continue; await there(p); await p.evaluate(() => JARVIS_ANY.point()); await p.waitForTimeout(400); pages++;
      const l = await p.evaluate(() => [...JARVIS_ANY.root.querySelectorAll('.ln')].map((i) => { const r = i.getBoundingClientRect(); return [r.left + r.width / 2, r.top - 5]; }).filter((a) => { const e = JARVIS_ANY.root.elementFromPoint(a[0], a[1]); return !e || !e.closest || !e.closest('.pill'); })), url = p.url();
      for (const k of [...new Set([0, l.length >> 1, l.length - 1])]) { const s = l[k]; if (!s) continue; await p.mouse.click(s[0], s[1]); await p.waitForTimeout(260); const c = await card(p); if (!c) { fail.push(`${pg}: no card at ${s.map(Math.round)}`); continue; } n++; if (c.lab) named++; if (!/^This page calls|^The page|A share/.test(c.what)) meant++; if (c.file) filed++;
        if (c.gap < 0) fail.push(`${pg}: the card stands on ${c.val} (${c.gap})`); if (!c.inside) fail.push(`${pg}: ${c.val} off the screen`); if (/undefined|NaN|null/.test(JSON.stringify(c))) fail.push(`${pg}: ${JSON.stringify(c)}`); await p.evaluate(() => { const x = JARVIS_ANY.root.querySelector('.pc .x'); if (x) x.click(); }); }
      if (p.url() !== url) fail.push(pg + ': it left the page'); await p.evaluate(() => [...JARVIS_ANY.root.querySelectorAll('.pill button')].forEach((x) => x.click())); if (await p.evaluate(() => !!JARVIS_ANY.busy)) fail.push(pg + ': Done did not end it'); if (errs.length) fail.push(pg + ': ' + errs.join(' / '));
    } catch (e) { fail.push(pg + ': ' + e.message.split('\n')[0]); } finally { await p.close(); } } }));
  console.log(`${name}: ${pages} pages, ${n} numbers tapped, ${named} named, ${meant} explained, ${filed} traced to a file`); check(`${name}: the card stands beside every number, on the screen, no errors, the page is left as it was`, !fail.length && pages > 30, fail);
}
(async () => {
  const s = http.createServer((q, r) => { let f = path.join(WEB, decodeURIComponent(q.url.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(d); } }); });
  await new Promise((ok) => s.listen(0, '127.0.0.1', ok)); const b = `http://127.0.0.1:${s.address().port}/`, br = await chromium.launch();
  try { if (part === 'walk') { await walk(br, b, PHONE, 'phone'); await walk(br, b, DESK, 'computer'); } else await one(br, b); } catch (e) { check(part + ' ran to its end', false, e.message.slice(0, 600)); }
  await br.close(); s.close(); process.exit(bad ? 1 : 0);
})();
