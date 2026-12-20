# Event calendar check (tools/quant/event_calendar.py)

Release bar (08:30 / 14:00 ET 5m) range vs the median of the same bar on other weekdays +-30 days; pass = x >= 1.5.

| kind | source | dates | verified | median x | dropped / flagged |
|---|---|---:|---:|---:|---|
| cpi | events.csv | 37 | 37 | 6.84 | - |
| cpi | rebuilt | 23 | 23 | 8.59 | - |
| fomc | events.csv | 42 | 41 | 4.58 | 2026-03-18 (x 1.44) |
| nfp | events.csv | 38 | 38 | 4.69 | - |
| nfp | rebuilt | 23 | 23 | 4.85 | - |
| ppi | events.csv | 37 | 37 | 3.49 | - |
| ppi | rebuilt | 23 | 22 | 2.92 | 2021-11-09 (x 1.11) |

Megacap earnings reaction days: 69 days (2023-12-08 .. 2026-12-10), from SEC 8-K times; no earnings history before 2023-12 in the repo.

Rebuilt dates that fail are dropped (use = False); listed events.csv dates are always used (official), only flagged.
