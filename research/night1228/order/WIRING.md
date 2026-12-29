# Lane "order": what the lead must do (night of Dec 28, 2026)

1. **Versions.** I did not leave a version bump on the branch: it rewrites 353 pages, hubs and agency included. Once everything is merged:
   `python3 tools/bump_versions.py --apply --base <pc>`. Changed files that need it: jarvis/answers.js, now.js, biz.js, chain.js, reach-facts.js; board/boardmodel.js;
   nq/nqgoals.js, payready.js, x-features.js; olympus/zeus_core.js, gate-catalog.js; renaissance/chrome.js, home-a.js, home-a.css, intel/*.
   The three sw.js files are untouched; their cache numbers move with that same command.
2. **STATE.md.** The last commit of this branch is only the trim. If STATE.md got new lines, keep pc's STATE.md and docs/STATE_HISTORY.md and run
   `python3 -X utf8 research/night1228/order/state_trim.py --apply` on them. Do not let a "union" merge put the old lines back.
3. **The two new hubs** (money soon, small accounts). They show up by themselves under "Just added". To give them a home: a line in `MAP` of `tools/hubs/wall_build.py`
   (shelf `you` for money, `you` or `proof` for accounts), the same group in `renaissance/rooms.js` and `docs/WHERE_EVERYTHING_IS.md`, then `python3 tools/hubs/wall_build.py --sync`.
4. **A hub that reads NQ bars** joins the clock mark by adding its id to `BARS` in `renaissance/intel/wall.js`.
5. **jarvis/apps.js and the olympus.js APPS table**: Hera's line still says it ranks what to buy next. New words: "The old 12-month payout plan. Its address opens the Money plan."
6. **The to-do list** is `business/decisions.json` `todo` (five at most). Each item now has `say`: the one line he copies on Home. After a change:
   `python3 -X utf8 tools/money/goals_build.py --offline`. An item with `"ask": true` is a question JARVIS lists too. When the five shop sites need his yes, add that item there.
7. **Agency.** Call list and lead lists are three taps from Home today. If the new Agency page shows "Call" at the top, they are two.
