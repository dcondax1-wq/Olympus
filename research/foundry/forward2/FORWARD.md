# Foundry wave 2 forward log (paper) - waiting for the first forward trade

Forward test of wave 2's two MFFU-fitting WATCH / near-miss rules on NEW data only: trades on/after **2026-12-22**, data complete through 2026-12-21. Same pre-registered rules, same simulators, costs in, $250 risk a trade. Research only: nothing here trades.

| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |
|---|---|---|---|---|---|---|---|---|
| Turtle System 1 rules on 1h, MFFU session form | s-trend (84f1a39f+e6b20c47) | 0 | 0 | +0 | - | - | RUNNING | 11.5 |
| Williams volatility breakout, single CME session | s-volbreak (e2c99411) | 0 | 0 | +0 | - | - | RUNNING | 10.4 |

## Decision rule (pre-registered 2026-12-22, before any forward trade; same as the wave-1 forward log)

- Each strategy is judged alone at **40 forward trades**: net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (same simulator, 1000 draws) -> a yes/no card for the owner (via the lead). Otherwise rejected for good.
- Early reject: after >= 20 trades, net <= $-2,000 (-8R).
- Deadline 2027-12-31: under 40 trades by then -> judged on what exists if >= 30, else rejected (too slow to prove).
- Rules frozen: each rule's source is sha256-hashed (run.py FROZEN); any edit stops this log (exit 2, status BROKEN).
- Known backtest weakness (why these are forward-only): both lose on ES and miss the deflated-Sharpe bar.

## Expected time to a verdict (40 trades)

| strategy | trades/week 2021-25 | weeks | trades/week 2026 | weeks |
|---|---|---|---|---|
| Turtle System 1 rules on 1h, MFFU session form | 3.73 | 10.7 | 3.48 | 11.5 |
| Williams volatility breakout, single CME session | 3.57 | 11.2 | 3.83 | 10.4 |

Both trade 3-4 times a week: about 11 weeks to 40 trades (mid-March 2027).

## Frozen rules

| strategy | PREREG commit | params | rule sha256 |
|---|---|---|---|
| C8s Turtle System 1 rules on 1h, MFFU session form | 84f1a39f+e6b20c47 | {'tf': '1h', 'n_in': 20, 'n_out': 10, 'skip_winner': True} | `bd11ccefd192f5ec` |
| WVBD Williams volatility breakout, single CME session | e2c99411 | {'k': 0.5} | `b17cf18ba906b5ce` |

Shared simulator sha256 `81628e917fbf3409`. Re-run: `python -X utf8 research/foundry/forward2/run.py` (nightly).
