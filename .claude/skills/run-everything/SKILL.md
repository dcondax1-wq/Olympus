---
name: run-everything
description: The owner's ONE message when he is back at the PC or wants it all running again ("Back - run everything", "back", "I'm back", "run everything", "turn everything on", "is everything running"). Check the PC, NinjaTrader, the live data, every account and its 7-day clock, do Claude's own part, and give him ONE click at a time until everything is green. Use whenever he says he is back or asks to run everything again.
---

# Back - run everything (owner 2026-12-20: "when I get back, I need one message that will run everything again")

Goal: every armed account listed in NinjaTrader, live bars, the bot ON and armed, no red 7-day clock, in the fewest owner clicks.
Paper only for Claude: never arm live, never place or send an order. Remote commands update / restart / status / pause are allowed, after
hours and flat only (owner 12-22 ~21:20 ET); arming, starting a real account and trades are his clicks only. Reply rules as CLAUDE.md: one short table, $ where it matters, at most 3 steps.

**TRADING OFF (owner 12-22 05:30 ET):** while STATE.md / CLAUDE.md say trading is off, report status only (PC, accounts, 7-day clocks); never send him to BOTS_BACK / START BOT to trade and never lift the pause. **One exception, the 7-day keep-alive (owner 12-22):** Mon 12-28, before 3:15 PM ET: PC on, NinjaTrader logged in, all 5 accounts listed, START_BOT.bat + his own phrase (not BOTS_BACK: it brings the bot back unarmed). The keep-alives run 3:33-3:48 PM ET by themselves; the PC stays on until Thu 12-31 4 PM ET. The strategies' pause stays on. Other clicks: a 1-MNQ keep-alive by hand if he said yes to it, and only while the bot is stopped (docs/PANIC.md).

1. Read (one command each):
   ```bash
   cd "$(git rev-parse --show-toplevel)" && git pull -q https://github.com/dcondax1-wq/Olympus pc
   python tools/board.py read | head -40                  # owner notes, events, Decide taps
   python3 tools/run_everything.py                         # the PC's newest post -> PC, data, accounts, THE next click
   ```
   `run_everything` exits 0 = ALL GREEN, 1 = something to click. It re-counts the keep-alive day with today's clock.
2. Tell him (short table: account | in NinjaTrader | armed | 7-day clock), the money at stake if red (the Rapids' 7-day rule =
   $194.40 of fees; LIT's London window 02:00-08:00 ET holds most of its trades), then ONLY the NEXT CLICK line, word for word, and
   "say done". Do not list every later click unless he asks; the tool orders them worst first:
   PC silent -> tools\bat\BOTS_BACK.bat; NinjaTrader closed -> tools\bat\BOTS_BACK.bat; a bot HE stopped, or back from a planned
   off day -> START_BOT.bat + his own phrase (BOTS_BACK never arms a real account; an unarmed bot sends no keep-alive); no live data or an account missing -> NinjaTrader Connections ->
   click every connection not connected; listed but still frozen -> right-click the MNQ 5-minute chart -> Reload NinjaScript;
   Never ask for 'Connect on startup': his NinjaTrader has no Connections > Configure (owner 12-15 screenshot, 12-21 "It's not there").
3. After his "done": the PC posts every ~15 min. Run `python3 tools/run_everything.py` again on the next post (check the post time
   in its first line moved) and give the next click, until ALL GREEN. An account on but not armed: say so; arming is his phrase.
   A red 7-day clock on an account NinjaTrader cannot reach: 1 MNQ by hand, in and out, before 4:05 PM ET on its last day.
4. Claude's own part, same turn, no owner hands: land any finished helper branch (land-helper skill), ship (`python3 tools/ship.py
   --no-tests` after the touched tests), publish if site changes wait (publish-site skill, max 10 a day), check the scheduled tasks
   are on (list_triggers: the finder loop and any check-in he relies on; never delete one, disable instead).
5. When green: one line ("All green: 5 of 5 in NinjaTrader, live data, next entries 2:00 AM ET LIT / 9:30 AM ET ATLAS"), update
   STATE.md 'Waiting on the owner' (drop what he fixed), ship.

Truth_check-style reads rewrite generated files: `git checkout -- research/handoff/2026-11-20/olympus2/data/TRUTH.md` before a ship.
Tests: `python -X utf8 -m tests.test_run_everything` (area pc).
