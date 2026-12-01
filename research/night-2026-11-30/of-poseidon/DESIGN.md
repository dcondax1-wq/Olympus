# Lane of-poseidon: 6 new POSEIDON (order-flow lane A) variants - pre-registered 2026-12-01 BEFORE any variant was run

Paper research only. Nothing live, nothing in the repo, battery_results.json untouched. Code: `poseidon_lane.py` in this folder (was run.py; renamed only to avoid a module-name clash with monfix/run.py, no rule change).
Only the baseline reproduction (`probe.py`: monfix "after" rule, first-of-day book, E5 = 39 trades, PF 2.40, +$2,931 at
1 micro, exactly research/orderflow/oos) was run before this file was written. No variant number was looked at.

## Where POSEIDON stands (read before designing)
- Lane A = fade a known level (prior-day RTH high/low, Globex high/low, 09:30-10:00 opening-range high/low from 10:00) when a
  09:45-15:00 5m bar trades >= 1 tick through it and closes back inside AND the 8-tick footprint zone at the bar's extreme shows
  absorption (zone delta against the push >= 20% of zone volume). Stop 1 tick beyond the bar's extreme, 2R, flat 15:55, E5 entry.
- Real tick order flow exists ONLY for 2026-09-27..11-26 (53 files, 43 usable trading days). None for 2026 Jan-Jun, none for
  2021-25, and no new day reached the cloud since 11-26 (the "full-year OOS" in research/orderflow/oos never ran: 0 new days).
- In-sample: 39 first-of-day trades, 4.5/week, +0.51R, PF 2.40, +$2,931 at 1 micro, DD $542; older half +0.91R, newer +0.10R.
  Top 3 trades = +$2,025; without the top 5 it is -$153 (levels-2026-11-28). 12 of 39 trades used the market+18 fallback.
- Already tested on these same days (NOT repeated): exits 1R / 1.5R / 3R / nearest opposite level / absorption trail / 60-min
  time stop (v5 targets); LIT-armed same side, ATLAS EMA trend, wide-range, VIX, inside-open, vote (v5 combo); London / NY open
  09:30-10:30 / midday / PM / first-touch / any-touch windows (v5 sessions); delta, trapped, exhaustion, profile, new level types;
  OF1-OF6 battery; hard-flip EXIT on LIT/ATLAS (confluence C-c). Bar-only level fades (overnight H/L sweep fade, PDH/PDL sweep,
  Turtle Soup, failed-IB fade) are REJECTED on 2021-25 (TESTED_AND_REJECTED 2026-11-22 / ICT lab).

## The proof problem, said up front
The owner's rule (pick on 2026 Jan-Jun, check Jul-Nov AND 2021-25) cannot be run on real order flow: the absorption read needs
ticks and the ticks start 2026-09-27. Every number on the 43 tick days is on days that lane A was itself designed / looked at
on (look 1, stress test, v5 x8, confluence, of-filter). So **the best verdict this lane can give is WATCH**, never PASS.
To still get history where it is honest to get it, the variants whose rule does NOT need ticks (V2 HTF level, V4 VWAP target,
V5 scale-out, V6 first hour) are ALSO run on a bar-only twin of lane A (same levels / signal bar / stop / E5 on 5m, no absorption)
on 2026 H1, 2026 Jul-Nov and 2021-25 from data/NQ_5m.csv (TradingView NQ1!, futures). That answers "does this change help a
level fade in general", which is a necessary (not sufficient) condition.

## Baseline B0 (reference, not tested)
Lane A exactly as frozen (monfix "after" previous-day rule = engine/of_paper today), first absorbed signal of each day, E5:
limit at the swept level 5 min on 1m bars, market at minute 6 + 18 ticks against; stop 1 tick beyond the signal bar's extreme;
target 2R limit (needs 1 tick through); flat at 15:55 (close of the 15:59 1m bar). Path = data/NQ_1m.csv (offset 0, checked).
Costs: $1.90 round trip per micro; stop fills 2 ticks worse (or the gap open); market exits 2 ticks worse; a 1m bar touching
stop and target = stop. Re-simulated with the v5/targets simulator (imported, not copied) so every variant uses the same engine.

