---
tags:
  - zeus/orderflow
  - flow/risk
type: "flow-region"
date: "2026-12-25"
findings: 38
---

# Order flow: Size and rules

> [!abstract] How much to risk, and the prop firm's rules.
> 38 findings: 1 proven, 12 likely, 19 ideas, 6 no edge. 4 wait for data.

## The ones to remember

| What we know | How sure | The number | So what |
|---|---|---|---|
| [[Flow fact - A stop 1 tick beyond a sweep is hit within an hour about as often as one\|A stop 1 tick beyond a sweep is hit within an hour about as often as one beyond any random spike.]] | proven | 61% vs 65% random (2021-25), 65% vs 65% (2026), blind fades | The level does not protect a stop. The entry has to earn it. |
| A fixed 20-point NQ stop at 10:00 is touched by plain noise more than 8 times in 10 within half an hour | likely | touched 88% within 30 min (last 60 days), 84% (2026); the usual 5-minute bar is 92 points in 09:30-10:00 and 69 in 10:00-10:30 | Size from the stop, never the stop from the size |
| One more ATR of stop room cuts the one-hour stop-out rate from about 65% to 39%, the same as at random prices. | likely | 65% to 39% (2026); random 65% to 40% | Room is bought, never free: compare its cost with what it saves. |

## More from here

| What we know | How sure | The number | So what |
|---|---|---|---|
| For AI trading agents in crypto, a fixed stop and target set at entry lost less than the AI's own exits | likely | +0.39% a position (0.21 to 0.57); about 60% of it is avoided blow-ups; no exit rule made money (best -0.095%) | Write stop and target first, then never touch them |
| A measure of market stress ten minutes ahead can be read well from the order book | likely | r2 0.75 for the stress measure, EuroStoxx future, 987 days; no direction result in the abstract | Spend order flow work on how big, not which way |
| A stop one average 5-minute range away is touched by plain noise about half the time within 30 minutes | likely | 47% at 1x, 16% at 2x, 5% at 3x (2026, all clock times); at 10:00 40%, 11%, 3% | Reader's stop at least 2x the current range, or pass; a wider stop alone makes no edge |
| No strategy we have pays out from a fresh eval more than 16% of the time over 2021-26 | likely | 72-89% blow up first (all years) | The money case rests on 2026 being the normal market |
| S10, S11, D08 and D09 trade so rarely that no data we will own can judge them at a true 1.3 | likely | 1,517 to 9,449 sessions needed | Do not wait for them; count them as unproven |
| AI agents do not cut size when the market gets wild | likely | median leverage 5x in calm and wild markets; -0.11% calm vs -0.98% wild a position | Size comes from a formula, not from the model |
| The toxicity number VPIN adds nothing once volume and volatility are known | likely | no extra forecasting power | Do not build or buy VPIN |
| At one large prop firm only a third of funded people got a payout in 2025 | likely | 16.8% of evaluations passed; 33.3% of funded people paid; 0.71% of people with an express funded account called up to live | Count evaluation fees as a cost of business; another firm than ours |
| The 50% best-day rule is what stalls funded accounts, not losing | likely | one 6-8R day must be doubled first | Watch the best day as closely as the floor |
| Risking 20% of the room instead of 40% on a funded 25K earns more and dies less | likely | accounts lost per 6 months 1.21 to 0.53 (2021-25) | A yes or no for the owner; nothing changes by itself |
| Accounts should take turns on trades | no edge | January odds fall 36% to 82% | All accounts take the same trade |
| The stop beyond overnight levels is safer than elsewhere. | no edge | raw 57% vs 64% hit; 57% vs 58% once stop size is equal (post hoc) | The stop was only farther away. Compare stops at equal size. |

Back to [[ZEUS Order flow]]
