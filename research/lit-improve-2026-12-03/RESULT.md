# LIT (Zlarior) improvement candidates, 2026-12-03: RESULT

**Verdict: 1 lead, 4 NO.** Pre-registered in `DESIGN.md` (commit 7874c5317, pushed before any number). Paper research only:
nothing in `live_model.json` / `live_model_lit.json` changed. Owner ask: "keep improving ... learning the market, how it
moves, draws on liquidity".

- **V3 ATLAS-AGREE is the one lead.** When ATLAS already entered the SAME way in the 2 hours before a LIT fill, those LIT
  trades made about 2R each in 2026 (H1 16 trades avg +1.99R, H2 7 trades avg +1.90R) vs about 0.3-0.6R for the rest.
  Sizing them x1.25 (and x0.75 when ATLAS only went the other way) beats live in both 2026 halves and beats every one of
  200 random tilts of the same size. Weak spots: only 8 trades change in Jul-Nov, the Jul-Nov eval pass rate is the same
  (not better), and in 2021-25 the edge is near zero (+0.08R vs 0.00R; 2022 and 2023 went the wrong way). Holm p 0.96.
  -> a yes/no card for the owner as a **paper watch**, not a live switch (and it needs new code: LIT's sizing must read
  ATLAS's open signals on the PC; not built).
- V1 DRAW+ meets the money rule but is chance: random x1.25 tilts on the same number of trades do as well 54% of the time.
- V2 DRAW0, V4 VWAP-SIDE, V5 SPENT: NO (see table). Added to `docs/TESTED_AND_REJECTED.md`.

## Base (all numbers costs in)
Live LIT replay `research/dol-targets-2026-12-01/lit_run.py`: 640 trades 2021-11 .. 2026-11, **0 mismatches** vs the
stored live exits. Costs: +1 tick entry, +1 tick on market exits, $0.50/micro (LIT size); the 50K eval path books $1.90 RT.
LIT size = live sizing. Eval = live MFFU 50K path (two_week room_f 0.4 to session 80), a fresh eval started on every session
of the half; "2-wk pass" = passed within 10 sessions, "fail" = failed within 10, "days" = median sessions to pass.
The eval path was patched (run.py `_patch_eval`) to apply each trade's size multiplier (earlier tilt studies left it at x1).
H1 = Jan-Jun 2026 (pick), H2 = Jul-Nov 2026 (check), 2021-25 = sanity.

## Verdict table
| # | rule | trades/wk H1 / H2 | PF H1 / H2 / 21-25 | net $ H1 / H2 / 21-25 | $/month H1 / H2 / 21-25 | max DD H1 / H2 / 21-25 | 50K 2-wk pass (fail), days H1 / H2 | sign-flip p / Holm | random tilts as good (both halves) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| - | **live today** | 3.12 / 2.21 | 4.74 / 2.30 / 0.96 | $33,258 / $8,504 / -$4,338 | **$5,456 / $1,609 / -$85** | -$2,247 / -$1,466 / -$22,222 | 42.9% (0%), 11d / 32.4% (0%), 12d | - | - | - |
| V1 | DRAW+: x1.25 when a clear target-side pool (1.5R..target) has learned hit prob >= 0.35 | 3.12 / 2.21 | 4.86 / 2.32 / 0.97 | $34,388 / $8,956 / -$3,606 | $5,642 / $1,694 / -$71 | -$2,247 / -$1,471 / -$22,339 | 44.5% (0%), 11d / 32.4% (0%), 12d | 0.19 / 0.96 | 14% (random passes the whole rule 54%) | **FAIL** (chance) |
| V2 | DRAW0: skip when no target-side pool (1R..target) has prob >= 0.15 | 3.12 / 2.16 | 4.74 / 2.29 / 0.96 | $33,258 / $8,478 / -$4,193 | $5,456 / $1,604 / -$82 | -$2,247 / -$1,466 / -$22,018 | 42.9% (0%), 11d / 32.4% (0%), 12d | 0.48 / 0.96 | - | **FAIL** (no-op: 1 trade in 2026) |
| V3 | ATLAS-AGREE: ATLAS entered same side in prior 120 min x1.25 / only opposite x0.75 | 3.12 / 2.21 | 4.90 / 2.43 / 0.97 | $35,520 / $9,215 / -$3,594 | **$5,828 / $1,743 / -$70** | -$2,247 / -$1,466 / -$22,444 | **51.3% (0%), 8d** / 32.4% (0%), 12d | 0.23 / 0.96 | **0 of 200** (random passes the whole rule 18.5%) | **PASS (lead: paper watch)** |
| V4 | VWAP-SIDE: long below / short above session VWAP x1.25, else x0.75 | 3.12 / 2.21 | 5.23 / 2.34 / 0.98 | $39,122 / $8,642 / -$1,678 | $6,418 / $1,635 / -$33 | -$2,364 / -$1,504 / -$20,687 | 46.2% (0%), 10d / **28.4%** (0%), 14d | 0.25 / 0.96 | 1.5% (random passes the whole rule 3%) | **FAIL** (Jul-Nov eval pass 32.4 -> 28.4%) |
| V5 | SPENT: x0.5 when the session range already >= the VIX-implied daily move | 3.12 / 2.21 | 5.07 / 2.18 / 0.96 | $33,107 / $6,431 / -$3,954 | $5,432 / $1,217 / -$77 | -$2,132 / -$1,466 / -$23,510 | 42.9% (0%), 11d / 38.2% (0%), 10d | 0.74 / 0.96 | - | **FAIL** (loses $ both halves) |

Stress costs (+1 tick each side), $/month H1 / H2: live $5,379 / $1,575; V1 $5,561 / $1,658; V3 $5,747 / $1,709;
V4 $6,332 / $1,599; V5 $5,358 / $1,188. Trades/week never changes for the size rules (2-4 kept: 3.1 / 2.2).

## What we learned about how LIT trades (avg R per trade, costs in; `results.json` "buckets")
| fact at the fill | Jan-Jun 2026 | Jul-Nov 2026 | 2021-25 |
|---|---|---|---|
| ATLAS entered the same way in the last 2 h | **+1.99R (16)** vs +0.59R (56) none | **+1.90R (7)** vs +0.30R (41) none | +0.08R (66) vs +0.00R (409) |
| buying below / selling above session VWAP | **+1.06R (59)** vs +0.24R (21) | +0.61R (34) vs +0.25R (15) | +0.03R (282) vs -0.01R (229) |
| a clear, likely (>= 35%) draw inside the target | +1.26R (18) vs +0.73R (62) | +0.63R (14) vs +0.51R (33) | +0.30R (39) vs 0.00R (445) |
| the day's range already used up the VIX move | +0.45R (13) vs +0.92R (67) | +0.27R (20) vs +0.66R (29) | +0.09R (58) vs 0.00R (453) |

- **VWAP side is the most consistent fact** (better in all three periods, by trade), but as a x1.25 / x0.75 size it lowers the
  Jul-Nov eval pass rate (the down-sized side still holds some of the eval's first big winners). Kept as a learning, not a rule.
  Next test worth pre-registering (NOT run here, it would be post-hoc): VWAP side as x1.25 only, no x0.75 leg.
- The DOL map (`engine/dol_map.py`, walk-forward learned draw probabilities) is honest but almost every LIT trade already has a
  reachable pool on the target side (V2 skips 1 trade in 2026), so "is something pulling price our way" does not separate
  LIT's trades; "a clear likely draw" helps a little but no more than a random x1.25.
- "Range already spent" days are weaker in 2026 (half the R) but still profitable, so halving them costs money.

## Placebo (added after the first run, before any decision)
Any x1.25 on a profitable strategy adds dollars by itself. `placebo.py` shuffles each rule's multipliers among the trades of
the same period (same counts), 200 times. V1: random tilts match it (H1 p 0.59, both halves 14%). V3: 0 of 200 random tilts
beat it in both halves (H1 p 0.08, H2 p 0.035, eval H1 p 0.015). V4: random tilts beat its money in both halves only 1.5% of the time (H1 p 0.085, H2 p 0.28), but random
x1.25 / x0.75 tilts also drop the Jul-Nov eval pass (median 29.4%), so its eval loss is the x0.75 leg, not bad luck. The sign-flip p over Jul-Nov +
2021-25 daily $ (pre-registered) is 0.19-0.74 raw, Holm 0.96 for all: the 2021-25 noise swamps it.

## For the owner (yes / no, research only)
**V3 ATLAS-AGREE as a paper watch?** On the 50K eval in Jan-Jun it would have passed in 2 weeks 51% of the time vs 43% today
(median 8 sessions vs 11) and added about $370 a month at LIT size (Jul-Nov about +$130 a month). It rests on 23 trades in
2026 and is near zero in 2021-25. Suggested path: show "ATLAS agrees" on each LIT trade card / journal for 4-6 weeks, then
re-check; a live switch needs new PC code (LIT sizing reading ATLAS's signals) and a separate yes. Never live before that.

## Files
`DESIGN.md` (pre-registration), `atlas_dump.py` -> `atlas_entries.json` (ATLAS member entries, 0 identity mismatches),
`run.py` -> `results.json`, `placebo.py` -> `placebo.json`. Re-run: `python -X utf8 research/lit-improve-2026-12-03/run.py`
(about 15 s), placebo about 12 min.
