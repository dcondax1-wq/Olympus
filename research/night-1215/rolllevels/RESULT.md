# Night 12-15 · Roll levels + contract management

Branch `night-1215-rolllevels` (commits `ba53ddea` roll-levels fix, `8f4e376a` contract management, + this file).
Paper only, nothing armed, no live config touched. This changes bot code (`engine/contracts.py` new, `engine/pcbars.py`,
`engine/live.py`), so the lead red-teams it before landing.

## Short answer

| What | Result |
|---|---|
| Are live LIT levels still mixed today? | **Yes, two ways.** (1) **Today** every level the PC uses (PDH/PDL, PWH/PWL, PMH/PML, gaps) sits **1.25 pts (5 ticks, $2.50 a micro) below** the backtest's prices. The 12-14 repair lifted the December bars by a hand-measured +275.50, but the history it merges them with was back-adjusted by the recorded +276.75. (2) **After the next data refresh** (once the TradingView file has bars from after the roll), the old repair lifts the file's *already-adjusted* bars a second time. November's high (PMH) comes out **226 pts too high**, a truly mixed window. |
| Fixed at the source | NinjaTrader's bars (the chart file, the bot's archive, the cloud's copy) get the roll step lifted **before** they meet the history, by the **recorded** gap in `data/<SYM>_rolls.json`. The old pass on the merged frame stays as a safety net and now finds nothing. |
| Contract management (lead's ASCENDANCY §12) | New `engine/contracts.py`. Contract names (`MNQ 03-27` ↔ `NQH27`), the quarterly cycle and expiries. The roll calendar is data (`data/NQ_rolls.json`, `ES_rolls.json`). `contract_at` / `label` name the contract each bar traded on. Back-adjustment is explicit and reversible: `to_raw` / `to_adjusted`, and each frame records its basis. `normalize` repairs a roll step left in a feed. `guard` checks whether a window is on one contract. |
| Guard + entry block | Every poll the bot checks the LIT window; `health["contract"]` holds the result and the LIT state holds `basis` (e.g. `NQH27`). A mixed window always logs **MIXED CONTRACTS**. With `"contract_guard": "block"` (start cfg or live_model.json) it also **blocks new entries** like DATA STALE until the window is clean; open trades are still managed. **The default is `"warn"` (log only)**, so nothing changes for trading until the owner/lead turns it on. |
| Every future roll is automatic | No hand-made table. The step window comes from the calendar: 9 days before the old contract's 3rd-Friday expiry to the day after. The gap comes from the rolls file. If a roll is not recorded yet, the carry estimate (price × carry_pct, about 10-20 pts close) covers it for a day or two until `data_pull` records the real gap. Also handled: a chart switched mid-week (step at a daily 18:00 open), and an archive that still holds the older roll (both lifted). **Mar→Jun 2027 simulated end to end through the bot, including the DST change: exact.** |
| ES | Same code. `ES_rolls.json`, MES chart; tested on 4 real ES rolls. |
| ATLAS | Reads exactly the frame LIT reads (`LiveBot._merged`), so it is covered. On the replay its 86-87 trades were identical mixed vs clean (it was not hurt in practice), and identical normalized vs clean. |
| Cloud monitor + fast-entry watcher | Both go through `LiveBot._merged`, so the same fix covers them. |
| Money effect | On 6 replayed weeks (33 LIT signals, 22 trades) the old code gave the **same entry times and sides**, but every price before the roll was 1.25 pts off: 62 signal / 44 trade price mismatches, now 0. The 226-pt PMH error did not flip a trade on this sample. Even so, a wrong monthly level is exactly what produced 12-13's "Friday's high taken, shorts only". |

## UPDATE 00:15 ET: red-team on the REAL data (the lead's question)

| What | Result |
|---|---|
| The real step on the PC | The pc branch's own data (PC bars to Mon 12-14) shows the weekend move at the roll was **+127.25 pts**. So NinjaTrader's raw step on the PC (Dec Friday close → March Sunday open) was **~404 pts**, not the ~300 the 12-13 repair assumed. |
| The PC tonight (old code b581a45) | Its repair accepts only 185-365 pts, so it **most likely never fired**. Replaying that code with the PC's files: every pre-roll bar is 276.75 low, PDH 26,527.5 (truth 26,804.25), and all of PDL/PWH/PWL/PMH/PML are 276.75 low. That is the original "Friday's high taken" bug, still live. Sent to the lead at 23:25 ET with a one-number hotfix (`ROLL_REPAIRS["NQ"]["tol"]` 90 → 140, tested: one basis, within 1.25 pts). ES is fine (raw step 79.75 sits inside 65±25). |
| pc HEAD without this branch | Same thing: no repair, all levels 276.75 low. |
| This branch before the fix | Also missed it: the 35% band reaches only 374, and the guard said "clean" (a false negative). |
| Fix (this branch, final) | `contracts.align`: each NinjaTrader trading day is compared with the back-adjusted history it overlaps; a day sitting a **recorded** roll gap below it (median within 4 pts) is lifted. This works whatever the weekend move was. The step rule (band widened to 50% of the gap) now only looks past the history's end, so it can never double-lift. The guard also checks day by day against the history: any day a roll-sized amount away is called mixed. |
| Real-data result | pc data + NinjaTrader on December before the step: **0.00 pts error** on both archive variants, guard clean. In the PC's current world (December history to 12-03, old calendar) this code gives one basis within 1.25 pts; after the 16:00 pull (March-anchored data) it is exact. |
| Trade-off | The 50% band also accepts a 140-415 pt weekend jump at a roll-window open **after** the history's end. With an already back-adjusted chart, that could lift up to about 1 day of bars until the nightly data catch-up covers that day; then the day check overrules it. The test fixtures moved from a 120-pt to a 60-pt "not a roll" step. |

## Proof (before → after)

`python -X utf8 research/night-1215/rolllevels/prove_mixed.py` replays the PC bot's own merge (TradingView export,
NinjaTrader archive, chart file, repair) on real NQ bars moved onto the December dates. The export is already on March,
as the repo's `data/NQ_5m.csv` is, up to Fri 12-11. NinjaTrader is still on December before the Sun 12-13 18:00 ET open.
The LIT window starts 10-24 (9,483 bars).

