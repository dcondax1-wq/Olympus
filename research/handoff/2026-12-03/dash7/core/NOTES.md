# DASH v7 lane CORE (branch dash-core)

Mount: `NQX.core.mount(el, {base, feed})` -> `{ready, setView(key), refresh(), destroy()}`. `NQX.core.summary(ctx)` -> Promise `{sims, passOdds 0-1|null, medianDays|null, asOf, label}` (Command tile). Classic script. Height at 390: 888-1003 px (925 on the account tabs). With design v7: NQX.design.holo/decode/scan used when present. Files: `nq/x-core.js` (~27 KB), `nq/x-core.css`,
lab `nq/lab-core.html` (`?gl=off` = poster). Frame wires: `<link x-core.css>` + `data-src="x-core.js"` on the Core slot (lane `core`).
Data: `nq/core.json` (~10 KB) built by `python -X utf8 tools/core_build.py` (also a nightly step in tools/learn_night.py, after payfan_build).

| tab | source (run date) | headline |
|---|---|---|
| Builder 50K / 25K #2 / ATLAS 25K | nq/payfan.json (600 runs each, built Nov 29, balances Nov 27) | pass odds · median days to pass · payout P50 (funded only; evals "—") |
| LIT eval study | research/lab/montecarlo.json (4,000 evals, Oct 25) | pass odds 81.2% · median 14 days · ruin 17.9%; 50 of its real sample paths drawn |
| Fleet plan K | research/fleetplan-2026-12-02/results.json (2,000 runs, Dec 2) | cash P50 by Mar 31 +$8,124 · mean +$9,072 · below $0 7.5% |

3D (shared engine, one view): compute core (glow shell, cage, 3 rings, gold heart, heat shimmer), 286 rack lights in a curved wall
(running compute wave), 110 data-stream particles flowing rack -> core, the fan = P10/P50/P90 ribbons + the P10-P90 band out of the core
with light pulses along the real paths. New `made` since this phone last looked -> the core spins up (7x, decays 1.6 s) + gold burst
+ numbers decode (300 ms). 3D off = SVG poster of the same fan + a CSS orb.
Tests: `python -X utf8 -m tests.test_dash_core [--shots]` (area nq). Long task: 3D page 265 ms at three.js boot in this container
(lab-gl itself 198 ms, software GL); tab switches <= 91 ms; poster page <= 120 ms.
