# New markets and longer holds: ready for the files (2026-12-28 night)

## The answer first
- **No verdict yet: the price files are not here.** The test is finished and fixed in writing, and takes about two minutes once they land.
- **The slow trend idea is real in old data and weak in new data.** Rough look on six markets from official sources: +8.6% a year 1965-1999, +4.2% since 2000, **+1.0% a year over the last 10 years, which cannot be told from zero**. All at a 10% yearly swing, after costs.
- **It is not a small-account strategy.** Today one micro gold swings about $9,200 a year and one micro Nasdaq about $13,700. With $2,000 or $5,000 nothing fits. With $25,000 about six small contracts fit, without gold, oil or stocks. Eight markets need about **$100,000**, all twelve about **$240,000**.
- So the likely best use of the ten files is a cheap yes/no, not a new income. Gold and oil by the day (one micro, allowed at MFFU) is the part that could matter for the accounts, and it needs minute files (the PC's, or Databento below).

## The one command
`python -X utf8 research/markets1229/run.py` (files, folders or a zip as arguments; nothing named = `data/markets_in/`). It names each file, says what is wrong or missing, runs both tests, ends with a short table and VERDICT. Owner's steps: `docs/EXPORT_FROM_MACBOOK.md`.

## What each account could hold today (rough, sizes only)
Risk split evenly over 12 markets, 10% yearly swing (`sizing.py`). "Bad drop" = 29%, the worst of the rough look, **if** the account could hold the whole thing.

| Money | Micros that fit | Markets | Margin | Bad drop | A normal month |
|---|---|---|---|---|---|
| $2,000 | none | 0 | $0 | (about $590) | nothing to trade |
| $5,000 | none | 0 | $0 | (about $1,470) | nothing to trade |
| $10,000 | 1 pound, 1 corn | 2 | $297 | (about $2,940) | two leftovers, not the strategy |
| $25,000 | 1 each: euro, yen, pound, 10-year note, corn, soybeans | 6 | $1,320 | about $7,350 | between -$450 and +$470 half the time |
| $100,000 | 8 markets, no gold, gas, Nasdaq or S&P | 8 | $7,848 | about $29,400 | between -$1,790 and +$1,890 half the time |

The normal month is the rough look since 2017, where 48 of 100 months lost and the middle month was +0.15%. Margins are NinjaTrader's list of 2026-08-31; look again before use. The real files replace this table with exact numbers, also at twice the risk.

## Rough look by decade (official data, never a verdict)
| | 1965-69 | 1970s | 1980s | 1990s | 2000s | 2010s | 2020-26 | all |
|---|---|---|---|---|---|---|---|---|
| Markets | 1 | 2 | 3 | 4 | 6 | 6 | 5 | |
| Trend 1/3/12 months, % a year | +11.1 | +6.0 | +8.1 | +10.4 | +5.5 | +5.0 | **+1.0** | +6.6 (t 4.8) |
| 20/55-day breakout, % a year | +11.0 | +15.5 | +10.4 | +6.3 | +5.1 | -0.6 | +0.6 | +6.8 (t 4.4) |

Worst drop 29% (trend) and 53% (breakout); longest wait for a new high 5 years and 4 months (trend). At three times the costs: +4.1% and +2.3% a year. The timing beat all 500 shuffled versions.
Why only rough: currencies are Fed noon rates plus interest, the note is worked out from yields, crude and gas are real NYMEX futures but end in April 2024, it is six markets instead of twelve, and old costs were really far higher than today's.

## What was proven without real files
| Check | Result |
|---|---|
| Every file kind: UNIX, milliseconds, ISO, date only; no volume; extra columns; semicolons; zip; two parts; double downloads; no name; NinjaTrader minute, per contract and day files | read back day for day |
| Wrong chart, 2nd contract, single contract, weekly, hourly, web page, empty, picture, mixed files | refused in plain words |
| B-ADJ on or off, seen from the prices | right on 12 made-up markets, and on the government's **real** crude and gas futures (off) and our roll-free version of them (on) |
| Planted slow trends, strong | found (12 markets PASS) |
| 200 sets of random walks | **1 of 200** passed by luck |
| Planted day trends / random days, gold | ALIVE / DEAD |
| Day engine on our Nasdaq bars | the 2026-12-27 test again to the dollar: 1,449 trades, +$17,264 |
| Profit bookkeeping | same to the cent as a second, simple count |
| No peeking | cutting off the last 400 days changes no earlier position |

`python -X utf8 -m tests.test_markets1229`: 57 of 57, about a minute.

## What rolls do to the numbers
A B-ADJ file moves all older prices by the gap at every roll. Day-to-day changes stay right, old price levels do not (they can go below zero), so percent returns from such a file are wrong. Everything here is counted in dollars per contract from price changes. Without B-ADJ every roll is a false jump: holding gas from 1994 to 2024 looks like -$0.47 a unit and was really **-$27.40**. Such a file gets no verdict.

## Data without the owner
| Source | What | Use |
|---|---|---|
| EIA (US energy agency), public domain | crude and gas **futures**, contracts 1-4, daily, ended 2024-04-05; spot goes on | rough look |
| Federal Reserve H.10, US Treasury yields | euro, yen, pound since 1971 / 1999; 10-year since 1962 | rough look |
| World Bank Pink Sheet, CC BY 4.0 | monthly averages of gold, copper, corn, soybeans | recognising files only: averages make false trends |
| LBMA gold price | needs a licence | not used |
| Free daily futures for gold, copper, grains, notes | no properly licensed free source found in a short search; CME's own site did not answer from here | the owner's export stays necessary |

## First road for gold and oil: the owner's own PC (no cost)
The one-click export can ask NinjaTrader for gold and crude by the minute, only after NQ and ES are complete: 27 gold and 64 crude contracts, 2021-10 on, about 435 pieces, about 1 h 50 min at best. The files go to `data/nt_hist_gc` / `data/nt_hist_cl` (git-ignored) and to the private data repo, whose privacy is checked before every upload. `run.py` reads them as they are and takes the rolls out by volume.
**One switch is still off:** the NinjaTrader add-on refuses every market but NQ / ES. `pc_addon/gold_oil.patch` adds GC / CL. It is separate because landing it makes the PC swap the add-on inside NinjaTrader by itself. Best landed after the NQ / ES history is in: if the new build does not compile there, the old one goes back, but the history step stops until the next click.
Not shown before the PC has run it: whether the data plan has COMEX / NYMEX, whether NinjaTrader still serves old gold and crude contracts, and that the changed add-on compiles in the real NinjaTrader (it does against our stand-ins).

## The backup road: Databento (not approved, nothing requested)
`databento_request.json` has the exact order, now only gold and crude by the minute. By their public prices: 2026 first, about **$3** (a loss there ends the idea; it cannot say yes), then 2021-25, together about **$16** of the $125 credit for the full verdict. The ten daily files are not asked for: nothing fits under $25,000 and the last ten years gave +1.0% a year. The importer reads their files (raw prices; it takes the rolls out itself, tested to the cent). **Catch: their terms forbid passing on the data "or other information derived from the same".** This repo and the site are public, so results from it stay on the machine and are never committed. The right to use the files also ends if the account is closed.

## Back-adjusted prices and our own Nasdaq history
The slow test sizes and signals from dollar changes only, the day test from points within the day, so the shifted old price levels (also in our NQ file) do not touch them. No percent return is taken anywhere. TradingView: **B-ADJ on**. Files with it off are recognised and get no verdict; both together are used to check each other.

## Weak points, worst first
1. **The test can miss a real but modest edge.** On made-up markets with a true Sharpe near 0.3 it says PASS only 1 time in 5; near 0.9, 9 times in 10. A WEAK result will mean "not shown", not "proven dead".
2. No real TradingView file of these ten markets has been through the importer. The Mac clicks were not tried.
3. TradingView's `1!` chart may sit in a thin month for gold and copper; the number of rolls a year is assumed, not read.
4. There is no micro of the 10-year note. The micro ULTRA 10-year stands in at 1.35 times a tenth of ZN, an estimate.
5. Gold and oil by day pays $6 of slippage a trade at the judged fills (NQ pays $3), so the bar is higher there.

`tools/other_markets.py` was out of date and is repaired: MFFU's real costs are the default now, and the dropped "2-4 trades a week" limit is gone (33 of 33 checks).
