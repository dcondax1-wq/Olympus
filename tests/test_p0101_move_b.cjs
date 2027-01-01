// EVERY PAGE OF HIS MOVES BY ITSELF (owner 2027-01-01: "Nothing really moves unless I make it move", "Move every page"), team MOVE-B: renaissance/alive.js + tools/alive_tag.py.
//   node tests/test_p0101_move_b.cjs --static                 seconds: every page in the list carries its line, a second run changes nothing, the file keeps its promises
//   node tests/test_p0101_move_b.cjs [map|still|phone]        the browser parts (all three without a word; minutes each, or --part 1/3)
//     map    every page of rooms.js, at 1280 x 800, the system says "reduce": its picture changes by itself (two screenshots 1.2 s apart), or it stands in WHY with the reason
//     still  the same pages with localStorage oly.motion = 'still': it does not
//     phone  the pages that got alive.js, at 402 x 874: they move, no sideways scroll
//   --only REGEX   --more (also the pages behind the map that carry alive.js)   --part 2/3   --list FILE.json (the numbers)
// "Changes" = the share of pixels that differ by more than 8 of 255 in any colour. No page error anywhere.
const fs = require('fs'), path = require('path'), os = require('os'), http = require('http'), { execFileSync } = require('child_process');
const WEB = path.resolve(__dirname, '../tools/web_public'), TOOL = path.resolve(__dirname, '../tools/alive_tag.py'), A = process.argv.slice(2), arg = (k) => { const i = A.indexOf('--' + k); return i < 0 ? '' : A[i + 1]; };
let good = 0, bad = 0; const MOVES = 0.3, MOVES_PHONE = 0.2, STILL = 0.15;
const ok = (name, yes, info) => { yes ? good++ : bad++; console.log((yes ? 'ok   ' : 'FAIL ') + name + (yes ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 1500))); };
const py = (...a) => { try { return [0, execFileSync('python3', ['-X', 'utf8', TOOL, ...a], { encoding: 'utf8' })]; } catch (e) { return [e.status, String(e.stdout || '') + String(e.stderr || '')]; } };
// pages that may stand still, each with its reason (a line goes away when that team's work is joined)
const A_TEAM = 'team MOVE-A gives it its own scene', J_TEAM = 'JARVIS teams';
const WHY = { 'renaissance/trading.html': A_TEAM, 'renaissance/planner.html': A_TEAM, 'renaissance/agency.html': A_TEAM, 'renaissance/livechart.html': A_TEAM, 'jarvis/coach/': J_TEAM, 'jarvis/voice.html': J_TEAM, 'jarvis/bizpack/room.html': J_TEAM };
// pages that may move although he says "hold still", each with its reason
const WHY_STILL = {};
const end = () => { console.log(`\n${good} ok, ${bad} failed`); process.exit(bad ? 1 : 0); };
(async () => {
  const words = A.filter((a) => ['map', 'still', 'phone'].includes(a)), run = (w) => !A.includes('--static') && (!words.length || words.includes(w));
  /* ---- static ---- */
  const [c, o] = py('--check'); ok('every page in tools/alive_tag.py carries its line', c === 0, o);
  const list = JSON.parse(execFileSync('python3', ['-c', `import sys,json;sys.path.insert(0,${JSON.stringify(path.dirname(TOOL))});import alive_tag as a;print(json.dumps(a.PAGES))`], { encoding: 'utf8' }));
  const first = fs.readFileSync(path.join(WEB, 'renaissance/alive.js'), 'utf8'), src = fs.readFileSync(path.join(WEB, 'renaissance/alive-scenes.js'), 'utf8'), scenes = [...src.matchAll(/^    (\w+): function \(\) \{/gm)].map((m) => m[1]);
  ok('each of them asks for a scene that exists', Object.values(list).every((v) => scenes.includes(v[0])), [scenes, Object.entries(list).filter(([, v]) => !scenes.includes(v[0]))]);
  ok('none of them belongs to another team', !Object.keys(list).some((p) => /^jarvis\/|^renaissance\/(trading|planner|agency|livechart|more|second-brain)\.html$|^agency\/(f|demos|launch)\//.test(p)));
  ok('his word first: the scenes are not even fetched when he says "hold still", and never before the page is up; a hidden tab sleeps; the line is deferred', /if \(quiet\) \{[^}]*\}[^}]*\}[^}]*return; \}/.test(first) && first.indexOf('if (quiet)') < first.indexOf("createElement('script')") && /addEventListener\('load', soon\)/.test(first) && first.length < 8000 && /visibilitychange/.test(src) && Object.keys(list).every((p) => /alive\.js\?v=\w+"[^>]* defer><\/script>/.test(fs.readFileSync(path.join(WEB, p), 'utf8'))));
  ok('nothing in it follows the phone\'s tilt or the scroll', !/deviceorientation|devicemotion|scrollY|scrollTop|pageYOffset/.test(src));
  const T = fs.mkdtempSync(path.join(os.tmpdir(), 'alive-')); fs.mkdirSync(path.join(T, 'nq')); const f = path.join(T, 'nq/week.html'); fs.writeFileSync(f, '<!doctype html><html><head><meta charset="utf-8"></head><body>x</body></html>');
  const miss = py('--check', T)[0]; py('--apply', T); const once = fs.readFileSync(f, 'utf8'); py('--apply', T); ok('a page written again gets its line back, a second run changes nothing', miss === 1 && /<script src="\.\.\/renaissance\/alive\.js\?v=\d+" data-scene="\w+" data-tone="ice" defer><\/script>\n<\/head>/.test(once) && fs.readFileSync(f, 'utf8') === once && py('--check', T)[0] === 0, once);
  if (!['map', 'still', 'phone'].some(run)) return end();

  /* ---- the browser ---- */
  const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.webm': 'video/webm' };
  const srv = http.createServer((q, r) => { let p = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); if (p.endsWith('/')) p += 'index.html'; fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); return r.end(); } const t = TYPE[path.extname(p)] || 'application/octet-stream', m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''); if (m) { const a = +m[1], b = m[2] ? +m[2] : d.length - 1; r.writeHead(206, { 'Content-Type': t, 'Content-Range': `bytes ${a}-${b}/${d.length}` }); return r.end(d.subarray(a, b + 1)); } r.writeHead(200, { 'Content-Type': t, 'Accept-Ranges': 'bytes' }); r.end(d); }); });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const U = `http://127.0.0.1:${srv.address().port}/`;
  const rooms = JSON.parse(/\/\*ROOMS\*\/([\s\S]*?)\/\*END ROOMS\*\//.exec(fs.readFileSync(path.join(WEB, 'renaissance/rooms.js'), 'utf8'))[1]), seen = new Set(['renaissance/home.html']), MAP = ['renaissance/home.html'];
  for (const r of rooms) for (const i of r.items) { const u = new URL(i.href, 'http://x/renaissance/'), k = (u.pathname + u.search).slice(1); if (!seen.has(k)) { seen.add(k); MAP.push(k); } }
  const file = (u) => { const p = u.split('?')[0]; return !p || p.endsWith('/') ? p + 'index.html' : p; }, [pi, pn] = (arg('part') || '1/1').split('/').map(Number), cut = (L) => L.filter((u) => !arg('only') || new RegExp(arg('only')).test(u)).filter((u, i) => i % pn === pi - 1);
  const inMap = new Set(MAP.map(file)), more = A.includes('--more') ? Object.keys(list).filter((p) => !inMap.has(p)) : [], tagged = MAP.filter((u) => list[file(u)]);
  const open = () => require('playwright').chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), OUT = {};
  /** share of pixels that changed between two pictures */
  const diff = (calc, x, y) => calc.evaluate(async ([p, q]) => { const im = async (s) => createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), px = (i) => { const c = new OffscreenCanvas(i.width, i.height).getContext('2d'); c.drawImage(i, 0, 0); return c.getImageData(0, 0, i.width, i.height).data; }, a = px(await im(p)), b2 = px(await im(q)); let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.max(Math.abs(a[i] - b2[i]), Math.abs(a[i + 1] - b2[i + 1]), Math.abs(a[i + 2] - b2[i + 2])) > 8) n++; return n / (a.length / 4) * 100; }, [x.toString('base64'), y.toString('base64')]);
  /** one pass over pages: wants = the picture should change (true) or hold (false); tries again up to three times (a page that was still loading) */
  const pass = async (L, w, h, still) => {
    const R = [], Q = [...L];
    await Promise.all([0, 1, 2, 3].map(async () => { const b = await open(), own = await b.newContext(), calc = await own.newPage();      // a browser each: one draws all its 3D pages on one core
     for (let u; (u = Q.shift()) !== undefined;) {
      const x = await b.newContext({ viewport: { width: w, height: h }, reducedMotion: 'reduce', serviceWorkers: 'block', isMobile: w < 600, hasTouch: w < 600 }), r = { u, d: -1, err: [] }; R.push(r);
      await x.route(/^(?!http:\/\/127\.0\.0\.1|data:|blob:)/, (q) => q.abort()); if (still) await x.addInitScript(() => { try { localStorage.setItem('oly.motion', 'still'); } catch (e) { /* none */ } });
      const p = await x.newPage(); p.on('pageerror', (e) => { if (!/serviceWorker/i.test(String(e))) r.err.push(String(e).slice(0, 160)); });      // blocked on purpose here
      try {
        await p.goto(U + u + (/\?/.test(u) ? '&' : '?') + 'intro=0', { waitUntil: 'load', timeout: 45000 }); await p.waitForTimeout(still ? 3500 : 3000);
        for (let k = 0; k < 4; k++) { const a = await p.screenshot({ timeout: 30000 }); await p.waitForTimeout(1200); const c2 = await p.screenshot({ timeout: 30000 }); r.d = +(await diff(calc, a, c2)).toFixed(3); if (still ? r.d <= STILL : r.d >= (w < 600 ? MOVES_PHONE : MOVES)) break; await p.waitForTimeout(1500); }
        Object.assign(r, await p.evaluate(() => ({ side: document.documentElement.scrollWidth - innerWidth, alive: document.documentElement.dataset.alive || '', why: (window.OlyAlive || {}).why || '', canvas: !!document.getElementById('oly-alive') })));
      } catch (e) { r.err.push(String(e).slice(0, 160)); }
      await x.close(); process.stderr.write(r.err.length ? 'x' : '.');
     } await b.close(); })); process.stderr.write('\n');
    return R.sort((p, q) => L.indexOf(p.u) - L.indexOf(q.u));
  };
  const say = (R) => R.map((r) => `${r.u} ${r.d}`);
  if (run('map')) {
    const L = cut([...MAP, ...more]), R = OUT.map = await pass(L, 1280, 800, false), slow = R.filter((r) => r.d < MOVES);
    ok(`the computer says "reduce": ${R.length - slow.length} of ${R.length} pages change by themselves, the others stand here with the reason`, R.length > 0 && slow.every((r) => WHY[r.u]), say(slow.filter((r) => !WHY[r.u]))); slow.forEach((r) => console.log('     still: ' + r.u + ' ' + r.d + '%  ' + (WHY[r.u] || '')));
    ok('no page error', !R.some((r) => r.err.length || r.why), R.filter((r) => r.err.length || r.why).map((r) => [r.u, r.err, r.why])); ok('no sideways scroll at 1280', !R.some((r) => r.side > 0), R.filter((r) => r.side > 0).map((r) => [r.u, r.side]));
    ok('alive.js runs on every page that carries it', R.filter((r) => list[file(r.u)]).every((r) => /field|edges/.test(r.alive) && r.canvas), R.filter((r) => list[file(r.u)] && !/field|edges/.test(r.alive)).map((r) => [r.u, r.alive]));
  }
  if (run('still')) {
    const L = cut([...MAP, ...more]), R = OUT.still = await pass(L, 1280, 800, true), mv = R.filter((r) => r.d > STILL), mine = mv.filter((r) => list[file(r.u)]);
    ok(`he says "hold still": ${R.length - mv.length} of ${R.length} pages do, the others stand here with the reason`, mv.every((r) => WHY_STILL[r.u]), say(mv.filter((r) => !WHY_STILL[r.u]))); mv.forEach((r) => console.log('     moves: ' + r.u + ' ' + r.d + '%  ' + (WHY_STILL[r.u] || '')));
    ok('alive.js builds nothing then', R.every((r) => !r.canvas && (!list[file(r.u)] || r.alive === 'still')) && !mine.some((r) => r.canvas), R.filter((r) => r.canvas).map((r) => r.u)); ok('no page error while still', !R.some((r) => r.err.length), R.filter((r) => r.err.length).map((r) => [r.u, r.err]));
  }
  if (run('phone')) {
    const L = cut([...tagged, ...more]), R = OUT.phone = await pass(L, 402, 874, false), slow = R.filter((r) => r.d < MOVES_PHONE);
    ok(`on the phone ${R.length - slow.length} of ${R.length} of the pages that stood still move`, R.length > 0 && !slow.length, say(slow)); ok('no sideways scroll on the phone', !R.some((r) => r.side > 0), R.filter((r) => r.side > 0).map((r) => [r.u, r.side])); ok('no page error on the phone', !R.some((r) => r.err.length || r.why), R.filter((r) => r.err.length || r.why).map((r) => [r.u, r.err, r.why]));
  }
  if (arg('list')) fs.writeFileSync(arg('list'), JSON.stringify(OUT, null, 1));
  srv.close(); end();
})();
