# Does the edge still hold? (lane day-1220-quant-edge, 2026-12-20)

Paper research only. Nothing live changed. Full numbers: `research/quant/edge/RESULT.md`. Plan written before the runs:
`research/quant/edge/PREREG.md`.

## The short answer
| What | Result |
|---|---|
| ATLAS, fresh Oct 17 - Dec 17 (never used by any fit) | Still trading like 2026: 32 trades, PF 2.02, +$5,231 at $250 a trade (+$2,497/month; +$687/month per micro) |
| LIT, fresh Oct 17 - Dec 17 | Worst stretch in its 2026 record: 12 trades, 0 real winners (7 stops, 2 cuts, 3 breakevens), PF 0.02, -$1,490 at base size (-$711/month; -$357/month per micro), 1.4 trades a week instead of 3 |
| Live vs replay (public trades file, to 12-15) | Every live trade was also a replay trade, same minute, same side. LIT fills = backtest (-0.003R). ATLAS: one hand-moved stop on 12-04 cost 1.86R (~$465 at $250); one 0.44R slippage on 12-09 |
| Why 2026 #1 | LIT's 2026 edge is mostly its 1-minute entry. On 5m bars only, LIT's Jan-Jun drops from +$32.3k to +$5.3k. 2021-25 has no 1m data, so "LIT loses in 2021-25" is not a fair test of today's LIT |
| Why 2026 #2 | NQ moves 65% more points a day (438 vs 265) but the same in % (1.6%). The bots' rules are in points, tuned at NQ 25-30k |
| Why 2026 #3 | More of the day's move happens overnight (68% vs 58% of the day's range); ATLAS's monthly results follow it |
| Not the reason | VIX level, the costs share, how often sweeps reverse, trend strength, the 0DTE era |
| New alarm (own results) | Both bots "too early to tell". LIT is leaning toward 2021-25 (about 18 more trades like these would call it); ATLAS is leaning toward 2026 (about 22 more to confirm) |

## 1. Forward check
We re-ran both bots with their exact live settings on today's bars (to Dec 17), in four windows. The fresh window (Oct 17 - Dec 17)
was never used to pick anything, so it is the honest test.

- ATLAS passed it: the same kind of month as July-October (PF 2.0, avg +0.65R a trade).
- LIT failed it: -6.7R in 12 trades. If LIT still traded like its 2026 self, a run that bad happens about 1 time in 70.
  Even its 2021-25 self (about $0) does better 92% of the time. This is a real warning, but 12 trades is still few.
- The live accounts copy the replay exactly when they trade. The difference is the trades they skip (accounts not on, sizing
  gates): LIT skipped 7 replay trades worth -3.2R (lucky), ATLAS skipped 22 worth +10.3R, almost all before its live accounts
  started on Nov 6.
- Found on the way (for the lead, not fixed here): since the Dec 11 contract roll moved all back-adjusted prices by +276.75 pts,
  `tools/refresh_backtests.py`'s LIT parity check fails, so its nightly refresh now writes NO fresh LIT trades.

## 2. Why 2026?
Five market factors (by month, 2021-26) and one real experiment. Correlation is not cause; the experiment is the strongest fact.
1. **LIT needs the 1-minute data.** 2026 is the only year with 1m bars. Forced onto 5m bars, LIT makes +0.13R a trade in Jan-Jun
   2026 instead of +0.77R. ATLAS gives the same trades either way. So for ATLAS the "2021-25 is bad" warning is fair; for LIT
   we simply do not know how the live (1m) bot would have done in 2021-25. The "1 eval pass in 4" number does not apply to LIT
   either way.
2. **Bigger points, same %.** NQ's daily range is 438 points in 2026 vs 265 before; in % it is unchanged. Monthly results go up
   with range in points for both bots (rho about +0.35, p < 0.01). The rules use fixed point sizes (LIT stops 8-80 pts, breakeven
   +1.25 pts) picked at today's prices. The costs part of this is tiny (0.02R a trade), so it is the point-scale rules, not
   commissions. Price rises with time, so this data cannot separate it from "something else changed in 2026".
3. **More overnight movement.** The overnight share of the day's range rose every year (51% in 2021 to 68% in 2026). ATLAS's
   monthly R follows it (rho +0.45, significant after correction); LIT (mostly London trades) leans the same way.

## 3. The new edge alarm
`tools/quant/edge_alarm.py`, written into `research/lab/edge_health.json` under "own_alarm" (`python tools/edge_health.py --own-alarm`).
It watches each bot's own trade results and asks: do they look like the 2026 backtest or like the 2021-25 one?
Answers: "still the 2026 edge", "looks like 2021-25", or "too early to tell" with how many trades are still needed.
It is a warning only. It switches nothing.
- The first design (counting trade shapes) failed its own test and was thrown out (REJECTED_LINES.md). The one used adds up
  each trade's R. Checked by simulation: it is wrong less than 10% of the time either way and needs about 30-37 trades to decide.
- Today: LIT "too early to tell", 64% of the way to "2021-25" (~18 more trades like these). ATLAS "too early to tell", 44% of the
  way to "2026 edge" (~22 more 2026-like trades). On the live file alone (4 and 8 trades), both too early.
- Honest limit: at 2-4 trades a week, no test can be 90% sure in under 2-3 months.

## 4. January in $
- ATLAS: keep going. Replay pace +$2.5k/month at $250 a trade. In 2026 conditions a 25K eval passes ~8 times in 10
  (~$74-81 per pass at $63).
- LIT: two possible Januaries. Like 2026: +$2.7-5.3k/month at base size, Builder 50K pass ~9 in 10 (~$100 per pass at $91.80).
  Like the fresh window: about -$700/month and a 50K eval is more likely lost than passed. The alarm should decide in ~18 LIT trades
  (6-13 weeks). Pausing or sizing LIT down on a slump was already tested and rejected (2026-12-15): keep trading it unchanged.

## Yes/no card (the owner's call; money, not code)
**Buy new Builder 50K evals for LIT in January only after the LIT alarm leaves "leaning 2021-25"?**
- YES: saves $91.80 per eval not bought while LIT is in its worst stretch; costs nothing if the edge returns (you buy later).
- NO: keep buying as now; if LIT reverts to 2026 form you pass ~9 in 10, if not you lose ~$92 a try.
The running accounts are not touched either way.

## Not done
- No new eval Monte Carlo on the fresh window (12 LIT trades are too few to resample honestly); January odds use the 12-07 report.
- The live comparison uses only the public trades file (live rows to 12-15); PC fills were not used.
- Price level vs time cannot be separated with one market; ES (from 2025-04) is too short to help.
