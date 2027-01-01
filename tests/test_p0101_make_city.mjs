/* "For which city?" (lead, 2027-01-01): his next sentence is a city only when it reads like one. Anything else of his never reaches the weather service.
 *   node tests/test_p0101_make_city.mjs */
import fs from 'fs'; const src = fs.readFileSync(new URL('../tools/web_public/jarvis/make/make.js', import.meta.url), 'utf8'), { zoneOf } = await import('../tools/web_public/jarvis/make/when.js');
const from = src.indexOf('const SPEECH ='), to = src.indexOf('  function meant(text)'); const town = new Function('zoneOf', 'city', src.slice(from, to) + '; return town;')(zoneOf, (id, of) => ({ op: 'set', id, of })); let bad = 0, n = 0; const ok = (q, v) => { n++; if (!v) { bad++; console.log('FAIL', q, town({ id: 'a' }, q)); } };
for (const q of ['paris', 'new york', 'portland', 'portland, oregon', 'salt lake city', 'in fairview', 'for lisbon', 'san diego', 'boise id', 'las vegas', 'st. louis', 'tokyo']) { const r = town({ id: 'a' }, q); ok(q, r && (r.op === 'set' || r.op === 'town')); }
for (const q of ['paris', 'new york', 'in fairview', 'portland, oregon', 'boise id', 'san diego']) ok(q + ' at once', (town({ id: 'a' }, q) || {}).op === 'set');
for (const q of ['my tooth hurts badly', 'i feel sick', 'call mom', 'what is my balance', 'i owe tony 50 dollars', 'remind me to call the bank', 'open youtube', 'she left me', 'im so tired', "don't know", '301 555 0123', 'my sister is in the hospital', 'https://example.com']) ok(q + ' is no city', town({ id: 'a' }, q) === null);
for (const q of ['bad headache', 'chest pressure', 'divorce papers', 'depressed']) ok(q + ' is asked about first, not sent', (town({ id: 'a' }, q) || {}).op !== 'set');
console.log(`${n - bad}/${n}`); process.exit(bad ? 1 : 0);
