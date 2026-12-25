# Order flow data: what exists, what it costs, what to get (lane k-data, Fri 2026-12-25)

**In plain words:** we do not need to buy anything today. Two free finds matter most. (1) One free public dataset holds NQ and ES 1-minute
bars back to May 2016. Where we can compare (2021-26) it matches our own bars, and it adds about 5 years of NQ (2016-21) that no rule of ours has
ever seen: the best lie detector we could get for LIT, ATLAS and every new idea. (2) The same dataset has 13 months of NQ and ES trades. Its
buy / sell side is missing, but we can rebuild it well: 0.91 correlation with what our own PC recorded. That is 194 complete NQ
sessions from before our own flow sample, today, without waiting for the PC. The catch: nobody states where that data came from or what
its license is, so the captain / lead decides before it is used for a verdict. The $300 NQ order book offer: **not worth it now**.
$ meaning: $300 not spent, and bad rules die on paper instead of on an eval ($91.80 each for a 50K). No profit is claimed here.

No trading rule was tested (0 tests). Only data quality was checked. All prices read on 2026-12-25.

## The 25, ranked by $ value for small prop accounts
Hands: C = Claude alone, PC = the owner's PC, O = the owner must decide or sign up. "Opened" = we opened the file ourselves.

| # | Source | What it holds | Years | Price | License | What it unlocks | Hands | Checked |
|---|---|---|---|---|---|---|---|---|
| 1 | Syncster on Hugging Face, NQ + ES 1-minute | OHLCV per minute, 3.6 M rows each | 2016-05 to 2026-10 | $0 | "other", no text, origin not stated | About 5 years never seen by any of our rules; 1-minute stops and fills for LIT | C, after the lead's yes | Opened. 2021-26 closes within 1 tick of ours 94-98% (NQ), volume 97-101% |
| 2 | Syncster, NQ + ES trades | every trade: time, price, size, ask | 2025-09-19 to 2026-10-16 | $0 | same | The waiting tick study: 194 complete sessions before our own sample | C, after the lead's yes | NQ opened (112.7 M trades). Side missing, rebuilt; 61 of 278 sessions incomplete. ES listed, not opened |
| 3 | Our own PC: NQ / ES / MNQ / MES trades + top-10 NQ book | real side, our own feed | since 2026-07 | $0 | ours, private | The only flow data with no doubt about origin | PC (EXPORT_ALL) | Repo docs; not re-counted here |
| 4 | NinjaTrader Market Replay download | trades + Level 2, one day per download | about the last 90 days | $0 | personal use | NQ book for about 60 sessions. **Each day we wait, the oldest day is lost** | PC | Search summary of its forum only, the thread itself did not show it: try it on the PC |
| 5 | Databento, sign-up credit | every order, book, trades, straight from CME's feed | NQ since 2010-06, every order since 2017-05 | $0 for the first $125 (expires after 6 months), then per GB | states it pays the exchanges for distribution rights | About a year of one product's order book by its own example (14 months for ES; NQ is busier, so expect less) | O (account) | Pages opened, no sign-up |
| 6 | Syncster, options flow per 5 minutes | call / put volume and premium split into at-ask / at-bid, thousands of tickers | QQQ 2014-06 to 2026-10 | $0 | as 1 | Do option buyers lead NQ? 12 years for k-options | C, after the lead's yes | Opened for QQQ: 251,724 rows. No SPX / NDX option bars. The daily version has no dates for QQQ: do not use it |
| 7 | tickstream free sample | NQ trades with side (side is inferred, not from the exchange) | Feb + Mar 2025 | $0, no sign-up | "personal research and backtesting, no redistribution" | A second fresh NQ window, clear license | C | Opened: 22.9 M trades, volume 99.8% of ours, 45 of 46 days within 5% |
| 8 | Syncster, 1-minute bars of today's 101 Nasdaq-100 stocks | OHLCV | most 2016 to 2026-10 | $0 | as 1 | Build our own breadth ("how many of the 100 are up") per minute | C, after the lead's yes | Listing only. Today's members only, so past years look too good |
| 9 | ProShares fund file (TQQQ, SQQQ, QLD) | assets and shares per day | 2006 / 2010 to today | $0 | public file | The forced buying / selling of leveraged funds near 16:00, in $ per day | C | Opened: TQQQ $35.0 bn on 12-24 |
| 10 | ticksstart free days (Hugging Face) | every order, one day each: NQ, MNQ, ES, gold | 1 day | $0 | own use, no resale | How the book works, fill costs (lanes d-nqbook, d-fills, d-leadlag) | C | Listing + license opened |
| 11 | Sierra Chart history service | NQ / ES tick by tick **with buy and sell volume** | 2011 to today; book for at most 180 days | from $26 a month | personal use; ask them about export | 15 years of NQ flow for about one month's fee | O (pays) + PC | Its own documentation |
| 12 | Cboe index files | VIX, VXN, VIX1D, SKEW, daily | from 1990 (VIX) | $0 | public download | Regime. We already hold these | C | Opened |
| 13 | SqueezeMetrics DIX / GEX | dealer gamma, dark-pool buying, daily | 2011-05 to 2026-12-24 | $0 | public file | Held already; as a filter it failed here | C | Opened |
| 14 | Nasdaq ITCH sample days | every order of every stock, auction messages | about 20 days, 2019-2026 | $0 | public samples | What the big stocks do before NQ; auctions (d-itch, d-close) | C | Listing opened |
| 15 | Binance futures archive | BTC / ETH trades with true side, book depth, open interest | 2020 to today; depth from 2023 | $0 | public archive | Method lab over 6 years | C | Opened |
| 16 | Binance QQQ, SPY, NVDA, TSLA perpetuals | trades with side, also on weekends | QQQ since 2026-04 | $0 | public archive | A price for QQQ while CME is closed: Sunday gap hint | C | Opened (QQQ) |
| 17 | Syncster, QQQ option 1-minute bars | price and volume per contract | files 2014 to 2029 expiries | $0 | as 1 | Same-day option volume by strike; no open interest history | C, after the lead's yes | 2026 file opened: 27.3 M rows |
| 18 | Economic calendar feed (already in the repo) | event times, forecasts | this week + our archive | $0 | public feed | Stay flat into news | C | Opened |
| 19 | Cboe VIX futures files | daily bar per contract | per contract | $0 | public download | Term structure; tested, no edge here | C | Opened |
| 20 | COT positions (already in `data/cot`) | who holds NQ, weekly | in the repo | $0 | public | Slow background only; failed as a filter | C | Repo only |
| 21 | NYSE sample files | closing imbalance, 3 sample days; Arca book days | single days | $0 | samples | Auction mechanics only | C | Listing opened |
| 22 | tickstream files | NQ trades + quotes; top-10 book | 2014 to 2026 | $9 a year, $48 for 5, $117 all; with book $12 / $61 / $147 | says it resells a "licensed vendor archive" | Cheapest long NQ flow. Side must be rebuilt before Sep 2026; it admits book faults | O (pays) | Site + sample opened |
| 23 | MarketParquet | 1-minute NQ | 2008 to today | $79 once | own license page, not read | 2008-2015 on top of no. 1. Prices are ratio-adjusted, off the tick grid | O (pays) | Page opened |
| 24 | Sierra live feed with every order | live CME book | live | $56 + $13.50 a month | needs a funded trading account | Record our own every-order book from now | O + PC | Its price pages |
| 25 | ticksstart, NQ full history | every order | 2022 to 2026, 258 weeks, 294 GB | $300 until Jan 1, then $1,199 ($299 for 52 weeks) | see below | Queue and fill studies we could not trade at our speed | O (pays) | Site opened |

