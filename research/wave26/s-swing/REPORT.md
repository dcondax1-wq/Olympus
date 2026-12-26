# Holding for days against simply holding (s-swing, 12-26)

**Answer: nothing passed. 0 of 18 well-known rules (54 variants) beat simply holding the Nasdaq by the bars written down before the run.**
One thing did hold up when attacked: slow trend rules cut the worst crash by about a third to a half. That costs money, it does not make it. This is a test on old prices, not advice, and nothing changes live.
No effect on evals or the first payout: MFFU does not allow holding overnight, so this is only about own money one day.

| Question | Result |
|---|---|
| $10,000 simply held since June 1972 | $2.33M before tax, $1.99M after tax, but -78% on the way (2000 to 2002) |
| 200-day average rule | $3.59M before tax, **$1.38M after tax** (24% short / 15% long). Worst drop -52% |
| Ahead of holding when started in 1990 or later | 0 of 27 start years |
| Buying dips for a few days | $56k to $131k. Money sits idle, so it misses the climb |
| Turn of the month | Real until it was published in 1988 (+4.8% a year), then -5.4% a year behind holding |
| Saving $500 a month: wait for a dip or buy at once | The same: $25.1M at once, $24.9M to $25.2M waiting. Over 20-year stretches a 20% dip-waiter ended 12% behind (middle case) |
| All the money at once or over 12 months | At once won 66% of 643 starts, by 4% on average; its worst year was -60% against -46% |

## Every rule
$10,000 from June 1972 to 24 Dec 2026, costs in, before tax. "After the book" = yearly gap to holding since the rule was published.
"10-year wins" = share of all 10-year stretches it beat holding. MNQ = one micro on `data/NQ_1d.csv`, Oct 2021 to Dec 2026, $1.90 + 1 tick a side.
"Luck" = chance that the best of 54 tries does this well with random timing (under 0.05 is good).

| Rule | $10,000 became | A year | Worst drop | After the book | 10-year wins | 1 MNQ $ a month | MNQ worst drop | Luck |
|---|---|---|---|---|---|---|---|---|
| **Simply hold** | **$2.33M** | **10.5%** | **-78%** | | | **$281** | **-$12,426** | |
| Double size above the 200-day average, else out (L1) | $26.67M | 15.6% | -82% | +9.0% | 85% | $495 | -$20,990 | 0.42 |
| Out in September (M5) | $4.41M | 11.8% | -67% | +2.0% | 71% | $271 | -$13,871 | 0.39 |
| Hold only above the 200-day average (T1) | $3.59M | 11.4% | -52% | -1.3% | 49% | $248 | -$10,495 | 0.64 |
| Winter always, summer only above the 200-day (C1) | $3.52M | 11.3% | -71% | -0.1% | 59% | $295 | -$12,426 | 0.84 |
| Out on Mondays (M4) | $2.67M | 10.8% | -66% | -1.4% | 42% | -$235 | -$21,030 | 0.00 |
| Hold only above the 10-month average, checked monthly (T2) | $2.60M | 10.7% | -49% | -3.5% | 36% | $179 | -$12,426 | 0.93 |
| Buy 55-day highs, sell 20-day lows (T5) | $2.21M | 10.4% | -28% | -7.0% | 57% | $150 | -$7,681 | 0.29 |
| Only years 3 and 4 of a president's term (M6) | $2.14M | 10.3% | -54% | -0.2% | 35% | $270 | -$6,084 | 0.70 |
| Golden cross: 50-day above 200-day (T4) | $2.05M | 10.2% | -39% | +0.2% | 30% | $197 | -$12,426 | 0.99 |
| Hold less when it gets wild (15% volatility) (V1) | $2.01M | 10.2% | -56% | -3.7% | 50% | $223 | -$8,930 | 0.99 |
| Hold only when the last 12 months beat T-bills (T3) | $1.64M | 9.8% | -49% | -4.8% | 29% | $248 | -$12,426 | 1.00 |
| November to April only (M2) | $1.56M | 9.7% | -62% | -6.9% | 49% | $18 | -$12,354 | 0.86 |
| Wait for a 10% drop, then hold a year (D3) | $1.17M | 9.1% | -73% | -2.4% | 34% | $313 | -$12,426 | 1.00 |
| First half of the month only (M3) | $1.03M | 8.9% | -54% | -4.7% | 40% | $181 | -$13,778 | 0.43 |
| Turn of the month only (4 days) (M1) | $732k | 8.2% | -30% | -5.4% | 43% | $124 | -$5,367 | 0.02 |
| Buy after a -3% day, hold 5 days (D4) | $131k | 4.8% | -62% | -7.1% | 4% | $166 | -$4,906 | 1.00 |
| Buy sharp 2-day dips in an uptrend (D1) | $90k | 4.1% | -33% | -13.0% | 8% | $175 | -$4,319 | 1.00 |
| Buy 3 red days in an uptrend (D2) | $56k | 3.2% | -33% | -14.9% | 9% | $183 | -$4,092 | 1.00 |

