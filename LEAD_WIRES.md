# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor + the lag fixes

At landing run `python tools/bump_versions.py --apply --base <base>` once: it does every line below that is a version bump
(this branch left them out because they touch files it must not edit). Then `--check` is clean.

1. `tools/web_public/sw.js`: cache `le-public-v264` -> next free (bump tool), and add `olympus/perf.js` to the SHELL / precache list:
   it is in <head> of nq/ (defer), kalshi/, cities/, brain/, atlas/, business/mffu.html, business/index.html + accounts.html (defer),
   planner/ + trading/ (defer), nq/live, accounts, orderflow, brains, brain, pchealth; jarvis/ loads it after `load`.
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118`; its SHELL entry `./jarvis.css?v=j25` -> `?v=j26`
   (jarvis.css lost only decorative `=====` / `-----` comment rules: 1.4 kB off the render-blocking budget); optionally add
   `../olympus/perf.js?v=p1` and `./globe.js?v=g1p` if the SHELL lists them.
3. `tools/web_public/kalshi/sw.js`: cache `kalshi-k70` -> `kalshi-k71`, SHELL `./kalshi.css?v=k71`, `./kalshi.js?v=k71` (the page loads k71).
4. ORGANIZE files (gate/, hub/): `gate/index.html` and `hub/doors.html`: `olympus/home-fx.js?v=x4` -> `?v=x5`, and the pin in
   `tests/test_gate_page.py:74` (same bump). `hub/index.html`, `hub/arena.html`: `../olympus/dash3d.js?v=d1` -> `?v=d2` if the tool asks.
   And please add `<script src="../olympus/perf.js?v=p1"></script>` as the first external script of `gate/index.html` and
   `hub/index.html` <head> (Home is the worst page: its kit loops - stage3d, homeworld, home-fx - already follow OlyPerf when it is there).
   gate/index.html loads `olympus/fx10.js?v=1` for homeworld: add `data-v="p1"` to that script tag so homeworld.js is fetched fresh.
5. FX + ORGANIZE helpers: read `window.OlyPerf` defensively. `P.frame(fn, el)` = drop-in for requestAnimationFrame on the shared loop
   (no frame while hidden / el off screen); `P.raf(fn, {el, fps})` for a standing loop; `P.tier` 'full' / 'lite' / 'off'
   (lite: fewer particles, no idle animation, no blur; off: still); `P.dpr()` for canvas size; `P.gl(canvas)` (null = draw 2D / CSS).
6. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table.
7. Consider adding `test_oly_perf` to the `olympus` area in `tests/run_area.py` (and `nq`): `python -X utf8 -m tests.test_oly_perf`.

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

New test: `python -X utf8 -m tests.test_olyfx` (24 checks, browser, iPhone size). Consider adding it to the `olympus` (or `nq`) area in
`tests/run_area.py`. `tests/test_motion3d.py` stays green (13/13; its "strip / sweep / scan animate" check flaked 1 run in ~6, timing).

# LEAD_WIRES (day-olyorg, 2026-12-07)

Only the service workers need the lead; every ?v= in the HTML / JS this branch owns is already bumped (`python tools/bump_versions.py --apply`,
then the three sw.js edits reverted). `python tools/bump_versions.py --check --base 27032a7a8` lists exactly these two lines after the branch:

1. `tools/web_public/sw.js`: cache `le-public-v264` -> `le-public-v265` (or the next free number at landing).
   Why: the root `index.html` changed (its `olympus/a11y.js?v=a9 -> a10` tag).
2. `tools/web_public/jarvis/sw.js`: cache `jarvis-v117` -> `jarvis-v118`.
   Why: `olympus/a11y.js` changed (it loads `gate-nav.js?v=g17` now) and the Jarvis SHELL precaches `../olympus/a11y.js` without a ?v.
3. No SHELL list change: the new files (`gate/home3.js`, `hub/map.html` + `map.js` + `map.css`) live under `gate/` and `hub/`, which the root
   worker leaves to the network (OTHER_APPS); they load with ?v=1.
4. Kalshi: `kalshi/index.html` was left at base on purpose (it keeps `gate-nav.js?v=g16`) so `kalshi/sw.js` needs no bump; the Kalshi page gets the
   new Go to (map link, groups) when its next own update bumps it (`gate-nav.js?v=g16 -> g17` there + its kalshi.css/js/k-cache trio).
5. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table (no new app: the map is `hub/map.html`, the new
   "pages inside apps" are SPOTS in `olympus/gate-catalog.js`, not apps).
6. PERF: `gate/index.html`, `hub/index.html` and `hub/map.html` load `../olympus/perf.js?v=p1` as their first external script (PERF's ask). This
   branch does NOT commit `olympus/perf.js` (day-olyperf 9f4fb4006 owns it): land day-olyperf first or together, else the crawler in
   `tests.test_olympus_nav` reports those three tags as 404. Note: on the PC's `/site/olympus-live.html` the relative `../olympus/perf.js` points
   one folder too high; Home works without it (everything reads `window.OlyPerf` defensively).

7. SUPERCOMPUTER pieces (all in files this branch owns, no wiring needed): `olympus/supercore.js?v=2` (the cinematic opening is now the
   "OLYMPUS OS" boot: CORES n/n spun up, BOT 1 / BOT 2 coming online with their real state from the PC feed, ~2.6 s, tap to skip, once a
   day as before; OlyPerf 'off' or reduced motion = no film; the 3D hall only on tier 'full'), `gate/home3.js` (core reactor speed + bot
   cores + session tint), `gate/gate.css?v=g30`, `gate/gate.js?v=g30` (search finds pages inside apps, "> payouts" works), `hub/arena.js?v=5`
   + `arena.css?v=3` (per-group intro: tape / radar / waveform / vault dial, under 1 s), cross-page 3D depth transitions (CSS
   `@view-transition`, off in lite / off / reduced motion) in gate.css, arena.css, map.css.

8. FX (day-olyfx): `gate/index.html`, `hub/index.html`, `hub/arena.html` and `hub/map.html` load `../olympus/motion3d.js?v=1` 400 ms after
   `load` (FX's line, `data-ox="noamb"`), so the `.m3-card` / `.m3-num` / `.m3-bar` tags come alive. Not committed here (day-olyfx owns it):
   until day-olyfx lands the pages just log one 404 and look the same.
9. Retired: `atlas` (the old map of apps) now opens `hub/map.html` (`REPLACE.atlas = 'map'`, `?stay=1` keeps it; tests keep the page
   via navigator.webdriver). Search "atlas" now finds the ATLAS bot pages instead. `hub/doors.html` links the map directly.
10. `nq/market.html` (Market Brain, the front of Markets & Brain) loads `../olympus/gate-nav.js?v=g17`: Home > Markets & Brain + Go to on top,
   the NQ tab bar and its own "<- NQ" stay. gate-nav's breadcrumb now names the group of a page inside an app (SPOTS: My MFFU Accounts ->
   Money, Bot brains -> Markets & Brain), the same as Home and the map.

Suggested for `tests/run_area.py` (lead's file, not edited here): `AREAS["olympus"].append("olympus_org")` (browser, ~40 s).

Test expectation changes made on purpose (the structure changed): `tests/test_olympus_nav.py`, `tests/test_home_six.py`, `tests/test_gate_page.py`,
`tests/test_pillars_hero.py` + `tests/pillars_hero_browser.cjs`, `tests/test_olympus_map.py` (6 dashboards -> 8 groups, NQ Bot -> Trading,
Data City -> Cities & Research, Everything else -> Settings & Help, the hero under the groups, Right now on the first screen). Pins updated by
bump_versions: `tests/test_hubs.py` (agora-ui.js?v=15), catalog `nv18`, `gate.css?v=g30`.

## day-ascD
Branch `day-ascD` (base pc 044a7f543), committed, not pushed. No bot / live code, no sw.js, no APPS table touched. New files are tools + tests + one report.

1. **ASC-124 history scan** (`tools/history_scan.py`, `tests/test_history_scan.py`, report `research/ops/history_scan.md`). One command:
   `python -X utf8 tools/history_scan.py` (about 5 min on the full history, reads the object store, works on a sparse checkout; `--since N` for a quick run).
   Result on 6,980 commits / 14.4 M added lines: **0 looks-live credentials, nothing to rotate**; 163 fixture hits (all under tests/ or marked
   fake; private-key hits there are header lines only); 55 identity hits to judge (all masked): 12 broker account ids (all in files no longer at
   HEAD, Oct 25-Nov 10), 1 tailnet name + 1 Tailscale address + 7 personal folder paths (all gone from HEAD), 34 e-mail strings (29 still at HEAD, in
   agency lead files, workflow / helper scripts, a patch and update_source.json; not individually classified, listed masked with file + commits in the report). The commit author e-mails (3 non-noreply) are git
   metadata. Lead: before the private flip read the "Identity" table once; no rotation is needed. Making the repo private does not erase old clones.
   Re-run right before the flip (same command; exit code 1 only if a looks-live credential appears).
2. **ASC-097 CRONOS revive** (`tools/cronos/run.py`, `__main__.py`, `tests/test_cronos.py` +4 checks, `docs/CRONOS.md` section). Measured in a full
   checkout: `python -X utf8 -m tools.cronos --group nightly --out pub` = FATES 168 s, ODEON 3 s, PANTHEON 4 s, **~3 min, all 3 ok**, ~1 MB.
   What was broken: (a) nothing in the home repo runs the workflows, and `tools/cronos/site.py` only reads branches in GitHub Actions, so the
   published `cronos/status.json` says `published:false, tasks:null`; (b) a fresh cloud checkout has no previous `status.json`, so a nightly-only run
   would drop the weekly tasks' entries. Fixes: `--seed-url` (seeds status.json from the published copy), `status.json` now carries `published: true`.
   A sparse checkout fails FATES / ODEON / PANTHEON (missing `data/`, `research/`): the scheduled task must use a FULL clone of Olympus `pc`.
   **Scheduled task, every weeknight after the CME close (~23:30 ET; cron `CRON_TZ=America/New_York 30 23 * * 1-5`), exact commands:**
   ```
   cd /home/user/olympus && git fetch -q origin pc && git checkout -q -B pc origin/pc
   python -X utf8 -m tools.cronos --group nightly --out pub --seed-url https://dcondax1-wq.github.io/cronos/status.json
   rm -rf /tmp/cronos_dir && mkdir -p /tmp/cronos_dir && ln -s "$PWD/pub" /tmp/cronos_dir/cronos
   CRONOS_DIR=/tmp/cronos_dir python tools/gh_publish.py | tail -3
   ```
   Needs the Pages clone from the publish-site skill (`add_repo dcondax1-wq/dcondax1-wq.github.io access=push`, clone to
   /home/user/dcondax1-wq.github.io). gh_publish is capped at 6 publishes a day and skips when nothing changed. Sundays add a second task with
   `--group weekly` instead of nightly (tree + prometheus, up to 30 min each, skipped when their inputs did not change). A task failure is in
   `pub/cronos/status.json` (card goes amber), the run still publishes. Check after the first run: `https://dcondax1-wq.github.io/cronos/status.json`
   shows `published:true` and today's `last_run_t` for fates, odeon, pantheon. Verified here: the three real tasks + `site.apply` with CRONOS_DIR
   (fates / odeon / pantheon cards "fresh"); NOT run here: the final `gh_publish.py` push (no Pages clone in this sandbox).
   Optional later: an ODEON that sees the PC's newest bars needs `git fetch origin heartbeat` first (it works without, reels just lack the newest bars).
