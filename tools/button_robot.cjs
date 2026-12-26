// The browser half of tools/button_robot.py (wave 12-26): reads page paths on stdin, writes one JSON line per page. Never leaves 127.0.0.1.
//   node tools/button_robot.cjs press|offline http://127.0.0.1:PORT [--jobs=2] [--max=70] [--secs=60] [--wide] [--light] [--shots=folder]
const { chromium } = require('playwright');
const fs = require('fs');
const [mode, origin, ...rest] = process.argv.slice(2);
const opt = Object.fromEntries(rest.map((x) => x.replace(/^--/, '').split('=')).map(([k, v]) => [k, v === undefined ? true : v]));
const JOBS = +opt.jobs || 2, MAX = +opt.max || 70, SECS = +opt.secs || 60;
const SIZE = opt.wide ? { width: 1440, height: 900 } : { width: 402, height: 874 };
const pages = fs.readFileSync(0, 'utf8').split('\n').map((s) => s.trim()).filter(Boolean);
const NOISE = /Failed to load resource|net::ERR_|GPU stall|WebGL|GL_INVALID|swiftshader|software|status of 40[45]|blocked by CORS|ERR_FAILED|AudioContext|favicon/i;
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';

// in the page: a normal visitor (the old pages keep automated browsers), and a counter of everything a press can cause
const INIT = `(() => {
  try { Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false }); } catch (e) {}
  const R = window.__robot = { n: 0, noise: new Set(), hit: [], learn: true, log: (w) => R.hit.push(w) };
  const start = () => new MutationObserver((ms) => { for (const m of ms) { const t = m.target; if (m.attributeName === 'data-robot') continue; if (R.learn) R.noise.add(t); else if (!R.noise.has(t)) R.n++; } })
    .observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  start();
  const wrap = (o, k, w) => { const f = o && o[k]; if (typeof f === 'function') try { o[k] = function (...a) { R.log(w); return w === 'open' ? null : f.apply(this, a); }; } catch (e) {} };
  wrap(window, 'open', 'open'); wrap(Storage.prototype, 'setItem', 'storage'); wrap(Storage.prototype, 'removeItem', 'storage');
  wrap(window, 'scrollTo', 'scroll'); wrap(Element.prototype, 'scrollIntoView', 'scroll'); wrap(Element.prototype, 'scrollTo', 'scroll');
  wrap(history, 'pushState', 'history'); wrap(history, 'replaceState', 'history');
  wrap(HTMLMediaElement.prototype, 'play', 'media'); wrap(HTMLMediaElement.prototype, 'pause', 'media');
  R.draws = 0; for (const k of ['clearRect', 'fillRect', 'drawImage', 'stroke', 'fillText']) { const f = CanvasRenderingContext2D.prototype[k]; CanvasRenderingContext2D.prototype[k] = function (...a) { R.draws++; return f.apply(this, a); }; }
  if (navigator.clipboard) wrap(Clipboard.prototype, 'writeText', 'clipboard');
  if (window.speechSynthesis) wrap(SpeechSynthesis.prototype, 'speak', 'speech');
  navigator.share = () => { R.log('share'); return Promise.resolve(); };
  addEventListener('hashchange', () => R.log('hash')); document.addEventListener('focusin', (e) => R.log(e.target.matches && e.target.matches('input,textarea') ? 'field' : 'focus'));
})();`;
const LIST = `() => { const out = [], seen = new Map();
  const sel = 'button, [role=button], [role=tab], [role=switch], summary, a[href], input[type=checkbox], input[type=radio], input[type=button], input[type=submit], [onclick]';
  const walk = (root) => { for (const el of root.querySelectorAll('*')) { if (el.shadowRoot) walk(el.shadowRoot); if (!el.matches(sel)) continue;
    const b = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (b.width < 3 || b.height < 3 || cs.visibility === 'hidden' || cs.pointerEvents === 'none' || el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
    if (el.checkVisibility && !el.checkVisibility({ opacityProperty: true })) continue;
    const name = (el.getAttribute('aria-label') || el.innerText || el.value || el.title || '').replace(/\\s+/g, ' ').trim().slice(0, 50);
    const href = el.tagName === 'A' ? el.getAttribute('href') : '';
    let key = el.tagName + '|' + (el.id || '') + '|' + name.replace(/[\\d.,:%$+-]+/g, '#') + '|' + href; const k = (seen.get(key) || 0) + 1; seen.set(key, k); key += '|' + k;
    el.setAttribute('data-robot', key); out.push({ key, name, href, k, tag: el.tagName, cur: el.getAttribute('aria-selected') === 'true' || el.getAttribute('aria-pressed') === 'true' || el.getAttribute('aria-current') != null || /\\b(on|active|sel|current|is-on)\\b/.test(String(el.className)) }); } };
  walk(document); return out; }`;

