# Quoting both sides of Kalshi's 15-minute coin markets: FAILED (Mon 2026-12-28)

48 of 48 versions lose in both halves (302 real markets, Nov 20 - Dec 27 2026, every public trade; rules in PREREG.md, committed before any result; tables in results.json).

| Coin | markets | best version, second half | loss a contract, all versions |
|---|---|---|---|
| BTC | 75 | -$71 (-0.6c, 90% range -3.5 to +1.7) | -0.6c to -1.9c |
| ETH | 76 | -$403 (-5.0c) | -2.4c to -5.6c |
| SOL | 75 | -$84 (-1.3c) | -1.3c to -3.3c |
| XRP | 76 | -$423 (-5.0c) | -3.9c to -6.3c |

- Our own fair price was as good as the market's own middle price (error BTC 0.1712 against 0.1711): that is not enough. No version passed the first half, so there was nothing to take to the placebo.
- **Speed decides** (diag.py, added after, loosest fill rule, 1c quotes): BTC -1.42c a contract at 3 s, -0.63c at 1 s, -0.06c (-0.5 to +0.4) with no delay at all, which nobody has; ETH -2.01 / -1.13 / -0.71.
- One BTC and one SOL market of the 304 drawn could not be used (no result or trades from Kalshi).
- Not modelled: our place in the queue, our own effect on the price, cancels that arrive too late. All three would make it worse.

Do not retry with other widths or coins. Only a faster machine than ours, or a market with slow traders, changes the answer.
