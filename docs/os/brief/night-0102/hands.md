# HANDS, night of 2027-01-02 (branch night-0102-hands)
## What he can do now, and the exact sentence
| Say | iPhone page | Computer page | JARVIS Desk (app) |
|---|---|---|---|
| "open Spotify, set a timer for 10 minutes and open Maps" (up to 8) | timer runs, a button per app | same | all of it, by itself |
| "work mode", "movie night", "gym time" (11 ready), "my routines" | yes | yes | yes, with volume and music |
| "my work mode is open Gmail and play jazz", "add Discord to work mode", "forget work mode" | yes, kept on that device | yes | yes |
| "open Nike's website", "get me to Netflix" (300 pages), "search eBay for a desk lamp" (40 places) | yes | yes | yes, also "... in Chrome" |
| "put Notes and Safari side by side", "snap Notes right", "go full screen", "hide everything", "put the windows back" | says it is the Mac's | says: JARVIS Desk | yes |
| "close Spotify", "open my latest download", "open the budget file", "open bluetooth settings", "dark mode" | honest line and the nearest way | honest line; settings open | yes |
| "look at my screen" | asks for a screenshot with the plus | he picks a window | yes |
| "text mom I am late and remind me tomorrow at 9 to buy milk" | both | both | both |
| "start a 25 minute focus block", "gym time for 45 minutes" | timer, music button | same | music, sound, timer |
| "open everything I need for the website job" | asks once what belongs to it, then always opens it; "forget the website job" | same | same |
| "try again", "no, the other one" | the last door, the next one | same | only what failed; the next file or app |
| "find the file about the roof quote", "what did I download today", "open 2" | Files app | Google Drive button; browser keys | yes, also what is written in files |
| "what's playing", "next song", "turn it down a bit", "that's too loud" | nearest way | keyboard keys, JARVIS Desk named | yes |
| "open news", "open my accounts", "go to my agency", "open bots", "open my leads" | goes to the page | same | his pages are on the site |
| "can you message people", "how do you call people" | one honest line | same | same |
| "what can you do here" | list for this device | list | list |
Install page: `docs/JARVIS_DESK_INSTALL.md` (6 steps).
## Wire (lead)
1. `renaissance/os/jarvis-plus.js`, in `ears`: after `(window.JMAKE && window.JMAKE.sure && window.JMAKE.sure(t))` add ` || (window.JPHONE && window.JPHONE.many && window.JPHONE.many.takes(t))`. Without it "movie night" opens Netflix but the text on screen is a film joke. Tried here: works with it, not committed.
2. `renaissance/jarvis-voice.js`, in `around(t)`, a new line before `const b = DO.bare(t), w = wants; wants = null;` (fixes a routine said in the first second on a computer, tried: 4 of 4):
   `if (!window.JPHONE && /^(?:(?:ok(?:ay)?|hey|jarvis|start|run|begin|its|it is)[ ,]+)*(?:my )?[a-z]+ (?:mode|night|time|routine)[.!]?$/i.test(t.trim())) return false;`
3. Publish JARVIS Desk again (`tools/jarvis_deep.py OUT --computer`): the app column is only live after that, and Claude asks him for the permissions once more.
4. `docs/INDEX.md`, under JARVIS_DEEP: `| [JARVIS_DESK_INSTALL](JARVIS_DESK_INSTALL.md) | **live** | Put JARVIS on the MacBook, six steps |`

Changed: `tools/jarvis_deep/hands/` {more new, index, jobs, mac, win, README}; `jarvis/apps60/` {many, routine, sites new, phone}; `jarvis/extra/phone.js`; `jarvis/calls/index.js`; install page; `tests/test_n0102_hands_{app,site,proof}.mjs`, `_page.cjs` new, `test_p0101_apphands_kit.mjs`. No core file.
## Tests
New: app 138, site 222 (GUARD's routine hole and EXAM's three misses closed; those also seen on trial join 1), proof 96, page offline 4 and early 4 (early "movie night" on a computer fails until Wire 2 is in). Old, all green: apphands mac 109, win 30, guard 153, page 22; phone after 21, danger 18, links 47, read 100%, siri 54, open 48, page 31; calls 36; no gold, no Greek. Pictures looked at, 402x874 and 1440x900.
## Proof, and what it is not
- PowerShell 7.7.1 from Microsoft's own package source: every text parses with 0 errors and nothing newer than 5.1, the C# in them compiles, window, close, hide and dark texts ran against pretend windows. Every JXA text parses; its Apple names and the volume words were looked up on Apple's own pages tonight. Not found there: two names of the older Discord call script. `launchApplication` (`hands/mac.js:29`, brings an app to the front before keys) is marked outdated since macOS 11: watch it on the real Mac. The words of System Events and Notes are only in the Mac itself.
- Still no real Mac or PC: whether a window really moves, and Windows Search itself. First try: "put Notes and Safari side by side", "put the windows back".
- Offline after a reload works on phone and computer (real browser, server off). "Read me my next event": the site answers from his planner. In JARVIS Desk the connected calendar answers; I did not read the Mac's Calendar app, because its script shows a weekly event only at its first date and would name a wrong one.
## Decided myself
- An iPhone page opens one app per tap; a timer in the sentence runs first, then all are buttons.
- A routine holds only openings, music, sound, windows, timers. A trade word in any piece stops the whole sentence. "Close everything" refused, "hide everything" offered. NinjaTrader, terminals, Claude never moved or closed. Wi-Fi and the like: I open the page, he presses.
- "Try again" never repeats what worked and should not happen twice (note, reminder, timer). "Too low", "make it softer" are not the sound: they can be a price or a text.
