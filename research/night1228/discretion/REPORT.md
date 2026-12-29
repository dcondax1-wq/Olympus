# Lane discretion: does reading the morning tell you which play to take?

**Short answer: no. Reading the day did not pick the play. One simple habit did make money: go with the move, use a wide stop, hold to the close.**
The best rule built on that habit made **$327 a month on 1 micro in 2021-25**, but it lost in January-June 2026. It fails the bar I wrote down before testing, so it is a paper-only lean.
To count as proven it would have to work on NQ data nobody here has tuned on (see "What it would take").

## What each rule is worth (1 MNQ, all 1,270 days, Oct 2021 - 23 Dec 2026, real costs)
| | Trades a week | Win | PF | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec | Total | Worst drop | Losing months | My bar |
|---|---|---|---|---|---|---|---|---|---|---|
| **S3 go-with only** (the playbook) | 3.4 | 48% | 1.23 | +$327/mo | -$197/mo | +$522/mo | +$17,805 | $4,875 | 25 of 62 | **fails** (Jan-Jun) |
| **S2 side in control at 10:30** | 4.2 | 49% | 1.17 | +$389/mo | -$128/mo | +$132/mo | +$19,034 | $7,159 | 26 of 62 | **fails** (Jan-Jun) |
| S1 Dalton's textbook tree | 4.2 | 36% | 0.97 | +$1/mo | -$578/mo | +$170/mo | -$2,337 | $11,164 | 35 of 62 | **fails** |
| *Noise area (not mine, for comparison)* | 5.7 | 32% | 1.28 | +$262/mo | +$242/mo | +$580/mo | +$17,578 | $2,355 | 26 of 62 | still the best supported |

Over all of 2026, S3 made $1,851 and S2 made $11.

## Exact rules
**S3 go-with only.** 5-minute NQ bars, 9:30-16:00 New York, one trade a day.
1. At 10:00, look for an open drive. Up: the open is within 10% of the 30-minute range from its low, and the 10:00 price is in the top 25% of the range. Down is the mirror. If there is one, enter at 10:00 with it, stop 1 tick past the far end of the 30 minutes.
2. Otherwise, at 10:30 find the side in control. Long if the 10:30 price is above the day's open, above VWAP and above the 20 EMA of 5-minute closes. Short if below all three. Mixed: no trade.
3. Between 10:30 and 14:00, the first 5-minute close outside the first hour on that side: enter at the next bar's open, stop 1 tick past the middle of the first hour.
4. No target. Out at the stop or at 15:55. The stop is never closer than 10 points or 5% of the 20-day average range.

**S2 side in control.** Step 2 above, but enter at 10:30 straight away. Stop 1 tick past the far side of the first hour. Out at the stop or at 15:55.

**Costs in every number:** entry 4 ticks worse, stop 2 ticks worse, 15:55 exit 1 tick worse, $1.90 a round trip.

## Did S2 and S3 survive the hard checks?
| Check | S3 | S2 |
|---|---|---|
| Money in 2021-25 and both halves of 2026 | **no** (Jan-Jun -$1,154) | **no** (Jan-Jun -$749) |
| Worst fills (8 in / 4 out), 2021-25 | +$14,274 | +$17,021 |
| **Beats random trades** (same trade moved 1-20 days later, random side), all years | yes (p 0.007) | yes (p 0.016) |
| Same, 2021-25 alone | yes (p 0.006) | yes (p 0.005) |
| Same, for each half of 2026 alone | not shown (p 0.59 / 0.19) | not shown (p 0.53 / 0.47) |
| Beats its own entries with a random side, all years | yes (p 0.001) | yes (p 0.015) |
| Beats a random side and time on the same days, all years | yes (p 0.006) | yes (p 0.016) |
| Without its 10 best trades | +$4,707 | +$5,007 |
| One bar late | +$16,440 | +$15,339 |
| Nearby settings that made money in 2021-25 | 8 of 8 | 8 of 8 (only 4 are different) |
| ES, Apr 2025 on | +$2,967 | -$594 |
| Fresh Builder 50K at 1 micro, passed (no edge) | 51% (23%), 87 days | 46% (24%), 67 days |
| Same, using 2025-26 days only | 29% (23%) | 30% (24%) |

By year, S3: 2021 +$959, 2022 +$7,230, 2023 +$2,579, 2024 +$4,010, 2025 +$1,175.
By year, S2: 2021 +$496, 2022 +$6,964, 2023 +$2,538, 2024 +$4,936, 2025 +$4,089.
Some S3 neighbours with the wider stop made money in every period (the best, +$23,987). I did not pick one: choosing it after seeing the table is the tuning the owner is tired of.

**S3 is two different trades.** Open drives: 217 trades, +$8,212, money in all three periods, but **-$437 without the 10 best**. First-hour breaks: 644 trades, +$9,592, but -$1,308 in 2026.
An earlier red team (`foundry/s-opendrive-fwd`) also called the open drive real but fragile, so I do not offer it as its own pick.

**Adding S3 to the noise area is not a second edge.** One micro of each: +$585 a month, worst drop $4,511, eval 50%. The noise area alone at 2 micros: +$581 a month, drop $4,709, eval 52%. They take the same side of the same days.

## 1. Can you see the kind of day early? No.
1,210 days (the 60 practice days left out). Three groups: trend, one-sided, two-sided.

