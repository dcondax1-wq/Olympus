# Where do waiting orders make money on Kalshi? Rules written before any result (Mon 2026-12-28, about 11:10 ET; the commit time is the proof)

Why: `research/kalshi28-quoter` shows that on the 15-minute coin markets the side that waits loses to faster traders (every version, worse with every second of delay). The winners also quote in weather, sports,
elections, awards. This maps who pays whom, by kind of market, on real public trades. Paper only.

**Sample:** 1,500 random moments Nov 18 - Dec 26 2026 (seed 28, uniform in time), the 300 public trades before each. Block trades and combos (KXMVE) out. Only markets that have a yes / no result now
(markets still open are counted and left out: said in the result, because it tilts the sample to short markets).
**Money of the waiting side, per contract, held to the result:** bought at p: result - p; sold at p: p - result; less Kalshi's maker fee where the series has one (0.0175 p (1-p)). At most 100 contracts of a trade count.
**Groups (fixed now):** Kalshi's own category; coin 15-minute, coin hourly / daily, gold / silver / other metals clocks, stock index, weather, sports by "before the game" / "in the game" when the market's open and close allow it
(else one group), mentions, economics, politics, entertainment, the rest. Inside a group: price of the waiting side 1-20c, 20-80c, 80-99c.
**Split:** first half of the days picks, second half checks. A group goes on when the waiting side earns in both halves and the second half has a one-sided p under 0.05 / (number of groups with 500 trades or more),
redrawing whole EVENTS (one game, one day of weather), at least 60 events in each half.
**A pass is only a place to look:** the average waiting order includes professionals with queue places we would not have. The next step for a group that passes is the quoter's simulator on it (our own quotes, fills only when
the trade went past us), then live paper. No pass = say so.
