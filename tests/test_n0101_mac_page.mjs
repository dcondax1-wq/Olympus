// The phone's side of the Mac jobs: tools/web_public/jarvis/extra/mac.js with a pretend engine and a pretend Mac.   node tests/test_n0101_mac_page.mjs
import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../tools/web_public/jarvis/extra/mac.js', import.meta.url)), { create } = await import('data:text/javascript;base64,' + src.toString('base64'));
const JOBS = [[/^look up/, 'mac_research'], [/^open bank/, 'mac_open'], [/^tidy/, 'mac_tidy'], [/^find .* on this computer$/, 'mac_find'], [/^what .*computer/, 'mac_about'], [/^find/, 'search']];
function world(o = {}) {
  let t = 1e6; const log = [], cards = [], OS = { phone: o.phone !== false, get: async (p) => { const q = decodeURIComponent(p.split('q=')[1]); log.push(['can', q]); return { ok: true, tool: (JOBS.find(([r]) => r.test(q)) || [0, ''])[1] }; },
    say: async (s) => { log.push(['say', s]); return o.say ? o.say(s) : { ok: true, say: 'bank.csv is open.' }; }, post: async (p, b) => { log.push([p, b.id, b.yes]); return o.post ? o.post(b) : { ok: true, say: 'Done.' }; } };
  const far = async () => ({ state: () => ({ paired: o.paired !== false, mac: 'Mac', heard: 1 }), remote: async () => (o.asleep ? null : {}) });
  const M = create({ OS, far, now: () => t, soon: o.soon || 500, tell: (d) => cards.push(d) }); return { M, log, cards, later: (ms) => { t += ms; }, sent: () => log.filter((x) => x[0] !== 'can') };
}
const T = {
  async 'a sentence for the Mac goes over once, with its place words kept'() {
    const w = world(), r = await w.M.hear('Hey Jarvis, find the lease on my Mac?'); assert.equal(r.private, true); assert.deepEqual(w.sent(), [['say', 'find the lease on this computer']]);
  },
  async 'without "my Mac" it goes only when it names a file or a place and a Mac is paired'() {
    let w = world(); assert.ok(await w.M.hear('open bank.csv')); assert.equal(w.sent().length, 1);
    w = world({ paired: false }); assert.equal(await w.M.hear('open bank.csv'), null); assert.equal(w.sent().length, 0);
    w = world(); for (const s of ['what is the weather', 'yes', 'open it', 'find a plumber', 'remind me to call mom', 'what do i owe', 'undo that', 'the second one', 'is it done']) assert.equal(await w.M.hear(s), null, s); assert.equal(w.sent().length, 0);
  },
  async 'the live voice and pictures are not ours'() { const w = world(); assert.equal(await w.M.hear('open bank.csv', { exact: true }), null); assert.equal(await w.M.hear('open bank.csv', { images: [1] }), null); },
  async 'two questions in a row: the folder, then the move; each takes its own yes'() {
    const w = world({ say: () => ({ ok: true, approval: 'a1', say: 'Downloads is not open to me yet. May I look in there?' }), post: (b) => (b.id === 'a1' ? { ok: true, approval: 'a2', say: 'Downloads is open to me. 8 files into 4 folders. Do it?' } : { ok: true, say: 'Done, 8 files.' }) });
    let r = await w.M.hear('tidy my downloads'); assert.ok(r.pending); r = await w.M.hear('yes'); assert.ok(r.pending, 'the second question waits too'); r = await w.M.hear('yes please'); assert.equal(r.text, 'Done, 8 files.'); assert.ok(!r.pending);
    assert.deepEqual(w.sent().slice(1), [['approve', 'a1', true], ['approve', 'a2', true]]); assert.equal(await w.M.hear('yes'), null, 'a yes counts once');
  },
  async 'the first sentence is the question his yes answers'() { const w = world({ say: () => ({ approval: 'a', say: 'Waiting for your OK: Put the Mac to sleep: it answers again when somebody opens it.' }) }); assert.equal((await w.M.hear('open bank.csv')).text, 'Put the Mac to sleep? It answers again when somebody opens it.'); },
  async '"look it up and save it in a folder" is one job'() { const w = world(); await w.M.hear('look up roof shingles and save it in a folder on my mac'); assert.deepEqual(w.sent(), [['say', 'fill a folder with research about roof shingles on this computer']]); },
  async 'no means no, and an old or foreign yes does nothing'() {
    const ask = { say: () => ({ ok: true, approval: 'a1', say: 'Do it?' }) }; let w = world(ask); await w.M.hear('tidy my downloads'); const r = await w.M.hear('no thanks'); assert.equal(r.text, 'Left as it is.'); assert.deepEqual(w.sent()[1], ['approve', 'a1', false]);
    w = world(ask); await w.M.hear('tidy my downloads'); w.later(121000); assert.equal(await w.M.hear('yes'), null);
    w = world(ask); await w.M.hear('tidy my downloads'); w.M.note('weather', { team: 'world', text: 'Rain. Want more?' }); assert.equal(await w.M.hear('yes'), null);
    w = world(ask); await w.M.hear('tidy my downloads'); for (const s of ['yes but only the pictures', 'yes and delete the rest', 'the file says yes']) assert.equal(await w.M.hear(s), null, s); assert.equal(w.sent().length, 1);
  },
  async 'a long job: a word at once, a card at the end, never sent twice'() {
    let go; const w = world({ soon: 20, say: () => new Promise((ok) => { go = ok; }) }); const r = await w.M.hear('open bank.csv'); assert.match(r.text, /is on it/); assert.match((await w.M.hear('is it done')).text, /^Not yet/);
    go({ ok: true, approval: 'a9', say: 'Move 3 files?' }); await new Promise((ok) => setTimeout(ok, 10)); assert.equal(w.cards[0].text, 'Move 3 files?'); const d = await w.M.hear('is my mac done'); assert.ok(d.pending); await w.M.hear('yes'); assert.deepEqual(w.sent(), [['say', 'open bank.csv'], ['approve', 'a9', true]]);
  },
  async '"open it" and "the second one" go to the Mac only right after its answer'() {
    const w = world({ say: () => ({ ok: false, kind: 'which', say: 'Which one?' }) }); await w.M.hear('open bank.csv'); await w.M.hear('the second one'); await w.M.hear('bank 2.csv'); await w.M.hear('open it'); assert.deepEqual(w.sent().map((x) => x[1]), ['open bank.csv', 'the second one on my mac', 'bank 2.csv on my mac', 'open it on my mac']);
    w.M.note('x', { team: 'world', text: 'x' }); assert.equal(await w.M.hear('open it'), null); await w.M.hear('open bank.csv'); w.later(700000); assert.equal(await w.M.hear('put them back'), null);
  },
  async 'files that were just moved come back, even after another question, once'() {
    const w = world({ say: () => ({ ok: true, say: 'Done, 8 files. Say put them back if that was wrong.' }) }); await w.M.hear('open bank.csv'); w.M.note('weather', { team: 'world', text: 'Rain.' }); await w.M.hear('put them back'); assert.deepEqual(w.sent()[1], ['say', 'put them back on my mac']);
    const v = world(); await v.M.hear('open bank.csv'); v.M.note('x', { text: 'x' }); assert.equal(await v.M.hear('put them back'), null);
  },
  async 'is my mac on'() {
    assert.equal((await world().M.hear('Is my Mac on?')).text, 'Yes, your Mac is on.'); assert.match((await world({ asleep: true }).M.hear('is my macbook on')).text, /^Your Mac is not answering\. I last heard it at/);
    assert.match((await world({ paired: false }).M.hear('is my mac on')).text, /^No Mac is paired/); assert.equal((await world({ phone: false }).M.hear('is my mac on')).text, 'Yes. You are on it.');
  },
  async 'on the Mac itself his words go straight to the engine, and "it" stays with the usual way'() { const w = world({ phone: false }); await w.M.hear('open bank.csv'); assert.equal(await w.M.hear('open it'), null); assert.deepEqual(w.sent(), [['say', 'open bank.csv']]); },
  async 'a Mac that breaks off is said, not hidden'() { const w = world({ say: () => Promise.reject(new Error('x')) }); assert.equal((await w.M.hear('open bank.csv')).text, 'Your Mac did not answer.'); },
};
let bad = 0; for (const [n, f] of Object.entries(T)) try { await f(); console.log('ok   ' + n); } catch (e) { bad++; console.log('FAIL ' + n + '\n     ' + String(e.message).split('\n').slice(0, 6).join(' ')); }
console.log(`${Object.keys(T).length - bad} of ${Object.keys(T).length}`); process.exit(bad ? 1 : 0);
