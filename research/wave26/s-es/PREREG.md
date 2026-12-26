# s-es: ATLAS and LIT rules unchanged on ES. Pre-registration (2026-12-26, before any run of this lane)

Paper research only. No bot code, model file or sizing is touched.

## What is already known (not claimed as new)
ES as its own stream was rejected five times: LIT 11-13, 11-26, 12-20, 12-21; ATLAS 11-13, 11-30, 12-15, 12-21 (docs/TESTED_AND_REJECTED.md). Those
results were SEEN before this file was written, so part A is a replication, not a fresh test. The new reasons are parts B-F: nobody asked WHY ES fails, whether
the ES sample is big enough to say anything about the NQ edge, whether signals transfer between the markets, or what an equal-total-risk split does.

## Data and costs
data/NQ_5m.csv, data/ES_5m.csv (futures only). ES starts 2025-04-14: there is NO ES 2021-24, so "2021-25" on ES means 2025 Apr 14 - Dec 31, about 8.5 months.
ES has a hole 2026-10-19..22. 5m execution on both markets (no ES 1m file), so NQ is run on 5m too. $1.90 a micro round trip + 1 tick on every market fill (stop, time, entry).
Stress = 1 more tick each side. Periods: P1 2025-04-14..12-31, P2 2026-01-01..06-30, P3 2026-07-01..10-16, P4 2026-10-17..12-23. NQ also 2021-10..2025-04-13 for context.
A trade whose entry and exit straddle a contract switch is dropped and counted.

## A. Replication, unchanged rules (generators tools/second_*.py and engine/lit.py; own scoring code)
A1-A3 EMA / MD / SR on ES, k = 0.28 (price ratio); A4 the three together; A5 LIT on ES (k 0.18, engine/lit_markets).
Second scale for the point limits k = 0.18 (5m ATR ratio), A1b-A4b. NQ on the same code and dates = the yardstick.
Reported: R a trade BEFORE costs and after, so "no edge" and "edge eaten by costs" are told apart.

## B. Is the ES failure evidence about the NQ edge?
Bootstrap by week (10,000): 90% range of ES R a trade before costs; range of (NQ - ES) on the same weeks. Power: the chance that the ES sample comes out this bad or worse if ES truly
had NQ's (i) same-dates and (ii) 2021-10..2025-04 R a trade before costs (block bootstrap of NQ trades, ES count). Words fixed now:
power result under 5% = "ES contradicts it"; 5-20% = "leans against"; over 20% = "ES cannot tell".

## C. Swap test (one plain simulator on both sides: market entry at the next 5m open, stop, target, flat 15:55; no breakeven, no 15-minute check)
C1 NQ signals traded on NQ, C2 NQ signals traded on ES, C3 ES signals on ES, C4 ES signals on NQ; for EMA, MD, SR, all three, LIT (20 cells).
The stop and target distances move across by the ratio of the two markets' average daily range over the prior 20 sessions (known before the trade).
Stop-free check: signed move from entry to +60 minutes and to 15:55 in units of that 20-day range, both markets.
Reading fixed now: C2 about as good as C1 = the signal times an index-wide move; C2 near zero = the edge is NQ-only (or luck).

## D. A possible second stream worth money: ES signals on MNQ
D1 = C4 all three members, only when no NQ ATLAS trade opened in the same direction in the 60 minutes before and none is open. Gate: net > 0 and PF >= 1.15 in P1-P4, placebo side and time p < 0.05
(200 draws), deflated Sharpe >= 0.95 at this lane's count, still positive with stress.

## E. ES agreement as a filter for NQ ATLAS (known at entry)
E1 keep an NQ ATLAS trade only if an ES signal of the same direction opened in the 60 minutes up to and including its entry. E2 skip it if the latest ES signal in that window points the other way.
Pick on P2, check on P3 + P4 and P1. Yes only if net $ is higher than trading all in every period.

