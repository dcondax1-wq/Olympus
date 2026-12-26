# Can ATLAS get in better? (lane s-entry, 12-26, research only)

**No. Over the whole test all 23 other ways in made less money than today's simple rule: market order at the next 5-minute open.** A few won
single periods, none won all three. Rules were written down first (PREREG.md, commit 3430ffe0). Nothing live changes, there is no yes / no card.

## In dollars ($250 risk a trade, costs in)
| | today | nearest others |
|---|---|---|
| 2021-25 | $377 a month, max drawdown $12,810 | C4 $476, E4 $457 (both lose clearly in 2026) |
| 2026 Jan-Jun | **$3,586 a month** | best other: E2 $3,188 |
| 2026 Jul 1-Oct 16 | $1,377 a month | L2 $2,151, L4 $1,809 (both about $50 a month in 2021-25) |
| Better than today in all three periods | | **0 of 23** |
| Funded 25K, first payout reached (2026 days) | 76% | C4 68%, 1-minute confirmation 69%, limit 0.25R better 54% |

No variant wins more than one of the three periods. After counting all 23 tries, every p-value is 1.0.

## Why each idea fails
- **1-minute confirmation (M1-M4):** costs $1,100 to $2,300 a month in Jan-Jun and $980 to $1,390 in Jul-Oct.
- **Limit at the level (L1-L5):** the better price is real, but the trades it misses are worth more. L1 in 2021-25: +$37,397 on the trades
  it fills, $56,034 of profit missed. Big winners (3R+) are 53-82% of all gains, and most of them never come back half an R in the first 30 minutes.
- **Second touch (S1-S3):** drops half to three quarters of the signals and most of the money: $132 to $292 a month in Jul-Oct against $1,377.
- **Candle size (C1-C5):** the four skip rules are no better than skipping at random (random skips did as well in 8% to 99% of draws).
  C3 (skip candles over 1.5 ATR) kept $371 of $377 a month in 2021-25 with a $7,152 drawdown instead of $12,810, but lost $504 a month in Jan-Jun.
- **Spreading the entry (E1-E4):** less money. E1 looked better for evals (first payout 81% against 77%), but today's entry at the same
  average size (88%) gives 83%: it was only the smaller size.

