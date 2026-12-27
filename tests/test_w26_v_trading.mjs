// v-trading 2026-12-26: the Dec 2 book-only win, the $921 line and the last report on NQ Trading. Run: node tests/test_w26_v_trading.mjs
import { readFileSync } from 'node:fs';
const W = new URL('../tools/web_public/', import.meta.url), rd = (f) => readFileSync(new URL(f, W), 'utf8');
let bad = 0; const check = (n, ok, d) => { if (!ok) bad++; console.log(`[${ok ? 'PASS' : 'FAIL'}] ${n}${ok ? '' : '  -> ' + JSON.stringify(d)}`); };
const rows = JSON.parse(rd('trading/trades.json')).trades.filter((r) => r.src === 'live' && r.ak === 'atlas25f' && r.day === '2026-12-02');
check('ATLAS Dec 2 is what the account made (about -$1), never the bot book of +$676.20', rows.length === 1 && rows[0].usd === -1, rows);
const pages = ['business/mffucenter.js', 'nq/payouts.js', 'nq/payoutscore.js', 'renaissance/hqcore.js', 'nq/payfan.json', 'nq/payfan_state.json', 'aegis/data/fleet.json'];
check('no payout page or file says $1,352, $923 or 158%', pages.every((f) => !/1,?352|\$923|158 ?%/.test(rd(f))), pages.filter((f) => /1,?352|\$923|158 ?%/.test(rd(f))));
const nq = rd('nq/nq.js'), tr = rd('trading/trading.js');
check('NQ Trading draws the last real report while the PC post is on its way', /async function lastReport/.test(nq) && /S\.home = early \|\| last \|\| home/.test(nq));
check('the Trading page reads the last real report and his pause', /NQ_REAL/.test(tr) && /pauseOf\(/.test(tr) && /nqreal\.js/.test(rd('trading/index.html')));
const todo = ['business/accounts.json', 'business/decisions.json', 'business/goals.json', 'business/week.json', 'renaissance/index.html', 'renaissance/home8.js', 'renaissance/ren-live.js'];
check('no to-do asks him to type his phrase', todo.every((f) => !/type your phrase/i.test(rd(f))), todo.filter((f) => /type your phrase/i.test(rd(f))));
console.log(bad ? `${bad} FAILED` : 'all passed'); process.exit(bad ? 1 : 0);
