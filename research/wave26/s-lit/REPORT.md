# When does LIT work? (lane s-lit, 2026-12-26)

Research only. Nothing changed in the bot, trading stays off. Rules were written before each run (PREREG.md; addenda A, B, C are marked).

## Answer
**No simple condition saves LIT.** 37 were tried; none keeps 80% of the profit and drops the bad weeks.
**The bigger finding: LIT's good 2026 looks mostly like tuning.** Jul-Oct was meant to be the independent check, and it was not one.
Plan on about **$0 a month** from LIT until new trades say otherwise, not the +$5,191 (Jan-Jun) or +$2,622 (Jul-Oct 16) a month in the backtest.

| Live LIT, costs in, base size | Trades | Net | $ a month | Worst drop | Losing weeks |
|---|---|---|---|---|---|
| Jan-Jun 2026 | 80 | +$31,640 | +$5,191 | -$2,247 | 14 |
| Jul 1-Oct 16 | 40 | +$9,739 | +$2,622 | -$1,466 | 9 |
| Oct 17-Dec 23 | 15 | -$1,910 | -$836 | -$1,910 | 6 |
| 2021-25 (5-minute bars) | 512 | -$3,802 | -$74 | -$22,141 | 148 |

## 1. Why the 2026 backtest flatters LIT
450 random settings of the same idea (same sweep, other filter values), same costs. Live LIT is one point in that family.

| | Middle setting, $ a month | Settings that make money | Live beats | Best tenth picked on Jan-Jun then made |
|---|---|---|---|---|
| Jan-Jun 2026 | +$1,484 | 90% | 95% of them | +$5,580 (picked here) |
| Jul-Oct 16 | **-$424** | **34%** | **all of them (rounded)** | **-$149** |
| Oct 17-Dec 23 | -$148 | 46% | 24% | +$716 |
| 2021-25 | -$49 | 45% | 48% | +$362 |

- Someone who picked settings on Jan-Jun alone would have **lost** a little in Jul-Oct. Live LIT made $2,622 a month there because many
  versions were compared on Jul-Oct too, and the ones that did well were kept.
- On data nobody tuned on, live LIT is ordinary: 48th of 100 in 2021-25, 24th of 100 since Oct 17.
- Fair point for LIT: changing one setting at a time mostly keeps Jul-Oct positive (s-litfilters: 14 of 15 changes). It is not a knife-edge,
  but those are neighbours of a point that was already chosen.

## 2. LIT against a random entry (same minute, same side, same exits, other days)
| Bars | Period | Trades | LIT, R a trade | Random | Chance of this by luck |
|---|---|---|---|---|---|
| 1m | Jan-Jun 2026 | 79 | +0.77 | -0.03 | 0.0002 |
| 1m | Jul-Oct 16 | 40 | +0.73 | -0.06 | 0.003 |
| 1m | Oct 17-Dec 23 | 15 | **-0.59** | 0.00 | 0.94 |
| 5m | 2022 | 117 | +0.29 | 0.00 | 0.04 |
| 5m | 2023 | 124 | -0.24 | -0.04 | 0.92 |
| 5m | 2024 / 2025 | 135 / 113 | +0.03 / 0.00 | -0.03 | 0.31 / 0.40 |
| 5m | 2026 | 85 | +0.10 | -0.02 | 0.25 |

The two strong rows are the tuned periods, so their odds are too kind. With the same 5-minute execution in every year, no year beats random
once nine looks are counted (best 2022: 0.26). **2026 was not a special year for the setup; the profit came from the 1-minute entry, and
1-minute bars exist here for 2026 only.** Setups that only the 1-minute version took made $19,785 of Jan-Jun's $31,640.

## 3. The 37 conditions
Tested: VXN, range growth, 20-day range, prior day type, overnight range, weekday, session, stop size (ATR and daily range), target distance,
first setup of the day, level type, long / short, yesterday's and the 20-day direction, and two new "are setups following through lately" meters.
Needed: keep 80% of profit in both 2026 halves, cut losing weeks by a third in both, cut the loss since Oct 17 by a third, beat live in 2021-25.

