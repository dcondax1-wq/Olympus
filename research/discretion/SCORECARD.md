# Discretion scorecard (paper only, 1 MNQ)

Updated 2026-12-29 08:50 ET by `python tools/discretion/scorecard.py`. Each trading day Claude writes a plan before 09:30 ET (`research/discretion/journal/<date>.plan.json`, committed = no hindsight); `tools/discretion/grade.py` grades it on 1-minute bars the next morning. Rules: `tools/discretion/PLAN_FORMAT.md`.

## In plain words

- 1 graded day(s), 0 trade(s): net $0.00 per MNQ, level with doing nothing ($0).
- Range calls right 0% (0/1); direction calls right 100% (1/1) (a coin flip is 50%).
- Too early to judge: wait for at least 30 days and 30 trades. Nothing changes on the live bots from this.

## Numbers

| What | Discretion | No trades |
|---|---|---|
| Graded days | 1 | 1 |
| Trades (per week) | 0 (0.0) | 0 |
| Win % | n/a | n/a |
| Profit factor | n/a | n/a |
| Net $ per MNQ | $0.00 | $0.00 |
| Avg win / avg loss | n/a / n/a | n/a |
| Max drawdown | $0.00 | $0.00 |
| $ per month (21 days) | $0.00 | $0.00 |
| Green / red days | 0 / 0 | 0 / 0 |
| Best / worst day | $0.00 / $0.00 | $0 / $0 |
| Range band hit | 0% (0/1) (too high 1, too low 0) | n/a |
| Bias hit | 100% (1/1) | n/a |
| Stand-aside days | 0 | 1 |

## Day by day

| Date | Bias | Range (pts) | Trades | Net $ |
|---|---|---|---|---|
| 2026-12-22 | neutral -> hit (down -41) | 450-850 vs 284.25: too high | none filled (1 listed) | $0.00 |

## Not counted

- Not graded yet (bars not in yet): 2026-12-23, 2026-12-24, 2026-12-28
