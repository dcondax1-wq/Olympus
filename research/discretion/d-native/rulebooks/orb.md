# Opening-range breakout (ORB)

Lane d-native (night 12-23). Tags: [M] measured in a published test, [P] the practitioner's own published rule, [O] opinion / our reading where the source leaves a number open. Written BEFORE any test.

## Carlo Zarattini & Andrew Aziz

Source: 'Can Day Trading Really Be Profitable? Evidence of Sustainable Long-term Profits from Opening Range Breakout (ORB) Day Trading Strategy vs. Benchmark in the US Stock Market', SSRN 4416622 (2023) (citation confidence: secondary (paper table quoted in several replications)).

| what | rule |
|---|---|
| entry type | [P/M] Direction of the FIRST 5-minute candle: green -> long, red -> short, doji (open = close) -> no trade. Market entry at the open of the second 5-minute candle. |
| stop placement | [P/M] At the first candle's low (long) / high (short). That distance = 1R. |
| exits | [P/M] Target 10R or the close, whichever first. No partials, no trailing. |
| position sizing | [P/M] Risk 1% of the account per trade, leverage capped at 4x (the cap binds on tight stops: it limits contracts when the first candle is small). |
| when they switch it off | [P] None in the base rule (stocks-in-play version filters by relative volume; not applicable to one future). |
| trades / week, hold time | [M] ~1 trade a day, held minutes to the full day (10R is rarely hit, so most winners exit at the close). |
| measured vs opinion | [M] QQQ 2016-2023, reported 33% CAGR vs 15% buy-and-hold, zero slippage assumed. Replications: QuantInsti (10R almost never reached; loses without one big day), an MQL5 blog replication on five index futures: 'gross reproduced, net zero' after costs. |

## Toby Crabel

Source: 'Day Trading with Short Term Price Patterns and Opening Range Breakout' (Traders Press, 1990) (citation confidence: book (the stretch definition); stop placement = common reading).

| what | rule |
|---|---|
| entry type | [P] Buy stop a fixed 'stretch' above the open and sell stop the same distance below; stretch = 10-day average of the smaller of (high - open, open - low). First side filled is the trade. |
| stop placement | [O] Crabel discusses several; the common reading is the opposite breakout level (open -/+ stretch). |
| exits | [P] Close of the day (MOC). Crabel's 'early entry' principle: the best trades go immediately; late fills are weaker. |
| position sizing | [O] Not specified as a formula; fixed fractional on the stop distance is the standard reading. |
| when they switch it off | [P] Crabel conditions ORB on prior-day patterns (NR4/NR7, inside days) for bigger expected ranges. |
| trades / week, hold time | [P] up to 1 a day, held to the close. |
| measured vs opinion | [M] Crabel's own tables (1980s S&P / bonds). Holmberg, Lonnbark & Lundstrom (Finance Research Letters 2013) found ORB profitable on crude oil futures 1983-2011. |
