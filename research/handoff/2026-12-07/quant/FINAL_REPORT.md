# Quant research round: final report (paper research only, 2026-12-07)

**Bottom line:** we tested 66 new ideas in 8 areas. None of them passed. Nothing changes live and nothing new goes to paper shadow.
LIT + ATLAS as they run today stays the plan. The one real warning is in section 3: both bots made almost all their money in 2026.

## 1. What was tested (all numbers per 1 MNQ micro, costs in)
To pass, an idea had to be net-positive with PF >= 1.15 in every period (2021-24, 2025, 2026 Jan-Jun, 2026 Jul-Dec 4).
It also had to beat random entries (placebo p < 0.05) and still look good after counting every idea we tried (DSR >= 0.95).

| Area | Ideas run | Passed | Closest miss and why it failed |
|---|---|---|---|
| Trend (Turtle, Donchian, end-of-day momentum) | 8 | 0 | Donchian 1h: +$7,098 ($115/mo), but PF only 1.01-1.11 |
| Mean reversion (RSI2, IBS, Bollinger, VWAP, gaps) | 14 | 0 | IBS long: +$11,695 ($190/mo), but 2021-24 PF 1.02, placebo p 0.09 |
| ES vs NQ (lead-lag, pairs, SMT, relative strength) | 12 | 0 | RS filter on ATLAS: halves net ($18.7k -> $8.6k), 1.25 trades/wk |
| Session timing (half-hour pattern, Friday fade) | 5 | 0 | Same-weekday pattern: +$657 in total, close to nothing |
| Volatility (VIX stretch, range days, vol-sized bots) | 8 | 0 | Vol-sizing LIT/ATLAS: less money AND bigger drawdown in every period |
| Calendar (month turn, holidays, OpEx, COT) | 8 | 0 | COT contrarian weekly: +$15,539 ($252/mo), lost in 2024, placebo p 0.07 |
| Structure (round numbers, PDH/PDL acceptance, FVG) | 6 | 0 | PDH/PDL acceptance: +$5,695, DSR 0.85, lost 2026H1, 0.7 trades/wk |
| Machine learning (direction models, skip-trade filters) | 5 | 0 | Skip filters cut LIT -$4,253 and ATLAS -$3,473 |
| **Total** | **66** | **0** | |

## 2. Survivors vs LIT/ATLAS, and filters (tasks 1-2)
No idea passed, so there was no correlation, overlap or prop-fit check to run on a new strategy.
Five filters were tried on the live bots: the RS filter (LIT and ATLAS), vol-sizing (3 versions) and meta-label skipping (2 versions).
None of them made more $/month AND a smaller drawdown in every period. All were rejected.
For reference, the two live bots barely move together (correlation of daily P&L by period, base size = $800 risk, max 40/20 micros):

| Period | LIT base size net / DD / PF | ATLAS base size net / DD / PF | LIT-ATLAS correlation | Days both traded |
|---|---|---|---|---|
| 2021-10..2024 | -$3,859 / $21,105 / 0.96 | +$16,652 / $28,126 / 1.07 | 0.14 | 285 of 823 |
| 2025 | +$2,487 / $7,443 / 1.14 | -$1,900 / $13,868 / 0.97 | 0.38 | 79 of 258 |
| 2026 Jan-Jun | +$35,100 / $2,416 / 4.79 | +$37,339 / $2,981 / 3.65 | 0.16 | 60 of 128 |
| 2026 Jul-Oct 16 | +$9,601 / $1,548 / 2.75 | +$6,178 / $2,586 / 2.03 | 0.04 | 15 of 78 |

## 3. Portfolios: Monte Carlo (1,000 paths per period, days resampled in 5-day blocks, eval sizing room_f 0.4, soft daily stop)
"Fail" = the account broke its floor or got stuck within $200 of it in 120 trading days (it cannot size a trade, so it dies of inactivity).
Funded = 6 months on a sim-funded account (25K: 40% room; 50K: 60% room, max $1,500 a trade), 80% split, stop after payout 4.
Blown = the funded account broke or got stuck at its floor within 6 months.

