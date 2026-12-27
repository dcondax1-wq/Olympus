# m-data: what is in the store and how it was collected

Read it through `memelab.loader`. Prices USD, times UTC seconds. Nothing here can trade.

## 1. Graduates, straight from the chain (`how: "graduated"`, source `solana-chain`): use this for base rates
Every pump.fun coin that sells out its launch curve is moved into a real pool by ONE public address, so its transactions list every graduate, dead ones too.
- **Sample:** a random draw per UTC day, about 50 a day, last 10 days (fixed shuffle, nobody picks). Today's are taken in order.
- **Looks:** the pool's own cash and coins at +1 min, +5 min, then +1 h, +6 h, +1 d, +3 d, +7 d counted from the +1 min look, read from the last trade before that moment.
  The **first look is 1 minute after opening**: nobody by hand gets the opening price. `loader.outcome(id, 3600 | 21600 | 86400 | 259200 | 604800)` works as is.
- **Most of them are tiny.** A large part opens with under $50 of cash in the pool. Those come back as `unknown: no good first look` because nobody can put $100 in: always print how many.
- It is NOT all launches: most pump.fun coins never graduate. It is one launch site on one chain, in one holiday week.
- `null` volume / buys / sells = not measured, not zero. Missing look = the node did not answer (unknown). Very busy pools (thousands of trades in the first minutes) are read by jumping to the exact block, so they are not left out.
- Priced in SOL (or a dollar coin); pools priced in anything else have no USD looks. `store/vaults.json` = each pool's coin account, cash account, quote coin, pretend cash. SOL in USD: Binance hourly close.

- **Pretend cash (found and fixed 12-26).** Newer pump.fun pools count about 17.58 SOL (~$1,050) in their price that is NOT in the pool. Price = (real + pretend) / coins, the same as
  the charts show. `liq` here = twice the REAL cash, so an emptied pool reads as empty. DexScreener's own number still shows ~$1,000 for such a pool: our DexScreener looks are
  corrected too (`dex: "pumpswap"`). Checked against GeckoTerminal's 1-minute bars (`python -m memelab.data.check`): 398 of 400 looks agree.

## 1b. ALL launches (`how: "launch_chain"`): "what if I buy a brand new coin"
Random moments on the chain, one random launch each, graduated or not. Looks at +1 min, then +1 h, +6 h, +1 d, and one look "now" that serves 3 d / 7 d.
Most have under $100 of real money in them after ONE minute, so `outcome()` says `unknown: no good first look`. That is a RESULT, not a gap: count it as "nothing there to buy or sell".
Tell it apart from a real gap with `memelab.data.summary.opening(looks, pool)`: `money`, `tiny`, `gone`, `no_value` (priced in another coin), `not_looked`.
`store/rates.json`: launches a day, graduates a day, graduates per 100 launches (estimates with their range).

- Looks with source `solana-chain-balance`: read from the curve's balances because spam transactions hid the trades. Money is exact, the price is close (k can drift).
  Without these the busier coins were the ones missing, and the result leaned to the dead ones.

## 1d. New Uniswap v2 pairs on Base (`how: "base_v2_chain"`, source `base-chain`)
Random 5-minute slices of the last 10 days, every pair in a slice taken, reserves read at the exact block. Same looks as above, nothing missing.
Say "new Uniswap v2 pairs on Base", not "new coins on Base": most launches there use other pool types. Many pairs come from the same few operators opening one trap after
another (the same names come back), so the pairs are NOT independent: give the number of days beside n. Checked by hand on 3 pairs: the log shows the cash going to zero 6 to 24 minutes in.
Reserves cannot show a coin that refuses to be sold: true results are the same or worse.

## 1e. 1-minute bars of the random graduates (`memelab.data.poolbars.load()`)
`{pool id: [[t, o, h, l, c, volume USD], ...]}` for the first 6 hours of every graduate that had $100+ in it. For testing exits. A missing minute = nobody traded.
The pool's real cash is not in the bars: at +1 min and +1 h it is in the looks. A stop on a bar chart is a hope, not a fill: many of these go to nothing inside one minute.

## 1c. The live lists (from the evening of 12-26, one evening only)
`launch` (rugcheck's newest), `new_pools` (GeckoTerminal), `profile` / `boosted` / `takeover` (people paid or asked to be shown: adverts, not a fair sample), `big` (big today = survivors).
On the first evening 411 `launch` coins were met before we could read their real money: their first look has `liq: null`. Leave them out of any $ result.
Looks at first sight, then 10 min, 30 min, 1 h, 2 h, 6 h, 1 d, 3 d, 7 d, as far as the collector was running. Never add different lists together.
**Suspicious winners:** 26 of the 33 live `launch` coins that were "up" after an hour sit on one exchange (`dex: "fluxbeam"`) and all ended at the same $28,900 to $28,970 of liquidity: that
looks automated, but the cause was not checked, nor whether they can be sold. `summary.json` keeps them apart (`launch_fluxbeam`): never count them as winners.
`store/summary.json` = every list, how many had money in them, and what $100 became after costs. Rebuild: `python -m memelab.data summary`.

## 2. Listed coins (`listed/`)
`loader.listed()` / `loader.bars("DOGE", "1d")`; `"1h"` exists for 14 symbols, last 180 days. BTC, ETH, SOL are `kind: "bench"`: leave them out of a meme average.
- **Survivor lean, say it on every result:** typed by hand from coins findable in Dec 2026. Stopped ones are kept (`dead: true`), many others sit 95%+ under their high (`from_high`).
- `close_only: true` = one price a day (DefiLlama): open = high = low = close, volume 0. Do not test stops, breakouts of a high, or volume on those.
- Very wide bars are real: Oct 10 2025 was a flash crash (TUT's high was 173 times its low that day), and first listing days swing 10x and more. A stop on such a day does not fill at the stop.
- Hourly bars are all from Binance (Coinbase's hourly answers can hide a whole week in one hour on thin coins, found by the m-tests lane).
- Kraken-only coins go back 720 days at most. The first bar is the first day of THAT source, not the coin's birth.

## Size
**Price bars are not in the public repo** (`listed/*.csv`, `pool_bars*`): a fresh copy has none until `python -m memelab.data listed` and `poolbars` make them again. Without them `summary` keeps its last famous-coin numbers.
Never drop the dead pools to save room.

## Commands
`python -m memelab.data listed` | `graduated [per day] [days] [seconds]` | `looks [seconds]` | `now` | `launches <n> <from hours ago> <to hours ago> [seconds]` |
`base [per day] [days] [seconds]` | `poolbars [seconds]` | `watch [minutes]` | `again` | `rates` | `summary` | `nightly` (all of it, about 12 minutes). All of them only add what is missing, safe to repeat.
