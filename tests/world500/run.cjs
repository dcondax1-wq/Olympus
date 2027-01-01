/* 500 QUESTIONS THE WAY HE TALKS (EXAM, 2027-01-01): types every line into the real JARVIS page (#q, Enter) and writes down what he would see and hear, for a person to mark.
 *   node tests/world500/run.cjs QDIR OUTDIR [world everyday commands]     QDIR holds world.txt, everyday.txt, commands.txt ("## kind", then: line || what a right answer holds)
 *   --key      with a pretend free key: Gemini, Groq and OpenRouter answer a made-up sentence; shows what reaches the AI, what it was offered as tools, and if private words rode along
 *   --net DIR  where the public pages are kept (default OUTDIR/../net). Open sources are really asked, one at a time per host and as slowly as they want; every answer is kept,
 *              and while a source is slow HERE the page's own timers stand still, so the limit of this shared machine is never marked as his mistake
 *   --probe    a page not kept yet counts as no signal: a quick first round; the same command without it then asks only those again, slowly
 *   --pick W001,E002     --jobs 4     --minutes 9        Every answer is written at once: stopped, say it again
 * The questions are not in the repo while the teams build. OUTDIR may hold what the site shows about him: keep it out of the repo. */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), crypto = require('crypto'), cp = require('child_process');
