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

## day-ascB (PROJECT ASCENSION helper B, 2026-12-07: ASC-001 money truth, ASC-002 expense draft, ASC-184 Home money line, ASC-006 ATLAS first-payout card)

1. **Wire the build (must, else the site shows "waiting for data"):** `tools/web_public/money/` is gitignored, so `money/truth.json` only
   exists if the build writes it. In `tools/build_web_dashboard.py`, right after the `money_engine` / `money_publish` block (before Jarvis):
   ```python
   # CHARON money truth (ASC-001, day-ascB): <site>/money/truth.json, 4 buckets never mixed; --live = the PC's numbers via tools/board.py; never fatal
   try:
       import subprocess
       rmt = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "money", "truth_build.py"), "--site", out, "--live"],
                            capture_output=True, text=True, timeout=120)
       print(f"  money/truth: rc={rmt.returncode}")
   except Exception as e:  # noqa: BLE001
       print(f"  money/truth: skipped ({e})")
   ```
   Without `--live` (no network) the open bucket says "waiting for data"; the other three still build from research/business/*.csv.
2. **run_area (lead's file):** `AREAS["money"].append("money_truth")` and `AREAS["olympus"].append("money_truth")` (builder + node + static
   ~3 s; browser part ~40 s, `MONEYTRUTH_NO_BROWSER=1` skips it). tests/test_numbers_audit.py has a new part f (money truth) too.
3. **Version tags:** new tags only (`olympus/moneytruth.js?v=1`, `business/truth.js?v=1`); `gate/index.html` changed (inline style + markup
   + one loader line), no existing `?v=` touched: run `tools/bump_versions.py` as usual. sw.js not touched (new files: `olympus/moneytruth.js`,
   `business/truth.html`, `business/truth.js`; add them to the shell list if the PWA should cache them).
4. **Catalog / search (lead):** the new page `business/truth.html` "Money Truth" (Money group): add it to `olympus/gate-catalog.js` / the map /
   the Money arena subs if wanted (not edited here). Home's line already links to it.
5. **Decide cards added** (`business/decisions.json`, status open): `atlas-first-payout` (ASC-006, owner yes/no; on YES the lead changes the
   ATLAS first-payout ALERT line $1,350 -> $1,600 only: engine/funded_life / account_b first_at_min push text, never sizing) and
   `confirm-purchases` (ASC-002; on YES run `python tools/business.py add-expense ...` for the 4 draft rows of
   research/business/expenses_draft.csv, then mark them `confirmed` there; on NO apply the owner's note).
6. **ART helper (restyle):** markup is semantic: Home `a#realMoney.g-realm[data-moneytruth=line]` > `.g-rm-head`, `.g-rm-row` >
   `.g-rm-c.mt-paid|mt-spent|mt-net|mt-open` (each `[data-k]`, `[data-usd]` = the number, `[data-tone]` up/down/sim, `[data-wait]` when unknown)
   > `small.mt-label` + `b.mt-value`, `.g-rm-foot`; `[data-stale]` on the line when the file is old. Its CSS is one inline `<style>` block right
   above it in gate/index.html (fixed height 92px = CLS 0; keep a fixed height). Money Truth page: `section.mt-card[data-bucket=realized|open|spent|projections]`
   > `.mt-title`, `.mt-tag`, `.mt-what`, `.mt-big[data-usd]`, `.mt-list` > `.mt-row[data-status][data-estimate]`; `#netV[data-usd]`; `main[data-stale]`.
7. **Open (not done here):** ASC-001's "Ledger, Hera, My MFFU Accounts and the NQ hero read money only from truth.json" is NOT done: those 4
   pages still use their own sources (test_numbers_audit part f prints them). Next: mount `[data-moneytruth="line"]` / OlyMoneyTruth on each.

**truth.json schema (v1, kind "olympus-money-truth")**
```
{ v, kind, built (epoch s), asof (ISO ET), stale_after_h (36), rule,
  realized:    { label, state "ok"|"waiting", total ($, cents) == sum(payouts.csv received_usd), n, items[{date, firm, requested, received, method}], source, asof },
  spent:       { label, state, total == confirmed_total (expenses.csv only), n, items[{date, what, type, usd, status "confirmed"}],
                 draft_total, drafts[{date, what, type, usd, status "draft: owner to confirm", note}],
                 questions[{..., status "unknown: owner to say if bought"}], source, draft_source, asof, note },
  open:        { label, sim: true, state "ok"|"waiting", total (whole $) | null, items[{name, plan, stage, start, balance, profit, asof}], asof, source, note },
  projections: [{ id, label "ESTIMATE: ...", usd, range{bad_market, good_market}, basis, source, asof "YYYY-MM-DD" }],   <- never summed
  net:         { label, state, usd = realized.total - spent.confirmed_total | null } }
```
Never added together: open (sim) and projections are never in net. No account ids, no BLITZ (filtered by name), no email.

**day-ascB tests (2026-12-07 ~16:30 ET, sparse worktree):** test_money_truth 33/33 (browser part included); test_numbers_audit part f 5/5
(full suite 40/41 in a full-research overlay: the 1 red = 3 'mffu-dll' hits in docs/LUCID_SETUP.md, business/mffucenter.js, cities/world/world.json,
untouched here); run_area olympus --only home_six,olympus_org 2/2; test_gate_page 91/92 (red = nq breadcrumb top row, nq/ + gate-nav untouched);
decide 30/31 + business_pages 39/41 (same reds at base 044a7f543: decision sources with "(Card 2)" suffixes / MFFU view + doors);
smoke 9/11 (no_yahoo, atlas_deep: data/ not in the sparse checkout); no_blitz_public OK; repo_secrets 13/14 (.claude hookify files, untouched).
