# Lane momentum: trend following and momentum on NQ, night of 12-28

**Short answer:** none of the 13 textbook trend rules earns its keep on 1 MNQ. Two simpler things did, and both survived the attack: **being long on Mondays**, and **taking hourly breakouts only in the day session**.
Both were found by looking at the results, so they are leads for a paper log, not winners. Nothing here goes on a real account.

All money: 1 MNQ, $1.90 a round trip, entries 4 ticks worse, stops 2 ticks worse, Oct 2021 to Dec 23 2026. "Worst fills" = 8 and 4 ticks.

## The two leads, beside the noise-area rule we already have
| | trades a week | win % | profit factor 2021-25 / 2026 | $ a month 2021-25 / 2026 | at worst fills | worst drop | losing months | fresh 50K eval passes in a year (no edge) | median days |
|---|---|---|---|---|---|---|---|---|---|
| **MONDAY** | 1.0 | 60 | 1.46 / 2.50 | +$231 / +$1,134 | +$221 / +$1,123 | $4,263 | 24 of 63 | 57% (22%) | 88 |
| **DAY20** | 2.5 | 47 | 1.16 / 1.53 | +$150 / +$405 | +$120 / +$386 | $4,632 | 29 of 63 | 43% (17%) | 136 |
| Noise area (research/noise27, not re-tested) | 5.5 | 32 | 1.27 / 1.28 | +$245 / +$393 | see its report | $2,355 | | 59% (20%) | 128 |
| All three, 1 MNQ each | 8.9 | 39 | 1.26 / 1.66 | +$623 / +$1,933 | | $4,896 | 19 of 63 | 55% (22%) | 38 |

- Adding the leads makes the eval **faster (38 days against 128), not safer**: 45 in 100 still fail. "All three" was put together after seeing each part, so expect less than it shows.
- The noise report's 73% and 72 days were for an account already part of the way to its target. These start from zero.

### MONDAY, exact rule
Buy 1 MNQ at the Sunday 18:00 ET open. Sell at 15:55 ET on Monday. No target. No stop in the test; a 2% stop gives about the same (+$10,145 and +$13,901 against +$11,980 and +$13,719).
- **For it:** every year but 2022 made money (2021 +$813, 2022 -$2,220, 2023 +$3,612, 2024 +$2,620, 2025 +$7,155, 2026 +$13,719). Still +$11,079 without its 10 best Mondays. ES agrees (+$9,160 on 88 Mondays, its other days -$4,431).
  Shuffling the weekday names does as well as the best of five in 6 of 1,000 tries.
- **Against it:** on 2021-25 alone that is 160 in 1,000, so 2026 carries it. The five Mondays since the Nov 22 weekday test here: +$1,436 in total, but the last three all lost.
  It is only long: a falling market like 2022 loses. One Monday was $2,078 down at its worst point, which is a dead 50K eval by itself; use the 2% stop.
  A test here on the Nasdaq since 1972 found Mondays bad for decades and only slightly good since about 1980. I know of no solid reason why it should last.

### DAY20, exact rule
1. Hourly bars on the hour, all sessions. Buy stop one tick above the high of the last 20 closed hours, sell stop one tick below the low.
2. Take it only if it triggers between 09:30 and 15:55 ET.
3. Skip it if the last breakout signal, day or night, taken or not, would have won (the Turtle rule).
4. Stop: 2 x the 20-hour average range from the entry. Out earlier if price touches the lowest low (long) or highest high (short) of the last 10 closed hours. Flat 15:55, never carried on at 18:00.
- **For it:** all 12 ways of starting the hour (:00, :05 ... :55) make money in 2021-25 and in 2026. 101 of 126 neighbour settings make money in 2021-25. Five minutes late keeps 84% of the money. Without its 10 best trades it still makes +$2,976. Random entries do as well 14 times in 1,000.
  A second program, written apart, gave the same 669 trades to the dollar; 2026 walked on 1-minute bars gives $4,836 against $4,802.
