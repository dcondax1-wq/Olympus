# AEGIS regime, round 4: ATLAS real slippage, cost cases, and one small-stop rule (fixed before any rule is run)

Written and committed 2026-12-10 ~04:55 UTC, before `run_round4.py` exists. PAPER RESEARCH ONLY: no live file, cost
constant, size or rule changes (`engine/costs.py`, `live_model*.json`, `second_model.json`, `control/` untouched).
Honest note: the small-stop idea comes from round 3 (SCORECARD.md: ATLAS's 2021-25 loss sits on small-stop, VIX < 15 days).
Round 3 looked at 2021-25 by VIX band only; no threshold or size rule was run before this file.

## 1. Measured ATLAS slippage (descriptive)
Sources: every ATLAS live fill the cloud holds, read, not edited:
- `research/atlasfill/forensics.json` (Nov 6-20: built from the PC day folders `data/pc_days/*/trades.jsonl.gz`; the 3 of
  those days that are on this machine, Nov 6 / 17 / 18, are cross-checked: signal price vs `legs[].fill_px`);
- `research/fastentry-2026-12-02/recent_fills.json` (PC status `at` rows Nov 27 - Dec 2 and the PC's own fill check `fq`);
- `tools/web_public/trading/trades.json` live rows (Dec 2 fills: ledger `legs.fill_px`).
Each fill is attributed to a member by the identity-checked replay: an ATLAS member trade entered in the same ET minute
(LIT trade in that minute = LIT, excluded). Unit: ticks WORSE than the backtest's own fill (the backtest already pays 1
tick), + = worse. Per account fill and per signal (a signal = the micros-weighted mean of its account fills). Reported:
n, median, mean, P90, micros-weighted mean, Nov 6-20 vs Nov 27 - Dec 2. Stop / market exits: measured only if a real exit
fill price exists in the cloud (the ledger books exits at model prices; NinjaTrader's order prices stay on the PC).

## 2. Cost cases (ticks beyond the backtest's own 1-tick fill: entry / stop or market exit; $1.90 a micro in all)
- CURRENT = `engine/costs.py` (12 in / 10 out total = +11 / +9).
- LIT RULE = LIT's (1 in / 2 out total = +0 / +1).
- MEASURED MEDIAN = entry + per-signal median; exits +1 (LIT rule) when no ATLAS exit fill is measured.
- MEASURED MEAN = entry + per-signal mean; exits as the median case. **This is the honest central case** (expected cost =
  the mean, not the median); its 95% band = mean +- 1.96 x sd / sqrt(n signals).
- MEASURED P90 = entry + per-signal P90; exits CURRENT (+9) while no exit fill is measured (a stress case).
Re-run ATLAS (EMA, MACD, S/R and the 3 together, $500 a trade, micros unchanged) on 2026 Jan-Jun, Jul 1 - Dec 3, 2026,
2021-25: trades/week, PF, net $, $/month, max DD under each case. Bottom line: does ATLAS make or lose money in 2021-25 under
the honest case (and under its 95% band).

## 3. One small-stop rule for ATLAS (pre-registered; docs/TESTED_AND_REJECTED.md checked: no ATLAS minimum-stop or
small-stop size rule tried; nearest: 2026-12-07 MACD VIX >= 15 floor (nearest miss, paper shadow), 2026-12-08 Atomic Edge
volatility-tercile gates (0 of 6), LIT min_stop sweeps (lit-ablation, 2026-11-04 ideas night))
- Family SKIP: a trade whose stop distance (entry to stop, points) is under X is not taken; the member's day is NOT freed
  (pure skip, conservative for trades/week).
- Family HALF: under X the trade takes max(1, floor(micros / 2)); its $ (gross and every cost) scales with the micros.
- X in {15, 20, 25, 30} points, one X for all three members. 8 variants, no others.
- Costs: the HONEST case of part 2 (primary, used for the pick and the verdict); CURRENT shown beside it.
- Pick: the variant with the highest ATLAS-together net $ on 2026 Jan-Jun. If none beats the base there: REJECT.
- Check the pick (no re-pick) on Jul 1 - Dec 3 2026 and 2021-25. CANDIDATE (owner yes needed) only if ALL: (1) net $ higher
  than the base in Jan-Jun, Jul-Dec and 2021-25; (2) PF not lower in Jan-Jun and Jul-Dec; (3) 2021-25 max DD not worse;
  (4) ATLAS together >= 2.0 trades/week in both 2026 halves; (5) Builder 50K 2-week pass (tools/runlib.eval_speed) not more
  than 2 points lower and fail not more than 2 points higher in both 2026 halves; (6) sign-flip permutation p < 0.05 on the
  daily $ difference over Jul 1 - Dec 3 2026 + 2021-25 (10,000, seed 7), Holm over the 8 variants. Else REJECT, or KEEP
  TESTING when (1)-(5) pass and only (6) fails.
Report trades/week, PF, net $, $/month, max DD, 50K pass / fail in 10 sessions per split, and the removed / halved trades'
$ by split.
