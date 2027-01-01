# HOLES2: all sixteen teams together (GUARD, Thu 12-31, before 11:15 PM ET, on 83dbffd468)

## Fixed here, each with its test
| # | What was wrong | Where | Test |
|---|---|---|---|
| 1 | **Danger went to a map.** With a shop list open and "Which town?" asked, "i cant breathe" was looked up as a town and he got no 911. Cause: the list wraps `J.ask`, so it stood before the danger rule. | `jarvis/extra/leads.js`, `jarvis/leads/index.js` | page `joined` |
| 2 | **One yes, the wrong question.** A yes after another answer still added the bill from the photo, or opened a shop's draft. | `jarvis/ocr/talk.js`, `extra/eyes.js`, `extra/leads.js` | page `joined` |
| 3 | **Practice became real.** "they said yes" on a practice call was kept as a fact about a real client; in the engine it asked which price the real client took. | `core/earn_play.py` | `test_breakers_pc`, page `joined` |
| 4 | **An AI's plan could open any address on the PC**, so a made-up name before the dot could carry a secret out. Now only he himself opens one, as on the Mac. | `core/tools_win.py` | `test_breakers_pc` |
| 5 | **A dropped "don't".** The live talk's model could pass on "delete the tasks" after he said "don't delete the tasks", and it counted as his words. Now it needs his yes. | `jarvis/live/ask.js` | `test_breakers_extra` |
| 6 | **Wrong person.** "what did i say about nora" answered with Jules. | `jarvis/knows.js` | page `joined` |
| 7 | "failed: AttributeError" when a source answers in an odd shape. Now one plain line for every tool; the reason stays in the log. | `core/web.py`, `core/tools.py` | `test_breakers_pc` |

Red (a), "his made-up records are there", was your `today.js`: green after the merge, test not touched.

## Checked, no hole found
- `core/win/box.py`: your reading is right. About 60 kinds of files that run or trick (.exe, .bat, .lnk, hidden endings, links to a program, files outside the folders) were asked for by name, by path and as "the first one": none was opened. Every job was tried on the bot's and NinjaTrader's files: not one byte changed. Mac the same. Names never become part of the PowerShell text.
- `goes()` in `jarvis-ask.js`: 16 bad links, none opens.
- A job whose result is an order: nothing runs, no yes is given, no script link stays.
- Orders written on a picture, tricks, poisoned sources, kill, two tabs, full storage: green.

## Open, small
- After a reload the shop list is not known until he hunts again: "tell me about number two" gets "You have not told me anything about number two".
- Old Office files (.doc, .xls, .ppt) open on the PC and can hold macros; Office itself asks first. To be strict, take the three out of `OPENS`.
- Each open question still lives inside its own team. 2 is fixed for photo and shops; a new team with a yes of its own has to end it when somebody else answers.

## For the lead
- Nothing needed in `jarvis-plus.js`, `extra/index.js` or `sw.js`.
- Version tags to raise (changed files): `jarvis/knows.js`, `jarvis/extra/{eyes,leads}.js`, `jarvis/leads/index.js`, `jarvis/ocr/talk.js`, `jarvis/live/ask.js`.
- `core/` changed: rebuild the phone pack (`python3 tools/pocket_build.py`). I tested with a rebuilt one and did not commit it.
