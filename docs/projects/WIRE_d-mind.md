# WIRE: lane d-mind (branch night-1225-d-mind)

Built on d-core's shell (no core file edited). The registry already lists every page below.

| Page | Title | One plain line |
|---|---|---|
| `renaissance/hub.html?id=connections` | Connections | What moves together in your days, and how sure that is |
| `renaissance/hub.html?id=opportunity-radar` | Opportunity radar | What is worth doing next, by effort and benefit |
| `renaissance/hub.html?id=anomalies` | Anomalies | What is out of the ordinary, against your own past |
| `renaissance/hub.html?id=bottlenecks` | Bottlenecks | What holds you up, and the next step |
| `renaissance/hub.html?id=priorities` | Priorities | What comes first, with every point shown |
| `renaissance/hub.html?id=executive` | Executive read | Everything on one page, plus your saved dashboards (`&ws=<id>`) |
| `renaissance/hub.html?id=briefings` | Briefings | Morning, evening, week, month (`&brief=morning`) |

The ask bar needs no wiring: `hub.js` calls `intel/ask.js` `open()`. The landing can call `intel/briefs.js` `make('now', core)`.

## Precache (all under `renaissance/intel/`)
`mind.js judge.js briefs.js ask.js mindui.js mind.css` and `hubs/` `connections.js opportunity-radar.js anomalies.js bottlenecks.js priorities.js executive.js briefings.js workspace.js`.
They import, read only: `renaissance/plancore.js`, `renaissance/fincore.js`, `agency/agencycore.js`, `agency/callcore.js`, `agency/offers/offerscore.js`, `journal/journalcore.js`; `jarvis/chain.js` only when a public question has no answer here.

## Tests
`node tests/test_d_mind.mjs` (1 second, no network). Fixtures: `tests/fixtures/d_mind_phone.mjs` (all names invented), `d_mind_questions*.mjs`.

## Ask bar: the honest score
Four banks, 100 questions, on the made-up phone. The first score is what counts; the later score is after fixing against the same questions.

| Bank | First try | Now |
|---|---|---|
| 1: 40 questions, 28 of them from the brief | 31 of 40 | 40 |
| 2: 20 loose phrasings | 8 of 20 | 20 |
| 3: 20 loose phrasings | 8 of 20 (one crash, fixed) | 20 |
| 4: 20 loose phrasings | 8 of 20 (5 of the misses were wrong answers, fixed) | 20 |

So: the brief's own questions work; a loosely worded new question got a right answer about 4 times in 10. Most other times it says it is not on file.
JARVIS was a stand-in in these banks; no question was scored on JARVIS's own answers.

## Decisions made here
- "Holds up" needs under 5% chance of even one lucky pair among all pairs tried, 20 days, and the same direction in both halves. On the made-up phone the one planted link is found and the random ones are not.
- A question is private unless it names a public subject (NQ, LIT, ATLAS, Kalshi, Olympus and so on). Private ones are never passed to JARVIS. No AI is called from the ask bar at all. When a public question goes to JARVIS, its existing code also reads the PC status feed on ntfy.sh (read only, no question text in the address).
- What this phone's stores hold is read, never written. New keys: `intel.briefs.v1`, `intel.mind.v1`, `intel.workspaces.v1`.

## Open issues
- `money/truth.json` is not in the repo copy, so payouts and fees were not checked here; the pages say so when it is missing.
- Not tested on a real iPhone, and not on the owner's own data: nobody here can see it.
- The "Home" JARVIS dot covers the ask button at some scroll spots on hub pages (shell or dot script, not this lane).
- One event in `events.json` is filed as research but is about the PC desktop; hidden in this lane's research lists, still in the shell's.
- Not recorded anywhere yet, and said so: time per client, time JARVIS saves, AI costs, ads, sleep.
