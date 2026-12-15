# night-1215-payday: money bookkeeping that went stale (2026-12-15)

Branch `night-1215-payday`. Paper only: nothing armed, no orders, no live_model*.json, nothing under tools/web_public/ edited
by hand (only the data files the payday exporter itself writes).

## What changed

| What | Before | Now |
|---|---|---|
| Payday forecast (first-payout dates) | hand-typed board of **Dec 7**, last run Dec 7; truth_check's 8-day alarm fires ~Dec 15-16 | `python tools/money/payday_plan.py --asof live` reads tonight's board (PC post) and runs 1,000 paths in **~1 min**; new nightly step `payday` in `tools/learn_night.py` runs it + `tools/nqdash_export.py` every night |
| Rapid EOD 25K #2 in the forecast | missing | its own seat **R2** (the Money Plan page already lists R2 in its order) |
| `python tools/board.py read` | Zlarior + ATLAS with numbers, 25K #2 blank, Rapid EOD 25K "PLAN ONLY", Rapid #2 absent | **all 5 PC accounts** with balance / room / $ to pass from the PC post (trimmed posts carry them in the "nt" + "mf" + "pr" blocks; the board never read those) |
| truth_check truth table | 25K #2, Rapid, Rapid #2: room "-", to pass "-" | room + $ to pass from the post's "pr" block |
| nq/news_week.json | 10 days old (alarm) | rewritten every night by the same step (nqdash_export writes it) |

Tonight's board (PC post Dec 14 22:21 ET): Zlarior 50K $51,565 ($1,486 room, $1,435 to pass) | ATLAS 25K funded $635 from $0
($752 room, $715 to the first $250 payout) | Zlarior 25K #2 $25,454 ($573 room, $1,046 to pass) | Rapid EOD 25K $25,256
($870 room, $1,244 to pass) | Rapid EOD 25K #2 $24,892 ($872 room, $1,608 to pass).

Tonight's forecast (2026 Jul-Oct-like market, median first payout, ESTIMATE): ATLAS **Jan 6** (~$795 to you; 42% by Dec 31,
69% by Jan 15) | Zlarior 50K Feb 18 (~$1,600) | Rapid EOD 25K and #2 Mar 1 (~$707 each) | 25K #2 Mar 10 (~$800).
Caveat (written in the file's note): the 25K #2 and both Rapids start from their session count / $25,000 (the sim takes no
balance for them), so their dates run a little late and R2 = R25 exactly.

## Part 2 (lead 12-15 03:33): trades.json money by strategy

| What | Before | Now |
|---|---|---|
| "bot" of a real fill | the ACCOUNT's bot: ATLAS signals on the Zlarior accounts summed as LIT ("LIT -$1,760" = paper -$1,538 + real -$222) | the STRATEGY that fired it (ATLAS member copied); the account stays in ak / an, accts[].bot keeps the account's own bot |
| Paper rows | 3, one (Oct 28 03:43) the paper twin of the real fill | 2; the twin of a real fill is dropped; paper is never money |
| Real money summary | none | trades.json "money": src=live only, by strategy and by account |
| truth_check | only "last trade missing" | per eval account: PC balance - start vs the file's real trades; > $50 = warn with the $ gap |

Real money in the file now (booked $, live only): **LIT signals -$992 (4 fills)**, **ATLAS signals +$2,800 (20 fills)**: ATLAS funded
+$1,895, ATLAS on the Zlarior accounts +$770 (50K +$679, 25K #2 +$91), Rapids +$135. Zlarior 50K = -$100 (LIT -$779, ATLAS +$679).
(The lead's "+$2,030 ATLAS funded" did not reproduce: the file's ATLAS funded 25K rows add to +$1,894.79.)

truth_check now flags the missing trades with $: **Zlarior 50K balance +$1,565 vs the file's -$100 = $1,665 missing**; **Zlarior 25K #2
+$454 vs -$122 = $576 missing**. Rapid EOD 25K (+$256 vs +$236) and #2 (-$108 vs -$101) are within $50. The missing rows (Nov 30 +
Dec 1 on the 50K per execlab) can't be rebuilt in the cloud: the PC's day folders (data branch / pc-data) are not here.

Commission: the engine books MFFU's $1.90 (engine/sizing.LIVE_COMM). Only the two LIT stop exits (Oct 28, Dec 3) show $2.40 a
micro, so the difference is about $2 in total. Every booked $ is the model's exit, copied across accounts. Not "fixed" by a guess.
The per-account truth is the balance, now compared by truth_check.

## Files
- `tools/money/payday_plan.py`: `--asof live` (live_state / apply_live / start_day / sessions_between / board_now); plan-only
  nights keep the last full run's lever rows.
- `tools/learn_night.py`: step `payday` (limit 900 s, `--skip payday`).
- `tools/nqdash_export.py`: copies R2.
- `tools/board.py`: `trimmed_accounts()` + `plan_of()` (lane name -> MFFU plan); NinjaTrader account numbers never leave it.
- `tools/truth_check.py`: `pr_row()` fills room / to pass for the trimmed post's eval lanes.
- Data refreshed by the tool: `research/lab/payday_plan.json`, `tools/web_public/business/payday.json` (date 2026-12-15),
  `tools/web_public/nq/news_week.json`, `tools/web_public/nq/markets_daily.json`.
- Part 2: `tools/trading_export.py` (strategy_of, money, scrub), `tools/truth_check.py` (LEDGER_GAP_USD), refreshed trades.json;
  tests updated: test_trading_page (compares the scrubbed build, 55/55), test_pillars (paper rows 3 -> 2; its other 5 reds are base).
- Tests: new `tests/test_payday_night.py` (30/30, areas money + board), `tests/test_learn_night.py` updated for the step (64/64).

## Tests
- `tests/test_payday_night` 22/22, `test_learn_night` 64/64, `test_zeus_hub` 36/36, `test_owner_manual` 19/19, `test_payout_minfirst` pass.
- smoke 10/11: `test_atlas_deep` fails the same with my changes stashed (pre-existing).
- board area: the reds (board STATE.md line, payout_coach, decide, nav_pages, truth_check node import, live_link no fastapi) all fail
  the same on the base commit. 50 suites that read accounts.json: identical results with and without this branch.

## Risks / for the lead
1. **numba**: the forecast imports `tools/blitz25k_lib` (numba), which is not in requirements(-cloud).txt. This container needed
   `pip install numba`. Without it the nightly step fails softly and the payday alarm comes back in ~8 days.
2. **accounts.json not changed on purpose**: adding a Rapid EOD 25K #2 row ripples into ~10 page/fixture tests (business_pages,
   mffu_center, feeds_accounts, nq_live, world_build + the shipped world.json) while the pages are being restyled tonight. The board
   lists it anyway ("PC account, not in accounts.json yet"). Add the row after the restyle lands, with those tests.
3. **$97.20 too much spent on the money pages**: `tools/web_public/nq/roi_ledger.json` and `tools/roi_build.py` SPENT list a
   "Rapid EOD 25K #3 bought 2026-12-03, $97.20", but the owner said 2026-12-07 "No, not bought" (truth_check NOT_BOUGHT), and the
   PC reports 5 accounts. Spent shows $489-$509; it should be $392-$412 (5 accounts held, not 6). Fix = drop rapid3 from the ledger +
   SPENT and update test_roi_ledger / test_evalroi / test_dash_accounts' "$489-$509". Not done here (web_public is off-limits tonight).
4. The trimmed post gives whole dollars from NinjaTrader (cards keep cents where they exist).
