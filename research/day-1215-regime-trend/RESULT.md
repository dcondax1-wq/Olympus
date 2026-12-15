# Regime-gated TREND / momentum family: RESULT (day-1215-regime-trend, 2026-12-15). Paper research only; nothing trades.

**Window (owner override): 2024-01-01 .. 2026-12-11 only.** Walk-forward: every gate decision for a month uses only data before
that month (trailing 12 months, refit monthly); **out-of-sample (OOS) = 2025-01 .. 2026-12-11** (484 sessions, ~23.4 months).
2024 is learning data. Pre-registered in `DESIGN.md` (commit 45b7120f1) before any result. All $ are per 1 micro, $2.90 costs in.

## The answer in one paragraph
The published research says intraday trend works when options dealers are short gamma, on high-VIX / stress days and on macro
news days (Gao et al. 2018; Baltussen et al. 2021), and that it faded in 2023-24 when 0DTE options made the market
"reversal-ridden" (WHY.md). **On NQ in 2025-26 those textbook gates went the wrong way.** Low-GEX, VIX >= 20 and inverted-term-structure
days *lost* money for the first-hour trend (HPX), intraday momentum (IMOM), the opening drive (ODR) and the IB extension (IBX).
The stress months (Apr 2025, Mar 2026, Nov 2026) were headline whipsaws, not trend days. **The one gate that worked is a quiet
overnight.** When the overnight range was below its 1-year median (in ADR units), the morning drive carried. That gate held in the
same direction for HPX, IMOM and ODR. Applied to the **opening drive (ODR)**, it is the lane's **one statistical survivor** OOS:
62 trades, PF 2.15, +$5,807 (+$248/month per micro), all three spans positive, Holm p 0.046. On busy-overnight days the same
setup lost -$2,403. Is it tradeable now? **Only as a small paper lead, not as an eval engine.** It fires **0.64 times a week**,
the stop is wide (median 104 pts = $211 per micro) and the Builder 25K passes only **16% within 30 days** (it never busts). Its
2024 learning year was *negative* (-$513), and only 12% of its days are days LIT / ATLAS sit out. **Recommendation: paper-track it.
No live change.**

## Survivor
| what | result (OOS 2025-01 .. 2026-12-11, per micro) |
|---|---|
| **ODR + quiet overnight** (`odr_quiet.py`, OFF) | 62 trades, **0.64/wk**, win 61%, **PF 2.15**, **+$5,807**, **+$248/mo**, max DD -$832, stress (-$2.45/trade) +$5,655 |
| by span | 2025 +$2,411 (38 tr, PF 1.93) · 2026 H1 +$1,590 (9 tr, PF 3.51) · 2026 H2 +$1,806 (15 tr, PF 1.98) |
| significance | direction placebo p 0.00085 -> **Holm (54 variants) 0.046** (bar 0.05: passes by a hair); gate vs random subset p 0.0035 |
| same setup, busy overnight | 64 trades, PF 0.75, **-$2,403** (the gate splits the setup cleanly) |
| ungated ODR | 128 trades, PF 1.20, +$2,997, 2026 H2 -$1,533 |
| eval at 0.4 x room | Builder 25K: 1 micro, pass 1.8% in 10 days / **15.8% in 30 days**, fail 0%, median 19 days to pass; 50K: 3 micros, pass 23.8% / 30 days, fail 0% |
| $/month at eval size | 25K (1 micro) **~$250/mo**; 50K (3 micros) **~$740/mo** (OOS average, 2-3 trades a month) |
| vs LIT / ATLAS | only **11.7%** of its trade days are days neither bot traded (it mostly adds to days they already trade) |
| post-hoc robustness (`posthoc.py`) | overnight cutoff at the 30/40/50/60/70th percentile: OOS PF 2.00 / 2.19 / 2.15 / 1.84 / 1.69, all positive. Without its best 3 trades: +$3,686, PF 1.73. 15 of 23 months positive. Shorts PF 3.70 (+$4,619), longs PF 1.35 (+$1,188). |
| warnings | (1) 2024 in-sample was negative (-$513, PF 0.73), so a learner would not have picked it on 2025-01 (WF only switched to it from 2026-07). (2) The Holm pass is marginal. (3) It is below the house 2-4 trades/week. (4) Mostly a short-side effect. |

## Everything else (OOS, per micro). Full table: `tables.md`; numbers: `results.json`
| setup | ungated OOS | best gate OOS | verdict |
|---|---|---|---|
| HPX first hour held to close | 335 tr, PF 1.20, +$5,327 (+$227/mo), DD -$2,587; 2026 H1 PF 1.02 | G5 quiet night: 158 tr, PF 1.37, +$4,262, all spans +, but Holm 1.0, gate p 0.17 | lead (gate helps PF / DD, not significant) |
| IMOM Gao et al. last 30 min | 469 tr, PF 0.94, -$1,328 | G4 event days: 59 tr, PF 1.40, +$1,263, but 2025 -$434 | rejected (the published effect is gone on NQ) |
| ODR opening drive | 128 tr, PF 1.20, +$2,997 | **G5 quiet night: SURVIVOR (above)** | survivor (paper) |
| IBX IB extension | 237 tr, PF 0.83, -$3,424 | G6 expanding range: PF 0.96, -$253 | rejected |
| BALGO balance breakout | 10 tr, PF 7.1, +$1,238 (0.1/wk) | gates leave 1-8 trades | too rare to trade |
| VMIG value migration | 53 tr, PF 0.75, -$726 | none positive with n >= 20 | rejected |
| WF learned selector (all 6) | - | HPX +$4,399 PF 1.20, ODR +$3,795 PF 1.45, the rest negative | no better than the fixed gates; flips buckets month to month |

