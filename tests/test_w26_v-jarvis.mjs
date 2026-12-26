// Lane v-jarvis (12-26): the plain questions a tired person types on a phone, asked through the real chain (tests/jarvis_world.mjs).
// Every number is computed here from the published files. No network, no key.   node tests/test_w26_v-jarvis.mjs
import fs from 'node:fs';
import path from 'node:path';
import * as W from './jarvis_world.mjs';
import * as T from '../tools/web_public/jarvis/talk.js';
import { execFileSync } from 'node:child_process';
import os from 'node:os';
let n = 0, bad = 0; const ok = (c, m) => { n++; if (!c) { bad++; console.log('  XX ' + m); } };
const J = (p) => JSON.parse(fs.readFileSync(path.join(W.ROOT, 'tools/web_public', p), 'utf8')), c = (x) => Math.round(x).toLocaleString('en-US');
const adr = J('nq/hubs/liquidity.json').adr, vol = J('nq/hubs/vol.json').expected.pts;
const day = J('nq/markets_daily.json').nq.rows.at(-1);
const Q = [
  ['how far does nq move in a day', c(adr) + ' points'], ['whats the average daily range for nq', c(adr) + ' points'], ['whats vix at', 'close to close'],
  ['whats the high of the last day', day[2].toLocaleString('en-US')],
  ['what kills an account', '7 days without a trade'], ['whats a good stop size', '1 tick past'], ['is prop trading a scam', 'fee'],
  ['are meme coins worth it', 'I will not name one'], ['bitcoin price', 'no live crypto'], ['how do i turn kalshi on', 'cannot turn it on'], ['best kalshi bet today', 'None'],
  ['which bot actually makes money', 'ATLAS'], ['whats the win rate of atlas', 'real trades'], ['how much till the 50k passes', 'more to pass'],
  ['is there a trade right now', 'No'], ['plan monday for me', 'Mon'], ['take me to the planner', 'Planner'], ['move everything from today to tomorrow', 'Yes or no?'],
  ['delete my tasks', 'do not wipe'], ['i lost money and im pissed', 'Do nothing with money today'], ['how do i get paid by a client', 'Half first'],
  ['who can see my accounts', 'stay on this phone'], ['make me a millionaire', 'Nobody can promise'], ['how do i cancel a task', 'delete'], ['nvm', 'Okay'],
  ['how many ideas did we reject', J('nq/hubs/research.json').findings.filter((x) => x.v === 'rejected').length + ' of '], ['what are the key NQ levels', 'Above: '], ['what is on my day today', 'Today'], ['is the trading pc on', 'PC'], ['what are interest rates doing', '10-year Treasury'],
  ['whats the difference between rapid and builder', 'you keep 90%'], ['do i need to be awake for the bot', 'PC has to be on'], ['can i lose more than 1000', 'owe nothing'], ['is my phone listening to me', 'microphone only after'],
  ['how much would 5 clients make me', '$' + c(5 * J('agency/offers/offers.json').packages.find((x) => x.id === 'starter').price)], ['do i charge tax to clients', 'depends on the client'], ['i called the bank', 'not on your list'], ['i called the roofer lead', 'Yes or no?'],
];
const f = path.join(os.tmpdir(), `vj-${process.pid}.txt`); fs.writeFileSync(f, Q.map((x) => x[0]).join('\n') + '\n');
const out = execFileSync(process.execPath, [path.join(W.ROOT, 'tests/jarvis_ask.mjs'), '--file', f], { encoding: 'utf8', cwd: W.ROOT, timeout: 58000 }); fs.unlinkSync(f);
const A = new Map(out.split(/^Q /m).slice(1).map((b) => [b.split('\n')[0].trim(), b.split('\n').slice(1).join('\n')]));
for (const [q, want] of Q) { const a = A.get(q) || ''; ok(a.includes(want), `"${q}" says ${want}: ${a.slice(0, 200)}`); ok(!/no_answer|Closest I have|Twin days/.test(a), `"${q}" is a real answer`); ok(!/START_BOT|blitz/i.test(a), `"${q}" names nothing hidden`); }
ok(!(A.get('how far does nq move in a day') || '').includes(`Expect about ${c(vol)}`), 'the options move is never called the day range');
ok(T.dayOf('dec 22', '2026-12-26') === '2026-12-22' && T.dayOf('dec 30', '2026-12-26') === '2025-12-30' && T.dayOf('hello', '2026-12-26') === '', 'dates: the newest such day that is over');
console.log(bad ? `FAIL ${bad} of ${n}` : `v-jarvis: ${n}/${n} passed`); process.exit(bad ? 1 : 0);
