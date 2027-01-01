// The mistakes that hurt most in the 12-31 talks: a memory nobody told, a secret that stays after "forget that", a debt denied, a task that does not move.      node tests/test_n0101_hurts.cjs
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), WEB = path.join(__dirname, '..', 'tools', 'web_public');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css' };
// [what he says, must be in the answer, must not be in it]
const TALKS = [
  [['sam owes me 40', /Sam owes you/], ['she said its too expensive', /too much|spend|price|\$/i, /Sam said/], ['they said yes', /who said yes/i, /Sam said/], ['he wants to pay half', /half/i]],
  [['sam owes me 40', /Sam/], ['who is the president', /./, /chat\)/], ['how old is he', /./, /Sam/], ['how tall is he', /./, /Sam/]],
  [['my gym code is 4471', /4471/], ['forget that', /Forgotten/], ['whats my gym code', /./, /4471/], ['undo', /4471/]],
  [['my gym code is 4471', /4471/], ['whats my gym code', /4471/], ['forget that', /Forgotten/], ['whats my gym code', /./, /4471/]],
  [['i owe mike 30', /Mike/], ['who do i owe', /Mike/, /nobody/i], ['who owes me money', /./, /Mike/]],
  [['add task call the dentist tomorrow at 9', /dentist/i], ['push the dentist to next week', /dentist/i, /starter|\$1,500|is the dentist/i], ['push call the dentist to next week', /./, /starter|\$1,500/i]],
  [['they said yes', /who said yes/i], ['marcus owns a tile shop', /Marcus/, /starter, 3D/i]],
  [['hi jarvis, how was your day', /./], ['what should i focus on tonight', /./, /Rested/]],
];
(async () => {
  const s = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); }); await new Promise((k) => s.listen(0, '127.0.0.1', k));
  const b = await chromium.launch({ args: ['--disable-gpu', '--disable-3d-apis'] }); let ok = 0, n = 0; const URL = `http://127.0.0.1:${s.address().port}/renaissance/more.html?nointro=1`;
  const talk = async (L) => { const c = await b.newContext({ viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' }), p = await c.newPage(); await c.route((u) => u.hostname !== '127.0.0.1', (q) => q.abort());
    await p.goto(URL); await p.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus && window.JKNOWS, null, { timeout: 60000, polling: 200 });
    for (const [q, yes, no] of L) { const a = await p.evaluate(async (x) => { const r = await window.JARVIS_SMART.ask(x); return String((r && r.text) || ''); }, q), good = a && yes.test(a) && !(no && no.test(a)); n++; if (good) ok++; else console.log(`FAIL "${q}" -> ${a.slice(0, 160)}`); } await c.close(); };
  const Q = [...TALKS]; await Promise.all([0, 1].map(async () => { while (Q.length) await talk(Q.shift()); })); await b.close(); s.close(); console.log(`${ok}/${n}`); process.exit(ok === n ? 0 : 1);
})();
