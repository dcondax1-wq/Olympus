# s-combo forward log (paper) - A RUNNING / A- RUNNING

Forward test of s-combo's CG-1 passes on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-24. Same frozen lane code, same simulators, costs in, $250 risk a trade. Research only: nothing here trades.

| book | members | forward trades | wins | net $ | PF | placebo p (side) | status | weeks to 40 |
|---|---|---|---|---|---|---|---|---|
| A | O5 + WVB + S4-5m + ACDC | 1 | 1 | +327 | all wins | - | RUNNING | 5.8 |
| A- | O5 + S4-5m + ACDC | 0 | 0 | +0 | - | - | RUNNING | 12.5 |

## Decision rule (pre-registered 2026-12-23, before any forward trade)

- Judged at **40 forward trades** (each book on its own): net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (each forward trade rebuilt with a random side, same entry bar, stop distance, target and exit, 1000 draws) -> a yes/no card for the owner via the lead.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades -> judged if >= 30, else rejected.
- Rules frozen (frozen.json: every member's lane code, the book, the simulator); any edit stops this log.
- Red team (research/foundry/s-combo-fwd/RESULT.md): see its verdicts; this log decides whether the edge exists on unseen days.
- WVB (A only) holds overnight / weekends: A cannot run on any MFFU account; A- can.

## A forward trades

| day | member | side | exit | R | $ |
|---|---|---|---|---|---|
| 2026-12-23 | WVB | long | TIME | 1.308 | +327 |

## A- forward trades

| day | member | side | exit | R | $ |
|---|---|---|---|---|---|
| - | | | | | |

Re-run nightly: `python -X utf8 research/foundry/s-combo-fwd/forward/run.py` (parity: `--parity`).
