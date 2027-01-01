# BRAIN: the AI answers first (Fri 2027-01-01, branch day-0101p-brain)

With a free key on this device every sentence goes to the AI first, with the talk so far, the date, what MEMORY lets out and the tools. The old ears are its tools and its net. Without a key he still answers, and a dead end is an honest line plus one tap to look it up.

## What to say
| Say | What happens |
|---|---|
| "set up smart mode" | one sheet: open the key page, paste, it tests itself and says hello |
| "why do cats purr", "help me prepare for a hard talk" | the AI answers, word by word, with one small word for the brain that answered |
| "remind me at 6 to call the shop and tell me who wrote Dune" | both parts in one go |
| "find three free invoice apps and put the best in my notes" | he looks, names the best, asks once, and your "yes" writes the note |
| "split a bill of 86 dollars between four people with a 20 percent tip" | $25.80 each, at once, no AI |
| "between us: ..." | never sent to an AI |
| "send it" (after "I kept it here") | his yes for that one sentence |
First: danger lines, no to trade orders, his commands, private things. Then the AI, a second provider when one is out of turns or silent for 4 s, the real reason in plain words, WEB, LOCAL, WIT.
On this device on purpose: bills, tips, discounts, the date, the clock, plain weather, account numbers.

## Wire (files that are not mine)
- `tests/run_area.py`: add `test_p0101_brain_hands.mjs`, `test_p0101_brain_front.mjs`, `test_p0101_brain_page.cjs`, `test_p0101_brain_key.cjs`, `test_p0101_brain_core.py`.
- Version tags: `jarvis/{chain,agent,front,hands,key-setup}.js`, `renaissance/os/jarvis-plus.js`.
- Pocket rebuild after the join: the phone gets the new `core/{brain,planner,context}.py` only then. Commit BOTH new `py/std-*.zip` and `py/rest-*.zip` (without them the phone engine does not start).
- Optional, `renaissance/jarvis-october.js`, first line inside `const key = () => {`: `const J = W.JARVIS_SMART; if (J && J.setupKey) { J.setupKey(); return; }`
- Not shown yet: MEMORY's offer (`r.offer0`), the planner's `left` list. `STATE.md`: one line that the AI answers first when there is a key.

## Changed
`jarvis/{chain,agent}.js`, new `jarvis/{hands,front,key-setup}.js`, `renaissance/os/jarvis-plus.js`, `core/{brain,planner,context}.py`, tests `p0101_brain_*`.

## Tests
- Mine, green: front 187, hands 38, page 58 (talk 29, hands 8, mix 11, down 10), key setup 77 (alone; runs out of time beside two other browsers), core 18.
- Old ones, green: chain 56, agent 269, mind key 72, private ask 39, breakers tricks 28, deep brain 52, follow 33, ready 17, GUARD danger 10, greedy 12, lists 4. Whole talks: ideas 23, money 51, work 53, day 55, hard 64, all of them.
- Red, talks `do` 48/52 (52/52 this morning, red since the join of 2:04 PM; **PHONE**): "wake me up at 7" and "lights off" now open the iPhone's app, so "actually 6 30", "never mind", "movie night instead" find nothing to change. "turn it on then" is refused as a trade. Decide: JARVIS's own alarm first, or PHONE learns the follow-ups.
- Red, others: `jarvis_human` 328/334 (the same 6 before me). `n0101_mind_page` 17/21: two were a bug of mine, fixed, the whole file not run again; two lines are old ("latest iphone" answers from the web, "google ..." opens Google). Talks `small` 52/53 ("Thanks, good night" gets an odd line, WIT).
- For WIT: `wit/index.js` `note()` reads the word "account" in a saved bonus as a misunderstanding; `jarvis-plus.js` stops it for money only.

## Only a real key, phone or computer can show
No real key was used: real speed, the providers' real limits, Google's search with his key, pasting on a real iPhone, Claude on his own PC or Mac. To check the core, 51 sentences went to the signed-in `claude` in this container: plan turns, no key, no payment.

## Did not work, or weak
- Google's terms ask to show its search suggestions beside a searched answer; there is only a "More on Google" link. Their pages disagree on whether free keys may search at all.
- Whether Groq's own search is in its free plan is not written down; when it refuses, he says so and looks it up himself.
- Without a key many questions about the world still end in "One tap looks it up". The key is the real fix.
- "turn my phone to silent" goes to the AI, which can only explain it: a web page cannot do it.

**Next:** Show MEMORY's offer as two buttons; the steps of a long job as a list he can stop; Google's suggestions under the answer.
