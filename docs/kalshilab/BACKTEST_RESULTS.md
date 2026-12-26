# Kalshi Lab: test results (2026-12-26T00:14Z)

Written by `research/kalshilab/gen.py` from the result files beside it. Profit is per $1 paid, after the exact fee and the spread. Brackets = 95% range (whole days redrawn 4,000 times).

## In plain words
- **18,931 settled markets** that no earlier study here had seen (closed Nov 11 - Dec 25 2026): 12,918 temperature, 6,013 of 10 other kinds.
- **100 price / time / kind cells were counted. 0 beat the luck bar on the older part, 0 survived the newer part.** So no price pattern is worth buying.
- Every variant counts: 100 price cells + 25 temperature rules + 15 checks on older data + 6 other-metal cells = **146 looks**.
- Buying at random costs -4.3% (temperature) and -4.3% (the rest, 24 h before the end): that is the bill any idea must beat.
- The one rule still ahead on days after it was found is the gold and silver clock, and it is small.

## 1. Gold and silver clock (rule frozen before; three bets a weekday)
| Period | Bets | Won | Price | Per $1 | Worst fall at $2.50 a bet |
|---|---|---|---|---|---|
| pick Aug 3-Oct 2 | 131 | 69% | 52c | +33.2% (+15.0% to +50.2%) | $12.17 |
| check Oct 5-Dec 4 | 131 | 76% | 52c | +44.7% (+26.0% to +61.3%) | $15.06 |
| forward Dec 7-24 (new, read once) | 37 | 65% | 55c | +21.3% (-6.8% to +52.0%) | $9.39 |
| after discovery Nov 19-Dec 24 | 69 | 65% | 53c | +23.6% (+3.9% to +44.0%) | $9.39 |

Aug 3 - Nov 18 is where the idea was found, so those rows are not proof. Each leg on Dec 7 - 24 (silver 05:15 and 16:00 were already paper-only):

| Leg | Per $1 |
|---|---|
| gold_0530_down | +9.6% (-43.5% to +57.3%), n 13 |
| gold_1700_up | +45.8% (-2.1% to +89.3%), n 13 |
| silver_1700_up | +5.1% (-54.5% to +69.1%), n 11 |
| silver_0530_down | +24.5% (-30.8% to +72.6%), n 14 |
| silver_1615_down | -66.2% (-103.8% to -22.8%), n 12 |

**Does the clock work on other metals?** Same two windows, same sides, never looked at before (6 cells, all shown):

| Market | Per $1 |
|---|---|
| KXPLATINUM15M 05:15 DOWN | +4.1% (-31.1% to +39.5%), n 30 |
| KXPLATINUM15M 16:45 UP | +6.4% (-33.2% to +46.6%), n 27 |
| KXPALLADIUM15M 05:15 DOWN | -6.9% (-40.9% to +26.8%), n 31 |
| KXPALLADIUM15M 16:45 UP | -8.2% (-41.7% to +25.6%), n 29 |
| KXCOPPER15M 05:15 DOWN | +5.1% (-27.3% to +38.5%), n 32 |
| KXCOPPER15M 16:45 UP | +5.2% (-30.4% to +38.7%), n 28 |
| all six together | +0.8% (-15.4% to +16.8%), n 177 |

No. If the reason were a general metals habit it should show here. That lowers our trust in the gold and silver result.

## 2. Temperature markets
2,153 city-days, 48 series, hourly quotes. Price 28 h before the close (evening before) and 17 h (morning).

