# m-data: what is in the store and how it was collected

Read it through `memelab.loader`. Prices USD, times UTC seconds. Nothing here can trade.

## 1. Graduates, straight from the chain (`how: "graduated"`, source `solana-chain`): use this for base rates
Every pump.fun coin that sells out its launch curve is moved into a real pool by ONE public address, so its transactions list every graduate, dead ones too.
- **Sample:** a random draw per UTC day, about 40 a day, last 8 days (fixed shuffle, nobody picks). Today's are taken in order.
- **Looks:** the pool's own cash and coins at +1 min, +5 min, then +1 h, +6 h, +1 d, +3 d, +7 d counted from the +1 min look, read from the last trade before that moment.
  The **first look is 1 minute after opening**: nobody by hand gets the opening price. `loader.outcome(id, 3600 | 21600 | 86400 | 259200 | 604800)` works as is.
- **Most of them are tiny.** A large part opens with under $50 of cash in the pool. Those come back as `unknown: no good first look` because nobody can put $100 in: always print how many.
- It is NOT all launches: most pump.fun coins never graduate. It is one launch site on one chain, in one holiday week.
- `null` volume / buys / sells = not measured, not zero. Missing look = the node did not answer (unknown).
- Priced in SOL (or a dollar coin); pools priced in anything else have no USD looks. `store/quotes.json` names them. SOL in USD: Binance hourly close.

## 2. Listed coins (`listed/`)
`loader.listed()` / `loader.bars("DOGE", "1d")`; `"1h"` exists for 14 symbols, last 180 days. BTC, ETH, SOL are `kind: "bench"`: leave them out of a meme average.
- **Survivor lean, say it on every result:** typed by hand from coins findable in Dec 2026. Stopped ones are kept (`dead: true`), many others sit 95%+ under their high (`from_high`).
- `close_only: true` = one price a day (DefiLlama): open = high = low = close, volume 0. Do not test stops, breakouts of a high, or volume on those.
- Kraken-only coins go back 720 days at most. The first bar is the first day of THAT source, not the coin's birth.

## Commands
`python -m memelab.data listed` | `graduated [per day] [days] [seconds]` | `looks [seconds]`. All of them only add what is missing, safe to repeat.
