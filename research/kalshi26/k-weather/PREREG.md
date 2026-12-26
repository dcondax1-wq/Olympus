# k-weather: what will be tested, written before the first run (2026-12-26, about 17:15 New York; the commit time is the proof)

Paper only. Everything below is counted, winners and losers.

**Already dead, not repeated:** betting the public forecast, fading it, price / time cells on Nov 11 - Dec 25, buying a "dead" bucket minutes after the public hourly report (K3), the plain
"how much more does it rise after hour h" table (K1).

## Data
- Quotes: hourly bid / ask in `research/kalshi_edge_C/data` (to Nov 9 2026) and a fresh pull through `kx` for markets closed Nov 11 - Dec 25 2026.
- Forecast: archived National Blend (NBS) with run time: daily max / min `txn` **and its ensemble spread `xnd`** (never used here before). A run counts as public 2 h after its nominal time.
  Open-Meteo's archives do not serve past ensemble members (checked: empty), so its ensembles are for the live check only.
- Observations: airport reports (METAR, with tenths and 6-hour max / min groups), usable 5 min after their stamp; NWS Daily Summary Messages (DSM: the official max / min so far),
  usable 5 min after the bulletin's own header time.
- Result: Kalshi's own `result` and `expiration_value` (The Weather Company), compared with the NWS climate report.

## Prices
Buy at the real ask (NO ask = 1 - YES bid). Fee 0.07 p (1-p), rounded up to $0.0001. No trade if the spread is over 6c or the ask is outside 2c - 98c. One contract, hold to the end.
The first signal of a rule in a market counts, nothing after it.

## Split
- FIT: settle days up to Aug 31 2026. All numbers in a model come from here (rolling numbers: only from days already settled at the decision).
- CHECK: Sep 1 - Nov 9 2026.
- FINAL: Nov 11 - Dec 25 2026. Read once, only for rules that are positive in FIT and CHECK. All others are reported on CHECK and stop there.
- Unit of luck: the settle day (all cities together), 10,000 redraws. Bar: one-sided 5% divided by the number of variants counted. A placebo (same bets, outcomes from another day of the
  same city and bucket position) goes next to every survivor.

