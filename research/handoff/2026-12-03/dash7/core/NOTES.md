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

## Round 2 (QA / critic / lead, 12-03 ~11:10 ET)
- tools/payfan_build.py now starts from the PC's signed status post (tools/board.py fetch_lite: board cards + mf block, same feed as
  Accounts), writes nq/payfan_state.json (asof = the post's date), falls back to the file / STATE only with no post or a stopped bot
  (`--offline` forces the fallback). Rapid EOD 25K left out: the simulator has no Rapid plan (uprisk.EPLAN = Builder only).
  Re-run Dec 3: 50K +$1,867 -> pass 91.2%, median 6 days, ruin 7.2%; 25K #2 +$669 -> 88.7% / 7 days / 1.7%; ATLAS $883 -> first payout 96.7%, ~Dec 22.
- The -$523 (11-27) was wrong, not the anchor: the PC's own equity series (mf eq) shows the 50K at +$1,310 at the Nov 27 close;
  trades since -$246 (11-30) +$1,014 (12-02) -$213 (12-03) = +$555 -> +$1,865 = today's +$1,867. The hand-typed 11-27 state ($1,833 low) predates the 12-02 NinjaTrader anchor fix.
- Core: "start <date> <$>" line, STALE chip when balances are > 1 trading day old, "Runs Oct 25 - Dec 3" under the headline;
  64 real sample paths per account (payfan stores them, end state P/B/A) drawn as a faint additive light fan under P10/P50/P90;
  core moved fully in frame; racks = 1,170 round LEDs with a brightness wave; equal ends merge ("P10-P50-P90 +$3,000 (pass cap)");
  eval hero = pass odds / median / ruin (no empty payout tile), funded hero = first payout odds / date / payout P50.
- Long tasks: Core's own JS measured (setup 21 ms, rebuild <= 5 ms, frame update < 8 ms); the 130-280 ms tasks are the engine boot +
  software-GL render in this container (lab-gl alone: 121-123 ms). No DEMO badge: Core has no demo data (always the real runs).

## Round 3 (gl v7, 12-03 ~11:25 ET)
- gl v7 (dash7-gl 3fc62127): c.h.plasmaCore is the processor when present (else the v6 glow shell), view fx {bloom .9, threshold .55}.
- Under v7 the view first drew only after ~7 s here (never within 12 s before): the engine warms ONE object per idle slice, so Core now
  merges its pulses (1 Points), rack uprights (1 LineSegments), shimmer (2 sprites) and drops the v6 shell/heart under the plasma: ~20 objects.
- Shots in this folder are on design v7 + gl v7 (checked out locally, not committed). Tests pass on both v6 and v7 kits.
