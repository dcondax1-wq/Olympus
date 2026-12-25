# d-fills PREREG (written before the first simulation run, Fri 2026-12-25 ~14:35 ET)

**Question:** what do our orders really cost, by entry type, size and minute, and what is that worth a month for LIT and ATLAS?
Before this file only the file format was looked at (how fills are recorded); no cost number has been computed.

**Data:** ticksstart MBO samples, front month only: NQU6 on Mon 2026-08-24, MNQZ6 on Mon 2026-11-09, 18:00-16:59 ET, exchange time.
Two days: mechanics, never proof of an edge. Raw or per-minute tables stay in the scratch folder.

**Book:** A adds, C removes, M replaces (same price and not larger = keeps its place in the queue, else goes to the back). F rows do not
change the book (the C or M that follows does). The book is read only at the end of an exchange event (flag 128). Only displayed orders count.
CME matches NQ / MNQ first come, first served.

**Orders simulated:** every minute, buy and sell. Arrival 0.25 s after the minute unless said otherwise. MNQ 1, 2, 5, 10, 20, 40 micros;
on the NQ day 1, 2, 4 minis (= 10, 20, 40 micros).
- *Market:* walks the displayed book. Cost = average fill vs the mid at arrival. 1 tick = $0.50 a micro.
- *Delay:* the same order arriving 0.25, 0.75, 2.75, 5, 15 s after the minute, vs the minute's first trade + 1 tick (what our tests assume).
- *Limit:* joins the back of the queue at the best price, or 1, 2, 4, 8, 20 ticks behind. Orders ahead leave only when they cancel or fill.
  We get what trades behind us or through us. Never filled just because price touched. Lives 15 minutes.
- *Limit, then market:* if not filled after 10, 30, 60, 300 s, cross the spread then. Cost vs the same mid at arrival, so misses are paid for.
- *Stop:* 8, 20, 40 pts from the mid, and 1 tick beyond the 30-minute high / low (when 8 pts or more away). Triggered by the first trade at or
  through it, filled by walking the book 0, 5, 50, 250 ms after the trigger. Slippage = fill vs stop price.
- *Target limit:* rests 20 and 40 pts away from its minute on: how often is it filled at the first touch, how long after it.

**After the fill:** mid 1, 5, 30, 60, 300 s later, signed our way.

**Main tests (two-sided, moving 30-minute blocks bootstrap, 2,000 draws, raw p reported):**
1-8. limit-then-market minus market, best price, 1 contract, timeouts 10 / 30 / 60 / 300 s, each day (8 tests).
9-10. the same for entries in the direction of the last 1-minute bar (how our bots enter), 60 s, each day (2 tests).
11-12. mid 60 s after a join-the-best limit fill differs from zero, each day (2 tests).
Everything else is description with ranges, no p-value.

**Money:** real trade lists `research/anatomy/trades_lit.json`, `trades_atlas.json` (2026 part), entry minute x measured cost of that time of day, at the
sizes the bots use. Costs shown both ways: the tests' $1.90 + 1 tick a fill, and measured. Prior result kept in view: a limit entry on ATLAS saved
the slippage but missed the runners (`research/foundry/s-fills`); random-minute orders cannot see that, so any limit saving here is an upper bound.

**Decision rule:** an entry type is "better" only if it wins on both days (p < 0.05 each) AND in the direction-of-the-bar version AND does not
contradict the bar-by-bar test on our own trades. Otherwise: keep market orders. No bot change comes out of this lane.
