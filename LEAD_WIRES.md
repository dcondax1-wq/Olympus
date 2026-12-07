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

## Lag hotfix (16:00) + the one armed rule + floaters (commits after ead0fe28f)

Kit (`olympus/motion3d.js` / `.css`, PERF's lag report on pc 044a7f543): widget loops (globe, neural net, header stream) ride
`OlyPerf.raf(fn, {el: host, fps})` (else IO-gated timer-paced rAF; lite <= 30 fps); no loop with nothing real to move; no hologram /
lean / press-scale on a card taller than 0.6 x the screen (the map islands: PERF's 156-172 ms paint tasks); a touch leans a card only
when held 0.22 s (a scroll never moves a card); count-ups: max 6 at once, text at 30 fps; svg last-point dot breathes 4x on view.
`nq/nqnav.css`: the PC pill's heartbeat dot animates opacity / transform (was box-shadow = a main-thread paint every frame, every NQ page).

1. `python tools/bump_versions.py --apply --base <land commit>`. The kit is `?v=2` in this branch's 16 loaders; day-olyorg's 4 landed
   loaders still say `?v=1` and MUST move too (the map lag lives in the kit): `gate/index.html`, `hub/index.html`, `hub/arena.html`,
   `hub/map.html`. Also bump the tags of `nq/nqnav.js` (every page that loads it; nqnav.js loads `nqnav.css?v=5` itself),
   `nq/acctcore.js` (its importers), `gate/gate.js`, `gate/arenas.js`, `pc_feed.js`. Root `sw.js` cache as usual.
2. Hand edit (day-olyorg's `gate/home3.js` line 27, land-x only): the reactor's "N armed" reads the same count as everything else:
   `var armed = N.armed && N.armed.n != null ? N.armed.n : cards.filter(function (c) { return c.armed === true; }).length;`
3. `tests/test_no_blitz_public.py` CODE_BASELINE: this branch adds the same `"olympus/motion3d.js": 1` line as land-x (identical: merges
   clean) and `"gate/gate.js": 1` at the dict end (the armed rule skips the hidden bot's "ar" entry: hides, never shows).

## 17:15 landing: one armed count, floater rail, vault, Me tiles, brain CLS (commit after 87747a91e)

4. Bumps for this commit (`bump_versions --apply`, base = the 16:00 landing, where every kit loader says `?v=2`; not hand-bumped
   here so the tool moves them all): `olympus/motion3d.js` + `.css` (kit `?v=2` -> next in every loader: CHECK day-olyorg's 4,
   gate/index, hub/index, hub/arena, hub/map, moved too, and `trading/panelfx.js`'s own kit line, then panelfx.js's loaders), `nq/nqnav.js` (every page that loads it; it loads `nqnav.css?v=5` itself), `nq/acctcore.js` (`?v=10` in accounts.js,
   share.js, live.js, x-accounts.js, pillars/pillarsfeed.js), `nq/accounts.js` (accounts.html `?v=11e6m`), `gate/gate.js`,
   `gate/arenas.js`, `pc_feed.js`, `brain/brain.js` + `brain/brain.css` (brain/index.html `?v=n4a`). Root `sw.js` cache as usual.
5. Tests changed: `tests/test_nq_walk390.py` c (the Accounts line now reads '6 accounts · N armed', not 'N live from the PC');
   `tests/test_olyfx.py` (39 checks: vault hide / --w dials, link tile, floaters over text on 4 pages, armedOf, brain CLS).

Files of other helpers fixed here (coordinator's go-ahead): `gate/gate.js`, `gate/arenas.js` (Home: armed from the post's "ar"),
`pc_feed.js` (overlayHome carries `live.ar`), `nq/acctcore.js` (`botsOf` reads "ar"; new `armedCount(cards)`), `nq/accounts.js`
(the header '6 accounts · N armed' and the tile 'Armed now N of M' = the pill's count; were 'N live from the PC' = fresh numbers and
'LIVE FROM THE PC 2 of 6' = has a balance), `nq/nqnav.js` + `nq/nqnav.css` (pill count; phone / tablet: one opaque 68 px rail right
above the dock holds Ask left, the PC pill middle, the grid + Home right, 20 px clear of the tabs (QA N3); body padding dock + 80 px),
`brain/brain.js` + `brain.css` (the 3D region tags move with a transform, not left / top: CLS 0.12 -> 0), `gate/home3.js` (item 2).
Kit: the vault box is gone when no goal bar has a number (was an empty card 'dials fill ... once the PC reports them'), reads
nq/accounts' `--w` goal bars (dials now show there), skips a '-' bar; a link tile (`<a>`) gets the class only, no node inside
(tests.test_me_hub j 'without the file' counted 5 parts).
Seen, not fixed (other helpers): `olympus/zoomnav.css` `.zn-root { will-change: transform, filter }` makes NQ Home's whole
21,000 px `main#app` one permanent GPU layer (and the containing block of every fixed child); setting will-change only while the
zoom runs would free it. Every NQ Home `.ag-card` also carries `will-change: transform, opacity` (`olympus/scroll3d.css`).
Also seen, not fixed (other helpers): nq/accounts' `#a3Host` (fx10 3D carousel) grows 284 -> 641 px seconds after load; with scroll
anchoring that jumps the page while the owner reads, and makes test_nq_nav b '390: the PC pill ... back on a scroll up' flaky
(fails on day-olyfx 87747a91e without this commit too; passes on most runs).

The ONE armed field: the PC post's `ar` (tools/pc_report.armed_core: per account `[on, armed]`; armed = the live gate the owner opened
with the live phrase + enabled + no disabled reason, on = enabled + bot running). Every screen: armed = on AND armed AND
`pc.running !== false`; the hidden bot never. It says the bot WILL send real orders for that account on its next setup; it does not
say the account traded today (that is the post's `at` rows).
