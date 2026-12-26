# $1,000, $5,000 or $10,000 of his own money: what is the best use? (s-own, 12-26)

**Answer: at none of the three amounts did ATLAS, LIT or evals beat a plain Nasdaq fund by the bar written down before the run.** The bots win big if the market stays like 2026 and lose if it goes
back to 2021-25. The fund is the only line that made money on average in both. Old prices, paper only, not financial or tax advice. Nothing changes live.

## 12 months, after costs and 22% tax: average result (bad case = worst 1 in 10)
"Whole period" = Nov 2021 to 17 Dec 2026. 20,000 reshuffled years (evals 1,500).

| Cash | Use | Whole period | 2021-25 only | Down 50% at some point (whole / 2021-25) |
|---|---|---|---|---|
| **$1,000** | Nasdaq fund | **+$98** (-$161) | **+$112** (-$147) | 0% / 0% |
| | ATLAS, always 1 micro | +$762 (-$915) | -$384 (-$925) | 67% / 86% |
| | ATLAS, 2% risk | -$324 (-$613) | -$465 (-$650) | 55% / 74% |
| | One 25K eval, re-bought | -$217 (-$945) | -$644 (-$945) | 64% / 85% |
| **$5,000** | Nasdaq fund | **+$491** (-$806) | **+$560** (-$733) | 0% / 0% |
| | ATLAS, always 1 micro | +$1,202 (-$1,287) | -$726 (-$3,097) | 9% / 29% |
| | ATLAS, 2% risk | +$77 (-$2,875) | -$1,936 (-$4,042) | 23% / 57% |
| | One 25K eval, re-bought | -$242 (-$1,134) | -$787 (-$1,449) | 0% / 0% |
| **$10,000** | Nasdaq fund | **+$981** (-$1,611) | **+$1,121** (-$1,466) | 0% / 0% |
| | ATLAS, always 1 micro | +$1,202 (-$1,287) | -$728 (-$3,095) | 0% / 1% |
| | ATLAS, 2% risk | -$999 (-$5,437) | -$4,286 (-$7,190) | 27% / 63% |
| | One 25K eval, re-bought | -$242 (-$1,134) | -$787 (-$1,449) | 0% / 0% |

LIT, two evals at a time, 12% tax and the $500 margin runs are in `results.json`. LIT also fails: its 2021-25 average is about zero or below at every amount.

## What it means
- **When does own money beat buying evals?** Only at **$1,000**, and only because it lost less: with ATLAS on 1 micro (-$384 against -$644 in 2021-25). It is not a good use of $1,000: it was down by half
  at some point in 2 of 3 years. At $5,000 and $10,000 there is no clear winner: evals cap the loss (their worst 1 in 10 is about -$1,100 to -$1,450), own money has the better average.
- **More own money did not help ATLAS.** Risking 2% a trade made 2021-25 worse the bigger the account: -$4,286 on $10,000, down by half in 63% of years.
- **Evals cost more than the price tag.** In a 2021-25 market one slot burned about 17 evals a year ($1,047 in fees) for 0.4 payouts. In a Jul-Oct 2026 market: 3 evals ($197) for 5 payouts.
- **How sure must he be that 2026 goes on?** For an eval slot to match the fund's average: about 24% sure against $1,000 in the fund, 40% against $5,000, 55% against $10,000. For ATLAS on 1 micro: 6%, 15%, 21%.
  These look low because 2026 pays so well, and 2026 is also where the rules were picked, so the real hurdle is higher. This reading was added after the results.
- **The two are not either / or.** Evals tie up only their fees; the rest of the cash can sit in a fund.

## Real years, not reshuffled (1,076 overlapping 12-month windows, only about 5 separate years; before tax)
| Use of $5,000 | Middle | Worst | Best | Lost money |
|---|---|---|---|---|
| Nasdaq fund | +$1,160 | -$1,715 | +$2,885 | 13% |
| ATLAS, always 1 micro | -$19 | -$4,927 | +$11,353 | 50% (65% of those ending by 2025) |
| ATLAS, 2% risk | -$1,779 | -$4,660 | +$39,231 | 76% (96% of those ending by 2025) |

Longer view (lane s-swing): $10,000 held since June 1972 became $1.99M after tax, with a -78% fall on the way. The 200-day rule fell less (-52%) and made less ($1.38M after tax).

## Found on the way: the shared plan simulator is too kind to ATLAS-only 25K evals
`fleet_sim.py` calls a 25K eval stuck under $100 of room, but refuses every ATLAS trade under $200. An ATLAS-only eval in between sits frozen and is never replaced or paid for again. The live bot's
line for that account is $200. (An eval that also runs LIT is not frozen: LIT still trades there.) Plans of `tools/quant/money_plan.py`, 6 months, average net of fees (250 paths):

| Plan | 2021-25, as published code | 2021-25, fixed | 2026, as published code | 2026, fixed |
|---|---|---|---|---|
| A (its ATLAS 25K is re-bought as an eval when lost) | -$222 | **-$389** | +$10,042 | +$10,056 |
| B1 (one more ATLAS 25K) | -$269 | **-$805** | +$10,294 | +$10,415 |
| B3 (two more ATLAS 25K + a 50K) | -$621 | **-$1,477** | +$10,652 | +$10,733 |

So buying more ATLAS 25Ks costs about 2 to 3 times more in a bad market than that code says. My first two runs had the same bug and are void (`PREREG.md`, Addendum C). The shared file is not changed
here: the fix is in the ledger's `wire`.

## Limits
- The fund line is the Nasdaq-100 level without dividends (under 1% a year). This period held one big fall and a strong rise; the fund's real worst case is far worse (see 1972).
- The single 2026 periods are short. Their numbers assume a whole year like those weeks and are not a forecast. Oct 19 to Dec 17 is 2 months and is in `results.json` only.
- Own-account futures can lose more than the balance on a gap. The worst real window on $1,000 ended at -$1,009.
- Tax: federal only, 60/40 for futures, payouts as self-employment income, no credit for losses. Profit left inside a funded account at month 12 counts as $0.

Rerun: `python -X utf8 research/wave26/s-own/own.py` (2.5 min), `extra.py` (30 s). Test: `python -X utf8 tests/test_w26_s-own.py`.