## All 23
ATR = normal 5-minute candle size, R = the stop distance. M rows are 1-minute bars, the rest 5-minute bars. ES = Apr 2025 to Dec 2026, one MES stream.
| id | entry | $ a month 2021-25 / Jan-Jun / Jul-Oct / fresh | profit factor (same order) | max drawdown 2021-25 / worst 2026 period | trades a week 2021-25 / Jan-Jun | $ a month at 8 ticks: 2021-25 / Jan-Jun / Jul-Oct | ES total |
|---|---|---|---|---|---|---|---|
| TODAY | **today: market at the next open** | $377 / $3,586 / $1,377 / $2,272 | 1.13 / 3.06 / 2.18 / 2.4 | $12,810 / $1,321 | 4.98 / 4.22 | $0 / $3,384 / $1,238 | -$1,040 |
| M1 | 1-min close our way within 5 min, else skip | no data / $2,481 / $525 / $164 | no data / 3.91 / 1.69 / 1.17 | no data / $1,244 | no data / 2.59 | no data / $2,364 / $435 | no data |
| M2 | 1-min close past the signal candle, 15 min | no data / $2,128 / $119 / $817 | no data / 3.51 / 1.16 / 2.07 | no data / $1,292 | no data / 2.24 | no data / $2,029 / $48 | no data |
| M3 | 1-min dip, then turn back, 15 min | no data / $1,253 / $327 / $2,021 | no data / 2.0 / 1.37 / 2.98 | no data / $1,560 | no data / 2.98 | no data / $1,110 / $235 | no data |
| M4 | M3, but market after 15 min | no data / $1,513 / $214 / $2,021 | no data / 2.13 / 1.22 / 2.98 | no data / $1,738 | no data / 3.21 | no data / $1,346 / $116 | no data |
| F1 | next 5-min candle must agree | $198 / $1,730 / $212 / $413 | 1.16 / 4.45 / 1.53 / 1.78 | $7,257 / $1,004 | 2.29 / 1.66 | $65 / $1,655 / $169 | $6,221 |
| F2 | 5-min close past the signal candle, 3 candles | $211 / $1,451 / -$142 / $1,235 | 1.16 / 3.41 / 0.69 / 3.26 | $9,262 / $1,080 | 2.49 / 1.78 | $70 / $1,382 / -$183 | $8,781 |
| L1 | limit at the swept level, 30 min | $72 / $1,775 / $1,263 / $4,596 | 1.04 / 2.85 / 2.44 / 4.06 | $17,347 / $1,171 | 2.75 / 2.05 | $0 / $1,717 / $1,202 | -$8,148 |
| L2 | limit at the swept level, 60 min | $44 / $1,509 / $2,151 / $4,371 | 1.02 / 2.24 / 3.11 / 3.53 | $18,594 / $1,508 | 3.01 / 2.28 | -$28 / $1,451 / $2,090 | -$4,802 |
| L3 | limit at the turn (CISD) level, 30 min | $21 / $1,395 / $1,118 / $3,309 | 1.01 / 1.94 / 2.05 / 3.03 | $12,499 / $2,122 | 3.63 / 2.86 | $7 / $1,389 / $1,103 | -$8,005 |
| L4 | limit 0.25R better, 30 min | $55 / $1,390 / $1,809 / $2,438 | 1.02 / 1.91 / 2.67 / 2.38 | $13,347 / $1,873 | 3.88 / 3.06 | $55 / $1,390 / $1,809 | $624 |
| L5 | limit 0.5R better, 30 min | $27 / $1,649 / $772 / $1,324 | 1.01 / 2.26 / 1.74 / 1.85 | $12,197 / $1,738 | 2.85 / 2.36 | $27 / $1,649 / $772 | -$12,398 |
| S1 | second touch of the level, 60 min | $71 / $641 / $214 / $993 | 1.07 / 2.3 / 1.6 / 2.9 | $9,473 / $1,673 | 1.7 / 1.28 | -$64 / $564 / $185 | -$317 |
| S2 | second touch of the level, 120 min | -$4 / $607 / $292 / $993 | 1.0 / 1.93 / 1.71 / 2.9 | $11,574 / $2,397 | 1.89 / 1.47 | -$158 / $520 / $259 | -$2,083 |
| S3 | second touch of the turn level, 60 min | $195 / $1,181 / $132 / $1,455 | 1.13 / 2.45 / 1.18 / 3.09 | $11,826 / $1,282 | 2.47 / 1.82 | $18 / $1,087 / $72 | $4,874 |
| C1 | signal candle body at least 0.5 ATR | $202 / $1,879 / $1,121 / -$2 | 1.09 / 2.33 / 2.59 / 1.0 | $14,815 / $1,510 | 4.05 / 3.4 | -$89 / $1,732 / $1,044 | -$2,958 |
| C2 | signal candle body at least 0.8 ATR | $262 / $1,392 / $294 / -$441 | 1.17 / 2.36 / 1.59 / 0.48 | $11,253 / $1,342 | 2.76 / 2.32 | $72 / $1,300 / $249 | -$7,304 |
| C3 | skip a candle over 1.5 ATR | $371 / $3,082 / $1,251 / $2,381 | 1.15 / 2.89 / 2.13 / 2.57 | $7,152 / $1,255 | 4.29 / 3.87 | $28 / $2,885 / $1,117 | -$3,015 |
| C4 | candle must close in its best 25% | $476 / $1,723 / $658 / $1,430 | 1.23 / 2.44 / 1.74 / 2.16 | $13,938 / $1,273 | 3.65 / 2.78 | $212 / $1,607 / $565 | -$521 |
| C5 | small candle: wait for a bigger one | $321 / $1,892 / $974 / -$203 | 1.13 / 2.26 / 2.15 / 0.85 | $14,240 / $1,557 | 4.36 / 3.71 | $10 / $1,734 / $893 | -$294 |
| E1 | half now, half 0.25R better | $295 / $2,431 / $1,444 / $2,391 | 1.13 / 2.65 / 2.45 / 2.79 | $9,804 / $1,022 | 4.95 / 4.22 | $89 / $2,315 / $1,361 | -$869 |
| E2 | half now, half 5 min later | $223 / $3,188 / $1,188 / $2,315 | 1.08 / 3.13 / 2.16 / 2.67 | $14,832 / $1,132 | 4.94 / 4.18 | -$126 / $2,996 / $1,054 | $2,477 |
| E3 | thirds: now, +5, +10 min | $277 / $2,793 / $1,008 / $2,060 | 1.1 / 2.93 / 2.01 / 2.59 | $14,208 / $1,132 | 4.92 / 4.18 | -$54 / $2,607 / $881 | $5,561 |
| E4 | half now, half once 0.5R in profit | $457 / $2,684 / $1,040 / $1,920 | 1.19 / 2.9 / 2.15 / 2.53 | $11,208 / $1,190 | 4.93 / 4.14 | $172 / $2,525 / $935 | $6,291 |

