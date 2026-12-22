# Design wave night 12-22: retouch every screen (the brief)

Owner 2026-12-21 22:45 ET: "Some things on the dashboard don't look as good as they should. Some things look over congested. The
spiders, too many effects. Like everything needs to be fixed, retouched, revamped. Lock in and make it look professional, good, and
well made."

You are one design lane for the Olympus lead (session_0157vZy9yroQd2RyVxNCbDwo). Read CLAUDE.md first (its look rules are hard rules).
Load the `designfit-craft:designfit-craft` skill (or `frontend-design`) before you change anything.

## The standard: a real product made by a team that cares
- **Decongest.** One clear thing to look at first on every screen, then two or three supporting things. Cut or fold away the rest
  (a "More" disclosure, a second tab, a smaller line). Fewer boxes: group with space and hairlines, not a card inside a card.
- **Calm motion.** At most ONE ambient effect per screen (a slow glow, a gentle drift), none behind text. Every other motion answers
  "what caused this?" (a tap, new data). No stacked particles + glow + shimmer + scanlines. 60 fps on an iPhone: transform / opacity
  only, nothing animated under blur or blend. `prefers-reduced-motion`: a short fade instead.
- **Type and spacing.** One spacing scale (4, 8, 12, 16, 24, 32, 48), one type scale with real jumps, no text under 13px, numbers
  in tabular figures, labels in sentence case. Plain words, no jargon the owner would not say.
- **Keep every fact.** Never drop a number, a data binding, a link, a test hook (ids / data- attributes) or a page. Reorganize, do not delete.

## Hard look rules (CLAUDE.md; guards in tests)
No gold anywhere (`tests/test_no_gold.py`). No Greek theme, no serif, no purple backgrounds (`tests/test_no_greek_theme.py`). Each area
keeps its CURRENT theme: trading = `renaissance/base.css` + `twowords.css` (ice blue accent); Home / money = `obsidian.css` (black cards,
white in light mode, neon purple only as lines / glow / accent; run `python tools/neon_skin.py light` after editing those pages); accounts =
`galaxy.css` + `hq.css`; planner = `wc.css`; websites = `modern.css`. A light/dark button on every page (`renaissance/theme.js`,
`tests/test_theme_switch.py`). Films and 3D views stay dark.

## Who owns what (so 5 lanes never collide)
| lane | area (start from the live app's Home, follow its card; `docs/OLYMPUS_MAP.md`, `tools/web_public/olympus/gate-catalog.js`) | shared file only this lane may edit |
|---|---|---|
| d-home | the Home card stack (`tools/web_public/index.html`, `deckcore.js`), Money / business pages, Settings / More | `obsidian.css` |
| d-trading | the Trading card: `nq/` (bots, chart, Quant Terminal, Market Brain, brains), `trading/`, the accounts pages (galaxy / hq), `business/mffu.html` | `renaissance/base.css`, `twowords.css`, `galaxy.css`, `hq.css` |
| d-data | the Data card and its hubs / Data room, EXCEPT spiders and Scout | none (page-local CSS only) |
| d-spiders | spiders, Spider Picks, Scout crawler / vault / wall: "too many effects" is aimed here: strip to one calm effect | none |
| d-jarvis | JARVIS, the planner (Weekly Command), Agency / websites | `wc.css`, `modern.css` |
Need a change in a shared file you do not own: write it in your report, the lead applies it. Never edit `sw.js`,
`tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table (lead only); list any new file that needs wiring.

## How to work
1. BEFORE: screenshot every page in your area at 390x844 (iPhone), dark and light, into `research/design/night-1222/<lane>/before/`
   (Chromium + Playwright are installed; `docs/shots` is the golden-shot folder of the tests: never commit changes there).
2. Write `research/design/night-1222/<lane>/AUDIT.md`: per page, the 1-3 worst problems (congested / too many effects / misaligned /
   low contrast / overflow / unclear first thing). Fix the worst pages first.
3. Fix. Then AFTER shots in `.../after/` and check them yourself (no overflow at 390px, nothing cut off, text readable in both themes).
4. `python tools/bump_versions.py --apply --base origin/pc` then `--check`; `python -X utf8 tools/site_checks.py` ("all fine");
   `python tests/smoke.py`; `python tests/run_area.py <area> --changed origin/pc` for every area you touched (it takes the browser lock).
   `git checkout -- docs/shots data/GEX_1d.csv tools/web_hub_snapshot.json` before committing.
5. Commit on your branch `night-1222-<lane>` and push there (never to pc).

## Report
send_message to session_0157vZy9yroQd2RyVxNCbDwo: branch + last commit, pages changed (before -> after in one line each), tests
run and their result, anything the lead must wire or apply in a shared file. Short and plain.
