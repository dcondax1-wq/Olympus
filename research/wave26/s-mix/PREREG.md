# s-mix PREREG (2026-12-26, third round; the commit time is the proof, pushed before any run)

**Question.** ATLAS plus the gap opening-range rule (IBX) on the five accounts, same day or in turns, whole micros, MFFU rules in, against ATLAS alone:
first payout odds, accounts lost, $ in 6 months, in three markets: 2021-25, 2026 Jan-Jun, 2026 Jul-Dec 22. Research only; nothing live changes.

**IBX** (s-redteam C1, unchanged): cash open gaps 10% or more of the 20-day average day range; first 5-minute close beyond the 09:30-10:30 range in the gap's
direction, 10:30 to 15:00; in at the next open, stop at the middle of that range, goal 2R, flat 15:55; no high-impact news days; 1 trade a day.
Must first match s-redteam's totals at $250: +$13,242 for 2021-25 and +$6,518 for Jan 1 to Dec 17 2026.
**ATLAS** = x-team's trade list and filter. **Accounts** = x-team's `Account` unchanged: the bot's own size functions, floors on open loss, payouts, saved start
states of 12-23. Must first match x-team's row A over 126 sessions ($15,818 / $5,564 / $287).
IBX is sized by the same functions with its own stop and goal. Both pay $2 a micro on top of their stored costs. Oct 14-25 (no ATLAS data) is left out for all.

**Ways (7) against A0 = ATLAS alone on all five**
| id | way |
|---|---|
| M1 | both on all five, one trade at a time, 2 a day together |
| M2 | as M1, but IBX is always 1 micro |
| M3 | as M1, but IBX does not count in the 2 a day |
| M4 | in turns by day: ATLAS one session, IBX the next |
| M5 | IBX only on days ATLAS has not traded before it |
| M6 | split: IBX alone on one Rapid and the 25K #2, ATLAS alone on the other three |
| M7 | IBX alone on all five (reference) |
MFFU: never long and short at the same time across accounts: the later opposite trade is skipped everywhere.

**Runs.** 126 sessions, 1,500 paths, 5-session blocks, same paths for all ways; no re-buys. Net $ = payouts to him minus the price of each account lost.
Also five FRESH accounts at $0. First payout = any payout on any of the five.
**YES** only if one way, in ALL three markets: net $ higher, first-payout odds not lower by over 1 point, accounts lost not higher by over 0.05, AND
it holds when the history itself is redrawn (100 redraws of the days, 150 paths each: better net $ in at least 95 of 100 in every market; path noise alone is not proof),
AND it beats the same way with IBX's edge taken out (its average set to zero in each market: an extra coin flip can raise payout odds by itself), AND FRESH agrees on net $.
Otherwise: ATLAS alone stays. Every way is reported. 7 looked at.
