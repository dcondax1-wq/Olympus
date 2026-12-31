# MONEY, wave one (Thu Dec 31)

All of it works without a key and stays on the device. No kind of trade, bet, account or bot can become a DO or a money move.

## What he can say now
| Say | What comes back |
|---|---|
| "What if I sell stickers on Etsy", "Idea: a car wash app", "Is dropshipping worth it", "I have an idea" | One line: DO, PARK or DROP, why, the money and where that number is from, or "I do not know", what kills it |
| "Why", "What would change your mind", "Did we already try Kalshi" | Hours, cost, what we tried, what turns it into a DO |
| "I sell 10 a week for 20, they cost me 8, 6 hours a week" | Judged again on his own numbers |
| "Park it", "Drop it", "Do it anyway", "What ideas are parked" | His word stands. Parked = silent until Sunday, then only the best one |
| "Read my statement" | A sheet with one button. Finds what repeats, got dearer or was charged twice. Then "What should I cancel", "Keep the gym", "I canceled the gym", "Forget my statement" |
| "My rent is 700 a month, due on the 1st", "What are my bills" | Bills with their next day |
| "I opened an account at Cedar Bank today, 300 dollar bonus, deposit 1000 within 90 days" | Last day and what is left. Then "I deposited 400 for the bonus", "What is left on my bonus" |
| "I get paid 1100 every two weeks, next on Friday", "Plan my paycheck", "I have 400 until payday" | Bills before the next check, what is left for each day |
| "What is my goal", "How far am I from my first client" | One line to the first paying client, and the next step |
| "What's my money move today", "Another one", "Did it" | One thing, the same all day. Undone three days = smaller |

## Wire (tried on a copy, all four needed)
**1. `core/planner.py`, `route`**: add `tools_ideas` to its import line, and directly above `if work(text): return run("work_say"`:
`    if x := tools_ideas.first(text): return run(*x, agent)`
**2. `core/planner.py`, `can`**: add `tools_ideas` to its import line, and directly above `if not context.talk()["ask"] and not store.meta("stop") and (w := work(`:
`    if not store.meta("stop") and (x := tools_ideas.first(text, last == "page")): return {"ok": True, "tool": x[0], "weak": False, "plan": False, "ask": False, "agent": False}`
**3. `renaissance/os/jarvis-plus.js`** (BRAIN: this one line pair lets him hear every sentence above, before any AI), above `// THE EAR`:
`  const ideas = import('../../jarvis/ideas.js?v=1').then((m) => m.createIdeas({ OS })).catch(() => null);`
**4. same file, in `usual`**: `K = await work, no =` becomes `K = await work, X = await ideas, no =`; `h = (T ? await T.hear(t)` becomes `h = (X && !no ? await X.hear(t).catch(() => null) : null) || (T ? await T.hear(t)`; `if (T) T.note(t, r);` becomes `if (T) T.note(t, r); if (X) X.note(t, r);`
Then `jarvis/ideas.js?v=1` into `sw.js` if it lists files, and `python3 tools/pocket_build.py`.
Without 1 and 2: "why", "should I start a YouTube channel" and sentences with two numbers go elsewhere. Without 3 and 4: no file button, no morning line, no Sunday idea.
Morning and Sunday come as `jarvis:notice`, ids `money-move` (5 to 12) and `idea-sunday` (Sunday 9 to 21), once a day, private, silent. Who speaks them aloud is BRAIN's choice.

## Files
New: `core/tools_ideas.py`, `core/tools_bills.py`, `core/tools_goals.py`, `jarvis/ideas.js`, `tests/test_core_{ideas,bills,goals}.py`, `tests/test_jarvis_ideas.mjs`, `tests/talk/ideas.json` (red until the Wire lines are in).
Changed: `core/tools_money.py`: canceled subscriptions were still counted in the monthly total. Fixed. The other files on my list are untouched.

## Tests
| What | Result |
|---|---|
| New: Python 46, Node 29, talk lines on the phone page | all pass, 23 of 23 talk lines |
| Talks with the Wire lines, no key | money, work, day, do, hard, small: all pass, as before |
| Money and work with a pretend key, at full speed | 59 of 104 before and after, no new miss |
| `tests/test_core_earn.py` 35, `tests/smoke.py` | pass, 11 of 11 |
| `tests/catalog`, about 1,770 | 3 red, the same 3 on the start commit: `test_change` when_normal, `test_flagship` J001_normal, `test_talk` sixty_in_a_row |

## Only a real phone or file can show
- That iPhone Safari opens the file list from the sheet, and that a bank's own export is read right. I had only invented statements. A PDF is read line by line and can miss a charge; the answer says so.
- How the lines sound aloud, and how speech to text writes the amounts.

## Honest limits
- The money ranges are mostly our own estimates of November 14 and pages read on December 31, not results. Sources: top of `core/tools_ideas.py`.
- An idea it does not know gets PARK and "I do not know". "Idea: ..." with nothing about earning stays a note, as before.
- He cannot see whether a subscription is used, he checks no bank offer, and he cancels, opens and pays nothing.
- "Done" or "another one" counts for the money move only right after he asked for it. After the morning line alone: "I did my money move".
- On the computer a statement over 180 KB is refused, the phone takes 12 MB. Ideas, bonuses and payday do not travel between his devices.
