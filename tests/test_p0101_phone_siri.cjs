// THE SIRI PAGE AND ITS RECIPES (jarvis/shortcuts.html + jarvis/apps60/recipes.js, team PHONE, 2027-01-01)
//   part 1  recipe(text) in plain node: what he says -> the one shortcut that does it, and the sentences that must do nothing at all
//   part 2  the page in Chromium at 402, 320 and 1440: three pictures, one copy / one new / one try, the recipes, what it cannot do, the folds and their links
//   NODE_PATH=$(npm root -g) node tests/test_p0101_phone_siri.cjs        (own server, under 60 s)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const WEB = path.join(__dirname, '..', 'tools', 'web_public'), J = path.join(WEB, 'jarvis'), M = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
let bad = 0, all = 0;
const ok = (n, v, i) => { all++; if (!v) bad++; console.log((v ? '[PASS] ' : '[FAIL] ') + n + (v ? '' : ' -> ' + JSON.stringify(i))); };

// what he says, the name of the shortcut, and the words that go into it
const YES = [
  ['low power on', 'Low Power On'], ['My battery is dying', 'Low Power On'], ['save battery', 'Low Power On'], ['Hey Jarvis, can you turn on low power mode please', 'Low Power On'], ['low power mode off', 'Low Power Off'],
  ['how much battery do I have left?', 'Battery Level'], ['what is my battery at', 'Battery Level'],
  ['airplane mode', 'Airplane On'], ['turn on airplane mode', 'Airplane On'], ['turn off airplane mode', 'Airplane Off'],
  ['turn the wifi off', 'WiFi Off'], ['Wi-Fi on', 'WiFi On'], ['turn off Bluetooth please', 'Bluetooth Off'], ['turn on bluetooth', 'Bluetooth On'], ['hotspot on', 'Hotspot On'],
  ['volume 50', 'Volume', '0.5'], ['set the volume to fifty percent', 'Volume', '0.5'], ['half volume', 'Volume', '0.5'], ['Turn it up', 'Volume', '0.8'], ['louder', 'Volume', '0.8'], ['turn it down', 'Volume', '0.3'], ['max volume', 'Volume', '1'],
  ['brightness to 100%', 'Brightness', '1'], ['make the screen brighter', 'Brightness', '0.9'], ['dim my screen', 'Brightness', '0.2'],
  ['silence my phone', 'Silent On'], ['silent mode off', 'Silent Off'],
  ['play it on the homepod', 'Speaker'], ['move the music to the kitchen speaker', 'Speaker'], ['put it back on my phone', 'Speaker Off'],
  ['lock my iphone', 'Lock Phone'], ['lock the screen', 'Lock Phone'],
  ['facetime nova', 'FaceTime Nova'], ['FaceTime Mom', 'FaceTime Mom'], ['call Nova on FaceTime', 'FaceTime Nova'],
  ['on my way', 'On My Way'], ["text her I'm on my way", 'On My Way'], ['send my ETA', 'On My Way'],
  ['timer 10 min', 'Phone Timer', '10'], ['set a 45 minute timer', 'Phone Timer', '45'], ['set a timer for an hour and a half', 'Phone Timer', '90'], ['set a timer for 1 hour and 20 minutes', 'Phone Timer', '80'], ['timer for half an hour', 'Phone Timer', '30'],
  ['cancel my alarm', 'Alarm Off'], ['turn off my alarm', 'Alarm Off'],
  ['take a pic', 'Take Photo'], ['take a picture of me', 'Selfie'], ['selfie', 'Selfie'], ['start a voice memo', 'Voice Memo'],
  ['log 16 ounces of water', 'Log Water', '16'], ['I had two glasses of water', 'Log Water', '16'], ['log 500 ml of water', 'Log Water', '17'], ['I weigh 181.4', 'Log Weight', '181.4'],
  ['start my workout', 'Workout'], ['im going to bed', 'Sleep On'], ['run my morning routine', 'Morning Routine'], ["I'm off work", 'Leaving Work'], ['I am leaving work', 'Leaving Work'],
];
// a question, a "don't", later, somebody by name, too little, a door, money, a trade: nothing
const NO = [
  'how do I save battery', 'why is my battery dying', 'is low power mode on', "don't turn on airplane mode", 'what is airplane mode', 'save battery tomorrow', 'remind me to take a selfie', 'wifi', 'sleep', 'volume', 'volume to 400', 'how loud is it',
  'facetime', 'facetime her', 'open facetime', 'text marcus I am on my way', 'tell mom im on my way', 'on my way to becoming rich', 'set a timer', 'timer for lunch', 'log water', 'i weigh too much',
  'take a photo of the chart', 'record a video', 'lock the front door', 'unlock my phone', 'unlock the front door', 'turn up the heat', 'i am leaving', 'the speaker was off',
  'start a trade', 'turn on the bots', 'start the bot', 'turn the volume of trades up', 'send her 50 dollars', 'pay her on my way', '', '   ',
];

