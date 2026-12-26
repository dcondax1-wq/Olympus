# s-search2: machine search over EVENT rules, with an ES gate (pre-registered Sat 2026-12-26 before any of these rules was scored)

**Question:** something happens at a level a trader can name (sweep, break, gap, fair price). Does any simple rule on it beat luck, keep working, AND earn on ES?
**Said first:** the first search (`../s-search`) already showed me 2025-04 to 2026-12. I know following the move paid there. So those months are "used once", and a walk-forward is a compulsory gate here.
Many single events below were rejected one by one before (`docs/TESTED_AND_REJECTED.md`); the new reason is the joint test, stops sized by the day's range (costs become small), and the two extra gates.

## Data, splits, money: as in s-search
SEARCH 2021-11-15 to 2025-03-31. CHECK 2025-04-14 to 2026-12-23 in three pieces (2025 Apr-Dec, 2026 Jan-Jun, 2026 Jul-Dec 23) on NQ, and all of ES. $250 a trade, size follows the stop, $1.90 a micro + 1 tick each fill, stop first,
entry at the next bar's open, first signal of the day in the window, one trade a day, flat by 15:55 ET. 100+ trades to be ranked.

## Rules: 69 events x 17 day contexts x 6 modes x 5 windows x 12 stop + exit pairs = **422,280**, all counted
- **8 ranges:** prior day, overnight (from 09:30), Asia 18:00-02:00 (from 02:00), London 02:00-08:00 (from 08:00), prior week, first 15 / 30 / 60 minutes after 09:30 (once complete).
  **5 events on each:** close breaks out (last close inside); break by more than 0.1 daily ATR; swept and reclaimed in one bar; closed outside in the last 6 bars and back inside; broke out in the last 12 bars, came back to touch the level and held.
- **7 fair prices:** prior 16:00 close, 18:00 open, 09:30 open, day VWAP, 09:30 VWAP, prior day's closing VWAP, middle of the prior day. **3 events:** close crosses; touch and hold; more than 0.3 daily ATR away.
- **Gap (09:30 open against prior close, over 0.1 and over 0.3 daily ATR), 4 events:** the gap; first-15-minute break with it; first-15-minute break against it; gap filled.
- **Contexts:** none; overnight range wide / narrow (20-day median); prior day range wide / narrow; with / against the 20-day trend; with / against day VWAP; with / against the prior day; with / against the 18:00 open;
  daily ATR above / below its 60-day median; 18:00 open inside / outside the prior day's range.
- **Modes:** follow / fade x both / long / short. **Windows (entry):** 02:00-08:00, 09:30-11:00, 11:00-13:30, 13:30-15:30, 09:30-15:30.
- **Stops:** 0.10 / 0.20 / 0.35 of the daily ATR; 1 tick past the last 6 bars' extreme. **Exits:** 1.5R, 3R, hold to 15:55.

## Gates (a survivor needs every one)
1. SPA (stationary bootstrap, block 5, 2,000 draws) p < 0.05 on SEARCH. Blocks 10 and 20 shown.
2. Shuffled market, 200 full re-runs (days swapped inside the quarter): p < 0.05.
3. Top 20 by t (correlation 0.7 or less between them): net > 0 and PF >= 1.15 in all three CHECK pieces, and shuffled-day placebo p < 0.05 / 20.
4. **ES gate:** net > 0 and PF >= 1.15 on ES, same rule, nothing changed.
5. **Walk-forward of the recipe:** top 20 re-picked on the past only, next half year traded, 9 half years from 2022-07: 7+ positive and pooled PF >= 1.15.
Base rates shown next to 3 and 4: how often random ranked rules clear them. The book of 20 and the results by event family are shown as description, not as survivors.
Two searches have now been run (710,208 rules in all); a survivor at p just under 0.05 would need to be read as one of two tries.

## Addendum, after gates 1, 3, 4, 5 were read (SPA p 0.98; 0 of 20 pass; walk-forward 6 of 9), before the numbers below
**D1 description, not a survivor test:** for each of the 5 range events (all 8 ranges pooled) and 3 fair-price events, the average of every ranked "both sides" rule on "any day": trade WITH the event's sign against trade AGAINST it,
after costs, on SEARCH, NQ CHECK and ES, with a 90% block-bootstrap range. "Swept and reclaimed" with = buy a reclaimed low, sell a reclaimed high (the LIT idea in its plainest form, without LIT's other conditions).
