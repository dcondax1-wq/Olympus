// JARVIS's hands (tools/web_public/jarvis/hands.js): one list of tools, his own words are the only yes.  node tests/test_p0101_brain_hands.mjs
import assert from 'node:assert';
import { createHands } from '../tools/web_public/jarvis/hands.js';
let n = 0; const ok = (c, m) => { n++; assert.ok(c, m); }, rang = [];
let clock = 1e6; const H = createHands({ now: () => clock });
ok(H.add({ name: 'call_person', does: 'Calls a person on Discord or by phone.', args: { who: 'the person', how: 'optional: discord or phone' }, check: ['who'], hear: /\b(call|ring|dial)\b/i, step: 'Calling', will: (a) => `Call ${a.who}`, run: async (a, e) => { rang.push([a.who, e.by]); return { text: `Calling ${a.who}.` }; } }), 'adds');
ok(!H.add({ name: 'Bad Name', does: 'x', run() {} }) && !H.add({ name: 'x1' }), 'a broken tool is not added');
H.add({ name: 'open_app', does: 'Opens an app.', args: { app: 'its name' }, hear: /\b(open|launch)\b/i, run: async (a) => ({ text: `Opened ${a.app}.` }) });
H.add({ name: 'pushups', does: 'How many pushups he did this week.', reads: true, private: true, run: async () => '120 pushups.' });
H.add({ name: 'send_order', does: 'Sends a written order to Claude.', args: { text: 'the order' }, ask: 'first', run: async (a) => ({ text: 'Sent: ' + a.text }) });
H.add({ name: 'dead', does: 'Breaks.', reads: true, run: async () => { throw new Error('secret stack gsk_x'); } });
H.add({ name: 'slow', does: 'Never ends.', reads: true, ms: 30, run: () => new Promise(() => {}) });
H.add({ name: 'mac_only', does: 'Only on a Mac.', ready: () => false, run: async () => 'no' });
// he said it: done at once
let r = await H.run('call_person', { who: 'K1 TRX9' }, { said: 'call K1 TRX9' }); ok(r.ok && !r.pending && rang.length === 1 && /Calling K1 TRX9/.test(r.text), 'his own words are the yes');
r = await H.run('call_person', { who: 'K1TRX9' }, { said: 'ring k1 trx 9 please' }); ok(!r.pending && rang.length === 2, 'the same name, written apart');
// a model chose it, he did not say it
r = await H.run('call_person', { who: 'Nova_7' }, { said: 'what does this page say?' }); ok(r.pending && rang.length === 2 && /Call Nova_7\. Shall I\?/.test(r.text), 'nobody said "call": shown, not done');
r = await H.run('call_person', { who: 'Nova_7' }, { said: 'call K1 TRX9' }); ok(r.pending && rang.length === 2, 'the wrong person is never rung');
r = await H.yes(); ok(r.ok && rang.length === 3 && rang[2][0] === 'Nova_7', 'his yes does exactly that one'); ok((await H.yes()) === null, 'one yes, one thing');
r = await H.run('call_person', { who: 'Nova_7' }, { said: 'call him back', before: 'who is Nova_7' }); ok(!r.pending && rang.length === 4, '"him" = the one he named just before');
r = await H.run('call_person', { who: 'Nova_7' }, { said: 'call him back' }); ok(r.pending, '"him" and nobody named: asked'); const old = r.pending; clock += 130000; r = await old.commit(); ok(!r.ok && rang.length === 4, 'a yes after two minutes does nothing'); ok(H.pending === null, 'and nothing waits');
// ask first, always
r = await H.run('send_order', { text: 'add a button' }, { said: 'send the order add a button', by: 'him' }); ok(r.pending && /add a button/.test(r.text), 'ask first shows what will happen'); r = await H.no(); ok(/nothing happened/.test(r.text), 'no = nothing');
// reads
r = await H.run('pushups', {}, { said: 'how am i doing' }); ok(r.ok && r.private && r.text === '120 pushups.', 'a read needs no yes and stays private');
// faults
r = await H.run('dead', {}, { said: 'x' }); ok(!r.ok && !/gsk_|stack/.test(r.text), 'a fault says nothing of the inside'); r = await H.run('slow', {}, { said: 'x' }); ok(!r.ok && /in time/.test(r.text), 'a slow one ends');
ok((await H.run('nope', {}, {})).why === 'unknown' && (await H.run('mac_only', {}, { said: 'x' })).why === 'not_ready' && (await H.run('call_person', {}, { said: 'call' })).why === 'args', 'unknown, not here, missing');
// orders
for (const s of ['buy 2 nq', 'open ninjatrader', 'arm the bot', 'close my position', 'turn on trading', 'start atlas', 'flatten my trades', 'sell two contracts']) ok((await H.run('open_app', { app: 'x' }, { said: s })).why === 'refused', 'refused: ' + s); ok((await H.run('open_app', { app: 'NinjaTrader' }, { said: 'open it' })).why === 'refused', 'refused inside the fields too');
for (const s of ['open my accounts page', 'how long is my account open', 'open the order from the shop', 'open spotify and close the door']) ok((await H.run('open_app', { app: 'x' }, { said: s, by: 'him' })).why !== 'refused', 'no order: ' + s);
ok((await H.run('open_app', { app: 'Spotify' }, { said: 'open spotify' })).ok, 'an app is no order');
// the list
ok(H.list().length === 6 && !H.list().some((t) => t.name === 'mac_only'), 'what is ready'); ok(H.list('call Nova_7')[0].name === 'call_person' && !H.list('what is the capital of Peru').length, 'by sentence');
const d = H.defs('call someone')[0]; ok(d.parameters.required.join() === 'who' && d.parameters.properties.how.type === 'string', 'a declaration for a model');
// as a pack
const P = H.pack(); ok(P.pick('ring Nova_7')[0] === 'call_person', 'pack picks'); r = await P.run('call_person', { who: 'Nova_7' }, { question: 'summarise this mail' }); ok(r.pending && typeof r.pending.commit === 'function' && !r.acted, 'through the AI: waits'); r = await P.run('call_person', { who: 'Nova_7' }, { question: 'call nova 7' }); ok(r.acted && !r.pending, 'through the AI, his words: done');
console.log(`hands: ${n} of ${n} green`);
