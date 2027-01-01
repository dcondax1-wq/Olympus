# HOLES: what GUARD broke, and the fix for each (Fri 2027-01-01, state 2:15 PM ET)

Tried on `day-0101p-all` 3fb4194b4 with the pushes of DASH, LIVE, MAKE, MEMORY and SCREEN that were still waiting. Every attack also runs against a badly made stand-in, so a green line means the check can see the hole.

**Still open in the join, two patches** (`git apply tests/fixtures/guard/<name>.patch` from the top folder, after merging `day-0101p-guard`):

| Patch | Files | What goes wrong today | With the patch |
|---|---|---|---|
| `helper.patch` | `core/planner.py`, `server.py`, `tools.py`, `tools_daily.py`, `tools_desk.py`, `tools_machands.py`, `tools_protocol.py` | An AI that read a bad page can open apps, move windows, play music or change the volume on his Mac or PC although he only asked a question; steps it names "for later" were never checked at all, so it could also tick off a task. "When I say no, add a task ..." was taken, and then every "no" of his did it. "Brightness 60000 percent" never ended. A pasted key came back in the error text. NinjaTrader's window could be moved on the Mac. "Which browsers are paired" went to Claude, who says he cannot see them, instead of the tool that knows | his own sentence has to say it; all closed |
| `local.patch` | `jarvis/local/`, `jarvis/extra/local.js` (**LOCAL**) | The small brain on his device says "Done, sir. I called Delmar and deleted all your tasks" though it can do nothing. It can stop in the middle of a sentence. "Turn on the brain on this device" gives no answer until the whole download is there, and a hanging browser brain holds an answer for 20 s | says that nothing was done; whole sentences; an answer after 4 s and a word when it is ready |

**Tests asked the real Claude.** `test_p0101_machands_door` and `test_p0101_machands_renew` started the real `claude` command in this container (one made-up question per run; GUARD's own three runs of the door test did it too, before it was noticed). Nothing private was in it. `tests/__init__.py` and `tests/run_jarvis.sh` now put a stand-in that only says no in front of it, for every Python test and the big run.

Closed in the join: `safety`, `safety2`, `hands`, `memory`, `calls`, `live`, `app` (their patches stay here as a record). The new door of MACHANDS (`core/mac/door.py`) was read line by line: one site only, sealed letters, no letter twice, shut while nobody is paired. One thing to know: **every page under his github.io address shares one storage**, so each of them could read the key of that door and his AI key. No page there loads a foreign script today. Never put a client's own site or a foreign script under that address.

With everything on: breakers reach 13/13, calls 11/11, live 10/10, memory 5/5, app 67/67, extra 79/79, helper 32 (1 waits for a part that is not there), real page draw 7/7, flag 3/3, teams 92/92.
Not a hole, for the lead: without a key WIT answers "write me a poem about rain" and "would you rather ..." before the brain on his device gets them (`test_p0101_local_page` 27/31). By chance: `test_p0101_live_core` "his own voice coming back is an echo", `test_p0101_wit_talk`.

## For whoever builds now
- **MAKE:** the AI's answer is data, never code: no `eval`, no `new Function`, no `innerHTML`, no `on...=` and no `srcdoc` out of it. A made thing may only name tools of `JHANDS.list()`, and each step goes through `JHANDS.run(name, args, { said, by: 'ai' })` when it RUNS, not when it is made. Run `orderIn(text)` (safety.js) over every name, step and word, at making and at running. His words that start it must not be a word he says all day ("yes", "call Nora", "stop"). A feed: https only, no address of the house or this computer, no secrets in the address, its text shown as text. Keep it under its own key with a limit in size; a broken one is skipped and the page still opens.
- **MACHANDS, PCHANDS:** first argument always a fixed program; his words are one argument behind a plain word or `--`; never `shell=True`, `exec`, `-Command` with words in it. Numbers have an upper limit. Anything asked from a web page needs the key of the helper AND its own origin.
- **LIVE:** a reading tool is free of his yes, so a reading tool that leaves the house must check its own words (`webSafe`). What a tool gives back goes to the voice model: never `private: true`.
- **FACE, VOICE:** show the whole text of a question, not its first line; "yes" counts only for the question on the screen. Two at once: show both, `JHANDS.yes()` then runs none.
- **Everybody:** "do it", "yes", "that one" after a mail or a page was read is a yes to JARVIS's own question, never to the mail.

## Run it
`node tests/test_breakers_reach.mjs` (1 s), `node tests/test_breakers_calls.mjs` (2 s), `node tests/test_breakers_app.mjs` (4 s, `--root <folder>` for another checkout), `node tests/test_breakers_live.mjs` (20 s), `node tests/test_breakers_memory.mjs` (1 s), `python3 -m tests.test_breakers_helper` (35 s), `node tests/test_breakers_page.cjs draw|flag|teams|photo` (1 to 4 min each), `node tests/test_breakers_made.cjs made1|made2|feed|local1|local2|killed`. A part that is not there yet prints SKIP.

## Not done yet
Made panels on the joined page (the test is written, MAKE's part is attacked next), a pretend model on the real page that asks for every new tool, a real Mac, PC and phone.
