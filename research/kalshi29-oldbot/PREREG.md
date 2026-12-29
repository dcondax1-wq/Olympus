# The old Kalshi bot's own strategies on weeks nobody has checked (fixed 2026-12-29, before any price of the test was read)

**Why:** owner 12-29 ~10:45 AM ET: "We used to have tons of strategies, go back to our old system and see if that would work." The old bot (cloud server, 10 books,
1,836 bets, Sep 23 - Nov 2 2026) ended -$62.82. Its rules are not in this repo; they are rebuilt here from its last 40 bets (`research/kalshi/feed_snapshot_2026-11-04.json`).

**New weeks:** hours and quarters that close from 2026-11-11 00:00 ET to 2026-12-28 24:00 ET. The November teams stopped at Nov 10. (Dec 28 lanes looked at 15-minute
Bitcoin and at resting orders in this span, with other rules; nobody ran these rules on it.)

| # | Book | Rule, as its real bets show it |
|---|---|---|
| L | Late favourite, Bitcoin hourly (182 bets, +$16.26) | KXBTCD. Look 9, 8, 7 and 6 minutes before the hour. First look where a side asks 97 or 98c: buy it. One bet an hour. Two sides at once: the higher middle price, then the higher volume |
| LE | The same on Ether (KXETHD): a second market, no choice made on it | same |
| F | 15-minute favourites (1,131 bets, -$88.77) | BTC, ETH, SOL, XRP, DOGE, BNB, HYPE, NEAR, ZEC. Look 9, 8, 7, 6 minutes before the end. First look where a side asks 95.5 to 97.2c: buy it. One bet a coin a quarter. Every second day of the span (even day of the month), to spare Kalshi's speed limit |
| FX | F without XRP (the stop list of November) | same |
| H | "Hourly BTC" (paper, 291 bets, +$30.32). Its price is not on file, only that it paid under 94.8c: closest guess | as L at 90 to 94c |

Not testable: combo, Value, Flip exit, Sniper, arb, arbx (4 to 159 bets, rules unknown, five of the six lost money). Gold 5 PM (3 bets) became the gold / silver clock (K8), which has its own record.

**Money:** pay the shown ask at the end of that minute (Kalshi's 1-minute quotes), 6 contracts, fee 0.07 x n x p x (1-p) x the series' own multiplier, rounded up to the cent, hold to the result.
**Check on the fills:** the same bet at the ask one minute later (skipped if it is over 99c).
**Judge (L is the one that counts):** ALIVE only if all hold: (1) profit per $1 above 0 with the low end of the 95% range above 0 (10,000 day-block resamples);
(2) both halves (Nov 11 - Dec 4, Dec 5 - 28) make money; (3) LE makes money too; (4) still above 0 one minute later. F, FX, H are reported the same way; five tries in all,
so a lone pass in F, FX or H counts only at the 99% range. ALIVE means a paper log, never real money by itself.
