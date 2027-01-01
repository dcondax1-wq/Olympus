/* HOW DULL IS HE (team WIT, 2027-01-01): 216 everyday lines, each asked on five made-up days, in the real JARVIS page with its memory kept from day to day. No key, nothing leaves the machine.
 *   node tests/wit/meter.cjs OUT.json [--days 5] [--pick word] [--key] [--lines fresh.txt: lines nobody tuned the words for]     then   node tests/wit/meter.cjs --read OUT.json [--show]
 * What counts as dull: the same sentence for the same line on another day, one sentence used for many different lines, a list of buttons instead of an answer, "that takes ...", his own words handed back, "sir" in every line.
 * Answers that must be the same (who made you, a rule, a number) are still counted: he should word them anew. */
const fs = require('fs'), path = require('path'), http = require('http'), A = process.argv.slice(2), opt = (k, d) => (A.includes(k) ? A[A.indexOf(k) + 1] : d);
const all = []; let area = ''; for (const l of fs.readFileSync(path.join(__dirname, opt('--lines', 'lines.txt')), 'utf8').split('\n')) { if (l.startsWith('## ')) area = l.slice(3); else if (l.trim()) all.push({ say: l.trim(), area }); }
const FOLLOWS = new Set(['another one', 'roast me harder', 'i give up', 'rock', 'im free what now']);
const DAYS = ['2027-01-04T08:10:00-05:00', '2027-01-05T13:20:00-05:00', '2027-01-06T18:40:00-05:00', '2027-01-08T22:15:00-05:00', '2027-01-09T11:30:00-05:00'];
const DEAD = /smart brain|free AI key|Closest (?:I have|matches)|I would only be guessing|not in your files|did not catch|no answer|I cannot (?:answer|do that)|nothing saved|I found no|does not answer|not know what you mean|Say "?(?:help|what can you do)/i, MENU = /(?:you can (?:ask|say)|try (?:asking|saying)|say ".+" or ".+"|ask me (?:about|for) .+, .+ or )|(?:• .+\n?){4,}/i;
const sents = (t) => String(t || '').replace(/\s+/g, ' ').split(/(?<=[.?!])\s+/).map((x) => x.toLowerCase().replace(/[^a-z0-9 ]+/g, '').trim()).filter((x) => x.split(' ').length > 2);
function read(rows) {
  const by = new Map(); for (const r of rows) { if (!by.has(r.say)) by.set(r.say, []); by.get(r.say).push(r); }
  let same = 0, pairs = 0, sir = 0, dead = 0, menu = 0, echo = 0, slow = 0; const use = new Map(), worst = [];
  for (const [say, L] of by) {
    const seen = new Set(); let rep = 0; for (const r of L) { const k = String(r.text || '').toLowerCase().replace(/\s+/g, ' ').trim(); if (seen.size) { pairs++; const S = sents(r.text), old = S.some((x) => seen.has(x)) || seen.has(k); if (old) { same++; rep++; } } seen.add(k); for (const s of sents(r.text)) seen.add(s); }
    worst.push([rep, say, L[0].text]);
    for (const r of L) { const t = String(r.text || ''); if (/\bsir\b/i.test(t)) sir++; if (!t || DEAD.test(t)) { dead++; r.dead = 1; } if (MENU.test(t)) { menu++; r.menu = 1; } const w = say.split(' ').filter((x) => x.length > 3); if (w.length > 2 && w.every((x) => t.toLowerCase().includes(x))) echo++; if (r.ms > 1500) slow++; for (const s of new Set(sents(t))) { if (!use.has(s)) use.set(s, new Set()); use.get(s).add(say); } }
  }
  const wide = [...use].filter(([, v]) => v.size > 3).sort((a, b) => b[1].size - a[1].size), n = rows.length, pc = (x, y = n) => `${x} of ${y} (${Math.round(100 * x / Math.max(1, y))}%)`;
  return { n, same: pc(same, pairs), dead: pc(dead), menu: pc(menu), sir: pc(sir), echo: pc(echo), slow: pc(slow), wide, worst: worst.sort((a, b) => b[0] - a[0]) };
}
module.exports = { read, sents, all };
if (require.main === module) {
  if (A.includes('--read')) { const rows = JSON.parse(fs.readFileSync(opt('--read'), 'utf8')), m = read(rows); console.log({ ...m, wide: undefined, worst: undefined }); console.log('one sentence, many lines:'); for (const [s, v] of m.wide.slice(0, 15)) console.log(`  ${v.size}x ${s.slice(0, 140)}`); if (A.includes('--show')) { const d = +opt('--show', 0) || 0; for (const say of [...new Set(rows.map((r) => r.say))]) { const L = rows.filter((r) => r.say === say); console.log(`\n> ${say}`); for (const r of (d ? L.slice(0, d) : L)) console.log(`   ${String(r.text).replace(/\n/g, ' / ').slice(0, 330)}   [${r.intent}${r.dead ? ' DEAD' : ''}]`); } } process.exit(0); }
  const { chromium, devices } = require('playwright'), OUT = A[0], KEY = A.includes('--key'), nd = +opt('--days', 5), pick = opt('--pick', ''), todo = [], rows = [], ROOT = path.join(__dirname, '../../tools/web_public');
  const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png' };
  const L = all.filter((x) => !pick || x.say.includes(pick) || x.area === pick); for (let i = 0; i < L.length; i += 36) todo.push(L.slice(i, i + 36));
  (async () => {
    const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }).listen(0), url = `http://127.0.0.1:${srv.address().port}/renaissance/more.html`;
    const one = async (b, part) => {
      const c = await b.newContext({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, deviceScaleFactor: 1, timezoneId: 'America/New_York', serviceWorkers: 'block' }); await c.clock.install({ time: new Date(DAYS[0]) }); await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => q.abort());
      await c.addInitScript(() => { window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 250); window.cancelAnimationFrame = (i) => clearTimeout(i); });
      const p = await c.newPage();
      for (let d = 0; d < nd; d++) {
        await c.clock.setSystemTime(new Date(DAYS[d % 5]));
        const open = async () => { await p.goto(url, { timeout: 90000 }); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 90000, polling: 200 }); await p.waitForTimeout(500); }; await open();
        for (const x of part) { const r = await Promise.race([p.evaluate(async ({ q, follow }) => { const J = window.JARVIS_SMART, t0 = performance.now(); if (!follow && J.newTalk) J.newTalk(); const r = await J.ask(q).catch((e) => ({ text: 'CRASH ' + e })); return { text: String((r && r.text) || ''), say: String((r && r.say) || ''), intent: (r && r.intent) || '', src: (r && r.src) || '', ms: Math.round(performance.now() - t0) }; }, { q: x.say, follow: FOLLOWS.has(x.say) }), new Promise((ok) => setTimeout(ok, 25000, { text: '', intent: 'TIMEOUT', ms: 25000 }))]).catch(async (e) => { await open().catch(() => 0); return { text: 'CRASH ' + String(e).slice(0, 100), intent: 'moved', ms: 0 }; }); rows.push({ day: d, area: x.area, ...r, say: x.say, spoken: r.say }); }
      }
      await c.close();
    };
    const run = async () => { const b = await chromium.launch({ args: ['--disable-gpu', '--disable-3d-apis'] }); while (todo.length) await one(b, todo.shift()); await b.close(); };
    await Promise.all([run(), run(), run(), run()]); srv.close(); const at = new Map(all.map((x, i) => [x.say, i])); rows.sort((a, b) => at.get(a.say) - at.get(b.say) || a.day - b.day); fs.writeFileSync(OUT, JSON.stringify(rows)); const m = read(rows); console.log({ ...m, wide: m.wide.length, worst: undefined });
  })();
}
