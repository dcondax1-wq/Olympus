# s-litfilters PREREG (Foundry wave 4, BACKLOG_W4 row 13) - committed BEFORE any filter result is computed

Research only. Trading is OFF. No edit to engine/, live_model*.json, server.py, sw.js, dashboards. Never arm, never orders.

## Question
The m-study (branch night-1223-m-study, research/market/HANDBOOK.md) measured that a 5-min liquidity sweep alone is a coin
flip (fair reversal 47% / 52%, n 1674 / 415) and the plain sweep-close entry loses in both periods. So live LIT's edge, if
any, must come from its filters. (1) Which live filters carry it (leave-one-out)? (2) Do the m-study rules that held in both
periods add anything as extra LIT filters?

## Trades (the base)
Live LIT = `tools/lit_final.run(LIVE)` with LIVE = lit.DEFAULTS + live_model.json "lit" (the same call tools/lit_rev_exit,
tools/lit_edge and the dol / context studies use; == run lit_live), sessions = every market day from 2021-11-08 to the last
bar (2026-12-22), as research/dol-targets-2026-12-01/lit_run.py does. engine/lit.py is imported read-only.

Costs: the engine books $1.40/micro + 1 tick on stop / market exits; on top (engine/costs.py overlay, as lit_run.costed):
+1 tick on the entry, +1 tick on every non-target exit, +$0.50/micro commission (=> $1.90 RT, 2-tick stop exits).
Size: live LIT size (lit.qty_for, $800 at a 20-pt stop, max 40 micros, weekly stop as live).

## Periods
- H1 pick: 2026-01-01 .. 2026-06-30
- H2 check: 2026-07-01 .. 2026-10-16
- FRESH (shown, never used to pick): 2026-10-17 .. 2026-12-22
- REF 2021-25: 2021-11-08 .. 2025-12-31

## Part A - leave-one-out of the live filters (descriptive, no pass/fail)
Each run flips ONE live setting to "off" and re-runs the engine (a removed filter lets other setups in; the day stays free):
| key | live | off |
|---|---|---|
| window | [[120, 930]] (02:00-15:30) | [[0, 1440]] (every candidate minute) |
| disp | 0.8 | 0.0 |
| depth | 0.5 | 0.0 |
| idm_a | [1.0, 36, 1] | None |
| cisd1m | 22 (1m CISD confirm) | None (plain limit fill) |
| wait | 6 | 12 (engine default) |
| min_stop / max_stop | 8 / 80 | 0 / 10000 |
| min_rr | 1.5 | 0.0 |
| max_rr (8R bank) | 8.0 | None |
| monday | True | False |
| wk_stop | [2, 0.5] | None |
| t_check (15-min cut) | {...} | None |
| be_r (breakeven at 1R) | 1.0 | None |
| be_off | 1.25 | 0.0 |
| max_per_day | 1 | 2 |
A filter "carries edge" when removing it lowers net $ in BOTH H1 and H2; "noise" when removing it changes net $ by < 5% or
in opposite directions across H1 / H2.

## Part B - m-study rules as extra LIT filters (pre-registered, fixed, no tuning)
Features from data/NQ_5m.csv exactly as research/market/handbook.py builds them (trading day = 18:00 ET start; ADR = mean RTH
09:30-16:00 range of the prior 20 full RTH days; VIX percentile = prior close in the trailing 252 rows; open type on the
first six 5m RTH bars, open_type()). Every feature is read at the LIT setup's signal bar (z["entry_i"], minute z["mod"])
from bars that CLOSED before it; nothing looks ahead. A rule skips the setup via the engine's own `skip_keys` (the day stays
free for a later setup, as a live filter would).

- **R3 no-fade-into-drive**: skip when the setup minute >= 10:00 ET, the day's open type is OD (open-drive) and the setup
  fades toward it (setup dir == -drive dir: a short after an up-drive, a long after a down-drive).
- **R5 no-lunch**: skip when the setup minute is in [12:00, 14:00).
- **R6 not-exhausted**: skip when the setup minute >= 09:35 and the RTH range so far (09:30 to the last closed bar)
  > 1.1 x ADR.
- **R6g (extension, labelled as mine)**: skip when the full-session range so far (from 18:00) > 1.1 x the 20-day full-session
  average range (LIT mostly trades before 09:30, where R6 cannot fire).
- **C1 candidate (keep-only)**: take the setup only when VIX is high (prior-close percentile > 2/3) AND the poke (sweep depth
  beyond the swept level = depth_atr x atr_ext points) is 0.05-0.10 ADR.
- **ALL3** = R3 + R5 + R6 together. **ALL3g** = R3 + R5 + R6 + R6g. **ALL4** = ALL3 + C1.

## Judging (CLAUDE.md LIT proof rule)
PASS = net $ higher than live in H1 AND in H2, and PF not lower than live in either. A rule that skips 0 trades = NO-OP.
Also shown, not part of the pass: 2021-25, FRESH, trades/week, PF, net $, $/month, max DD, 2-week eval pass / fail %, and
how many trades of the most recent live losing streak each rule would have skipped (streak = the latest run of consecutive
costed losers in the replay, counted before any filter result). Checked first: docs/TESTED_AND_REJECTED.md (no prior LIT
lunch / ADR-used / open-drive filter; 2026-11-24 "dead hours" picked 02:00-03:00 and failed; 12-02 context edge failed).
Output: research/foundry/s-litfilters/results.json + RESULTS.md. Nothing changes live without the owner.
