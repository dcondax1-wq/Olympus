# Quoting both sides of Kalshi's 15-minute coin markets: rules written before any result (Mon 2026-12-28; the commit time is the proof)

Owner 12-28: "Then become the .01%. Do what they are doing". The winners in the interviews quote both sides with their own fair price and move the quotes fast. Our older maker test
(`research/kalshi26/k-maker`) used orders that never moved, mostly on sports. This one has never been tested here. Paper only. No order, no key.

**Markets:** KXBTC15M, KXETH15M, KXSOL15M, KXXRP15M ("is the last 60-second average at or above the 60-second average before the open"). Resting orders pay no fee (series fee type "quadratic").

**Data:** 2 random markets a day a coin, Nov 20 to Dec 27 2026 (seed 28; every public trade with its time stamp), Binance's free 1-second prices for the same coin, Kalshi's own result.

**Fair price (nothing fitted):** z = ln(price now / 60 s average before the open) / (s * sqrt(T)), fair = N(z). s = per-second volatility from 5-second moves of the 30 minutes before now.
T = seconds left minus 40 (the final price is a 60 s average); inside the last 60 s no quotes. A second's price is usable only after that second is over.

**The quoter:** bid = fair - e, ask = fair + e, moved every second, based on prices at least L seconds old. Never crosses: the bid stays 0.1c under the last price a buyer paid, the ask 0.1c over the last price
a seller got (prints older than 5 s = no quote on that side). Quotes only between 3c and 97c, from 30 s after the open to 60 s before the close.
**A fill counts only when somebody traded at a price at least 1c WORSE than ours** (they would have hit us first). At most 10 contracts and at most the size of that trade, one fill a side a second,
never more than 100 contracts net in one market. Held to the result.

**Versions (24 a coin set):** e = 1, 2, 4 cents; L = 1, 3 seconds; fair = own model, or half model + half market (middle of the last buyer / seller prints, as old as L); per coin (4) = 48 cells.
Breakdown by time in the market is shown, never picked from.

**Split:** pick on Nov 20 - Dec 8, check on Dec 9 - Dec 27. A coin goes on only if its best cell on the first half also makes money on the second half with a one-sided p under 0.0125 (0.05 / 4 coins,
redrawing whole days). The placebo: the same fills with the result of another market of that coin.
**Then:** the frozen cell runs forward on live markets on paper with real clocks. Real money is the owner's decision and not before that.
**Known holes:** faster quoters may stand in front of us at a better price by 0.1c (we ask for 1c of room); our own orders do not move the market here; Binance is not the index Kalshi uses.