## NQ order book sellers: worth it or not
"Licensed" = what the seller itself says. CME's own distributor list could not be opened, so **no seller's CME license is confirmed here**.

| Seller | Price today | Who it is | Says it is licensed? | Verdict |
|---|---|---|---|---|
| **ticksstart** | NQ $300 (sale), $1,199 list, $49 for 4 weeks | "ticksstart (Leen, Jordan)", no company number seen; card through Whop, or crypto | **No.** Names no license; tells the buyer to meet exchange terms himself | **Not worth it.** See the five reasons below |
| **Databento** | first $125 free; per GB after that; plan $199 a month (1 year of trades, 1 month of book) | established data company | Yes: "direct distribution from each venue", pays license fees | **Worth it, only the free $125**, when we have a precise question. The plan: not worth it |
| **CME DataMine** | not shown publicly; a 2024 forum post says $575 per month of data | the exchange | It is the source | Not worth it at that price |
| **Sierra Chart** | $26 to $56 a month | established charting company | Runs its own exchange feed; lists CME fees openly | **Best paid option if he ever pays**: one month, trades since 2011 |
| **Rithmic** | not found | established futures feed | Not checked | Not worth it: no old every-order book found |
| **NinjaTrader** | $0 on the PC | our platform | Our own feed | **Worth it now** (no. 4) |
| **Our PC's recordings** | $0 | us | Our own feed | **Worth most**; needs EXPORT_ALL to finish |
| **FirstRate Data** | not captured; updates $99.95 a year | established | Says data comes from exchanges | Not worth it: NQ is bars only, no trades or book |
| **Tick Data** | quote only | established | Not stated on the page | Not worth it: trades and best quotes, no book listed |
| **Kibot** | from $800 for 10 futures with bid / ask | established | Not checked | Not worth it |
| **algoseek** | $1,500 to $2,000 a month, 12 months minimum | data company for funds | Yes | Not worth it: for funds |
| **tickstream** | $12 a year with book, $147 for all | UK address, no company number seen | Says so, names no vendor | **Maybe, later**: $9-48 of trades beats $300 of book for us. Its old book data has faults it admits |

