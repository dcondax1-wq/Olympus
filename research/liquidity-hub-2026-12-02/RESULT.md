# Liquidity hub (Market Brain `liquidity`), 2026-12-02: RESULT

Research only. Paper. Nothing live changed. The code is `tools/hubs/liq_core.py`, `build_liquidity.py` and `grade_liquidity.py`.
The output is `tools/web_public/nq/hubs/liquidity.json`. Tests: `tests/test_hub_liquidity.py` (40/40, including no-look-ahead).

## What it does
At each 17:00 ET close it builds about 45 levels for the next session from NQ 5m futures bars:
- **Volume profile:** prior day (RTH), prior week and 20-day composite. Each gives POC, VAH and VAL. It adds high-volume and low-volume nodes and naked POCs.
- **VWAP:** the prior-day VWAP with its ±1σ and ±2σ bands, plus VWAPs anchored at the week open and at the last swing.
- **Auction marks:** IB high and low, the RTH high and low (poor highs and lows when made by 2 or more half-hour brackets within 1 tick), single prints and the settle.
- **Stop pools:** taken from `engine/dol_map.py` (reused).

For each level it gives two probabilities:
- **P(touched next session):** a logistic model using distance in ADR, level type, confluence, momentum and volatility regime (range vs ADR, VXN).
- **P(reject on first touch):** a per-type rate, shrunk toward the overall rate. Reject means price bounces 0.1 ADR before trading 0.1 ADR through.

Both are refit every month on past sessions only (expanding window; first model 2022-11). Each is scored out of sample against a distance-only model.

## Out-of-sample numbers (1,052 sessions, 44,328 level-days)
| | 2021-25 | 2026 Jan-Jun | 2026 Jul-Nov |
|---|---|---|---|
| Touch Brier: model / distance-only / base rate | 0.1461 / 0.1483 / 0.2495 | 0.1543 / 0.1549 / 0.2491 | 0.1430 / 0.1459 / 0.2500 |
| Touch AUC: model / distance-only | 0.870 / 0.867 | 0.858 / 0.857 | 0.875 / 0.870 |
| Named draw level reached: model / distance pick | 65% / 63% | 66% / 64% | 65% / 66% |
| First-touch reject rate; reject AUC | 46%; 0.52 | 42%; 0.51 | 45%; 0.51 |

Calibration is tight. When the model says 20-30% the level is hit 28% of the time; at 50-60% it is hit 55%; at 80-90% it is hit 85%.

## Plain answers
- **Where price goes next session is almost all distance divided by expected range.** Level type adds about 1% Brier skill, and most of
  that gain comes from the volatility features, not the type. Volume-profile, VWAP and auction levels are **not** magnets beyond their distance:
  0 of 35 types are touched more or less than distance predicts after Holm (70 tests).
- **No level type is a wall.** First touches reject 45% of the time and accept 55%, and no type differs after Holm. The one significant
  result is the opposite of a wall: **equal highs get run**. They reject 36% vs the 46% expected (Holm p < 0.05), so stops above equal highs
  get taken and price keeps going.
- **Overnight inventory does predict.** A gap of up to 0.1 ADR vs the settle at 09:30 trades back to the settle in RTH 91% of the time.
  Gaps of 0.1-0.25 ADR come back 69%, 0.25-0.5 ADR 46%, and over 0.5 ADR 27%. Walk-forward Brier is 0.190 vs 0.244 for the base rate.
- The initial balance breaks one side 78%, both sides 14% and neither 8% of the time (last 240 RTH days).
- This agrees with earlier rejections (LVN / single-print / poor-high trades 0/35; DOL exits 0/60). This map is for context and
  for the odds of a target being reached, not for entries.
