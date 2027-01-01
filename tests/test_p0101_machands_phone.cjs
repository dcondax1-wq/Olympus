/* From the phone to the Mac and back, for real: the JARVIS page on a phone with its own engine, sealed letters over a pretend GitHub, a real core with a PRETEND Mac. Nobody is rung.
   Needs a fresh phone engine first: python3 tools/pocket_build.py      node tests/test_p0101_machands_phone.cjs */
const { chromium, devices } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const ROOT = path.join(__dirname, '../tools/web_public'), SHOTS = process.argv[2] || '', T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.zip': 'application/zip' };
let bad = 0, n = 0; const is = (name, ok, more) => { n++; if (!ok) bad++; console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ' | ' + JSON.stringify(more).slice(0, 500)}`); };
const MAC = `
import os, runpy, sys, tempfile
os.environ.setdefault("OLYMPUS_HOME", tempfile.mkdtemp()); sys.path.insert(0, os.getcwd())
os.environ["HOME"] = h = tempfile.mkdtemp(); os.makedirs(h + "/Desktop")
from core import tools_machands as H
from core.mac import hands
from tests.test_p0101_machands_jobs import Mac, STEPS
from core import brain, tools
def none(*a, **k): raise tools.Refused("No AI in this test.")
brain.ask = none                                                          # a real core would start the claude program of this computer
hands.H = Mac(); H.steps = lambda: STEPS
try:                                                                      # the other way to ring (CALLS, core/tools_dial.py), when that team is in the same tree: the same pretend Discord
    import types
    from core import tools_dial as D
    tools.load(); tools.TOOLS["discord_hands"]["ready"] = lambda: True; D.M = types.SimpleNamespace(MAC=True, WIN=False); D.run = lambda where, d, ask: hands.H.discord(d["script"], ask)
except ImportError: pass
runpy.run_path("tests/remote_site.py", run_name="__main__")`;
(async () => {
  const mac = spawn('python3', ['-W', 'ignore', '-c', MAC], { cwd: path.join(__dirname, '..'), stdio: ['pipe', 'pipe', 'inherit'] }), port = JSON.parse(await new Promise((ok) => mac.stdout.once('data', (d) => ok(String(d)))));
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; const f = path.join(ROOT, u); if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); }); await new Promise((ok) => srv.listen(0, '127.0.0.1', ok));
  const b = await chromium.launch(), errs = [], open = async (o, url) => { const c = await b.newContext(o), p = await c.newPage(); p.on('pageerror', (e) => errs.push(String(e).slice(0, 200))); await p.route(/fonts\.g/, (r) => r.abort()); await p.route('https://api.github.com/**', async (r) => { const q = r.request(), u = new URL(q.url()); if (q.method() === 'OPTIONS') return r.fulfill({ status: 204, headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': '*' } }); const x = await fetch(`http://127.0.0.1:${port.hub}${u.pathname}${u.search}`, { method: q.method(), headers: { ...q.headers() }, body: q.postData() || undefined }); return r.fulfill({ status: x.status, headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Expose-Headers': 'ETag', ...(x.headers.get('etag') ? { ETag: x.headers.get('etag') } : {}) }, body: x.status === 304 ? '' : Buffer.from(await x.arrayBuffer()) }); }); await p.goto(url); return p; }, shot = (p, name) => (SHOTS ? p.screenshot({ path: path.join(SHOTS, name), fullPage: true }) : 0);
  const M = await open({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' }, `http://127.0.0.1:${port.core}/renaissance/os/page.html?p=remote`); await M.getByRole('button', { name: 'Show a code' }).click(); await M.waitForSelector('.code'); const code = await M.textContent('.code'); is('the Mac shows a code', /^[A-Z0-9]{4}(-[A-Z0-9]{4}){2}$/.test(code), code);
  const base = `http://127.0.0.1:${srv.address().port}`, P = await open({ ...devices['iPhone 15 Pro'], viewport: { width: 402, height: 874 }, colorScheme: 'dark' }, base + '/renaissance/os/page.html?p=remote'); await P.waitForSelector('.rc h2'); is('without his notes it says what comes first', /First, your notes/.test(await P.textContent('.rc')), await P.textContent('.rc')); await P.evaluate(() => localStorage.setItem('jarvis.vault', JSON.stringify({ repo: 'me/notes', token: 'key' }))); await P.reload(); await P.waitForSelector('input.k'); await shot(P, 'remote-code.png');
  await P.fill('input.k', code.toLowerCase().replace(/-/g, ' ')); await P.getByRole('button', { name: 'Pair' }).click(); await P.waitForFunction(() => /Your Mac/.test(document.querySelector('.rc h2').textContent), null, { timeout: 30000 }).catch(() => {}); is('typed once, and they know each other', /Your Mac/.test(await P.textContent('.rc h2')), await P.textContent('main')); await M.waitForFunction(() => /iPhone/.test(document.querySelector('.rc').textContent), null, { timeout: 15000 }).catch(() => {}); is('the Mac lists the phone', /iPhone/.test(await M.textContent('.rc')), await M.textContent('.rc'));
  await P.goto(base + '/renaissance/more.html?nointro=1'); await P.waitForFunction(() => window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 45000 }); is('the phone has its own engine', await P.evaluate(() => !!OS.phone), 0);
  const ask = (s) => P.evaluate(async (q) => { const r = await Promise.race([window.JARVIS_SMART.ask(q), new Promise((ok) => setTimeout(ok, 25000, { text: 'NO ANSWER' }))]); return { text: String((r && (r.text || r.say)) || ''), from: r && r.from, team: r && r.team, private: r && r.private }; }, s);
  const turn = async (s, want) => { const t0 = Date.now(), r = await ask(s), good = want.test(r.text); is(`${s} -> ${r.text.slice(0, 110)} (${((Date.now() - t0) / 1000).toFixed(1)} s)`, good, r); return r; };
  const r = await turn('volume 40 on my mac', /40/); is('it says which machine answered, and it stays private', /Mac/.test(r.from || '') && r.private === true, r);
  await turn('pause the music on my macbook', /paus/i); let c = await turn('call Nova_7 on discord on my mac', /only open the chat|right Nova_7\? Say yes/i), asked = 0;          // alone I ask "press it, or only open the chat"; with CALLS in the same tree its page asks first
  while (!/^Ringing|^Calling/.test(c.text) && asked++ < 3) c = await turn(/only open the chat/i.test(c.text) && !/Say yes|Shall I press/.test(c.text) ? 'press it for me' : 'yes', /Nova_7|Shall I press/); is('it rings after his yes', /^(?:Ringing|Calling) Nova_7/.test(c.text), c); await turn('hang up on my mac', /Hung up/); await turn('take a screenshot on my mac', /picture of your screen is on your desktop|May I/i); await turn('yes', /picture of your screen is on your desktop/i);
  is('no page errors', !errs.length, errs); console.log(`${n - bad}/${n}`); await b.close(); srv.close(); mac.stdin.end(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', String(e).slice(0, 600)); process.exit(1); });
