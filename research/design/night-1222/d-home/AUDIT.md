# d-home audit, night 12-22 (390x844, dark + light)

Before shots in `before/`, after shots in `after/` (JPEG, full page). Numbers come from a local site build, so every
card shows real data. "Small" = text nodes under 13 px.

| page | worst problems before | fix | after |
|---|---|---|---|
| Money center `renaissance/money.html` | 1. tiny UPPERCASE mono labels everywhere (171 text nodes under 13 px). 2. corner brackets, "> " prompts, flicker + scan-line reveal, glowing segmented bars: too many effects. 3. boxes inside boxes | `money-hud.css` calm pass (page-scoped `.mh`): Inter with tabular figures, sentence-case labels at 13 px+, rounded panels, no brackets / prompts / glows, plain bars, a 240 ms fade instead of the flicker; the pink wave stays as the ONE ambient effect, faded away from the title | 34 small nodes left (SVG chart ticks); calm in both themes |
| Business `business/index.html` | 1. 16,700 px tall: every section at full size. 2. twelve page doors as twelve boxes. 3. no clear first thing | the twelve doors are one list with hairlines; the long tail (each idea, the 9 models, ideas, costs, prices, start plan, rules) folds under one "More" (`#bizMore`); accounts, vault, money at a glance, do this week, trading, ready, side work stay open | 5,960 px; every id, number and link kept |
| Home `renaissance/home.html` (wallet) | 1. a glow on every card + seven staggered sheen loops. 2. the "Picks can lose money" safety line at 10.5 px and cut off. 3. glowing dots / chart button | `wallet.css` + `pfcard.css` calm pass: no outer glows, fainter line pattern, the sheen only on the front card (one ambient effect), flat dots, the safety line 13 px and wrapping | 19 small nodes left (bot light + rooms list, not my files) |
| Ledger `ledger/index.html` | 1. the 3D vault drawn as a hard dark square. 2. in light mode the same dark square on white. 3. the + button covers the last lines | vault fades out on every side; in light mode it steps aside and the money card moves up; 112 px room at the end | clean in both themes |
| obsidian.css (money / home skin) | tags, pills, tile labels, dates at 10.5 to 12.5 px; uppercase tags | all text 13 px, tags sentence case; `tools/neon_skin.py light` re-run | - |
| More `renaissance/more.html`, Settings `settings/`, Personal | already calm and readable; More's top is the JARVIS reactor (d-jarvis lane) | left as is | - |

Clipped "overflow" entries in the shot log (`.bl-r`, `#t-list`, chip rows) are inside horizontal scrollers: no page scrolls sideways.
