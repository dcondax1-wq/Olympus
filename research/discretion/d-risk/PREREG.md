# d-risk: pro risk + trade-management habits on our real trade streams (PRE-REGISTERED, committed before any rule result)

Night-1223 discretion wave, lane d-risk. Owner 12-22 22:20 ET: "like these traders that are making a lot of money, and less like a
retail trader." RESEARCH ONLY: no engine/, live_model*.json, server.py, sw.js, dashboard or APPS edit; never arm, never orders.
Owner-approved live sizing (eval two_week room_f 0.4 to session 80, ATLAS x0.5 in the Builder evals) is the reference and is NOT
changed by this file. A rule that passes becomes a yes/no card for the owner, never a live change.

## Checked first ("Tested and rejected" / earlier lanes, so this is not a re-run)
- wave1211 eval-speed E7 (anti-martingale double after a win) and E1-E10 room fractions: sizing *level*, not these habits.
- smartmm 12-08 (size rules on streams) and BLITZ streak size: in-day size changes on other streams / older book.
- tools/lit_losses.py `rules()` tested LIT-only streak / week-stop rules on 2026 (the live LIT has wk_stop + monday from that).
- LIT `be_r` 2R vs 1R (lit_losses variants): live keeps BE at 1R. Partial exits were never run through the MFFU accounts.
- atlassize 12-22: ATLAS eval x0.5 / 0.75 / 1.0 (account size factor), the harness reused here.
New here: the 9 pro habits below, each through the MFFU account rules, both bots together, 2026 halves AND 2021-25.

## Trades (fixed now; engine READ ONLY)
- `regen.py` = the live-param twins of tools/livegap.py (`lit_twin`: lit.run_x on live_model.json lit; `atlas_twin`: engine/second.run,
  members EMA / MACD / SR, one-position rule) re-run from 2021-10-18 to the newest bar (2026-12-22), with entry/exit time, stop,
  target kept. Futures only (data/NQ_5m.csv 2021-10 -> now, data/NQ_1m.csv 2025-12-28 -> now; CME NQ1! + PC NinjaTrader bars).
- Costs (as the kit): LIT $ per micro = pts x $2 - $1.90 (pts carry 1-tick fills); ATLAS $ = net R x stop x $2.
- Sanity check reported (not a gate): regenerated stream vs the 12-07 golden book + twins (trades, net R per year).
- data/lit_journal.jsonl (120 backtest rows with MFE): cross-check of my 1R-touch flag on LIT (agreement %), reported.
- Leaderboard near-misses (research/foundry): used ONLY if a per-trade stream is stored; else stated "not available".

## Accounts + engine (fixed; reused from research/atlassize/run.py, not re-tuned)
- MFFU numbers = research/wave1211/eval-speed/evalspeed.py ACCTS (= research/lit/mffu_rules.json): Builder 50K (target $3,000,
  EOD trailing $2,000 locking at +$100, $1,000 soft daily, 40 micros), Builder 25K ($1,500 / $1,000 / $600 / 20), Rapid EOD 25K
  ($1,500 / $1,000 / $500 / 20, 30% best-day consistency + 4 days to pass, 90% split). Funded: today's funded rules (buffer, first
  payout at MFFU's minimum, then the max request, best day <= 50% of the cycle, Builders close after payout 4). Owner prices
  $91.80 / $63 first + $43 rebuy / $97.20.
- Accounts run: B50 = Builder 50K combo (LIT + ATLAS, ATLAS x0.5 in eval); B25 = Builder 25K combo (same); R25 = Rapid EOD 25K
  (LIT E0 + ATLAS lane min($250, 30% room, day left)). Live sizing on top (E0 two_week room_f 0.4, base-qty cap, one-winner size-down).
- In a session the trades run in entry-time order (both bots).
- Monte Carlo: 5-session block bootstrap, 2,000 paths, seed 23, common random numbers across rules; fresh eval; eval horizon 60
  sessions; account slot 126 sessions (6 months): eval -> 5 sessions wait -> funded -> payouts / lost -> rebuy at the owner's price.

## Splits
2026H1 = Jan 1-Jun 30 | 2026H2 = Jul 1-Dec 22 | 2021-25 = Oct 18 2021-Dec 31 2025.

