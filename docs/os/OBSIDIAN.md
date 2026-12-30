# Everything into your Obsidian, by itself

You do nothing. What you say, decide and do in Olympus is written into your private vault, normally within a minute.

## Your steps (once)
1. **Mac:** the notes folder "Olympus Notes" must be there (`docs/mac/obsidian.sh` makes it). If it comes later, nothing is lost: everything waits and is written then.
2. **Phone, make the key:** open `github.com/settings/personal-access-tokens/new`. Token name: `Olympus phone`. Expiration: 1 year. Repository access: **Only select repositories**, choose your vault. Permissions: add **Contents**, set it to **Read and write**. Tap **Generate token** and copy it.
3. **Phone, paste it:** open `renaissance/os/page.html?p=obsidian` on the Olympus site, type the name of the vault (`your-name/obsidian-vault`), paste the key, tap **Connect**. If JARVIS on that phone already has a vault key, this step is done.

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
`core/journal.py` (top of the file: `journal.note()` for other lanes), `core/tools_journal.py`, `renaissance/os/journal.js` (`OlyJournal.note()`), `renaissance/os/obsidian.js`, `tools/obsidian_text.py` (the one scrub; the page has a copy, checked against it).
Tests: `python3 -m unittest tests.test_core_journal tests.test_obsidian_chat`, `node tests/test_os_journal.cjs`. All use a made-up vault and a stand-in for GitHub.
