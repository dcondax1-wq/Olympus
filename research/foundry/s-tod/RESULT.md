# Foundry wave 4, lane s-tod (time-of-day drift) - RESULT

**0 STRONG, 0 WATCH, 7 FAIL (21 variants).** Nothing for the owner to decide. Paper research only; nothing live touched.
Rules fixed first: PREREG.md, commit ea545a6f (pushed before any run). Re-run: `python -X utf8 research/foundry/s-tod/run.py` (~5 min).

## Plain words
- None of the afternoon / close time-of-day rules makes money in every period. The m-study facts are true (the first hour
  holds one extreme, lunch rarely holds one) but trading them after costs does not pay steadily.
- **Closest: T7 "a new high/low made at lunch keeps going to 15:55".** +$9,759 over 2021-25 (PF 1.25, ~$193/month, 2 trades/week),
  beats random sides AND random days (p 0.035 / 0.040), both neighbours profitable, fresh Oct 17-Dec 22 +$2,150. But it LOST
  2026 H1 (-$1,455, PF 0.79), lost on ES (-$2,096), and DSR is 0.39. MFFU sim: 50K eval pass 6% (2021-25 starts) / 14% (2026), funded first payout ~0%. Not a card.
- **T6 (T1 on Thursdays)** is net > 0 in all 4 periods but tiny: +$398 / +$476 / +$5 / +$693, PF 1.04 over 2021-25 (WATCH needs 1.10). MFFU sim: ~0-1% pass.
- **T3 (lunch-range break toward the late side)** beats random (p 0.030 / 0.015), PF 1.30 in 2021-25 (+$6,431), but loses both 2026
  halves (H1 -$988, Jul-Oct -$585).
- The intraday-momentum versions (T2 day direction at 14:00, T4 first 30 min -> afternoon) only worked in 2026 H1, same as every
  Gao test before: -$4.4k / -$14.9k over 2021-25.
- The 15:50 close-imbalance window (T5) loses 3 of 4 periods.

## Numbers ($250 risk a trade, size follows the stop, max 20 micros, costs in: $1.90 + 1 tick every fill)
P1 2021-10..2025-12 / P2 2026 H1 / P3 Jul1-Oct16 / P4 FRESH Oct17-Dec22. ES = 2025-04..12 (all the ES data has).

| id | rule | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 | tr/wk | $/mo P1 | max DD P1 | p side / time | DSR (n 21) | ES 2025 | neighbours P1 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 14:00 toward the late extreme, first-hour extreme = stop | 1.07 / 0.98 / 0.78 / 1.43 | +3,266 / -147 / -844 / +1,151 | 3.8 | +65 | 8,046 | 0.015 / 0.10 | 0.09 | -3,318 | +8,731 / +3,670 | FAIL |
| T2 | day direction from the open, 14:00 -> 15:55 | 0.96 / 1.35 / 0.81 / 0.80 | -4,419 / +4,157 / -1,158 / -846 | 4.7 | -88 | 14,332 | 0.14 / 0.26 | 0.02 | -4,472 | +18,486 / -393 | FAIL |
| T3 | lunch-range break after 13:30 toward the late side | 1.30 / 0.75 / 0.61 / 1.59 | +6,431 / -988 / -585 / +582 | 1.8 | +127 | 1,734 | 0.030 / 0.015 | 0.28 | -2,114 | +8,809 / +3,744 | FAIL |
| T4 | first-30-min direction (RTH), 14:00 -> 15:55 | 0.88 / 1.59 / 0.87 / 0.58 | -14,898 / +6,730 / -804 / -2,134 | 4.7 | -295 | 17,077 | 0.54 / 0.46 | 0.00 | -6,743 | +2,567 / -4,867 | FAIL |
| T5 | 15:50 imbalance window, day move >= 1% | 0.89 / 0.75 / 0.23 / 2.14 | -1,929 / -524 / -1,054 / +976 | 1.1 | -38 | 6,866 | 0.61 / 0.70 | 0.00 | +950 | +1,730 / +1,077 | FAIL |
| T6 | T1 on Thursdays only | 1.04 / 1.40 / 1.01 / 6.78 | +398 / +476 / +5 / +693 | 0.8 | +8 | 2,168 | 0.14 / 0.14 | 0.10 | -347 | +6,515 / +1,937 | FAIL |
| T7 | new RTH extreme at lunch continues | 1.25 / 0.79 / 1.41 / 2.32 | +9,759 / -1,455 / +708 / +2,150 | 2.1 | +193 | 3,096 | 0.035 / 0.040 | 0.39 | -2,096 | +5,460 / +12,687 | FAIL |

Corr with live LIT / ATLAS days: all between -0.04 and +0.05 (no overlap, but no money either).
MFFU corrected sim (night-1223-s-funded's mffu_sim, copied to sprop/; run on T6 + T7, the only rules net > 0 in 3+ periods), account bought every day:
T7 2021-25 starts: 50K eval pass 6.2% (median 34 days), 25K 25.8% (39 days), Rapid 4.6%; first payout 0% / 4.8% / 0.2% of accounts bought.
T7 2026 starts: 50K 14.0%, 25K 23.8%, Rapid 14.0%; first payout 0%. T6: 0-1% pass everywhere.
Prop note: all intraday, flat 15:55 (T5 16:00, before MFFU's 16:10 auto-close): fits every MFFU account.
Full table: results.md; every number: results.json (wave schema), mffu.json; trades: trades_T*_NQ/ES.csv.

## CG-1 verdict (lead gate update 2026-12-23, s-gatecheck 1d262ca3): **0 of 7 pass** (main verdict; STRONG/WATCH above = reference)
`python -X utf8 research/foundry/s-tod/cg1.py` -> cg1.json (re-scores results.json, no re-run).

| id | CG-1 | checks failed | 2026 net | DSR n=1 | ES all net |
|---|---|---|---|---|---|
| T7 | FAIL | (1) 2026 H1 -$1,455; (4) ES -$2,170 | +$1,404 | 0.97 | -$2,170 |
| T3 | FAIL | (1) 2026 -$991; (3) DSR; (4) ES | -$991 | 0.93 | -$2,781 |
| T6 | FAIL | (2) placebo 0.14/0.14; (3) DSR; (4) ES; (6) month 65% | +$1,173 | 0.74 | -$367 |
| T1 | FAIL | (1),(2),(3),(4),(6) | +$160 | 0.73 | -$2,526 |
| T2 | FAIL | (1)-(6) | +$2,153 | 0.41 | -$7,666 |
| T4 | FAIL | (1)-(6) | +$3,793 | 0.15 | -$9,432 |
| T5 | FAIL | (1),(2),(3),(4),(6) | -$602 | 0.21 | -$1 |

T7 is the nearest CG-1 miss: placebo, DSR (n=1 0.97), neighbours and month share all pass; it fails only on losing 2026 H1 and on ES.
