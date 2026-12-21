# Order-flow lane: SYNTHETIC code test (numbers mean nothing)

Fake m1 / fp1 / bk1 files in the export layout, written and read back through the real loaders. Code test only.

Pre-registered: PREREG.md (commit 336b1732b). Variants counted: 33 (11 strategies x main + 2 neighbours). $ at $250 risk a trade, costs in ($1.90 a micro + 1 tick every fill). 2021-25: n/a (no order flow exists). Run 20 s.

| id | strategy | trades | /wk | PF | net $ | $/mo | max DD | win % | OF-A net / PF | OF-B net / PF | placebo side / time | DSR | neighbours net | ES net | 50K pass % / days | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | DIV CVD divergence at a new session high/low | 53 | 4.42 | 0.31 | -7,370 | -2,579 | -7,461 | 18.9 | -3,693 / 0.25 | -3,677 / 0.37 | 0.7143 / 0.619 | 0.0 | $-8,744 / $-6,643 | $-6,972 | 0.0 / None | **FAIL**: OF-A net $-3,693 PF 0.25; OF-B net $-3,677 PF 0.37; 2026H1 net $-3,122 PF 0.15; 2026Jul1-Oct16 net $-4,248 PF 0.4; placebo side p 0.7143 / time p 0.619; DSR 0.0; ES net $-6,972; neighbour net <= 0 (10: $-8,744, 20: $-6,643); month share None; 4.42 trades/week |
| S02 | ABS absorption at the session extreme | 0 | 0.0 | 0.0 | 0 | 0 | 0 | 0.0 | 0 / 0.0 | 0 / 0.0 | 1.0 / 1.0 | None | $-250 / $0 | $0 | None / None | **FAIL**: OF-A net $0 PF 0.0; OF-B net $0 PF 0.0; 2026H1 net $0 PF 0.0; 2026Jul1-Oct16 net $0 PF 0.0; placebo side p 1.0 / time p 1.0; DSR None; ES net $0; neighbour net <= 0 (1.5: $-250, 2.5: $0); month share None; 0.0 trades/week |
| S03 | STK stacked imbalances 3x300% continuation | 60 | 5.0 | 0.79 | -2,137 | -748 | -3,803 | 33.3 | -1,131 / 0.77 | -1,006 / 0.8 | 0.0952 / 0.0476 | 0.002 | $-4,860 / $-299 | $-4,023 | 0.0 / None | **FAIL**: OF-A net $-1,131 PF 0.77; OF-B net $-1,006 PF 0.8; 2026H1 net $-1,015 PF 0.73; 2026Jul1-Oct16 net $-1,122 PF 0.82; placebo side p 0.0952 / time p 0.0476; DSR 0.002; ES net $-4,023; neighbour net <= 0 (2.5: $-4,860, 3.5: $-299); month share None; 5.0 trades/week |
| S04 | EXH exhaustion print / finished auction | 57 | 4.75 | 0.28 | -8,660 | -3,031 | -8,660 | 15.8 | -4,074 / 0.31 | -4,587 / 0.24 | 0.9524 / 0.9048 | 0.0 | $-5,938 / $-7,266 | $-2,047 | 0.0 / None | **FAIL**: OF-A net $-4,074 PF 0.31; OF-B net $-4,587 PF 0.24; 2026H1 net $-3,515 PF 0.25; 2026Jul1-Oct16 net $-5,145 PF 0.29; placebo side p 0.9524 / time p 0.9048; DSR 0.0; ES net $-2,047; neighbour net <= 0 (6: $-5,938, 12: $-7,266); month share None; 4.75 trades/week |
| S05 | CVDC CVD confirms the breakout | 23 | 1.92 | 0.74 | -1,020 | -357 | -2,432 | 30.4 | 848 / 1.73 | -1,868 / 0.31 | 0.4762 / 0.1905 | 0.0037 | $-885 / $-989 | $-1,082 | 0.0 / None | **FAIL**: OF-B net $-1,868 PF 0.31; 2026Jul1-Oct16 net $-1,921 PF 0.4; placebo side p 0.4762 / time p 0.1905; DSR 0.0037; ES net $-1,082; neighbour net <= 0 (0.15: $-885, 0.35: $-989); month share None; 1.92 trades/week |
| S06 | OFI order-flow imbalance burst (book) | 58 | 4.83 | 0.34 | -4,232 | -1,481 | -4,269 | 29.3 | -1,117 / 0.59 | -3,115 / 0.16 | 0.381 / 0.1429 | 0.0 | $-4,632 / $-4,141 | $-5,701 | 0.0 / None | **FAIL**: OF-A net $-1,117 PF 0.59; OF-B net $-3,115 PF 0.16; 2026H1 net $-1,525 PF 0.35; 2026Jul1-Oct16 net $-2,707 PF 0.34; placebo side p 0.381 / time p 0.1429; DSR 0.0; ES net $-5,701; neighbour net <= 0 (1.5: $-4,632, 2.5: $-4,141); month share None; 4.83 trades/week |
| S07 | BKI 5-level book imbalance before a move | 13 | 1.08 | 0.96 | -83 | -29 | -767 | 38.5 | 313 / 1.25 | -396 / 0.48 | 0.2381 / 0.1905 | 0.0155 | $-2,540 / $0 | $1,184 | None / None | **FAIL**: OF-B net $-396 PF 0.48; 2026Jul1-Oct16 net $-251 PF 0.75; placebo side p 0.2381 / time p 0.1905; DSR 0.0155; neighbour net <= 0 (0.2: $-2,540, 0.4: $0); month share None; 1.08 trades/week |
| S08 | PULL offers pulled at a breakout (DOM) | 25 | 2.08 | 1.7 | 2,014 | 705 | -991 | 48.0 | 1,018 / 1.72 | 997 / 1.67 | 0.0952 / 0.0476 | 0.1784 | $112 / $-622 | $-159 | 100.0 / 49 | **FAIL**: placebo side p 0.0952 / time p 0.0476; DSR 0.1784; ES net $-159; neighbour net <= 0 (1.5: $112, 2.5: $-622); month share 0.772 |
| S09 | WALL big resting order holds (iceberg/wall) | 0 | 0.0 | 0.0 | 0 | 0 | 0 | 0.0 | 0 / 0.0 | 0 / 0.0 | 1.0 / 1.0 | None | $0 / $0 | $0 | None / None | **FAIL**: OF-A net $0 PF 0.0; OF-B net $0 PF 0.0; 2026H1 net $0 PF 0.0; 2026Jul1-Oct16 net $0 PF 0.0; placebo side p 1.0 / time p 1.0; DSR None; ES net $0; neighbour net <= 0 (3.0: $0, 5.0: $0); month share None; 0.0 trades/week |
| S10 | BLK follow the big trades | 47 | 3.92 | 0.6 | -3,400 | -1,190 | -3,793 | 27.7 | -2,999 / 0.34 | -400 / 0.9 | 0.6667 / 0.381 | 0.0003 | $-5,485 / $-5,073 | $-3,668 | 0.0 / None | **FAIL**: OF-A net $-2,999 PF 0.34; OF-B net $-400 PF 0.9; 2026H1 net $-1,851 PF 0.39; 2026Jul1-Oct16 net $-1,548 PF 0.72; placebo side p 0.6667 / time p 0.381; DSR 0.0003; ES net $-3,668; neighbour net <= 0 (98.0: $-5,485, 99.5: $-5,073); month share None |
| S11 | IBOF failed IB break with trapped aggressors | 9 | 0.75 | 0.64 | -635 | -222 | -1,261 | 22.2 | -1,261 / 0.0 | 626 / 2.24 | 0.619 / 0.2857 | 0.0069 | $-129 / $-877 | $-58 | None / None | **FAIL**: OF-A net $-1,261 PF 0.0; 2026H1 net $-1,007 PF 0.0; placebo side p 0.619 / time p 0.2857; DSR 0.0069; ES net $-58; neighbour net <= 0 (3: $-129, 10: $-877); month share None; 0.75 trades/week |

