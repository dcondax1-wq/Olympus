// Jarvis explain-anything (2026-11-11, JARVIS BRAIN v3): "what is drawdown / CISD / IFVG / a sweep / Kelly / PF", "where does the stop go".
// Answers come ONLY from jarvis/strategy-facts.json, which tools/jarvis_facts_build.py writes from STRATEGY.md (the owner's own rules,
// word for word) and the site glossary. Nothing here knows a rule by itself, so it cannot invent one: an unknown word returns null and a
// missing file is said to be missing. No DOM, no network. iPhone Safari 16: plain ES2020, no regex lookbehind.
//
//   import { createExplain } from './explain.js';
//   const ex = createExplain(factsJson);                 // { ready, find, parseAsk, answer, overview, names }
//   ex.parseAsk('what is a sweep')        -> { term: 'sweep' } | { overview: true } | null
//   ex.answer('sweep', { plain: false })  -> { text, speak, intent: 'explain', term, sources: [...] }

import { norm, lev } from './router.js';

const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
const LEAD = '(?:please |pls |jarvis |hey jarvis |ok |okay |so |and |can you |could you |quickly |again |remind me |tell me )*';
const WHAT = new RegExp('^' + LEAD + '(?:what is|what\'s|whats|what are|what was|what does|what do|what do you mean by|what is meant by|what exactly is|define|definition of|meaning of|the meaning of|explain|describe|tell me about|tell me what|teach me|teach me about|remind me what|whats the meaning of|what is the meaning of)\\s+(.+?)$');
const HOW = new RegExp('^' + LEAD + '(?:where does|where do|where should|how does|how do|how is|how are|how big is|how wide is|how far is|when does|when do|when is|why is|what decides|what sets)\\s+(?:the |my |our |a |an )?(.+?)\\s+(?:go|goes|work|works|get set|set|calculated|worked out|chosen|picked|placed|sit|sits|move|moves|happen|happens|decided|trigger|triggers|kick in|kicks in|start|starts|sized|defined|found|used)(?:\\s.*)?$');
const RULE = new RegExp('^' + LEAD + '(?:what is|what\'s|whats|what are|tell me|show me|explain|give me)\\s+(?:the |my |our )?rules?\\s+(?:for|on|about|of|around)\\s+(?:the |my |our |a )?(.+?)$');
const OVER = new RegExp('^' + LEAD + '(?:what is|what\'s|whats|what are|explain|describe|tell me|show me|summarize|summarise|give me)\\s+(?:about )?(?:the |my |our )?(?:strategy|lit|lit strategy|trading rules|rules of the strategy|strategy rules|rules|bot\'?s? rules|live strategy|strategy in plain words|whole strategy)$');

