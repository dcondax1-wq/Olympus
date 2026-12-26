# Kalshi Lab: how Kalshi works today (read Dec 25 2026)

Everything here was read from Kalshi's own documents or its public API today, unless marked otherwise.

## Fees (what every test uses)
| Item | Rule | Source |
|---|---|---|
| Buying at the ask | `multiplier x 0.07 x contracts x price x (1 - price)`: 1.75c a contract at 50c, 0.63c at 10c or 90c | [fee schedule, July 7 2026](https://kalshi.com/docs/kalshi-fee-schedule.pdf) (the site blocks automatic reading, so this was read through a search result) |
| Resting an order | Free unless the series is on the maker list, then 0.0175 instead of 0.07 | same; the list is in the API's `fee_type` |
| Which series | Of 18,356 series: 18,178 standard, 160 with maker fees, 3 with combo maker fees, 14 free, 1 at half price | [`GET /series`](https://docs.kalshi.com/api-reference/market/get-series), counted today |
| Coming changes | None listed | [`GET /series/fee_changes`](https://docs.kalshi.com/api-reference/exchange/get-series-fee-changes) |
| Rounding | A direct member is rounded to $0.0001, a broker's customer to $0.01 | [fee rounding](https://docs.kalshi.com/getting_started/fee_rounding) |
| Settling | Free for yes / no results | [settlement](https://docs.kalshi.com/getting_started/market_settlement) |

**What changed for a small account:** older notes in this repo say one contract pays a whole 2c. For a direct member that is no longer so: one contract at 52c pays 1.75c. Small bets are not punished any more.

## Settlement
- A winning contract pays $1. Times and sources are in each market's own rules, and the rules win over the title.
- **Daily temperature markets now settle on The Weather Company**, with the National Weather Service second in line ([contract terms](https://assets.kalshi.com/contract_terms/GLOBALTEMPERATURE.pdf), and `settlement_sources` in the API). Kalshi's [help page](https://help.kalshi.com/en/articles/13823837-weather-markets) still names the National Weather Service report. We compared the two: see BACKTEST_RESULTS.md, part 2. They almost always agree, not always.
- Only the first final report counts. With no data, the exchange sets a last fair price.
- Each temperature contract has a position accountability level of $25,000 a strike.

## Data and the API
| Need | Where | Note |
|---|---|---|
| Markets, prices, books | [`external-api-read.kalshi.com/trade-api/v2`](https://docs.kalshi.com/getting_started/api_environments), no key needed to read | the older address also answers |
| Old markets | `/historical/*` | today's cut: markets settled before Nov 11 2026 have moved there ([historical data](https://docs.kalshi.com/getting_started/historical_data)) |
| Price history | [batch candlesticks](https://docs.kalshi.com/api-reference/market/batch-get-market-candlesticks), 100 markets a request | has the bid and the ask, not only trades. No old order books anywhere: they must be recorded |
| Limits | without a key: separate and not published, back off on 429 ([rate limits](https://docs.kalshi.com/getting_started/rate_limits)) | we stay under 2 a second and were still told to slow down often |

## Where the money trades (all-time contracts, API today)
Sports 177 billion, crypto 75, commodities 5.6 (gold 15-minute alone 3.3), elections 5.0, financials 1.6, politics 1.5, economics 1.5, entertainment 1.5, climate and weather 1.5, mentions 1.3.

## Restrictions that matter
- People employed by a source agency, or who hold material non-public information, may not trade that contract (written in each series' `additional_prohibitions`).
- Payments for resting orders ([incentives](https://docs.kalshi.com/api-reference/incentive-programs/get-incentives)): 1,000 or more programs are open and many end Jan 1 2027. An earlier check in this repo (Nov 18) found that bad fills eat them at small size, so they are in no number here.

## Outside studies
- Buergi, Deng and Whelan, [Makers and Takers](https://www.ucd.ie/economics/t4media/WP2025_19.pdf) (300,000+ contracts): prices are good and get better near the end; cheap contracts win less often than they cost; people who take the ask lose more than those who wait. Our newer data agrees on the cost of taking, see BACKTEST_RESULTS.md.
- Earlier work in this repo (Nov 4 - Dec 7 2026): the studies in `research/writeups/kalshi*`. All "no edge" except the gold and silver clock. We did not repeat them; we tested on markets that settled after them.

## Facts, assumptions, unknown
- **Fact:** prices, results, fees above. **Assumption:** a buy fills at the last ask of the hour; half a cent of slippage is added live, not in the tests.
- **Unknown:** real fills, how much size stands behind each old quote, and how a resting order really fares in the queue.
