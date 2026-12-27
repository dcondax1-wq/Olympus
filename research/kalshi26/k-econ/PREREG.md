# k-econ: what is tested, written before the first run (2026-12-26, New York evening)

Question: after the fee and the real asking price, does a public number published BEFORE the decision beat Kalshi's ladders on US releases?
Known before: K3 (CPI nowcast, +5% with a range from -18% to +29%, nowcast forecasts worse than the price), K6 (Fed from the 1-month bill: loses). Not studied anywhere here: GDP, core PCE, y/y CPI against a nowcast.

## Data
- Kalshi: hourly best bid / ask of every settled market (K3's files to Nov 2026, plus GDP and core PCE from the start, plus every release settled after Nov 13 2026).
- Nowcasts as published on the day: Cleveland Fed daily chart archive (m/m and y/y; CPI, core CPI, core PCE), Atlanta Fed GDPNow tracking archive (each forecast with its own date). A value dated D counts as known from 18:00 New York on D.
- K3's file shifted the Cleveland dates (it counted the chart's vertical release lines as days), so a value could be 1 or 2 days early. Rebuilt from the date inside each point.
- Error size of a nowcast: only from releases before Kalshi's first event in that family (CPI, PCE: to Dec 2020; GDP: 2011-2019 plus 2020 left out as the lockdown). Normal curve, average miss removed.

## Prices, costs, luck
- Buy at the ask (YES) or 1 - bid (NO), last hourly close at the decision hour. Spread over 6c or a side at 0 / 100c: no bet. Fee `kx.fee`. Hold to the end.
- Decision hours: 12 h before the close (evening before) and 72 h before.
- Luck unit = release day (all markets that settle on the same New York day together, whatever the series). Range: days redrawn 10,000 times.
- Split: pick = releases before 2026-01-01, check = 2026-01-01 to 2026-11-13, new = after 2026-11-13.
- A rule passes only if: pick and check both above zero, the 95% range over check + new is above zero, and its t beats the luck bar of ALL variants here (95th percentile of the best t when results are drawn from the market's own middle price, one draw per release).

## Variants, all counted (38)
- **M (24)** six ladders (GDP, core PCE m/m, CPI m/m, core CPI m/m, CPI y/y, core CPI y/y) x two hours x two ways: RAW (nowcast odds beat the cost by 5c) and BLEND (logit mix of price and nowcast, weight fitted only on earlier releases, at least 12 of them; beat the cost by 2c).
- **D (4)** all ladders: price moved 5c or more between 168 h and 72 h, or between 72 h and 12 h: follow it, or fade it.
- **P (2)** the last release came in above / below the middle of the ladder: bet the same way next time on the strike nearest 50c, or the other way (12 h).
- **S (8)** 12 h and 72 h: sell every outcome priced 10c or less; buy every side priced 85 to 97c; buy the strike nearest 50c YES; the same NO.
- Placebo for any that pass: the same bets on the opposite side, and the nowcast of the month before.

## Also shown, not a bet
How far prices moved into past releases; how wide the ladder was against what happened; Brier score of price, nowcast and mix.

## Changed before any GDP or PCE price was read (17:23)
Kalshi answers about three requests a minute per lane tonight, one old market a request. So for GDP the 3 strikes, for core PCE the 2 strikes (5 and 3 for the newest, fetched before the queue slowed further) nearest to the nowcast known 12 h before the close are fetched (never chosen by the result), only markets that ever traded.
The four 2026 GDP releases use `kalshi_edge_C` (evening prices, no 72 h) until the end of the queue. Core CPI y/y only if time is left.

## Added after the first table, before its own first run (17:30): 2 more variants, 40 in all
- **N (2)** nowcast NEWS instead of its level: the nowcast's own odds on a strike moved 10c or more between 168 h and 72 h, or between 72 h and 24 h before the close: buy the side it moved to, at the ask at 72 h / 24 h. If the crowd is slow to read a new nowcast this must show, even when the nowcast's level is biased. All six ladders together. Same pass rule, luck bar over all 40.

## Frozen for the future (18:22), not passed, not a bet
Best of the 40, still under the luck bar: **three days before a release (72 h before the close) buy NO on the strike nearest 50c**, spread 6c or less, hold to the end. It is gone by the evening before, which speaks against it.
Nothing about it may change. It is scored only on releases after 2026-12-26 (`results.json`, `lead.since_frozen`); refresh with `harvest.py new`, then `study.py`. Verdict after 60 new release days: keep only if the 95% range is above zero.
N (nowcast news) had no bets: the inflation nowcast does not move in the last week before a release, and GDP rarely moves 10c on a strike in two or three days. It counts in the 40, it proves nothing.
