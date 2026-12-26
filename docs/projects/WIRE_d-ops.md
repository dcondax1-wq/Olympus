# WIRE d-ops: hubs of Olympus (1), JARVIS (2), Knowledge (7)
Branch `night-1225-d-ops`, built on d-core `8a91dbe0`. 21 modules in `renaissance/intel/hubs/`, one kit (`ops-kit.js`), one css (`ops.css`), 12 data files `intel/data/ops-*.json`.

## The lead must do
1. `intel/registry.json`, `knowledge-graph`: remove `"href"`, add `"module": "hubs/knowledge-graph.js"`. Until then the shell sends the owner to the 3D map (my page links to it).
2. `ai-operations`: state `needs` to `partial`, needs: "Tokens and answer times per AI, which nothing writes down".
3. Night job and before each publish: `python -X utf8 tools/intel_ops_build.py` (standard library; `--check` = red / green, also stops on private words). It reads git history: on a shallow clone it keeps the older days and adds the new ones; `--git <full clone>` rebuilds them all.
4. Precache: `intel/hubs/*.js`, `intel/hubs/ops.css`. Data files network first; the largest are `ops-vault.json` (about 370 KB) and `ops-lessons.json` (about 220 KB), so do not precache those two.
5. Test: `tests/test_d_ops.py` (a few seconds, no network).

## What each stores on the phone
`intel.ops.v1`: own monthly costs, minutes per job, own questions, kept notes, hidden ideas. `jarvis-memory` edits JARVIS's own two stores (`jarvis.assistant.v1`, `jarvis.memory.v1`), reads the row fresh first, and can undo the last change. No key is ever shown.

## Open issues found on the way (not mine to fix)
- `brain/learn.json`: the night learner writes the same lesson as dropped AND taken back on the same day, with the same numbers (11 of 12 lessons). See `engine/market_learn.py update_journal`; probably two runs that see different lesson lists. JARVIS learning says it openly.
- Six account numbers in `business/accounts.json`, `kgraph.json` and `nq/updates.json` are older than the Board (up to $688 off). Data health lists them.
- `kgraph.json` still names some notes with the old Greek names; my page drops them on screen only.
- The floating JARVIS circle can cover the shell's ask button on hub.html at 402 px.
- Not measured anywhere, so shown as "not measured": JARVIS answer times, corrections, AI tokens, phone errors, PC disk and memory.
