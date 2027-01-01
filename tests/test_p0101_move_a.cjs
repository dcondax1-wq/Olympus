// FOUR MAIN PAGES LIVE BY THEMSELVES (owner 2027-01-01: "Nothing really moves unless I make it move", "Move every page"): Trading, Planner, Agency, Live chart.
//   node tests/test_p0101_move_a.cjs [trading planner ...]          ~50 s
// The computer says "reduce" (his PC does). Nobody touches anything: the hero must change clearly between pictures, on the phone and on the wide screen, in light and dark; with
// localStorage oly.motion = 'still' nothing on the page changes; words and layout stand in both; no page errors; in the background it stops drawing.
const fs = require('fs'), path = require('path'), http = require('http'), { chromium } = require('playwright');
const WEB = path.resolve(__dirname, '../tools/web_public'), GAP = 1200; let good = 0, bad = 0;
const ok = (name, yes, info) => { yes ? good++ : bad++; console.log((yes ? 'ok   ' : 'FAIL ') + name + (yes ? '' : '  ' + JSON.stringify(info === undefined ? '' : info).slice(0, 700))); };
const TYPE = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.mp4': 'video/mp4' };
/** the picture of each page: what must live (% of its pixels that differ by more than 8 of 255 after 1.2 s, the best of three pairs), and the words that must stand */
const PAGES = {
  trading: { hero: '.hs-hero', least: 0.8, words: '.hs-say, .hs-top, .tr-ax, .hs-next .tx, #alive h2' },
  planner: { hero: '.hs-hero', least: 0.4, words: '.dw-say, .wc-head, .wc-dnav, .dw-days' },
  agency: { hero: '.hs-hero, .ag-hero, main section', least: 0.4, words: 'h1, h2' },
  livechart: { hero: '#gl', least: 0.5, words: '#head, #when, #said, #atlas' },
};
const ONLY = process.argv.slice(2).filter((a) => PAGES[a]), RUN = Object.keys(PAGES).filter((k) => !ONLY.length || ONLY.includes(k));
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); return r.end(); } const H = { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream', 'Accept-Ranges': 'bytes' }, m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''); if (m) { const a = +m[1], z = m[2] ? +m[2] : d.length - 1; r.writeHead(206, { ...H, 'Content-Range': `bytes ${a}-${z}/${d.length}` }); return r.end(d.subarray(a, z + 1)); } r.writeHead(200, H); r.end(d); }); });
  await new Promise((r) => srv.listen(0, '127.0.0.1', r)); const U = `http://127.0.0.1:${srv.address().port}/renaissance/`;
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const lab = await (await b.newContext()).newPage();      // compares two pictures; a page of its own, so the measured page does nothing extra
  const diff = (A, B) => lab.evaluate(async ([a, z]) => { const px = async (s) => { const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()), c = new OffscreenCanvas(im.width, im.height), x = c.getContext('2d'); x.drawImage(im, 0, 0); return x.getImageData(0, 0, im.width, im.height).data; }; const p = await px(a), q = await px(z); let any = 0, far = 0; for (let i = 0; i < p.length; i += 4) { const d = Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2])); if (d) any++; if (d > 8) far++; } return [any, far].map((n) => +(n * 400 / p.length).toFixed(3)); }, [A, B].map((s) => s.toString('base64')));
  const VIEW = { phone: { viewport: { width: 402, height: 874 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true }, wide: { viewport: { width: 1280, height: 800 } } };
  async function look(name, view, scheme, still) {
    const P = PAGES[name], x = await b.newContext({ ...VIEW[view], reducedMotion: 'reduce', serviceWorkers: 'block', timezoneId: 'America/New_York' }); await x.route(/^(?!http:\/\/127\.0\.0\.1)/, (r) => r.abort());
    await x.addInitScript(([s, t]) => { try { if (s) localStorage.setItem('oly.motion', 'still'); localStorage.setItem('ren.theme', t); localStorage.setItem('olympus.desk.hint', '1'); /* the chart's first-visit hint leaves by itself: that is not life */ } catch (e) { /* none */ }
      const R = window.requestAnimationFrame.bind(window); window.__raf = 0; window.requestAnimationFrame = (f) => R((n) => { window.__raf++; f(n); }); }, [still, scheme]);
    const p = await x.newPage(), err = []; p.on('pageerror', (e) => err.push(String(e).slice(0, 200)));
    await p.goto(`${U}${name}.html?intro=0`, { waitUntil: 'load' }); await p.waitForTimeout(5200);
    const box = await p.evaluate((q) => { const r = document.querySelector(q).getBoundingClientRect(), y = Math.max(0, r.top); return { x: 0, y, width: innerWidth, height: Math.min(innerHeight, r.bottom) - y }; }, P.hero);
    const stand = () => p.evaluate((q) => [...document.querySelectorAll(q)].filter((e) => e.offsetParent !== null || e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [e.textContent.replace(/\s+/g, ' ').replace(/\d{1,2}:\d\d( [AP]M)?/g, 'T').trim().slice(0, 90), Math.round(r.left * 2), Math.round(r.top * 2), Math.round(r.width * 2)].join('|'); }).join('\n'), P.words);
    const w0 = await stand(), S = []; for (let i = 0; i < (still ? 2 : 4); i++) { if (i) await p.waitForTimeout(GAP); S.push(await p.screenshot(still ? { animations: 'allow' } : { clip: box, animations: 'allow' })); } const w1 = await stand();
    const D = []; for (let i = 1; i < S.length; i++) D.push(await diff(S[i - 1], S[i]));
    // in the background (another tab in front): what asks for frames by itself stops
    let back = null; if (!still && view === 'phone') back = await p.evaluate(async () => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); await new Promise((k) => setTimeout(k, 500)); const a = window.__raf; await new Promise((k) => setTimeout(k, 800)); return window.__raf - a; });
    await x.close(); return { name, view, scheme, still, D, far: Math.max(...D.map((d) => d[1])), any: Math.max(...D.map((d) => d[0])), stand: w0 === w1 && w0.length > 10, w: [w0, w1], err, back };
  }
  const jobs = []; for (const n of RUN) { jobs.push([n, 'phone', 'dark', false], [n, 'wide', n === 'livechart' ? 'dark' : 'light', false], [n, 'phone', 'dark', true], [n, 'wide', n === 'livechart' ? 'dark' : 'light', true]); }
  const out = []; await Promise.all([0, 1, 2].map(async () => { for (let j; (j = jobs.shift());) { try { out.push(await look(...j)); } catch (e) { out.push({ name: j[0], view: j[1], scheme: j[2], still: j[3], D: [], far: -1, any: 99, err: [String(e).slice(0, 300)] }); } } }));
  for (const n of RUN) for (const r of out.filter((o) => o.name === n).sort((a, z) => a.still - z.still || a.view.localeCompare(z.view))) {
    const at = `${n}, ${r.view}, ${r.scheme}`;
    if (r.still) { ok(`${at}: he says "hold still" and it does`, r.any <= 0.02, r.D); ok(`${at}, still: no page errors`, !r.err.length, r.err); continue; }
    ok(`${at}: the picture lives by itself (${r.far} % of it clearly changed in 1.2 s)`, r.far >= PAGES[n].least, r.D); ok(`${at}: words and layout stand`, r.stand, r.w); ok(`${at}: no page errors`, !r.err.length, r.err);
    if (r.back != null) ok(`${at}: another tab in front, it stops drawing`, r.back <= 6, r.back);
  }
  await b.close(); srv.close(); console.log(`\n${good} ok, ${bad} failed`); process.exit(bad ? 1 : 0);
})();
