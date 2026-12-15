# Night 1215 "sessions": more GOOD trades from edges we already have. Pre-registration

Written 2026-12-14 ~22:45 ET BEFORE any variant number was computed. PAPER RESEARCH ONLY, nothing live changes.
Code `research/night-1215/sessions/sessions.py` -> `results.json`, verdict `RESULT.md`.

## What was already tested (not repeated)
- E3 2026-11-13: the SAME live LIT + 3 ATLAS members on ES1! (MES) and an NQ LIT "NY-only slot" as its own account. ES = other
  market, not other hours. Not repeated: everything here is NQ1! only.
- notime 2026-11-24 / freq-c 2026-12-11: LIT with NO window (18:00-15:30, still 1 a day) and ATLAS members at ANY time / all day
  (02:00-15:30). Rejected. Here: NOT "remove the window" but ONE extra, narrow session slot each, on top of the untouched live set.
- LIT Asia 18:00-02:00 as an extra slot (more-trades 2026-11-25, litasia 2026-12-02): rejected. V3 below is the narrower
  19:00-23:00 slot the lane asks for; it is a subset of a rejected idea and is flagged as such (it must clear the bar anyway).
- LIT 2 trades a day / 2nd trade after a stop / opposite side (more-trades, lit-more-entries): rejected. V1 / V2 are a 2nd trade
  only when the session quota allows it (London / NY-PM gets its own slot), not a free 2nd trade.
- Factory round 3 PM ideas (pm_eqh_run, pm_room_level_draw, pm_exhaustion_sweep): new stand-alone rules, not LIT / ATLAS logic.
- ATLAS MACD London (02:00-05:00) and EMA London (03:00-09:30) are ALREADY live; ATLAS S/R already sweeps the overnight levels
  09:30-12:00. So no ATLAS "London for MACD/EMA" and no ATLAS "ON sweep" variant: they would be the live set.

## Variants (7, fixed rules, nothing tuned; live parameters otherwise: live_model.json "lit", engine/second cfg)
LIT (each = live LIT on its own account, one position at a time, engine executor):
- **V1 LIT London slot**: per_session [[02:00-05:00], [05:00-15:30]] 1 each, max 2 a day (London trade no longer uses up the day).
- **V2 LIT NY-afternoon slot**: per_session [[02:00-13:30], [13:30-15:30]] 1 each, max 2 a day (entries stop 15:30 as live:
  flat 15:55; the lane's 15:45 end leaves < 10 min for a LIT limit + 1m CISD, so 15:30 is kept).
- **V3 LIT Asia 19:00-23:00 slot**: all_hours candidates, window [[19:00-23:00], [02:00-15:30]], per_session 1 each, max 2 a day.
- **V4 LIT overnight-high/low sweep at the NY open**: an extra trade (max 1 a day, own slot) from LIT candidates whose entry is
  09:30-11:00 ET, whose sweep extreme bar is at/after 09:30 and lies beyond the Globex overnight low (longs) / high (shorts) =
  the low / high of the trading day's bars 18:00-09:29; every other live LIT filter applies. Merged with the live LIT trades in
  time order, one position at a time (live trade wins a tie; an identical entry is not counted twice).
ATLAS (each = an extra stream with the member's live rules but ONLY the new window, own 1-a-day cap, merged with the live
ATLAS book in time order, one position at a time, live wins a tie):
- **V5 ATLAS S/R in London 02:00-05:00** (the only member not yet in London).
- **V6 ATLAS NY afternoon 13:30-15:45**: EMA + MACD + S/R each with window 13:30-15:45.
- **V7 ATLAS Asia 19:00-23:00**: MACD (its killzone supports the evening); EMA / S/R only if the engine produces evening trades
  (if 0 trades: reported as "engine cannot test", not as a result).

## Data, costs, size
NQ1! TradingView 5m (2021-11..) + 1m (2026), to the data end 2026-12-11. Costs in: LIT engine/costs.py inside the executor;
ATLAS backtest cost + the measured +4.9 ticks an entry (freq-c usd_m) in the main table. Each stream's own backtest size
(LIT on the Builder 50K, ATLAS on the 25K at x0.5 as freq-c).

## Spans and the bar (all must hold, per variant)
Spans: 2021-25 (2021-11-08..2025-12-31), 2026 H1 (Jan-Jun), 2026 H2 (Jul 1-Dec 11).
1. Combined (live + slot) net $ higher than live in 2026 H1 AND 2026 H2 AND 2021-25 not lower (LIT: H1 = pick, H2 = check;
   ATLAS: all three spans better).
2. The ADDED trades: PF > 1.0 in each span, and one-sided t-test of their mean $ over all spans, Holm over 7 at 0.05.
3. Combined trades/week <= 4 for LIT (2-4 rule); ATLAS reported.
4. Lead's ask: today's live set (LIT 50K + ATLAS 25K, $ summed by day) $/month higher AND max DD not more than 20% worse, in
   2026 H1 and H2 and 2021-25.
5. Eval: 30-day pass / fail % and median days to pass (freq-c evals: LIT Builder 50K, ATLAS Builder 25K at x0.5), not worse
   than live by more than 5 pts fail in any span.
PASS only if 1-5 all hold -> owner yes/no card. Otherwise REJECTED with the numbers.
