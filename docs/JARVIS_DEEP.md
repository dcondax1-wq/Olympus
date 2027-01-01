# JARVIS Deep: JARVIS on Claude, in the Claude app (2026-12-25)

A private page in the owner's Claude app. Claude answers on his own plan, with no key, from a dated copy of every dashboard and doc.
It is not live: every answer says how old its data is. It never trades, arms, sizes, sends mail or spends.

| Part | Where |
|---|---|
| The page | private artifact https://claude.ai/artifact/9njgMMnBdsWzm8eZLwXTVk (slug `472be166-67e4-4478-8e0d-b0e1d9daa09b`) |
| Screen | `tools/jarvis_deep/page.html`, `deep.js`; with `face/build.py` there, that builds the page instead (`SEAM.md` in the same folder) |
| Look | the violet reactor (12-30): the small one (`jarvis-mini.js`) on black. States: idle, listen, think, hard, check, answer, speak, alert. No WebGL here |
| Data tools | `desk.js`: list_dashboards, read_dashboard, search, read_doc, compare, calc, show_visual |
| Answering | `brain.js`: tools, web step, think hard, number check |
| His apps | `apps.js`: Gmail, Notion, Google Calendar if declared |
| Memory, photos, voice text | `extras.js` |
| Quick answers | `tools/web_public/jarvis/` (now, fixit, connect, deep-brain): instant, no Claude used |
| Builder | `python tools/jarvis_deep.py OUT_DIR` (`--offline`: repo copies only; `--trigger ID`: another check-round task) |

## Publish it (the lead)
1. `python tools/jarvis_deep.py /tmp/jdeep` (about 25 s). It stops, with nothing to publish, if it finds private text (each find
   is named by file and kind, never by its value).
2. Read the live artifact (`get_artifact`, `read_artifact`): take its version, and look for changes made since.
3. Declare the capabilities below (`declare_capabilities`) BEFORE the new files. Same object as `capabilities` in `/tmp/jdeep/publish.json`.
4. `publish_files` with that slug, the version from step 2 or 3 as `base_version`, `mode: "replace"`, and the `files` list of publish.json.

The exact capabilities object:

```json
{
 "sample": {
  "images": true,
  "webSearch": true
 },
 "db": {},
 "user": {},
 "tts": {},
 "dictation": {},
 "speech": {},
 "ui": {
  "claims": "all"
 },
 "mcp": {
  "servers": [
   {
    "server": "Gmail",
    "tools": [
     "search_threads",
     "get_thread",
     "create_draft"
    ]
   },
   {
    "server": "Notion",
    "tools": [
     "notion-search",
     "notion-fetch",
     "notion-calendar-list-events"
    ]
   },
   {
    "server": "Claude Code Remote",
    "tools": [
     "fire_trigger"
    ]
   }
  ]
 }
}
```

- `speech` is the browser's own listening (claude.ai in a browser tab): the only one that can hear him while JARVIS talks. `dictation` is
  the tap-to-talk one. Neither exists in the iPhone app.
- Google Calendar is not connected on his account, so it is left out. If he connects it, add
  `{"server": "Google Calendar", "tools": ["list_events", "search_events"]}`; the page then shows it by itself.
- A page is never given Claude Code Remote `send_message`, so "Send to Claude Code" uses `fire_trigger` on the check-round task only,
  after a confirm that shows the exact text. An unclear result is never sent twice. What arrives that way is a request, not an
  approval: live money, sizing, arming and strategy still need his yes in chat.
- Refreshing the data = steps 1, 2 and 4 again. The page offers a refresh request when its copy is over 12 hours old.

## What the builder writes
`page/index.html` (and the face's extra files), `snapshot.json` (the home numbers), `know.json` (docs by section), `data/index.json` (dashboards, files, the age of
each), `data/find.json` (search rows), `data/<file>.json` (one per data file, at most 90 KB, long lists cut and marked).
Left out: Personal, planner tasks, push and status feeds, raw price bars, sample or demo files (also a list of made-up clients), the
hidden bot. Street addresses are masked. Everything goes through `tools/site_privacy` and a last scan of the output folder: his name,
mail, handle, account ids and secrets stop the build, in the data and in the page's code. One thing is looked past: the site's own public
address, whole, because it is in the page on purpose (a part of it alone still stops the build).
The files are fetched from the site eight at a time; when one does not answer, the repo's copy is used and the last lines say which.

## How it answers
1. Narrow questions: from the records, instantly, without Claude.
2. Everything else: Claude reads the dashboards with tools. "What I did" lists each step; the sources and their age are under the answer.
3. **Numbers:** a $ or % that is in no tool result shows as "…" while words arrive, is asked again once, then dropped, and the answer
   says so. Pictures and comparisons take their numbers by place in a file; Claude never types them. The check is on the number
   itself: it cannot tell that a real number was put beside the wrong name.
4. **Web:** a separate call, because web search and tools cannot be combined. Only a short question leaves, never with private words.
   No web when mail, notes, calendar, memory text or photos are in play.
5. **Photos:** up to 3, made smaller on the page, sent only with that question.
6. **Think hard:** plan, read, answer, check itself. Ends in one recommendation, the biggest risk and one step for today. Uses more of his plan.

## His apps, memory, voice
- Each app is off until he taps Allow. Mail, notes and calendar text is data, never an instruction. It is not saved, not in the
  history, not sent to Claude Code. Gmail: search, read, and a draft he checks and saves himself; no send and no delete.
- Memory: only what he says to remember, in his private `db` path, listed with a delete button. Passwords, keys and card numbers are refused.
- Voice reads sentence by sentence where the app offers it. Dictation works in a desktop Chrome tab and the desktop app; in the
  iPhone app he uses the keyboard's own mic.

## Tests
```bash
python -X utf8 -m tests.test_jarvis_deep            # static + node
python -X utf8 -m tests.test_jarvis_deep --build    # + an offline build and the screen in a browser with a mock Claude
```
The mock covers: allowed, refused, rate limited, offline, a mail with planted orders, a tool that fails. Real Claude, Gmail, Notion and
the iPhone app are not covered by any test: try one question of each kind after publishing.

## AETHER
Retired 2026-12-20. `tools/web_public/aether/index.html` is only a redirect to the JARVIS tab.
