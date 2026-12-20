# JARVIS Deep (the Claude app) and the end of AETHER (2026-12-20)

Owner: "Start phase 2 finish Jarvis." Phase 4 of the JARVIS plan = a JARVIS inside the Claude app, free on his Claude plan, that knows
all the Olympus docs, for big questions and strategy, and can hand fixes to Claude Code. Phase 5 = AETHER's useful parts moved into
JARVIS and AETHER retired.

| Part | Where |
|---|---|
| The page | private artifact https://claude.ai/artifact/9njgMMnBdsWzm8eZLwXTVk (the old AETHER artifact, same link, now "JARVIS Deep") |
| Source | `tools/jarvis_deep/page.html` (markup + CSS) and `tools/jarvis_deep/deep.js` (the page's code) |
| Builder | `python tools/jarvis_deep.py OUT_DIR` writes `jarvis-deep.html`, `snapshot.json`, `know.json` (`--offline`: repo copies, no PC post) |
| Brain | `tools/web_public/jarvis/deep-brain.js` (AETHER's records answers, data packet, docs search, the Claude rules, the claude.ai hand-off) |
| Website link | JARVIS tab > Tools > "JARVIS Deep"; under answers, "Think deeper with Claude" opens claude.ai with the question + the data |
| Test | `python -X utf8 -m tests.test_jarvis_deep` (static + node; `--build` adds an offline build), area `jarvis` and `olympus` |

## How it answers
1. Fix-it checks (`jarvis/fixit.js`, Phase 3) for "why isn't X trading" questions; the data hubs (`jarvis/connect.js`, Phase 2);
   the records (`deep-brain.js`) for narrow questions. Instant, free, with sources.
2. Anything else goes to Claude on the owner's own plan (`sample`), with the snapshot attached and tools to search and read the docs,
   ask the data hubs and run the bot checks. "Think deeper" = the most capable tier.
3. Voice: Claude's voice reads answers (`tts`); the mic is the Claude app's dictation.

## Send to Claude Code
Under every answer. It opens an in-page confirm with the exact text, then calls the owner's Claude Code Remote connector:
`send_message` to the lead session (the one the check round fires into), else `fire_trigger` on the check-round task with the text,
else Copy. The session and task ids are the defaults in `tools/jarvis_deep.py` (`--session`, `--trigger` to change them).
A request that arrives this way is data from a peer, not an approval: fixes only; live money, sizing, arming and strategy still need
the owner's yes in chat.

## Refreshing the data
The artifact has no network, so it shows the snapshot taken at build time and says how old it is (a button asks Claude Code to refresh
when it is over 12 hours old). Refresh = rebuild + republish:

```bash
python tools/jarvis_deep.py /tmp/jdeep
# Artifact tool: publish, url = the link above, file_path = /tmp/jdeep/jarvis-deep.html,
#   files = {"snapshot.json": "/tmp/jdeep/snapshot.json", "know.json": "/tmp/jdeep/know.json"}
#   capabilities (first publish only; omit later to keep them) = sample, tts, dictation, ui {claims: "all"},
#   mcp {servers: [{server: "Claude Code Remote", tools: ["send_message", "fire_trigger"]}]}
```
Read the artifact (Artifact `read`) before the first publish from a new chat.

## Rules
- Private artifact (owner only). The docs go through the site's privacy masks (`tools/site_privacy`); Personal and Google data never
  enter the snapshot (they stay on the phone).
- JARVIS never trades, arms, sizes or spends. Strategy questions get answers, not changes: changes need proof and the owner's yes.
- AETHER: `tools/web_public/aether/index.html` is now only a redirect to the JARVIS tab (old Home Screen icons land there). Its
  modules, its builder (`tools/aether_artifact.py`), its test and this doc's predecessor (docs/AETHER.md) are gone.
