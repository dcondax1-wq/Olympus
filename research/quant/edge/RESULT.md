# Lane day-1220-quant-edge: result (2026-12-20)

Paper research only. No bot, live_model*.json or engine file was changed. Pre-registration: PREREG.md (3 addenda, all committed
before the runs they cover). Code: forward.py, why2026.py, h6_tf.py, replay_fresh.py here; tools/quant/edge_alarm.py;
tests/test_edge_alarm.py. Data to 2026-12-17.

## 1. Forward check (replay of the live settings on today's bars)
Size: LIT at its base rule ($800 risk up to a 20-pt stop, max 40 micros), ATLAS at $250 a trade. Costs in. "Per 1 MNQ" = one micro.

| Bot | Window | Trades/wk | Win % | PF | Net $ | $/month | Max DD $ | Avg R | $/month per 1 MNQ |
|---|---|---|---|---|---|---|---|---|---|
| LIT | 2021-11..2025-12 | 2.31 | 53.9 | 1.02 | +1,803 | +34 | 19,345 | +0.02 | +15 |
| LIT | 2026 Jan-Jun (pick) | 3.10 | 58.8 | 4.79 | +32,285 | +5,256 | 2,196 | +0.77 | +666 |
| LIT | 2026 Jul 1-Oct 16 (check) | 2.56 | 50.0 | 2.92 | +9,968 | +2,684 | 1,396 | +0.75 | +777 |
| LIT | **FRESH Oct 17-Dec 17** | **1.36** | **33.3 (0 real winners)** | **0.02** | **-1,490** | **-711** | 1,491 | **-0.56** | **-357** |
| ATLAS | 2021-11..2025-12 | 5.07 | 37.2 | 1.09 | +15,162 | +287 | 12,430 | +0.05 | +132 |
| ATLAS | 2026 Jan-Jun | 4.34 | 54.5 | 3.02 | +25,737 | +4,190 | 1,533 | +0.92 | +1,329 |
| ATLAS | 2026 Jul 1-Oct 16 | 3.27 | 56.9 | 2.73 | +8,228 | +2,215 | 1,224 | +0.65 | +955 |
| ATLAS | **FRESH Oct 17-Dec 17** | **3.64** | 37.5 | **2.02** | **+5,231** | **+2,497** | 1,303 | **+0.65** | **+687** |

LIT fresh trades: 0 real winners in 12 (7 stops, 2 fifteen-minute cuts, 3 breakeven / time exits at +0.004..+0.2R); the 33% "win" is those tiny breakevens. Confirmed independently by the day-1220-quant-events lane.

