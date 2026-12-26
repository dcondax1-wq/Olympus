# s-phase: how much of ATLAS is the clock, 2021-25? Pre-registration (2026-12-26, before any run)

Paper research only. Follows research/wave26/s-es (2026: ATLAS keeps 40% of its R when 5-minute candles start 1-4 minutes later; EMA 57%, MACD 45%, S/R nothing).
There are no 1-minute NQ bars before 2025-12-28 here, so two roads. Data: data/NQ_5m.csv and data/NQ_1m.csv only. Costs $1.90 a micro + 1 tick a market fill. $250 a trade. Rules unchanged.
Periods: A 2021-10-18..2023-12-31, B 2024-01-01..2025-04-13, C 2025-04-14..2025-12-31, D 2026-01-05..06-30, E 2026-07-01..12-23.

## Road 1: bigger candles (no guessing, but a different strategy)
The members run on 10-minute candles (starts +0, +5) and 15-minute candles (+0, +5, +10) built from the 5-minute bars. Stamps go on the normal grid so every start sees the same clock windows. Bar counts in the rules then mean 10 or 15 minutes.
Reported: R a trade before costs per member, start and period. Kept = other starts / start +0. If start +0 itself is under 0.05R in 2021-25, a kept share means nothing and is not quoted.

## Road 2: filled-in minutes (the real 5-minute rules, but the minutes inside each candle are borrowed)
Every 5-minute candle gets the inner path of a real 2026 candle of similar shape (same place of open and close inside the range), stretched to its exact open, high, low and close. Donors never come from the same calendar month as the candle
they fill. Then candles start +1..+4 minutes later, as in s-es. 5 random fills x 4 starts.
**Gate, checked first on 2026 where the truth is known:** the filled-in shifted ATLAS average must be within 0.12R of the real shifted average (0.34R before costs, 2026-01-05..12-23) and each member within 0.25R of its own
(EMA 0.42, MACD 0.53, S/R -0.06). If the gate fails, the 2021-25 numbers of road 2 are shown as failed and nothing is concluded from them.
If it holds, on 2021-10..2025-12 (A+B+C): kept share by member, with the same words as s-es (2/3 or more robust, 1/3-2/3 partly luck, under 1/3 mostly luck). The 0.05R floor of road 1 applies here too.

## What a shift-proof ATLAS would earn
SP1 EMA alone, SP2 all three members, both as the average of all five starts: $ a month, max drawdown, 25K eval passed and first payout per start (same account code as s-es). SP2 is a yardstick, not something one account can trade.
No pass / fail and no card: this lane measures. Count: 5 candle builds + 20 fills = 25 looks at one unchanged rule set.

## Addendum 1 (before looking at any result; only a crash was seen)
Shifted candles put the first minutes after 18:00 ET in a stamp inside the 17:00-18:00 halt (17:55). s-es did that too. Here those minutes join the first candle of the new session. The real 2026 benchmark of the gate is
re-made the same way from the true 1-minute bars (4 starts), and any change against s-es is reported and corrected there. The gate tolerances stay 0.12R and 0.25R, now around the re-made benchmark.
Known before running: the filled minutes swing back a little more than real ones (lag-1 autocorrelation -0.07 against 0.01).

Correction: the crash was in an unused extra 1-minute MACD pass, not in the 18:00 stamps. The stamp fix stays, it is right on its own.

## Addendum 2 (after seeing the scores)
The 2021-25 gap between normal and shifted candles (0.07R) is smaller than the gate's own tolerance, so its size needs a range: week bootstrap (10,000) of normal minus the average of the 20 fills, and of the shifted average after
costs, per member, 2021-25 and 2026. "Real gap" = 90% range above zero. The fill's own error on 2026 (0.03R for ATLAS, up to 0.18R for a member) comes on top and is not in that range.
