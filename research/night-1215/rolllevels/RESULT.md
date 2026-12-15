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

## UPDATE 00:45 ET: red-team on the REAL data (with the lead)

| What | Result |
|---|---|
| How the PC really switched | Per `data/NQ_rolls.json` (Z26→H27: switch_t Fri 12-11 00:00 ET, gap +276.75, method nt_rollover_jump), NinjaTrader's bars switch **mid-session at Fri 00:00 ET, with no pause**. The PC's Friday RTH high (26,797) was already March. The weekend jump (+127.25) is the market's own move. **My 23:25 "404-pt step" correction was wrong (wrong step location) and was withdrawn.** |
| The PC tonight (b581a45, lead's replay) | PDH/PDL (Mon) and NWOG are right. PWH/PWL (Mon-Thu bars on December) and PMH/PML are 276.75 low, 650+ pts from price. The 12-13 repair cannot see a no-pause step. Lead's call: no PC action tonight. |
| Fix (this branch, final) | (1) `contracts.align`: NinjaTrader's bars are compared with the back-adjusted history it overlaps, **segment by segment: each trading day, split at every recorded switch_t** (so Thu 18:00 - Fri 00:00 is judged apart from the rest of Friday). A segment sitting a **recorded** gap below (median within 4 pts) is lifted. (2) The step rule now also knows the **recorded switch moment**: the first bar at or after switch_t, no pause needed, within 15% of the gap. Weekend 35% / daily-open 15% stay. It only looks past the history's end, so there is no double lift. (3) The guard checks the same segments against the history. |
| The 16:00 update's exact input | pc data to Mon 12-14 (March) + NinjaTrader on December before Fri 00:00: **every bar and every LIT value (~23,000 per run) for Tue 12-15 and Wed 12-16 = truth, 0.00 pts**, both archive lengths, guard clean (`tests/test_contracts` P1). Without a history to compare with, the switch-moment rule lifts it exactly (P2). |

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
| tests.test_contracts (new) | - | **22/22** (incl. P: the 16:00 update's exact input, recorded mid-session switch). Raw↔adjusted round trip exact over the whole NQ + ES history. 16 NQ + 4 ES recorded rolls normalize back to the clean history to the tick. Every LIT market value (23,269 values: context, levels, per-bar arrays, candidates) and all 87 ATLAS trades match clean vs normalized. Mar→Jun 2027 through the bot: window, levels, LIT signals/trades and ATLAS trades = truth, basis NQM27. Unrepairable window + "block": entries blocked; with "warn" it only logs. |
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
