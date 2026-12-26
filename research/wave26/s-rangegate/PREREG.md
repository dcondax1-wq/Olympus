# s-rangegate: skip days when the expected move is too small to pay for the fills? (written BEFORE any run, 2026-12-26 17:47 ET)

Research only; nothing live changes. Grep of docs/TESTED_AND_REJECTED.md first: volatility gates on LIT / ATLAS were rejected on Dec 8 (thirds of volatility), Dec 21 (20 daily signals incl. prior range,
picked on 2026 Jan-Jun) and Dec 23 (s-regime); small-stop skips on Dec 10. None was built from COST against EXPECTED MOVE, and none was run on the opening-range rule.

## Already seen (so not blind)
`s-truth/vol.py`: ATLAS 2021-25 made +0.115R a trade at real fills in the top third of 20-day range (over 347 points) and -0.083R below. The idea comes from there, so **ATLAS 2021-25 is not a test**, only the source.
Dec 20 study: monthly R of both bots rises with range in points. LIT is therefore half clean. The opening-range rule split by range has not been looked at by me: it is the cleanest test. 2026 has few quiet days.

## The one rule
E = average high-to-low of the last 20 completed full New York calendar days, in points, known before midnight. Cost = a round trip at his real fills: 8 ticks in + 1 out + $1.90 = 3.20 NQ points.
**Trade the day only if cost is at most 1% of E, i.e. E >= 320 points.** 1% is a round number, not fitted (the hindsight cut was 347). ES: same 1%, with 2 ticks in + 1 out + $1.90 = 1.13 points, E >= 113; if fewer than 30 trades
stay, the ES answer is "cannot be traded on this rule", and the cut that keeps the same share of days as NQ kept over the same dates is shown as a second row, labelled so.
Neighbours, reported, never picked: 0.6, 0.8, 0.9, 1.1, 1.25, 1.5%; look-back 10 and 40 days.

## Trades (all stored lists or this wave's code, unchanged)
ATLAS: the live book, true price (s-truth T_true). LIT: `foundry/s-live-cg1/runs/lit_base.json` (1-minute bars in 2026, 5-minute before). Opening range: s-redteam's C1 (first 5m close beyond 09:30-10:30 with the gap, no news days), its own code.
ES: the three ports (`atlas_ES_1.0`, `lit_ES`, C1 on ES), 2025-04 on only. $250 a trade, micros = max(1, floor), cap 20, for all. CM costs main, C1 beside it.

## Measures
Per strategy and period (2021-10..2023-12, 2024-25, 2026 Jan-Jun, 2026 Jul-Dec 22; half-years listed): trades, $ a month, avg R, max drawdown, kept against skipped against everything.
Luck line: the day-by-day E series shifted round the calendar (circular, all shifts of 60+ days), so its slow waves stay but its dates are wrong; p = share of shifts whose (kept - skipped) average R is at least as big.
Mechanism: gross R and cost in R, kept against skipped (if only the cost differs, it is arithmetic; if gross differs, it is the market). Control: the same share of days kept by range in % of the true price; if % works as well, "points" is not the reason.

## Verdict (fixed now)
A strategy PASSES if at CM: skipped trades lose money in 2021-25, kept $ >= everything's $ in all four periods, and p < 0.05 after Holm over the three.
- RULE (a yes/no card): the opening-range rule passes AND at least one of ATLAS / LIT passes, and at least 5 of 8 neighbours agree in sign (kept beats everything in $ over 2021-25 for both).
- LUCK: the opening-range rule and LIT both show kept <= skipped in average R over 2021-25, or no p < 0.20 among these two.
- else UNPROVEN: keep it as a warning light, no gate.
Tries: 1 rule x 3 strategies, 8 neighbours, 1 % control, ES rows.
