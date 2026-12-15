# Edge scan 2026-12-15: published intraday NQ edges. Result: 0 of 15 PASS (5 ideas, all FAIL)

Paper research only. Nothing touched live files. Rules were written down and pushed BEFORE any run (`DESIGN.md`, commit 2172178e).
Code: `edges.py` (whole run takes about 1 minute) + `harness.py`. Numbers: `results.json`, trades in `trades/`, tables from `table.py`.

## In plain words
The owner thinks there are strong edges that traders use and that nobody has found. I checked the published research
(journal papers on index-futures timing, NY Fed research, CME-related work). Then I removed everything the repo had already tested.
Most of the suggested list was already tested and rejected: Gao momentum / last 30 min, overnight reversal at the open,
month-end flows, Monday/Friday, vol-managed sizing, the NQ-ES spread, OpEx direction, GEX switches, half-hour seasonality,
plain overnight drift, and the Zarattini band (already a bot). That left 5 new ideas with real journal evidence. **None of them
makes money in all three periods.** Several look good in ONE 2026 half and lose in the other half or in 2021-25. Every rejected
idea in this repo has had that same pattern.

| # | Idea (source) | Verdict | Best version, $/month 2021-25 / 2026 H1 / 2026 H2 |
|---|---|---|---|
| E1 | Buy the European open 01:30-03:30 ET, mainly after a US selloff (Boyarchenko-Larsen-Whelan, RFS 2023; Bondarenko-Muravyev, JFQA 2023) | **FAIL** | E1b: -$29 / +$401 / -$728. Matches the authors' own July 2026 NY Fed note that the 2-3am drift is ~0 since 2021 |
| E2 | Fade a big first-30-min move (Grant-Wolf-Yu, JBF 2005; Yu-Rentzler-Wolf, JOIM 2005 for NQ) | **FAIL** | E2a: -$926 / -$1,036 / +$3,397. 2021-25 lost $46.8k. The H2 "win" comes from 2 trades with 1.5-pt stops (40 micros); the top 2 trades are 113% of H2 net |
| E3 | Long only in FOMC-cycle "even weeks" (Cieslak-Morse-Vissing-Jorgensen, JF 2019) | **FAIL** | E3b: +$41 / +$364 / -$828 (PF 1.02 / 1.13 / 0.79) |
| E4 | Option-expiry pinning to 100-pt strikes, 14:30-15:55 (Golez-Jackwerth, JFE 2012), with our GEX file | **FAIL** | E4c (high-GEX days): -$305 / +$72 / +$46. Monthly-expiry version fires 0.16/wk |
| E5 | "Tug of war": yesterday's RTH direction continues today (Lou-Polk-Skouras, JFE 2019) | **FAIL** | E5a: -$89 / +$743 / +$153 (PF 0.97 / 1.25 / 1.04). E5c is the only one up 2021-25 (+$114/mo) and it loses H2 (-$533/mo) |

Placebo: no variant beats random sides or random days. The best raw p is 0.30 and the Holm p is 1.0 for all 15. The 50K eval pass rate
is worse than LIT's in every span (best: E3b 50% in H1, then 37.5% in H2 and 11% in 2021-25).

