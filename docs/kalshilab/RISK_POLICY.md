# Risk policy (paper; every number provisional)

All limits are percents of equity. The account's size only decides how many whole contracts a percent buys. Zero is a normal answer.
Set in `kalshilab/config.py`, enforced in `kalshilab/risk.py`, pinned by `tests/test_kalshilab.py`.

| Rule | Value | Why |
|---|---|---|
| Size | quarter Kelly | full Kelly is only right if the chance is exactly right; see the simulation below |
| Chance used for sizing | fair - 0.5 x (fair - low end of its range) | a wide range must mean a small bet |
| One position | 2% at level 4, 1% before that | the full cost counts as the risk, also for a set. 2% a bet falls 20% in 78 of 100 simulated years even with a real edge |
| One contract stays | when only a drawdown pushed the size under one contract | a shrunk budget used to stop the betting for good without saying so; the -20% stop still ends it |
| Paper test of a frozen rule | one contract for every $100 at any price up to the rule's own limit | the record must hold every bet the rule makes. Our own estimate decides nothing here; every cap and the stop still do |
| One event | 4% | |
| Things that win and lose together | 6% | same city-day, same coin-day |
| One category | 15% | |
| Everything open | 30% | |
| Cash kept | at least 50% | |
| Drawdown | sizes shrink from -5%, reach zero at -20% | a loss can only make the next bet smaller |
| After a -20% stop | no new entries until a review and `resume --why` | nothing restarts itself |
| Order book | at most a quarter of the size shown | |
| Smallest edge | 0.5c a contract after all costs | |
| Evidence level | 0: none, 1: half, 2: three quarters, 3 and up: full | |
| One contract over the budget | skip | never rounded up |

There is no rule that raises size after a loss or because the account is small.

## Costs
- Taker fee 0.07 x multiplier x contracts x price x (1 - price); maker 0.0175 where the series charges makers. Type and multiplier come from Kalshi's API for each series, and an event's own override wins.
- Rounding follows Kalshi's page "Fee Rounding" (docs.kalshi.com, read 2026-12-25): a direct member's balance moves in $0.0001 steps, with an accumulator per order.
  Its worked example is a test. An account through a broker rounds to $0.01: set `fees.precision` to `"0.01"`.
- The 0.07 and 0.0175 rates are the ones this repo already used. The fee schedule PDF answered 429 on 2026-12-25, so they were not re-read at the source.

## Sizing rules compared (simulated, not a forecast)
A made-up world: 3 chances a day for 250 days, a true edge of 2c, read with a 5c error, bets on a day partly lose together. Bankroll multiple; 4,000 paths. `python -m kalshilab simulate`.

| Rule | Middle result | Bad 5% | Good 5% | Ever down 25% | Ever down 50% | Ruined (under 10%) | Middle result with NO edge |
|---|---|---|---|---|---|---|---|
| Full Kelly | x0.08 | x0.00 | x14.18 | 100% | 100% | 70% | x0.08 |
| Half Kelly | x0.98 | x0.08 | x11.02 | 100% | 97% | 11% | x0.55 |
| Quarter Kelly | x1.29 | x0.39 | x4.31 | 99% | 48% | 0% | x0.86 |
| House rule (careful quarter Kelly, capped, shrinks in a drawdown) | x1.04 | x0.82 | x1.59 | 0% | 0% | 0% | x0.97 |
| 2% on every bet | x1.32 | x0.57 | x3.12 | 89% | 17% | 0% | x0.90 |
| 10% on every bet | x0.29 | x0.00 | x19.06 | 100% | 100% | 52% | x0.09 |

What it shows: with an estimate that is wrong by a normal amount, full Kelly loses most of the money even though the edge is real. The house rule gives up growth to keep
the worst case near the drawdown stop (the bad 5% ends at x0.82). If there is no edge, no sizing rule makes money.

## When to change size
| Move | Needs |
|---|---|
| Level 3 to 4 (forward validated) | at least 100 settled paper trades on 30+ separate events, the 95% range of the result per event above zero after costs, and a Brier score better than the market price |
| Pause a strategy | the 95% range of its last 50 events is all below zero, or its fills miss over half the time |
| Retire it | paused twice, or its reason stopped being true (rules, fees) |
| Real money | level 4 and the owner's own decision; this build cannot do it |
