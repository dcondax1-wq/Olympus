# s-stress: the 20 worst weeks since 2021, replayed on today's five accounts (2026-12-26)

**Answer: NO new brake.** None of the 7 rules saved money in bad weeks without costing more later. Keep the bot's rules as they are.

**What a really bad ATLAS week does today**
- It costs the five accounts **about $1,830 together** on average, $2,475 at worst.
- **Only one account goes out in that week, always the same one: the Builder 25K #2.** It has so little room left that about one losing trade ends it. It went out in all 20 worst weeks,
  and in 157 of the 251 ordinary weeks too. It does not break MFFU's floor. It is left with too little room to trade.
- **The other four survived every one of the 20 weeks.** The danger is the weeks after: by day 20, 45 of 100 accounts were out. The funded ATLAS usually goes next, then the Builder 50K. The two Rapids last longest.

## The 7 brakes
Fleet $ = change in the five balances plus payouts, minus the price of each lost account. It is not cash in hand. Six months = cash that reaches him, minus replacements.

| Rule | 20 worst weeks | Accounts out by day 20 (of 100) | 251 normal weeks | Six months of cash: 2026 Jan-Jun / Jul-Dec / 2021-25 |
|---|---|---|---|---|
| **Now** | -$36,660 | 45 | +$79,967 | **$15,760 / $5,490 / -$69** |
| First loss ends the day | -$24,312 | 32 | +$62,730 | $10,213 / $2,425 / -$92 |
| 2 losses in a row end the week | -$14,761 | 21 | +$42,876 | $7,681 / $2,921 / -$26 |
| 3 losses end the week | -$21,469 | 26 | +$70,210 | $10,110 / $4,857 / -$55 |
| Down 2R ends the week | -$17,852 | 25 | +$47,853 | $10,783 / $5,357 / -$62 |
| After 2 losses, only the 3 accounts with most room | -$32,586 | 37 | +$70,634 | $13,224 / $4,185 / -$53 |
| No trades after VIX closes above 30 | -$36,660 | 45 | +$78,603 | $15,760 / $5,490 / -$74 |
| 3 losses in a row, 2 days off | -$22,174 | 32 | +$66,484 | $9,669 / $3,862 / -$47 |

- **Every brake looks good in the worst weeks because those weeks were picked by their losses.** The normal weeks and the six months are the real test.
- **Closest: 3 losses end the week.** Over all 271 weeks it was $5,433 ahead. But it was behind in 2024-26, cut six-month cash in 2026 Jan-Jun by about a third,
  and its luck check fails once all 7 rules are counted (p 0.024, times 7 = 0.17).
- VIX above 30 did not mark a single one of the 20 worst weeks.

## The 20 weeks
8 fell in 2023, 4 each in 2022, 2024 and 2025, none in 2026. The worst were the weeks of Jul 8, 2024 and Oct 24, 2022 (-6.5R each, 8 and 9 trades). Full list with the day each account went out: `results.json`.

## Seen after the run, not proven
The 15 sessions after a worst week lost 1.6R on average and were up 30% of the time. After other weeks they made 2.0R and were up 55%. So bad stretches may come in groups. But that is 20 weeks,
8 of them from one year, and I looked for it after seeing the results. It needs its own test (the ATLAS early-warning lane is the right place).

## Limits
- ATLAS only, because LIT is off. The stored trade list, the live rules, the bot's own size functions, costs in plus $2 a micro. The account state is the one the earlier team study used (Dec 23).
- **My model repeats that study's six-month numbers exactly** ($15,760 / $5,490 / -$69 on the same paths).
- The six-month $ repeat a price history ATLAS's settings were chosen on. They compare rules. They are not a forecast.
- The plan's six-month measure was fleet $. I show cash here, added after the run, because balances are not money. The answer is NO on both.
- Tests: 7 rules, pushed in `PREREG.md` before the first run. The luck check used 500 random draws a rule.

Rerun: `python3 -X utf8 research/wave26/s-stress/stress.py`, then `check.py` (about 5 minutes each).
