# Changelog

## 1.0.0 (2026-12-25)
- First version: public client, exact fees, order books, risk engine, paper engine on a hash-chained ledger, simulations, scanner with plugin strategies, exporter, command line, tests.
- Execution engine written and switched off. There is no code that can send an order.
- Built-in strategy: ladder and range consistency.
- Fixed while testing on the real market: fee rules are fetched before the books, because fetching them in between made some books stale; near misses more than 1.5c away are no longer read.
