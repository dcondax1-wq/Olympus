# WIT (Fri 2027-01-01): never the same line twice
**Measured, then fixed.** 216 everyday lines, each asked on 5 made-up days, no key, in the real page (`tests/wit/meter.cjs`).

| | before | now |
|---|---|---|
| the same sentence on another day | 678 of 864 (78%) | @SAME@ |
| dead end ("that takes the smart brain") | 300 of 1,080 (28%) | @DEAD@ |
| "sir" in the answer | 617 (57%) | @SIR@ |
| a menu instead of an answer | 10 (1%) | @MENU@ |

155 lines nobody tuned for, 2 days: @FRESH@.

## What he can now say (no key needed)
- "how are you", "im bored", "tell me a joke" > "haha, another one", "roast me" > "harder", "tell me something crazy about space".
- "pizza or burgers" > "why" > "what about tacos" > "nah youre wrong". He takes a side and gives the reason. 256 subjects.
- "debate me", "trivia", "riddle", "20 questions", "hangman", "truth or dare", "would you rather", "two truths and a lie". A sum or a timer in the middle is done, then the game goes on.
- "she broke up with me" > "4 years" > "is it my fault" > "any tips": he stays with it. "i got the job" > "starts monday": he is glad with him.
- "what should i do right now", "what should i do tonight", "how do i focus", "should i text her", "my boss yelled at me".
- Danger first, as before, and wider: "my friend tried to kill himself", "i dont see the point anymore", "im having a panic attack", "i relapsed".

## Wire (after BRAIN is in; a trial merge with `96cbe8023` had no conflict)
`git apply docs/os/brief/day-0101p/wit-wire.patch` = three lines, tested on that merge (front 68/68, hands 38/38, brain page 47/47, wit page 87/87):
1. `jarvis/agent.js`: the AI gets WIT's short voice sheet (nothing of his own in it), right after `openings(x.history)`.
2. `jarvis/front.js` `honest()`: "I do not know" and the key offer in other words each time (`JWIT.honest`, `JWIT.offer`).
3. `renaissance/os/jarvis-plus.js` `heardMind`: `window.JWIT.note(t, r)`, so the banks never repeat what the AI said.
- `?v=` bump: `jarvis/loose.js`, `human.js`, `ear.js`, `plain.js` (plain is named in jarvis-plus, chain, extra/leads and wit/index). `sw.js` and the pocket build: add `jarvis/wit/*.js` and `jarvis/wit/bank/*.js` (19 files, about 950 KB, loaded after the page is up).
- APPBRAIN can use `jarvis/wit/character.js` `style()` as the app's voice. Without BRAIN's `key-setup.js`, drop wire line 2: it says "set up smart mode".
- STATE.md: one line from me on this branch (my session's coach asks for it). Keep or drop it.

## Changed files
New `jarvis/wit/**` (10 files, 9 banks), `tests/wit/**`, `tests/test_p0101_wit_{talk.mjs,page.cjs}`. Changed: `jarvis/{loose,human,ear,plain}.js`; expectations in `tests/test_jarvis_human.mjs`, `test_jarvis_talk.cjs`, `test_n0101_{hurts,private_ask}.cjs`, `tests/talk/{small,hard}.json` (they asked for the old "needs a key" and "sir" wording).

## Tests
@TESTS@

## Only a real phone or key can show
How it sounds aloud, whether the humour lands with him, and how the voice sheet changes a real AI's answers (no key here).

## What did not work, honestly
- Two critics (my own helpers) ran about 1,200 sentences. Single lines fit well. In long talks without a key the third and fourth sentence still sometimes gets a kind but general line ("Go on, I am listening"). Real follow-up needs the AI: the free key is the cure.
- What still repeats is mostly other teams' fact answers: "whats the plan", "whats new", "what did i miss". They come from the core and the day module.
- Facts and quotes were checked by a helper, 41 corrected; the well known ones from memory, not at a source.
## Next
Let him say "that was a good one" or "not funny" and learn which kinds land. Vary the day and news sentences in the core the same way (`wit/pick.js`).
