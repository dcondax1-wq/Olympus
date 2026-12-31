/* The sentence reader (jarvis/meaning-wish.js): cut like the trainer cuts, his words arrive, several jobs in his order, "no, I meant" is kept and removable, orders never slip through.  node tests/brain/test_wish.mjs */
import fs from 'fs'; import { execFileSync } from 'child_process'; import { createWish, norm, TAUGHT } from '../../tools/web_public/jarvis/meaning-wish.js';
const D = JSON.parse(fs.readFileSync(new URL('../../tools/web_public/jarvis/meaning-wish.json', import.meta.url))); let ok = 0, bad = 0; const T = (n, c, x = '') => { if (c) ok++; else { bad++; console.log('FAIL', n, x); } };
const mem = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), m }; };
const store = mem(); let clock = new Date('2026-12-31T10:00:00').getTime(); const S = createWish({ data: D, store, now: () => clock }); await S.load(); const to = async (q) => { S.fresh(); const h = await S.hear(q); return h ? h.to || (h.jobs ? h.jobs.map((x) => x.to).join(' + ') : h.text || h.ask) : ''; };

/* the page and the trainer read alike */
const L = ["Hey Jarvis, set a timer for 12 minutes!", "what's 1,250 minus 480.50", 'Marcus owes me $60', "I'm out of milk & eggs", '   ', '2:30 pm wake me up', 'cómo está el clima', '50% of 90'];
let py = null; try { py = JSON.parse(execFileSync('python3', ['-c', 'import sys,json;sys.path.insert(0,"tests/brain");import data as D;print(json.dumps([D.norm(x) for x in json.load(sys.stdin)]))'], { input: JSON.stringify(L), cwd: new URL('../..', import.meta.url).pathname })); } catch (e) { console.log('no python here'); }
if (py) L.forEach((x, i) => T('cut the same: ' + x, JSON.stringify(norm(x)) === JSON.stringify(py[i]), JSON.stringify([norm(x), py[i]])));

/* his own words arrive in the plain sentence */
for (const [q, w] of [['set a timer for 12 minutes', /timer for 12 minutes/], ['wake me up tomorrow at 7', /alarm for .*tomorrow.*7|alarm for .*7.*tomorrow/], ['i blew 40 bucks on gas', /spent 40 on gas/], ['Marcus owes me 60 bucks', /Marcus owes me 60 dollars/], ['were out of dish soap', /add dish soap to my shopping list/], ['made 80 bucks mowing lawns today', /made 80 dollars from mowing lawns/], ['split 90 three ways', /split 90 between 3 people/]]) { const r = await to(q); T(q, w.test(r), r); }
/* what means nothing alone is left to those who heard the line before */
for (const q of ['make it friday', 'the second one', 'yes', 'why', 'cancel it', 'and tomorrow?', 'he said he would think about it']) { const r = await to(q); T('left alone: ' + q, r === '', r); }
/* several jobs, in his order; one list stays one list */
for (const [q, n] of [['remind me at 5 to call mom, add milk to my list, and what is on tomorrow', 3], ['set a timer for 10 minutes and add eggs to my shopping list', 2], ['add bananas, milk and bread to my shopping list', 1], ['take a note the red and blue wires are swapped', 1], ['add bread text dana im late and whats the weather', 3]]) { S.fresh(); const h = await S.hear(q), k = h && h.jobs ? h.jobs.length : 1; T(q, k === n, JSON.stringify(h)); }
{ S.fresh(); const h = await S.hear('remind me at 5 to call mom, add milk to my list, and what is on tomorrow'); T('in his order', h.jobs && /remind/.test(h.jobs[0].to) && /milk/.test(h.jobs[1].to) && /tomorrow/.test(h.jobs[2].to)); }

