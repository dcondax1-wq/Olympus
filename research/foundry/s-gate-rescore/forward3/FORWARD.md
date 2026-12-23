# CG-1 passes forward log (paper) - waiting for the first forward trade

The 3 strategies that passed CG-1 tonight, on NEW data only: trades on/after **2026-12-23**, data complete through 2026-12-22. Same rules, same simulator, costs in, $250 risk a trade. Nothing here trades.

| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |
|---|---|---|---|---|---|---|---|---|
| IB extension in the gap's direction, no news days | s-ibext (043650cd) | 0 | 0 | +0 | - | - | RUNNING | 22.7 |
| IB break at midday (entry 12:00-14:00) | d-playbook (4287fdea) | 0 | 0 | +0 | - | - | RUNNING | 43.5 |
| s-combo book A: O5 + WVB + S4-5m + ACDC, equal $250 risk | s-combo (a3f5f577) | 0 | 0 | +0 | - | - | RUNNING | 6.2 |
| Opening drive on a flat-VIX day (prior-day VIX change within +-5%) | d-playbook (4287fdea) | 0 | 0 | +0 | - | - | RUNNING | 64.5 |

## Decision rule (forward2's, imported unchanged; fixed before any forward trade)

- Judged alone at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (same simulator, 1000 draws) -> a yes/no card for the owner (via the lead). Else rejected for good.
- Early reject: after >= 20 trades, net <= $-2,000.
- Deadline 2027-12-31: judged on what exists if >= 30 trades, else rejected (too slow).
- COMBOA is a 4-member book: no single-signal placebo, so at 40 trades it gets REVIEW (lead checks member placebos), not CARD. WVB holds overnight / weekends: no MFFU account allows it (paper only by design).
- PBIB and IBX share the IB-break setup (daily $ correlation 0.26): if both pass, they count as one idea, not two.
- Slow: ~1-1.8 trades a week each, so 40 trades takes 5-12 months. That is the honest price of proving a small edge.

## Frozen rules

| id | PREREG | params | rule sha256 |
|---|---|---|---|
| IBX | 043650cd | {'gap': 0.1, 'tgt': 2.0, 'qty': '250'} | `a01bc95886fe8f76` |
| PBIB | 4287fdea | {'setup': 'IB_EXT', 'context': 'tod', 'bin': '1200-1400'} | `99d426b57fd4e4db` |
| COMBOA | a3f5f577 | {'members': ['O5 k=0.5', 'WVB k=0.5', 'S4-5m deadline=660', 'ACDC']} | `fcb2276a7b0bf94a` |
| PBOD | 4287fdea | {'setup': 'OPEN_DRIVE_A', 'context': 'vixchg', 'bin': 'flat'} | `51669d964fc86bb2` |

Shared simulator sha256 `81628e917fbf3409` (= forward2's). Re-run nightly: `python -X utf8 research/foundry/s-gate-rescore/forward3/run.py`.
