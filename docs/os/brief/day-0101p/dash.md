# DASH: every page of Olympus by voice, and help on the page he stands on (Fri 2027-01-01)

Branch `day-0101p-dash`, on top of `day-0101p-join` 4475377b. All on his device, no key, nothing sent.

| He says | He gets |
|---|---|
| "Open the gamma page", "pull up the crypto one", "go back" | any of the 139 pages by name or nickname; "stop" within a second keeps him here |
| "What does the Kalshi page say", "give me the rundown on rates", "pull up the gamma thing and read it to me" | its takeaway and numbers, read live from the page, with the day the numbers are from |
| "Read me the news hub", "anything about inflation on the headlines" | the newest headlines, or an honest no |
| "Compare my accounts", "which account has the most room", "compare the gamma page and the vix page" | the verdict first, then a line each; a table only when both hold the same number |
| "Which page shows oil", "is there a page about insiders" | the page, its one line, the door |
| "What changed since yesterday", "did anything change on gamma" | only what moved, new number (was old number) |
| "Search everything for gold" | pages, tests, rejected ideas, his own tasks and notes, in under 0.2 s |
| "How old is the Kalshi data", "which dashboards are out of date" | the day and the age |
| On any page: "where am I", "what does this say", "show me the biggest number", "press Week", "next page" | he answers from the screen, scrolls and lights it up, presses a harmless button, walks on |

Private: accounts, money, agency, planner, personal stay on the device (`private: true`); the index holds no number of those 69 pages.

## Wire (files not mine)
1. **Money, first: the MFFU center shows an old deadline.** It says "2 accounts need a trade by Mon Dec 28"; Trading and Home say 5 by Mon Jan 4. It never reads the day all five were traded by hand. Tested fix: `git apply docs/os/brief/day-0101p/dash-mffu-deadline.patch` (3 files, 5 lines; page then says Jan 4; mffu tests the same with and without it).
2. `tools/ship.py`, before publishing: `NODE_PATH=$(npm root -g) node tools/dash_index.cjs` (30 s). Without it "since yesterday" still works, by reading the main pages live.
3. `sw.js` / build list: `jarvis/dash/pages.js`, `talk.js`, `reader.js`, `everything.js`, `index.json`, and `jarvis/anywhere-page.js`.
4. Tags: `anywhere-ask.js?v=27` to 28 in `jarvis/anywhere.js`; `anywhere-do.js?v=1` to 2 in `anywhere-ask.js`, `anywhere-page.js`, `act-thread.js`, `renaissance/jarvis-voice.js`; `extra/index.js?v=1` to 2 in `renaissance/os/jarvis-plus.js`. Then the pocket.
5. With BRAIN's `jarvis/hands.js` in, my 7 tools add themselves through `window.JHANDS` (tried with their file). APPBRAIN can bundle `jarvis/dash/index.json` and `pages.js` as they are.
