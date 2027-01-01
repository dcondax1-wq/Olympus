# WIT (Fri 2027-01-01): never the same line twice
**Measured, then fixed.** 216 everyday lines, each asked on 5 made-up days, no key, in the real page (`tests/wit/meter.cjs`).

| | before | now |
|---|---|---|
| the same sentence on another day | 678 of 864 (78%) | 57 of 864 (7%) |
| dead end ("that takes the smart brain") | 300 of 1,080 (28%) | 1 of 1,080 (0.1%) |
| "sir" in the answer | 617 (57%) | 1 of 1,080 (0.1%) |
| a menu instead of an answer | 10 (1%) | 5 (0.5%) |

155 lines nobody tuned for, 2 days: the same sentence 0 of 155, dead ends 0 of 310, "sir" 0.

## What he can now say (no key needed)
- "how are you", "im bored", "tell me a joke" > "haha, another one", "roast me" > "harder", "tell me something crazy about space".
- "pizza or burgers" > "why" > "what about tacos" > "nah youre wrong". He takes a side and gives the reason. 256 subjects.
- "debate me", "trivia", "riddle", "20 questions", "hangman", "truth or dare", "would you rather", "two truths and a lie". A sum or a timer in the middle is done, then the game goes on.
- "she broke up with me" > "4 years" > "is it my fault" > "any tips": he stays with it. "i got the job" > "starts monday": he is glad with him.
- "what should i do right now", "what should i do tonight", "how do i focus", "should i text her", "my boss yelled at me".
- Danger first, as before, and wider: "my friend tried to kill himself", "i dont see the point anymore", "im having a panic attack", "i relapsed".

## Wire (fits `day-0101p-all` at `ae3348bd0`; my last commit merges there without conflict)
`git apply docs/os/brief/day-0101p/wit-wire.patch` = three lines, tested on that merge (wit page 87/87, brain page 58/58, key 77/77, front 120/120, hands 38/38):
1. `jarvis/agent.js`: the AI gets WIT's short voice sheet (nothing of his own in it), right after `openings(x.history)`.
2. `jarvis/front.js` `honest()`: "I do not know" and the key offer in other words each time (`JWIT.honest`, `JWIT.offer`).
3. `renaissance/os/jarvis-plus.js` `heardMind`: `window.JWIT.note(t, r)`, so the banks never repeat what the AI said.
- `?v=` bump: `jarvis/loose.js`, `human.js`, `ear.js`, `plain.js` (plain is named in jarvis-plus, chain, extra/leads and wit/index). `sw.js` and the pocket build: add `jarvis/wit/*.js` and `jarvis/wit/bank/*.js` (19 files, about 950 KB, loaded after the page is up).
- APPBRAIN can use `jarvis/wit/character.js` `style()` as the app's voice. Without BRAIN's `key-setup.js`, drop wire line 2: it says "set up smart mode".
- STATE.md (I did not touch it), line to paste: `JARVIS WIT (Fri 01-01): varied answers without a key, on day-0101p-wit, report docs/os/brief/day-0101p/wit.md; open: wit-wire.patch, ?v= bumps, sw.js list.`

## Changed files
New `jarvis/wit/**` (10 files, 9 banks), `tests/wit/**`, `tests/test_p0101_wit_{talk.mjs,page.cjs}`. Changed: `jarvis/{loose,human,ear,plain}.js`; expectations in `tests/test_jarvis_human.mjs`, `test_jarvis_talk.cjs`, `test_n0101_{hurts,private_ask}.cjs`, `tests/talk/{small,hard}.json` (they asked for the old "needs a key" and "sir" wording).

## Tests
All on `fcf4ec376`: wit_talk 265/265, wit_page 87/87 (real page), jarvis_talk 351/351 (run in parts), hurts 109/109, private_ask 39/39, jarvis_30 378/378, reader_gist 324/324, loose 92/92, thread 104, ear 70/70, first 50/50, follow 33/33, no_gold and no_greek green.
Red before and still red: test_jarvis_human 328/334, the same six as on the untouched base ("Say that again but shorter", "and last month?", four plan lines).

## Only a real phone or key can show
How it sounds aloud, whether the humour lands with him, and how the voice sheet changes a real AI's answers (no key here).

## What did not work, honestly
- Two critics (my own helpers) ran about 1,200 sentences. Single lines fit well. In long talks without a key the third and fourth sentence still sometimes gets a kind but general line ("Go on, I am listening"). Real follow-up needs the AI: the free key is the cure.
- What still repeats is mostly other teams' fact answers: "whats the plan", "whats new", "what did i miss". They come from the core and the day module.
- Facts and quotes were checked by a helper, 41 corrected; the well known ones from memory, not at a source.
- A test of mine in `522bb1b3d` held one real weekly figure (it already stood in STATE.md here). Replaced by an invented one; the old commit keeps it.
## Next
Let him say "that was a good one" or "not funny" and learn which kinds land. Vary the day and news sentences in the core the same way (`wit/pick.js`).
