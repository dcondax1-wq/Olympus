# The clean-up (core/clean_mac.py, screen: Clean-up)

1. **Folders.** The owner approves each one. System, hidden, app and code folders are refused.
2. **Look.** Sizes, counts, exact duplicates, screenshots, installers, exports. Nothing is written.
3. **Preview.** Batches with every file: why, from, to, size, risk.
4. **Yes.** One yes is one batch, exactly the list shown. A changed list is refused.
5. **Move.** Each file is checked again first. The system renames it in one step and refuses when the new name exists.
6. **Undo.** In the screen, or without the app: `python3 -m core.clean_mac list`, then `python3 -m core.clean_mac undo <run>`.

**What can move:** only loose files at the top of an approved folder: extra exact copies, screenshots, installers over 7 days, exports over 30 days, files named after a project. Archive = `Olympus Archive` in the same folder. Nothing is deleted.

**What stays:** code projects, hidden files, app libraries, backups, links, locked files, other people's files, anything that looks like a key or password (counted, never named), files open now or used in the last day, files a nearby page or code points at, cloud-only files, everything in a cloud folder, and whatever is unclear.

**After a kill:** `~/.olympus/clean/<run>.jsonl` holds the full list first, then a line before and after each move. The next look compares it with the disk. Carrying on needs a new yes.

## Proven here, on Linux test folders
A real kill before and after a move, in the run and in the undo; name collisions; edited, missing and swapped files; a new file under the old name; the stop switch. Undo brought back every path, byte and date.

## Only a real Mac can prove
- the Mac's own no-replace rename (`renamex_np`) and the cloud-only mark, both written from Apple's documented values
- the permission question for Desktop, Documents and Downloads
- Finder tags after a move (a rename should keep them)
- files shared through iCloud: there is no check for that; read the preview
- the list of open files (`lsof`) on macOS

## Not built
Automatic rules that move files without a yes, and the review of startup items and large apps.
