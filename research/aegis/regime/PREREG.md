# AEGIS lane `regime`: LIT experiments R01 / R02 / R03, PRE-REGISTERED (2026-12-10 night)

PAPER RESEARCH ONLY. Nothing live changes (`live_model.json`, `live_model_lit.json`, engine/, sizing untouched).
This file is written and COMMITTED before any number of R01 / R02 / R03 is computed. Thresholds come from the owner's
assignment (AEGIS doc 1) and are NOT tuned after seeing results. No other thresholds, windows or variants are tried.

## Prior near-identical tests (checked first: docs/TESTED_AND_REJECTED.md, STRATEGY.md, research/)
- R01 (target feasibility) is close to, but not the same as:
  - "target reachability" (target pts / (5m ATR x sqrt(bars to 15:55))), easiest third x1.25: a LEAD, not switched
    (docs/TESTED_AND_REJECTED.md, S2 edge, `research/lit/s2_edge_grid.json`);
  - context edge L-R1 "skip when expected-range room (session extreme +/- ATR14) < target distance": NO, 2026-12-02
    (`research/edge-context-2026-12-02/`, LIT $/mo 5,710 / 1,635 / -113 vs live 5,456 / 1,698 / -85, 50K pass 37.0 vs 42.9%);
  - E-LIT structural skips "target > k VIX moves", 2026-11-15: NO; STRATEGY.md "draws limited to the day's reach" (PF ~1.8): rejected.
  NEW here: the yardstick is EMPIRICAL (P75 of the favorable excursion actually available from the same 30-min bucket to
  15:55 in the previous 60 sessions, by direction), not an ATR / VIX formula.
- R02 (efficiency regime) is close to:
  - "Market-regime warning features" 2026-11-17 (trend efficiency as a 40-session regime light: does not separate; NO);
  - research/strategy-learn-2026-12-02: 10-day efficiency buckets, no bucket bad in both 2026 and 2021-25;
  - research/regime2026 S5 TREND (20-session ER, daily scale).
  NEW here: an INTRADAY 2-hour ER at the signal, used as a direction filter (never tested as a LIT skip).
- R03 (sweep exhaustion from order flow) is close to three rejected order-flow filter rounds on LIT:
  2026-11-30 night (12 filters, LIT skips cut the +5R winners), 2026-12-02 `research/ofsignals-2026-12-02/` (3 entry
  filters 0 pass, 17 LIT trades), 2026-12-07 (44 sessions: "LIT wins when flow is AGAINST it", +2.19R vs -0.29R).
  NEW here: the specific exhaustion pattern (heavy sweep-direction aggression that fades >= 50% by the CISD, level reclaimed).
  Prior evidence points the other way; the cloud holds 53 order-flow days only, so R03 is pre-declared UNDERPOWERED.

