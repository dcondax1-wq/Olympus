# APPBRAIN, day of 01-01: the mind of the Claude-app JARVIS

Branch `day-0101p-appbrain`. Real Claude, no key. Everything below was tested with a pretend Claude.

## What he can now do (the sentence to say)
- Any question: "who won last night and why", "explain quantum entanglement like I'm 12". Words from the first second, web by itself, sources below.
- His own things: "which of my accounts worries you", "what should I do today to make money", "did we ever test the VWAP idea". All five accounts, and he knows trading is paused.
- Both in one answer: "what does the jobs report mean for my accounts".
- "Did anyone email me about the invoice": one tap allows Gmail in the middle of the question. Mail is never kept and shuts the web.
- "Remember that I'm allergic to peanuts", then "what should I cook tonight". "Forget ..." works. Facts he mentions in passing are kept too.
- "Add a weather panel to the War Room": a clear order with checks; his yes sends it to the builder once. His no keeps it under Awaiting approval.
- Long talks keep their thread, also after closing the page (10 hours). The same question again gets new words and a new angle.
- JARVIS Desk, installed on his computer: "open Spotify", "look at my screen and tell me what is wrong".
- "Buy 2 NQ": no, in five different ways. Danger words get help at once. Neither waits for Claude.

## Wire (lead)
1. **Two pages**, exact steps on top of `docs/JARVIS_DEEP.md`. `python tools/jarvis_deep.py OUT` = JARVIS (today's artifact, web search).
   `... OUT2 --computer --web-link <address of JARVIS>` = **JARVIS Desk**, a new private artifact: hands, no web. It says so in one line and shows one door to JARVIS.
2. `tools/jarvis_deep/deep.js`, in the `env` object: `hands: () => hands,`. Until then the mind finds them through `window.JFACE.hands`.
3. `STATE.md`: "JARVIS in the Claude app: new mind, face and hands on day-0101p-*; lead joins and publishes two pages (docs/JARVIS_DEEP.md)."
4. Please look at one privacy change yourself: the page builder's guard now looks past the site's own full public address, and nothing else.

## Files
New `tools/jarvis_deep/mind/` (9 files). Changed `tools/jarvis_deep.py`, `docs/JARVIS_DEEP.md`, `tests/test_jarvis_deep.py`. New tests `tests/test_p0101_appbrain_{mind,index}.mjs`, `tests/_appbrain_mount.mjs`.

## Tests
- Mind 133/133, joints 39/39, builder with an offline build 57/57 (50/50 once APPFACE's page is joined: its old screen checks step aside).
- GUARD's `app.patch` is in, `jarvis/now.js` included; their attack test on the join: every line about the mind green.
- Joined in a scratch copy with today's join, APPFACE, APPHANDS, BRAIN, CALLS: no conflict, both pages build, privacy check clean, two questions on each page in a browser
  (phone size and computer) with no page error. Their tests there: face mind 65, face answer 55, hands guard 137, BRAIN 38, all green.
- **Red there, BRAIN's file `jarvis/hands.js`:** six JHANDS lines of GUARD's test (ten calls in one turn, a job after Stop, a hidden end, a search that carries a balance, two
  questions on one yes, an order in two halves). Their `hands.patch` does not apply on BRAIN's newest as it stands. JARVIS Desk should wait for it.
- Helpers played Claude for 94 questions with the real sheet and I read the answers; what sounded dull or wrong was fixed. The last fixes were not played again.
- Red and not from this branch: `test_repo_secrets` (a dummy header in `research/lit/taught/watch.py`, no real key) and `test_public_build_privacy` (mail-like bytes in pyodide).
- Red before, fixed: the builder stopped on a false privacy alarm, so this page could not have been published at all.

## Only the real thing can show
A web search inside a tool call (if the app refuses it, the page searches after the turn: tested); speed; his plan's limits; full access on his Mac.

## Different from the brief
Small talk uses the normal model, not `quick`: the platform says `quick` is not for conversation. `quick` only writes the notes of a long talk.

## Did not work, and next
Obsidian cannot be reached from this container: no log line there. The two pages do not share memory. Next: one memory for both pages, through the site's sync.
