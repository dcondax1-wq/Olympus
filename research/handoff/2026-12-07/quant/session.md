# Session / time-of-day lane: REPORT (2026-12-07, paper research)  -- 0 survivors of 5 variants
Pre-declared in DESIGN.md before any run (n_variants = 5, all reported). NQ 5m 2021-10-18..2026-12-03, 1 MNQ, harness costs
(1 tick every fill + $1.90 RT), one position at a time. Code: session.py (reproduces everything, ~3 min), log run.log, numbers results.json.

## Why only 5 variants
Nearly the whole lane was already tested and rejected in watch/docs/TESTED_AND_REJECTED.md: IB breakout / IB fade / failed-IB /
narrow-IB extension, London 02:00->09:30 fade, Asia sweep, London breakout, Judas, Silver Bullet 03/10/14, killzones, idea-mill
Asia/London breaks, Globex drift follow/fade at 10:00, EOD rebalancing 15:30-15:55, last-30-min momentum / reversal, day of week,
Monday gap, Turnaround Tuesday, OpEx, CPI/NFP/FOMC playbooks and pre-FOMC drift. Not re-run. data/econ_calendar.json only holds
10 events (2026-12-03..12-15), so FOMC/CPI day handling cannot be tested from it anyway.
Two materially new ideas were run: (P) Heston-Korajczyk-Sadka 2010 intraday periodicity (same half-hour slot continues on later
days) and (F) Friday-afternoon fade of the week's move (weekend de-grossing). Rules in DESIGN.md.

## Every variant (per 1 MNQ; periods 2021-10..2024-12 / 2025 / 2026H1 / 2026Jul-Dec3)
| Var | Rule (short) | Trades/wk ALL | PF by period | Net $ by period | ALL net $ | $/mo | Max DD $ | Worst year | Placebo p dir / time | DSR |
|---|---|---|---|---|---|---|---|---|---|---|
| P1 | best |t|>=2 slot, 20-day same-slot mean | 2.24 | 0.88 / 0.47 / 1.10 / 0.94 | -1,663 / -3,604 / +255 / -200 | -5,213 | -85 | 6,713 | 2025 -3,604 | 0.92 / 1.00 | 0.00 |
| P2 | best slot, last 8 same weekdays | 3.02 | 1.11 / 0.84 / 1.04 / 0.93 | +1,694 / -1,016 / +156 / -176 | +657 | +11 | 2,271 | 2025 -1,016 | 0.05 / 0.51 | 0.17 |
| P3 | every slot |t|>=2, 20-day | 2.96 | 0.98 / 0.47 / 1.65 / 1.22 | -346 / -3,826 / +1,918 / +1,063 | -1,190 | -19 | 5,178 | 2025 -3,826 | 0.45 / 1.00 | 0.06 |
| F1 | Fri 14:00 fade week move >= 1.0 ATR10 | 0.43 | 0.73 / 0.93 / 0.28 / 0.20 | -1,026 / -133 / -635 / -1,352 | -3,145 | -51 | 3,329 | 2026 -1,986 | 0.95 / 0.88 | 0.00 |
| F2 | same, >= 1.5 ATR10 | 0.27 | 0.98 / 1.19 / 0.00 / 0.01 | -50 / +254 / -867 / -1,549 | -2,211 | -36 | 3,154 | 2026 -2,415 | 0.90 / 0.89 | 0.01 |
Survivor bar: net > 0 and PF >= 1.15 in all 4 periods, both placebo p < 0.05, DSR >= 0.95. None passes even the period test.
Daily corr with LIT / ATLAS: all within -0.03..+0.04 (uncorrelated, but no money to add).

## Reading
- P (periodicity): the same-slot continuation that HKS found in 1990s-2000s stocks is not there in NQ futures 2021-26 after
  costs. P3 looks good in 2026 (PF 1.65 / 1.22) but lost -$3,826 in 2025 and is flat 2021-24: a 2026-only pattern, the
  same "wins 2026, loses earlier" shape as most rejected ideas. P2 is the only net-positive one (+$11/mo) and it is noise
  (time placebo p 0.51, DSR 0.17).
- F (Friday fade): the week's move tends to CONTINUE into Friday's close in 2026 (PF 0.20-0.28); fading it loses in 3-4 of 4
  periods. Too rare anyway (0.3-0.4 trades/week).
- No survivors, so no per-trade csv was written.

## Honest limits
- 5 variants only; the lane's classic ideas were already rejected and were deliberately not re-tested (would add luck, not proof).
- P stop = 2 x the slot's mean |return| (a catastrophe stop, not structural); exit is the slot end. The harness keeps a position
  "busy" until the end of its exit bar, so in P3 a slot directly after a traded slot is skipped (830 signals -> 792 trades).
  This cannot turn a 2025 PF of 0.47 into a pass.
- The time placebo keeps each trade's side, so in an up-trending market it has a positive null mean (P1/P3 +$8.9k/+$10.8k).
  That makes the test strict for long-biased rules; it does not change the verdict here because the period test already fails.
- Current-bot correlation uses current_daily.csv, which ends 2026-10-16.
- Paper research only; nothing touches live config.
