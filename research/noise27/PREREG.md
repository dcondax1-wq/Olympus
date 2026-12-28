# The published noise-area day trade on NQ, run again with our real fill costs (fixed 2026-12-27 ~22:35 ET, before the run)

**Why this one:** Zarattini, Aziz & Barbon 2024 ("Beat the Market", SPY 2007-2024): when price leaves its normal range for that time of day, go with it and get out when it comes back.
Reason it can pay: funds and option dealers must buy as price rises and sell as it falls; the trade gives them that side late in the move. Our own look of 2026-10-26 found the paper's rule
positive in every span and set it aside only for prop-account reasons. Open questions: does it survive our REAL fills (about 8 ticks worse), and did it work after 2026-10-16, which that look never saw?

**Two rules, nothing tuned:** (P) the paper's rule exactly as coded then: `vm 1.0, 10:00 start, half-hour checks, trail at the band / VWAP at each check, no limit on re-entries`;
(J) the pick frozen on 2026-10-26: `vm 1.25, 10:00, first stop fixed, flat 15:55`. No other variant is run.
**Costs:** $1.90 a micro + entry worse by 1 / 4 / 8 ticks, stops worse by 1 / 2 / 4 ticks. The MIDDLE (4 in, 2 out) and the WORST (8 in, 4 out) are the judges.
**Size:** $250 risk a trade; also 1 micro always. **Spans:** each year, 2026 H1, 2026 Jul-Oct 16, FRESH Oct 19 - Dec 23 2026; ES from Apr 2025 as a second market.
**Alive means:** at 4 in / 2 out, rule P or J makes money in 2021-25 together, in H1, in Jul-Oct and in FRESH, and beats 200 random-entry twins (same days, same stop, same exits) with p < 0.05 over all.
Known weakness before running: ES lost in the 2026-12-17 look; about 3 in 4 trades lose.

**Addendum 1 (2026-12-27 ~22:36 ET, after the first table).** Attack plan, written before these runs: (a) 400 random-entry twins with the same days, sides, stops, exits and middle fills;
(b) all 36 neighbours (band 1.0 / 1.25 / 1.5, start 10:00 / 10:30, 1 / 2 / no limit a day, trail at checks / trail each bar / fixed) at middle fills, 1 micro: how many make money in each span (a check of the
neighbourhood, never a new pick); (c) ES with the smallest stop scaled to its price (the 10-point floor is an NQ number; 2.5 on ES), reported beside the first ES table, not instead of it;
(d) without the 5, 10 and 20 best trades; longs and shorts apart; (e) entry one 5-minute bar late.

**Addendum 2 (2026-12-27 ~22:38 ET), written before the run:** what rule P at 1 micro (middle fills, 4 in / 2 out) would do on the five accounts as they stand: 5,000 one-year paths each, 5-day blocks,
MFFU's end-of-day trailing floor with open losses counted, Rapid's 30% best-day rule in the eval, Builder's 50% best-day rule for payouts. Three markets: 2021-25, 2025-26, everything.
Beside it the same trades with their average taken out ("no edge"), so luck and edge can be told apart. No size is picked here: 1 micro only.

(Clock note: the times first written in this file were guesses that ran up to two hours fast; corrected 2026-12-27 22:40 ET. The order of the steps is right, and the git commit time is the proof.)
