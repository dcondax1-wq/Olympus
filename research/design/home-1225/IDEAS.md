# Home wave: the ideas (h-ideas, Fri 2026-12-25)

Test for every idea: it helps him make or keep money, or it saves him a tap every day. Ranked. All paths are under `tools/web_public/`.
Cost: S = under an hour, M = 1 to 2 hours, L = half a day (rough guesses, for a person or a session building it).
Numbers below are from the PC's last real report, Dec 23 15:11 ET.

| # | Idea, in plain words | Why it pays | Data it reads | Cost | Lane |
|---|---|---|---|---|---|
| 1 | **Keep-the-accounts-alive countdown.** Accounts grouped by last day: "2 accounts need a trade by Mon Dec 28. Needs the bot on before 3:15 PM ET", "3 more: Tue Dec 29". (3:15 is for the bot; the trade itself fires at 3:33 PM, `engine/keepalive.py`.) It clears only when a newer real fill shows up, never from a tap. | Five paid accounts can be closed for no trade in 7 days | `nq/week_review.json` weeks[current].clock (`last_fill`, `hard`); time of day from `business/decisions.json` todo[].by | S | trading, home a/b/c |
| 2 | **Put it in my iPhone calendar.** One tap makes a calendar event with two alarms for a deadline. | Phone alerts are not set up; this reminds him with the app closed and the PC off | the same `clock`; `nq/hubs/events.json`; a bill or shift from the phone | M | planner, trading, personal |
| 3 | **One next thing, the same on every page.** One line, one button, chosen by due date. Finished ones fall off by themselves. | Today eight pages tell him eight things | `business/decisions.json` todo[] (`what`, `by`, `why`, `until`), then late bills in `ren.personal.home`, then agency `first_dollar[]` | S | homes, jarvis |
| 4 | **Room, counted in losing trades.** "25K #2: $274 room, about 2 losing trades" beside the floor-to-goal line. | He sees which account is close to dying, before it dies | `board/board.json` accounts[] (`room`, `to_pass`); that account's own last live stops in `trading/trades.json` (src = live, k = STOP, grouped by `ak`, not `acct`) | S | trading |
| 5 | **First 10 calls.** One lead at a time: why them, what to say, a "Find number" button (web search), then Called / No answer / Yes. A small 0 of 10 count. | The Starter site is $1,500, half up front: the nearest real money that does not need the market | `renaissance/agency_bot.json` queue[], offers[], `first_dollar[]`; results in `agency.bot.v1` on the phone | M | agency |
| 6 | **When could the first payout come?** Drag "$ a week", see the date, and the honest odds right under it. | Stops wishful planning and stops buying more evals | `board/board.json` (ATLAS: $429 now, $1,350 needed); odds from `business/goals.json` (39 / 9 in 100 by Jan 31) | M | money |
| 7 | **What changed since you last looked.** At most 3 lines, only real changes: a balance, a deadline, a decision, a graded forecast. Nothing changed = one quiet line. | The reward for opening it; no page-by-page checking | a small copy of the last visit kept on the phone, compared with `board/board.json` accounts + events, `nq/hubs/today_grade.json` | M | data, homes |
| 8 | **Fill the free hour with something that pays.** "Free 2:00 to 3:00" offers three taps: 10 agency calls, the next to-do, or his own top task. | Turns empty time into sales work | `ren.planner.v2`, `ren.planner.tasks` on the phone; agency `queue[]`; decisions todo[] | M | planner |
| 9 | **20-second brief.** Four sentences: market, accounts, today's money date, one thing to do. Big captions; works with sound off. | One tap in place of five pages | #1 and #3, `nq/hubs/events.json`, `board/board.json` | M | jarvis |
| 10 | **One box for everything he types.** "rent 1450 the 1st", "work fri 9-5", "call mom 6pm". It shows where the line goes before he saves; one Undo. | Saves taps every day; bills stop being late | Personal's own saver (`ren.personal.v1`), which already copies shifts to the planner | M | personal |
| 11 | **Next 7 days: money out.** Bills due and what is left after them, only from what he typed. No bills = one button. | No late fees | `ren.personal.home` (`bills7`, `sum7`, `late`; `sum7` is empty when locked: then show the count only); `ren.money.v1` | S | money, personal, home-c |
| 12 | **Evals: spent against earned.** "Spent $392 to $412 on five accounts. Paid out so far: $0." | Keeps the re-buy habit honest | `business/roi_ledger.json` total_usd; payouts from `money/truth.json` (if it does not load: "not loaded", never $0) | S | money |
| 13 | **Next market moment, in $.** "Fed minutes Wed 2:00 PM"; for the jobs report, CPI or a Fed decision add the usual first-hour move for 1 micro. | He knows which hour to leave alone | `nq/hubs/events.json` events[], reactions.*.m60 (points x $2 = 1 MNQ) | S | data, home-c, trading |
| 14 | **How good was the forecast?** Yesterday's graded calls under the data hero: "9 of 12 right (Dec 22). Direction is never called." | He trusts the good parts and ignores the rest | `nq/hubs/today_grade.json`, `nq/hubs/scores.json` | S | data |
| 15 | **Continue where I was.** Home's dock offers the last page he used. | Saves two taps on every return | last page and time kept on the phone | S | homes |