| Rule | All | Nov 11 - Dec 4 | Dec 5 - 25 |
|---|---|---|---|
| buy everything (control) | -4.3% (-4.4% to -4.2%), n 34,879 | -4.0% | -4.7% |
| fade the forecast by 10c+ with a resting order, evening | +1.2% (-1.1% to +3.5%), n 2,512 | +1.1% | +1.3% |
| fade the forecast by 10c+ with a resting order, morning | -0.1% (-2.5% to +2.2%), n 2,083 | +1.1% | -1.5% |
| fade the forecast by 10c+, evening | +0.1% (-1.7% to +1.9%), n 2,922 | +0.5% | -0.3% |
| fade the forecast by 10c+, morning | -0.6% (-2.5% to +1.3%), n 2,459 | -0.3% | -1.0% |
| fade the forecast by 15c+ with a resting order, evening | +1.5% (-1.2% to +4.3%), n 1,715 | +0.6% | +2.4% |
| fade the forecast by 15c+ with a resting order, morning | -0.4% (-2.8% to +1.9%), n 1,563 | -0.3% | -0.4% |
| fade the forecast by 15c+, evening | +1.2% (-0.9% to +3.3%), n 1,949 | +1.2% | +1.1% |
| fade the forecast by 15c+, morning | -1.1% (-3.0% to +0.7%), n 1,857 | -1.5% | -0.5% |
| fade the forecast by 5c+ with a resting order, evening | +0.9% (-1.1% to +2.9%), n 3,494 | +0.9% | +0.9% |
| fade the forecast by 5c+ with a resting order, morning | -0.7% (-2.8% to +1.5%), n 2,757 | +0.3% | -1.8% |
| fade the forecast by 5c+, evening | +0.2% (-1.3% to +1.7%), n 4,160 | +0.5% | -0.2% |
| fade the forecast by 5c+, morning | -0.8% (-2.5% to +0.8%), n 3,199 | -0.7% | -0.9% |
| maker: NWS forecast says 10c+ too cheap, evening | -13.8% (-17.9% to -9.6%), n 2,908 | -14.5% | -13.0% |
| maker: NWS forecast says 10c+ too cheap, morning | -10.4% (-16.2% to -3.9%), n 2,185 | -13.0% | -7.5% |
| maker: NWS forecast says 15c+ too cheap, evening | -14.3% (-19.6% to -9.1%), n 2,084 | -13.7% | -15.0% |
| maker: NWS forecast says 15c+ too cheap, morning | -11.7% (-18.6% to -4.4%), n 1,697 | -10.6% | -13.0% |
| maker: NWS forecast says 5c+ too cheap, evening | -11.7% (-15.1% to -8.1%), n 3,865 | -14.1% | -9.1% |
| maker: NWS forecast says 5c+ too cheap, morning | -7.5% (-11.8% to -2.7%), n 2,782 | -8.3% | -6.6% |
| maker: rest at every best bid (through fills) | -3.1% (-3.6% to -2.6%), n 19,454 | -3.0% | -3.2% |
| taker: NWS forecast says 10c+ too cheap, evening | -15.0% (-19.7% to -10.5%), n 3,157 | -16.0% | -14.1% |
| taker: NWS forecast says 10c+ too cheap, morning | -17.1% (-23.1% to -10.8%), n 3,963 | -18.4% | -15.6% |
| taker: NWS forecast says 15c+ too cheap, evening | -17.4% (-22.7% to -12.4%), n 2,072 | -18.0% | -16.9% |
| taker: NWS forecast says 15c+ too cheap, morning | -16.2% (-22.2% to -9.8%), n 2,984 | -14.8% | -17.6% |
| taker: NWS forecast says 5c+ too cheap, evening | -14.9% (-18.9% to -11.1%), n 4,641 | -15.6% | -14.1% |
| taker: NWS forecast says 5c+ too cheap, morning | -15.7% (-20.5% to -10.6%), n 5,260 | -16.1% | -15.3% |

Who forecasts better (Brier, lower wins):

| Price time | Market | Forecast | Weight worth giving the forecast |
|---|---|---|---|
| evening (newer part, n 4,361) | 0.07909 | 0.11225 | 0.0 |
| morning (newer part, n 4,314) | 0.05782 | 0.10839 | 0.0 |

