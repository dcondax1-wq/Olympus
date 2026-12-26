// Old app folders, wave 12-26 lane q-old: an old address opens the current page with the same job; nothing current is sent away;
// the list of what could be deleted agrees with the repo. No browser, no network (about 1 s).
//   node tests/test_w26_q_old.mjs
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(ROOT, 'tools/web_public');
let bad = 0;
const check = (n, ok, d) => { if (!ok) bad += 1; console.log((ok ? 'PASS ' : 'FAIL ') + n + (ok ? '' : '  -> ' + JSON.stringify(d).slice(0, 600))); };
const src = fs.readFileSync(path.join(WEB, 'olympus/gate-nav.js'), 'utf8'), ORG = 'https://x.test', BASE = ORG + '/';
/** run the real gate-nav.js at an address; the address it sends a person to, '' when it leaves him there */
function open(p, robot) {
  const u = new URL(BASE + p); let to = '';
  const any = () => new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => '' : k === 'length' ? 0 : any()), apply: () => any(), construct: () => any() });
  const d = new Proxy({ currentScript: { src: BASE + 'olympus/gate-nav.js?v=1' } }, { get: (t, k) => (k in t ? t[k] : any()) });
  const w = { document: d, URL, location: { href: u.href, origin: u.origin, pathname: u.pathname, search: u.search, hash: u.hash, replace: (x) => { to = to || String(x); } }, navigator: { webdriver: !!robot }, setTimeout: () => 0, addEventListener: () => 0 };
  w.window = w; w.top = w;
  try { vm.runInNewContext(src, w, { timeout: 2000 }); } catch (e) { /* the rest of the script needs a real page; the forward runs first */ }
  return to.replace(BASE, '');
}
const file = (p) => { const f = path.join(WEB, p.split(/[?#]/)[0]); return fs.existsSync(f) && fs.statSync(f).isDirectory() ? path.join(f, 'index.html') : f; };
const list = JSON.parse(fs.readFileSync(path.join(ROOT, 'research/wave1226/q-old-deletable.json'), 'utf8'));
const old = list.rows.map((r) => r.folder), HOME = 'renaissance/home.html';

const ends = Object.fromEntries(old.filter((o) => fs.existsSync(path.join(WEB, o, 'index.html'))).map((o) => [o, open(o + '/')]));
check('every old folder with a page is forwarded, and says where the person came from', Object.entries(ends).every(([o, t]) => t.includes('?from=' + o)), Object.entries(ends).filter(([o, t]) => !t.includes('?from=' + o)));
check('every forward lands on a file that exists', Object.values(ends).every((t) => fs.existsSync(file(t))), Object.entries(ends).filter(([, t]) => !fs.existsSync(file(t))));
check('no forward lands on a page that is retired itself (business/pass.html was)', Object.values(ends).every((t) => !/RETIRED \(owner|http-equiv="refresh"/.test(fs.readFileSync(file(t), 'utf8').slice(0, 1500))), Object.values(ends).filter((t) => /RETIRED \(owner|http-equiv="refresh"/.test(fs.readFileSync(file(t), 'utf8').slice(0, 1500))));
check('no forward lands on another old folder (no chains)', Object.values(ends).every((t) => !old.includes(t.split('/')[0])), Object.values(ends).filter((t) => old.includes(t.split('/')[0])));
const home = Object.entries(ends).filter(([, t]) => t.startsWith(HOME)).map(([o]) => o);
check('only the old front doors go to Home; every other old app opens the page that does its job', home.every((o) => ['gate', 'hub', 'atlas', 'omega', 'world', 'aether'].includes(o)), home);
check('a robot and ?stay=1 keep the old page (its own tests)', open('kronos/', true) === '' && open('kronos/?stay=1') === '');
check('the hub group and status pages keep their own targets', open('hub/arena.html?a=money') === 'renaissance/money.html?from=hub' && open('hub/zeus.html') === 'renaissance/trading.html?from=hub', [open('hub/arena.html?a=money'), open('hub/zeus.html')]);
check('the #part comes after ?from=', open('gate/#az') === HOME + '?from=gate#map', open('gate/#az'));

const rooms = JSON.parse(/\/\*ROOMS\*\/([\s\S]*?)\/\*END ROOMS\*\//.exec(fs.readFileSync(path.join(WEB, 'renaissance/rooms.js'), 'utf8'))?.[1] || '[]');
const live = [...new Set(rooms.flatMap((r) => r.items.map((i) => (/^\.\.\/([a-z]+)\//.exec(i.href) || [])[1])).filter(Boolean))];
check('no page of the one map (rooms.js) is treated as old: Deep Field and Kalshi Lab were', live.length > 5 && live.every((f) => !open(f + '/') && !old.includes(f)), [live, live.filter((f) => open(f + '/'))]);

const disk = fs.readdirSync(WEB, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name);
check('the list covers folders that are there, each once', new Set(old).size === old.length && old.every((o) => disk.includes(o)), old.filter((o) => !disk.includes(o)));
check('"delete" rows keep no file anyone still uses; "keep-files" rows name real files', list.rows.every((r) => (r.verdict === 'delete' ? !r.files_still_used.length && !r.engine_loads.length
  : r.files_still_used.length > 0 && r.files_still_used.every((f) => fs.existsSync(path.join(WEB, r.folder, f))))), list.rows.filter((r) => r.verdict === 'delete' && r.files_still_used.length));
// spot proof, straight from the pages: files known to be loaded today must never sit in a "delete" row
for (const [f, by] of [['plutus/roadmap.json', 'ledger/ledger.js'], ['trading/trades.json', 'renaissance/actcore.js'], ['board/board.json', 'renaissance/ren-live.js']]) {
  const r = list.rows.find((x) => x.folder === f.split('/')[0]);
  check(`${f} is loaded by ${by}, so ${r && r.folder}/ is not a delete row`, fs.readFileSync(path.join(WEB, by), 'utf8').includes(f) && r && r.verdict !== 'delete' && r.files_still_used.includes(f.split('/').slice(1).join('/')), r && r.verdict);
}
console.log(bad ? bad + ' FAILED' : 'ALL PASSED');
process.exit(bad ? 1 : 0);
