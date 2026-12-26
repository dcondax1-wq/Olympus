# The Board (2026-11-17)

Owner: "make a communication board so you and the bot know what's happening ... I don't want to keep being a middleman between you
and the bot. Like the eval pass, I should have known that."

One event log that the bot, the owner and Claude all write and all read.

| Who | Writes | Reads |
|---|---|---|
| Bot (PC) | `engine/board_events.emit(kind, account_key, text, data=None)` -> `data/board/events.jsonl` (gitignored); `order_rejected()` also logs `account_locked` on "Limit 0" | the shared notes it pulls with the repo |
| Owner | Board page note box, or an iPhone Shortcut: `POST /inbox/board` (header `X-Olympus-Inbox: 1`, `{"text": "ATLAS passed"}`) -> `data/inbox/board.jsonl`. A typed balance updates that account's row ("owner, typed, date") | the Board page |
| Claude | `python tools/board.py note "..."` / `owner "..."` -> `data/board/shared.jsonl` (TRACKED: ships to the PC with the next update) | `python tools/board.py read` (under 40 lines) |

Kinds: eval_passed, eval_failed, account_locked, order_rejected, payout_ready, payout_requested, balance, bot_started, bot_stopped,
pc_silent, owner_note, claude_note, plan_changed, daily_review (the nightly self-review), brief (the 07:30 ET morning brief).

How it travels (all privacy-passed: broker ids to the last 4 digits, no PC name, no folder, no email; BLITZ hidden):
- heartbeat.json `"board"` (every beat, <= 6 KB; `bot_started` / `bot_stopped` noted there)
- ntfy status `"brd"` (tools/pc_report.py, ~700 bytes: account rows + newest events)
- `/site/board/board.json` on the PC (built live), `/site/board/` = the page over Tailscale
- `tools/web_public/board/board.json`, the published copy (`python tools/board.py publish`)

Account rows start from the plan (`tools/web_public/business/accounts.json`, labelled PLAN), then events, then the PC's live numbers
(newest wins). A balance over the target shows PASSED even before MFFU says so. The page takes the PC feed when fresh (30 min),
else the published copy, else the plan; `?demo=1` shows `fixture.json`. PC silent over 30 min = big red banner.

Tests: `python -X utf8 -m tests.test_board` (BOARD_NO_BROWSER=1 skips the 390 px browser check). Area: `python tests/run_area.py board`.

## Decide card (2026-11-18, night-decide)

Decisions that wait on the owner live in ONE file Claude keeps: `tools/web_public/business/decisions.json` (id, question, why,
impact $, options yes/no/later, status open/yes/no/later/done, source, applies). `business/decide.js` shows the open ones on the
Board and the ZEUS page.
- On the PC link (`/site/...`): Yes / No / Later. A tap posts `{"text": "Decide <id>: YES - <question>", "decision", "answer"}` to
  `POST /inbox/board` = one owner note (its text is never parsed as a balance / stage). Claude sees it in `python tools/board.py read`
  ("owner notes not answered" + a DECIDE CARD line), applies it by the CLAUDE.md rules, answers with `board.py note ... --answers <id>`
  and sets the item's status. A tap never changes a live setting by itself.
- Public site: "Open on your PC link to answer" + the question; nothing is written.
- Test: `python -X utf8 -m tests.test_decide` (DECIDE_NO_BROWSER=1 skips the 390 px check), board area.

## The one to-do list (2026-12-25)

`decisions.json` "todo" (max 5: id, what, by, do, why, optional `until` = last day it shows) is the ONLY list of what waits on the owner.
The Board shows it above the Decide cards (`data-decide-todo`), `board.py read` prints it, and `tools/money/goals_build.py` copies it into
`accounts.json` "decisions" for the older pages. The site is public: nothing personal goes in it (that lives in his private MONEY.md).
