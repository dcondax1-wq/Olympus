/* Accessibility sweep of every page in renaissance/rooms.js (the pages the owner can reach), dark and light, phone and desktop.
 *   NODE_PATH=$(npm root -g) node tools/a11y/rooms_sweep.cjs [--only money.html,nq/] [--out file.json] [--phone] [--jobs 3]
 * Local files only, no network. Reduced motion on. Rules: axe-core (WCAG 2.1 AA) + ours: text 13 px, taps 44 px, inputs 16 px,
 * focus ring on every control reached by Tab, no sideways scroll, nothing still moving, no console error. */
'use strict';
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const WEB = path.join(__dirname, '..', 'web_public');
const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i < 0 ? d : (process.argv[i + 1] || true); };
const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', webmanifest: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2', wasm: 'application/wasm', mp4: 'video/mp4' };

function rooms() {
  const src = fs.readFileSync(path.join(WEB, 'renaissance', 'rooms.js'), 'utf8');
  const list = JSON.parse(src.split('/*ROOMS*/')[1].split('/*END ROOMS*/')[0]);
  const out = new Set(['renaissance/home.html']);
  list.forEach(r => r.items.forEach(i => out.add(path.posix.normalize('renaissance/' + i.href))));
  return [...out];
}
function serve() {
  const s = http.createServer((q, r) => {
    let f = path.join(WEB, decodeURIComponent(q.url.split(/[?#]/)[0]));
    if (!f.startsWith(WEB)) { r.writeHead(403); return r.end(); }
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
    if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': (TYPES[f.split('.').pop()] || 'application/octet-stream') + (/\.(html|js|css|json)$/.test(f) ? '; charset=utf-8' : '') });
    fs.createReadStream(f).pipe(r);
  });
  return new Promise(ok => s.listen(0, '127.0.0.1', () => ok(s)));
}
/* runs in the page */
function own(phone) {
  window.__olyStill3dOk = true;
  const A = window.__olyA11y, out = [];
  const clipped = el => { const s = getComputedStyle(el); return s.clip !== 'auto' && s.position === 'absolute' || s.clipPath === 'inset(50%)'; };
  const res = A.run({ layout: true, vw: innerWidth, motion: true, color: true }).rules;
  // a small chip whose ::before / ::after stretches past it is tappable on that bigger box
  const grown = x => { let el; try { el = document.querySelector(x.sel); } catch (e) { return false; } if (!el) return false; const r = el.getBoundingClientRect();
    return ['::before', '::after'].some(p => { const s = getComputedStyle(el, p); if (s.content === 'none' || s.position !== 'absolute') return false; const v = k => Math.max(0, -parseFloat(s[k]) || 0); return r.height + v('top') + v('bottom') >= 43.5 && r.width + v('left') + v('right') >= 43.5; }); };
  if (phone) (res['tap-target'] || []).filter(x => !grown(x)).forEach(x => out.push({ rule: 'tap', ...x }));
  ['h-scroll', 'motion', 'color-only', 'bottom-bar', 'truncated'].forEach(k => (res[k] || []).forEach(x => out.push({ rule: k, ...x })));
  document.querySelectorAll('body *').forEach(el => {
    if (/^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(el.tagName) || el.closest('svg') || !A.vis(el) || clipped(el)) return;
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.nodeValue).join('').replace(/\s+/g, ' ').trim();
    const fs = parseFloat(getComputedStyle(el).fontSize);
    if (own.length > 1 && /[A-Za-z0-9]/.test(own) && fs < 12.95) out.push({ rule: 'text', sel: A.sel(el), text: own.slice(0, 50), detail: fs.toFixed(1) + 'px' });
    if (phone && el.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=submit]):not([type=color]):not([type=file]),select,textarea') && fs < 16)
      out.push({ rule: 'input', sel: A.sel(el), text: el.placeholder || '', detail: fs + 'px' });
  });
  return out;
}
/* focus ring: keyboard focus on every control, compare the paint-relevant styles */
function focusRing() {
  const A = window.__olyA11y, out = [], seen = new Set();
  const st = e => { let r = ''; for (const p of [null, '::before', '::after']) { const s = getComputedStyle(e, p); r += [s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0 ? s.outlineStyle + s.outlineWidth + s.outlineColor : '', s.boxShadow, s.borderColor, s.backgroundColor, s.textDecorationLine].join('|'); } return r; };
  const all = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex="0"]')].filter(e => A.vis(e) && !e.disabled).slice(0, 400);
  const css = document.createElement('style'); css.textContent = '*,*::before,*::after{transition:none!important}'; document.head.append(css);
  for (const e of all) {
    const k = A.sel(e); if (seen.has(k)) continue; seen.add(k);
    const wrap = e.closest('label') || e.parentElement, off = st(e) + st(wrap);
    e.focus({ focusVisible: true, preventScroll: true });
    if (document.activeElement === e && st(e) + st(wrap) === off) out.push({ rule: 'focus', sel: k, text: (e.getAttribute('aria-label') || e.innerText || '').trim().slice(0, 40), detail: 'no visible focus' });
    e.blur();
  }
  css.remove(); return out;
}
/* text on gradients, glass and pictures: axe cannot tell, so measure the pixels behind it (text made invisible, one full-page picture) */
async function pixels(p, helper) {
  const list = await p.evaluate(() => {
    const A = window.__olyA11y, out = [], els = window.__a11yEls = [], cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    const rgb = (c, fl) => { cv.clearRect(0, 0, 1, 1); cv.filter = fl.length ? fl.join(' ') : 'none'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
    document.querySelectorAll('nav.oc-tabbar,.jarvis-orb,#jm-orb').forEach(e => { e.style.visibility = 'hidden'; });
    for (const el of document.querySelectorAll('body *')) {
      if (/^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(el.tagName) || el.closest('svg,[aria-hidden=true],:disabled') || !A.vis(el)) continue;
      const t = [...el.childNodes].filter(n => n.nodeType === 3 && n.nodeValue.trim()); if (!t.length || !/[A-Za-z0-9]/.test(t.map(n => n.nodeValue).join(''))) continue;
      let fixed = false, op = 1; const fl = []; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const s = getComputedStyle(e); op *= +s.opacity; if (s.position === 'fixed') fixed = true; if (s.filter !== 'none' && !/blur|url/.test(s.filter)) fl.push(s.filter); }
      if (op < .05) continue;
      const g = document.createRange(); g.selectNodeContents(t[0]); const r = g.getBoundingClientRect(), s = getComputedStyle(el);
      const mid = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
      if (r.top >= 0 && r.bottom <= innerHeight && mid && !el.contains(mid) && !mid.contains(el)) continue;   // covered by something else
      if (r.width < 4 || r.height < 6 || r.left < 0 || r.right > innerWidth || (fixed && r.bottom > innerHeight)) continue;
      const fs = parseFloat(s.fontSize), c = rgb(s.webkitTextFillColor || s.color, fl);   // a page inverted for light mode: its text colour goes through the same filter
      if (c[3] < .1 || s.webkitTextStrokeWidth !== '0px' || s.backgroundClip === 'text') continue; c[3] *= op;
      els.push(t[0]); out.push({ i: els.length - 1, sel: A.sel(el), text: t[0].nodeValue.trim().slice(0, 50), c, need: fs >= 24 || (fs >= 18.66 && +s.fontWeight >= 700) ? 3 : 4.5, box: [r.left + scrollX, r.top + scrollY, r.width, r.height].map(Math.round) });
    }
    const st = document.createElement('style'); st.id = 'a11y-ghost'; st.textContent = '*,*::before,*::after{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important;transition:none!important;caret-color:transparent!important}'; document.head.append(st);
    return out;
  });
  // one picture per screenful: a single tall picture of a page with a filter comes back black past the texture limit
  const vh = p.viewportSize().height, out = [];
  for (const [y, part] of Object.entries(list.reduce((m, n) => { const k = Math.floor(n.box[1] / (vh / 2)); (m[k] = m[k] || []).push(n); return m; }, {}))) {
    await p.evaluate(y => { scrollTo({ top: y, behavior: 'instant' }); }, Math.max(0, y * vh / 2 - vh / 4));
    if (+y > 1) await p.evaluate(() => { if (window.__a11yHid) return; window.__a11yHid = 1; for (const e of document.querySelectorAll('body *')) { const s = getComputedStyle(e); if ((s.position === 'fixed' || s.position === 'sticky') && +s.zIndex > 0) e.style.setProperty('visibility', 'hidden', 'important'); } });
    await p.waitForTimeout(120);
    // where each text is NOW: a page that loads as it scrolls has moved it
    const now = await p.evaluate(ids => ids.map(i => { const n = window.__a11yEls[i]; if (!n.isConnected || !window.__olyA11y.vis(n.parentElement)) return null; const g = document.createRange(); g.selectNodeContents(n); const r = g.getBoundingClientRect();
      const m = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return m && (n.parentElement.contains(m) || m.contains(n.parentElement)) ? [r.left, r.top, r.width, r.height].map(Math.round) : null; }), part.map(n => n.i));
    const png = (await p.screenshot({ scale: 'css' })).toString('base64');
    out.push(...await judge(helper, part.map((n, k) => ({ ...n, box: now[k] })).filter(n => n.box && n.box[0] >= 0 && n.box[2] > 3 && n.box[3] > 5), png));
  }
  return out;
}
function judge(helper, list, png) {
  return helper.evaluate(async ([list, png]) => {
    const im = new Image(); im.src = 'data:image/png;base64,' + png; await im.decode();
    const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0);
    const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }, L = (r, g, b) => .2126 * f(r) + .7152 * f(g) + .0722 * f(b), out = [];
    for (const n of list) {
      const [X, Y, W, H] = n.box; if (Y < 0 || X + W > im.width || Y + H > im.height) continue;
      const d = x.getImageData(X, Y, W, H).data, rs = [];
      for (let i = 0; i < d.length; i += 4 * 3) { const a = n.c[3], mix = k => n.c[k] * a + d[i + k] * (1 - a), A = L(mix(0), mix(1), mix(2)), B = L(d[i], d[i + 1], d[i + 2]); rs.push((Math.max(A, B) + .05) / (Math.min(A, B) + .05)); }
      rs.sort((a, b) => a - b); const w = rs[Math.floor(rs.length * .15)];   // the hard 15 %
      if (w < n.need - .05) out.push({ rule: 'pixel-contrast', sel: n.sel, text: n.text, detail: w.toFixed(2) + ':1, need ' + n.need + ' rgba(' + n.c.map(v => +v.toFixed(2)).join(',') + ')' });
    }
    return out;
  }, [list, png]);
}
async function check(browser, origin, page0, vp, theme) {
  const phone = vp[0] < 600;
  const ctx = await browser.newContext({ viewport: { width: vp[0], height: vp[1] }, isMobile: phone, hasTouch: phone, reducedMotion: 'reduce', colorScheme: theme, serviceWorkers: 'block' });
  await ctx.addInitScript(t => { try { localStorage.setItem('ren.theme', t); } catch (e) { /* */ } }, theme);
  await ctx.route(u => u.hostname !== '127.0.0.1', r => r.abort());
  const p = await ctx.newPage(), out = [], errs = [];
  p.on('pageerror', e => errs.push(String(e).slice(0, 200)));
  try {
    await p.goto(origin + '/' + page0, { waitUntil: 'load', timeout: 40000 });
    await p.waitForTimeout(2500);
    await p.addScriptTag({ path: path.join(__dirname, 'rules.js') });
    if (arg('open')) { await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = true; })); await p.waitForTimeout(900); }
    out.push(...await p.evaluate(own, phone));
    await p.addScriptTag({ path: path.join(__dirname, 'axe.min.js') });
    const ax = await p.evaluate(() => axe.run({ include: [['html']], exclude: [['iframe']] }, { iframes: false, resultTypes: ['violations'], runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'best-practice'], rules: { region: { enabled: false }, 'target-size': { enabled: false } } })
      .then(r => r.violations.flatMap(v => v.nodes.map(n => { const d = (n.any[0] || {}).data || {}; return { rule: 'axe:' + v.id, sel: n.target.join(' '), text: n.html.slice(0, 160), detail: d.fgColor ? `${d.fgColor} on ${d.bgColor} = ${d.contrastRatio}, ${d.fontSize}` : v.help }; }))));
    out.push(...ax);
    out.push(...await p.evaluate(focusRing));
    if (!browser.helper) browser.helper = browser.newContext().then(c => c.newPage());
    out.push(...await pixels(p, await browser.helper));
  } catch (e) { out.push({ rule: 'crash', sel: '', text: '', detail: String(e).slice(0, 200) }); }
  errs.forEach(e => out.push({ rule: 'error', sel: '', text: '', detail: e }));
  await ctx.close();
  return out;
}
async function main() {
  const only = arg('only', ''), pages = only ? only.split(',') : rooms(), srv = await serve(), origin = 'http://127.0.0.1:' + srv.address().port;
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const jobs = [], all = {};
  // one visit per file: #views of one page share its markup
  for (const pg of pages) for (const vp of arg('phone') ? [[402, 874]] : [[402, 874], [1440, 900]]) for (const th of ['dark', 'light']) jobs.push([pg, vp, th]);
  const run = async () => { for (let j; (j = jobs.shift());) {
    const [pg, vp, th] = j, r = await check(browser, origin, pg, vp, th);
    for (const x of r) { const k = pg + '|' + x.rule + '|' + x.sel; const o = all[k] || (all[k] = { page: pg, ...x, in: [] }); if (!o.in.includes(vp[0] + th[0])) o.in.push(vp[0] + th[0]); }
  } };
  await Promise.all(Array.from({ length: +arg('jobs', 3) }, run));
  await browser.close(); srv.close();
  const list = Object.values(all), by = {};
  list.forEach(x => { by[x.rule] = (by[x.rule] || 0) + 1; });
  fs.writeFileSync(arg('out', 'a11y-rooms.json'), JSON.stringify({ pages: pages.length, counts: by, issues: list }, null, 1));
  console.log(pages.length + ' pages', JSON.stringify(by));
}
if (require.main === module) main().catch(e => { console.error(e); process.exit(1); });
module.exports = { rooms, serve };