The H8 "is the setup in season" gate (trailing 3-month net > 0) did not help HPX (PF 1.15 vs 1.20 ungated) and only mildly helped
ODR (PF 1.33). "Chase what worked last quarter" is not a reliable gate here.

## WHY table (sources in WHY.md / WHY_sources.md)
| hypothesis | literature says | NQ 2025-26 OOS said |
|---|---|---|
| H1 low dealer gamma (prior-day GEX < 1-yr median) | momentum on negative gamma (BDLM 2021: beta 6.6 vs 0.8) | **wrong way** for HPX, ODR, IBX, IMOM |
| H2 VIX >= 20 | stronger on high-vol days (Gao 2018) | **wrong way** for all four |
| H3 VIX/VIX3M >= 0.95 | stress = trend (inferred) | **wrong way** for HPX, IMOM, IBX |
| H4 CPI / NFP / FOMC day | stronger on news days (Gao: FOMC R² 11%) | mixed, small samples |
| H5 quiet overnight | compression -> expansion | **held** for HPX, IMOM, ODR -> the survivor |
| H6 ranges expanding (ADR5/20 > 1) | vol clustering | weak / mixed |
| H7 big gap | new information | wrong way for ODR |
| H8 setup in season | persistence | not reliable |

## WHEN: peaks and troughs (full monthly table with regime values in `tables.md`)
- **HPX** peaked Apr-Aug 2024 (+$5.3k in 5 months, while ranges were widening), Mar 2025, Aug-Dec 2025, Feb 2026 and Oct 2026.
  Its troughs were Apr-Jun 2025 (tariff whipsaw, VIX 21-32: -$1.4k) and Mar-May 2026 (VIX 25 -> 17: -$2.3k). Its monthly $ track
  **quiet overnights (Spearman -0.41 with ON/ADR)** and expanding ranges (+0.29), not VIX or GEX.
- **IMOM** (Gao et al.) worked only in scattered months (Feb 2025, Jun-Jul 2026). Its worst month was **Apr 2025, -$1,844, the
  highest-VIX month**, the opposite of the paper.
- **ODR** was good Jul-Aug 2025, Feb-Mar 2026 and Sep 2026, and bad Jul-Aug 2026 and Dec 2026. The quiet-overnight effect is day by day, not month by month: monthly averages of ON/ADR do not line it up (Spearman -0.05).
- **IBX** lost in most months. It works only in expanding-range months (Spearman +0.43 with ADR5/20).

## Owner decision
1. **Nothing changes in LIT / ATLAS. Nothing to arm.** The textbook regime gates (gamma, VIX, events) do not rescue any trend
   setup on 2025-26 NQ. Three of them point the wrong way.
2. **ODR + quiet overnight** is the one survivor: small (+$250/mo at 25K size, ~$740/mo at 50K), rare (~3 a month) and slow for
   evals (16-24% pass within 30 days). Yes/no: paper-track it next to LIT (the module exists, OFF). It would only go to
   Sim after ~20 more paper trades agree.
3. HPX + quiet overnight is a lead to keep watching. It improves PF (1.37 vs 1.20) and cuts max DD from -$2,587 to -$1,586, but it is not significant.

## Files, counts, tests
- `DESIGN.md` (pre-registration, commit 45b7120f1), `WHY.md` + `WHY_sources.md` (web research, sources and what was verified),
  `trend.py` (6 setups, 8 regime gates, walk-forward, placebo / Holm, eval sim) -> `results.json`, `tables.py` -> `tables.md`,
  `posthoc.py` -> `posthoc.json` (labelled post-hoc), `odr_quiet.py` (paper module, `ENABLED = False`).
- Variants: 6 setups x (8 fixed gates + 1 walk-forward selector) = **54 counted**, Holm over the 54. Nothing was added or tuned
  after the first run. Code fixes after the first run: (1) the H8 flag was a numpy bool, so G8 showed 0 trades; (2) the eval sim now
  reports "still running" separately; (3) the placebo was raised to 20,000 seeds with a (k+1)/(N+1) floor and a per-variant seed.
  Fix (3) was made because the 2,000-seed p hit 0. With 2,000 seeds the survivor's p was 0.002 (Holm 0.11 = not significant), so
  its significance is borderline either way. Said plainly.
- Threshold history: the trailing 1-year medians for GEX, overnight range and gap read regime values (no trade outcomes) from
  2022-12 .. 2023-12 so that 2024 has thresholds. No trade before 2024-01-02 is counted anywhere.
- Eval fail % is 0 for every variant because 0.4 x room sizing drops to 0 micros before the floor. Non-passes are "still running /
  stuck" after 30 days, not busts.
- Tests: `python -m tests.test_regime_trend` 12/12 (module = backtest on all 86 ODR + quiet-overnight days 2024-26, OFF by
  default, not imported by server.py / engine/live.py / engine/lit_live.py). `tests/smoke.py` 10/11. The one red,
  `test_atlas_deep` check d, also fails on base `pc`, because this branch changes no tracked file except the new test and a
  TESTED_AND_REJECTED line.
