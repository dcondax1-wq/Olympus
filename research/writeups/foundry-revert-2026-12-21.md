# Foundry: mean reversion and VWAP, 10 published rules, 0 survivors (2026-12-21)
Lane `day-1221-f-revert`, folder `research/foundry/revert/` (PREREG b701e5b4, 30 variants, $250 risk, costs in).
Tested as published, no tuning: VWAP 2-SD fade, gap full / 50% fill (Andrews), Bollinger Method III W/M, overnight high/low fade
(Dalton), Raschke Holy Grail / Turtle Soup / Turtle Soup Plus One / 80-20, prior-day close magnet. All lose 2021-25 on NQ; all 20
neighbours lose too; best placebo p 0.29; best DSR 0.009. Closest: close magnet (flat 2021-25, loses H1 and fresh), Bollinger W/M,
Holy Grail (wins 2026 + ES, -$23.7k 2021-25). Connors RSI(2) and 3-day high/low were already rejected (2026-12-07), not re-run.
Re-run on the 1-minute history: `python -X utf8 research/foundry/revert/run.py --fills 1m`. Full numbers: RESULT.md.
