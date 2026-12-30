/* The supercomputer (renaissance/super.html, owner 2026-12-25), in a real browser at computer and phone size: the start opens full screen, a question is printed whole,
 * the notes light up, five accounts, nothing wider than the screen, 44 px buttons, no page error, no order words, the JARVIS tab goes there on a computer and stays on ?room=1.
 *   node tests/test_jarvis_super.cjs [shots folder] */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..', 'tools', 'web_public'), shots = process.argv[2] || '';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.svg': 'image/svg+xml', '.webmanifest': 'application/json' };
let n = 0, bad = 0;
const ok = (c, t) => { n++; if (!c) { bad++; console.log('[FAIL]', t); } };
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(root, p);
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
});

/* a small vault as the browser hands it over (File System Access API), kept in the page */
function fakeVault() {
  const file = (name, text) => {
    let t = text;
    return { kind: 'file', name, getFile: async () => new File([t], name, { lastModified: 1 }),
      createWritable: async (o) => {
        let buf = o && o.keepExistingData ? t : '', at = 0;
        return { seek: async (x) => { at = x; },
          write: async (d) => { const s = typeof d === 'string' ? d : d && d.data != null ? d.data : String(d); if (d && d.position != null) at = d.position; buf = buf.slice(0, at) + s + buf.slice(at + s.length); at += s.length; },
          close: async () => { t = buf; window.__saved = (window.__saved || []).concat([[name, t]]); } };
      } };
  };
  const dir = (name, kids) => ({ kind: 'directory', name,
    async *values() { for (const k of Object.values(kids)) yield k; },
    async *entries() { for (const [k, v] of Object.entries(kids)) yield [k, v]; },
    async *keys() { yield* Object.keys(kids); },
    [Symbol.asyncIterator]() { return this.entries(); },
    getDirectoryHandle: async (x, o) => { if (!kids[x]) { if (!o || !o.create) throw new DOMException('no', 'NotFoundError'); kids[x] = dir(x, {}); } return kids[x]; },
    getFileHandle: async (x, o) => { if (!kids[x]) { if (!o || !o.create) throw new DOMException('no', 'NotFoundError'); kids[x] = file(x, ''); } return kids[x]; },
    queryPermission: async () => 'granted', requestPermission: async () => 'granted' });
  window.showDirectoryPicker = async () => dir('MyVault', {
    'Bakery plan.md': file('Bakery plan.md', '# Bakery plan\nThe zebra bakery wants a website by Friday. See [[Prices]].'),
    Notes: dir('Notes', { 'Prices.md': file('Prices.md', '# Prices\nCharge five hundred for the zebra site.') }),
    '.obsidian': dir('.obsidian', { 'app.md': file('app.md', 'secret') }) });
}

