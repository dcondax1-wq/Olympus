# LIT chart autopsy (2026-12-21, paper research, no tuning)

**In plain words**
1. The streak is 13 LIT setups Oct 26 - Dec 18: 0 real winners (9 losses, 4 breakeven / tiny). Live it cost $992 on 4 trades (-$437, -$129, -$426 on 2 accounts, +$0); the replay is -$904 per micro.
2. It was NOT trading against the trend: 8 of 13 were WITH the 4H trend (2026 normal: 54%), and 11 of 13 bought discount / sold premium (2026 winners: 72% with the 4H, losers 45%). Trend and premium/discount are not what broke.
3. What IS different: the market. VIX was 19+ on 10 of 13 setups (2026 normal 22%, p=0.00003), and 10 of 13 days were one-way trend days (normal 38%), 6 of them straight against us.
4. Fast stop-outs: in 5 of 13 price came straight back through the sweep low/high within 30 min (normal 14%, p=0.03), i.e. a second sweep took our stop (it sits 1 tick past it).
5. Three of those (10-28, 12-01, 12-03) then ran 4-8R our way after stopping us out: right idea, the first sweep just was not the real one.
6. Wider stops, re-entry after a re-sweep, VIX and trend filters were all tested before and lost money (see the table): this autopsy does not give a new rule.
7. Honest read: LIT's 2026 edge needs calm, two-sided days; in fast trending weeks it behaves like its flat 2021-25 self (PF 1.0). Keep it paused until VIX/trend calm down or the 1-minute 2021-25 test says otherwise.

## Patterns (counts, two-sided binomial p vs the 2026 Jan - Oct 16 rate; permutation p for medians)

Sets: streak = every LIT setup Oct 17 - Dec 18 (13, the replay of the live settings on the repo's 1m/5m bars; the 4 live
fills 10-28, 11-16, 12-03, 12-15 are the same setups). Comparison = all 120 trades 2026 Jan 2 - Oct 16, the 18 Jan-Jun winners
(+0.5R or more; there are only 18), 33 Jan-Jun losers (-0.25R or worse) and all 511 trades 2021-25. About 30 facts were compared, so
1-2 of them will show p < 0.05 by luck: only the VIX line (p=0.00003) survives that; the rest are hints.

