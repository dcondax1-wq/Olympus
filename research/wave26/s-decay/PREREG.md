# s-decay: how would we know ATLAS has stopped working, before it costs an account? PREREG (12-26, before any run)

Paper research only. A monitor, never a switch. Nothing live changes.

## Looked up first (what exists, what died)
- `research/kit/decay.py` (12-07, SPRT + CUSUM on R), `tools/quant/edge_alarm.py` (12-20, SPRT + CUSUM, 2026 vs 2021-25), `tools/health_bands.py` (rolling 20),
  `tools/strategy_health.py` (six checks), `tools/edge_health.py` (market light). None compared the alarms with each other at ONE false-alarm rate, none counted
  time in days, and none put an alarm through the accounts in $.
- Rejected as trading rules: equity-curve gate (skip while own last 20 < 0, 12-08), member pauses and drift switch (0/51, 11-17/18), regime guards (0/22).
  New reason to look again: (a) those were in-and-out filters, this is a change-point question; (b) an alarm can act on BUYING evals, not only on trading; (c) the
  account simulator with the bot's real size functions exists only since 12-24. If the old answer holds, that is the result.
- Seen before writing: ATLAS mean net R by year (2021-25 about 0.02 to 0.27, 2026 about 0.80) and `alarm_ref.json`. Not seen: any detector below on this trade table, any $ result.

## Data
ATLAS trades of `research/foundry/s-size/inputs/trades.csv.gz` (2021-10-18 .. 2026-12-22), one at a time, max 2 a day (`x-team table(clean=True)`), costs $1.90 + $2 slippage a micro.
R = (net $ per micro) / (stop $ + fee). Pools: H1 = 2026 Jan-Jun, H2 = 2026 Jul-Dec 22, OLD = 2021-10..2025-12. Resampling: blocks of 5 sessions, so days without a trade count.

## Worlds
- GOOD = 2026 (H1 to set thresholds, H2 to check them). HALF = each block from 2026 or OLD, 50/50. DEAD = OLD (about $0). BAD = OLD blocks tilted (weight e^(theta x block R)) to a mean of -0.2R a trade.
- Change-point: 40 sessions GOOD, then DEAD or BAD. Delay is counted from the change; alarms before it are false.

## Detectors (8, parameters fixed here; only the threshold is calibrated)
1 CUSUM_R: Gaussian log-likelihood ratio on R capped to [-1.5, 8], H1 mean to OLD mean. 2 CUSUM_WIN: Bernoulli, win = R > 0.3. 3 CUSUM_TOUCH: Bernoulli, trade reached +1R (`touch1`).
4 ROLL20: mean R of the last 20 under a line. 5 ROLL40. 6 DD: drop from the best running total in R. 7 BAYES: two-state filter, 1% chance a trade that the edge dies, alarm at P(dead) over a line.
8 STREAK: losing trades in a row (R <= 0).
Threshold: the most sensitive one with a false alarm in at most 10 of 100 GOOD (H1) half-years (126 sessions). Also shown at 20 of 100.
The OLD mean / win rate used by 1, 2, 3, 7 come from OLD; to stop that from flattering them, they are fitted on 2021-23 and detection is ALSO shown on 2024-25 alone.
**Pick:** the highest share caught within 63 sessions, averaged over the DEAD and BAD change-point worlds, at the 10% setting; within 2 points = the simpler one (ROLL, STREAK, DD before CUSUM before BAYES).
**Holds** only if false alarms on H2 (never used) are at most 20 of 100.

## What an alarm is worth in $ (accounts)
`x-team` accounts with the bot's own size functions, the five accounts from 12-23, ATLAS alone, 126 and 252 sessions. A lost account is replaced by a new eval of the same plan (owner 12-21:
no new evals except to replace a lost one) at his real prices. Policies after the picked alarm:
P0 ignore it. P1 stop replacing accounts, keep trading the ones left. P2 pause ATLAS everywhere and buy nothing. P3 = P2 until the paper trades pass the mirror test (same detector turned round, at most
10 of 100 false restarts in DEAD half-years), then go on. P4 = keep trading at 1 contract, buy nothing. Reported per world: payouts to him minus fees, fees, accounts lost, $ against P0.
A policy is worth a yes / no card only if its $ is higher than P0 in DEAD and BAD, and it costs less than half of that saving in GOOD (H1 and H2) and HALF.

## Real order replay
Every detector once through the true sequence 2021-10 .. 2026-12: when it would have rung, and P3's real-order $ at a fixed $100 a trade against always on. Per member (S/R, MACD, EMA) the picked
detector's false alarms and days to detect, to say if one member alone can be judged.
Live against test: matched pairs of live fills and the same signal's backtest R (`trades.json`), mean gap only, and how many pairs find a 0.1R / 0.25R leak.

## Count
8 detectors x 2 settings + 4 policies x 2 horizons + 3 members = 27. No parameter is changed after the first run; anything added later is marked post-hoc.
