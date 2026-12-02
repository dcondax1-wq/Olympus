# Context edge for LIT + ATLAS: pre-registered design (2026-12-02, hub `edge`)

PAPER RESEARCH ONLY. Nothing live changes. Written and pushed BEFORE any number of this study is run.

## Question
Does "understanding the market" before a trade (context known at the entry) turn into $ for the live bots, as a SKIP or a
SIZE rule on the trades they already take? Or not?

## Already rejected (do not redo; this design avoids them)
Day-type classifier + routing (11-26), setup grade A/B/C (11-18), meta-label size on LIT (edge D 11-22, 16 size rules; and
meta-labeling 10-23), regime sizing by VIX/GEX/VXN buckets (11-17), regime guard rounds 1-3, VIX < 15 skip, high-VIX downtrend,
E-LIT structural skips (target > k VIX moves, range so far, opposing level), careful-human checklist (11-18), 72 bias gates +
weekly bias (confluence sweep), ES-vs-NQ strength (S2 edge), target reachability (S2 lead), order-flow filters (0/22), DOL
targets/exits, learned exits, LIT Asia, fleet cap, second position.
What is NEW here: (a) one walk-forward P(win) model with PRE-SESSION context only, used as a bottom-quartile SKIP and as a
x0.5 / x1.25 size on BOTH bots (ATLAS never had a model filter); (b) a two-part higher-timeframe bias (prior day close
location + overnight inventory) as agreement; (c) DIRECTIONAL expected-range room from the session extreme vs the planned
target (not tested before: reachability used ATR x sqrt(time); range-so-far was a non-directional warning).

## Trades (identity-checked replays, unchanged entries / stops / targets / exits)
- LIT: `research/dol-targets-2026-12-01/lit_run.py` live path (0 mismatches vs `lit_final`), LIT size, costs (+1 tick entry,
  +1 tick non-target exit, $0.50/micro), stress (+1 tick more each side). 50K eval path two_week room_f 0.4 (`lit_edge.eval_path`).
- ATLAS: `research/dol-targets-2026-12-01/atlas_run.py` live members EMA + MACD + S/R (0 mismatches), $500 a trade, $1.90 RT,
  entry 12 ticks / stop exits 10 ticks; stress +2 ticks. Builder 25K combined path (`tools/atlas.score`: 2-week pass / fail).
- Spans: PICK Jan-Jun 2026; CHECK Jul-Nov 2026 (data end 2026-11-27) and 2021-25.

## Context facts (all known at the entry; daily facts from sessions strictly before the trade's session)
1. entry window: London (00:00-07:59 ET) / NY AM (08:00-11:59) / PM (12:00-16:00) (2 dummies)
2. ATR regime: log(ATR14 / median ATR14 of the prior 100 sessions), ATR from NQ1! daily bars (CME session)
3. overnight range so far: (high - low from the 18:00 open to the last closed 5m bar before entry) / ATR14
4. move since 18:00 open to entry, / ATR14, signed with the trade direction
5. distance to the nearest prior-day high/low ahead in the trade direction, / ATR14, capped at 2 (2 if none ahead)
6. VIX: log(prior VIX close)
7. Tier-1 event day (FOMC decision, CPI, PPI, NFP from `data/news/events.csv`) 0/1
8. Monday 0/1, Friday 0/1
9. HTF bias score signed with the trade (rule b below), -2..+2
10. room ratio: log(clip(directional room / target distance, 0.1, 10)) (rule c below)
ES-NQ divergence is DROPPED before the run: ES 5m/1d exists only from 2025-04, so 2021-25 cannot be tested.

## Model (rule a)
L2 logistic (numpy, features standardized on the training set, lambda 1.0), label = trade R > 0.25 after costs (a real win, not BE).
Refit on the 1st of each calendar month on all earlier trades OF THAT BOT whose session ended before the month (walk-forward,
no look-ahead). No action until 80 training trades exist (those trades keep size 1). Cuts: the 25th / 75th percentile of the
in-sample fitted P on the training set at that refit.

## HTF bias (rule b)
cl = prior session close location in its full high-low: +1 if >= 0.7, -1 if <= 0.3, else 0. inv = (price at min(entry, 09:30
open) - prior 16:00 close) / ATR14: +1 if > +0.25, -1 if < -0.25, else 0. score = (cl + inv) x trade direction.

## Expected-range room (rule c)
Session = from the 18:00 open. Long room = (session low so far + ATR14) - entry; short room = entry - (session high so far - ATR14).
Target distance = |planned target - entry| in points.

## The family (12 rules, Holm over all 12)
| id | bot | rule |
|---|---|---|
| L-Q1 / A-Q1 | LIT / ATLAS | SKIP when P(win) < the 25th pct cut |
| L-Q2 / A-Q2 | LIT / ATLAS | SIZE x0.5 below the 25th pct, x1.25 above the 75th |
| L-B1 / A-B1 | LIT / ATLAS | SKIP when bias score = -2 (both parts against) |
| L-B2 / A-B2 | LIT / ATLAS | SIZE x0.5 when score <= -1, x1.25 when score = +2 |
| L-R1 / A-R1 | LIT / ATLAS | SKIP when room < target distance |
| L-R2 / A-R2 | LIT / ATLAS | SIZE x0.5 when room < target distance |
SKIP = the trade is not taken and nothing replaces it (conservative; earlier tests show later setups rarely replace).
Size on LIT uses the engine's tilt m (`lit_size` caps a size-up at <= $990 risk; the eval path applies idm_m before the live
caps). On ATLAS $500 x m; on the 25K path q' = floor(q x m) (min 1 for x0.5), max 40.

## Numbers reported per rule vs live (same table)
trades/week, PF, net $, $/month, max DD $, stress net, 50K eval (LIT) / 25K eval (ATLAS) 2-week pass / fail %, p.
p = one-sided sign-flip permutation (10,000) of the daily $ difference vs live over Jul-Nov 2026 + 2021-25; Holm over the 12.

## PASS (all must hold)
net $ better than live in Jan-Jun AND Jul-Nov 2026 (and stress both); 2021-25 not worse; trades/week >= 2 in both 2026 halves
for LIT (the 2-4 rule; ATLAS combined stays >= 2); eval 2-week pass not lower by > 2 pts and fail not higher by > 2 pts;
Holm p < 0.05. Gates met but Holm >= 0.05 = WATCH (paper only). Anything else = NO. A PASS is a yes/no card for the owner,
never a change by us.

## Calibration report (for the hub, whatever the verdict)
OOS (walk-forward) AUC, Brier vs the base-rate Brier, and hit rate per P tercile, per bot, 2022-2026.
