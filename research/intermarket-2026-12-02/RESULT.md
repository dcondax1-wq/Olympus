# Intermarket + regime brain (brain-intermarket, 2026-12-02) — RESULT

PAPER RESEARCH ONLY. Nothing live changes. Hub: `tools/hubs/build_intermarket.py` -> `tools/web_public/nq/hubs/intermarket.json`,
grader `tools/hubs/grade_intermarket.py`, tests `tests/test_hub_intermarket.py`. Tables: `tables.json`, `regime_split.json`.

Data: NQ_5m (2021-10 .. 2026-11-30, NQ1! + NinjaTrader), ES_5m (only 2025-04-14 on), VIX / VXN / CBOE VIX3M (official closes).
Every forecast for session D uses data through D-1's 17:00 ET close; models refit monthly on outcomes already known (tested by
corrupting the future: unchanged). Spans: 2021-25 / 2026 Jan-Jun / 2026 Jul-Nov. 1,051 out-of-sample sessions.

## Definitions (fixed before results)
- shock = session range >= 1.6 x prior 20-session mean range; trend = |close - open| / range >= 0.55; else rotation.
  Share: rotation 56%, trend 33%, shock 11%.

## Out-of-sample scores
| forecast | model | naive baseline | verdict |
|---|---|---|---|
| next-session range (pts) | MAE 116 (2021-25 99 / H1 165 / H2 186) | 20-day mean 131 (114 / 167 / 214); yesterday 155 | **works**: closer than the 20-day mean on 573 / 1,051 days, beats it in every span (H1 barely) |
| 80% range band | holds 75% (74 / 78 / 84%) | — | slightly narrow, usable |
| regime type | 52% right, log-loss 0.934 | always-rotation 56%; same-as-yesterday 42%; climatology log-loss 0.950 | **does not predict the type** (beats yesterday, loses to always-rotation) |
| direction (P up) | 53% | always-up 53% | **coin flip** |
| + ES features (ES era, 151 days) | regime 55%, dir 53% | without ES 56%, 55% | **ES adds nothing** |

Regime variants tried (all reported): softmax l2 1 -> 50.8% / log-loss 0.976; l2 50 -> 52.4% / 0.934 (kept: best log-loss);
8-fact set l2 10 -> 54.1% / 0.935. None beats always-rotation 55.5%.

## Signals: forward next-session NQ (range x its 20-day mean, up-share). "Info" = same sign in all 3 spans AND Holm p < 0.05 over 58 tests
Adds RANGE info (vol clustering): VIX up > 10% today (x1.23), VIX above VIX3M (x1.32), today a shock day (x1.25),
today range > 1.3x (x1.17), today range < 0.7x (x0.87), next day Tuesday (x0.95), holiday week (x0.92).
Adds DIRECTION info: **nothing**. Monday up 61% (Holm 0.14), Thursday up 46% / range x1.12 (Holm 0.78 / 0.06): the
"Thursday weakness" is real-looking in all 3 spans but not significant after correction. OPEX week, roll week, quad week,
month-end / start: noise. NQ beat ES (1d / 5d), NQ/ES ratio trend, NQ-ES opposite closes: noise (ES from 2025-04 only).

SMT at the first sweep of the prior session's high / low (2025-04 on), reversal by 16:00:
both swept 50% (n125); only NQ swept, ES held 43% (n174; 46 / 44 / 38%); only ES swept, NQ held 51% (n151).
Textbook SMT (NQ sweeps, ES holds -> reversal) does NOT hold: if anything NQ keeps going. Matches the earlier SMT rejections.

Gaps (09:30 vs prior 16:00, by 20-day range): tiny < 0.05 fills 96%, small 0.05-0.15 83%, medium 0.15-0.30 60%,
large 0.30+ 36% (2026 Jul-Nov 22%). Stable across spans; continuation is ~50% in every bucket.

## LIT / ATLAS per regime (live engines, costs in; LIT at LIT size, ATLAS $500 risk) — research only
`regime_split.json` / `regime_split.log`. Screen for a DESIGN.md: a bucket known BEFORE the session that loses $/trade in BOTH
2026 halves with >= 8 trades each. **Result: none** -> no DESIGN.md written.
- Forecast regime is almost always "rotation" -> no useful split.
- Forecast range tercile: LIT low-range H1 +$419/trade (n34) vs H2 -$187 (n7); ATLAS low-range H1 +$510 (n51) vs H2 -$135 (n13): flips.
- Weekday: LIT Thursday 2021-25 PF 0.34 (n91) but H1 PF 2.67, H2 PF 1.99 -> skipping Thursdays would cost 2026 money.
- Prior VIX < 15: ATLAS loses in all three spans (PF 0.64 / 0.45 n4 / 0.12 n11) — already in TESTED_AND_REJECTED (post-hoc,
  knife edge); not re-opened.
- Hindsight (realized) regime: LIT trend days lose 2021-25 + H2 but are its best in H1; not forecastable anyway.

## Plain verdict
The market's SIZE tomorrow is predictable (VIX jumps, inversion, shock days, quiet days, holiday weeks); its TYPE
(trend vs rotation) and DIRECTION are not, with or without ES. Use the hub for expected range / band, not for a bias.
