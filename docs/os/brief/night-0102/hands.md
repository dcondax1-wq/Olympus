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
| "what can you do here" | list for this device | list | list |

Install page: `docs/JARVIS_DESK_INSTALL.md` (6 steps).

## Wire (lead)
1. `renaissance/os/jarvis-plus.js`, in `ears`: after `(window.JMAKE && window.JMAKE.sure && window.JMAKE.sure(t))` add ` || (window.JPHONE && window.JPHONE.many && window.JPHONE.many.takes(t))`. Without it "movie night" opens Netflix but the text on screen is a film joke. Tried here: works with it, not committed.
2. Publish JARVIS Desk again (`tools/jarvis_deep.py OUT --computer`): the app column is only live after that, and Claude asks him for the permissions once more.
3. `docs/INDEX.md`, under JARVIS_DEEP: `| [JARVIS_DESK_INSTALL](JARVIS_DESK_INSTALL.md) | **live** | Put JARVIS on the MacBook, six steps |`
4. Rebuild the pocket if you usually do; I changed no core file.

## Changed
`tools/jarvis_deep/hands/` {more.js new, index, jobs, mac, win, README}; `jarvis/apps60/` {routine, sites, many new, phone}; `jarvis/extra/phone.js`; `docs/JARVIS_DESK_INSTALL.md`; tests `test_n0102_hands_{app,site}.mjs` new, `test_p0101_apphands_kit.mjs` (pretend windows).

## Tests
New: app 98/98, site 79/79. Old: apphands mac 109, win 28, guard 153, page 22; phone after 21, danger 18, links 47, read 460 sentences 100%, siri 54, page and open parts all green one by one (run all at once they ran past my time limit); calls 36; no gold, no Greek. Seen in pictures at 402x874 and 1440x900.

## Not proven here
- No Mac and no PC: every window, close, settings and dark mode script ran only against a pretend computer. The PowerShell texts were not even parsed (none here). Try first on the Mac: "put Notes and Safari side by side", then "put the windows back".
- Under which name macOS lists the app in Privacy & Security: not on the official page, so step 5 names both.
- Offline after a reload was not tried (by its code `sw.js:175` keeps the files after their first use). On a computer, a routine said in the first second after the page opens can go to the old Home scene instead and shows nothing. Say it again.

## Decided myself
- An iPhone page opens one app per tap. With a timer in the sentence nothing opens by itself: an app in front would stop the timer.
- A routine holds only openings, music, sound, windows and timers. Nothing that sends, buys, deletes or changes a task. A trade word in any piece stops the whole sentence.
- "Close everything" is refused (unsaved work); "hide everything" is offered. NinjaTrader, terminals and Claude are never moved or closed. A switch like Wi-Fi he presses himself: I open the page.
- Volume in a routine on the web is left to him and said.
