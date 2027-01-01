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
| "change your colour to red and call me boss", "move the bitcoin panel to the left", "make it bigger", "hide it", "undo that" | changed, moved, off, back |
| "add a login to the planner page", "what did I order" | too big: an order for Claude with what, why and how he sees it is done |

Safe: panels are data, never code. Richer pages run in a closed frame (`sandbox="allow-scripts"`, no same origin, no network). Trades, sizes, bots and payments are refused when made, when read back and when run.

## Wire (1 and 2 were tried in a scratch join with BRAIN and SCREEN: both work)
1. **Panels at page load** (else they wait for the engine). `renaissance/jarvis-october.js`, last line:
   `try { if (R.dataset.oct && localStorage.getItem('olympus.made')) import('../jarvis/make/boot.js?v=1').then((m) => m.boot()).catch(() => {}); } catch (e) { /* storage shut */ }`
2. **His counter before the old ear.** `renaissance/os/jarvis-plus.js`, in `J.ask`, the start of `const L0 = ...` becomes:
   `const L0 = (op && ((op.images && op.images.length) || op.exact)) || (window.JMAKE && window.JMAKE.sure(t)) ? null : await loosely`
3. `tools/build_web_dashboard.py` and `sw.js`: take `jarvis/make/**` (with `make.css`) and `jarvis/extra/make.js`.
4. `python3 tools/pocket_build.py`, so `core/tools_make.py` is in the phone's engine (second copy of his panels, the order list). Tried locally, then put back.
5. Register the 8 suites below. SCREEN's `#octmade` is used as it is. BRAIN's `JHANDS` gets `make_panel`, `change_screen`, `made_list` by itself.
6. APPBRAIN: `createMake({ mind: ask })` gives the Claude app the same maker. Not tried there.

**Files**, all new: `jarvis/make/` (17 files), `jarvis/extra/make.js`, `core/tools_make.py`, `tests/test_p0101_make_*`. Nothing else was touched.

## Tests
read 283, spec 61, mind 181, feeds 64, core 11, draw 55, frame 79, page 52: all green. In the scratch join: draw 55, SCREEN's page 36, BRAIN 38 + 68, GUARD's reach 12 of 12.
Around it: october 56, october phone 54, no gold 9, no Greek theme, parse, no leak 20, 27 more JARVIS node suites green.
Red on join as well, not from here: `test_jarvis_human` 328 of 334, `test_tired` (1), `test_attack` (1), `test_repo_secrets` (1, `research/lit/taught/watch.py`). `test_change` was red too (no free hour left today); not compared with join.

## Only a real device can show
iPhone Safari (frame, app links, swipe), the timer's sound, a real AI key writing a panel, live feeds on his network, Mac and PC.

## What does not work
- "add a panel for the nasdaq price": an older rule answers it as a trade order. Not our file.
- A made page with an endless loop can freeze Safari once; the next time it waits for his tap.
- Without a key, free wishes outside the ready parts become an order (Instagram followers, a soundboard).
- Next: Nasdaq price as a panel from our own files, agency numbers (leads, pipeline $) as live tiles, his own photo on a panel.
