# Order-flow lane: IN-SAMPLE SMOKE on the cloud's 5-minute days (never a verdict)

The cloud's real order-flow days are 5-MINUTE summaries (data/pc_days, 2026-07-23..12-11), already seen by earlier lanes. Same rules on 5-minute rows (minute windows -> bar counts); book strategies S06-S09 cannot run; no ES. This proves the code on real flow; it is NOT the pre-registered test and NOT a verdict.

Pre-registered: PREREG.md (commit 336b1732b). Variants counted: 33 (11 strategies x main + 2 neighbours). $ at $250 risk a trade, costs in ($1.90 a micro + 1 tick every fill). 2021-25: n/a (no order flow exists). Run 11 s.

| id | strategy | trades | /wk | PF | net $ | $/mo | max DD | win % | OF-A net / PF | OF-B net / PF | placebo side / time | DSR | neighbours net | ES net | 50K pass % / days | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S01 | DIV CVD divergence at a new session high/low | 53 | 2.98 | 0.54 | -4,325 | -1,020 | -5,577 | 22.6 | -1,244 / 0.67 | -3,081 / 0.46 | 0.602 / 0.7015 | 0.0001 | $-3,629 / $-6,029 | n/a | 0.0 / None | **FAIL**: OF-A net $-1,244 PF 0.67; OF-B net $-3,081 PF 0.46; 2026Jul1-Oct16 net $-1,899 PF 0.67; FRESH net $-2,426 PF 0.35; placebo side p 0.602 / time p 0.7015; DSR 0.0001; ES not recorded; neighbour net <= 0 (10: $-3,629, 20: $-6,029); month share None |
| S02 | ABS absorption at the session extreme | 0 | 0.0 | 0.0 | 0 | 0 | 0 | 0.0 | 0 / 0.0 | 0 / 0.0 | 1.0 / 1.0 | None | $0 / $0 | n/a | None / None | **FAIL**: OF-A net $0 PF 0.0; OF-B net $0 PF 0.0; 2026Jul1-Oct16 net $0 PF 0.0; FRESH net $0 PF 0.0; placebo side p 1.0 / time p 1.0; DSR None; ES not recorded; neighbour net <= 0 (1.5: $0, 2.5: $0); month share None; 0.0 trades/week |
| S03 | STK stacked imbalances 3x300% continuation | 89 | 5.0 | 1.1 | 1,220 | 288 | -2,196 | 36.0 | 1,250 / 1.23 | -30 / 1.0 | 0.1294 / 0.209 | 0.0435 | $-985 / $-1,854 | n/a | 0.0 / None | **FAIL**: OF-B net $-30 PF 1.0; FRESH net $-379 PF 0.92; placebo side p 0.1294 / time p 0.209; DSR 0.0435; ES not recorded; neighbour net <= 0 (2.5: $-985, 3.5: $-1,854); month share 1.706; 5.0 trades/week |
| S04 | EXH exhaustion print / finished auction | 76 | 4.27 | 0.52 | -6,385 | -1,507 | -7,194 | 25.0 | -2,098 / 0.64 | -4,288 / 0.43 | 0.4478 / 0.6318 | 0.0 | $-5,712 / $-6,385 | n/a | 0.0 / None | **FAIL**: OF-A net $-2,098 PF 0.64; OF-B net $-4,288 PF 0.43; 2026Jul1-Oct16 net $-1,686 PF 0.79; FRESH net $-4,699 PF 0.13; placebo side p 0.4478 / time p 0.6318; DSR 0.0; ES not recorded; neighbour net <= 0 (6: $-5,712, 12: $-6,385); month share None; 4.27 trades/week |
| S05 | CVDC CVD confirms the breakout | 44 | 2.47 | 1.07 | 384 | 91 | -1,478 | 36.4 | -361 / 0.89 | 745 / 1.35 | 0.3284 / 0.4328 | 0.0276 | $936 / $757 | n/a | None / None | **FAIL**: OF-A net $-361 PF 0.89; 2026Jul1-Oct16 net $-188 PF 0.96; placebo side p 0.3284 / time p 0.4328; DSR 0.0276; ES not recorded; month share 3.278 |
| S06 | OFI order-flow imbalance burst (book) | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not run (not run: needs the order book (bk1), none in this data) |
| S07 | BKI 5-level book imbalance before a move | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not run (not run: needs the order book (bk1), none in this data) |
| S08 | PULL offers pulled at a breakout (DOM) | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not run (not run: needs the order book (bk1), none in this data) |
| S09 | WALL big resting order holds (iceberg/wall) | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not run (not run: needs the order book (bk1), none in this data) |
| S10 | BLK follow the big trades | 16 | 0.9 | 0.68 | -767 | -181 | -1,445 | 25.0 | -622 / 0.0 | -145 / 0.92 | 0.5871 / 0.7711 | 0.0041 | $-611 / $-378 | n/a | None / None | **FAIL**: OF-A net $-622 PF 0.0; OF-B net $-145 PF 0.92; 2026Jul1-Oct16 net $-1,445 PF 0.0; placebo side p 0.5871 / time p 0.7711; DSR 0.0041; ES not recorded; neighbour net <= 0 (98.0: $-611, 99.5: $-378); month share None; 0.9 trades/week |
| S11 | IBOF failed IB break with trapped aggressors | 12 | 0.67 | 0.82 | -250 | -59 | -633 | 41.7 | -57 / 0.92 | -193 / 0.69 | 0.3881 / 0.5821 | 0.0085 | $0 / $-219 | n/a | None / None | **FAIL**: OF-A net $-57 PF 0.92; OF-B net $-193 PF 0.69; 2026Jul1-Oct16 net $139 PF 1.14; FRESH net $-390 PF 0.0; placebo side p 0.3881 / time p 0.5821; DSR 0.0085; ES not recorded; neighbour net <= 0 (3: $0, 10: $-219); month share None; 0.67 trades/week |

H.PERIODS windows (only those with >= 20 order-flow days gate the verdict):

| id | 2026H1 | 2026Jul1-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|
| S01 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 34 tr, $-1,899, PF 0.67 | 28 d, 19 tr, $-2,426, PF 0.35 |
| S02 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 0 tr, $0, PF 0.0 | 28 d, 0 tr, $0, PF 0.0 |
| S03 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 61 tr, $1,598, PF 1.21 | 28 d, 28 tr, $-379, PF 0.92 |
| S04 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 51 tr, $-1,686, PF 0.79 | 28 d, 25 tr, $-4,699, PF 0.13 |
| S05 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 34 tr, $-188, PF 0.96 | 28 d, 10 tr, $572, PF 1.46 |
| S10 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 7 tr, $-1,445, PF 0.0 | 28 d, 9 tr, $679, PF 1.71 |
| S11 | 0 d, 0 tr, $0, PF 0.0 | 61 d, 10 tr, $139, PF 1.14 | 28 d, 2 tr, $-390, PF 0.0 |
