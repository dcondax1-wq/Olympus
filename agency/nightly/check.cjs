// The nightly drafts' own strict judge: opens each draft on a phone, a small phone and a computer and says what is wrong.
//   node agency/nightly/check.cjs <web root (tools/web_public/agency)> <jobs.json: [{id, path, name, phone10, shots}]> <out.json>
// Nothing leaves this machine: a tiny local server serves the files, and any request to another address fails the draft.
const fs = require('fs'), path = require('path'), http = require('http');
let pw; try { pw = require('playwright'); } catch (_) { pw = require('/opt/node22/lib/node_modules/playwright'); }
const [root, jobsFile, outFile] = process.argv.slice(2), jobs = JSON.parse(fs.readFileSync(jobsFile, 'utf8'));
const MIME = { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.woff2': 'font/woff2', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css' };
const srv = http.createServer((q, s) => {
  const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
  if (!f.startsWith(path.resolve(root)) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { s.writeHead(404); return s.end(); }
  s.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s);
});
const VIEWS = [['phone', 390, 844, true, 1], ['small', 360, 740, true, 1], ['tablet', 820, 1180, true, 1], ['computer', 1440, 900, false, 1]];

async function one(b, base, j, [vn, w, h, mobile]) {
  const bad = [], c = await b.newContext({ viewport: { width: w, height: h }, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1 }), p = await c.newPage();
  let bytes = 0;
  p.on('console', (m) => { if (m.type() === 'error') bad.push('script error: ' + m.text().slice(0, 90)); });
  p.on('pageerror', (e) => bad.push('script error: ' + String(e).slice(0, 90)));
  p.on('request', (r) => { if (!r.url().startsWith(base) && !r.url().startsWith('data:')) bad.push('asks another address: ' + r.url().slice(0, 60)); });
  p.on('response', (r) => { if (r.status() >= 400) bad.push('missing file: ' + r.url().split('/').slice(-2).join('/')); });
  const cdp = await c.newCDPSession(p); await cdp.send('Network.enable');
  cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
  if (vn === 'phone') { await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 70, downloadThroughput: 9e6 / 8, uploadThroughput: 1e6 / 8 }); await cdp.send('Emulation.setCPUThrottlingRate', { rate: 2 }); }
  await p.addInitScript(() => { window.__l = 0; window.__c = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__l = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true });
    new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) { window.__c += e.value; if (e.value > .02) window.__w = e.sources.map((q) => q.node && (q.node.className || q.node.id || q.node.nodeName)).join(' ').slice(0, 60); } }).observe({ type: 'layout-shift', buffered: true }); });
  await p.goto(base + j.path, { waitUntil: 'load', timeout: 20000 }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(3700);
  const first = bytes;
  if (j.shots && (vn === 'phone' || vn === 'computer')) await p.screenshot({ path: path.join(j.shots, vn + '.jpg'), type: 'jpeg', quality: 80 });
  const r = await p.evaluate(({ j }) => {
    const out = [], W = innerWidth, H = innerHeight, vis = (e) => { const s = getComputedStyle(e), b = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && b.width > 0 && b.height > 0; };
    if (document.documentElement.scrollWidth > W + 1) out.push('scrolls sideways by ' + (document.documentElement.scrollWidth - W) + ' px');
    if (!/noindex/.test((document.querySelector('meta[name=robots]') || {}).content || '')) out.push('search engines are not kept out');
    const note = document.querySelector('.note'); if (!note || !vis(note) || !note.textContent.includes(j.name) || !/not their official site/.test(note.textContent)) out.push('the draft line is missing');
    if (document.querySelectorAll('h1').length !== 1) out.push('not exactly one h1');
    const hero = document.querySelector('.hero'), hb = hero.getBoundingClientRect();
    if (hb.width < W - 1) out.push('the first screen is not full width');
    if (!hero.innerText.toLowerCase().includes(j.name.toLowerCase())) out.push('their name is not on the first screen');
    const tel = [...document.querySelectorAll('a[href^="tel:"]')]; if (!tel.length || tel.some((a) => a.getAttribute('href') !== 'tel:+1' + j.phone10)) out.push('a call button has the wrong number');
    if (!tel.some((a) => { const b = a.getBoundingClientRect(); return vis(a) && b.top >= 0 && b.bottom <= H; })) out.push('no call button on the first screen');
    for (const e of document.querySelectorAll('h1,h2,h3,p,li,summary,a,b,td,button')) {
      if (!vis(e)) continue; const b = e.getBoundingClientRect(); if ((b.left < -2 || b.right > W + 2) && !e.closest('[aria-hidden=true]')) { out.push('cut off at the side: ' + (e.textContent || '').trim().slice(0, 40)); break; }
      if (e.scrollWidth > e.clientWidth + 3 && e.clientWidth && getComputedStyle(e).display !== 'inline') { out.push('text wider than its box: ' + (e.textContent || '').trim().slice(0, 40)); break; } }
    for (const e of document.querySelectorAll('a,button,summary')) { const b = e.getBoundingClientRect(); if (vis(e) && b.height < 40) { out.push('too small to tap: ' + (e.textContent || e.ariaLabel || '').trim().slice(0, 30)); break; } }
    // first screen: text blocks must not sit on each other
    const t = [...hero.querySelectorAll('h1,p,.call,.top b,.pick,.tabs,.chips,.sw,.deg,.top nav')].filter(vis).filter((e) => !e.closest('[aria-hidden=true]') || e.matches('.deg'));
    for (let i = 0; i < t.length; i++) for (let k = i + 1; k < t.length; k++) { if (t[i].contains(t[k]) || t[k].contains(t[i])) continue; const a = t[i].getBoundingClientRect(), b = t[k].getBoundingClientRect();
      const x = Math.min(a.right, b.right) - Math.max(a.left, b.left), y = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (x > 6 && y > 6) out.push('two texts on top of each other: ' + (t[i].textContent || '').trim().slice(0, 20) + ' / ' + (t[k].textContent || '').trim().slice(0, 20)); }
    // the solid-colour texts must be readable (4.5 : 1, large 3 : 1)
    const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (s) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
    const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
    for (const e of document.querySelectorAll('section h2,section h3,section p,summary,.call,.note,.big,td')) { if (!vis(e)) continue; let q = e, st = [];
      while (q) { const c = rgb(getComputedStyle(q).backgroundColor); if (c[3] > 0) { st.push(c); if (c[3] === 255) break; } q = q.parentElement; }
      let bg = [255, 255, 255]; for (const c of st.reverse()) bg = bg.map((v, i) => v + (c[i] - v) * c[3] / 255);
      const cs = getComputedStyle(e), fg = rgb(cs.color), a = lum(fg), z = lum(bg), k = (Math.max(a, z) + .05) / (Math.min(a, z) + .05), big = parseFloat(cs.fontSize) >= 24;
      if (k < (big ? 3 : 4.5)) { out.push('hard to read (' + k.toFixed(1) + '): ' + (e.textContent || '').trim().slice(0, 30)); break; } }
    const txt = [...document.body.children].filter((e) => e.tagName !== 'SCRIPT').map((e) => e.textContent).join(' '); for (const w of ['undefined', 'None', 'NaN', '{', '}', 'lorem', '[object', ' ,', '..']) if (txt.includes(w)) out.push('broken words: ' + w);
    if (txt.replace(/\s+/g, ' ').length < 1800) out.push('too thin'); 
    return { out, lcp: Math.round(window.__l), cls: +window.__c.toFixed(3), who: window.__w || '', text: txt };
  }, { j });
  bad.push(...r.out);
  if (vn === 'phone') { if (r.lcp > 2500) bad.push('slow first picture: ' + r.lcp + ' ms'); if (first > 1.5e6) bad.push('heavy: ' + Math.round(first / 1024) + ' KB'); }
  if (r.cls > .05) bad.push('the page jumps: ' + r.cls + ' ' + r.who);
  // every picture lower down really loads
  await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += innerHeight * .8) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 60)); } }); await p.evaluate(() => { for (const i of document.images) i.loading = 'eager'; }); await p.waitForFunction(() => [...document.images].every((i) => i.complete), null, { timeout: 9000 }).catch(() => {}); await p.waitForTimeout(vn === 'phone' ? 500 : 150);
  const dead = await p.evaluate(() => [...document.images].filter((i) => !i.naturalWidth && (i.getAttribute('src') || i.srcset || !i.hidden)).length); if (dead) bad.push(dead + ' pictures did not load');
  if (process.env.FULL && j.shots) { await p.evaluate(() => scrollTo(0, 0)); await p.screenshot({ path: path.join(j.shots, vn + '-full.jpg'), type: 'jpeg', quality: 70, fullPage: true }); }
  await c.close(); return { view: vn, bad: [...new Set(bad)], lcp: r.lcp, kb: Math.round(first / 1024), cls: r.cls, text: vn === 'phone' ? r.text : undefined };
}
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port + '/', b = await pw.chromium.launch(), res = {};
  for (const j of jobs) { res[j.id] = []; // the timed phone view runs alone, so the speed number is honest; the rest side by side
    try { res[j.id].push(await one(b, base, j, VIEWS[0])); res[j.id].push(...await Promise.all(VIEWS.slice(1).map((v) => one(b, base, j, v)))); } catch (e) { res[j.id].push({ view: 'open', bad: ['did not open: ' + String(e).slice(0, 120)] }); } }
  fs.writeFileSync(outFile, JSON.stringify(res)); await b.close(); srv.close();
})();
