# LEAD WIRES: helper HOME (branch night-omega-home)

Pages (ES modules on `omega/kit.js`; kit.css / kit.js and every never-edit file untouched):
- **Home `gate/`**: Immersive (the HQ painting home) is now the default; today's home is kept whole as **Terminal** (same DOM, same scripts).
  New files `gate/omega-home.css` + `gate/omega-home.js`; `gate/index.html` gets a mode switch in `<head>`, the `#hx` markup after `<body>`,
  and its decorative FX (navfx, dashfx, fx10 homeworld, pillars, art.js, stage3d, motion3d, home-fx.js) load only in Terminal. Data scripts
  (gate.js, arenas.js, home3.js, moneytruth.js) still run in both. `?mode=terminal|immersive` or localStorage `omega.mode` switches (one key for
  every Omega page); a switch reloads. Immersive sets `data-ag-nonav` and theme-color #07060B.
- **`omega/gateway.html/.js/.css`** ("More"): search over the 13 Omega worlds + every app/page in `olympus/gate-catalog.js` (read only),
  favorites `omega.fav.v1` + recent `omega.recent.v1` (localStorage, this phone), worlds grid, groups, Terminal A-Z, a 360 ms portal (Immersive +
  OlyPerf full + no reduced motion only; a tap skips it).
- **`omega/omega.html/.js/.css`** Development Center ("Plan"): `omega/data/backlog.json` + `omega/data/shipped.json`.
- Test: `tests/test_omega_home.py` (static + Playwright on fixtures, no network).

## Wiring the lead owns
1. **sw.js**: nothing more. `gate/` and (since v270) `omega/` are OTHER_APPS (own folders), so gate/omega-home.*, omega/gateway.*, omega/omega.*
   are served as they are (art already in `omega/art/`: bg-hq, bg-gateway, bg-pantheon, the tile-/sq- squares).
2. **Root copy of the home** (`olympus-live.html` / whatever the build copies from `gate/index.html`): the new parts use `GATE_BASE`, and the
   mode script computes its own base, so the copy works as is. Please open it once after the build in both modes.
3. **gate-catalog** (optional): the Gateway carries its own list of the 13 Omega worlds; if the old home's search / A-Z (Terminal) should find
   them too, add catalog entries for gateway / omega (Development Center) / titan / capital / midas / prometheus / poseidon / wall / genesis /
   reactor / athena / equinox / briefing.
4. **docs/OLYMPUS_MAP.md rows**: Home Immersive (gate/omega-home.*), Gateway, Development Center, with the files below.
5. **Publish list** (`tools/build_web_dashboard.py` / gh_publish): `omega/data/backlog.json` (docs helper) and `omega/data/shipped.json` (written
   at landing, `{"items":[{"what","where","when"}]}`, `where` = a site-relative path) must be published; until then the pages say
   "waiting for data". The Home Plan tile reads backlog.json too.
6. **Perf / budget suites**: anything that measures `gate/` now measures Immersive (lighter: the 3D/FX stack is not loaded). The 13 suites that
   check today's home now open it with `?mode=terminal` (or `omega.mode` in storage): test_olympus_org, test_gate_page, test_home_fx,
   test_home_six, test_me_hub, test_money_truth, test_art_pages, test_btn3d, test_stage3d, test_supercore, test_launch_kit, test_nav_pages,
   test_olympus_themes. No test deleted, no assertion weakened.

