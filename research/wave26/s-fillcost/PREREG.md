# s-fillcost (wave 12-26, third round): what do ATLAS's real fills cost, and can any of it be won back? PRE-REGISTERED, no run yet

Research only. No bot, size, order or account change. Only derived numbers are written (ticks, $), no raw fills and no account ids.

## Already tested, NOT repeated (docs/TESTED_AND_REJECTED.md, research writeups)
Limit at the signal price with a 1 / 2 / 5 / 15 min time-out (skip or market after) | limits 1-2, 8, 16 ticks better | market order capped 4 / 8 / 12 ticks past the open |
entering 1-30 min later | join the bid for 60 s on the real order book | fast send (already ON since Dec 15). Every limit-type entry lost money: the missed trades are the winners.
The goal already rests as a limit order: 0 of 298 goals were "touched but maybe not filled".

## Part A. Is "$300 a month" real? (a measurement, no pick)
s-truth's $300 = 7 extra ticks (8 instead of 1) on every entry. The 8 is a planning number from 10 signals.
- Fills: every live ATLAS fill in the public trades list, redone from scratch (two Dec 22 fills were filed under LIT in the old measurement and are ATLAS's).
- Fills of one signal are ONE event. y = a signal's mean ticks worse than the backtest price (first trade of the minute + 1 tick).
- Three estimates of the average, each with a 90% range from redrawing whole signals: (1) plain mean, (2) median, (3) drift-corrected: y regressed on how far that first minute
  went our way (x), then read at the average x of ALL 2026 ATLAS signals (1m bars). (3) is the headline: it removes the luck of which minutes happened to be filled.
  Weights: London + pre-NY against NY, by their share in all 2026 signals. (3) without the 2 huge NY minutes is shown beside it.
- $ a month = extra ticks x the $ a tick costs at $250 a trade (this script, 2021-25 and 2026). Also: how many more signals until +-3 ticks is known.
- By part: entry | stop | goal | time of day | lane order. Exit prices are only in the list for some trades: count and say so.

## Part B. New ways to win some back: 6 variants
Base = today's market entry at 8 ticks (1m bars in 2026, 5m bars in 2021-25), $250 a trade, $1.90 a micro, 1 tick on stops, one position at a time.
- G2, G4, G8: goal 2 / 4 / 8 ticks nearer (in front of the crowd at the level). Entry as today, 8 ticks.
- S4, S8, S12: buy stop 4 / 8 / 12 ticks past the open, valid 5 minutes, else no trade; filled 3 ticks past its trigger. S12 is the old "paper lead" (edge2 A3), now also on
  weeks nobody had seen then (Nov 21 - Dec 22). A stop or goal inside the fill bar counts as stopped first.
- **PASS** = more $ than the base in 2021-25 AND Jan-Jun AND Jul-Dec 22 2026, AND Holm p < 0.05 over 6 (day bootstrap, all periods), AND still ahead in all three when the
  base only pays 4 ticks. Otherwise NO. Report trades a week, PF, net, $/month, max drawdown, the skipped trades' worth.