- **Against it:** it was cut out of a rule that failed. The middle neighbour made only about $100 a month in 2021-25 and $40 in 2026 (69 of 126 positive), so **expect about $100 a month, not $400**. 2023 and 2024 lost. ES loses (-$1,621).
  Longs lost $1,377 in 2021-25; the shorts made it. It shares 58% of its days with the noise area, usually on the same side.

## The 13 textbook rules
p = how often random entries do as well (under 0.05 is good). Eval = fresh 50K passes in a year (no edge).

| rule | trades a week | profit factor 21-25 / 26 | $ a month 21-25 / 26 | worst drop | p | ES $ | eval |
|---|---|---|---|---|---|---|---|
| Turtle 20/10, hourly | 6.6 | 1.01 / 1.25 | +13 / +972 | 10,763 | 0.04 | -10,487 | 29% (21%) |
| Turtle 55/20, hourly | 5.3 | 1.02 / 0.93 | +46 / -322 | 18,844 | 0.47 | -11,015 | 25% (26%) |
| 20/10 break with a 50/200 average filter | 5.2 | 0.97 / 1.00 | -64 / -16 | 12,446 | 0.44 | -7,018 | 22% (24%) |
| 50/200 average cross, 2 ATR stop, hourly | 3.1 | 1.09 / 1.10 | +157 / +315 | 9,133 | 0.19 | +1,863 | 35% (28%) |
| Three-speed trend blend, hourly | 6.3 | 1.00 / 1.14 | +17 / +903 | 16,351 | 0.18 | -6,577 | 30% (26%) |
| Vote of three speeds, hourly | 5.9 | 1.01 / 1.00 | +16 / -14 | 16,220 | 0.34 | -10,217 | 26% (25%) |
| 1 / 3 / 12-month momentum, daily | 4.1 | 1.04 / 0.93 | +104 / -475 | 18,046 | 0.67 | -128 | 27% (27%) |
| Long above the 200-day average | 3.3 | 1.08 / 1.01 | +152 / +60 | 9,253 | none | +392 | 30% (26%) |
| Turtle 20/10, daily | 2.0 | 0.85 / 0.68 | -214 / -807 | 21,532 | 0.95 | -4,949 | 13% (25%) |
| Turtle 55/20, daily | 3.0 | 0.94 / 0.94 | -138 / -209 | 15,426 | 0.78 | -4,857 | 24% (29%) |
| Overnight drift, 18:00 to 09:30 long | 5.0 | 1.01 / 1.09 | +22 / +342 | 10,958 | none | +4,242 | 26% (22%) |
| First half hour predicts the last (Gao) | 4.7 | 0.80 / 0.88 | -136 / -99 | 8,268 | 0.87 | -4,103 | 0% (3%) |
| The same, when 15:00-15:30 agrees | 2.5 | 0.75 / 0.76 | -86 / -114 | 7,279 | 0.96 | -2,481 | 0% (0%) |
| Yardstick: simply long every session | 5.0 | 1.03 / 1.05 | +97 / +294 | 14,074 | none | +4,729 | 25% (23%) |

- The 50/200 cross made money in every calendar year, but only 4 of its 9 neighbours did in 2021-25 (20/100 loses $11,821). That is a lucky peak, the kind of tuning the owner is tired of.
- "Long above the 200-day" is just the market going up: $9 a month is left once that is taken out.
- Turn of the month: -$555 in 2021-25, +$8,914 in 2026.

## What this teaches
1. **More trades is not the cure.** These rules trade 3 to 6 times a week. Before costs the hourly ones made $42 to $217 a month in 2021-25; costs took $60 to $133 of that.
2. **Breakouts paid by day, not by night, in 2021-25.** For all five hourly breakout and blend rules, day entries made $4,871 to $8,186 and night entries lost $4,988 to $8,169. In 2026 nights paid for two of the five, so this is a lean, not a law.
3. **VIX and the 200-day average do not help the noise-area rule.** It earns the same above the 200-day ($9.0 a trade) as below ($8.8) in 2021-25. Yesterday's VIX shows no steady pattern.
4. **Five years is too short to prove a normal trend edge.** With a Sharpe of 0.5, a real edge passes a 5-in-100 test here only 31% of the time; at 0.3, 17%. The noise area is at 1.2, Monday 1.3, DAY20 0.8.

