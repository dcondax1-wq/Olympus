// JARVIS on every page, what a number MEANS (loaded with anywhere-point.js). One line per kind of number: the words that name it on a page, what it
// is in plain words, what moves it, and a verdict only where a published rule or plain arithmetic gives one. No number of his is written here: the
// account rules are MFFU's own (docs/ACCOUNT_RULES.md, checked 2026-12-02), the rest is what the word means everywhere.
//   term(x, page)  -> { id, name, what, moves } | null       x = a number from anywhere-numbers.js
//   judge(x)       -> { w: 'good' | 'bad' | 'watch' | 'info', t } | null
//   share(x)       -> "$429 of $1,350 is 32%. $921 to go."   luck(x) -> how far luck alone moves a percentage of n cases
//   word(text)     -> the same for a word he tapped or picked
// Pure: runs in node. Test: tests/test_w26_j-anywhere.mjs
const T = [
  // accounts and payouts
  ['room', 'Room', /\broom\b( left| to (the )?floor)?|left to lose|before the floor|to floor/i, 'What this account can still lose before MFFU closes it. The floor follows the best closing balance up, never down.', 'A losing trade shrinks it. A higher close lifts the floor behind you.'],
  ['closes', 'The floor', /account closes|\bfloor\b/i, 'The balance at which MFFU closes the account. It only ever moves up, at the day\'s close.', 'A new best closing balance lifts it, until it stops for good near the start balance.'],
  ['topass', 'To pass', /to pass|left to pass|closest pass|profit target/i, 'The profit still missing before MFFU funds this account.', 'Only closed profit counts. A losing day adds to it.'],
  ['topayout', 'To a payout', /to (a |the |first |next )*payout|to first payout|payout.*to go|from (its|the) first payout|\bto go\b/i, 'The profit still missing before the first payout can be asked for.', 'Only closed profit counts, and MFFU also wants no single day to be more than half of the profit.'],
  ['buffer', 'Buffer', /\bbuffer\b/i, 'Profit that has to stay in a funded account. Only what stands above it can be paid out.', 'It is MFFU\'s fixed rule for the plan. It does not move.'],
  ['payline', 'Payout line', /payout line|first \$?250|full ask|^first payout$|then \$?1,000|then asks/i, 'The profit at which a payout of that size can be asked for.', 'It is fixed by MFFU\'s rules, not by the market.'],
  ['ask', 'Ask for now', /ask for now/i, 'What MFFU would let you request today. $0 means the payout line is not reached.', 'Closed profit above the buffer.'],
  ['paid', 'Paid out', /paid to you|paid out|payouts? received|really made/i, 'Money that has landed with you. An account\'s profit is not money until it is paid out.', 'Only a paid payout.'],
  ['passch', 'Pass chance', /pass(ing)? chance|chance to pass|odds to pass/i, 'How often this account passed when the bot\'s tested trades were replayed many times. An estimate, not a promise.', 'The balance today, the room left, and which past years the test uses.'],
  ['paych', 'Payout chance', /payout by|any payout|chance.*payout|payout.*chance|no payout/i, 'How often that happened when the plan was replayed many times on tested trades. An estimate.', 'The room left, how soon the bots trade again, and luck.'],
  ['best', 'Best day share', /best day|consistency/i, 'The biggest day as a share of all the profit. MFFU wants profit spread over several days before it pays.', 'More green days bring it down.'],
  ['dll', 'Daily loss limit', /daily loss|\bdll\b/i, 'The most this account may lose in one day. On these plans it pauses the day; it does not close the account.', 'Resets at 6:00 PM ET.'],
  ['mprofit', 'MFFU profit', /^sim funded$|profit \(mffu|mffu (balance|profit)|funded profit/i, 'The profit since the account was funded. MFFU shows a funded account from $0, so this is not a $25,000 balance.', 'Closed trades and payouts.'],
  ['balance', 'Balance', /\bbalance\b|\bequity\b|^eval$/i, 'What the account holds now, on MFFU\'s books. It is not money you can take out.', 'Closed trades, minus fees.'],
  ['deadline', 'Days left', /days? left|last day|need(s)? a trade|7-day|day rule|(^|, )in days?$/i, 'MFFU can close an account that has no trade for 7 days. This is the time left on that clock.', 'Any trade restarts the 7 days.'],
  // trades
  ['stop', 'Stop', /\bstop\b(?! pool)/i, 'The price where a losing trade is closed by itself. It is what caps the loss.', 'It is set when the trade opens, one tick past the sweep.', (x) => x.kind !== 'pct'],
  ['entry', 'Entry', /\bentry\b|\bentered\b/i, 'The price the trade was opened at.', 'Fixed once the order fills.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['target', 'Target', /\btarget\b/i, 'The price where a winning trade is closed by itself.', 'It is set when the trade opens.', (x) => x.kind !== 'pct'],
  ['pf', 'Profit factor', /\bpf\b|profit factor/i, 'All winning dollars divided by all losing dollars. 1.00 is break-even.', 'One or two very big winners can lift it, so look at the number of trades beside it.'],
  ['win', 'Win rate', /win(ning)? ?rate|\bwins?\b.*%|% (won|wins)|\bwon\b|winners\b|\bwin$/i, 'The share of trades that made money. It says nothing alone: a bot can win 35% and still make money when winners are bigger.', 'The size of the target: a far target wins less often and pays more.'],
  ['dd', 'Drawdown', /draw ?down(?! room)|\bdd\b|max loss|worst (drop|fall)|below its best|from (the|its) peak/i, 'The fall from the best point to the lowest point after it.', 'A losing streak. It only heals with a new best.'],
  ['exp', 'Per trade', /per trade|expectancy|avg(\.|erage)? trade|a trade\b/i, 'The average result of one trade, wins and losses together.', 'Costs and the few biggest trades.'],
  ['pmonth', 'A month', /\/ ?mo(nth)?\b|a month|per month|monthly/i, 'The average for one month. Real months land far above and below it.', 'How many months it was measured on.'],
  ['perweek', 'Trades a week', /\/ ?w(ee)?k\b|\bwk\b|trades? (a|per) week/i, 'How often it trades. Few trades means a slow answer on whether it works.', 'The rules: every extra condition trades less.'],
  ['trades', 'Trades', /\btrades\b|\bsetups?\b/i, 'How many trades stand behind the other numbers. Under about 100, luck can explain most results.', 'More days of data.', (x) => x.kind === 'count'],
  ['net', 'Net result', /\bnet\b|^(open |settled )?profit$|total p&?l|\bp&?l\b|closed today|made this week/i, 'What is left after the losing trades and the costs.', 'A few big trades usually make most of it.'],
  ['pval', 'Chance of luck', /\bp ?[=<]|p-value|placebo|holm/i, 'How often plain luck gives a result this good. Under 0.05 is the usual bar, and testing many ideas makes that bar stricter.', 'More trades, and how many ideas were tried.'],
  ['variants', 'Variants tried', /variants?|ideas tested|strategies tested/i, 'How many versions were tried. The more you try, the more look good by luck alone.', 'Every new test.'],
  ['survived', 'Survived', /survived|survivors?|held up|\bpassed\b/i, 'How many ideas were still good after every check. Most ideas fail, and that is the normal result.', 'How strict the checks are.'],
  ['risk', 'Risk', /\brisk\b|at risk/i, 'What is lost if every open stop is hit.', 'Position size and the distance to the stop.'],
  ['sharpe', 'Sharpe', /sharpe/i, 'Profit measured against how bumpy the way there was. Above 1 a year is good, and "deflated" means it was cut down for the number of ideas tried.', 'Smoother months lift it.'],
  ['corr', 'Correlation', /correlation/i, 'How much two things move together: 1 is in step, 0 is not at all, −1 is opposite.', 'More shared days of data.'],
  ['neigh', 'Neighbours', /neighbou?rs/i, 'The same idea with its settings moved a little. A real edge still works there, a lucky one falls apart.', 'Only a new test.'],
  ['blown', 'Blown', /\bblown\b|dies|account lost/i, 'The account hit its floor and MFFU closed it.', 'Losses before enough profit is built.'],
  ['worth', 'What it is worth', /what it.?s worth|why it pays/i, 'An estimate of what this choice brings in, from tested trades. Not a promise.', 'The odds and prices behind it.'],
  ['speed', 'Replay speed', /\bspeed\b/i, 'How fast the picture plays back.', 'You do.'],
  ['wl', 'Won or lost', /\bwon\b|\blost\b|\bwins?\b|\bloss(es)?\b/i, 'How many trades ended that way. A few trades say little about the bot.', 'The next closed trade.', (x) => x.kind === 'count' && x.n < 2000],
  ['closed', 'Trade result', /closed \(|closed today|\bclosed$|target hit|last trade|twin \$/i, 'What that made or lost after costs.', 'It is done: it does not move any more.', (x) => x.kind === 'money'],
  ['openp', 'Open profit', /open (sim )?profit/i, 'What open trades or accounts are ahead by. It is not money until it is closed and paid out.', 'The market, until it closes.', (x) => x.kind === 'money'],
  ['cushion', 'Cushion', /cushion/i, 'How much can still be lost before MFFU closes something, added up over the accounts named.', 'Losses shrink it. A higher close lifts the floor behind you.', (x) => x.kind === 'money'],
  ['blowup', 'Chance it blows up', /blow-?up|blows up/i, 'How often the account hit its floor when the plan was replayed many times on tested trades. An estimate.', 'The room left and the size of each trade.', (x) => x.kind === 'pct'],
  ['like', 'If the market is like that', /20\d\d[-\w]*[- ]like|bad years|in a 20\d\d.* market/i, 'The tested chance if the market behaves like those years. Nobody knows which kind comes next, so read both.', 'Which past years the test replays, and the room left.', (x) => x.kind === 'pct'],
  ['spread', 'Range of outcomes', /\bmiddle\b|percentile|good 10 in|bad 10 in/i, 'From many replays: the middle one, with a bad and a good one beside it. The real one can land outside.', 'Luck, and the kind of market.', (x) => x.kind === 'money'],
  // the market
  ['vix', 'VIX', /\bvix\b/i, 'How much movement traders expect in the S&P 500 over the next 30 days. High means bigger, faster moves both ways.', 'News and falling prices push it up. Quiet days let it sink.'],
  ['vxn', 'VXN', /\bvxn\b/i, 'The same as the VIX, for the Nasdaq 100. It is nearly always the higher of the two.', 'News, big-tech earnings and falling prices.'],
  ['gamma', 'Dealer gamma', /gamma|\bgex\b|^bn$|\bbn\b/i, 'How the big option dealers must hedge, in billions of dollars per 1% move. Above zero they lean against moves, below zero they push with them.', 'Options that expire or get bought, and where price stands.'],
  ['dix', 'Dark pool buying', /\bdix\b|dark.?pool/i, 'The share of off-exchange volume that looks like buying.', 'Large quiet orders.'],
  ['exprange', 'Expected range', /expected (one-day |day|move)|usually covers|options price|\brange\b|\badr\b|expect a|middle half/i, 'How far NQ usually travels in a day like this, from low to high. It says how far, not which way.', 'The VXN, news on the calendar and the last days\' ranges.'],
  ['poc', 'Point of control', /\bpoc\b|high-volume|volume node/i, 'The price where most contracts changed hands. Price often comes back to it.', 'New volume at another price.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['vah', 'Value area', /\bva[hl]\b|value area/i, 'The edges of the band where about 70% of the volume traded.', 'It is fixed once the session ends.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['vwap', 'VWAP', /\bvwap\b/i, 'The average price paid so far, weighted by volume. Above it, buyers of the day are ahead.', 'Every trade, most of all big ones.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['pdh', 'Yesterday\'s edge', /\bpd[hl]\b|prior.?(day|session|rth) (high|low)|overnight (high|low)|opening.?range|asia (high|low)|london (high|low)/i, 'A high or low that many traders watch. Stops often rest just past it.', 'It is fixed. What matters is whether price trades through it.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['gap', 'Opening gap', /gap fill|\bgap\b/i, 'The empty space between one close and the next open. Price often trades back through it.', 'News while the market was closed.', (x) => x.kind !== 'pct'],
  ['gapfill', 'Gap filled', /gap fill|\bgap\b/i, 'How often price came back to close an opening gap like this one.', 'The size of the gap: small ones fill far more often.', (x) => x.kind === 'pct'],
  ['swept', 'Swept level', /\bswept\b/i, 'Price ran past this level, took the orders there, and this is when.', 'It is history: it does not move.'],
  ['absorbed', 'Absorbed', /absorb/i, 'Large orders soaked up the push at this price, so it stopped moving.', 'It is a record of what was traded there.'],
  ['delta', 'Delta', /\bdelta\b/i, 'Contracts bought at the ask minus contracts sold at the bid. Plus means buyers were the pushy side.', 'Every market order.'],
  ['visit', 'Chance of a visit', /likely visit|magnet|\bhit\b|\btouch(es|ed)?\b|gets taken|\btaken\b|(high|low)( gets)? taken|overnight (high|low)|touch/i, 'How often price reached a level like this one in the past. Closer levels get hit more often, that is most of it.', 'Distance and how wild the day is.'],
  ['liq', 'Liquidity', /\bliquidity\b|stop pool/i, 'How far away the level is where stop orders are likely resting.', 'Price moving towards it or away from it.', (x) => x.kind === 'price' || x.kind === 'count'],
  ['nqprice', 'NQ price', /\bnq\b|last on file|\bhigh\b|\blow\b|\bprice\b/i, 'A price of the Nasdaq 100 future. One point is $20 on NQ and $2 on the micro.', 'The market.', (x) => x.kind === 'price'],
  ['yield', 'Yield', /\b(\d+|real \d+)[- ]?(year|y)\b|yield|treasury/i, 'The yearly interest the US pays on this debt. Rising yields often weigh on tech stocks.', 'The Fed, inflation numbers and auctions.', (x) => x.kind === 'pct' || x.unit === 'bp'],
  ['newsmove', 'Move on the news', /\bNQ ~|^in 5 min|~ in 5 min|on those afternoons|day after one/i, 'How far NQ usually moved after past releases like this one, up or down. It says how far, not which way.', 'How big the surprise in the news is.'],
  ['usual', 'Against the usual', /(below|above|than|its) (the )?(usual|normal)|usual is/i, 'How today compares with an ordinary day. The further from ordinary, the more it is worth a look.', 'Today\'s reading and what counts as usual, which both move.'],
  ['testing', 'In testing', /in testing|still testing|being tested/i, 'Ideas that have no answer yet. Nothing here is traded.', 'A finished test: kept or rejected.'],
  ['hub', 'Data hub number', /^hub\b/i, 'Which of the data hubs this page is, and how many there are.', 'Only a new hub.', (x) => x.kind === 'count' && x.n < 60],
  ['curve', 'Yield curve', /2s ?10s|yield curve/i, 'The 10-year yield minus the 2-year yield. Below zero has often come before a recession.', 'What traders expect the Fed to do.'],
  // forecasts and research
  ['right', 'Hit rate', /forecasts? right|\bright\b|hit rate|\bcorrect\b/i, 'How often the forecast came true. Compare it with always guessing the usual outcome.', 'More graded days.'],
  ['brier', 'Forecast score', /brier|pinball|calibrat/i, 'How far the forecast odds were from what happened. Lower is better, 0 is perfect.', 'More graded days.'],
  ['notes', 'Research notes', /\bnotes?\b|write-ups?|knows/i, 'How many notes are on file. A count of work done, not of results.', 'Every new write-up.'],
  // Kalshi
  ['cents', 'Kalshi price', /¢|cents|\bfair\b(?!-value)/i, 'The price of a contract that pays $1.00 if it comes true. 69¢ means the market says about 69 in 100.', 'What other people bid.'],
  ['edge', 'Edge', /(^|[^o] )edge\b|per \$1(?![\d,])|after costs/i, 'What a bet is worth on average after its costs. Below zero it loses money over time.', 'The price, the fee and how sure the estimate is.'],
  ['bank', 'Bankroll', /bankroll|paper account|\bavailable\b|in open bets|\ba bet\b/i, 'Money set aside for these bets only.', 'Settled bets.'],
  ['scan', 'Contracts checked', /contracts checked|order books read|nobody is quoting|closing now/i, 'How many Kalshi contracts the last scan looked at in this step.', 'The time of day and what is listed.'],
  // the agency
  ['forecast', 'If every lead signed', /if (all|every)|open leads? signed|forecast/i, 'What it would be worth if every open lead said yes. A ceiling, not what to expect.', 'New leads, lost leads and your prices.', (x) => x.kind === 'money' || x.kind === 'count'],
  ['leads', 'Leads', /\bleads?\b|shops to decide|to call/i, 'Local businesses with a weak or missing website that you could contact.', 'The nightly search adds, your calls remove.'],
  ['offer', 'Your price', /\bprice$|the offers?\b|starter site|growth site/i, 'What you charge a client for this package.', 'Your price list.', (x) => x.kind === 'money'],
  ['care', 'Care plan', /care plans?/i, 'What clients pay every month to keep a site running and looked after.', 'A new client, or one that leaves.'],
  ['setup', 'Setup price', /\bsetup\b/i, 'Paid once, when the site is built.', 'Your price list.', (x) => x.kind === 'money'],
  ['calls', 'Calls', /\bdials?\b|conversations|\bcalled\b|demos today|closes this week|\bproposal\b/i, 'Your calling count next to its goal.', 'Only your own calls.'],
  // money and tax
  ['setax', 'Self-employment tax', /\bse tax\b|self-employment/i, 'Social Security and Medicare for people who work for themselves.', 'Your profit for the year.'],
  ['tax', 'Tax', /\btax(es)?\b|set aside/i, 'Money to keep apart, so the tax bill does not surprise you. An estimate, not tax advice.', 'Your profit, your other income and your state.'],
  ['cost', 'Cost', /\bcosts?\b|\bfees?\b|spent|expenses?|biggest cost/i, 'Money that went out.', 'New accounts, resets and tools.'],
  // upkeep
  ['fresh', 'How old it is', /last (heard|read|pc report|wrote)|updated|built|\bago\b|hubs? fresh|posts? every/i, 'When this was last written. Older than a day means: read it as history.', 'The PC or the nightly run writing a new one.'],
  ['paused', 'Paused until', /paused until|no new trades until/i, 'Your own pause. The strategies take no trade before it ends.', 'Only you change it.'],
];
const usd = (n) => (n < 0 ? '−' : '') + '$' + Math.abs(Math.round(n)).toLocaleString('en-US');
const near2 = (a, b) => Math.abs(a - b) < .005;
/* which kinds of number a word can be about: $ money, % share, c count, d a count with decimals, p price, r, x times, t points, h hours or days */
const FOR = Object.fromEntries('closes:$ topass:$ topayout:$ buffer:$ payline:$ ask:$ paid:$ passch:% paych:% best:%$ dll:$ mprofit:$ balance:$ stop:pt entry:p target:pt pf:d win:% dd:$%r exp:$r% pmonth:$ net:$r% pval:d% variants:c survived:c risk:$% sharpe:d corr:d blown:$% worth:$% speed:x vix:cd vxn:cd gamma:$d dix:% exprange:$%t poc:p vah:p vwap:p pdh:p gap:pt swept:p absorbed:pc delta:c visit:% liq:p right:%c brier:%d notes:c cents:cd edge:$%d bank:$% scan:cp leads:c care:$ calls:c setax:$% tax:$% cost:$ fresh:h curve:t% newsmove:t usual:%xdc testing:c room:$% paused:h'.split(' ').map((a) => a.split(':')));
const letter = (x) => x.kind === 'money' ? '$' : x.kind === 'pct' ? '%' : x.kind === 'price' ? 'p' : x.kind === 'r' ? 'r' : x.kind === 'times' ? 'x' : /^(p(oin)?ts?|points|bp)$/.test(x.unit) ? 't' : /^(h|hours?|min|minutes?|mins?|d|days?|s|sec|weeks?|w)$/.test(x.unit) ? 'h' : /\.\d/.test(x.value) ? 'd' : 'c';
const pack = (t) => ({ id: t[0], name: t[1], what: t[3], moves: t[4] });
/** what kind of number it is: its caption first, then its card, then the sentence it stands in (its own words only) */
export function term(x) {
  if (x.kind === 'name') return null;
  const time = x.kind === 'date' || x.kind === 'clock', L = letter(x), fits = (t) => (!t[5] || t[5](x)) && (time || !FOR[t[0]] || FOR[t[0]].indexOf(L) >= 0) && (!time || /^(deadline|paused|fresh|swept)$/.test(t[0])) && (t[0] !== 'deadline' || time || x.kind === 'count' && x.n <= 31 && !/^[+−–-]/.test(x.value));
  if (/^0\d$/.test(x.value) || L === 'c' && String(x.line || x.label || '').indexOf(`${x.value}-day`) >= 0) return x.value.length === 2 && x.value[0] === '0' ? { id: 'step', name: 'Part', what: 'The number of this part of the page, not a result.', moves: '' } : null;
  if (L === 't' && x.unit !== 'bp' && /pool|\bliquidity\b|\bnode\b|\bvalue\b|asia|london|round number|prior|prev(ious)? day|\bpd[hl]\b|overnight (high|low)/i.test(x.prose ? '' : `${x.label} ${x.head}`)) return { id: 'dist', name: 'Distance', what: 'How far price is from that level, in NQ points. Plus is above the price, minus is below it.', moves: 'Every move of NQ.' };
  /* in a sentence: only the words between this number and the ones beside it */
  const val = String(x.value || ''); let around = '', at = 0;
  if (x.prose) { const l = String(x.line || ''), i = x.at >= 0 ? x.at : l.indexOf(val); if (i < 0) around = x.label; else { const a = l.slice(Math.max(0, i - 40), i).split(/\d|[.;!?] | · /).pop(), b = l.slice(i + val.length, i + val.length + 40).split(/\d|[.;!?] | · /)[0]; around = a + val + b; at = a.length; } }
  /* the caption: the term whose words stand first and longest in it */
  for (const src of [x.prose ? around : x.label, x.prose ? '' : x.head]) {
    if (!src) continue; let best = null, score = 0;
    for (const t of T) { if (!fits(t)) continue; const m = t[2].exec(src); if (!m) continue; const gap = x.prose ? Math.max(m.index - at - val.length, at - m.index - m[0].length) : 0; if (gap > 16) continue; const d = x.prose ? Math.min(Math.abs(m.index - at - val.length), Math.abs(at - m.index - m[0].length)) : 0, s = m[0].length * (x.prose ? 1 : 3) - d * .5 + 40 - (/^(nqprice|trades|stop|net)$/.test(t[0]) ? 6 : 0); if (s > score) { score = s; best = t; } }
    if (best) return pack(best);
  }
  if (x.ord) return { id: 'step', name: 'Step', what: 'Its place in this list, not a result.', moves: '' };
  if (x.kind === 'price') return pack(T.find((t) => t[0] === 'nqprice'));
  if (x.kind === 'r') return { id: 'r', name: 'R', what: 'The result counted in risks. 1R is what the trade could lose at its stop, so +2R made twice that and −1R lost it all.', moves: 'Only the exit price.' };
  if (/^p(oin)?ts?$/.test(x.unit) || x.unit === 'points') return { id: 'points', name: 'NQ points', what: 'How far NQ moved. One point is worth $2 on a micro contract and $20 on a full one.', moves: 'The market.' };
  if (x.unit === 'bp') return { id: 'bp', name: 'Basis points', what: 'Hundredths of a percent: +19 bp is 0.19 of a point more interest.', moves: 'Bond prices.' };
  const size = (/\b(25|50)k\b/i.exec(x.label) || [])[1]; if (x.kind === 'money' && size && Math.abs(x.n / size / 1000 - 1) < .15) return { id: 'acct', name: 'Account', what: 'Where this account stands. The money in it is MFFU\'s until a payout lands.', moves: 'Closed trades.' };
  if (x.kind === 'money' && /^[+−–-]/.test(val) && !x.prose && /\b(25|50)k\b|^(zlarior|atlas)\b/i.test(`${x.label} ${x.head}`)) return { id: 'net', name: 'Net result', what: 'What this account won or lost over the time this page shows.', moves: 'Closed trades, minus fees.' };
  if (x.kind === 'money' && /^[+−–-]/.test(val) && !x.prose && /^(Mon|Tue|Wed|Thu|Fri|Sat|Sun|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d+( - .*)?)$/i.test(x.label)) return { id: 'net', name: 'Net result', what: 'What was won and lost in that time, added up.', moves: 'A few big trades usually make most of it.' };
  return null;
}
/** points of NQ in dollars: "+195 points is $390 on one micro" */
export function dollars(x) { const A = Math.abs(x.n); return /^p(oin)?ts?$|^points$/.test(x.unit) && A > 0 && A < 5000 ? `${x.value.replace(/^[+−–-]/, '').replace(/ ?(points?|pts?)$/, '')} points is ${usd(A * 2)} on one micro contract.` : ''; }
/* whole words, for a word he tapped or marked (not for the number beside it) */
const WORDS = [
  ['Fair-value gap', /^(fair[- ]value gaps?|fvgs?)$/i, 'Three candles in a row where the first and the third do not overlap: price moved so fast it left a gap. It often comes back to it.'],
  ['Liquidity', /^((buy|sell)[- ]side )?liquidity$|^stop pools?$/i, 'Stop orders waiting in one place: buy-side sits above old highs, sell-side below old lows. Big orders like to fill there.'],
  ['Sweep', /^(liquidity )?(sweep|swept|stop run)s?$/i, 'Price runs just past an old high or low, sets off the stops there, and turns back.'],
  ['Order block', /^order blocks?$/i, 'The last candle the other way before a strong move. Some traders wait for price to come back to it.'],
  ['Imbalance', /^imbalances?$/i, 'Much more buying than selling at a price, or the other way round.'],
  ['Eval', /^(eval|evals|evaluation|challenge)$/i, 'The test account. Reach the profit goal without touching the floor and MFFU gives you a funded one.'],
  ['Funded', /^(sim[- ])?funded( account)?$/i, 'The eval is passed. The account starts at $0 profit, and part of what it makes can be paid out.'],
  ['Payout', /^(first )?payouts?$/i, 'Real money MFFU sends you out of a funded account\'s profit, once its minimum is reached.'],
  ['Keep-alive trade', /^keep[- ]alives?( trades?)?$/i, 'One tiny trade so an account is not closed for sitting still 7 days.'],
  ['MNQ, the micro', /^(mnq1?!?|micros?|micro contracts?)$/i, 'The small Nasdaq 100 future: $2 for every point. The full one, NQ, is $20 a point.'],
  ['NQ', /^nq1?!?$/i, 'The Nasdaq 100 future: $20 for every point. Ten micros (MNQ) make one NQ.'],
  ['Tick', /^ticks?$/i, 'The smallest step NQ can move: a quarter of a point, $0.50 on a micro.'],
  ['Slippage', /^slippage$/i, 'The difference between the price you wanted and the price you got.'],
  ['Skew', /^skew$/i, 'How much more traders pay for protection against a fall than for a bet on a rise.'],
  ['Term structure', /^term structure$/i, 'Expected swings soon against expected swings later. Soon above later usually means stress.'],
  ['Walk-forward', /^walk[- ]forward$/i, 'A test that picks its settings on old data and is judged only on the data after it.'],
  ['Volume profile', /^volume profile$/i, 'How much was traded at each price, drawn sideways.'],
  ['RTH', /^rth$/i, 'The main New York session, 9:30 AM to 4:00 PM ET.'],
  ['Regime', /^regimes?$/i, 'The kind of market it is now: calm or wild, trending or going sideways.'],
  ['Backtest', /^back[- ]?tests?$/i, 'The rules run over old prices. It shows what would have happened, not what will.'],
];
export function word(text) {
  const s = String(text || '').trim(); for (const w of WORDS) if (w[1].test(s)) return { name: w[0], what: w[2], moves: '' };
  if (!s || s.length > 60) return null; let best = null, n = 0;
  if (/^R$/.test(s)) return term({ kind: 'r', label: '', value: '1R' });
  for (const t of T) { const m = t[2].exec(s); if (m && m[0].length > n && m[0].length * 2.4 >= s.length) { best = t; n = m[0].length; } }
  return best ? pack(best) : null;
}
/* MFFU's own numbers by plan: 25K and 50K on Builder and Rapid EOD (docs/ACCOUNT_RULES.md, 1 to 5) */
const PLAN = { 25: { loss: 1000, target: 1500 }, 50: { loss: 2000, target: 3000 } };
export function plan(x) { const m = /\b(25|50)k\b/i.exec(`${x.head || ''} ${x.label || ''}`); return m ? PLAN[m[1]] : null; }
/** a verdict, only where a rule or arithmetic gives one */
export function judge(x) {
  const t = term(x), id = t && t.id, n = x.n, P = plan(x), A = Math.abs(n);
  if (!t || !isFinite(n)) return null;
  if (id === 'room' && x.kind === 'money') {
    if (!P) return n <= 0 ? { w: 'bad', t: 'Nothing left: the account is closed or about to be.' } : null;
    const p = Math.round(A / P.loss * 100); if (p > 150) return null;
    return p < 35 ? { w: 'bad', t: `Tight: ${p}% of the ${usd(P.loss)} this plan starts with.` } : p < 60 ? { w: 'watch', t: `Fair: ${p}% of the ${usd(P.loss)} this plan starts with.` } : { w: 'good', t: `Healthy: ${p}% of the ${usd(P.loss)} this plan starts with.` };
  }
  if (id === 'topayout' && !x.prose && x.kind === 'money' && x.value.indexOf('+') < 0 && /\batlas\b/i.test(`${x.head || ''} ${x.label || ''}`) && A > 0 && A < 1350) { const p = Math.round((1 - A / 1350) * 100); return { w: p >= 60 ? 'good' : 'info', t: `${p}% of the way: ${usd(1350 - A)} made of the $1,350 where a 25K can first ask for $250.` }; }
  if (id === 'topass' && x.kind === 'money' && P && x.value.indexOf('+') < 0) { const p = Math.round((1 - A / P.target) * 100); return A > P.target * 2 ? null : A >= P.target ? { w: 'watch', t: `Not started: this plan needs ${usd(P.target)}, and the account is ${A > P.target ? usd(A - P.target) + ' under its start' : 'at its start'}.` } : p < 1 ? { w: 'info', t: `Just started: ${usd(P.target - A)} made of the ${usd(P.target)} this plan needs.` } : { w: p >= 60 ? 'good' : 'info', t: `${p}% of the way: ${usd(P.target - A)} made of the ${usd(P.target)} this plan needs.` }; }
  const dec = /^\d*\.\d+$/.test(x.value), sign = /^[+−–-]/.test(x.value);
  if (id === 'pf' && x.kind === 'count' && dec && A < 30) return n === 1 ? { w: 'watch', t: 'Break-even: it made what it lost.' } : n < 1 ? { w: 'bad', t: 'Below 1.00: it lost money.' } : n < 1.15 ? { w: 'watch', t: `Thin: ${usd(n * 100)} won for every $100 lost.` } : { w: 'info', t: `Above break-even: ${usd(n * 100)} won for every $100 lost.` };
  if (id === 'pval' && x.kind === 'count' && dec && n <= 1 && n !== .05) return n < .05 ? { w: 'good', t: 'Under 0.05: luck alone rarely does this.' } : { w: 'bad', t: 'Above 0.05: luck alone can do this.' };
  if (id === 'vix' && !/high|low|peak/i.test(x.label) && dec && A > 5 && A < 100 && x.kind === 'count') return n < 15 ? { w: 'good', t: 'Calm: under 15.' } : n < 20 ? { w: 'info', t: 'Normal: between 15 and 20.' } : n < 30 ? { w: 'watch', t: 'Nervous: between 20 and 30.' } : { w: 'bad', t: 'Stormy: over 30.' };
  if (id === 'gamma' && x.kind === 'count' && A < 60 && /^[+−–-]/.test(x.value)) return n >= 0 ? { w: 'good', t: 'Above zero: dealers calm the market.' } : { w: 'watch', t: 'Below zero: dealers make moves bigger.' };
  if (id === 'deadline' && !x.prose && (plan(x) || /left/i.test(x.label)) && /^(in )?days?( left)?$/i.test(x.label) && A < 8) return n <= 1 ? { w: 'bad', t: 'Last day.' } : n <= 3 ? { w: 'watch', t: 'Soon.' } : { w: 'good', t: 'Time enough.' };
  if (id === 'edge' && (x.kind === 'count' || x.kind === 'pct' || x.kind === 'money') && /^[−–-]/.test(x.value) && !/ to /.test(x.label)) return { w: 'bad', t: 'Below zero: not worth betting.' };
  if (id === 'trades' && /^[1-9][\d,]*$/.test(x.value) && /(^|, )(closed )?trades$/i.test(x.label) && !x.prose && !/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b/.test(x.head)) return n < 30 ? { w: 'watch', t: 'Very few: treat every result here as luck until there are more.' } : n < 100 ? { w: 'watch', t: 'Few: luck can still explain most of it.' } : { w: 'info', t: 'Enough to start trusting the averages.' };
  if (id === 'win' && x.kind === 'pct' && n >= 1 && n <= 99) return { w: 'info', t: `It breaks even when the average winner is ${((100 - n) / n).toFixed(1)} times the average loser.` };
  return null;
}
/** "A of B", "A / B" in the words round it: the share, and what is missing */
export function share(x) {
  const s = String(x.line || ''), num = '\\$?\\d[\\d,]*(?:\\.\\d+)?', m = new RegExp('(' + num + ')(?:\\s+/\\s+| of (?:the )?|\\s+out of )(' + num + ')(?![\\d%:/-])').exec(s);
  if (!m || m[1].indexOf('$') !== m[2].indexOf('$') || s.slice(m.index + m[0].length).charAt(0) === '%') return null;
  const v = String(x.value).replace(/^[+−–-]/, ''); if (v !== m[1] && v !== m[2]) return null;
  const a = parseFloat(m[1].replace(/[$,]/g, '')), b = parseFloat(m[2].replace(/[$,]/g, '')), d = m[1].charAt(0) === '$' ? '$' : '';
  if (!(b > 1) || a >= b || !d && (!a || a % 1 || b % 1) || /^[+−–-]/.test(x.value) || /\/\s*(19|20)\d\d$/.test(m[0]) || /step|page|hub/i.test(s.slice(Math.max(0, m.index - 6), m.index))) return null;
  return { a, b, pct: a / b * 100, t: `${m[1]} of ${m[2]} is ${Math.round(a / b * 100)}%.${d && a < b ? ` ${usd(b - a)} to go.` : ''}` };
}
/** a percentage measured on n cases: how far luck alone moves it (95 in 100), Wilson's interval. n must stand beside it */
export function luck(x) {
  if (/^[+−–-]/.test(x.value) || /better|worse|over the market|faster|brier|p ?[=<]/i.test(x.line || '')) return null;
  const s = share(x), rate = /right|won|\bwins?\b|hit|touch|taken|correct|payout|pass|with the|closed|filled|absorb/i.test(`${x.label} ${x.line}`);
  let p, n;
  if (x.kind === 'pct' && rate && x.n > 0 && x.n < 100) {
    const l = String(x.line || ''), i = l.indexOf(x.value), m = /^[^\d.;,]{0,12}(?:\bn ?= ?|\bof (?:the )?|\bin |\bover )(\d[\d,]*)\b(?! ?%| ?(?:min|h|d|day|days|month|months|year|years|points?|pts)\b)/i.exec(l.slice(i < 0 ? l.length : i + x.value.length));
    if (!m) return null; p = x.n / 100; n = +m[1].replace(/,/g, '');
  } else if (s && rate && x.unit !== '$' && s.b < 5000) { p = s.a / s.b; n = s.b; } else return null;
  if (!(n >= 5) || n > 1e6 || n >= 1900 && n <= 2100) return null;
  const z = 1.96, d = 1 + z * z / n, c = (p + z * z / (2 * n)) / d, h = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d, lo = Math.max(0, Math.round((c - h) * 100)), hi = Math.min(100, Math.round((c + h) * 100));
  return { n, lo, hi, t: `Measured on ${n.toLocaleString('en-US')} cases: the true rate can be anywhere from ${lo}% to ${hi}%.${lo < 50 && hi > 50 ? ' A coin flip is inside that.' : ''}` };
}
/** two numbers he tapped, side by side */
export function compare(a, b) {
  const same = a.kind === b.kind && isFinite(a.n) && isFinite(b.n), out = [];
  if (!same) return { t: 'These two are different kinds of numbers, so a difference would mean nothing.', ok: false };
  const d = b.n - a.n, u = a.kind === 'money', f = (n) => (u ? usd(n) : a.kind === 'pct' ? `${+Math.abs(n).toFixed(2)} points` : (+Math.abs(n).toFixed(Math.abs(n) < 10 ? 2 : 0)).toLocaleString('en-US') + (a.unit && a.unit === b.unit ? ' ' + a.unit : ''));
  const hi = d > 0 ? b : a, r = a.n > 0 && b.n > 0 && a.kind !== 'price' ? Math.max(a.n, b.n) / Math.min(a.n, b.n) : 0;
  out.push(near2(d, 0) ? 'The same.' : `${f(Math.abs(d))} apart. ${hi.value} is the higher one${r >= 1.95 ? `, ${r < 10 ? r.toFixed(1) : Math.round(r)} times as much` : r ? `, ${Math.round((r - 1) * 100)}% more` : ''}.`);
  if (u && a.label && a.label === b.label && a.head !== b.head && /^(topass|topayout|net|cost|mprofit|paid)$/.test((term(a) || {}).id)) out.push(`Together ${usd(a.n + b.n)}.`);
  return { t: out.join(' '), ok: true };
}
