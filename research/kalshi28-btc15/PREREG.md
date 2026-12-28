# Bitcoin 15-minute expert. Rules written before any result (Mon 2026-12-28; the commit time is the proof)

Owner, Mon 12-28: "What about becoming A EXPERT ON 15 min BTC. Thats our key." Paper only. Series KXBTC15M: yes = the 60-second average before the close is at or above the 60-second average before the open.

**Known before starting (do not redo):** Polymarket copy, hour-of-day x price slices (1,152 cells), one-volatility model by minute (60 cells), last-minute rules (16), late favourites, ladders, waiting orders with a
2-3 parameter fair price (`kalshi28-quoter`): all failed after costs. New here: a model trained on five and a half years of windows, and a direct test of what Kalshi's price leaves out.

**Prices:** Binance BTCUSDT spot and perpetual, 1-minute bars Jan 2021 - Dec 27 2026 (free archive). Average of a minute = money traded / coins traded in that minute. It stands in for Kalshi's index; how often it gives
Kalshi's own result is reported.

**1. Facts (description, no bet):** all windows since Jan 2021: share up, after 1 / 2 / 3 / 5 same-way windows, by New York hour, by weekday, after a big window. Ranges by whole days.

**2. Model:** at 14 ... 2 minutes left. Base: normal chance of (price now / opening average) over the spread still to come. On top a boosted-tree model (LightGBM, starts from the base) with: distance in units of
volatility over 5 / 15 / 60 / 240 / 1440 minutes, moves of the last 1 / 3 / 5 / 15 / 60 minutes, buyers' share (spot, perpetual) over 1 / 5 / 15 minutes, perpetual minus spot and its 5-minute change, volume against
its last day, hour, weekday, minutes left. Trained on windows closing before Jan 1 2026, stopped on Jan - Aug 2026, then frozen. It never sees a Kalshi price.

**3. The exam, on Kalshi's real minute quotes.** Pick block: Sep 18 - Nov 17 2026 (saved in the repo). Check block: Nov 18 - Dec 27 2026 (fetched after this file is committed).
- Skill: error (Brier, log loss) of the model against the middle of Kalshi's quote, by minutes left, both blocks.
- Blend: logistic fit of the result on Kalshi's price and the model's price (pick block; there scored on days left out, 5 folds), frozen for the check block. If the model's weight is not above 0 with a range by
  whole days above 0, Kalshi already knows what we know.
- Bets: one a window, the first minute from 13 to 2 left where chance - ask - fee (0.07 p (1-p)) is over the margin, ask 5c to 95c, spread 3c or less; held to the result. 2 sources (model, blend) x 3 margins
  (1c, 3c, 5c) = 6 versions. **Primary: blend, 3c.** The best of the 6 in the pick block goes to the check block; passes only with a gain above 0 there and a one-sided p under 0.05 (whole days redrawn), and still above 0
  with half a cent of slippage. The same bets at the quote one minute later are shown beside it.
- What Kalshi leaves out: result minus middle price on 8 things (moves of the last 1 / 5 / 15 / 60 minutes, buyers' share spot and perpetual 5 minutes, perpetual minus spot change, direction of the last window) at 10, 5
  and 2 minutes left = 24 tests, pick block at p < 0.05 / 24, then the check block.
- Placebo: the same bets with results drawn from Kalshi's own middle price.

**4. After it:** a pass runs live on paper, frozen, before any talk of money. A fail is written to `docs/TESTED_AND_REJECTED.md`. Anything added later is marked "added after".
