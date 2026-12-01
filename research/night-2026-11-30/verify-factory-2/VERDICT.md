# Skeptic verdict: factory-2 fisher_acd_cpr variant 0 (A 0.10, any day) - claimed WATCH

**Verdict: REFUTED as WATCH -> should be NO (rejected).** The numbers reproduce exactly. What doesn't hold up is the claim that
the rule "made money in every period". In 2026 the profit can't be told apart from luck: Jul-Nov is positive only because of one
trade on 2026-11-20.

Re-run (read-only, the factory-2 spec and the unchanged `tools/factory/core.py`): `verify.py` -> `verify.json`, `verify2.py` -> `verify2.json`.

## 1. Reproduction: exact match
| split | trades | /wk | PF | net | $/month | max DD |
|---|---|---|---|---|---|---|
| 2026 Jan-Jun | 76 | 2.97 | 1.25 | +$2,496 | +$410 | -$1,656 |
| 2026 Jul-Nov | 40 | 1.85 | 1.16 | +$1,022 | +$199 | -$1,586 |
| 2021-25 | 582 | 2.68 | 1.21 | +$21,495 | +$415 | -$5,587 |
The factory's own check found no look-ahead (0 of 724 signals). I also read the code by hand: the daily ATR uses only earlier
sessions, the pivot range uses the prior session's regular-hours high, low and close, the signal is on a closed bar and entry is
at the next open. **No look-ahead.** The pick used Jan-Jun only. **No snooping on the check period.**

## 2. Costs: survives
| extra cost | Jan-Jun $/mo | Jul-Nov $/mo | 2021-25 $/mo |
|---|---|---|---|
| +1 tick each side | +$394 | +$189 | +$395 |
| +2 ticks each side | +$409 (re-sized) / +$378 (same qty) | +$180 | +$359 / +$367 |
Costs are not what kills it. It trades about 1.2-2 micros with a 100-170 point stop, so the ticks are tiny next to the risk.

## 3. Outliers: this is what kills it
- **Jul-Nov:** net +$1,022, best trade +$1,749 (short, 2026-11-20). **Without that one day, Jul-Nov is -$727.**
  Without the top 3 days it is -$2,257. Longs in Jul-Nov: 18 trades, -$92 (all the profit came from 22 shorts).
- **Jan-Jun:** net +$2,496. Without the top 3 days it is -$514.
- t-stat per trade: Jan-Jun 0.76, Jul-Nov 0.35, 2021-25 1.94.
- Bootstrap chance that the net is really <= 0: Jan-Jun 23%, Jul-Nov 38%, 2021-25 2.5%.
- Direction-flip placebo on each split alone (2,000 runs): **Jan-Jun p 0.13, Jul-Nov p 0.42** (random sides made a median of +$474 in
  Jul-Nov), both 2026 halves together p 0.14, 2021-25 p 0.03. The factory's p of 0.036 came from pooling Jul-Nov with 2021-25 (582
  of 622 trades are from 2021-25), so it is really a 2021-25 result.
- 2021-25 is carried by 2022 (+$9.7k) and 2024 (+$13.6k). 2023 made +$246, 2025 lost -$3.3k and 2021 is 2 months.

## 4. Sensitivity to A: knife edge (shown as a check, not used to pick)
| A | Jan-Jun $/mo | Jul-Nov $/mo | 2021-25 $/mo |
|---|---|---|---|
| 0.05 | +$916 | **-$264** | +$434 |
| 0.08 | +$570 | **-$314** | +$428 |
| 0.09 | +$486 | **-$99** | +$533 |
| **0.10 (pick)** | +$410 | +$199 | +$415 |
| 0.11 | +$487 | +$57 | +$320 |
| 0.12 | +$474 | +$144 | +$276 |
| 0.15 | -$29 | **-$282** | +$233 |
Without the pivot-range gate (A 0.10), Jul-Nov loses -$102/mo. The Jul-Nov "positive" exists only at A 0.10-0.12 with the pivot
gate on, and even there it is the one 11-20 trade.

## 5. Already rejected (near-identical family)
This is an opening-breakout with a wide stop, held to the close. The same family is already in TESTED_AND_REJECTED with the same
weak profile in all three spans:
- Crabel stretch (popular classic, 2026-11-23): breakout at open +/- stretch, stop at the opposite level, out 15:55. +$603 / +$147 /
  +$406 a month, Holm 0.95. Rejected.
- Edge B G1, "ORB far-stop trend held to EOD" (2026-11-22): PF 1.1-1.35 in every span, about $230/month, t < 1.2, placebo p ~0.08.
  Paper lead, not adopted.
- Edge A ORB 5/15/30 and the popular-classic ORB 30 / IB break: win H1, lose H2.
ACD's "acceptance + pivot side" is a third version of this family and gives the same ~$200-400/month that can't be told from noise.

## 6. Evals / portfolio / live path (the lane's numbers confirmed)
Jul-Nov rolling 50K: 0% pass (100% still open, too slow). 25K: 3.7% pass, 62% fail. Jan-Jun 50K 20% pass (median 57 sessions).
It does not add to LIT+ATLAS (Jul-Nov net/DD 11.3 -> 7.2). BLITZ correlation 0.42. No live engine path exists: a hold-to-close
rule with a stop at the OR mid would need new live code.

## Bottom line
The lane was honest: its numbers are right and it did not ask the owner for anything. But "WATCH" overstates it. At the owner's
$500 risk the true expected value in 2026 is somewhere between about -$200 and +$400 a month. One trade on 11-20 decides the sign
of Jul-Nov, and the family is already rejected. **Log it as NO in TESTED_AND_REJECTED. Do not paper-trade it.**
