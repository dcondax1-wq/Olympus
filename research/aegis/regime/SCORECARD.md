# AEGIS regime, round 3: robustness scorecard (LIT, ATLAS EMA London, MACD, S/R)

2026-12-10, lane `regime`, branch `night-aegis-regime`. **Descriptive only, paper research: no rule to adopt, nothing live
changed.** Method fixed first in `PREREG3.md` (commit 83d4fea20). Numbers: `scorecard.json` from `run_scorecard.py` (25 s).
LIT = live settings, identity-checked replay, LIT-size $ after costs (1m entries in 2026, 5m-only before: see section 5).
ATLAS = the three live members from the identity-checked copies (0 mismatches) at **$500 a trade** after ATLAS's costs in
`engine/costs.py` (12-tick entry slippage, 10-tick stop / market-exit slippage, $1.90 a micro). Data end 2026-12-03.

## The short version

| What | Result |
|---|---|
| 2026 | All four made money in both halves: LIT +$41,548 (130 trades), EMA +$27,270, MACD +$26,523, S/R +$13,584 (ATLAS +$67,377, 200 trades). |
| 2021-25 | None did: LIT -$4,338 (5m-only entries), EMA -$56,887, MACD -$9,715, S/R -$11,351 (ATLAS -$77,953, 1,227 trades). |
| Why ATLAS lost in 2021-25 | Mostly **costs, not signals**: before costs ATLAS made **+$66,928**; commission -$24,417 and the measured ATLAS slippage -$120,464 turn it into -$77,953 (with LIT's cost rule it would be +$36,980). Calm years have small stops (median 27.5 pts, 9 micros vs 44.4 pts, 5 micros in 2026), so the same ticks cost twice the share of the risk. **VIX under 15: 333 trades, -$753 before costs, -$49,620 after = 64% of the loss**; 2026 had only 15 such trades. |
| Selection | Thousands (LIT) to hundreds of thousands (each ATLAS grid) of variants were compared on Jan-Jun 2026. Deflated Sharpe (estimate): the Jan-Jun result alone would survive at most 14 (LIT), 8 (S/R), 2 (MACD), 1 (EMA) independent tries. So Jan-Jun proves nothing by itself; the later data carry the evidence. |
| Later data | Jul-Dec 3 2026 (after the pick): LIT and EMA clearly positive (PSR 0.98 each), MACD 0.88, S/R 0.78. 2021-25: LIT 0.40, MACD 0.37, S/R 0.16, EMA 0.02 (EMA lost money there with high confidence at these costs). |
| Resolution | ATLAS has no LIT-type gap: EMA and S/R are 5m live and in every backtest; MACD walks exits on 1m in 2026 but a 5m-only replay of 2026 gives the identical trades and $. LIT does have the gap (5m-only LIT 2026 Jan-Jun +$6,398 vs +$33,258 with 1m entries, round 2). |
| Next month (2026 alone / blend) | LIT P50 +$2,587 / +$804; ATLAS (3 together, $500 a trade) P50 +$5,282 / +$1,626; chance of a losing month 21% / 40% (LIT), 12% / 39% (ATLAS). |

## 1. Year by year, 2026 month by month, losing streaks

Trades, profit factor, net $. 2021 is partial (data from 2021-10-18; LIT's first trade 2021-11-09). EMA never trades Mondays.

| Member | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2026 H1 | 2026 H2 | 2021-25 |
|---|---|---|---|---|---|---|---|---|---|
| LIT | 22 tr, PF 0.14, -$3,749 | 116 tr, PF 1.82, +$13,062 | 124 tr, PF 0.58, -$14,985 | 135 tr, PF 0.97, -$751 | 114 tr, PF 1.12, +$2,085 | 130 tr, PF 3.65, +$41,548 | 80 tr, PF 4.74, +$33,258 | 50 tr, PF 2.22, +$8,290 | 511 tr, PF 0.96, -$4,338 |
| ATLAS EMA London | 25 tr, PF 1.21, +$1,429 | 125 tr, PF 0.51, -$23,231 | 142 tr, PF 1.04, +$1,901 | 133 tr, PF 0.47, -$28,443 | 130 tr, PF 0.82, -$8,542 | 97 tr, PF 2.15, +$27,270 | 60 tr, PF 1.98, +$15,276 | 37 tr, PF 2.47, +$11,994 | 555 tr, PF 0.73, -$56,887 |
| ATLAS MACD | 17 tr, PF 1.42, +$2,707 | 78 tr, PF 1.17, +$5,246 | 84 tr, PF 0.57, -$17,089 | 92 tr, PF 0.92, -$3,461 | 72 tr, PF 1.1, +$2,882 | 52 tr, PF 2.61, +$26,523 | 29 tr, PF 3.21, +$20,375 | 23 tr, PF 1.85, +$6,148 | 343 tr, PF 0.93, -$9,715 |
| ATLAS S/R | 15 tr, PF 1.12, +$556 | 78 tr, PF 0.86, -$3,917 | 85 tr, PF 0.84, -$4,708 | 80 tr, PF 0.85, -$4,162 | 71 tr, PF 1.04, +$880 | 51 tr, PF 2.31, +$13,584 | 29 tr, PF 3.32, +$11,312 | 22 tr, PF 1.41, +$2,272 | 329 tr, PF 0.9, -$11,351 |
| ATLAS (3 together) | 57 tr, PF 1.26, +$4,691 | 281 tr, PF 0.79, -$21,902 | 311 tr, PF 0.84, -$19,896 | 305 tr, PF 0.71, -$36,065 | 273 tr, PF 0.95, -$4,780 | 200 tr, PF 2.33, +$67,377 | 118 tr, PF 2.58, +$46,963 | 82 tr, PF 1.98, +$20,414 | 1227 tr, PF 0.83, -$77,953 |

2026 month by month: net $ (running total). December = Dec 1-3 only.

| 2026 | LIT | ATLAS EMA London | ATLAS MACD | ATLAS S/R | ATLAS (3 together) |
|---|---|---|---|---|---|
| 2026-01 | +$9,861 (+$9,861) | -$2,270 (-$2,270) | -$2,042 (-$2,042) | +$1,933 (+$1,933) | -$2,378 (-$2,378) |
| 2026-02 | +$2,196 (+$12,057) | +$1,094 (-$1,176) | +$13,765 (+$11,723) | +$4,095 (+$6,028) | +$18,953 (+$16,575) |
| 2026-03 | +$7,398 (+$19,455) | +$4,314 (+$3,138) | +$743 (+$12,466) | +$2,022 (+$8,050) | +$7,079 (+$23,653) |
| 2026-04 | +$6,560 (+$26,016) | +$1,528 (+$4,666) | +$1,436 (+$13,902) | +$1,094 (+$9,144) | +$4,058 (+$27,712) |
| 2026-05 | +$5,013 (+$31,029) | +$3,376 (+$8,042) | +$2,930 (+$16,832) | +$2,201 (+$11,346) | +$8,508 (+$36,219) |
| 2026-06 | +$2,230 (+$33,258) | +$7,235 (+$15,276) | +$3,543 (+$20,375) | -$33 (+$11,312) | +$10,744 (+$46,963) |
| 2026-07 | +$853 (+$34,112) | +$2,363 (+$17,639) | +$2,088 (+$22,463) | +$1,111 (+$12,423) | +$5,562 (+$52,525) |
| 2026-08 | +$374 (+$34,486) | +$2,818 (+$20,457) | -$188 (+$22,274) | -$1,319 (+$11,104) | +$1,311 (+$53,836) |
| 2026-09 | +$1,843 (+$36,329) | -$809 (+$19,648) | -$387 (+$21,887) | -$38 (+$11,066) | -$1,234 (+$52,601) |
| 2026-10 | +$6,126 (+$42,455) | +$3,618 (+$23,267) | +$3,104 (+$24,991) | +$2,096 (+$13,162) | +$8,819 (+$61,420) |
| 2026-11 | -$382 (+$42,073) | +$4,033 (+$27,300) | -$2,126 (+$22,865) | +$421 (+$13,584) | +$2,329 (+$63,748) |
| 2026-12 | -$525 (+$41,548) | -$30 (+$27,270) | +$3,659 (+$26,523) | $0 (+$13,584) | +$3,629 (+$67,377) |

Longest losing streak = most losing trades in a row (after costs). "Longest under the high" = sessions from an equity high
to the next new high; for 2021-25 every member was still under its 2022-23 high at the end of 2025 (the streak runs to the
end of the data).

| Member | Longest losing streak 2026 | Max DD 2026; longest under the high | Longest losing streak 2021-25 | Max DD 2021-25; longest under the high |
|---|---|---|---|---|
| LIT | 12 (-$1,858, 2026-05-04 to 2026-05-25) | -$2,247; 29 sessions | 25 (-$9,620, 2023-03-31 to 2023-06-12) | -$22,222; 787 sessions |
| ATLAS EMA London | 16 (-$4,764, 2026-01-09 to 2026-02-20) | -$4,764; 55 sessions | 52 (-$20,893, 2024-06-18 to 2024-10-30) | -$60,411; 997 sessions |
| ATLAS MACD | 5 (-$3,107, 2026-01-02 to 2026-01-14) | -$3,107; 70 sessions | 17 (-$8,378, 2023-02-17 to 2023-05-30) | -$41,786; 742 sessions |
| ATLAS S/R | 6 (-$2,760, 2026-08-10 to 2026-09-09) | -$3,143; 46 sessions | 11 (-$5,533, 2024-06-17 to 2024-07-15) | -$19,850; 903 sessions |
| ATLAS (3 together) | 7 (-$2,424, 2026-01-20 to 2026-01-30) | -$5,367; 42 sessions | 25 (-$13,051, 2024-06-21 to 2024-07-15) | -$94,660; 997 sessions |

## 2. How each member was picked and how many variants were tried

| Member | Picked on | Checked on | Variants compared (honest range) | What the repo's own "chance" check said |
|---|---|---|---|---|
| LIT | 2026 Jan-Jun (owner order 2026-10-18, `STRATEGY.md` line 14) | Jul-Oct 16 2026; later upgrades (Monday rule, weekly stop, 15-min check, breakeven off) were each picked on Jan-Jun and **checked on the same Jul-Oct again**, so Jul-Oct is partly used up | **1,255 to 6,409**: 1,255 stored `research/runs/lit_*` runs; 6,409 result entries in 177 `research/lit/*.json` files; 222 LIT lines in `docs/TESTED_AND_REJECTED.md`. No single grid. | none stored as a grid |
| EMA London | 2026 H1 (Jan 2-Jun 30) | Jul 1-Oct 16 2026 (`tools/second_ema.py` line 22) | **180,928 to 373,704** grid cells (limit-entry grid 180,928 + market-entry grid 192,776: 6 windows x 6 trend rules x 3 pullbacks x 2 sweep x 3 displacement x 10 regimes x exits) | top 1% of H1 positive in H2 59.3% vs 52.3% of all (market grid); 2021-24 positive: 26.3% of all, 35.4% of the H1 plateau top 10% (limit grid: 3.6%) |
| MACD | 2026 H1 | Jul 1-Oct 16 2026 | **73,728 to 221,184** (MACD family 73,728 + supply/demand family 147,456 compared alongside, `md_summary.json`) | H1-H2 rank correlation 0.089; H2 positive given H1 positive 38.8% vs 34.3% of all |
| S/R | 2026 H1 | Jul 1-Oct 16 2026 | **184,320 to 201,600** (main grid 184,320 + refine grid 17,280 around the H1 picks, where the live key came from) | H2 positive given H1 positive 25.2% vs 23.1% of all; top H1 (t >= 2) 20.0%: picking on H1 did not beat chance |

Grids compare correlated variants, so the "effective" number of independent tries is far below the raw count, but nobody
can say by how much; that is why section 3 shows a range of N.

## 3. Overfitting estimates (labelled ESTIMATES)

**Deflated Sharpe ratio** (Bailey & Lopez de Prado) on each member's daily $ over Jan-Jun 2026 (the pick period; no-trade
days = 0). Null spread of Sharpe across tries = 1/T (all tries pure noise). DSR = chance the Jan-Jun Sharpe is real after
N tries; N* = the most independent tries the result survives at 95%. PSR = the same with N = 1 on data the pick never saw.

| Member | Days | Sharpe/yr Jan-Jun | N=1 (PSR) | N=10 | N=100 | N=1,000 | raw count range | N* (95%) | PSR Jul-Dec 3 | PSR 2021-25 |
|---|---|---|---|---|---|---|---|---|---|---|
| LIT | 128 | 3.84 | 1.0 | 0.974 | 0.635 | 0.193 | 0.165 / 0.045 (N 1,255 / 6,409) | 14 | 0.982 | 0.4 |
| ATLAS EMA London | 128 | 2.17 | 0.973 | 0.486 | 0.111 | 0.017 | 0.0 / 0.0 (N 180,928 / 373,704) | 1 | 0.984 | 0.022 |
| ATLAS MACD | 128 | 2.83 | 0.998 | 0.734 | 0.236 | 0.041 | 0.001 / 0.0 (N 73,728 / 221,184) | 2 | 0.879 | 0.369 |
| ATLAS S/R | 128 | 4.05 | 1.0 | 0.936 | 0.659 | 0.333 | 0.028 / 0.027 (N 184,320 / 201,600) | 8 | 0.782 | 0.157 |

Read: with as few as 100 honest independent tries, none of the four Jan-Jun results is above 0.95 (LIT 0.64, S/R 0.66,
MACD 0.24, EMA 0.11). The real search was far larger. What carries weight is what came after: Jul-Dec 3 2026 says LIT and
EMA kept working (PSR 0.98), MACD and S/R are weaker (0.88, 0.78); 2021-25 says none had an edge there at today's costs.

**PBO-style estimate (CSCV)** on the two stored variant matrices (R per block as stored by the search on 2026-10-22, its cost
model then: these are ranks, not today's $). Blocks: Jan-Jun 2026, Jul-Oct 16 2026, 2025, 2021-24; eligible = 10+ trades in
every block; 6 two-in / two-out splits.

| Grid | Eligible variants | PBO (share of splits where the in-sample best lands below the out-of-sample median) | Top 1% in-sample: mean out-of-sample percentile | H1 best: percentile in Jul-Oct / 2025 / 2021-24 | Live variant: percentile in Jan-Jun / Jul-Oct / 2025 / 2021-24 |
|---|---|---|---|---|---|
| MACD family (73,728) | 20,164 | 0.33 (2 of 6) | 71.1 | 92.6 / 95.1 / 92.6 | 99.9 / 89.4 / 94.7 / 98.2 |
| S/R main (184,320) | 74,692 | 0.50 (3 of 6) | 50.7 (= chance) | 4.4 / 29.5 / 4.8 | not in this grid |
| S/R refine (17,280) | 5,704 | 0.50 (3 of 6) | 53.8 (= chance) | 11.0 / 66.0 / 2.0 | 99.0 / 97.1 / 50.1 / 65.4 |

Read: MACD's ranking carries over between periods (the live MACD variant is top-decile in every block of its own grid);
S/R's ranking is a coin flip (rank correlation Jan-Jun vs Jul-Oct 0.02, vs 2021-24 0.05): the live S/R key happens to rank
well in Jul-Oct, but picking S/R variants on H1 did not beat chance. EMA and LIT have no stored variant matrix, so no CSCV.

## 4. Where ATLAS's 2021-25 losses sit (descriptive)

VIX band = prior close, weekday and news flags from the Athena session table (`research/athena/market_state.parquet`,
branch night-athena, read-only). News flags (CPI / NFP / FOMC) are known only where Athena has them (CPI / NFP from Sep
2023): "unknown" = not covered.

**Costs first.** Before costs vs after, at $500 a trade:

| Member | Period | Trades | Median stop (pts) | Median micros | Before costs | Commission | ATLAS slippage | Net | Costs a trade | Net at LIT's cost rule |
|---|---|---|---|---|---|---|---|---|---|---|
| ATLAS EMA London | 2026 | 97 | 39.8 | 6 | +$35,616 | -$1,450 | -$6,896 | +$27,270 | $86 | +$33,867 |
| ATLAS EMA London | 2021-25 | 555 | 21.8 | 11 | +$25,569 | -$13,614 | -$68,842 | -$56,887 | $149 | +$8,685 |
| ATLAS MACD | 2026 | 52 | 41.1 | 6 | +$30,078 | -$625 | -$2,930 | +$26,523 | $68 | +$29,329 |
| ATLAS MACD | 2021-25 | 343 | 32.0 | 7 | +$26,329 | -$5,981 | -$30,062 | -$9,715 | $105 | +$18,931 |
| ATLAS S/R | 2026 | 51 | 58.0 | 4 | +$15,698 | -$433 | -$1,682 | +$13,584 | $41 | +$15,218 |
| ATLAS S/R | 2021-25 | 329 | 36.0 | 6 | +$15,030 | -$4,822 | -$21,560 | -$11,351 | $80 | +$9,364 |
| ATLAS (3 together) | 2026 | 200 | 44.4 | 5 | +$81,393 | -$2,508 | -$11,508 | +$67,377 | $70 | +$78,413 |
| ATLAS (3 together) | 2021-25 | 1227 | 27.5 | 9 | +$66,928 | -$24,417 | -$120,464 | -$77,953 | $118 | +$36,980 |

By VIX band, ATLAS 2021-25:

| VIX band (prior close) | Trades | Median stop | Before costs | Costs | Net |
|---|---|---|---|---|---|
| VIX 15-20 | 489 | 26.5 | +$54,766 | -$57,819 | -$3,052 |
| VIX 20-25 | 243 | 34.0 | +$2,798 | -$24,597 | -$21,799 |
| VIX 25+ | 160 | 40.0 | +$10,176 | -$13,455 | -$3,279 |
| VIX <15 | 333 | 21.5 | -$753 | -$48,868 | -$49,620 |
| n/a | 2 | 39.4 | -$60 | -$143 | -$203 |

So the 2021-25 loss sits where stops are small: calm (VIX < 15) days, where the signals are flat before costs and costs
are -$48,868. VIX 20-25 is the other weak band: only +$2,798 before costs on 243 trades, -$21,799 after.

By year (2021-25 / 2026): 2024 holds 46% of the 2021-25 loss, 2022 28%, 2023 26%; the worst 10% of months (5 of 51)
hold 52%; 33 of 51 months lost.

| year | ATLAS 2021-25 / 2026 | EMA | MACD | S/R |
|---|---|---|---|---|
| 2021 | 57 tr, PF 1.26, +$4,691 / - | 25 tr, PF 1.21, +$1,429 / - | 17 tr, PF 1.42, +$2,707 / - | 15 tr, PF 1.12, +$556 / - |
| 2022 | 281 tr, PF 0.79, -$21,902 / - | 125 tr, PF 0.51, -$23,231 / - | 78 tr, PF 1.17, +$5,246 / - | 78 tr, PF 0.86, -$3,917 / - |
| 2023 | 311 tr, PF 0.84, -$19,896 / - | 142 tr, PF 1.04, +$1,901 / - | 84 tr, PF 0.57, -$17,089 / - | 85 tr, PF 0.84, -$4,708 / - |
| 2024 | 305 tr, PF 0.71, -$36,065 / - | 133 tr, PF 0.47, -$28,443 / - | 92 tr, PF 0.92, -$3,461 / - | 80 tr, PF 0.85, -$4,162 / - |
| 2025 | 273 tr, PF 0.95, -$4,780 / - | 130 tr, PF 0.82, -$8,542 / - | 72 tr, PF 1.1, +$2,882 / - | 71 tr, PF 1.04, +$880 / - |
| 2026 | - / 200 tr, +$67,377 | - / 97 tr, +$27,270 | - / 52 tr, +$26,523 | - / 51 tr, +$13,584 |

By VIX band (net after costs):

| vix | ATLAS 2021-25 / 2026 | EMA | MACD | S/R |
|---|---|---|---|---|
| VIX 15-20 | 489 tr, PF 0.98, -$3,052 / 145 tr, +$63,577 | 228 tr, PF 0.87, -$11,173 / 72 tr, +$22,883 | 139 tr, PF 1.29, +$16,086 / 39 tr, +$32,284 | 122 tr, PF 0.81, -$7,965 / 34 tr, +$8,411 |
| VIX 20-25 | 243 tr, PF 0.77, -$21,799 / 25 tr, +$3,532 | 112 tr, PF 0.59, -$17,073 / 12 tr, +$2,071 | 63 tr, PF 0.84, -$4,450 / 4 tr, -$2,074 | 68 tr, PF 0.99, -$276 / 9 tr, +$3,535 |
| VIX 25+ | 160 tr, PF 0.94, -$3,279 / 14 tr, +$6,100 | 76 tr, PF 0.66, -$8,794 / 7 tr, +$5,585 | 37 tr, PF 1.41, +$5,455 / 3 tr, -$1,551 | 47 tr, PF 1.0, +$61 / 4 tr, +$2,066 |
| VIX <15 | 333 tr, PF 0.64, -$49,620 / 15 tr, -$5,161 | 137 tr, PF 0.65, -$19,644 / 5 tr, -$2,597 | 104 tr, PF 0.46, -$26,806 / 6 tr, -$2,135 | 92 tr, PF 0.9, -$3,171 / 4 tr, -$428 |
| n/a | 2 tr, PF 0.0, -$203 / 1 tr, -$670 | 2 tr, PF 0.0, -$203 / 1 tr, -$670 | - / - | - / - |

By weekday: Friday holds 48% of ATLAS's 2021-25 loss (EMA Fridays alone -$27,888), Wednesday made money in every member;
in 2026 every weekday made money for ATLAS combined.

| weekday | ATLAS 2021-25 / 2026 | EMA | MACD | S/R |
|---|---|---|---|---|
| Mon | 139 tr, PF 0.78, -$10,505 / 21 tr, +$10,101 | - / - | 74 tr, PF 0.48, -$14,764 / 10 tr, +$8,502 | 65 tr, PF 1.22, +$4,259 / 11 tr, +$1,598 |
| Tue | 278 tr, PF 0.81, -$21,047 / 49 tr, +$12,578 | 133 tr, PF 0.8, -$10,655 / 24 tr, +$5,538 | 77 tr, PF 0.86, -$4,695 / 10 tr, +$775 | 68 tr, PF 0.76, -$5,697 / 15 tr, +$6,265 |
| Wed | 259 tr, PF 1.16, +$15,984 / 48 tr, +$12,808 | 132 tr, PF 1.02, +$1,117 / 26 tr, +$2,177 | 66 tr, PF 1.49, +$13,810 / 13 tr, +$11,085 | 61 tr, PF 1.05, +$1,057 / 9 tr, -$453 |
| Thu | 274 tr, PF 0.76, -$24,897 / 35 tr, +$13,335 | 144 tr, PF 0.61, -$19,460 / 20 tr, +$199 | 66 tr, PF 0.97, -$759 / 5 tr, +$9,895 | 64 tr, PF 0.79, -$4,678 / 10 tr, +$3,242 |
| Fri | 277 tr, PF 0.66, -$37,488 / 47 tr, +$18,555 | 146 tr, PF 0.5, -$27,888 / 27 tr, +$19,357 | 60 tr, PF 0.88, -$3,308 / 14 tr, -$3,734 | 71 tr, PF 0.76, -$6,292 / 6 tr, +$2,932 |

By news day: EMA lost -$18,442 on 58 known news days (round 2's finding, same data).

| news | ATLAS 2021-25 / 2026 | EMA | MACD | S/R |
|---|---|---|---|---|
| news day | 99 tr, PF 0.53, -$19,925 / 26 tr, +$5,826 | 58 tr, PF 0.28, -$18,442 / 14 tr, +$1,964 | 23 tr, PF 0.82, -$1,949 / 4 tr, +$1,918 | 18 tr, PF 1.08, +$466 / 8 tr, +$1,944 |
| no news | 582 tr, PF 0.82, -$40,757 / 173 tr, +$62,222 | 251 tr, PF 0.71, -$27,470 / 82 tr, +$25,976 | 169 tr, PF 0.9, -$7,100 / 48 tr, +$24,605 | 162 tr, PF 0.89, -$6,187 / 43 tr, +$11,640 |
| unknown | 546 tr, PF 0.91, -$17,270 / 1 tr, -$670 | 246 tr, PF 0.87, -$10,975 / 1 tr, -$670 | 151 tr, PF 0.99, -$665 / - | 149 tr, PF 0.89, -$5,630 / - |

## 5. Resolution: is ATLAS's like LIT's?

| Member | Live bars | Backtest 2026 | Backtest 2021-25 | Effect |
|---|---|---|---|---|
| LIT | 1m feed (`engine/lit_live.py`, 1m CISD entries) | 1m entries (data/NQ_1m.csv from 2025-12-29) | 5m only | **Big**: 5m-only LIT 2026 Jan-Jun +$6,398 vs +$33,258 (round 2). LIT's 2021-25 line is a different execution than live. |
| EMA London | 5m: signal on the last closed 5m bar, entry at the next 5m open (`engine/second.py` lines 18-19, 165) | 5m (`tools/second_ema.py`, no 1m) | 5m | none: same bars everywhere |
| S/R | 5m: reclaim close on the last bar, entry at the next 5m open (`engine/second.py` line 334) | 5m (`tools/second_sr.py` `data()` = NQ_5m) | 5m | none |
| MACD | 5m signals; exits walked on the 1m feed when it is there (`engine/second.py` lines 420-427) | 5m signals, 1m exit path | 5m | **none measured**: replaying 2026 on 5m only gives the identical trades and $ (Jan-Jun 29 trades +$20,375, Jul-Dec 23 trades +$6,148; 0 of 2,638 simulated setups differ). Likely because entries are at 5m opens and stops / targets are price levels, so 1m can only matter when both are touched inside one 5m bar. |

So ATLAS's 2021-25 weakness is not a data-resolution artefact; section 4 says it is mostly the cost assumption in small-stop
years.

## 6. What to expect next month (21 sessions)

Moving-block bootstrap of daily $ (5-session blocks, 10,000 months, seed 7). Blend = each simulated month comes from 2026 or
from 2021-25 with even odds. At the backtest's size (LIT size; ATLAS $500 a trade per member): scale linearly for a
different size. P(<0) = chance of a losing month.

| Member | From 2026 alone: P10 / P50 / P90 (P<0) | From 2021-25 alone | Blend 50/50 |
|---|---|---|---|
| LIT | -$1,043 / +$2,587 / +$8,774 (20.7%) | -$2,558 / -$418 / +$2,974 (57.5%) | -$2,088 / +$804 / +$6,520 (39.9%) |
| ATLAS EMA London | -$2,227 / +$1,950 / +$7,413 (28.0%) | -$4,962 / -$1,490 / +$3,496 (66.8%) | -$4,144 / +$234 / +$5,966 (47.3%) |
| ATLAS MACD | -$1,641 / +$1,885 / +$6,757 (34.4%) | -$3,571 / -$652 / +$3,980 (57.5%) | -$2,856 / +$425 / +$6,030 (45.7%) |
| ATLAS S/R | -$787 / +$1,160 / +$3,126 (24.4%) | -$2,359 / -$238 / +$2,025 (55.4%) | -$1,801 / +$426 / +$2,705 (40.4%) |
| ATLAS (3 together) | -$507 / +$5,282 / +$12,704 (12.3%) | -$7,223 / -$1,892 / +$4,680 (65.9%) | -$5,549 / +$1,626 / +$10,362 (39.4%) |

The honest range is between the "2026 alone" and "blend" columns: 2026 alone assumes this year's regime continues; the blend
gives the bad years half the weight. For LIT the 2021-25 pool is 5m-only entries, a different execution than live LIT (section 5).

## Caveats

- Estimates: DSR assumes the null spread 1/T and independent tries (grids are correlated); CSCV has only 6 splits and uses
  the search-time R (older cost model), so its PBO is coarse (steps of 1/6).
- ATLAS's slippage (12 ticks in, 10 ticks out) rests on 3 real fills (9 / 11 / 15 ticks, `engine/costs.py` lines 16-24).
  The 2021-25 verdict for ATLAS swings from -$77,953 to +$36,980 on that one assumption: it is the most valuable number to
  measure.
- Bootstrap months assume the past repeats; they ignore the eval rules (daily / trailing limits) and the PC's 2-trades-a-day
  cap across bots. 2021 is a partial year. ATLAS sessions for drawdown and bootstrap start 2021-11-08 (trades Oct 19 - Nov 5
  2021 are in the per-year rows only).
- Nothing here is a rule. Any change to live sizing, costs or members needs the owner's yes and the strategy-test protocol.
