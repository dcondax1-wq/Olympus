# Quant study 2026-12-21: what our data predicts, new strategies, trade selection

Paper research only. No bot, engine or live_model file was changed. The rules were written down first (PREREG.md, commit
86f2a269, plus addenda A and B, each committed before its run). Costs are in: $1.90 per micro round trip + 1 tick on every fill.
Periods: P1 2021-10..2025-12, P2 2026 Jan-Jun, P3 2026 Jul 1-Oct 16, P4 FRESH Oct 17-Dec 17 (never used to fit anything).
To re-run everything (about 40 s): `python -X utf8 research/quant/study1221/run_all.py`

## Bottom line
| What | Result |
|---|---|
| New strategy families tested (F1-F5, pre-registered) | **0 survivors.** All 5 rejected (lines in docs/TESTED_AND_REJECTED.md) |
| Signals that predict next-day NQ **direction** | **One: VIX1D / VIX** at the prior close (0-day fear vs 30-day fear). Positive in all 4 periods and in every walk-forward year (2023-26). The whole effect sits **overnight** (17:00 -> 09:30), not in the day session |
| Signals that predict next-day **range** (beyond the last 20 days' average) | 13 of 20: VIX term structure (VIX9D/VIX, VIX1D/VIX, VIX/VIX3M), VVIX, VIX and its change, GEX (low or negative GEX = bigger day), DIX, yesterday's move and range, NQ vs ES. Useful for sizing and stop expectations; it does not say up or down |
| Better trade selection for LIT / ATLAS (40 filters) | **None.** In 2026 Jan-Jun both bots made money in every third of every signal, so there was nothing to skip; no signal lines up with their winners in all spans |
| Best new idea | **F7, VIX1D/VIX overnight long** (found after looking, so a **paper lead**, not a card): +$24,275 per MNQ over 312 trades, PF 1.50 / 1.98 / 3.58 / 1.23 in the four periods, placebo p 0.005, DSR 0.96, about 0 correlation with LIT and ATLAS. It fails the 2-4 trades/week rule (1.0-1.8 a week) and needs forward days before any yes/no |
| Order flow (PC's data/pc_days) | **Not run:** those files live only on the PC, not in the cloud repo |

## Step 1. Data audit (what we really have)
| Series | From | To | Rows | Notes |
|---|---|---|---|---|
| NQ 5m / 15m / 1h | 2021-10-17 | 2026-12-18 | 366,649 (5m) | back-adjusted (use true_levels for any % of price); after 2026-10-16 rows come from the PC's MNQ chart (MNQ wicks, 5.5x volume) |
| NQ 1m | 2025-12-28 | 2026-12-18 | 348,079 | **no 1m before 2026**: LIT's 2021-25 history is a 5m version of the bot |
| NQ 1d | 2021-10-17 | 2026-12-17 | 1,338 | built from 1h after 2026-10-16; 12 missing weekdays = exchange holidays |
| ES 5m / 15m / 1h / 1d | 2025-04-13 | 2026-12-18 | 118,518 (5m) | **ES only from April 2025**; Oct 19-22 2026 missing |
| GEX + DIX | 2011-05-02 | 2026-12-18 | 3,933 | published after the close (use the day before); last 10 days can be revised |
| VIX / VXN | 2021-10 | 2026-12-18 | 1,303 / 1,299 | clean |
| CBOE vol (VIX9D, VIX3M, VIX1D, VVIX, SKEW) | 2015-01-02 | 2026-12-18 | 3,009 | VIX1D only from 2022-23 (blank before) |
| COT (CFTC, NQ financial futures) | 2023-10-31 | 2026-11-17 | 160 weeks | weekly, usable from the Monday after release; nothing before Oct 2023 |
| US Treasury curve | 2025-12-05 | 2026-12-18 | 260 | only the last 12 months are stored |
| events.csv (CPI/NFP/PPI/FOMC) | 2021-01 | 2027-12 | 294 | CPI/NFP only from 2023-09 here; full verified calendar in research/quant/events |
| Hub grade history | 2026-12-02 | 2026-12-18 | 6 days | far too few to score the hubs' calls (needs 60+) |
| PC order flow (data/pc_days) | - | - | 0 | not in the cloud repo |
Full table: audit.md.

## Step 2. Which of our signals predict NQ?
IC = rank correlation between the signal at the prior close and the next day (0 = nothing, 0.1 = real for daily markets).
Placebo = 1,000 random time shifts; Holm = corrected for all 40 tests.

**Next-day direction** (only rows with any sign of life; the other 14 = nothing)
| Signal | Days | IC | Placebo p | Holm | IC P1 / P2 / P3 / fresh | Walk-forward OOS IC | Verdict |
|---|---|---|---|---|---|---|---|
| VIX1D / VIX | 1,189 | +0.11 | 0.001 | 0.04 | +0.10 / +0.10 / +0.23 / +0.22 | +0.13 (every year +) | **PREDICTS** |
| VIX / VIX3M | 1,336 | +0.07 | 0.002 | 0.052 | +0.06 / +0.09 / +0.02 / +0.41 | +0.09 | weak (just misses Holm) |
| VIX9D / VIX | 1,336 | +0.07 | 0.008 | 0.19 | +0.06 / +0.07 / +0.10 / +0.45 | +0.09 | weak |
| VXN - VIX | 1,336 | -0.06 | 0.006 | 0.15 | -0.07 / +0.02 / -0.12 / +0.08 | +0.05 | weak (sign flips) |
| Yesterday's range ratio | 1,317 | +0.07 | 0.01 | 0.23 | +0.08 / +0.02 / +0.23 / -0.13 | +0.09 | weak |
Nothing: GEX level / sign / change, DIX, VIX level and change, VVIX, SKEW, COT leveraged funds and asset managers, NQ vs ES,
10-year yield change, the yield curve, yesterday's return, overnight share.
Plain reading: when short-dated fear is high compared with 30-day fear (a one-day panic), NQ tends to bounce **overnight**:
top third +46 points on average from the 17:00 close to the 09:30 open, about -10 on the other days. The day session shows nothing
(IC +0.03), which is why the day-session version (F5) failed.

**Next-day range** (excess over the last 20 days; 13 PREDICTS, all Holm 0.04, positive walk-forward every year)
| Signal | IC | Reading |
|---|---|---|
| VIX1D / VIX, VIX9D / VIX, VIX / VIX3M | +0.26 / +0.26 / +0.23 | inverted short-term fear = bigger day tomorrow |
| Yesterday's range vs its 20-day average | +0.26 | big days follow big days |
| GEX z-score | -0.24 | low dealer gamma = bigger day (GEX < 0: +0.13) |
| Yesterday's return | -0.20 | a down day = a bigger next day |
| NQ minus ES yesterday | -0.19 | NQ lagging ES = bigger next day (ES era only, 430 days) |
| VVIX, VIX change, DIX, VIX, GEX change | +0.19 / +0.17 / -0.14 / +0.13 / -0.10 | same story, weaker |
Full tables: signals.md.

## Step 3. New strategy families (1 MNQ, costs in)
| Strategy | Period | Trades | Trades/wk | PF | Net $ | $/month | Max DD $ | Eval pass % / median days |
|---|---|---|---|---|---|---|---|---|
| F1 range-forecast ORB break | P1 / P2 / P3 / fresh | 146 / 59 / 14 / 27 | 0.7 / 2.3 / 0.9 / 3.1 | 1.04 / 0.90 / 0.52 / 1.42 | +738 / -936 / -1,499 / +2,329 | +15 / -157 / -422 / +1,143 | 3,735 / 3,361 / 2,111 / 1,469 | 13% / 2% / 0% / - |
| F2 range-forecast failed-break fade | P1 / P2 / P3 / fresh | 128 / 17 / 15 / 0 | 0.6 / 0.7 / 1.0 / 0 | 0.90 / 1.23 / 0.95 / - | -539 / +219 / -47 / 0 | -11 / +37 / -13 / 0 | 2,174 / 599 / 466 / 0 | slow (197 days) |
| F3 pre-FOMC drift (add-on) | P1 / P2 / P3 / fresh | 33 / 4 / 2 / 2 | 0.15 | 3.21 / 0.87 / 0.68 / inf | +4,723 / -49 / -168 / +418 | +94 / -8 / -47 / +205 | 965 / 323 / 528 / 0 | too few trades |
| F4 NQ-ES overnight residual fade | P1 / P2 / P3 / fresh | 14 / 31 / 18 / 10 | 0.1 / 1.2 / 1.2 / 1.1 | 0.69 / 0.99 / 0.56 / 0.22 | -482 / -39 / -1,675 / -2,509 | -10 / -6 / -472 / -1,232 | 714 / 1,552 / 2,797 / 3,035 | 0% |
| F5 VIX1D/VIX day-session direction | P1 / P2 / P3 / fresh | 640 / 78 / 47 / 32 | 2.9 / 3.0 / 3.1 / 3.6 | 1.16 / 1.06 / 0.92 / 0.79 | +12,229 / +947 / -709 / -2,015 | +242 / +159 / -200 / -989 | 4,356 / 4,835 / 2,848 / 5,003 | 30% / 22% / 0% / 0% |
| F7 VIX1D/VIX **overnight** long (post-hoc lead) | P1 / P2 / P3 / fresh | 221 / 47 / 16 / 28 | 1.0 / 1.8 / 1.0 / 3.2 | **1.50 / 1.98 / 3.58 / 1.23** | **+11,144 / +6,854 / +4,360 / +1,917** | +221* / +1,153 / +1,229 / +941 | 5,563 / 1,669 / 636 / 3,135 | 91% in 152 d / 100% in 37 d / 100% in 30 d / - |
Placebo p (random side / random day) and DSR (N = 7; F7 N = 8): F1 0.42 / 0.26, 0.10; F2 0.20 / 0.55, 0.05; F3 0.03 / 0.03, 0.83;
F4 0.95 / 0.92, 0.00; F5 0.30 / 0.18, 0.33; **F7 0.005 / 0.005, 0.96**.
*F7's P1 has VIX1D data only from 2023, so $/month over the 36 covered months is about +$310.
Eval odds: Builder 50K rules (eval_sim, room 0.4, cap $800), rolling start on every day of the period.

F7 details: positive in every year (2023 +$1,723, 2024 +$6,502, 2025 +$2,919, 2026 +$13,131 per MNQ); still +$16,387 without its 5
best trades; daily correlation with LIT +0.00 and ATLAS -0.01; median stop 119 pts (2023) -> 294 pts (2026). At $250 risk a trade:
+$483 a month in 2026 Jan-Jun, +$616 Jul-Oct, +$456 in the fresh window. Why it is NOT a card tonight: (1) the overnight leg was
chosen after seeing the data, fresh window included; (2) 1.0-1.8 trades a week in P1-P3 (the rule is 2-4); (3) 67% of its nights
also have an ATLAS trade, so on one account the two would sometimes be open at the same time. Next step (Claude's side, no money):
track it on paper from 2026-12-22; after about 25 forward trades it gets a proper yes/no (cards/F7_LEAD.md).

## Step 4. Trade selection for LIT and ATLAS
Rule (pre-registered): split the pick period's trades (2026 Jan-Jun) into thirds by each signal and skip the worst third, but only
if it loses money. **Result: in 2026 Jan-Jun no third of any of the 20 signals lost money for either bot** (one exception: LIT by
yesterday's return; skipping the middle third cost -$1,472 a month in Jul-Oct, PF 2.92 -> 2.30). So: 40 filters, 0 candidates,
$0 a month gained, eval pass odds unchanged.
Diagnostic (addendum A: does any signal line up with the bots' trade results in every span?): none. Closest: ATLAS vs GEX z-score
(-0.07 / -0.06 / -0.16 / -0.06: ATLAS does slightly better on low-GEX days) and ATLAS vs VVIX (+0.11 / +0.05 / +0.20 / +0.04); both
too small in 2026 Jan-Jun to call. LIT has no consistent link to any of our signals. Table: selection_ic.md.
Plain reading: the bots' edge does not depend on any market-condition gauge we have, which also means no gauge can safely switch
them off.

## Files
PREREG.md (rules + addenda), audit.py/.md, signals.py/.md/.json, strategies.py/.md/.json, selection.py (+ --ic), selection*.md/.json,
f7_overnight.py, f7.md/.json, trades_F*.csv, cards/F7_LEAD.md, run_all.py.
