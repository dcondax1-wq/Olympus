# s-ibext forward log (paper) - RUNNING

Forward test of the foundry's first CG-1 pass (IB extension in the gap's direction) on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-24. Same frozen rules, same simulator, costs in, $250 risk a trade. Research only: nothing here trades.

| forward trades | wins | net $ | PF | placebo p side / time | status | weeks to 40 |
|---|---|---|---|---|---|---|
| 1 | 0 | -202 | 0.00 | - | RUNNING | 22.9 |

## Decision rule (pre-registered 2026-12-23, before any forward trade)

- Judged at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward placebo p < 0.10 for BOTH random side and random time (harness.placebo on the forward signals only, 1000 draws each) -> a yes/no card for the owner via the lead.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades -> judged if >= 30, else rejected.
- Rules frozen (frozen.json: s-ibext's build / signals / sizing / sim, the simulator, the news days before START); any edit stops this log.
- Red team (research/foundry/s-ibext-fwd/RESULT.md): picked as the best of 300 cells on data that ran to 12-22, so only these forward days are truly unseen.

## Last forward days

| day | gap / ADR20 | news skip |
|---|---|---|
| 2026-12-23 | -0.093 |  |
| 2026-12-24 | 0.126 |  |

## Forward trades

| day | side | micros | stop pts | exit | R | $ |
|---|---|---|---|---|---|---|
| 2026-12-24 | long | 1 | 99.5 | STOP | -1.005 | -202 |

Re-run nightly: `python -X utf8 research/foundry/s-ibext-fwd/forward/run.py` (parity: `--parity`).
