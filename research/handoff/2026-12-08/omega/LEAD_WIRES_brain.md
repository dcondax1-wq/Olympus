# LEAD WIRES: helper BRAIN (branch night-omega-brain)

Pages (all under `tools/web_public/omega/`, ES modules on kit.js; nothing in the kit or the never-edit list touched; all nav `intel`):
- `prometheus.html/.js/.css` + `prometheus-gl.js`: PROMETHEUS, the central brain (art bg-prometheus; three.js r160 from `../jarvis/three.module.min.js`,
  bloom from `../olympus/three-addons/`; 2D fallback with `?gl=0`, no WebGL or a lost context).
- `genesis.html/.js/.css`: GENESIS, the discovery lab (art bg-genesis + sq-terrain inside the map).
- `poseidon.html/.js/.css`: POSEIDON, the liquidity ocean (art sq-poseidon, kept BLUE, blue motes, cyan glows).
- `reactor.html/.js/.css`: REACTOR, the research engine (art bg-reactor; a 24-hour job clock drawn round the painted core).
- shared by the four: `cortex.js` (the data layer: PC post via pc_feed.js, accounts via olympus/truth.js, Research Hub, atomic tests, brain regions).
- test: `tests/test_omega_brain.py` (static + Playwright on SAMPLE files via page.route, no network; `--static` skips the browser). 28/28.

## Wiring the lead owns
1. **Publish list** (`tools/build_web_dashboard.py` app tuple, line ~1243): add `"omega"` (with `omega/data/`, `omega/art/`) if not there yet, and
   `"research"`: `research/hub.json` is **404 on the live site** today. The pages fall back to `clio/hub.json` (same items, older shape), so nothing
   breaks, but the Research Hub's own file is the better source (it has `date` per item for the 14-day counts).
2. **`omega/data/atomic.json`**: Genesis and Prometheus (Validation Engine region) read it; until it is published they say "waiting for data".
3. **sw.js app dir / precache**: `omega/prometheus.*`, `omega/prometheus-gl.js`, `omega/genesis.*`, `omega/poseidon.*`, `omega/reactor.*`, `omega/cortex.js`
   (art already in `omega/art/`: bg-prometheus, bg-genesis, bg-reactor 430 + 860; sq-poseidon, sq-terrain 512 + 256).
4. **gate-catalog / gateway + docs/OLYMPUS_MAP.md rows**: Prometheus `omega/prometheus.html` "the central brain" (bottom-nav Intelligence target),
   Genesis `omega/genesis.html` "the discovery lab", Poseidon `omega/poseidon.html` "order flow: the liquidity ocean", Reactor `omega/reactor.html`
   "the research engine: what ran overnight". Suggested tiles: tile-brain (Prometheus), sq-terrain (Genesis), sq-poseidon (Poseidon), bg-reactor crop or tile-jarvis (Reactor).
5. **Cache-busting**: pages load `cortex.js?v=1`, `prometheus-gl.js?v=1`, `<page>.js?v=1`, `<page>.css?v=1`; bump on the next change.
6. **Old pages -> new** (optional nav links): `brain/` and `nq/market.html` -> Prometheus (both are linked FROM it); `nq/orderflow.html` -> Poseidon;
   `clio/` -> Genesis; `olympus/` SLA / jobs cards -> Reactor.

## Files each page reads (GET only, nothing posts)
- Prometheus: the PC post (pc_feed.js + status_feed.json, overlay like truth.js withPcFeed), `home.json`, `nq/updates.json`, `nq/data_health.json`,
  `nq/econ_calendar.json`, `nq/of_days.json`, `research/hub.json` (else `clio/hub.json`), `omega/data/atomic.json`.
- Genesis: `research/hub.json` (else `clio/hub.json`), `omega/data/atomic.json`.
- Poseidon: `nq/of_strip.json` (newest day's 5-minute footprint), `nq/of_days.json` (one row per day), `nq/of_room.json` (paper verdicts), the PC post `ods` block.
- Reactor: `research/hub.json` (else `clio/hub.json`), `brain/learn.json`, `edge.json`, `nq/updates.json`, `olympus/sla.json`, `nq/of_days.json`,
  `nq/of_room.json`, `nq/hubs/scores.json`, `cronos/status.json`. The job SCHEDULES are constants in reactor.js, copied from the scheduled tasks on
  2026-12-08 (learning 20:47 ET Mon-Fri, harvest 20:07 daily, hub keeper 21:41 Sun-Thu, CRONOS 23:30 Mon-Fri, weekly Sun 18:41, finder 09:30-21:30
  every 3 h, health watch hourly :41, PC silent watch :17 in market hours). If a schedule changes, edit the JOBS table at the top of reactor.js.

## Data problems seen tonight (the pages already guard; fix at the source)
- `research/hub.json` 404 live (see 1.). `clio/hub.json` built 2026-11-28: the nightly learning has not shipped a new hub since (STATE says fixed 12-07).
- `cronos/status.json` live = `published: false, tasks: null`: Reactor says "no job log published yet"; the first CRONOS run is tonight 23:30 ET.
- `nq/of_strip.json` newest day is 2026-11-26 (Thanksgiving, a short thin session: 24,854 lots, 5% of the median day); `of_days.json` made Dec 2.
  Poseidon says so (holiday + thin-day note, "Day 11 d ago · old" chip).
- `brain/learn.json` has no `built` field (only `built_from`): olympus/sla.json marks it "nodate"; Reactor reads `built_from`.
- The PC post has no account list in its lite form, so Prometheus' risk region publishes room for 2 accounts and counts the rest from NinjaTrader rows.

## Kit notes (kit not changed; page CSS covers it)
- `.o-sheet h2` gets `padding-right: 46px` in prometheus.css (a long title ran under the close button); worth moving into kit.css.
- `[hidden]` loses to any `display:` rule; pages add `[hidden]{display:none!important}` for their own elements. A kit-wide rule would help.

Screenshots (on disk in this worktree, NOT committed: `.gitignore` line 422 ignores `research/handoff/**/shots*/`):
`research/handoff/2026-12-08/omega/shots/<page>-imm.jpg` / `-term.jpg` (393 x 852 viewport) + `<page>-full.jpg` (one full page each), 37-238 KB.
