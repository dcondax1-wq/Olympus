# LEAD_WIRES (day-olyfx, 2026-12-07): the shared MOTION3D kit

The helper did not touch any sw.js, tools/build_web_dashboard.py, jarvis/apps.js or the olympus.js APPS table.
At landing (after merging day-olyperf too), one command does all the cache work:

    python tools/bump_versions.py --apply --base 27032a7a8

It makes exactly these changes (checked with `--check`):
1. `tools/web_public/sw.js`: cache `le-public-v264` -> next free number (13 app pages changed without ?v=: nq/index, live, accounts,
   orderflow, brains, brain, pchealth, market, business/mffu, business/index, business/accounts, atlas, brain, cities, settings, trading, planner).
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118` (jarvis/index.html: the system-log slot + the kit loader).
3. `tools/web_public/kalshi/sw.js`: cache `kalshi-k70` -> `kalshi-k71`, and the tied pair `kalshi.css?v=k70` / `kalshi.js?v=k70` -> `k71`
   in BOTH kalshi/index.html and kalshi/sw.js (the tool keeps them equal; the helper reverted its own copy so nothing half-bumped lands).

No SHELL / precache change: `olympus/motion3d.js` + `olympus/motion3d.css` (new, ?v=1) load after each page's load event; the css is
added by the js with the same ?v=. Already bumped in this branch: `trading/panelfx.js?v=2 -> 3` in business/index, business/mffu,
business/accounts, planner/index, trading/index (panelfx.js now also adds the kit on those pages).

`tools/web_public/olympus/perf.js` is committed byte-identical to day-olyperf 9f4fb4006 (a clean add/add merge); the kit only reads
`window.OlyPerf` (tier / raf / on / dpr) and works without it.

New test: `python -X utf8 -m tests.test_olyfx` (26 checks, browser, iPhone size). Consider adding it to the `olympus` (or `nq`) area in
`tests/run_area.py`. `tests/test_motion3d.py` stays green (13/13; its "strip / sweep / scan animate" check flaked 1 run in ~6, timing).

## After the 14:00 landing (commits after 2b8af75db)

Run the same tool against the landed commit: `python tools/bump_versions.py --apply --base <the landing commit>`. What it must do:
1. `nq/index.html`: bump `cinema.js` and `cinema.css` (the helper changed both: the TARGET / ENTRY / STOP / NQ chips flip above the
   trade card and never cover each other; on a phone the trade card ends above the round zoom-nav button). The helper did NOT hand-bump
   them because day-olyperf already moved that line to `cinema.js?v=p1`: a hand bump here would conflict. Take p1 -> p2 (and css 2 -> 3).
2. Root `sw.js` cache (business/mffu.html, nq/accounts.html got the vault slot), jarvis + kalshi as above if not done yet.

Already bumped in this branch: the kit `olympus/motion3d.js?v=1 -> ?v=2` in all 16 loaders + `trading/panelfx.js` (it loads the kit),
and `trading/panelfx.js?v=3 -> ?v=4` in business/index, business/mffu, business/accounts, planner/index, trading/index.

Seen in previews, not the helper's code: a floating "PC 2m · 6 armed  saved" pill sits over page content (Live "ACCOUNTS 0 of 4 armed",
Market "Bias: down", Brains system log) and says 6 armed where Live says 0 of 4; the round button bottom-left and the zoom-nav button
cover parts of the NQ Today account row (third card's name).
