# Calendar / flows lane - 2026-12-07 (paper) - 0 survivors of 8
Design pre-registered in DESIGN.md before any run (params fixed from literature, 8 variants total, DSR n=8). Code: cal.py
(`python3 -B cal.py`), numbers in results.json, per-trade csv trades_<name>.csv. 1 MNQ, harness costs (1 tick every fill + $1.90).
Not re-tested (already rejected): intraday TOM / OpEx / quarter end / pension fade / day-of-week (edge C, 174 variants),
holiday / roll / FOMC sit-outs, month_end_flow. Mid-month, quarter-end, day-of-week, roll week: no materially new literature version.
New here: multi-day close-to-close holds (A1, B2, C1, C2, H1, H2), pre-holiday standalone (B1, B2), COT positioning (H1-H3).

Net $ per period (PF): P1 = 2021-10..2024-12, P2 = 2025, P3 = 2026 Jan-Jun, P4 = 2026 Jul-Dec3.
| variant | tr/wk | P1 | P2 | P3 | P4 | ALL net / $/mo / maxDD | worst yr | p dir / p time / DSR |
|---|---|---|---|---|---|---|---|---|
| A1 TOM hold d-1..d+3 long | 0.23 | +781 (1.06) | -719 (0.82) | -34 (0.99) | +4,338 (137) | +4,365 / 71 / 3,443 | 2021 -1,966 | .30 / .15 / .21 |
| B1 pre-holiday RTH long (MFFU ok) | 0.19 | +1,254 (1.34) | -238 (0.81) | +901 (3.3) | -27 (0.98) | +1,891 / 31 / 1,673 | 2025 -238 | .15 / .18 / .21 |
| B2 pre-holiday hold d-2..d-1 | 0.19 | +1,772 (1.52) | +60 (1.03) | +1,852 (135) | -1,523 (0.06) | +2,162 / 35 / 1,523 | 2025 +60 | .16 / .23 / .22 |
| C1 OpEx week long | 0.23 | -4,238 (0.70) | +2,430 (1.64) | +2,922 (3.4) | -9,057 (0.00) | -7,943 / -129 / 9,211 | 2026 -6,135 | .94 / .84 / .01 |
| C2 week after OpEx short | 0.23 | -7,818 (0.53) | -3,357 (0.56) | +2,135 (2.1) | -3,127 (0.34) | -12,167 / -198 / 13,225 | 2024 -3,863 | .93 / .94 / .00 |
| H1 COT lev-funds contrarian, week hold | 0.19 | -886 (0.77)* | +2,418 (1.59) | +6,394 (2.1) | +7,613 (1.9) | +15,539 / 252 / 8,326 | 2024 -886 | .07 / .19 / .48 |
| H2 COT asset-mgr follow, week hold | 0.19 | -1,757 (0.70)* | -610 (0.94) | +5,368 (2.3) | -146 (0.96) | +2,855 / 46 / 5,565 | 2024 -1,757 | .34 / .74 / .12 |
| H3 COT lev contrarian, RTH day trades (MFFU ok) | 0.94 | -476 (0.93)* | +877 (1.10) | +4,302 (1.32) | +3,023 (1.20) | +7,725 / 125 / 6,050 | 2024 -476 | .21 / .23 / .29 |
*COT file starts 2023-10-31; with the 26-week window the first signal is May 2024, so P1 = May-Dec 2024 only.

Verdict: NO survivor. Every variant fails at least one period AND both placebos (no p < 0.05) AND DSR (max 0.48 vs 0.95).
- Pre-holiday (B1/B2) is the classic positive-drift story: positive overall but 3-5 trades a half, P4 negative, placebo p 0.15-0.23
  (random nearby days do as well) = ordinary NQ up-drift, not a holiday edge. 0.2 trades/wk is also far below the owner's 2-4.
- TOM hold: 2026 Jul-Dec carries the total (5 trades); 2021, 2022, 2025 lose. OpEx-week long / post-OpEx short lose overall.
- COT lev-funds contrarian (H1/H3) is the only interesting shape: positive 2025 + both 2026 halves, but only ~2.5 years of data,
  loses its first 8 months (2024), placebo p 0.07 / 0.19 (time placebo null mean is +$8k because NQ rallied: the long weeks
  ride the drift), DSR 0.48. H3 (MFFU-legal intraday) PF 1.10 in 2025. Paper watch only; re-check when 2027 COT weeks exist.
Honest limits: holds across nights/weekends (A1, B2, C1, C2, H1, H2) are NOT allowed on MFFU (flat 16:10) - research only.
Sample sizes are tiny (5-12 trades per period for the calendar holds), so PFs like 135 are meaningless. COT releases delayed
by the 2025 shutdown (reports 2025-09-30..12-16) were skipped; release lag assumed Fri 15:30 -> next Monday. Data ends Dec 3.
Correlation with LIT/ATLAS not relevant (no survivor; in results.json).
