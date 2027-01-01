# READER: he gets what the owner means, and keeps the thread (night 2026-12-31)

**Score, no key, 7 new talks (43 lines), each typed into the old and the new page before I fixed anything in them: 17 right (40%) before, 26 right (60%) after.** Judged by me. Most of its misses were fixed afterwards, so that set is used up. No key still means "no idea" for world questions and for long open talk.

## What he can now do (say exactly this, one line after the other)
- **A lead:** "got a call from a bakery they need a website" / "her name is nina" / "shes at 555 010 0177" / "call her monday at 3" / "what should i ask her" / "she said 1500 is too much".
- **The next shop:** "who should i call first" / "called them they said maybe" / "whos next" / "draft the email" / "make it friendlier" / "shorter".
- **Calls as a habit:** "how do i get more clients" / "every day at 10" / "actually 11" / "how many calls is that a week".
- **Money he spends and makes:** "i spent 30 on gas" / "and 12 on lunch" / "no lunch was 14" (replaced, not counted twice) / "how much today" / "set me a limit of 80" / "how much can i still spend". "i made 300 from a website today" / "how much did i make this month" / "so am i up".
- **Who owes him:** "marco owes me 120" / "he paid 50" / "how much is left" / "text him about it" (he presses send).
- **Errands:** "i gotta mow the lawn and call the landlord and buy milk" / "the landlord one tomorrow at 10". "pay rent friday and call the plumber monday" / "did i pay rent yet" / "yeah just did".
- **Sums:** "whats 8 times 22" / "plus 50 tip" / "after 15 percent tax" / "times 4 weeks" / "can i afford a 900 rent with that".
- **Danger stays open:** "my chest hurts and my left arm is numb" / "should i wait" keeps the 911 button until he says it is fine.
- "call him" asks who; "ok so" waits; "too many words", "just the number", "try again"; slips ("remnd me to call mom at 6 tmrw"); Spanish ("recordame pagar la luz el viernes"); named timers and several alarms.
- A trade order is still refused or left to the old refusal (18 order lines in the test, with and without a market talk before).

## Wire (files that are not mine)
1. Raise `?v=` where they are imported: `meaning-wish.js`, `ear.js`, `first.js`, `plain.js`, `human.js`. New files: `jarvis/gist.js?v=1`, `jarvis/spanish.js?v=1` (imported by `meaning-wish.js`; add to the offline list if it names files one by one).
2. **`core/tools_core.py` line 27, moves his tasks by mistake:** `[a-z]*` reads "friendlier" as Friday and "money" as Monday. Use `r"\b(mon|tue|wed|thu|fri|sat|sun)(?:day|s|sday|nesday|rs|rsday|urday)?\b"`.
3. `renaissance/os/today.js` `sync`: let only one run at a time; two at once put an old day back. I wait 700 ms on my side.
4. Engine dates: "sunday january 10" becomes Jan 3; "wednesday, march 3 on february 24" becomes Jan 6.
5. `task_add` without an hour ends in "I remind you then: snooze that until 5." Drop the tail.
6. `money_out` files lunch under Other, not Food. `bill_note` with every "once" breaks `bills_all` (KeyError).
7. `money/truth.json` is missing from the site folder: "what did i spend" fails when nothing was logged by chat (PAPER).
8. "close it at 1030" with no market talk before it: the engine asks "When should it run?" (`run_at`). No order, but a refusal is cleaner.

## Changed files
New: `jarvis/gist.js` (the thread), `jarvis/spanish.js`, `tests/test_n0101_reader_gist.mjs`. Changed: `jarvis/meaning-wish.js`, `plain.js`, `first.js`, `ear.js`, `human.js`.

## Tests
New 324/324. Talk suite without a key 351/351 (base 348). With the pretend key only the part "small" was run: 51/53, the same two misses as the base. ear 70, first 50, follow 33, chain 56, thread 104, meaning 161, wish 67, plain 160, mind 36: all pass. `test_jarvis_human` 328/334: the same 6 fail on the base.

## Only a real phone or key can show
Voice (all of this was typed), the Messages and Call buttons, how a real model takes over the lines I leave to it.

## What did not work
- "make it 11" while an older yes/no is open: both stay alive. "what should i do with the day off", "when i get off at 5", "another" after a list of advice.
- "give me one tip" alone still gives a trading tip; say "teach me how to sell" first.
- Names, prices and lists of one talk live in that talk; facts are kept by the engine's memory.
