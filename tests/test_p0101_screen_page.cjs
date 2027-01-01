// An answer inside the October screen (tools/web_public/renaissance/jarvis-rich.js + jarvis/rich/): phone and computer, with a pretend brain that streams. Nothing leaves the machine.
// Run: NODE_PATH=$(npm root -g) node tests/test_p0101_screen_page.cjs
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const WEB = path.join(__dirname, '../tools/web_public'), T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', svg: 'image/svg+xml', woff2: 'font/woff2' };
let n = 0, bad = 0; const ok = (name, v, more) => { n++; if (!v) bad++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${name}${v ? '' : '  -> ' + JSON.stringify(more)}`); }, F = '```';
const LONG = `The Moon pulls the ocean toward it, and the Earth turns under the bulge, so most coasts get **two high tides a day**.

## Why two bulges
The side facing the Moon is pulled hardest. The far side is pulled least, so its water bulges too.[1]

## What changes the height
- **New and full moon**: Sun and Moon line up, the biggest range
- **Half moon**: they pull at right angles, the smallest
- **The coast**: a narrow bay squeezes the water higher[2]

| Event | Time apart |
|---|---:|
| High to high | 12 h 25 min |
| High to low | 6 h 12 min |

${F}python
def tide(hours):
    return hours * 2  # twice
${F}

The force follows $F = \\frac{M}{d^3}$, and a day costs $5 or $10. <img src=x onerror="window.__evil=1"> [tap](javascript:alert(1)) ![p](https://evil.example/p.png?q=secret)

${F}html
<h1 id="h">Hi</h1><script>document.getElementById('h').textContent='ran'</script>
${F}

That is the whole of it, and the next one is easier to guess than the first.`;
const SRC = [{ title: 'Tides and water levels', url: 'https://oceanservice.noaa.gov/tides/' }, { title: 'Bay of Fundy', url: 'https://example.org/fundy' }, { title: 'bad', url: 'javascript:alert(1)' }];
const fake = (p, R) => p.evaluate((R) => { const J = window.JARVIS_SMART; J.ask = async (q, op) => { const wait = (ms) => new Promise((r) => setTimeout(r, ms)), W = (R.md || R.text).split(/(?<=\s)/); await wait(200);
  if (R.stream !== 0) for (let i = 0; i < W.length; i += R.by || 4) { const s = W.slice(0, i + (R.by || 4)).join(''); op.onWords({ text: s, md: R.md ? s : undefined, done: false }); await wait(R.ms || 30); if (R.breaks && i > 20) throw new Error('the line broke'); }
  return { text: R.text || R.md, say: '', links: [], follow: [], steps: [], smart: true, provider: 'groq', ...(R.md ? { md: R.md } : {}), ...R.reply }; }; }, R);
const ask = (p, q) => p.evaluate((q) => { window.JPAGE.show(q, null, false); }, q), whole = (p, k) => p.waitForFunction((k) => window.JRICH.kind === k && !window.JRICH.busy && document.getElementById('ans').dataset.busy === '0' && document.getElementById('ans').dataset.done === '1', k, { timeout: 30000 });
const seen = (p, s) => p.evaluate((s) => [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden').length, s);

(async () => {
  const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]); fs.readFile(path.join(WEB, u), (e, d) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': T[u.split('.').pop()] || 'application/octet-stream' }); r.end(d); }); }); await new Promise((r) => srv.listen(0, '127.0.0.1', r));
  const b = await chromium.launch(), open = async (o) => {
    const c = await b.newContext({ viewport: o.vp, isMobile: !!o.phone, hasTouch: !!o.phone, serviceWorkers: 'block', timezoneId: 'America/New_York', reducedMotion: o.calm ? 'reduce' : 'no-preference', permissions: ['clipboard-read', 'clipboard-write'] }), out = [];
    await c.route((u) => u.hostname !== '127.0.0.1' && /^https?:$/.test(u.protocol), (r) => { out.push(r.request().url()); r.abort(); });
    await c.addInitScript((calm) => { if (window !== top) return; if (calm) localStorage.setItem('oly.motion', 'still'); sessionStorage.setItem('oly.intro', '1'); localStorage.setItem('jarvis.speak', 'off'); const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; }, !!o.calm);
    const p = await c.newPage(); p.errs = []; p.out = out; p.on('pageerror', (e) => /document is sandboxed|context is sandboxed/.test(String(e)) || p.errs.push(String(e)));      /* the closed frame of Run refuses the test's own helper: that is its job */ await p.goto(`http://127.0.0.1:${srv.address().port}/renaissance/more.html?nointro=1`);
    await p.waitForFunction(() => window.JHOME && window.JHOME.room && window.JARVIS_SMART && window.JPAGE && window.JASK && window.JOCT && window.JRICH, null, { timeout: 60000 }).catch(async (e) => { throw new Error('not ready: ' + JSON.stringify(await p.evaluate(() => ['JHOME', 'JARVIS_SMART', 'JPAGE', 'JASK', 'JOCT', 'JRICH'].filter((k) => !window[k]))) + p.errs.join(' | ')); }); await p.waitForTimeout(900); return p;
  };

  const phone = async () => {
    const p = await open({ phone: 1, vp: { width: 402, height: 874 } }), X = (t) => 'phone: ' + t;
    ok(X('at rest nothing of it is on the screen'), !(await seen(p, '.rdown, .rbig, .rsrc, .rby, #ans, #octmade')) && await p.evaluate(() => !document.documentElement.classList.contains('desk')), await seen(p, '.rdown, .rbig, .rsrc, .rby, #ans, #octmade'));
    /* a few words */
    await fake(p, { text: 'William Shakespeare wrote Hamlet, around the year 1600.', ms: 60, by: 2, reply: { brain: 'Gemini', follow: ['What is it about?', 'How long is it?', 'A third one'] } });
    await p.evaluate(() => { window.__y = []; const f = () => { const e = document.querySelector('#ansa .rc p'); if (e && e.textContent.length > 12) window.__y.push(Math.round(e.getBoundingClientRect().top)); requestAnimationFrame(f); }; f(); }); await ask(p, 'Who wrote Hamlet?'); await whole(p, 'line'); await p.waitForTimeout(900);
    const s = await p.evaluate(() => ({ plain: document.documentElement.hasAttribute('data-plain'), oct: !!document.getElementById('oct').getClientRects().length, text: document.getElementById('ansa').textContent, by: document.querySelector('.rby').textContent, y: [Math.min(...window.__y), Math.max(...window.__y)] }));
    ok(X('a few words keep the big globe and the October screen'), s.plain && s.oct && s.text === 'William Shakespeare wrote Hamlet, around the year 1600.', s); ok(X('which brain, two next questions, no third'), s.by === 'Gemini' && await seen(p, '#ans .jnext button') === 2, [s.by, await seen(p, '#ans .jnext button')]); ok(X('the line does not fall or climb more than its own second line'), s.y[1] - s.y[0] <= 130, s.y);
    /* a whole answer */
    await fake(p, { md: LONG, reply: { sources: SRC, steps: [] } }); await p.evaluate(() => { window.__j = []; let a = null, t0 = 0; const f = (t) => { const e = document.querySelector('#ansa .rc > :first-child'); if (e && window.JRICH.kind === 'sheet') { t0 = t0 || t; const y = Math.round(e.getBoundingClientRect().top + scrollY); if (t - t0 > 700) { if (a !== null && Math.abs(a - y) > 1) window.__j.push(y - a); a = y; } } requestAnimationFrame(f); }; requestAnimationFrame(f); });
    await ask(p, 'How do tides work?'); await p.waitForFunction(() => window.JRICH.kind === 'sheet' && scrollY > 30, null, { timeout: 20000 }); ok(X('it goes on by itself while it comes'), true); await whole(p, 'sheet'); await p.waitForTimeout(700);
    const L = await p.evaluate(() => { const R = document.querySelector('#ansa .rc'), q = document.getElementById('ansq').getBoundingClientRect(); return { h: R.querySelectorAll('h3, h4').length, li: R.querySelectorAll('li').length, rows: R.querySelectorAll('tbody tr').length, code: R.querySelectorAll('.cd').length, math: R.querySelectorAll('math').length, cites: [...R.querySelectorAll('a.r-ct')].map((a) => a.href), marks: /\*\*|##|\|---|\$F/.test(R.textContent), money: /\$5 or \$10/.test(R.textContent), top: q.top, head: document.getElementById('toDesk').getBoundingClientRect().bottom, wide: document.documentElement.scrollWidth, jumps: window.__j, chips: [...document.querySelectorAll('.rsrc a')].map((a) => a.href) }; });
    ok(X('headings, list, table, code, maths, money'), L.h === 2 && L.li === 3 && L.rows === 2 && L.code === 2 && L.math === 1 && L.money && !L.marks, L); ok(X('the marks in the words open their source, a bad address is no source'), L.cites.length === 2 && L.cites[1] === SRC[1].url && L.chips.length === 2, [L.cites, L.chips]); ok(X('nothing he reads jumps while it comes'), !L.jumps.length, L.jumps); ok(X('it stops with the question at the top, nothing is wider than the phone'), L.top >= L.head - 4 && L.top < L.head + 60 && L.wide <= 402, [L.top, L.head, L.wide]);
    ok(X('markup, a running link and a foreign picture are only words'), await p.evaluate(() => !window.__evil && !document.querySelector('#ansa img, #ansa script, #ansa a[href^="javascript"]')) && !p.out.some((u) => /evil\.example/.test(u)), p.out.filter((u) => /evil/.test(u)));
    ok(X('the arrow is there and goes on'), await seen(p, '.rdown') === 1, 0); const y0 = await p.evaluate(() => scrollY); await p.click('.rdown'); await p.waitForTimeout(900); ok(X('a tap on it shows the next part'), await p.evaluate(() => scrollY) > y0 + 200, [y0, await p.evaluate(() => scrollY)]);
    await p.evaluate(() => { const c = document.querySelector('.cd .cb'); c.scrollIntoView({ block: 'center' }); c.click(); }); await p.waitForTimeout(150); ok(X('Copy on the code takes the code'), await p.evaluate(() => navigator.clipboard.readText()) === 'def tide(hours):\n    return hours * 2  # twice', await p.evaluate(() => navigator.clipboard.readText()));
    await p.evaluate(() => document.getElementById('aCopy').click()); await p.waitForTimeout(150); const C = await p.evaluate(() => navigator.clipboard.readText()); ok(X('Copy takes the whole answer without marks'), /High to high\t12 h 25 min/.test(C) && !/\*\*|##|```/.test(C), C.slice(0, 200));
    await p.evaluate(() => document.querySelector('.cd .rn').click()); await p.waitForTimeout(400); const fr = await p.evaluate(() => { const f = document.querySelector('.cd iframe'); return f && { s: f.getAttribute('sandbox'), csp: /default-src 'none'/.test(f.srcdoc), in: !!f.contentDocument }; }); ok(X('Run shows the page in a closed frame'), fr && fr.s === 'allow-scripts' && fr.csp && !fr.in, fr); ok(X('and it really runs in there'), await p.frames().slice(-1)[0].evaluate(() => document.getElementById('h').textContent).catch((e) => String(e)) === 'ran', 0);
    /* the next question, an earlier answer, one of his own pages' answers, a line that breaks */
    await p.evaluate(() => window.JPAGE.card('How do tides work?', window.JPAGE.lastLong || '', '')); const card = await p.evaluate((t) => { window.JPAGE.card('How do tides work?', t, 'earlier', [], true); return { k: window.JRICH.kind, h: document.querySelectorAll('#ansa h3').length }; }, LONG); ok(X('an earlier answer comes back with its shape'), card.k === 'sheet' && card.h === 2, card);
    /* an answer without an AI: few words, and every button he needs stands there */
    const plain = async (q, r) => { await p.evaluate((r) => { window.JARVIS_SMART.ask = async () => ({ ok: true, say: r.text, intent: 'x', ...JSON.parse(JSON.stringify(r).replace(/HERE/g, location.origin)) }); }, r); await ask(p, q); await p.waitForFunction(() => document.getElementById('ans').dataset.busy === '0' && document.getElementById('ans').dataset.few === '1', null, { timeout: 9000 }); await p.waitForTimeout(150); return p.evaluate(() => ({ line: document.querySelector('.few-l').textContent, b: [...document.querySelectorAll('#ans .jacts > *, #ansLinks a')].filter((e) => e.checkVisibility()).map((e) => e.textContent) })); };
    let P = await plain('open Spotify', { text: 'Spotify.', apps: [{ label: 'Open Spotify', href: 'https://open.spotify.com/' }, { label: 'bad', href: 'javascript:alert(1)' }] }); ok(X('"open Spotify": the button stands there, a bad address makes none'), P.b.join() === 'Open Spotify', P);
    P = await plain('call K1 TRX9', { text: 'K1 TRX9 on Discord. Tap it and press the phone there, then wait for the ring.', apps: [{ label: 'Open the chat', href: 'discord://-/channels/@me/1' }] }); ok(X('"tap it" never stands without something to tap'), P.b.join() === 'Open the chat', P);
    P = await plain('open my money page', { text: 'Money: what came in, what went out. It has a picture of the month and the next bills.', links: [{ label: 'Money', href: 'HERE/renaissance/money.html' }] }); ok(X('a page he asked to open has its button'), P.b.join() === 'Open Money', P);
    P = await plain('how is the money', { text: 'Calm this week. The rest of it is a long tail of words that nobody has to read.', links: [{ label: 'Money', href: 'HERE/renaissance/money.html' }] }); ok(X('a link nobody asked for still waits behind More'), !P.b.length, P);
    const TWO = 'Two things, sir. Send "On my way, ten minutes" to Mom. And put "Gym" on Friday at 6:00 PM in your planner. Shall I do both?'; P = await plain('text mom and add gym', { text: TWO, pending: { label: 'Do both' } }); ok(X('a question that waits for his Yes stands there whole'), P.line === TWO && P.b.join() === 'Do both,No', P);
    ok(X('an answer of the open line gets its shape too'), await p.evaluate(() => { dispatchEvent(new CustomEvent('jarvis:words', { detail: { text: 'Two ways. Walk. Ride.', md: 'Two ways.\n\n- Walk\n- Ride', done: true } })); window.JPAGE.card('how', 'Two ways. Walk. Ride.', '', [], true); return window.JRICH.kind === 'sheet' && document.querySelectorAll('#ansa li').length === 2; }), 0);
    await fake(p, { text: 'The Moon does it.', md: 'The Moon does it.\n\n```next\nWhy are there two?\nWhere are the highest?\n```' }); await ask(p, 'tides'); await whole(p, 'line'); await p.waitForTimeout(500); const N = await p.evaluate(() => ({ t: document.getElementById('ansa').textContent, n: [...document.querySelectorAll('#ans .jnext button')].map((b) => b.textContent) })); ok(X('the two next questions come as buttons, not as words'), N.t === 'The Moon does it.' && N.n.length === 2 && N.n[0] === 'Why are there two?', N);
    await fake(p, { text: 'You are up $401 on ATLAS. It needs one more winning day.', stream: 0, reply: { smart: false, provider: undefined } }); await ask(p, 'atlas'); await p.waitForTimeout(1300); ok(X('an answer of his own pages looks as it always did'), await p.evaluate(() => !document.getElementById('ans').dataset.rich && document.getElementById('ans').dataset.few === '1' && !document.querySelector('#ansa .rc')) && !(await seen(p, '.rdown, .rsrc, .rby')), 0);
    await fake(p, { md: LONG, breaks: 1 }); await ask(p, 'Once more'); await p.waitForFunction(() => document.getElementById('ans').dataset.busy === '0', null, { timeout: 15000 }); ok(X('the line breaks: no half answer stays, no error'), await p.evaluate(() => !document.querySelector('#ansa .rc')), 0);
    await p.evaluate(() => document.getElementById('ansX').click()); await p.waitForTimeout(700); ok(X('closed = the October screen again'), !(await seen(p, '.rdown, .rbig, .rsrc, #ans')) && await p.evaluate(() => document.documentElement.dataset.jm === 'home' && scrollY < 4), 0); ok(X('no page error'), !p.errs.length, p.errs); await p.close();
  };

  const pc = async () => {
    const p = await open({ vp: { width: 1440, height: 900 } }), X = (t) => 'computer: ' + t;
    ok(X('at rest nothing of it is on the screen'), !(await seen(p, '.rdown, .rbig, .rsrc, .rby, #ans, #octmade')), 0);
    await fake(p, { md: LONG, by: 8, reply: { sources: SRC } }); await ask(p, 'How do tides work?'); await whole(p, 'sheet'); await p.waitForTimeout(500);
    const r = await p.evaluate(() => { const a = document.getElementById('ans').getBoundingClientRect(), l = document.querySelector('#oct .co.l').getBoundingClientRect(), g = document.querySelector('#oct .co.r').getBoundingClientRect(), c = document.querySelector('#oct .cm').getBoundingClientRect(); return { l: a.left >= l.right, r: a.right <= g.left, b: a.bottom <= c.top, y: scrollY }; }); ok(X('the answer stands between the panels, over the command bar'), r.l && r.r && r.b && r.y === 0, r);
    await p.click('.rbig'); await p.waitForTimeout(500); ok(X('wider: it takes the right side too'), await p.evaluate(() => document.getElementById('ans').getBoundingClientRect().width > 850 && getComputedStyle(document.querySelector('#oct .co.r')).visibility === 'hidden'), await p.evaluate(() => document.getElementById('ans').getBoundingClientRect().width));
    await p.evaluate(() => dispatchEvent(new CustomEvent('jarvis:said', { detail: { text: 'a narrow bay squeezes the water higher' } }))); await p.waitForTimeout(300); ok(X('the part he says is lit'), /narrow bay/.test(await p.evaluate(() => (document.querySelector('.rc .sp') || {}).textContent || '')), 0); await p.evaluate(() => dispatchEvent(new CustomEvent('jarvis:said', { detail: { end: true } }))); ok(X('and goes dark when he is done'), !(await seen(p, '.rc .sp')), 0);
    /* his wheel wins */
    await fake(p, { md: LONG, ms: 60 }); await ask(p, 'Again please'); await p.waitForFunction(() => window.JRICH.kind === 'sheet', null, { timeout: 15000 }); await p.mouse.move(720, 650); await p.mouse.wheel(0, -40); await whole(p, 'sheet'); const t1 = await p.evaluate(() => document.getElementById('ans').scrollTop); await p.waitForTimeout(600); ok(X('his wheel takes over: it stands where he left it'), Math.abs(await p.evaluate(() => document.getElementById('ans').scrollTop) - t1) < 2, t1);
    await p.evaluate(() => document.getElementById('ansX').click()); await p.waitForTimeout(600); ok(X('closed = both columns are back'), await p.evaluate(() => getComputedStyle(document.querySelector('#oct .co.r')).visibility === 'visible' && !document.documentElement.hasAttribute('data-rwide')), 0);
    /* a place for what he had made */
    const m = await p.evaluate(() => { const a = window.JOCT.made('w', 'Weather'), b = window.JOCT.made('w', 'Weather now'); a.textContent = 'Rain after 4'; const r = document.getElementById('octmade').getBoundingClientRect(); return { same: a === b, h: r.height, one: document.querySelectorAll('#octmade section').length, t: document.querySelector('#octmade h2').textContent }; }); ok(X('a made panel has its place, the same name is the same panel'), m.same && m.h > 40 && m.one === 1 && /Weather now/.test(m.t), m); ok(X('taken away it leaves no room'), await p.evaluate(() => window.JOCT.unmade('w') && !document.getElementById('octmade').getClientRects().length && !document.documentElement.hasAttribute('data-omk')), 0);
    ok(X('no page error'), !p.errs.length, p.errs); await p.close();
  };

  const calm = async () => { const p = await open({ calm: 1, phone: 1, vp: { width: 320, height: 640 } }); await fake(p, { md: LONG, by: 30 }); await ask(p, 'How do tides work?'); await p.waitForFunction(() => window.JRICH.kind === 'sheet', null, { timeout: 15000 }); ok('less motion: the words are simply there', !(await p.evaluate(() => document.querySelector('#ansa .nw'))), 0); await whole(p, 'sheet');
    const o = await p.evaluate(() => { const B = document.getElementById('ans').getBoundingClientRect(); return [...document.querySelectorAll('#ans *')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.right > B.right + 1 && !e.closest('pre, .tw, .rsrc'); }).map((e) => e.tagName + '.' + e.className).slice(0, 5); }); ok('320 wide: nothing over the edge', !o.length && await p.evaluate(() => document.documentElement.scrollWidth) <= 320, o); ok('320: no page error', !p.errs.length, p.errs); await p.close(); };
  for (const r of await Promise.allSettled([phone(), pc(), calm()])) if (r.status === 'rejected') ok('ran through', false, String(r.reason).slice(0, 300));
  await b.close(); srv.close(); console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
})();
