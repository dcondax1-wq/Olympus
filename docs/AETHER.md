# AETHER (preview, 2026-12-14)

The owner's ChatGPT spec package "Project AETHER" (replace JARVIS with AETHER). Status: **preview only**. JARVIS stays the main
assistant until the owner says AETHER replaces it. Read-only: AETHER never trades, arms, sizes, deploys, spends or contacts anyone.

| Part | Status |
|---|---|
| Core shell (layout, type, rings, wave, states) | TESTED: `tools/web_public/aether/` = the package's reference layout, 0 px off its render, 0.3-0.6% off the 3 baselines (font smoothing; limit 1%) |
| 3D Core art | BLOCKED: the package's original 3D art was missing; final art needs the owner's reference images + approval (no lookalikes) |
| Live brain | PROTOTYPE on real records: answers from the Olympus model (ren-live.js) with sources; open questions go to Claude |
| Cortex / Machine / Memory tabs | PROTOTYPE on real records (accounts, trades, money, decisions, PC telemetry, this phone's history) |
| Intelligence Center, voice route, long memory | PLANNED |

## Two ways to open it
- Site: `/aether/` (no link yet). Live data; Claude answers through a claude.ai hand-off link (free on the owner's plan).
- Claude app (free Claude answers): `python tools/aether_artifact.py <out>` builds one self-contained page (bundle + a snapshot of the
  live data + 151 privacy-masked docs from `docs/`, STATE.md, STRATEGY.md); Claude publishes it as a **private** artifact with
  capabilities `sample`, `tts`, `dictation`. There Claude answers on the owner's own plan (no API bill); "Think" = deep tier with
  `search_olympus_docs` / `read_olympus_doc` tools. The page has no network: rebuild + republish to refresh the snapshot.

## Rules
- Never put the reference HTML in the repo (it has the owner's first name). Fixture mode (`?fixture=idle|listening|speaking|researching`)
  shows the reference texts without it.
- Docs pack = `docs/**/*.md` through `tools/site_privacy` masks (git canaries + the email user part); a doc with a finding is left out.
- Test: `python -X utf8 -m tests.test_aether` (browser; run under `flock -w 2400 /tmp/olympus_browser.lock`), area `olympus`.
