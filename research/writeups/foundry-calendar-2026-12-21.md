---
title: Foundry calendar / events / volatility regimes - 5 new published effects, 0 survivors
family: other
date: 2026-12-21
status: rejected (0 of 5 new tests, 20 variants; 14 older calendar ideas cited, not re-run; nothing live changed)
summary: Pre-registered (PREREG 26323dfc) non-tuned tests on NQ + ES, costs in, four periods, placebo, DSR n 20. Announcement-day premium (Savor-Wilson), VIX backwardation long, variance risk premium (BTZ), night after a down day (Kelly-Clark), Halloween. All are long-only session holds that earn NQ's 2026 up-drift and fail 2021-25 or Jul-Oct; best placebo p 0.065. Closest C4 night-after-down-day: +$204/month per MNQ, PF 1.08 / 1.65 / 1.02 / 1.50, DSR 0.33.
runs: python -X utf8 research/foundry/calendar/run.py -> research/foundry/calendar/results.json
---

# Foundry calendar lane (2026-12-21)

## For the owner
| What | Result |
|---|---|
| New calendar / fear strategies tested | 5 (20 variants), fixed before any run |
| Survivors | **0** |
| Closest | Long NQ the night after a down day: +$204 a month per micro, but just market drift (placebo p 0.16) |
| Already-failed ideas skipped | 14 (pre-FOMC, FOMC weeks, OpEx, pre-holiday, VIX stretch, vol sizing, ...) |
| Still tracked on paper | turn of month + F7 fear night (fear_calendar.py) |

Details: research/foundry/calendar/RESULT.md.
