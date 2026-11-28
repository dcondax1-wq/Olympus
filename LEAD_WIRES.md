# LEAD WIRES: team-payfan (payout fan chart per account)

New files: `tools/payfan_build.py` (cloud builder -> `tools/web_public/nq/payfan.json`), `tools/web_public/nq/payfan.js` + `payfan.css`, `tests/test_payfan.py` (15/15, node only).
Edited (small): `tools/web_public/nq/accounts.html` (+1 stylesheet tag, +1 module script tag; payfan.js mounts itself above the ROI card).

You wire (helpers never touch these):
1. `sw.js`: add `nq/payfan.js`, `nq/payfan.css`, `nq/payfan.json` to the precache / bump the cache version.
2. `tools/build_web_dashboard.py` / publish: make sure `nq/payfan.json` ships; rebuild it in the daily cloud run: `python -X utf8 tools/payfan_build.py` (about 6 s, 600 paths).
3. Today's real numbers live in `STATE` at the top of `tools/payfan_build.py` (ATLAS funded +$401, cycle days $514 / -$113; Zlarior 50K eval -$523; 25K #2 +$19), as of Nov 27 (PC feed is stale). Override with `tools/web_public/nq/payfan_state.json` (same shape) when the PC reports; eval session counts (27) are assumed.
4. Not covered: Rapid EOD 25K (no engine for its rules). numba is missing in the cloud: the builder stubs it (BLITZ is not used by the fan).

Results (2026-like market, 600 paths, request at the plan max): ATLAS 25K first payout median Dec 23 (middle half Dec 15 to Jan 7; the $1,350 line about Dec 14), blow-up 0%. Zlarior 50K: pass Dec 15 (78% in 60 sessions), first payout Jan 26, blow-up 19%. Zlarior 25K #2: pass Dec 9 (85%), first payout Jan 11, blow-up 4.3%.
