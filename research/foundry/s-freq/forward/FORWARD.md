# s-freq BOOK-B forward log (paper) - RUNNING

Forward test of s-freq BOOK-B (five d-playbook leans, practitioner exits, one position at a time; CG-1 pass) on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-22. Same frozen rules, same simulator, costs in, $250 risk a trade. Research only: nothing here trades.

| forward trades | wins | net $ | PF | placebo p side / time | status | weeks to 40 |
|---|---|---|---|---|---|---|
| 0 | 0 | +0 | - | - | RUNNING | 11.1 |

## Decision rule (pre-registered 2026-12-23, before any forward trade)

- Judged at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward placebo p < 0.10 for BOTH random side and random time (harness.placebo on the forward signals only, 1000 draws each) -> a yes/no card for the owner via the lead.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades -> judged if >= 30, else rejected.
- Rules frozen (frozen.json: s-freq's build / candidates / rule_mask / make_sig / run_sim, the simulator, the news days before START); any edit stops this log.
- Red team (research/foundry/s-freq/RESULT.md): the leans were picked by d-playbook on data that ran to 12-22 (0 of 224 cells significant), so only these forward days are truly unseen.

## Last forward days

| day | gap / ADR20 | overnight range / 20d | VIX chg | news skip |
|---|---|---|---|---|
| - | | | | |

## Forward trades

| day | rule | side | micros | stop pts | exit | R | $ |
|---|---|---|---|---|---|---|---|
| - | | | | | | | |

Re-run nightly: `python -X utf8 research/foundry/s-freq/forward/run.py` (parity: `--parity`).
