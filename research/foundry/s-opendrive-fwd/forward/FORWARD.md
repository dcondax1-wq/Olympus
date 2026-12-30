# Opening-drive forward log (paper) - RUNNING

Forward test of the opening drive (with a 09:30-09:45 drive of >= 10% of the 20-day range, stop past the 15-minute extreme, 2R) on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-24. Same frozen rules, same simulator, costs in, $250 risk a trade. Research only: nothing here trades.

| forward trades | wins | net $ | PF | placebo p side / time | status | weeks to 40 |
|---|---|---|---|---|---|---|
| 0 | 0 | +0 | - | - | RUNNING | 30.8 |

Watch line (no decision): Crabel stretch ORB 1 trades, $+408, PF inf.

## Decision rule (pre-registered 2026-12-23, before any forward trade)

- Judged at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward placebo p < 0.10 for BOTH random side and random time (d-native engine.placebo on the forward signals only, 1000 draws each) -> a yes/no card for the owner via the lead.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades -> judged if >= 30, else rejected.
- Rules frozen (frozen.json: d-native's ctx / iter_days / tmpl / od_signals / od_n, the engine and placebo); any edit stops this log.
- Red team (research/foundry/s-opendrive-fwd/RESULT.md): FRAGILE. Selection-adjusted evidence is at luck level and the 2026 profit is one trade, so only these forward days count.

## Last forward days

| day | ADR20 | full day |
|---|---|---|
| 2026-12-23 | 534.5 | yes |
| 2026-12-24 | 501.8 | no (skipped) |

## Forward trades

| day | side | micros | stop pts | exit | R | $ |
|---|---|---|---|---|---|---|
| - | | | | | | |

Re-run nightly: `python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py` (parity: `--parity`).