async function context(br, swork) {
  const ctx = await br.newContext({ ignoreHTTPSErrors: true, viewport: SIZE, deviceScaleFactor: 1, isMobile: !opt.wide, hasTouch: !opt.wide, serviceWorkers: swork ? 'allow' : 'block', reducedMotion: 'reduce', colorScheme: opt.light ? 'light' : 'dark', ...(opt.wide ? {} : { userAgent: UA }) });
  await ctx.addInitScript(INIT);
  await ctx.addInitScript(`try { localStorage.setItem('jfx', 'low'); localStorage.setItem('oly.intro', 'off');${opt.light ? "localStorage.setItem('ren.theme','light');" : ''} } catch (e) {}`);
  return ctx;
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const cap = (p, ms, v) => Promise.race([p.catch(() => v), wait(ms).then(() => v)]);

async function press(br, page) {
  const rec = { page, pressed: 0, problems: [], links: [], dead: [], covered: [], note: '' }, bad = new Set(), t0 = Date.now();
  const ctx = await context(br, false), url = `${origin}/${page}`, here = new URL(url).pathname;
  const say = (x) => { if (!bad.has(x) && bad.size < 40) { bad.add(x); rec.problems.push(x); } };
  let last = 'opening the page', acts = 0, landed = here;
  await ctx.route('**/*', (r) => {
    const q = r.request(), u = new URL(q.url());
    if (u.origin !== origin) { acts++; return /^(data|blob):/.test(q.url()) ? r.continue() : r.abort(); }
    if (q.method() !== 'GET') { acts++; return r.abort(); }
    if (q.isNavigationRequest() && q.frame() === p.mainFrame() && last !== 'opening the page' && u.pathname !== landed) { rec.links.push(u.pathname + u.hash); acts++; return r.fulfill({ status: 204 }); }
    return r.continue();
  });
  const p = await ctx.newPage();
  p.on('pageerror', (e) => /allow-same-origin/.test(e.message) || say(`error after "${last}": ${String(e.message || e).split('\n')[0]}`));
  p.on('console', (m) => { if (m.type() === 'error' && !NOISE.test(m.text())) say(`console after "${last}": ${m.text().slice(0, 200)}`); });
  p.on('response', (r) => { acts += last !== 'opening the page' ? 1 : 0; if (r.status() >= 400 && r.url().startsWith(origin)) say(`missing file after "${last}": ${r.url().slice(origin.length)} (${r.status()})`); });
  p.on('dialog', (d) => { acts++; d.dismiss().catch(() => {}); });
  p.on('filechooser', () => { acts++; });
  p.on('download', () => { acts++; });
  try {
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await wait(3500);
    landed = new URL(p.url()).pathname;
    if (landed.replace(/index\.html$/, '') !== here.replace(/index\.html$/, '')) { rec.landed = landed.slice(1); rec.note = 'sends him to ' + rec.landed; if (!opt.follow) { rec.s = 0; await cap(ctx.close(), 5000); return rec; } }
    const settle = () => cap(p.evaluate('window.__robot.noise = new Set(); window.__robot.learn = true; window.__robot.draws = 0'), 3000).then(() => wait(1200)).then(() => cap(p.evaluate('window.__robot.busy = window.__robot.draws > 0'), 3000));
    await settle();
    const left = new Set(); let again = false;
    const reopen = async () => { last = 'opening the page'; await cap(p.goto(url, { waitUntil: 'domcontentloaded' }), 15000); await wait(2500); await settle(); };
    const done = new Set(), quiet = []; let stuck = 0, groups = {}; const hrefs = new Set();
    if (opt.shots) { fs.mkdirSync(opt.shots, { recursive: true }); await cap(p.screenshot({ path: `${opt.shots}/${page.replace(/\W+/g, '_')}.png` }), 9000); }
    while (rec.pressed < MAX && Date.now() - t0 < SECS * 1000) {
      const list = await cap(p.evaluate(`(${LIST})()`), 6000, null);
      if (!list) { say(`page stopped answering after "${last}"`); break; }
      rec.found = Math.max(rec.found || 0, list.length); for (const b of list) if (b.href && !/^(#|javascript:)/.test(b.href)) hrefs.add(b.href);
      const fresh = (b) => !done.has(b.key) && !(b.k > 3) && (b.tag !== 'A' || /^#|^javascript:|^$/.test(b.href)) && (groups[b.key.replace(/\|[^|]*$/, '')] || 0) < 3;
      const next = list.find((b) => fresh(b) && !/^(ask|talk to|open) jarvis/i.test(b.name)) || list.find(fresh);          // his orb opens a sheet over the page: last
      if (!next) { if (left.size && !again) { again = true; for (const k of left) done.delete(k); left.clear(); await reopen(); continue; } break; }
      done.add(next.key); const g = next.key.replace(/\|[^|]*$/, ''); groups[g] = (groups[g] || 0) + 1;
      last = next.name || next.key.split('|').slice(0, 2).join('#'); acts = 0;
      await cap(p.evaluate('(() => { const R = window.__robot; R.learn = false; R.n = 0; R.hit = []; R.draws = 0; R.y = scrollY; })()'), 3000);
      const el = p.locator(`[data-robot=${JSON.stringify(next.key)}]`).first();
      let ok = true;
      try { await el.click({ timeout: 1800 }); } catch (e) { ok = false; if (/intercepts pointer events/.test(e.message)) rec.covered.push(last); }
      if (!ok) {                                            // under an open sheet: close it and come back; still covered on a fresh page = he cannot press it
        groups[g]--; const cov = rec.covered.length && rec.covered[rec.covered.length - 1] === last;
        if (!again) { if (cov) rec.covered.pop(); left.add(next.key); }
        if (++stuck % 3 === 0) await cap(p.keyboard.press('Escape'), 1500);
        if (stuck > 5) { stuck = 0; await reopen(); }
        continue;
      }
      stuck = 0;
      rec.pressed++;
      await wait(260);
      const eff = await cap(p.evaluate('(() => { const R = window.__robot; return R ? R.n + R.hit.filter((x) => x !== "focus").length + (R.busy ? 0 : R.draws) + (Math.abs(scrollY - R.y) > 2 ? 1 : 0) : 9; })()'), 3000, 9);
      if (!eff && !acts && !next.cur && !(/^#./.test(next.href) && await cap(p.evaluate((h) => !!document.getElementById(h), next.href.slice(1)), 2000))) quiet.push({ key: next.key, name: last });
      if (rec.pressed % 12 === 0) await settle();
    }
    // a second look at the presses that did nothing (a slow answer is not a dead button)
    for (const q of quiet.slice(0, 14)) {
      await settle(); acts = 0; await cap(p.evaluate(`(${LIST})()`), 4000);
      await cap(p.evaluate('(() => { const R = window.__robot; R.learn = false; R.n = 0; R.hit = []; R.draws = 0; R.y = scrollY; })()'), 3000);
      const el = p.locator(`[data-robot=${JSON.stringify(q.key)}]`).first();
      if (!(await el.isVisible().catch(() => false))) continue;
      let ok = true; try { await el.click({ timeout: 1500 }); } catch (e) { ok = false; }
      if (!ok) continue;
      await wait(900);
      const eff = await cap(p.evaluate('(() => { const R = window.__robot; return R.n + R.hit.filter((x) => x !== "focus").length + (R.busy ? 0 : R.draws) + (Math.abs(scrollY - R.y) > 2 ? 1 : 0); })()'), 3000, 9);
      if (!eff && !acts && ![...bad].some((x) => x.includes(`"${q.name}"`))) { rec.dead.push(q.name); say(`button does nothing: "${q.name}" [${q.key.slice(0, 80)}]`); }
    }
    rec.hrefs = [...hrefs];
    const fit = await cap(p.evaluate('[document.documentElement.scrollWidth, innerWidth, (document.body.innerText || "").trim().length]'), 3000, null);
    if (fit && fit[0] > fit[1] + 1) say(`page is ${fit[0] - fit[1]} px wider than the screen`);
    if (fit && fit[2] < 30) say('page shows almost no words');
  } catch (e) { say('robot: ' + String(e.message).split('\n')[0].slice(0, 200)); }
  rec.links = [...new Set(rec.links)]; rec.covered = [...new Set(rec.covered)].slice(0, 20); rec.s = Math.round((Date.now() - t0) / 1000);
  rec.note = `${rec.pressed} pressed of ${rec.found || 0}, ${rec.s} s ${rec.note}`;
  await cap(ctx.close(), 5000); return rec;
}

async function offline(br, page) {
  const rec = { page, problems: [], missing: [], note: '' }, t0 = Date.now(), ctx = await context(br, true);
  await ctx.route((u) => u.origin !== origin, (r) => r.abort());
  const p = await ctx.newPage(), url = `${origin}/${page}`; let off = false;
  p.on('requestfailed', (r) => { if (off && r.url().startsWith(origin) && !/\?t=|&t=|live\.json|status_feed/.test(r.url())) rec.missing.push(r.url().slice(origin.length)); });
  const errs = []; p.on('pageerror', (e) => { if (off) errs.push(String(e.message).split('\n')[0]); });
  try {
    // like his phone: Home opened once (it installs the worker), then the page, once more with signal, then none
    await p.goto(`${origin}/renaissance/home.html`, { waitUntil: 'load', timeout: 30000 });
    if (!(await cap(p.evaluate('navigator.serviceWorker.ready.then(() => 1)'), 9000, 0))) rec.problems.push('Home did not install the offline worker');
    await wait(1200);
    await p.goto(url, { waitUntil: 'load', timeout: 30000 }).catch(() => {});
    await wait(3000);
    const words = await cap(p.evaluate('(document.body.innerText || "").trim().length'), 3000, 0);
    off = true; await ctx.setOffline(true); rec.missing = [];
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 });
    await wait(3000);
    const got = await cap(p.evaluate('[(document.body.innerText || "").trim().length, /can.t load right now|site is not answering/i.test(document.body.innerText)]'), 3000, [0, false]);
    if (got[1]) rec.problems.push('offline: shows "cannot load" though he opened it before');
    else if (got[0] < words * 0.4) rec.problems.push(`offline: only ${got[0]} of ${words} characters show`);
    for (const e of [...new Set(errs)].slice(0, 5)) rec.problems.push('offline error: ' + e.slice(0, 200));
    rec.missing = [...new Set(rec.missing)];
    const code = rec.missing.filter((x) => /\.(m?js|css|html)(\?|$)/.test(x));
    if (code.length) rec.problems.push(`offline: ${code.length} code file(s) not saved: ${code.slice(0, 4).join(', ')}`);
    rec.note = `${got[0]}/${words} characters, ${rec.missing.length} files missing`;
  } catch (e) { rec.problems.push('robot: ' + String(e.message).split('\n')[0].slice(0, 200)); }
  rec.s = Math.round((Date.now() - t0) / 1000); await cap(ctx.close(), 5000); return rec;
}

(async () => {
  const br = await chromium.launch({ args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--mute-audio', '--ignore-certificate-errors'] });
  const todo = [...pages], one = mode === 'offline' ? offline : press;
  await Promise.all(Array.from({ length: Math.min(JOBS, todo.length) }, async () => { for (let pg; (pg = todo.shift());) process.stdout.write(JSON.stringify(await one(br, pg)) + '\n'); }));
  await br.close(); process.exit(0);
})();
