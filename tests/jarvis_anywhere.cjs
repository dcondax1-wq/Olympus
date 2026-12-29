/* The browser half of tests/test_jarvis_anywhere.py (the pre-installed Node Playwright). One part per run, results as [PASS] / [FAIL] lines.
     node tests/jarvis_anywhere.cjs phone|desk|sheet|ask */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const WEB = path.join(__dirname, '..', 'tools', 'web_public');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.wasm': 'application/wasm' };
let bad = 0;
const check = (name, ok, got) => { console.log((ok ? '[PASS] ' : '[FAIL] ') + name + (ok ? '' : '   got: ' + JSON.stringify(got || '').slice(0, 900))); if (!ok) bad++; };
const rooms = JSON.parse(/\/\*ROOMS\*\/([\s\S]*?)\/\*END ROOMS\*\//.exec(fs.readFileSync(path.join(WEB, 'renaissance/rooms.js'), 'utf8'))[1]);
const PAGES = [...new Set(rooms.flatMap((r) => r.items.map((i) => new URL(i.href, 'http://x/renaissance/').pathname.slice(1)).concat('renaissance/home.html')))];
const serve = () => new Promise((ok) => {
  const s = http.createServer((q, r) => {
    let f = path.join(WEB, decodeURIComponent(q.url.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html';
    fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b); } });
  }).listen(0, '127.0.0.1', () => ok([s, `http://127.0.0.1:${s.address().port}/`]));
});
const SEEN = (theme) => { try { if (theme) localStorage.setItem('ren.theme', theme); sessionStorage.setItem('ren.forge', '1'); sessionStorage.setItem('olympus.home.v1', '1');
  ['trading', 'data', 'money', 'planner', 'more', 'jarvis', 'agency'].forEach((k) => { sessionStorage.setItem('oly.once.intro:' + k, '1'); sessionStorage.setItem('oly.intro.' + k, '1'); }); } catch (e) { /* */ } };
