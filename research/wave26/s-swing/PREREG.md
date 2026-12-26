# PREREG: s-swing, holding for days against simply holding (12-26, before any run)

Question: with own money (no prop rules), does any well-known "hold for days" rule on the Nasdaq beat simply holding it?
Prior work: every one of these families already failed on NQ 2021-26 alone as a prop trade (`docs/TESTED_AND_REJECTED.md`, s-trend, s-dailyrev,
s-calendar2, calendar C5). New reason to look again: 55 years of daily data instead of 5, no prop rules, and the honest rival (holding) instead of zero.

## Data (looked at so far: first / last rows and file sizes only, no returns)
| id | what | from |
|---|---|---|
| COMP | Nasdaq Composite close, FRED NASDAQCOM; dividends added from the official total-return index (NASDAQXCMP) from 2003-09-25, price only before | 1971-02-05 |
| NDX | Nasdaq-100 close, FRED NASDAQ100 (signals for NQ); total return NASDAQXNDX | 1986 / 1999 |
| SPX | S&P 500 close, FRED SP500 (signals for ES), price only | 2016-12 |
| NIK | Nikkei 225, FRED NIKKEI225, price only, idle cash earns 0: a market where holding failed for 34 years | 1971 used |
| NQ | `data/NQ_1d.csv` (back-adjusted futures), $2 a point per micro, P&L only | 2021-10-18 |
| ES | `data/ES_1d.csv`, $5 a point per micro. **Only from 2025-04-14**, not 2021 as the task row says | 2025-04-14 |
Idle cash earns the 3-month T-bill (FRED DTB3, previous day's rate). Bulk FRED files are not committed; the script downloads them.

## Timing and costs
- Price-signal rules: signal at close D, traded at close D+1 (one full day late: early Nasdaq closes are stale and a same-close fill is not real).
  Sensitivity: same close. Calendar rules are known in advance: traded at the exact close before the window.
- Index cost 0.05% of the amount traded per side; sensitivity 0.25%. Borrowed money (leverage) costs T-bill + 1% a year.
- NQ / ES: signal at the cash close D, fill at the open of the next futures session (18:00), 1 micro, $0.95 + 1 tick a side, plus one round trip each
  quarter when held across a roll. Holding pays the same roll cost.

## Rules (18, each with two neighbours = 54 variants). Long or cash, never short
| id | rule (main) | neighbours | published |
|---|---|---|---|
| T1 | hold while close > 200-day average | 150, 250 | Brock, Lakonishok, LeBaron 1992 |
| T2 | month end: hold while close > 10-month average | 8, 12 | Faber 2007 |
| T3 | month end: hold while the 12-month return beats T-bills | 9, 15 | Moskowitz, Ooi, Pedersen 2012 |
| T4 | hold while 50-day average > 200-day average | 40/160, 60/240 | 1992 (as T1) |
| T5 | buy a 55-day high close, sell a 20-day low close | 40/15, 70/25 | Faith 2007 |
| V1 | hold min(1, 15% / 20-day volatility) | 12%, 20% | Moreira, Muir 2017 |
| L1 | 2x while close > 200-day average, else cash | 1.5x, 3x | Gayed 2016 |
| D1 | above the 200-day, RSI(2) < 10: buy, sell when close > 5-day average | 5, 15 | Connors 2008 |
| D2 | above the 200-day, 3 down closes in a row: buy, same exit | 2, 4 | Connors 2008 |
| D3 | wait for 10% below the 252-day high, buy, hold 252 sessions | 5%, 20% | folk rule |
| D4 | after a day of -3% or worse hold 5 sessions | -2%, -4% | folk rule |
| M1 | turn of the month: last session + first 3 | first 2, first 4 | Lakonishok, Smidt 1988 |
| M2 | November to April | October to April, November to May | Bouman, Jacobsen 2002 |
| M3 | last session + first 9 of the month | 7, 11 | Ariel 1987 |
| M4 | out on Mondays (Friday close to Monday close) | out Mon + Tue, out Tue only | French 1980 |
| M5 | out in September | out Aug + Sep, out Sep + Oct | folk rule |
| M6 | hold only in years 3 and 4 of the US president's term | year 3 only, years 3 + 4 + 1 | Hirsch 1967 |
| C1 | November to April always, May to October only above the 200-day | 150, 250 | own mix of T1 + M2 |

## Pass bars (main variant decides, neighbours only confirm)
Halves: 1971-1998 and 1999-2026. "After publication" = from 1 January of the year after the date above (folk rules and C1: 1999 on).
- **MORE MONEY:** more money than holding on COMP in both halves AND after publication AND on NQ in 2021-25 and in each 2026 half; both neighbours
  beat holding over the full span; family-wide p < 0.05.
- **SMOOTHER:** worst drop at least one third smaller than holding AND a better Sharpe (over T-bills) in both halves AND after publication;
  both neighbours too over the full span; family-wide p < 0.05 on the Sharpe difference.
- p-value: slide the rule's own in/out calendar around the data (2,000 circular shifts, same time in the market, same trade lengths, at least 252 sessions
  away). Family-wide = the best of all 54 on the same shift, each scaled by its own spread. This is the luck check for 54 tries.
