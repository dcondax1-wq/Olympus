# NOTICE lane, night 12-30: he speaks first, remembers and coaches

Branch `night-1230-notice`. Only owned files and new ones. `core/` untouched, so no pocket build is needed.

## What he can now do
- **Speaks first.** Opening JARVIS shows (and says, if his voice is on) the one thing that matters most, with the why and the one thing to do. 24 kinds of things are watched: 7-day clocks, silent PC, payout close, bills against payday, promises, deadlines, leads, birthdays, tasks he keeps moving. Nothing worth saying = silence. Never the same thing twice a day unless it changed.
- "why this", "not now", "stop telling me about bills", "tell me about bills again", "tell me earlier about bills", "what have you noticed", "what did I mute"
- **Bookends:** "good morning" / "brief me" (under 40 s spoken; work day, weekend, holiday and empty day differ), "good night" / "I am off to bed" (offers to move what is open to tomorrow, only on his yes, with undo), "run me through tomorrow", "run me through the week", "how was my week". "what did I miss" and "where do I stand" stay with the older answers, which already had sources.
- **Memory:** hears "my sister is called ...", "I work 9 to 5", "I get paid every other Friday", "my goal is ..." in passing and keeps it. Asks before keeping anything sensitive, never keeps passwords, card or account numbers, points out a contradiction. "how do you know that", "that's wrong, it is ...", "forget that". It is used: work hours are not free time, bills are checked against payday, the push comes from the goal, short answers shorten the brief.
- **My memory page:** "What I know about you" with the sentence and day it came from, what it was before, what it is used for; subjects he silenced and the way back.
- **Coach:** "push me" (one a day), "I want to buy another account" (says no with his real count, fees and the tested odds).
- **Alarm that rings with JARVIS closed:** "set an alarm for the keep-alive" gives a calendar file for 2:00 PM ET.

## Fixed on the way
- My memory on a phone: the tab bar covered the Undo button, so Forget could not be taken back. Now it can.
- An hour with a Google calendar event in it was offered as free time by my own first version. Fixed and tested.

## Wire (files I do not own)
Bump, because their content changed:
- `renaissance/jarvis-home.js:17` `'./jarvis-thread.js?v=3'` -> `'./jarvis-thread.js?v=4'`; `renaissance/more.html:183` `jarvis-home.js?v=21` -> `?v=22`
- `jarvis/vault-link.js:14` `'./recall.js?v=1'` -> `'./recall.js?v=2'`; same tag in `renaissance/memory.js:2` and in `jarvis/sw.js:56`
- `jarvis/chain.js:42` `'./vault-link.js?v=5'` -> `'./vault-link.js?v=6'`; same tag in `renaissance/memory.js:130` (and in `jarvis/sw.js` if listed)
- `jarvis/memstore.js` has no tag anywhere: the service worker version bump has to carry it.
Add to `sw.js` / `jarvis/sw.js` next to `recall.js`: `jarvis/notice.js?v=1`, `jarvis/notice-day.js?v=1`, `jarvis/learn.js?v=1`, `renaissance/jarvis-notice.js?v=1`.
For DESIGN / LIVE (optional): `addEventListener('jarvis:notice', e => ...)`, detail `{ id, kind, text, why, do, ask, level: 'must'|'soon'|'tip', private }` or null. `private: true` must never go to a provider. `JNOTICE.notNow()` and `JNOTICE.mute(kind)` are there for buttons.

## Tests
| Suite | Result |
|---|---|
| new `test_n1230_notice.mjs` (a year of invented days, 1,825 looks) | 49/49 |
| new `test_n1230_learn.mjs` (80 lines of talk, 20 that must not be kept, and more) | 130/130 |
| new `test_n1230_day.mjs` | 48/48 |
| new `test_n1230_page.cjs` (real JARVIS page) | 14/14 |
| new `test_n1230_memory.cjs` (402, 320, 1440 wide, light) | 20/20 |
| old: j-memory 173, j-memory_page 23, j-watch 39, j-room 24, j-room_page 29, jarvis_30 351, act 654, brain3 354, chain 56, skills 281, notes 12, page 46, catalog memory/daily/personal/hello, no gold, no Greek, theme | all pass |
| `test_jarvis_brief.mjs` 23/24 and `test_w26_start_by.mjs` 21/23 | **red before me too**, same checks (dates and the 12-28 hand trades in the published data) |
| `test_jarvis_home.py` | **not run**: no Python Playwright on this machine |

## Only his phone can show
- His voice saying the first line (an iPhone needs one touch first; here the voice did not load, so only the words were checked).
- "Add to my calendar" opening the iPhone Calendar with the alarm.

## Honest limits
- With JARVIS closed an iPhone page cannot talk, listen or wake itself. What reaches him: alerts his own PC sends (PC on, app on the Home Screen, alerts allowed) and calendar alarms. Bills, promises and plans never leave the phone, so no alert can carry them.
- He hears in passing only plain sentences of known shapes (work, pay, people, home, goals, likes), not everything.

## Left
- Weather for his town (needs the town he told and one more outside host: the lead's call).
- The memory lives in one browser: Safari clearing its data erases it unless he uses Backup.
