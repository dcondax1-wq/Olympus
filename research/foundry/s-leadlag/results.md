P1* = 2025-04-14..2025-12-31 (ES data starts there; 2021-25 not testable)

| id | rule | PF P1* / P2 / P3 / fresh | net $ P1* / P2 / P3 / fresh | tr/wk | $/mo ALL | maxDD ALL | p side / time | DSR | ES check P1* | neighbours P1* | top month | 50K / 25K / Rapid pass % (H1) | corr LIT / ATLAS | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | SMT divergence at the overnight (Globex) high / low, NY AM, reclaim confirm | 0.67 / 1.41 / 0.3 / 0.98 | -2,582 / +1,356 / -2,459 / -27 | 1.6 / 1.1 / 1.6 / 0.9 | -184 | 4,606 | 0.8706 / 0.8308 | 0.0019 | -1,541 (0.67) | -1,971 / -2,476 | None | 0.0 / 8.6 / 8.6 | -0.032 / 0.139 | FAIL |
| L2 | ES leads NQ: 15-minute residual catch-up (NQ fades its residual vs ES) | 0.87 / 1.2 / 1.1 / 0.7 | -4,348 / +4,983 / +951 / -2,125 | 9.4 / 12.1 / 9.5 / 8.5 | -27 | 7,140 | 0.1692 / 0.1542 | 0.0339 | -16,286 (0.55) | -6,133 / -2,779 | None | 64.8 / 54.7 / 58.6 | 0.022 / -0.016 | FAIL |
| L3 | Overnight NQ/ES relative move z at the RTH open, fade, two-leg dollar-neutral spread | 0.44 / 1.75 / inf / 0.24 | -483 / +734 / +1,538 / -559 | 0.3 / 0.4 / 0.2 / 0.6 | +61 | 945 | 0.3881 / 0.204 | 0.144 | n/a (spread) | -836 / +87 | 0.778 | None / 100.0 / 100.0 | 0.026 / -0.0 | FAIL |
| L4 | Both break together: prior-day high / low breakout only when ES also broke | 0.98 / 1.33 / 0.52 / 1.06 | -225 / +2,604 / -2,842 / +239 | 2.4 / 2.6 / 2.5 / 2.8 | -11 | 4,604 | 0.3433 / 0.3284 | 0.0372 | -1,145 (0.92) | -1,212 / -703 | None | 60.9 / 48.4 / 48.4 | -0.037 / 0.041 | FAIL |

- L3 continuation mirror net: -2 (PF 1.0) / -431 (PF 0.8) / -1,307 (PF 0.0) / +872 (PF 5.02)
- L4 control (no ES condition) net P1*/P2/P3/fresh: +201 (PF 1.01) / +1,327 (PF 1.1) / -1,947 (PF 0.78) / -472 (PF 0.91)

Why:
- L1: net<=0 or PF<1.15 in 2021-10..2025-12 net -2,582 PF 0.67; 2026Jul1-Oct16 net -2,459 PF 0.3; FRESH Oct17-Dec17 net -27 PF 0.98; placebo p side 0.8706 / time 0.8308; DSR 0.0019; ES check 2025-04..12 net -1,541; neighbour {'win': 15} 2025-04..12 net -1971.0; neighbour {'win': 60} 2025-04..12 net -2476.0; top month share None; PARTIAL: 2021-10..2025-03 not testable (no ES data)
- L2: net<=0 or PF<1.15 in 2021-10..2025-12 net -4,348 PF 0.87; 2026Jul1-Oct16 net +951 PF 1.1; FRESH Oct17-Dec17 net -2,125 PF 0.7; placebo p side 0.1692 / time 0.1542; DSR 0.0339; ES check 2025-04..12 net -16,286; neighbour {'z': 1.5} 2025-04..12 net -6133.0; neighbour {'z': 2.5} 2025-04..12 net -2779.0; top month share None; PARTIAL: 2021-10..2025-03 not testable (no ES data)
- L3: net<=0 or PF<1.15 in 2021-10..2025-12 net -483 PF 0.44; FRESH Oct17-Dec17 net -559 PF 0.24; placebo p side 0.3881 / time 0.204; DSR 0.144; neighbour {'z': 1.5} 2025-04..12 net -836.0; top month share 0.778; PARTIAL: 2021-10..2025-03 not testable (no ES data)
- L4: net<=0 or PF<1.15 in 2021-10..2025-12 net -225 PF 0.98; 2026Jul1-Oct16 net -2,842 PF 0.52; FRESH Oct17-Dec17 net +239 PF 1.06; placebo p side 0.3433 / time 0.3284; DSR 0.0372; ES check 2025-04..12 net -1,145; neighbour {'end': 660} 2025-04..12 net -1212.0; neighbour {'end': 780} 2025-04..12 net -703.0; top month share None; PARTIAL: 2021-10..2025-03 not testable (no ES data)
