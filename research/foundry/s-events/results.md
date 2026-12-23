Event days (NQ): {'rs_only': 68, 'ism': 108, 'e4': 253, 'fomc': 56}

| id | rule | PF P1 / P2 / P3 / fresh | net $ at $250 risk P1 / P2 / P3 / fresh | $/mo P1 / P2 / P3 / fresh | tr/wk | maxDD ALL | p side / time | DSR | ES 2025 net | neighbours 2021-25 net | top month | 50K pass / days (H1) | 25K pass / days (H1) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | Retail-sales 08:30 15-min range break (RS-only days) | 1.18 / 0.0 / 0.21 / 3.73 | +537 / -1,013 / -12 / +246 | +11 / -171 / -3 / +123 | 0.17 / 0.15 / 0.19 / 0.23 | 1,883 | 0.5274 / 0.5224 | 0.0428 | +874 | +630 / -327 | None | None% / None | 0.0% / None | 0.007 / 0.017 | FAIL |
| E2 | ISM 10:00 15-min range break | 0.92 / 1.11 / 2.3 / 4.31 | +66 / +281 / +1,115 / +640 | +1 / +48 / +317 / +319 | 0.36 / 0.46 / 0.45 / 0.45 | 3,343 | 0.3483 / 0.2935 | 0.1242 | -841 | +1,418 / -981 | 0.474 | None% / None | 100.0% / 146 | -0.033 / 0.01 | FAIL |
| E3 | Day-after-FOMC drift (direction of the 14:00-15:55 Fed-day move, next RTH session) | 1.13 / 0.91 / 0.0 / 0.0 | +673 / +51 / -176 / -212 | +13 / +9 / -50 / -106 | 0.15 / 0.15 / 0.13 / 0.23 | 820 | 0.7662 / 0.8657 | 0.012 | +674 | +989 / +469 | 1.544 | None% / None | None% / None | 0.002 / 0.029 | FAIL |
| E4 | Release-hour range (08:30-09:30) break at the open, CPI/NFP/PPI/RS days | 1.12 / 0.53 / 1.12 / 1.51 | +1,735 / -1,033 / +590 / +1,289 | +34 / -175 / +168 / +643 | 0.73 / 0.85 / 0.71 / 0.90 | 2,608 | 0.4876 / 0.4428 | 0.0793 | +1,451 | +2,284 / +2,642 | 0.401 | None% / None | 1.6% / 89 | 0.0 / -0.014 | FAIL |

Why:
- E1: net<=0 or PF<1.15 in 2026H1, 2026Jul1-Oct16; placebo p side 0.5274 / time 0.5224; DSR 0.0428; neighbour 2021-25 net +630 / -327; top month share None
- E2: net<=0 or PF<1.15 in 2021-10..2025-12, 2026H1; placebo p side 0.3483 / time 0.2935; DSR 0.1242; ES 2025 Apr-Dec net -841; neighbour 2021-25 net +1418 / -981; top month share 0.474
- E3: net<=0 or PF<1.15 in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.7662 / time 0.8657; DSR 0.012; top month share 1.544
- E4: net<=0 or PF<1.15 in 2021-10..2025-12, 2026H1, 2026Jul1-Oct16; placebo p side 0.4876 / time 0.4428; DSR 0.0793; top month share 0.401
- E0: loses -$512/month in the fresh window (live minus V1)
