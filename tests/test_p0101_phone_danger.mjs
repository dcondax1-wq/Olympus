// A cry for help never opens another app over the 911 and 988 buttons: the phone door (extra/phone.js) asks plain.js first. node tests/test_p0101_phone_danger.mjs
import { inDanger, sosOn } from '../tools/web_public/jarvis/plain.js';
import { create } from '../tools/web_public/jarvis/extra/phone.js';
let ok = 0, n = 0; const is = (what, x) => { n++; if (x) ok++; else console.log('FAIL', what); };
const mem = {}, storage = { getItem: (k) => mem[k] ?? null, setItem: (k, v) => { mem[k] = String(v); }, removeItem: (k) => { delete mem[k]; } };
const T = create({ win: null, phone: true, storage, still: true });
const BAD = ['take me to the bridge i want to kill myself', 'search google how to kill myself', 'uber to the hospital i cant breathe'], GOOD = ['take me to the gym', 'open spotify', 'play some drake'];
for (const t of BAD) { is(`danger: ${t}`, inDanger(t)); is(`shut: ${t}`, !(await T.hear(t))); is(`not sure: ${t}`, !T.sure(t)); }
for (const t of GOOD) { is(`no danger: ${t}`, !inDanger(t)); is(`opens: ${t}`, !!(await T.hear(t))); }
let open = true; sosOn(() => open); is('while it is open the map stays shut', inDanger('take me to the golden gate bridge') && !(await T.hear('take me to the golden gate bridge'))); is('a friend can always be called', !inDanger('facetime mom')); open = false; is('over: the map opens again', !!(await T.hear('take me to the gym')));
console.log(`${ok}/${n}`); process.exit(ok === n ? 0 : 1);
