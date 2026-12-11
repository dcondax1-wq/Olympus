# freq-b RESULT: REJECT. No EMA / MACD / S/R strategy trades 5+ a week AND makes money in 2021-25.
- Pick (best Jan-Jun 2026, as pre-registered): EMA ribbon 8/13/21 pullback with the 1h trend, 3R, any hour, $250 a trade (MNQ).
- Jan-Jun 2026 +$2,945/mo (PF 1.32, 15 trades/wk) -> Jul-Dec 2026 +$875/mo (PF 1.09) -> 2021-25 -$752/mo (PF 0.94, max DD -$53,325).
- At the measured +4.9 ticks a trade: Jul-Dec +$396/mo, 2021-25 -$2,069/mo. Only 2025 is positive in 2021-25 (+$13.3k); 2021-22 -$25.7k, 2024 -$23.0k.
- Eval: 25K pass 54% / fail 44% in 10 days (Jan-Jun), 38% / 59% (Jul-Dec), 24% / 76% (2021-25): a coin flip that gets worse, not a pass machine.
- 0 of 24 variants are profitable (PF > 1.05) in all three spans. More trades = more cost; the edge per trade is ~0 (2021-25 +0.02R before costs).

## Method
Pre-registered in DESIGN.md (commit 4361a164) before any result: 24 variants, NQ1! 5m, entries 18:00-15:30 ET, flat 15:55,
next-open entry +1 tick, stop exit -1 tick, $1.90 RT per micro, $250 risk (25K) / $500 (50K), max 4 trades a day.
Pick on 2026 H1 (Jan-Jun), check H2 (Jul 1 - Dec 3) and 2021-10-18..2025-12-31. Code: `python -X utf8 research/wave1211/freq-b/freqb.py`.

## All 24 ($/month at $250 a trade; trades/week ~ the same in all spans)
| variant | /wk | H1 PF | H1 $/mo | H2 PF | H2 $/mo | 2021-25 PF | 2021-25 $/mo |
|---|---|---|---|---|---|---|---|
| F1 ribbon 8/13/21 1.5R | 17 | 1.06 | 528 | 1.15 | 1,325 | 0.88 | -1,327 |
| F1 ribbon 8/13/21 2R | 16 | 1.13 | 1,267 | 1.13 | 1,184 | 0.89 | -1,297 |
| **F1 ribbon 8/13/21 3R (pick)** | 15 | 1.32 | 2,945 | 1.09 | 875 | 0.94 | -752 |
| F1 ribbon 9/21/50 1.5R | 15 | 0.98 | -175 | 1.20 | 1,552 | 0.90 | -931 |
| F1 ribbon 9/21/50 2R | 14 | 0.99 | -93 | 1.17 | 1,389 | 0.91 | -888 |
| F1 ribbon 9/21/50 3R | 14 | 1.06 | 546 | 1.13 | 1,068 | 0.93 | -720 |
| F2 MACD cross below/above 0, 1.5R | 13 | 1.04 | 281 | 1.07 | 496 | 0.89 | -928 |
| F2 MACD cross below/above 0, 2R | 13 | 1.03 | 228 | 1.14 | 1,015 | 0.92 | -775 |
| F2 MACD cross below/above 0, 3R | 12 | 1.02 | 158 | 1.16 | 1,243 | 0.91 | -925 |
| F2 MACD cross any, 1.5R | 17 | 0.96 | -374 | 1.01 | 55 | 0.94 | -696 |
| F2 MACD cross any, 2R | 17 | 1.03 | 347 | 1.11 | 1,051 | 0.95 | -613 |
| F2 MACD cross any, 3R | 16 | 1.03 | 320 | 1.18 | 1,694 | 0.97 | -336 |
| F3 S/R flip retest + 1h trend 1.5R | 13 | 1.05 | 416 | 0.69 | -2,873 | 0.75 | -2,489 |
| F3 S/R flip retest + 1h trend 2R | 13 | 1.00 | -25 | 0.78 | -2,154 | 0.80 | -2,143 |
| F3 S/R flip retest + 1h trend 3R | 13 | 0.96 | -405 | 0.87 | -1,389 | 0.84 | -1,815 |
| F3 S/R flip retest any 1.5R | 19 | 0.89 | -1,329 | 0.66 | -4,591 | 0.73 | -3,860 |
| F3 S/R flip retest any 2R | 19 | 0.82 | -2,430 | 0.76 | -3,509 | 0.75 | -3,865 |
| F3 S/R flip retest any 3R | 19 | 0.83 | -2,549 | 0.88 | -1,900 | 0.79 | -3,562 |
| F4 EMA+MACD hist rising+level 1.5R | 1.3 | 0.67 | -245 | 0.68 | -423 | 0.84 | -136 |
| F4 EMA+MACD hist rising+level 2R | 1.3 | 0.51 | -421 | 0.55 | -666 | 0.91 | -80 |
| F4 EMA+MACD hist rising+level 3R | 1.3 | 0.44 | -522 | 0.72 | -420 | 1.03 | 26 |
| F4 EMA+MACD cross+level (x3 targets) | 0.0-0.4 | - | ~-27 | <1 | -14..-74 | ~1 | ~0 |

## Pick in detail (F1 ribbon 8/13/21, 3R, $250)
| span | trades/wk | win % | PF | net $ | $/mo | max DD $ |
|---|---|---|---|---|---|---|
| Jan-Jun 2026 | 15.0 | 35.0 | 1.32 | +17,414 | +2,945 | -3,800 |
| Jul-Dec 3 2026 | 15.9 | 30.5 | 1.09 | +4,453 | +875 | -4,803 |
| 2021-25 | 15.7 | 28.2 | 0.94 | -37,921 | -752 | -53,325 |
| Jul-Dec, +4.9 ticks | | | 1.04 | +2,016 | +396 | -5,560 |
| 2021-25, +4.9 ticks | | | 0.84 | -104,308 | -2,069 | -114,628 |
Years 2021-25: 2021-22 -$25,696, 2023 -$2,500, 2024 -$23,027, 2025 +$13,303 (1 of 4 positive; rule needed 3).

Eval speed (start every trading day): 
| span | 25K $250: median days / pass10 / fail10 / pass30 / fail30 | 50K $500 |
|---|---|---|
| Jan-Jun | 4 / 54% / 44% / 55% / 45% | 3 / 53% / 46% / 53% / 46% |
| Jul-Dec | 5 / 38% / 59% / 38% / 61% | 4 / 41% / 54% / 43% / 54% |
| 2021-25 | 3 / 24% / 76% / 24% / 76% | 3 / 24% / 76% / 24% / 76% |

Placebo (same entries, random side, 200 runs, Jul-Dec + 2021-25): real -$33,467 vs random median -$80,271, p 0.015. The side
pick carries a little information, but 15 trades a week of costs eat it: the trade is a loser after costs.

## Why it fails (plain)
Same split every earlier lane found: 2026 trends well on 5m (EMA pullbacks win), 2021-24 chops (they lose). Trading more often
multiplies the costs (~$12/trade at 3-6 micros) on an edge of ~0.02R. S/R break-and-retest at any hour is the worst family
(PF 0.66-0.88 in Jul-Dec). The EMA+MACD+level confluence filter cuts trades to 0-2 a week and still loses: confluence did not help.
Verdict: REJECT, nothing to propose. Add to docs/TESTED_AND_REJECTED.md (lead).