## Every variant ($250 risk a trade, costs in: 1 tick slippage each fill + $1.90 RT per micro)
| Variant | tr/wk 2026 | PF 21-25 / H1 / H2 | net $ 21-25 / H1 / H2 | $/mo 21-25 / H1 / H2 | max DD $ (worst span) | 50K eval pass % 21-25 / H1 / H2 (median days) | placebo p (Holm) | PASS |
|---|---|---|---|---|---|---|---|---|
| E1a | 4.82 | 0.89 / 1.29 / 0.84 | -12,503 / 3,499 / -2,166 | -248 / 591 / -404 | 16,297 | 10.1 (35d) / 3.8 (58d) / 0.0 | 0.5174 (1.0) | FAIL |
| E1b | 2.46 | 0.97 / 1.45 / 0.53 | -1,468 / 2,373 / -3,903 | -29 / 401 / -728 | 7,835 | 2.3 (49d) / 0.0 / 0.0 | 0.2985 (1.0) | FAIL |
| E1c | 0.9 | 0.77 / 1.55 / 0.97 | -6,599 / 1,106 / -69 | -131 / 187 / -13 | 8,009 | 0.0 / 0.0 / 0.0 | 0.6517 (1.0) | FAIL |
| E2a | 2.14 | 0.53 / 0.54 / 3.01 | -46,757 / -6,133 / 18,208 | -926 / -1,036 / 3,397 | 47,761 | 11.9 (21d) / 19.2 (15d) / 20.8 (6d) | 0.9502 (1.0) | FAIL |
| E2b | 1.22 | 0.51 / 0.65 / 0.21 | -30,124 / -2,970 / -4,589 | -597 / -502 / -856 | 32,895 | 12.4 (22d) / 42.3 (30d) / 0.0 | 0.9751 (1.0) | FAIL |
| E2c | 1.08 | 0.42 / 0.13 / 3.19 | -28,251 / -6,932 / 9,030 | -560 / -1,171 / 1,685 | 31,694 | 5.5 (30d) / 0.0 / 41.7 (26d) | 1.0 (1.0) | FAIL |
| E3a | 2.58 | 0.98 / 0.94 / 1.02 | -1,203 / -668 / 214 | -24 / -113 / 40 | 6,036 | 9.2 (46d) / 0.0 / 0.0 | 0.8756 (1.0) | FAIL |
| E3b | 2.58 | 1.02 / 1.13 / 0.79 | 2,074 / 2,153 / -4,436 | 41 / 364 / -828 | 7,548 | 11.0 (44d) / 50.0 (27d) / 37.5 (27d) | 0.4776 (1.0) | FAIL |
| E3c | 1.24 | 0.93 / 1.05 / 0.9 | -2,541 / 261 / -634 | -50 / 44 / -118 | 7,079 | 0.0 / 0.0 / 0.0 | 0.7065 (1.0) | FAIL |
| E4a | 0.16 | 0.7 / 4.47 / 0.22 | -1,444 / 443 / -573 | -29 / 75 / -107 | 1,663 | 0.0 / 0.0 / 0.0 | 0.6667 (1.0) | FAIL |
| E4b | 0.75 | 0.85 / 1.16 / 0.45 | -2,810 / 288 / -1,455 | -56 / 49 / -272 | 3,619 | 0.0 / 0.0 / 0.0 | 0.5025 (1.0) | FAIL |
| E4c | 1.34 | 0.73 / 1.15 / 1.07 | -15,391 / 426 / 248 | -305 / 72 / 46 | 15,863 | 0.0 / 0.0 / 0.0 | 0.6866 (1.0) | FAIL |
| E5a | 4.82 | 0.97 / 1.25 / 1.04 | -4,470 / 4,396 / 820 | -89 / 743 / 153 | 9,568 | 17.0 (40d) / 42.3 (36d) / 20.8 (23d) | 0.7612 (1.0) | FAIL |
| E5b | 1.99 | 0.83 / 1.26 / 0.72 | -11,397 / 2,110 / -2,849 | -226 / 356 / -532 | 11,705 | 2.8 (48d) / 3.8 (19d) / 8.3 (10d) | 0.9403 (1.0) | FAIL |
| E5c | 2.5 | 1.09 / 1.08 / 0.72 | 5,762 / 838 / -2,856 | 114 / 142 / -533 | 6,744 | 10.6 (40d) / 0.0 / 0.0 | 0.7313 (1.0) | FAIL |