| Closest | Kept Jan-Jun / Jul-Oct | Bad weeks cut | Since Oct 17 | 2021-25 |
|---|---|---|---|---|
| Skip when last week was wide against the month | 93% / 99% | 34% / **17%** | -$1,658 (was -$1,910) | -$130 (was -$3,802) |
| Only 02:00-08:00 | 82% / 100% | **-7%** / 18% | -$1,626 | +$2,514 |
| Skip Thursday | 91% / 86% | **3%** / 25% | -$1,572 | +$8,822 |

- The first one looks nice, and still fails: alone it is 1 in 50 by luck, after 37 looks 3 in 4. Averaging over 10 days instead of 5 keeps only 65% / 55%.
  50K eval passes: 91 -> 97% (Jan-Jun), 100 -> 100% (Jul-Oct), but 24 -> 22% in 2021-25. **Not a yes / no card.**
- Half size instead of skipping: 0 of 37 pass.
- Why no filter can work here: **8 trades made 80% of the net profit of the 120 trades to Oct 16.** Miss two of them and the "80% kept" is gone.
  A useless rule that skips a third of trades keeps 57% in its worse half on average, and 86% if lucky. To pass 7 times in 10 a filter
  must skip half of the losers and only 1 winner in 10.

## 4. Where the money was (map)
- **Session:** 02:00-05:00 made $30,103 of the $41,379 to Oct 16. In 2021-25 the same hours lost $6,630.
- **Stop size:** under 25 points made $19,262 from 23 trades to Oct 16; 60-80 points made $1,275 from 22. In 2021-25 the small stops lost $6,224.
- **Market:** Jul-Oct liked calm (low 20-day range +$8,495, high -$600); 2021-25 liked wild (+$10,257 high, -$8,962 low). They contradict.
- **Yesterday's shape:** after a choppy day 0 of 21 won in Jan-Jun, then 7 of 12 won in Jul-Oct. That is what noise looks like.
Each of these flips in another period.

## 5. Is the bot doing what the backtest says? Yes
- 132 of 134 trades on 1-minute bars came out identical in separate code. The other 2 differ because the engine drops 5-minute windows whose 1-minute bars do not
  add up (0.4% of bars): harmless.
- Of 7 LIT fills since Oct 17 (bot and paper), 6 are in the replay with the **same exit**; entries at most 6 ticks worse, result within 0.02R.
  The 7th (Oct 19, paper, scratch) is a setup the Monday rule blocks in the replay.
- **Correction:** the Dec 22 04:10 losses were ATLAS's, not LIT's (STATE.md). The 12-23 trade review and s-litfresh count them as LIT.
- Fills do not explain the losses: 2 minutes late plus 2 extra ticks a side still leaves +$28,499 (Jan-Jun) and +$5,239 (Jul-Oct, 46% less).
- The bot took 5 of the 15 replay trades since Oct 17 (-4.1R). The 10 it missed were -4.7R together: being off cost nothing.

## What it means in $
- **Eval ($91.80):** 50K passes within 60 sessions 91% of starts in Jan-Jun, 100% in Jul-Oct (19 starts only), **24% in 2021-25 with 65% failed.**
  Base size here, not the live two-week eval size. A funded 50K reaches the first payout line ($2,600) 91% / 100% / 30%.
- **If LIT comes back, paper first.** Telling a real +0.3R edge from zero needs about **390 trades** (+0.5R: 141). At 2-3 a week that is years, so a good month proves nothing.
- The one thing that could change this: **1-minute bars for 2021-25.** They answer whether the 1-minute entry ever worked before it was tuned.

## What this cannot prove
- The first round's totals for Oct 17 on and 2021-25 were already known to earlier lanes. No period here is fully untouched.
- 2021-25 runs on 5-minute bars, so it judges the setup, not the 1-minute entry.
- The 450 settings include poor values on purpose; live ranking high in Jan-Jun is expected. The evidence is the drop after it.
- ES was not re-run: LIT on ES already lost in 2025 and Jan-Jun 2026 (12-20, 12-21).

Counted: 37 conditions, 9 follow-up versions, 6 fill stresses, 9 random-entry tests, 450 settings (descriptive).
Re-run (about 1.5 min): `for f in study rebuild followup placebo tuning; do python -X utf8 research/wave26/s-lit/$f.py; done`
