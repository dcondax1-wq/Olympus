// The socket the teams plug into: node tests/test_extra.mjs
import { createExtra } from '../tools/web_public/jarvis/extra/index.js';
let good = 0, all = 0; const ok = (n, v) => { all++; if (v) good++; console.log(`[${v ? 'PASS' : 'FAIL'}] ${n}`); };
const team = (hear, note) => ({ create: () => ({ hear, note }) }), seen = [];
ok('the real teams load and an everyday sentence is nobody\'s', (await createExtra({ OS: null, ask: async () => null }).hear('thanks', {})) === null);
ok('the first team that knows it answers, and says who it was', (await createExtra({ teams: { a: team(async () => null), b: team(async (t) => ({ text: 'b ' + t })), c: team(async () => ({ text: 'c' })) } }).hear('x')).team === 'b');
ok('a fault in one team is stepped over', (await createExtra({ teams: { a: team(async () => { throw new Error('x'); }), z: { create: () => { throw new Error('y'); } }, b: team(async () => ({ text: 'fine' })) } }).hear('x')).text === 'fine');
ok('a team that never answers is left behind', (await createExtra({ late: 50, teams: { a: team(() => new Promise(() => {})), b: team(async () => ({ text: 'fine' })) } }).hear('x')).text === 'fine');
createExtra({ teams: { a: team(async () => null, () => { throw new Error('x'); }), b: team(async () => null, (t, r) => seen.push(t + r.text)) } }).note('q', { text: 'r' }); ok('everybody hears what was said, a fault included', seen[0] === 'qr');
console.log(`${good}/${all}`); process.exit(good === all ? 0 : 1);