| Variant | 1-micro net $ 21-25 / H1 / H2 | 1-micro PF | top-2 trades share of net (H1 / H2) |
|---|---|---|---|
| E1a | -2,786 / 2,244 / -1,269 | 0.91 / 1.5 / 0.82 | 0.83 / None |
| E1b | -438 / 1,557 / -1,703 | 0.97 / 1.74 / 0.6 | 0.87 / None |
| E1c | -2,054 / 748 / -98 | 0.75 / 1.91 / 0.91 | 0.81 / None |
| E2a | -4,495 / 71 / 867 | 0.7 / 1.03 / 1.39 | None / 1.13 |
| E2b | -3,206 / 246 / 14 | 0.64 / 1.21 / 1.01 | None / None |
| E2c | -1,806 / -505 / 929 | 0.7 / 0.45 / 2.08 | None / 1.11 |
| E3a | -604 / -550 / 214 | 0.99 / 0.95 / 1.02 | None / 9.8 |
| E3b | 2,074 / 2,153 / -4,436 | 1.02 / 1.13 / 0.79 | 1.68 / None |
| E3c | -3,713 / 261 / -634 | 0.88 / 1.05 / 0.9 | 9.58 / None |
| E4a | -375 / 164 / -60 | 0.72 / 3.57 / 0.58 | 0.92 / None |
| E4b | -564 / 180 / -316 | 0.89 / 1.41 / 0.49 | 1.6 / None |
| E4c | -2,200 / 283 / 243 | 0.84 / 1.4 / 1.26 | 1.08 / 1.88 |
| E5a | -2,855 / 3,977 / 820 | 0.98 / 1.22 / 1.04 | 0.52 / 4.45 |
| E5b | -9,374 / 2,110 / -2,849 | 0.83 / 1.26 / 0.72 | 1.04 / None |
| E5c | 6,276 / 419 / -2,856 | 1.13 / 1.04 / 0.72 | 2.7 / None |

PASS bar (pre-registered): net > 0 and PF >= 1.15 in each of 2021-25 / 2026 H1 / 2026 H2, 2-4 trades/week in 2026, and placebo
Holm p < 0.05. 0 of 15 clear even the first rule.

## Honest limits
- Eval sim = closed-trade equity, a new 50K eval every 5 sessions, 60-session cap. It ignores open-loss breaches, so if anything
  it is kind to these ideas.
- E2 has no minimum stop (none was pre-registered). That is why a few 1.5-pt stops got 40 micros. A minimum stop would only remove
  E2a/E2c's H2 profit. It cannot fix the -$46.8k / -$28k in 2021-25.
- E4 uses round 100-pt NQ levels as the strikes. We have no strike-by-strike open-interest file (GEX_1d is one number a day),
  so "the strike with the most open interest" could not be tested. Free strike-level OI does not exist in our data.
- ES-based versions were not run: ES 5m starts only 2025-04, so 2021-25 cannot be checked.
- 15 variants, all reported. No variant was added or changed after the run.

## Sources
- Boyarchenko, Larsen & Whelan, "The Overnight Drift", RFS 36(9) 2023: https://econpapers.repec.org/RePEc:oup:rfinst:v:36:y:2023:i:9:p:3502-3547.
- Same authors, "The Disappearing Overnight Drift", NY Fed Liberty Street, 2026-07: https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/
- Bondarenko & Muravyev, "Market Return Around the Clock: A Puzzle", JFQA 58(3) 2023: https://ideas.repec.org/a/cup/jfinqa/v58y2023i3p939-967_1.html
- Grant, Wolf & Yu, "Intraday price reversals in the US stock index futures market: a 15-year study", JBF 29(5) 2005: https://ideas.repec.org/a/eee/jbfina/v29y2005i5p1311-1327.html
- Yu, Rentzler & Wolf, "NASDAQ-100 Index Futures: Intraday Momentum or Reversal?", JOIM 3(3) 2005: https://www.joim.com/nasdaq-100-index-futures-intraday-momentum-reversal
- Cieslak, Morse & Vissing-Jorgensen, "Stock Returns over the FOMC Cycle", JF 74(5) 2019: https://papers.ssrn.com/abstract=2687614
- Golez & Jackwerth, "Pinning in the S&P 500 futures", JFE 106(3) 2012: https://ideas.repec.org/a/eee/jfinec/v106y2012i3p566-585.html
- Lou, Polk & Skouras, "A tug of war: overnight versus intraday expected returns", JFE 134(1) 2019.

## Bottom line for the owner
Edges that get published in journals are public, so they get traded away. Three of these five (the overnight drift, the opening reversal
and the FOMC cycle) worked in the 1990s-2010s samples and show nothing in NQ 2021-26 after costs. The authors of the overnight drift
say so themselves. The money in this repo still comes from LIT's own sweep entries, not from clock or calendar effects. Keep LIT + ATLAS as they are.
