// The finished site's own judge: every page on a phone, a tablet and a computer. node agency/golive/check.cjs <site folder> '{"name","phone","live","shots"}'
// Nothing leaves this machine: a small local server serves the folder, and a page that asks for any other address fails.
const fs = require('fs'), path = require('path'), http = require('http');
let pw; try { pw = require('playwright'); } catch (_) { pw = require('/opt/node22/lib/node_modules/playwright'); }
const root = path.resolve(process.argv[2]), J = JSON.parse(process.argv[3]);
const MIME = { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.js': 'text/javascript', '.css': 'text/css' };
const srv = http.createServer((q, s) => { let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!f.startsWith(root) || !fs.existsSync(f)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(s); });
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}/`, b = await pw.chromium.launch(), bad = [], pages = fs.readdirSync(root).filter((f) => f.endsWith('.html')).sort((a, z) => (a === 'index.html' ? -1 : z === 'index.html' ? 1 : a < z ? -1 : 1)); let seconds = 0, kb = 0;
  const one = async (f, [vn, w, h, m]) => {
    const say = (x) => bad.push(`${f} on a ${vn}: ${x}`), c = await b.newContext({ viewport: { width: w, height: h }, isMobile: m, hasTouch: m, reducedMotion: f === 'index.html' ? 'no-preference' : 'reduce' }), p = await c.newPage(); let bytes = 0;
    p.on('console', (x) => { if (x.type() === 'error') say('script error, ' + x.text().slice(0, 90)); }); p.on('pageerror', (e) => say('script error, ' + String(e).slice(0, 90)));
    p.on('request', (r) => { if (!r.url().startsWith(base) && !r.url().startsWith('data:')) say('asks another address, ' + r.url().slice(0, 60)); }); p.on('response', async (r) => { if (r.status() >= 400) say('a file is missing, ' + r.url().slice(base.length)); });
    const cdp = await c.newCDPSession(p); await cdp.send('Network.enable'); cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength; });
    await p.addInitScript(() => { window.__l = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) window.__l = e.startTime; }).observe({ type: 'largest-contentful-paint', buffered: true }); });
    await p.goto(base + (f === 'index.html' ? '' : f), { waitUntil: 'load', timeout: 20000 }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(f === 'index.html' ? 2600 : 150);
    if (f === 'index.html' && vn === 'phone') { seconds = +((await p.evaluate(() => window.__l)) / 1000).toFixed(1); kb = Math.round(bytes / 1024); if (kb > 1500) say(`heavy, ${kb} KB`); }
    if (J.shots && vn !== 'tablet') { fs.mkdirSync(J.shots, { recursive: true }); await p.screenshot({ path: path.join(J.shots, `${f.replace('.html', '')}-${vn}.jpg`), type: 'jpeg', quality: 80 }); }
    const r = await p.evaluate(async (J) => {
      const out = [], W = innerWidth, vis = (e) => { const s = getComputedStyle(e), x = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && x.width > 0 && x.height > 0; };
      if (document.documentElement.scrollWidth > W + 1) out.push('scrolls sideways by ' + (document.documentElement.scrollWidth - W) + ' px'); if (document.querySelectorAll('h1').length !== 1) out.push('not exactly one big title');
      const no = /noindex/.test((document.querySelector('meta[name=robots]') || {}).content || ''), note = document.querySelector('.note'), t = document.body.innerText;
      if (!J.live && (!no || !note || !/not their official site/.test(note.textContent))) out.push('the draft line or the search block is missing'); if (J.live && note) out.push('the draft line is still there'); if (J.live && (document.querySelector('.slot') || /\b(goes?) here\b/i.test(document.body.textContent.replace(/It goes where/g, '')))) out.push('an open place is still there');
      if (J.live && no && !/thanks|404/.test(location.pathname)) out.push('search engines are kept out'); if (!t.toLowerCase().includes(J.name.toLowerCase())) out.push('the name is missing');
      for (const a of document.querySelectorAll('a[href^="tel:"]')) if (a.getAttribute('href') !== 'tel:+1' + J.phone) { out.push('a call button has the wrong number'); break; }
      for (const e of document.querySelectorAll('a,button,summary,input:not([type=hidden]):not([type=range])')) { const x = e.getBoundingClientRect(); if (vis(e) && !e.closest('.hp') && x.height < 40) { out.push('too small to tap: ' + (e.textContent || e.name || '').trim().slice(0, 30)); break; } }
      for (const e of document.querySelectorAll('h1,h2,h3,p,li,summary,td,label')) if (vis(e) && !e.closest('.hp')) { const x = e.getBoundingClientRect(); if (x.left < -2 || x.right > W + 2) { out.push('cut off at the side: ' + e.textContent.trim().slice(0, 40)); break; } }
      for (const w of ['undefined', '[[', ']]', 'NaN', '[object', 'null']) if (t.includes(w)) out.push('broken words: ' + w); if (/[\u2013\u2014]/.test(t)) out.push('a long dash');
      const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (s) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; }, lum = (c) => { const g = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * g(c[0]) + .7152 * g(c[1]) + .0722 * g(c[2]); };
      for (const e of document.querySelectorAll('section h2,section h3,section p,summary,.call,.pg h1,.pg h2,.pg p,.pg a,.pg label,.foot a,.foot b,.sub a,.tellnow,td')) { if (!vis(e) || e.closest('.hero')) continue; let q = e; const st = []; while (q) { const c = rgb(getComputedStyle(q).backgroundColor); if (c[3] > 0) { st.push(c); if (c[3] === 255) break; } q = q.parentElement; }
        let bg = [255, 255, 255]; for (const c of st.reverse()) bg = bg.map((v, i) => v + (c[i] - v) * c[3] / 255); const cs = getComputedStyle(e), a = lum(rgb(cs.color)), z = lum(bg), k = (Math.max(a, z) + .05) / (Math.min(a, z) + .05); if (k < (parseFloat(cs.fontSize) >= 24 ? 3 : 4.5)) { out.push(`hard to read (${k.toFixed(1)}): ` + e.textContent.trim().slice(0, 30)); break; } }
      for (let y = 0; y < document.body.scrollHeight; y += innerHeight * .8) { scrollTo(0, y); await new Promise((r) => setTimeout(r, 30)); } for (const i of document.images) i.loading = 'eager'; for (let n = 0; n < 60 && ![...document.images].every((i) => i.complete); n++) await new Promise((r) => setTimeout(r, 100)); await new Promise((r) => setTimeout(r, 150));
      const dead = [...document.images].filter((i) => !i.naturalWidth).length; if (dead) out.push(dead + ' pictures did not load');
      return { out, links: [...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')).filter((h) => !/^(https?:|tel:|#)/.test(h)) };
    }, J);
    r.out.forEach(say); for (const l of new Set(r.links)) if (!fs.existsSync(path.join(root, l.replace(/^\//, '').split('#')[0] || 'index.html'))) say('a link goes nowhere, ' + l); await c.close();
  };
  const V = [['phone', 390, 844, true], ['small phone', 360, 740, true], ['tablet', 820, 1180, true], ['computer', 1440, 900, false]]; await one('index.html', V[0]);   // alone, so the speed is honest
  const jobs = pages.flatMap((f) => V.map((v) => [f, v])).slice(1); await Promise.all([0, 1, 2, 3].map(async () => { while (jobs.length) { const j = jobs.shift(); try { await one(...j); } catch (e) { bad.push(`${j[0]} on a ${j[1][0]}: did not open, ${String(e).slice(0, 100)}`); } } }));
  await b.close(); srv.close(); console.log(JSON.stringify({ bad: [...new Set(bad)], pages: pages.length, seconds, kb }));
})();