How unusual is the fresh window (12 / 32 trades resampled 20,000 times from each era's trades):
- LIT -6.7R in 12 trades: 1.4% chance if it still trades like 2026, 7.6% if it trades like 2021-25. Worse than both.
- ATLAS +20.9R in 32 trades: 35th percentile of 2026 (normal), only a 5.5% chance of doing this well if it traded like 2021-25.

Replay parity note: the Dec 11 contract roll moved every back-adjusted price by +276.75 pts, so tools/refresh_backtests.py's LIT
parity check now FAILS (2 of 632 trades change in 2022, 29 R values move by a few hundredths through the VIX-band % target).
While it fails, its research/strats_refresh/lit.json writes no fresh LIT trades. Not fixed here (outside the lane): lead item.

### Live vs replay (public tools/web_public/trading/trades.json, live rows to 12-15; one row per signal, accounts merged)
| Bot | Live signals | Replay trades same days | Matched | Same direction | Mean R gap live - replay | Notes |
|---|---|---|---|---|---|---|
| LIT | 4 | 11 | 4 of 4 | 4 of 4 | -0.003R | same minute, same exit (3 stops, 1 BE). Fills = backtest. |
| ATLAS | 8 | 30 | 8 of 8 | 8 of 8 | -0.29R (median +0.02R) | 12-04: stop moved by hand, +0.13R live vs +1.99R replay (-1.86R, ~ -$465 at $250); 12-09 pm stop -1.46R vs -1.02R (-0.44R slippage) |
- Every live trade is a replay trade (no phantom trades, no wrong sides). The live loop = the backtest, as tests.test_lit_live says.
- The gap is trades NOT taken live: LIT 7 of 11 replay trades were not taken (sum -3.15R, so missing them saved money);
  ATLAS 22 of 30 not taken (+10.25R), almost all before the ATLAS live accounts started on 11-06 (since 11-06 only +0.58R missed).

## 2. Why 2026 (monthly bot R vs market factors, 2021-11..2026-12; correlation is not cause)
| Hypothesis | Primary factor | LIT rho (p, Holm) | ATLAS rho (p, Holm) | 2021-25 vs 2026 | Lines up? |
|---|---|---|---|---|---|
| H1 price level / cost share | costs in R | -0.23 (0.04, 0.29) | -0.41 (0.001, 0.009) | 0.036 -> 0.029 R (LIT), 0.052 -> 0.033 R (ATLAS) | ATLAS yes by the rule, but the size is 0.02R of a 0.8R gap: NOT the reason |
| H2 volatility level | RTH range % | +0.10 (n.s.) | +0.07 (n.s.) | 1.63% -> 1.59% (same) | no. In POINTS: range 265 -> 438, ATR 296 -> 520 pts, rho +0.35..0.39, p <= 0.002 both bots |
| H3 sweep reverses by the close | share of PDH/PDL/ONH/ONL sweeps closed back inside | +0.17 (0.09, 0.51) | +0.11 (n.s.) | 0.44 -> 0.44 (flat every year) | no |
| H4 trend persistence | RTH trend efficiency | -0.07 (n.s.) | -0.17 (n.s.) | 0.139 -> 0.136 | no |
| H5 overnight share | overnight range / day range | +0.26 (0.02, 0.16) | +0.45 (<0.001, <0.001) | 0.58 -> 0.68 (outside 2021-25's middle 80%) | ATLAS yes, LIT same sign but not significant after Holm |
| H6 data artefact (causal re-run) | 1m vs 5m-only execution | see below | see below | | LIT: largely yes. ATLAS: no |

H6 (the one real experiment): 2026 has 1-minute bars, 2021-25 does not.
| Run | 2021-25 avg R / net | 2026 Jan-Jun | 2026 Jul-Oct 16 | Fresh |
|---|---|---|---|---|
| LIT live (1m execution in 2026) | +0.02R / +$1,803 | +0.77R / +$32,285 | +0.75R / +$9,968 | -0.56R / -$1,490 |
| LIT on 5m only | +0.02R / +$2,304 | +0.13R / +$5,290 | +0.30R / +$1,532 | -0.51R / -$443 |
| ATLAS members raw, with 1m | (5m) | +0.98R (118 trades) | +0.54R | +0.65R |
| ATLAS members raw, 5m only | | identical | identical | identical |
- LIT: about 85% of its 2026 edge comes with the 1m entry and management (CISD on 1m, 15-minute cut). 2021-25 never had 1m bars,
  so "LIT loses in 2021-25" compares a 5m bot with a 1m bot. The honest reading: we do NOT know how 1m-LIT would have done in
  2021-25; the eval odds "1 in 4 in 2021-25 conditions" are not a valid forecast for LIT either way.
- ATLAS: identical with or without 1m (its live members run on 5m), so its 2026-vs-2021-25 gap is a like-for-like market difference.
- Year table (avg R per trade): LIT 2021 -0.35, 2022 +0.31, 2023 -0.22, 2024 +0.06, 2025 +0.01, 2026 +0.64; ATLAS 2021 +0.27,
  2022 +0.04, 2023 +0.02, 2024 +0.04, 2025 +0.08, 2026 +0.80. The 0DTE era (2023+) is not better than 2022: not the reason.

The 3 strongest why-2026 facts:
1. LIT's 2026 edge is mostly its 1m execution (5m-only 2026: +$5.3k instead of +$32.3k in Jan-Jun). The 2021-25 comparison for LIT is apples vs oranges.
2. NQ moves ~65% more POINTS per day in 2026 (range 438 vs 265, ATR 520 vs 296) but the SAME in % (1.59% vs 1.63%): the market
   is not more volatile, it is at a higher price. Both bots' rules have fixed point sizes (LIT stop 8-80 pts, BE +1.25 pts,
   ATLAS stops 22-34 pts in 2021-25 vs 45 in 2026) and were tuned at NQ 25-30k. Monthly R tracks range in points (rho +0.35..0.39).
   The costs-in-R part of this is tiny (0.02R): the point-scale rules, not the commission, are the likely link. Price level rises
   with time, so this cannot be told apart from "something else changed in 2026" with this data.
3. More of the day's move happens overnight in 2026 (overnight share 0.68 vs 0.58, rising every year since 2021). ATLAS's monthly R
   tracks it (rho +0.45, Holm p < 0.001, same sign inside 2021-25); LIT trades mostly London (02:00-08:00) and leans the same way.
Not the reason: VIX level (18.8 vs 19.0), sweep reversal rate (0.44 every year), trend efficiency, the 0DTE era, commission share.

## 3. Edge alarm on the bots' own trades (tools/quant/edge_alarm.py; in research/lab/edge_health.json "own_alarm")
v1 (6-bin shape SPRT, pre-registered) FAILED its own calibration (LIT wrong 22% of the time) and read LIT's -6.7R run as "toward
edge" (the 15-minute-cut bin only exists on 1m days). Replaced, before running, by v2: Gaussian SPRT on net R per trade
(2026 mean vs 2021-25 mean), boundary A from simulation. Calibration (2,000 paths, cross-fit, 5-trade blocks, 100 trades):
| Bot | A | If 2026 edge: says edge / says 2021-25 (wrong) / undecided, median trades | If 2021-25: says 2021-25 / says edge (wrong), median trades | CUSUM h, false alarms per 100, detects 2021-25 within 100, median delay |
|---|---|---|---|---|
| LIT | 4.25 | 78% / 9.8% / 12%, 32 trades | 83% / 4.1%, 37 trades | 6.0, 10%, 82%, 50 trades |
| ATLAS | 2.75 | 84% / 9.9% / 6%, 27 trades | 92% / 6.4%, 29 trades | 4.5, 8.6%, 93%, 44 trades |

Status today (a WARNING only; it switches nothing):
| Bot | On | Trades | Sum R | Verdict | Trades still needed |
|---|---|---|---|---|---|
| LIT | replay Oct 17-Dec 17 | 12 | -6.69 | too early to tell (leaning 2021-25: 64% of the way) | ~18 more like this -> "2021-25" (~7 weeks at 2026 pace, ~13 at the fresh pace); ~79 to re-confirm the edge |
| ATLAS | replay Oct 17-Dec 17 | 32 | +20.92 | too early to tell (leaning 2026: 44% of the way) | ~22 more 2026-like trades (~6 weeks) -> "still the 2026 edge" |
| LIT | live (public file) | 4 | -3.06 | too early to tell | ~36 to call 2021-25 / ~61 to confirm |
| ATLAS | live (public file) | 8 | +10.44 | too early to tell | ~22 to confirm / ~57 to call 2021-25 |
Detection speed is the honest limit: with 2-4 trades a week a sequential test needs about 30-40 trades (2-3 months) for a 90%-sure
call. Faster than that is guessing.

## 4. What it means for January ($)
- ATLAS: on the replay it is still trading like 2026 (+$2,497/month at $250 a trade, +$687/month per micro). If that holds, the
  FINAL_REPORT 2026 odds apply (25K eval pass ~78-86%, ~$74-81 per pass at $63; ~2/3 of that at $43).
- LIT: the fresh window is a 1-in-70 result under its 2026 distribution (-$711/month at base size, -$357/month per micro,
  1.4 trades a week instead of 3). If LIT trades in January like the fresh window, a Builder 50K eval at $91.80 is a likely
  loss; if it reverts to 2026, ~88-96% pass. The alarm cannot tell yet; it needs ~18 more LIT trades.
- No live change is proposed. One owner yes/no card (money, not code) is in the write-up.