3. **ASC-115 STATE compaction** (`tools/state_compact.py`, `tests/test_state_budget.py`). NOT applied to STATE.md. Today STATE.md = 164,993 B;
   `python tools/state_compact.py --dry-run` (dated sections only: moves 23 of 24 -> 129,923 B because 'Live now' + 'Recent findings' alone are 95 KB);
   `--dry-run --deep` (also moves the 158 oldest dated bullet items of Live now / Recent findings / Built waiting) -> **26,564 B**. The remaining
   gap to 20 KB is the owner-facing standing sections themselves (head 3.3 K + Waiting 6.7 K + Next 2.9 K + Known reds 2.7 K + Pointers 4.5 K = 20 K),
   so 20 KB needs a hand trim of those, or call the budget 28 KB. At landing: `python tools/state_compact.py --apply --deep` (history goes to
   `docs/STATE_HISTORY.md`, verbatim, newest block on top; second run is a no-op). Then, if wanted, add `tests.test_state_budget --strict` (hard limit
   30,000 B) to `tests/smoke.py` (lead's file, not edited here; without `--strict` the test only checks the tool and never fails on size).
4. **ASC-068 roll report** (`tools/roll_report.py`, `tests/test_roll_report.py` 18 checks on fixtures: clean Dec 10 roll, old-contract order, chart
   still on 12-26, ~250-pt gap, thin / partial / missing bundles, the past Sep 2026 roll). After Dec 10 17:05 ET the PC packs the day bundle; on
   Fri Dec 11 evening (second session in) run in a cloud session: `python tools/data_pull.py && python -X utf8 tools/roll_report.py --days data/pc_days --roll 2026-12-10 --sessions 2 --board`
   (exit 0 VERIFIED, 1 NOT VERIFIED with the failing check named, 2 WAITING; `--board` posts the one line as a Board note; `--json` for machines).
   Before 17:05 ET Dec 10 / 11 it says WAITING. Add `AREAS["pc"]` entries for `history_scan`, `roll_report`, `state_budget` in `tests/run_area.py` (lead's file).

Tests (all in the sparse worktree unless noted): `tests.test_history_scan` 11/11, `tests.test_roll_report` 18/18, `tests.test_state_budget` 14/14,
`tests.test_cronos` 99/100 here (the 1 fail = "weekly inputs exist", needs `data/NQ_5m.csv`, absent in the sparse checkout; same at base) and 103/103
in a full-data overlay, `tests.test_repo_secrets` 13/14 (b. "git author email" fails identically at base), smoke 9/11 (test_no_yahoo and
test_atlas_deep: FileNotFoundError from the sparse checkout, not touched files).
