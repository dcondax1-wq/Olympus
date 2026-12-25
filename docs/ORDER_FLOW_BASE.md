# The order flow base

Built by `python -X utf8 research/flowbase/tools/build.py` from the lanes of the 2026-12-25 study. Do not edit by hand.

**127 claims:** 0 proven, 31 likely, 30 ideas, 66 tested and false. 0 corrected by the skeptic.

How to read a grade: **proven** = held up on NQ on days it had not seen. **Likely** = strong public evidence, years of other markets, or our own measurement, but not a proven NQ edge. **Idea** = plausible, not shown. **False** = the sentence was tested and is wrong. Numbers from stocks, crypto or China teach method; they are never an NQ result. Effect sizes quoted from papers are order of magnitude until lane k-papers has checked them.

Luck check over the whole study: 0 tests run, 0 still stand at 5% after correcting for that number (`research/flowbase/WAVE_TESTS.md`).

| chapter | claims | proven | likely | ideas | false | waiting |
|---|---|---|---|---|---|---|
| The tape | 26 | 0 | 6 | 6 | 14 | 5 |
| The order book | 12 | 0 | 5 | 7 | 0 | 7 |
| Levels and stops | 20 | 0 | 1 | 3 | 16 | 1 |
| Options and forced flow | 9 | 0 | 2 | 0 | 7 | 0 |
| The clock | 10 | 0 | 0 | 4 | 6 | 1 |
| Other markets | 8 | 0 | 3 | 1 | 4 | 1 |
| Fills and costs | 7 | 0 | 3 | 3 | 1 | 1 |
| Size and rules | 8 | 0 | 3 | 1 | 4 | 0 |
| The mind | 9 | 0 | 0 | 3 | 6 | 1 |
| News | 5 | 0 | 0 | 1 | 4 | 0 |
| The data | 5 | 0 | 4 | 1 | 0 | 2 |
| The memory | 8 | 0 | 4 | 0 | 4 | 2 |

## 1. The tape

