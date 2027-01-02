// What he knows without a key (KNOW, 2027-01-02): A or B, can I afford, advice, myths, explain simpler, and the thread between two sentences. node tests/night0102/know_sage.mjs
import fs from 'fs'; import { createSage } from '../../tools/web_public/jarvis/extra/sage.js';
let n = 0, bad = 0, clock = 0; const ok = (c, what, got) => { n++; if (!c) { bad++; console.log('FAIL', what, '->', got); } };
const talk = (L, op) => { const S = createSage({ now: () => clock }); for (const [q, want, other] of L) { const r = S.hear(q, op), t = r && r.text; ok(want === null ? !r : !!r && want.test(t), q, t); if (r) ok(Array.isArray(r.links) && r.say && r.src && r.from && typeof r.private === 'boolean', 'shape ' + q, JSON.stringify(r).slice(0, 200)); S.note(q, r || { text: other || 'An answer from somebody else, long enough to count.', intent: 'x' }); } return S; };
talk([['how does a mortgage work', /house/], ['simpler', /bank buys the house/], ['give me an example', /\$1,896/], ['why should i care', /\$200/], ['tell me more', /down payment/], ['what else', /all|hold/]]);
talk([['my friend says the earth is flat what do i tell him', /Time zones/], ['he says nasa lies', /stick/], ['another argument', /eclipse/], ['he still doesnt believe me', /let it go/]]);
talk([['my mom says vaccines cause autism, what do i tell her', /^She is/], ['my friend says birds are not real what do i tell him', /no proof/]]);
talk([['how can i make 5000 this month', /service/], ['i disagree, i think washing cars is better', /washing cars it is/], ['something else', /Sell what you own/], ['step 2', /offer/], ['step 2 simpler', /say it just like this/], ['i have no money', /Sell three things/]]);
talk([['should i buy a car or keep saving', /saving/], ['i have 3000 saved and my rent is 1200', /\$3,000/], ['so what would you do', /saving/]]);
talk([['one job pays 52k and is close, the other 60k but an hour away, which one', /\$8,000/], ['what would change your mind', /turn me/]]);
talk([['can i afford a 400 dollar car payment', /\$800/]]); talk([['i got a flat tire on the highway what do i do', /^Get off the road/], ['what now', /Hazards/]]); talk([['iphone 16 or galaxy s25', /Galaxy|iPhone/], ['which would you pick', /would go with/]]);
// "simpler" belongs to the last answer, whoever gave it
talk([['what is photosynthesis', /sugar/], ['what is the capital of australia', null, 'Canberra, sir. The capital of Australia.'], ['simpler', null]]);
talk([['what are interest rates doing', null, 'They rose by 0.25.'], ['explain it like im 10', /10 dollars/]]);
// old matters are over after ten minutes
{ const S = createSage({ now: () => clock }); S.hear('how does a mortgage work'); clock += 11 * 60000; ok(!S.hear('simpler'), 'stale', ''); ok(S.last() === null, 'last stale', ''); }
// orders, his desk, his own things, nonsense
for (const q of ['open spotify or apple music', 'remind me to save money', 'how do i trade nq', 'what should i do today', 'why', 'more', 'simpler', 'how do i get money from my payout', 'add milk to my list', 'call mom', 'what is my balance', 'how much did i make this month', 'i like pizza', 'asdf qwer', '', '!!!', null, undefined, 'my friend says i owe him money what do i tell him', 'should i buy or sell nq', 'how do i win at the casino', 'delete my list']) talk([[q, null]]);
// an AI is on: only sums. Exact words or a picture: nothing
talk([['how does a mortgage work', null], ['whats 15% of 2400 and then split that by 3', /^120/]], { smart: true }); talk([['how does a mortgage work', null]], { exact: true }); talk([['what is inflation', null]], { images: [{}] });
// what the gate refuses stays refused
globalThis.window = { JARVIS_SMART: { refuses: () => true } }; const X = await import('../../tools/web_public/jarvis/extra/sage.js?gate'); ok(X.sage.hear('how does a mortgage work') === null, 'refused', ''); delete globalThis.window;
// the house style, and nothing Safari 16 cannot read
for (const f of ['extra/sage', 'extra/sums', 'extra/weigh', 'world/easy', 'world/argue', 'world/advice', 'world/choices', 'world/things']) { const s = fs.readFileSync(new URL(`../../tools/web_public/jarvis/${f}.js`, import.meta.url), 'utf8'); ok(!/\(\?<[=!]/.test(s), f + ' lookbehind', ''); ok(!/[\u2013\u2014]|[\u{1F300}-\u{1FAFF}]/u.test(s), f + ' dash or emoji', ''); ok(!/\b(?:fetch|eval|innerHTML|localStorage)\b *[(.=]/.test(s.replace(/\/\/.*$/gm, '')), f + ' reaches out', ''); ok(!/[a-z]!['"`]/.test(s), f + ' exclamation', ''); }
console.log(`${n - bad}/${n} sage`); process.exit(bad ? 1 : 0);
