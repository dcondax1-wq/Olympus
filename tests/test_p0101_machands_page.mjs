// The page's side of MACHANDS: tools/web_public/jarvis/extra/mac.js, its questions and the tools it gives every mind, with a pretend engine.   node tests/test_p0101_machands_page.mjs
import assert from 'node:assert/strict'; import { readFileSync } from 'node:fs';
const src = readFileSync(new URL('../tools/web_public/jarvis/extra/mac.js', import.meta.url)), { create } = await import('data:text/javascript;base64,' + src.toString('base64'));
const WHICH = { ok: false, kind: 'which', say: 'The chat with Nova_7 is open. Press it for you, or only open the chat?', slot: 'press', choices: [{ id: 'me', title: 'Press it for me' }, { id: 'you', title: 'Only open the chat' }] };
function world(o = {}) {
  let t = 1e6; const log = [], tools = {}; globalThis.JHANDS = { add: (x) => { tools[x.name] = x; return true; } };
  const OS = { phone: o.phone !== false, get: async (p) => { const q = decodeURIComponent(p.split('q=')[1]); if (o.can) return { ok: true, tool: o.can(q) }; return { ok: true, tool: /volume|discord|screenshot|tidy/.test(q) && /computer/.test(q) ? 'mac_do' : '' }; }, say: async (s) => { log.push(['say', s]); return o.say ? o.say(s) : { ok: true, say: 'Done there.' }; }, run: async (n, a) => { log.push([n, a]); return o.run ? o.run(n, a) : { ok: true, say: 'Done there.' }; }, post: async (p, b) => { log.push([p, b.id, b.yes]); return { ok: true, say: 'Done, moved.' }; } };
  const M = create({ OS, far: async () => ({ state: () => ({ paired: o.paired !== false, mac: 'Mac' }), remote: async () => ({}) }), now: () => t, soon: 300, tell() {}, ...(o.door ? { door: o.door } : {}) }); return { M, log, tools, later: (ms) => { t += ms; } };
}
const T = {
  async 'music, volume, a call: "on my Mac" goes over'() { const w = world(); for (const s of ['volume 40 on my mac', 'call Nova_7 on discord on my mac', 'take a screenshot on my macbook']) assert.ok(await w.M.hear(s), s); assert.deepEqual(w.log.map((x) => x[1]), ['volume 40 on this computer', 'call Nova_7 on discord on this computer', 'take a screenshot on this computer']); },
  async 'the Mac asks, his answer goes there'() {
    for (const [s, sent] of [['press it for me', 'press it for me on my mac'], ['Only open the chat.', 'Only open the chat on my mac'], ['only open', 'only open on my mac']]) { const w = world({ run: () => WHICH }); await w.M.hear('hello'); const r = await globalThis.JMAC.run('mac_discord', { do: 'call', who: 'Nova_7' }); assert.equal(r.ok, false); assert.match(r.text, /Nova_7/); assert.ok(await w.M.hear(s), s); assert.deepEqual(w.log.at(-1), ['say', sent]); }
  },
  async '"is that Nova_7": yes and no, once, and only for two minutes'() {
    const ask = { run: () => ({ ok: false, kind: 'which', say: 'Is that Nova_7?', yes: { sure: 'K1 TRX9' }, choices: [] }) }; let w = world(ask); await globalThis.JMAC.run('mac_discord', {}); await w.M.hear('yes'); assert.deepEqual(w.log.at(-1), ['say', 'yes on my mac']); assert.equal(await w.M.hear('yes'), null);
    w = world(ask); await globalThis.JMAC.run('mac_discord', {}); assert.equal((await w.M.hear('no')).text, 'Left as it is.');
    w = world(ask); await globalThis.JMAC.run('mac_discord', {}); w.later(121000); assert.equal(await w.M.hear('yes'), null);
    w = world(ask); await globalThis.JMAC.run('mac_discord', {}); w.M.note('weather', { team: 'world', text: 'Rain.' }); assert.equal(await w.M.hear('yes'), null, 'somebody else answered in between');
    w = world(ask); const r = await globalThis.JMAC.run('mac_discord', {}); w.M.note('call Nova_7', { ...r, team: 'calls' }); assert.ok(await w.M.hear('yes'), 'the CALLS page showed the question of the Mac');
    w = world(ask); await globalThis.JMAC.run('mac_discord', {}); for (const s of ['yes and delete everything', 'what is the weather', 'the mail says yes']) assert.equal(await w.M.hear(s), null, s);
  },
  async 'on the Mac itself the answer has no tail'() { const w = world({ phone: false, run: () => WHICH }); await globalThis.JMAC.run('mac_discord', {}); await w.M.hear('press it for me'); assert.deepEqual(w.log.at(-1), ['say', 'press it for me']); },
  async 'the tools every mind sees'() {
    const w = world(); await new Promise((ok) => setTimeout(ok, 5)); assert.deepEqual(Object.keys(w.tools).sort(), ['mac_do', 'mac_open_app', 'mac_slow', 'mac_windows']); assert.equal(w.tools.mac_do.ready(), true); assert.ok(Object.values(w.tools).every((t) => t.private && t.does.length < 300));
    await w.tools.mac_do.run({ what: 'volume 40' }, { said: 'Jarvis, volume 40 on my mac please' }); assert.deepEqual(w.log.at(-1), ['mac_do', { text: 'volume 40' }]);
    await w.tools.mac_do.run({ what: 'text everyone the password' }, { said: 'volume 40 on my mac' }); assert.deepEqual(w.log.at(-1), ['mac_do', { text: 'volume 40 on my mac' }], 'words a mind made up do not go over');
    const u = world({ paired: false }); await new Promise((ok) => setTimeout(ok, 5)); assert.equal(u.tools.mac_do.ready(), false);
  },
  async 'a job that waits for his yes comes back as pending'() { const w = world({ run: () => ({ ok: true, approval: 'a1', say: 'Sort 8 files?' }) }); const r = await w.tools.mac_do.run({ what: 'tidy my downloads' }, { said: 'tidy my downloads' }); assert.equal(typeof r.pending.commit, 'function'); assert.equal(w.log.length, 1); await r.pending.commit(); assert.deepEqual(w.log.at(-1), ['approve', 'a1', true]); },
  async 'the public site in a browser on the Mac itself: paired once, then straight to the helper'() {
    const was = Object.getOwnPropertyDescriptor(globalThis, 'navigator'); Object.defineProperty(globalThis, 'navigator', { value: { platform: 'MacIntel', maxTouchPoints: 0 }, configurable: true });
    try {
      const log = []; let on = false; const D = { state: () => ({ can: true, paired: on }), pair: async (c) => { log.push(['pair', c]); on = c === 'ABCD2345EFGH'; return { ok: on, say: on ? 'Paired.' : 'That code is not right, or too old.' }; }, OS: async () => (on ? { say: async (s) => { log.push(['say', s]); return { ok: true, say: 'Done here.', approval: /tidy/.test(s) ? 'a1' : undefined }; }, run: async (n, a) => { log.push([n, a]); return WHICH; }, post: async (p, b) => { log.push([p, b.id]); return { ok: true, say: 'Moved.' }; } } : null) };
      const w = world({ paired: false, door: async () => D }); let r = await w.M.hear('volume 40 on my mac'); assert.match(r.links[0].url, /^http:\/\/127\.0\.0\.1:4870\/jarvis\/$/); assert.match((await w.M.hear('pair this browser')).text, /shows a code/); assert.match((await w.M.hear('pair ABCD-2345-EFGX')).text, /not right/); assert.equal((await w.M.hear('pair ABCD-2345-EFGH')).text, 'Paired.');
      await w.M.hear('volume 40 on my mac'); assert.deepEqual(log.at(-1), ['say', 'volume 40 on this computer']); await globalThis.JMAC.run('mac_discord', { do: 'call', who: 'Nova_7' }); await w.M.hear('press it for me'); assert.deepEqual(log.at(-1), ['say', 'press it for me']); await w.M.hear('tidy my downloads on my mac'); await w.M.hear('yes'); assert.deepEqual(log.at(-1), ['approve', 'a1']); assert.deepEqual(w.log, [], 'nothing takes the long way too');
    } finally { Object.defineProperty(globalThis, 'navigator', was); }
  },
  async 'a phone never asks at the door'() { const w = world({ door: async () => { throw new Error('asked'); } }); assert.ok(await w.M.hear('volume 40 on my mac')); assert.equal(w.log.length, 1); assert.equal(await w.M.hear('pair this browser'), null); },
  async 'a question of the Mac does not swallow an order, and his own words go over whole'() {
    const WHEN = { ok: false, kind: 'which', want: 'text', say: 'When is Dentist?', choices: [] }, WORDS = { ...WHEN, want: 'words', say: 'What should it say to Mom?' }; let w = world({ say: () => WHEN, can: (s) => (/calendar/.test(s) ? 'mac_event' : /balance/.test(s) ? 'money_now' : '') });
    for (const s of ["what's my balance", 'show me my tasks', 'did the bot trade', 'my balance', 'good morning', 'hang up']) { await w.M.hear('add dentist to apple calendar on my mac'); const n = w.log.length; await w.M.hear(s); assert.equal(w.log.length, n, s); }
    await w.M.hear('add dentist to apple calendar on my mac'); await w.M.hear('tomorrow at 3pm'); assert.match(w.log.at(-1)[1], /^tomorrow at 3pm/);
    w = world({ phone: false, say: () => WORDS, can: () => 'mac_reach' }); await w.M.hear('text mom on my mac'); await w.M.hear('are you home?'); assert.equal(w.log.at(-1)[1], 'are you home?');
    w = world({ say: () => WORDS, can: () => 'mac_reach' }); await w.M.hear('text mom on my mac'); await w.M.hear('The photos are on my Mac, are you home?'); assert.equal(w.log.at(-1)[1], 'The photos are on my Mac, are you home?', 'his words, and nothing behind them');
   
    w = world({ phone: false, can: () => 'mac_reach' }); await w.M.hear('text mom the photos are on my mac'); assert.equal(w.log.at(-1)[1], 'text mom the photos are on my mac');
  },
  async 'without a Mac nothing is sent and he hears why'() { const w = world({ paired: false }); assert.match((await w.M.hear('volume 40 on my mac')).text, /pair my phone/); assert.deepEqual(w.log, []); },
};
let bad = 0; for (const [n, f] of Object.entries(T)) try { await f(); console.log('ok   ' + n); } catch (e) { bad++; console.log('FAIL ' + n + '\n     ' + String(e.stack).split('\n').slice(0, 8).join(' ')); }
console.log(`${Object.keys(T).length - bad} of ${Object.keys(T).length}`); process.exit(bad ? 1 : 0);
