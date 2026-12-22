# Foundry wave 2, lane s-momentum: intraday momentum + dealer gamma (PRE-REGISTRATION)

Written 2026-12-22 BEFORE any run. Committed alone; its commit hash is the proof. No rule or number below changes after a result.
Research only (paper). Futures data only: data/NQ_5m.csv, data/ES_5m.csv (ES from 2025-04-14), data/GEX_1d.csv, data/NQ_1d.csv.

## Already rejected on the same data (NOT re-run, listed per WAVE_BRIEF rule 3)
| idea | where it was rejected (docs/TESTED_AND_REJECTED.md) |
|---|---|
| Gao et al. 2018 plain rule: sign(prior close -> 10:00) traded 15:30-16:00 | 2026-11-17 "Famous published strategies" (wrong sign 2021-25, t -2.2); 2026-11-23 "Popular classic" (last-30-min momentum); 2026-12-15 regime-gated TREND (IMOM x 8 gates incl. low GEX); 2026-12-20 event-day S2 |
| Baltussen et al. 2021 end-of-day hedging flow (day's move > k ATR, go with it 15:30-15:55), and its GEX < 0 / GEX < 250-day-median subsets | 2026-11-24 "Pro / institutional edges" (2021-25 PF 0.67, -$21.9k; GEX<0 = 37 trades in 5 years) |
| GEX sign / level as a day-type switch for ORB vs fade | 2026-11-22 "Edge hunt lane B" |
| Zarattini-Aziz-Barbon 2024 noise-area intraday momentum | 2026-10-26 diversifier search, 2026-12-17 C06 (that is BLITZ's lineage, not this lane) |

The new data (1-minute 2021-25, order flow) does not change these 5-minute / daily tests, so none is marked "re-test".
GEX is positive on ~97% of days, so "GEX sign" as a regime = almost never negative; this lane uses GEX relative to its own
trailing median (the first-principles version: dealers are LESS long gamma than usual).

## New rules tested here (each from a named source; ONE parameter set; two neighbours for sensitivity only)

Common to all (fixed now):
- Times are ET on the 5m bars (bar START times). RTH = 09:30-16:00. "Close at 16:00" = the open of the 16:00 bar (= the 15:55 bar's close).
- Prior RTH close = close of the prior trading day's 15:55 bar. Early-close days (no 15:30/16:00 bar) are skipped.
- Entry = market at the open of the bar starting at the entry time (harness H.simulate). Exit = time exit (exit_time), the source's exit.
- Protective stop (the sources give none; WAVE_BRIEF rule 5): 1 tick beyond the extreme of the 30 minutes before entry
  (long: below their low; short: above their high), but never closer than 0.10 x ATR14 (daily true range of NQ_1d / ES_1d, known
  at the prior close) from the entry bar's open. No price target: the one exit is the source's time exit.
- Size: $250 risk a trade, size follows the stop: qty = max(1, min(20, floor(250 / (stop_pts x $2 MNQ or $5 MES)))) micros.
  Costs: $1.90 per micro round trip + 1 tick slippage every fill (harness). Results are shown at this size ($) and per 1 micro.
- Holding: intraday only, flat at 16:00 (MFFU auto-close 16:10): no overnight. Note: the live bot's own rule is flat by 15:55.
- GEX: data/GEX_1d.csv column gex for the last date strictly BEFORE the trading day (published after the close).

| id | name | source | rule (main) | neighbours (sensitivity only) |
|---|---|---|---|---|
| M1 | Gao timing: first AND second-to-last half hour agree | Gao, Han, Li, Zhou (2018, JFE) "Market intraday momentum", section 5 timing strategy eta(r1, r12) | r1 = prior RTH close -> 10:00; r12 = 15:00 -> 15:30. If sign(r1) = sign(r12) != 0: trade that sign at 15:30, exit 16:00. Else no trade. | windows 25 min (r1 to 09:55, r12 15:05-15:30) / 35 min (r1 to 10:05, r12 14:55-15:30) |
| M2 | Gao on high-volatility days | Gao et al. 2018, section 4 (predictability stronger when first half-hour volatility is high) | sign(r1) traded 15:30-16:00 only when the 09:30-10:00 high-low range >= the 67th percentile of the prior 60 days' 09:30-10:00 ranges | percentile 50 / 75 |
| M3 | Gao on high-volume days | Gao et al. 2018, section 4 (predictability stronger on high-volume days) | sign(r1) traded 15:30-16:00 only when the 09:30-10:00 volume >= the 67th percentile of the prior 60 days' 09:30-10:00 volume | percentile 50 / 75 |
| M4 | Dealer-gamma regime switch, last 30 minutes | Baltussen, Da, Lammers, Martens (2021, JFE) "Hedging demand and market intraday momentum" (short gamma -> momentum); first principles: long-gamma dealers sell rallies / buy dips (reversal) | r = prior RTH close -> 15:30. Prior GEX < its trailing 252-day median: trade WITH sign(r); GEX >= median: trade AGAINST sign(r). Entry 15:30, exit 16:00. | median lookback 126 / 504 days |
| M5 | Intraday periodicity (same half hour repeats) | Heston, Korajczyk, Sadka (2010, JF) "Intraday patterns in the cross-section of stock returns" (a half-hour's return repeats at the same half hour on following days, for at least 40 days) | For each RTH half hour h (09:30 ... 15:30, 13 slots): mean of h's return over the prior 40 trading days; trade its sign at the start of h, exit at the end of h. The 30 minutes before h set the stop (for 09:30: 09:00-09:30). | lookback 20 / 60 days |

r = close-to-close point change on the back-adjusted series inside one roll segment (a window crossing a roll seam = no trade).
Percentiles / medians use only days strictly before the trading day.

## Count
5 rules x 3 parameter sets = **15 variants** (NQ). ES runs the same 5 main rules unchanged (a second market, not a new variant).

## Gauntlet (WAVE_BRIEF + WAVE2_BRIEF, unchanged)
STRONG = net > 0 and PF >= 1.15 in every H.PERIODS period (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17);
placebo p < 0.05 side AND time (H.placebo, 200 each); deflated Sharpe >= 0.95 with n_variants = 15; ES net > 0 over its 2021-25 slot
(2025-04-14..12-31); both neighbours net > 0 in 2021-25; no month > 40% of profit; prop numbers shown.
WATCH = net > 0 every period, PF >= 1.10 over 2021-25 and over 2026 combined, raw placebo p < 0.10 (side or time), both neighbours
net > 0 in 2021-25. Else FAIL. Trades/week shown, never a fail (wave 2).
Prop: max DD $, 50K (target $3,000, max loss $2,000, soft day $1,000), Builder 25K (target $1,500, max loss $1,000, soft $600),
Rapid EOD 25K ($1,500 / $1,000 / $500; its 30% consistency rule not modelled) pass odds + median days at $250 risk
(tools/quant/events_study.eval_sim), correlation with live LIT / ATLAS days (H.corr_with_current).

Re-run (everything): `python -X utf8 research/foundry/s-momentum/run.py` (ES widens to 2021 by itself when data/ES_5m.csv is extended).
