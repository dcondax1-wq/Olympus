# d-fills: what our orders really cost (Fri 2026-12-25). Research only.

**In plain words.** Our tests are a little too kind, but not dangerously. On a real MNQ day a small market order (1 or 2 micros) costs about what we
assume plus half a tick in London. The gap grows with size: 10 micros pay about 2.6 ticks a side in London, 40 micros 5.6, where our tests say 1.
Stops are the larger leak: the typical stop fills 1 tick past its price, but the average is 1 to 4 ticks, because a few sudden jumps cost 40 to 100.
In money, at the sizes in our 2026 trade lists: **LIT really costs about $100 to $140 a month more than its test says, ATLAS about $30 to $70** (forecast from one day, before any cost of sending late), roughly
2-3% and 1-2% of what those tests made in 2026. **No entry type saves real money.** A limit order looked $6 to $26 a month cheaper on random entries, but
the saving is not there on the MNQ day when we enter with the last bar, as our bots do, and on ATLAS's own 2026 test trades limits lost $224-383 a month in Jan-Jun
and tied at best in Jul-Dec (s-fills), because they miss the runners. **Keep market entries, stop-market stops and limit targets. Keep size small: under 5 micros costs hardly matter.**

**How sure.** Two Mondays (NQ 2026-08-24, MNQ 2026-11-09). They show how the book works, not what every day costs. Spread, queue and size costs: good
confidence for calm days like these. Average stop slippage: low confidence, because the ten worst triggers made about a third of the total. A CPI or Fed day will be worse.
MFFU evals and sim-funded accounts are filled by a simulator, not by this queue; our 36 live fills there had a median slip of 0 ticks.

## 1. Market orders (ticks from the mid price to our average fill; 1 tick = $0.50 a micro)
| ET | MNQ 1 | 2 | 5 | 10 | 20 | 40 micros | NQ 1 mini | 2 | 4 |
|---|---|---|---|---|---|---|---|---|---|
| Asia 18-02 | 1.6 | 1.7 | 2.2 | 2.8 | 4.0 | 6.3 | 2.6 | 3.0 | 3.5 |
| **London 02-08** | **1.5** | **1.6** | **2.0** | **2.6** | **3.7** | **5.6** | 2.3 | 2.7 | 3.2 |
| 08:00-09:30 | 1.2 | 1.3 | 1.6 | 2.1 | 3.0 | 4.5 | 1.8 | 2.1 | 2.7 |
| 09:30-10:00 | 1.2 | 1.3 | 1.8 | 2.4 | 3.4 | 5.2 | 1.5 | 1.8 | 2.3 |
| 10-12 | 0.9 | 1.0 | 1.3 | 1.7 | 2.3 | 3.5 | 1.3 | 1.5 | 1.9 |
| 12-16 | 0.8 | 0.9 | 1.1 | 1.4 | 1.9 | 2.8 | 1.2 | 1.3 | 1.6 |
| 16-17 | 1.0 | 1.1 | 1.5 | 2.0 | 2.8 | 4.3 | 1.3 | 1.4 | 1.7 |

- The median spread was 3 ticks in London and 2 in New York on MNQ (4 and 2-3 on NQ), not 1. The book is thin: about 5 micros in total at the two best prices.
- The first 3 seconds of a minute are no dearer than the rest (1.33 vs 1.31 ticks; 1.38 at a 5-minute open).
- **Being late: more luck, and maybe a real cost.** (Corrected 14:45 ET: a first version said "costs nothing on average". That average mixes buys and sells at the same minute, so price
  moves cancel by construction. It proves nothing about our signals.) Entering with the last 5-minute bar, against "first trade of the minute + 1 tick":

| order arrives after | 0.25 s | 2.75 s | 5 s | 15 s |
|---|---|---|---|---|
| MNQ day | +0.3 (-0.7 to 1.2) | -0.1 (-2.8 to 2.7) | +0.1 (-2.6 to 3.2) | **+5.9 (0.2 to 11.9)** |
| NQ day | +1.6 | +1.3 | +0.7 | +0.8 (-1.7 to 3.0) |
| scatter in London, MNQ (1 sd) | 5 | 13 | 17 | 28 |

