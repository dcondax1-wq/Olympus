# SECOND: the second brain is alive (Sat 2027-01-02)
Branch `night-0102-second`. All 13 items of scout-brain.md are built. He keeps his layout: nothing he knows has moved on the phone.

## What he can now do
| Say or tap | What happens |
|---|---|
| "what do my notes say about landing pages" | JARVIS knows every note, not the first 2,000: answer first, then the note's name and date, a button to the note and one to the brain |
| "open my brain as a galaxy", "show landing pages in my brain", "show trading in my brain" | the brain opens just so, already lit (needs Wire 1) |
| "what did I write this week" | his notes by day, and the week in the brain (needs Wire 1) |
| Magnifier in the brain, type a question | the way lights up note by note along his real links; the answer stands in the card with numbered notes |
| Magnifier, type a word | hits glow while he types, the brain turns to them, arrow keys walk, enter flies. Empty field: new, this week, most connected |
| Tap a note, "Open the note" | it opens over the living brain; pull up = whole screen, pull down or Back = away. Links inside fly on. Ask JARVIS, Watch the video, Share |
| Open the brain | notes newer than last night's map fly in, "3 new" in the top line, tap = list. Without a key: the lines that wait on this phone |
| Timeline, "This week" | seven rings, one a day, with count and best note; tap = that day. Also Today, This month, All |
| Blocks, Sunburst | swing in front of him, never edge-on; the names of the blocks take turns. Computer: a much bigger head |

## Wire (for the lead)
1. `jarvis/extra/index.js`: in the line of `jobs = soon(...)` add `second = soon(() => import('./second.js'))`, and make TEAMS start `{ second, calls, talk, ...`. FIRST, because `talk` takes "what did I write this week" for a question about the week's result.
2. Version tags: every one still stands as it was, so ALL of these need one up or his phone keeps the old files: `brain/app.js?v=6` and `brain/brain.css?v=2` in `second-brain.html`; `data.js?v=5` and `forms.js` in `brain/app.js`; `os/notes.js?v=5` in `os/obsidian.js` and `brain/{app,data,read}.js`; `os/obsidian.js?v=6` in `os/page.html`; `jarvis/vault-link.js` in `jarvis/chain.js`, `renaissance/memory.js`, `brain/ask.js` (the same number in all three); `jarvis/obsidian.js` in `vault-link.js`. New files are at `?v=1`.
3. New files for the offline list, if it names files: `renaissance/brain/{ask,door,find,read}.js`, `jarvis/extra/secondbrain.js`.
4. Run the nightly push (`tools/obsidian_push.py`) once: it writes the private `.olympus/words.json`. Until then everything works, but a phone reads the notes bit by bit and says honestly "I have read X of Y".
5. `tests/run_area.py`: beside `vault_map`, name `node tests/test_brain_ask.mjs`, `test_vault_words.mjs`, `test_brain_life.cjs`.

## Changed
`renaissance/second-brain.html`, `renaissance/brain/{app,data,forms}.js`, `brain.css`, new `brain/{ask,door,find,read}.js`; `renaissance/os/{notes.js,page.html}`; `jarvis/{obsidian,vault-link}.js`, new `jarvis/extra/secondbrain.js`; `tools/{vault_map,obsidian_push}.py`. Addresses: `second-brain.html#n= #s= #q= #area= #form= #week`.

## Tests
All green on the last state: test_second_brain 58, test_brain_motion 75, test_brain_life 45 (new; with no signal, an ended key, a note that is gone), test_brain_ask 48 (new), test_vault_words 26 (new), test_notes_page 65, test_brain_money, test_jarvis_vault 109, test_w26_j-memory 173, test_vault_map, test_obsidian_push 22, test_obsidian_claude 37, test_obsidian_chat, no_gold 9 (its browser part skipped), no_greek_theme, theme_switch.

## Only his own devices can show
- Speed on the iPhone: this machine draws in software. `second-brain.html?fps` shows the real pictures a second.
- The iPhone keyboard under the search list, pulling the note with a finger, Share. And his real notes: everything here was made up.

## Not done, or not as hoped
- The phone drawing was not made lighter (item 12): only the readout is there, because nothing here can measure an iPhone.
- `python -m tests.test_jarvis_obsidian` has 1 of 43 red here: Python's playwright is missing in this container, not our code.
- My first push (1:10) left test_obsidian_push at 20 of 22: it allowed only `map.json`, and the nightly push now writes `words.json` too. Found and fixed; the test allows exactly those two files, and "nothing edited = no commit" still holds.
- Changed on purpose in `test_second_brain.cjs`: "Open the note" stays on the page, search texts, and the page may also read the list of files (still only GET).