## Base (the live LIT, unchanged)
- Trades: `tools/lit_final.run(live_model.json "lit")` on every session in `data/NQ_5m.csv` (2021-10-18 .. 2026-12-03),
  re-walked by the identity-checked replay `research/dol-targets-2026-12-01/lit_run.py` (`units(None)`, 0 mismatches
  required vs the engine's own exits). 2026: 1m CISD entries (data/NQ_1m.csv); 2021-25: 5m-only entries (no 1m data there).
- Costs (as lit_run.costed): +1 tick entry, +1 tick on every non-target exit, +$0.50 a micro on the LIT-size path
  (engine commission on top); eval path books MFFU $1.90 a round trip. Stress = +1 more tick each side.
- Sizing: the LIT size rule (`tools/lit_edge.lit_size`, weekly stop x0.5 after 2 stop-outs). Eval: Builder 50K
  (+$3,000 target, $2,000 trailing, $1,000 daily) two-week sizing path `tools/lit_edge.eval_path` (room_f 0.4 kept to
  session 80 = live eval config `lit_adv_manage.CFG`).
- Splits: **H1** = 2026-01-01..2026-06-30 (LIT itself was tuned here); **H2** = 2026-07-01..2026-12-03 (data end; the
  assignment's Jul-Oct + Nov); **2021-25** = 2021-10..2025-12-31 (5m-only entries).

## Decision time and no look-ahead (all three rules)
The decision is made at the SIGNAL: the close of the 5m CISD trigger bar `i` (= the open time of bar `i+1`, when the
live bot places its limit). Only 5m bars with index <= i (completed) are used. Prior-session statistics use sessions
strictly before the signal's trading day (18:00-17:00 ET sessions of `lit.Market.days`).
Planned entry `ep` = min(CISD level, trigger close) (the limit price, direction space); planned target = the trade's
target level (set at the signal, `("lvl", ep + tp)` in engine/lit.py). Target distance = |target - ep| in points.

## R01 target feasibility
- D = target distance / ATR(14) of the 5m bars (Wilder, `lit.Market.atr`) at bar i. REPORTED ONLY (no rule on D).
- Bucket b = the 30-minute ET clock bucket holding the decision time (minute-of-day of the bar-i close, floor to 30).
- For each of the previous 60 completed sessions s and each 5m bar j of s whose OPEN falls in bucket b:
  reference = open[j]; long: excursion = max(high[j .. last bar of s opening <= 15:50]) - open[j];
  short: excursion = open[j] - min(low[j .. same]); floored at 0. (Up to 60 x 6 = 360 observations, direction-matched.)
- P75 = numpy quantile 0.75 (linear) of those observations. Needs >= 40 sessions with bars in bucket b, else the rule
  is not applied (trade kept, counted as "not evaluable").
- F = target distance / P75. **Reject the signal when F > 1.5.** Otherwise normal.

## R02 efficiency regime
- Closes of the 25 completed 5m bars ending with the trigger bar: c[i-24] .. c[i] (24 changes = 2 hours).
- ER = |c[i] - c[i-24]| / sum_{j=i-23..i} |c[j] - c[j-1]| (0 when the denominator is 0). Net move = c[i] - c[i-24].
- **Reject the signal when ER > 0.55 AND sign(net move) is opposite to the trade direction.** Otherwise normal.
- Index-based on the continuous NQ1! 5m series (the LIT window 02:00-15:30 ET never spans the 17:00-18:00 break).

## How a rejection is applied (two modes, both reported; a CANDIDATE must pass in BOTH)
- **Mode A (engine reject, primary):** the rejected setup goes into the engine's research hook `skip_keys`
  ([day, trigger bar i, dir]); the day stays free, so a later setup that passes the rule can trade (what the live bot
  would do). Iterate run -> check every traded setup -> add failures -> re-run, until no traded setup fails (fixed point).
- **Mode B (pure skip):** the base trade is removed and nothing replaces it (conservative; as edge-context 2026-12-02).

## R03 sweep exhaustion (order flow), on the order-flow days only
- Data: branch `of-days` of the Olympus repo, `research/orderflow/real_days/<day>/NQ_bars5m.csv.gz` (53 UTC days
  2026-09-27 .. 2026-11-26; per 5m bar: buy / sell = aggressive volume by the quote rule from NinjaTrader ticks).
  Bars are matched to the LIT 5m bars by bar-open time (alignment of OHLC checked and reported).
- Sweep-direction aggressive volume a(bar) = `sell` for a long setup (a low was swept), `buy` for a short setup.
- Sweep window S = the L = min(3, ext_i - sweep_i + 1) bars ending with the extreme bar ext_i (sweep_i = first bar that
  breached a swept level). Confirmation window C = the L bars ending with the trigger bar i, never including ext_i or
  earlier (if i - ext_i < L, C = bars ext_i+1 .. i). Equal windows by construction except that case; per-bar means used.
- Condition 1 (heavy): mean a over S > P75 of a over every 5m bar whose open falls in the same 30-min ET bucket as
  ext_i, in the previous 20 order-flow sessions (minimum 10 prior order-flow sessions, else not evaluable).
- Condition 2 (reclaimed): the trigger bar's close is beyond the nearest swept level (direction space close > max swept
  level), i.e. every swept level is reclaimed by the CISD close.
- Condition 3 (fading): mean a over C <= 0.5 x mean a over S (a decline of >= 50%).
- **Rule R03: keep the LIT signal only when 1 AND 2 AND 3 hold; reject otherwise.** Entry / stop / target unchanged.
- Sample = the live LIT trades (and, Mode A, replacement trades) whose signal falls on an order-flow session with an
  evaluable condition 1. Reported: n, n with the pattern, $ and mean R of each group, trades removed and their $.
  Pre-declared: this sample is far too small for significance; R03 can only be REJECT (if the n >= 30 rule-applied
  gates fail) or KEEP TESTING / INSUFFICIENT DATA; never CANDIDATE on 53 days.

## Numbers reported (base vs filtered, per split)
trades, trades/week, win %, PF, net $, $/month, max DD $, stress net $, eval (Builder 50K two-week path, 2026 halves):
net $, pass % / fail % within 10 sessions (2 weeks), median sessions to pass; the LIT-size path's eval speed for all
splits (`rl.eval_speed`); trades removed (count, their $ at LIT size, winners / losers); replacement trades (Mode A);
for R01 also the D and F distributions of kept vs removed.

## Pass / fail bar (verdict per rule; R01 and R02 judged in Mode A AND Mode B)
1. net $ (LIT size, costs in) higher than base in **2026 H1 AND 2026 H2**, and stress net $ higher in both;
2. PF not lower than base in H1 and H2;
3. **2021-25 not hurt:** net $ >= base net $, and max DD not deeper than base by more than 10%;
4. trades/week stays within **2-4** in both 2026 halves;
5. eval two-week pass % not lower by more than 2 points and fail % not higher by more than 2 points in both halves;
6. significance: one-sided sign-flip permutation (10,000, seed 7) of the daily $ difference vs base over H2 + 2021-25
   (out-of-pick days), Mode A, Holm over the family {R01, R02}: adjusted p < 0.05.
- **CANDIDATE (owner yes needed)** = 1-6 all hold (in both modes for 1-5). A yes/no card for the owner, never a change by us.
- **KEEP TESTING** = 1-5 hold but 6 fails (paper forward only).
- **REJECT** = any of 1-5 fails. Logged in docs/TESTED_AND_REJECTED.md by the lead.
Family size: 2 tested rules (R01, R02) + 1 descriptive (R03). Nothing else is tried in this lane.

## Files
`research/aegis/regime/run_regime.py` (runner), `RESULTS.md`, `results.json`, `tools/web_public/aegis/data/regime.json`.
