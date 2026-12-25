# Flow base, lane k-options: dealers and forced flow (PRE-REGISTRATION)

Written Fri 2026-12-25 BEFORE any run. Committed alone; its commit hash is the proof. Nothing below changes after a result; anything added
later goes in a dated addendum and is counted. Research only (paper). Data: data/NQ_5m.csv, NQ_1d.csv, ES_5m.csv (from 2025-04-14),
GEX_1d.csv (SqueezeMetrics; its `price` column = S&P 500 close), VIX_1d.csv. Sample end 2026-12-23. No outcome was looked at first; only
file spans, the GEX distribution and the repo's old results were read.

## Already tested here (NOT repeated)
| idea | where |
|---|---|
| Last 30 minutes follows the day (Gao, Baltussen), alone and split by GEX sign / median; 15:50 imbalance window; half-hour periodicity | s-momentum M1-M5, s-tod T5, proedge 11-24, edge hunt C |
| GEX sign / level as day-type switch (ORB vs fade); GEX as LIT / ATLAS filter or size dial | edge hunt B 11-22, study1221 step 4, regime sizing 11-17 |
| GEX z predicts next-day range (one signal at a time, not next to VIX) | study1221 (IC -0.24) |
| OpEx week / Friday / Monday after (09:30 -> 15:55), triple witching, turn of month, month-end pension fade, dash for cash, pre-holiday | edge hunt C, beyond1221 S1-S8, month_end_flow, s-calendar2 |
| Channel trend rules (Donchian, Turtle, Clenow) | quant round 12-07, s-trend |

## Six new questions
Common: ET, 5m bars by START time; "price at hh:mm" = open of the bar starting then; % returns use the TRUE contract price (back-adjusted minus
the later roll gaps, data/NQ_rolls.json). Any input dated D (GEX, VIX, S&P close, NQ daily close) is used only after D's close. Days missing a
needed bar are skipped. ATR14 = 14-day mean true range of NQ_1d known at the prior close. HAC = Newey-West, 5 lags. All p two-sided.

| id | question | exact test (primary) | expected if true |
|---|---|---|---|
| Q1 | Does dealer gamma tell us anything about today's RANGE that VIX and recent ranges do not? | y = log(RTH high-low in % of the 09:30 price). Base = OLS on y(D-1), mean y of last 5 and 22 days, log VIX(D-1). Plus = base + g, g = z-score of GEX(D-1) on its trailing 252 GEX days. Expanding refit every day, first forecast after 250 rows. Primary: Clark-West one-step test of out-of-sample squared error (HAC), and the % MSE cut | plus beats base |
| Q2 | Does gamma change HOW price moves inside the day (follow-through vs give-back), and at which half hour? | x(h) = return of RTH half hour h (13 a day) / (VIX(D-1)/100/sqrt(252)). Pooled OLS x(h) = a + b x(h-1) + c x(h-1) g + d x(h-1) v (+ g, v), h = 2..13, v = z of VIX(D-1) on trailing 252 days, errors clustered by day. Primary: c. Then the same regression per half hour (12 tests, BH inside the question) = the clock map | c < 0 (more gamma, more give-back) |
| Q3 | Does the close's forced flow (leveraged ETFs, hedging) come back the next session? (Baltussen et al. 2021 sec. on reversal) | slope of [18:00 -> next 15:55 return] on [15:30 -> 16:00 return], all days, HAC. RULE R3: if abs(prior 16:00 -> 15:30) >= 1.0% and 15:30 -> 16:00 has the same sign: at 18:00 trade AGAINST that sign, out 15:55. Neighbours 0.5% / 1.5% | slope < 0 |
| Q4 | Do 60/40 funds' rebalancing trades predict NQ the next session? (Harvey, Mazzoleni, Melone 2025, "Threshold" signal) | signal = their eq. B.1 / (2): mean over delta 0.0..2.5% (step 0.1) of the drifted stock weight minus 60%, from S&P closes since 2011-05, bond return set to 0 (no Treasury series here: a stated simplification). Slope of [18:00 -> next 15:55] on the signal / its expanding sd, HAC. RULE R4: signal >= +1 expanding sd -> short at 18:00, <= -1 -> long, out 15:55. Neighbours 0.5 / 1.5 sd | slope < 0 (paper: -16 bp per sd) |
| Q5 | Does NQ drift up into the monthly a.m. option settlement and give it back by noon? (Baltussen, Terstegge, Whelan 2024; NDX +14 bp, then the same back) | tent = [Thu 18:00 -> Fri 09:30] - [09:30 -> 12:00] on 3rd Fridays vs all other Fridays, 10,000 label shuffles. RULE R5: long 18:00 -> 09:30, then short 09:30 -> 12:00 on expiry day. Neighbours: short covered 11:00 / 13:00. If the 3rd Friday is an exchange holiday, expiry = the trading day before (2022-04-14, 2025-04-17, 2026-06-18) | 3rd Friday tent > others |
| Q6 | When trend funds' moving averages flip, does NQ keep going the next session? | score = mean sign of (NQ close - its 20 / 50 / 100 / 200-day mean), back-adjusted daily closes. Slope of [18:00 -> next 15:55] on the change of the score at close D, HAC. RULE R6: any net flip -> trade its direction at 18:00, out 15:55. Neighbours: averages 10/30/60/120 and 25/60/120/240 | slope > 0 |

## Money rules (R3-R6)
1 MNQ per trade (a 1.0 x ATR14 stop is wider than $250, so size is always the minimum: said plainly), stop 1.0 x ATR14 from the entry bar open,
no target, $1.90 round trip + 1 tick each fill, `tools/quant/harness.py`. ES runs the four main rules unchanged with 1 MES (all ES data).
Verdict = CG-1 (WAVE2_BRIEF gate update): (1) net > 0 in 2021-25, 2026 H1, Jul1-Oct16 and all of 2026; (2) placebo side AND time p <= 0.05
(200 each); (3) DSR n=1 >= 0.95; (4) ES net > 0; (5) both neighbours net > 0 in 2021-25; (6) best month <= 40% of net. A pass = paper + red team, never live.

## Power, said before the run
Q5 has about 62 expiry days: with a daily tent spread near 1.3% the smallest gap it can see (80% power) is about 45 bp, three times the paper's
size for one leg and 1.6x both legs. A "no" on Q5 therefore means "not tradable by us in five years", not "false". Q3, Q4: ~1,280 sessions of ~1.4%
see about 11 bp per sd: Q4's published 16 bp is visible, but the NQ signal lacks bonds. Actual minimum detectable effects are reported next to each result.

## Count
6 primary tests + 12 half-hour tests (Q2) + 12 NQ rule variants (4 x 3) + 4 ES runs = 34 looks, all reported. Holm over the 6 primaries in RESULT.md; raw p to the captain.

## Not tested (and why)
Charm and vanna by the hour, 0DTE gamma by strike, call / put walls, buyback windows: no free history of the needed inputs in the repo
(or, for buybacks, about 20 windows in five years). Literature only.

Re-run: `python -X utf8 research/flowbase/k-options/run.py` (`--smoke`: no placebos, 300 shuffles).

## Addendum A (2026-12-25, written AFTER the main run, before its own run; +2 looks = 36)
Q4 came closest (slope p 0.07; R4 net > 0 in every period, fails on ES). Two controls, post-hoc and labelled so: (A1) does the slope survive adding
yesterday's S&P return and the last 5 days' S&P return (is it only short-term reversal)? (A2) R4 net split into its long and short trades. Neither can rescue the verdict.
