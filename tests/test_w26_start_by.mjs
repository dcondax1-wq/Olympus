// START THE BOT BY 2:45 PM ET (12-26): starting can take 32 minutes, the keep-alive trades run 3:33 to 3:48 PM ET. He reads 2:45; 3:15 stays the cut.
//   node tests/test_w26_start_by.mjs     (that morning's files, frozen in tests/fixtures/deadline1228, over the published ones; a fake clock on Mon Dec 28: 11:00 AM, 2:50 PM, 3:20 PM ET; the four pages in the browser)
import fs from 'node:fs'; import path from 'node:path'; import http from 'node:http'; import { createRequire } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), WEB = path.join(ROOT, 'tools', 'web_public'), imp = (p) => import(pathToFileURL(path.join(WEB, p)).href);
let ok = 0, bad = 0; const check = (n, c, x) => { c ? ok++ : bad++; console.log(`${c ? 'PASS' : 'FAIL'} ${n}${c ? '' : '  -> ' + JSON.stringify(x === undefined ? null : x).slice(0, 700)}`); };
const AT = { '11:00 AM': '2026-12-28T11:00:00-05:00', '2:50 PM': '2026-12-28T14:50:00-05:00', '3:20 PM': '2026-12-28T15:20:00-05:00' };
const WANT = { '11:00 AM': /by 2:45 PM/, '2:50 PM': /now[:,] 3:15 PM( ET)? is the last moment/, '3:20 PM': /(last moment to start the bot was 3:15 PM|3:15 PM( ET)? was the last moment)/ };
const N = await imp('jarvis/now.js'), C = await imp('jarvis/chain.js'), JB = await imp('renaissance/jarvis-brief.js'), WA = await imp('jarvis/watch.js');
const FX = path.join(ROOT, 'tests', 'fixtures', 'deadline1228'), at = (p) => (fs.existsSync(path.join(FX, p)) && fs.statSync(path.join(FX, p)).isFile() ? path.join(FX, p) : path.join(WEB, p));   // 12-28: the deadline's own files (it is over in today's)
const file = async (p) => { try { return JSON.parse(fs.readFileSync(at(p), 'utf8')); } catch (_) { return null; } }, store = { getItem: () => null, setItem() {}, removeItem() {} };

/* a. the words and the cut */
const b = (t) => N.botStart('3:15 PM ET', '2026-12-28', Date.parse(`2026-12-28T${t}:00-05:00`));
check('a. until 2:45 by, until 3:15 now, then over', b('14:44').line === 'Start the bot by 2:45 PM ET.' && b('14:45').late && b('15:14').late && b('15:15').over && !b('15:14').over, [b('14:44'), b('14:45'), b('15:14'), b('15:15')]);
check('a. another day never says now; no cut, no time', N.botStart('3:15 PM ET', '2026-12-29', Date.parse(AT['2:50 PM'])).by === 'by 2:45 PM ET' && N.botStart('').line === 'The bot has to be on for it.');
const g = await file('business/goals.json'), w = g.week.find((x) => x.date === '2026-12-28'), todo = (await file('business/decisions.json')).todo.find((x) => x.until === '2026-12-28');
check('a. the plan and the to-do say 2:45 and keep the 3:15 cut every script reads', [w.what, todo.by].every((t) => /by 2:45 PM ET/.test(t) && /\bbefore (\d{1,2}:\d\d [AP]M ET)/.exec(t)[1] === '3:15 PM ET') && !/phrase/.test(w.what), [w.what, todo.by]);

/* b. JARVIS: the question, the brief, the next move */
for (const [k, iso] of Object.entries(AT)) {
  const now = () => Date.parse(iso), o = { get: file, live: async () => null, now, storage: store }, j = C.createJarvis({ storage: store, mods: { data: null, biz: null, brain: null, assistant: null, tools: null, connect: null, fixit: null, plancore: null, answers: null, now: N }, nowOpts: o });
  const r = await j.ask('when do i have to start the bot'), W = await N.createNow(o).world(), h = JB.headOf(W, null, null), m = await WA.createWatchPack(o).ask('what is my best next move');
  check(`b. ${k}: "when do i have to start the bot"`, r && WANT[k].test(r.text) && !/START_BOT|phrase|\barm\b/i.test(r.text), r && r.text);
  if (k !== '3:20 PM') { check(`b. ${k}: the brief under the greeting`, WANT[k].test(h.sub), h); check(`b. ${k}: the best next move is the bot`, WANT[k].test(m.text), m.text); }
  else check(`b. ${k}: nothing asks for it any more`, !/2:45|Start it now/.test(h.sub + m.text), [h, m.text]);
}

/* c. the pages */
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, s) => { const f = at(decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': TYPE[path.extname(f)] || 'application/octet-stream' }); s.end(d); } }); });
await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}/renaissance/`;
const { chromium } = createRequire(import.meta.url)('/opt/node22/lib/node_modules/playwright'), br = await chromium.launch();
const PAGES = { Home: 'home.html', Trading: 'trading.html', Money: 'money.html', JARVIS: 'more.html' };
await Promise.all(Object.entries(AT).map(async ([k, iso]) => {
  const c = await br.newContext({ viewport: { width: 402, height: 874 }, serviceWorkers: 'block' }); await c.route((u) => !String(u).startsWith('http://127.0.0.1'), (r) => r.abort());
  for (const [n, p] of Object.entries(PAGES)) { const pg = await c.newPage(); await pg.clock.install({ time: new Date(iso) }); const er = []; pg.on('pageerror', (e) => er.push(e.message)); await pg.goto(base + p);
    const want = n === 'JARVIS' && k === '3:20 PM' ? null : WANT[k]; let t = '';
    for (let i = 0; i < 40; i++) { await pg.clock.runFor(200); await pg.waitForTimeout(100); t = (await pg.evaluate(() => document.body.innerText)).replace(/\u00a0/g, ' '); if (want && want.test(t)) break; }
    const L = t.split('\n').filter((x) => /2:45|3:15|start the bot|the bot on/i.test(x)); console.log(`  ${k} ${n}: ${L.join(' | ')}`);
    check(`c. ${k}: ${n}`, (want ? want.test(t) : !/2:45 PM|Start it now/.test(t)) && !/before 3:15/.test(L.join()) && !er.length, [L, er]);
    if (process.env.SHOTS) await pg.screenshot({ path: path.join(process.env.SHOTS, `${k.replace(/\W/g, '')}-${n}.png`) }); await pg.close(); }
})); await br.close(); srv.close();
console.log(`${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