const PHONE = { viewport: { width: 402, height: 874 }, hasTouch: true, isMobile: true }, DESK = { viewport: { width: 1440, height: 900 } };
const NOGL = () => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...a) { return /webgl/.test(k) ? null : g.call(this, k, ...a); }; };   // software 3D is slow here; the layout is the same
async function ctx(br, opt, theme) {
  const cx = await br.newContext(opt); await cx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort()); await cx.addInitScript(SEEN, theme); await cx.addInitScript(NOGL);
  return cx;
}
const there = (p, ms) => p.waitForFunction(() => window.JARVIS_ANY && JARVIS_ANY.root && !JARVIS_ANY.root.host.hidden, null, { timeout: ms || 20000 });
/* the controls the button lies over, worked out from their rectangles (not with the button's own way of looking) */
const OVER = () => {
  const h = JARVIS_ANY.root.host, own = JARVIS_ANY.root.querySelector('.b'), sit = document.querySelector('.hub-ask'), seat = sit && sit.offsetWidth && !own.offsetWidth ? sit : null;   // a data hub on a phone: he sits in its bottom line (rail.js)
  if (!seat && h.hasAttribute('data-away') || getComputedStyle(JARVIS_ANY.root.querySelector('.b')).visibility === 'hidden') return null;   // the Planner hides him itself (wc.css) where its words are
  const b = (seat || own).getBoundingClientRect(), out = [];
  const over = Math.round(b.right) - document.documentElement.clientWidth, tuck = innerWidth < 700 && over === 28;   // no spot without words on a phone: half of it off the edge
  if ((over > 0 && !tuck) || b.bottom > innerHeight || b.left < 0 || (seat ? b.width < 44 || b.height < 44 : b.width !== 56)) out.push('off the screen');
  document.querySelectorAll('a[href],button,input,select,textarea,summary,canvas,video,iframe,[role=button],[role=tab],[role=slider]').forEach((e) => {
    if (e === seat || e.closest('.hub-stage') || e.id === 'crawl') return;
    const r = e.getBoundingClientRect(), x0 = Math.max(r.left, b.left), x1 = Math.min(r.right, b.right), y0 = Math.max(r.top, b.top), y1 = Math.min(r.bottom, b.bottom);
    if (x1 - x0 < 6 || y1 - y0 < 6) return;                                       // a graze of the round button's square corner
    if (e.tagName === 'A' && r.width >= 200 && r.height >= 84) return;            // a whole card that is a link: its empty edge
    const top = document.elementsFromPoint((x0 + x1) / 2, (y0 + y1) / 2).find((n) => n !== h && !(seat && seat.contains(n)));
    if (top && (e === top || e.contains(top))) out.push(e.tagName + ' ' + (e.getAttribute('aria-label') || e.textContent).trim().slice(0, 30));
  });
  return out;
};
async function walk(br, b, opt, name) {
  const q = PAGES.slice(), seen = {}, never = [], fail = [], dark = await ctx(br, Object.assign({ reducedMotion: 'reduce' }, opt), 'dark');
  await Promise.all([1, 2, 3].map(async () => {
    let pg;
    while ((pg = q.shift())) {
      const p = await dark.newPage(), errs = [], asked = []; p.on('pageerror', (e) => errs.push(e.message.slice(0, 120))); p.on('request', (r) => { if (/\/jarvis\//.test(r.url())) asked.push(r.url().replace(/^.*\/jarvis\//, '').split('?')[0]); });
      await p.addInitScript(() => { window.__ls = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => (e.sources || []).forEach((s) => { if (s.node && s.node.id === 'jarvis-any') window.__ls++; }))).observe({ type: 'layout-shift', buffered: true }); });
      try {
        await p.goto(b + pg, { waitUntil: 'load' });
        const never1 = /^(agency\/(demos|factory|audit|ads)\/|agency\/portal\/desk\.html|jarvis\/(coach\/|voice\.html|bizpack\/room\.html)|deepfield\/|renaissance\/(more|super|dataroom|brainview|graph|observatory|livechart|hubs\/giant)\.html)/.test(pg);
        if (never1) { await p.waitForTimeout(1600); if (await p.evaluate(() => !!document.getElementById('jarvis-any'))) fail.push(pg + ': the button is on a page of the never list'); never.push(pg); continue; }
        await there(p); await p.waitForTimeout(500);
        const files = asked.filter((f) => /anywhere/.test(f)).sort().join();
        const r = await p.evaluate(async (over) => {
          const f = eval(over), d = document.documentElement, out = { n: 0, over: [], light: [] };
          for (let i = 0; i < 5; i++) {
            scrollTo({ top: i * innerHeight * .4, behavior: 'instant' }); await new Promise((r) => setTimeout(r, 330));
            const o = f(); if (o) { out.n++; o.forEach((x) => out.over.push(i + ': ' + x)); }
          }
          for (const t of ['light', 'dark']) { OlyTheme.set(t); await new Promise((r) => setTimeout(r, 60)); out.light.push((JARVIS_ANY.root.host.getAttribute('data-l') === '1') === (d.getAttribute('data-scheme') === 'light')); }
          out.wide = d.scrollWidth - d.clientWidth; out.ls = window.__ls; JARVIS_ANY.root.host.remove(); out.wide0 = d.scrollWidth - d.clientWidth; return out;
        }, '(' + OVER + ')');
        seen[pg] = r.n;
        if (r.over.length) fail.push(pg + ': covers ' + r.over.join(' / '));
        if (r.wide > r.wide0) fail.push(pg + ': sideways scroll ' + r.wide);
        if (r.ls) fail.push(pg + ': layout shift'); if (errs.length) fail.push(pg + ': ' + errs.join(' / '));
        if (r.light.join() !== 'true,true') fail.push(pg + ': does not follow light / dark ' + r.light);
        if (files !== 'anywhere.css,anywhere.js') fail.push(pg + ': loaded before a tap: ' + files);
      } catch (e) { fail.push(pg + ': ' + e.message.split('\n')[0]); } finally { await p.close(); }
    }
  }));
  const hidden = Object.keys(seen).filter((k) => !seen[k]);
  check(`${name}: ${Object.keys(seen).length} pages have him, ${never.length} never; covers no control, no errors, no sideways scroll, no layout shift, light and dark, only 2 small files before a tap`, !fail.length, fail);
  check(`${name}: shown at some place on every page but the full-screen chart and the expert's wall of buttons`, hidden.every((k) => k === 'nq/terminal.html' || k === 'agency/expert/'), hidden);
}
const ui = (p, f) => p.evaluate(`(() => { const r = JARVIS_ANY.root, $ = (q) => r.querySelector(q); return (${f})($, r) })()`);
const isOpen = (p) => p.evaluate(() => JARVIS_ANY.root.host.hasAttribute('data-open'));
const tapB = async (p) => { await p.waitForFunction(() => !JARVIS_ANY.root.host.hasAttribute('data-away')); await p.locator('#jarvis-any .b').click(); };
const said = async (p, q) => {
  await ui(p, `($) => { $('input').value = ${JSON.stringify(q)}; $('form').requestSubmit(); }`);
  await p.waitForFunction((q) => { const r = JARVIS_ANY.root; return r.querySelector('.q').textContent === q && r.querySelector('.a').textContent !== 'Thinking…'; }, q, { timeout: 30000 });
  return ui(p, `($) => [$('.a').textContent, $('.f').textContent, [...$('.c').querySelectorAll('button:not(.num)')].map((x) => x.textContent), [...$('.l').children].map((x) => x.textContent)]`);
};
async function sheet(br, b) {
  const cx = await ctx(br, PHONE, 'dark'), p = await cx.newPage();
  await p.addInitScript(() => { const v = new EventTarget(); v.height = 874; v.offsetTop = 0; v.width = 402; v.scale = 1; Object.defineProperty(window, 'visualViewport', { value: v }); });
  await p.goto(b + 'renaissance/activity.html'); await there(p);
  await p.evaluate(() => scrollTo({ top: 300, behavior: 'instant' })); await p.waitForTimeout(400);
  const y = await p.evaluate(() => scrollY);
  await tapB(p); await p.waitForTimeout(600);
  const o = await ui(p, `($, r) => ({ open: r.host.hasAttribute('data-open'), role: $('.s').getAttribute('role'), modal: $('.s').getAttribute('aria-modal'), name: r.getElementById($('.s').getAttribute('aria-labelledby')).textContent, focus: r.activeElement === $('.s'), inert: document.body.inert, bottom: Math.round($('.s').getBoundingClientRect().bottom), chips: [...$('.c').children].map((x) => x.textContent), small: [...r.querySelectorAll('.s button, .s a')].filter((x) => x.offsetHeight && x.offsetHeight < 44).length })`);
  check('sheet: a tap opens it: a modal dialog named JARVIS, focus in it, the page behind is inert, three questions and "Tap a number", every target 44 px or more', o.open && o.role === 'dialog' && o.modal === 'true' && o.name === 'JARVIS' && o.focus && o.inert && o.bottom === 874 && o.chips.length === 4 && o.chips[0] === 'Tap a number' && !o.small, o);
  await p.mouse.move(200, 100); await p.mouse.wheel(0, 500); await p.waitForTimeout(200);
  check('sheet: the page behind keeps its place', await p.evaluate(() => scrollY) === y && await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await p.keyboard.press('Escape'); await p.waitForTimeout(450);
  const c = await p.evaluate(() => ({ open: JARVIS_ANY.root.host.hasAttribute('data-open'), inert: document.body.inert, y: scrollY, back: JARVIS_ANY.root.activeElement === JARVIS_ANY.root.querySelector('.b'), vis: getComputedStyle(JARVIS_ANY.root.querySelector('.s')).visibility }));
  check('sheet: Escape closes it, focus goes back to the button, the page lives again', !c.open && !c.inert && c.y === y && c.back && c.vis === 'hidden', c);
  await tapB(p); await p.waitForTimeout(500); await p.touchscreen.tap(200, 60); await p.waitForTimeout(400);
  check('sheet: a tap outside closes it', !(await isOpen(p)));
  const cdp = await cx.newCDPSession(p), touch = (type, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x: 120, y }] });
  const swipe = async (dy, gap) => { const top = await ui(p, `($) => $('.s').getBoundingClientRect().top + 30`); await touch('touchStart', top); for (let i = 1; i <= 8; i++) { await touch('touchMove', top + dy * i / 8); await p.waitForTimeout(gap); } const mid = await ui(p, `($) => Math.round($('.s').getBoundingClientRect().top)`); await touch('touchEnd'); await p.waitForTimeout(500); return Math.round(mid - (top - 30)); };
  await tapB(p); await p.waitForTimeout(500);
  const short = await swipe(40, 60), still = await isOpen(p);
  check('sheet: it follows the finger and springs back from a short slow pull', Math.abs(short - 40) < 4 && still, { short, still });
  await swipe(320, 16);
  check('sheet: a swipe down closes it', !(await isOpen(p)));
  await tapB(p); await p.waitForTimeout(500);
  await ui(p, `($) => $('input').focus()`); await p.evaluate(() => { visualViewport.height = 530; visualViewport.dispatchEvent(new Event('resize')); }); await p.waitForTimeout(600);
  const k = await ui(p, `($) => [$('input').getBoundingClientRect().bottom, $('.s').getBoundingClientRect().top, parseFloat(getComputedStyle($('input')).fontSize)]`);
  check('sheet: the iPhone keyboard never covers the ask box (and no zoom: 16 px text)', k[0] < 530 && k[1] >= 0 && k[2] >= 16, k);
  await p.evaluate(() => JARVIS_ANY.close());
  await p.evaluate(() => { visualViewport.height = 874; const i = document.createElement('input'); i.id = 'tmpq'; document.body.appendChild(i); i.focus({ preventScroll: true }); }); await p.waitForTimeout(300);
  const typing = await p.evaluate(() => JARVIS_ANY.root.host.hasAttribute('data-away'));
  await p.evaluate(() => { document.getElementById('tmpq').remove(); document.documentElement.classList.add('oly-intro-on'); }); await p.waitForTimeout(300);
  const film = await p.evaluate(() => JARVIS_ANY.root.host.hasAttribute('data-away'));
  await p.evaluate(() => { document.documentElement.classList.remove('oly-intro-on'); }); await p.waitForTimeout(400);
  await p.evaluate(() => { const d = document.createElement('div'); d.id = 'tmps'; d.style.cssText = 'position:fixed;inset:200px 0 0 0;z-index:40'; document.body.appendChild(d); JARVIS_ANY.place(); });
  const over = await p.evaluate(() => { const a = JARVIS_ANY.root.host.hasAttribute('data-away'); document.getElementById('tmps').remove(); JARVIS_ANY.place(); return [a, JARVIS_ANY.root.host.hasAttribute('data-away')]; });
  check('button: away while he types in the page, during a film and under the page\'s own sheet; back after', typing && film && over[0] && !over[1], { typing, film, over });
  await p.emulateMedia({ media: 'print' }); check('button: not on paper', await p.evaluate(() => getComputedStyle(JARVIS_ANY.root.host).display) === 'none'); await p.emulateMedia({ media: 'screen' });
  await p.evaluate(() => { window.__f = []; const f = JARVIS_ANY.face; JARVIS_ANY.face = (e, s) => { window.__f.push(s); f(e, s); }; });
  await p.evaluate(() => JARVIS_ANY.open()); await said(p, 'Explain this page'); const st = await p.evaluate(() => window.__f.join());
  check('face: one function, the look can be swapped: think, then answer', /think.*answer/.test(st), st);
  await p.setContent(`<iframe src="${b}renaissance/activity.html"></iframe>`); await p.waitForTimeout(2500);
  check('never inside a frame', await p.evaluate(() => { try { return !frames[0].document.getElementById('jarvis-any'); } catch (e) { return true; } }) && await p.frames()[1].evaluate(() => !document.getElementById('jarvis-any')));
  const calm = await ctx(br, Object.assign({ reducedMotion: 'reduce' }, PHONE), 'light'), p2 = await calm.newPage(); await p2.goto(b + 'renaissance/activity.html'); await there(p2); await tapB(p2);
  const m = await ui(p2, `($) => [$('.s').getAnimations().map((a) => a.transitionProperty).join(), getComputedStyle($('.face')).animationName]`);
  check('Reduce Motion: a fade, nothing moves', !/transform/.test(m[0]) && m[1] === 'none', m);
}
async function ask(br, b) {
  const cx = await ctx(br, PHONE, 'dark'); await cx.addInitScript(() => localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'groq', keys: { groq: 'gsk_test_key_000000000000' } })));
  const out = []; cx.on('request', (r) => { if (!r.url().startsWith(b)) out.push(r.url() + ' ' + (r.postData() || '').slice(0, 4000)); });
  const p = await cx.newPage(), errs = []; p.on('pageerror', (e) => errs.push(e.message));
  /* no key on this first page: his own answers */
  await p.addInitScript(() => { if (!/personal/.test(location.pathname)) localStorage.removeItem('jarvis.smart'); });
  await p.goto(b + 'renaissance/mffu.html'); await there(p); await p.waitForTimeout(800); await p.evaluate(() => JARVIS_ANY.open());
  const ex = await said(p, 'Explain this page');
  check('ask, no key: "Explain this page" says what it is for and quotes the numbers on it, marked as the page\'s', /prop account/.test(ex[0]) && /\$\d/.test(ex[0]) && /numbers on this page|report/i.test(ex[1]), ex);
  const good = await said(p, 'Is this good or bad?');
  check('ask, no key: "Is this good or bad?" gives the verdict from the files with its source, and no link to the page he is on', /tightest|least room/.test(good[0]) && /report/i.test(good[1]) && good[3].length === 0, good);
  const c1 = await said(p, 'What changed here?');
  check('ask, no key: "What changed here?" the first time says so', /First time/.test(c1[0]), c1);
  await p.evaluate(() => { const S = JSON.parse(localStorage.getItem('jarvis.any.seen.v1')), v = S['renaissance/mffu.html'].v, k = Object.keys(v)[0]; v[k] = '$1'; localStorage.setItem('jarvis.any.seen.v1', JSON.stringify(S)); });
  await p.reload(); await there(p); await p.waitForTimeout(800); await p.evaluate(() => JARVIS_ANY.open());
  await p.waitForFunction(() => !JARVIS_ANY.root.querySelector('.r').hidden);
  const c2 = await said(p, 'What changed here?');
  check('ask, no key: the next visit names what moved, old and new', /: \$1, now /.test(c2[0]), c2);
  await p.goto(b + 'renaissance/data.html'); await there(p); await p.evaluate(() => JARVIS_ANY.open()); await p.waitForFunction(() => !JARVIS_ANY.root.querySelector('.r').hidden);
  const next = await ui(p, `($) => [$('.q').textContent, $('.a').textContent]`);
  check('one JARVIS: the last answer is still there on the next page', next[0] === 'What changed here?' && next[1] === c2[0].slice(0, 1500), next);
  await p.goto(b + 'renaissance/more.html'); await p.waitForTimeout(600);
  await p.waitForFunction(() => document.getElementById('toLog') && window.JPAGE); await p.evaluate(() => document.getElementById('toLog').click()); await p.waitForTimeout(900); const more = await p.evaluate(() => document.body.innerText);      // Your talks (jarvis-log.js)
  check('one JARVIS: the JARVIS page lists the same answers', more.includes('What changed here?') && more.includes('Is this good or bad?'), more);
  /* Personal: a smart key is on, and still nothing leaves */
  await p.evaluate(() => { localStorage.setItem('ren.personal.v1', JSON.stringify({ secret: 'zq9' })); });
  await p.goto(b + 'renaissance/personal.html'); await there(p);
  const files = []; p.on('request', (r) => files.push(r.url())); out.length = 0;
  await p.evaluate(() => { const i = document.createElement('h2'); i.textContent = '$98,765 secret'; i.style.fontSize = '40px'; document.querySelector('main').prepend(i); });
  await p.evaluate(() => JARVIS_ANY.open()); const pe = await said(p, 'Explain this page'), pb = await said(p, 'What bills are due?'), pc = await said(p, 'Who painted the Mona Lisa?');
  const kept = await p.evaluate(() => [JSON.stringify(localStorage.getItem('jarvis.any.seen.v1')).includes('personal'), JARVIS_ANY.root.querySelector('.n').textContent]);
  check('Personal: he answers on the phone only and says so; its numbers are not read, not kept', !/98,765/.test(pe[0] + pb[0] + pc[0]) && /Stayed on this phone/.test(pe[1]) && /Stayed on this phone/.test(pb[1]) && !kept[0] && /Nothing from this page goes to an AI/.test(kept[1]) && /only use what is on your phone/.test(pc[0]), { pe, pb, pc, kept });
  check('Personal: with an AI key on, no provider is called and the AI brain is not even loaded', !out.some((u) => /groq|google|openrouter|anthropic/i.test(u)) && !files.some((u) => /\/(chain|brain|agent)\.js/.test(u)), { out, f: files.filter((u) => /chain|brain|agent/.test(u)) });
  /* what a brain gets: page data on an open page, none on a money page */
  const got = async (pg) => { await p.goto(b + pg); await there(p); await p.waitForTimeout(700); await p.evaluate(() => JARVIS_ANY.open()); await p.waitForFunction(() => window.JARVIS_SMART); await p.evaluate(() => { JARVIS_SMART.ask = async (q, o) => { window.__o = o; return { text: 'ok', links: [{ href: location.origin + '/nq/', label: 'Open NQ desk' }, { href: 'https://example.com/', label: 'x' }], follow: ['One more?'] }; }; }); const r = await said(p, 'Why is it like that?'); return [await p.evaluate(() => window.__o.page || null), r]; };
  const [a, ar] = await got('renaissance/mffu.html'), [m] = await got('renaissance/money.html');
  check('a question carries the page (id, name, its numbers, marked as data); a page with his own money on it carries none', a && a.id === 'renaissance/mffu.html' && a.name === 'MFFU center' && a.data === true && a.shows.length > 0 && m === null, { a, m });
  check('follow-up questions from the brain become the chips', ar[2].join() === 'One more?', ar);
  check('links: "Open" once, never to another site', ar[3].join() === 'Open NQ desk', ar);
  /* a spoken question with a stand-in for the phone's speech recognition; the speaker switch is the JARVIS page's */
  await p.addInitScript(() => { window.webkitSpeechRecognition = class { start() { setTimeout(() => { const x = [{ transcript: 'explain this page' }]; x.isFinal = true; this.onresult({ results: [x] }); }, 60); } stop() { setTimeout(() => this.onend(), 10); } }; delete window.SpeechRecognition; localStorage.setItem('jarvis.speak', 'off'); window.__sp = 0; if (window.speechSynthesis) speechSynthesis.speak = () => { window.__sp++; }; });
  await p.goto(b + 'renaissance/activity.html'); await there(p); await p.evaluate(() => JARVIS_ANY.open()); await p.waitForFunction(() => JARVIS_ANY.root.querySelector('.c').children.length);
  await ui(p, `($) => $('.mic').click()`); await p.waitForFunction(() => /What happened/.test(JARVIS_ANY.root.querySelector('.a').textContent));
  const sp = await p.evaluate(() => [window.__sp, JARVIS_ANY.root.querySelector('.mic').getAttribute('aria-pressed')]);
  check('voice: the mic asks what he said; the speaker switched off on the JARVIS page stays off here', sp[0] === 0 && sp[1] === 'false', sp);
  check('no page errors while asking', !errs.length, errs);
}
async function stage(br, b) {
  const cx = await ctx(br, PHONE, 'dark'), p = await cx.newPage(), errs = [], late = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('request', (r) => { if (/anywhere-stage|jarvis-room\.js|jarvis-mini-room|anywhere-ask/.test(r.url())) late.push(r.url()); });
  await p.addInitScript(() => { const f = CanvasRenderingContext2D.prototype.clearRect; window.__p = 0; CanvasRenderingContext2D.prototype.clearRect = function (...a) { if (this.canvas.getAttribute('aria-hidden') === 'true' && this.canvas.style.width === '56px') window.__p++; return f.apply(this, a); }; });
  await p.goto(b + 'renaissance/activity.html'); await there(p); await p.waitForFunction(() => JARVIS_ANY.root.querySelector('.b .face').jm && window.__p > 3);
  await p.waitForFunction(() => !JARVIS_ANY.root.querySelector('.b .face').jm.running, null, { timeout: 15000 });
  const a = await p.evaluate(async () => { const n = window.__p; await new Promise((r) => setTimeout(r, 1500)); return [n, window.__p]; });
  check('button: one slow turn, then nothing is drawn at all (no battery at rest)', a[0] === a[1] && a[0] > 3, a);
  check('nothing of the sheet is loaded before a tap', !late.length, late);
  const st = await p.evaluate(async () => { const f = JARVIS_ANY.root.querySelector('.b .face'), c = f.jm.canvas, o = []; for (const s of ['idle', 'listen', 'think', 'answer', 'speak', 'alert']) { f.jm.at(s, 41); o.push(c.toDataURL().length + ':' + c.toDataURL().slice(-400)); } f.jm.set('idle'); return new Set(o).size; });
  check('machine: every state is its own picture', st === 6, st);
  await tapB(p); await p.waitForFunction(() => JARVIS_ANY.root.querySelector('.st').jm);
  await ui(p, `($) => 1`); await p.waitForFunction(() => window.JARVIS_SMART || true); await said(p, 'How close is ATLAS to payout?'); await p.waitForFunction(() => JARVIS_ANY.root.querySelector('.st[data-glass] .gl canvas'));
  const g = await ui(p, `($) => { const c = $('.gl canvas'), r = $('.gl').getBoundingClientRect(), t = $('.r').getBoundingClientRect(); return [c.getAttribute('aria-label'), $('.a').textContent, r.left >= 0 && r.right <= innerWidth, r.bottom <= t.top + 1]; }`);
  const nums = (g[0].match(/\$[\d,]+/g) || []);
  check('glass: the picture says its exact numbers in words, the same as the answer; it stands above the words, never on them', nums.length > 1 && nums.some((n) => g[1].includes(n)) && g[2] && g[3], g);
  await said(p, 'Explain this page'); await p.waitForTimeout(200); check('glass: an answer with no picture takes the old one away', await ui(p, `($) => $('.gl').hidden`));
  await p.evaluate(() => JARVIS_ANY.close()); await p.waitForTimeout(600); check('closing leaves no WebGL canvas behind', await ui(p, `($) => !$('.lv')`)); check('stage: no page errors', !errs.length, errs);
}
(async () => {
  const [s, b] = await serve(), br = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] }), part = process.argv[2];
  try {
    if (part === 'phone') await walk(br, b, PHONE, 'phone 402x874'); else if (part === 'desk') await walk(br, b, DESK, 'computer 1440 wide');
    else if (part === 'sheet') await sheet(br, b); else if (part === 'ask') await ask(br, b); else if (part === 'stage') await stage(br, b);
  } catch (e) { check(part + ' ran to its end', false, e.message.slice(0, 500)); }
  await br.close(); s.close(); process.exit(bad ? 1 : 0);
})();
