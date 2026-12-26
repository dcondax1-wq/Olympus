/* Atlas Lab pages (lane a-pages).   node tests/test_atlas_pages.mjs            about 15 s, no network
 * 1. the maths: nothing from later leaks into Historical Memory or Market Replay; tree, graph, links are sound.
 * 2. every page mounted in a real browser at phone and desktop size on made-up TEST data: no error, no "null", no sideways scroll,
 *    taps work, a missing file gives a calm empty page. The shell is not needed. */
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { createRequire } from 'node:module'; import { fileURLToPath } from 'node:url';
import * as F from './atlas_pages_fixtures.mjs';
const ROOT = path.dirname(path.dirname(fileURLToPath(import.meta.url))), WEB = path.join(ROOT, 'tools/web_public'), PG = path.join(WEB, 'atlaslab/pages'), P = n => import(path.join(PG, n + '.js'));
let bad = 0, n = 0; const ok = (name, v, more = '') => { n++; if (!v) { bad++; console.log('FAIL', name, more); } };
const tab = F.table(), files = { features: F.features, sessions: tab, strategies: F.strategies(), skeptic: F.skeptic, unknown: F.unknown, journal: F.journal, inbox: F.inbox, graph: F.graph(), regimes: F.regimes(tab.rows.map(r => r[0])), similar: F.similar };
const clone = x => JSON.parse(JSON.stringify(x));

/* ---- 1. maths ---- */
const kit = await P('_kit'), mem = await P('memory'), rep = await P('replay'), evo = await P('evolution'), st = await P('_strategy'), gr = await P('graph'), jr = await P('journal'), ib = await P('inbox');
const table = t => kit.sessions({ store: { data: async k => k === 'sessions' ? t : k === 'features' ? F.features : null } });
const S = await table(clone(tab)), i = 300;
for (const cut of Object.keys(mem.CUTS)) {
  const m = kit.hmm(cut), use = mem.usable(S, cut); ok('facts used at ' + cut + ' were known by then', use.length && use.every(id => kit.hmm(S.by[id].knownAt) <= m));
  const a = mem.nearest(S, i, cut); ok('lookalikes at ' + cut + ' are earlier days', a.list.length === 25 && a.all.every(x => x.j < i));
  /* scramble everything not known at the cut, and every later day: the answer may not move */
  const rows = S.rows.map((r, j) => r.map((v, c) => { const f = S.feats.find(q => S.ix[q.id] === c); return f && typeof v === 'number' && (j > i || (j === i && kit.hmm(f.knownAt) > m)) ? v * -7 + 3 : v; }));
  const T = Object.assign(Object.create(Object.getPrototypeOf(S)), S, { rows, get: (j, id) => rows[j][S.ix[id]] }), b = mem.nearest(T, i, cut);
  ok('the future does not change the lookalikes at ' + cut, JSON.stringify(a.all) === JSON.stringify(b.all));
}
const all = Array.from({ length: 60 }, (_, k) => [k * 300, 100 + k, 101 + k, 99 + k, 100.5 + k]), meta = all.map((_, k) => ({ m: 510 + k * 5, pre: 510 + k * 5 < 570 }));
for (const c of [8, 13, 17, 20, 40]) { const cutBars = all.map((b, k) => k < c ? b : [b[0], 9e6, 9e6, -9e6, 9e6]); ok('levels at bar ' + c + ' ignore later bars', JSON.stringify(rep.levels(all, c, meta)) === JSON.stringify(rep.levels(cutBars, c, meta))); }
ok('no 30-minute high before 10:00', !rep.levels(all, 14, meta).some(l => /30-min/.test(l[0])));
const g15 = rep.group(all.slice(0, 7), 15); ok('15-minute bars keep high, low and close', g15.length === 3 && g15[0][2] === 103 && g15[0][3] === 99 && g15[0][4] === 102.5 && all[0][2] === 101);
const fx = rep.facts(S, i, 600); ok('replay facts at 10:00 are known by 10:00', fx.known.length && fx.known.every(x => x.k <= 600) && fx.locked['16:00'].length);
ok('the bot log does not give away the end', rep.unspoil({ kind: 'setup', side: 'short', text: 'short setup, it would have made -1.02R' }) === 'short setup looked at');
{ const T = st.strategies(clone(files.strategies)), L = evo.layout(T.items, T.by); ok('every strategy is on the tree once', L.pos.size === T.items.length); const seen = new Set([...L.pos.values()].map(p => p.x + ',' + p.y)); ok('no two strategies share a spot', seen.size === L.pos.size);
  const loop = st.strategies({ items: [{ id: 'a', parents: ['b'] }, { id: 'b', parents: ['a'] }, { id: 'c', parents: ['c', 'zz'] }] }); ok('a loop in the data cannot hang the tree', evo.layout(loop.items, loop.by).pos.size === 3); }
{ const G = gr.parse({ nodes: [{ id: 'a' }, { id: 'b' }, { id: 'c' }, { id: 'd' }], links: [{ a: 'a', b: 'b' }, { a: 'b', b: 'c' }, { a: 'c', b: 'nope' }] }); ok('links to nothing are dropped', G.links.length === 2); ok('shortest path', gr.route(G.by, 'a', 'c').join() === 'a,b,c' && gr.route(G.by, 'a', 'd') === null); gr.settle(G, 60); ok('the map settles on real numbers', G.nodes.every(x => Number.isFinite(x.x + x.y))); }
ok('only web links open', ib.safe('javascript:alert(1)') === null && ib.safe('data:text/html,x') === null && ib.safe('https://arxiv.org/abs/1') === 'https://arxiv.org/abs/1');
ok('journal keeps every entry', jr.entries(files.journal).length === 40); ok('missing numbers print as a dash', kit.num(null) === '–' && kit.usd(undefined) === '–' && kit.pct(NaN) === '–');
ok('"did not hold" is never green', kit.tone('did not hold') === 'bad' && kit.tone('Held up') === 'good');

