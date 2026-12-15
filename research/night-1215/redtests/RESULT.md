# Red tests: night 2026-12-15 (branch night-1215-redtests)

Lane: get the suite green again. Smoke was 10/11 (atlas_deep), the trading area 9/15 suites. Each failure below has its root cause,
what was fixed, and before/after. Nothing live was touched: no live_model*.json, no live config, no order code path.

## Summary

| # | Suite / check | What it really was | Fix | Before -> after |
|---|---|---|---|---|
| 1 | `tests.test_atlas_deep` d (`last_bullet 0.8`) | **Research bug** in `tools/atlas_deep.py`: the "last bullet" (1 micro on a low room) fired on ANY 0-micro answer, including "eval target already reached today". The engine (`engine/account_b.last_bullet`) was already right: it only fires on the room-share 0 (fixed there 2026-11-15, the research copy never got it) | `tools/atlas_deep.py` `_patch.qv` now asks the engine's own `last_bullet` with the sizer's reasons (need path only, as the engine) | 16/17 -> 17/17 |
| 2 | `tests.test_second_account_b` b, 2026-10-02 (stop 31,116 vs 30,839.25) | **Data roll, test side.** The Dec roll (NQ Z26->H27 +276.75, ES +63.75, commit 0fb898c1) lifted all of `data/NQ_*.csv`; the references (`research/second/*_best.json`, `research/runs/lit_live.json`) stay on the basis they were built on. Not a one-sided adjust in code: stop +276.75 exactly, but the EMA target moved +279.55 (it is a VIX day move of the price, not shift-proof), so shifting the reference would have been wrong | `tests/test_second_route.py` (the shared replay harness, used by second_route / second_account_b / account_b_funded / combo_25k / combo_50k / lit25_replay / poseidon_live): `ref_basis_gaps()` takes the rolls recorded after the newest reference's build off the replay bars (NQ and ES), the same approach as `tools/edge_health.ref_basis_gap` | see "Replays" below |
| 3 | alert_audit: LEAD_WIRES patch 2 + 3 "still fits the file" | **Stale patch text.** `AccountB._push_outcome` and `AccountRouter.notify_outcome` gained `**extra` (pnl_src) after the patch was written, so it no longer matched | Patch text refreshed in the test and in `research/handoff/2026-11-20/nqdash3/LEAD_WIRES.md` (R goes after `**extra`) | 14/18 -> 18/18 |
| 4 | alert_audit: part_c_time web push + ntfy (no R on ATLAS's time exit) | Same cause: patch 2 could not be applied in memory, so the time-exit close had no R | (fixed by 3) | included above |
| 5 | nq_goals b (VIX line) | **Test bug.** The brief's VIX is 23.25 today: JS `toFixed(1)` says "23.3", Python `f"{:.1f}"` rounds half-to-even "23.2". Code right | Test compares with a JS-style rounding helper `_js_fixed1` | 24/25 -> 35/35 (browser part now runs too) |
| 6 | nq_brain b "memory" (newest row +$514.18) | **Stale fixture.** The fixture is the PC post of 2026-11-20; the brain also reads the live `trading/trades.json`, which now has live rows to 12-09, so "newest first" was a December trade | Test hands the brain the trade file as of the fixture's clock (rows opened by NOW) | |
| 7 | nq_brain b "payout ring" ($1,699 to $2,100) | **Stale test.** Owner rule 2026-11-23: first payout = MFFU's minimum $250 at $1,350, then $1,000 at $2,100. The code shows "$949 to $1,350" (nq_goals c already expects that) | Expectation updated to $949 / to $1,350 / 401.38/1350 | 21/23 -> 29/29 |
| 8 | truth_check d (2 checks, ERR_MODULE_NOT_FOUND goals_model.js) | **Test harness.** `nq/nqdesk.js` now imports its sibling `./goals_model.js?v=1e6m`; the test copied nqdesk.js alone into tests/fixtures | Test copies nqdesk.js + the relative modules it imports into a temp folder (type: module) | 10/12 -> 12/12 |
| 9 | nq_chart c "open SHORT's lines ... price scale reaches its stop and its target" | **Real page bug** (`tools/web_public/nq/nqchart.js`): the day-ascend-chart change (12-08) sets a new `autoscaleInfoProvider` for the PC's price that REPLACES the series' own one, which also took the open trades' stop/target (`S.model.extent`). Result: the open trade's target (21,494.25) sat below the scale (21,499.50) whenever the PC's price is known | **Not committed** (web restyle tonight): patch below / `nqchart.patch`. Verified locally: 47/48 -> 48/48, then reverted | 47/48 -> 48/48 with the patch |
| 10 | ascend_bots, ren_trading (FAIL with 0 bad) | **Environment only**: this container had no Python `playwright`; the suites crash at import. `pip install playwright==1.63.0` (= the node one, uses /opt/pw-browsers) | none in repo | FAIL -> 83/83, 39/39 |

Trading area after (nqchart patch applied locally): **15/15 suites, 573 passed, 0 failed** (`run_area.py trading`).
Without the nqchart patch: 14/15 (nq_chart 47/48) until the lead applies it.

## Money impact of fix 1 (research only, the live engine was already right)
ATLAS eval path with last_bullet 0.8, 2026 H2: 45 -> 44 trades, net $6,448 -> $6,321 (-$127), PF 2.87 -> 2.84,
10-session pass 43.5% -> 44.9%. H1 unchanged (102 trades, $17,656). No decision changes: the rule stays ON in the engine as it was.

## Replays (fix 2)
| Suite | Before | After |
|---|---|---|
| `test_second_account_b --quick` (b: 2026-10-02 Builder 25K) | 45/47 (stop 31,116 vs 30,839.25; exit $1,176.69 vs research $1,159.54) | **47/47** |
| `test_second_route --quick` | (same harness) | **24/24** |
| `test_account_b_funded` (one LiveBot day) | (same harness) | **all PASS** |
| `test_second_account_b` full (6 days, ~85 min) | not run before | **115/115** (2,132 s) |

Two parts: (a) the replay bars minus the post-build roll gaps (`ref_basis_gaps`, NQ 276.75 / ES 63.75: the rolls after
`lit_live.json`'s build 2026-11-14); (b) `ref_basis_bars()` puts the trade-watch ATLAS twin (`engine/fill_audit.load_bars`, read from
disk) on the same basis, else it flagged the now-correct stop as "1107 ticks closer than the backtest's 31,116".
When the references are rebuilt on the H27 basis, the gaps become 0 and the harness is a no-op.

## Patch for the lead (apply after the restyle lands): `tools/web_public/nq/nqchart.js`
```diff
diff --git a/tools/web_public/nq/nqchart.js b/tools/web_public/nq/nqchart.js
index 8feb2f6f..d0714fef 100644
--- a/tools/web_public/nq/nqchart.js
+++ b/tools/web_public/nq/nqchart.js
@@ -352,9 +352,14 @@ function age() {
     const want = f.pc ? f.pc.px : null;
     if (S.series && S.pcPx !== want) {
       S.pcPx = want;
-      S.series.applyOptions({ autoscaleInfoProvider: (orig) => { const r = orig(); const v = S.pcPx;
-        if (v == null || !r || !r.priceRange) return r;
-        return { ...r, priceRange: { minValue: Math.min(r.priceRange.minValue, v), maxValue: Math.max(r.priceRange.maxValue, v) } }; } });
+      // redtests 2026-12-15: this provider REPLACES the series' own one, which also took the open trades' stop / target in
+      // (S.model.extent): both now, else an open trade's target sat off the scale whenever the PC's price was known
+      S.series.applyOptions({ autoscaleInfoProvider: (orig) => { const r = orig(); const v = S.pcPx, x = S.model && S.model.extent;
+        if (!r || !r.priceRange) return r;
+        let lo = r.priceRange.minValue, hi = r.priceRange.maxValue;
+        if (x) { lo = Math.min(lo, x.min); hi = Math.max(hi, x.max); }
+        if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
+        return { ...r, priceRange: { minValue: lo, maxValue: hi } }; } });
     }
   } catch (e) { /* the badge says it */ }
 }
```
Then: `python tests/run_area.py trading --only nq_chart` (48/48).

## Files changed on this branch
- `tools/atlas_deep.py` (research sizer = engine last_bullet)
- `tests/test_second_route.py`, `tests/test_second_account_b.py` (replay + trade-watch twin on the references' price basis)
- `tests/test_alert_audit.py`, `research/handoff/2026-11-20/nqdash3/LEAD_WIRES.md` (patch text)
- `tests/test_nq_goals.py`, `tests/test_nq_brain.py`, `tests/test_truth_check.py`
- `research/night-1215/redtests/` (this file, nqchart.patch)
