# MAKE: he says "add a ..." and it is there (Fri 2027-01-01)
State: done, works by itself on branch day-0101p-make, nothing in progress.

## What he can now do (the exact sentence)
| Say | What happens |
|---|---|
| "add a panel with the weather", "put bitcoin on my screen", "add eth too" | live panel, stays after a reload, no key needed |
| "make a counter for cold calls with a goal of 50 a day", then "I made 12 cold calls" | 12 today, 38 to go |
| "put a savings goal on my screen, 5000 by June", then "add 500 to my savings" | $500, $4,500 to go |
| "add a chart for my weekly income", then "log 800 for my weekly income" | the line grows |
| "add a calculator for what to charge for a website", "add a profit calculator" | 17 ready calculators |
| "add a button that opens Discord", "add a list of roofers to call", "add a stopwatch", "add snake" | buttons, lists, 11 ready pages and games |
| "when I say work mode, open the agency page and start a 50 minute timer", then "work mode" | his own command |
| "change your colour to red and call me boss", "move the bitcoin panel to the left", "take it off again", "put it back", "undo that" | changed, moved, off, back |
| "build me an app that tracks my workouts" | a counter at once; an app no ready part fits becomes an order |
| "change the planner so it shows two weeks", then "yes" | an order: his words, one line, one yes. His yes opens Claude with it; "not now" keeps it, "undo that" drops it |

Safe: panels are data, never code. Richer pages run in a closed frame (`sandbox="allow-scripts"`, no same origin, no network). Trades, sizes, bots and payments are refused when made, when read back and when run.
An open question ("For which city?", "What do I count?", "Shall he start now?") takes an answer to it and nothing else. Any other line closes it and goes its normal way, so a later "yes" starts nothing.

## Wire
1. **Open, privacy, four files that are not mine:** `git apply docs/os/brief/day-0101p/make-town.patch` (`jarvis/{thread-day,human,tools}.js`, `jarvis/web/sources/sky.js`; one import and one check each).
   Without it, and without any panel of mine: "what is the weather", "Which city?", "my tooth hurts badly" goes out to the town search. With it: nothing goes out, "Boston" and small towns still work.
2. `sw.js` and `tools/build_web_dashboard.py`: `jarvis/make/**` with `make.css` and the new `towns.js`. Register the 8 suites. Rebuild the phone engine only if its files changed.
3. In already: panels at page load, his counter before the old ear, his build sentences before the AI. APPBRAIN can use `createMake({ mind: ask })`; not tried there.

**Files**, all new: `jarvis/make/` (18 files), `jarvis/extra/make.js`, `core/tools_make.py`, `tests/test_p0101_make_*`. Nothing else was touched.

## Tests
On day-0101p-all as of 2:36 PM: spec 87, read 283, mind 181, feeds 64, city 39, draw 55, BRAIN's front 155: green.
**Page: 70 of 70 with make-town.patch, 64 of 70 without it.** The six are the guard test for the hole above; they stay red until the patch is in.
With the patch the neighbours are as before: thread 36, WEB sources 1469 and engine 112, agent 269, `test_jarvis_human` 328 of 334 (the same six red).
One or two merges earlier, also green: frame 79, core 11, GUARD's reach 13, october 56, no gold 9, no leak 20.
Red, not from here: `test_p0101_web_book` (16 wrong, WEB), `test_tired`, `test_attack`, `test_repo_secrets` (`research/lit/taught/watch.py`).

## Only a real device can show
iPhone Safari (frame, app links, swipe), the timer's sound, a real AI key writing a panel, live feeds on his network, Mac and PC.

## What does not work
- "move it up" alone: the guard takes it for a stop order. "Move the weather up" works. Left as it is on purpose.
- "add a panel for the nasdaq price": an older rule answers it as a trade order. Not our file.
- A made page with an endless loop can freeze Safari once; the next time it waits for his tap.
- Without a key, free wishes outside the ready parts become an order (Instagram followers, a soundboard).
- Next: Nasdaq price as a panel from our own files, agency numbers (leads, pipeline $) as live tiles, his own photo on a panel.
