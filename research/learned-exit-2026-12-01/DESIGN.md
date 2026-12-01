# Learned exit (walk-forward model) for LIT and ATLAS: DESIGN
PRE-REGISTERED 2026-12-01, committed and pushed BEFORE any model or variant number was computed. Research only, paper.
Nothing live changes (no live_model*.json, second_model.json, sizing or engine edit).

## Why
Owner: "the bot needs to learn how to trade better, not me hand-closing." Every FIXED exit rule tested this week lost
(BE x6, fixed 2/2.5/3/4R, +1.5R lock, EMA20 exit after +2.5R, DOL targets, 17 night exit rules, ADR/VWAP/noon/14:00 cap;
docs/TESTED_AND_REJECTED.md, research/targets-owner-2026-12-01, research/dol-targets-2026-12-01,
research/night-2026-11-30/exits-*). Checked first: no LEARNED exit was ever tested (meta-labeling was for entry/size only:
meta-labeling.md 2026-10-23, edge-d-meta 2026-11-22). This study asks one new question: can a small model, trained only on
the past, tell from the state of an open trade when holding is worse than leaving now?

## Trades (entries never change)
Same live simulators and identity checks as research/targets-owner-2026-12-01: LIT = tools/lit_final live run re-walked by a
copy of tools/lit_edge.manage; ATLAS = ema_lon_vix (tools/second_ema), macd_sweep (tools/second_md, greedy max 1 a day),
sr_nyreclaim (tools/second_sr). Research copies carry ONE new hook (the learned exit); with the hook off they must equal
the live simulators on every trade (reported). All live management stays (BE, 15-minute checks, flat times, LIT weekly stop).
MACD max 1 trade a day -> an earlier exit cannot change which trades are taken (checked).

## Decision points (no look-ahead)
At the close of every 5m bar while the trade is still open after that bar's live checks (stop, target, BE, live cut, flat),
and only if the next bar is in the same session and the trade could still be exited there by the live code. 1m-executed
trades (LIT 2026, MACD) decide only on the 1m bar that closes a 5m bar. A learned exit fills at the NEXT bar's open with the
simulator's market-exit slippage (the same path as the live 15-minute cut).

## Features (all known at that 5m close; NQ1! 5m continuous series, data/NQ_5m.csv; signed by trade direction)
1 open R (close vs entry / risk); 2 best R so far (MFE); 3 5m bars in trade; 4 distance to the target in 5m ATR14;
5 EMA20 slope (3 bars, in ATR); 6 side of the 5m EMA20 (close - EMA20, in ATR); 7 momentum (close - close 3 bars ago, in
ATR); 8 VWAP side (close - CME-day VWAP from 18:00 ET, in ATR); 9 time of day (minutes ET); 10 ATR regime (ATR14 / mean
ATR14 of the prior 1,380 5m bars); 11 session (Asia / London 02:00-08:00 ET / NY 08:00+ ET, as a code and as dummies);
12 stop already at BE (0/1). ATLAS adds member (EMA / MACD / S/R dummies).

## Label
y = 1 if holding from here is worse than leaving now: final R (live management, after costs) < R of exiting at the next
bar's open (after the market-exit cost). Each trade's rows are weighted 1 / (its number of decision rows), so a long trade
counts as much as a short one.

## Models (small, interpretable, numpy only, fixed settings, no tuning)
- GBT: gradient-boosted trees, logistic loss, depth 3, 100 trees, learning rate 0.05, min 20 rows (weight) per leaf,
  32 quantile bins per feature.
- LOGIT: L2 logistic regression (lambda 1.0) on features standardized with the TRAINING rows' mean / std.
One model per bot: LIT alone; ATLAS pooled over its 3 members (member dummies).

## Walk-forward
For each calendar month M: train on every decision row of trades whose day < the first day of M; predict month M. Roll monthly.
Never train on the test month. Warm-up: a month gets a model only once the training set has >= 150 trades; before that the
exit is live (no change). Spans: PICK = 2026-01..06; CHECK = 2026-07..11-27 and 2021-25 (warm-up months = live).
The 2021-25 output is also walk-forward (each month predicted by a model of earlier months only).

