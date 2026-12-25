# d-nqbook: written before any outcome was measured (Fri 2026-12-25)

**Question.** How does the NQ order book really work on one real day, and does anything in it last long enough to pay after costs?
**Data.** NQU6 only (front month), Mon 2026-08-24 session (Sun 18:00 to Mon 17:00 ET), every order, exchange time (`ts_event`).
Main window: US day 09:30-16:00 ET ("RTH"). The rest of the session is reported next to it, never mixed in.
**Seen before writing this:** column format, counts of row types, how fills are followed by cancels / modifies, and the spread of order-id age.
No price path, no return, no signal.
**One day proves no edge.** Every signal number below describes 2026-08-24. The best grade a signal can get here is C (or D when it fails even on
its own day). Mechanics (how fills, ids, refills work) may be B.

## Book rules
- A adds, M replaces price / size, C takes size off. F (fill) and T (print) do NOT change the book: the C or M that follows does.
- State "before" a trade = the book before the first record of that exchange event. Features at t use records with ts_event <= t only.
- Checks: (1) each print vs the rebuilt best price (first print of the event = best price; next prints = next levels), (2) every filled order exists,
  at that price, with that size, (3) fills come first-in first-out, (4) the book is never crossed at the end of an event, (5) our own 5m bars in `data/`.

## Definitions (fixed now)
- **Aggressor order**: all prints of one aggressor id in one event.
- **Triggered stop (inferred)**: aggressor id that is not resting in the book and is more than 1,000 ids older than the newest id seen. Validation: buy
  stops must fire at fresh highs far more often than other buys do.
- **Iceberg**: one order id whose fills exceed the size it showed (refill of the same id at the same price after a full fill).
- **Large**: 10+ contracts (aggressor), 20+ contracts (resting order shown).
- **20-point move**: first time |mid(t) - mid(t-60s)| >= 20; then 5 minutes of silence before the next. Start = the extreme inside those 60 s.
- **Hidden selection trap**: the start of a move is only known afterwards, so "before" pictures describe. The fair question is asked at the 8-point mark:
  of all moves that reached 8 points in 60 s, what is different at that moment in those that go on to 20 before giving 8 back?
- **Absorption, level form**: aggressive volume at one best price, counted while that price stays best; at the moment it passes V, does price first go
  4 points through or 4 points back? V = 20 and 50 contracts.
- **Absorption, zone form**: net aggressive volume of the last 60 s in its top tenth (trailing 30 min) while price moved 0 or against it.
- **Stop burst**: 10+ contracts of triggered stops on one side within 1 s; 60 s silence after.

## Costs, in NQ points on micros ($2 a point)
Brief: $1.90 + 1 tick each fill = 1.45 points round trip against the mid. Measured: buy the ask, sell the bid of the real book + 0.95. Both shown.
Entry 1 second after the signal (our speed); 0 s is shown for reference only.

## Tests (48 raw p values, all reported)
Signals on a 1-second grid, RTH, strongest tenth each side (cut from the trailing 30 minutes only), move in the signal's direction from t+1s:
1 queue imbalance at the best price; 2 ten-level depth imbalance; 3 order flow imbalance 10 s (Cont); 4 signed trades 1 s; 5 signed trades 10 s;
6 signed trades 60 s; 7 signed large aggressors 10 s; 8 signed stops 10 s; 9 net cancels 10 s (bids pulled minus asks pulled, near 10 levels, sign:
against the pulled side); 10 iceberg refills 60 s (sign: with the iceberg).
- **T01-T30**: those 10 at 5 s, 60 s, 300 s: gross move > 0? (net after costs shown beside). Curves at 1, 2, 5, 10, 30, 60, 120, 300, 600, 900 s are
  description.
- **T31-T38**: at the 8-point mark, 20 vs not: volume, net aggression, stop share, spread, near depth against the move, near depth behind it, time
  taken to do the 8 points, cancels against the move (rank test).
- **T39-T40**: after the 20-point trigger, continuation at 60 s and 300 s.
- **T41-T42**: level absorption V = 20, 50 (share that goes back, vs 50%). **T43-T44**: zone absorption, 60 s and 300 s.
- **T45-T46**: after a stop burst, 60 s and 300 s. **T47-T48**: after a 20+ contract resting order appears within 10 ticks of the best price, 60 s, 300 s.
p values: 5-minute block bootstrap (two-sided, 4,000 draws) for signal tests, permutation for rank tests, event sign-flip for events. Seed 1225.

## Description (no test)
By minute: depth, spread, order size, life, cancels. Life by distance and size. Icebergs. Price impact of flow at 1 s to 5 min. Cost to sweep N contracts.
Who ends a level: eaten or pulled. Round numbers. Stops: age, where they fire, fill vs trigger. Real resting fills: what price does next.
Anything looked at beyond this list is marked "after the fact" in RESULT.md.
