# Foundry wave 4, lane s-tod: time-of-day drift (PRE-REGISTRATION)

Written 2026-12-23 BEFORE any run. Committed alone; its commit hash is the proof. No rule or number below changes after a result.
Research only (paper). Futures data only: data/NQ_5m.csv, data/ES_5m.csv (ES from 2025-04-14), data/NQ_1d.csv / ES_1d.csv (ATR).
Rules: research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md (STRONG / WATCH / FAIL, $ in every row, prop_note).

## Already rejected on the same data (NOT re-run)
| idea | where (docs/TESTED_AND_REJECTED.md) |
|---|---|
| Last hour 15:00-15:55 in the direction of the day from the open (open -> 15:00), also last-hour long / fade, last-30 momentum | 2026-11-22 Edge hunt C (`research/edge_hunt/c/edge_c.py` "lasthour_momentum_15:00-15:55": beats random days p .05 but -$48.7k 2021-25) |
| Gao plain (prior close -> 10:00, trade 15:30-16:00), Gao r1+r12, Gao on high-vol / high-volume days, GEX regime, half-hour periodicity | 2026-11-17 famous published; 2026-12-15 IMOM; 2026-12-22 s-momentum M1-M5 |
| Baltussen end-of-day flow (day move > k ATR, 15:30-15:55) | 2026-11-24 Pro / institutional edges |
| Lunch break in the MORNING's direction (11:30-13:00 box, 13:00-15:00 break; lunch box -> PM break any / with / against AM trend 14:00-15:30) | 2026-11-30 midday_range_break; 2026-11-17 new-strategy hunt |
| Month-end pension fade 13:30 -> close | 2026-11-30 month_end_flow |
| IB extension 12:00-14:00 | being tested in lane s-ibext (night-1223-s-ibext); not repeated here |

The new rules below use a different clock (14:00 entry), a different direction signal (first-hour structure / the RTH-only first
30 minutes) or a different window (15:50 imbalance), so none is a re-run of a rejected cell.

## Common to all rules (fixed now)
- ET clock, 5m bars labelled by START time. RTH open = open of the 09:30 bar. First hour (FH) = bars 09:30..10:25: FH_H / FH_L.
  "Close of the 13:55 bar" = price known at 14:00. Entry = market at the open of the stated bar (harness H.simulate).
