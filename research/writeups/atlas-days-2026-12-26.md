---
title: ATLAS sit-out days (2026-12-26) - 62 kinds of day known before 09:30; none beats trading every day in 2021-25 and both 2026 halves; nothing changed
family: second
date: 2026-12-26
status: rejected (no change). second_model.json, account B, live_model*.json, sizing untouched.
summary: Which days should ATLAS sit out, known before 09:30? 62 day facts (overnight range, gap, VIX / VXN / term structure, dealer gamma, weekday, month cycle, expiry, prior-day type), each stamped with the time it is known, on the whole live ATLAS book at $250 a trade with costs. 0 of 62 help in all three periods. Nearest is skipping the last 3 trading days of the month (+$9,777 / -$1,846 / -$9), luck 34 in 100. A monthly picker with no hindsight costs $17,009. Pairs, bigger size on good days, drawdown-only, the three-day cycle and ES all sit inside luck. 802 of 1,186 trades start before 09:30.
runs: none (research/wave26/s-days/results.json, more.json, cycle.json, es.json, account.json, evals.json)
---

# Which days should ATLAS sit out? None we can name before 09:30.

| Question | Answer |
|---|---|
| Is there a kind of day, known before 09:30, that ATLAS should skip? | **No. Trade every day.** 0 of 62 day rules beat it in 2021-25, Jan-Jun 2026 and Jul-Dec 2026 |
| Closest one | Skip the last 3 trading days of the month: +$9,777 in 2021-25, but **-$1,846 in Jan-Jun 2026** and -$9 in Jul-Dec. A best rule this good turns up by luck in 34 of 100 lists |
| Let a machine pick the days each month from past trades only | **Costs $17,009** (-$5,700 / -$10,929 / -$379). Learning from only the last year costs $15,120 |
| Skip days to cut the worst drawdown? | Skipping after a wide day cuts it $12,620 -> $7,059, but gives up $12,003 of 2026 profit. A cut that big is luck in 56 of 100 lists |
| Your steps | None. Nothing changed live |

$250 risk a trade, costs in, 1,186 trades, Oct 2021 to Dec 22 2026, futures bars only. Simulated trades, not account results.

## What is worth knowing
1. **09:30 is too late.** 802 of 1,186 ATLAS trades start before 09:30, and they made $31,115 of the $37,905. The overnight range, the gap and the
   opening place can only touch the other 384 trades ($6,791).
2. **What looked bad in the old years was good in 2026.** The five rules that saved most in 2021-23 (+$6,745 each on average) then cost
   $5,249 in Jan-Jun 2026 and $2,667 in Jul-Dec. Rule rankings barely carry over between any two periods (rank correlation -0.11 to +0.15).
3. **The day facts he asked about, skip $ in 2021-25 / Jan-Jun / Jul-Dec 2026** (plus = skipping helped):

| Skip when | $ | Skip when | $ |
|---|---|---|---|
| Overnight range small | +1,268 / -1,026 / +770 | Dealer gamma negative | +552 / -2,880 / -1,375 |
| Overnight range wide | +4 / -2,149 / -1,564 | Dealer gamma in its low third | +893 / -9,992 / -7,215 |
| Big gap | +740 / -1,798 / -1,700 | VIX above its usual | -1,886 / -7,389 / -6,644 |
| Small gap | -763 / -1,491 / +374 | VIX/VIX3M high (fear now) | -2,236 / -6,580 / -6,163 |
| Open above yesterday's high | +3,361 / -117 / -470 | VXN/VIX high | -4,894 / -12,247 / -8,215 |
| Yesterday trended up | +3,585 / -3,955 / -243 | Friday | +9,914 / -5,654 / -4,634 |
| Yesterday trended down | -7,244 / -3,624 / -3,307 | Expiry week | -8,994 / -6,883 / -3,280 |
| Yesterday inside day | -4,433 / -1,383 / -490 | Three-day cycle, day 1 / 2 / 3 | none better in 2026 (-$2,360 to -$8,331) |

4. **Two facts together** (694 pairs): 8 helped in all three periods; plain luck gives 13. The best is luck in 32 of 100 lists.
5. **Bigger on "good" days** is luck too: the first 3 days of the month made $110 a trade against $32 on average, and a best cell at least that good
   shows up in 86 of 100 shuffled lists. A monthly picker trading 1.5x on them did worse than most shuffles.
6. **ES agrees there is nothing stable:** the ranking of the 62 rules on ES has no link to NQ over the same dates (rank correlation -0.03). Skipping month end and the
   day after a holiday helped ES in all three periods, but ATLAS makes about nothing on ES (+$81 / -$2,817 / +$3,104) and both cost money on NQ in 2026.

## His funded 25K (from today's balance, 2,000 paths, days like each period)
| | First payout by end of January, per 100 | Lost in 6 months, per 100 | $ to him in 6 months |
|---|---|---|---|
| Trade every day, days like Jan-Jun / Jul-Dec 2026 / 2021-25 | 47 / 27 / 10 | 11 / 17 / 79 | $2,094 / $1,568 / $129 |
| Skip month end | 46 / 20 / 10 | 6 / 19 / 68 | $2,155 / $1,300 / $176 |
| Machine picks the days | 16 / 16 / 2 | 10 / 21 / 50 | $816 / $1,028 / $58 |

Skip month end is a mixed bag (safer on 2021-25 and Jan-Jun days, slower and poorer on Jul-Dec days), so it fails the rule set before the run.
**Passing a Builder 50K eval with ATLAS alone** (a start on every day): 24 / 99 / 92 / 97 in 100 trading every day, 29 / 98 / 100 / 100 skipping month end
(2021-25 / Jan-Jun / Jul to Oct 16 / Oct 17 to Dec 17). The starts overlap, so the 2026 gaps are a handful of the same trades, not proof.

## Limits, plainly
- **Small effects cannot be seen.** A day type covering 1 day in 5 would have to lose about $81 a trade before this test would catch it 8 times in 10.
  "No" means no large, dependable bad day type, not that every day is equal.
- 2026 is only 180 trades. Rare days (holidays, both sides taken overnight) have a handful.
- **The bigger risk is not the day, it is the period and the fills.** Trading every day made $198 a month in 2021-25 against $3,083 and $1,666 in the
  2026 halves. With heavy fills (10-12 ticks) 2021-25 loses $37,482 and the whole five years lose $14,170. Every skip rule looks good there simply because
  not trading beats losing; that is not a day signal.
- Event days (CPI, jobs, Fed) were left out: already rejected three times.
- The gamma file's publishing time is not stamped. Used one day later, gamma negative reads +99 / -1,399 / +198: still a no.

## How it was checked
- Rules, 62 cells and periods committed before the first result (d4de1c35). The pairs / size / drawdown, cycle and ES follow-ups were each committed
  before they ran, but after earlier results: second-look work. **958 tries in all** (62 cells, 186 member cells, 694 pairs, 9 cycle cells, 7 monthly pickers), plus
  the 62 cells read once more on ES.
- No peeking: 1,760 facts on 40 random days rebuilt from data cut off at 18:00, 01:59 and 09:29: 0 different.
- ATLAS's trades match the stored live route (S/R 383 of 383, LIT 656 of 656); the account loop repeats the 12-25 numbers exactly.
- One member alone (EMA, MACD, S/R): best of 186 is luck in 73 of 100 lists.
- Three mornings with futures open but no stock session were always traded. The month's facts need about 6 months of warm-up (from spring 2022).

Run again: see the top of `run.py`; then `account.py`, `evals.py`, `more.py`, `cycle.py`, `es.py`. About 3 minutes in all.