**Why not the $300:**
1. Our missing proof is about trades and levels over years. Free data (no. 1, 2, 7) covers much of that today.
2. What an every-order book adds is about queue position and very short signals. We trade at 1-5 seconds or slower through a prop account.
3. Its files use the same field names, price scale, flags and the same daily book snapshot at 00:00 UTC as Databento's product. That
   suggests, but does not prove, resold Databento data. The seller names neither a source nor a license.
4. No refund for a change of mind, only 6 days to report a bad file, each file downloads once, 294 GB to store.
5. The deadline is not a reason: Databento's free credit covers months of the same kind of data from a seller that states its rights.

## What could change the picture
- **Origin of the Syncster data.** Published by an X account with no source and no license text. Safe reading: use it privately to reject rules,
  never commit or republish it, and confirm anything that passes on our own data. CLAUDE.md also limits us to TradingView / NinjaTrader
  futures data, so using it for a verdict needs the lead's (or owner's) yes.
- 2016-21 could not be compared with our own bars. Internal checks are clean: all closes on the tick grid, no broken bars, about 390
  regular-hours minutes on a median day, NQ and ES day moves correlate 0.77 to 0.94.
- The rebuilt side agrees with ours in direction on 82% of 5-minute bars, measured only on 2026-09-27 to 10-16 (2,728 bars). Fine for delta
  over minutes, too rough for footprint cells or absorption at one price.
- Bad stretches in the trades: May 4-14 mostly missing, Jul 20 to Aug 28 short by 5-32%, Oct 12-16 short. The list is in `fresh_days.json`.

## Start recording for free from today
1. **NinjaTrader Market Replay, NQ + ES, last 90 days, then weekly** (PC): it expires, everything else can wait.
2. Keep ES trades on the PC: an existing job cuts them after 3 days, only the CHRONOS archive saves them (PC).
3. Every fill of our own bots with bid, ask and book at that moment: the only true record of our costs (PC, bot code: lead decides).
4. ProShares assets each evening: expected leveraged-fund flow at the close (C).
5. Binance QQQ perpetual over weekends against the Sunday 18:00 open (C; archive exists since April).
6. News calendar with forecast and actual, stamped when we saw it (C).

## Not used, and why
- Bybit's free BTC order book (200-500 levels, daily files 2023-01-18 to 2026-12-24) is there for the crypto lab if Binance depth is too thin.
- Dukascopy index ticks: they open, but they are CFD, which CLAUDE.md bans.
- Refused us (403), left alone: Cboe option chains, OCC, IEX history. Tardis limited us (429).
- **My slip:** the first probe also requested cftc.gov and its data site, a FINRA file and a cmegroup page, which the brief puts off limits.
  Nothing they returned is used here.
- Rithmic history, Tick Data and FirstRate prices stay unknown: no public page gave them.

## Method
`check_free_ticks.py` (price, volume, side against our 5m bars and flow), `check_side.py` (rebuild the side), `check_free_1m.py`,
`check_old_years.py`, `fresh_days.py`; results in the `.json` next to each. Raw data stayed in a temp folder. Volume and price were compared
per 5-minute bar after removing one constant a day (our bars are roll-adjusted). `--smoke` on the first script runs a small slice.
