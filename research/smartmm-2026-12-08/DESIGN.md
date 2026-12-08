# Smart money management for LIT + ATLAS on MFFU accounts (pre-registered 2026-12-08, paper research only)

Owner ask: "use the quant research to make the bots smarter". Entries, exits, regimes, news, ML, partials and trails were
tested to death (docs/TESTED_AND_REJECTED.md, 12-07 quant round, Atomic Edge rounds 1-2). The lever left: HOW MUCH each
existing trade risks, given the bot's own recent results and the account state. Same trades, same fills; only the size changes.
Nothing here touches live; no live_model*.json, engine/ code or data/ file is edited.

## Data and baseline (fixed before any variant run)
- Trades: `research/kit/golden/mc_trades_1207.csv.gz` (LIT 631 + ATLAS 1,288 backtest trades per 1 MNQ, 2021-10-19..2026-10-14,
  costs in: 1 tick a fill + $1.90/micro RT) and `mc_sessions_1207.csv.gz` (1,287 sessions). This is the exact source of
  research/handoff/2026-12-07/quant/FINAL_REPORT.md section 3.
- Baseline reproduced BEFORE this design was written: `kit.mc.combine_1207()` (seed 1, 1,000 paths) gives every number of
  FINAL_REPORT section 3 exactly (e.g. LIT 50K 2026H1 pass 95.7% / fail 2.5% / 13 days / $823 funded a month; ATLAS 25K
  2026H1 85.5 / 14.5 / 9 / $385; LIT+ATLAS 50K 2026H1 93.4 / 6.6 / 6 / $814).
- Baseline sizing = mc.py as is (eval room_f 0.4 of the room to the trailing floor, soft daily stop, 40 / 20 micro cap, base
  qty = the $800-risk backtest size; funded 60% room <= $1,500 a trade on the 50K, 40% on the 25K, payouts as in mc.py).
- Entry / exit times and target distance per trade (needed by V4 and V5 only) are joined from the replay units
  `research/runs/_cache/second_mix_units.pkl` (local cache, not in git) by (day, stop pts, $ result); LIT 631 / 631 match exactly
  (usd = pts x $2 - $1.90); ATLAS rows that do not match on $ fall back to (day, stop pts), then the nearest stop on that day.
  The match rate is reported. Target $ for 1 micro = target pts x $2 - $1.90 (exact for every TARGET exit in the cache).

## Portfolios (accounts) and splits
- A. LIT on Builder 50K ($91.80). Required splits: 2026 Jan-Jun (pick) AND 2026 Jul-Oct 16 (check). 2021-25 reported only.
- B. ATLAS on Builder 25K ($63 first, $43 reset). Required: 2026 Jan-Jun AND 2026 Jul-Oct 16 AND 2021-25.
- C. LIT + ATLAS on one Builder 50K. Required: all three (it carries ATLAS). Trades inside a day in entry-time order
  (control "C time-ordered"; the golden file lists LIT first, so the C baseline is re-run in time order and both are shown).
- Periods for the Monte Carlo: 2021-25 (2021-10-19..2025-12-31), 2026H1, 2026Jul-Oct16; 2021-24 and 2025 also shown for the
  reproduction. Same 5-day block paths for baseline and every variant (paired), seed 1, 1,000 eval paths of 120 sessions,
  1,000 funded paths of 126 sessions.

## Variants (6, parameters fixed here from common practice, not tuned; each run on every portfolio it applies to)
Shared definitions: R of a trade = its 1-micro $ result / its 1-micro stop-out $ ((stop pts x $2) + $1.90).
A LOSS = R < -0.25, a WIN = R > +0.25, in between = scratch (a breakeven exit is a scratch, not a loss).
"Half risk" = max(1, floor(q / 2)) micros, after every baseline cap (cannot go below 1 micro, so it is a no-op at 1 micro).
Bot history before a path: the bot's real trades before the first sampled session (from the full 2021-26 file), then the
path's own trades in path order; skipped trades still count (shadow), as a live bot keeps scoring trades it did not take.
- V1 equity-curve gate (per bot): skip a new trade while the sum of R of that bot's last 20 trades (incl. shadow trades) < 0;
  trade again when >= 0. (Note: a PF < 1 last-20 pause on ATLAS funded 25K members was rejected 2026-11-18; this is the
  whole-bot version on evals and both accounts, kept because the owner's lead asked for it explicitly.)
- V2 losing-streak cut (per bot): after 3 consecutive LOSSES (scratches do not break or extend the run), half risk until the
  bot's next WIN.
- V3 daily profit lock (account): no new entry that day once the day's closed P&L >= 40% of the MFFU soft daily limit
  ($400 on the 50K, $240 on the 25K). Chosen over "1.5R" because it is in $ and rule-native.
- V4 target-reach sizing (eval only, every bot): if one winner at today's size would take the balance past the eval target,
  size down to ceil(need / target $ per micro), need = target - (balance + today's P&L); never above today's size.
  (Live LIT already sizes by "one winner passes" in engine/sizing.py two_week_qty; mc.py does not. So V4 is partly a
  fidelity check: if it wins, the Monte Carlo baseline is what changes, not the live bot. Not eligible as a live card for LIT.)
- V5 cross-bot heat cap (C only): when one bot is already in a trade (entry <= this entry < its exit), the second entry takes
  half risk.
- V6 funded-only payout wait: on a funded account, once the balance is at or above the payout line (buffer + first-payout
  extra, and >= buffer + the minimum request), trade half risk until a payout is requested.
Total: V1-V4, V6 x A/B/C + V5 x C = 16 variant cells. All 16 count in Holm.

## Numbers reported per variant vs baseline
Stream (real day order, base size = qty_base, no account floor, each split): trades/week taken, PF, net $, $/month, max DD $.
V1, V2, V3, V5 act on the stream; V4 and V6 need an account state, so their stream = baseline (state it).
Monte Carlo: eval pass %, fail % (fail + stuck), median days to pass, $ per pass (50K $91.80 / pass%; 25K $63 + $43 x
(1 / pass - 1)), median eval-path max drawdown $ (end-of-day balance, peak to trough), funded $ a month paid, blown in 6 months %.

## Win rule (fixed now)
A cell is a WIN only if, on EVERY required split:
1. eval pass % >= baseline + 2.0 pts (materiality), OR |pass difference| < 1.0 pt and median days to pass >= 2 fewer;
2. not worse on drawdown: stream max DD <= 1.02 x baseline AND median MC eval max DD <= 1.02 x baseline;
3. and the cell's p-value survives Holm at 0.05 across all 16 cells. Cell p = the largest over its required splits of a
   one-sided exact McNemar test on the paired paths (variant passes / baseline does not vs the reverse); for a speed win,
   a one-sided Mann-Whitney on days to pass.
V6 (funded-only, cannot change eval pass) instead needs: funded $ a month paid higher on every required split, blown % not
higher by more than 1 pt, Holm p from a one-sided sign test on the paired paid-$ differences.
A win is only a yes/no card for the owner (live money is his call). Every loser gets one dated line in TESTED_AND_REJECTED.

## Honest limits (known before running)
- Paired McNemar p-values measure Monte Carlo noise around ONE history, not how lucky that history was; hence the +2-pt
  materiality floor and the both-splits rule.
- mc.py shortcuts stay (stop = worst case, open losses not checked against the floor, trailing high resets after payout,
  runs <= 5 days kept). Streak and equity-curve rules depend on run length; 5-day blocks shorten long losing runs, which
  understates what V1 / V2 can save in a long drawdown (and how long they would sit out). The stream numbers keep real runs.
- Bot P&L ends 2026-10-16.