## Policy and options
Exit at the next open at the FIRST decision point where the month's model gives P(hold worse) > threshold.
Thresholds 0.50 / 0.55 / 0.60 / 0.65 / 0.70 / 0.75 / 0.80. Options per bot = 2 models x 7 thresholds = 14.
Placebo (descriptive): the same GBT trained on labels shuffled within each training set, at the picked threshold.

## Costs (engine/costs.py, as the targets study)
ATLAS: $1.90 a micro, entry 12 ticks worse than the model, stop / market / learned exits 10 ticks worse, targets limits.
LIT: $1.90, +1 tick entry, +1 tick on every non-target exit (the learned exit included). Stress: +1 tick entry and exit.

## Numbers (per option and span)
Fixed size (ATLAS $500 a trade; LIT the live lit.qty_for size + weekly stop): trades/week, win %, PF, net $, $/month, max DD;
stress. ATLAS combined on the Builder 25K (tools/atlas.score): 2-week pass / fail+stuck %, median sessions to pass, funded 25K
% paid within 63 sessions, median sessions to the first payout, $ paid in 3 months. LIT on the Zlarior Builder 50K
(two_week room_f 0.4 to session 80, then safe_eval): eval-path net $, 2-week pass / fail %, median sessions to pass (2026).
Also: how often the model exits, average R given up vs saved, feature weights / split use of the last model.
Owner trades 11-30 / 12-01: simulated only if data/ has their bars (the targets study found bars end 2026-11-27 13:10 ET).

## Pick, statistics, PASS (fixed now: the owner's rule, as the targets study)
Per bot, PICK = the option with the highest Jan-Jun 2026 fixed-size net $ that beats live in Jan-Jun. None beats live -> NO.
p = one-sided paired sign-flip permutation (10,000, seed 7) on the daily $ difference vs live over CHECK sessions
(Jul-Nov 2026 + 2021-25); Holm over the 2 picks (LIT, ATLAS-all).
PASS needs ALL: fixed-size net above live in Jan-Jun AND Jul-Nov 2026, 2021-25 not below live; same under stress; Holm
p < 0.05; ATLAS: 25K 2-week pass not down > 2 points and fail+stuck not up > 2 points in either 2026 half; LIT: 50K
eval-path net above live in both 2026 halves and 2-week fail % not up; trades/week unchanged.
Gates met but Holm >= 0.05 -> WATCH. Otherwise NO. A PASS gives a yes/no card only; nothing goes live without the owner's yes.

## ADDENDUM v2 (written 2026-12-01 AFTER the v1 run, BEFORE any v2 number; pushed before v2 runs)
v1 result (to be reported in full, unchanged): no v1 option beats live in Jan-Jun for either bot -> v1 = NO. Diagnosis: the
label is lopsided (holding is worse on ~75% of weighted rows, because most trades end at the stop or BE), so P(hold worse)
sits above 0.5-0.8 almost everywhere, the policy leaves nearly every trade early and cuts the few far-target winners that
make all the money (LIT 2026 H1: 80 of 80 trades changed). A shuffled-label placebo does about as well as the real model.
v2 asks the right money question instead: the EXPECTED R of holding minus leaving now, not how OFTEN holding is worse.
Same trades, decision points, features, walk-forward, warm-up, costs, spans, pick rule, PASS rule as v1.
- Target: dR = final R - R of leaving now (after costs), winsorized at -10 / +10 R. Row weights as v1.
- EV-GBT: gradient-boosted regression trees, squared loss, depth 3, 100 trees, learning rate 0.05, min 20 rows per leaf,
  32 quantile bins. EV-LIN: weighted ridge regression (lambda 1.0) on standardized features.
- Policy: leave at the next open at the first decision point where the predicted dR < -m, m = 0 / 0.10 / 0.25 / 0.50 R.
- Also (added after seeing v1, flagged as such): the v1 classifiers at thresholds 0.85 / 0.90 / 0.95.
Options per bot v2 = 2 x 4 + 2 x 3 = 14. Pick per bot on Jan-Jun as v1. Holm over 4 picks (v1 LIT, v1 ATLAS, v2 LIT, v2 ATLAS;
a bot with no pick counts as p = 1). Placebo v2: EV-GBT on dR shuffled within each training set, at the pick's margin.