| | Right |
|---|---|
| Dalton's textbook call at 10:00 | 38.8% (the same calls shuffled between days: 38.8%) |
| Dalton's textbook call at 10:30 | 40.7% (shuffled: 36.7%) |
| Always saying "one-sided" | **49.2%** |
| "Trend day" called at 10:00 | right 13.3% of the time; trend days are 16.3% of all days |

- The 10:30 call knows a little more than a shuffled one, but it is still worse than always giving the same answer.
- **Direction** is a little better than a coin. An open drive kept going to the close 60.5% of the time (210 days). The side in control at 10:30 did so 55.5% of the time (1,013 days).
- **Size** is the useful part. In 2021-25 a quiet first 30 minutes left about 0.56 of a normal day's range still to come; a big one left 0.85. The link held in 2026.
- Every session's early read and final day type is in `days.csv`.

## 2. Which play works on which read? The read did not matter; the play did.
| Play, held to 15:55 unless noted (1,210 days) | After 10:00 | After 10:30 |
|---|---|---|
| **Break: go with it** | **+$11,262** | **+$12,393** |
| Pullback to VWAP | -$2,805 | -$4,372 |
| Pullback, 2R target | -$5,327 | -$6,634 |
| Fade, target the far side | -$8,561 | -$9,125 |
| Fade, target the middle | -$3,870 | -$7,306 |

- Fades and pullbacks lost in 2021-25 and again in 2026. The break also lost in January-June 2026 (-$253 and -$1,848), like S2 and S3.
- I scored 105 play-and-read pairs. The best one was **no better than the best pair when the reads are shuffled between days** (p 0.93). Any "on this kind of day, do that" rule from this table would be luck.
- Going with the break beat fading it by about $20,000 on either clock, in 2021-25 and in 2026 (t 1.8 and 2.1).
- The noise area's results split by read show the same thing: no read was reliably better or worse (p 0.50 best, 0.19 worst).

## 3. Practice: 59 blind days, calls written before the reveal
Hidden dates, rescaled prices, half the charts upside down. Calls were pushed before each grading (commits `321c9080`, `23be8883`, `1feee1df`). I recognised one day (April 7, 2025) and threw it out.

| Same 59 days, 1 micro | Net |
|---|---|
| **My calls** (46 trades, 37% win, PF 0.90) | **-$520** |
| My orders with a coin flip for the side, average | +$1,149 |
| S3 / S2 / S1 | +$231 / -$77 / -$1,300 |
| Noise area, as published / from 10:30 on | -$1,230 / -$469 |

- By round: +$693, +$179, -$1,392. Direction right 26 of 59. The feedback between rounds did not help.
- 59 days can only show a big edge. It says my reading adds nothing large; it cannot rank the rules. An earlier 240-chart test (`quant/x-blind`) also found no chart-reading edge.

## Biggest lesson
**Stop trying to name the day. Choose one go-with play, give it a wide stop, hold it to the close, and take every one.** The extra filters and the judgement calls I tried added nothing.

## What it would take
- At its measured size, S3 needs about 750 new trades (over 4 years) before the result clears luck on its own. The noise area needs about 800 trades (under 3 years). A few months on paper can catch a broken rule but cannot prove one.
- **The quick way is older data.** NQ 5-minute bars from before October 2021 would grade S2, S3 and the noise area as written, with nothing to tune. We do not have them in the repo.

## Versions tried
About 170 looks: 12 plain plays, 105 play-and-read pairs, 3 systems and 19 nearby settings, 3 combined-size rows, 16 noise-area splits, 5 no-trade groups, 10 ways to call the day. Only S1, S2 and S3 were written down as rules before any run.

## Not checked, and limits
- News days, holidays and half days were not separated. Half days are left out completely.
- 5-minute bars only: if the stop and a new high fall in the same bar, the stop is assumed first.
- ES starts April 2025, so it is a short second look. 2026 has been looked at many times in this repo.
- S3 grew out of earlier work here that already leaned toward "go with it", so 2021-25 is not fresh proof either.
- The first run judged noise-area trades from 10:00 by a read known only at 10:30. I found and fixed that before writing this (`PREREG.md`, addendum 2).

## Checks that passed
- My noise-area run matches `noise27` exactly: 1,449 trades, +$17,264. The table above shows 1,442 because it uses only days where every read exists.
- S2 and S3 were counted a second time from the raw file with separate code: same trades, same dollars.
- Scrambling every bar after the entry changed no signal in S1, S2 or S3.

- The random trades are a fair coin: before costs they average under $3 a trade over all years. Their own cost is why they lose. S1 does not beat them (p 0.51).
- The stop is live inside the entry bar itself. Only NQ and ES 5-minute bars were used, and nothing is measured in % of price, so the back-adjusted prices do not matter here.

## Files
Rerun everything (about 40 seconds): `python research/night1228/discretion/run.py` -> `results.json`. Trades: `trades_S3.csv`, `trades_S2.csv`, `trades_S1.csv`, `trades_N.csv` (noise area). Prices there are the bar prices; the $ columns include the costs. Playbook: `PLAYBOOK.md`. Rules fixed first: `PREREG.md`.

**Line for `docs/TESTED_AND_REJECTED.md`:** "Day type / open type / first-hour read used to choose breakout, fade or pullback (night1228/discretion): rejected, 105 pairs, best p 0.93 against shuffled reads. Dalton textbook tree: -$2,337. Fades of the first hour and first-touch VWAP pullbacks: lose in 2021-25 and 2026. S3 go-with only: +$327/mo 2021-25, fails 2026 Jan-Jun, paper only."