- **Against our 29 live ATLAS fills** (sent 3-15 s after the open, s-fills): they were a median +6.5 ticks in London, +4 per signal over 10 signals, and 0 over all fills. The book explains about
  0.5 of that. The rest is price moving in those seconds: with a scatter of 13 to 28 ticks, 10 signals cannot tell +4 from 0. If every ATLAS trade slipped like its London ones
  (4.7 to 6.5 ticks) that would be **about $120-170 a month** in place of the $22 entry part below. Not proven, but the seconds are where it would be.

## 2. Limit orders (joining the back of the queue at the best price)
| | filled in 10 s | in 60 s | in 15 min | typical wait |
|---|---|---|---|---|
| MNQ 1 / 5 / 10 / 40 micros | 92 / 89 / 88 / 81% | 97 / 96 / 95 / 92% | 99 / 99 / 99 / 98% | 0.2 / 0.4 / 0.5 / 1.1 s |
| NQ 1 / 2 / 4 minis | 77 / 72 / 67% | 92 / 90 / 87% | 98 / 97 / 97% | 1.6 / 2.3 / 3.1 s |

- **Right after a limit fill, price is against us:** 0.7 ticks below our price (for a buy) after 1 s on MNQ, 0.3 on NQ. After 60 s it is about even (not different from zero, p 0.68 and 0.59).
  A market order starts 1.4 ticks (MNQ) or 2.1 ticks (NQ) behind: that is simply the spread it paid.
- The 3% that miss are the expensive ones: crossing after 60 s then costs 61 ticks on average on MNQ, 30 on NQ.
- **Limit for 60 s, then market, against market at once (1 contract):**

| | all random entries | entries with the last 1-minute bar |
|---|---|---|
| NQ day | -1.38 ticks (-1.78 to -0.97) | -1.77 (-2.39 to -1.16), p 0.0005 |
| MNQ day | -0.77 ticks (-1.31 to -0.25) | **-0.23 (-1.11 to +0.70), p 0.64: nothing** |

  The rule written before the run needed a win on both days, also with the last bar, and no conflict with our own trades. It fails twice. **Verdict: no.**
- Large size is where a limit helps most on paper (40 micros: -2.0 ticks), but our own 40 would be about ten times the queue; the test cannot see how others react.

## 3. Stops (stop-market, ticks past the stop price)
MNQ day; "at once" = the book in the instant after the trigger, "5 ms" = five thousandths of a second later, when the book has partly refilled.
| | typical (at once) | average at once | average 5 ms later | worst 1 in 100, at once |
|---|---|---|---|---|
| 1 micro, London | 1 | 4.0 | 0.7 | 68 |
| 5 micros, London | 1.8 | 4.4 | 1.6 | 68 |
| 10 micros, London | 2.3 | 4.8 | 2.4 | 68 |
| 1 micro, fastest 5% of minutes (46+ pts of range) | - | 9.3 | 4.9 | 68 |
| 1 micro, all other minutes | - | 2.6 | 0.3 | 21 |

- **Why d-nqbook says "95% of 1-lot stops fill within 1 tick":** it measures from the LAST TRADE before the fill, we measure from the STOP price. When price jumps 40 ticks through a stop, the last trade has
  already jumped, so its number is a floor and leaves the jump out. Ours counts the jump, but reads the thinned book right after the trigger, so its high end may be too dear. Both agree on the typical small stop: about 1 tick.
