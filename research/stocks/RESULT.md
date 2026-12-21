# Stock lab: what the proof says

Updated 2026-12-21 03:37 UTC by `python -X utf8 tools/stocks/nightly.py`. Status: **pending_prices**.

Research only. These are tested ideas, not advice; money you put in can be lost. Picks appear only when the tested model beat SPY after costs in BOTH the fit years (2010-18) and the unseen years (2019-now) and survived a multiple-testing haircut.

## Why there are no numbers yet

- prices for 0 of 455 tickers so far (not fetched (--no-fetch))
- Prices: not fetched (--no-fetch)

Everything else is built and tested on a synthetic market (tests/test_stocks.py): universe, SEC data, all signals, the walk-forward test, the haircut, the picks and the track record. The first night with prices fills this page.

## Track record (every pick logged, graded on stop / target / 30 days)

Logged 0, open 0, closed 0, winners 0, average closed result None%. Since -. File: `research/stocks/picks_log.jsonl`.

## How it is tested

- Universe: the biggest US companies chosen point-in-time from SEC's own float records 2009-2025 (453 with a ticker, top 220 per year); each month the top 300 by market value (price x SEC shares) with a year of prices.
- Rebalance monthly (weekly for the 1-week reversal), buy the top 20% equal-weight (decile run too and counted as a trial, never cherry-picked), 15 bps per side costs (10 commission/slippage + 5 spread).
- Fit 2010-2018, judge 2019-now, plus every calendar year. Deflated Sharpe haircut for every variant tried.

## Honest caveats

- Survivorship: 4 former big companies have no ticker anywhere we can read and are missing; foreign 20-F filers (ASML, AZN ...) file no float and are missing; a delisted stock with no final price keeps its last price (no delisting loss modelled). Tiingo's free plan caps symbols, so the pool is the top ~220 per year, not 500.
- Costs are estimates; taxes are not in. Large caps only: the papers' effects are bigger in small caps.
- Out-of-sample is ~8 years (~95 months): one regime (mega-cap tech) dominates it. Small n: a 'works' can still fail.
- SEC fundamentals are used from the filing date (no look-ahead), but XBRL data before ~2011 is thin.

## Papers

- **mom_12_1**: Jegadeesh & Titman (1993), Returns to Buying Winners and Selling Losers, J. Finance 48(1)
- **rev_1w**: Lehmann (1990), Fads, Martingales and Market Efficiency, QJE 105(1); Jegadeesh (1990), J. Finance 45(3)
- **pead**: Bernard & Thomas (1989), Post-Earnings-Announcement Drift, J. Accounting Research 27; Chan, Jegadeesh & Lakonishok (1996), Momentum Strategies, J. Finance 51(5)
- **insider**: Lakonishok & Lee (2001), Are Insider Trades Informative?, RFS 14(1); Cohen, Malloy & Pomorski (2012), Decoding Inside Information, J. Finance 67(3)
- **quality**: Novy-Marx (2013), The Other Side of Value: The Gross Profitability Premium, JFE 108(1)
- **value**: Fama & French (1992), The Cross-Section of Expected Stock Returns, J. Finance 47(2); Lakonishok, Shleifer & Vishny (1994), J. Finance 49(5)
- **lowvol**: Ang, Hodrick, Xing & Zhang (2006), The Cross-Section of Volatility and Expected Returns, J. Finance 61(1); Frazzini & Pedersen (2014), Betting Against Beta, JFE 111(1)
- **spiders**: in-house spider calls (research/spiders/calls.jsonl)
