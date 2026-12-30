// What JARVIS says by himself, on the real page with the real core: the card, his voice once, Yes / No, a reminder done or later, one window of two, nothing old after a reload, the desk.
// Pretended: only the voice (JPAGE.say is written down).   node tests/test_news_page.cjs
const { start, test, done, wait } = require('./catalog/screen_kit.cjs');
const want = (o) => { const bad = Object.entries(o).filter(([, v]) => v !== true); return bad.length ? 'not so: ' + bad.map(([k, v]) => k + ' (' + JSON.stringify(v) + ')').join('; ') : true; };
(async () => {
  const s = await start(), ear = (p) => p.evaluate(() => { window.__said = []; window.JPAGE.say = (t) => { window.__said.push(t); return true; }; }), said = (p) => p.evaluate(() => window.__said), card = (p) => p.evaluate(() => { const c = document.querySelector('.jn'); return c ? c.innerText.replace(/\s+/g, ' ') : ''; });
  const tell = (t, ref = 'None', u = 'False') => s.py(`_ = __import__("core.missions", fromlist=["x"]).tell(${JSON.stringify(t)}, ${ref}, urgent=${u})`);
  await tell('Something old.'); let p = await s.open({}); await ear(p); await wait(3500);
  await test('R01', 'normal', async () => {
    const old = await card(p); await tell('The garden report is done. I checked it.'); const up = await p.till(() => /garden report/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await p.till(() => window.__said.length, null, 5000); await p.shot('news-phone');
    const box = await p.evaluate(() => { const r = document.querySelector('.jn').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, Math.min(...[...document.querySelectorAll('.jn *')].map((e) => parseFloat(getComputedStyle(e).fontSize)))]; }); await p.click('.jn button'); await wait(500);
    return want({ 'nothing old': !old || old, 'the card': up, 'read aloud once': (await said(p)).join() === 'The garden report is done. I checked it.' || await said(p), 'inside the phone, 15 px or more': (box[0] && box[1] && box[2] >= 15) || box, 'OK puts it away': !(await card(p)) });
  });
  await test('R01', 'reminder', async () => {
    await s.py('T = __import__("core.tools", fromlist=["x"]); S_ = __import__("core.store", fromlist=["x"]); M_ = __import__("core.missions", fromlist=["x"]); t_ = T.call("task_add", {"title": "Call the bank", "due": "in 1 minute", "ring": "remind me"}, "jarvis"); _ = M_.tick(__import__("time").time() + 90)');
    const up = await p.till(() => /Reminder: Call the bank/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await p.shot('news-reminder'); await p.click('.jn button:nth-child(2)'); await p.till(() => /I remind you/.test((document.querySelector('.jn') || {}).innerText || ''), null, 4000);
    const again = await s.py('S_.get(t_["task"]["id"])["due"] > t_["task"]["due"]'); return want({ 'it rings': up, 'ten minutes later': again === true || again });
  });
  await test('R03', 'normal', async () => {
    await p.till(() => !document.querySelector('.jn'), null, 6000); await p.evaluate(() => { window.__said = []; });
    await s.py('T.TOOLS["tidy_try"] = {**T.TOOLS["task_done"], "name": "tidy_try", "level": "ask", "params": {}, "need": [], "ready": None, "say": "Tidy the shelf", "fn": lambda ctx: {"say": "The shelf is tidy."}}; q = M_.start("Shelf", [M_.step("a", "tidy_try", say="Tidy the shelf")], source="schedule"); _ = [M_.work() for i in range(3)]');
    const up = await p.till(() => /Shelf needs your yes/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await p.till(() => window.__said.length, null, 5000); await p.shot('news-ask'); const v = await said(p), keep = await p.evaluate(() => [...document.querySelectorAll('.jn button')].map((b) => b.textContent));
    await p.ask('yes'); await s.py('__import__("time").sleep(.5); _ = [M_.work() for i in range(3)]'); const st = await s.py('S_.get(q["id"])["status"]'); const gone = await p.till(() => !document.querySelector('.jn'), null, 9000);
    return want({ 'the question comes': up, 'it reads itself aloud': /yes or no\?|\?$/i.test(v[0] || '') || v, 'the buttons': keep.slice(0, 2).join() === 'Yes,No' || keep, 'his yes in his own words': st === 'done' || st, 'and the card goes': gone });
  });
  await test('R03', 'edge', async () => {
    await s.py('q = M_.start("Shelf again", [M_.step("a", "tidy_try", say="Tidy the shelf")], source="schedule"); _ = [M_.work() for i in range(3)]'); await p.till(() => /Shelf again needs/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await p.click('.jn button:nth-child(2)'); await wait(600); await s.py('_ = [M_.work() for i in range(3)]'); const st = await s.py('S_.get(q["id"])["steps"][0]["status"]');
    await s.py('q = M_.start("Third shelf", [M_.step("a", "tidy_try", say="Tidy the shelf")], source="schedule"); _ = [M_.work() for i in range(3)]; C_ = __import__("core.context", fromlist=["x"]); r_ = C_.reply("yes")'); const deaf = await s.py('r_ is None'); return want({ 'No means no': st !== 'done' && st !== 'waiting' || st, 'a question he never saw cannot be answered by a yes': deaf === true });
  });
  await test('R01', 'edge', async () => {
    const two = await p.context().newPage(); await two.goto(`${s.U}/renaissance/more.html?nointro=1`); await two.waitForFunction(() => window.JPAGE && window.OS && window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 30000 }); await ear(two); await wait(1500); await p.evaluate(() => { document.querySelectorAll('.jn button:last-child').forEach((b) => b.click()); window.__said = []; });
    await tell('Only once, please.'); await p.till(() => /Only once/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await wait(2500); const a = [await card(p), await card(two)].filter(Boolean).length, n = [...await said(p), ...await said(two)].filter((t) => /Only once/.test(t)).length;
    await two.reload(); await two.waitForFunction(() => window.JARVIS_SMART && window.JARVIS_SMART.plus, null, { timeout: 30000 }); await wait(2500); const c = await card(two); await two.close(); return want({ 'one card': a === 1 || a, 'one voice': n === 1 || n, 'nothing again after a reload': !c || c });
  });
  await p.context().close(); const d = await s.open({ desk: true, page: 'os/', init: () => { try { sessionStorage.setItem('oly.intro', '1'); } catch (e) { /* */ } } }); await d.waitForFunction(() => window.DESK, null, { timeout: 20000 }); await wait(2500);
  await test('R01', 'desk', async () => {
    await s.py('q = M_.start("Night report", [M_.step("a", "task_list")], source="said"); _ = M_.work()'); await tell('Night report is done. I checked it.', 'q["id"]'); const up = await d.till(() => /Night report/.test((document.querySelector('.jn') || {}).innerText || ''), null, 9000); await d.shot('news-desk');
    await d.getByRole('button', { name: 'Open', exact: true }).click(); const open = await d.till(() => { const f = document.querySelector('iframe[data-id=jarvis]'); return f && f.contentWindow.JLIVE && f.contentWindow.document.getElementById('miT') && /Night report/.test(f.contentWindow.document.getElementById('miT').textContent); }, null, 25000); return want({ 'over the room': up, 'Open shows that mission': open });
  });
  await done(s);
})();
