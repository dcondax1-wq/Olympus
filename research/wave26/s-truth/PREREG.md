# s-truth: is ATLAS's edge real, and what should he honestly expect a month? (written BEFORE any run, 2026-12-26 17:20 ET)

Research only. engine/, server.py, live_model*.json, second_model.json, sizing and arming are read only. No order, nothing armed.

## Already known before this file (so nothing here is a blind test of the past)
- ATLAS = EMA (ema_lon_vix) + MACD (macd_sweep) + S/R (sr_nyreclaim). Rules picked 2026-10-22 on 2026 Jan-Jun from 192,776 + 221,184 (two
  families) + 201,908 versions. Jul 1 - Oct 16 was the check. The picks ALSO had to be "not negative" in 2021-25, so 2021-25 is partly used up too.
  Only days after 2026-10-16 were never seen by the search: about nine weeks.
- Known numbers at $250 a trade: whole live book 2021-23 +$192 a month, 2024-25 +$205, 2026 Jan-Jun +$3,083, Jul-Dec +$1,666 (atlas-levels).
  A random-side placebo over all years together was passed (p 0.01; s-live-cg1). At heavy fills 2021-25 loses.
New here: the split by period and member, no-pattern markets run through the real code, the size of the search, ranges, wobble, one honest number.

## Data, trades, costs
NQ 5m (data/NQ_5m.csv; 1m path for MACD in 2026 as live), 2021-10-18 -> 2026-12-22. Book = the live account rules as `foundry/atlas-levels` replays
them (never opposite LIT, one position, 2 a day); its counts must be reproduced first. $250 a trade, micros = max(1, floor(250 / (stop x $2))), cap 20.
Costs, $1.90 a micro always, ticks on market fills (targets are limits, no slippage):
C1 = 1 in / 1 out (protocol) | C2 = 2 / 2 | C3 = 3 / 3 | CM = 8 in / 1 out (the planning number measured on his 29 live fills, s-fills) | CH = 12 / 10 (heavy).
Periods: 2021-25; 2026 Jan-Jun (PICKED ON); 2026 Jul 1-Oct 16 (check); UNSEEN = 2026-10-17 .. 12-22. Also each calendar year.

## Tests
1. **Random side** (per member and the three together, per period): the live simulators, same bar, same stop distance and target distance, coin-flip
   side. 1,000 draws. p = (1 + draws with net R >= real) / 1,001.
2. **Random day**: same side, same clock minute, stop and target distance scaled by the 5m ATR of that day, a random session within 30 sessions of
   the real one (Mondays kept out for EMA). 1,000 draws. (Has the ENTRY information beyond time of day and direction?)
3. **No-pattern markets**: the real five-year tape with every 5m bar's move and shape flipped up / down by a fair coin. Volatility by day and minute
   stays exactly as it was; anything readable in the direction of price is gone. All three members' own code runs on it, rules unchanged, no
   LIT rule (the real tape is scored the same way, 5m path for both). 200 markets; price must stay within 0.6-1.6 x of the real price every day
   (redraw otherwise). p per member / book / period on average R a trade and on net $.
4. **The search itself**: (a) for each member, the deflated Sharpe idea: best t expected from luck among its versions, with the number of versions as
   published and with an effective number from the stored grid (versions with distinct results); (b) from the stored grids: among versions that looked as good as
   the pick in Jan-Jun (H1 t within 0.25), what share of the Jan-Jun R per trade was left in Jul-Oct 16 (the haircut). (c) If time allows: a small
   grid per member re-searched on the no-pattern markets with the original pick rule (best H1 t, 1-5 trades a week, 2021-25 not negative).
5. **Ranges**: block bootstrap (blocks of 5 and of 20 sessions, 10,000 draws) of $ a month per period and cost level: 5 / 50 / 95 and the chance the
   true mean is above zero.
6. **Wobble**: every number in the three rules one step down and one step up, one at a time, plus on / off for each yes/no part. All rows reported; nothing is chosen.
   Flags: share of neighbours that stay above zero in every period; the median neighbour's $ against the live rule's $.
7. **Slippage**: C1, C2, C3, CM, CH for every period and member; the break-even ticks a side.
8. **By year, half-year, member, side**; the share of money from the best 5 / 10 trades; losing months; longest losing run.
9. **Price-level check**: data/NQ_5m.csv is back-adjusted, so 2021 prices sit thousands of points too high, and the VIX-band target = VIX% x price. The live bot
   uses the true price. Re-run EMA and MACD with the true (unadjusted) price in that one place. It is a data correction, not a variant to pick; both reported.
10. **ES, same rules** (the stored port, k 0.28): test 1 on it, reported as the independent market. (Lane s-es does the full ES work.)

## The honest number (formula fixed now)
Half-year blocks (first = 2021-10-18..2022-06-30, then Jan-Jun / Jul-Dec; 2026 Jul-Dec is split at Oct 16), $ a month at CM costs, $250 a trade, with test 9's
true-price targets. **2026 Jan-Jun is left out** (the rules were picked on it). Random-effects mean over the blocks (DerSimonian-Laird; each block's error from its
daily $). Main number = that mean. Range = 5-95% for (i) the long-run mean, (ii) one future month, (iii) the next six months together, by drawing a
block's true mean from the fitted spread, then sessions (blocks of 5) from that block. Shown next to it, never instead: 2021-25 only; Jul-Dec 2026 only; UNSEEN only; all incl. Jan-Jun.
His account: the Builder 25K funded from $0 and the Builder 25K eval with the bot's real size function (the loops of s-size-live / s-size), ATLAS only, pools = 2021-25,
2026 Jul-Dec, and the mix the honest number uses: pass / lost, first payout odds, $ to him in 6 months, minus his real $63 a new 25K.

## Verdict (fixed now)
- REAL if: test 1 and test 3 p < 0.05 for the book in 2021-25 AND in Jul 1-Dec 22 2026 together, net > 0 at CM costs in both, and the 5% end of the long-run mean is above 0.
- NOT REAL if: test 3's p > 0.20 in 2021-25 or the main number is <= 0 at CM.
- Otherwise: UNPROVEN, with what would settle it (how many more trades to tell the honest number from zero at 80% power).
Per member the same words; a member called NOT REAL does not mean "switch it off": dropping members was tested and rejected (atlas-revive); it becomes a question for
the owner's list only if the book without it is better in every period at CM (counted as 3 more tries).
Tries counted: tests 6 + 9 + the 3 drops; the number is printed in the report. No rule is changed by this lane.
