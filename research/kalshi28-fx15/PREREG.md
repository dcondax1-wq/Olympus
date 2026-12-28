# The heavy favourite in Kalshi's 15-minute currency and Treasury markets. Rules written before the prices were fetched (Mon 2026-12-28; the commit time is the proof)

Why: `research/kalshi28-makermap` (who earns by waiting, 368,000 sampled trades, 1,871 series): 1 of 32 groups passed, orders that waited and got an 80-99c favourite in economics / finance: +0.6c a contract in the first half,
+4.4c in the second (p 0.0015 by event, 0.012 when whole days are redrawn = above the bar, so a lead, not a pass). Nearly all of it is the 15-minute currency and Treasury yield series. Gold, silver and coins do not show it.

**Series (all of them, none dropped later):** KXEURUSD15M, KXUSDJPY15M, KXGBPUSD15M, KXUSDCAD15M, KXAUDUSD15M, KXUSDMXN15M, KX2YRRATE15M, KX5YRRATE15M, KX10YRRATE15M, KX30YRRATE15M. Settled on Pyth prices. No fee for resting orders.
**Block 1:** closes Nov 20 - Dec 27 2026, every window, minute bid / ask / low / high (the lead comes from a sample of the same weeks, so block 1 alone proves little). **Block 2, the real exam:** Kalshi's archive before
Nov 20 2026, fetched only for a rule that passed block 1.
**Rules, one bet a window, 14 to 2 minutes left, held to the result:**
- **F1 patient (primary):** when the favourite's best bid is 80c to 97c and the spread is 5c or less, rest a buy at that bid for one minute. Filled only when a trade in the next minute printed at least 1c below it. Not filled:
  look again the next minute.
- **F2 pay the ask:** the first minute the favourite's ask is 80c to 97c, spread 3c or less; fee 0.07 p (1-p).
- Controls, shown only: the same two on the underdog's side; favourites of 55c to 79c; each series; 14-8 / 7-4 / 3-2 minutes left; currencies against Treasuries; a fill rule of "a trade at our price".
**Pass block 1:** gain above 0, one-sided p < 0.025 (whole days redrawn, all series of a day together). **Pass block 2:** gain above 0, p < 0.05. Then live paper with small size, because these markets are thin: contracts that traded
through us in that minute are counted, so the $ a month is what the book really held, at most 25 contracts a bet.