/* ---- colours: no gold, no text put in as markup, only our own files ---- */
const src = fs.readdirSync(PG).filter(f => ['pages.css', '_kit.js', '_strategy.js', 'evolution.js', 'market.js', 'memory.js', 'replay.js', 'unknown.js', 'skeptic.js', 'graph.js', 'journal.js', 'inbox.js'].includes(f)); ok('all twelve files are here', src.length === 12);
for (const f of src) { const t = fs.readFileSync(path.join(PG, f), 'utf8'); ok(f + ' never writes markup', !/innerHTML|outerHTML|insertAdjacentHTML|document\.write/.test(t)); ok(f + ' loads nothing from outside', !/(import|fetch|url)\s*\(\s*['"]https?:/.test(t));
  for (const x of t.matchAll(/#([0-9a-f]{6}|[0-9a-f]{3})\b/gi)) { const q = x[1].length === 3 ? [...x[1]].map(c => c + c).join('') : x[1], [R, G, B] = [0, 2, 4].map(k => parseInt(q.slice(k, k + 2), 16) / 255), mx = Math.max(R, G, B), mn = Math.min(R, G, B), l = (mx + mn) / 2, d = mx - mn, s = d ? d / (1 - Math.abs(2 * l - 1)) : 0, hue = !d ? 0 : 60 * (mx === R ? ((G - B) / d + 6) % 6 : mx === G ? (B - R) / d + 2 : (R - G) / d + 4); ok(`${f} ${x[0]} is not gold`, !(hue >= 36 && hue <= 58 && s >= .3 && l >= .32 && l <= .82)); } }

/* ---- 2. browser ---- */
const { chromium } = createRequire(import.meta.url)('playwright'), IDS = ['evolution', 'market', 'memory', 'replay', 'unknown', 'skeptic', 'graph', 'journal', 'inbox'], MIME = { '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const HTML = `<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>:root{--bg:#0a0b10;--bg2:#0e1016;--panel:#12141c;--raise:#1a1d27;--line:#252936;--line2:#333848;--text:#eef0f6;--mute:#9aa0b0;--faint:#6f7688;--accent:#6ea0ff;--ai:#a78bfa;--up:#34d399;--down:#f87171;--warn:#fb923c;--on:#fff;--sans:system-ui;--mono:monospace}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px system-ui}#view{height:100vh;overflow:auto;padding:12px}button{font:inherit;color:inherit;background:none;border:0}</style><div id=view></div><script type=module>
const q=new URLSearchParams(location.search),m=(await import('./pages/'+q.get('p')+'.js')).default;window.went=[];const v=document.querySelector('#view'),ctx={store:{data:async n=>{const r=await fetch('data/'+n+'.json');return r.ok?r.json():null}},go:h=>went.push(h),ask:t=>went.push(t)};
window.un=()=>{m.unmount();v.replaceChildren()};window.meta=[m.id,m.title];await m.mount(v,ctx);window.ready=1</script>`;
const srv = http.createServer((q, r) => { const u = new URL(q.url, 'http://x'), p = decodeURIComponent(u.pathname); if (p === '/atlaslab/t.html') { r.setHeader('content-type', 'text/html'); return r.end(HTML); } const none = (q.headers.referer || '').includes('none=1'), d = /^\/atlaslab\/data\/(\w+)\.json$/.exec(p); if (d) { const v = !none && files[d[1]]; if (!v) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', 'application/json'); return r.end(JSON.stringify(v)); }
  if (none && p.startsWith('/nq/')) { r.statusCode = 404; return r.end(); } const f = path.join(WEB, path.normalize(p)); fs.readFile(f, (e, b) => { if (e) r.statusCode = 404; else r.setHeader('content-type', MIME[path.extname(f)] || 'text/plain'); r.end(b); }); });
await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}/atlaslab/t.html?p=`, br = await chromium.launch();
const look = g => g.evaluate(() => { const v = document.querySelector('#view'), t = v.innerText, small = [...v.querySelectorAll('button,a,select,input')].filter(e => { const r = e.getBoundingClientRect(); return r.width && innerWidth < 700 && r.height < 35; }).map(e => (e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().height)); return { bad: (t.match(/\bnull\b|undefined|NaN|\[object|Infinity/) || [])[0], over: v.scrollWidth - v.clientWidth, len: t.length, small: [...new Set(small)].slice(0, 4), empty: !!v.querySelector('.ap-empty') }; });
const DO = {
  evolution: async (g, m) => { await g.waitForTimeout(150); const b = await g.locator('.ev-tree canvas').boundingBox(); let hit = false; for (let y = 34; y < 300 && !hit; y += 8) { await g.mouse.click(b.x + 22, b.y + y); hit = await g.locator('.ap-sheet').count() > 0; } ok(m + ' evolution: tapping a dot opens the strategy', hit); },
  replay: async (g, m) => { const a = await g.evaluate(() => document.querySelector('.ap input[type=range]').value), r = g.locator('.ap input[type=range]'); await r.focus(); await g.keyboard.press('ArrowRight'); const b = await g.evaluate(() => document.querySelector('.ap input[type=range]').value); ok(m + ' replay: one step forward is one bar', +b === +a + 1, a + ' ' + b); },
  skeptic: async (g, m) => { await g.locator('.sk-row').first().click(); ok(m + ' skeptic: a row opens the assessment', await g.locator('.ap-sheet').count() > 0); await g.keyboard.press('Escape'); },
  unknown: async (g, m) => { await g.locator('.un-odd button').first().click(); ok(m + ' unknown: an oddity opens', await g.locator('.ap-sheet').count() > 0); },
  inbox: async (g, m) => { ok(m + ' inbox: no unsafe link', await g.evaluate(() => ![...document.querySelectorAll('a')].some(a => /^javascript/i.test(a.href)))); },
  memory: async (g, m) => { await g.locator('.mem-list button').nth(3).click(); ok(m + ' memory: picking a lookalike marks it', await g.locator('.mem-list button[aria-pressed=true]').count() === 1); ok(m + ' memory: what happened stays hidden', await g.locator('.mem-act').count() === 0); }
};
await Promise.all([['phone', 402, 874], ['desktop', 1440, 900]].flatMap(([m, w, hh]) => [0, 1].map(async part => { const c = await br.newContext({ viewport: { width: w, height: hh }, hasTouch: m === 'phone' }); for (const id of IDS.filter((_, k) => k % 2 === part)) for (const none of [0, 1]) { const g = await c.newPage(), err = []; g.on('pageerror', e => err.push(e.message)); g.on('console', x => x.type() === 'error' && !/404/.test(x.text()) && err.push(x.text())); const tag = `${m} ${id}${none ? ' without data' : ''}`;
  try { await g.goto(base + id + (none ? '&none=1' : '')); await g.waitForFunction(() => window.ready, null, { timeout: 8000 }); await g.waitForTimeout(120); const o = await look(g); ok(tag + ': clean words', !o.bad, o.bad); ok(tag + ': no sideways scroll', o.over <= 0, o.over); ok(tag + ': has a page', o.len > 60, o.len); ok(tag + (none ? ': says it is empty' : ': is not empty'), o.empty === !!none); ok(tag + ': taps are big enough', !o.small.length, o.small.join()); if (!none && DO[id]) await DO[id](g, m); const o2 = await look(g); ok(tag + ': clean words after a tap', !o2.bad, o2.bad); await g.evaluate(() => un()); ok(tag + ': leaves nothing behind', await g.locator('.ap, .ap-sheet').count() === 0); await g.waitForTimeout(30); } catch (e) { ok(tag, false, e.message.split('\n')[0]); } ok(tag + ': no errors', !err.length, err[0]); await g.close(); } })));
await br.close(); srv.close(); console.log(bad ? `${bad} of ${n} checks FAILED` : `all ${n} checks pass`); process.exit(bad ? 1 : 0);
