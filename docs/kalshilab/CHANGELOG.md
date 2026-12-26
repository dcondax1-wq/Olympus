# Changelog

## 1.0.0 (2026-12-25)
- First version: public client, exact fees, order books, risk engine, paper engine on a hash-chained ledger, simulations, scanner with plugin strategies, exporter, command line, tests.
- Execution engine written and switched off. There is no code that can send an order.
- Built-in strategy: ladder and range consistency.
- Fixed while testing on the real market: fee rules are fetched before the books, because fetching them in between made some books stale; near misses more than 1.5c away are no longer read.
- Ladder: decimal ranges and "before date" deadlines added; a real gap too small to trade is recorded as WATCH.
- Offers under one whole contract are ignored; a cached old book counts as stale; the client waits as long as Kalshi's rate-limit header says.
- `run --only ID` for bets that live for seconds; it leaves the page's full scan alone.
