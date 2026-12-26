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
