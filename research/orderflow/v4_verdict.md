# Order flow v4: seven more tick features - the verdict

Rules frozen first: `DESIGN_v4.md`. Built by `python -X utf8 research/orderflow/of_v4.py`. Research only, paper.

**Days:** 6 real NQ tick days 2026-12-03 .. 2026-12-10 (halves split after 2026-12-07). Lane A candidates resolved: 17. LIT replay trades in these days: 2 (bars to 2026-12-10). Holm over 0 tests that reached their floor.

**v4 on 6 real tick days (2026-12-03..2026-12-10): 0 of 21 tests CANDIDATE; 0 reached their floor (Holm over those).**

## (b) Filter on lane A (level fade; outcome R, $ at 1 micro, costs in)

| feature | with read | kept | kept $ | skipped $ | gain R | halves | p | p adj | verdict |
|---|---|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 17 | 0 | $+0 | $-2,017 | None | [None, None] | None | None | TOO FEW (17 of 40) |
| V2 Delta divergence at the extreme | 4 | 14 | $-1,955 | $-62 | -0.944 | [-3.005, 0.1] | 0.7387 | None | TOO FEW (4 of 40) |
| V3 Absorption strength (volume vs range) | 17 | 2 | $-255 | $-1,762 | -0.255 | [None, -0.101] | 0.8614 | None | TOO FEW (17 of 40) |
| V4 Large-lot prints | 17 | 8 | $-954 | $-1,063 | 0.475 | [0.752, 0.199] | 0.0248 | None | TOO FEW (17 of 40) |
| V5 Delta slope into entry | 17 | 9 | $-1,386 | $-631 | -0.286 | [-0.75, 0.134] | 0.5445 | None | TOO FEW (17 of 40) |
| V6 VWAP location | 17 | 13 | $-1,274 | $-743 | 0.032 | [0.498, -0.265] | 0.771 | None | TOO FEW (17 of 40) |
| V7 First-15-minute delta | 17 | 7 | $-950 | $-1,067 | -0.378 | [-0.749, -0.13] | 0.8438 | None | TOO FEW (17 of 40) |

Inside lane A's TAKEN (absorbed) trades only - information, no p (on top of the absorption gate):

| feature | kept | kept $ | skipped $ | gain R | halves |
|---|---|---|---|---|---|
| V1 Stacked imbalances | 0 of 5 | $+0 | $-800 | None | [None, None] |
| V2 Delta divergence at the extreme | 5 of 5 | $-800 | $+0 | None | [None, None] |
| V3 Absorption strength (volume vs range) | 2 of 5 | $-255 | $-545 | -0.135 | [None, -0.397] |
| V4 Large-lot prints | 3 of 5 | $-545 | $-255 | 0.135 | [None, 0.397] |
| V5 Delta slope into entry | 2 of 5 | $-385 | $-416 | 0.199 | [0.0, 0.397] |
| V6 VWAP location | 4 of 5 | $-591 | $-210 | -0.396 | [None, -0.397] |
| V7 First-15-minute delta | 2 of 5 | $-335 | $-465 | -0.129 | [None, None] |

Lane A, every candidate as if taken: $-2,017 at 1 micro.

## (a) Filter on LIT (Zlarior's replay trades, $ at LIT's own size)

| feature | with read | kept | all $ | kept $ | gain $ | p | verdict |
|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 2 | 0 | $-619 | $+0 | None | None | TOO FEW (2 of 20) |
| V2 Delta divergence at the extreme | 2 | 2 | $-619 | $-619 | None | None | TOO FEW (2 of 20) |
| V3 Absorption strength (volume vs range) | 2 | 0 | $-619 | $+0 | None | None | TOO FEW (2 of 20) |
| V4 Large-lot prints | 2 | 2 | $-619 | $-619 | None | None | TOO FEW (2 of 20) |
| V5 Delta slope into entry | 2 | 2 | $-619 | $-619 | None | None | TOO FEW (2 of 20) |
| V6 VWAP location | 2 | 2 | $-619 | $-619 | None | None | TOO FEW (2 of 20) |
| V7 First-15-minute delta | 0 | 2 | $-619 | $-619 | None | None | TOO FEW (0 of 20) |

## (c) Standalone 30-minute signal (1 micro, 2 ticks + $1.40 costs)

| feature | trades | /week | net $ | $/month | mean $ | won | PF | max DD | halves mean $ | p | p adj | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 32 | 26.7 | $-567 | $-1,986 | -17.73 | 50.0% | 0.72 | $1,039 | [-16.94, -18.34] | 0.7039 | None | TOO FEW (32 of 40) |
| V2 Delta divergence at the extreme | 29 | 24.2 | $+740 | $+2,591 | 25.53 | 51.7% | 1.59 | $412 | [26.53, 24.46] | 0.1806 | None | TOO FEW (29 of 40) |
| V3 Absorption strength (volume vs range) | 7 | 5.8 | $-173 | $-605 | -24.69 | 57.1% | 0.7 | $550 | [42.1, -51.4] | 0.5561 | None | TOO FEW (7 of 40) |
| V4 Large-lot prints | 0 | 0.0 | - | - | None | None% | None | - | [None, None] | None | None | TOO FEW (0 of 40) |
| V5 Delta slope into entry | 0 | 0.0 | - | - | None | None% | None | - | [None, None] | None | None | TOO FEW (0 of 40) |
| V6 VWAP location | 26 | 21.7 | $-1,025 | $-3,589 | -39.44 | 38.5% | 0.52 | $1,519 | [14.87, -113.49] | 0.83 | None | TOO FEW (26 of 40) |
| V7 First-15-minute delta | 6 | 5.0 | $-1,117 | $-3,909 | -186.15 | 16.7% | 0.16 | $1,117 | [-174.57, -197.73] | 0.9284 | None | TOO FEW (6 of 40) |

## Forward watch list (DESIGN_v4 addendum: W1 V7 in taken lane A, W2 V6 standalone, W3 V5 / W4 V3 lane A filters)

forward (6 days from 2026-11-27): W1 V7 TOO FEW, W2 V6 TOO FEW, W3 V5 TOO FEW, W4 V3 TOO FEW

## LEAD_WIRES: which features to log forward on the PC (engine/oflive.py; the lead wires, no engine change here)

1. **V2 Delta divergence at the extreme** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (running CVD + 12-bar extreme).
2. **V4 Large-lot prints** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (signed sum of big prints).
3. **V5 Delta slope into entry** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (3-bar delta sum).
4. **V6 VWAP location** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (running price x volume sum).
5. **V7 First-15-minute delta** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (one delta sum at 09:45).
6. **V1 Stacked imbalances** - candidate in: none; best raw p (lane A / standalone) None; cost medium (per-price buckets of one bar).
7. **V3 Absorption strength (volume vs range)** - candidate in: none; best raw p (lane A / standalone) None; cost medium (bar volume / range, 12-bar median).

Nothing here changes a bot. A CANDIDATE only earns forward logging; the strategy-proof protocol (both 2026 halves and 2021-25) cannot be met with tick days this short. The lead's wiring list: `LEAD_WIRES_v4.md`.
