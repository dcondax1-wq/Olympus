# The heavy favourite in 15-minute currency and Treasury markets: FAILED (Mon 2026-12-28)

Every window Nov 20 - Dec 27 2026, 10 series, 19,267 windows (rules in PREREG.md, committed before the prices were fetched; tables in results_b1.json).

| Rule | bets | a contract | 90% range | paid / won |
|---|---|---|---|---|
| F1 rest at the favourite's bid, 80-97c, no fee | 14,367 | -1.42c | -1.99 to -0.83 | 87c / 85.5% |
| F2 pay the ask, 80-97c, with fee | 15,283 | -1.51c | -2.01 to -1.01 | 87c / 85.9% |

- Both halves lose (F1 -1.51c, -1.33c). The underdog's side loses more (-2.1c, -2.3c), so there is nothing to turn around. Treasuries alone are about 0 (-0.25c, -0.03c), no series is clearly above 0.
- Counting a fill whenever a trade printed at our price gives -0.18c (-0.73 to +0.37): break-even at the very best.
- The lead in `research/kalshi28-makermap` (+4.4c in the second half, 1 of 32 groups) was the luck of about 1,000 sampled trades. Block 2 (the archive before Nov 20) was not opened, as the rules say.

So after the map of 368,000 trades and this check: no kind of Kalshi market where simply waiting pays us.
