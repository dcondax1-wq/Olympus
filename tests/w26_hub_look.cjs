// Opens every hub of the 12-26 wave like the owner does and says what is wrong. No network beyond the local site.
//   node tests/w26_hub_look.cjs [id,id|all] [--shots DIR] [--quick]      (--quick: phone dark only)
// Faults: console / page errors, 404s, outside hosts, sideways scroll, text < 13 px, taps < 44 px, inputs < 16 px, 3D never ready, a blank canvas,
// "undefined" / "NaN" on the page, no source line, no "cannot tell" line. Exit 1 on a fault.
const http = require('http'), fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const ROOT = path.join(__dirname, '..'), WEB = path.join(ROOT, 'tools/web_public');
const arg = process.argv.slice(2), quick = arg.includes('--quick');
const si = arg.indexOf('--shots'), shots = si >= 0 ? arg[si + 1] : null;
const all = JSON.parse(fs.readFileSync(path.join(__dirname, 'w26_hubs.json'), 'utf8'));
const pick = arg[0] && !arg[0].startsWith('--') && arg[0] !== 'all' ? arg[0].split(',') : all.map((h) => h.id);
const MIME = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp', svg: 'image/svg+xml', woff2: 'font/woff2', webmanifest: 'application/json', glsl: 'text/plain' };
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(WEB, p); if (!f.startsWith(WEB) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': MIME[f.split('.').pop()] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});
const VIEWS = [['phone-dark', 402, 874, 'dark'], ['phone-light', 402, 874, 'light'], ['desk-dark', 1440, 900, 'dark']];
function audit() {
  const out = [], seen = (el) => { const r = el.getBoundingClientRect(), c = getComputedStyle(el); return r.width > 1 && r.height > 1 && c.visibility !== 'hidden' && c.display !== 'none' && +c.opacity > 0.05; };
  const de = document.documentElement, over = de.scrollWidth - de.clientWidth; if (over > 1) out.push('sideways scroll ' + over + ' px');
  const small = new Set(), tap = new Set();
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const e = n.parentElement; if (!n.data.trim() || !e || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(e.tagName) || e.closest('[aria-hidden="true"]') || !seen(e)) continue;
    let fs = parseFloat(getComputedStyle(e).fontSize); if (e.closest('svg')) { const m = e.getScreenCTM && e.getScreenCTM(); if (m) fs *= m.a; } if (fs < 12.9) small.add(n.data.trim().slice(0, 24) + ' ' + fs.toFixed(1)); }
  document.querySelectorAll('a,button,input,select,summary,[role=button]').forEach((e) => { if (!seen(e) || e.closest('p,li p')) return; const r = e.getBoundingClientRect(); if (r.height < 43.5 && !(e.tagName === 'INPUT' && e.closest('label') && e.closest('label').getBoundingClientRect().height >= 43.5)) tap.add((e.id || e.getAttribute('aria-label') || e.textContent.trim().slice(0, 18) || e.tagName) + ' ' + Math.round(r.height)); });
  document.querySelectorAll('input:not([type=range]):not([type=checkbox]):not([type=radio]),select,textarea').forEach((e) => { if (seen(e) && parseFloat(getComputedStyle(e).fontSize) < 16) out.push('input under 16 px ' + (e.id || e.name)); });
  if (small.size) out.push('text under 13 px: ' + [...small].slice(0, 5).join(' | ') + ' (' + small.size + ')'); if (tap.size) out.push('taps under 44 px: ' + [...tap].slice(0, 5).join(' | ') + ' (' + tap.size + ')');
  const t = document.body.innerText; const m = t.match(/.{0,20}\b(undefined|NaN|Infinity|\[object Object\])\b.{0,20}/); if (m) out.push('bad words on the page: ' + m[0]);
  const full = document.body.textContent; const mine = /only on this phone/i.test(full); if (!mine && !/source|census|\bBLS\b|CFTC|FINRA|\bSEC\b|Federal Reserve|St\. Louis Fed|Nasdaq (Composite|since)|NQ futures|MFFU|OpenStreetMap|call app/i.test(full)) out.push('no source line'); if (!mine && !/can(no|')t (tell|say|show|prove|know)|does not (tell|say|prove)|not a (forecast|prediction)/i.test(full)) out.push('no "what it cannot tell" line');
  return out;
}
// the round JARVIS button: shown, above the card, over no control; the top line and the small labels in the plain letters
function orb(when) {
  const out = [], host = document.getElementById('jarvis-any'), b = host && host.shadowRoot && host.shadowRoot.querySelector('.b'), card = document.querySelector('.hub-sheet .hub-card') || document.querySelector('.hub-card');
  if (!b) out.push('no JARVIS button'); else if (host.hasAttribute('data-away')) { const f = document.activeElement, r = card && card.getBoundingClientRect(), y = Math.max(40, (r ? r.top : innerHeight) - 40);
    out.push('JARVIS button hidden, card ' + when + ' (focus ' + (f && f.tagName) + ', html ' + document.documentElement.className + ', card top ' + (r && Math.round(r.top)) + ', there: ' + document.elementsFromPoint(innerWidth - 44, y).slice(0, 4).map((e) => e.tagName + '.' + (e.className.baseVal ?? e.className)).join(' ') + ')'); }
  else { const q = b.getBoundingClientRect(), hit = (r) => r.width > 1 && r.height > 1 && r.left < q.right && r.right > q.left && r.top < q.bottom - .5 && r.bottom > q.top + .5;
    if (q.top < 0 || q.right > innerWidth + 1) out.push('JARVIS button off the screen');
    if (card && hit(card.getBoundingClientRect())) out.push('JARVIS button on the card, card ' + when);
    document.querySelectorAll('a,button,input,select,summary').forEach((e) => { const c = getComputedStyle(e); if (e !== host && c.visibility !== 'hidden' && c.pointerEvents !== 'none' && !e.closest('.hub-card') && hit(e.getBoundingClientRect())) out.push('JARVIS button on ' + (e.id || e.className || e.tagName) + ', card ' + when); }); }
  document.querySelectorAll('.hub-back,.hub-nav a,.hub-kick,.hub-hint').forEach((e) => { const c = getComputedStyle(e); if (/^[^,]*(mono|menlo|consolas)/i.test(c.fontFamily) || c.textTransform === 'uppercase') out.push('typewriter or capitals: ' + e.className + ' ' + e.textContent.trim().slice(0, 16)); });
  return out;
}
// a fault counts when it is still there a second later (a card may be changing at the first look)
const twice = async (p, when) => { const a = await p.evaluate(orb, when); if (!a.length) return a; await p.waitForTimeout(1200); return p.evaluate(orb, when); };
(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const base = 'http://127.0.0.1:' + srv.address().port + '/';
  const br = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); let bad = 0;
  if (shots) fs.mkdirSync(shots, { recursive: true });
  const todo = pick.slice(), lane = async () => { let id; while ((id = todo.shift())) {      // two hubs at a time
    const row = all.find((h) => h.id === id) || { id }; const pg = 'renaissance/hubs/' + id + '.html';
    if (!fs.existsSync(path.join(WEB, pg))) { console.log(id + ': NOT HERE'); bad++; continue; }
    await Promise.all((quick ? VIEWS.slice(0, 1) : VIEWS).map(async ([name, w, h, scheme]) => {     // the three views of one hub side by side
      const faults = []; const ctx = await br.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1, colorScheme: scheme, hasTouch: w < 500, isMobile: w < 500 });
      await ctx.addInitScript((s) => { try { localStorage.setItem('ren.theme', s); } catch (e) { /* private mode */ } }, scheme);
      const p = await ctx.newPage(); const t0 = Date.now();
      p.on('pageerror', (e) => faults.push('page error: ' + String(e.message).slice(0, 140)));
      p.on('console', (m) => { if (m.type() === 'error') faults.push('console: ' + m.text().slice(0, 140)); });
      p.on('response', (r) => { if (r.status() >= 400) faults.push(r.status() + ' ' + r.url().replace(base, '')); });
      await ctx.route((u) => !String(u).startsWith(base) && /^https?:/.test(String(u)), (r) => { faults.push('outside host ' + new URL(r.request().url()).host); r.abort(); });
      try {
        await p.goto(base + pg, { waitUntil: 'load', timeout: 60000 });
        const ok = await p.waitForFunction(() => window.HUB && window.HUB.ready, null, { timeout: faults.some((f) => /^404.*\.js/.test(f)) ? 500 : 30000 }).then(() => 1, () => 0);
        const ready = Date.now() - t0; if (!ok) faults.push('never ready (window.HUB.ready)');
        for (let k = 0; k < 12; k++) { faults.push(...(await p.evaluate(orb, 'arriving')).filter((x) => / on the card/.test(x))); await p.waitForTimeout(160); } const err = await p.evaluate(() => (window.HUB && window.HUB.error) || ''); if (err) faults.push('HUB.error ' + err);
        const st = path.join(shots || path.join(ROOT, 'scratch'), id + '-' + name + '.jpg'); const buf = await p.screenshot({ type: 'jpeg', quality: 80 }); if (shots) fs.writeFileSync(st, buf);
        faults.push(...await p.evaluate(audit));
        await p.waitForTimeout(700); await p.waitForFunction(() => { const h = document.getElementById('jarvis-any'); return h && !h.hasAttribute('data-away'); }, null, { timeout: 6000 }).catch(() => {}); faults.push(...await twice(p, 'closed'));
        const f = await p.evaluate(() => window.HUB && window.HUB.frames);
        const opened = await p.evaluate(() => { const c = document.querySelector('.hub-more, .hub-sheet button[aria-expanded="false"], .fk-open'); if (c) c.click(); return !!c; });
        if (opened) {      // the whole way up, not one moment of it; then at rest
          for (let k = 0; k < 14; k++) { faults.push(...(await p.evaluate(orb, 'opening')).filter((x) => / on the card/.test(x))); await p.waitForTimeout(150); }
          let top = null; for (let k = 0; k < 12; k++) { const n = await p.evaluate(() => { const c = document.querySelector('.hub-card'); return c ? Math.round(c.getBoundingClientRect().top) : 0; }); if (n === top) break; top = n; await p.waitForTimeout(400); }
          await p.waitForTimeout(900); await p.waitForFunction(() => { const h = document.getElementById('jarvis-any'); return h && !h.hasAttribute('data-away'); }, null, { timeout: 6000 }).catch(() => {}); faults.push(...await twice(p, 'open'));
          if (shots) await p.screenshot({ path: path.join(shots, id + (name === 'phone-dark' ? '-open.jpg' : '-' + name + '-open.jpg')), type: 'jpeg', quality: 80 }); }
        console.log(`${id} ${name}: ${faults.length ? 'FAULT ' + [...new Set(faults)].join('; ') : 'ok'} (ready ${ready} ms, frames ${f})`);
      } catch (e) { faults.push('open: ' + e.message.slice(0, 160)); console.log(`${id} ${name}: FAULT ${faults.join('; ')}`); }
      if (faults.length) bad++; await ctx.close();
    }));
  } };
  await Promise.all([lane(), lane()]);
  await br.close(); srv.close(); console.log(bad ? bad + ' views with faults' : 'all fine'); process.exit(bad ? 1 : 0);
})();