## What our data cannot do (do not fake it)
- **Live profit or live price while the PC is off.** Show the last report with its age.
- **Lead phone numbers.** The public file leaves them out on purpose. "Find number" may open a web search for the business; never add numbers to the file.
- **His bank balance.** We only know what he typed and confirmed payouts.
- **"Will today be up?"** Look-alike days were right 51% of the time. `nq/bias.json` says PLACEHOLDER: do not show it as advice.
- **A payout date as a promise.** Trading is paused to Jan 5; any date is "if".
- **Alerts with the app closed.** Not set up. The calendar event (#2) is the way round; it must be tried on a real iPhone, because saving a file from a home-screen app can behave differently.

## Traps in the files (checked today)
- `nq/week_review.json` accounts[].now is PRACTICE money ($50,012 for the 50K; real is $51,238). Use its `clock`, never its `now`.
- `business/decisions.json` todo[].do names the start file and the phrase. The brief forbids that on a page: show `what`, `by`, `why`; the button opens the matching page.
- "Keep-alive is on" is not true while the bot is stopped: it places nothing until he starts it on the PC. Say "needs the bot on".
- `board/board.json` gives ATLAS $25,429. MFFU counts a funded account from $0: show $429.
- `nq/weekahead.json` is from the week of Nov 30: too old to use.
- ATLAS payout odds by Jan 31: use 39 in 100 (2026-like) / 9 (2021-25-like), account lost first 11 / 32, from `business/goals.json` (captain's decision). `atlas_only.json` splits 2026 into its two halves (24.9 and 50.9), so do not mix the two on one page.

## What the good apps do, and what we take
- **Oura**: its Today tab puts one timely insight first and changes with the time of day. We take: one message, by time (before the bell, after the close, weekend). [Oura](https://ouraring.com/blog/new-oura-app-experience/), [9to5Google](https://9to5google.com/2025/10/20/oura-app-redesign/)
- **Flighty**: 15 "smart states", so the right fact shows at the right moment. We take: a deadline within 3 days beats everything else. [TechCrunch](https://techcrunch.com/2022/09/08/flightys-app-will-bring-flight-tracking-and-more-to-your-ios-16-lock-screen/amp/), [Apple](https://developer.apple.com/news/?id=970ncww4)
- **Robinhood**: hold and slide on the chart to read any moment. We take: the same on the NQ ridge. [Robinhood](https://robinhood.com/us/en/support/articles/using-advanced-charts)
- Apple Weather, Copilot Money, Linear, Things and Arc Search were on the list, but I found no solid source or did not look one up, so nothing here rests on them.