**Betting against the forecast.** The rows named 'fade' came from looking at this very data, so they needed a check elsewhere. On Jun 1 - Nov 9 2026 (the earlier study's quotes, buying at the ask):

| Gap | Per $1 |
|---|---|
| evening 5c+ | -1.0% (-2.6% to +0.4%), n 5,412 |
| evening 10c+ | -0.1% (-2.2% to +1.8%), n 3,405 |
| evening 15c+ | +0.4% (-2.4% to +2.9%), n 2,011 |
| morning 5c+ | -2.5% (-4.3% to -0.9%), n 4,907 |
| morning 10c+ | -1.8% (-3.9% to +0.1%), n 3,278 |
| morning 15c+ | -1.8% (-4.5% to +0.7%), n 2,141 |

So it roughly pays its own costs and no more. Resting the order looks 1 to 2 points better, but the range still includes zero. All 15 cells: `research/kalshilab/fade_check.json`.

**Settlement check.** These markets now settle on The Weather Company. Its number equalled the National Weather Service climate report on 1,796 of 1,797 city-days. Different: KXHIGHTHOU-26DEC04: 86 paid, report said 88.

**Sets that must add up.** 28 moments (on 25 city-days) in 55,267 event-hours cost less than they must pay after fees: middle 0.40c, best 5.1c a set. Every leg traded that hour in 17 of them. One set at every moment = $0.30 in six weeks.

**Steps (above X must cost at least above Y), other kinds.** 1 hits in 21,049 pair-hours, 1 with both legs trading that hour, middle 0.63c.

## 3. All other kinds: is the price right?
Markets: Sports 4,125, Commodities 488, Economics 411, Financials 279, Entertainment 265, Climate and Weather 220, Mentions 120, Science and Technology 90, Crypto 9, Politics 6.

| 24 h before the end, all kinds | Buy at the ask | Rest at the bid (filled only if traded through) |
|---|---|---|
| 1-5c | -95.0% (-106.9% to -74.7%), n 1,097 | -36.1% (-100.8% to +60.7%), n 114 |
| 5-10c | -21.4% (-64.2% to +28.4%), n 300 | -12.3% (-88.1% to +85.1%), n 113 |
| 10-25c | -13.7% (-31.1% to +8.3%), n 716 | -0.9% (-24.9% to +23.4%), n 344 |
| 25-50c | +2.9% (-7.2% to +12.0%), n 1,371 | -1.8% (-15.2% to +11.7%), n 718 |
| 50-75c | -9.3% (-14.5% to -3.6%), n 1,364 | -11.5% (-16.5% to -5.8%), n 770 |
| 75-90c | -1.5% (-5.6% to +2.2%), n 752 | -3.5% (-10.2% to +2.5%), n 341 |
| 90-95c | -0.6% (-6.7% to +4.2%), n 214 | -3.1% (-9.6% to +2.2%), n 103 |
| 95-99.5c | -1.5% (-4.2% to +0.6%), n 370 | +0.4% (-3.3% to +2.9%), n 164 |
| all prices | -4.3% (-4.5% to -4.2%), n 6,184 | -5.5% (-8.1% to -2.7%), n 2,667 |

| Kind (all prices) | Buy at the ask, 24 h | Rest at the bid, 24 h | Buy at the ask, 6 h |
|---|---|---|---|
| Sports | -4.0% (-4.1% to -3.9%), n 4,415 | -5.7% (-9.3% to -1.9%), n 2,050 | -3.8% (-4.0% to -3.6%), n 7,223 |
| Commodities | -4.8% (-5.5% to -4.1%), n 751 | -7.4% (-13.1% to -2.7%), n 425 | -5.2% (-5.5% to -4.8%), n 669 |
| Economics | -6.8% (-8.4% to -5.6%), n 449 | -0.2% (-6.0% to +7.2%), n 108 | no bets |
| Financials | no bets | no bets | -6.1% (-6.8% to -5.5%), n 218 |
| Entertainment | -10.5% (-11.8% to -9.1%), n 228 | no bets | -17.0% (-21.2% to -14.0%), n 220 |
| Climate and Weather | -14.8% (-22.0% to -11.0%), n 235 | no bets | no bets |
| Mentions | no bets | no bets | no bets |
| Science and Technology | no bets | no bets | no bets |
| Crypto | no bets | no bets | no bets |
| Politics | no bets | no bets | no bets |

If every order that was only touched had filled, resting 24 h before the end would be -0.4% (-1.4% to +0.7%), n 4,896. Real fills lie between that and the strict column.

## 4. Every family, every variant
| Family | Cells defined | With enough bets | Luck bar (t) | Beat it | Positive in both parts | Survived |
|---|---|---|---|---|---|---|
| Temperature, buy at the ask | 63 | 36 | 2.99 | 0 | 1 | 0 |
| Temperature, rest at the bid | 62 | 35 | 2.98 | 0 | 3 | 0 |
| Other kinds, buy at the ask | 101 | 21 | 2.82 | 0 | 2 | 0 |
| Other kinds, rest at the bid | 83 | 8 | 2.5 | 0 | 0 | 0 |

The five best cells of each family on the older part, and what they did next:

| Cell | Nov 11 - Dec 4 | Dec 5 - 25 |
|---|---|---|
| taker, low morning, buy yes, 95-99.5c | +2.0% (+1.9% to +2.2%), n 144 | +1.7% (+1.4% to +2.0%), n 61 |
| taker, high morning, buy yes, 25-50c | +3.2% (-6.2% to +13.2%), n 440 | -9.6% (-20.4% to +1.9%), n 402 |
| taker, high morning, buy no, 90-95c | +0.7% (-2.8% to +4.2%), n 182 | -1.7% (-7.2% to +3.1%), n 167 |
| taker, low evening, buy no, 90-95c | +0.4% (-5.3% to +4.9%), n 103 | -0.4% (-6.2% to +4.9%), n 129 |
| taker, low morning, buy no, 95-99.5c | -0.0% (-1.5% to +1.1%), n 614 | +0.2% (-1.0% to +1.3%), n 347 |
| maker, low morning, buy no, 95-99.5c | +1.7% (+0.9% to +2.4%), n 450 | +0.3% (-2.0% to +2.0%), n 224 |
| maker, low morning, buy yes, 95-99.5c | +3.1% (+2.8% to +3.4%), n 73 | +3.2% (+2.5% to +4.0%), n 27 |
| maker, high morning, buy no, 75-90c | +2.6% (-3.2% to +7.7%), n 265 | -8.2% (-15.3% to -1.2%), n 259 |
| maker, low evening, buy no, 95-99.5c | +0.2% (-1.8% to +2.1%), n 564 | -1.5% (-5.0% to +1.3%), n 330 |
| maker, low morning, buy yes, 1-5c | +10.4% (-100.0% to +167.0%), n 185 | -43.5% (-100.0% to +46.2%), n 142 |
| taker, Sports, 6 h, 95-99.5c | +1.5% (-2.1% to +3.3%), n 177 | -0.6% (-8.5% to +4.0%), n 49 |
| taker, Sports, 24 h, 90-95c | +2.7% (-4.6% to +7.9%), n 102 | -2.9% (-15.4% to +8.5%), n 58 |
| taker, Sports, 24 h, 95-99.5c | +1.0% (-3.8% to +3.0%), n 116 | -2.6% (-9.7% to +3.4%), n 36 |
| taker, Sports, 6 h, 90-95c | +0.7% (-4.8% to +5.3%), n 196 | -8.0% (-16.7% to +0.4%), n 101 |
| taker, Commodities, 24 h, 5-10c | +13.7% (-78.9% to +120.8%), n 66 | +77.0% (-79.2% to +402.0%), n 33 |
| maker, Sports, 6 h, 75-90c | -0.5% (-10.2% to +10.6%), n 140 | -4.6% (-27.4% to +13.2%), n 30 |
| maker, Sports, 6 h, 50-75c | -0.4% (-11.6% to +7.5%), n 340 | +2.6% (-24.6% to +22.8%), n 62 |
| maker, Sports, 6 h, 10-25c | -6.6% (-57.8% to +31.4%), n 144 | -40.2% (-100.9% to +76.7%), n 27 |
| maker, Sports, 6 h, 25-50c | -5.4% (-18.8% to +14.3%), n 362 | +25.4% (-2.6% to +47.5%), n 86 |
| maker, Sports, 24 h, 10-25c | -13.3% (-52.8% to +22.3%), n 165 | +3.1% (-44.5% to +56.8%), n 90 |

**The one cell to keep watching: overnight-low ranges already at 95 to 99.5c in the morning.** 205 of 205 won, about 2c each. If the price were exactly fair, a clean run that long still happens 2% of the time, and we looked at 100 cells. One loss costs about 50 wins. Not proof; watch-only.

Every cell is in `research/kalshilab/results.json`.

## 5. What these numbers cannot tell
- Quotes are the last ones of each hour, not fills. Real orders in thin books do worse.
- Thin or missing kinds: crypto, politics, mentions and science have too few usable bets to judge; elections and companies gave no usable market; two requests failed for good.
- Six weeks of one winter. The other kinds are a sample of the busiest series, not all of Kalshi.
- A 95-99c bucket that never lost has a range that is too narrow: it has not met its first loss.
- Decision times use the scheduled end, known in advance. Markets already closed by then are left out, as they would be live.
- The gold and silver prices come from public trades 20 seconds after the open; nobody has sent such an order from this system.
