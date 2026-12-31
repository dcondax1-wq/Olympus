# LIGHT lane, round two (night of 12-30, branch `night-1230-light`)

Every answer now gets its own hologram. The old flat panel is gone from the code, not only hidden.

## What he can now ask (exact sentences, all looked at in pictures)
| He says | He sees |
|---|---|
| "Run me through tomorrow", "Anything due Friday", "What do I have on Friday" | the day as a line of hours, his things on it, the free stretch lying on it |
| "What is on this week?", "What is on my calendar this month?" | seven days with a slab for each thing; a real calendar month |
| "Set a timer for 10 minutes", "Set an alarm for 7 AM", "What time does the market open?" | a dial that really runs down |
| "How many days until Friday?", "When does trading come back?", "What is the biggest risk right now?" | the days left; the risk shows the day the trades are due |
| "Show me my last trade", "Biggest win", "Show me the last NQ session" | entry, stop, target, exit with times; candles |
| "How did I do this month?", "Which day do I lose most?", "What is my win rate?" | month in money, weekday bars, share won |
| "Which account is best?", "How much room does ATLAS have?", "What is the max loss on the 50K?" | the best one steps forward; one account asked = that account on top |
| "Where are my leads?", "How is the agency doing?", "Who do I call today?" | map by town, funnel, the call list |
| "Split $900 3 ways", "What is 20% off $80?", "Tip on 62 dollars", "Convert 50 miles to km" | the parts, or the sum step by step |
| "Add a task: call the bank tomorrow", "Mark call the bank as done" | the day it lands on with the new task leading; the tick and what is left |

- **Words win.** The picture is picked from the question and the words. A picture with other numbers than the words is dropped. No data, a failed thing or two possible trades = no picture.
- **First line** is the thing itself: "Turn the PC on by 2:45 PM tomorrow." A tap says why.
- **While he speaks** the part he names lights up, and a long list moves to that line.
- **Between questions** the old picture folds into the core first. Measured in a moving run: never two pictures at once, a fast second question included, and the light sleeps when nothing moves.
- **Live talk**: words, four buttons, camera and hologram on one phone screen. A question that needs his yes clears a half-covered answer first. With an answer up, the camera sits in the corner by the core. The setup page has the core, numbered steps, own switches, no white square.
- **Laptop**: no empty SYSTEM CORE meters. Without a computer it says "Next for you": his next tasks, the day a trade is due, the next big release. With a computer the meters are back.

## Wire (lead)
- `sw.js`: add `renaissance/jarvis-holo-kinds.js`, `renaissance/jarvis-picture.js`, `jarvis/visuals-answer.js`.
- Tags raised in `more.html`: reactor.js, home.js, reactor.css, `jarvis-talk.js?v=2`; in `jarvis-reactor.js`: `jarvis-holo.js?v=2`, `reactor-panels.js?v=5`.

## Tests
TESTS_TABLE

## Not mine, seen on the way (MIND)
- "How much to pass" and "My goals" answer with the LIT target rule. "Where are my leads?" says "You have not told me". "What happened today in the market?" answers about money. "Compare Zlarior and ATLAS" says "I found no one like Zlarior" (the picture is right).
- "Make a list: milk, eggs, bread" makes a list called "a".
- "Show me the last NQ session" only says "Opening NQ."
- "What do I have going on?" finds nothing.

## Only his phone can show
- Real speed of the fold and the grow (here the browser draws without a graphics chip).
- The live talk with a real key, his real camera and iOS sound.
- Weather: no city is saved in the test, so that hologram was only checked with made-up data.

## Pictures (made-up tasks only): `light/`
`tomorrow-before/after`, `timer-before/after`, `split-after`, `setup-before/after`, `all-kinds`.