async function run(b, W, H, phone) {
  const c = await b.newContext({ viewport: { width: W, height: H }, hasTouch: phone, isMobile: phone }), p = await c.newPage(), er = [], out = [];
  if (!phone) await c.addInitScript(fakeVault);
  p.on('pageerror', (e) => er.push(e.message)); p.on('request', (r) => { if (r.method() === 'POST') out.push(r.url() + ' ' + (r.postData() || '')); });
  const at = `http://localhost:${srv.address().port}/renaissance/`, tag = phone ? 'phone' : 'computer';
  if (!phone) {
    await p.goto(at + 'more.html'); await p.waitForTimeout(600); ok(/more\.html/.test(p.url()) && await p.evaluate(() => document.documentElement.dataset.look === 'reactor'), 'the JARVIS tab opens the reactor (owner 12-29)');
    await p.goto(at + 'more.html?look=room'); await p.waitForURL(/super\.html/, { timeout: 8000 }).catch(() => {});
    ok(/super\.html/.test(p.url()), 'with the room picked, the JARVIS tab on a computer opens the supercomputer: ' + p.url());
    await p.goto(at + 'more.html?room=1'); await p.waitForTimeout(600); ok(/more\.html/.test(p.url()), 'the room stays on ?room=1');
  }
  await p.goto(at + 'super.html'); await p.waitForTimeout(1500);
  if (!phone) {
    ok(await p.isVisible('#gateT'), 'a start on a computer'); await p.mouse.click(W / 2, H / 2); await p.waitForTimeout(700);
    ok(await p.evaluate(() => !!document.fullscreenElement), 'the first click opens full screen');
  }
  await p.waitForFunction(() => window.__superReady && !document.body.classList.contains('off') && SUPER.status().notes > 500, null, { timeout: 30000 }).catch(() => {});
  const s = await p.evaluate(() => SUPER.status());
  ok(s.ready && s.notes > 500, tag + ': awake with its notes ' + JSON.stringify(s));
  ok(await p.evaluate(() => HALL.ok && !HALL.error), tag + ': the hall draws ' + (await p.evaluate(() => HALL.error || '')));
  const ask = async (q) => {
    await p.fill('#q', q); await p.keyboard.press('Enter');
    await p.waitForFunction((x) => document.getElementById('q0').textContent === '> ' + x && document.querySelector('#a0.done .lead, #a0.done .ln') && !document.getElementById('save').hidden, q, { timeout: 45000 }).catch(() => ok(false, tag + ': no answer to ' + q));
    return { shown: await p.textContent('#a0'), said: await p.textContent('#live') };
  };
  let a = await ask('How close is ATLAS to payout?');
  ok(/\$\d/.test(a.shown), tag + ': a number comes out: ' + a.shown.slice(0, 80));
  ok(a.shown.replace(/\s+/g, '') === a.said.replace(/\s+/g, ''), tag + ': printed whole, the same words a screen reader gets');
  ok((await p.evaluate(() => SUPER.status().lit)) > 0, tag + ': the notes that go with it light up');
  ok(!/live phrase|START_BOT|arm the/i.test(a.shown), tag + ': no arming words');
  if (shots) await p.screenshot({ path: path.join(shots, `super-${tag}.png`) });
  if (phone) {
    await p.tap('#bSys'); await p.waitForTimeout(200); ok(await p.isVisible('#acc li'), 'phone: accounts sheet');
    await p.tap('#bObs'); await p.waitForTimeout(400); ok(await p.isVisible('#graph') && !(await p.isVisible('#acc li')), 'phone: notes sheet, one at a time');
    if (shots) await p.screenshot({ path: path.join(shots, 'super-phone-notes.png') });
    await p.tap('#bObs');
  }
  ok((await p.$$('#acc li')).length >= 5, tag + ': five accounts');
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), tag + ': nothing wider than the screen');
  const small = await p.$$eval('button,a', (L) => L.filter((e) => e.offsetParent && !e.closest('.acc')).map((e) => [e.id || e.textContent.slice(0, 20), Math.round(e.getBoundingClientRect().height)]).filter((x) => x[1] < 44));
  ok(!small.length, tag + ': 44 px buttons ' + JSON.stringify(small));
  if (!phone) {
    ok(await p.isVisible('#link'), 'computer: Connect my Obsidian is there');
    if (await p.isVisible('#link')) await p.click('#link');
    await p.waitForFunction(() => { const v = SUPER.status().vault; return v && v.on; }, null, { timeout: 15000 }).catch(() => {});
    const v = (await p.evaluate(() => SUPER.status().vault)) || {};
    ok(v.on && v.notes === 2, 'his vault is read, its hidden folders are not: ' + JSON.stringify(v));
    a = await ask('what do my notes say about the zebra bakery'); ok(/zebra/i.test(a.shown), 'an answer out of his own note: ' + a.shown.slice(0, 120));
    await p.click('#save'); await p.waitForFunction(() => window.__saved && window.__saved.length, null, { timeout: 5000 }).catch(() => {});
    ok(await p.evaluate(() => (window.__saved || []).some((x) => /zebra/i.test(x[1]))), 'saved into his vault');
    if (shots) await p.screenshot({ path: path.join(shots, 'super-obsidian.png') });
  }
  ok(!out.some((x) => /zebra/i.test(x)), tag + ': nothing of his notes was sent anywhere');
  ok(!er.length, tag + ': no page error ' + er.join(' | ')); await c.close();
}
srv.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  try { await run(b, 1600, 900, false); await run(b, 402, 874, true); } catch (e) { ok(false, String(e && e.stack)); }
  await b.close(); srv.close(); console.log(`${n - bad}/${n} checks passed`); process.exit(bad ? 1 : 0);
});
