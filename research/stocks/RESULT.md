# Stock lab: what the proof says

Updated 2026-12-23 01:58 UTC by `python -X utf8 tools/stocks/nightly.py`. Status: **pending_prices** (no stock price feed yet: Tiingo not answering with data yet (HTTP 403 {"detail":"Invalid token."})).

Research only, not advice; money put in can be lost. Proof below comes from the academic return series every factor paper uses (Kenneth French's library, built from CRSP, through 2026-10; AQR data sets). Judged on the BIG-company, long-only side (what you can actually buy) against the whole US market, after costs.

## Signals: out-of-sample 2019 to now (fit years 2010-2018 shown too)

| Signal | 2019-now excess / yr | 2010-18 excess / yr | vs NQ futures / yr | Hit rate | Sharpe | Max DD | Haircut (DSR) | Verdict |
|---|---|---|---|---|---|---|---|---|
| 12-1 month momentum | -1.6% | -0.1% | -2.1% | 49% | 0.84 | -24.8% | 0.01 | **no edge** |
| Short-term reversal (1 month) | -4.8% | -3.4% | -8.2% | 45% | 0.56 | -32.2% | 0.00 | **no edge** |
| Value (book-to-market) | +3.5% | -2.1% | +6.6% | 52% | 0.9 | -38.1% | 0.17 | **weak** |
| Profitability / quality | +1.2% | +0.3% | +0.1% | 51% | 1.08 | -25.0% | 0.20 | **weak** |
| Low asset growth (investment) | +2.1% | -0.0% | +3.3% | 49% | 1.16 | -19.9% | 0.17 | **weak** |
| Low volatility | -2.1% | +0.2% | -2.7% | 44% | 1.05 | -17.8% | 0.01 | **no edge** |
| Quality minus junk (AQR) | -1.1% | +3.0% | - | 47% | -0.08 | -39.6% | 0.03 | **no edge** |
| Insider cluster buying (Form 4) | - | - | - | - | - | - | - | not tested here (no public return series to test it on: needs stock prices; shown as evidence on each pick, not scored) |
| Post-earnings drift | - | - | - | - | - | - | - | not tested here (no public return series to test it on: needs stock prices; shown as evidence on each pick, not scored) |

By decade (big-cap long-only excess vs market, %/yr): mom_12_1 1960s:+4.5 1970s:+3.1 1980s:+1.0 1990s:+3.5 2000s:-0.3 2010s:-0.5 2020s:-1.2; rev_1m 1960s:-0.2 1970s:-0.1 1980s:-0.4 1990s:-3.3 2000s:-3.3 2010s:-2.0 2020s:-7.0; value 1960s:+2.1 1970s:+5.5 1980s:+2.4 1990s:-1.6 2000s:+4.5 2010s:-2.1 2020s:+4.3; quality 1960s:+1.7 1970s:-1.1 1980s:+0.4 1990s:+1.2 2000s:+1.6 2010s:+0.6 2020s:+1.0; investment 1960s:-2.4 1970s:+3.2 1980s:+4.1 1990s:-1.8 2000s:+3.6 2010s:-0.1 2020s:+2.5; lowvol 1960s:-2.0 1970s:-1.6 1980s:+1.5 1990s:-3.5 2000s:+2.3 2010s:-0.2 2020s:-1.9

## What this means

- **Nothing clears the full bar.** No factor beat the market after costs in both 2010-18 and 2019-now AND survived the haircut for 13 tests. Honest default for most of the money: the index (QQQ / SPY).
- **Positive in both halves (weak but steady):** Profitability / quality.
- **Helped only since 2019 (lost in 2010-18):** Value (book-to-market), Low asset growth (investment): shown as evidence, not scored.
- **Lost to the market since 2019 after costs:** 12-1 month momentum, Short-term reversal (1 month), Low volatility, Quality minus junk (AQR).
- Today's ranking uses only factors computable from SEC data that were positive in 2010-18 (no peeking at 2019+): quality 100%.
- Insider cluster buying and earnings drift have strong papers but no public return series: they need stock prices to be tested here; they appear as evidence on each pick only.

## Today's ranking (SEC data only, NOT price-tested yet)

Score: profitability (gross profit / assets) from SEC filings, among 155 big US companies with data (financials left out). Levels are % from YOUR entry: buy within 3% of today's price, stop -12%, target +20%, about 6 months. Suggested size 4% each (a small satellite next to the index), low conviction.

| # | Stock | Profitability | Other evidence | Price used |
|---|---|---|---|---|
| 1 | TEAM (Atlassian Corporation) | gross profit / assets 1.07 (rank 100/100 of 155 big caps) | asset growth 1y -4%, revenue growth 1y +27%, earnings / public float +0.3%; latest earnings surprise (SUE) +1.4; 1 insider(s) bought $51.98M, last at $129.03 on 2026-12-21 | insider trade price 2026-12-21 (SEC Form 4) |
| 2 | TPR (Tapestry, Inc.) | gross profit / assets 0.97 (rank 99/100 of 155 big caps) | asset growth 1y +4%, revenue growth 1y +14%, earnings / public float +6.1%; latest earnings surprise (SUE) +0.3 | none yet |
| 3 | IDXX (IDEXX LABORATORIES INC /DE) | gross profit / assets 0.79 (rank 99/100 of 155 big caps) | asset growth 1y +9%, revenue growth 1y +12%, earnings / public float +2.8%; latest earnings surprise (SUE) +1.9 | none yet |
| 4 | ADBE (ADOBE INC.) | gross profit / assets 0.77 (rank 98/100 of 155 big caps) | asset growth 1y +4%, revenue growth 1y +12%, earnings / public float +5.0%; latest earnings surprise (SUE) +0.5 | none yet |
| 5 | CL (COLGATE-PALMOLIVE COMPANY) | gross profit / assets 0.77 (rank 97/100 of 155 big caps) | asset growth 1y -4%, revenue growth 1y +6%, earnings / public float +2.8%; latest earnings surprise (SUE) +0.1 | none yet |
| 6 | APP (AppLovin Corporation) | gross profit / assets 0.76 (rank 97/100 of 155 big caps) | asset growth 1y +35%, revenue growth 1y +32%, earnings / public float +4.9%; latest earnings surprise (SUE) +6.0 | none yet |
| 7 | FAST (FASTENAL CO) | gross profit / assets 0.74 (rank 96/100 of 155 big caps) | asset growth 1y +7%, revenue growth 1y +14%, earnings / public float +2.9%; latest earnings surprise (SUE) +0.3 | none yet |
| 8 | NVDA (NVIDIA CORP) | gross profit / assets 0.73 (rank 95/100 of 155 big caps) | asset growth 1y +131%, revenue growth 1y +93%, earnings / public float +5.7%; latest earnings surprise (SUE) +0.3 | none yet |
| 9 | YUM (YUM! BRANDS, INC.) | gross profit / assets 0.68 (rank 95/100 of 155 big caps) | asset growth 1y +22%, revenue growth 1y +9%, earnings / public float +8.4%; latest earnings surprise (SUE) +6.9 | none yet |
| 10 | STX (Seagate Technology Holdings plc) | gross profit / assets 0.67 (rank 94/100 of 155 big caps) | asset growth 1y +22%, revenue growth 1y +44%, earnings / public float +6.8%; latest earnings surprise (SUE) +5.0 | none yet |

## Track record

Every pick is logged in `research/stocks/picks_log.jsonl` (10 so far, since 2026-12-21), with the NQ futures close at the time as a benchmark; graded on stop / target / horizon once prices exist.

## Getting real stock prices (switches the full single-stock tests on)

1. A free Tiingo key added to the environment's network secrets for api.tiingo.com (the code already sends it): then run `python -m tools.stocks.prices --backfill` once (~9 h on the free plan) and the nightly does the rest.
2. TradingView daily exports of the stocks (like the NQ1!/ES1! files in data/).
3. NinjaTrader's free end-of-day data from the PC (bot-side code, later).

Built and waiting for prices (tested on a synthetic market, tests/test_stocks.py): point-in-time universe from SEC float records (453 companies 2009-2025), walk-forward single-stock tests of 7 signals with costs, deflated-Sharpe haircut, combined model, picks with ATR stops, track-record grading.

## Honest caveats

- The academic series are portfolios of ALL big US stocks, value-weighted; our own stock picks hold 10 names, so results will be noisier. Costs are estimates (Novy-Marx & Velikov 2016); taxes not in.
- 2019-now is ~8 years dominated by mega-cap tech: a factor can come back (value did in 2022) or not.
- The ranking's stop / target / horizon are risk rules, not tested levels: nothing about them has been backtested yet.
- Profitability per stock is gross profit / assets (Novy-Marx); the French series sorts on operating profit / book equity: close siblings, not the same number.

## Papers

- **12-1 month momentum**: Jegadeesh & Titman (1993), J. Finance 48(1); Carhart (1997), J. Finance 52(1)
- **Short-term reversal (1 month)**: Jegadeesh (1990), J. Finance 45(3); Lehmann (1990), QJE 105(1)
- **Value (book-to-market)**: Fama & French (1992), J. Finance 47(2); Lakonishok, Shleifer & Vishny (1994), J. Finance 49(5)
- **Profitability / quality**: Novy-Marx (2013), JFE 108(1); Fama & French (2015), JFE 116(1)
- **Low asset growth (investment)**: Cooper, Gulen & Schill (2008), J. Finance 63(4); Fama & French (2015), JFE 116(1)
- **Low volatility**: Ang, Hodrick, Xing & Zhang (2006), J. Finance 61(1); Frazzini & Pedersen (2014), JFE 111(1)
- **Quality minus junk (AQR)**: Asness, Frazzini & Pedersen (2019), Quality Minus Junk, Review of Accounting Studies 24(1)
- **Insider cluster buying (Form 4)**: Lakonishok & Lee (2001), Are Insider Trades Informative?, RFS 14(1); Cohen, Malloy & Pomorski (2012), Decoding Inside Information, J. Finance 67(3)
- **Post-earnings drift**: Bernard & Thomas (1989), Post-Earnings-Announcement Drift, J. Accounting Research 27; Chan, Jegadeesh & Lakonishok (1996), Momentum Strategies, J. Finance 51(5)
- Costs: Novy-Marx & Velikov (2016), A Taxonomy of Anomalies and Their Trading Costs, RFS 29(1)
- Haircut: Bailey & Lopez de Prado (2014), The Deflated Sharpe Ratio, J. Portfolio Management 40(5)
