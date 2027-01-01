/* THE INDEX OF EVERY DASHBOARD (team DASH, 2027-01-01): opens every page of renaissance/rooms.js in Chromium, reads it with jarvis/dash/reader.js and writes
 * tools/web_public/jarvis/dash/index.json: names, what each page says, its numbers, and the numbers of the last earlier day ("what changed since yesterday").
 *   NODE_PATH=$(npm root -g) node tools/dash_index.cjs              about a minute; run it before a publish (an old one only makes "which page shows X" older)
 *   --site DIR --day 2026-12-31 --as-was       reads another copy of the site and keeps only its numbers, as that day's (to start the memory)
 *   --check                                    says what is missing and writes nothing
 * A private page (accounts, money, planner, agency, his own) gives names and captions, never a number. Every outside host is blocked while reading. */
const fs = require('fs'), path = require('path'), http = require('http');
const A = process.argv.slice(2), arg = (k) => (A.includes(k) ? A[A.indexOf(k) + 1] : ''), ROOT = path.resolve(arg('--site') || path.join(__dirname, 'web_public')), HOME = path.join(__dirname, 'web_public'), OUT = path.join(HOME, 'jarvis/dash/index.json');
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg' };
const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
/* open to anybody: market data and research. Everything else counts as his */
const PUBLIC = (r, p) => (r.room === 'data' && !/You and your business/.test(r.g || '') && !/tradesky|smallacct|lifemap|streaks/.test(p)) || /^(?:kalshilab|memelab|deepfield|research\/foundry|nq\/trainer|nq\/replay)|hubs\/(?:localmap|newbiz|trades|cash|smallacct)\.html/.test(p);
/* his own pages where even the words could name somebody (shops, people, notes, messages): only the page's name and line */
const NAMES = /^agency\/|agency(?:-all)?\.html|personal|memory|os\/page|night\.html|activity|alerts|planner|more\.html|second-brain|ledger|jarvis\/|videos|journal|nq\/week/;
const LIVE = /livechart|nq\/(?:live|terminal|$)|worldclock|kalshi\/$|trading\.html/;
(async () => {
  const { chromium } = require('playwright');
  const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html'; let f = path.join(ROOT, u); if (/^\/jarvis\/(?:dash\/|anywhere-)/.test(u)) f = path.join(HOME, u); if (!/^\/home\//.test(f) && !f.startsWith(ROOT) && !f.startsWith(HOME) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('Content-Type', T[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r); });
  await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${srv.address().port}/`;
  const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 402, height: 874 }, timezoneId: 'America/New_York', serviceWorkers: 'block' });
  await c.route(/^(?:https?|wss?):\/\/(?!127\.0\.0\.1)/, (q) => q.abort()); if (arg('--day')) await c.clock.install({ time: new Date(arg('--day') + 'T20:00:00-05:00') });
  const open = async () => { const p = await c.newPage(); await p.goto(base + 'jarvis/shortcuts.html'); return p; }; let p = await open();
  const rooms = await p.evaluate(async () => { const s = document.createElement('script'); s.src = '/renaissance/rooms.js'; document.head.append(s); await new Promise((ok) => { s.onload = ok; }); return window.OLY_ROOMS.rooms.flatMap((r) => r.items.map((x) => ({ ...x, room: r.id }))); });
  const known = await p.evaluate(async () => { const m = await import('/jarvis/reach.js'); return m.PAGES.map((x) => ({ href: x.href, strong: x.strong, weak: x.weak, does: x.does, private: x.private })); }).catch(() => []);
  const num = /(?:[+\-−–]?\$?\d[\d,]*(?:\.\d+)?\s?%?)/g, plain = (s) => String(s).replace(num, '').replace(/\s+/g, ' ').trim(), pages = [], bad = [];
  const queue = rooms.map((r) => ({ r, p: new URL(r.href, base + 'renaissance/').href.slice(base.length) }));
  async function work(p) {
    for (let j = queue.shift(); j; j = queue.shift()) {
      const read = () => p.evaluate(async (x) => { const m = await import('/jarvis/dash/reader.js'); return m.readLive(x, { ms: 12000 }); }, j.p); let o = await read().catch(() => null); if (!o || !o.ok) o = await read().catch(() => null);
      if (!o || !o.ok) bad.push(j.p); o = o || { lead: '', lines: [], numbers: [], kick: '', at: null }; const r = j.r, K = known.filter((x) => x.href === j.p), pv = !PUBLIC(r, j.p), low = (s) => String(s).toLowerCase();
      const mine = [...new Set(K.flatMap((x) => x.strong))].filter((x) => x !== low(r.t)).slice(0, 12), weak = [...new Set(K.flatMap((x) => x.weak))].slice(0, 8), had = new Set([low(o.lead)]);
      const X = (o.lines || []).filter((x) => { const k = low(x); if (had.has(k) || /^hub \d|tap |drag |swipe /.test(k)) return false; had.add(k); return true; }).slice(0, pv ? 12 : 16).map((x) => (pv ? plain(x) : x).slice(0, 210)).filter((x) => x.length > 20);
      const title = low(o.title || ''), M = (o.numbers || []).map((x) => { let l = x.label; const h = l.indexOf(': '); if (h > 0 && low(l.slice(0, h)) === title) l = l.slice(h + 2); return [l, x.value, x.n, x.unit]; }).filter((x) => x[0].length > 2).slice(0, pv ? 12 : 14);
      pages.push({ o: rooms.indexOf(r), p: j.p, t: r.t, d: r.d, r: r.room, g: r.g || '', ...(r.added ? { added: r.added } : {}), n: mine, w: weak, pv: pv ? 1 : 0, ...(LIVE.test(j.p) ? { live: 1 } : {}), k: pv ? '' : o.kick || '', l: pv ? '' : o.lead || '', x: pv ? [...new Set((o.heads || []).map(plain))].filter((x) => x.length > 3 && !NAMES.test(j.p)).slice(0, 10) : X, m: pv ? NAMES.test(j.p) ? [] : [...new Set(M.map((x) => plain(x[0])).filter((x) => x.length > 3))].map((x) => [x]) : M, a: pv ? null : o.at,
        ...(fs.existsSync(path.join(ROOT, j.p.replace(/([^/]+)\.html$/, 'poster-$1.jpg'))) && /hubs\//.test(j.p) ? { pic: 1 } : {}) });
    }
  }
  await Promise.all([work(p), work(await open()), work(await open())]); await b.close(); srv.close(); pages.sort((x, y) => x.o - y.o).forEach((x) => { delete x.o; });
  const day = arg('--day') || today(), old = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : null, was = (D, P) => ({ day: D, p: Object.fromEntries(P.filter((x) => !x.pv && (x.l || (x.m || []).length)).map((x) => [x.p, { l: x.l, m: (x.m || []).slice(0, 8).map((y) => y.slice(0, 2)), a: x.a }])) });
  console.log(`${pages.length} pages read, ${bad.length} gave nothing${bad.length ? ': ' + bad.join(', ') : ''}`); if (A.includes('--check')) process.exit(bad.length > 6 ? 1 : 0);
  let out; if (A.includes('--as-was')) out = { ...(old || { v: 1, built: '', day: today(), pages: [] }), was: was(day, pages) };
  else out = { v: 1, built: new Date().toISOString(), day, pages, was: old && old.pages.length && old.day < day ? was(old.day, old.pages) : (old && old.was) || null };
  fs.writeFileSync(OUT, JSON.stringify(out).replace(/\},\{"p":/g, '},\n{"p":') + '\n'); console.log(`${OUT} ${(fs.statSync(OUT).size / 1024).toFixed(0)} KB, day ${out.day}, before: ${out.was ? out.was.day : 'none'}`); process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
