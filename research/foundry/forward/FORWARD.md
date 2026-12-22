# Foundry forward log (paper) - waiting for the first forward trade

Forward test of the wave's 4 near-misses on NEW data only: trades on/after **2026-12-22**, data complete through 2026-12-21. Same pre-registered rules, same simulator, costs in, $250 risk a trade. Research only: nothing here trades.

| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |
|---|---|---|---|---|---|---|---|---|
| ICT Power of Three / AMD (5m) | ict (7bd18bf6) | 0 | 0 | +0 | - | - | RUNNING | 48.8 |
| Fisher ACD A trade (opening range) | orb (54fe96c0) | 0 | 0 | +0 | - | - | RUNNING | 10.4 |
| Dalton Open-Drive | auction (98a17de7) | 0 | 0 | +0 | - | - | RUNNING | 51.3 |
| Raschke trend day after the first hour | trend (f9bf2e17) | 0 | 0 | +0 | - | - | RUNNING | 58.8 |

## Decision rule (pre-registered 2026-12-21, before any forward trade)

- Each strategy is judged alone at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (same simulator, 1000 draws) -> a yes/no card for the owner (via the lead). Otherwise rejected for good.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades by then -> judged on what exists if >= 30, else rejected (too slow to prove).
- Rules frozen: each rule's source is sha256-hashed (run.py FROZEN); any edit stops this log (exit 2, status BROKEN).

## Expected time to a verdict (40 trades)

| strategy | trades/week 2021-25 | weeks | trades/week 2026 | weeks |
|---|---|---|---|---|
| ICT Power of Three / AMD (5m) | 1.76 | 22.7 | 0.82 | 48.8 |
| Fisher ACD A trade (opening range) | 4.25 | 9.4 | 3.84 | 10.4 |
| Dalton Open-Drive | 0.82 | 48.8 | 0.78 | 51.3 |
| Raschke trend day after the first hour | 0.72 | 55.6 | 0.68 | 58.8 |

ACD reaches 40 in about 10 weeks (early March 2027). The other three trade under once a week: about a year, so they will most likely be judged at the 2027-12-31 deadline on 30-40 trades.

## Frozen rules

| strategy | PREREG commit | params | rule sha256 |
|---|---|---|---|
| AMD ICT Power of Three / AMD (5m) | 7bd18bf6 | {'deadline': 660} | `9feb6175439212fd` |
| ACDA Fisher ACD A trade (opening range) | 54fe96c0 | {'a_frac': 0.1} | `6418e18aea7a710d` |
| OD Dalton Open-Drive | 98a17de7 | {'param': 0.1} | `5acb04d8f40aebb6` |
| N4 Raschke trend day after the first hour | f9bf2e17 | {'k': 0.15} | `57a18954da49b9f5` |

Shared simulator sha256 `81628e917fbf3409`. Re-run: `python -X utf8 research/foundry/forward/run.py` (nightly).