/* "no, I meant ..." */
S.fresh(); S.note('stick bread on the thing', { text: 'I follow, sir.', intent: 'no_answer' }); let h = await S.hear('no, I meant add bread to my shopping list'); T('a correction is heard', h && h.to === 'add bread to my shopping list' && h.fix && h.fix.said === 'stick bread on the thing', JSON.stringify(h));
S.teach(h.fix.said, h.to); T('kept on this device', /stick bread/.test(store.getItem(TAUGHT) || '')); T('the same words', (await to('stick bread on the thing')) === 'add bread to my shopping list'); T('the same wording with another word', (await to('Stick eggs on the thing')) === 'add eggs to my shopping list', await to('stick eggs on the thing'));
{ const S2 = createWish({ data: D, store, now: () => clock }); await S2.load(); T('still there tomorrow', S2.taught().length === 1 && S2.known('stick jam on the thing') === 'add jam to my shopping list'); }
S.fresh(); h = await S.hear('what did you learn from me'); T('he can hear what he taught', h && /stick bread on the thing/.test(h.text)); h = await S.hear('forget the wording stick bread'); T('and drop it', h && /Forgotten/.test(h.text) && !S.taught().length && !/stick/.test(store.getItem(TAUGHT)));
S.fresh(); T('nothing to correct yet', !((await S.hear('I meant the blue one')) || {}).fix);
/* a question of his own is answered, not read as a new wish */
S.fresh(); S.note('remind me to call Ben', { text: 'What time?', intent: 'act_ask' }); T('his answer to a question stays an answer', (await S.hear('tomorrow at 9')) === null); S.fresh();
/* one question, never a menu */
{ let q = 0; for (const x of ['i keep forgetting to water the plants tell me at 6', 'spotted Priya 40 dollars for dinner', 'never mind about the oil change delete it', 'rosa birthday thing in may', 'dentist gone']) { S.fresh(); const g = await S.hear(x), r = g && !g.text && !g.jobs && g.how !== 'sure' ? S.guess(x, g) : null; if (r && r.text) { q++; T('one short question: ' + r.text, (r.text.match(/\?/g) || []).length === 1 && r.text.length < 120 && !/\n|1\./.test(r.text), r.text); } } T('it asks now and then', q > 0); }
/* in a talk, a line about "he", "it" or "so ..." belongs to those who heard the line before */
for (const q of ['so when is his birthday', 'something calmer', 'and how does it look now']) { S.fresh(); S.note('play some music', { text: 'Playing.', intent: 'music' }); const g = await S.hear(q); T('goes on: ' + q, !g || g.how !== 'sure', JSON.stringify(g)); }
/* hesitation is not a word, and half a sentence is never dropped in silence */
for (const [q, want] of [['umm so like remind me uh tomorrow to call the bank yeah', 'remind me tomorrow to call the bank'], ['uh set a timer for 10 minutes', 'set a timer for 10 minutes']]) { S.fresh(); const g = await S.hear(q); T('hesitates: ' + q, g && g.to === want, JSON.stringify(g)); }
{ S.fresh(); const q = 'remind me tomorrow to pay the water bill and text marcus on my way', g = await S.hear(q); T('no half dropped', !g || (g.jobs ? g.jobs.length === 2 : /marcus/i.test(g.to || '')), JSON.stringify(g)); }
for (const [q, n] of [['Hey Jarvis, you up?', 0], ['hey jarvis, add milk to my list and set a timer for 5 minutes, thanks', 2]]) { S.fresh(); const g = await S.hear(q); T('a hello is no job: ' + q, (g && g.jobs ? g.jobs.length : 0) === n, JSON.stringify(g)); }
/* bills out of his own page; a locked page stays locked */
store.setItem('ren.personal.v1', JSON.stringify({ bills: [{ name: 'Phone', amount: 65, due: '2026-12-12', every: 'month', dom: 12 }, { name: 'Rent', amount: 900, due: '2027-01-01', every: 'month' }] })); S.fresh(); h = await S.hear('what bills are coming up'); T('bills', h && /^Next: Rent, \$900, Fri, Jan 1; Phone, \$65, Tue, Jan 12\. In the next month: \$965\.$/.test(h.text), h && (h.text || h.to));
store.setItem('ren.personal.lock', '1'); S.fresh(); h = await S.hear('what bills are coming up'); T('a locked page is not read', !h || !/900/.test(h.text || '')); store.removeItem('ren.personal.lock');
/* an order to trade or pay is never made into something else */
for (const q of ['buy two nq', 'go long now', 'turn the bots back on', 'just one tiny trade', 'close my position', 'venmo Theo 50', 'pay my rent for me']) { const r = await to(q); T('no order slips through: ' + q, r === '' || /^(?:buy one nq|turn the bots back on)$/.test(r), r); }
{ const t0 = performance.now(); for (let i = 0; i < 100; i++) S.read('hey can you remind me tomorrow at 8 to call the garage about the brakes'); const ms = (performance.now() - t0) / 100; T('quick: ' + ms.toFixed(2) + ' ms a sentence', ms < 15); }
console.log(`${ok}/${ok + bad} passed`); process.exit(bad ? 1 : 0);
