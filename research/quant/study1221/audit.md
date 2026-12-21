| series | first | last | rows | missing_weekdays | gaps_gt_3d | dup_stamps | quirks |
|---|---|---|---|---|---|---|---|
| NQ_1m | 2025-12-28 | 2026-12-18 | 348079 | 0 | 0 | 0 | 1-minute only from 2025-12-29 (2021-25 has no 1m: LIT 2021-25 runs on 5m) |
| NQ_5m | 2021-10-17 | 2026-12-18 | 366649 | 4 | 8 | 0 | additively back-adjusted (NQ_rolls.json): % of price needs true_levels; after 2026-10-16 rows are MNQ from the PC (MNQ wicks, 5.5x volume) |
| NQ_15m | 2021-10-17 | 2026-12-18 | 122217 | 4 | 8 | 0 | additively back-adjusted (NQ_rolls.json): % of price needs true_levels; after 2026-10-16 rows are MNQ from the PC (MNQ wicks, 5.5x volume) |
| NQ_1h | 2021-10-17 | 2026-12-18 | 30566 | 4 | 8 | 0 | additively back-adjusted (NQ_rolls.json): % of price needs true_levels; after 2026-10-16 rows are MNQ from the PC (MNQ wicks, 5.5x volume) |
| NQ_1d | 2021-10-17 | 2026-12-17 | 1338 | 12 | 0 | 0 | additively back-adjusted (NQ_rolls.json): % of price needs true_levels; after 2026-10-16 rows are MNQ from the PC (MNQ wicks, 5.5x volume); zero-range days 0; built from 1h after 2026-10-16 |
| ES_5m | 2025-04-13 | 2026-12-18 | 118518 | 4 | 2 | 0 | starts 2025-04-14 only; 2026-10-19..22 missing; after 2026-10-16 PC rows |
| ES_15m | 2025-04-13 | 2026-12-18 | 39506 | 4 | 2 | 0 | starts 2025-04-14 only; 2026-10-19..22 missing; after 2026-10-16 PC rows |
| ES_1h | 2025-04-13 | 2026-12-18 | 9881 | 4 | 2 | 0 | starts 2025-04-14 only; 2026-10-19..22 missing; after 2026-10-16 PC rows |
| ES_1d | 2025-04-13 | 2026-12-16 | 432 | 7 | 1 | 0 | starts 2025-04-14 only; 2026-10-19..22 missing; after 2026-10-16 PC rows |
| GEX | 2011-05-02 | 2026-12-18 | 3933 | 147 | 1 | 0 |  |
| VIX | 2021-10-15 | 2026-12-18 | 1303 | 48 | 0 | 0 |  |
| VXN | 2021-10-18 | 2026-12-18 | 1299 | 51 | 0 | 0 |  |
| CBOE_vol | 2015-01-02 | 2026-12-18 | 3009 | 112 | 0 | 0 | ; NaN {'vix1d': 1854, 'skew': 4} |
| COT TFF (NQ) | 2023-10-31 | 2026-11-17 | 160 |  |  | 0 | weekly as-of Tuesday, released Friday: usable from Monday; starts 2023-10 (no 2021-23) |
| US Treasury par curve | 2025-12-05 | 2026-12-18 | 260 |  |  | 0 | only the last ~12 months are stored (hub rates.json); not a full history |
| events.csv (CPI/NFP/PPI/FOMC) | 2021-01-27 | 2027-12-15 | 294 |  |  | 0 | CPI/NFP only from 2023-09 here; the complete bar-verified calendar is research/quant/events/calendar_verified.csv |
| econ_calendar.json | 2026-12-02 | 2026-12-15 |  |  |  | 0 | a 2-week forward calendar, not history |
| hub grade history (scores.json) | 2026-12-02 | 2026-12-18 | 6 |  |  | 0 | 6 graded days: far below any test floor (n >= 60) |
| data/pc_days (PC order flow) |  |  | 0 |  |  | 0 | NOT in the cloud repo (private PC data; built nightly on the PC by engine/of1m.py) |
