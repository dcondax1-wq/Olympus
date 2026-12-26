# k-bias: rules written down before any price or result was looked at (Sat 2026-12-26, 5:19 PM New York)

**Question.** On the kinds the old study was blind to ("will X say Y", politics, entertainment, science, companies), is any side systematically too cheap at any price and time, after the real ask and the fee?

**Why the old study was blind.** It priced every market 24 h and 6 h before Kalshi's *expected expiration*. A "say" market expires on paper two weeks after the speech and closes the minute the word is said,
so at that clock it was already gone. Here the clock runs from what was public at the open.

**Data.** Kalshi public API, settled yes / no markets, series picked by all-time volume inside each category (never by result). Hourly bid and ask.
- Seen before writing this: names, open / close times and counts only. "Say" markets are nearly gone from the live store after mid November (17 events in five weeks), so their past sits in `historical/...`,
  where prices cost one request a market. Politics and entertainment are thin in the live store too. Older = pick, newer = check:
  - "say" kinds: PICK = closed before Nov 5 2026, a random sample (seed 26, two words an event, series in turn), target 420; the evening's request budget may stop it early, the order is random so an early
    stop is not a choice. CHECK = every market closed Nov 5 - Dec 26 from the live store, read once.
  - other kinds: PICK = live store, closed Nov 5 - Dec 7. CHECK = Dec 8 - Dec 26, read once. (5:51 PM: back to the first version. Older prices for these came at 3 a minute, too few to judge; none was used.)
- If requests are left, a second random draw of older "say" markets (never in PICK) is a third reading of the best cell.

**Decision times** (all known when the market opens; a market already closed is not bet): 1 h, 1 day, 7 days after it opened; 8 AM New York on the date in the event's ticker; 1 day and 6 h before the end for markets that cannot close early.
Entry: last hourly quote at or before that time (Kalshi writes an hour only when something changed, so an older quote is still the standing book), spread at most 6c, both sides quoted.
Price paid = the worse of that ask and the next hour's opening ask (NO ask = 1 - YES bid). If the next hour opens with no ask: no bet. Fee 0.07 x multiplier x p x (1-p), up to the next $0.0001. Hold to the result. One contract a bet.
Dropped before looking: "event does not qualify" lines (their own mechanics), combos, markets with no volume.

**Added 5:59 PM, after looking at spreads only (no "say" result read; two entertainment cells had been read, neither over the bar).** At 1 h after the open half the books are 30c+ wide, so those times cannot be traded.
Two more public clocks: noon, 4 PM and 7 PM New York on the day in the event's name ("say" kinds), and "the first full hour, 1 h or more after the open, with a spread of 6c or less" (all kinds). They are counted like the rest. Also counted: the four "say" kinds together, at every time, side and price.

**What is counted (one family, one bar).** Everything below is one list; a cell counts if PICK has 40+ bets and 12+ events (a cell with fewer is not counted and never claimed). Bar = one-sided 5% divided by the number of counted cells.
1. kind (say: politics / sports broadcast / earnings call / other; politics; entertainment; science and tech; companies; other) x time x side x price paid (3-10, 10-25, 25-50, 50-75, 75-90, 90-97c).
2. kind x time x side at all prices 3-97c.
3. The word's own record: in "say" series, the share of earlier events of the SAME series (closed before the decision) in which the same word was said, needing 4+ earlier events, pulled to the price by 4 pseudo-events:
   buy the side that is 5 / 10 / 20c cheaper than that record after the fee. Each time x threshold, and yes / no apart.

**Luck.** The unit is the whole event (all words of one speech win or lose together), and also whole days; the t used is the smaller of the two. Never less than the coin-flip error of the bets themselves.
Carried = PICK t over the bar and profit > 0. Survives = CHECK range (events redrawn) above zero.
**Placebo.** The same machine on made-up results drawn from the mid price (one shared luck factor per event): how many cells would be "carried" with no edge at all.
**Also reported whatever comes out:** the calibration table (price against what happened) per kind, the cost of buying blindly, $ on offer, bets a week, worst streak.

**Added 6:33 PM, after pick and check were read.** Nothing passed. One near miss is worth a third reading: entertainment, first hour with a real book, buy NO (older +6.2c on 16 events, newer +22.8c on 6 events; mostly film review scores, KXRT).
It was chosen AFTER seeing both parts, so only new data can speak: film score markets closed before Nov 5 2026, one random market a film (seed 27), then a second one, as many as arrive by 6:44 PM.
It holds only if the range with whole films redrawn is above zero. Read once. No other rule is tried on it.
