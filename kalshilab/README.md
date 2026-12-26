# kalshilab

Scans Kalshi's public markets, prices every idea on the real order book with exact fees, sizes it as a percent of equity, and paper trades it.
**Paper only. It has no key, no login and no code that can send an order.**

## Install and run
```
pip install -r kalshilab/requirements.txt
python -m kalshilab scan                 # one look at the whole market (about 2 minutes), trades nothing
python -m kalshilab run --minutes 3      # settle, scan, paper-fill, write the page's files, stop in time (for a scheduled task)
python -m kalshilab run --minutes 5 --only metals_clock   # one strategy, no full list: start it 3 minutes before a clock bet
python -m kalshilab paper                # the same, one pass, no time limit
python -m kalshilab settle               # close what Kalshi has finalized
python -m kalshilab simulate             # compare sizing rules in a made-up world
python -m kalshilab report --top 3       # full reports in the brief's format
python -m kalshilab verify               # check the ledger's hash chain
python -m kalshilab resume --why "..."   # after a 20% drawdown stop and a review
python -m pytest -q tests/test_kalshilab.py
```
After a run, commit `kalshilab/ledger/*.jsonl` and `tools/web_public/kalshilab/data/*.json` together. Run it in one place at a time: two machines
adding rows at once make two chains, and `verify` will refuse the merge.

## Parts
| File | Does |
|---|---|
| `api.py` | public GET client: at most 1.6 requests a second, backs off on 429, stops at the run's deadline |
| `store.py` | the ledger (committed, append-only, each row holds the hash of the one before) and a throw-away sqlite cache |
| `pricing.py` | order books, Kalshi's fee and rounding rules, expected value, Kelly |
| `risk.py` | position sizes and every limit (`docs/kalshilab/RISK_POLICY.md`) |
| `base.py` | the strategy interface, what a strategy is given (`Ctx`), plugin loading |
| `builtin/ladder.py` | the built-in strategy: sets of contracts whose prices cannot all be right |
| `scanner.py` | proposals -> priced, sized, decided |
| `paper.py` | careful paper fills, settlement, marks; its state is rebuilt from the ledger every time |
| `metrics.py`, `sim.py`, `report.py`, `export.py` | statistics, Monte Carlo, text reports, the page's files |
| `execution.py` | the live design, switched off, tested against a fake exchange |

## Add a strategy
Drop a file in `kalshilab/strategies/`. Say what you believe; the engine does the price, fee, size and decision, and ignores any price you give it.
```python
from kalshilab.base import Strategy

class Mine(Strategy):
    id, name, level = "mine", "My idea", 1          # level = evidence, 0 to 5; level 0 is watched, never sized
    info = {"hypothesis": "...", "fails": "..."}    # shown on the page

    def scan(self, ctx):
        for e in ctx.events:                        # open events with nested markets, as Kalshi returns them
            for m in e["markets"]:
                if ctx.tradable(m):
                    ...
        return [{"ticker": "...", "side": "YES", "fair": .62, "lo": .55, "hi": .69, "why": "...", "evidence": "...", "fails": "..."}]
```
`fair`, `lo`, `hi` are the chance that **this side** wins. No range = watched only. Also there: `ctx.now` (aware UTC), `ctx.quote(m)`, `ctx.book(ticker)`,
`ctx.fees(event)`, `ctx.api.get(path, ...)`, `ctx.store.get(key, max_age_s)` / `put(key, value)`. Give signals that win and lose together the same `group`.

## Units in the page's files
Prices, edges and fees are dollars a contract, 0 to 1 (a set: per $1 it must pay). `roi` is a fraction. `riskPct`, `dd`, `maxDd`, `growth`, the simulated
chances and every policy key that ends in `Pct` are percents. A set's `payout` is how many dollars one set must pay, so one set costs `breakeven x payout`. The paper account starts at 100 points, so it reads as a percent. Times are UTC ISO.
