#!/usr/bin/env node
// The bigger builds on the JARVIS screen: the morning report that opens the work (X32), the what-if lab (X09), one result in many forms (X12), the pitch room (X13), what a bot knew at each decision (X22).
//   flock /tmp/olympus_browser.lock node tests/catalog/test_builds.cjs [X32,X22]        SHOTS=<folder> also takes pictures
'use strict';
const { start, test, done, wait } = require('./screen_kit.cjs');
(async () => {
  const s = await start(), W = (code) => s.py(code), p = await s.open({}), txt = (sel) => p.evaluate((x) => { const e = document.querySelector(x); return e ? e.innerText : ''; }, sel);
  const ask = async (t, sel = '.jobj') => { await p.evaluate(() => { scrollTo(0, 0); if (window.JLIVE.on) window.JLIVE.fold(); document.querySelectorAll('.jobj').forEach((e) => e.remove()); }); await p.ask(t); const ok = await p.till((x) => document.getElementById('ans').dataset.busy !== '1' && !!document.querySelector(x), sel, 15000); if (!ok) throw new Error(`"${t}" shows no ${sel}: ${(await txt('#ansa')).slice(0, 200)}`); await wait(120); return true; };
  const press = (sel, name) => p.locator(`${sel} button`, { hasText: name }).first().click({ timeout: 5000 }), has = (sel, re, ms) => p.till(([x, r]) => { const e = document.querySelector(x); return !!e && new RegExp(r, 'i').test(e.innerText); }, [sel, re], ms || 8000), look = async (sel) => (await txt(sel)).replace(/\s+/g, ' ').slice(0, 500);
  const only = (process.argv[2] || '').split(',').filter(Boolean), need = (...ids) => !only.length || ids.some((i) => only.includes(i));

  /* ---- the morning report: each line opens its work under itself */
  if (need('X32')) {
    const row = (re) => p.locator('.v-rep .v-hits > li', { hasText: re }).first(), open = async (re, want) => { await row(re).locator(':scope > button').click(); const ok = await p.till(([r, w]) => [...document.querySelectorAll('.v-rep .v-hits > li')].some((li) => new RegExp(r).test(li.innerText) && li.querySelector(':scope > .mi-ob .v') && new RegExp(w, 'i').test(li.querySelector(':scope > .mi-ob').innerText)), [re.source, want.source]); await wait(150); return ok; }; let N = null;
    await test('X32', 'normal', async () => {
      N = await W('seed.night()'); await ask('morning report', '.v-rep'); await p.evaluate(() => document.querySelector('.v-rep').scrollIntoView({ block: 'start' })); await p.shot('X32'); const H = await p.evaluate(() => [...document.querySelectorAll('.v-rep > .k')].map((x) => x.textContent));
      const bad = await open(/Check the client pages/, /second page[\s\S]*did not answer[\s\S]*Open the mission/); await row(/Check the client pages/).scrollIntoViewIfNeeded(); await p.shot('X32-failed'); const good = await open(/^Find bakeries/, /Six found/); const mail = await open(/First email to Lowgear/, /Booking repairs online/); await row(/First email/).scrollIntoViewIfNeeded(); await p.shot('X32-mail'); const task = await open(/printer|hosting bill|mobile preview/, /Done|Planner/).catch(() => null); const next = await open(/Agency day, /, /Skip the next one/); await row(/Agency day, /).scrollIntoViewIfNeeded(); await p.shot('X32-next');
      const who = await open(/^Answer Lowgear/, /Lowgear Cycle Repair/); const ask1 = await open(/Share the preview|Send the preview/, /Yes/); await row(/Send the preview/).locator('[data-yes]').click(); const said = await p.till(() => /Shared with Lowgear/.test(document.querySelector('.v-rep').innerText)), a = await W('store.find("approval", limit=1)[0]["status"]'); return /Needs you/i.test(H[0]) && /Stuck/i.test(H[1]) && bad && good && mail && next && who && ask1 && said && a !== 'waiting' || [H, bad, good, mail, task, next, who, ask1, said, a];
    });
    await test('X32', 'edge', async () => {      // cut off in the middle, one source gone: neither is called done
      await W('__import__("core.connections").connections.pulse("gmail:agency", state="expired", why="The sign-in ran out") and None'); await ask('morning report', '.v-rep'); const g = await p.evaluate(() => { const v = document.querySelector('.v-rep'), o = {}; let k = ''; for (const e of v.children) { if (e.classList.contains('k')) k = e.textContent; else o[k] = e.innerText; } return o; }), done1 = Object.entries(g).find(([k]) => k === 'Done') || ['', ''], cut = Object.entries(g).find(([k]) => /Not finished/.test(k)) || ['', ''], stuck = Object.entries(g).find(([k]) => /Stuck/.test(k)) || ['', ''];
      const last = Object.entries(g).find(([k]) => /runs next/.test(k)) || ['', '']; return !/Write three drafts|Check the client pages/.test(done1[1]) && /Write three drafts: 1 of 2 steps done, paused[\s\S]*stopped in the middle/.test(cut[1]) && /Check the client pages/.test(stuck[1]) && /window/.test(last[1]) || g;
    });
  }

  /* ---- what a bot knew at each decision */
  if (need('X22')) {
    const card = () => p.evaluate(() => ({ t: document.querySelector('.jobj .v-post').innerText.replace(/\s+/g, ' '), k: [...document.querySelectorAll('.v-kn li')].map((l) => l.dataset.ok + ' ' + l.innerText.replace(/\s+/g, ' ')), all: document.querySelector('.jobj').innerText.replace(/\s+/g, ' ') }));
    await test('X22', 'normal', async () => {
      await W('seed.signals()'); await ask('replay the decisions', '.v-kn'); await p.evaluate(() => document.querySelector('.jobj').scrollIntoView({ block: 'start' })); const a = await card(); await p.shot('X22'); await press('.jobj', 'Next signal'); await wait(120); const b = await card(); await p.shot('X22-skip');
      const f = await p.evaluate(() => { const s = document.querySelector('.jobj input[type=range]'), was = +s.value; s.value = was - 2; s.dispatchEvent(new Event('input')); const t = document.querySelector('.jobj .v-post').innerText; return [t, document.querySelectorAll('.v-kn').length]; });
      return /Signal/.test(a.t) && a.k.some((x) => /^1 Price 21,000.25, 60 seconds old/.test(x)) && a.k.some((x) => /^1 Size 2 micros/.test(x)) && /Held nothing/.test(a.k.join()) && !/21,?040 |21,?038|21,?055/.test(a.k.join()) && /left out.*40 minutes old/i.test(b.t) && b.k.some((x) => /^0 Price 21,038.50, 40 minutes old: too old/.test(x)) && f[1] === 0 || [a, b, f];
    });
    await test('X22', 'edge', async () => {      // a later price changes, and one that only arrived later: what was known before stays the same to the letter
      const get = () => W('[s["knew"] for s in tools.call("trade_steps", {"look": "signals"}, "jarvis")["steps"] if "knew" in s]'), a = await get(), r = await W('seed.signals(19500.0)["corrected"]'), b = await get(), all = await W('[s["text"] for s in tools.call("trade_steps", {}, "jarvis")["steps"]]'); return r === 1 && all.some((x) => /19500/.test(x)) && a.length === 2 && JSON.stringify(a) === JSON.stringify(b) && a[1].price.value === 21038.5 || [r, a, b, all];
    });
  }
  await done(s);
})().catch((e) => { console.log('FAIL X32 normal the test itself broke: ' + (e && e.stack || e)); process.exit(1); });
