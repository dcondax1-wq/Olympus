# WIRE: a-pages (the nine Deep Field research pages)

Files: `tools/web_public/atlaslab/pages/` `_kit.js _strategy.js pages.css` + one module a page. The shell already routes to them by id; nothing to add there.

| Page | Route | One plain line |
|---|---|---|
| Strategy Evolution | `#/evolution?id=S0965` | Where every idea came from, what was changed, and which branches died. |
| Market Intelligence | `#/market` | What kind of market this is, how unusual that is, and what is changing. |
| Historical Memory | `#/memory?d=2026-12-23` | The earlier sessions that looked most like a chosen one, and what came next. |
| Market Replay | `#/replay?d=2026-12-23` | A real session bar by bar with the future hidden. |
| The Unknown | `#/unknown` | Strange things in the data, and whether they lasted. |
| The Skeptic | `#/skeptic` | Every promising idea on trial. |
| Knowledge Graph | `#/graph` | How strategies, facts, setups and questions connect. |
| Research Journal | `#/journal` | Everything learned, in order, failures included. |
| Research Inbox | `#/inbox` | Outside papers, unproven until tested here on NQ. |

All paths are relative, so the folder can be renamed (it must stay one level under `tools/web_public/`); the test finds it by content.

**Reads** `data/`: sessions, features, regimes, similar, strategies, skeptic, unknown, graph, journal, inbox. Replay reads the site's existing `nq/replay/index.json` + `<day>.json`. A missing file gives a calm empty page.
**Saves on this device only:** `atlaslab.replay.v1`, `atlaslab.inbox.v1`.
**Precache (sw.js):** the twelve files in the folder that are ours: `_kit.js _strategy.js pages.css evolution.js market.js memory.js replay.js unknown.js skeptic.js graph.js journal.js inbox.js`. Leave the big data files to the network-first path.
**Test:** `node tests/test_atlas_pages.mjs` (about 5 s, own small page, shell not needed). Fixtures: `tests/atlas_pages_fixtures.mjs` (test data only, never on the site).

## Open
- `data/inbox.json` had not been pushed by any lane when this was written, so the Inbox was only seen with test data. It reads `items[{id,title,authors,date,source,url,summary,hypothesis}]`.
- Replay covers the 24 sessions already on the site (Nov 20 to Dec 23, 2026). Nov 26, Nov 27 and Dec 23 stop early (12:55 to 15:15); the page says where the recording ends and scores a call there.
- Checked in Chromium at 402x874 and 1440x900, dark and light. Pinch and drag on the tree and the graph tested with simulated touches. Not checked on a real iPhone.
- `tools/gold_scan.py` (the browser colour scan) could not run in this container (Python playwright is missing). The static gold and no-Greek checks pass.
