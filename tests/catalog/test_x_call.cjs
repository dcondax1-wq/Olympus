#!/usr/bin/env node
// X18 on the JARVIS page: the card while they talk, a line written with the keyboard, the end with the recap and the work, and the day that can mean two days.
//   flock /tmp/olympus_browser.lock node tests/catalog/test_x_call.cjs        SHOTS=<folder> also takes pictures
'use strict';
const { start, test, done } = require('./screen_kit.cjs');
(async () => {
  const s = await start(), p = await s.open({}), W = (code) => s.py(code), txt = (sel) => p.evaluate((x) => { const e = document.querySelector(x); return e ? e.innerText : ''; }, sel);
  const ask = async (t, sel) => { await p.evaluate(() => { scrollTo(0, 0); if (window.JLIVE.on) window.JLIVE.fold(); document.querySelectorAll('.jobj').forEach((e) => e.remove()); }); await p.ask(t); await p.waitForSelector(sel, { timeout: 12000 }); };
  await W(`store.meta("folders", [str(W["folder"])]) and None`);
  await test('X18', 'normal', async () => {
    await ask('start the call with Maya Cole', '.jobj textarea'); await p.locator('.jobj').scrollIntoViewIfNeeded(); await p.shot('X18'); const a = await txt('.jobj'); if (!/blog/.test(a) || !/Proposal v2/.test(a) || !/Nothing is recorded/.test(a) || /Lund/.test(a)) return a;
    await p.fill('.jobj textarea', 'She wants a gallery page with twelve photos'); await p.press('.jobj textarea', 'Enter'); const on = await p.till(() => [...document.querySelectorAll('.jobj .v-call li')].some((l) => /^She wants a gallery page/.test(l.innerText)) && !document.querySelector('.jobj textarea').value && document.activeElement === document.querySelector('.jobj textarea'));
    await p.locator('.jobj button', { hasText: 'The call is over' }).click(); const end = await p.till(() => /Agreed on the call/i.test(document.querySelector('.jobj').innerText)); await p.locator('.jobj').scrollIntoViewIfNeeded(); await p.shot('X18b'); const n = await W('len(store.find("task"))');
    await p.locator('.jobj button', { hasText: 'Make the tasks, the brief and the quote' }).click(); const made = await p.till(() => /Nothing is sent/.test(document.querySelector('.jobj').innerText) && !!document.querySelector('.jobj .things, .jobj .jth, .jobj .bbtns')); const m = await W('len(store.find("task"))'); return on && end && made && m === n + 1 || [on, end, made, n, m, await txt('.jobj')]; });
  await test('X18', 'edge', async () => {
    await ask('start the call with Maya Cole', '.jobj textarea'); await p.fill('.jobj textarea', 'I will send the prices on Monday or Tuesday'); await p.locator('.jobj button', { hasText: 'Write it down' }).click(); const hint = await p.till(() => /Ask before you hang up: is that Monday/.test(document.querySelector('.jobj').innerText));
    await p.locator('.jobj button', { hasText: 'The call is over' }).click(); const two = await p.till(() => [...document.querySelectorAll('.jobj .bbtns button')].filter((b) => /^(Monday|Tuesday), /.test(b.innerText)).length === 2), none = await W('len([t for t in store.find("task") if "prices" in t["title"]])'); await p.locator('.jobj .bbtns button', { hasText: /^Tuesday, / }).click(); const by = await p.till(() => /By Tuesday, /.test(document.querySelector('.jobj').innerText)); return hint && two && none === 0 && by || [hint, two, none, by, await txt('.jobj')]; });
  await done(s);
})();
