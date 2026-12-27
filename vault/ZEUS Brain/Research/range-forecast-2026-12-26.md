---
tags:
  - zeus/research
  - family/second
  - verdict/rejected
  - bot/atlas
type: "research"
date: "2026-12-26"
status: "rejected as a trading rule, kept as information (tools/range_forecast.py). second_model.json, account B, live_model*.json, sizing untouched."
source: "research/writeups/range-forecast-2026-12-26.md"
aliases:
  - "NQ range forecast"
---

# NQ range forecast

> [!failure] Verdict: rejected
> rejected as a trading rule, kept as information (tools/range_forecast.py). second_model.json, account B, live_model*.json, sizing untouched.

**Full title:** NQ range forecast (2026-12-26) - tomorrow's high-to-low is guessed 12% better than the 20-day average the evening before, 18% at 02:00; no use of it makes ATLAS more money

## Summary

Walk-forward ridge on the range's own memory, VXN / VIX, weekday and release days. Average miss 119 points against 135 for the 20-day mean over 1,004 unseen days (02:00 update 110, 09:29 update 98); the site's existing model also misses by 119. 11 pre-registered uses for ATLAS (goal distance, size, stop room): 0 pass. Goal from the forecast +$4,835 / -$759 / -$587, luck 25 in 100.

## Links

- Family: [[Family second]]
- Day: [[Day 2026-12-26]]
- Strategies: [[ATLAS]]
- Runs: `none (research/wave26/s-range/forecast.json, money.json)`
- Source: `research/writeups/range-forecast-2026-12-26.md`
- Back to [[ZEUS Home]]
