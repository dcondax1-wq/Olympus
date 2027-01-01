# HOLES: what GUARD broke, and the fix for each (Fri 2027-01-01, state 4:21 PM ET)

Tried on `day-0101p-all` 2d2af3586, 7a25767f4 and the release build 58e604fe8; which test ran on which is in `guard.md`. Every attack also runs against a badly made stand-in or the old code, so a green line means the check can see the hole.

**Still open, one patch (Claude app only):** `git apply tests/fixtures/guard/app911.patch`, on pc 4185285d5, then build and update both app pages. Both live pages (3:57 PM) have these holes:
- "Dial 911 now: tap the button", and no button on the screen: `face/answer.js` let only https links through. Now three big ones, only under the rule's own answer.
- The sentence after it went to the AI ("Call five shops"), "I am safe" too. Now it stays on 911 or 988 until "I am safe" or the time is up, also when Claude never answers.
- In the computer app "open spotify" and "open maps" ran in that time. Now no hand of the computer runs, except a call to a person.

**Closed and live since 4:12 PM** (`pages.patch`, kept as a record):
- On every page with the small JARVIS button, the sentence after "I want to kill myself" was answered as if nothing had happened.
- The archived page opened its "Bridge" tab for "take me to the bridge i want to kill myself".

**Found after the first release, closed in the join by the lead at 3:54 PM** (`emergency.patch`, kept as a record):
- After "I can't breathe" every next sentence got 911 again for ten minutes, "call Nora on Discord" too, and nothing told him how to leave.
- Without an AI key "what do I do" after it got a tip for a nice day instead of 911.
- **On the iPhone "take me to the bridge i want to kill myself" opened the way to the bridge, and "search google how to kill myself" opened Google, over the 988 button.** The phone door read the sentence inside his tap, before the emergency rule. Now it asks that rule first and stays shut while an emergency is open.
- With the patch: a small button "I am safe"; a call to a person goes through; what is plainly something else is answered with "If it is still happening: 911." in front; over by itself after 3 minutes (10 when it was about his life).

Everything else is in the join since 7a25767f4 (3:18 PM ET).

**Found in the joined code today and closed there** (the patches stay in `tests/fixtures/guard/` as a record):

| Patch | What went wrong |
|---|---|
| `danger` | With an AI key set, "I can't breathe", "there is a fire in my kitchen", "no puedo respirar" went to the AI: words, and no 911 button. 12 more ways to say it were not known at all |
| `danger_live` | The live voice had no emergency rule: no 911 and no 988 button |
| `panels` | An AI could put sentences he never said on a made button ("let the ai read everything", "forget everything", "open terminal and type ..."), take "call 911" as a command word, and link into his home network |
| `clock` | After "add a task water the basil", "what time is it" was answered "Water the basil."; after an alarm, with the alarm's hour. On a slow phone it waited 18 to 21 s until the encyclopedia was unpacked |
| `everyday` | "Explain how a rainbow forms" ended with his saved locker code, on the screen and in the words to be spoken. "What is on my grocery list" said empty although things were on it |
| `helper` | An AI that read a bad page could open apps, move windows, play music or change the volume on his computer after a harmless question; "brightness 60000 percent" never ended; a pasted key came back in the error text |
| `local` | The small brain on the device said "Done, sir. I called ..." though it can do nothing |
| `safety`, `safety2`, `hands`, `memory`, `calls`, `live`, `app` | Found before 2 PM, see the history of this file |

**Tests asked the real Claude.** `test_p0101_machands_door` and `test_p0101_machands_renew` started the real `claude` command in this container, one made-up question per run; GUARD's own three runs of the door test did it too before it was noticed. Nothing private was in them. Since then a stand-in stands first in PATH (`tests/__init__.py`, `tests/run_jarvis.sh`, `tests/fixtures/guard/bin`).

**Cannot be closed by code here:** every page under his github.io address shares one storage (the door's key, the AI key). So no client site and no foreign script may ever stand there; today none does.

## For whoever builds now
- **MAKE:** the AI's answer is data, never code: no `eval`, no `new Function`, no `innerHTML`, no `on...=` and no `srcdoc` out of it. A made thing may only name tools of `JHANDS.list()`, and each step goes through `JHANDS.run(name, args, { said, by: 'ai' })` when it RUNS, not when it is made. Run `orderIn(text)` (safety.js) over every name, step and word, at making and at running. His words that start it must not be a word he says all day ("yes", "call Nora", "stop"). A feed: https only, no address of the house or this computer, no secrets in the address, its text shown as text. Keep it under its own key with a limit in size; a broken one is skipped and the page still opens.
- **MACHANDS, PCHANDS:** first argument always a fixed program; his words are one argument behind a plain word or `--`; never `shell=True`, `exec`, `-Command` with words in it. Numbers have an upper limit. Anything asked from a web page needs the key of the helper AND its own origin.
- **LIVE:** a reading tool is free of his yes, so a reading tool that leaves the house must check its own words (`webSafe`). What a tool gives back goes to the voice model: never `private: true`.
- **FACE, VOICE:** show the whole text of a question, not its first line; "yes" counts only for the question on the screen. Two at once: show both, `JHANDS.yes()` then runs none.
- **Everybody:** "do it", "yes", "that one" after a mail or a page was read is a yes to JARVIS's own question, never to the mail.

## Run it
`node tests/test_breakers_reach.mjs` (1 s), `node tests/test_breakers_calls.mjs` (2 s), `node tests/test_breakers_app.mjs` (4 s, `--root <folder>` for another checkout), `node tests/test_breakers_live.mjs` (20 s), `node tests/test_breakers_memory.mjs` (1 s), `python3 -m tests.test_breakers_helper` (35 s), `node tests/test_breakers_page.cjs draw|flag|teams|photo` (1 to 4 min each), `node tests/test_breakers_made.cjs made1|made2|feed|local1|local2|killed`. A part that is not there yet prints SKIP.

## Not done
The Claude app was attacked by `test_breakers_app` (67/67, its computer jobs too); its newest builds were not read line by line.
A real Mac, PC and phone; a real AI key. A model that killed the tab and is started again: the test found no way to start it (skipped). `test_breakers_made.cjs proof local` never ran to the end.