| Fact | Streak | 2026 Jan-Oct 16 | 2021-25 | p (streak vs 2026) | Winners vs losers | Real LIT principle or noise? |
|---|---:|---:|---:|---:|---|---|
| Sweep extreme retaken within 30 min (stop hunted twice) | 5/13 (38%) | 17/120 (14%) | 70/511 (14%) | 0.027 | winners with it: 0/18 2026 H1, 0/73 2021-25 | Real LIT idea (the true sweep came later) but seen only after entry, and close to automatic for a loser (the stop is 1 tick past the extreme). Already tested: re-sweep re-entry PF ~0, 50% wider stop saves 0-9% of stop-outs, wider stop cap rejected 11-27. |
| VIX 19 or higher at the setup | 10/13 (77%) | 26/120 (22%) | 205/511 | 0.00003 | 2026 VIX 19-25 trades still +0.42R avg; 2021-25 VIX 19-25 = -0.12R (worst bucket) | Regime, not a filter: 40 VIX/GEX/etc. filters tested 12-21, 0 passed (no third of VIX lost money in Jan-Jun). Agrees: explains the streak, cannot be traded on. |
| Trend day AGAINST the trade (day closes in the far 20%) | 6/13 | 24/120 (20%) | 151/511 (30%) | 0.030 | all trend days: 10/13 (77%) vs 46/120 (38%) (p=0.007) | Hindsight (known at the close). Sweep-and-reverse needs two-sided days; same reason as 'regime brain' rejected 12-02 (next-day regime not predictable). |
| Big displacement candle (top third of 2026, >= 1.22 ATR) | 9/13 | 40/120 (33%) | - | 0.014 | 2026 top third avg +0.39R vs ~+1.0R for the rest; 2021-25: no difference | Probably noise (flips in 2021-25); a fast market makes big candles. Not tested as a rule; do not build one from 13 trades. |
| Target reached before the stop by 16:00 (ignoring BE / cut) | 0/13 (0%) | 28/120 (23%) | 78/511 (15%) | 0.048 | best move by 16:00 median 1.7R vs 4.37R in 2026 (perm p=0.08) | Outcome, not a cause: the 5-8R VIX-band target never came; breakeven is not what cost us (2 BEs ran 5R later but never to the 6-8R target). |
| WITH the 4H trend (EMA20 > EMA50) | 8/13 (62%) | 65/120 (54%) | 224/511 (44%) | 0.78 | H1 winners 13/18 (72%) vs losers 15/33 (45%) (p=0.08); 2026 avg R with 1.2 / against 0.36 | NOT the streak's problem (only 3 of 9 losers were against the 4H). Agrees with 12-11: a trend filter would also cut 12 of 31 2026 winners. |
| WITH the daily trend | 7/13 (54%) | 60/120 (50%) | 243/511 (48%) | 1.00 | 2021-25 winners 43/73 (59%) vs losers 108/231 (47%) (p=0.08) | Same as the 4H: no difference in the streak. |
| Long in discount / short in premium (prior-day range) | 11/13 (85%) | 80/120 (67%) | 292/511 (57%) | 0.24 | 2026 avg R right side 0.61 vs wrong side 1.22 | The bot already sat on the right side; premium/discount does not separate winners (2026 'wrong side' trades did better). |
| Swept an Asia high/low | 3/13 (23%) | 44/120 (37%) | 177/511 (35%) | 0.40 | 2021-25 winners 17/73 (23%) vs losers 93/231 (40%) (p=0.008); in 2026 Asia sweeps did better | Flips between eras: noise. |
| With the overnight move (vs 18:00 open) | 6/13 (46%) | 41/120 (34%) | 213/511 (42%) | 0.39 |  | No difference. |
| CPI / FOMC / NFP day | 2/13 (15%) | 17/120 (14%) | 42/511 (8%) | 0.71 |  | No difference. |
| Stop size (median pts / 5m ATR) | 60.5 / 2.05 | 45.75 / 2.39 | 38.25 / 3.16 | pts 0.0332 / ATR 0.1976 | H1 winners 41.0 pts | Bigger in points only because NQ moves more; the same in ATR. Stops were not too tight. |
| Target distance (median R) / first opposing pool (R) | 5.69 / 0.5 | 5.73 / 0.58 | 4.68 / 0.48 | 0.9456 / 0.5584 |  | Same as 2026: the target always sits past 1-2 pools (first one ~0.5R away). 'Next-liquidity targets' were rejected 12-11 (they cut the 5-8R days). |

Time of day (setups): streak: NY 10-16 1, NY open 08-10 3, london 02-05 5, pre-NY 05-08 4; y2026_pre: NY 10-16 9, NY open 08-10 16, london 02-05 64, pre-NY 05-08 31; y2126: NY 10-16 70, NY open 08-10 106, london 02-05 202, pre-NY 05-08 133

Hindsight facts (trend day, retaken extreme, target reached) are only known after the entry: they describe what went wrong,
they cannot be a filter. Before-entry facts (trend, premium/discount, sweep type, news, time, stop, target) show no difference.

**Already tested and agreeing:** trend filters (12-11, 0 of 12 pass: cut $9-31k of Jan-Jun), market-condition filters incl. VIX
(12-21, 0 of 40), LIT wider stop cap (11-27), re-sweep re-entry (PF ~0), slump pause rules (12-15, 0 of 3: they fire after the damage).
This autopsy agrees with all of them; it adds the WHY: the streak sat in a high-VIX, one-way tape where the first sweep was not the
real one.

## Charts (one line per setup)