## Families
| | idea | variants |
|---|---|---|
| A spread | The market's own centre, but the width of the ensemble. Buy what the market makes too cheap when its width disagrees with the blend's calibrated spread. | evening (19:00 the day before) and morning (08:00), high and low, gap 3c and 6c = 8 |
| A2 calm / wild | Is the favourite bucket underpriced on days with a small spread, overpriced on days with a large one? (bottom / top third of `xnd` for that city's last 60 days) | 2 times x high, low x 2 thirds x yes, no = 16 |
| B own bias | The market's centre minus the settled value, last 15 / 30 / 60 settled days, per city and high / low. Shift the market's own distribution by it. | 3 windows x 2 times x gap 3c, 6c = 12 |
| B2 season | One bias a city and month type (warm May - Sep, cold Oct - Apr) from FIT, applied later | 2 times = 2 |
| C late day | Max (min) so far, temperature now, blend forecast of the max, local hour -> chance of each bucket, fitted on FIT; then mixed with the price by a logistic fit. | local hours 12, 14, 16, 18, 20 x high, low x gap 3c, 6c = 20 |
| C2 DSM | Right after a daily summary message: buy the side it makes certain (bucket wholly passed), 1-minute quotes, 5 min after the header | high, low x wait 1, 5, 15 min = 6 |
| C3 DSM peak | After the message: the top is M, the temperature now is 3+ F (6+ F) under it and it is past 16:00 local: buy YES on the bucket that holds M | 2 = 2 |
| D source | How often The Weather Company differs from the NWS report, by month; no bets unless it is over 1% | 0 |
| E new cities | The newer Celsius cities abroad (thin, started lately): the airport report is in whole degrees C, so a passed bucket is known at once. Buy the known side 5 / 15 / 60 min after the report's stamp; and the C model there | high, low x 3 = 6 |

Total planned: **72 variants**. Any added later is written under "Added" with the time and counted.

## Clarified after seeing the data's shape (about 17:21, before any FINAL number)
- Quotes for lows start Sep 4, so lows have no FIT prices: a low rule must be positive in both halves of CHECK (Sep 4 - Oct 7, Oct 8 - Nov 9). The late-day mix for lows is fitted on Sep 4 - Oct 7.
- The 7 biggest cities have highs from May 26; the other 13 from Sep 4. B2 can only be judged in September (one month).
- The archive of 1-minute quotes before Nov 14 costs one request a market, too many for the shared budget: C2 / C3 use the first hourly quote after the message on CHECK.

## Added (counted)
- about 17:21 F "what did the market miss": one regression on FIT of (settled - market centre) on: blend minus centre, blend revision in the last 6-12 h, temperature now minus the blend's path,
  yesterday's market miss in that city, yesterday's average miss in the other cities. Bet when the shifted distribution beats ask + fee by 3c / 6c. Evening, morning, high = 4 variants
  (lows: fitted on Sep 4 - Oct 7, judged on Oct 8 - Nov 9 = 4 more).
- about 17:25 G calm favourite, absolute: evening before, high, blend spread 2F or less (no rolling rank), buy YES on the favourite bucket = 1 variant; the same with 1F or less = 1; the same with the favourite AND its warmer / colder
  neighbour (the two most likely buckets) = 1. Counted: 3. Seen on FIT + CHECK before this line: small-spread evenings, favourite priced 50.7c (middle) and won 56.9%, so CHECK is not clean for G; only FINAL is.

## Frozen before FINAL is opened (17:25)
Mechanical carry list (positive in FIT and CHECK; lows: positive in both halves of CHECK; at least 5 bets in each part). Nothing else is read on Nov 11 - Dec 25:
1. A2 calm evening high favourite yes  2. A spread evening low gap 3c  3. B own bias 30d morning gap 3c  4. B own bias 60d morning gap 3c
5. C late day high 14h gap 3c  6. C late day high 14h gap 6c  7. G calm favourite, spread 1F or less  8. G calm favourite, spread 2F or less
Not carried although positive somewhere: C high 12h 6c (4 bets in FIT), all late-day lows (under 7 bets), B2 (only one month), F evening low 3c (one half was its fitting data).
Variants counted so far: A 8, A2 16, B 12, B2 2, C 20, C2 2 x 2, C3 2, F 8, G 3 = **75**. Bar for FINAL: 5% / 8 carried = p under 0.00625 one-sided; for the whole hunt 5% / 75.
9. / 10. (added at the same moment, only FINAL can test it because only its candles hold trade prices) G as a resting order: YES at the best bid at 19:00, open until 08:00, filled only if a later hour traded
   BELOW it (at least a tick through); no maker fee in these series; spread 1F or less and 2F or less = 2 variants. Total counted: **77**, carried 10, bar p under 0.005.
- 17:34 (FINAL still not downloaded) `robust_g.py` on May 26 - Nov 9 shows a slope, not one lucky cell: buying the favourite high bucket the evening before earned about +6c on 1F-spread days, +1c at 2F, -3c at 3F,
  -5c at 4F+, at every hour from 15:00 to midnight. So, frozen now for FINAL, with one **primary test**:
  - **PRIMARY:** slope of the favourite's profit (bought at the ask at 19:00, fee in) on the blend spread (1, 2, 3, 4+), highs; one-sided, days redrawn; p under 0.05 and the 1F group above zero after costs = confirmed.
  - I: NO on the favourite when the spread is 4F+, at 19:00, 00:00 and 08:00 = 3 variants; G 1F YES at 15:00, 21:00 and 00:00 = 3 variants. Total counted: **83**, plus the primary slope test.
- 18:15 E1 again without the 6c spread limit (abroad nobody quotes both sides, and a passed bucket needs only its own ask) = 4 variants, seen after the quotes' shape was known. Total counted: **87**.
