# s-vix RESULT: 1 CG-1 pass (V5), but it is s-ibext again; 0 new VIX edges

PREREG 0e7ab6bb (committed before any run). 15 variants (5 main + 10 neighbours). $250 risk a trade, $1.90 + 1 tick every
fill, flat 15:55 ET (fits every MFFU account). Re-run: `python -X utf8 research/foundry/s-vix/run.py` (~1 min; same command on new data).
One bug fixed before the full run (rules untouched): VIX / VXN / VIX3M files miss different days, and a blank day inside a
rolling window blanked the VXN-VIX z, the VIX percentile and the VXN median for weeks; each series is now rolled on its own dates.

## Plain words
- **V5 (s-ibext sized by volatility) passes all six CG-1 rules, but that is s-ibext's pass, not a new edge.** At $250 risk the
  IB-mid stop is ~86 pts, so most trades are 1 micro (average 1.52); the VXN weight (0.52-1.46 on trade days) changes the micro
  count on only a few trades. Same 367 + 90 trades; net 2021-25 +$14,589 vs +$13,263 unscaled, 2026 +$6,178 vs +$6,308; MFFU
  odds the same as s-ibext (50K 30% vs 29.7%). Both neighbours are identical to the main for the same reason (no knife-edge
  test possible). Verdict: volatility sizing adds nothing to s-ibext at this size; keep s-ibext as is (its red team, row 20, decides).
- **V1-V4 (the actual VIX ideas) all FAIL CG-1.** Closest: V3 low-VIX ORB (placebo side 0.040, time 0.060, DSR 0.92, but
  Jul-Oct 2026 -$445 and ES -$181). VIX spikes (V1) are too rare (0 trades Jul-Oct 2026, 7 in FRESH lost -$1,832). The VXN-VIX
  regime (V2) made money 2022-25 and lost in 2026 (-$3,226). The term-structure relief (V4) loses everywhere.
- Same picture as every earlier VIX test: VIX tells how BIG a day will be, not which WAY it goes.

## Numbers ($250 risk; net $ 2021-25 / 2026 H1 / Jul1-Oct16 / FRESH Oct17-Dec17)
| id | rule | trades/wk | net $ by period | PF by period | $/mo all | max DD | placebo side / time | DSR n=1 | ES net | neighbours 2021-25 | best month | 50K / 25K pass | CG-1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V5 | s-ibext + VXN vol size | 1.7 | +14,589 / +2,303 / +207 / +3,879 | 1.46 / 1.51 / 1.06 / 7.15 | $338 | $1,977 | 0.003 / 0.003 | 1.00 | +$3,012 (155 tr) | +14,589 / +14,589 (identical) | 11% | 30% (40 d) / 37% (38 d) | PASS (= s-ibext) |
| V3 | VIX <= 20th pct of 1y -> 30-min ORB 2R | 1.2 | +3,820 / +1,839 / -445 / 0 tr | 1.18 / 4.13 / 0.86 / - | $84 | $1,943 | 0.040 / 0.060 | 0.92 | -$181 | +2,466 / +3,696 | 32% | 9% / 12% | FAIL |
| V1 | VIX +15% day -> NQ long next session | 0.2 | +1,594 / +2,423 / 0 tr / -1,832 | 1.28 / 17.1 / - / 0.21 | $35 | $2,484 | 0.36 / 0.16 | 0.77 | +$648 (16 tr) | +8,345 / +2,555 | 49% | 0% / 4% | FAIL |
| V2 | VXN-VIX z >= 1 -> opening-drive continuation | 0.95 | +5,774 / -2,469 / -1,874 / +1,117 | 1.25 / 0.75 / 0.12 / 1.25 | $41 | $7,837 | 0.73 / 0.27 | 0.64 | +$5,576 | +5,762 / -616 | 94% | 20% / 17% | FAIL |
| V4 | VIX/VIX3M drops >= 0.05 -> NQ long next session | 0.14 | -427 / -921 / -137 / +312 | 0.85 / 0.57 / 0.81 / 1.19 | -$19 | $2,298 | 0.74 / 0.71 | 0.33 | -$282 | -5,731 / +433 | - | 0% / 3% | FAIL |

V5 MFFU (s-funded's sim, 2000 paths, all-years pool): Builder 50K pass 30% in ~40 days, first payout 17% (~89 days);
25K pass 37% / 38 days, first payout 21%; Rapid 25K pass 24%; already-funded 25K first payout 62% in ~50 days ($103/mo to the owner).
2026-only pool: 50K 37%, 25K 53% in 28 days. Same as s-ibext's own run (50K 29.7%, 25K 35.7%, funded 61%).
Correlation with live LIT / ATLAS days: about 0 for every rule (|r| <= 0.03).
Old gate for reference: V5 WATCH (DSR with n=15 is 0.98, but its signal was picked from s-ibext's 315 cells: at n=330 it is
~0.81 like s-ibext); V1-V4 FAIL.

## Not to over-read
- V1's +10% neighbour looked better (2021-25 +$8,345 PF 1.79, 2026 +$1,144). Picking it now would be selection after seeing
  results; it is a note for forward paper at most, not a rule.
- VIX < 13 (absolute) had 0 days in 2021-22, 2025 and 2026, so it cannot be judged on recent data at all; V3 used the VIX's own
  1-year percentile instead (pre-registered).