/** createExplain(facts) -> { ready, find, parseAsk, answer, overview, names } */
export function createExplain(facts) {
  const ok = isObj(facts) && isObj(facts.terms) && Array.isArray(facts.sections);
  const T = ok ? facts.terms : {}, secs = ok ? facts.sections.filter(isObj) : [], byN = new Map(secs.map((s) => [s.n, s]));
  const forms = new Map();                       // a normalised way of saying it -> the term's name
  const put = (form, name) => { const k = norm(form); if (k && !forms.has(k)) forms.set(k, name); };
  for (const name of Object.keys(T)) { put(name, name); put(name + 's', name); put(name.replace(/-/g, ' '), name); }
  if (ok && isObj(facts.aliases)) for (const a of Object.keys(facts.aliases)) if (T[facts.aliases[a]]) put(a, facts.aliases[a]);
  const formList = Array.from(forms.keys());

  /** the term a short phrase names ("a sweep", "profit factor", "cisd rule", "drawdwn") or null */
  function find(text) {
    let q = norm(text).replace(/[?!.]+$/g, '').replace(/^(?:a|an|the|one|our|your|this|that)\s+/, '').trim();
    q = q.replace(/\s+(?:mean|means|meaning|stand for|stands for|is|are|rule|rules|exactly|again|in trading|in plain words|in simple words|in plain english|please|actually|for|about)$/g, '').replace(/\s+(?:mean|means|rule|rules|please)$/g, '').trim();
    if (!q || q.split(' ').length > 5) return null;
    if (forms.has(q)) return forms.get(q);
    if (/^(?:my|his|her|their|todays?|current|yesterdays?)\b/.test(q)) return null;         // "what is my drawdown" asks for the number
    if (q.length >= 5 && !/\d/.test(q)) {
      const max = q.length >= 9 ? 2 : 1;
      let best = null, bd = max + 1;
      for (const f of formList) { if (Math.abs(f.length - q.length) > max || f.length < 4) continue; const d = lev(q, f, max); if (d < bd) { bd = d; best = f; } }
      if (best) return forms.get(best);
    }
    return null;
  }
  function parseAsk(raw) {
    const q = norm(raw).replace(/[?!.]+$/g, '').trim();
    if (!ok || !q || q.length > 160) return null;
    if (OVER.test(q)) return { overview: true };
    let m = q.match(RULE);
    if (m) { const t = find(m[1]); if (t) return { term: t, rule: true }; }
    m = q.match(WHAT);
    if (m) {
      const rest = m[1], mine = /^(?:my|our)\s+/.test(rest), t = find(rest.replace(/^(?:my|our)\s+/, ''));
      if (t && (!mine || (/\brules?$/.test(rest) && T[t].rules))) return { term: t, rule: /\brules?$/.test(rest) };
    }
    m = q.match(HOW);
    if (m) { const t = find(m[1]); if (t && T[t].rules) return { term: t, rule: true }; }
    return null;
  }
  const ruleLines = (name, max) => { const out = []; for (const n of (T[name] && T[name].rules) || []) { const s = byN.get(n); if (s) out.push({ n, title: s.title, lines: s.lines.slice(0, max) }); } return out; };
  const firstSentence = (s) => { const m = String(s || '').match(/^.*?[.!?](?:\s|$)/); return (m ? m[0] : String(s || '')).trim(); };
  /** the answer for a term. opt.plain: only the one plain sentence; opt.full: every rule line of its sections */
  function answer(name, opt) {
    const t = T[name], o = opt || {};
    if (!t) return null;
    const rules = ruleLines(name, o.full ? 8 : 3), out = [], src = [];
    const label = /^[a-z]/.test(name) && name.length > 3 ? name.charAt(0).toUpperCase() + name.slice(1) : name;
    if (o.plain) {
      const d = t.def ? firstSentence(t.def) : rules.length ? rules[0].lines[0] : '';
      const from = t.def ? t.src : 'STRATEGY.md rule ' + (rules[0] ? rules[0].n : '');
      const text = `In plain words, ${label}: ${d}`;
      return { text: text + `\nFrom ${from}.`, speak: text, intent: 'explain', term: name, sources: [from], link: { open: 'athena', route: '' } };
    }
    if (t.def) { out.push(`${label}: ${t.def}`); src.push(t.src); }
    for (const r of rules) { out.push(`Your rule (STRATEGY.md, rule ${r.n}, ${r.title}): ${r.lines.join(' ')}`); src.push('STRATEGY.md rule ' + r.n); }
    if (!rules.length && t.live === false && t.prev) out.push(`Your live strategy (${facts.strategy || 'LIT'}) has no rule that uses it; STRATEGY.md names it only under the previous strategy.`);
    if (!out.length) return null;
    const tail = 'From ' + src.join('; ') + '.';
    return { text: out.join('\n') + '\n' + tail, speak: (t.def ? firstSentence(t.def) : '') + (rules.length ? ' Your rule: ' + firstSentence(rules[0].lines[0]) : ''), intent: 'explain', term: name, sources: src, link: { open: 'athena', route: '' } };
  }
  /** the whole live strategy in a few lines: the rule titles with their first line */
  function overview() {
    if (!ok || !secs.length) return null;
    const lines = [`${facts.strategy || 'The strategy'}, your live rules (STRATEGY.md): ${facts.head || ''}`.trim()].concat(secs.map((s) => `${s.n}. ${s.title}: ${firstSentence(s.lines[0] || '')}`));
    return { text: lines.join('\n') + '\nFrom STRATEGY.md. Ask "what is the stop rule" for any one of them.', speak: `${facts.strategy || 'The strategy'} has ${secs.length} rules. ` + secs.slice(0, 4).map((s) => s.title).join(', ') + ', and more on screen.', intent: 'explain', term: 'strategy', sources: ['STRATEGY.md'], link: { open: 'athena', route: '' } };
  }
  return { ready: ok, find, parseAsk, answer, overview, names: Object.keys(T), sha: (ok && facts.sha) || '' };
}
export default createExplain;

