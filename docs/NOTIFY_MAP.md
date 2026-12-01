# Phone messages: every type, its one sentence, and the duplicate rules (day-notify2 + day-onesentence, 2026-11-30)

Owner, 2026-11-30: "I need better notifications, all of the stuff it gives me is very confusing. Executions should be e.g. Long 1 MNQ
@ 25000. +300 if won. -200 if loses, then the result should give me a clear result. Other notifications way easier too."

**One sentence on every channel** (day-onesentence, owner 2026-11-30: "Notifications should be a sentence only. They are coming
like paragraphs, and as soon as I close trades I should get a notification."). `engine/msg_style.sentence()` turns every message
into ONE line, emoji first, at most 110 characters. Trade messages always carry $. Account numbers, e-mail addresses and internal
keys never appear. Jargon is replaced or removed: CISD, ATR, lobe, FVG, R multiples, heartbeat, watchdog, swept.

The cap lives in one place, `msg_style.one()`: it cuts at a word boundary, never inside a price or $ amount, drops a half-open
"(…" and ends with "…". Every channel's styling calls `msg_style.lines()` = (the sentence, ""), which ends in `one()`:
- Telegram (`engine/tg_pretty.fmt`, `alert_bus.tg_text`): the sentence alone;
- the alert bus's Discord (the sentence, no bold title line), ntfy and Olympus-app copies (`engine/alert_bus.deliver`);
- the app's own notices (`engine/push.app_payload` / `report_payload`): the sentence as the title, an empty body;
- ntfy direct (`engine/notify` entry / exit / problem messages, and `tools/pc_report._alert_ntfy`): the sentence as the message,
  no Title header (`msg_style.ntfy_parts`; ntfy would show "triggered" for an empty message).

Switch: `LE_TG_PRETTY=0` brings back every channel's old words.

`/preview` in Telegram sends one example of each template.

## The templates

| Event | The one sentence |
|---|---|
| Entry | `🟢 Short 1 MNQ @ 27,127 on ATLAS 25K: +$636 if it wins, -$80 if it loses.` |
| Win | `✅ Won +$300 on Zlarior 50K (Long 1 MNQ 25,000 → 25,150).` |
| Loss | `🛑 Lost -$200 on Zlarior 50K (Long 1 MNQ 25,000 → 24,900).` |
| Even / scratch | `⚪ Even $0 on ATLAS 25K (Short 1 MNQ 25,000 → 25,000).` |
| Closed by hand at the broker (`HAND CLOSE`) | `✋ You closed Short 1 MNQ on ATLAS 25K: about +$180.` |
| Odd exit (time limit, news, kill switch) | as Win / Loss / Even, `closed at the time limit` and the like inside the ( ) when it fits |
| Keep-alive close | `🛑 Keep-alive lost -$2.40 on Zlarior 50K (Long 1 MNQ).` |
| Day summary (16:20 ET) | `📊 Today +$100: 1 win 1 loss (Zlarior 50K +$300, ATLAS 25K -$200).` (real accounts only; accounts drop off the end to fit) |
| Week report (Fri) | `🗓️ This week +$1,214 (Zlarior 50K +$900, ATLAS 25K +$314).` |
| PC silent | `🚨 Your PC has not reported for 20 min: press STOP BOT, then START BOT.` |
| Bot stopped | `🚨 Zlarior stopped in trading hours: open the PC and press START BOT.` |
| Room low | `⚠️ ATLAS 25K has $90 left before its daily loss limit ($500); the bot trades smaller.` |
| 7-day rule | `📅 Zlarior 50K: no trade for 6 days (MFFU's limit is 7 days); place 1 MNQ by hand today.` |
| Payout ready | `💰 ATLAS 25K payout ready: $1,000, request it on MFFU today.` |
| Hand trade / hedge | `✋ Hand trade: wait until every account is flat (ATLAS 25K still open).` |
| Setup forming (OFF by default) | `👀 Possible Long trade forming (4 of 10 steps), the bot enters by itself.` |
| Digest (non-trading days) | `ℹ️ 3 quiet notices today: Bot updated to the newest code, Feed stale, No trade today.` |
| TEST_ALERT | `🧪 TEST: Zlarior 50K LONG opened, 6 MNQ @ 21,555.50, stop 21,574.00, risk $228.` |
| Report trade copy (`open:` / `close:`, only when the instant one failed) | the same Entry / Win / Loss / Hand close words (was `ℹ️ Zlarior 50K SHORT opened \| risk $84 \| ...`) |
| Missed trade | `⚠️ Missed trade on Zlarior: the Long at 10:32 ET not placed (PC clock off), it would have made +$420.` |
| Held back by a rule | `⏸️ Zlarior skipped a Short at 11:05 ET on purpose (news ban 14:00 ET), it would have lost -$80.` |
| Self-heal needs you | `⚠️ PC needs you: only 1.4 GB free on the bot's drive after the clean; double-click Clean Storage.` |
| Bot froze (hang guard) | `🔄 The bot froze for 6 min and restarted itself; it comes back armed on its own.` (one channel, clears "bot down") |
| Morning brief | `☀️ Good morning: PC ok, yesterday +$1,172.` |
| Telegram /status reply | `ℹ️ Bot status: running, flat, data 4 s old.` (was `RUNNING · ninjatrader <account> · LIT stage ...`) |
| Everything else | `<emoji> <the producer's title, in plain words>: <what to do>` (a problem) or `: <the $ / the one fact>` (calm news); the title alone when nothing fits in 110 |

The emoji for "everything else":

| Emoji | Used for |
|---|---|
| 🚨 | alarms: bot / server / NinjaTrader / PC down, no stop |
| ⚠️ | problems, room, refused, failed |
| ⏸️ | missed trade, no trade today, not placed |
| 💚 | back to normal |
| 🏆 / 📈 | target reached / progress |
| 💰 | payout |
| 📅 | quiet account |
| ☀️ | morning brief |
| 🔄 | update |
| ✋ | hand trade / hedge |
| ℹ️ | anything else |

## Every message type the PC can send

This table groups the ~85 types found (inventory 2026-11-30). Below, "EXTRA" means it only reaches a phone with
`LE_PUSH_EXTRA=1` (OFF on the owner's PC).

| Group | Senders (file) | Keys | Template | Default |
|---|---|---|---|---|
| Trade entry / exit | live.py, account_b.py, multi_account.py, fleet.py, ninjatrader.py (adapter fills), keepalive.py, narrator.py | `fill:`, `out:` | Entry / Win / Loss / Even / Hand close | ON |
| Report trade copies | tools/pc_report.py | `open:`, `close:` | dropped when the instant one arrived (`instant_record` / `report_copy`) | ON |
| Day / week summary | tools/pc_guard.py | `guard:day:`, `guard:week:` | Day summary / Week report (+ the Insta card on a green day) | ON |
| Morning brief | tools/morning_brief.py | `guard:brief:` | ☀️ + its first plain sentence | ON |
| Room low / drawdown | pc_guard.py, risk_alarm (via live_guard / pc_guard), guards.py, alerts_plus | `guard:dd:`, `guard:dll:`, `guard:risk:`, `guard:room:`, `crit:eval_floor` | Room low | ON, one per account per 3 h |
| Goal / pass / payout | pc_guard.py, lifecycle.py, payout_autopilot.py, fleet_mgr.py, funded_life (EXTRA), eval_life (EXTRA) | `guard:goal:`, `life:`, `payout:`, `fleet:` | 🏆 / 💰 notice | ON, one per account per 12 h |
| Quiet account (7-day rule) | pc_guard.py, keepalive.py | `guard:quiet:`, `ka:today`, `ka:eve`, `ka:headsup` | 📅 notice + what to do | ON |
| Keep-alive trade | keepalive.py | `ka:entry`, `ka:result`, `ka:refused` | ⚠️ notice with "at most -$23", then its exit as a trade | ON |
| Bot / server / NT down | fast_alarm.py, pc_report `cond:`, hang_guard.py, ops_checks (EXTRA) | `fast:bot_down`, `cond:bot_down`, `hang:*`, `cond:nt_down` | 🚨 notice | ON, one per hour |
| Feed stale | fast_alarm.py, pc_report, alerts_plus | `fast:feed_stale`, `cond:feed_stale`, `crit:feed_stale` | ⚠️ notice | ON, one per hour |
| No stop / unprotected | fast_alarm.py, guards.py, alerts_plus | `fast:no_stop`, `fast:stop_missing`, `guard:recon`, `crit:unprotected` | 🚨 (an emergency: two channels) | ON, one per hour |
| Clock drift | guards.py, alerts_plus | `guard:clock:`, `crit:clock:` | ⚠️ notice | ON, one per 6 h |
| Missed trade | live_guard.py, fill_audit.py, trade_watch (report) | `guard:miss:`, `exec:miss:`, `watch:…:missed` | ⏸️ notice + the reason | ON, one per account per 30 min |
| Hedge blocked | live.py → bus | `hedge_blocked:`, `crit:hedge_close` | ✋ notice | ON, one per 30 min |
| Ready / not ready | launch_card (report), readiness.py, live_guard.py, ops_checks (EXTRA) | `guard:ready`, `ready:ok`, `ready:no`, `guard:arm:` | ⚠️ / ℹ️ notice + the fix | ON, one per 3 h |
| Update / roll | autoupdate.py, post_update_check.py, live_guard.py, roll_auto.py, pc_guard roll | `auto:update:`, `post_update:`, `guard:upd`, `roll:`, `guard:roll` | 🔄 / ⚠️ notice | failures ON (one per 6 h); "update applied" goes to the digest |
| Setup forming | setup_progress.py | `setup:lit:`, `setup:atlas:` | 👀 | **OFF: daily digest only** (was ON since 11-25) |
| PC health, self-test, AI watch, slippage, drift, balance differs, account B/C ops, armed / expired | pc_health, pc_selftest, ai_watch, fill_audit, broker_balance, account_b/c, alerts_plus, narrator | various | ℹ️ / ⚠️ notice | EXTRA (off) |
| Self-heal "needs you" | self_heal.py (the app, else ntfy) | `heal:` | ⚠️ notice, one sentence | ON (rare) |
| Digest | alert_bus.digest_flush | `digest:<day>` | ℹ️ one silent sentence on non-trading days (the notices' names); on trading days the 16:20 summary carries it | ON |
| Tests | push.py, alert_check.py, alert_bus.test_all | `test:`, `pair:`, `joined:` | 🧪 + their own words, one line | when run |

## One event = one message (`notify_settings.json` `"one_message": true`, the default)

1. **A trade Telegram delivered is not copied again.** An entry or exit that Telegram (or Discord) confirmed with a message id is
   not also sent to ntfy or the app. Before, every trade came twice. If neither of those two delivers, the old fallback chain (ntfy,
   then the app) still runs. Emergencies ("dual": bot stopped, no stop, an open trade at the halt) still go to two channels.
2. **The same problem from several watchers sends one message** (`alert_bus.topic_gate`). Several watchers can report one problem:
   fast_alarm, the 15-minute report, alerts_plus repeats, guards, hang_guard and readiness. Within each topic's window, only the
   first message rings. The others go to the daily digest. Topics and windows:

   | Topic | Window |
   |---|---|
   | no stop | 1 h |
   | feed stale | 1 h |
   | NinjaTrader down | 1 h |
   | bot down | 1 h |
   | clock | 6 h |
   | update failed | 6 h |
   | missed trade | 30 min, per account |
   | room low | 3 h, per account |
   | hedge | 30 min |
   | ready / not ready | 3 h |
   | roll | 6 h |
   | payout | 12 h, per account |
   | passed | 12 h, per account |

   "Back to normal" / "Resolved" always goes and clears its topic, so the next new problem rings. If nothing reached the phone,
   the topic is released and the next watcher's copy goes. Trades and summaries never fold together.
3. **A critical alarm comes once when Telegram is set up** (`push._pc_send`). It goes to Telegram once, through its `crit:` alarm.
   There is no extra Olympus-app copy and no 10-minute app repeats (alerts_plus). A silent "Resolved" still goes to the app.
   Without Telegram, the app + ntfy behave as before.
4. **Setup steps** are off by default and go to the daily digest only (`notify_settings.json` `setup_progress: false`).

`"one_message": false` in `notify_settings.json` brings back the old two-channel copies and repeats.

## day-notify-fix (2026-12-01, owner: "I want notifications fixed"): the audit

`tests/test_notify_audit.py` builds every kind with its real producer and delivers it through the real bus on all four channels at
once (http stubbed): each channel shows the same sentence, <= 110 characters, one line, one colon, emoji first, $ on money, no
ids / internal codes / file names / git or python / jargon. It also checks the paths outside the bus and the duplicates.

Fixed:
- **Duplicates:** the fast alarm's styled title ("⚠️ Feed stale: ...") made "feed stale" look like an account, so the fast alarm
  AND the 15-minute report both rang for one data-stale / no-stop / bot-down problem. Only a prefix that names an account
  (Zlarior / ATLAS / Rapid / BLITZ / 50K / 25K / #2 / funded / eval) splits a topic now (`alert_bus.topic_of`). The hang guard's
  "restarted itself" clears the bot-down topic and goes on one channel (it was an always-ring two-channel emergency).
- **Report trade copies** spoke in pipes and codes (`ℹ️ ... | risk $84 | target +$396`, `TARGET`, `HAND CLOSE`, `micros`): now the
  same Entry / Win / Loss / ✋ words (`msg_style.report_trade_sentence`).
- **Code words that reached the phone:** `tools/bat/GO_LIVE_EVAL.bat` (now "START BOT"; other .bat names in plain words),
  `LE_BarFeed`, `CLOSEPOSITION`, `STARTUP DISARMED`, `guards: clock`, `did not route`, `LIT` (now Zlarior), `ZEUS not polling` /
  `ZEUS breaker`, `backtest twin`, snake_case codes, git / python / file-name sentences (dropped), shouting (`NOT READY`), a second
  colon. The day summary from the report now reads its rows (real accounts only; was "+$180 today.," inside the ( )).
- **Wrong emoji:** an account FAILED showed 💰, not ready / clock drift / "needs you" showed ℹ️ (now ⚠️).
- **The app's keep-alive close** said "Lost -$2.40" where Telegram said "Keep-alive lost -$2.40" (now the same).
- **Converted:** zeus_learn, learn_loop, weekly_money_report, second_backup and the ntfy test post (`pc_report.ntfy_post(style=)`),
  the Telegram command receipts and `/status` + "PC is back up" replies (`remote_ctl.status_sentence`). The legacy `alerts.send`
  chat text already went through `msg_style` (tg_pretty.fmt).

## Not changed, next steps

- kalshi_pc_link and me_hub ntfy posts (not NQ): their own words. They can opt in with `pc_report.ntfy_post(..., style={...})`.
- Telegram's `/today`, `/help` and the pairing message: answers the owner asked for, several lines on purpose.
- The chart picture after a trade (Telegram only, silent): its caption is one short line already (`tg_pretty.caption`).
- The EXTRA notices are restyled when they do go out, but their duplicates are not merged: ops_checks `ops:eod`,
  eval_life / funded_life against lifecycle. They stay off by default.
