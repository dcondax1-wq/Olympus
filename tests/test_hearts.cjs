// The owner's hearts (12-25; the doors were a Home he did not pick, kept on branch night-1225-hearts) in a real browser:   node tests/test_hearts.cjs   (~50 s, software drawing, pages side by side)
//   11 + 12   the thinking picture left the JARVIS page with the command room (12-25): his answers and pictures are tested in tests/test_jarvis_page.cjs
//   18 melt   agency/melt.*                the name and trade on both pictures, the finger, "Show them", their own picture, nothing sent
//   all       no 3D (no WebGL2) = the still pictures and everything still works; Reduce Motion = one picture; no sideways scroll; 44 px taps
// No network: only the local port. Needs the preinstalled Playwright (SKIP without it).
'use strict';
const http = require('http'), fs = require('fs'), path = require('path');
let pw; try { pw = require('./_still.cjs'); } catch (e) { console.log('SKIP: no playwright for node here'); process.exit(0); }
const HERE = __dirname, ROOT = path.join(HERE, '..', 'tools', 'web_public'), DEC = JSON.parse(fs.readFileSync(path.join(HERE, 'fixtures', 'jarvis30', 'dec24.json'), 'utf8'));
const MT = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', mp4: 'video/mp4', webmanifest: 'application/manifest+json' };
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + (JSON.stringify(x) || '').slice(0, 500)}`); };
(async () => {
  const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } const R = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''), h = { 'content-type': MT[f.split('.').pop()] || 'application/octet-stream', 'accept-ranges': 'bytes' }; if (R) { const a = +R[1], z = R[2] ? +R[2] : b.length - 1; r.writeHead(206, { ...h, 'content-range': `bytes ${a}-${z}/${b.length}` }); return r.end(b.subarray(a, z + 1)); } r.writeHead(200, h); r.end(b); }); });
  await new Promise((g) => srv.listen(0, '127.0.0.1', g)); const O = 'http://127.0.0.1:' + srv.address().port, br = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  async function open(pg, o = {}) {
    const c = await br.newContext({ viewport: o.vp || { width: 402, height: 874 }, isMobile: true, hasTouch: true, reducedMotion: o.rm ? 'reduce' : 'no-preference', serviceWorkers: 'block' }), out = [];
    await c.route('**/*', (r) => { const u = r.request().url(); if (u.startsWith('blob:') || u.startsWith('data:')) return r.continue(); if (!u.startsWith(O)) { out.push(r.request().method() + ' ' + u); return r.abort(); } const k = new URL(u).pathname.slice(1); if (o.files && k in DEC) return DEC[k] ? r.fulfill({ contentType: 'application/json', body: JSON.stringify(DEC[k]) }) : r.fulfill({ status: 404 }); return r.continue(); });
    await c.addInitScript((flat) => { try { sessionStorage.setItem('oly.intro.off', '1'); sessionStorage.setItem('oly.forge.seen', '1'); } catch (e) { /* */ } if (flat) { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { return t === 'webgl2' ? null : g.call(this, t, ...a); }; } }, !!o.flat);
    const p = await c.newPage(); p.errs = []; p.out = out; p.on('pageerror', (e) => p.errs.push(String(e))); if (o.clock) await p.clock.install({ time: o.clock }); await p.goto(O + '/' + pg, { waitUntil: 'domcontentloaded' }); return p;
  }
  const until = (p, f, a, ms) => p.waitForFunction(f, a, { timeout: ms || 40000 }).then(() => true, () => false), wide = (p) => p.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  const words = (p) => p.evaluate(() => [...document.querySelectorAll('.wb-world')].map((w) => w.querySelector('.wb-low').innerText.replace(/\s+/g, ' ')));

  const ask = (p, q) => p.evaluate((x) => { document.getElementById('q').value = x; document.getElementById('ask').requestSubmit(); }, q);
  const T0 = new Date('2026-12-25T14:00:00Z'), smart = (p) => until(p, () => document.getElementById('ans').dataset.ready === '1' && window.JARVIS_SMART && JARVIS_SMART.status().brain === 'brain', null, 60000);
  const melt = async () => {
    const p = await open('agency/melt.html#n=Countrywide%20Plumbing%20%26%20Heating&t=Plumbing&w=Frederick&b=none'); check('18. it draws', await until(p, () => window.MELT && MELT.stage && MELT.stage.frames > 10 && document.getElementById('melt').classList.contains('gl')), p.errs);
    const s = await p.evaluate(() => ({ n: document.getElementById('nm').value, t: MELT.shop.trade.id, k: MELT.shop.kind, w: MELT.shop.town })); check('18. the shop of the link', s.n === 'Countrywide Plumbing & Heating' && s.t === 'plumber' && s.k === 'none' && s.w === 'Frederick', s);
    const drag = async (a, b) => { await p.mouse.move(a, 260); await p.mouse.down(); for (let i = 1; i <= 10; i++) await p.mouse.move(a + (b - a) * i / 10, 260); await p.mouse.up(); await p.waitForTimeout(250); return p.evaluate(() => MELT.st.to); };
    const r = await drag(200, 340), l = await drag(330, 70); check('18. the finger melts it, both ways', r > .9 && l < .15, [r, l]);
    const sm = await p.evaluate(() => [...document.querySelectorAll('.ml a,.ml button,.ml input:not([hidden])')].filter((e) => e.checkVisibility()).map((e) => [e.id || e.value || e.className, Math.round(e.getBoundingClientRect().height)]).filter((x) => x[1] < 44)); check('18. every tap is 44 px', !sm.length, sm);
    await p.setInputFiles('#file', path.join(ROOT, 'agency', 'melt.webp')); check('18. their own picture becomes the before', await until(p, () => MELT.shop.kind === 'photo', null, 6000));
    await p.click('#trades [value=restaurant]'); await p.click('#go'); check('18. Show them: only the phone, and it melts by itself', await until(p, () => document.getElementById('melt').classList.contains('show') && getComputedStyle(document.getElementById('panel')).visibility === 'hidden', null, 5000) && await until(p, () => MELT.st.x > .97 && !MELT.st.play, null, 30000), await p.evaluate(() => MELT.st));
    await p.click('#x'); check('18. and back', await until(p, () => !document.getElementById('melt').classList.contains('show'), null, 3000)); const kept = await p.evaluate(() => localStorage.getItem('agency.melt.v1')); check('18. the name is kept on this phone, the picture is not', /Countrywide/.test(kept) && !/data:|blob:/.test(kept), kept);
    check('18. nothing is sent anywhere', p.out.every((u) => /^GET https:\/\/fonts\.g/.test(u)), p.out); check('18. no sideways scroll, no script error', (await wide(p)) <= 0 && !p.errs.length, p.errs); await p.context().close();
    const [f, a] = await Promise.all([open('agency/melt.html#n=Roy&t=Auto%20repair&b=own', { flat: true, vp: { width: 375, height: 667 } }), open('renaissance/agency-all.html')]); await Promise.all([f.waitForTimeout(1500), a.waitForTimeout(4000)]);
    const v = await f.evaluate(() => { const e = document.getElementById('rng'); e.value = 20; e.dispatchEvent(new Event('input')); return { x: document.getElementById('melt').style.getPropertyValue('--x'), w: document.getElementById('cB').width, note: document.getElementById('note').textContent, over: document.documentElement.scrollWidth - innerWidth }; }); check('18. no 3D: the same two pictures, flat; a shop with a site is told the old one is a sample', v.x === '20%' && v.w === 760 && /sample/.test(v.note) && v.over <= 0 && !f.errs.length, [v, f.errs]);
    const g = await open('renaissance/agency.html'); await g.waitForTimeout(2500); const seen = (p, q) => p.evaluate((x) => { const e = document.querySelector(x); return !!e && e.getClientRects().length > 0 && /agency\/melt\.html(#|$)/.test(e.href); }, q);
    const c = [await seen(g, '#a1-melt'), await seen(a, '#samples a[href="../agency/melt.html"]')]; check('18. the Agency page opens it, and All agency tools too', c[0] && c[1], c); await f.context().close(); await a.context().close(); await g.context().close();
  };
  const t = Date.now(); await Promise.all([melt()].map((x) => x.catch((e) => check('a part stopped: ' + e.message.split('\n')[0], false, e.stack))));
  console.log(`${ok}/${ok + bad} passed in ${Math.round((Date.now() - t) / 1000)} s`); await br.close(); srv.close(); process.exit(bad ? 1 : 0);
})();
