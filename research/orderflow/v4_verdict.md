# Order flow v4: seven more tick features - the verdict

Rules frozen first: `DESIGN_v4.md`. Built by `python -X utf8 research/orderflow/of_v4.py`. Research only, paper.

**Days:** 1 real NQ tick days 2026-12-02 .. 2026-12-02 (halves split after 2026-12-02). Lane A candidates resolved: 2. LIT replay trades in these days: 1 (bars to 2026-12-03). Holm over 0 tests that reached their floor.

**v4 on 1 real tick days (2026-12-02..2026-12-02): 0 of 21 tests CANDIDATE; 0 reached their floor (Holm over those).**

## (b) Filter on lane A (level fade; outcome R, $ at 1 micro, costs in)

| feature | with read | kept | kept $ | skipped $ | gain R | halves | p | p adj | verdict |
|---|---|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 2 | 0 | $+0 | $+119 | None | [None, None] | None | None | TOO FEW (2 of 40) |
| V2 Delta divergence at the extreme | 1 | 2 | $+119 | $+0 | None | [None, None] | None | None | TOO FEW (1 of 40) |
| V3 Absorption strength (volume vs range) | 2 | 1 | $-82 | $+201 | -3.006 | [-3.006, None] | 1.0 | None | TOO FEW (2 of 40) |
| V4 Large-lot prints | 2 | 1 | $+201 | $-82 | 3.006 | [3.006, None] | 0.5005 | None | TOO FEW (2 of 40) |
| V5 Delta slope into entry | 2 | 0 | $+0 | $+119 | None | [None, None] | None | None | TOO FEW (2 of 40) |
| V6 VWAP location | 2 | 2 | $+119 | $+0 | None | [None, None] | None | None | TOO FEW (2 of 40) |
| V7 First-15-minute delta | 2 | 1 | $+201 | $-82 | 3.006 | [3.006, None] | 0.5017 | None | TOO FEW (2 of 40) |

Inside lane A's TAKEN (absorbed) trades only - information, no p (on top of the absorption gate):

| feature | kept | kept $ | skipped $ | gain R | halves |
|---|---|---|---|---|---|
| V1 Stacked imbalances | 0 of 1 | $+0 | $-82 | None | [None, None] |
| V2 Delta divergence at the extreme | 1 of 1 | $-82 | $+0 | None | [None, None] |
| V3 Absorption strength (volume vs range) | 1 of 1 | $-82 | $+0 | None | [None, None] |
| V4 Large-lot prints | 0 of 1 | $+0 | $-82 | None | [None, None] |
| V5 Delta slope into entry | 0 of 1 | $+0 | $-82 | None | [None, None] |
| V6 VWAP location | 1 of 1 | $-82 | $+0 | None | [None, None] |
| V7 First-15-minute delta | 0 of 1 | $+0 | $-82 | None | [None, None] |

Lane A, every candidate as if taken: $+119 at 1 micro.

## (a) Filter on LIT (Zlarior's replay trades, $ at LIT's own size)

| feature | with read | kept | all $ | kept $ | gain $ | p | verdict |
|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 1 | 0 | $-4 | $+0 | None | None | TOO FEW (1 of 20) |
| V2 Delta divergence at the extreme | 1 | 0 | $-4 | $+0 | None | None | TOO FEW (1 of 20) |
| V3 Absorption strength (volume vs range) | 1 | 0 | $-4 | $+0 | None | None | TOO FEW (1 of 20) |
| V4 Large-lot prints | 1 | 0 | $-4 | $+0 | None | None | TOO FEW (1 of 20) |
| V5 Delta slope into entry | 1 | 1 | $-4 | $-4 | None | None | TOO FEW (1 of 20) |
| V6 VWAP location | 1 | 1 | $-4 | $-4 | None | None | TOO FEW (1 of 20) |
| V7 First-15-minute delta | 0 | 1 | $-4 | $-4 | None | None | TOO FEW (0 of 20) |

## (c) Standalone 30-minute signal (1 micro, 2 ticks + $1.40 costs)

| feature | trades | /week | net $ | $/month | mean $ | won | PF | max DD | halves mean $ | p | p adj | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 Stacked imbalances | 7 | 35.0 | $-672 | $-14,118 | -96.04 | 14.3% | 0.05 | $672 | [-96.04, None] | 0.9768 | None | TOO FEW (7 of 40) |
| V2 Delta divergence at the extreme | 5 | 25.0 | $+520 | $+10,910 | 103.9 | 60.0% | 5.0 | $117 | [103.9, None] | 0.2472 | None | TOO FEW (5 of 40) |
| V3 Absorption strength (volume vs range) | 1 | 5.0 | $+305 | $+6,407 | 305.1 | 100.0% | None | $0 | [305.1, None] | 0.5107 | None | TOO FEW (1 of 40) |
| V4 Large-lot prints | 0 | 0.0 | - | - | None | None% | None | - | [None, None] | None | None | TOO FEW (0 of 40) |
| V5 Delta slope into entry | 0 | 0.0 | - | - | None | None% | None | - | [None, None] | None | None | TOO FEW (0 of 40) |
| V6 VWAP location | 3 | 15.0 | $+518 | $+10,884 | 172.77 | 100.0% | None | $0 | [172.77, None] | 0.1236 | None | TOO FEW (3 of 40) |
| V7 First-15-minute delta | 1 | 5.0 | $+51 | $+1,063 | 50.6 | 100.0% | None | $0 | [50.6, None] | 0.5025 | None | TOO FEW (1 of 40) |

## Forward watch list (DESIGN_v4 addendum: W1 V7 in taken lane A, W2 V6 standalone, W3 V5 / W4 V3 lane A filters)

forward (1 days from 2026-11-27): W1 V7 TOO FEW, W2 V6 TOO FEW, W3 V5 TOO FEW, W4 V3 TOO FEW

## LEAD_WIRES: which features to log forward on the PC (engine/oflive.py; the lead wires, no engine change here)

1. **V2 Delta divergence at the extreme** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (running CVD + 12-bar extreme).
2. **V4 Large-lot prints** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (signed sum of big prints).
3. **V5 Delta slope into entry** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (3-bar delta sum).
4. **V6 VWAP location** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (running price x volume sum).
5. **V7 First-15-minute delta** - candidate in: none; best raw p (lane A / standalone) None; cost cheap (one delta sum at 09:45).
6. **V1 Stacked imbalances** - candidate in: none; best raw p (lane A / standalone) None; cost medium (per-price buckets of one bar).
7. **V3 Absorption strength (volume vs range)** - candidate in: none; best raw p (lane A / standalone) None; cost medium (bar volume / range, 12-bar median).

Nothing here changes a bot. A CANDIDATE only earns forward logging; the strategy-proof protocol (both 2026 halves and 2021-25) cannot be met with tick days this short. The lead's wiring list: `LEAD_WIRES_v4.md`.
