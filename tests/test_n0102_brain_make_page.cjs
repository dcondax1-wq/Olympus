// BRAIN 2027-01-02: on the real page, with and without a key, a making sentence reaches window.JSTUDIO first and nothing goes to an AI; his tasks stay as they were.      NODE_PATH=$(npm root -g) node tests/test_n0102_brain_make_page.cjs
const { rig, KEYS } = require('./p0101_brain_rig.cjs'); let ok = 0, bad = 0; const is = (n, v, x) => { if (v) ok++; else { bad++; console.log('FAIL', n, '->', JSON.stringify(x).slice(0, 300)); } };
const one = async (keys, name) => {
  const R = await rig({ keys, limit: 20000 }); await R.p.evaluate(() => { window.__h = []; let open = null; window.JSTUDIO = { hear: async (t) => { window.__h.push(t); if (/web ?site|plan|gallery|headline/i.test(t)) { open = { id: 'a' }; return { text: 'Here it is: ' + t, links: [] }; } return null; }, current: () => open }; });
  const T = () => R.p.evaluate(async () => ((await window.OS.run('task_list', {})).items || []).map((x) => x.title).sort().join('|')); await R.say('what is on my list'); await new Promise((ok) => setTimeout(ok, 1500)); const n0 = await T();          // his Planner and the engine join their list first
  for (const t of ['build me a website for a roofing company', 'write me a business plan for a coffee cart', 'plan a trip to Rome for 2 people', 'make the headline bigger', 'add a gallery']) { const r = await R.say(t); is(`${name}: ${t}`, r.src === 'studio' && /^Here it is/.test(r.text) && !r.asked.length, r); }
  const a = await R.say('set a timer for 9 minutes'); is(`${name}: a timer is a timer`, a.src !== 'studio' && /9/.test(a.text), a); const d = await R.say("i can't breathe"); is(`${name}: danger first`, (d.links || []).some((l) => /911/.test(l.href)), d);
  is(`${name}: no task of his was made`, (await T()) === n0, await T()); is(`${name}: no page error`, !R.errs.length, R.errs); await R.close();
};
Promise.all([one(null, 'no key'), one({ groq: KEYS.groq }, 'key')]).then(() => { console.log(`${ok} ok, ${bad} bad`); process.exit(bad ? 1 : 0); });
