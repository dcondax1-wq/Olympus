# EAR, round two (night 12-31): what he understands now

**The goal of 85% first try without a key is not reached.** New lines nobody prepared: 32-50% right in most rounds, 63% in the last one (one round, so not yet a trend). A free AI key is the real cure for open talk.

## First-try scores (60 new lines a round, judged by eye, written down before any fix)
| Round | No key | Wrong acts | | Round | No key | With a pretend key | Wrong acts |
|---|---|---|---|---|---|---|---|
| 1 | ~50/81 | - | | 9 | 26 | - | 0 |
| 2 | 25/62 | - | | 10 | 26 | - | 1 |
| 3 | 26 | 2 | | 11 | 27 | - | 1 |
| 4 | 15 | 0 | | 12 | 19 | - | 0 |
| 5 | 31 (words only) | 1 | | 13 | 24 | 44 | 0 |
| 6 | 25 (words only) | 0 | | 14 | 23 | 40 | 1 |
| 7 | 30 | 0 | | **15** | **38** | **43** | **0** |
| 8 | 22 | 1 | | | | | |

"Right" includes a fair "that needs a key". The pretend key only shows WHERE a line goes, not how good a real mind's answer is.
After the fixes the same rounds read about 50-57 of 60 (3, 9-14). That says the causes are fixed, not that the next new line works. Round 4 reads about 46 and round 6 about 54; rounds 5, 7 and 8 were not run again on the final code.
The seven wrong acts were on his own lists, reminders and spending log (wrong item off a list, wrong day, a what-if sum logged as spent). None touched trading, moving money or sending. All seven are fixed, and two more found while testing (a planner task and a routine changed by a loose line).

## What he understands now (his words -> what happens)
- "add onions garlic and tomatoes" / "forget the garlic" / "make it two packs" -> three things, one off, one changed.
- "remind me tomorrow at noon to email X" / "push it an hour" / "never mind delete that" -> moved to 1 PM, then removed.
- "make it saturday morning" -> the task moves. Before, he said "Changed" and it had not moved.
- "set an alarm for 630" / "make it 645" -> the next 6:30, then 6:45.
- "rent 950 plus power 120 plus phone 45" / "leave out the phone" / "times 12" -> added up on the phone, never sent.
- "whats 20 percent off 85" / "plus 6 percent tax"; "75 degrees in celsius" / "is that warm" / "and 32".
- "my plate number is ABX 402 remember it" / "whats my plate number" -> kept and said back on this phone.
- "is tomorrow a holiday" / "so the market is closed" -> about that day, not about now.
- "move it to friday" with nothing on the table -> he asks which one. Before, he moved the keep-alive task.
- 385 meanings with about 2,090 sample wordings (`jarvis/sense.js`), matched by the phone's small model, or by words until it has loaded.
- Old rules must fit the question (`misfit`); otherwise their answer does not count.

## Private lines with a key
Found and closed: a sum of his own bills went into the AI request. A bill with its figure now stays on the phone (`chain.js` HIS_BILL). In the captured requests of rounds 14 and 15 no plate number, code, name, family line or bill was found. This was checked by searching for those words, on those lines only.

## Checks
- `test_ear` 70/70. The brief's suites are green. `know` 88/92 and `connect` 169/170 fail the same without my changes.
- 328 lines without a key: 328 of 328 on the final code. When the machine is overloaded one line ("undo") can fail, see below.
- Pocket: private, page, offline and pocket pass. `speed` 12/14, the same two fail before my branch.

## Still wrong
- Free writing without a key ("write a follow up to the salon owner", "write it for me").
- "how much is the pro plan", "do they have a website" after a lead, "what do I write" after an objection.
- "how much" after "should I save some"; "I cant focus" and "im bored" get a poor answer.
- "undo" right after a change sometimes says "changed since then, so that stays" when the machine is loaded. It fails safe. The check is `core/tools_commands.py` `back()` (`rev != last`), not my file.

## Wire (files I do not own)
1. `sw.js` precache: add `jarvis/ear.js?v=1`, `jarvis/sense.js?v=1`, `jarvis/act-thread.js?v=2`.
2. `renaissance/os/os.js` and `phone.js`: `./jarvis-plus.js?v=12` -> `?v=13` (it changed and loads the ear).
3. `chain.js?v=36` -> `?v=37` wherever it is loaded; same for `human.js` and `thread-day.js` (both changed under `?v=1`, imported by `chain.js` and `recall.js`).
4. Optional: `jarvis/anywhere-ask.js:212` loads `act-thread.js?v=1` -> `?v=2`. The other pages do not have the ear yet.
5. The WORK lane's writing: the draft stays "the last thing" (`it.kind === 'draft'` in `ear.js`), so "make it shorter" can hook in there.
