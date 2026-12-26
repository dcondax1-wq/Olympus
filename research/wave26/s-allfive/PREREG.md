# s-allfive (wave 12-26, second round): the five accounts are one bet. PRE-REGISTERED, no run yet

Research only: no account, size, bot or arming change. A better split becomes a yes / no text for the owner.

## Questions
1. How often do the accounts lose on the same day, and how alike are their days?
2. From today's room: how likely are 1, 2, 3+ lost accounts in 6 months, and two or more inside the same month (21 sessions)?
3. Which split of strategy, size and time keeps the most expected payout $ with the fewest accounts lost?

## Setup
- Trades: ATLAS = the 1,439 live-route signals (EMA, MACD, S/R; s-live-cg1), LIT = the live-route list (`lit_base.json`). $1.90 a micro + 1 tick in.
  LIT 2021-25 is a 5-minute-bar replay: weaker than the live 1-minute bot, so that world is hard on LIT.
- Accounts and today's room: `research/forecast/forecast.json` (last PC report). Rules: s-prop `mffu_sim.py` (floor, daily loss, targets, consistency, payout steps).
- Each account holds one position at a time (LIT first when both start together).
- Size: whole micros for risk = min(plan risk, 40% of the room now); plan risk $500 on the 50K, $250 on a 25K. If 1 micro would risk over 60% of the room, no trade.
  This is the owner-approved 40% rule simplified, the same for every split. Open loss: a loser's own loss, half a stop for winners.
- A passed eval waits one day, then trades as funded at $0. Lost accounts are not bought again. 126 sessions.
- Worlds: days drawn in blocks of 5 from (a) 2021-10..2025-12, (b) 2026 Jan-Jun, (c) 2026 Jul 1-Dec 21. All five accounts live the SAME days. 800 paths, same paths for every split.
  Comparison row: today's split with each account on its own independent days ("if they were five separate bets").

## Splits: 8
| id | rule |
|---|---|
| P0 | today: LIT on the 50K and the 25K #2, LIT + ATLAS on both Rapids, ATLAS on the funded 25K |
| P1 | LIT + ATLAS on all five |
| P2 | one strategy each: LIT on the 50K and 25K #2, ATLAS on both Rapids and the funded 25K |
| P3 | turns: the two Rapids trade LIT + ATLAS on alternate days |
| P4 | members split: 50K LIT, 25K #2 MACD, Rapid 1 EMA + MACD, Rapid 2 LIT + S/R, funded 25K full ATLAS |
| P5 | today at half size (20% of room, half plan risk) |
| P6 | today at 30% of the room |
| P7 | one after another: Rapid 2 and 25K #2 only keep alive ($3 a week) until Rapid 1 has passed or is lost |

## Verdict
Score = owner's payout $ minus the eval prices of accounts lost (his real prices: 50K $91.80, Builder 25K $63, Rapid $97.20), 6 months.
A split WINS only if its score is higher than P0 in all three worlds AND "two or more lost inside one month" is not higher in any world,
AND the paired path bootstrap over all three worlds gives Holm p < 0.05 over the 7. Otherwise: keep today's split, and say what each costs or saves.
Not modelled: the ban on opposite positions across accounts, news windows, fills later than 1 tick. Added later = labelled AFTER THE FACT.

## Amendment 1 (12-26, after the FIRST run; that run is void)
The first run showed 0 lost accounts in every world: impossible. Cause: with the 60% rule a nearly dead account stops trading for good with $10 to $60 of room
and never touches its floor, so "lost" could not happen and the second half of the verdict was empty (P1 and P6 were flagged as wins for that reason).
- **Lost = floor touched, OR 10 signals in a row skipped because even 1 micro is too big for the room.** Date = that day; an eval's price then counts as lost.
- A Rapid stops after its 5th payout, as the Builders stop after their 4th (owner: only 5 sim payouts). SENSITIVITY: the whole fleet stops at its 5th payout.
- Splits, sizes, worlds, paths and the verdict rule stay the same.
