# Patch for `pc`: commit 4c869b3a2 (4 files)

`git cherry-pick 4c869b3a2` applies cleanly on `pc` at a53865d6e. Nothing was pushed to `pc`. Research and wording only: no strategy, sizing or bot file.

| File | Change |
|---|---|
| `tools/quant/harness.py` | `_simulate_on()` (used by `simulate_1m`): an exit time after an early close is now out at that day's last close, not at the 18:00 reopening. New `simulate_5m()`: the same fix on 5-minute bars |
| `tools/livegap.py`, `tools/livegap_daily.py` | Says that a plus on MISSED = money saved. Same keys and numbers |
| `tests/test_quant_markets.py` | Half-day test. It fails on the old code |

## Two things left out
**1. `simulate()` itself (`harness.py:246`) is not changed.** Seven of the 8 frozen forward paper logs store a fingerprint of its source and stop when it changes. Tested: with the edit 7 stop, with this patch all 8 pass.
Their own rule says never to renew the fingerprint. So new 5-minute work with an exit time must call `simulate_5m()`.
`verdict()` and `placebo()` still use the old exit. The frozen logs also keep it: once Dec 24 2026 (half day) is in the data, a trade held past the close that day is priced at the 18:00 reopening.

**2. `engine/data.py` (raw 1-minute rows over good ones) is held back**, as `data_optional.patch`.
Live LIT and ATLAS decisions never reach that loader: with it broken on purpose, 32 live calls on 8 days gave the same answers.
The bot's server does use it for the replay, the after-trade review, the trade chart and the backtest page, so the change could alter what the running bot loads.

## Before and after
| Check | Result |
|---|---|
| LIT, live settings, 2021-26 | 657 trades, identical |
| ATLAS twin on our 2026 bars (Oct 26 - Dec 22) | 31 trades, identical |
| Whole live-against-backtest audit file | identical |
| Files of this patch loaded by the engine | none |
| Live loop (`test_lit_live`) | OK, 120 of 120 trades identical, 0 errors |
| `test_prefix_invariance`, `test_foundry`, `test_foundry_forward`, `test_foundry_forward2`, `test_quant_markets` (ATLAS ES port included), `test_quant_events`, `test_quant_money_plan`, `test_quant_terminal`, `test_research_kit`, `test_w26_placebo`, `test_livegap_daily`, `test_leak_ledger`, `test_leak_card`, `test_ledgerfix`, `test_rapid_slots_e6` | pass |
| `test_f7_paper` | 16 of 19. **The same 3 fail without the patch**: the test expects Dec 21 bars to be missing, and they have arrived since |

## Stored results that used an exit time on a half day
249 stored trade files read, 61 are touched (308 rows, 47 half days). **No pass or fail changes**, in the stored files or in the full reruns.

"Exit only" re-prices the stored rows. "Full rerun" also counts trades the late exit had blocked, in tests that hold one position at a time.

| Study | Files / rows | Biggest move, exit only | Biggest move, full rerun |
|---|---|---|---|
| foundry/s-dailyrev | 15 / 85 | -$76 | **+$1,326** (D4: +$9,393 to +$10,718; Jul-Dec 2026 goes from -$910 to +$136) |
| foundry/s-raschke | 13 / 47 | **-$1,219** (F1: +$1,857 to +$638) | the same |
| foundry/s-volume | 3 / 10 | -$102 | **+$1,134** (a variant without a stored trade file) |
| foundry/s-overnight | 13 / 78 | -$241 | +$322 (1-minute variant) |
| foundry/s-combo | 1 / 4 | -$307 of $62,369 | the same 4 rows |
| foundry/s-london | 2 / 2 | +$121 | +$217 |
| quant/study1221 | 3 / 26 | -$194 | the same |
| foundry/xmarket | none stored | | -$116 |
| foundry/s-ml | 4 / 28 | -$84 | -$87 |
| quant/beyond1221 and `forward/fear_calendar.py` | 7 / 28 | -$74 of $13,574 | the same |

- **Exit time used, nothing moves:** foundry calendar, s-calendar2, s-events, s-leadlag, s-momentum, s-tod, s-volbreak, auction, s-atlasx; flowbase/k-options; quant/f7_vix9d; night-1215/edgescan; `tools/f7_paper.py`.
  In some of them the random luck draws move a little, so a luck score could shift slightly. None was near a pass.
- **LIT and ATLAS in foundry/s-live-cg1:** the published luck scores (LIT 0.254 / 0.070, ATLAS 0.010 / 0.005) do not use an exit time, so they stand. Only the second version does: LIT -$241 of $6,251, ATLAS +$14 of $20,783.
- `foundry/s-regime/member_trades.csv` has 4 such rows copied from other studies.
- **Not rerun:** foundry/s-book (its input list has changed since; its stored file has no exit reason) and the frozen forward logs (no half-day trade in them yet).
- **Same flaw, not patched, old copies:** `research/handoff/2026-12-07/quant/harness.py`, `research/night-1215/edgescan/harness.py`, `research/kit/sim.py`.
- Files: `halfday.md` (every stored file), `halfday.json`, `halfday_reruns.json`, `halfday_recorder.txt` (how the reruns were made).

## For the owner: the VIX target (`engine/lit.py:272`), not touched
The target is a percent of a back-adjusted price that is too high in old years. With true prices, at 1 MNQ and 4 ticks in / 2 out:

| | Today's rule | True prices | Difference |
|---|---|---|---|
| 2021-25 | -$191 | -$1,021 | -$830 |
| Jan-Jun 2026 | +$3,895 | +$4,512 | +$617 |
| Jul-Dec 2026 | +$1,739 | +$1,700 | -$39 |

It changes a live strategy, so it is his yes or no. The live effect today is small (the price is about 2% too high in 2026), and there is no proof of a gain: one half better, one half slightly worse. My advice is to leave the live rule alone and
remember that the 2021-25 number is about $830 too kind.