## Variants (6, frozen)
| id | idea (source) | exact rule |
|---|---|---|
| V1 DFLIP | absorption + delta-flip confirmation (Dalton / footprint practice: "absorption, then initiative the other way") | candidates = every absorbed lane A signal of the day in time order. Look at the next 2 closed 5m bars after the signal bar: the first with delta x d > 0 AND abs(delta) >= 0.10 x its volume AND it never traded at/through the stop confirms. Entry = market at the open of the next 1m bar after that bar closes + 1 tick against. Stop unchanged (signal bar extreme + 1 tick), target 2R of the filled risk, flat 15:55. No confirmation in 2 bars, or stop hit first = no trade, and the next absorbed signal of the day may still confirm. Book = first confirmed fill per day. |
| V2 HTF | entry only at a higher-timeframe liquidity level (LIT-style pools) | B0 book, but an absorbed signal counts only when its swept level is within tol of a same-side HTF level: prior ISO week high/low (all sessions), or a 1h fractal swing high (for a short) / low (for a long), k = 2 bars each side, fully confirmed before the signal bar opened, from the last 72 1h bars. tol = max(4 pts, 0.10 x ATR14 of 1h at the signal). First qualifying absorbed signal per day. |
| V3 ABSX | exit when the market absorbs OUR side at the profit extreme | B0 entries exactly. Target 4R limit (cap). After the fill bar, at the close of each 5m bar: if the bar's favorable-extreme zone (low zone for a short, high zone for a long) is absorbed against us by the lane's own test (short: zone dz < 0 and abs(dz) >= 0.20 vz at the low; long: dz > 0 and abs(dz) >= 0.20 vz at the high) AND that bar closes >= +0.5R open profit, exit at market at the next 1m open - 2 ticks. Stop unchanged. Flat 15:55. |
| V4 VWAP | mean-reversion target = RTH VWAP (pro "fade to value") | B0 entries. Target = RTH VWAP at the signal bar's close (sum typical price x volume / sum volume of 5m bars 09:30..signal bar, typical = (h+l+c)/3), limit 2 ticks in front of it. If that is < 1R from the fill or on the wrong side -> 2R. Stop unchanged. Flat 15:55. |
| V5 SCALE | scale out: half at 1R, rest at 3R with the stop to break-even | B0 entries. Half the position: 1R limit. The other half: 3R limit; once the 1R half fills, its stop moves to the fill price from the next 1m bar (stop-market, 2 ticks slip). R = average of the two halves; commission as for the whole position. Not possible at 1 micro, so $ only at the $250-risk size. |
| V6 NY1H | NY open only, the first RTH hour (asked for; lane A is already ~87% there) | B0 book, signal bars 09:45..10:25 only (first absorbed signal per day in that window). |

## Data, splits, metrics
- Tick days: the 43 usable trading days 2026-09-28..11-25 (Thanksgiving 11-26 skipped as in oos/run.py).
  Split A = 09-28..10-26, B = 10-27..11-25 (calendar halves; descriptive consistency, nothing is tuned on A).
- Bar twin (V2, V4, V5, V6 only): NQ_5m.csv, levels/signal/stop exactly as lane A minus absorption, first signal per day,
  E5 on 5m bars (the v5 simulator's 5m mode), spans 2021-01..2025-12, 2026-01..06, 2026-07..11-25. Its B0-twin is the reference.
- Per variant and span: trades, trades/week, win %, mean R (net), PF, net $ and $/month at $250 risk a trade (R x 250; the
  added-strategy size of a 25K) and at 1 micro, max DD $ (closed trades in exit order), paired change vs B0 on the same days.
- Cost stress: +1 tick on entry and +1 tick on every exit (R recomputed).
- Stats: V2 / V6 (filters) = label-shuffle placebo: draw the same count of trades at random from B0's book, p = share with mean R
  >= the variant's (10,000). V1, V3, V4, V5 (different entry or exit on the same days) = paired sign-flip of the per-day
  difference vs B0 (10,000). Holm over the 6. Day-block bootstrap P(mean R <= 0) descriptive.
- Eval (labelled crude, 43 days only): MFFU Builder 25K (target $1,500, EOD trailing $1,000) and 50K ($3,000 / $2,000), start on
  each day, $250 risk a trade in whole micros (1 micro minimum; a trade whose 1-micro risk > $250 is skipped), pass % / blow % /
  median days to pass.

## Pass bar (decided now)
- WATCH (best possible here): beats B0 in net $ at $250 risk in BOTH tick halves A and B, mean R > 0 in both, Holm p < 0.10,
  2-4 trades/week (or not above B0's rate), and survives +1 tick each side. For V2 / V4 / V5 / V6 ALSO: the bar twin beats its
  B0-twin in 2026 H1 AND Jul-Nov and does not lose $ vs B0-twin in 2021-25.
- PASS is impossible in this lane (no ticks in the pick span). Everything else = NO (logged with numbers).
