# Does the risk rule change the LIT result? (written 12-29 ~4:35 PM ET, before any reading)

**Why.** Owner 12-29 ~4:15 PM ET: "You keep risking $250 a trade. Does Lit say to do that every time?" No source says it: $250 was our own yardstick. The one public LIT tool that prints numbers uses 1% of the account a trade (0.5% in its own live paper run), at least 2R, and closes in three parts, 50 / 30 / 20.
**Trades.** Exactly the trades of `taught.py` V1 (as taught), V2 (enter at the break), V3 (with the trap check). No entry changes. Same file, same costs, same spans.

| Plan | Risk or exit |
|---|---|
| P0 | $250 every trade, all at the target (must repeat `results.json` to the dollar) |
| P1 | always 1 micro |
| P2 | 1% of the balance, starting at $25,000, growing and shrinking with it |
| P3 | 0.5% of the balance, same start |
| P4 | by quality: $125 with neither the trap check nor the 4-hour direction, $250 with one, $500 with both |
| P5 | $250, stop to entry once price is 1R ahead |
| P6 | $250, closed in parts: 50% at 1R (then stop to entry), 30% at 2R, 20% at the target (the split is the tool's, the levels are my plain choice) |
| P7 | $250, everything closed at 2R |

Inside one minute the stop always counts first, and a moved stop works from the next minute. Parts may be fractions of a micro. A trade that ends sooner does not open room for a new one.
**PASS** needs money in all three spans and luck below 0.05 / 30 = 0.0017 (6 versions + 24 lines here). One reading. A line that only looks better is NOT PROVEN.