async function words() {
  const { RECIPES, recipe } = await import(pathToFileURL(path.join(J, 'apps60', 'recipes.js')).href), { ROWS, parse } = await import(pathToFileURL(path.join(J, 'anywhere-house.js')).href);
  ok(`60 sentences or more: ${YES.length} that do something, ${NO.length} that do nothing`, YES.length + NO.length >= 60 && NO.length >= 20, [YES.length, NO.length]);
  let x = YES.map(([s, n, i]) => [s, recipe(s), n, i || '']).filter(([, r, n, i]) => !r || r.name !== n || r.input !== i).map(([s, r, n, i]) => [s, r && [r.name, r.input], [n, i]]); ok(`${YES.length} sentences find their shortcut, with the right number in it`, !x.length, x);
  x = NO.filter((s) => recipe(s) !== null); ok(`${NO.length} sentences find nothing`, !x.length, x);
  ok('nothing at all is no sentence', [null, undefined, 7, {}, 'a'.repeat(500)].every((v) => recipe(v) === null));
  x = RECIPES.flatMap((r) => r.say.filter((s) => (recipe(s) || {}).id !== r.id)); ok(`${RECIPES.length} recipes: every sentence the page tells him to say works`, RECIPES.length >= 25 && !x.length, x);
  ok('every name and id is there once', new Set(RECIPES.map((r) => r.name)).size === RECIPES.length && new Set(RECIPES.map((r) => r.id)).size === RECIPES.length);
  x = RECIPES.filter((r) => !(r.need && r.what && r.make.length && r.lines.length && /^(?:Add|Search for) .+\.$/.test(r.steps))).map((r) => r.id); ok('every recipe has its need, its actions, its picture and its steps', !x.length, x);
  x = RECIPES.filter((r) => r.pair && (RECIPES.find((y) => y.id === r.pair) || {}).pair !== r.id).map((r) => r.id); ok('on and off know each other', !x.length, x);
  x = ROWS.filter((r) => recipe(r.say)).map((r) => r.say).concat(RECIPES.flatMap((r) => r.say.filter((s) => parse(s, {})))); ok('the house and the recipes never want the same sentence', !x.length, x);
  x = YES.map(([s]) => recipe(s)).filter((r) => r && r.href !== 'shortcuts://run-shortcut?name=' + encodeURIComponent(r.name) + (r.input ? '&input=text&text=' + encodeURIComponent(r.input) : '')).map((r) => r.href); ok("only Apple's run address, with the name and the number", !x.length, x);
  x = YES.map(([s]) => recipe(s)).filter((r) => r && (/^Add /.test(r.add) || /\.$/.test(r.add) || !r.steps.includes(r.add))).map((r) => r.add); ok('add is the steps for the middle of a sentence', !x.length, x);
  const src = JSON.stringify(RECIPES.map((r) => [r.name, r.make, r.lines, r.steps, r.limit])); ok('no recipe pays, opens a door or touches a trade', !/\b(?:pay|apple cash|unlock|garage|door|trade|order|nq|mnq|flatten)\b/i.test(src));
  ok('"On My Way" shows the message first', /Show When Run on/.test(recipe('on my way').steps) && /send it yourself/.test(recipe('on my way').limit)); ok('FaceTime says that it rings at once', /rings at once/.test(recipe('facetime nova').limit));
  const raw = fs.readFileSync(path.join(J, 'apps60', 'recipes.js'), 'utf8'); ok('recipes.js is pure: no page, no storage, no network', !/\b(?:document|window|localStorage|fetch|navigator)\b\s*[.([]/.test(raw));
}

async function page() {
  const s = http.createServer((q, r) => { let f = path.join(WEB, decodeURIComponent(q.url.split(/[?#]/)[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': M[path.extname(f)] || 'application/octet-stream' }); r.end(e ? '' : b); }); });
  await new Promise((k) => s.listen(0, '127.0.0.1', k)); const B = 'http://127.0.0.1:' + s.address().port + '/', b = await chromium.launch(), errs = [], out = [];
  const open = async (hash, o = {}) => {
    const w = o.w || 402, c = await b.newContext({ viewport: { width: w, height: 874 }, isMobile: w < 900, hasTouch: w < 900, serviceWorkers: 'block' }), p = await c.newPage(); p.on('pageerror', (e) => errs.push(String(e)));
    await c.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => { out.push(r.request().url()); r.abort(); }); if (o.keep) await c.addInitScript((k) => localStorage.setItem('jarvis.phone.v1', k), o.keep); if (o.ask) await c.addInitScript((a) => { window.SHORTCUTS = { ask: a }; }, o.ask);
    for (const x of o.without || []) await c.route(x, (r) => r.fulfill({ status: 404, body: '' }));
    await p.goto(B + 'jarvis/shortcuts.html' + hash); await p.waitForFunction('window.SHORTCUTS && SHORTCUTS.ready'); return p;
  };
  try {
    // the one shortcut
    let p = await open(''); const ask = await p.evaluate(() => SHORTCUTS.ask);
    ok('the door is one constant, and his words stand behind the #', /^\s*const DOOR = 'renaissance\/more\.html#say=';/m.test(fs.readFileSync(path.join(J, 'shortcuts.js'), 'utf8')) && ask.startsWith(B + 'renaissance/more.html#') && /#(?:k=[\w-]{6,40}&)?say=$/.test(ask), ask);
    let m = await p.evaluate(() => { const q = (x) => [...document.querySelectorAll(x)], o = q('#main ol.three > li'); return { pics: o.map((l) => l.querySelectorAll('svg.pic').length), which: q('#main svg.pic').map((v) => v.dataset.pic), copy: q('#main button[data-copy]').map((e) => e.dataset.copy), a: q('#main a').map((e) => e.getAttribute('href')), order: q('main > section, main > div').map((e) => e.id || e.className).filter(Boolean), open: q('main details[open]').length, h: document.documentElement.scrollHeight }; });
    ok('three steps, one picture each: add, paste, name', m.pics.join() === '1,1,1' && m.which.join() === 'add,paste,name', m);
    ok('one copy button with the door, one New shortcut, one Try it', m.copy.length === 1 && m.copy[0] === ask && m.a.join() === 'shortcuts://create-shortcut,shortcuts://run-shortcut?name=JARVIS', m);
    ok('calm at the start: every fold is closed, and the page is under six screens', m.open === 0 && m.h < 874 * 6, m);
    const at = await p.evaluate(() => ['main', 'recipes', 'truth', 'house', 'ready', 'quiet'].map((i) => document.getElementById(i).getBoundingClientRect().top)); ok('first the one shortcut, then the recipes, then what it cannot do, then the rest', at.every((v, k) => !k || v > at[k - 1]), at);
    m = await p.evaluate(() => { const r = document.querySelector('#main button[data-copy]').getBoundingClientRect(); return [r.top, r.bottom]; }); ok('the copy button stands on the first screen', m[0] > 0 && m[1] < 780, m);
    const q = await open('', { ask: 'https://example.test/door#say=' }); ok('a door set from outside is the one he copies', await q.evaluate(() => SHORTCUTS.ask === 'https://example.test/door#say=' && document.querySelector('#main button[data-copy]').dataset.copy === SHORTCUTS.ask && document.querySelector('.sc-card').dataset.link.startsWith(SHORTCUTS.ask))); await q.context().close();

    // the recipes
    const R = (await import(pathToFileURL(path.join(J, 'apps60', 'recipes.js')).href)), cards = await p.$$eval('#recipes details.rc', (l) => l.map((d) => ({ id: d.id, need: d.dataset.need, pic: d.querySelectorAll('svg.pic').length, b: [...d.querySelectorAll('.btns > *')].map((e) => e.textContent), a: [...d.querySelectorAll('.btns a')].map((e) => e.getAttribute('href')), t: d.textContent })));
    const gone = R.RECIPES.filter((r) => !cards.some((c) => c.id === 'r-' + r.id || c.id === 'r-' + r.pair)).map((r) => r.id); ok(`${cards.length} cards hold all ${R.RECIPES.length} recipes`, !gone.length && cards.length >= 20, gone);
    let x = cards.filter((c) => c.pic !== 1 || c.b.join() !== 'Make it,Made it,Run it' || c.a[0] !== 'shortcuts://create-shortcut' || !/^shortcuts:\/\/run-shortcut\?name=[\w%-]+(?:&input=text&text=[\w.%-]+)?$/.test(c.a[1]) || !/Then say to JARVIS".+"/.test(c.t)).map((c) => c.id); ok('each card: one picture, the sentence to say, Make it, Made it, Run it', !x.length, x);
    const pills = await p.$$eval('#recipes .pill', (l) => l.map((e) => e.textContent)), shown = []; for (const t of pills) { await p.click(`#recipes .pill:text-is("${t}")`); shown.push(await p.$$eval('#recipes details.rc', (l, n) => l.filter((d) => !d.hidden).every((d) => d.dataset.need === n) && l.filter((d) => !d.hidden).length, t)); }
    ok('grouped by need: a tap shows only that group, and together they are all', pills.length >= 5 && shown.every(Boolean) && shown.reduce((a, v) => a + v, 0) === cards.length, [pills, shown]);
    await p.click(`#recipes .pill >> nth=0`); await p.click('#r-lowpower-on > summary'); await p.click('#r-lowpower-on button:text-is("Made it")');
    m = await p.evaluate(() => ({ k: JSON.parse(localStorage.getItem('jarvis.phone.v1')), t: document.querySelector('#r-lowpower-on .btns button').textContent, p: document.querySelector('#r-lowpower-on .btns button').getAttribute('aria-pressed'), c: document.querySelector('#recipes .count').textContent })); ok('"Made it" is kept where JARVIS looks', m.k.made['Low Power On'] === 1 && m.t === 'Made' && m.p === 'true' && /^1 made/.test(m.c), m);
    await p.click('#r-lowpower-on .seg button:text-is("Off")'); m = await p.evaluate(() => { const d = document.querySelector('#r-lowpower-on'); return [d.querySelector('.btns a:last-child').getAttribute('href'), d.querySelector('svg.pic').textContent, d.querySelector('.btns button').textContent]; }); ok('Off is the second shortcut, with its own picture and its own "Made it"', /name=Low%20Power%20Off$/.test(m[0]) && /Low Power Off/.test(m[1]) && m[2] === 'Made it', m);
    await p.evaluate(() => { location.hash = '#r-facetime'; }); await p.waitForFunction(() => document.querySelector('#r-facetime').open); await p.fill('#r-facetime input', 'nova <b>7'); m = await p.evaluate(() => [document.querySelector('#r-facetime .btns a:last-child').getAttribute('href'), document.querySelector('#r-facetime .quote').textContent, document.querySelectorAll('#r-facetime .quote b').length]); ok('FaceTime takes the name he types, letters only', /name=FaceTime%20Nova/.test(m[0]) && /FaceTime Nova/.test(m[1]) && !m[2], m);
    await p.fill('#r-facetime input', 'Christopher Alexandrina'); m = await p.evaluate(() => { const t = [...document.querySelectorAll('#r-facetime svg.pic text')], r = (e) => e.getBoundingClientRect(); return [r(t[0]).right, r(t[1]).left, t[0].textContent, document.querySelector('#r-facetime .bd b').textContent]; }); ok('a long name stays clear of Done in the picture, and is whole in the words', m[0] < m[1] - 8 && /\.\.\.$/.test(m[2]) && m[3] === 'FaceTime Christopher Alexandrina', m);
    await p.reload(); await p.waitForFunction('SHORTCUTS.ready'); ok('after a reload it still knows what he made', await p.evaluate(() => document.querySelector('#r-lowpower-on .btns button').textContent === 'Made' && !document.querySelector('#r-lowpower-on .ok').hidden)); await p.context().close();
    { p = await open(''); const had = await p.evaluate(() => Object.keys(localStorage).join()), made = await p.evaluate(() => (/#k=([\w-]+)&say=/.exec(document.querySelector('#main').innerHTML.replace(/&amp;/g, '&')) || [])[1] || ''); await p.touchscreen.tap(8, 300); const now = await p.evaluate(() => (JSON.parse(localStorage.getItem('jarvis.siri.v1') || '{}')).mine || ''); ok('only looked at, the page writes nothing; his first touch keeps the code that stands in the link', !/siri/.test(had) && made.length > 5 && now === made, { had, made: made.length, same: now === made }); }
    p = await open('', { keep: '{"note":"mine","made":{"Open Discord":1}}' }); await p.click('#r-lowpower-on > summary'); await p.click('#r-lowpower-on button:text-is("Made it")'); m = await p.evaluate(() => JSON.parse(localStorage.getItem('jarvis.phone.v1'))); ok('what JARVIS wrote there before stays', m.note === 'mine' && m.made['Open Discord'] === 1 && m.made['Low Power On'] === 1, m); await p.context().close();
    p = await open('', { keep: '{broken' }); ok('a broken note is an empty one', await p.evaluate(() => document.querySelectorAll('#recipes details.rc').length > 20)); await p.context().close();

    // the links into it
    for (const [h, sel] of [['#house', '#house details'], ['#sc-quiet', '#sc-quiet'], ['#ready', '#ready details'], ['#r-omw', '#r-omw'], ['#r-water', '#r-water']]) { p = await open(h); await p.waitForTimeout(150); m = await p.evaluate((q) => { const d = document.querySelector(q), r = d.getBoundingClientRect(); return { open: d.open, top: r.top, n: document.querySelectorAll('main details[open]').length, seen: r.height > 0 }; }, sel); ok(h + ' opens its fold, only that one, and goes there', m.open && m.seen && m.n === 1 && m.top > -60 && m.top < 500, m); await p.context().close(); }
    p = await open('#r-lowpower-off'); ok('#r-lowpower-off shows the Off half', await p.evaluate(() => document.querySelector('#r-lowpower-on').open && /Low Power Off/.test(document.querySelector('#r-lowpower-on svg.pic').textContent))); await p.context().close();
    p = await open('#r-"><img src=x>'); ok('a strange address opens nothing', await p.evaluate(() => !document.querySelector('main details[open]') && !document.querySelector('main img'))); await p.context().close();

    // what it cannot do, and the words
    p = await open(''); m = await p.evaluate(() => ({ n: document.querySelectorAll('#truth li').length, t: document.querySelector('#truth').innerText })); ok('what an iPhone page cannot do: short and honest', m.n >= 4 && m.n <= 8 && m.t.length < 1200 && ['closed', 'locked', 'Safari', 'tap once', 'Press send', 'never "done"'].every((w) => m.t.includes(w)), m);
    ok('twelve ready sentences and the house table are still there', await p.evaluate(() => document.querySelectorAll('#ready .sc-card').length === 12 && document.querySelectorAll('#house .rows li').length >= 9));
    const T = (await p.evaluate(() => document.querySelector('main').textContent)).replace(/https?:\/\/[^\s"]+/g, ' '); x = [/[\u2013\u2014]/, /!/, /\p{Extended_Pictographic}/u, /mffu|b25k|eval_|\b\d{4,}\b/i, /\b(?:arm the|start_bot|live phrase)\b/i].filter((r) => r.test(T)).map(String); ok('no long dashes, no exclamation marks, no emojis, no account ids, nothing that starts a bot', !x.length, x);
    const H = await p.$$eval('main a', (l) => l.map((a) => a.getAttribute('href'))), here = new URL(B).host; x = H.filter((h) => !/^shortcuts:\/\/(?:create-shortcut$|run-shortcut\?name=)/.test(h) && new URL(h, B).host !== here); ok("links go to Apple's Shortcuts or to this site, nowhere else", H.length > 40 && !x.length, x);
    for (const w of [402, 320, 1440]) for (const mode of ['dark', 'light']) {
      await p.setViewportSize({ width: w, height: w > 900 ? 900 : 874 }); await p.evaluate((v) => { document.documentElement.setAttribute('data-scheme', v); document.querySelectorAll('main details').forEach((d) => { d.open = true; }); document.querySelectorAll('details.rc').forEach((d) => { d.hidden = false; }); }, mode);
      m = await p.evaluate(() => { const vis = (e) => { const r = e.getBoundingClientRect(); return r.width && r.height; }, all = (q) => [...document.querySelectorAll(q)].filter(vis), W = document.documentElement.clientWidth;
        return { sw: document.documentElement.scrollWidth - W, small: all('main button, main a, main summary, main input').filter((e) => e.getBoundingClientRect().height < 44).map((e) => e.textContent).slice(0, 4), tiny: all('main p, main li, main h2, main h3, main summary, main small, main button, main a').filter((e) => parseFloat(getComputedStyle(e).fontSize) < 17).map((e) => e.textContent).slice(0, 4),
          cut: all('svg.pic').flatMap((v) => { const s = v.querySelector('rect').getBoundingClientRect(); return [...v.querySelectorAll('text')].filter((t) => { const r = t.getBoundingClientRect(); return r.right > s.right - 4 || r.left < s.left + 4; }).map((t) => t.textContent); }).slice(0, 4), off: all('main button, main a').filter((e) => e.getBoundingClientRect().right > W + 1).length }; });
      ok(`${w} ${mode}, all open: no sideways scroll, 44 px, 17 px, no word over the edge of a picture`, m.sw <= 0 && !m.small.length && !m.tiny.length && !m.cut.length && !m.off, m);
    }
    m = await p.evaluate(() => [...document.querySelectorAll('#main svg.pic')].map((v) => Math.round(v.getBoundingClientRect().top))); ok('on a computer the three pictures stand in one line', new Set(m).size === 1, m); await p.context().close();

    // without a signal
    p = await open('', { without: [/apps60\/recipes\.js/, /apps60\/siri\.js/, /anywhere-house\.js/, /status_feed\.json/] }); m = await p.evaluate(() => ({ a: SHORTCUTS.ask, t: document.querySelector('#recipes').innerText, n: document.querySelectorAll('#main svg.pic').length })); ok('when a file does not load the three pictures stay, and it says so', m.a === B + 'renaissance/more.html#say=' && /did not load/.test(m.t) && m.n === 3, m); await p.context().close();
    ok('the page calls no one outside', !out.filter((u) => !/^https:\/\/fonts\.(?:googleapis|gstatic)\.com\//.test(u)).length, [...new Set(out)].slice(0, 4)); ok('no page errors', !errs.length, errs.slice(0, 4));
  } finally { await b.close(); s.close(); }
}

(async () => { const t0 = Date.now(); await words(); await page(); console.log(`phone siri: ${all - bad}/${all} ${bad ? bad + ' FAILED' : 'all green'} (${Math.round((Date.now() - t0) / 1000)} s)`); process.exit(bad ? 1 : 0); })().catch((e) => { console.error(e); process.exit(1); });
