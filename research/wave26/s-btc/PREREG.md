# PREREG: s-btc, bitcoin and ether trend rules against simply holding (12-26, before any run)

Question: with own money, long or cash, does a well-known trend rule on BTC or ETH beat holding the coin after what a small customer really pays?
Prior: crypto was only used here to study order flow (flowbase m-crypto, m-learn). No daily or 4-hour trend rule was ever tested. Looked at so far: nothing but file sizes.

## Data
Coinbase Exchange public hourly candles, BTC-USD from 2015-07-20, ETH-USD from 2016-05-18, to 2026-12-25 inclusive, UTC. Daily = 00:00 to 24:00, 4-hour = 00, 04, 08, ...
Missing hours stay missing (no filling); a bar uses the hours that exist. Cross-check: FRED CBBTCUSD / CBETHUSD daily and Kraken's last 720 days.
Scored from 2016-04-01 (BTC) and 2017-02-01 (ETH), so every rule has its look-back.

## Fill and costs
Signal at a bar's close, traded at the close of the NEXT hour. Cost per side = 0.80% market order + 0.05% spread (Kraken Pro first tier 0.40% / 0.80%, since July 2026;
Coinbase Advanced first tier is dearer, about 0.90%). Sensitivities: 0.45% (resting orders), 0.10% (a spot ETF or a big customer), and one more hour late.
Holding pays the same cost once in and once out. Idle cash earns 0; sensitivity T-bill (FRED DTB3).

## Rules: 11, each with two neighbours = 33 variants, on 2 coins. Long or cash, no leverage, no shorts
| id | rule (main) | neighbours | from |
|---|---|---|---|
| A1 | daily close > 200-day average | 150, 250 | Brock et al. 1992 |
| A2 | daily close > 50-day average | 40, 60 | common crypto rule |
| A3 | each Sunday close: hold next week if the last 4 weeks were up | 3, 6 weeks | Liu, Tsyvinski 2021 (1 to 4 weeks) |
| A4 | buy 55-day high close, sell 20-day low close | 40/15, 70/25 | Faith 2007 |
| A5 | 50-day average > 200-day average | 40/160, 60/240 | golden cross |
| A6 | each Sunday: hold min(1, 40% / 30-day volatility) | 30%, 60% | Moreira, Muir 2017 |
| A7 | buy 20% below the 90-day high close, hold 90 days | 10%, 30% | "buy the dip" |
| F1 | 4h: buy 120-bar high close, sell 60-bar low close (20 / 10 days) | 90/45, 150/75 | Turtle system 1 |
| F2 | 4h: 50-bar EMA > 200-bar EMA | 40/160, 60/240 | common |
| F3 | 4h: Supertrend (10 bars, 3 ATR) long side | 2, 4 ATR | common |
| F4 | 4h: close > 200-bar average | 150, 250 | common |

## Pass bars (main variant decides). Two periods: up to 2020-12-31, and 2021-01-01 on
- **MORE MONEY:** more than holding in both periods on BOTH coins; both neighbours more than holding over the full span on both coins; family-wide p < 0.05 on both coins.
- **SMOOTHER:** worst drop at least one third smaller than holding AND a better Sharpe in both periods on both coins; neighbours the same over the full span; family-wide p < 0.05 on the
  worst drop AND on the Sharpe, on both coins.
- p: 2,000 circular shifts of the rule's own in/out calendar (at least 120 days away), same time in the market and same trades; family-wide = best of 33 on the same shift, scaled.
  Costs are charged in the shifted runs too.

## Also reported, no bar
Every year; worst year; worst drop in $ from $1,000 and $10,000; time under water; after tax (24% within a year, 15% longer, losses carried); trades a year and fees paid;
share of 1-, 2- and 4-year stretches that beat holding; monthly correlation with the Nasdaq.
Survivorship: BTC and ETH are the two coins that won. Rules and holding both look better here than they would on a coin picked in 2015.

## Addendum A (after the data check, before any rule was run)
Daily closes match FRED (stamped one day apart) and Kraken's last 720 days (middle gap 0.01%, largest 0.16%). Two hours of 2017 carry near-zero lows (BTC 04-15, ETH's 06-21 flash crash).
Hourly lows are floored at half, and highs capped at double, the hour's open / close. Only Supertrend uses highs and lows. ETH misses 208 hours, most in its first week.

## Addendum B (AFTER the first run: 0 of 11 pass; explains, never rescues)
1. Fees: the "periods" and "neighbours" parts of both bars again at 0.45% and 0.10% a side, plus the break-even fee of each main rule in each period.
2. 2024-01-11 on (first US spot bitcoin ETFs, so a small account can really pay about 0.10%): every main rule against holding. Under three years: a look, not proof.
3. Holding less of the coin, rebalanced, sized to the same worst drop as A2, A4, F1, F2.
4. Coins that did not win: the five next-oldest Coinbase dollar coins with daily candles (LTC, BCH, ETC, ZRX, XLM), rules A1 to A5 unchanged, 0.85% a side, fill at the next daily close.

## Addendum C (after addendum B: A2 and F2 beat holding in both periods on both coins once a side costs 0.45% or less)
1. The luck check of all 33 variants again at 0.45% and 0.10% a side.
2. After tax (24% / 15%) against holding at each fee, full span and from 2021.
3. A2 the way an ETF holder would have to do it: decision at the daily close, fill at the first weekday 15:00 UTC after it, 0.10% a side.
A2 "holds up" only if it beats holding on both coins in both periods, family luck < 0.05, AND after tax. The five other coins stay on the record: A2 beat holding on 2 of 5.

## Addendum D (last attack on A2)
Average length 20 to 120 days (step 5) x 0.85% / 0.45% / 0.10% a side: share of the 21 lengths that beat holding in both periods on both coins, and start-year luck
(start every 1 January 2017 to 2024, to today, at 0.45%). Same lengths on the five other coins, full span.