- Exit: time exit at the open of the 15:55 bar (the live bot's flat time), unless the rule says otherwise. No price target.
- Size: $250 risk a trade, size follows the stop: qty = max(1, min(20, floor(250 / (stop_pts x $2 MNQ or $5 MES)))). A stop wider
  than $250 at 1 micro is still taken at 1 micro (shown). Costs: $1.90 per micro round trip + 1 tick slippage every fill (harness).
- Days missing any bar a rule needs (early closes, data gaps), or crossing a roll seam between signal and exit, are skipped.
- ATR14 = 14-day mean daily true range from data/NQ_1d.csv (ES_1d), known at the prior close.
- "Late side" (Handbook rules 1-2, research/market/HANDBOOK.md on night-1223-m-study: the first hour holds the RTH high or low
  78% / 86%, the other extreme comes late): at a decision time D, using bars 09:30..D-5: if the day high so far = FH_H (never
  exceeded after 10:30) and the day low so far < FH_L, late side = SHORT (high is in, the low is still being made); mirror = LONG;
  otherwise (both FH extremes intact, or both broken) = no late side.

## The 7 rules (ONE parameter set each; two neighbours for sensitivity only)
| id | name | source | rule (main) | neighbours |
|---|---|---|---|---|
| T1 | Afternoon trade toward the late extreme, first-hour extreme as the stop | Handbook rules 1-2 (m-study, n 1046 / 244) + Dalton "Mind over Markets" (one side of the auction done, trade toward the unfinished side) | D = 14:00. If a late side exists: enter it at 14:00, stop 1 tick beyond the intact FH extreme (short: FH_H + 1 tick; long: FH_L - 1 tick), exit 15:55. | D = 13:30 / 14:30 |
| T2 | Afternoon drift with the day from the open, 14:00 | Gao, Han, Li, Zhou 2018 (intraday momentum) applied to the RTH move; the 15:00 version is already rejected | side = sign(close of the 13:55 bar - RTH open). Enter 14:00, exit 15:55. Stop 1 tick beyond the extreme of the 60 min before entry (13:00-13:55 bars), at least 0.10 x ATR14 from the entry bar open. | D = 13:30 / 14:30 (stop window = the 60 min before D) |
| T3 | Lunch-range break after 13:30, toward the late side | first principles (lunch rarely holds an extreme; Handbook rule 2) + T1's late side | Lunch range = bars 12:00..13:25 (LH / LL). Late side as of 13:30. First bar 13:30..14:55 that CLOSES beyond the lunch range on the late side (long: close > LH; short: close < LL) -> enter at the next bar open; stop 1 tick beyond the OTHER side of the lunch range; exit 15:55. Max 1 trade a day. | lunch end 13:00 (lunch 12:00..12:55, scan 13:00..14:55) / 14:00 (lunch 12:00..13:55, scan 14:00..14:55) |
| T4 | First-30-minute direction carried into the afternoon | Gao et al. 2018 (first half hour predicts the late day), RTH-only first 30 minutes (excludes the overnight, unlike Gao r1) | side = sign(close of the 09:55 bar - RTH open). Enter 14:00, exit 15:55, stop as T2. | first window 15 min (09:30..09:40 bars) / 60 min (09:30..10:25 bars) |
| T5 | 15:50 close-imbalance window | Cheng & Madhavan 2009 (leveraged-ETF rebalancing moves with the day, size proportional to the move, executed into the close) + NYSE / Nasdaq closing-imbalance publication at 15:50 | if abs(close of the 15:45 bar - RTH open) / RTH open >= 1.0%: trade its sign at the open of the 15:50 bar, exit at the open of the 16:00 bar. Stop 1 tick beyond the extreme of the 30 min before entry (15:20-15:45 bars), at least 0.10 x ATR14. | threshold 0.5% / 1.5% |
| T6 | T1 on Thursdays only | Handbook rule 9 (Thursday is the biggest day: 1.01 / 1.11 ADR) | T1 exactly, only on Thursdays. | T1's neighbours, Thursdays only |
| T7 | A new RTH extreme made at lunch continues | Handbook rule 2 (lunch holds the day's high 6% / 7%, low 8% / 5%: a lunch extreme is usually exceeded later) | First bar 12:00..13:25 that closes beyond the RTH high (low) of all earlier RTH bars -> go long (short) at the next bar open; stop 1 tick beyond the extreme of the 60 min before entry, at least 0.10 x ATR14; exit 15:55. Max 1 trade a day. | window end 13:00 (scan 12:00..12:55) / 14:00 (scan 12:00..13:55) |

T5 exits at 16:00 (MFFU auto-close 16:10): legal on every MFFU account; the live bot's own 15:55 flat would need a 16:00 exit.

## Variant count
7 rules x (main + 2 neighbours) = **21 variants**. DSR uses n = 21 (the lead re-checks with the wave total).

## Gauntlet (verdict on the main parameter set only)
Periods: P1 2021-10..2025-12, P2 2026 H1, P3 2026 Jul 1 - Oct 16, P4 FRESH 2026 Oct 17 - Dec 22 (data end).
- STRONG: net > 0 and PF >= 1.15 in all 4; placebo side AND time p < 0.05 (H.placebo, 200 each); DSR >= 0.95 (n 21); ES net > 0 over
  its 2021-25 span (ES data starts 2025-04-14); both neighbours net > 0 in P1; no month > 40% of total profit; prop numbers shown.
- WATCH: net > 0 in all 4; PF >= 1.10 over P1 and over 2026 (P2+P3+P4) combined; raw placebo p < 0.10 (side or time); both neighbours net > 0 in P1.
- else FAIL (dated line in docs/TESTED_AND_REJECTED.md).
- Reported per row: trades/week, PF, net $, $/month, max DD $, win %, ES, placebo p, DSR, month share, 50K / 25K / Rapid 25K eval pass
  % + median days (tools/quant/events_study.eval_sim, $250 a trade), corr with live LIT / ATLAS days (H.corr_with_current),
  prop_note. Every STRONG / WATCH row and the closest near-misses (all 4 periods net > 0, or 3 of 4) also go through
  night-1223-s-funded's corrected MFFU sim (research/foundry/s-funded/sprop/mffu_sim.py, copied read-only into this folder):
  Builder 50K / 25K / Rapid 25K eval pass % and funded first-payout odds.

## Re-run
`python -X utf8 research/foundry/s-tod/run.py` (NQ + ES 5m, placebos included). Nothing here needs the PC's 1-minute data.
