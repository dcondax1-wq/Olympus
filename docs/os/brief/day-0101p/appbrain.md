# APPBRAIN, day of 01-01: the mind of the Claude-app JARVIS

Branch `day-0101p-appbrain`. Real Claude, no key. Everything below was tested with a pretend Claude; no real Claude, Gmail or phone was used.

## What he can now do (the sentence to say)
- Any question: "who won last night and why", "explain quantum entanglement like I'm 12". Words from the first second, web by itself, sources below.
- His own things: "which of my accounts worries you", "what should I do today to make money", "did we ever test the VWAP idea". All five accounts, and he knows trading is paused.
- Both in one answer: "what does the jobs report mean for my accounts".
- "Did anyone email me about the invoice": one tap allows Gmail in the middle of the question. Mail is never kept and shuts the web.
- "Remember that I'm allergic to peanuts", then "what should I cook tonight". "Forget ..." works. Facts he mentions in passing are kept too.
- "Add a weather panel to the War Room": a clear order with checks; his yes sends it to the builder once. His no keeps it under Awaiting approval.
- Long talks keep their thread, also after closing the page (10 hours). The same question again gets new words and a new angle.
- Installed on his computer: "open Spotify", "look at my screen and tell me what is wrong".
- "Buy 2 NQ": no, in five different ways. Danger words get help at once. Neither waits for Claude.

## Wire (lead)
1. **Two pages.** The platform's doc says web search fails on a page with full access. `python tools/jarvis_deep.py OUT` = today's artifact (web).
   `... OUT2 --computer` = a NEW private artifact (hands, no web). Steps: `docs/JARVIS_DEEP.md`. Declare the capabilities first, then publish.
2. `tools/jarvis_deep/deep.js`, in the `env` object: `hands: () => hands,`. Until then the mind finds them through `window.JFACE.hands`.
3. `STATE.md`: "JARVIS in the Claude app: new mind, face and hands on day-0101p-*; lead joins and publishes two pages (docs/JARVIS_DEEP.md)."
4. Please look at one privacy change yourself: the page builder's guard now looks past the site's own full public address, and nothing else.

## Files
New `tools/jarvis_deep/mind/` (9 files). Changed `tools/jarvis_deep.py`, `docs/JARVIS_DEEP.md`, `tests/test_jarvis_deep.py`. New tests `tests/test_p0101_appbrain_{mind,index}.mjs`, `tests/_appbrain_mount.mjs`.

## Tests
- Mind 130/130, joints 39/39, builder with an offline build and its screens 56/56 (that one uses the old page).
- Joined in a scratch copy with APPFACE, APPHANDS, BRAIN and CALLS: both pages build, privacy check clean, two questions asked in a browser with no page error.
  Their own tests there: face mind 65/65, voice green, hands guard 123/123, mac 76/76, BRAIN 38/38. APPFACE's answer test did not finish in my time limit: not judged.
- Helpers played Claude for 94 questions with the real sheet and I read the answers; what sounded dull or wrong was fixed. The last fixes were not played again.
- Red and not from this branch: `test_repo_secrets` (a dummy header in `research/lit/taught/watch.py`, no real key) and `test_public_build_privacy` (mail-like bytes in pyodide).
- Red before, fixed: the builder stopped on a false privacy alarm, so this page could not have been published at all.

## Only the real thing can show
A web search inside a tool call (if the app refuses it, the page searches after the turn: tested); speed; his plan's limits; full access on his Mac.

## Different from the brief
Small talk uses the normal model, not `quick`: the platform says `quick` is not for conversation. `quick` only writes the notes of a long talk.

## Did not work
Obsidian cannot be reached from this container, so no log line there. The two pages do not share memory.

## Next
One memory for both pages (through the site's sync); a fixed "look it up" job for the computer page, so it gets current facts too.