| Scenario | Before: worst level error | After |
|---|---|---|
| A. Today: export to Fri 12-11, archive since 10-19 | 1.25 pts (all 9,015 pre-roll bars at -1.25) | 0.00 |
| B. Today: export to Fri 12-11, archive since 11-20 | 1.25 pts | 0.00 |
| C. After the next data refresh: export to Mon 12-14 | **226.25 pts** (3 price levels in one window: 3,735 bars +275.5, 5,280 at -1.25) | 0.00 |

## Tests (final code)

| Suite | Before | After |
|---|---|---|
| tests.test_contracts (new) | - | **23/23** (incl. P: the REAL Dec roll data, 404-pt step). Raw↔adjusted round trip exact over the whole NQ + ES history. 16 NQ + 4 ES recorded rolls normalize back to the clean history to the tick. Every LIT market value (23,269 values: context, levels, per-bar arrays, candidates) and all 87 ATLAS trades match clean vs normalized. Mar→Jun 2027 through the bot: window, levels, LIT signals/trades and ATLAS trades = truth, basis NQM27. Unrepairable window + "block": entries blocked; with "warn" it only logs. |
| tests.test_roll_levels (new) | old code fails the R/F checks | **18/18** |
| tests.test_rollfix | 20/20 | 20/20 (now expects the recorded gap: +276.75 NQ, +63.75 ES) |
| test_roll / test_dec_roll / test_roll_dec_audit / test_nt_roll_guard | 23/43/24/10 | 23/23, 43/43, 24/24, 10/10 |
| test_no_yahoo / test_pc_bars / test_guards / test_faults | pass | 23/23, 75/75, 82/82, 34/34 |
| tests.test_lit_live (full) | 0 diffs (12-14 run) | **OK**: day-end 120/120 trades identical; intraday 9,941 polls, 0 differences (+29 on the known Good Friday 04-03); LiveBot entries 2/2, exits 2/2 |
| engine.ninjatrader --selftest | ok | ok |
| tests/smoke.py | 10/11 | 10/11. The red is `test_atlas_deep` d., which fails the same way without this branch (pre-existing, not touched). |

## Findings outside the fix (no action taken)

- **The research history has two June splices that look wrong.** At the Jun 2025 and Jun 2026 rolls (NQ and ES both;
  2026's gap came from `carry_model`, not a measured jump), the back-adjusted history still has a roll-sized weekend jump:
  +224 pts NQ / +43.75 ES on Sun 2026-06-14. The guard flags both. It could be a real weekend move, but more likely the
  recorded gap is about 220 pts off, which would shift every level before June 2026 in the research data. Worth a data
  check; a strategy-test question, not touched here.

## Risks / for the red-team

1. **PC levels move up 1.25 pts the moment this lands**, onto the backtest's basis. That is intended. Whether March's real
   Friday prices were +275.50 or +276.75 is within the day's spread noise; the backtest uses +276.75.
2. The carry estimate for an unrecorded roll can be 10-20 pts off for a day or two (versus 277 off before).
3. A mid-week daily-open step is now accepted: 15% tolerance, and only when there is no weekend candidate. Two candidates
   make it ambiguous, so nothing moves and the guard says mixed. With "block" on, that stops new entries until it is clean.
4. The guard's default is "warn". Turning on "block" is a live-behaviour switch for the owner/lead (live_model.json was
   not edited).
5. Display/audit tools that merge the raw archive themselves (`engine/fill_audit.py`, `engine/insight_api.py`,
   `tools/datacity/bars.py`, `engine/botctl.py`) still see the raw step. They make no trading decisions; next step: route
   them through `contracts.normalize`.
