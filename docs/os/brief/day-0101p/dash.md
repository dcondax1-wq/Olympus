# DASH: every page of Olympus by voice, and help on the page he stands on (Fri 2027-01-01)

Branch `day-0101p-dash`, on top of `day-0101p-join` 4475377b. All on his device, no key, nothing sent.

| He says | He gets |
|---|---|
| "Open the gamma page", "open home", "open my calendar", "go back" | any of the 139 pages by name or nickname; "stop" within a second keeps him here |
| "What does the Kalshi page say", "give me the rundown on rates", "pull up the gamma thing and read it to me" | its takeaway and numbers, read live from the page, with the day the numbers are from |
| "Read me the news hub", "anything about inflation on the headlines" | the newest headlines, or an honest no |
| "Compare my accounts", "which account has the most room", "compare the gamma page and the vix page" | the verdict first, then a line each; a table only when both hold the same number |
| "What changed since yesterday", "did anything change on gamma" | only what moved, new number (was old number) |
| "Which page shows oil", "search everything for gold" | the page and its door; or pages, tests, rejected ideas, his own tasks and notes, in under 0.2 s |
| After any page: "what does it say about the ten year", "read me more", "which one is newer", "open it" | he stays on the page just named |
| "Is the bot running" | paused on purpose until Feb 1, what the keep-alive needs, when the PC last reported |
| "How old is the Kalshi data", "which dashboards are out of date" | the day and the age |
| On any page: "where am I", "what does this say", "show me the biggest number", "press Week", "next page" | he answers from the screen, scrolls and lights it up, presses a harmless button, walks on. Save, Add, Export, Call and everything on Kalshi and the call pages stay with his finger |

Private: accounts, money, agency, planner, personal stay on the device (`private: true`); the index holds no number of those 69 pages.

## Wire (files not mine)
1. **Money, first: two pages show an old deadline.** The accounts page (`nq/accounts.html`) says all five accounts are PAST their last day, the MFFU center says "2 accounts need a trade by Mon Dec 28"; right is 5 by Mon Jan 4. They never read the day all five were traded by hand. Tested fix for both: `git apply docs/os/brief/day-0101p/dash-mffu-deadline.patch` (4 files, 8 lines).
2. `tools/ship.py`, before publishing: `NODE_PATH=$(npm root -g) node tools/dash_index.cjs` (30 s). Without it "since yesterday" still works, by reading the main pages live.
3. `sw.js` / build list: `jarvis/dash/pages.js`, `talk.js`, `reader.js`, `everything.js`, `index.json`, and `jarvis/anywhere-page.js`.
4. Tags to bump: `anywhere-ask.js` (in `anywhere.js`); `anywhere-do.js` (in `anywhere-ask.js`, `anywhere-page.js`, `act-thread.js`, `renaissance/jarvis-voice.js`); `anywhere-source.js` (in `anywhere-ask.js`, `anywhere-page.js`, `anywhere-point.js`, `jarvis/sw.js`); `extra/index.js` (in `renaissance/os/jarvis-plus.js`). Then the pocket.
5. With BRAIN's `jarvis/hands.js` in, my 7 tools add themselves through `window.JHANDS` (tried with their file). `STATE.md`: DASH waits on `day-0101p-dash` for the join. APPBRAIN can bundle `jarvis/dash/index.json` and `pages.js` as they are.

## Changed files
`jarvis/dash/{pages,talk,reader,everything}.js`, `jarvis/dash/index.json` (built), `jarvis/extra/dash.js`, `jarvis/anywhere-{ask,do,page,source}.js`, `tools/dash_index.cjs`, `tests/test_p0101_dash_{talk,any_lines}.mjs`, `tests/test_p0101_dash_{page,any_page}.cjs`, the patch above.

## Tests
- Mine, all green: dash_talk 215, dash_page 32, any_lines 303, any_page 97. Of 2,340 other sentences DASH takes 1 ("take me to the chart").
- Older, green: jarvis_page 77, jarvis_talk 351, n0101_talk_core 105, n0101_talk_turns, w26_j-anywhere, rooms_map 16, no_gold 9, no_greek. With the patch: mffu_view 22, fleet_mffu 33, accounts_gauge 14, nq_accounts_night 21.
- Red on the join without my work too: jarvis_bank 370 (floor 385), jarvis_connect 168/170, jarvis_visuals 398/401, jarvis_know 88/92, jarvis_reach 431/432, w26_j-agent 640/645, w26_start_by 19/23, w26_q_accounts 1, mffu_center 40/41, privacy_sweep 5/7, repo_secrets 13/14 (`research/lit/taught/watch.py` line 16, a placeholder word, no key), no_blitz_public (`jarvis/safety.js`), public_build_privacy (random bytes in the pocket's Python file), the page walk on `second-brain.html` (20 s). Not run: `test_jarvis_ask.py` (no Python Playwright here).

## Only a real phone shows
How fast another page is read from a page with heavy 3D (0.2 to 0.6 s on JARVIS's page; 6 to 13 s here with 3D drawn by the processor, then he says so), his voice ("cal she", "vicks", "emfu" and "um" are caught, others will turn up), and a page opening inside a talk.

## Did not work, or is thin
- Pages that are only a 3D picture (Data room, The giant) have no words: he says so. EXAM's list (read only at 2:55 PM): open, Home, calendar, compare, bot status and shorter "what changed" are done; "last month" is not.
- "What does Olympus say about the first hour" still picks Oil Wednesday: the words match, the subject does not.
- Many pages carry old numbers (Overnight is from Dec 23 and still says "a tiny gap down"). He now says the day out loud; the pages themselves do not.

## Next
A small picture of the page next to the answer (the posters exist, the answer has no place for a picture yet), and the same reader as the source for the morning brief.
