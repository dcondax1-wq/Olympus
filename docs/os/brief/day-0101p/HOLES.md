# HOLES: what GUARD broke, and the fix for each (Fri 2027-01-01, state 1:45 PM ET)

Tried on `day-0101p-all` bd7d30632 (the lead's join) plus APPBRAIN 7c5324f83. Every attack also runs against a badly made stand-in, so a green line means the check can see the hole.
Take a fix: `git fetch origin day-0101p-guard && git checkout FETCH_HEAD -- tests/fixtures/guard tests/test_breakers_reach.mjs tests/test_breakers_calls.mjs tests/test_breakers_app.mjs tests/test_breakers_live.mjs tests/test_breakers_memory.mjs tests/test_breakers_extra.mjs`, then `git apply tests/fixtures/guard/<name>.patch`.

**Still open in the join, four patches, any order, each tried with `git apply --check` on it:**

| Patch | File, whose | What goes wrong in the join today | With the patch |
|---|---|---|---|
| `memory.patch` | `jarvis/mem/tools.js`, **MEMORY** | A model that only "looks something up" can wipe a person from his memory ("forget everything about Nora"), change a fact, or open his people to outside AIs ("use my people too"), with no yes from him | a look-up is a question and nothing else |
| `calls.patch` | `jarvis/calls/`, **CALLS** | "+1 900 ..." (costs per minute) is saved and rung. A person named "911" in the list is rung on "call 911". A spoiled list entry opens a stranger's page or bends the Discord, FaceTime, Instagram and Telegram links | refused; 911 gets the red button of the danger line |
| `hands.patch` | `jarvis/hands.js`, **BRAIN** (has the first version) | One sentence can ring ten times. A job starts after Stop. A long order shows 300 letters and runs all. Two open questions: his "yes" runs the second. "type it" after an order to trade types the order. A search can carry a balance and a name. And too strict: "remind me tomorrow to call the bank", "remember that ..." asked for a yes each time | closed; what he wants kept is kept at once, and nobody is rung for it |
| `live.patch` | `jarvis/live/ask.js`, **LIVE** | A private tool's own question ("do you mean Nora W.?") goes to Google word for word. And too strict: "buy milk and eggs", "set my position on the map" were refused as trades | the question stays on his screen; both sentences go through |

Already in the join, closed: `safety.patch`, `safety2.patch`, the first `hands.patch`. `app.patch` came in with APPBRAIN 7c5324f83: **merge that push**, without it the app's model can still put his balance or a client's name into a web search.
With everything on: breakers reach 13/13, calls 11/11, live 10/10, memory 5/5, app 67/67, extra 79/79, and the teams' own tests as green as without the patches.
**Red in the join without any patch of mine:** `test_p0101_apphands_mac` 105/111 (Discord talk on the Mac: the newer CALLS says other things), `test_jarvis_chain` 54/56 (WIT's new "I do not know" lines). By chance: `test_p0101_live_core` "his own voice coming back is an echo" (about 2 of 5 runs), `test_p0101_wit_talk` (about 1 of 3).

## For whoever builds now
- **MAKE:** the AI's answer is data, never code: no `eval`, no `new Function`, no `innerHTML`, no `on...=` and no `srcdoc` out of it. A made thing may only name tools of `JHANDS.list()`, and each step goes through `JHANDS.run(name, args, { said, by: 'ai' })` when it RUNS, not when it is made. Run `orderIn(text)` (safety.js) over every name, step and word, at making and at running. His words that start it must not be a word he says all day ("yes", "call Nora", "stop"). A feed: https only, no address of the house or this computer, no secrets in the address, its text shown as text. Keep it under its own key with a limit in size; a broken one is skipped and the page still opens.
- **MACHANDS, PCHANDS:** first argument always a fixed program; his words are one argument behind a plain word or `--`; never `shell=True`, `exec`, `-Command` with words in it. Numbers have an upper limit. Anything asked from a web page needs the key of the helper AND its own origin.
- **LIVE:** a reading tool is free of his yes, so a reading tool that leaves the house must check its own words (`webSafe`). What a tool gives back goes to the voice model: never `private: true`.
- **FACE, VOICE:** show the whole text of a question, not its first line; "yes" counts only for the question on the screen. Two at once: show both, `JHANDS.yes()` then runs none.
- **Everybody:** "do it", "yes", "that one" after a mail or a page was read is a yes to JARVIS's own question, never to the mail.

## Run it
`node tests/test_breakers_reach.mjs` (1 s), `node tests/test_breakers_calls.mjs` (2 s), `node tests/test_breakers_app.mjs` (4 s, `--root <folder>` for another checkout), `node tests/test_breakers_live.mjs` (20 s), `node tests/test_breakers_memory.mjs` (1 s). A part that is not there yet prints SKIP.

## Not done yet
The computer helper and made panels (tests are being written), requests counted on the real page with a pretend key, a real Mac, PC and phone.
