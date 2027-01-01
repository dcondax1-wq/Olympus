/* "For which city?" (lead, 2027-01-01): his next sentence is a city only when it reads like one. Anything else of his never reaches the weather service.
 *   node tests/test_p0101_make_city.mjs        the rule lives in jarvis/make/towns.js (townOf = at once, maybeTown = asked first); the whole talk is in test_p0101_make_spec.mjs */
import { townOf, maybeTown } from '../tools/web_public/jarvis/make/towns.js'; let bad = 0, n = 0; const ok = (q, v) => { n++; if (!v) { bad++; console.log('FAIL', q, [townOf(q), maybeTown(q)]); } };
for (const q of ['paris', 'new york', 'portland', 'portland, oregon', 'salt lake city', 'in fairview', 'for lisbon', 'san diego', 'boise id', 'las vegas', 'st. louis', 'tokyo']) ok(q, townOf(q) || maybeTown(q));
for (const q of ['paris', 'new york', 'portland, oregon', 'boise id', 'san diego', 'salt lake city', 'for lisbon']) ok(q + ' at once', townOf(q.replace(/ at once$/, '')));
for (const q of ['my tooth hurts badly', 'i feel sick', 'call mom', 'what is my balance', 'i owe tony 50 dollars', 'remind me to call the bank', 'open youtube', 'she left me', 'im so tired', "don't know", '301 555 0123', 'my sister is in the hospital', 'https://example.com', 'bad headache', 'chest pressure', 'depressed', 'in pain']) ok(q + ' is no city', !townOf(q) && !maybeTown(q));
for (const q of ['divorce papers', 'in trouble', 'pizza']) ok(q + ' is asked about first, not sent', !townOf(q));
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
