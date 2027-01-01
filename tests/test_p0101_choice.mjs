// WHO MAY READ HIS WORDS IS HIS CHOICE (TEST 3, 2027-01-01): the sentences that give or take back that leave are heard on the device (loose.js keeps the choice), never handed to the AI, which cannot obey them.
//     node tests/test_p0101_choice.mjs      a second. The whole way on the real page: tests/test_n0101_private_ask.cjs
import { place } from '../tools/web_public/jarvis/front.js';
let bad = 0, n = 0; const is = (t, want) => { n++; const got = place(t, {}); if (got !== want) { bad++; console.log(`FAIL "${t}" goes to the ${got}, not the ${want}`); } };
for (const t of ['keep my words here', 'Keep my words here, please.', 'jarvis keep my private words here', 'keep all my words private', 'keep my words on this phone', "don't send my words", 'dont send my words to the ai', 'never send my words to the AI', 'stop sending my private words', 'let the ai read everything i say', 'allow your ai to see my words', 'always send my words', 'always send it', "don't ask again"]) is(t, 'device');
for (const t of ['how do i keep my words short in a speech', 'why should a man keep his word', "don't send my words to print before i proofread, good advice?", 'should people let the ai read everything', 'what was the blitz']) is(t, 'mind');
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
