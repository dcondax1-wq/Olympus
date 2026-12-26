# s-entry (wave 12-26): can ATLAS get in better? PRE-REGISTERED, no variant run yet

Written after replaying only TODAY's entries (`s-atlas-native/native.py check`: book $19,000 / $21,326 / $4,884 / fresh $5,000).
Research only: engine/, server.py, live models, sizing and arming untouched. Nothing changes live.

## Already tried (not repeated)
Limit at the 5m open / signal price (1 to 15 min), marketable limits capped 4 / 8 / 12 ticks, fixed limits 8 / 16 ticks better, stop entry
+12 / +20 ticks, limit then market, the next 5m open for everybody, EMA +60 s: all rejected (TESTED_AND_REJECTED: atlasfill 11-26, edge2 11-21,
atlas-edge 11-20, s-fills 12-23). "Limit at the level" was one option of each member's original 2026 grid search, never judged on
these fixed signals in every period: marked RE-TEST. The rest below is new for ATLAS.

## Signals (fixed)
The 1,439 live-route member signals (`s-live-cg1/runs/atlas_NQ_1.0.json`, 2021-10 to 2026-12-22) plus, from the same generators, the swept
level, the CISD level, the VIX-band price. A signal is known at the close of its 5m bar. A variant may delay, reprice, split or skip
a signal; it never adds one. Book = three members, one position at a time, applied after the variant.

## Same for every variant
- Stop price unchanged: 1 tick past the sweep. Micros = max(1, floor($250 / (stop distance x $2))): size follows the stop. Stop distance must stay 6 to 80 pts.
- Target: EMA / MACD the same VIX-band price (still at least 1.5R away, banked at 8R from the new entry); S/R 2R from the new entry.
- Management as today: EMA breakeven +1.25 at 1R; MACD, S/R 15-minute check from the fill; flat 15:55. No new entry from 15:30.
- Stop or target traded before we are in = signal cancelled. A limit fills only on a trade 1 tick THROUGH it, at the limit. In the
  fill bar the stop counts, the target does not. Stop and target in one bar = stop.
- Costs: $1.90 a micro + 1 tick on every market fill. STRESS: market entries 8 ticks (median of the measured live fills), limits 0.
- Two engines: 5m bars (all years) and 1m bars (2026, every member). Today's entry is run in the same engine as the variant.

## Variants: 23
"Beyond" = in the trade's direction. R = today's stop distance. ATR = 5m ATR(14) at the signal bar.
| id | rule |
|---|---|
| M1 | 1m only: within 5 min a 1m close beyond the signal close, in at the next minute; else skip |
| M2 | 1m only: within 15 min a 1m close beyond the signal bar's extreme; else skip |
| M3 | 1m only: within 15 min a dip (1m candles against us), then a 1m close back beyond the open of that run (1m CISD); else skip |
| M4 | M3, but market after 15 min instead of skip |
| F1 | the next 5m bar closes beyond the signal close: in at the open after; else skip |
| F2 | within 3 bars a 5m close beyond the signal bar's extreme: in at the open after; else skip |
| L1 / L2 | limit at the swept level for 30 / 60 min (RE-TEST) |
| L3 | limit at the CISD level 30 min (S/R has none: swept level) (RE-TEST) |
| L4 / L5 | limit 0.25R / 0.5R better than the open for 30 min |
| S1 / S2 | second touch: within 60 / 120 min price touches the swept level again and a 5m bar closes back beyond level and its own open: in at the open after |
| S3 | S1 at the CISD level |
| C1 / C2 | only if the signal bar's body is at least 0.5 / 0.8 ATR |
| C3 | skip if the body is over 1.5 ATR (chase) |
| C4 | only if the bar closes in the best 25% of its range |
| C5 | body under 0.5 ATR: wait up to 3 bars for a 5m close beyond the signal close with body at least 0.5 ATR; else skip |
| E1 | split: half now, half on a limit 0.25R better (30 min) |
| E2 | half now, half at the next 5m open |
| E3 | thirds now, +5, +10 min |
| E4 | half now, half after a 5m close at least 0.5R in profit |
Splits: total micros as today, whole micros, first part gets the odd one (1 micro cannot split). Each part has the same stop price.

## Periods and verdict
2021-10..2025-12, 2026 H1, 2026 Jul 1-Oct 16 decide. Fresh Oct 17-Dec 22 is shown. ES (MES, 5m, from 2025-04) is shown.
PASS = more net $ than today in ALL three deciding periods on 5m bars, AND in both 2026 periods on 1m bars, AND still so at 8 ticks, AND a
paired day bootstrap (20,000 draws, one-sided, variant minus today) with Holm p < 0.05 over all 23. A pass then goes through the MFFU sim
(s-prop `sim_cell`): eval pass and first payout not worse. Skip rules also face 2,000 random skips of the same count per period.
**M1-M4 cannot pass**: 1-minute bars exist only for 2026, the period ATLAS was picked on. Best grade for them = LEAD (watch on paper).
The report says how big an effect 2026 could detect at all.
Failure = a dated line for TESTED_AND_REJECTED. No parameter is changed after a result; anything added later is labelled AFTER THE FACT.
