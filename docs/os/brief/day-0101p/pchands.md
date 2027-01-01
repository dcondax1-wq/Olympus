# PCHANDS: what his Windows PC now does (Fri 2027-01-01, branch `day-0101p-pchands`)

At the PC he just says it. From the phone he adds "on my PC" once (paired phone), then goes on: "louder", "close it".

| He says | What happens |
|---|---|
| "call K1 TRX9 on Discord", "hang up" | Discord to the front, the chat opens, its title has to name the person, the call key once. Asked once: press for him, or only open the chat. Another name in the title = one question, nothing rings |
| "tell Nova_7 on Discord that I am late" | the words stand in the box, Enter stays his |
| "volume 30", "mute my PC", "play lofi on Spotify", "next song", "what song is this" | sound and music on the PC |
| "put Discord left and Chrome right", "put them back", "minimize everything", "switch to Spotify", "close Spotify" | windows; closing the normal way, a program still asks about unsaved work |
| "type see you at noon in Notepad" | he sees the words and the window, says yes, then it is typed. No Enter |
| "take a screenshot", "lock my PC", "how is my computer doing", "why is my computer slow", "what windows are open" | done there; a picture stays on the PC |
| "set up my trading desk" | his own pages only. NinjaTrader and the bot are never opened, moved, closed or typed into |
| "open my planner on my PC", "search YouTube for lofi", "set a timer for 10 minutes on my PC", "copy that to my PC" | as said. Files, tidy-up, Word, PDF as before |
| "open Spotify and turn it up" | two or more things in one sentence |
| "update yourself on my PC", "keep yourself up to date" | the helper renews itself, now or at night between 3 and 5. A failed update leaves the old one running |

**The one line, once, on the PC (PowerShell):** `irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1 | iex`

## Wire
1. `core/NEEDS.txt`: `tools/web_public/jarvis/calls/steps.json` (the lead has it in `day-0101p-all` already).
2. Better, not needed: `core/tools_dial.py`, `discord_hands()`, the line `try: r = run(where, d, {...})` -> `try: r = (dial.hand if where == "win" else lambda g: run(where, d, g))({...})`, above it `from .win import dial`. Same question, same answer, no PowerShell started for a saved chat. Then `test_the_values_go_in_the_environment` (`tests/test_p0101_calls_hands.py`) has to expect no PowerShell. Tried on a copy of `day-0101p-all`.
3. Lead: `?v=` tag of `jarvis/extra/pc.js`, pocket rebuild, `sw.js`, STATE.md.

## Changed files
`core/win/` (`hands.py` Windows itself, `dial.py` the call, `desk.py` the jobs and sentences, `fresh.py` renewing, `box.py` two links), `core/tools_win.py`, `scripts/desk/core.ps1` (starts the old copy again after a failed update), `tools/web_public/jarvis/extra/pc.js`, tests `test_p0101_pchands_{kit,jobs,line,wine}.py`, `_page.mjs`, `_talk.cjs`. Two older tests in my lane changed: `test_n0101_pc_jobs.py` ("my PC is slow" now names what slows it, "force close" has a new sentence) and `n0101_pc_pretend.py`.

## Tests
`_jobs` 49 of 49 (12 of them are what a second reader broke; each fails on the code before), `_page` 60 of 60, `_talk` 25 of 25 (the real page in a browser, pretend hands), `_line` 3 of 3, `_wine` 44 of 44 (Windows Python and real windows under Wine, pretend Discord), `n0101_pc_*` 28, 22 and 25, breakers 9 and 4, smoke 11 of 11. Merged with `day-0101p-all` (14:00): `_jobs`, `_page`, `_talk` (26), `n0101_pc_jobs` and `_say`, CALLS, MACHANDS and `test_breakers_extra` (79) green; Wine ran on my branch only. Red and not mine: `test_pocket_files.py` (agency/cache/geocode.json) and `test_repo_secrets.py` (research/lit/taught/watch.py, older than this wave).

## Only his PC can show
Discord's real window title, its call key (Ctrl+' by default, setting `pc_call_key`) and button names; whether Windows lets the helper bring Discord to the front; the microphone note; real sound; PowerShell 5.1 itself (the installer ran in PowerShell 7 here).

## Did not work, or is closed on purpose
- The public site opened on the PC itself cannot reach the helper: it gives the link to `http://127.0.0.1:4870` and the line to paste.
- One phone is paired with one machine, Mac or PC, not both.
- "Play X on Spotify" opens the search and presses play only when Spotify names that button; else he presses it.
- The PC's temperature: Windows tells it only to an admin.
- "Call him" is no name: he says who. A name with a dot or a line in it has to match exactly, else one question.
- A group or voice channel rings only through its link or after his yes. Calls, typing and closing run only on his own sentence, never as a step of a plan an AI made.

## Next
Pair a phone with Mac and PC together, and the public site with the helper beside it; then "my PC" and "my Mac" both work from anywhere.
