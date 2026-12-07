# Structure lane (liquidity / market structure, price only): 0 survivors
Paper research, 2026-12-07. Rules fixed in DESIGN.md before any run; 6 variants counted (DSR n=6). NQ 5m, 1 MNQ, harness costs
(1 tick every fill + $1.90/RT), flat 15:55, one position at a time. Code: structure.py (`python3 structure.py R1 P1 ...`).
Periods: A = 2021-10..2024-12, B = 2025, C = 2026 Jan-Jun, D = 2026 Jul-Dec3. Survivor = net>0 & PF>=1.15 in A-D, both placebos p<0.05, DSR>=0.95.

| Var | Idea | tr/wk | PF A / B / C / D | Net $ ALL | $/mo | MaxDD $ | Worst year | p dir / p time | DSR | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| R1 | Osler reversal at real 100-pt handle (limit 1 tick in front, 0.1/0.2 ADR) | 2.72 | 0.70 / 0.89 / 1.08 / 0.88 | -6,167 | -100 | 6,882 | 2024 -2,937 | 0.95 / 0.91 | 0.00 | NO |
| R2 | Osler continuation through real 100-pt handle (0.1/0.2 ADR) | 10.8 | 0.98 / 1.00 / 0.99 / 1.04 | -779 | -13 | 5,302 | 2024 -1,490 | 0.005 / 0.065 | 0.07 | NO |
| R3 | same, 50-pt handles | 17.5 | 0.95 / 0.96 / 0.98 / 0.95 | -8,201 | -133 | 11,423 | 2024 -3,534 | 0.03 / 0.15 | 0.01 | NO |
| P1 | Dalton acceptance: 2 straight 30-min closes beyond PDH/PDL, hold to close | 0.71 | 1.61 / 1.53 / 0.91 / 2.48 | +5,695 | +92 | 1,348 | 2024 +34 | 0.055 / 0.035 | 0.85 | NO (C fails, too few) |
| W1 | Daily failed break of prior-week H/L, trade next day open->close | 0.23 | 0.67 / 1.69 / 0.79 / 1.09 | -319 | -5 | 1,443 | 2024 -463 | 0.54 / 0.44 | 0.08 | NO |
| F1 | Unfilled 1h FVG (last 5 days) as 09:30 magnet, 1:1 | 3.00 | 0.95 / 0.64 / 0.91 / 0.78 | -6,333 | -103 | 8,124 | 2025 -3,728 | 0.69 / 0.86 | 0.00 | NO |

Net $ by period (A / B / C / D): R1 -5,036 / -926 / +410 / -615; R2 -1,222 / -67 / -261 / +771; R3 -4,592 / -1,893 / -423 / -1,291;
P1 +3,605 / +1,257 / -141 / +973; W1 -1,088 / +853 / -118 / +35; F1 -1,114 / -3,728 / -430 / -1,062.
Daily corr with LIT / ATLAS (to 2026-10-16): all within +-0.05 (P1 0.00 / -0.03).

## What is new vs TESTED_AND_REJECTED
- Round numbers: the earlier ICT-lab S_ROUND put handles on back-adjusted prices (off by up to ~3,700 pts before the Sep-2026 roll),
  so it never tested real round numbers. Here handles are on the unadjusted price (adj - later roll gaps; checked = price_before at all
  20 rolls). Result: real handles carry no edge either way. Reversal (R1) is worse than random (p 0.95); crossing continuation (R2/R3)
  is ~zero after costs. R2's direction p 0.005 only says the random-side null loses more (cost drag over 2,900 trades), not that R2 earns.
- P1 (acceptance beyond PDH/PDL held to the close) is the only one with money: green in all 6 calendar years (+$34 in 2024 = flat),
  PF 1.54 ALL, but 2026 Jan-Jun loses (16 trades, PF 0.91), 0.7 trades/wk (owner wants 2-4), direction placebo 0.055, DSR 0.85.
  Not a survivor. Paper-watch only; do not trade, do not tune (any tweak now would be fitted to this result).
- W1 and F1: no edge; F1 loses in 5 of 6 years.
- POC / value-area 80% rule: not re-run (rejected 4 times 2026-11-17..11-30 on 5m profiles; no new price-only angle).
- Bug fixed in my own code before the final R1 run: the first R1 run converted handles back to adjusted price with the wrong sign
  (43 trades, only after the last roll). Same pre-registered rule, re-run once; the buggy run is not counted as a variant.

## Honest limits
- 5m bars: limit fills (R1) assume a touch fills; stop-first in the same bar. 1 tick slippage, live LIT uses 2 ticks -> real results worse.
- Placebo converts R1's limit entries to market entries (harness design), so R1's placebo is approximate. P1/W1 sample is small.
- ADR-scaled stops (R1-R3) are not "1 tick beyond the sweep" as house rules require for live; irrelevant since none pass.
- 2026 Jul-Dec period ends Dec 3 (data end). Per-trade csvs: trades_<VAR>.csv (columns from harness.simulate; usd = 1 MNQ).