| Portfolio | Period | Eval pass | Fail | Median days to pass | Eval $ per pass | Funded $/mo paid | Blown in 6 mo |
|---|---|---|---|---|---|---|---|
| A. LIT on Builder 50K ($91.80) | 2021-24 | 22% | 73% | 24 | $419 | $100 | 96% |
| | 2025 | 25% | 59% | 28 | $361 | $109 | 92% |
| | 2026 H1 | 96% | 3% | 13 | $96 | $823 | 12% |
| | 2026 Jul-Oct | 88% | 10% | 20 | $104 | $545 | 26% |
| B. ATLAS on Builder 25K ($63) | 2021-24 | 24% | 76% | 5 | $265 | $51 | 98% |
| | 2025 | 25% | 75% | 6 | $250 | $69 | 98% |
| | 2026 H1 | 86% | 15% | 9 | $74 | $385 | 20% |
| | 2026 Jul-Oct | 78% | 22% | 16 | $81 | $254 | 40% |
| C. LIT+ATLAS on one Builder 50K | 2021-24 | 30% | 71% | 5 | $311 | $130 | 98% |
| | 2025 | 29% | 71% | 9 | $320 | $153 | 97% |
| | 2026 H1 | 93% | 7% | 6 | $98 | $814 | 18% |
| | 2026 Jul-Oct | 90% | 10% | 13 | $102 | $548 | 26% |
At $43 a 25K eval, ATLAS costs per pass are about 2/3 of the 25K numbers above (e.g. $56 in 2026 H1, $181 in 2021-24).
1. In 2026 conditions an eval passes 8-9 times out of 10 for about $100 per pass. In 2021-25 conditions it passes 1 time in 4 and
   a funded account almost always dies within 6 months. The money depends on 2026-style markets continuing.
2. Running both bots on one 50K (C) passes about as often as LIT alone and faster (6-13 days vs 13-20). It needs one account instead of two,
   but it puts both bots' losing days on the same floor. Under MFFU's no-hedge rule both bots must never be on opposite sides at once.

## 4. Verdicts
| Item | Verdict |
|---|---|
| All 66 new ideas (section 1) | REJECTED |
| COT contrarian weekly (H1) and PDH/PDL acceptance (P1) | REJECTED. Ideas to re-check on paper only after 6 more months of data; nothing is wired up |
| RS / vol-size / meta-label filters on LIT or ATLAS | REJECTED (each cuts $ or raises DD) |
| Portfolio A + B (today's setup) | KEEP AS IS (no change) |
| Portfolio C (both bots on one 50K) | OWNER-DECISION. It is not better money, only fewer accounts; paper-shadow it first if wanted |
| ADD-TO-PAPER-SHADOW | none this round |

## 5. Honest limits
- Bot P&L data ends 2026-10-16, so Oct 17-Dec 4 is missing from section 3. Price data ends 2026-12-04.
- ES 5m data starts 2025-04-14, so the ES/NQ ideas had no 2021-24 test and less than 2 years of data.
- Multiple testing: 66 variants were tried. At p < 0.05 about 3 would pass by luck. None passed even before that correction.
- Monte Carlo shortcuts: sizing ignores the "one winner covers the rest of the target" cap, and the stop is treated as the worst case for the trade.
  Open (unrealised) losses during the day are not checked against the floor. After each payout the trailing high resets.
  Resampled days keep each day's trades but not long losing runs longer than 5 days.
- Bot history is a backtest replay with 1-tick fills (live costs assume 2). Files: quant/combine/mc.py, mc_results.json. Nothing changed live.
- 2026 makes up most of both bots' profit. If markets return to 2021-25 conditions, expect about 25% eval pass odds, not 90%.