## F. Together, at the SAME total risk
F0 NQ ATLAS $250 a trade; F1 NQ $125 + ES $125; F2 NQ $250 + ES $250 (the old, doubled-risk way). Whole micros (floor, no trade under 1). Net, $/month, max DD, worst day, daily and weekly
correlation, Builder 25K eval (+$1,500, $1,000 end-of-day trailing floor stopping at +$100, $600 day pause; $63 a try) and first payout ($1,350, best day <= 50%): start on every session of the period, no reshuffling.
Yes only if F1 beats F0 on net / max DD in P1, P2 and P3+P4.

## Count
A 9, C 20, D 1, E 2, F 2 = 34 variants. Nothing is tuned; any extra run goes in an addendum marked "after seeing". A pass = text for a yes / no card, never a live change.

## Addendum 1 (written AFTER seeing A-F, before running G and H)
A-F showed: ES fails before costs too (+0.11R a trade against NQ's +0.55R on the same dates), and that +0.11R equals NQ's own +0.12R of 2021-10..2025-04. Two follow-ups.
- G "NQ in ES clothes" (1 variant): NQ 5m bars rounded to a tick as coarse, relative to price range, as ES's (0.25 / 0.181316 = 1.38 pt, the 5m ATR ratio already used), same rules, NQ point limits. Scored in R before costs.
  Edge kept = the coarse ES tick is not the reason. Edge gone = the rules live on fine tick detail.
- H "same market, other candles" (5 variants per book, ATLAS and LIT on 5m): 2026 NQ 5m candles rebuilt from the 1-minute file, starting 0, 1, 2, 3, 4 minutes later (0 = control and must match the normal run closely;
  bars before 2026 stay as they are, they only warm up the indicators). A real effect should not care where a candle starts. Reading fixed now, on ATLAS R a trade before costs over 2026-01-05..12-23:
  the average of offsets 1-4 at least 2/3 of offset 0 = robust; 1/3 to 2/3 = partly candle luck; under 1/3 = mostly candle luck. Also by period and by member.
  Limits: 2026 only (no older 1-minute data); clock windows move by up to 4 minutes; the 02:00 and 09:30 openings fall inside a candle for offsets 1-4, a real handicap for an opening-range or open-sweep rule.
- I per-period table of C2, and the chance that NQ's own 2021-10..2025-04 edge produces NQ's 2026 result by luck (week bootstrap). C2 is NOT independent proof: ES moves with NQ, so it inherits any luck in the NQ picks.
Count: 34 + 1 + 10 = 45.

## Addendum 2 (written AFTER seeing G-I, before running J-L)
Seen: ATLAS 2026 before costs 0.85R at offset 0, 0.24-0.38R at offsets 1-4 (40% kept). Rounding prices (G) changed nothing. In the fresh weeks (P4) the shifted books did as well as the normal one.
- J Is the gap more than noise? Week-paired bootstrap of offset 0 minus the average of offsets 1-4, ATLAS and members, 2026 and per period. "Real gap" = 90% range above zero.
- K Does the clock opening explain it? The same gap for entries between 03:00 and 09:25 ET only (EMA, no session opening inside the window) against entries 09:30-12:00.
- L Votes: a trade of the normal book counts a vote for each shifted book whose members signalled the same direction in the 30 minutes up to its entry (real clock time, known at entry).
  L1 trade only with 2 or more votes of 4. L2 all five books at one fifth of the risk each ($50 a trade, scored with fractional size, so a paper yardstick, not tradable on a 25K).
  Yes for L1 only if net $ AND net / max DD beat the normal book in P2, P3 and P4. No 2021-25 check is possible (no 1-minute data), so even a pass is a paper watch only, never a yes / no card.
Count: 45 + 2 = 47 (J and K are diagnostics).

## Addendum 3 (diagnostic only, after seeing J-L): what the shift means for the account
M the F0 account table (NQ ATLAS alone, $250 a trade, Builder 25K) on the four shifted 2026 books next to the normal one. No new idea, no pass / fail.
Also a data check: every shifted entry price must equal the real 1-minute open at that minute + 1 tick.

## Addendum 4 (after seeing J-M, before running N): was ATLAS tuned to one way of cutting the candles?
N re-does the tuning on each of the 5 candle sets. EMA: 1,296 entry rules (the original grid; filter none / no Mondays) x 16 exits. S/R: 96 sweep-reclaim rules around the live one x its exits (2R, 3R, VIX; breakeven on / off; 15-minute
check on / off), 09:30-12:00 window, 1 a day. Pick = most net R in Jan 5-Jun 30 with 15+ trades; then look once at Jul 1-Dec 23. Also: where the LIVE rule ranks in the grid at each offset (100 = best).
Reading fixed now: if every offset has its own equally shiny Jan-Jun winner that fades afterwards, and the live rule ranks near the top only at offset 0, then the shine is tuning. If the live rule ranks near the top at all
offsets, the drop has another cause. These grid rules are never candidates for trading (counted apart: about 5 x 22,000 looks).

## Addendum 5 (after seeing N, before running P): is the shift unfair to rules that use the opening?
N: EMA's live rule ranks 84-100 of 100 (Jan-Jun) at every offset; every S/R rule, not just the live one, is good only at offset 0. That could be an opening effect my shift destroys.
- P "opening-safe shift" (4 books, +1..+4): same shift, but a candle always ends at 02:00 and at 09:30 and the first candle after each is the long one (5 + h minutes, 09:30 to 09:35 + h). No candle mixes prices from before and after an opening.
Reading fixed now, on 2026 R a trade before costs, kept share against offset 0: 2/3 or more = the plain shift was unfair; under 1/3 = the opening is not the excuse; between = partly. Count: 47 + 4 = 51.

## Addendum 6 (after seeing P, before running Q): the mirror test
Q On the part-N grids, tune on each candle set in turn (top 1% by Jan-Jun net R, 15+ trades) and score those same rules in Jan-Jun on the other four sets. Kept share = R a trade there / R a trade where tuned.
Reading fixed now: if rules tuned on normal candles keep about as much as rules tuned on shifted candles (within 15 points), normal candles are not special and the loss is tuning luck. If rules tuned on normal candles keep
clearly less, the clock itself matters. Second check without any tuning: the average grid rule at each offset, Jan-Jun and Jul-Dec. Diagnostic only; reuses the part-N looks, no new variants.

## Addendum 7 (after seeing Q, before running R): is S/R's clock-candle effect real?
Q: EMA tuned on normal candles keeps 48%, tuned on shifted ones 34-58%: normal is not special. S/R: every rule of the family is good on normal candles in both 2026 halves (0.38R / 0.14R net), bad on shifted ones.
- R The AVERAGE of the same 96 x 12 S/R rules, no picking, normal candles, net of costs: NQ 2021-10..2025-04-13 by year, NQ 2025-04-14..12-31, and ES (k 0.28) in its four periods.
Reading fixed now: average above +0.05R in NQ 2021-25/04 AND NQ 2025 AND ES 2025 AND ES 2026 = a real clock effect worth more work. Positive only in NQ 2026 = that year's luck or a passing market mood. Between = said as it is.
Diagnostic, no new candidate.

## Addendum 8 (after seeing R, before running T): the same two checks for MACD
T 1,152 MACD rules (its original grid: 8 signal types x 12 exits x 3 sweep depths x 4 hour windows; market entry, no trend filter, 1 a day), on the five candle sets. Mirror test as in Q (same reading: within 15 points =
normal candles are not special), and the average rule as in R on normal candles for 2021-10..2025-04-13, 2025 Apr 14-Dec, 2026 Jan-Jun, Jul-Dec 23. Diagnostic, no new candidate.

Correction after the run: the T grid is 16 signal types x 144 = 2,304 rules, not 8 x 144 = 1,152 as written above. The rules run are the ones listed.
