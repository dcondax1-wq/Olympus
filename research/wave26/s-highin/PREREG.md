# s-highin (wave 12-26, second round): is the day's high or low already in? PRE-REGISTERED, nothing run yet.

Research only: no bot code, nothing live. NQ 5m (`data/NQ_5m.csv`, 2021-10-18 .. 2026-12-23), ES 5m (2025-04 on) as the second market. Half days left out.

## Question
At a given minute, how often is the high (low) so far still the high (low) at 16:00? Does it depend on more than the clock? Does an ATLAS exit built on it beat today's?

## What is measured
Two scopes: REG = 09:30-16:00, FULL = 18:00-16:00 (ATLAS enters from 02:00). At each closed 5m bar: "high in" = no later bar of the scope trades above it (an equal
price counts as in). Same for the low; both sides are pooled as "the extreme" for the models.
Facts known at that minute: clock; ROOM = distance from price to the extreme / normal further move (mean over the 20 days before of the further move up and down from
that minute to 16:00); PACE = range so far / its own 20-day mean at that minute; LEAN = where price sits between open and range (|price - open| / range so far: >= 0.6
trend, <= 0.25 balance, else mixed), with side.
Benchmarks: COIN = the same days with every 5m move flipped up or down at random (20 copies a day): keeps the size and rhythm of the moves, removes direction.
What COIN also shows is arithmetic, not a market habit.

## Models (fit on 2021-10..2024-12; judged on 2025, 2026 Jan-Jun, 2026 Jul-Dec)
M0 clock only (share per 5m slot). M1 clock block x ROOM (logistic). M2 = M1 + PACE. M3 = M2 + LEAN. Score = Brier; ranges by resampling days (1,000).
A fact "adds something" only if it lowers Brier in all three judged periods with the 90% range below zero in each. Calibration table shown for the winner.
The chart table comes from the plain counts (clock x ROOM, with n and the clock-only base rate), refit on all days; cells under 200 days-minutes or under 40 different days are left empty.

## ATLAS exits (9 tries; engine and entries of s-exit, TODAY = live route to the cent, book, $250, costs in)
P = chance that the FULL-scope extreme on the goal side is already in, from M2 refit every quarter on earlier days only (first use 2022-07; before that = today).
- X80 / X90 / X95: P >= 80 / 90 / 95% at a 5m close: out at the next open.
- W80 / W90 / W95: the same, only if the trade is at +1R or more.
- G80 / G90 / G95: the same moment, but only the goal comes in to 1 tick before that extreme (if that is beyond price; never under +1R, never farther than today's goal).
Pass = better than TODAY in 2021-25, Jan-Jun and Jul-Oct 16, Oct 17-Dec 22 not worse by more than $250, family p < 0.05 over the 9 (same reality check), ES not worse,
still better with 3 more ticks a market fill. With s-exit's 56 this is 65 ATLAS exit tries tonight. Seen data: a pass is "watch on paper", not a card.
