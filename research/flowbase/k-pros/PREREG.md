# k-pros PREREG: do the pros' "when NOT to trade" rules describe something real on NQ? (Fri 2026-12-25)

Written and committed BEFORE any run. The lane is mostly reading; this is a small check of the pass rules that several pros state and that
our 5-minute bars can judge. No strategy is proposed, nothing here can change a bot.

**Data.** `data/NQ_5m.csv` through `tools/quant/harness.py`, RTH 09:30-16:00 ET. A day counts with >= 70 of 78 RTH bars and one contract
segment. Periods judged apart: **A = 2021-10..2025-12**, **B = 2026-01..2026-12-24**. ADR20 = mean RTH range of the prior 20 counted days.
**Statistics.** Difference of means; days are the unit (day-block bootstrap, 2,000 draws, seed 1225, two-sided p). A rule **HOLDS** only
if the sign is as taught in A and in B and p < 0.05 in both. Otherwise NOT SHOWN.

| test | taught by | rule | outcome |
|---|---|---|---|
| T1a | S. Pulcini (relative volume under 100% = chop) | at 10:00, 10:30 .. 15:00: volume of the last 30 min / mean of the same clock slot over the prior 20 counted days; LOW < 1.0, HIGH >= 1.0 | next 30 min efficiency = abs(close - open) / (high - low); taught: LOW smaller |
| T1b | same | same | next 30 min range / ADR20; taught: LOW smaller |
| T2a | FT71 (European close to the last hour is not worth it), Pulcini (midday is where he lost millions) | 30-min blocks 11:30-15:00 against 09:30-11:30 and 15:00-16:00 | efficiency; taught: midday smaller |
| T2b | same | same | range / ADR20; taught: midday smaller |
| T3 | J. Grady ("are you getting paid?": press when the first trades follow through, stop when they do not) | breakout = a 5m close beyond the high / low of the previous 6 RTH bars, 10:00-15:00; enter next open; U = 2 x mean range of the previous 6 bars; +1U before -1U = paid (both in one bar = not paid; neither by 15:55 = marked at the 15:55 open); one trade at a time. Days whose first two trades both had gross result > 0 against days where both had <= 0 | mean result in U of the day's 3rd and later trades, gross; taught: larger after two paid trades. Net $ for 1 MNQ shown ($1.90 + 1 tick a fill) |

**Table only, no test (T4).** Noise and stops (Pulcini: a 20-point stop in a 90-point 5m ATR gets hit by rotation alone): from every clock slot
10:00..15:00, average of long and short, share of stops at k x (mean range of the previous 6 bars), k = 1, 2, 3, 4, 6, touched within 15, 30, 60
min; and the size of that 5m range in points by clock slot, last 60 counted days.

Tests counted for the wave: **5** (each in two periods).