### Losing streak Oct 17 - Dec 18 (13 setups, 4 traded live)
- [10-26 08:37](charts/streak/2026-10-26_0837.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, with the 4H trend, stop 68 pts, breakeven (+0.00R), made $1 per micro
- [10-27 06:12](charts/streak/2026-10-27_0612.png) short, swept equal highs, Frankfurt 02-03 high, London 02-05 high, London 03-04 high, with the 4H trend, stop 68 pts, stop (-1.01R), lost $137 per micro
- [10-28 03:43](charts/streak/2026-10-28_0343.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, Frankfurt 02-03 high, with the 4H trend, stop 42 pts, stop (-1.02R), LIVE lost $437
- [11-03 15:39](charts/streak/2026-11-03_1539.png) long, swept equal lows, against the 4H trend, stop 68 pts, time (+0.20R), made $28 per micro
- [11-10 03:33](charts/streak/2026-11-10_0333.png) long, swept equal lows, against the 4H trend, stop 57 pts, stop (-1.02R), lost $115 per micro
- [11-11 03:56](charts/streak/2026-11-11_0356.png) short, swept equal highs, Frankfurt 02-03 high, with the 4H trend, stop 66 pts, 15-min cut (-0.32R), lost $42 per micro
- [11-16 06:16](charts/streak/2026-11-16_0616.png) long, swept London 03-04 low, against the 4H trend, stop 64 pts, stop (-1.01R), LIVE lost $129
- [12-01 09:04](charts/streak/2026-12-01_0904.png) long, swept equal lows, with the 4H trend, stop 50 pts, stop (-1.02R), lost $101 per micro
- [12-02 05:34](charts/streak/2026-12-02_0534.png) long, swept London 03-04 low, with the 4H trend, stop 53 pts, breakeven (+0.01R), made $1 per micro
- [12-03 04:29](charts/streak/2026-12-03_0429.png) long, swept equal lows, Frankfurt 02-03 low, London 03-04 low, with the 4H trend, stop 52 pts, stop (-1.02R), LIVE lost $213 per account x2
- [12-15 06:25](charts/streak/2026-12-15_0625.png) long, swept equal lows, London 02-05 low, London 03-04 low, against the 4H trend, stop 40 pts, breakeven (+0.01R), LIVE made $0
- [12-17 02:10](charts/streak/2026-12-17_0210.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, with the 4H trend, stop 60 pts, 15-min cut (-0.49R), lost $60 per micro
- [12-18 08:00](charts/streak/2026-12-18_0800.png) short, swept equal highs, London 02-05 high, against the 4H trend, stop 77 pts, stop (-1.01R), lost $155 per micro

### 2026 Jan-Jun winners (all 18 with +0.5R or more)
- [01-05 08:54](charts/h1_winners/2026-01-05_0854.png) long, swept equal lows, against the 4H trend, stop 47 pts, target (+2.19R), made $207 per micro
- [01-06 02:14](charts/h1_winners/2026-01-06_0214.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, with the 4H trend, stop 15 pts, target (+6.60R), made $198 per micro
- [01-07 04:43](charts/h1_winners/2026-01-07_0443.png) long, swept equal lows, Frankfurt 02-03 low, London 03-04 low, with the 4H trend, stop 22 pts, target (+6.03R), made $265 per micro
- [01-22 09:24](charts/h1_winners/2026-01-22_0924.png) short, swept equal highs, London 02-05 high, with the 4H trend, stop 24 pts, target (+6.44R), made $303 per micro
- [02-02 02:07](charts/h1_winners/2026-02-02_0207.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, with the 4H trend, stop 80 pts, target (+6.17R), made $990 per micro
- [02-13 05:32](charts/h1_winners/2026-02-13_0532.png) short, swept Frankfurt 02-03 high, London 03-04 high, with the 4H trend, stop 26 pts, target (+5.61R), made $289 per micro
- [03-16 06:12](charts/h1_winners/2026-03-16_0612.png) long, swept equal lows, London 02-05 low, London 03-04 low, against the 4H trend, stop 51 pts, target (+3.63R), made $371 per micro
- [03-18 07:24](charts/h1_winners/2026-03-18_0724.png) short, swept equal highs, London 03-04 high, with the 4H trend, stop 26 pts, target (+7.97R), made $423 per micro
- [03-23 06:58](charts/h1_winners/2026-03-23_0658.png) long, swept equal lows, against the 4H trend, stop 55 pts, target (+5.64R), made $618 per micro
- [03-27 03:06](charts/h1_winners/2026-03-27_0306.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, with the 4H trend, stop 80 pts, target (+6.15R), made $987 per micro
- [04-01 13:44](charts/h1_winners/2026-04-01_1344.png) short, swept equal highs, with the 4H trend, stop 40 pts, time (+2.85R), made $230 per micro
- [04-13 08:34](charts/h1_winners/2026-04-13_0834.png) long, swept equal lows, Frankfurt 02-03 low, London 02-05 low, London 03-04 low, with the 4H trend, stop 61 pts, target (+2.55R), made $310 per micro
- [04-17 02:39](charts/h1_winners/2026-04-17_0239.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, equal lows, with the 4H trend, stop 14 pts, target (+7.95R), made $231 per micro
- [05-01 08:46](charts/h1_winners/2026-05-01_0846.png) long, swept Asia 18-00 low, equal lows, London 02-05 low, with the 4H trend, stop 43 pts, time (+5.88R), made $503 per micro
- [05-26 03:58](charts/h1_winners/2026-05-26_0358.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, Frankfurt 02-03 low, with the 4H trend, stop 30 pts, target (+7.98R), made $479 per micro
- [05-27 03:15](charts/h1_winners/2026-05-27_0315.png) long, swept Asia 20-00 low, with the 4H trend, stop 60 pts, target (+4.39R), made $525 per micro
- [06-04 03:52](charts/h1_winners/2026-06-04_0352.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, Frankfurt 02-03 high, pmh, PWH, against the 4H trend, stop 42 pts, target (+6.42R), made $536 per micro
- [06-19 12:03](charts/h1_winners/2026-06-19_1203.png) short, swept Tokyo 19-00 high, Asia 20-00 high, equal highs, NY 8:30 high, NY 8-9 high, NY 9:30-10:30 high, NY 9:30 high, pre-market high, against the 4H trend, stop 24 pts, time (+1.41R), made $67 per micro

### 2026 Jan-Jun losers (20 at random)
- [01-15 02:40](charts/h1_losers/2026-01-15_0240.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, against the 4H trend, stop 30 pts, stop (-1.03R), lost $61 per micro
- [01-29 07:13](charts/h1_losers/2026-01-29_0713.png) long, swept equal lows, London 02-05 low, London 03-04 low, with the 4H trend, stop 46 pts, 15-min cut (-0.48R), lost $45 per micro
- [01-30 02:12](charts/h1_losers/2026-01-30_0212.png) long, swept equal lows, with the 4H trend, stop 61 pts, 15-min cut (-0.58R), lost $71 per micro
- [02-12 05:33](charts/h1_losers/2026-02-12_0533.png) short, swept equal highs, Frankfurt 02-03 high, London 02-05 high, London 03-04 high, with the 4H trend, stop 32 pts, stop (-1.03R), lost $66 per micro
- [02-17 02:15](charts/h1_losers/2026-02-17_0215.png) short, swept equal highs, with the 4H trend, stop 42 pts, stop (-1.02R), lost $85 per micro
- [02-19 07:40](charts/h1_losers/2026-02-19_0740.png) long, swept London 02-05 low, against the 4H trend, stop 69 pts, stop (-1.01R), lost $140 per micro
- [03-03 06:02](charts/h1_losers/2026-03-03_0602.png) long, swept equal lows, London 02-05 low, London 03-04 low, PDL, against the 4H trend, stop 56 pts, stop (-1.02R), lost $113 per micro
- [03-04 03:40](charts/h1_losers/2026-03-04_0340.png) short, swept equal highs, Frankfurt 02-03 high, with the 4H trend, stop 62 pts, 15-min cut (-0.56R), lost $70 per micro
- [03-13 10:22](charts/h1_losers/2026-03-13_1022.png) long, swept NY 8:30 low, NY 8-9 low, against the 4H trend, stop 66 pts, stop (-1.01R), lost $133 per micro
- [03-31 04:53](charts/h1_losers/2026-03-31_0453.png) short, swept equal highs, Frankfurt 02-03 high, London 03-04 high, with the 4H trend, stop 81 pts, 15-min cut (-0.34R), lost $54 per micro
- [04-03 04:05](charts/h1_losers/2026-04-03_0405.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, Frankfurt 02-03 low, against the 4H trend, stop 44 pts, stop (-1.02R), lost $90 per micro
- [04-21 03:15](charts/h1_losers/2026-04-21_0315.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, nwog, against the 4H trend, stop 36 pts, stop (-1.03R), lost $75 per micro
- [04-28 04:53](charts/h1_losers/2026-04-28_0453.png) long, swept equal lows, Frankfurt 02-03 low, London 03-04 low, with the 4H trend, stop 44 pts, 15-min cut (-0.37R), lost $32 per micro
- [05-07 05:48](charts/h1_losers/2026-05-07_0548.png) long, swept London 03-04 low, with the 4H trend, stop 44 pts, 15-min cut (-0.56R), lost $48 per micro
- [05-08 08:23](charts/h1_losers/2026-05-08_0823.png) short, swept equal highs, against the 4H trend, stop 34 pts, stop (-1.03R), lost $69 per micro
- [05-11 06:05](charts/h1_losers/2026-05-11_0605.png) short, swept equal highs, Frankfurt 02-03 high, London 02-05 high, London 03-04 high, against the 4H trend, stop 52 pts, stop (-1.02R), lost $106 per micro
- [05-13 07:46](charts/h1_losers/2026-05-13_0746.png) long, swept equal lows, with the 4H trend, stop 30 pts, stop (-1.03R), lost $62 per micro
- [05-25 10:55](charts/h1_losers/2026-05-25_1055.png) short, swept equal highs, NY 8:30 high, NY 8-9 high, pre-market high, against the 4H trend, stop 67 pts, time (-0.55R), lost $73 per micro
- [06-16 05:27](charts/h1_losers/2026-06-16_0527.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, Frankfurt 02-03 high, London 03-04 high, PDH, against the 4H trend, stop 48 pts, stop (-1.02R), lost $98 per micro
- [06-24 04:30](charts/h1_losers/2026-06-24_0430.png) long, swept Frankfurt 02-03 low, London 03-04 low, against the 4H trend, stop 75 pts, stop (-1.01R), lost $152 per micro

### 2021-25 (20 at random, 5m)
- [01-11 02:10](charts/y2021_25/2022-01-11_0210.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, equal lows, nwog, against the 4H trend, stop 34 pts, breakeven (+0.01R), made $1 per micro
- [10-19 05:45](charts/y2021_25/2022-10-19_0545.png) long, swept Frankfurt 02-03 low, London 03-04 low, with the 4H trend, stop 81 pts, stop (-1.01R), lost $164 per micro
- [01-09 05:05](charts/y2021_25/2023-01-09_0505.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, Frankfurt 02-03 high, London 03-04 high, PWH, with the 4H trend, stop 30 pts, stop (-1.03R), lost $61 per micro
- [03-31 04:00](charts/y2021_25/2023-03-31_0400.png) long, swept Asia 20-00 low, equal lows, Frankfurt 02-03 low, with the 4H trend, stop 15 pts, stop (-1.06R), lost $32 per micro
- [06-02 02:45](charts/y2021_25/2023-06-02_0245.png) long, swept equal lows, with the 4H trend, stop 23 pts, breakeven (+0.01R), made $1 per micro
- [07-05 15:15](charts/y2021_25/2023-07-05_1515.png) long, swept equal lows, with the 4H trend, stop 58 pts, time (-0.40R), lost $45 per micro
- [08-29 02:25](charts/y2021_25/2023-08-29_0225.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, PDH, with the 4H trend, stop 14 pts, stop (-1.07R), lost $30 per micro
- [01-03 10:05](charts/y2021_25/2024-01-03_1005.png) long, swept NY 8:30 low, NY 8-9 low, pre-market low, against the 4H trend, stop 58 pts, stop (-1.02R), lost $118 per micro
- [01-31 05:35](charts/y2021_25/2024-01-31_0535.png) long, swept Asia 18-00 low, Tokyo 19-00 low, Asia 20-00 low, equal lows, Frankfurt 02-03 low, London 03-04 low, PWL, with the 4H trend, stop 38 pts, stop (-1.02R), lost $79 per micro
- [04-25 06:50](charts/y2021_25/2024-04-25_0650.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, London 02-05 high, London 03-04 high, ndog, with the 4H trend, stop 32 pts, breakeven (+0.01R), made $1 per micro
- [08-27 04:00](charts/y2021_25/2024-08-27_0400.png) long, swept equal lows, Frankfurt 02-03 low, with the 4H trend, stop 32 pts, stop (-1.03R), lost $65 per micro
- [09-12 03:00](charts/y2021_25/2024-09-12_0300.png) short, swept Asia 18-00 high, Tokyo 19-00 high, Asia 20-00 high, equal highs, with the 4H trend, stop 40 pts, breakeven (+0.01R), made $1 per micro
- [10-01 07:35](charts/y2021_25/2024-10-01_0735.png) short, swept equal highs, London 02-05 high, against the 4H trend, stop 56 pts, target (+4.82R), made $538 per micro
- [06-16 05:40](charts/y2021_25/2025-06-16_0540.png) short, swept Frankfurt 02-03 high, London 03-04 high, against the 4H trend, stop 49 pts, stop (-1.02R), lost $99 per micro
- [07-04 09:55](charts/y2021_25/2025-07-04_0955.png) long, swept equal lows, NY 8:30 low, NY 8-9 low, with the 4H trend, stop 42 pts, time (-0.57R), lost $49 per micro
- [07-22 06:00](charts/y2021_25/2025-07-22_0600.png) long, swept equal lows, Frankfurt 02-03 low, London 02-05 low, London 03-04 low, with the 4H trend, stop 15 pts, breakeven (+0.02R), made $1 per micro
- [09-18 08:45](charts/y2021_25/2025-09-18_0845.png) short, swept equal highs, London 02-05 high, against the 4H trend, stop 32 pts, breakeven (+0.01R), made $1 per micro
- [12-09 03:40](charts/y2021_25/2025-12-09_0340.png) short, swept equal highs, Frankfurt 02-03 high, against the 4H trend, stop 21 pts, breakeven (+0.01R), made $1 per micro
- [12-16 08:10](charts/y2021_25/2025-12-16_0810.png) short, swept Tokyo 19-00 high, Asia 20-00 high, with the 4H trend, stop 48 pts, stop (-1.02R), lost $97 per micro
- [12-24 03:25](charts/y2021_25/2025-12-24_0325.png) long, swept equal lows, with the 4H trend, stop 11 pts, stop (-1.09R), lost $24 per micro

Code: `python research/lit/autopsy/autopsy.py tag` (tags.json, stats.json), `charts.py` (charts), `report.py` (this file +
the phone page `tools/web_public/research/litautopsy/index.html`). Engine untouched; LIT run = tools/refresh_backtests._lit_rows.
