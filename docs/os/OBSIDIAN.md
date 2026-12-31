# Everything into your Obsidian, by itself

You do nothing. What you say, decide and do in Olympus is written into your private vault, normally within a minute.

## Your steps (once)
1. **Mac:** the notes folder "Olympus Notes" must be there (`docs/mac/obsidian.sh` makes it). If it comes later, nothing is lost: everything waits and is written then.
2. **Phone:** open Olympus on the phone the way you always do (the icon on the Home Screen), tap the **Obsidian** box, then **Make the key at GitHub**. The name, the year and the permission are filled in. Choose **Only select repositories**, pick `obsidian-vault`, tap **Generate token**, copy it.
3. **Phone, paste it:** go back to the Obsidian page, paste the key, tap **Connect**. If JARVIS on that phone already has a vault key, this step is done. An icon on the Home Screen and Safari keep separate keys: connect the one you use.

## See your brain
The Obsidian box on Home opens the second brain (`renaissance/second-brain.html`): every note is a point of light in a brain on a spine, the seven areas in their own colors. Drag turns it, two fingers zoom, a tap on an area lights it, a tap on a note flies to it and opens its card. Below: seven shapes (Brain, Clusters, Timeline, Blocks, Orbs, Sunburst, Galaxy). Top right: search, the list of all notes, View (nine themes: the dark ones Obsidian, Blackout and Deep first, your own color, time travel, save a picture). Without the key on that device it shows the public trading notes.

## Read your notes on the phone
The list button on the brain opens the notes themselves: "Start here", every folder, a search by name, links, pictures and tables. A note you opened once also opens without a connection. It only reads; write a note for Claude in the Obsidian app or say it to JARVIS. The switches are under **Settings** at the bottom. **Disconnect** deletes the key and every note kept on that phone. Without a key: `github.com/<your-name>/obsidian-vault`, signed in.

Never paste the key in a chat or a note.

## What lands where
| Note in the vault | What |
|---|---|
| `Journal/<year>/<day>.md` | the page to read: that day from every device |
| `Journal/<year>/parts/<day> Mac.md`, `PC`, `Phone` | the lines: time, who, what came out. Each device writes only its own |
| `Journal/<year>/notes/...` | long answers and drafts, one note each, linked from the line |
| `Claude/Chats/<day>.md` | your words and the final answers from Claude Code (`tools/obsidian_chat.py`) |
| `Claude/Work found.md` | every night at 4:30: at most 10 things you mentioned and nobody finished, best first, each with a link to where it was said |
| `Videos/...` | the notes of the video tool |
| `Jobs for Claude/...` | what you hand over by voice: "Jarvis, have Claude ..." or "work on ... tonight". One note each, your own words |
| `Claude/Jobs/...` | Claude's answer to each, which JARVIS reads to you: "what is Claude working on?" |

Lines come from: questions to JARVIS, FRIDAY and EDITH and their answers; mission steps; your yes and no; tasks, dates, drafts, files, decisions; and what you do on the dashboards (Planner, Money, Personal, Accounts, Agency, trade notes, goals). A night with 40 new leads is one line with a note behind it.

## What never does
- Keys, passwords, card, bank and account numbers, mail addresses: blacked out before anything is written.
- Page views and scrolling. Saves a page makes by itself.
- Your own notes. Inbox, `Claude/MONEY.md`, ZEUS Brain and every note you wrote stay as they are.
- A Personal page that is locked: it is encrypted, so nothing from it is read. Unlocked, its shifts, bills, dates and notes are written.
- Anything to another service. A phone talks only to `api.github.com`, only to that vault, and refuses a vault that is not private.

## Switch it off, pause, take back
- The screen: `renaissance/os/page.html?p=obsidian`. On and off, each kind, pause for an hour, how many wait, last write.
- Or say to JARVIS: "pause the notes", "don't write that down", "is everything going into my Obsidian", "what work did you find", "find more work".
- What happens while it is off or paused is never written later.
- Tick a line in "Work found" and it does not come back.

## Good to know
- Taking a line out removes it from the note. If the vault was already synced, the older version stays in the history of your private repository.
- "Work found" uses fixed rules, no AI and no cost. It can miss things and it can be wrong, so each line links to the place.
- On the computer every Olympus page is covered. On the phone, every page with the light and dark button (`renaissance/theme.js` brings `os/journal.js`). A phone without a key keeps its newest lines (about 1.5 MB) on that phone until you connect it; deleting the browser's data deletes them.
- The synced copy on the Mac needs Obsidian open with its Git plugin on. The folder itself is written without it.

## For builders
`core/journal.py` (top of the file: `journal.note()` for other lanes), `core/tools_journal.py`, `renaissance/os/journal.js` (`OlyJournal.note()`), `renaissance/os/obsidian.js`, `renaissance/os/notes.js` (the reader; test `tests/test_notes_page.cjs`), `tools/obsidian_text.py` (the one scrub; the page has a copy, checked against it).
The second brain: `renaissance/brain/` (`app.js` what a finger does, `gl.js` the light, plain WebGL2, `anatomy.js` + `anatomy.bin` the real anatomy (a scanned human brain with every fold, one sculpted vertebra; nerve fibres, cord, ribs of light and the glass body grow from them), `shape.js` the drawn brain (older devices get this one; `?plain` shows it), the spine's curve and the body's outline, `forms.js` the other shapes, `data.js`, `looks.js` the themes, `money.js` his trades as light and the spine as a calendar, `flesh.js` the blood vessels (grown along the scanned folds) and the inner parts (shaped by hand: the scan has only the outside), `anatomy-fine.bin` finer folds fetched only when he zooms in). Everything about money needs his key: the public page gets no dollars, rings or calendar from it. Real, paper and backtest trades are never added together. It reads one private file, `.olympus/map.json` in the vault, drawn by `tools/vault_map.py` every night inside `tools/obsidian_push.py`; that file never goes into this repo or the site. The box on Home: `node tools/films/home_a/brain_tile.cjs`. The anatomy is made once by `tools/films/brain_model/` (`cortex.py`, then `pack.py`) from the "Colin 27 Average Brain" scan; its notice stands in `anatomy.js` and docs/ASSETS_LICENSES.md and must stay. Tests: `node tests/test_second_brain.cjs`, `node tests/test_brain_money.cjs`, `python3 -X utf8 -m tests.test_vault_map`.
Tests: `python3 -m unittest tests.test_core_journal tests.test_obsidian_chat`, `node tests/test_os_journal.cjs`. All use a made-up vault and a stand-in for GitHub.