7. **run_area**: add `"omega_home"` to the line `AREAS["olympus"] += ["omega_vault", "omega_vault2", "omega_trade", "omega_trade2"]` (omega 251fb6a61).
8. **Merge check** (done here, read only): `git merge-tree omega night-omega-home` is clean (no file both sides touched). test_olympus_shell's
   'gate: no missing site file' needs `omega/data/backlog.json`, which omega now has (e9f8afaf4): with it in place the gate rows pass (39/42; the 3
   reds are settings/shell.css order and hub's brain/pillars/warroom jarvis.json 404s, not this branch).

## Test results (this sandbox; base = omega 7c0934baa run the same way)
- `tests/test_omega_home.py`: 40/40 in 25 s. `tests/smoke.py` 9/11 (test_no_yahoo, test_atlas_deep: data/ and research/ not in the sparse checkout).
- `run_area.py olympus --changed 7c0934baa` (the 22 suites that read a changed file): green or the same reds as base / sparse-checkout gaps:
  site_sweep (warroom/brain/pillars links, identical in base), warp (doors table, Jarvis/Zenith/Kalshi head), fates + datacity (research/ data/
  missing here), labyrinth (exit code after 29/29), olympus_shell (see 8), olympus_themes (theme-slot sheets in planner/nq/kalshi/datacity/mind,
  the Gate Look row: same reds on base).
- Same red checks on the base commit (pre-existing, not from this branch): test_gate_page 91/92 (nq breadcrumb 'Go to'), test_home_fx 17/19
  (hero canvas: OlyPerf picks 'lite' here), test_me_hub (gate-nav '?v=me1', the Me tile, a click timeout), test_nav_pages (6-arena Home,
  Business arena, fx CLS rows), test_money_truth (research/business/payouts.csv not in the sparse checkout), smoke test_no_yahoo / test_atlas_deep
  (data/ not in the sparse checkout). Green after the Terminal URL change: test_olympus_org, test_art_pages, test_home_six, test_btn3d,
  test_stage3d, test_supercore, test_launch_kit.

## Which number comes from which file (GET only)
- Status line: bots = `world/worlddata.js` model (home.json + the PC post via `olympus/truth.js` withPcFeed); market open/closed = the clock
  (CME Globex, New York time, DST-correct, holidays not modelled); PC chip = the PC post time.
- Money (4 boxes, never added): `money/truth.json` realized.total / spent.confirmed_total / net.usd / open.total; drafts = spent.draft_total.
- Tiles: Trading = model accounts' today (+ "N of M accounts reporting", M = money/truth.json open items); Money = gate/home3.js next payout
  (the Terminal line) else payouts count; Brain = model thoughts; Cities = research/hub.json (else clio/hub.json); Kalshi = `kalshi/k8.json`;
  Jarvis = `nq/brief.json` headline; Plan = `omega/data/backlog.json`; Settings = `olympus/sla.json` freshness.
- Intel strip: NQ last = the PC post only (board.map.src = 'pc'); LIT / ATLAS = `edge.json`.
- Briefing: `business/decisions.json` (open cards), `nq/updates.json` (health watch), `nq/econ_calendar.json`, research/hub.json or clio/hub.json.
- Development Center: counts computed from backlog items (done = status exactly "done"); department names + budget from the file; hours = effort_h, labelled ESTIMATE.

## Data problems found (the pages already guard; fix at the source)
- `research/hub.json` was 404 on the live site (the lead's v270 now publishes research/): Home reads it first and falls back to `clio/hub.json`.
- `money/truth.json` still lists the unbought "Rapid EOD 50K (#3)" (open.items + spent.questions); `nq/updates.json` has `acct:rapid3`,
  `slot:empty` and "Rapid EOD 50K" lines: Home / Dev Center hide all of them (one regex, same in both).
- Cloud `home.json` board.map price disagreed with the PC post by ~1,000 points: Home shows NQ only from the PC post.
- The latest PC post was "trimmed" (no accounts list): only 2 accounts report, so the Trading tile says "2 of 5 accounts reporting".
- `omega/data/backlog.json` (docs helper, on omega since e9f8afaf4: 511 items, 12 done, 34 moving, 23 blocked) has no `built` time (the page
  says "plan file · no build time") and uses `departments`/`count` instead of the brief's `depts`/`n`: both shapes are read.
- `omega/data/shipped.json` does not exist yet: "Shipped tonight" says waiting for data until the landing writes it.

## Kit notes (not changed)
- On `gate/`, agora.css heading rules outrank kit `.o-h` / `.o-sheet h2`: omega-home.css re-declares them under `html.hx-imm`.
- The Dev Center pins HUD labels to the painting by copying kit.scene's cover + parallax math (`.dc-hud`); the vault helper did the same. A shared
  `scene().pin(x, y, html)` in the kit would remove both copies.