## Were we back-testing wrong? Two errors found
1. **The "random entries on the same days, same stop" check is unfair to breakouts.** Those days were picked because price moved, which nobody knows beforehand. Before costs random entries must make about $0; this version made +$14,326. Moved 1 to 20 days later: +$2,753, still slightly generous.
   The shared harness already has the fix (`placebo_later`). It moves DAY20's p from 0.47 to 0.01 and the hourly Turtle's from 0.31 to 0.04. The noise area passes either way. `null.py`.
2. **The hourly Turtle on our WATCH list (s-trend C8s) was too good.** It never checked whether the stop was hit inside the entry bar. My engine gives its 993 trades and $10,449 back to within $8 with that check left out.
   With real fills it is +$13 a month in 2021-25, at best +$140 if none of those stops was really hit. Take it off WATCH.

## Old momentum rules at real fills (for the book lane)
42 older trade lists re-priced to 1 MNQ: 15 made money in both 2021-25 and 2026; luck alone gives about 10. A good 2021-25 barely predicts 2026 (rank correlation 0.17, p 0.33).
Choosing on 2021-25 only, then reading 2026, 1 MNQ per rule:

| profit factor needed in 2021-25 | rules | trades a week | $ a month 2021-25 | $ a month 2026 | worst drop 2026 |
|---|---|---|---|---|---|
| 1.10 | 9 | 25.4 | 1,451 | -290 | 17,675 |
| 1.15 | 6 | 17.2 | 1,050 | +452 | 7,518 |
| 1.20 | 4: noise area, s-ibext, O5, T3 | 10.2 | 706 | +1,087 | 5,244 |
| 1.30 | 2: s-ibext, O5 | 2.9 | 389 | +773 | 3,725 |

Best two besides the noise area: **s-ibext** (1.7 a week, 1.39 / 1.74, positive in 10 of 11 half-years, moves with the noise area 0.42) and **O5** open drive or fade after a big gap (1.2 a week, 1.56 / 1.27, lost $535 in Jan-Jun 2026). Neither was attacked again tonight.

## How many tries
23 ideas (13 rules, 4 day-session cuts, 5 weekdays, turn of the month) and about 550 settings counting every neighbour and clock. The deflated Sharpe score (0.95 is a pass) after 23 tries is 0.89 for Monday and 0.49 for DAY20; after 500 tries 0.51 and 0.13. Neither passes.
Changes after the first run are in PREREG.md as dated addenda: the entry-bar rule, the repaired random test, and that both leads were found by looking. The clock test also ran on the 50/200 cross (72 versions, not 60).

## Next
`forward.py` is a frozen paper log from 2026-12-29 (no orders). The marks, written before its first trade: MONDAY 52 Mondays, at least +$2,500, stopped at -$4,300. DAY20 130 trades, at least +$1,200, stopped at -$4,700.
A real Monday edge passes 76 in 100, a dead one 24; for DAY20 it is 66 and 34. So paper can throw these out, but one year cannot prove them. The nightly job has to be told to run it; that is not done.

**Not checked:** real fills at the Sunday 18:00 open (charged 4 ticks, could be worse); breakouts at 08:30 news; ES before April 2025; any other market, which is where trend following really makes its money.

Rerun: `python -X utf8 research/night1228/momentum/run.py` (one minute; needs numpy, pandas, numba, scipy), then `second_look.py`. Numbers: `results.json`. Trades: `trades_MONDAY.csv`, `trades_DAY20.csv`, `trades_MA.csv`.