- A stop 1 tick beyond the 30-minute high or low (LIT's kind) paid about twice the average: 7.4 against 3.7 ticks (range 4.4 to 11.4). Our stops sit where the others sit.
- **NQ day 09:30-10:00: 14 ticks a stop on average, 1 in 10 paid 50 or more** (1 mini). The MNQ day's same half hour: 3.5. That half hour is a lottery.
- Real jumps went 15 to 25 points in one instant (09:30:20 on the NQ day). MNQ also paused for 5 seconds at 16:29: a stop cannot fill in a pause; ours filled 101 ticks past.
- **Targets are safe:** of about 4,600 resting targets that were touched, 99.9-100% of 1-20 micro orders filled, 98% (1 micro) and 88% (10 micros) within a second. Agrees with `exitreal-2026-11-26`.

## 4. The money (2026 trade lists, Jan 2 - Oct 14; LIT 12.6 and ATLAS 16.8 trades a month)
Extra $ a month beyond what the tests already charge ($1.90 a micro + 1 tick a fill). Low = stops at the 5 ms price, high = at once. These are
forecasts from ONE MNQ day (grade C). Source: `research/anatomy/trades_lit.json` (120 trades) and `trades_atlas.json` (160 trades) over 9.5 months; only size, time of day and exit type are used, no prices joined.
Measured costs replace the 1 tick; the $1.90 stays. Cost of a late order is NOT in it.
| micros a trade | LIT | ATLAS |
|---|---|---|
| 1 | $2 - $13 | $2 - $15 |
| 5 | $44 - $89 | $55 - $106 |
| 10 | $157 - $233 | $194 - $281 |
| 20 | $550 - $667 | $676 - $810 |
| **as in the trade lists (LIT avg 5.3, ATLAS avg 3.1)** | **$100 - $141** | **$32 - $68** |

| change, at the trade-list sizes | LIT $/month | ATLAS $/month | verdict |
|---|---|---|---|
| limit 60 s, then market | saves $8 - $26 on paper | saves $6 - $20 on paper | no: not there with the last bar on MNQ; own trades lose (s-fills) |
| stop-order entry instead of market | costs $69 more | costs $60 more | no |
| 1 NQ mini instead of 10 micros | $14.32 commission per 10 micros | same | known, tiny: we rarely trade 10. No clear slippage gain (2.3 vs 2.6 ticks, different days) |
| faster orders | not known | $0 to about $150 | open: needs more live fills (section 1) |

- Doubling size more than doubles the cost: 5 to 10 micros takes LIT's extra from about $44-89 to $157-233.
- For ATLAS this is 1.2 to 2.7 extra ticks a round trip. The slippage study of 11-03 had its 2021-25 profit shrinking from $132 to about $30-81 a month at +2 to +4 ticks. 2026 barely feels it.
  Careful: NQ stood much lower then, so spreads in ticks were probably smaller.

## 5. Minutes to avoid
- **18:00-19:15 ET:** the dearest: 3.4 to 4.5 ticks a side for 10 micros on MNQ. Neither bot trades then. Fine.
- **02:15-03:00 ET:** a little dearer than the rest of London (3.4 against 2.6 ticks at 02:45, $4 for 10 micros). Not worth skipping a trade for.
- **09:30-10:00 ET:** entries are normal; stops are the risk (above).
- **Cheapest:** 12:00-16:00 ET, about half of London's cost. The gap is about $0.33 a side for 1 micro: no reason to move a strategy.

## Proposal (no bot change from this lane)
Tests of new ideas should charge by size: entry **1.5 ticks (1-2 micros), 2 (5), 2.6 (10), 3.7 (20), 5.6 (40)**, stops about **1 tick more than the entry**, targets 0. The captain can pass it to the foundry gate.

## Method and checks
`python run.py --smoke` (1 second, a hand-made book with known answers), `python run.py --data <scratch dir>` (all, about 3 minutes). Rules: `PREREG.md`, committed before the first run.
- 87 and 22 million-row files, front month only, rebuilt order by order. The first trade of each event is at our best price 99.93% (MNQ) and 99.96% (NQ) of the time; our queue order agrees
  with the real fill order for 99% of the volume. 11 (NQ) and 225 (MNQ) stuck orders were removed.
- **Checked by a second program:** lane d-nqbook rebuilt the same NQ day with its own code. Cost of 1 mini from the mid: 0.65 points overnight and 0.38 at 09:30-10:00; ours is 0.65 (18-02) and 0.38.
- Real NQ stops (inferred by d-nqbook) of 1 lot filled 0.13 points past the last trade on average in the US day, worst 1.0: a floor, see section 3.
- Two fixes after the first run: trades during an exchange pause, and stuck orders that blinded 3 minutes of the NQ day. No main result changed sign or verdict.
- **12 pre-registered tests, raw p:** limit-then-market 10 / 30 / 60 / 300 s NQ 0.0005, 0.0005, 0.0005, 0.002; MNQ 0.001, 0.002, 0.003, 0.19; with the last bar NQ 0.0005, MNQ 0.64; price 60 s after
  a limit fill NQ 0.59, MNQ 0.68. 0.0005 is the smallest this method can give. Everything else is description; all other p values computed on the way are in `tests.csv` too. The delay table
  in the signal direction was read closely only after the first result, so treat its one p of 0.04 (out of 20) as luck until shown otherwise.
- Not seen: hidden size (would make us cheaper), how others react to our order (dearer), news days, other weekdays. NQ and MNQ are different days, so never read their gap as "NQ vs MNQ".
- The "average" stop counts every order placed; counted once per trigger it is 2.1 ticks (MNQ 1 micro, at once).
