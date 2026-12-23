# s-litfresh PREREG (written before any s-litfresh number was computed)

Question: why did live LIT (live_model.json, replay `tools/lit_final.run`) lose in FRESH Oct 17 - Dec 22 2026
(14 trades, -$1,907, PF 0.01) after H1 +$31,640 PF 4.56 and H2 Jul 1 - Oct 16 +$9,739 PF 2.82?
Research only: engine/, live_model*.json untouched; no orders.

Periods: H1 2026-01-01..06-30 | H2 07-01..10-16 | FRESH 10-17..12-22 | REF 2021-11..2025-12.

## Diagnostics (all four run, all reported)
1. Market at LIT's window 02:00-08:00 ET, per period: window range (pts, % of price), 5m ATR14 (pts, % of price),
   window range / RTH range, share of days the 02-08 high / low is the session (18:00-16:00) high / low,
   median ET minute of the 02-08 high and low, VIX / VXN mean, and for every raw LIT candidate (sweep + structure
   shift, before any filter) in 02:00-08:00: sweep depth (ATR), displacement (ATR), and "reverses" =
   price reaches entry + 2R before the stop (stop 1 tick beyond the sweep extreme, 5m bars, to 15:55 ET, stop first
   when both in one bar).
2. Filter funnel per period: raw window candidates -> depth 0.5 -> disp 0.8 -> inducement -> traded; for each filter
   the 2R-reverse rate of passing vs failing candidates (does the filter still separate?).
3. Data seam at Oct 16: 5m/1m bar grid (missing / duplicate bars per day), timestamps (open stamps), 1m coverage of
   FRESH days (LIT manages on 1m only when the day is fully covered), roll (NQZ26 -> NQH27 on 12-11, NinjaTrader),
   MNQ vs NQ wick bias, and every FRESH trade rebuilt independently from the 1m bars (entry fill, stop/target/BE touch
   order) + compared to what the live journal logged.
4. Bad luck: stationary block bootstrap of the H1+H2 per-session P&L (block 10 sessions, 20,000 draws, window = FRESH
   session count): P(net <= FRESH net), P(losers >= FRESH losers). Same with REF 2021-25 as the "normal" pool.

## Verdict rules (fixed now)
- DATA ISSUE if the rebuild changes the outcome of >= 3 FRESH trades, or a bar/coverage/roll defect sits on >= 3 trade days.
- BAD LUCK if the H1+H2 bootstrap P(net <= FRESH) >= 5% and no market feature moved outside the H1..H2 band.
- REGIME CHANGE if the raw-candidate 2R-reverse rate in FRESH is below both H1 and H2 by >= 10 points (two-sided
  test p < 0.05 vs H1+H2 pooled) and the window features moved.
- FILTER DECAY if a filter that separates in H1 and H2 (pass > fail reverse rate) stops separating in FRESH while the
  raw rate is steady.
More than one can hold; the report says which carry the most weight.

## Fix ideas
None tested before an addendum to this file is committed. Any fix is judged only by the LIT rule: pick on H1, check
on H2, both better than live (net and PF); FRESH and 2021-25 shown, never used to pick.

## Addendum A (committed after diagnostics 1-4, before any fix result)
Diagnostics showed the London window ~45% more volatile in FRESH than H1/H2. One fix family, 2 variants, no others:
- VS1.3 / VS1.5 "volatility-shock pause": no LIT setup on a trading day whose 20-day mean 02:00-08:00 ET range (prior
  days only) is >= 1.3 / 1.5 x its 120-day mean (prior days only). Applied via run_x skip_keys (engine untouched).
Pass = net $ and PF >= live in H1 AND in H2 (and not both equal). FRESH and 2021-25 reported, never used to pick.