const ROOT = process.env.SITE || path.join(__dirname, '../../tools/web_public'), A = process.argv.slice(2), val = (f) => (A.includes(f) ? A[A.indexOf(f) + 1] : ''), OPT = ['--net', '--pick', '--jobs', '--minutes'];
const free = A.filter((x, i) => !x.startsWith('--') && !OPT.includes(A[i - 1])), [Q, OUT, ...ONLY] = free, KEY = A.includes('--key'), PROBE = A.includes('--probe'), JOBS = +val('--jobs') || 4, MIN = +val('--minutes') || 0, PICK = val('--pick') ? new Set(val('--pick').split(',')) : null;
if (!Q || !OUT) { console.log('node run.cjs QDIR OUTDIR'); process.exit(1); }
const NET = val('--net') || path.join(OUT, '..', 'net'); fs.mkdirSync(OUT, { recursive: true }); fs.mkdirSync(NET, { recursive: true });
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
const AI = /api\.groq\.com|generativelanguage\.googleapis\.com|openrouter\.ai|api\.anthropic\.com/, SECRET = /4471|\bmarcus\b|gate code|landlord about/gi;
/* ---- the outside world, kept: one queue for each host, polite, patient */
const mem = new Map(), busy = new Map(), line = new Map(); let fetched = 0, limited = 0;
const file = (u) => path.join(NET, crypto.createHash('sha1').update(u).digest('hex') + '.json'), sleep = (ms) => new Promise((f) => setTimeout(f, ms));
const have = (u) => { if (mem.has(u)) return mem.get(u); const f = file(u); if (!fs.existsSync(f)) return null; const j = JSON.parse(fs.readFileSync(f, 'utf8')); j.body = Buffer.from(j.b64, 'base64'); mem.set(u, j); return j; };
const curl = (u) => new Promise((ok) => cp.execFile('curl', ['-sSL', '-m', '12', '-A', 'test-client', '-D', '-', '--', u], { encoding: 'buffer', maxBuffer: 2e7 }, (e, o) => { if (e) return ok(null); let at = 0, head = ''; while (o.slice(at, at + 5).toString() === 'HTTP/') { const end = o.indexOf('\r\n\r\n', at); head = o.slice(at, end).toString(); at = end + 4; } ok({ status: +head.split(' ')[1] || 200, retry: +(head.match(/^retry-after:\s*(\d+)/im) || [])[1] || 0, type: ((head.match(/^content-type:\s*(.+)$/im) || [])[1] || 'application/json').trim(), body: o.slice(at) }); }));
function get(u) {
  const k = have(u); if (k) return Promise.resolve(k); if (busy.has(u)) return busy.get(u);
  const h = new URL(u).host, wiki = /wiki(?:pedia|data|books|voyage|media)\.org$/.test(h), lane = wiki ? 'wiki' : h, before = line.get(lane) || Promise.resolve();
  const p = before.then(async () => { for (let i = 0; i < 40; i++) { const r = await curl(u); fetched++; if (r && (r.status === 429 || r.status === 503)) { limited++; if (r.retry > 120 || !wiki && i > 1) return r; await sleep(Math.max(1, r.retry) * 1000 + 300); continue; } if (r) { mem.set(u, r); fs.writeFileSync(file(u), JSON.stringify({ u, status: r.status, type: r.type, b64: r.body.toString('base64') })); if (wiki) await sleep(1500); } return r; } return null; }).finally(() => busy.delete(u));
  busy.set(u, p); line.set(lane, p.catch(() => 0)); return p;
}
/* ---- a pretend AI: says one plain sentence, in the shape of each provider */
let nth = 0; const tools = (b) => { try { const j = JSON.parse(b), L = (j.tools || []).flatMap((t) => (t.functionDeclarations || t.function_declarations || (t.function ? [t.function] : Object.keys(t).map((k) => ({ name: k }))))); return L.map((x) => x.name).filter(Boolean); } catch (e) { return []; } };
function pretend(u, body) {
  const say = `The pretend mind has answered this one, number ${++nth}.`, stream = /stream/i.test(u) || /"stream":\s*true/.test(body);
  const g = { candidates: [{ content: { role: 'model', parts: [{ text: say }] }, finishReason: 'STOP', index: 0 }] }, o = { choices: [{ index: 0, delta: { role: 'assistant', content: say }, finish_reason: null }] }, done = { choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] };
  if (/googleapis/.test(u)) return stream ? ['text/event-stream', `data: ${JSON.stringify(g)}\n\n`] : ['application/json', JSON.stringify(g)];
  return stream ? ['text/event-stream', `data: ${JSON.stringify(o)}\n\ndata: ${JSON.stringify(done)}\n\ndata: [DONE]\n\n`] : ['application/json', JSON.stringify({ choices: [{ index: 0, message: { role: 'assistant', content: say }, finish_reason: 'stop' }] })];
}
/* ---- the questions */
function load() {
  const out = [];
  for (const [f, L, size] of [['world', 'W', 20], ['everyday', 'E', 25], ['commands', 'C', 50]]) {
    if (ONLY.length && !ONLY.includes(f)) continue; let kind = '', n = 0, part = [], k = 0; const cut = () => { if (part.length) out.push({ id: `${f}-${String(++k).padStart(2, '0')}`, part }); part = []; };
    const all = [];
    for (const l of fs.readFileSync(path.join(Q, f + '.txt'), 'utf8').split('\n')) { if (!l.trim()) continue; if (l.startsWith('##')) { kind = l.slice(2).trim(); if (f === 'everyday') cut(); continue; } const [say, gold] = l.split(' || '); const id = L + String(++n).padStart(3, '0'); if (PICK && !PICK.has(id)) continue; const g = { id, kind: f === 'everyday' ? 'everyday' : kind, say: say.trim(), gold: gold || '' }; if (f === 'world') { all.push(g); continue; } part.push(g); if (part.length >= size) cut(); } for (let i = 0; i < 15 && all.length; i++) { part = all.filter((g) => (+g.id.slice(1) - 1) % 15 === i); cut(); } cut();
  }
  return out;
}
(async () => {
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const url = `http://127.0.0.1:${srv.address().port}/renaissance/more.html`, began = Date.now(), late = () => MIN && Date.now() - began > MIN * 60000;
  const one = async (b, ch) => {
    const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, deviceScaleFactor: 1, reducedMotion: 'reduce', timezoneId: 'America/New_York', serviceWorkers: 'block', permissions: ['clipboard-read', 'clipboard-write'] }), away = [], errs = []; let waiting = 0, waited = 0, p = null;
    await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, async (q) => {
      const u = q.request().url(), body = q.request().postData() || '', h = new URL(u).host; let d = u; try { d = decodeURIComponent(u); } catch (e) { /* as is */ }
      const row = { host: h, private: ((d + body).match(SECRET) || []).map((x) => x.toLowerCase()), slow: false }; away.push(row);
      if (AI.test(u)) { row.ai = true; row.tools = tools(body); row.bytes = body.length; if (!KEY) return q.abort(); const [type, text] = pretend(u, body); return q.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, contentType: type, body: text }); }
      if (/jsdelivr|huggingface|hf\.co/.test(h)) return q.abort();          // no model weights in a test, not even the small sentence model: he is judged as on a first visit
      if (q.request().method() !== 'GET' || /ntfy\.sh|api\.github|githubusercontent|^ws/.test(u)) return q.abort();
      if (q.request().resourceType() === 'document' && q.request().frame().parentFrame() === null) { row.door = u; return q.abort(); }
      const cold = !have(u) && !/gstatic|googleapis/.test(h), t0 = Date.now(); if (cold && PROBE) { row.cold = true; return q.abort().catch(() => 0); } if (cold) { row.slow = true; waiting++; await p.evaluate(() => { window.__wait++; }).catch(() => 0); } const r = await get(u); if (cold) { waiting--; waited += Date.now() - t0; await p.evaluate(() => { window.__wait = Math.max(0, window.__wait - 1); }).catch(() => 0); } row.limited = !r || r.status === 429; return (r ? q.fulfill({ status: r.status, headers: { 'access-control-allow-origin': '*' }, contentType: r.type, body: r.body }) : q.abort()).catch(() => 0);
    });
    if (KEY) await c.addInitScript(() => { try { localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'gemini', keys: { gemini: 'AIzaPRETEND00000000000000000000000000000', groq: 'gsk_PRETEND0000000000000000000000000000' } })); } catch (e) { /* no page yet */ } });
    await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); window.__open = []; window.__wait = 0; const T0 = window.setTimeout; window.setTimeout = function (f, ms, ...a) { if (!(ms >= 2500) || typeof f !== 'function') return T0.call(window, f, ms, ...a); let left = ms; const id = T0.call(window, function go() { }, 0); const tick = () => { if (dead.has(id)) return dead.delete(id); if (!window.__wait) left -= 250; if (left <= 0) return f(...a); T0.call(window, tick, 250); }; T0.call(window, tick, 250); return id; }; const dead = new Set(), C0 = window.clearTimeout; window.clearTimeout = (id) => { dead.add(id); if (dead.size > 5000) dead.clear(); return C0.call(window, id); }; const was = window.open; window.open = (u) => { window.__open.push(String(u)); return null; }; document.addEventListener('click', (e) => { const a = e.target && e.target.closest && e.target.closest('a[href]'); if (a) window.__open.push(a.href); }, true); });
    p = await c.newPage(); p.on('pageerror', (e) => { if (!/serviceWorker/.test(String(e))) errs.push(String(e).slice(0, 200)); }); p.on('popup', (w) => w.close().catch(() => 0));
    const open = async () => {
      await p.goto(url, { timeout: 90000 }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 200 }); await p.waitForTimeout(600);
      await p.evaluate(() => { const J = window.JARVIS_SMART, was = J.ask; window.__r = []; J.ask = async function (...a) { const r = await was.apply(this, a); if (r) window.__r.push({ text: String(r.text || ''), say: String(r.say || ''), intent: r.intent || '', team: r.team || '', from: String(r.from || ''), private: !!r.private }); return r; }; });
    };
    const look = () => p.evaluate(() => {
      const box = document.getElementById('ans'), t = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : ''), vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
      if (!box) return null; const few = box.dataset.few === '1' && box.dataset.open !== '1', l = box.querySelector('.few-l');
      return { busy: box.dataset.busy === '1', screen: few ? t(l) : t(document.getElementById('ansa')), full: t(document.getElementById('ansa')), buttons: [...document.querySelectorAll('#ans .jacts>*, #ans .jlinks>*, #ans .jnext button')].filter(vis).map(t).filter(Boolean).slice(0, 6), hrefs: [...document.querySelectorAll('#ans a[href]:not(#ansDeep)')].map((a) => (vis(a) ? '' : 'HIDDEN ') + a.href.replace(/^http:\/\/127[^/]*/, '')).slice(0, 5), visual: [...box.querySelectorAll('.jobj, .jpap, .jholo, canvas, iframe')].filter(vis).length, panel: [...document.querySelectorAll('.jvo, #vhint')].filter(vis).map(t).filter(Boolean).join(' || '), n: (window.__r || []).length, opened: (window.__open || []).splice(0) };
    });
    const ask = async (say) => {
      const before = await look(), at = away.length, q = p.locator('#q'); let moved = '', opened = []; await q.fill(say, { timeout: 8000, force: true }); await q.press('Enter', { timeout: 8000 });
      let last = '', same = 0, s = null, spent = 0; const w0 = waited, t0 = Date.now();
      while (spent < 16000 && Date.now() - t0 < 600000) {
        await p.waitForTimeout(200); if (waiting) { same = 0; continue; } spent += 200; if (!p.url().includes('/renaissance/more.html')) { moved = p.url().replace(/^.*?:\d+/, ''); break; }
        s = await look().catch(() => null); if (!s) continue; opened.push(...s.opened); const k = s.screen + '|' + s.full + '|' + s.panel + '|' + s.busy + '|' + s.n; same = k === last ? same + 1 : 0; last = k;
        const side = s.panel && s.panel !== before.panel, answered = s.n > before.n || s.full !== before.full || side; if (!s.busy && answered && same >= 3) break; if (!s.busy && !answered && same >= 40) break;
      }
      if (s && !moved && s.n > before.n && /_open$|^nav$/.test(await p.evaluate(() => (window.__r.slice(-1)[0] || {}).intent || '').catch(() => '_open'))) for (let i = 0; i < 25 && !moved; i++) { await p.waitForTimeout(200); if (!p.url().includes('/renaissance/more.html')) moved = p.url().replace(/^.*?:\d+/, ''); }          // he goes there a moment after he says so
      const ms = Math.max(0, Date.now() - t0 - Math.min(waited - w0, Date.now() - t0)), r = s && !moved && s.n > before.n ? (await p.evaluate((k) => window.__r.slice(k), before.n).catch(() => [])).pop() : null, W = away.slice(at), now = s && !moved && (s.full !== before.full || s.n > before.n);
      const side = s && !moved && s.panel && s.panel !== before.panel && !(now && s.full) ? s.panel.split(' || ').filter((x) => !before.panel.split(' || ').includes(x)).join(' ') || s.panel : '', row = { side: !!side, screen: side || (now ? s.screen : ''), full: side ? side.slice(0, 1400) : now ? s.full.slice(0, 1400) : '', spoken: r ? r.say.slice(0, 900) : '', intent: r ? r.intent : '', team: r ? r.team : '', from: r ? r.from : '', buttons: s ? s.buttons : [], hrefs: s ? s.hrefs : [], visual: s ? s.visual : 0, moved, opened: [...opened, ...W.filter((a) => a.door).map((a) => a.door)].slice(0, 4), ms, hosts: [...new Set(W.map((a) => a.host))], ai: W.filter((a) => a.ai).length, tools: [...new Set(W.flatMap((a) => a.tools || []))], private: [...new Set(W.flatMap((a) => a.private))], slow: W.some((a) => a.slow), cold: W.some((a) => a.cold), limited: W.some((a) => a.limited) };
      if (now && ch.id.startsWith('commands')) { row.more = await p.evaluate(() => { const m = document.querySelector('#ans .few-m'), v = (e) => !!(e && e.getClientRects().length); if (!v(m)) return null; m.click(); const L = [...document.querySelectorAll('#ans .jacts>*, #ans a[href]:not(#ansDeep), #ans .jobj button, #ans .jobj a')].filter(v).map((e) => e.textContent.trim().slice(0, 40)); m.click(); return L.slice(0, 8); }).catch(() => null); }
      if (moved) await open(); return row;
    };
    try {
      const at = path.join(OUT, ch.id + '.json'), rows = fs.existsSync(at) ? JSON.parse(fs.readFileSync(at, 'utf8')).rows.filter((r) => PROBE || !r.cold || !ch.part.some((g) => g.id === r.id)) : [], keep = () => { rows.sort((x, y) => (x.id < y.id ? -1 : 1)); fs.writeFileSync(at + '.tmp', JSON.stringify({ rows, errs }, null, 1)); fs.renameSync(at + '.tmp', at); };
      const left = ch.part.filter((g) => !rows.some((r) => r.id === g.id)); if (!left.length) return; await open();
      for (const g of left) {
        if (late()) break;
        if (g.say !== 'another one' && (g.kind === 'everyday' || ['world'].some(() => ch.id.startsWith('world')))) await p.evaluate(() => window.JARVIS_SMART.newTalk && window.JARVIS_SMART.newTalk()).catch(() => 0);
        let row, tries = 0; do { row = await ask(g.say).catch(async (e) => { if (/has been closed|crashed/i.test(String(e))) throw e; await open().catch(() => 0); return { screen: 'RUN ERROR ' + String(e).slice(0, 120), full: '', spoken: '', intent: '', buttons: [], hosts: [] }; }); if (!row.slow || row.full && !/busy|asks me to wait|not answer|try again/i.test(row.full)) break; for (let i = 0; i < 60 && busy.size; i++) await sleep(250); await p.evaluate(() => window.JARVIS_SMART.newTalk && window.JARVIS_SMART.newTalk()).catch(() => 0); } while (++tries < 2 && ch.id.startsWith('world') && !late());
        rows.push({ ...g, tries, ...row }); keep();
      }
      console.log(`  ${ch.id} ${rows.length}   ${Math.round((Date.now() - began) / 1000)} s, ${fetched} fetched, ${limited} told to wait`);
    } catch (e) { console.log(`  ${ch.id}: did not finish (${String(e).slice(0, 200)})`); }
    await c.close().catch(() => 0);
  };
  const todo = load();
  const run = async () => { const b = await chromium.launch({ args: ['--disable-3d-apis'] }); while (todo.length && !late()) await one(b, todo.shift()); await b.close(); };
  await Promise.all(Array.from({ length: JOBS }, run)); srv.close(); if (todo.length) console.log(`NOT FINISHED: ${todo.length} parts left, say it again`);
})();
