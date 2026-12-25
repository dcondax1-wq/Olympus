# m-crypto, the long lab: pre-registration (Fri 2026-12-25)

Written and committed BEFORE any rule was run on any crypto data. Looked at so far: file sizes and headers, plus the scale numbers below.
METHOD ONLY: nothing here is an NQ result and nothing here suggests trading crypto. The 23 rules are frozen elsewhere
(S01-S11 `research/foundry/orderflow/PREREG.md`, D01-D12 `research/discretion/d-flow/PREREG.md`) and are run by importing THEIR code
(`of_lab.py`, `dflow.py`) unmodified; only the loader is new.

## Question
Which of the 23 order flow rules show a real mechanism over seven years of trades with a known aggressor side, and which are noise?

## Data
Binance USD-M perpetual futures, BTCUSDT and ETHUSDT, `monthly/aggTrades`, 2020-01..2026-11 (about 89 GB zipped, streamed, deleted after use).
Aggressor: `is_buyer_maker` true = seller aggressor. A "trade" = one aggTrades row. Warm-up days (klines 1m) only set the scale.
Top of book: `daily/bookTicker`, exists only 2023-05-16..2024-03-30. Coarse depth: `daily/bookDepth` (+-1% cumulative, about every 30 s), 2023-2026.

## How NQ maps to a 24-hour market (frozen here)
| NQ | crypto |
|---|---|
| session 09:30-15:59 ET, Mon-Fri | **PRIMARY "US"**: the same clock, same days. All windows, block ends, IB, flat time unchanged. US holidays kept |
| - | **REPLICATION "EU" 03:00-09:29 ET and "ASIA" 20:00-02:29 ET** (labelled by the end day, Mon-Fri): the clock is shifted by a constant so the session's first minute reads 09:30; every rule then runs unchanged. No overlap with US |
| tick 0.25 pt | tau = (median over the 20 previous days (min 5) of the day's median 1-minute range, same session) / **59** (NQ: median day in data/NQ_1m.csv, 2025-12-29..2026-12-23, has a 59-tick median minute range), rounded to a whole multiple (>= 1) of the coin's real tick. Prices are rounded to tau and rewritten as k x 0.25 "NQ points". So 1.00 pt minimum risk, 2-tick and 8-tick conditions, stops 1 tick beyond, all carry over |
| 1 lot | LOT = (median over the same 20 days of the day's median minute volume) / **803** (NQ's median day). 10-lot / 50-lot trades, footprint "a >= 10", "X <= 9" carry over |
| costs $1.90 a micro + 1 tick each fill at $2 a point | the same code: 0.95 pt + 2 x 0.25 pt = **1.45 points = 5.8 ticks per round trip**, i.e. costs scaled to volatility as they weigh on NQ. Binance's real taker fee (0.05% a side) is far larger; shown once for information |
| ES leads NQ (D12) | BTC (the bigger market) leads ETH: traded = ETH. Reverse (ETH leads BTC) reported, not judged |
| thin-file guard, 5 previous used days | unchanged |
A day whose tau is more than 1.5 x the unrounded value (real tick too coarse, expected for ETH in 2020) is dropped from everything and counted.

## Rules that need the resting book
- S06 (OFI): **possible** on 2023-05-16..2024-03-30 (best bid / ask, one snapshot a second, same formula as engine/ofsum.py). About 10 months: own line, no year count.
- S07, S08, S09 need 5-10 levels: **exact rule not possible**. Proxies, labelled P and never called the rule: S07P = imb from bookDepth +-1%
  (mean of the minute's snapshots, 2023-2026), S08P / S09P = pull, stack and biggest size at the BEST level only (bookTicker months). Thresholds unchanged.

## Measures
Per rule, coin, session, year: trades, PF and mean R, gross (same trades, no slippage, no commission) and net.
- **Side placebo**: every date draws one coin flip shared by both coins (they move together); flipped dates take the opposite side with the mirrored stop and
  target. 5,000 draws, statistic = mean gross R, p = one-sided; the opposite tail is reported as well.
- **Time placebo**: same trade, same time of day, on another used day within +-20 calendar days (same draw for both coins). 5,000 draws, net R.
- Drift, descriptive: side x (price 5 / 15 / 60 minutes after entry - entry) in NQ points, clustered-by-date t. Compare to the 1.45-point cost.
- Power: smallest gross mean R we could have seen (2.8 standard errors).

## Classes (main parameter only; PRIMARY = US, BTC + ETH pooled; REPLICATION = EU + ASIA, both coins)
- **REAL**: primary gross mean R > 0 with side p surviving Benjamini-Hochberg 10% across all rules run; gross > 0 in each coin; gross > 0 in at least
  5 of the 7 years (S06 and book proxies: both halves); replication gross > 0 with side p < 0.05.
- **REAL and PAYS**: REAL + primary net mean R > 0, net PF >= 1.15, time p < 0.05, both neighbours net > 0.
- **WRONG WAY**: the mirror image of REAL (the rule reliably loses before costs: the opposite reading has the mechanism).
- **WEAK**: primary survives BH (either tail) but one of the other checks fails; or primary raw p < 0.05 AND replication p < 0.05, same sign.
- **NOISE**: everything else. With the power number, so "noise" can be told from "too few trades" (under 200 primary trades = "too few").
Rank: class first (PAYS, REAL, WEAK positive, NOISE, WEAK negative, WRONG WAY), then the Stouffer z of the two side tests.
A failure here does not delete a rule and a pass does not approve one: NQ's own tick year decides. This only sets the order of attention.

## Test count
Judged: 19 trade-only rules + S06 + 3 proxies = **23 primary tests**, 23 replication tests. Sensitivity only: 2 neighbours each (46), D12 reversed (1).

## Data checks before results are read
Minute OHLC and volume rebuilt from trades must equal Binance's own 1-minute klines (>= 99.9% of minutes); share of volume in >= 10-lot trades is reported;
the frozen simulator is imported, not rewritten.

## Addendum A (before any rule was run)
Data check on one month (BTC 2020-02): minute OHLCV equals Binance's klines in 100% of minutes; but trades of >= 10 scaled lots hold 77% of the volume, far
more than such trades can hold on NQ (crypto orders are not split into 1-lots). So "big" separates less in crypto. S10 and D04 stay as registered (judged);
one extra sensitivity each with the >= 50-lot columns (v2b - v2s), reported, never judged. Sensitivity count +2.

## Addendum B: the data check (written after seeing exit-reason counts of one chunk, BTC US 2020, and before any profit number)
The 99.9% gate FAILED as worded: 94-96% of minutes have all four prices equal to Binance's klines (98.7% within 1 scaled tick and 2% of volume; total
volume ratio 0.99997 to 1.00000). Cause, checked on raw rows: trades stamped up to about 65 ms before a minute ends are counted by Binance's kline in the next
minute. The trade files have no time disorder and no missing volume. We keep the trade's own timestamp (the stricter choice). Decision: go on, no rule or loader change.

## Addendum C: controls added AFTER seeing the main table (post-hoc, can only lower a claim, never raise a class)
S10, D04 and D08 passed every registered check. Before anyone believes it, for every rule (main parameter, all sessions):
1. **Price twin**: is it the flow, or only the price move that comes with it? For each trade take the 5 closest look-alikes by PRICE ONLY among the same coin and
   session, other days within +-45 calendar days, minutes within +-30 of the signal, both directions allowed. Closeness = signed 1, 5 and 30-minute move, move since the
   session open and place in the day's range, each divided by its spread in the pool. Same stop distance, target and exit. Flow's added value = rule's gross R minus twins' mean gross R, clustered by date.
   A rule whose added value is not above zero (one-sided p < 0.05, US and replication pooled) is "price, not flow".
2. **One minute late**: same stop price, entry one minute later.
3. **Three eras**: 2020-22, 2023-24, 2025-26.
Data repair logged here: Binance's files for 2022-09-12/13 repeat rows (BTC x2, ETH x4); repeated trade ids are now skipped and 2022 was rerun before the main table.

## Addendum D (2026-12-25 20:15 UTC, after the first main table): missing days
Correction to addendum B: "no missing volume" was WRONG. It compared only minutes that exist. Binance's monthly files miss whole days (list in repair.json), pointed out by
lane m-learn via the captain. They were rebuilt from Binance's daily files, and 2020-2022 rerun. No rule changed.
"At most 5 for the NQ year" (asked by the captain after our first table was out, so this line is NOT blind): a rule is picked only if its class here is REAL or REAL and PAYS
and its price-twin control is above zero with p < 0.05; order = rank. Both conditions were written before their own run (classes: before any run; twins: addendum C).

## Addendum E (2026-12-25 20:16 UTC, before its run): the price twin is not neutral; no-flow siblings decide instead
Lane z-skeptic showed that addendum C's control gives a positive "added value" (+0.05 to +0.08 R, t 2.7 to 4.2) to rules that never look at the buy / sell split: look-alikes
of an extreme minute are less extreme. Our calibration used random signals and could not see that. So "flow adds" from addendum C is withdrawn as evidence.
Replacement, for the six rules that looked best. **Sibling** = same window, price / volume setup, stop, target, exit, first signal of the day, with the flow condition FALSE:
S10: volume >= 99th percentile of the 5 previous days (same |body| side and VWAP side conditions), |net big| under S10's threshold. D08: same shock, delta share in the move's direction < 0.30.
S05: same new extreme and strong close, CVD NOT at a new extreme. D09: same pullback, the minute's delta NOT in the trade direction.
D04: block end, |30-minute price move| >= 80th percentile of the 5 previous days, side = the move, D04's flow condition false. D03: price move over the 10 buckets >= 90th percentile, side = the move, VPIN under its threshold.
Measures, all sessions and US: (A) rule minus sibling, mean gross R; (B) the same after subtracting each trade's price twins. One calendar day = one unit (both coins, all sessions).
Flow is said to add something only if A and B are both above zero with one-sided p < 0.05 over all sessions. This replaces the twin condition in addendum D's pick line.
