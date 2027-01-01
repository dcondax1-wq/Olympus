// What the browser tests of the JARVIS screen share: the real core in a fresh home (screen_core.py), the real page, one line per catalog case: "PASS J606 normal".
const { chromium } = require('../_still.cjs'), { spawn } = require('child_process'), path = require('path'), fs = require('fs'), rl = require('readline');
const ROOT = path.join(__dirname, '../..'), PORT = 6900 + (process.pid % 900), U = `http://127.0.0.1:${PORT}`, SHOTS = process.env.SHOTS || '';
const GL = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'], wait = (ms) => new Promise((r) => setTimeout(r, ms));
let bad = 0, n = 0; const only = (process.argv[2] || '').split(',').filter(Boolean);
async function start({ gl = !!SHOTS, args = [] } = {}) {
  const core = spawn('python3', ['-W', 'ignore', path.join(__dirname, 'screen_core.py'), String(PORT)], { cwd: ROOT, env: { ...process.env, TZ: 'America/New_York' }, stdio: ['pipe', 'pipe', process.env.LOUD ? 'inherit' : 'ignore'] }), Q = []; rl.createInterface({ input: core.stdout }).on('line', (l) => { const f = Q.shift(); if (f) f(JSON.parse(l)); });
  await new Promise((r) => Q.push(r)); const py = (code) => new Promise((ok, no) => { Q.push((r) => (r.ok ? ok(r.v) : no(new Error('core: ' + String(r.v).trim().split('\n').slice(-3).join(' | '))))); core.stdin.write(JSON.stringify(code) + '\n'); });
  const b = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required', ...(gl ? GL : []), ...args] }), errs = [];
  const open = async (o = {}) => {
    const phone = !o.desk, c = await b.newContext({ viewport: o.size || (phone ? { width: 402, height: 874 } : { width: 1440, height: 900 }), deviceScaleFactor: SHOTS ? (phone ? 3 : 2) : 1, timezoneId: 'America/New_York', isMobile: phone, hasTouch: phone, reducedMotion: o.calm ? 'reduce' : 'no-preference' });
    await c.route((u) => u.hostname !== '127.0.0.1', (r) => r.abort()); if (o.before) await o.before(c); if (o.hum) { await require('../fixtures/humming_voice.js').hum(c, o.hum); await c.grantPermissions(['microphone']); } const p = await c.newPage(); p.errs = errs; p.on('pageerror', (e) => errs.push(String(e).slice(0, 300))); p.on('console', (m) => { if (m.type() === 'error' && !/Failed to load|ERR_|AudioContext encountered/.test(m.text())) errs.push(m.text().slice(0, 300)); });
    if (o.init) await p.addInitScript(o.init); await p.goto(`${U}/renaissance/${o.page || 'more.html?nointro=1'}`); if (!o.page) await p.waitForFunction(() => window.JLIVE && window.OS && window.JHOME && window.JHOME.room && window.JARVIS_SMART, null, { timeout: 30000 });
    p.ask = async (t) => { await p.fill('#q', t); await p.press('#q', 'Enter'); }; p.follow = (id) => p.evaluate((x) => window.JLIVE.follow(x), id); p.st = (id) => p.evaluate((x) => { const e = document.querySelector(`.mi-s[data-id="${x}"]`); return e && e.dataset.st; }, id);
    p.till = (f, a, t = 12000) => p.waitForFunction(f, a, { timeout: t }).then(() => true, () => false); p.shot = async (name) => { if (SHOTS) { await p.waitForTimeout(900); await p.screenshot({ path: path.join(SHOTS, name + '.png') }); } }; return p;
  };
  const stop = async () => { await b.close(); core.kill(); }; return { py, open, stop, errs, U, b };
}
/** one catalog case: f returns true, or what was wrong */
async function test(id, kind, f) { if (only.length && !only.includes(id)) return; n++; let r; try { r = await f(); } catch (e) { r = String(e && e.message || e).split('\n')[0]; } const good = r === true; if (!good) bad++; console.log(`${good ? 'PASS' : 'FAIL'} ${id} ${kind}${good ? '' : ' ' + (typeof r === 'string' ? r : JSON.stringify(r)).slice(0, 500)}`); }
const done = async (s) => { if (s.errs.length) { bad++; console.log('page errors: ' + [...new Set(s.errs)].join(' | ').slice(0, 1200)); } await s.stop(); console.log(`${n - bad} of ${n}`); process.exit(bad ? 1 : 0); };
module.exports = { start, test, done, wait, SHOTS };
