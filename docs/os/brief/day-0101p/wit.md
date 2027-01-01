# WIT (Fri 2027-01-01): never the same line twice
216 everyday lines, each asked on 5 made-up days, no key, in the real page (`tests/wit/meter.cjs`, on `fcf4ec376`). It counts repeats and dead ends, not whether a line fits.

| | before | now |
|---|---|---|
| the same sentence on another day | 678 of 864 (78%) | 57 of 864 (7%) |
| dead end ("that takes the smart brain") | 300 of 1,080 (28%) | 1 of 1,080 (0.1%) |
| "sir" in the answer | 617 (57%) | 1 of 1,080 (0.1%) |
| a menu instead of an answer | 10 (1%) | 5 (0.5%) |

155 other lines, 2 days: the same sentence 0 of 155, dead ends 0 of 310, "sir" 0.
## What he can now say (no key needed)
- "how are you", "im bored", "tell me a joke" > "haha, another one", "roast me" > "harder", "tell me something crazy about space".
- "pizza or burgers" > "why" > "what about tacos" > "nah youre wrong". He takes a side and gives the reason. 256 subjects.
- "debate me", "trivia", "riddle", "20 questions", "hangman", "truth or dare", "would you rather", "two truths and a lie". A sum or a timer in the middle is done, then the game goes on.
- "she broke up with me" > "4 years" > "is it my fault" > "any tips": he stays with it. "i got the job" > "starts monday": he is glad with him.
- "what should i do right now", "what should i do tonight", "how do i focus", "should i text her", "my boss yelled at me".
- Danger first, as before, and wider: "my friend tried to kill himself", "i dont see the point anymore", "im having a panic attack", "i relapsed".
## Wire (this branch already holds `day-0101p-all` at `88d234aed`)
`git apply docs/os/brief/day-0101p/wit-wire.patch` = four lines. Needed: without it wit_page is 85/87 (BRAIN's fixed offer repeats), with it 87/87.
1. `jarvis/front.js` `honest()`: "I do not know" and the key offer in other words each time (`JWIT.honest`, `JWIT.offer`).
2. `jarvis/agent.js`: the AI gets WIT's short voice sheet (nothing of his own in it), right after `openings(x.history)`.
3. `jarvis/front.js` `sum()`: "split $86.40 four ways with 20% tip" said $5.18 each, for 20 people. Now $25.92 each, for 4. This bug is live on `day-0101p-all`.
4. `renaissance/os/jarvis-plus.js` `heardMind`: `window.JWIT.note(t, r)`, so the banks never repeat what the AI said.
- `?v=` bump: `jarvis/loose.js`, `human.js`, `ear.js`, `plain.js`, `wit/index.js` and its parts. `sw.js` and the pocket build: `jarvis/wit/*.js`, `jarvis/wit/bank/*.js`.
- **For BRAIN, red on `day-0101p-all` without me too (`test_jarvis_talk.cjs do`):** after an alarm "actually 6 30" and "never mind I don't need it" get "Go on, I am listening", and "ok do movie night instead" gets the key offer. `front.js` takes them before the older ears.
- STATE.md (I did not touch it), line to paste: `JARVIS WIT (Fri 01-01): varied answers without a key, on day-0101p-wit, report docs/os/brief/day-0101p/wit.md; open: wit-wire.patch, ?v= bumps, sw.js list.`
## Changed files
New `jarvis/wit/**` (10 files, 9 banks), `tests/wit/**`, `tests/test_p0101_wit_{talk.mjs,page.cjs}`. Changed: `jarvis/{loose,human,ear,plain}.js`; expectations in `tests/test_jarvis_{human,chain}.mjs`, `test_jarvis_talk.cjs`, `test_n0101_{hurts,private_ask}.cjs`, `tests/talk/{small,hard}.json` (they asked for the old "needs a key" and "sir" wording).
## Tests
Before the last merge (`fcf4ec376`): wit_page 87/87, jarvis_talk 350/351 (a refusal wording that tripped its own guard, fixed since), hurts 109/109, private_ask 39/39, jarvis_30 378/378, reader_gist 324/324, loose 92/92, thread 104, follow 33/33, smoke 11/11, no_gold and no_greek green.
On the merged code: wit_talk 273/273, chain 57/57, ear 70/70, front 174/174, hands 38/38; private_ask 39/39; with the patch wit_page 87/87, brain page 58/58. jarvis_talk 348/351 in parts: the three are the BRAIN reds above (two others came from one 12 s timeout under load, alone 55/55; one wording widened). hurts 108/109: the split, which the patch fixes (not rerun with it).
Red before me and still red: test_jarvis_human 328/334 (the same six), test_jarvis_reach 431/432 ("LIVE").
## Only a real phone or key can show
How it sounds aloud, whether the humour lands with him, and how the voice sheet changes a real AI's answers (no key here).
## What did not work, honestly
- A critic judged 166 of 352 answers in long talks (47%) as not fitting. Repaired since, not judged again by a fresh one. My own last look at 166 sentences on the page: 3 misses. The third and fourth sentence still sometimes gets a kind but general line. Real follow-up needs the AI key.
- Live voice and the intel page use `chain.js` without `JWIT.note`: a stray fragment there can be taken for an answer.
- What still repeats is mostly other teams' fact answers: "whats the plan", "whats new", "what did i miss". They come from the core and the day module.
- Facts and quotes were checked by a helper, 41 corrected; the well known ones from memory, not at a source.
- A test of mine in `522bb1b3d` held one real weekly figure (it already stood in STATE.md here). Replaced by an invented one; the old commit keeps it.
## Next
Let him say "that was a good one" or "not funny" and learn which kinds land. Vary the day and news sentences in the core the same way (`wit/pick.js`).
