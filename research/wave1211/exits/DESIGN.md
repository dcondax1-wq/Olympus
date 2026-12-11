# WAVE 1211 lane "exits": trade management on all LIT + ATLAS trades (PRE-REGISTERED)
Written 2026-12-11, committed and pushed BEFORE any variant number below was computed. Paper research only. Nothing live changes.
Only number seen before this commit: the identity check (LIT re-walk: 641 trades 2021-11-09..2026-12-03, 0 differ from live).

## Live exits today (unchanged unless a rule below PASSES and the owner says yes)
- LIT: one target = VIX band (>= 1.5R, banked at 8R); BE at +1R to entry + 1.25 pts; 15-minute check; flat 15:55; weekly stop.
- ATLAS EMA: VIX band banked at 8R, BE at +1R to +1.25 pts, flat. MACD: VIX band banked at 8R, no BE, 15-min check.
  S/R: 2R target, no BE, 15-min check.

## Already tested and rejected (docs/TESTED_AND_REJECTED.md): NOT repeated
Fixed 2 / 2.5 / 3 / 4R exits, +1.5R lock at +3R, EMA20 exit after +2.5R (12-01 owner targets); BE at +1 / 1.5 / 2 / 3R and
+1R lock at +3R for MACD (11-30); EMA/SR half at 2R, 60-min stop, giveback +4R -> +1.5R (11-30); LIT partials, time stops,
trails, R-based givebacks/locks, BE variants, bank 3-12R, VIX-band multiple +-10/20%, BE 1R +-, 15-min check timing
(fragility 11-26, lit-adv-management, lit-reversal-exit); DOL / draw targets and partials (12-01); learned hold/exit model (12-01);
order-flow exits (12-02); HC BE (12-09); EMA build grid already chose tchk None and BE 1R.

## What is NEW here: TARGET-RELATIVE profit locks (never run for any bot)
All earlier locks/givebacks were in R (e.g. +3R -> +1.5R). LIT and EMA/MACD targets vary 1.5R..8R, so an R lock fires at very
different points of the planned move. Here the lock is a share of THIS trade's planned target distance D = |target - entry|:
once the best price has reached entry + a x D, the stop moves to entry + b x D (never lowered; live BE stays; same-bar: stop
first; the move applies from the next bar, as every earlier lock). Target unchanged.
- TL50_25: a 0.50, b 0.25
- TL75_25: a 0.75, b 0.25
- TL75_50: a 0.75, b 0.50
- TL90_50: a 0.90, b 0.50   (the "near miss" rule: came within 10% of target, then reversed)
Decision units: LIT, and ATLAS-all (the same rule on EMA + MACD + S/R at once; S/R D = 2R).
Count = 4 rules x 2 units = **8 tests -> Holm over 8**. Per-member ATLAS rows are shown for information only (not tested).

## Trades and simulators (entries never change)
Research copies of research/targets-owner-2026-12-01/{lit_run,atlas_run}.py (live re-walk of tools/lit_final + lit_edge.manage;
EMA second_ema.simulate, MACD second_md.sim_x + greedy, S/R second_sr._walk), each identity-checked against live (no rule =
live, reported). Bars NQ1! 1m (LIT 2026, MACD) and 5m; data end 2026-12-03.

## Costs
engine/costs.py: LIT $1.90/micro RT, +1 tick entry, +1 tick every non-target exit; stress +1 tick each side.
ATLAS $1.90, backtest model entry 12 ticks, stop/market exits 10 ticks, targets limits; ALSO reported with the MEASURED
+4.9 ticks/entry (research/aegis/AEGIS_SUMMARY.md item 4) in place of 12. Stress +1 tick each side.

## Spans
LIT: PICK 2026-01-01..06-30; CHECK 2026-07-01..12-03, plus extra forward 2026-10-17..12-03; reference 2021-25 (5m-managed).
ATLAS: PICK 2026-01-01..06-30; CHECK 2026-07-01..12-03 AND 2021-11..2025-12; extra forward 2026-10-17..12-03.

## Numbers per variant and span
trades/week, win %, PF ($), net $, $/month, max DD $ (LIT at the live lit size + weekly stop; ATLAS $500 risk a trade);
stress row; LIT on the Zlarior Builder 50K at the owner's sizing (tools/lit_edge.eval_path: net, 2-week pass/fail %, median
sessions to pass); ATLAS combined on the Builder 25K (tools/atlas.score: 2-week pass / fail %, 20- and 60-session pass/fail,
median sessions to pass). (The scorer windows are 10 / 20 / 60 sessions; 30 is not available and is not invented.)

## Descriptive autopsy (no test, no rule picked from it)
Per-trade ledger for every LIT and ATLAS trade (live exits) with the shared columns id, strat, member, entry_t (ET), side,
entry, stop, target, risk_pts, R, usd, mfe_R, mae_R, hit_1R_first, bars_held, exit_kind -> ledger_exits.json (backtest-derived).
Tables: losers that were +1R first ($), winners that dipped near the stop first, trades that reached 50 / 75 / 90% of target
and did not hit it, MFE distribution of BE exits, and what +1R-first losers / near-misses cost per year.

## Statistics, pick, PASS (fixed now)
Per variant: daily $ difference vs live over the CHECK sessions, one-sided paired sign-flip permutation (10,000, seed 7), Holm
over 8. PICK per unit = highest Jan-Jun net $ that beats live in Jan-Jun. Only a pick can PASS. PASS needs ALL:
net $ above live in Jan-Jun AND Jul-Dec 3 (ATLAS also 2021-25 not below live; LIT 2021-25 shown only), the same under stress
(and ATLAS under measured cost); Holm p < 0.05; LIT 50K eval-path net above live in both 2026 halves and 2-week fail % not up;
ATLAS 25K 2-week pass not down > 2 pts and fail not up > 2 pts in either 2026 half. Gates met but Holm >= 0.05 -> WATCH.
Otherwise REJECT. A PASS = a yes/no card for the owner; nothing goes live without his yes.