On 5-minute bars MACD exits differ a little from the live 1-minute walk; with the live walk today's book is the published
$19,000 / $21,326 / $4,884 / $5,000, all 1,439 trades equal to the cent. On both bar sizes the same variants beat, or fail to beat, today in each 2026 period.
ES is weak for ATLAS whatever the entry: today's entry -$1,040. Some variants are positive there (E4 $6,291, F2 $8,781). They fail on NQ, so that is not evidence.

## What came out of it (after the fact, not pre-registered)
1. **The fill matters more than the entry rule.** Each extra tick at entry costs $54 a month in 2021-25 and $29 in 2026.
   At 8 ticks the 2021-25 profit is exactly gone (-$2). The earlier fill study used 8 ticks; counting each of the 10 live signals once, the middle one is 4.
   That is a very small sample.
2. **Single results hang on small differences.** Six EMA winners of $663 to $1,915 become about $0 when entered one minute later, because price then
   touches the breakeven stop first. Replaying 2026 with random fill errors of up to 4 ticks: Jan-Jun stays $19,300 to $23,700.
   Jul-Oct depends on how often the breakeven stop is updated: middle $4,841 when it moves on 5-minute bars (backtest $4,884), only $3,617 when it moves
   on 1-minute bars (backtest $5,342). **Read Jul-Oct as $1,000 to $1,400 a month.**
3. **Being late hurts in 2026.** One minute late: Jan-Jun $21,326 becomes $17,123, Jul-Oct $5,342 becomes $2,595. Part of that: 17 of 215 signals
   are refused because the stop is then over 80 points away. In 2021-25 lateness is noise: 5 min late -$4,239, 10 min late $16,972. That swing shows how
   thin the 2021-25 profit is.
4. **The quick push after a signal is a 2026 thing.** 30 minutes after the signal price had moved +0.40R (standard error 0.16) in Jan-Jun, +0.27R (0.17) in
   Jul-Oct, +0.04R (0.04) in 2021-25 and +0.01R (0.33) in the fresh months. ATLAS was picked on early 2026, so this is a warning about the edge itself.
5. **Entering at once against a random moment in the next hour** (1,000 draws, own random delay per signal). NQ: at once is better in every period
   (p 0.057 in 2021-25, 0.001, 0.023, 0.037 after). Part of that is mechanical, because a late signal can be cancelled. **ES: no better than random in
   any period** (p 0.39 to 0.86), so the second market does not confirm that ATLAS's timing is special.
6. **F2 is the only variant with profit in every calendar year**, 2021 to 2026, and it is positive on ES. It still made $26,449 less than today, lost
   $505 in Jul-Oct and reaches the funded payout less often (67% against 76% on 2026 days). Picked after looking at 23, so not a lead.
   Today by year: 2021 $4,266, 2022 $522, 2023 $6,941, 2024 -$3,316, 2025 $10,588, 2026 $31,210.

## What 1-minute data can and cannot prove
- It exists only from Dec 28, 2025: 179 ATLAS signals up to Oct 16, in the same year ATLAS was picked on.
- It CAN rule ideas out, and it did: the 1-minute rules lost by $10,000 to $18,000. It also confirms the order of fills inside a 5-minute bar.
- It CANNOT prove a winner. An entry rule would need to add roughly $1,100 to $1,450 a month to show up in a single fair test, $1,600 to $2,150 after
  counting 23 tries. A real gain of $200 a month would be invisible.
- Next useful step: the 2021-25 1-minute history from the PC (EXPORT_ALL.bat, already on the owner's list). `entry.py` reads `data/NQ_1m.csv`, so
  M1-M4 can be run on five years unchanged.

## Limits
Signals are fixed: a variant can skip or delay one, not find a new one later that day. Limits fill on a 1-tick trade-through (no queue model).
The eval figures use the shared s-prop simulator with its default open-loss guess and 1,000 to 1,500 paths. Pass rates move by 1 to 3 points from run to run.

## Run again (about 2 minutes)
`signals.py`, `entry.py check`, `entry.py run`, `after.py`, `evals.py`, `jitter.py`, `placebo.py` in this folder; test: `python -X utf8 tests/test_w26_s_entry.py`.
