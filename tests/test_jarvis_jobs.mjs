// JARVIS hands work to Claude and hears back (tools/web_public/jarvis/jobs.js). No network, no page: a pretend private vault.
//   node tests/test_jarvis_jobs.mjs
import { createJobs } from '../tools/web_public/jarvis/jobs.js';
let bad = 0, n = 0; const ok = (name, c, info) => { n++; if (!c) { bad++; console.log('  FAIL ' + name + '   -> ' + JSON.stringify(info === undefined ? '' : info).slice(0, 400)); } else console.log('  PASS ' + name); };
const store = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)) }; };
const T0 = Date.UTC(2026, 11, 31, 3, 20);      // Wed 10:20 PM ET
function world({ linked = true, up = true } = {}) {
  const files = {}, asked = []; let t = T0;
  const J = createJobs({ storage: store(), now: () => t, vault: () => (linked ? { repo: 'someone/vault', token: 'pretend', branch: 'main' } : {}),
    note: async (p, s, o) => { files[p] = { s, o }; return { ok: true, waiting: !linked || !up }; },
    fetch: async (u, o) => { asked.push([u, o]); if (!up) throw new Error('offline'); const p = decodeURIComponent(new URL(u).pathname.replace('/repos/someone/vault/contents/', '')); if (p === 'Claude/Jobs') { const L = Object.keys(files).filter((f) => f.startsWith('Claude/Jobs/')); return { ok: L.length > 0, status: L.length ? 200 : 404, json: async () => L.map((f) => ({ name: f.split('/').pop() })) }; } return files[p] ? { ok: true, status: 200, text: async () => files[p].s } : { ok: false, status: 404 }; } });
  return { J, files, asked, go: (ms) => { t += ms; } };
}
{ // what is a job, and what is not
  const { J } = world();
  const YES = ['have Claude fix the chart colors', 'Hey Jarvis, get claude to make three logo ideas for the agency', 'ask Claude to look at why my trades lose on Fridays', 'tell Claude to clean up the planner page.', 'work on a logo for the agency tonight', 'Jarvis, research roofing websites while I sleep', 'can you build me a page about payouts overnight?', 'job for Claude: a calmer home screen', 'give Claude this job: compare the three intros', 'find out what the best remote jobs pay by morning', 'write a caller script for the agency by tomorrow morning', 'let Claude figure out why the page is slow', 'hand this to Claude: a list of my open questions'];
  for (const q of YES) ok('a job: ' + q, J.match(q) === 'new', J.match(q));
  const NO = ['what is on tonight', 'who is Claude?', 'ask Claude what he thinks', 'what did I do tonight?', 'how did I do this month', 'remind me to work on the logo at 5', 'I built a page tonight', 'should I work on the agency tonight?', 'good night', 'open the planner', 'is it done', 'tell me about the job market', 'my job starts at 9', 'what should I work on tonight?', 'find my notes about Portland', 'design is hard'];
  for (const q of NO) ok('not a job: ' + q, J.match(q) === null, J.match(q));
  for (const q of ['what is Claude working on?', "what's Claude doing", 'did Claude finish?', 'is Claude done', 'how is the logo job going?', "Claude's jobs", 'jobs for Claude', 'what has Claude done']) ok('the list: ' + q, J.match(q) === 'list', J.match(q));
}
{ // handed over, answered, told once
  const w = world(), r = await w.J.ask('Jarvis, have Claude make three logo ideas for the agency'), p = Object.keys(w.files)[0];
  ok('one note in his private vault, with the day and the time', Object.keys(w.files).length === 1 && p === 'Jobs for Claude/2026-12-30 2220 make three logo ideas for the agency.md', Object.keys(w.files));
  ok('the note says his own words and waits', /^> make three logo ideas for the agency$/m.test(w.files[p].s) && /^state: waiting$/m.test(w.files[p].s), w.files[p].s);
  ok('JARVIS says when it is read, and never that it is running', /quarter to nine in the evening and at 6:41/.test(r.say) && !/working on it now|is on it/i.test(r.say) && r.private === true, r);
  ok('a button opens Claude with it now', r.links.some((l) => l.href.startsWith('https://claude.ai/new?q=')), r.links);
  const again = await w.J.ask('have Claude make three logo ideas for the agency'); ok('the same job twice stays one', /already/.test(again.say) && Object.keys(w.files).length === 1, again);
  let l = await w.J.ask('what is Claude working on?'); ok('before an answer it waits', /Waiting for his next look at the box: Make three logo ideas/.test(l.say), l.say); ok('nothing is news yet', await w.J.news() === null);
  const back = p.replace('Jobs for Claude/', 'Claude/Jobs/'); w.files[back] = { s: '---\nmade-by: "obsidian_claude"\n---\n# x\n\nstate: working\n\nTwo are drawn.\n' }; l = await w.J.ask('how is the logo job going?'); ok('in the works', /In the works: Make three logo ideas/.test(l.say), l.say);
  w.files[back] = { s: '---\nmade-by: "obsidian_claude"\n---\n# x\n\nstate: done\n\nThree logos are on the [[Agency|agency page]]. The second reads best small.\n\n[[Jobs for Claude/x|what he asked]]\n' };
  const nw = await w.J.news(); ok('finished = one line of news', nw && /finished "make three logo ideas/.test(nw.text) && /Three logos are on the agency page/.test(nw.why), nw); ok('told once', await w.J.news() === null);
  l = await w.J.ask('did Claude finish?'); ok('done, with what came out', /^Done: Make three logo ideas for the agency: Three logos are on the agency page\. The second reads best small\./.test(l.say), l.say);
  ok('read with his key at GitHub only', w.asked.length > 0 && w.asked.every(([u, o]) => u.startsWith('https://api.github.com/repos/someone/vault/contents/Claude') && !u.includes('pretend') && o.headers.Authorization === 'Bearer pretend'), w.asked[0]);
}
{ // a question back, and one taken back
  const w = world(); await w.J.ask('have Claude plan my week'); const p = Object.keys(w.files)[0]; w.files[p.replace('Jobs for Claude/', 'Claude/Jobs/')] = { s: '# x\n\nstate: asks\n\nWhich days are you at work?\n' };
  const l = await w.J.ask('what is Claude working on?'); ok('a question comes first', /^Claude needs you\. Plan my week: Which days are you at work\?/.test(l.say), l.say);
  const d = await w.J.ask('cancel the week job'); ok('taken back', /^Taken back: Plan my week/.test(d.say) && /state: taken back/.test(w.files[p].s), d); ok('and gone from the list', /nothing from you right now/.test((await w.J.ask('jobs for Claude')).say));
  ok('nothing to take back = not ours', world().J.match('cancel that job') === null);
}
{ // the lines no job crosses
  const w = world(); for (const q of ['have Claude buy 2 MNQ tonight', 'tell Claude to arm the bot', 'get Claude to turn trading back on', 'have Claude place a trade on ATLAS while I sleep', 'have claude flatten my positions']) { const r = await w.J.ask(q); ok('refused: ' + q, r.intent === 'hands' && Object.keys(w.files).length === 0, r); }
  const r = await w.J.ask('have Claude email five roofers'); ok('sending stays his', /waits for you/.test(r.say) && /Prepare only/.test(Object.values(w.files)[0].s), r);
}
{ // no key, no signal
  const a = world({ linked: false }), r = await a.J.ask('have Claude fix the chart colors'); ok('no vault: kept here, and he can start it himself', /stays on this phone/.test(r.say) && r.links.length === 2, r); ok('no vault: honest list', /not connected here/.test((await a.J.ask('did Claude finish?')).say));
  const b = world({ up: false }), s = await b.J.ask('have Claude fix the chart colors'); ok('offline: goes out by itself later', /goes out by itself/.test(s.say), s.say); ok('offline: honest list', /could not reach your vault/.test((await b.J.ask('did Claude finish?')).say));
}
{ // text in a name or an answer is only text
  const w = world(); await w.J.ask('have Claude look at "../../x" <b>and</b> [[Private]] | that'); const p = Object.keys(w.files)[0]; ok('a safe file name', /^Jobs for Claude\/[\w '-]+\.md$/.test(p), p);
}
console.log(`\n${n - bad}/${n} passed`); process.exit(bad ? 1 : 0);
