# What each pillar has learned so far

Built 2026-12-27 23:42 UTC by `engine/market_learn.py` from 4200 backtest trades (the repo's own backtests on NQ futures data, costs in) + live / paper rows. Research only: nothing live changes.

How to read it: a lesson is a context bucket where the pillar did worse (or better) than its own average in ALL THREE spans (Jan-Jun 2026, Jul-Oct 2026, 2021-25). The chance line says how many such lessons you get with the results shuffled at random - if the real count is not clearly above it, the lessons are hints, not an edge.

**Now** (after the 2026-12-22 close): trend regime (5-day ER 0.761), prior day normal, VIX <15 (VIX 14.82 on 2026-12-24).

## LIT (Zlarior)
- Losses Jan-Jun 2026 (33 trades, -$8,524): never worked 60.8%, worked then turned 33.5%, shaken out 0.0%, news 5.7%
- Losses Jul-Oct 2026 (20 trades, -$5,202): never worked 64.6%, worked then turned 31.0%, shaken out 4.3%, news 0.0%
- Losses 2021-25 (236 trades, -$98,754): never worked 67.3%, worked then turned 27.3%, shaken out 4.1%, news 1.2%
- Strong lessons (same side in all 3 spans, |z| >= 2.0): 0 found vs 0.5 with the results shuffled (p 1.0) - no better than chance, read them as hints
- By regime (avg R Jan-Jun / Jul-Oct / 2021-25): mixed 0.795 / 0.475 / -0.044; range 1.373 / 0.064 / -0.018; trend 0.483 / 1.64 / 0.098
- By VIX (avg R Jan-Jun / Jul-Oct / 2021-25): VIX 15-20 0.411 / 0.742 / -0.022; VIX 20-25 0.715 / None / -0.064; VIX 25+ 2.846 / None / 0.336; VIX <15 2.328 / 0.775 / -0.02
- LIT (Zlarior) does worse when: the day half used (0.5-0.8 ATR). Avg R 0.491 / 0.455 / -0.123 (Jan-Jun / Jul-Oct / 2021-25, 145 trades), -$11,094 vs a normal trade, z -1.18 (weak)
- LIT (Zlarior) does worse when: VIX 15-20. Avg R 0.411 / 0.742 / -0.022 (Jan-Jun / Jul-Oct / 2021-25, 297 trades), -$14,111 vs a normal trade, z -0.89 (weak)
- LIT (Zlarior) does worse when: London late 05-08. Avg R 0.707 / 0.431 / -0.043 (Jan-Jun / Jul-Oct / 2021-25, 164 trades), -$740 vs a normal trade, z -0.61 (weak)
- LIT (Zlarior) does best when: a big overnight range. Avg R 0.808 / 1.487 / 0.041 (Jan-Jun / Jul-Oct / 2021-25, 136 trades), +$451 vs a normal trade, z 0.61 (weak)
- LIT (Zlarior) does best when: the day's range under half an ATR so far. Avg R 0.936 / 0.855 / 0.046 (Jan-Jun / Jul-Oct / 2021-25, 423 trades), +$10,513 vs a normal trade, z 0.54 (weak)
- Today's read: trending weeks + VIX <15: 70 past trades, avg R 0.193 vs 0.161 overall

## ATLAS
- Losses Jan-Jun 2026 (51 trades, -$12,724): never worked 37.3%, worked then turned 11.3%, shaken out 49.3%, news 2.1%
- Losses Jul-Oct 2026 (21 trades, -$4,478): never worked 51.3%, worked then turned 2.8%, shaken out 45.9%, news 0.0%
- Losses 2021-25 (697 trades, -$168,659): never worked 51.6%, worked then turned 3.9%, shaken out 43.9%, news 0.6%
- Strong lessons (same side in all 3 spans, |z| >= 2.0): 2 found vs 0.6 with the results shuffled (p 0.178) - no better than chance, read them as hints
- By regime (avg R Jan-Jun / Jul-Oct / 2021-25): mixed 0.958 / 0.813 / 0.03; range 1.0 / 0.399 / 0.023; trend 0.859 / 0.567 / 0.086
- By VIX (avg R Jan-Jun / Jul-Oct / 2021-25): VIX 15-20 1.134 / 0.84 / 0.156; VIX 20-25 0.172 / 0.994 / 0.017; VIX 25+ 0.888 / None / 0.085; VIX <15 -0.299 / -0.513 / -0.083
- ATLAS does worse when: entries 50-80% into the day's range. Avg R 0.884 / 0.606 / -0.101 (Jan-Jun / Jul-Oct / 2021-25, 371 trades), -$13,045 vs a normal trade, z -1.31 (weak)
- ATLAS does worse when: the day half used (0.5-0.8 ATR). Avg R 0.793 / 0.432 / 0.033 (Jan-Jun / Jul-Oct / 2021-25, 315 trades), -$3,543 vs a normal trade, z -0.38 (weak)
- ATLAS does worse when: NY AM 09:30-11:30. Avg R 0.771 / 0.554 / 0.042 (Jan-Jun / Jul-Oct / 2021-25, 409 trades), -$2,565 vs a normal trade, z -0.25 (weak)
- ATLAS does best when: VIX 15-20 + London 02-05. Avg R 1.72 / 0.95 / 0.473 (Jan-Jun / Jul-Oct / 2021-25, 260 trades), +$30,920 vs a normal trade, z 3.58
- ATLAS does best when: London 02-05. Avg R 1.335 / 0.661 / 0.237 (Jan-Jun / Jul-Oct / 2021-25, 585 trades), +$29,463 vs a normal trade, z 2.33
- Today's read: trending weeks + VIX <15: 159 past trades, avg R -0.232 vs 0.152 overall

## BLITZ
- Losses Jan-Jun 2026 (98 trades, -$8,815): never worked 70.6%, worked then turned 18.8%, shaken out 10.6%, news 0.0%
- Losses Jul-Oct 2026 (100 trades, -$10,355): never worked 73.9%, worked then turned 20.0%, shaken out 4.4%, news 1.7%
- Losses 2021-25 (929 trades, -$81,497): never worked 67.0%, worked then turned 16.1%, shaken out 16.2%, news 0.7%
- Strong lessons (same side in all 3 spans, |z| >= 2.0): 1 found vs 1.5 with the results shuffled (p 0.723) - no better than chance, read them as hints
- By regime (avg R Jan-Jun / Jul-Oct / 2021-25): mixed 0.041 / 0.126 / 0.035; range 0.233 / -0.005 / -0.001; trend 0.17 / 0.121 / 0.012
- By VIX (avg R Jan-Jun / Jul-Oct / 2021-25): VIX 15-20 0.188 / 0.05 / 0.018; VIX 20-25 0.031 / -0.061 / 0.031; VIX 25+ 0.093 / 0.43 / 0.053; VIX <15 None / 0.339 / -0.032
- BLITZ does worse when: fading the last swing, retrace past 1.0, swing broken + the day half used (0.5-0.8 ATR). Avg R 0.009 / 0.042 / -0.115 (Jan-Jun / Jul-Oct / 2021-25, 283 trades), -$4,583 vs a normal trade, z -2.4
- BLITZ loses when: after a big day + Tuesdays. Avg R -0.017 / -0.238 / -0.115 (Jan-Jun / Jul-Oct / 2021-25, 123 trades), -$2,392 vs a normal trade, z -1.99 (weak)
- BLITZ loses when: trending weeks + NY AM 09:30-11:30. Avg R -0.082 / -0.118 / -0.095 (Jan-Jun / Jul-Oct / 2021-25, 161 trades), -$4,039 vs a normal trade, z -1.93 (weak)
- BLITZ does best when: VIX 20-25 + Thursdays. Avg R 0.309 / 0.342 / 0.166 (Jan-Jun / Jul-Oct / 2021-25, 95 trades), +$2,958 vs a normal trade, z 1.88 (weak)
- BLITZ does best when: trending weeks + VIX 25+. Avg R 0.379 / 0.557 / 0.094 (Jan-Jun / Jul-Oct / 2021-25, 190 trades), +$4,333 vs a normal trade, z 1.81 (weak)
- Today's read: trending weeks + VIX <15: 184 past trades, avg R -0.061 vs 0.036 overall

## ORDER FLOW
- ORDER FLOW: knows nothing yet. Not ready: the tick recorder (NinjaTrader AddOn) is built, never compiled, OFF. 0 tick days verified.
- Prior from bar proxies: No tick data yet, so no OF numbers. Bar-proxy prior for OF3 (LVN rejection, stand-alone): 2021-25 155 trades PF 1.26 +$11,556 (0.71 a week, about $230 a month); 2026 H1 12 trades PF 1.10 +$326; H2 10 trades PF 4.56 +$4,990. 43 pre-registered bar tests, 0 pass.

## Shared (cross-pillar)
- LIT (Zlarior) and ATLAS and BLITZ both do worse in the day half used (0.5-0.8 ATR) (z LIT (Zlarior) -1.18, ATLAS -0.38, BLITZ -1.67)
- LIT (Zlarior) and BLITZ both do better in a big overnight range (z LIT (Zlarior) 0.61, BLITZ 0.93)
- LIT (Zlarior) + ATLAS: 439 days both traded, both lost on 124 (122.7 if unrelated), daily $ correlation 0.296
- LIT (Zlarior) + BLITZ: 297 days both traded, both lost on 75 (72.7 if unrelated), daily $ correlation 0.007
- ATLAS + BLITZ: 406 days both traded, both lost on 127 (128.5 if unrelated), daily $ correlation 0.009

## Fixes tried (3 ever registered; bar = 0.05 / that count)
- 2026-11-24 BLITZ half the prior-day level 4R+ ahead: **rejected** (hold-out weeks -$633; 2021-25 net -$1,112; 2021-25 PF 1.06 -> 1.05)
- 2026-12-13 BLITZ skip fading the last swing, retrace past 1.0, swing broken + the day half used (0.5-0.8 ATR): **rejected** (hold-out p 0.10161 > bar 0.0167 (0.05 / 3 tries); Jan-Jun 2026 net -$177; Jul-Oct 2026 net -$260)
- 2026-12-13 BLITZ half the day half used (0.5-0.8 ATR): **rejected** (hold-out weeks -$43; Jan-Jun 2026 net -$500)
