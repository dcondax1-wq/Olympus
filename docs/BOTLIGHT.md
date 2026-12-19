# Bot light (tools/web_public/renaissance/botlight.js)

The header notes of the shared bot-light script, moved here 2026-12-19 to keep the shipped file under its 34 KB budget (tests/test_botlight.py 'a. small').

```
/* BOT LIGHT (night-botlight 2026-12-13, owner: "I need a way to see at all times whether it's on, not just every hour or every time it
 * checks in"). One pill under the header of every Olympus page (a <div data-botlight> placeholder + this one script, its CSS inside):
 *   green "Bot ON · 5/5 armed · heard 3 min ago" | amber "Late · last heard 22 min ago" (a check-in overdue: the post's nx + 5 min) |
 *   red "Bot OFF · <why>" (the latest post says stopped / bot server down / NinjaTrader closed or disconnected / nothing armed) or
 *   "Not heard for 40+ min". Amber also for "some accounts not armed" and "bars stale" (the bot runs but cannot enter).
 * LIVE: it listens to ntfy's stream of the public status topic (status_feed.json; GET /json kept open, since = the last post it has), so a
 * post flips the light the second it lands; when the stream drops it checks every 60 s and retries the stream; nothing runs while the
 * page is hidden (resumes on show). The PC (tools/pc_report.py) posts every 15 min (10 min in RTH) and at once on a change (stop / start,
 * armed, NinjaTrader, bars), and its stopping bot's last post carries "stop". Tap = the detail sheet.
 * Same trust rule as pc_feed.js: with status_feed.json's pinned key (vk) only posts signed by it (or a key it handed over) count.
 * Text only (textContent), storage in try / catch. window.BOTLIGHT = { model, detail, ... }; node tests: module.exports (no DOM). */
```

## NinjaTrader's own account list (finder 2026-12-19 18:30 ET)

'Bot ON · 5/5 armed' read green while NinjaTrader listed 3 accounts (both Rapids' connection off after NinjaTrader reopened). The PC's core post carries NinjaTrader's rows (`nt.a`, engine/nt_truth: Account.All from LE_BarFeed's accounts.csv, by PC id). `slim()` keeps only their ids (`nti`, no digits, no money); `model()` counts an armed account NinjaTrader does not list as lost: amber 'Bot ON · N not in NinjaTrader', the sheet row 'armed · NOT in NinjaTrader: check its connection'. The 50K's `ar` key is its bot's (`lit`); its NinjaTrader row uses the account id `mffu50k_eval` (`NT_ID`). No `nt` rows in the post = no word (no check). Same rule in tools/truth_check.py (a warn naming the last fill and MFFU's last day).
