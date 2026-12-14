# Data Port Infinity: build contract (lead, 2026-12-14)

The owner's directive: expand the Data department (bottom tab "Data") into the Data Port: a private intelligence platform in the
look of his original knowledge-graph picture. References and his full brief (scratchpad, NOT in the repo, never commit them):
`<S>/dp_ref/CLAUDE-PROMPT.md` (read it all), `<S>/dp_ref/references/00..09` (00 = the graph-quality authority, 07 = mobile home,
08 = graph + inspector, 09 = ORACLE mobile, 06/05 = wide layouts, 04 = extra home ideas, 01-03 = context + our current build).
`<S>` = /tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad.

## Look (design lock)
Near-black canvas #050608, panels #0C1015, borders #202730, text #F1F4F8, secondary #8A95A3, data lines #8DD7EA, bright/selected
#D8F8FF, gold #F1C14B only for branding and the ONE selected action (Ask ORACLE). Inter/system font, thin separators, 8-12 px corners,
compact spacing, touch targets >= 44 px. The data is the beauty: hundreds of fine translucent ice-blue lines, organic clusters,
brighter hubs, small muted labels. NO purple nebula, avatars, fantasy, thick neon, metallic spheres, game look, fake activity, or
perpetual random flashing. Shared tokens and components: `renaissance/dp/dp.css` (use the classes and `--dp-*` variables).
Each environment is its own full-screen analytical workspace in this language (not a recoloured knowledge graph).

## Pages and files
All under `tools/web_public/renaissance/`. Environment pages live in `dp/`, their data in `dp/data/`.

| Owner (helper) | Pages / front-end files | Builders (tools/dp/) -> data (renaissance/dp/data/) | Tests |
|---|---|---|---|
| dp-graph | `graph.html` `graph.js` `graph.css` (Knowledge Universe) | `tools/kgraph_build.py` -> `kgraph.json` | `tests/test_kgraph.py` |
| dp-home | `data.html` `data.js` `data.css` (Data Port home, ref 07), `dp/dp.css` `dp/dpshell.js` `dp/envs.js` (API frozen: add only), `dp/sources.html` `dp/sources.js` (source health) | `tools/data_brain_build.py` -> `databrain.json` | `tests/test_dp_home.py` |
| dp-ingest | `dp/streams.*` (Neural Streams), `dp/journal.*` (Learning Journal) | `learn.py` (the pipeline + permanent ledger in `research/dataport/`), -> `sources.json` `journal.json` `streams.json` | `tests/test_dp_ingest.py` |
| dp-ops | `dp/compute.*` (Supercomputer), `dp/upload.*` (Upload Center) | `compute_build.py` -> `compute.json`, `bridge_build.py` -> `bridge.json` (Nexus = the ChatGPT/Claude bridge: `handoff/`, `tools/bridge_sync.py`, `tools/web_public/bridge/`) | `tests/test_dp_ops.py` |
| dp-research | `dp/genome.*` `dp/matrix.*` `dp/market.*` `dp/evidence.*` | `genome_build.py` `matrix_build.py` `market_build.py` `evidence_build.py` -> same-name json | `tests/test_dp_research.py` |
| dp-strategy | `dp/capital.*` `dp/opportunity.*` `dp/decision.*` `dp/timeline.*` | `capital_build.py` `opportunity_build.py` `decision_build.py` `timeline_build.py` -> same-name json | `tests/test_dp_strategy.py` |
| dp-oracle | `dp/oracle.*`, `dp/oraclecore.js` (pure retrieval, node-testable) | `oracle_build.py` -> `oracle_index.json` `briefing.json` | `tests/test_dp_oracle.py` |

