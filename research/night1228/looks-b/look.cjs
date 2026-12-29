// looks-b: photograph every hub and measure its labels. node look.cjs OUT [ids|all] [--v phone,ipad,mac,pc] [--t dark,light] [--open] [--wait ms]
// Faults: page errors, label on label, label on hint / sheet / top bar, label outside, text < 13 px, button text over 2 lines, nav rows, sideways scroll, card height share.
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '../../..'), WEB = path.join(ROOT, 'tools/web_public'), HUBS = path.join(WEB, 'renaissance/hubs');
const A = process.argv.slice(2), opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; };
const out = A[0], ids = (A[1] && !A[1].startsWith('--') && A[1] !== 'all') ? A[1].split(',') : fs.readdirSync(HUBS).filter((f) => f.endsWith('.html')).map((f) => f.slice(0, -5)).filter((h) => h !== 'giant');
const V = { phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true }, ipad: { viewport: { width: 820, height: 1180 }, isMobile: true, hasTouch: true }, mac: { viewport: { width: 1440, height: 900 } }, pc: { viewport: { width: 1920, height: 1080 } }, land: { viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true } };
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.webmanifest': 'application/json', '.woff2': 'font/woff2' };
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => { const f = path.join(WEB, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b); }); });
const MEAS = () => {
  const box = (e) => { const r = e.getBoundingClientRect(); return { l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height, k: (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 28) }; };
  const seen = (e) => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.display === 'none' || s.visibility === 'hidden') return false; o *= +s.opacity; } const r = e.getBoundingClientRect(); return o > 0.3 && r.width > 2 && r.height > 2; };
  const hit = (a, b, m = 0) => a.l < b.r - 1 + m && a.r > b.l + 1 - m && a.t < b.b - 1 + m && a.b > b.t + 1 - m;
  const inner = (e) => (e.matches('.hub-tag') && e.firstElementChild ? e.firstElementChild : e);
  const tags = [...document.querySelectorAll('.hub-tags > *:not(.hub-sel, .hub-leads)')].filter((e) => seen(inner(e))).map((e) => box(inner(e)));
  const f = [];
  for (let i = 0; i < tags.length; i++) for (let j = 0; j < i; j++) if (hit(tags[i], tags[j])) f.push('labels touch: ' + tags[i].k + ' x ' + tags[j].k);
  const keep = [['hint', '.hub-hint'], ['card', '.hub-card'], ['back', '.hub-back'], ['theme', '.thm-slot'], ['where', '.hub-where'], ['Labels', '.fk-lab']];
  for (const [n, s] of keep) for (const e of document.querySelectorAll(s)) if (seen(e)) for (const t of tags) if (hit(t, box(e))) f.push('label on ' + n + ': ' + t.k);
  const jh = document.getElementById('jarvis-any'), jb = jh && !jh.hasAttribute('data-away') && jh.shadowRoot && jh.shadowRoot.querySelector('.b'); if (jb) for (const t of tags) if (hit(t, box(jb))) f.push('label on JARVIS: ' + t.k);
  for (const t of tags) if (t.l < 8 || t.r > innerWidth - 8 || t.t < 0) f.push('label off the edge: ' + t.k);
  const small = new Set(); for (const e of document.querySelectorAll('body *')) { if (!seen(e) || ![...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim())) continue; if (parseFloat(getComputedStyle(e).fontSize) < 12.9 && !e.closest('svg')) small.add(e.className + ':' + e.textContent.trim().slice(0, 14)); }
  if (small.size) f.push('small text: ' + [...small].slice(0, 3));
  for (const e of document.querySelectorAll('.hub-nav a span')) if (seen(e) && box(e).h > 34) f.push('nav 3 lines: ' + box(e).k);
  for (const e of document.querySelectorAll('.hub-card button, .hub-card a, .hub-top a, .hub-top button, .hub-sheet > button')) if (seen(e)) { const b = box(e); if ((b.h < 43.5 || b.w < 43.5) && !e.matches('.hub-right')) f.push('small tap ' + Math.round(b.w) + 'x' + Math.round(b.h) + ': ' + (b.k || e.className)); }
  if (document.documentElement.scrollWidth > innerWidth) f.push('sideways scroll');
  const c = document.querySelector('.hub-card'), cb = c && box(c);
  return { f, tags: tags.length, card: cb ? Math.round(cb.h / innerHeight * 100) : 0, tier: window.OlyPerf && OlyPerf.tier, info: window.HUB && HUB.info ? HUB.info() : null, fresh: (document.querySelector('.hub-fresh') || {}).textContent };
};
(async () => {
  await new Promise((k) => srv.listen(0, k)); const base = 'http://127.0.0.1:' + srv.address().port + '/';
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const jobs = []; for (const v of opt('v', 'phone').split(',')) for (const t of opt('t', 'dark').split(',')) for (const h of ids) jobs.push([h, v, t]);
  const rep = {}; let bad = 0;
  const work = async () => { for (let j; (j = jobs.shift());) { const [h, v, t] = j, c = await b.newContext({ ...V[v], deviceScaleFactor: 1 }); await c.addInitScript((t) => { try { localStorage.setItem('ren.theme', t); } catch (e) { /* */ } }, t);
    const p = await c.newPage(), er = []; p.on('console', (m) => { if (/frame fn threw|TypeError|ReferenceError/.test(m.text())) er.push(m.text().slice(0, 200)); }); p.on('pageerror', (e) => er.push(String(e).slice(0, 160)));
    let r; try { await p.goto(base + 'renaissance/hubs/' + h + '.html?tier=full&oly-tier=full', { waitUntil: 'load' }); await p.waitForFunction('window.HUB ? HUB.ready : document.readyState === "complete"', null, { timeout: 40000 }).catch(() => er.push('never ready'));
      await p.waitForTimeout(+opt('wait', 4000)); if (A.includes('--open')) { await p.click('.hub-more', { timeout: 2000 }).catch(() => {}); await p.waitForTimeout(900); }
      r = await p.evaluate(MEAS); await p.screenshot({ path: path.join(out, h + '-' + v + '-' + t + '.jpg'), type: 'jpeg', quality: 82, timeout: 60000 }); } catch (e) { r = { f: ['crash ' + String(e).slice(0, 120)] }; }
    r.f.push(...er.map((x) => 'ERR ' + x)); rep[h + '-' + v + '-' + t] = r; if (r.f.length) bad++; console.log((r.f.length ? 'BAD ' : 'ok  ') + h + ' ' + v + ' ' + t + ' card ' + r.card + '% tags ' + r.tags + (r.info ? ' calls ' + r.info.calls + ' tris ' + r.info.tris : '') + (r.f.length ? '\n     ' + r.f.slice(0, 8).join('\n     ') : '')); await c.close(); } };
  await Promise.all(Array.from({ length: +opt('n', 5) }, work)); fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(rep, null, 1)); await b.close(); srv.close(); console.log(bad + ' pages with a fault');
})();
