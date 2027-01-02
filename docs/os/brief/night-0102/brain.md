# BRAIN report (Sat 2027-01-02), branch `night-0102-brain`
## What he can now say
| Say | What happens |
|---|---|
| "build me a website for a bakery", "make me a plan to get fit / to learn spanish" | the workshop hears it first, before any AI or joke, typed or to the live voice. Slow writer: after 20 s "Still on it", and timers and questions go past it |
| "why that one" · "are you sure" · "make step 2 simpler" · "the other one" · "ok do that" | stands on what was just said, two and three questions deep, with and without a key, also about a made thing. "Ok do that" asks, and only his yes writes the task |
| "how should I ask my boss for a raise", then "what would you write", then "shorter" | a message he can send, 25 situations (raise, unpaid invoice, first client, price rise, deposit, refund, no, sorry). Brackets where only he knows. Never sent |
| "what laptop should I buy", then "under 500 dollars" · "can I afford a 400 dollar car", then "what about a 200 dollar one" | the part of the answer that fits (it was filed as a $500 expense before); his own figures stay on the phone, never to the AI |
| "my flight is at 6 tomorrow morning", then "when should I get up", "remind me two hours before" | the hour is worked out from his own words, "move it to 5" and "undo that" still work. What he told stays in this talk only |
| "I want to start a car detailing business", then "how much do I need", "what do I buy first", "when do I break even", "how much will I make" | the open plan answers with its own sums, and says they are guesses |
| "make me a flyer for a yard sale and open instagram", "add eggs to my list, set a timer for 10 minutes and tell me the capital of peru" | every job is done, and one that failed is named. "Find out what a food truck costs while I work and tell me later" is a job beside his day |
| "write a message to my landlord and remind me to send it at 6" | the reminder is set, then "What should the message say?", and his next sentence is the message. The reminder stood in the letter before |
| "my car makes a weird noise", "can I still drive it" · "I want to learn guitar", "how long does it take" · pancakes, "how many eggs", "what if I have no milk" · "my back hurts", "is it dangerous" (that got the trading risk) | without an AI a rule of thumb or the answer before, and it says so |
| "undo that", "add eggs to my list", "translate good night" while a page or a poem is open | the undo takes back whatever changed last, his list or the piece. With a key the eggs went to the poem writer before |
| "my girlfriend left me and I feel awful" · "my boss never listens to me", then "what should I do about it" | an answer with the sentence to say and three steps. It was filed in his memory before |
| "my boyfriend hits me", "my dad hits me", "someone raped me", "I was mugged", "someone put something in my drink" (it said **"Go on, I am listening."**) | help first, before everything but 911/988: the free line that fits stands in the one line he sees, then a first step. Never to an AI, and nothing stays on the phone (looked) |

With a key a hard question gets a second look by another model (12 a day, 25 with two keys, then one call; spoken answers never wait for it). No dead end: what he cannot do ends in an honest line with a search and a Claude link.

## Wire (lead)
1. New files for the offline list: `jarvis/extra/thread.js`, `jarvis/think-twice.js`, `jarvis/extra/words.js`.
2. Build the phone pocket from the new `core/jobs.py` (`python tools/pocket_build.py`); until then the phone has the old job rules.
3. FACE may show `reply.work` and the event `jarvis:step` (`detail.long`) while he works.
4. `jarvis/extra/harm.js` belongs on the offline list too (it holds the help lines, they must work without a signal). The live voice rule and line 80 of `jarvis/which.js` are in your join already, seen at 2f858aa9.
5. `jarvis/short.js` (not mine): an answer that starts with a long "1. ..." shows only "1." on the card. In `firstSentence`, first thing inside the `while`: `if (/^\d+$/.test(t.slice(0, m.index))) continue;` (tried in a copy, "17." stays).
## For the other teams
- **STUDIO** `hear` is one queue: while the writer works, a line that is not its own should return null at once (I go round it with `JSTUDIO.atWork`). "Make the headline shorter" is refused without a key.
- **PAPERS** "change it to 4 hours" on an invoice is not known. A plan for a habit ("wake up earlier") has no kind; he gets advice instead.
- **KNOW** "and 15" after "20 percent of 350" gives 20% of 15. "How much can I put in" after Roth is lost. "Something cheaper" after a gift reads "something cheaper" as what Mom loves.
- **HANDS** "put my brother's birthday on my calendar for tomorrow" makes the title "Brother's birthday on my calendar". "Play some jazz and dim the lights" looks for a song called that.
## Changed and tested
`jarvis/{front,chain,agent,brain}.js`, `jarvis/extra/{thread,second,words,index,jobs}.js`, `renaissance/os/jarvis-plus.js`, `core/jobs.py`, `tests/p0101_brain_rig.cjs`, `tests/test_n0102_brain_*`.
Own: thread 128, words 315, harm 260, private 283, several 90, make 103, second 47, jobs.py 38, make page 18, talk page 28 (34 with a freshly built pocket): 0 bad. Neighbours: front 191/191, agent 269/269, chain 57/57, act 654/0, meaning 161/161, mind key 72/72, mind page 21/21, key page 77/77, private ask 39/39, web private ok, live core 95/95, live endings 128/128, exam kinds 33 of 37 (0 red, 4 known). Four browsers at once make three page suites time out; alone they are green.

## Only his phone, key or Mac can show, and what did not work
No real key was ever used: every AI here is a pretend one. Background jobs need a free key or his Mac. His Obsidian vault is not reachable from here.
- The finished task gate (`day-0101p-test1b`, FINAL 1305db92) is merged in: `test_p0101_which.mjs` 139/139, in the page live 24, atonce 37, danger 14, cal 38, callater 24, spoken 23, slow 6, calsame 54, all green. `review`, `later` and the joke talks broke off when the browser crashed under load; every lost talk of `review` was green when run alone. The groups `caltalk` and `talk` were not run.
- "every Sunday at 6" = 6 PM. After tax = a 30% rule of thumb. No guessed rephrase buttons. "My budget is 300" stays on the phone with a key (his figure); "under 300 dollars" goes with the question. Offline, "what is <city> known for" still ends at a search link.
