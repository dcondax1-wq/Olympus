# PC: what JARVIS can do on the Windows PC (branch night-0101-pc)

**Nothing here ran on a real Windows**, only against a pretend one. At the PC he need not say "on my pc"; on the phone he names it, and the phone must be paired with the PC.

| He says | He gets |
|---|---|
| "Let JARVIS use my PC folders", then "yes" | Downloads, Desktop, Documents, Pictures open to him, once. Nothing moves |
| "Find the roof invoice on my PC", then "read it", "open it" | the file, by its name or the words in it |
| "What did I download today", then "open the first one" | the new files |
| "Make a folder called Clients on my desktop" / "Make me a spreadsheet called Mileage with date, miles and client" | a new folder, Word, Excel, PDF or text file; never over an old one |
| "Save that to my PC as a PDF called Ideas" | his last answer as a file |
| "Turn roof invoice.txt into a PDF" / "Zip up my clients folder" | a copy next to the first one |
| "Rename roof invoice.txt to June roof", then "yes" | the new name; "undo that" takes it back |
| "Clean up my downloads", then "yes" | older loose files sorted by kind into `Downloads\Sorted`; "undo that" puts all back |
| "How is my PC" / "What is eating my memory" / "How full is my disk" / "What starts when my PC starts" | one line, the rest under More |
| "Open YouTube on my PC" | the site, or an installed app |

Never, said in one line: delete, empty the bin, uninstall, restart, settings, passwords, commands, closing programs, and anything of NinjaTrader or the bot (by name, and any folder that holds the bot's files). The tidy-up leaves `.csv` files alone. Programs, scripts and shortcut files are not started; their folder opens.

## Wire (files I do not own)
1. **READER, needed**, `jarvis/meaning-wish.js` line 112, first entry in `SAME`: `pc_on: /^pc_(?!wake|save)/,`. Without it "open chrome on my pc" and "is ninjatrader open" can turn into "is the PC on" and get the health line: a wrong answer. Tried here: both right with it, then taken out again.
2. **Lead**, `jarvis/first.js` line 232: `Done\.` stands before `\b`, so "Done. Something" never counts as a change. My lines start with "Changed:" and work without the fix.
3. **MIND**, `core/planner.py` `route` and `can`, before `tools_follow.meant`: try `tools_win.back(text)` while the last tool was a `pc_*`. Only for talk that skips the page; on the page it works.
4. **GUARD, to decide**: `tests/test_breakers_hands.py` test 4 allows `os.startfile` in `tools_mac.py` only and is **red on `core/win/box.py:70`**. That line opens one of his files after the folder check, the bot check and the list `OPENS` (no programs, scripts, shortcuts, web pages, macro files). If fine, allow `box.py` there. I did not work around it.
5. **MAC**: the pieces of `core/clean_mac.py` named in `core/win/tidy.py` `NEEDS` must keep their names, or the PC refuses to tidy.
6. **JOBS**: `renaissance/os/remote.js` pairs a phone with one computer. With the Mac paired, PC sentences answer "This phone is paired with your Mac, not with the PC."
7. **Lead**: bump `jarvis/extra/pc.js`, rebuild the phone pack (`python3 tools/pocket_build.py`). The PC needs the new core: its one line pasted again.

## Files
New: `core/tools_win.py`, `core/win/{__init__,off,box,tidy}.py`. Changed: `jarvis/extra/pc.js`; `scripts/desk/` needed nothing. Tests: `tests/test_n0101_pc_jobs.py`, `test_n0101_pc_say.mjs`, `test_n0101_pc_page.cjs`, helper `n0101_pc_pretend.py`.

## Tests
- Mine: jobs 28/28, phone and PC talk 22/22, the real page with a pretend PC 26/26 (it accepts the page's own refusal for "open ninjatrader").
- All `test_core_*.py` green; phone pack files 3/3, pack page 11/11, offline 4/4 with a pack built here, then put back; `test_n1230_*.mjs` green. Not run: `test_core_*.cjs`, `test_n1230_*.cjs`.
- GUARD's: extra 40/40; hands red on item 4 above. Red without me, as HOLES.md says: an AI's plan may drop records (hands, data), "how old is the eiffel tower" (page, `teams` part 91/92; `draw`, `flag`, `photo` not run).
- `test_pocket_private` is red until the phone pack is rebuilt (item 7).

## Only the real PC can show
Where Windows keeps the folders (OneDrive), the program list in his language, disks, startup list, "is this file open", cloud-only files, turning pictures (iPhone HEIC needs Microsoft's free extension), opening files, and the memory it uses next to NinjaTrader. First try after the market: "how is my PC", then one test file.

## Did not work, or not mine
- "What do you see on my PC" is answered by the older bot-PC feed, not by me.
- "Undo that" after a reminder sometimes says "changed since then" and takes nothing back. Seen with no PC sentence in the talk too; I did not look for the cause.