## The rules (each one alone vs LIVE; R = the trade's realized $ / its 1-micro stop $; "win" = R > +0.05, "loss" = R < -0.05)
| id | rule | exact definition |
|---|---|---|
| LIVE | today | every trade the twins take, live sizing, one target (VIX band, banked at 8R), LIT BE at 1R, ATLAS member exits |
| DL1 | daily loss stop 1R | no new trade today once the sum of today's taken trades' R <= -1.0 |
| DL2 | daily loss stop 2R | same at <= -2.0 |
| MX1 | max 1 trade a day | both bots together, the first by entry time |
| MX2 | max 2 trades a day | both bots together |
| WIN1 | stop after the first win | no new trade today after a win |
| HALF | half size after 2 losses | after 2 losses in a row (across days, both bots) the size multiplier is 0.5 until the next win, then 1.0 |
| APLUS | size up only on A+ | multiplier 1.5 on A+ trades, 1.0 otherwise. A+ (fixed now, daily bias): dir x (prior NQ daily close - prior daily open) > 0 AND dir x (entry - prior daily close) > 0 (data/NQ_1d.csv) |
| SCALE | scale out half at 1R + BE | half the size banks +1R (1-tick slip + its commission share) the first time price trades 1R in favour; the stop on the rest moves to entry; the rest keeps the trade's own target / exit, unless price comes back to entry after the 1R touch and before the recorded exit, then it is out at entry (-1 tick). Fractional halves allowed (states the 1-micro case optimistically) |
| TIME | time stop 60 min | 60 minutes after entry, a trade still open that has not yet traded +1R is closed at that bar's close (-1 tick) |
| VOL | volatility-scaled size | multiplier = clip(median VIX close of the prior <= 252 sessions / prior VIX close, 0.5, 1.5); size still follows the stop |
Multipliers scale the risk $ the live sizing asks for; account caps (micros, daily, room) still bind; min 1 micro.
Path rules use 1m bars where they exist (2026), 5m before; inside one bar the stop / entry is assumed hit before 1R (conservative).

## Reported per rule x account x split (every row shown)
Historical walk (sessions in order, rebuy on fail / loss): trades/week, PF, net $, $/month (after the split and every fee), max DD $.
Monte Carlo: eval pass % within 60 sessions, median sessions to pass, odds of blowing the account (first eval fails within 60
sessions, %; and funded accounts lost per slot), $ to first payout (median sessions to the first payout, and its $), payout $/month
(slot, net of fees).

## Decision rule (fixed now)
A rule "beats live" on an account only if: slot payout $/month > LIVE in 2026H1 AND 2026H2 AND 2021-25 (paired path difference,
Holm p < 0.05 over 10 rules x 3 accounts = 30 tests), AND eval-blow odds not more than 3 points above LIVE in any split, AND
eval pass % not more than 3 points below LIVE in any split. The task's "BOTH splits" = 2026 (both halves) and 2021-25.
Otherwise: live stays, no card. One card per surviving rule (yes/no), never a live change from this lane.

## Not modelled (stated)
Intraday open-loss path inside a trade (EOD floor counts open losses live); cross-account no-hedge skips; 7-day inactivity
(keep-alive covers it); the 01-05 trading pause (every row assumes both bots trade); queue / partial-fill risk of the 1R limit.

## Addendum A (before any rule result; data choices found while building the streams)
1. ATLAS before 2026-10-14: `engine/second.run` from regen.py only reaches 2026-10-26 (31 trades). The full ATLAS book is
   `tools/atlas_fills.units()` (= tools/atlas_more live units, the same 1,288 trades as the 12-07 golden book, with per-minute
   paths), + the regen.py second.run twin from 2026-10-26; ATLAS 2026-10-14..10-25 left out (no sizable record; as atlasmore).
   LIT = regen.py lit.run_x on live_model.json lit, 2021-10-19 -> 2026-12-21 (656 trades, carries the engine's own MFE).
2. LIVE includes LIT's live weekly stop (live_model.json lit wk_stop [2, 0.5]: after 2 LIT STOP exits in the week, LIT at x0.5
   for the rest of it); week = ISO week in the walk, a 5-session block in the Monte Carlo. Every rule runs on top of it.
3. SCALE on LIT: the live LIT already moves the stop of the whole trade to entry + 1.25 pts at 1R, so the rest keeps its recorded
   exit; only the banked half changes. ATLAS: the generic replay above.
4. ATLAS entry price for the A+ / replay = the per-minute path's open minus its open profit (tools/atlas_more's own formula).