H.PERIODS windows (only those with >= 20 order-flow days gate the verdict):

| id | 2026H1 | 2026Jul1-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|
| S01 | 22 d, 17 tr, $-3,122, PF 0.15 | 38 d, 36 tr, $-4,248, PF 0.4 | 0 d, 0 tr, $0, PF 0.0 |
| S02 | 22 d, 0 tr, $0, PF 0.0 | 38 d, 0 tr, $0, PF 0.0 | 0 d, 0 tr, $0, PF 0.0 |
| S03 | 22 d, 22 tr, $-1,015, PF 0.73 | 38 d, 38 tr, $-1,122, PF 0.82 | 0 d, 0 tr, $0, PF 0.0 |
| S04 | 22 d, 22 tr, $-3,515, PF 0.25 | 38 d, 35 tr, $-5,145, PF 0.29 | 0 d, 0 tr, $0, PF 0.0 |
| S05 | 22 d, 7 tr, $901, PF 2.28 | 38 d, 16 tr, $-1,921, PF 0.4 | 0 d, 0 tr, $0, PF 0.0 |
| S06 | 22 d, 22 tr, $-1,525, PF 0.35 | 38 d, 36 tr, $-2,707, PF 0.34 | 0 d, 0 tr, $0, PF 0.0 |
| S07 | 22 d, 7 tr, $168, PF 1.17 | 38 d, 6 tr, $-251, PF 0.75 | 0 d, 0 tr, $0, PF 0.0 |
| S08 | 22 d, 9 tr, $656, PF 1.69 | 38 d, 16 tr, $1,358, PF 1.7 | 0 d, 0 tr, $0, PF 0.0 |
| S09 | 22 d, 0 tr, $0, PF 0.0 | 38 d, 0 tr, $0, PF 0.0 | 0 d, 0 tr, $0, PF 0.0 |
| S10 | 22 d, 15 tr, $-1,851, PF 0.39 | 38 d, 32 tr, $-1,548, PF 0.72 | 0 d, 0 tr, $0, PF 0.0 |
| S11 | 22 d, 4 tr, $-1,007, PF 0.0 | 38 d, 5 tr, $372, PF 1.49 | 0 d, 0 tr, $0, PF 0.0 |
