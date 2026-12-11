# freq-a: pre-registered design (written and committed BEFORE any result was looked at)

Goal (owner 2026-12-10): a NEW strategy that trades >= 5 times a week at any hour and passes an eval in 7-10 trading days,
proven on both 2026 halves AND 2021-25. Paper research only. Nothing here touches the bots or live config.

## What is different from TESTED_AND_REJECTED
Earlier ORB / drive / VWAP / sweep tests were RTH-only (NY 09:30 drives, ORB, RTH VWAP z, vwap_reclaim_am) or LIT's own
gated sweep at more hours. Here every family runs at ALL hours (Globex 18:00 -> 15:55), with structural stops (1 tick beyond
the extreme) and one simple fixed-R target, and the frequency floor (>= 5 trades/week) is part of the pick rule.

## Data, engine, costs
- NQ 5m continuous (data/NQ_5m.csv, back-adjusted, roll seams respected: no entry on the last bar before a seam, forced
  exit at a seam). 5m for every period so 2021-25 is the same engine (1m exists only for 2026: not used, stated).
- Higher timeframes built ONLY from 5m bars that are already closed (no look-ahead). ATR = 14-bar Wilder ATR on 5m.
- Signal at a 5m bar close -> market entry at the next bar open. Stop checked before target inside a bar; gaps fill at open.
- Costs: 1 tick slippage per fill (entry and exit) + $1.90 per micro round trip ("base"). Stress: 2.45 ticks per fill
  (= the measured +4.9 ticks per entry of research/aegis item 4, split over the round trip) reported for the pick.
- Hours: entries 18:05 - 15:30 ET (no entry 15:30-18:00); flat at 15:55 ET at the latest; max hold 4 h (time exit at open).
  One position at a time per variant.
- Size for the $ tables: risk $200 per trade (Builder 25K plan) -> micros = floor(200 / (stop_pts * $2)), min 1, max 20;
  a trade whose 1-micro risk is over $300 is skipped. 50K eval: risk $400, max 40 micros, skip if 1-micro risk > $600.

## Variants (12, fixed now)
S = sweep of a swing level at any hour (LIT-style, ungated)
- Levels: confirmed swing highs/lows (fractal, 2 bars each side) on 1h bars (S1h) or 15m bars (S15), built from closed 5m bars;
  a level is live from the moment its right-side bars close until first swept; max 48 h old.
- Short: a 5m bar trades >= 1 tick above a live swing high and CLOSES back below it -> short at next open; stop 1 tick above
  the bar high; target kR. Long mirrors. A level is used once.
- S1h-2R, S1h-3R, S15-2R, S15-3R (4)

D = session-open drive (Asia 20:00, London 03:00, NY 09:30; plus Globex 18:00 open)
- Drive range = the first 15 minutes (3 x 5m bars) of each session open. If |close - open| of those 15 min >= 0.5 x ATR(5m)
  x 3 (i.e. a strong 15-min move): D-cont = enter in the drive direction at the next open, stop 1 tick beyond the other side
  of the 15-min range, target 2R. D-fade = the opposite side, stop 1 tick beyond the drive extreme, target 2R.
- D-cont, D-fade (2)

B = N-bar range break (compression breakout) at any hour
- Range of the last N closed 5m bars; compression if range <= 2.5 x ATR(5m). A 5m CLOSE outside the range -> enter in the
  break direction; stop 1 tick beyond the range midpoint; target 2R. One trade per range (re-arms after N new bars).
- B12 (1 h range), B24 (2 h range) (2)

V = Globex-VWAP band reversion at any hour
- VWAP anchored at 18:00 ET (session), volume-weighted with 5m typical price; band = VWAP +- k x volume-weighted SD.
- After a 5m close OUTSIDE the band, the first 5m close back INSIDE -> fade toward VWAP; stop 1 tick beyond the extreme
  of the excursion; target = VWAP at the signal bar, but at least 1R (if VWAP < 1R away, target 1R). Not before 18:30.
- V2.0, V2.5 (2)

Only these 12 singles are eligible (total = 4 S + 4 more S? no: S has 4, D 2, B 2, V 2 = 10 named; plus S1h-1.5R and
V2.0-noMin1R (target = VWAP even if < 1R) = 12). Correction is done over 12.

## Pick rule (2026 Jan-Jun only)
Among the 12: trades/week >= 5 AND PF >= 1.10 on Jan-Jun 2026 at base costs; pick the highest $/month. If none qualifies:
REJECT the lane (report the nearest).

## Pass rule (the pick must pass ALL)
1. 2026 Jul-Dec 3: net > 0 and PF >= 1.15 at base costs.
2. 2021-10 .. 2025-12 (5m): net > 0 and PF >= 1.15; no more than 1 losing calendar year in 2022-2025.
3. Direction placebo (same times, random side, 200 runs) on Jul 2026-Dec 3 + 2021-25 combined: p < 0.05 / 12 = 0.0042
   is not reachable with 200 runs, so 1000 runs, Bonferroni threshold 0.0042.
4. Stress cost (2.45 ticks per fill): still net > 0 on Jul-Dec 3 and 2021-25.
5. Eval: Builder 25K ($1,500 target, $1,000 EOD trailing, open losses count via each trade's worst point, $600 daily pause)
   and 50K ($3,000 / $2,000 / $1,000) started on EVERY trading day of each period: median trading days to pass and pass %
   / fail % within 10 and 30 trading days. "7-10 day eval" = median pass <= 10 trading days AND pass% within 10 > fail%.
Any failure = REJECT, reported plainly. An in-sample (Jan-Jun) win alone is a rejection.

## Report
Every variant on all three periods: trades/week, win %, PF ($), net $, $/month, max DD $ (closed-trade), plus the eval table
for the pick (and for the best variant on each period, labelled as hindsight).