- NIK, SPX and ES are reported beside it: a pass that fails NIK is called "Nasdaq only".

## Also reported (no pass bar, counted separately)
1. Every decade; share of all 10-year and 5-year stretches in which the rule beat holding; block bootstrap range (60-day blocks) of the yearly gap.
2. After tax: sold within a year 24%, longer 15%, losses carried forward (illustration, not advice). Dividend sensitivity: +2% a year before 2003.
3. Savings plan, same dollars every month: buy at once / keep cash until 5%, 10%, 20% below the 252-day high (4 variants). Lump sum at once against 12 monthly parts.
4. In $ for $10,000 and for 1 MNQ / 1 MES, with the worst drop in $.

## Addendum A (after the data check, still before any rule was run)
- The official total-return files disagree with the price index by up to 1.8% on single days in 2003-2004 (reversed the next days). Dividends are
  therefore added from 2005-01-01 only; a later day that differs by more than 0.5% uses the price return.
- Every rule is scored from 1972-06-01, so each has its look-back (15 months). First half = 1972-06 to 1998-12.
- The shift test uses the whole span 1972-2026; "after publication" is a separate bar without its own p-value.

## Addendum B (AFTER the first run: 0 of 18 pass; these questions came out of the results, so they can explain but never rescue a rule)
1. Before against after publication: each rule's yearly gap to holding.
2. Double size above the 200-day (L1) against simply holding the same average size all the time (constant leverage).
3. Calmer rules (T1-T5, V1) against simply holding less stock with the rest in T-bills, sized to the same worst drop.
4. The seven big drops since 1972: what each trend rule lost in each.
5. How many years of data would prove a real edge of the size seen (power).
6. Holding itself: share of all 1, 3, 5, 10, 15, 20-year stretches that lost money; what past drops mean in $ for 1 MNQ at today's level.

## Addendum C (after addendum B: the one thing still standing is "trend rules cut the big drops"; try to break it)
1. Wobble: average length 100 to 300 (step 10) x traded 1 to 5 days late = 105 cells of T1 and 105 of L1, scored in both halves against holding.
2. Check-day luck: the 10-month rule (T2) checked on session 1 to 19 of the month instead of the last one = 19 cells.
3. Start-year luck: T1, T2, L1 and M5 against holding from every start year 1972 to 2016 to today.
4. T1 and L1 on NIK, NDX and SPX beside holding: same worst-drop cut?
5. L1 against holding 2 micros on NQ, and L1 paying a 2x fund's yearly fee of 1% more.

## Addendum D (after addendum C: two near misses keep beating holding, "out in September" and "double size above the 200-day"; attack both)
1. September: the same rule for each of the 12 months. Is September still special when the best of 12 months is allowed to win by luck (2,000 shifts, best of 12)?
   Also on NIK, and before / after 1999.
2. Double size as a real 2x fund: daily reset, T-bill + 1% financing, 1% fund fee, every sale taxed as in "after tax". In $ against holding after tax.
3. One micro with a small account: from every start day since 1972, how often would 1 MNQ at today's size have lost $10,000 / $20,000 / $30,000 / $40,000
   at some point within 1 year and 3 years of simply holding?

## Addendum E (after the report's first version: is "the 200-day rule cuts crashes" itself better than luck, and does it survive tax?)
1. Worst drop of T1, T2, T4, T5 against 2,000 circular shifts of the same in/out calendar (same time in the market), on COMP, on NIK and on NDX; also 1999-2026 alone.
   Best of the 4 on the same shift for the family. Second measure: average of the 7 / all losses over 20% is not used; one measure only, the worst drop.
2. After tax (24% / 15%): T1 against holding less stock (constant 56%, rebalanced each January) and against half holding, half T1 (two separate pots).
3. The same in a tax-free account.
