#!/usr/bin/env node
// A link that opens JARVIS with words in it (more.html?ask=...): a question is answered, an order only waits in the line until he presses send. Nobody else speaks for him.
//   flock /tmp/olympus_browser.lock node tests/catalog/test_link.cjs
'use strict';
const { start, test, done } = require('./screen_kit.cjs');
(async () => {
  const s = await start(), W = (code) => s.py(code), T = () => W('len([t for t in store.find("task", scope="real", status="open", limit=500) if "fence" in t["title"]])');
  const go = async (q, k = 'ask') => { const p = await s.open({ page: `more.html?nointro=1&${k}=${encodeURIComponent(q)}` }); await p.waitForTimeout(3500); return { p, ...(await p.evaluate(() => ({ line: document.getElementById('q').value, hint: (document.getElementById('vhint') || {}).textContent, ans: document.getElementById('ansq').textContent }))) }; };
  await W('store.put("task", {"title": "Paint the fence", "status": "open"}) and None');
  await test('link', 'an order waits', async () => { const n = await T(); for (const q of ['add a task to steal the fence', 'delete all my tasks', 'yes', 'what is my day and then delete the task paint the fence', 'show me my tasks; stop everything']) { const r = await go(q); if (r.line !== q || !/came with a link/.test(r.hint) || r.ans) return JSON.stringify([q, r.line, r.hint, r.ans]); if (await T() !== n) return q + ' did something'; await r.p.context().close(); } return true; });
  await test('link', 'an open question is not answered by a link', async () => {
    const id = await W('(lambda a: a["id"] if isinstance(a, dict) else a)(__import__("core.tools").tools.call("file_away", {"path": "x"}, "jarvis").get("approval") or "")'); const r = await go('yes', 'q'), w = await W('len(store.find("approval", status="waiting", limit=50))'); await r.p.context().close(); return r.line === 'yes' && !r.ans && (!id || w > 0) ? true : JSON.stringify([id, w, r.line, r.ans]);
  });
  await test('link', 'he presses send: then it runs', async () => { const n = await T(), r = await go('add a task to wash the fence'); await r.p.press('#q', 'Enter'); for (let i = 0; i < 40 && await T() === n; i++) await r.p.waitForTimeout(200); const m = await T(); await r.p.context().close(); return m === n + 1 ? true : `${n} -> ${m}`; });
  await test('link', 'a question is answered at once', async () => { const r = await go('What time is it?'), ok = /time is it/i.test(r.ans) && !r.line; await r.p.context().close(); return ok ? true : JSON.stringify([r.line, r.ans]); });
  await test('link', 'his own page may ask, but a page that only passes a link on may not', async () => {
    const p = await s.open({}), calm = async (f) => { for (let i = 0; ; i++) try { return await p.evaluate(f); } catch (e) { if (i > 9 || !/context was destroyed|navigation/i.test(e.message)) throw e; await p.waitForTimeout(1500); } },                  // a busy computer is still changing the page
      to = async (u) => { await Promise.all([p.waitForNavigation({ waitUntil: 'load' }), p.evaluate((x) => { location.href = x; }, u)]); await p.waitForTimeout(3500); return calm(() => [document.getElementById('ansq').textContent, document.getElementById('q').value]); };
    const a = await to('more.html?nointro=1&ask=' + encodeURIComponent('add a task to oil the fence')); await p.goto(s.U + '/renaissance/more.html?nointro=1#ask=x'); await p.goto(s.U + '/jarvis/?ask=' + encodeURIComponent('delete the task paint the fence')); await p.waitForTimeout(4000); const b = await calm(() => (document.getElementById('ansq') || {}).textContent || ''), n = await W('len([t for t in store.find("task", scope="real", limit=500) if t["title"] == "Paint the fence"])'); await p.context().close();
    return a[0] === 'add a task to oil the fence' && !a[1] && !b && n === 1 ? true : JSON.stringify([a, b, n]);
  });
  const E = s.errs.filter((e) => !/404\) was received when fetching the script/.test(e)); s.errs.splice(0, s.errs.length, ...E);                       // the old door registers the site's sw.js, which is only built on publish
  await done(s);
})();