/* ================================================================ in plain words (12-26): "explain X like I'm 12", "what is a payout buffer"
 * One entry = one idea he meets on Olympus: [the ways he says it, the plain answer (2 sentences at most), 'value' when "what is X" asks for today's number instead].
 * General knowledge and MFFU's rules on file only: no number of his here (talk.js adds those from the files). */
export const SIMPLE = [
  ['cpimove', /\bwhy\b.*\b(cpi|inflation)\b.*\b(move|matter|nq|nasdaq|stocks?|market)/, 'Because CPI changes what people expect the Fed to do. Hot inflation means higher interest rates for longer, and higher rates make tech stocks worth less today, so NQ jumps the second the number is out.'],
  ['rsi', /\brsi\b/, 'RSI is a 0 to 100 score of how one-sided the last candles were. Over 70 people call it stretched up, under 30 stretched down; on its own it does not tell you what comes next.', 'mean'],
  ['overfit', /\boverfit(ting|ted)?\b|\bcurve ?fit(ting)?\b/, 'Overfitting is a rule that learned the past by heart. It looks great on the months it was built on and fails on new ones, so every rule here is checked on months it never saw.', 'mean'],
  ['theta', /\btheta\b/, 'Theta is what an option loses in value each day just because time passes. It speeds up in the last days before it expires.', 'mean'],
  ['contango', /\bcontango\b/, 'Contango means later contracts cost more than near ones. For the VIX that is the normal, calm state; when it flips, people are scared right now.', 'mean'],
  ['iceberg', /\biceberg( order)?s?\b/, 'An iceberg is a big order that shows only a small piece at a time. When the piece fills, the next one appears at the same price.', 'mean'],
  ['limitorder', /\blimit orders?\b/, 'A limit order buys or sells only at your price or better. You never get a worse price, but it may not fill at all.', 'mean'],
  ['marketorder', /\bmarket orders?\b/, 'A market order fills right now at the best price there is. You are sure to get in, not sure of the exact price.', 'mean'],
  ['zerodte', /\b(0 ?dte|zero dte)\b/, '0DTE is an option that expires today. It is cheap, moves very fast, and is usually worth $0 by the close.', 'mean'],
  ['basis', /^(what is |whats |the |a )*basis$|\bfutures basis\b/, 'Basis is the gap between the future and the index itself. It comes mostly from interest until the contract ends, and shrinks to zero by then.', 'mean'],
  ['openint', /\bopen interest\b/, 'Open interest is how many contracts are still open right now. Volume counts trades today; open interest counts positions nobody has closed yet.', 'mean'],
  ['cot', /\bcot( report)?\b|\bcommitments? of traders\b/, 'COT is a weekly US report of who holds futures: funds, banks, hedgers. It is taken on Tuesday and published on Friday, so it is always a few days old.', 'mean'],
  ['rollover', /\broll ?over\b|\bcontract roll\b/, 'Rollover is moving from the contract that is about to end to the next one. NQ does it four times a year: March, June, September and December.', 'mean'],
  ['sharpe', /\bsharpe( ratio)?\b/, 'The Sharpe ratio is profit compared with how bumpy the ride was. Around 1 is decent, 2 is very good; two strategies can make the same money and only one lets you sleep.', 'mean'],
  ['meanrev', /\bmean reversion\b/, 'Mean reversion is the idea that price snaps back to its average after going too far. It works until a trend starts, then it loses again and again.', 'mean'],
  ['orderblock', /\border blocks?\b/, 'An order block is the last candle before a strong move the other way; some traders expect price to react there again. It was tested on LIT here and rejected.', 'mean'],
  ['ib', /\binitial balance\b/, 'The initial balance is the range of the first hour of the stock session, 9:30 to 10:30 AM ET. A break of it often shows which side is trying harder.', 'mean'],
  ['premium', /\bpremium (and|or|vs) discount\b/, 'Premium is the top half of a price range, discount is the bottom half. The idea is to buy low in the range and sell high in it.', 'mean'],
  ['breakeven', /\bbreak ?even( stop)?\b/, 'Breakeven means moving the stop to your entry price, so the trade can no longer lose much. The cost: some trades get stopped there that would have won.', 'mean'],
  ['leverage', /\bleverage\b/, 'Leverage is moving a big amount with a small deposit. One micro NQ moves about $2 for every point, so gains and losses both come faster than your deposit suggests.', 'mean'],
  ['margin', /\bmargin\b/, 'Margin is the deposit you must have to hold a futures trade. It is not a cost: you get it back when the trade closes, minus any loss.', 'mean'],
  ['strategy', /^(what is |whats |explain )?(a |an )?(trading )?strategy$/, 'A strategy is a fixed set of rules: when to get in, where the stop is, when to get out. The rules decide, not the mood of the day.', 'mean'],
  ['contractw', /^(what is |whats |explain )?(a |one )?contract$/, 'A contract is the unit you trade in futures. One micro NQ is $2 for every point, one full NQ is $20.', 'mean'],
  ['ninja', /\bninja ?trader\b/, 'NinjaTrader is the program on your PC that sends the orders to the market. The bots decide; NinjaTrader carries it out.', 'mean'],
  ['bp', /\bbasis points?\b|\bbps?\b/, 'A basis point is one hundredth of a percent. 25 basis points is 0.25%, the usual size of one Fed move.', 'mean'],
  ['pointworth', /\bhow much is (one|a|1) (nq |mnq )?(point|tick) worth\b|\bwhats (one|a) (nq )?point worth\b/, 'One NQ point is $2 on a micro (MNQ) and $20 on a full NQ. A tick is a quarter of a point: $0.50 on a micro.', 'mean'],
  ['hosting', /^(what is |whats |explain )?(web ?)?hosting$/, 'Hosting is the computer that keeps a website online day and night. It is part of what your clients pay for in the care plan.', 'mean'],
  ['domain', /^(what is |whats |explain )?(a |the )?domain( name)?$/, 'A domain is the address people type, like yourshop.com. It stays in the client\'s name, never yours.', 'mean'],
  ['gbp', /^(what is |whats |explain )?(a |the )?google (business )?(profile|listing)$/, 'It is the box Google shows with a shop\'s hours, reviews and call button. Many people call straight from there, without opening the website.', 'mean'],
  ['fillw', /^(what is |whats |explain )?(a )?fill$/, 'A fill is an order that really happened: you asked for a price and someone traded with you there.', 'mean'],
  ['papertrade', /^(what is |whats |explain )?(a )?paper (trade|trading|account)$/, 'A paper trade is a practice trade: real prices, pretend money. Nothing is won or lost.', 'mean'],
  ['livew', /^what does live mean$/, 'Live means the bot sends its trades to your real MFFU accounts, not to a practice list. The money is only real when a payout lands.', 'mean'],
  ['esw', /^(what is |whats |explain )?es$/, 'ES is the future on the S&P 500, the 500 biggest US companies. NQ follows the Nasdaq-100 and usually moves more.', 'mean'],
  ['bullflag', /\b(bull|bear) flag\b/, 'A bull flag is a fast rise, then a short pause that drifts sideways or a little down. People hope the rise goes on; on its own that is no proof.', 'mean'],
  ['dca', /\bdca\b|\bdollar cost averag/, 'DCA means putting in the same amount every week or month, whatever the price. It is for long-term investing, not for a prop account.', 'mean'],
  ['eod', /^(what (is|does) |whats )?(an? )?eod( mean)?$/, 'EOD means end of day. An EOD floor moves only at the close, so profit you give back during the day does not raise it.', 'mean'],
  ['rrw', /^(what is |whats )?(an? |the )?(rr|r r|risk reward|risk to reward|reward to risk)( ratio)?$/, 'Risk to reward compares what you can win with what you risk. Risk $100 to make $300 is 1 to 3.', 'mean'],
  ['sessionw', /^(what is |whats )?(a |the )?(trading )?session$/, 'A session is one part of the trading day: Asia in the evening, London from 3 AM, New York from 9:30 AM, all in New York time.', 'mean'],
  ['consistency', /\bconsisten(cy|t)( rule)?\b|\bbest[- ]day rule\b/, 'Do not make all your money on one lucky day. On a funded Builder like ATLAS, one day may be at most half of the profit when you ask to be paid: if your best day was $500, you need $1,000 in total first. On a Rapid eval it is 30%.', 'ask'],
  ['trailing', /\b(trailing|eod|end of day)\b.*\b(floor|drawdown|stop|limit)\b|\bhow does the floor (move|work)\b/, 'The floor follows you up, never down. When an account closes a day at a new high, its floor moves up by the same dollars; once it is $100 above the start it stops for good.'],
  ['lock', /\b(floor|it) .*\block(s|ed|ing)?\b|\block(s|ed|ing)?\b.*\bfloor\b|\blocked floor\b/, 'Locked means the floor has stopped moving. It climbs with your best closes until it is $100 above the start, then stays there for good, so every dollar after that is real cushion.'],
  ['floor', /\b(the |a |max loss )?floor\b|\bmax(imum)? loss( limit)?\b|\bmll\b/, 'The floor is the line your balance may never touch. Touch it once, even for a second, and that account is over; the dollars between you and the floor are your room.', 'ask'],
  ['room', /\broom\b|\bcushion\b/, 'Room is how many dollars an account can still lose before it is over. It is the balance minus the floor.', 'ask'],
  ['drawdown', /\bdraw ?downs?\b|\bdd\b/, 'Drawdown is how far you have dropped from your best point. Up $500 and then back to $200 is a $300 drawdown; an account ends when its drawdown is bigger than the plan allows.'],
  ['dll', /\bdaily loss( limit)?\b|\bdll\b/, 'The daily loss limit is the most an account may lose in one day. Hit it and trading stops until the evening; the account itself is not lost.', 'ask'],
  ['evalfunded', /\b(eval|evaluation)s?\b.*\b(and|vs|versus|or)\b.*\bfunded\b|\bfunded\b.*\b(and|vs|versus|or)\b.*\beval/, 'An eval is the test: you pay a small fee and must reach a profit goal without touching the floor. Funded is what comes after you pass: the same trading, but MFFU pays you a share of the profit.'],
  ['eval', /\beval(uation)?s?\b/, 'An eval is a paid test. Reach the profit goal without touching the floor and MFFU gives you a funded account that can pay you; until then its profit is not money.'],
  ['funded', /\bfunded( accounts?)?\b/, 'Funded means you passed the test. Now the profit can be paid out to you, and you keep 80% on a Builder or 90% on a Rapid.'],
  ['propfirm', /\bprop ?firms?\b|\bwhat is mffu\b|\bmffu\b(?=.*\b(simple|simply|plain|im|mean)\b)/, 'A prop firm lets you trade its money after you pass a paid test, and shares the profit with you. MFFU is yours: all it can cost you is the fee of the test.'],
  ['buffer', /\bbuffer\b/, 'The buffer is profit that must stay in the account when you are paid. On a 25K that is $1,100: with $1,350 of profit, $250 can leave.', 'ask'],
  ['payout', /\b(a )?payouts?\b/, 'A payout is the moment account profit becomes your money. MFFU sends it to you, minus its cut: you keep 80% on a Builder, 90% on a Rapid.', 'ask'],
  ['split', /\b(profit )?split\b/, 'The split is how a payout is shared. On a Builder you keep 80 cents of every dollar, on a Rapid 90 cents.', 'ask'],
  ['keepalive', /\bkeep ?-?alives?( trades?)?\b|\b7[- ]day rule\b|\bseven day rule\b/, 'One tiny trade that keeps an account open. MFFU can close an account after 7 days without a trade, so the bot places 1 micro and gets right out.', 'ask'],
  ['liquidity', /\bliquidity sweeps?\b|\bsweeps?\b|\bstop hunts?\b/, 'Many stop orders sit just past an obvious high or low. A sweep is price poking through that line, setting them off, and then turning back: that turn is what your bots look for.'],
  ['liq', /\bliquidity\b/, 'Liquidity is orders waiting to be filled. Lots of them sit at obvious highs and lows, so price is often drawn there.'],
  ['twor', /\b(\d+(\.\d+)?) ?r\b/, (m) => `${+m[1]}R means the trade made ${+m[1]} times what it risked. Risk $100 and win ${+m[1]}R: that is $${(100 * +m[1]).toLocaleString('en-US')}.`],
  ['r', /\b(an? )?r\b|\br multiple\b/, 'R is the money one trade risks: entry to stop, times the size. Risk $100 and make $200: that is +2R; get stopped out: -1R.'],
  ['pf', /\bprofit factor\b|\bpf\b/, 'Profit factor is money won divided by money lost. 2.0 means $2 won for every $1 lost; under 1.0 loses money.'],
  ['winrate', /\bwin rate\b/, 'Win rate is how many trades out of 100 made money. A low one can still pay if the wins are much bigger than the losses.', 'ask'],
  ['slippage', /\bslippage\b/, 'Slippage is the gap between the price you wanted and the price you got. It is small on each trade and adds up, so every test here counts it.'],
  ['stoploss', /\bstop[- ]?loss(es)?\b|\ba stop\b|\bstops\b/, 'A stop is the price where a losing trade is closed for you. It turns "how bad can this get" into a number you know before you enter.'],
  ['micro', /\bmicros?\b|\bmnq\b/, 'A micro (MNQ) is the small Nasdaq contract: $2 for every point. Ten of them equal one full NQ at $20 a point.'],
  ['point', /\b(a |one |1 )?points?\b/, 'One NQ point is $2 on a micro (MNQ) and $20 on a full NQ contract. A 50-point move is $100 on one micro.'],
  ['tick', /\bticks?\b/, 'A tick is the smallest step: 0.25 of a point. That is $0.50 on a micro and $5 on a full NQ.'],
  ['nq', /\bnq\b|\bnasdaq( futures?)?\b/, 'NQ is a contract that follows the Nasdaq-100, the 100 biggest companies on the Nasdaq, such as NVIDIA, Microsoft and Apple. If they rise, NQ rises.'],
  ['futures', /\bfutures?( contracts?)?\b/, 'A future is an agreement to buy or sell something later at a price set today. Traders use it to bet on up or down almost around the clock, and it can move against you just as fast.'],
  ['gammaflip', /\bgamma flip\b|\bzero gamma\b/, 'The gamma flip is the price where big option dealers switch sides. Above it their trades calm the market; below it they make moves bigger.', 'value'],
  ['gamma', /\bgamma\b|\bgex\b/, 'Gamma shows what big option dealers have to do when price moves. Positive: they trade against the move, so days are calmer. Negative: they push it along, so days are wilder.', 'value'],
  ['orderflow', /\border ?flow\b/, 'Order flow is who is in a hurry: buyers paying up, or sellers hitting the price. It shows effort, not the future: in your own tests it was right about half the time.', 'mean'],
  ['delta', /\b(cumulative )?delta\b/, 'Delta is contracts bought in a hurry minus contracts sold in a hurry. Plus means eager buyers, minus means eager sellers.'],
  ['absorption', /\babsorption\b|\babsorb(ed|ing)?\b/, 'Absorption is a lot of selling that does not push price down, or buying that does not push it up. Someone big is quietly taking the other side.', 'mean'],
  ['exhaustion', /\bexhaustion\b/, 'Exhaustion is a push that runs out of traders: price makes a new high or low, but almost nobody is still buying or selling there.'],
  ['vwap', /\bvwap\b/, 'VWAP is the average price of the day, where busy moments count more. Above it, today\'s buyers are ahead on average; below it, the sellers are.'],
  ['vix', /\bvix\b|\bvxn\b/, 'The VIX is the market\'s fear meter: how big a move option traders expect. Under about 15 is calm, over 30 is scared.', 'value'],
  ['poc', /\bpoc\b|\bpoint of control\b/, 'The point of control is the price where the most contracts traded that day. It is the price most people agreed on, and price often comes back to it.'],
  ['valuearea', /\bvalue area\b|\bvah\b|\bval\b/, 'The value area is the price range where about 70% of the day\'s trading happened. Inside it is normal; outside it, price is trying something new.'],
  ['gap', /\b(a |the )?(price )?gaps?\b/, 'A gap is an empty space on the chart: price opens higher or lower than it closed, with no trades in between.'],
  ['fvg', /\bfvg\b|\bfair value gaps?\b/, 'A fair value gap is a stretch price ran through so fast that hardly anyone traded there. Price often comes back to visit it.'],
  ['support', /\bsupport( and resistance)?\b/, 'Support is a price where falling has stopped before, because buyers showed up. Resistance is the same thing above: a price where rising has stopped.', 'mean'],
  ['resistance', /\bresistance\b/, 'Resistance is a price where rising has stopped before, because sellers showed up. Support is the same thing below.', 'mean'],
  ['cpi', /\bcpi\b|\binflation\b/, 'CPI is the price of a big shopping basket: food, rent, gas, clothes. 3% means the same basket costs 3% more than a year ago. If it rises faster than people thought, the Fed may keep rates high, and NQ usually drops.', 'value'],
  ['nfp', /\bnfp\b|\bpayrolls?\b|\bjobs report\b/, 'The jobs report counts how many people got work in the US last month. A big surprise either way can move NQ hard in the first minutes, because it changes what the Fed may do.', 'value'],
  ['fed', /\b(the )?(fed|fomc|federal reserve)\b/, 'The Fed is the US central bank. It sets the price of borrowing money: higher rates cool prices down and usually hurt tech stocks, lower rates do the opposite. It decides 8 times a year.', 'value'],
  ['ratecut', /\brate (cuts?|hikes?)\b/, 'A rate cut makes borrowing cheaper: loans, mortgages, company debt. A hike makes it more expensive. Stocks usually like cuts, unless the Fed cuts because the economy is in trouble.', 'mean'],
  ['yield', /\byield curve\b|\binverted\b/, 'The yield curve compares what the US pays to borrow for a short time and a long time. Long should cost more; when short costs more, it is "inverted", an old warning sign of a recession.', 'value'],
  ['backtest', /\bback ?tests?(ing)?\b/, 'A backtest plays a rule on old prices to see what it would have made. Good is not proof: try enough rules and some look great by luck, so each one here is checked again on months it never saw.'],
  ['edge', /\b(an |the )?edge\b/, 'An edge is a small advantage that shows up over many trades, not in one. Like a casino: it can lose tonight and still win the year.', 'mean'],
  ['hedge', /\bhedg(e|es|ing)\b/, 'Hedging is holding a bet up and a bet down at the same time. MFFU bans it, across all your accounts together.', 'ask'],
  ['long', /\b(going |go )?(long|short)( and (short|long))?\b/, 'Long means you make money if price goes up. Short means you make money if it goes down.'],
  ['careplan', /^(?!.*\b(cost|costs|price|much|charge)\b).*\bcare plan\b/, 'The care plan is what a client pays every month so you look after the site: hosting, updates and small edits. It is the money that keeps coming.', 'ask'],
  ['mrr', /\bmrr\b|\bmonthly recurring revenue\b/, 'MRR is money that comes in every month without selling again. For your agency that is the care plans and the Call engine.', 'mean'],
  ['prediction', /\bprediction markets?\b|\bwhat is kalshi\b|\bkalshi\b(?=.*\b(simple|simply|plain|im|mean)\b)/, 'Kalshi is a legal US market where you buy yes or no on real events. A 60 cent "yes" means the crowd thinks about 60%, and it pays $1 if it happens.'],
  ['memecoin', /\bmeme ?coins?\b/, 'A meme coin is a crypto coin made around a joke. It has no earnings behind it: the price is only what the next person pays, so most go to nearly zero.', 'mean'],
];
const KID = /\b(like (i ?a?m|im|i was) (a |an )?(\w+ )?(\d+|five|ten|twelve|kid|child|baby|dummy|idiot|dumb|new)( years? old)?|like (a )?(kid|child|5 year old|five year old)|(in )?(plain|simple|easy|normal|basic|kid) (english|words|terms|language)|simply|eli5|for dummies|dumb it down|easy way|the simple way)\b/;
const ASK_WHAT = /^(explain|define|teach me( about)?|help me understand|i (dont|do not) (get|understand)|(tell me )?what (is|are|s)|whats|what (does|do)|tell me about|why (does|do|is)|how (does|do)|whats the difference between|what is the difference between|describe|meaning of)\b/;
/** the plain-word entry a question asks for, or null. "what is the vix" wants the number (kind value); "explain the vix", "like I'm 12" want the words */
export function simpleFor(text) {
  const t = String(text || '').toLowerCase().replace(/[’'`]/g, '').replace(/[^a-z0-9$%&. -]+/g, ' ').replace(/[.]+(\s|$)/g, ' ').replace(/\s+/g, ' ').trim(), kid = KID.test(t); if (!t || t.length > 120 || (!kid && !ASK_WHAT.test(t))) return null;
  if (!kid && /\b(my|our|atlas|zlarior|lit|rapids?|50k|25k|today|now|this week|this month|yesterday|last|next|latest|number|at|left)\b/.test(t)) return null;
  const c = t.replace(KID, ' ').replace(/\b(please|again|to me|for me|jarvis|exactly|actually|really|in trading|on mffu)\b/g, ' ').replace(/\s+/g, ' ').trim(), core = c.replace(ASK_WHAT, '').replace(/^ ?(is|are|an?|the|what|my|about|of|by)\b ?/g, '').trim(), words = core.split(' ').filter(Boolean).length;
  const strong = kid || /^(explain|define|teach me|help me understand|i (dont|do not)|describe|meaning of)\b/.test(t) || /\b(mean|means|meaning|stand for)\b/.test(t) || /\bwhat does (the |an? )?\w+ do\b/.test(t), whole = words <= 4;
  for (const [id, rx, say, kind] of SIMPLE) { const m = rx.exec(c); if (!m) continue; if (!kid && !whole && !/^(cpimove|evalfunded|trailing|lock)$/.test(id)) continue; if (!strong && kind && !(kind === 'mean' || (kind === 'ask' && /^(what is|whats|what are) (an? )/.test(t)))) return null; if (!strong && kind === 'mean' && !/^(what is|whats|what are) (an? )?/.test(t)) return null; return { id, text: typeof say === 'function' ? say(m) : say, kid }; }
  return null;
}
