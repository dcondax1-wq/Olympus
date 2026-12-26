# WIRE: d-core (Data's core, the landing, the hub shell)

## Pages
| Page | Title | One plain line |
|---|---|---|
| `renaissance/data.html` | Data | Your briefing first, then every hub in its room |
| `renaissance/hub.html?id=<id>` | the hub's own name | One shell for every hub |

## Inventory (what the data allows today): 84 hubs = 49 live, 24 partial, 11 waiting
The brief's 70, plus Briefings, the ten 3D hubs, the Data room, the giant (largest picture on the page, top of Knowledge) and Deep Field (`deepfield/`, dead until its folder lands). Every other one opens. The 11 waiting say what they need.

## The lead does, at landing
0. This branch already holds `pc` as of f415760ac.
1. Merge d-core FIRST, then the other lanes: they carry a copy of my first push. For `intel/{core,metrics,landing}.js`, `core.css, hub.css, landing.css, registry.json, README.md, events.json, sources.json`, `hub.html/js`, `data.*`: take THIS branch's version.
2. After the merge run `python -X utf8 tools/intel_build.py`. It lists which hubs have their own page (`mods`) and which shared files are there (`kit`). Without this run the Data page shows only registry numbers, not the lanes' live previews, and not the briefing row.
3. Put the same command in ship before the publish (about 4 s, needs git history; an old day is kept from the last file, so a shallow clone loses nothing).
4. `python tools/data_flow.py --write`: `tests/test_data_flow.py` part b lists files without a row, 13 with my branch. Some are the site's older files that my metrics now read.
5. Precache in `sw.js`: `renaissance/hub.html`, `hub.js`, `intel/core.js`, `metrics.js`, `landing.js`, `core.css`, `hub.css`, `landing.css`, `registry.json`, `events.json`, `sources.json`; `data.css` is now `?v=16`.
6. `run_area.py`: add `d_core` to the olympus area. The hub files' `?v=1` must stay `?v=1` for `core.js`: a second address is a second copy.

## Tests
`python -X utf8 -m tests.test_d_core` (1 s), `--browser` (about 12 s). Not changed: test_data_home, test_kgraph, test_data_hubs.

## Kept
The thread field, the film intro, what changed, the bell, the ten hubs, the Data room, the graph, the sources fold: same ids, same links, there without a script.

## Open
- `docs/projects/DATA.md` views: all six are in, plus Arrange. Rearranging is by up / down buttons, not dragging.
- `test_feel`: one tap-speed check on `ledger/index.html` read 144 ms against a limit of 100 while three suites shared the CPU. Not a page of mine; not re-checked alone.
- The Observatory link works once d-view is merged.
- d-ops' `olympus-evolution` hub is 1 px too wide at 402 px (seen with all lanes together).
- NQ says Dec 23 in my numbers and Dec 22 in d-trade's NQ preview: two source files, each shows its own date.
- "Needs you" reads the public to-do list (`olympus.decisions`), overdue tasks and call-backs. It does not know what was answered in chat.
