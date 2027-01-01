/* Your Obsidian, the row in the JARVIS page's Settings (renaissance/jarvis-notes.js): pick the folder once, his notes answer, a note is saved, off again; on an iPhone the key form.
 *   node tests/test_jarvis_notes.cjs   (a real browser, an invented vault, no outside network) */
const { chromium } = require('./_still.cjs'), http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..', 'tools', 'web_public'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp' };
let n = 0, bad = 0; const ok = (c, t, x) => { n++; if (!c) bad++; console.log(`[${c ? 'PASS' : 'FAIL'}] ${t}${c || x === undefined ? '' : '  -> ' + JSON.stringify(x).slice(0, 400)}`); };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); });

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

(async () => {
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const U = `http://127.0.0.1:${srv.address().port}/renaissance/more.html?nointro=1#settings`, b = await chromium.launch(), out = [];
  const open = async (phone) => { const c = await b.newContext({ viewport: phone ? { width: 402, height: 874 } : { width: 1440, height: 900 }, isMobile: phone, hasTouch: phone, reducedMotion: 'reduce' }); await c.route((u) => u.hostname !== '127.0.0.1', (r) => { out.push(r.request().url() + (r.request().postData() || '')); return r.abort(); }); if (phone) await c.addInitScript(() => { delete window.showDirectoryPicker; }); else await c.addInitScript(fakeVault);
    const p = await c.newPage(); p.errs = []; p.on('pageerror', (e) => p.errs.push(String(e))); await p.goto(U); await p.waitForFunction(() => window.JARVIS_SMART && !document.getElementById('noteBox').hidden, null, { timeout: 30000 }); await p.click('#noteBox summary'); return p; };
  let p = await open(false); ok(await p.isVisible('#noteB') && await p.isHidden('#noteF') && await p.textContent('#noteB') === 'Pick the folder', 'a computer: one button, no key form'); await p.click('#noteB');
  await p.waitForFunction(() => document.getElementById('noteS').textContent === 'Connected', null, { timeout: 15000 }).catch(() => {}); await p.waitForFunction(() => /^[1-9]/.test(document.getElementById('noteM').textContent), null, { timeout: 8000 }).catch(() => {}); /* connected first, the count follows */ const m = await p.textContent('#noteM'); ok(/^2 notes/.test(m), 'his two notes are read, the hidden folder is not', m); ok(await p.textContent('#noteB') === 'Disconnect', 'the button now lets go');
  const say = async (q) => { await p.fill('#q', q); await p.press('#q', 'Enter'); await p.waitForFunction((x) => document.getElementById('ans').dataset.busy === '0' && document.getElementById('ansq').textContent === x, q, { timeout: 20000 }); await p.waitForTimeout(400); return p.innerText('#ansa'); };
  const a = await say('what do my notes say about the zebra bakery'); ok(/Friday/.test(a), 'JARVIS answers from his notes', a); const s = await say('save this to my obsidian: call the zebra printer'); await p.waitForTimeout(600); ok(await p.evaluate(() => (window.__saved || []).some((x) => /zebra printer/i.test(x[1]))), 'a note is saved into his own vault', s);
  await p.evaluate(() => { document.getElementById('setBox').open = true; document.getElementById('noteBox').open = true; document.getElementById('noteB').click(); }); await p.waitForFunction(() => document.getElementById('noteS').textContent === 'Off', null, { timeout: 8000 }).catch(() => {}); ok(await p.textContent('#noteS') === 'Off', 'and disconnects'); ok(!p.errs.length, 'no page error', p.errs);
  p = await open(true); ok(await p.isHidden('#noteB') && await p.isVisible('#noteF'), 'an iPhone: the key form'); await p.click('#noteF button'); ok(/Paste the key first/.test(await p.textContent('#noteM')), 'no key: it says so'); ok(await p.evaluate(() => [...document.querySelectorAll('#noteBox input,#noteBox button:not([hidden]),#noteBox summary')].filter((e) => e.getClientRects().length).map((e) => [e.id || e.textContent, Math.round(e.getBoundingClientRect().height)]).filter((x) => x[1] < 44).join()) === '', 'every tap 44 px'); ok(!p.errs.length, 'no page error on a phone', p.errs);
  ok(!out.some((x) => /zebra/i.test(x)), 'nothing of a note left the device', out); await b.close(); srv.close(); console.log(`${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('[FAIL] ' + e.stack); process.exit(1); });
