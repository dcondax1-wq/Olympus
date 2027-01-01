// THE SIRI PAGE (jarvis/shortcuts.html): the same promises as tests/test_jarvis_shortcuts.py part b, for a machine with only Node's Playwright.
//   node tests/commands_siri.cjs        (own server, about 10 s; needs NODE_PATH = the global modules folder when Playwright is global)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), M = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
let bad = 0;
const ok = (n, v, i) => { if (!v) bad++; console.log((v ? '[PASS] ' : '[FAIL] ') + n + (v ? '' : ' -> ' + JSON.stringify(i))); };
async function main() {
  const s = http.createServer((q, r) => {
    let f = path.join(WEB, decodeURIComponent(q.url.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html';
    fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': M[path.extname(f)] || 'application/octet-stream' }); r.end(e ? '' : b); });
  });
  await new Promise((k) => s.listen(0, '127.0.0.1', k));
  const B = 'http://127.0.0.1:' + s.address().port + '/', b = await chromium.launch(), errs = [];
  const open = async (hash, feed) => {
    const c = await b.newContext({ viewport: { width: 402, height: 874 }, isMobile: true, hasTouch: true, serviceWorkers: 'block' }), p = await c.newPage();
    p.on('pageerror', (e) => errs.push(String(e))); await c.route(/^https?:\/\/(?!127)/, (r) => r.abort());
    if (!feed) await c.route(/status_feed\.json/, (r) => r.fulfill({ status: 404, body: '' }));
    await p.goto(B + 'jarvis/shortcuts.html' + hash); await p.waitForFunction('window.SHORTCUTS && SHORTCUTS.ready'); return p;
  };
  const p = await open('', true), ask = await p.evaluate(() => SHORTCUTS.ask);          // one address for all: his words stand behind the #, the code of his own shortcut before them
  ok('his words stand behind the #: they never reach a server', ask.startsWith(B + 'renaissance/more.html#') && /#(?:k=[\w-]{6,40}&)?say=$/.test(ask), ask);
  const L = await p.$$eval('.sc-card', (l) => l.map((e) => e.dataset.link));
  ok('twelve sentences: eleven ask JARVIS, one opens NQ, all different', L.length === 12 && new Set(L).size === 12 && L.filter((u) => u.startsWith(ask) && u.length > ask.length).length === 11 && L.includes(B + 'nq/'), L);
  ok('the main one: three steps with one picture each, and the link', (await p.$$('#main ol.three > li')).length === 3 && (await p.$$('#main ol.three > li > svg.pic')).length === 3 && await p.textContent('#main .url') === ask);
  const A = await p.$$eval('a[href^="shortcuts:"]', (l) => l.map((a) => a.getAttribute('href')));
  ok("only Apple's own Shortcuts addresses", A.length > 12 && A.every((h) => /^shortcuts:\/\/(create-shortcut|run-shortcut\?name=[\w%-]+(&input=text&text=[\w.%-]+)?)$/.test(h)) && A.filter((h) => /name=JARVIS$/.test(h)).length === 1, A);
  const H = await p.$$eval('#house .rows li', (l) => l.map((e) => e.textContent));
  ok('the house table comes from the code that runs it', H.length >= 9 && H.some((x) => /Lights Off/.test(x) && /Control Home/.test(x)), H);
  const topic = JSON.parse(fs.readFileSync(path.join(WEB, 'status_feed.json'))).topic;
  ok('the status link is the one of status_feed.json', (await p.textContent('#sc-quiet .url')) === 'https://ntfy.sh/' + topic + '/json?poll=1&since=latest');
  await p.evaluate(() => document.querySelectorAll('details').forEach((d) => { d.open = true; }));
  for (const w of [402, 320, 1440]) {
    await p.setViewportSize({ width: w, height: 874 });
    const m = await p.evaluate(() => ({
      sw: document.documentElement.scrollWidth,
      small: [...document.querySelectorAll('main button, main a, summary')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 44; }).length,
      tiny: [...document.querySelectorAll('main p, main li, h2, summary')].filter((e) => e.getClientRects().length && parseFloat(getComputedStyle(e).fontSize) < 17).length }));
    ok(w + ' px: no sideways scroll, 44 px targets, 17 px text', m.sw <= w && !m.small && !m.tiny, m);
  }
  const t = (await p.innerText('main')).replace(/https?:\/\/\S+/g, ' ');
  ok('no account ids, no long dashes, no exclamation marks', !/mffu|eval_|\b\d{4,}\b/i.test(t) && !/[\u2013\u2014!]/.test(t));
  await p.click('#main button'); await p.waitForFunction(() => /^(Copied|Hold the link to copy)$/.test(document.querySelector('#main button').textContent)); ok('Copy says it copied, or marks the link', true);
  const q = await open('#house', false);
  ok('#house jumps to the table; without the status file it says so', await q.evaluate(() => scrollY > 300 && document.querySelector('#house details').open && Math.abs(document.querySelector('#house').getBoundingClientRect().top) < 400) && /not available on this copy/.test(await q.textContent('#sc-quiet')));
  ok('no page errors', !errs.length, errs);
  await b.close(); s.close(); console.log(bad ? 'siri page: ' + bad + ' FAILED' : 'siri page: all green'); process.exit(bad ? 1 : 0);
}
main().catch((e) => { console.error(e); process.exit(1); });
