# Fix wave 12-22 evening: make everything right (the brief)

Owner 2026-12-22 ~17:15 ET: "launch a heavy fix. Part of the squad should do fixes, within the bot, within telegram messages,
within the dashboard. Everything perfect. Design good, so there shouldn't be the animations over and over after I go back and
forth, one time only. Smart fixer."

You are one fix lane for the Olympus lead (session_0157vZy9yroQd2RyVxNCbDwo). Read CLAUDE.md first: its hard rules win over this
brief. A smart fixer FINDS the problems himself (run the thing, look at it, read the logs), fixes the root cause, proves it with a
test, and never breaks what works.

## State you must respect (12-22)
- TRADING IS OFF: a remote entry pause on every strategy until Tue 2027-01-05; only the 1-MNQ 7-day keep-alive may trade
  (branch day-1222-kapause, landed on pc as dfb3203fe: `pause` with `"keepalive": true`). Never lift, weaken or bypass the pause.
- Paper only for Claude: never arm live, never place or send an order, never send a remote command to the PC.
- No strategy, sizing, stop, target, arming or schedule change. `live_model*.json` untouchable. Live loop must still equal the
  backtest (`python -X utf8 -m tests.test_lit_live --quick`).
- Never name the hidden paper bot in anything public (call it "the paper scalper"). No account ids, owner name or email anywhere.
- MFFU sim-funded accounts start at $0: ATLAS funded shows its profit as the balance ("$429", never "$25,429").

## Lanes and who owns which files (no two lanes edit the same file)
| lane | job | owns |
|---|---|---|
| f-bot | Bot fixes in the PC code | `engine/*` and `server.py` EXCEPT the Telegram / alert files f-telegram owns |
| f-telegram | Every Telegram / phone push message | `engine/alerts*.py`, `engine/alert_*.py`, `engine/notify.py`, `engine/push.py`, `engine/tp_alert.py`, `engine/tg_*.py`, `engine/post_update_check.py` |
| f-motion | Animations play ONE time only | `tools/web_public/renaissance/intro.js`, `intros/*`, `forge.js`, `fx.js`, `deck.js`, `dataroom/core.js` (motion parts), new `renaissance/once.js` |
| f-truth | Every number and word on the dashboard is true | data-binding JS and page text in `tools/web_public/**` (not CSS, not motion code) |
| f-qa | Every page clean at iPhone size | all CSS files, page layout markup; console errors / 404s in any page |
If you need a change in a file another lane owns: write the exact change in your report; the lead applies it. Never edit `sw.js`,
`tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table (lead only).

## Lane details
**f-bot.** (1) The PC lite post (the payload `tools/board.py fetch_lite()` reads) gets the active entry pause as key `ep`:
`{"until": "2027-01-05", "ka": true}` (absent when no pause), and `model_state` / the headline say "Paused until Tue Jan 5
(keep-alive on)" instead of "ATLAS trading" while paused; `tools/run_everything.py` reads it. (2) Keep-alive safety: when an
account's 7-day keep-alive is due today (k7 `act` or `hard` date) and the feed is stale or NinjaTrader is closed at 12:00 ET, one
alert (via an existing f-telegram function: name it in your report) with the exact hand-trade line. (3) The events say
"late: this 5m open was first checked 62 s after it (max 45 s)": find why the 5-minute check runs late and fix the cause (no
strategy change). (4) Sweep `research/findings/LEDGER.md` and STATE.md for open bot bugs; fix the safe ones, list the rest.
Every change: a test, then a red-team pass by a fresh subagent ("find how this change could make the live bot trade, not trade,
crash, or lie"); fix what it finds. Run `python -X utf8 -m tests.test_lit_live --quick`, `python -m engine.ninjatrader --selftest`,
and the engine tests you touched. The lead lands bot code only after 16:00 ET with the PC flat.

**f-telegram.** List every message the PC can send (`engine/alert_map.py` is the map). Render one real example of each into
`research/fixwave-1222/telegram/BEFORE.md`. Rewrite so each one is: short, plain words, the $ first, the account by its name
(Zlarior 50K, Zlarior 25K #2, ATLAS 25K funded, Rapid, Rapid #2), what happened and what to do (if anything) in one line. No
duplicates or spam (same alert twice within its window = one message), no "armed" / "entry soon" while trading is paused, no
jargon, no hidden-bot name, no ids. AFTER.md with the same examples. A test that renders every template and checks length, no
ids, no hidden name, pause-aware wording. Same bot-code rules and red-team pass as f-bot.

**f-motion.** Owner: "there shouldn't be the animations over and over after I go back and forth, one time only." Rule: every intro
film, reel, entrance animation (cards flying in, stagger, count-up, shimmer-in) plays at most ONCE per app open. Going back to a
page (back button, swipe back, iPhone back/forward cache `pageshow` with `persisted`, tab bar, returning from a hub) shows it
finished, instantly. Keep what the owner already chose: the app-open intro plays on a fresh app open; the Data intro plays when
Data is tapped, not on return from a hub. Build one shared helper `renaissance/once.js` (sessionStorage key per animation, safe when
storage throws) and use it everywhere. Known culprit: `dataroom/core.js` restarts its reel on `pageshow` persisted. Test with
Playwright: Home -> page -> back -> page -> back counts each intro / entrance animation exactly once.

**f-truth.** Open every page the owner can reach from Home (`docs/OLYMPUS_MAP.md`) against the PC's real post and check every
number and sentence: trading paused until Jan 5 with keep-alive on (read `ep` when present, else the post's "GUARD new entries
paused by you until ..." event), never "armed" / "trading" / "next entry" while paused; balances and day P&L as the PC posts them;
7-day clocks and next keep-alive dates; stale dates or numbers; buttons and links that go nowhere. Fix the bindings and the text.
List each fix as "page: was -> now".

**f-qa.** Every page reachable from Home at 390x844 (iPhone), dark AND light (Chromium + Playwright are installed): console
errors, failed requests (404), sideways scroll, text cut off or overlapping, unreadable contrast, tap targets under 44px, dead
buttons. Fix them; keep each area's current theme and the CLAUDE.md look rules (no gold, no Greek theme, no purple backgrounds,
light/dark button on every page). Before/after shots in `research/fixwave-1222/qa/` (never commit `docs/shots`).

## How to finish (every lane)
1. `python tools/bump_versions.py --apply --base origin/pc` then `--check --base origin/pc`; `python -X utf8 tools/site_checks.py`
   ("all fine"); `python tests/smoke.py`; `python tests/run_area.py <area> --changed origin/pc` for each area you touched.
   `git checkout -- docs/shots data/GEX_1d.csv tools/web_hub_snapshot.json` before committing.
2. Commit on your branch `day-1222-<lane>` and push there (never to pc). Commit trailers as CLAUDE.md / the session asks.
3. send_message to session_0157vZy9yroQd2RyVxNCbDwo: branch + last commit, the fixes (one line each, "was -> now"), tests and
   results, red-team findings and what you did, anything the lead must apply. Short and plain.
