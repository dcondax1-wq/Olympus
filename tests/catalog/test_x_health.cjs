#!/usr/bin/env node
// X24 on the JARVIS page: every source under its level, with the time of its last real reading. A made-up account never stands under Confirmed.
//   flock /tmp/olympus_browser.lock node tests/catalog/test_x_health.cjs        SHOTS=<folder> also takes pictures
'use strict';
const { start, test, done } = require('./screen_kit.cjs');
(async () => {
  const s = await start(), p = await s.open({}), W = (code) => s.py(code), under = (name) => p.evaluate((n) => { const k = [...document.querySelectorAll('.jobj .k')].find((x) => x.textContent === n); return k ? k.nextElementSibling.innerText : ''; }, name);
  const ask = async (t) => { await p.evaluate(() => { scrollTo(0, 0); if (window.JLIVE.on) window.JLIVE.fold(); document.querySelectorAll('.jobj').forEach((e) => e.remove()); }); await p.ask(t); await p.waitForSelector('.jobj .v-ok', { timeout: 12000 }); };
  await W(`setattr(__import__("core.connections", fromlist=["x"]), "ready", lambda p: True)`); await W(`store.meta("folders", [str(W["folder"])]) and None`);
  await W(`(lambda C, t: [C.pulse(i, ok=t - a, tried=t - a, read=t - a, account=w, runs=[{"at": t - a, "ok": True, "say": "Checked.", "n": 1}] if r else []) for i, a, w, r in (("apple-calendar", 240, "This Mac", 1), ("reminders", 5 * 86400, "This Mac", 1), ("notes", 5, "This Mac", 0), ("gmail:agency", 1, "hello@agency.example", 1))] and None)(__import__("core.connections", fromlist=["x"]), time.time())`);
  await test('X24', 'normal', async () => { await ask('give me a health report'); await p.locator('.jobj').scrollIntoViewIfNeeded(); await p.shot('X24'); const a = await under('Confirmed'), b = await under('Stale'), c = await under('Here on this computer'); return /Apple Calendar\s+Read .*\d:\d\d/.test(a) && !/Reminders|Gmail/.test(a) && /Apple Reminders/.test(b) && /over two days old/.test(b) && /tasks/.test(c) || [a, b, c]; });
  await test('X24', 'edge', async () => { const a = await under('Confirmed'), b = await under('Stale'), c = await under('Only a sample, not live'); return !/Notes|Gmail/.test(a) && /Apple Notes[\s\S]*no reading of my own/.test(b) && /Gmail \(agency\)[\s\S]*made-up data/.test(c) || [a, b, c]; });
  await done(s);
})();
