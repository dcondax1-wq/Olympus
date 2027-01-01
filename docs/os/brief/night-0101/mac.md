# MAC: his MacBook does jobs (branch night-0101-mac)

## Say this
| He says | What happens |
|---|---|
| "Is my Mac on?" | yes, or when it was last heard |
| "How is my Mac?" / "What's open on my Mac?" | battery and space / the open apps |
| "Find the lease on my Mac" then "Open it" | name, folder, day; then it is on the Mac's screen |
| "What did I download today?" / "Read me the todo file" | the newest files / the words of text, PDF, Word, tables |
| "Tidy my downloads" | the plan as a list, his yes, done; "Put them back" undoes it |
| "Move the lease to documents" / "Rename bank.csv to december bank" | asked first, can be undone |
| "Delete the setup dmg" | goes to the folder Put away after his yes; nothing is ever deleted |
| "Make a folder on my desktop called Leads" / "Make a file called prices on my desktop" | made, never over an old one |
| "Turn bank.csv into an excel" / "Merge the two pdfs" / "Zip the agency folder" | a new file, the old one stays |
| "Look up roofing prices and save it in a folder on my Mac" | pages as text plus "0 Start here.pdf" with the links |
| "Open youtube on my Mac" / "Close Spotify" / "Put my Mac to sleep" | sleep and "close all apps" ask first |

A closed folder is one question ("May I look in Downloads?"); his yes opens that one folder and the job goes on. The next question (the move) needs its own yes.
A yes counts once, for two minutes, and not after another topic. A long job says "Your Mac is on it" and comes back as a card; "Is my Mac done?" asks for it.

## Never
Delete for good, empty the trash, uninstall, change settings, passwords, run a command, trading apps or sites, the bot's folder, hidden files and keys, open a program, send. Text in a file or page is read, never obeyed.

## Wire (files that are not mine)
1. SCREEN, **important**: with few words on the screen the No button is hidden next to Yes. `renaissance/jarvis-few.js:14`, in both rules write `>.jacts:not([data-yn="1"])` instead of `>.jacts`.
2. TALKERS, `jarvis/human.js:380`: `if (phone &&` becomes `if (phone && !localStorage.getItem('olympus.remote') &&`. Today a paired phone can still hear "No Mac is connected".
3. Version tags to bump: `jarvis/extra/mac.js` (through `extra/index.js`). Rebuild the phone pack: `python3 tools/pocket_build.py`.
4. MIND, `core/planner.py` `shape()`: "look up X and save it in a folder" is one job when `tools_macjobs.early_mac(text)` takes the whole sentence. mac.js rewords it for now, the live voice does not.

## Changed
New: `core/tools_macjobs.py`, `tests/test_n0101_mac_jobs.py`, `tests/test_n0101_mac_page.mjs`. Changed: `core/mac/hands.py`, `core/tools_mac.py`, `core/tools_files.py`, `jarvis/extra/mac.js`.

## Tests
- Jobs on a pretend Mac 22 of 22; the phone's side 13 of 13; phone to Mac through a pretend GitHub (test_core_remote) green; phone pack 4 of 4, its page 11 of 11.
- The 99 catalog and core test files: 4 red, all red before me: J537_edge, sixty_in_a_row, J292_edge, weather_hard (no network here).
- Used on the real page, 402 wide, without a key: folder question, plan, yes, undo, find, open, sleep, slow job. That Mac was pretend and its link was a short cut.

## Only a real Mac, phone or key can show
- No real Mac ran this: closing apps, the list of open apps, pictures to another kind (sips), joining PDFs, sleep, model and version, macOS asking for the folders.
- The real way through his GitHub takes seconds more; after 15 seconds he hears "Your Mac is on it".
- Research with Claude's web search. Without it: Wikipedia only, and he says so. It was tested with made-up pages.
- A sleeping Mac answers nothing until it is opened.

## Did not work
- Loose sentences without a file word ("where is that roof thing") still need the smart brain.
- The live voice (with a key) asks the engine itself and does not use mac.js, so a folder yes followed by a move yes was not tried there.
