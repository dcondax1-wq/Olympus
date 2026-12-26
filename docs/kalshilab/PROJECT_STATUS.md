# Project status: kalshilab engine

**2026-12-25: the engine runs on the real market, paper only.** Last full scan (2026-12-26T00:08:18+00:00, with the research lane's strategies loaded): 17,107 events,
165,224 markets, 389 order books, 72 ideas priced, **0 worth a paper trade**. The 60 closest sets cost at least as much as they must pay once fees are in.

## What failed or surprised us tonight
- Before fees, 30 of the "only one can win" events had buy offers adding up to more than $1 (one look, by the listing's quotes). After fees, none was left.
- Two apparent gaps were not real: a price for 0.01 of a contract in one, a quote that had moved in the other. Prices for less than one whole contract are now ignored.
- Public reads share a budget per internet address and are cut off often. The client waits as long as Kalshi says. In a run under about 3 minutes the market list may be incomplete; the file says so (`complete: false`).

## What works (each checked by running it)
| Part | Checked how |
|---|---|
| Reading Kalshi's public market | real sweeps on 2026-12-25; slows down when told to |
| Exact fees and rounding | Kalshi's own worked example is a test |
| Pricing from real bids and asks | the page's prices come from order books read seconds before; never the middle price |
| Sizing and limits | tests for every cap, the drawdown stop, and the one-contract rule |
| Paper engine | a full round trip on a fake exchange adds up; state is rebuilt from the ledger each time |
| Ledger | editing, deleting or reordering a row is caught |
| Execution engine | off: it refuses as shipped; every guard tested against a fake exchange |

## What is not proven
- **No edge has been shown.** Nothing here has made money, on paper or otherwise.
- No real paper position has opened yet, so opening one has only been tested on a fake exchange. Settlement was checked against six real finished markets (New York high, Dec 24) in a throw-away ledger and paid the right amounts.
- Kalshi's fee schedule PDF answered 429, so the 0.07 / 0.0175 rates come from this repo's earlier work, not a fresh read. The rounding rules and each series' multiplier are fresh.
- Event fee overrides are read from the event itself and from the list of scheduled changes. None of the 17,074 open events checked had one tonight.

## Decisions
- The ledger, not a database, is the truth: cloud runs start on an empty machine, so whatever matters must be in the repo.
- A set's price is shown per $1 it must pay, so it reads like any other contract.
- A set is never called risk-free: 0.5c per $1 is held back for rules, voids and missed legs. That number is a guess until the record says better.
- Equity for sizing is the lower of cost value and sale value.

## Assumptions in use
Taker orders only. Direct-member rounding. Half the shown size is gone by the time we act. Every limit in RISK_POLICY.md is provisional.
