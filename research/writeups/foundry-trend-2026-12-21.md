# Foundry: trend and intraday momentum (2026-12-21)

**0 survivors of 6 new rules; 7 famous ones were already rejected and not re-run.** Detail: `research/foundry/trend/RESULT.md`.

- New, run with no tuning (PREREG f9bf2e17): Holy Grail 15m and daily, ADX Gapper, Momentum Pinball (Connors & Raschke,
  *Street Smarts*), Raschke trend day after the first hour, Elder Triple Screen intraday. 24 variants.
- Closest: trend day after the first hour, +$6,978 per micro over 5 years at 0.7/week, but lost Jan-Jun 2026, time placebo p 0.07,
  deflated Sharpe 0.46, lost on ES. Same idea as the opening-drive lead of 2026-12-15.
- Already rejected (same data, not re-run): Gao intraday momentum, late-day momentum, time-series momentum, Turtle, Donchian,
  9/21 EMA pullback, noise-area momentum.
- Lesson: on NQ day trades, the published trend rules either fire too rarely or have no edge a random side / random day can't match.
- Re-run on the PC's 1-minute history: `python -X utf8 research/foundry/trend/run_trend.py`.
