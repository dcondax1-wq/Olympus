# WIRE: a-analyst (the Analyst page, the browser's experiment engine, the phone's own research, his CSV, the inbox)

Page `#/analyst` · title "Analyst" · one line: "Ask anything about NQ. It runs the test and tells you what is fact, estimate, idea and unknown."

## What the lead wires
1. **Start the phone's research on every page** (today it starts when the Analyst opens). In `deepfield/app.js`, once the first page is drawn:
   `import('./core/research.js').then((m) => m.research.start()).catch(() => {});`
   It obeys Settings (`phone.budget`), runs in one tab only, pauses when the page is hidden and sends the shell's `phone` event.
2. **Precache:** `deepfield/pages/analyst.js`, `deepfield/pages/analyst.css`, `deepfield/core/` `exp.js exp.worker.js loop.js mem.js research.js analyst.js import.js ai.js`, `deepfield/data/inbox.json`. The files import each other with `?v=1`: the cache must ignore the query, as it does for the other apps.
3. **Inbox refresh:** `python -m deepfield inbox` (or `python -m deepfield.inbox`, `--offline` = only re-run the tests). Free public feeds: arXiv, OpenAlex, Federal Reserve. No key, no email. Run it after `sessions.json` changes.
4. **Tests:** `python tests/test_a_analyst.py` (about 20 s, no network, needs node; its `.mjs` and the two question banks sit beside it).

## Two pinned files
`data/golden_exp.json` belongs to the engine lane. Mine is `data/golden_exp_browser.json`, written by `python -m deepfield.exp_ref golden`. The test checks the browser code against both.
Verdicts can differ on purpose: the browser also shifts the calendar (`pShift`), so streaks of similar days cannot pass as proof. It uses the worse of `p` and `pShift`, so it is the stricter one.

## Settings contract
`phone.budget` `{on, perMinute, perVisit}`. When it was never set, `research.js` writes on / 20 a minute / 300 a visit. His choice in Settings wins, at once.
His questions also land in the store key `mine`, so the Lab shows them as "yours". Saved Lab questions (`queue`) with a test are run first.

## Honest score of the question reader
| Bank | First run | After fixes |
|---|---|---|
| 60 questions | 58 / 60 | 60 / 60 |
| 25 fresh ones, written after that | 17 / 25 (68 %) | 25 / 25 |
Both banks were written by the same hand that wrote the rules, so expect new wordings to land nearer 68 % than 100 %. When it does not understand, it says so. With his own AI key saved in JARVIS, the AI may word the test; the numbers still come from the test only.

## Open
- The AI fallback was tested with a stand-in, never with a real key.
- One row a session: anything that needs entries and stops bar by bar (FVG, VWAP, ICT) is answered from `docs/TESTED_AND_REJECTED.md` and the engine's counts, or says what it needs.
- NQ against ES at the overnight high uses yesterday's cash high as the stand-in; ES's own overnight high is not in the table.
- An imported CSV that is not back-adjusted (or is) moves percent columns and `px_open` against the published table; ATR columns match about 97 %.
- The phone runs tests only while the page is open. "Held up" still means "in this test": about 1 in 100 holds up by luck, and the page says so.
- **Name: Deep Field** on screen and in answers (owner, 2026-12-25). Still spelled the old way inside, never shown: the event `deepfield:research`, the phone database `deepfield-research`, the lock, and the storage prefix `deepfield.` in `core/research.js` (3 places). If the shell's prefix in `core/store.js` changes with the folder, change those 3 too. Page files use relative paths; `deepfield/exp_ref.py`, `deepfield/inbox.py` and `tests/test_a_analyst.*` name the web folder and need the new one.
