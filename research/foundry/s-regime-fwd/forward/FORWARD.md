# RG-MAIN forward log (paper) - RUNNING

Forward test of the foundry's first WATCH (regime switch over 17 members) on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-24. Same frozen rules, same simulators, costs in, $250 risk a trade. Research only: nothing here trades.

| forward trades | wins | net $ | PF | placebo p (time) | TREND / RANGE / stand-aside days | status | weeks to 40 |
|---|---|---|---|---|---|---|---|
| 0 | 0 | +0 | - | - | 0 / 0 / 2 | RUNNING | 13.3 |

## Decision rule (pre-registered 2026-12-23, before any forward trade)

- Judged at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward random-day placebo p < 0.10 (day classes permuted over the forward days, all member trades of those days, 1000 draws) -> a yes/no card for the owner via the lead.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades -> judged if >= 30, else rejected.
- Rules frozen (frozen.json: classifier, thresholds, every member lane, the simulator); any edit stops this log.
- Red team (research/foundry/s-regime-fwd/RESULT.md): the backtest profit sits in ~3 trades per period and the MFFU payout odds are ~5%; this log decides whether the edge exists at all on unseen days.

## Last forward days

| day | class | GEX | VXN | stretch | NR | slope | score |
|---|---|---|---|---|---|---|---|
| 2026-12-23 | A | 4508618815.37 | 23.72 | -0.1687 | 0.5318 | 0.043 | 0.0 |
| 2026-12-24 | A | 6283869726.55 | 21.07 | -0.2409 | 0.9282 | 0.0517 | -1.0 |

## Forward trades

| day | member | family | R | $ |
|---|---|---|---|---|
| - | | | | |

Re-run nightly: `python -X utf8 research/foundry/s-regime-fwd/forward/run.py` (parity: `--parity`).
