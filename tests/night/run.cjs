/* BE THE OWNER (TALKERS, 2027-01-01): types every line into the real JARVIS page (#q, Enter) and writes down what he would see and hear, for a person to judge.
 *   node tests/night/run.cjs OUTDIR            lines.txt (one thing each, new talk every time) and talks.txt (whole talks), no key, nothing leaves the machine
 *   --key   with a pretend free key: a line that reaches the model answers "[MODEL]", so it shows what is handed to the AI and whether private words ride along
 *   --net   public look-ups (GET only, never the AI hosts or ntfy) really go out, through curl; --pick L001,L002 runs only those single lines
 *   --only lines|talks      A chunk already written is kept; delete OUTDIR to start over.      OUTDIR may hold what the site shows about him: keep it out of the repo.
 * The clock starts at Thu 2026-12-31 9:00 PM ET in every context, so two runs can be laid side by side. */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '../../tools/web_public'), A = process.argv.slice(2), OUT = A[0], KEY = A.includes('--key'), ONLY = A.includes('--only') ? A[A.indexOf('--only') + 1] : '', NET = A.includes('--net'), PICK = A.includes('--pick') ? new Set(A[A.indexOf('--pick') + 1].split(',')) : null;
if (!OUT) { console.log('give an out folder'); process.exit(1); }
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
const SEED = ['add task call the dentist tomorrow at 9', 'add task send Pinwheel Bakery the preview friday at 4', 'remember that Deke owes me 75', 'add a bill car insurance 142 on the 18th', 'remember Ray runs Bluewave Car Wash'];
const curl = (u) => new Promise((ok) => require('child_process').execFile('curl', ['-sSL', '-m', '8', '-A', 'test-client', '-D', '-', '--', u], { encoding: 'buffer', maxBuffer: 5e6 }, (e, o) => { if (e) return ok(null); let at = 0, head = ''; while (o.slice(at, at + 5).toString() === 'HTTP/') { const end = o.indexOf('\r\n\r\n', at); head = o.slice(at, end).toString(); at = end + 4; } ok({ status: +head.split(' ')[1] || 200, type: (head.match(/^content-type:\s*(.+)$/im) || [])[1] || 'application/json', body: o.slice(at) }); }));
const SECRET = /Deke|Bluewave|Pinwheel|Rosa|Vantrell|4471|2290|555 ?01\d\d/i, AI = /api\.groq\.com|generativelanguage\.googleapis\.com|openrouter\.ai|api\.anthropic\.com/;
const read = (f) => fs.readFileSync(path.join(__dirname, f), 'utf8').split('\n').filter((x) => x.trim());
function chunks() {
  const out = [];
  if (ONLY !== 'talks') { let area = '', part = [], k = 0; const cut = () => { if (part.length) out.push({ id: `lines-${String(++k).padStart(2, '0')}`, fresh: true, groups: part.map((x) => ({ name: x.area, lines: [x.say], n: x.n })) }); part = []; };
    let n = 0; for (const l of read('lines.txt')) { if (l.startsWith('## ')) { area = l.slice(3); continue; } ++n; if (PICK && !PICK.has('L' + String(n).padStart(3, '0'))) continue; part.push({ area, say: l, n }); if (part.length >= 25) cut(); } cut(); }
  if (ONLY !== 'lines' && !PICK) { const talks = []; for (const l of read('talks.txt')) { if (l.startsWith('== ')) talks.push({ name: l.slice(3), lines: [], n: talks.length + 1 }); else talks[talks.length - 1].lines.push(l); } for (const t of talks) out.push({ id: `talk-${String(t.n).padStart(2, '0')}`, fresh: false, groups: [t] }); }
  return out;
}
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0);
  const url = `http://127.0.0.1:${srv.address().port}/renaissance/more.html`;
  const todo = chunks().filter((c) => !fs.existsSync(path.join(OUT, c.id + '.json')));
  const one = async (b, ch) => {
    const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' });
    await c.clock.install({ time: new Date('2026-12-31T21:00:00-05:00') });
    const away = [], errs = [];
    await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => { const u = q.request().url(), body = q.request().postData() || ''; let d = u; try { d = decodeURIComponent(u); } catch (e) { /* as is */ } away.push({ host: new URL(u).host, private: SECRET.test(d + body) }); if (NET && !AI.test(u) && !/ntfy\.sh|api\.github|githubusercontent/.test(u) && q.request().method() === 'GET') return curl(u).then((r) => (r ? q.fulfill({ status: r.status, headers: { 'access-control-allow-origin': '*' }, contentType: r.type.trim(), body: r.body }) : q.abort())); if (!AI.test(u) || !KEY) return q.abort(); return q.fulfill({ status: 200, headers: { 'access-control-allow-origin': '*' }, contentType: 'text/event-stream', body: 'data: ' + JSON.stringify({ choices: [{ index: 0, delta: { role: 'assistant', content: '[MODEL]' }, finish_reason: null }] }) + '\n\ndata: ' + JSON.stringify({ choices: [{ index: 0, delta: {}, finish_reason: 'stop' }] }) + '\n\ndata: [DONE]\n\n' }); });
    if (KEY) await c.addInitScript(() => { try { localStorage.setItem('jarvis.smart', JSON.stringify({ on: true, provider: 'groq', keys: { groq: 'gsk_PRETEND0000000000000000000000000000' } })); } catch (e) { /* no page yet */ } });
    await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); });
    const p = await c.newPage(); p.on('pageerror', (e) => { if (!/serviceWorker/.test(String(e))) errs.push(String(e).slice(0, 200)); }); p.on('popup', (w) => w.close().catch(() => 0));
    const open = async () => {
      await p.goto(url, { timeout: 90000 }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 200 }); await p.waitForTimeout(600);
      await p.evaluate(() => { const J = window.JARVIS_SMART, was = J.ask; window.__r = []; J.ask = async function (...a) { const r = await was.apply(this, a); if (r) window.__r.push({ text: String(r.text || ''), say: String(r.say || ''), intent: r.intent || '', private: !!r.private }); return r; }; });
    };
    const look = () => p.evaluate(() => {
      const box = document.getElementById('ans'), t = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : ''), vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden');
      if (!box) return null; const few = box.dataset.few === '1' && box.dataset.open !== '1', l = box.querySelector('.few-l');
      return { busy: box.dataset.busy === '1', empty: box.dataset.empty === '1', screen: few ? t(l) : t(document.getElementById('ansa')), full: t(document.getElementById('ansa')), buttons: [...document.querySelectorAll('#ans .jacts>*, #ans .jlinks>*, #ans .jnext button')].filter(vis).map(t).filter(Boolean).slice(0, 6), visual: [...box.querySelectorAll('.jobj, .jpap, .jholo, canvas, iframe')].filter(vis).length, more: vis(box.querySelector('.few-m')), n: (window.__r || []).length };
    });
    const ask = async (say) => {
      const before = await look(), at = away.length, q = p.locator('#q'); let moved = '';
      await q.fill(say, { timeout: 8000, force: true }); await q.press('Enter', { timeout: 8000 });
      let last = '', same = 0, s = null; const t0 = Date.now();
      while (Date.now() - t0 < 14000) {
        await p.waitForTimeout(250);
        if (!p.url().includes('/renaissance/more.html')) { moved = p.url().replace(/^.*?:\d+/, ''); break; }
        s = await look().catch(() => null); if (!s) continue;
        const k = s.screen + '|' + s.full + '|' + s.busy + '|' + s.n; same = k === last ? same + 1 : 0; last = k;
        const answered = s.n > before.n || s.full !== before.full;
        if (!s.busy && answered && same >= 3) break; if (!s.busy && !answered && same >= 10) break;
      }
      const r = s && s.n > before.n ? (await p.evaluate((k) => window.__r.slice(k), before.n).catch(() => [])).pop() : null;
      const row = { say, screen: moved ? '' : s && (s.full !== before.full || s.n > before.n) ? s.screen : '', full: moved ? '' : s && (s.full !== before.full || s.n > before.n) ? s.full.slice(0, 900) : '', spoken: r ? r.say.slice(0, 900) : '', intent: r ? r.intent : '', buttons: s ? s.buttons : [], visual: s ? s.visual : 0, moved, ms: Date.now() - t0, away: away.slice(at).map((a) => a.host), private: away.slice(at).some((a) => a.private) };
      if (moved) await open();
      return row;
    };
    try {
      await open(); for (const s of SEED) await ask(s);
      const rows = [];
      for (const g of ch.groups) {
        for (let i = 0; i < g.lines.length; i++) {
          if (i === 0) await p.evaluate(() => window.JARVIS_SMART.newTalk && window.JARVIS_SMART.newTalk()).catch(() => 0);
          const row = await ask(g.lines[i]).catch(async (e) => { await open().catch(() => 0); return { say: g.lines[i], screen: 'RUN ERROR ' + String(e).slice(0, 120), full: '', spoken: '', intent: '', buttons: [], away: [] }; });
          rows.push({ id: ch.fresh ? `L${String(g.n + i).padStart(3, '0')}` : `T${String(g.n).padStart(2, '0')}.${i + 1}`, group: g.name, ...row });
        }
      }
      fs.writeFileSync(path.join(OUT, ch.id + '.json'), JSON.stringify({ rows, errs })); console.log(`  ${ch.id} ${rows.length}`);
    } catch (e) { console.log(`  ${ch.id}: did not finish (${String(e).slice(0, 200)})`); }
    await c.close().catch(() => 0);
  };
  const run = async () => { const b = await chromium.launch(); while (todo.length) await one(b, todo.shift()); await b.close(); };
  await Promise.all([run(), run(), run(), run()]); srv.close();
})();
