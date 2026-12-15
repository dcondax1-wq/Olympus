# Night 12-15 · Roll levels: after the Dec->Mar roll, every LIT / ATLAS level on ONE contract

Branch `night-1215-rolllevels`. Paper only, nothing armed, no live config touched. Bot code change (engine/pcbars.py,
engine/live.py) for the lead to red-team and land.

## Short answer

| What | Result |
|---|---|
| Were live LIT levels still mixed today? | **Yes, two ways.** (1) Today every level the PC uses (PDH/PDL, PWH/PWL, PMH/PML, gaps) sits **1.25 pts = 5 ticks = $2.50 a micro** under the backtest's prices: the 12-14 repair lifted December bars by a hand-measured +275.50, the history it merges with was back-adjusted by the recorded +276.75. (2) **After the next data refresh** (the TradingView file gets bars after the roll) the old repair lifts the file's *already-adjusted* bars a second time: November's high (PMH) comes out **226 pts too high** - a truly mixed history. |
| Fixed at the source | NinjaTrader's bars (chart file, the bot's archive, the cloud's copy) get the roll step lifted **before** they meet the history, by the **recorded** gap in `data/NQ_rolls.json` / `ES_rolls.json`. The old pass on the merged frame stays as a safety net (it now finds nothing). |
| Automatic for every future roll (Mar->Jun ...) | Yes. No hand-made table needed: the roll window comes from the contract calendar (9 days before the old contract's 3rd-Friday expiry to the day after), the gap from the rolls file; a roll not recorded yet uses the carry estimate (price x carry_pct, ~10-15 pts close) until data_pull records it. A chart switched mid-week (step at a daily 18:00 open) is found too; an archive that still holds the older roll is lifted for both. |
| ATLAS | Same problem in principle (it reads exactly the frame LIT reads, `LiveBot._merged`), so the same fix covers it. On the replay its 86-87 entries were identical mixed vs clean (EMA/MACD/session rules barely see a step 3 days back), so it was not hurt in practice. |
| Cloud monitor + fast-entry watcher | Also go through `LiveBot._merged` -> fixed by the same change. |
| Money effect | On the replayed 6 weeks (33 LIT signals, 22 trades) the old code gave the **same entry times and sides**, but every pre-roll price 1.25 pts off. The 226-pt PMH error did not flip a trade on this sample, but a wrong monthly level is exactly what produced the 12-13 "Friday's high taken, shorts only" mistake. After the fix: 0 differences. |

## Proof (before -> after)

`python -X utf8 research/night-1215/rolllevels/prove_mixed.py` replays the PC bot's own merge (LiveBot._merged:
TradingView export + NinjaTrader archive + chart file + roll repair) on real NQ bars moved onto the December dates, with the
TradingView export already on March (as the repo's `data/NQ_5m.csv` is, to Fri 12-11) and NinjaTrader still on December
before the Sun 12-13 18:00 ET open. LIT window from 10-24, 9,483 bars, levels checked for 12-14 and 12-15.

| Scenario | Before: worst level error | After |
|---|---|---|
| A. Today: export to Fri 12-11, archive since 10-19 | 1.25 pts (all 9,015 pre-roll bars -1.25) | 0.00 |
| B. Today: export to Fri 12-11, archive since 11-20 | 1.25 pts | 0.00 |
| C. After the next data refresh: export to Mon 12-14 | **226.25 pts** (3,735 bars +275.5 too high, 5,280 at -1.25: three price levels in one window) | 0.00 |

LIT signals/trades vs the clean history: before 62 signal / 44 trade price mismatches (same times + sides), after 0.

## What changed

- `engine/pcbars.py`: `contract_code`, `rolls_file` (cached), `roll_spec` (the roll into a contract: recorded gap > the old
  hand-made Dec entry > carry estimate; window from the calendar), `roll_steps` (the roll into the chart's contract and
  the one before it), `roll_step` / `roll_repair` now generic (the old `table=` form kept for tests). Weekend step first
  (tolerance 35% of the gap), else exactly one daily-open step (15%); two candidates = ambiguous = nothing moves (fails closed).
- `engine/live.py`: `_chart_contract`, `_roll_fix`; the archive is repaired in `_hist_tail` and the fresh bars in
  `_merged` before `merge_basis`; the old final pass stays; the log line now says which gap was used ("recorded roll gap").
- Tests: new `tests/test_roll_levels.py` (18 checks: the three histories = the clean back-adjusted bars bar for bar,
  LIT levels + signals + trades = truth, ATLAS trades = truth, a Jun->Sep 2027 roll with no table entry recorded /
  estimated / no file, mid-week step, two rolls in one archive, window edges), added to `run_area nq`.
  `tests/test_rollfix.py` now expects the recorded gap (+276.75 NQ, +63.75 ES) instead of 275.50 / 65.00 and its harness
  gets the rolls files the real PC has.

## Tests

| Suite | Before | After |
|---|---|---|
| tests.test_rollfix | 20/20 | 20/20 (now on the recorded gap) |
| tests.test_roll_levels (new) | - (old code: fails R/F checks) | 18/18 |
| tests.test_lit_live (full) | see below | see below |
| engine.ninjatrader --selftest | ok | ok |
| roll suites (test_roll, test_dec_roll, test_roll_dec_audit, test_nt_roll_guard), no_yahoo, pc_bars, smoke | see below | see below |

TESTS_PLACEHOLDER

## Risks / for the red-team

1. **Levels move up 1.25 pts on the PC the moment this lands** (now the backtest's basis). Intended; it is the backtest's.
   Whether March's "real" Friday prices were +275.50 or +276.75 is within the day's spread noise; the backtest is +276.75.
2. The carry estimate for an unrecorded roll can be ~10-20 pts off for a day or two (better than 277 off). data_pull
   records the real gap from the PC's bars; the PC picks it up on its next auto-update.
3. A mid-week daily-open step is now accepted (15% tolerance, only when no weekend candidate exists). A real ~1% gap at a
   daily open inside the 10-day roll window, while the chart has a roll step of its own, would make it ambiguous ->
   nothing moves (as before), never a wrong lift.
4. Display/audit tools that merge the raw archive themselves (engine/fill_audit.py, engine/insight_api.py,
   tools/datacity/bars.py, engine/botctl.py) still see the raw step; they make no trading decisions. Not touched tonight.