`dp/<id>.*` = `dp/<id>.html` + `dp/<id>.js` (+ optional `dp/<id>.css`). Never edit another helper's files. Shared files are lead-only:
`tools/web_public/sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, `olympus.js`, `tools/ship.py`, `tests/run_area.py`,
`STATE.md`. Tell the lead what to wire (new files for the worker cache, builders for ship, test names for the "olympus" area).

## Page skeleton
```html
<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#050608"><meta name="color-scheme" content="dark"><meta name="robots" content="noindex">
<title>Research Genome · Data Port</title>
<link rel="stylesheet" href="dp.css?v=1"><link rel="stylesheet" href="genome.css?v=1"></head>
<body><main class="dp-page"></main><script type="module" src="genome.js?v=1"></script></body></html>
```
```js
import { mountShell, load, esc, fmt, usd, ago, icon, h, motion, whileVisible, sourceLine } from './dpshell.js?v=1';
const { main } = mountShell({ id: 'genome' });        // header (back, title, Ask ORACLE, Journal) + the global 6-tab bar
const doc = await load('genome');                     // null when missing: show .dp-empty saying what is missing and why
```
New files start at `?v=1`; `tools/bump_versions.py` moves tags at landing. Module imports carry the `?v=` too.

## Data rules (owner: "use actual data, never hardcode the mockup numbers")
- Every number comes from a real file in the repo or the site. Mockup figures (1,023 notes, 309 trades, "Uncertainty 0.21", etc.)
  are illustrations: never copy them. Missing is shown as missing, never as 0. Correlation is not proof.
- No invented confidence scores, progress bars, agent activity, worker states or GPU/server figures. A worker not heard from is
  shown as "not heard from since <time>", never "running".
- Simulated / evaluation balances are kept apart from real money everywhere (Capital Network especially). MFFU sim-funded accounts
  start at $0 (profit shown as the balance). Prop prices: the owner's real prices only (docs/ACCOUNT_RULES.md, research/lit/mffu_rules.json).
- Knowledge ingestion is indexing, never "AI training". Say what a step really did (counted, checked, linked, rejected).
- Builders: `python tools/dp/<x>_build.py` writes, `--check` exits 1 when stale. Use `tools/dp/common.py` (`main(name, build)`,
  `publish`, `clean`): it drops WHOLE records that name the hidden bot or leak private data. Deterministic output: no wall-clock
  time; stamp `asof` from the newest input date. Prefer lists of dicts (records) over positional rows.
- Each data file carries `{"v":1, "asof": "...", "src": ["files it read"], ...}` so pages can show a source line.

## Privacy (the repo AND the site are public)
Never publish: account ids or account names beyond the public labels the site already uses (Zlarior 50K, ATLAS 25K, Rapid EOD 25K...),
the owner's name/email/handles, raw price/feed data, PC live fills, secrets, private artifact links. Never name the hidden bot
(engine/hidden_bots.hidden(); currently one) anywhere on the site, in page text, data, comments or tests' fixtures that ship. common.publish
enforces the data side; page text is on you. Uploaded files (Upload Center) stay on the phone (IndexedDB) unless the owner sends them.

## Motion
`html[data-dp-motion]` = full | reduced | static (dpshell.motion; default follows Reduce Motion). Static = no animation at all.
Pause rendering while hidden (`whileVisible`). Keep node positions stable (precomputed layouts, no live force layout on the phone).
Particles / pulses only for real events (a real job, a real new record, a real revision), never ambient fake activity.

## Tests and screenshots
- `python tests/smoke.py` first. Your own `tests/test_dp_<x>.py`: static checks + node checks of pure modules + a browser pass
  (Playwright, under `flock -w 2400 /tmp/olympus_browser.lock`): every page you own at 393x852 (primary) and 375/390/402/430,
  0 console errors, 0 sideways scroll, every tap >= 44 px (the element's own box), nothing under the tab bar, real data shown.
- Also run `tests/test_no_blitz_public.py` before reporting. Never run test_win_scripts.
- After browser runs: `git checkout -- docs/shots data/ tools/web_hub_snapshot.json` (tests rewrite them; never commit them).
- Screenshots at deviceScaleFactor 2 into `<S>/dp_shots/<helper>_<page>_<width>.png`, plus `<S>/dp_shots/<helper>_side_<ref>.png`
  side by side with the matching reference where one exists. Do not touch the reference files.
- Commit on your own branch (`day-dp-<helper>`) with the session trailers; never push; never `git add -A`, `stash`, `reset`, or
  `checkout -- .`. Report: files, commits, test results, screenshots, honest gaps.

## Phases (owner's order) and approval
1 graph parity + mobile interactions, 2 home + inspector, 3 ingestion + Neural Streams + Supercomputer, 4 Research Genome + learning
+ ORACLE, 5 the rest. Environments with no mockup are first versions for the owner's visual approval: build them complete and real,
then the lead sends screenshots before more is added. Production: never touch live trading code, strategies, risk, orders, the bot,
`live_model*.json`, `server.py`, `engine/` trading modules. No purchases, no paid services, no outreach.
