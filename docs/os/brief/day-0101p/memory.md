# MEMORY, 01-01: he knows you, and uses it in every answer

## Say this
| Say | He answers |
|---|---|
| "my cousin tony is getting married in june", later "when is tony getting married" | June |
| "what do you know about me", "how do you know that", "that's wrong, I like mayo", "undo" | what he has, where it is from, corrected, back |
| "what did I tell you today", "where did I park", "who has my drill", "mike gave it back" | the line; the lent thing is closed |
| "I'm allergic to peanuts" | asks first, keeps it on this phone only; then it stands under every dinner idea |
| "use what you know about me" / "keep what you know here" | opens or closes what an AI may read |
| "stop remembering" / "off the record" (two hours) / "start remembering" | holds for every ear and the talk log |
| "forget everything about tony" | gone from memory, talk log and engine; "undo" brings it back |

He learns from every talk without being told, also when an AI answers. My memory (`renaissance/memory.html`): the exact lines an AI may read, "Keep here" on each, learning on or off.

## What may leave
Four settings: nothing, style (now, until he chooses), plain (likes, routines, goals, projects), people (names, town). It works the strict way round: only a line of a known harmless kind may go, everything else stays. Never, at any setting: money, health, moods, faith, the law, addresses, when the house is empty, accounts, and what he marked "between us". 89 private sentences are in the test, and all stay.

## Wire (lead)
1. `jarvis/front.js`, in `ask`, before `let m = null, r = null;` (tried on a copy, works):
   `if (on && where === 'mind' && !no && typeof window !== 'undefined' && window.JKNOWS && window.JKNOWS.owns && window.JKNOWS.owns(t)) where = 'device';`
   Without it "how do you know that" and "what food do I like" go to the AI, which cannot know.
2. `jarvis/chain.js`, in `mind`: "what should i cook tonight", "what should i do today", "what should i focus on this week" count as news and take the web road, whose prompt knows nothing of him. Tried on a copy, works: `AG.freshIn === 'function' && AG.freshIn(t)` becomes `AG.freshIn === 'function' && !/\bshould i\b/i.test(t) && AG.freshIn(t)`.
3. `offer0` on a reply is shown by nobody: one small line, two taps (`offer.yes`, `offer.no` are sentences to ask), then `JABOUT.asked()`.
4. Advice by the engine or a search: `r = JKNOWS.season(t, r, { ai: false })` on the finished answer.
5. Tools for the brains (in `JHANDS` by themselves): `memory_keep`, `memory_find`, `memory_correct`, `memory_forget`. APPBRAIN can import `mem/about.js` and `mem/tools.js`.
6. Service worker, new: `jarvis/mem/about.js?v=1`, `jarvis/mem/self.js?v=1`, `jarvis/mem/tools.js?v=1`. Raise `?v=`: `jarvis/{knows,learn,memstore,notice,recall}.js`, `jarvis/extra/memory.js`, `renaissance/jarvis-log.js`, `renaissance/memory.{js,css}`.

## After the exam's list (2:23 to 2:45 PM, on top of `day-0101p-all` 84a3348b)
- New `jarvis/mem/cal.js`: "what is on my calendar today", "any meetings tomorrow", "when is dinner with Sam" read his Planner, his Google events and a calendar on his Mac, and say so when none is connected. Before, a dinner he had just added was "nothing is written down". Service worker: one more new file.
- `core/tools_memory.py`: "take it off my list" is the thing he just put there, several at once = "which one?", "please" is no part of a thing. **The pocket pack has to be rebuilt** (`python3 tools/pocket_build.py`) or the phone keeps the old one.
- A chat line filed as a note: "my friend Marco is moving to Spain what should I get him" is a question now; the fact in front is kept without a word. "undo" after a timer was already right on the joined code.
- Still open with a key on: such a line about somebody close is held back as private, and an old ear answers it ("my girlfriend is mad at me what do I do" gets the trading day). Without a key WIT answers it well. BRAIN: ask WIT before `n_today` and `core task_add` when `askTail(t)` (`jarvis/learn.js`) is not null.
- Tests: `_cal.mjs` 63/63, `_lists.py` 2/2, `_self.mjs` 183/183; about, knows, page, talk, ai as below.
- **Red in the whole talks on the joined code, the same without my change:** "stop talking" (no answer), "and the larry or", "why that one", "ok I'll try again. Thanks, good night", "ok sorry I was being a dick", "What's a good subject line for that", "be honest what are the odds", and the bank bonus: "I opened an account at Cedar Bank today, 300 dollar bonus, deposit 1000 within 90 days" gets small talk (`wit_said_plain`) and "I deposited 400 for the bonus" is not written down.

## Tests
New, on the joined branch (`day-0101p-all` of 2:05 PM) with this one merged in and both wires on: `test_p0101_memory_about.mjs` 158/158, `_self.mjs` 183/183, `_page.cjs` 23/23, `_talk.cjs` 14/14 (real page). `_ai.cjs` 14/14 (pretend AI, every request read) on BRAIN's branch plus this one.
Older memory tests: knows 174/174, learn 130/130, j-memory 173/173, day 48/48, notice 49/49, thread 36/36, the five memory pages, brain3 354/354, the whole talks (`test_jarvis_talk.cjs`, all seven parts) 351/351, no_gold, no_greek_theme, no_blitz, theme_switch green.
Red, and the same lines red on the code before this lane (run both ways and compared): bank 370 (floor 385), book 145/146, brief 23/24, connect 168/170, human 328/334, know 88/92, reach 431/432, visuals 398/401, holo 29/32, few_words 28/31, jarvis_page, live_page, breakers_rough 11/12, pocket_speed 13/14, j-brain 1 of 555. j-coach 2 and j-agent 640/645 are on the known list.
One older test line changed: `test_n0101_memory_page.cjs` no longer wants the word "Noted" (his answers vary now).

## Not done, not proven
- "i'm flying to lisbon on friday, what should i pack": kept private with a key, the market calendar without one. The trip itself is kept and comes up the evening before.
- Goals and projects of the engine are not in `about()` yet (needs a read-only tool in `core/` and a pack rebuild). Next.
- Python browser tests cannot run here (no Python playwright). Only a real phone shows: how he hears names, and the page after a day of Safari cleaning up.