Trades as they happen: who is buying, who is selling (delta).

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| 5-minute delta explains the bar it happens in, not the next one | likely, we use it | NQ, n 91 | r +0.47 same bar, -0.02 next bar (91 sessions) | Never trade a 5-minute bar's delta as a forecast |  | library-001, `research/day-1215-flow/RESULT.md` |
| Order flow imbalance moves price in a straight line at the same moment | likely, known from outside | stocks, n 50 | R2 about 65% at 10 s, 50 US stocks | Use it to see who is winning now, not what comes next |  | library-002, [source](https://arxiv.org/abs/1011.6402) |
| Buy and sell signs repeat for a long time because big orders are split up | likely, known from outside | stocks | sign autocorrelation falls about like tau^-0.5 | The signs are predictable but the returns are not: no trade in it alone |  | library-003, [source](https://arxiv.org/abs/cond-mat/0311053) |
| Prices stay near unpredictable even though trade signs are predictable: liquidity adapts | likely, known from outside | stocks | no net effect size quoted | Expect flow persistence rules (D06) to fail after costs |  | library-004, [source](https://arxiv.org/abs/cond-mat/0307332) |
| Long runs of one-sided flow come mostly from one big order being split, not from herding | likely, known from outside | stocks | no effect size quoted | Only useful if we could see who trades; we cannot |  | library-005, [source](https://arxiv.org/abs/1108.1632) |
| Big orders move price with the square root of their size | likely, known from outside | general | impact ~ size^0.5 | Our 1 to 40 micros have close to no lasting impact of their own |  | library-006, [source](https://arxiv.org/abs/1105.1694) |
| VPIN (flow toxicity) warns of volatility before it comes | idea, known from outside | ES | claimed 2012, disputed 2014 | At best a size read, never a direction read |  | library-007, `research/orderflow/LITERATURE.md` |
| Three stacked 300% imbalances mean the move continues | idea, waits for data | NQ, n 89 | PF 1.10; both neighbours lose | S03 waits for the PC's 1-minute year; expect nothing | +$1,220 in 4 months, -$30 in the second half | library-011, `research/foundry/orderflow/RESULT.md` |
| Cumulative delta agreeing with a breakout makes the breakout good | idea, waits for data | NQ, n 44 | PF 1.07, placebo p 0.33-0.43 | S05 waits for the PC's year | +$384 at $250 risk, 18 weeks | library-021, `research/foundry/orderflow/RESULT.md` |
| First-hour delta confirms the first-hour trend and it runs to the close | idea, waits for data | NQ, n 39 | PF 1.77 in-sample; placebo p 0.21 | The best flow lead we have, still not proven; the PC grades it | +$2,027 per micro in 18 weeks | library-022, `research/day-1215-flow/RESULT.md` |
| A shock with two-sided flow fades; a one-sided shock goes on | idea, waits for data | NQ, n 64 | one-sided part on a proxy: PF 0.86 | D07 and D08 wait for real ticks |  | library-026, `research/discretion/d-flow/RESULT_PROXY.md` |
| Trade-size mix shows who is informed: big lots lead, small lots lag | idea, waits for data | NQ | no NQ test yet (D04) | Waits for the PC's year |  | library-025, `research/discretion/d-flow/PREREG.md` |
| Fading a new extreme with a weak close works without flow data | false, tested, dropped | NQ, n 1,003 | PF 0.90, 2021-25 | The price shape alone loses too | -$2,810 per micro over 5 years | library-015, `research/day-1215-flow/RESULT.md` |
| Delta adds money to the first-hour trend rule over years | false, tested, dropped | NQ, n 900 | mean R +0.10 with it, +0.12 without (delta proxy) | Price alone does the same job | $17,916 with, $19,846 without, per micro 2021-25 | library-024, `research/day-1215-flow/RESULT.md` |
| A delta flip with half out and a runner fixes the reversal entry | false, tested, dropped | NQ, n 536 | PF 0.99, 2021-25 (delta proxy) | Better management does not rescue a flat entry | -$188 per micro over 5 years | library-019, `research/day-1215-flow/RESULT.md` |
| Fade the big trades when nothing follows them | false, tested, dropped | NQ, n 132 | PF 0.75, PC year | Closed | -$1,381 | library-017, `research/day-1215-flow/PLAYBOOK.md` |
| First-hour delta with a fixed 2R target passes on the PC year | false, tested, dropped | NQ, n 96 | PF 1.22, the bar was 1.30 | Missed the bar: not traded | +$1,973 per micro | library-023, `research/day-1215-flow/PLAYBOOK.md` |
| A tiny print at the bar's extreme (exhaustion) marks the turn | false, tested, dropped | NQ, n 76 | PF 0.52 | Do not fade on an exhaustion print | -$6,385 at $250 risk, 18 weeks | library-014, `research/foundry/orderflow/RESULT.md` |
| A delta flip right after a sweep is a strong reversal entry | false, tested, dropped | NQ, n 70 | PF 1.39-1.44, second half negative (PC year) | Not steady enough: failed | +$1,516 to +$1,650, all from one half | library-018, `research/day-1215-flow/PLAYBOOK.md` |
| A new high on falling delta (divergence) is a sell | false, tested, dropped | NQ, n 53 | PF 0.54 in the 91-session smoke | Do not fade NQ because delta disagrees; the 1-minute verdict (S01) waits | -$4,325 at $250 risk, 18 weeks | library-009, `research/foundry/orderflow/RESULT.md` |
| A pullback absorbed after a big one-way bar is a good trend entry | false, tested, dropped | NQ, n 27 | PF 0.81; price twin PF 0.80 over 923 trades | Do not buy the absorbed pullback on 5m | -$122 in 18 weeks; twin -$4,527 in 5 years | library-020, `research/day-1215-flow/RESULT.md` |
| Follow the big trades on the tape | false, tested, dropped | NQ, n 16 | PF 0.68 (smoke, 16 trades) | S10 waits for the year; a big print is a weak clue | -$767 at $250 risk | library-016, `research/foundry/orderflow/RESULT.md` |
| Bar-made delta divergence helps the main bot | false, tested, dropped | NQ | refuted on 5m and 1m, 2026 H1 | Those trades are the bot's best ones: keep them | -$15k to -$31k in 2026 H1 | library-010, `docs/TESTED_AND_REJECTED.md` |
| An opening drive with stacked imbalances is a trade | false, tested, dropped | NQ, n 78 | PF 1.14 on the PC year, below the bar | Closed |  | library-013, `research/day-1215-flow/PLAYBOOK.md` |
| Coming back to a stacked-imbalance zone is a good entry | false, tested, dropped | NQ, n 9 | PF 0.43 (9 trades, small sample) | Do not trade zone retests on 5m |  | library-012, `research/day-1215-flow/PLAYBOOK.md` |
| VPIN used as a filter makes the live bots better | false, tested, dropped | NQ | costs money as a filter | Do not filter trades by toxicity |  | library-008, `research/day-1215-flow/PLAYBOOK.md` |

## 2. The order book

Orders that wait: size, walls, icebergs, orders that vanish.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| The thicker side of the best quotes predicts the very next tick | likely, known from outside | stocks | strong for big-tick stocks, weak for small-tick | NQ is small-tick and the signal lasts moments: entry timing only |  | library-027, [source](https://arxiv.org/abs/1512.03492) |
| The micro-price (book-weighted fair price) beats the mid for the next few ticks | likely, known from outside | stocks | next few ticks | Could choose between limit and market order; no direction trade |  | library-028, `research/orderflow/LITERATURE.md` |
| Using ten book levels forecasts further ahead than the best quote | likely, known from outside | stocks | useful horizon about 2 price changes | Gone before a 1-2 second trader can act |  | library-029, [source](https://arxiv.org/abs/1907.06230) |
| One minute ahead, book imbalance forecasts fail out of sample | likely, known from outside | stocks | out-of-sample R2 below zero at 1 minute | Do not build a 1-minute direction bot on the book |  | library-030, [source](https://arxiv.org/abs/2112.13213) |
| Hidden (iceberg) orders on CME are partly predictable | likely, known from outside | ES | no effect size quoted | Could confirm absorption; needs recorded depth |  | library-031, `research/orderflow/LITERATURE.md` |
| A size that refills at one price (iceberg) holds that price | idea, waits for data | NQ | never measured here | S09 and a detector wait for depth data |  | library-032, `research/day-1215-flow/PLAYBOOK.md` |
| A burst of order flow imbalance carries on for 5 minutes in NQ | idea, waits for data | NQ | not run: no book recorded (S06) | Waits for the PC's book files |  | library-033, `research/foundry/orderflow/PREREG.md` |
| Three minutes of 5-level book lean starts a move | idea, waits for data | NQ | not run: no book recorded (S07) | Waits for the PC's book files |  | library-034, `research/foundry/orderflow/PREREG.md` |
| Offers pulled ahead of a high make the breakout real | idea, waits for data | NQ | not run: no book recorded (S08) | Waits; it is a seconds-long read, more filter than setup |  | library-035, `research/foundry/orderflow/PREREG.md` |
| A big wall that disappears as price comes near is bait | idea, waits for data | NQ | taught, no statistics published | Detector written; needs depth |  | library-036, `research/day-1215-flow/PLAYBOOK.md` |
| A breakout that fails twice into large resting size reverses | idea, waits for data | NQ | taught, no statistics published | Needs depth |  | library-037, `research/day-1215-flow/PLAYBOOK.md` |
| Price moving less than its flow implies shows hidden buyers or sellers | idea, waits for data | NQ | D02, not run | The academic way to see absorption; waits for real ticks |  | library-038, `research/discretion/d-flow/PREREG.md` |

## 3. Levels and stops

Prices where stops and orders sit: sweeps, highs and lows, volume at price.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Stops sit just past round numbers and set off runs; profit orders sit on them | likely, known from outside | general | FX order book data | The idea behind sweep trading: ask if the run is absorbed or keeps going |  | library-043, `research/orderflow/LITERATURE.md` |
| The main sweep bot wins when order flow is against it | idea, we use it | NQ, n 44 | +2.19R against vs -0.29R with (44 sessions) | Never add a 'flow must agree' filter | filters cost $3.7k to $8.8k | library-058, `docs/TESTED_AND_REJECTED.md` |
| A failed first-hour break with trapped traders reverses | idea, waits for data | NQ, n 12 | PF 0.82 in 12 trades | S11 waits for the PC's year | -$250 at $250 risk | library-054, `research/foundry/orderflow/RESULT.md` |
| The point of control pulls price back inside value | idea, tested, dropped | NQ | PF 1.80 / 1.93 / 1.78 / 1.41 but 0.41 a week, placebo p 0.08 | Nice shape, too rare and not beyond luck; ES lost | +$6,876 in 2021-25 at $250 risk | library-053, `research/foundry/auction` |
| Fading the first touch of a level that closes back works | false, tested, dropped | NQ, n 1,050 | PF 0.77, 2021-25 | Do not fade levels without more | -$4,908 per micro over 5 years | library-041, `research/day-1215-flow/RESULT.md` |
| Waiting for a confirmation bar rescues the level fade | false, tested, dropped | NQ, n 921 | PF 0.72, 2021-25 | Confirmation made it worse | -$8,337 per micro over 5 years | library-042, `research/day-1215-flow/RESULT.md` |
| A sweep of a prior level that closes back inside is a trade by itself | false, tested, dropped | NQ, n 567 | PF 0.98, 2021-25 | The bare sweep has no edge | -$418 per micro over 5 years | library-044, `research/day-1215-flow/RESULT.md` |
| Heavy volume clusters are good limit entries in a trend | false, tested, dropped | NQ, n 154 | PF 0.65, 2021-25 (bar volume twin) | Closed on bars | -$1,189 per micro over 5 years | library-048, `research/day-1215-flow/RESULT.md` |
| Flow WITH the entry helps the reversal bots | false, tested, dropped | NQ, n 19 | with -0.70R (5), against +2.20R (14) | They win when the crowd is on the other side; tiny sample | -$361 with, +$3,262 against, per micro | library-057, `research/wave1211/of-edge/RESULT.md` |
| Fading a poor high or low for its repair pays | false, tested, dropped | NQ | PF 0.91 / 0.16 / 0.16 / 1.51 | Closed | -$1,724 in 2021-25 at $250 risk | library-050, `research/foundry/auction` |
| The 80% value-area rule works on NQ | false, tested, dropped | NQ | PF 0.93, 2021-25 | Closed | -$1,033 in 2021-25 at $250 risk | library-051, `research/foundry/auction` |
| Absorption at a level can be traded on 5-minute bars | false, tested, dropped | NQ, n 2 | 2 trades in 91 sessions | It lives in seconds: do not look for it on 5m |  | library-039, `research/day-1215-flow/RESULT.md` |
| Classic footprint absorption (big volume, tiny range) shows up on NQ 5m | false, tested, dropped | NQ, n 0 | 0 trades; the bar shape is 0.45% of bars | High volume always brings range on NQ |  | library-040, `research/day-1215-flow/PLAYBOOK.md` |
| Sweeps of any 1h or 15m level at any hour pay | false, tested, dropped | NQ | PF 0.69-0.89 | Location and hour matter: not every sweep |  | library-045, `docs/TESTED_AND_REJECTED.md` |
| Sweeps reversed more often in 2026, which explains the good year | false, tested, dropped | NQ | reversal share 0.44 in every year 2021-2026 | The good year is not explained by sweeps coming back more |  | library-046, `docs/TESTED_AND_REJECTED.md` |
| The bot should skip small sweeps when a bigger pool sits just beyond | false, tested, dropped | NQ | failed the pre-set check | Keep them |  | library-047, `docs/TESTED_AND_REJECTED.md` |
| Price returns to a poor (unfinished) high or low | false, tested, dropped | NQ | traded through 45% vs 45% for any extreme | No magnet: ignore poor highs and lows |  | library-049, `research/day-1215-flow/PLAYBOOK.md` |
| Low-volume gaps in the profile are pullback entries | false, tested, dropped | NQ | smoke PF 0.08; prior-day version rejected | Closed |  | library-052, `research/day-1215-flow/PLAYBOOK.md` |
| VWAP bands are good places to fade | false, tested, dropped | NQ | 16 versions rejected; flow version PF 0.62 | Closed |  | library-055, `research/day-1215-flow/PLAYBOOK.md` |
| Thin sweeps (low volume) should be skipped | false, tested, dropped | NQ | 0 pass | Closed |  | library-056, `docs/TESTED_AND_REJECTED.md` |

## 4. Options and forced flow

Dealers, gamma and funds that must trade.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| VIX measures predict how big tomorrow's range is | likely, we use it | NQ | range clusters; direction does not | Use for stop and size expectations only |  | library-065, `docs/TESTED_AND_REJECTED.md` |
| Dealer hedging drives end-of-day momentum in futures | likely, known from outside | general | published on 60+ futures | True on paper; every NQ version here lost after costs |  | library-061, `research/discretion/d-flow/SOURCES.md` |
| Dealer gamma tells which days trend and which reverse | false, tested, dropped | NQ | day-type switch PF 1.5 / 0.87 / 0.92 | Do not switch style on gamma | -$11.9k in 2021-24 | library-059, `docs/TESTED_AND_REJECTED.md` |
| Last-30-minute momentum with low gamma pays on NQ | false, tested, dropped | NQ | PF 0.92 / 1.18 / 1.07 / 0.61 | The closest gamma rule still loses | -$7,732 in 2021-25 at $250 risk | library-060, `research/foundry/s-momentum/RESULT.md` |
| Leveraged-ETF rebalancing gives a trade from 15:30 to 15:55 | false, tested, dropped | NQ | 2021-25 PF 0.67 | Closed | -$21.9k in 2021-25 | library-062, `docs/TESTED_AND_REJECTED.md` |
| A VIX spike is a buy signal for NQ the same day | false, tested, dropped | NQ | 0 trades Jul-Oct 2026; 7 in the fresh window lost | Too rare to matter | -$1,832 in the fresh window | library-066, `research/foundry/s-vix/RESULT.md` |
| Gamma, VIX or skew levels tell the bots when to stand aside | false, tested, dropped | NQ, n 40 | 0 of 40 filters; no steady sign | Do not gate the bots on option gauges |  | library-063, `docs/TESTED_AND_REJECTED.md` |
| VIX term structure predicts tomorrow's direction | false, tested, dropped | NQ | signs flip across periods | It predicts range, not direction |  | library-064, `docs/TESTED_AND_REJECTED.md` |
| Dark-pool buying (DIX) predicts the next day | false, tested, dropped | NQ | PF 1.23 / 9.53 (5 trades) / 0.82, p 0.068 | Closed |  | library-067, `docs/TESTED_AND_REJECTED.md` |

## 5. The clock

Time of day, the open, the close, the auctions.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| The first-hour direction tends to hold to the close | idea, we use it | NQ, n 975 | PF 1.31, all 5 years up; 2026 H1 PF 1.03 | Real but small; an eval is a coin flip with it | +$19,846 per micro in 2021-25 | library-068, `research/day-1215-flow/RESULT.md` |
| A first-hour range break in the gap's direction pays | idea, waits for data | NQ, n 411 | passed 6 of 6 gate checks, 1.7 trades a week | The best rule on forward paper; picked on the same data, so not proof | about $320 a month at $250 risk | library-073, `research/foundry/s-ibext/RESULT.md` |
| A new high or low made at lunch keeps going | idea, tested, dropped | NQ | PF 1.25, 2021-25; 2026 H1 PF 0.79; p 0.035 / 0.040 | Closest clock rule, failed 2026 and ES | +$9,759 in 2021-25, -$1,455 in 2026 H1 | library-071, `research/foundry/s-tod/RESULT.md` |
| An open that drives away at once keeps going | idea, tested, dropped | NQ | PF 1.40 / 1.13 / 2.71 / 1.43; ES lost | Good shape, failed the gate | +$6,739 in 2021-25 at $250 risk | library-074, `research/foundry/auction` |
| The first half hour predicts the last half hour | false, tested, dropped | NQ | PF 0.74-0.80, 2021-25 | Published in stocks, dead in NQ after costs | -$7k to -$12k in 2021-25 | library-069, `research/foundry/s-momentum/RESULT.md` |
| The 15:50 imbalance window follows the day's move | false, tested, dropped | NQ | PF 0.89 / 0.75 / 0.23 / 2.14 | Loses 3 of 4 periods | -$1,929 in 2021-25 at $250 risk | library-070, `research/foundry/s-tod/RESULT.md` |
| The lunch-range break toward the late side pays | false, tested, dropped | NQ | PF 1.30 / 0.75 / 0.61 / 1.59 | Lost both 2026 halves | +$6,431 then -$988 and -$585 | library-072, `research/foundry/s-tod/RESULT.md` |
| NQ drifts up overnight around the European open after a US selloff | false, tested, dropped | NQ | loses 2021-25 and 2026 H2 | Closed | -$29 / +$401 / -$728 a month | library-077, `docs/TESTED_AND_REJECTED.md` |
| Turn-of-month, expiry week and quarter-end flows give an NQ day trade | false, tested, dropped | NQ, n 174 | 174 variants, none passed | Closed |  | library-076, `docs/TESTED_AND_REJECTED.md` |
| Overnight inventory corrects at the open | false, tested, dropped | NQ | PF 1.07 / 1.36 / 0.58 / 0.69 | Closed |  | library-075, `research/foundry/auction` |

## 6. Other markets

The S&P future, the big stocks, who moves first.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| ES 5m history before April 2025 is missing here | likely, we use it | ES | ES 5m starts 2025-04-14 | Every ES check covers about 20 months only |  | library-085, `research/foundry/s-leadlag/RESULT.md` |
| Index futures move first; stocks and ETFs follow | likely, known from outside | ES | E-mini leads price discovery | Reading stocks to trade NQ is reading the follower |  | library-078, `research/orderflow/LITERATURE.md` |
| Flow in one stock helps forecast another | likely, known from outside | stocks | mostly explained by its own flow; fades fast | Do not expect QQQ stock flow to call NQ minutes ahead |  | library-083, [source](https://arxiv.org/abs/2112.13213) |
| ES order flow leads NQ minutes ahead | idea, waits for data | NQ | D12, not run: no ES flow | Waits for the PC's ES files |  | library-084, `research/discretion/d-flow/PREREG.md` |
| ES leads NQ on 5-minute bars | false, tested, dropped | NQ | no lag effect in any period | Closed at 5m; seconds are lane d-leadlag's question | -$4,348 in Apr-Dec 2025 | library-079, `research/foundry/s-leadlag/RESULT.md` |
| One index sweeps and the other does not (SMT) = reversal | false, tested, dropped | NQ | PF 0.67 / 1.41 / 0.30 / 0.98 | Do not trade SMT | -$2,582 in 2025, -$2,459 in Jul-Oct 2026 | library-080, `research/foundry/s-leadlag/RESULT.md` |
| ES confirming the opening breakout makes it better | false, tested, dropped | NQ | 2026 H1 +$3,725 without it, +$918 with it | Do not require ES to agree | -$2,807 in 2026 H1 | library-081, `research/foundry/xmarket/RESULT.md` |
| Pairs trading NQ against ES intraday works | false, tested, dropped | NQ | flat before costs at 7 trades a week | Two sets of costs kill it | -$46k to -$53k in 2025 | library-082, `docs/TESTED_AND_REJECTED.md` |

## 7. Fills and costs

What an order really costs us.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Our real entries slip far less than feared | likely, we use it | NQ, n 29 | median 0 ticks per fill, +4 per signal (29 fills) | Plan 7-8 ticks on entries, about 1 on stops | $3.50 to $4 a micro on an entry | library-086, `research/foundry/s-fills/RESULT.md` |
| Wide stops make commission almost free; tight stops do not | likely, we use it | NQ | median stop 86 points = 1.4 micros at $250 | Tight-stop order flow setups pay the most costs | $1.90 a micro round trip | library-091, `research/foundry/s-ibext/RESULT.md` |
| The seconds we lose are ours, not the broker's | likely, we use it | NQ | sent 3 to 15 s after the open; broker answers in 0.25 s | Send all accounts at once: cheapest fill gain there is |  | library-088, `research/foundry/s-fills/RESULT.md` |
| London entries cost more than New York ones | idea, we use it | NQ, n 20 | +6.5 ticks median, 20 fills | Most trades of the second bot are in London: the cost counts there | about $3.25 a micro | library-087, `research/foundry/s-fills/RESULT.md` |
| Stops filled at their price on the one day we could check | idea, we use it | NQ | 1 exit day (12-09) | Too few to trust; fast minutes are lane d-fills' question |  | library-090, `research/foundry/s-fills/RESULT.md` |
| Waiting for the book to lean our way inside the entry minute saves ticks | idea, waits for data | NQ | never measured | The most realistic use of the book for us: every trade gains | a few ticks, $0.50 each per micro | library-092, `research/orderflow/LITERATURE.md` |
| A limit order at the signal price beats a market order | false, tested, dropped | NQ | fills 92-98%, misses the runners | Keep market entries for the second bot | $224 to $383 a month worse in Jan-Jun | library-089, `research/foundry/s-fills/RESULT.md` |

## 8. Size and rules

How much to risk, and the prop firm's rules.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Risking 20% of the room instead of 40% on a funded 25K earns more and dies less | likely, we use it | NQ | accounts lost per 6 months 1.21 to 0.53 (2021-25) | Already carded; the owner decides | +$29 / +$24 / +$7 a month | library-096, `research/foundry/s-size/RESULT.md` |
| No strategy we have pays out from a fresh eval more than 16% of the time over 2021-26 | likely, we use it | NQ, n 42 | 72-89% blow up first (all years) | The money case rests on 2026 being the normal market |  | library-093, `research/foundry/s-prop/RESULT.md` |
| The 50% best-day rule is what stalls funded accounts, not losing | likely, we use it | NQ | one 6-8R day must be doubled first | Watch the best day as closely as the floor |  | library-095, `research/foundry/s-prop/RESULT.md` |
| On 2026 data the two live bots reach a first payout 58-64% of the time from an eval | idea, we use it | NQ | median 30-37 trading days | Good only if the market stays like 2026 |  | library-094, `research/foundry/s-prop/RESULT.md` |
| A volatility gauge on size improves the paper leader | false, tested, dropped | NQ, n 457 | same trades, same money at 1-2 micros | Size is too small for it to matter | +$14,589 vs +$13,263 in 2021-25 | library-100, `research/foundry/s-vix/RESULT.md` |
| Smaller size makes evals pass more often | false, tested, dropped | NQ | blow-ups fall, but so do passes | Keep 40% on Builder evals | -$9 to -$29 a month at 20% | library-097, `research/foundry/s-size/RESULT.md` |
| Accounts should take turns on trades | false, tested, dropped | NQ, n 2,000 | January odds fall 36% to 82% | All accounts take the same trade |  | library-099, `research/quant/x-team/RESULT.md` |
| Fixed dollar risk is safer than a share of the room | false, tested, dropped | NQ | 25K eval blow-ups 1% to 13-17% (H1) | Do not use fixed dollars on evals |  | library-098, `research/foundry/s-size/RESULT.md` |

## 9. The mind

How an AI should read, decide and pass.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| Every school of tape reading agrees: pick the level first, then read the flow | idea, known from outside | general | 5 schools, no audited results from any | Flow with no level is noise: no level, no trade |  | library-108, `research/discretion/d-flow/SOURCES.md` |
| Footprint thresholds (300%, 3 stacked, 9 lots) are habits, not research | idea, known from outside | general | no published test found | Never tune around them |  | library-109, `research/discretion/d-flow/SOURCES.md` |
| When Claude is surest, it is right more often | idea, waits for data | NQ, n 32 | +0.44R at confidence 4 (32 trades) | Not planned beforehand: only a question for the next exam |  | library-103, `research/quant/x-blind/RESULT.md` |
| Claude can read an NQ chart better than a simple breakout rule | false, tested, dropped | NQ, n 207 | +0.13R vs +0.14R for the opening range; p 0.042 vs coin flip | Do not let Claude trade charts by eye | $12 a trade vs $31, 1 micro | library-101, `research/quant/x-blind/RESULT.md` |
| Claude's chart reading held up in the recent market | false, tested, dropped | NQ, n 76 | -0.15R in 2025-26 | The recent market is the one we would trade | -$20 a trade | library-102, `research/quant/x-blind/RESULT.md` |
| Machine learning can call NQ's daily or hourly direction | false, tested, dropped | NQ, n 15 | AUC 0.50-0.53 out of sample | A coin flip after costs |  | library-104, `research/foundry/s-ml/RESULT.md` |
| A model can learn which bot trades to skip | false, tested, dropped | NQ | cut money | Do not add a learned skip filter |  | library-105, `research/foundry/s-ml/RESULT.md` |
| A learned exit beats the fixed target | false, tested, dropped | NQ | walk-forward, not adopted | Leave the exits alone |  | library-106, `docs/TESTED_AND_REJECTED.md` |
| An automatic regime label beats always saying 'normal day' | false, tested, dropped | NQ | 52% vs 56% | Do not switch bots on a regime model |  | library-107, `docs/TESTED_AND_REJECTED.md` |

## 10. News

Releases, the Fed, earnings.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| CPI and jobs-day moves go on in the afternoon | idea, tested, dropped | NQ | PF 1.29 / 3.04 / 1.39 / 1.09, 0.23 trades a week | Positive everywhere but too rare to tell from luck |  | library-113, `docs/TESTED_AND_REJECTED.md` |
| Trading the 08:30 release-hour range break pays | false, tested, dropped | NQ | PF 1.12 / 0.53 / 1.12 / 1.51 | Closed | -$175 a month in 2026 H1 | library-110, `research/foundry/s-events/RESULT.md` |
| The 10:00 ISM range break pays | false, tested, dropped | NQ | PF 0.92 / 1.11 / 2.30 / 4.31 | 2021-25 flat, ES lost | +$1 a month in 2021-25 | library-111, `research/foundry/s-events/RESULT.md` |
| Fading or following the second move after CPI and jobs works | false, tested, dropped | NQ, n 69 | PF 0.32 / 0.12 / 0.00 | Closed |  | library-114, `docs/TESTED_AND_REJECTED.md` |
| The day after the Fed follows the Fed-day move | false, tested, dropped | NQ | loses 3 of 4 periods | Closed |  | library-112, `research/foundry/s-events/RESULT.md` |

## 11. The data

What we have, what we miss, where to get it.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| We have 91 real NQ flow sessions and every one is already used | likely, we use it | NQ, n 91 | 2026-07-23 to 11-26 | They can suggest, never prove |  | library-115, `research/day-1215-flow/RESULT.md` |
| No NQ order flow before November 2025 exists on our side | likely, we use it | NQ | PC ticks start Nov 2025 | No order flow rule can be checked on 2021-25 |  | library-116, `research/foundry/orderflow/RESULT.md` |
| The PC holds about 160 unseen NQ flow sessions | likely, waits for data | NQ, n 160 | Nov 2025 to Jul 22 2026 | One owner step at the PC unlocks the verdict on 23 rules |  | library-117, `research/day-1215-flow/RESULT.md` |
| Zero days of order book depth were ever recorded here | likely, waits for data | NQ, n 0 | 0 depth days as of 12-15 | Every day not recorded is lost |  | library-118, `research/day-1215-flow/RESULT.md` |
| Delta guessed from price bars stands in for real delta | idea, we use it | NQ | r 0.71 per 5m bar, weaker over an hour | Fine for a rough look, never for a verdict |  | library-119, `research/day-1215-flow/RESULT.md` |

## 12. The memory

What was tested before, so it is not tested twice.

| claim | grade | market, sample | number | what we do | $ | from |
|---|---|---|---|---|---|---|
| The old proof test could not pass even a real edge | likely, we use it | NQ, n 18,036 | 0% of planted edges passed, even PF 1.50 | Use the CG-1 bar; it lets through about 1 lucky rule in 128 |  | library-125, `research/foundry/s-gatecheck/RESULT.md` |
| Our bar finds a small edge only at high trade counts | likely, we use it | NQ | PF 1.20 found 11% / 28% / 62% at 1 / 3 / 10 trades a week | A 'no' on a rare setup is weak evidence |  | library-126, `research/foundry/s-gatecheck/RESULT.md` |
| Twelve academic flow rules (D01-D12) are frozen and wait for the PC's year | likely, waits for data | NQ, n 12 | written before any run | Do not change or re-run them on NQ |  | library-124, `research/discretion/d-flow/PREREG.md` |
| Eleven textbook flow rules (S01-S11) are frozen and wait for the PC's year | likely, waits for data | NQ, n 11 | 0 look good in the smoke | Do not change or re-run them on NQ |  | library-123, `research/foundry/orderflow/RESULT.md` |
| Order flow exits protect the bots' profit | false, tested, dropped | NQ, n 22 | 22 tests, 0 pass, best raw p 0.17 | They cut the 5-8R runners | -$3.9k to -$6.6k | library-121, `docs/TESTED_AND_REJECTED.md` |
| Order flow filters make the live bots better | false, tested, dropped | NQ | 40+ versions, 0 pass | Stop testing flow filters on the bots | -$3.7k to -$8.8k | library-120, `research/foundry/orderflow/PREREG.md` |
| 66 textbook quant ideas were tried in one hunt | false, tested, dropped | NQ, n 66 | 0 pass | Do not repeat them |  | library-127, `docs/TESTED_AND_REJECTED.md` |
| Twenty-three taught order flow setups come with audited results | false, tested, dropped | general, n 23 | 0 of the sources publishes any | Treat every course claim as a guess |  | library-122, `research/day-1215-flow/PLAYBOOK.md` |

## Lanes in this build

library (127)
