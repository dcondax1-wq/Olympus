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

## Added after the exam (Mon 12-28, about 11:30 ET). The six versions failed; the check block has been looked at, so nothing below can "pass" on it: a yes here only earns a live paper run on new days
What we saw: Kalshi's price is better than the model at every minute, yet between 14 and 7 minutes left a blend gives the model weight 0.1 - 0.26 in both blocks, and bets it picks do 1 - 2c better than random ones: less than fee
plus spread (about 1.9c). Two follow-ups, one version each:
- **A. Drift.** The level (who is ahead now) is Kalshi's best skill, so leave it to Kalshi. Train only the PUSH: expected move from now to the settlement average, in units of the volatility still to come, on the same windows
  (before 2026, stopped on Jan - Aug 2026), same inputs. Our chance = Kalshi's middle price moved by that push. One line: result minus middle price against the push, by minutes left
  14-11 / 10-7 / 6-2, both blocks. Bets: first minute from 14 to 2 where chance - ask - fee > 1c.
- **B. Patient buying (makers pay no fee here).** Same signal; rest a buy at Kalshi's best bid on our side for one minute, 14 to 7 minutes left, when our chance is 1c or more above that price. Filled only if a trade in the next minute
  printed at least 1c through our price (Kalshi's minute high / low). One fill a window. Control: the same resting buys with the push's sign flipped, and with no signal.

## The big exam (written Mon 12-28, 11:28 ET by the commit clock, before one of these quotes was fetched)
Follow-up A so far: on the biggest pushes the bets did +0.1c (1,761, pick block) and +2.9c (201, check block) after fees, where random ones lose 1.9c; both ranges include 0. Kalshi's own archive holds every KXBTC15M window since
Dec 10 2025 (32,181 up to Nov 19 2026) with each minute's bid, ask, high and low. **Exam block: closes Dec 11 2025 - Sep 17 2026 (about 26,500 windows), never looked at by any study of ours.**
- The push model is trained again so that it has not seen the exam in any way: windows closing before Jun 1 2025, stopped on Jun 1 - Dec 1 2025. Same inputs and settings. Frozen before the quotes arrive.
- **Rule 1 (pay the ask):** follow-up A's bets as they stand: first minute from 14 to 2 left where Kalshi's middle price moved by the push, minus ask, minus fee is over 1c; ask 5 - 95c, spread 3c or less; held to the result.
- **Rule 2 (patient, no fee):** follow-up B as it stands: rest at the best bid on the push's side for one minute, 14 to 7 left, our chance 1c or more above it, filled only when a trade printed 1c through us, one fill a window.
- A rule passes with a gain above 0 and a one-sided p under 0.025 (whole days redrawn). Shown beside: each month, the push size 2c+ / 3c+, random side, flipped side, the quote one minute later, half a cent of slippage.
- Quotes are fetched in a random order, so an unfinished download is still a fair sample. The result is read once, when the download has ended.
- **What it would pay** is told in dollars at 10 contracts a bet, with the worst drop. A pass goes to live paper first. A fail closes Bitcoin 15-minute guessing for us.

**Amendment to the big exam (12-28, 11:35 ET, 361 windows fetched, no result looked at).** Kalshi's archive gives about one window a second, so 26,205 windows would take six hours or more. Rule 1 cannot bet on a window whose
push stays under 0.078 at every minute (at 50c the bet needs 1c margin + 1.75c fee + 0.5c half spread = a push of 0.081; at other prices more), and the push is known from Bitcoin's own prices, before any Kalshi quote. So: all windows
with a push of 0.078 or more somewhere from 14 to 2 minutes left are fetched first, in random order, with every fifth request a random one of the others. The exam is read once: when the first group is complete, or on what is there
at 3:30 PM ET today, whichever comes first. Rule 2 counts both groups with weights that restore their true shares.
