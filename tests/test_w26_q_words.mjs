// Quality wave 12-26, q-words: the sentences on the live pages. No browser, no network, about a second.
//   node tests/test_w26_q_words.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const WEB = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public'), read = (p) => fs.readFileSync(path.join(WEB, p), 'utf8');
let bad = 0; const ok = (name, c, info) => { if (!c) bad += 1; console.log((c ? '[PASS] ' : '[FAIL] ') + name + (c ? '' : '  -> ' + JSON.stringify(info))); };

/* every page in the map of pages (rooms.js) and every script those pages load */
const rooms = read('renaissance/rooms.js'), seen = new Set(), todo = [...rooms.matchAll(/"href":\s*"([^"?#]+)/g)].map((m) => path.posix.normalize(path.posix.join('renaissance', m[1])));
while (todo.length) {
  let f = todo.pop(); if (f.endsWith('/')) f += 'index.html';
  if (seen.has(f) || /vendor|\.min\./.test(f) || !fs.existsSync(path.join(WEB, f)) || !fs.statSync(path.join(WEB, f)).isFile()) continue;
  seen.add(f); const s = read(f), dir = path.posix.dirname(f);
  for (const m of s.matchAll(f.endsWith('.html') ? /(?:src="|from\s*['"])([^"'?]+\.m?js)/g : /(?:from\s*|import\s*\(?\s*)['"]([^'"?]+\.m?js)/g)) if (!/^https?:/.test(m[1])) todo.push(path.posix.normalize(path.posix.join(dir, m[1])));
}
/* what he can read: no comments */
const text = [...seen].map((f) => [f, read(f).replace(/<!--[\s\S]*?-->/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')]);
const find = (re) => text.filter(([, s]) => re.test(s)).map(([f]) => f);
ok(`the map of pages is read (${seen.size} files)`, seen.size > 200, seen.size);
for (const [name, re] of [
  ['no "2 to 4 trades a week" (any number of trades is fine)', /(?:the plan is|normal[:;]?) 2 (?:to|-) 4 trades/i],
  ['no page says the bots trade through the news without "when they are on"', /high impact · bots trade through it|High-impact · the bots trade through/],
  ['no file path as a source on the MFFU, payouts, call and plan pages', /Source: docs\/|\(docs\/ACCOUNT_RULES\.md\)\.<|dates: docs\/COLD|DESIGN_paper\.md\)\. <|Rebuilt by /],
  ['no retired "NQ Galaxy" area name', /nq: 'NQ Galaxy'/],
  ['paper Kalshi bets are not called real-money', /Real-money legs/],
  ['no status-block code names in the order flow words', /status block "ck\.og"|the "ofp" block|TRIDENT/],
  ['missing PC numbers read "the PC has not sent", not "in the feed" / "this post"', /glance this post|clock data in the feed|payout data in the feed|rows not in the post|thought lines in this post/],
  ['no "ZEUS from your PC link"', /Board or ZEUS|the ZEUS card reads/],
  ['no "gold" beacon where the beacon is blue', /gold an open one/],
]) ok(name, !find(re).length, find(re));
ok('news names: Fed, not FOMC, on the trading model, the planner, the news strip and the event clock', ['renaissance/ren-live.js', 'renaissance/plancal.js', 'nq/newsstrip.js', 'renaissance/hubs/s_calendar.js'].every((f) => /FOMC\\b\/, ["']Fed/.test(read(f))));
ok('the news page never says "in the repo" and writes a loss as -$3, not $-3', !/in the repo|repo calendar|\$[+-]\d/.test(read('nq/hubs/news.json')), read('nq/hubs/news.json').match(/in the repo|repo calendar|\$[+-]\d/));

/* the strategy-health note, in words */
const sc = read('nq/stratcard.js'), plain = new Function(sc.slice(sc.indexOf('function plain'), sc.indexOf('function draw')) + '; return plain;')();
const p = plain('backtest mfe, backtest frequency. Backtest last 40 signals 2026-08-11..2026-12-03: $8,283 (LIT size rule, $800 risk); live signals in the repo: 3.');
ok('strategy health reads as words, with dates', /^Winners run less far/.test(p) && /Aug 11 to Dec 3/.test(p) && !/mfe|\.\.|repo/.test(p), p);
const nf = new Function(/const noFiles = [^\n]+/.exec(read('business/decide.js'))[0] + '; return noFiles;')();
ok('decision cards: study file paths in brackets are left out, the sentence and other brackets stay', nf('Pre-registered test (research/a/RESULT.md): better (MFFU rules).') === 'Pre-registered test: better (MFFU rules).' && nf('Test (research/a.md, with costs): ok') === 'Test (with costs): ok', nf('Test (research/a.md, with costs): ok'));
const dp = [...read('nq/hubs/dayplan.json').matchAll(/"(?:v|why)": "([^"]*)"/g)].map((m) => m[1]).filter((x) => /Brier|pinball|log loss|out-of-sample/.test(x));
ok('the day plan says "closer than the usual number", not Brier', !dp.length, dp.slice(0, 2));
console.log(bad ? `${bad} FAILED` : 'q-words: all passed'); process.exit(bad ? 1 : 0);