- Out on Mondays and the turn of the month beat luck over the whole span, but all of it comes from the years before publication. Mondays lost $235 a month on MNQ.
- "Double size" uses 2 micros. Holding 2 micros made more: $34,907 against $30,781.
- ES: daily bars start in April 2025, not 2021, so it is a small check. Holding 1 MES made $7,591 (worst drop -$4,970). Only waiting for a 5% dip (a neighbour, $8,619) and the
  double-size rules ($9,310 at 2x, $13,964 at 3x) made more.

![growth](../../design/wave-1226/s-swing/growth.webp)
![faded](../../design/wave-1226/s-swing/faded.webp)

## The three near misses, attacked
**1. Slow trend rules cut the big crashes. This is the one effect that beat random timing, but it was checked after the first results, so it is a strong lead, not a pass.**
- The 200-day rule lost less than holding in all 7 big drops: 1973-74 +3% against -60%, 2000-02 -48% against -78%, 2007-09 -17% against -55%, 2021-22 -9% against -36%.
- Worst drop against 2,000 random timings with the same time in the market (p = chance, best of 4 rules counted):

| Market | Hold | 200-day rule | Golden cross (50 / 200) | Random timing, middle |
|---|---|---|---|---|
| Nasdaq 1972-2026 | -78% | -52% (p 0.13) | -39% (p 0.02) | -70% |
| Nasdaq-100 1987-2026 | -83% | -39% (p 0.001) | -40% (p 0.001) | -77% |
| Japan 1972-2026 | -82% | -41% (p 0.01) | -46% (p 0.02) | -73% to -74% |

- The price, $10,000 after tax:

| | since 1972 | since 1999 | worst drop |
|---|---|---|---|
| Hold everything | $1.99M | $121,000 | -78% |
| Half holding, half 200-day rule | $1.68M | $104,000 | -60% to -63% |
| 200-day rule | $1.38M | $86,000 | -52% |
| Hold 56%, rest in T-bills | $0.56M | $60,000 | -52% |

- So for someone who cannot sit through a -78%, the rule beat simply holding less. For someone who can, holding won.
- 105 other settings (100 to 300 days, 1 to 5 days late): worst drop a third smaller in 100% of them in 1972-98 and 84% in 1999-2026. More money than holding in both halves: only 45%.
- Against it: the 200-day rule failed the "smoother" bar set in advance. The 1999-2026 drop was -52.2% (needed -52.0%), the 150-day neighbour fell 59%, and on return for
  the risk taken the best of 54 random timings does as well 14% of the time. There are only 7 big drops to learn from.
- Its extra money is mostly from 1972 to 1986, when index prices were stale (day-to-day follow-through +0.32, now -0.10). Nobody could trade that.

**2. Out in September is luck.** One month has to be the worst. The best of 12 months does this well by chance 21% of the time. Without 2000, 2001 and 2008 the gap falls from 1.2% to 0.3% a year.

**3. Double size above the 200-day, else out: the only rule that kept making more money. It is a bigger bet, not a free edge.**
- As a real 2x fund with fees and tax: $205,000 against $121,000 for holding (1999 to 2026).
- The price was a drop of **-82%**: $10,000 becomes $1,800, and 15 years to get back.
- It lost to holding in the 2010s and on the S&P 500 since 2018. Luck check 0.42. It fails.

## If he ever holds one micro
One MNQ is $55,766 of Nasdaq today. A repeat of 2021-22 would cost $19,832; of 2007-09 $29,766; of 2000-02 $45,950.

| Loss reached at some point | within 1 year | within 3 years |
|---|---|---|
| $10,000 | 26% of start days | 40% |
| $20,000 | 7% | 18% |
| $30,000 | 2% | 6% |

Holding the index itself lost money in 23% of 1-year stretches, 10% of 5-year, 5% of 10-year and none of the 15-year stretches since 1972. Japan is the warning: 33 years under water.

## What this cannot prove
- A rule that differs this much from holding needs about 1,450 years of data to prove a 1% a year edge. So "not proven" is not "proven useless".
- 1972 to 1998 is an index nobody could buy as one thing. Dividends are missing before 2005, which favours the rules a little.
- Stretches and start years overlap, so those shares are descriptions, not independent tries. Tax rates are an example, and a tax-free account removes that cost.
- "After the book" also means other markets and other years. Part of the fade can be luck.

## Checks
- Rules, costs and pass bars were committed before the first run (`a3709da1`), addendum A before any rule was scored. Addenda B to E came after results and can only explain.
- No look-ahead: cutting off the future changes no past position in any of the 54 variants (`tests/test_w26_s-swing.py`).
- Holding, four index rules and the MNQ 200-day run were rebuilt from the raw files with separate code: same numbers.
- Tries counted: 54 rule variants, 4 savings plans, 210 wobble cells, 19 check days, 12 months, 16 crash checks.
- Re-run: `python -X utf8 research/wave26/s-swing/run.py`, then `follow.py`, `stress.py`, `attack.py`, `insure.py`, `chart.py` (about a minute; downloads FRED files, not committed).
