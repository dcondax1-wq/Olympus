# Phone messages: every type, its template, and the duplicate rules (day-notify2, 2026-11-30)

Owner, 2026-11-30: "I need better notifications, all of the stuff it gives me is very confusing. Executions should be e.g. Long 1 MNQ
@ 25000. +300 if won. -200 if loses, then the result should give me a clear result. Other notifications way easier too."

**One style on every channel.** `engine/msg_style.lines()` turns every message into at most 2 lines, emoji first. Trade lines
always carry $. Account numbers and internal keys never appear. Jargon is replaced or removed: CISD, ATR, lobe, FVG, R multiples,
heartbeat, watchdog, swept.

The same 2 lines go to every channel:
- Telegram (`engine/tg_pretty`);
- the alert bus's Discord, ntfy and Olympus-app copies (`engine/alert_bus.deliver`);
- the app's own notices (`engine/push.app_payload` / `report_payload`);
- ntfy direct (`engine/notify` entry / exit / problem messages, and `tools/pc_report._alert_ntfy`).

ntfy titles keep their emoji: they are sent as RFC 2047 UTF-8 headers.

Switch: `LE_TG_PRETTY=0` brings back every channel's old words.

`/preview` in Telegram sends one example of each template.

## The templates

| Event | Line 1 | Line 2 |
|---|---|---|
| Entry | `🟢 LONG 1 MNQ @ 25,000 · Zlarior 50K` | `✅ +$300 if it wins · 🛑 -$200 if it loses` |
| Win | `✅ WON +$300 · Zlarior 50K` | `LONG 1 MNQ 25,000 → 25,150 · today +$300` |
| Loss | `🛑 LOST -$200 · Zlarior 50K` | `LONG 1 MNQ 25,000 → 24,900 · today -$200` |
| Even / scratch | `⚪ EVEN $0 · ATLAS 25K` | `SHORT 1 MNQ 25,000 → 25,000 · today $0` |
| Odd exit (time limit, news, kill switch, by hand) | as Win / Loss / Even | adds `closed at the time limit` and the like |
| Day summary (16:20 ET) | `📊 Today +$300 · 2 wins 1 loss` | `Zlarior 50K +$300 · ATLAS 25K $0` (real accounts only) |
| Week report (Fri) | `🗓️ This week +$1,214` | one entry per account, or the first $ sentence |
| PC silent | `🚨 Your PC has not reported for 20 min` | `Check the PC: press STOP BOT, then START BOT.` |
| Bot stopped | `🚨 Zlarior stopped in trading hours` | `Open the PC and press START BOT.` |
| Room low | `⚠️ ATLAS 25K: $100 left before the daily loss limit ($500)` | `The bot trades smaller. No hand trades today.` |
| 7-day rule | `📅 Zlarior 50K: 5 days with no trade (MFFU closes it after 7)` | `Trade by …: the bot will if it gets a setup.` |
| Payout ready | `💰 ATLAS 25K: payout ready, $1,000` | `Request it on MFFU today.` |
| Hand trade / hedge | `✋ Hand trade: wait` / `✋ HEDGE BLOCKED: …` | `Not flat yet: … Wait until every account is flat.` / the reason |
| Setup forming (OFF by default) | `👀 Possible LONG trade forming (4 of 10 steps)` | `Nothing to do: the bot enters by itself if it completes.` |
| Everything else | `<emoji> the producer's title, in plain words` | the $ or the one sentence that explains it, then what to do, or `Nothing to do.` |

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
| Trade entry / exit | live.py, account_b.py, multi_account.py, fleet.py, ninjatrader.py (adapter fills), keepalive.py, narrator.py | `fill:`, `out:` | Entry / Win / Loss / Even | ON |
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
| Self-heal "needs you" | self_heal.py (raw ntfy) | `heal:` | its own words, not restyled yet (see below) | ON (rare) |
| Digest | alert_bus.digest_flush | `digest:<day>` | ℹ️ one silent post on non-trading days; on trading days the 16:20 summary carries it | ON |
| Tests | push.py, alert_check.py, alert_bus.test_all | `test:`, `pair:`, `joined:` | their own words (TEST_ALERT, exactly) | when run |

## One event = one message (`notify_settings.json` `"one_message": true`, the default)

1. **A trade Telegram delivered is not copied again.** An entry or exit that Telegram (or Discord) confirmed with a message id is
   not also sent to ntfy or the app. Before, every trade came twice. If neither of those two delivers, the old fallback chain (ntfy,
   then the app) still runs. Emergencies ("dual": bot stopped, no stop, an open trade at the halt) still go to two channels.
2. **The same problem from several watchers sends one message** (`alert_bus.topic_gate`). Several watchers can report one problem:
   fast_alarm, the 15-minute report, alerts_plus repeats, guards, hang_guard and readiness. Within each topic's window, only the
   first message rings. The others go to the daily digest. Topics and windows (red team #51: EVERY topic is per account; the same account's repeat from another watcher is held):

   | Topic | Window |
   |---|---|
   | no stop | 1 h |
   | feed stale | 1 h |
   | NinjaTrader down | 1 h |
   | bot down | 1 h |
   | clock | 6 h |
   | update failed | 6 h |
   | missed trade | 30 min |
   | room low | 3 h |
   | hedge | 30 min |
   | ready / not ready | 3 h |
   | roll | 6 h |
   | payout | 12 h, per account |
   | passed | 12 h |

   "Back to normal" / "Resolved" always goes and clears its topic, so the next new problem rings. If nothing reached the phone,
   the topic is released and the next watcher's copy goes. Trades and summaries never fold together.
3. **A critical alarm comes once when Telegram is set up** (`push._pc_send`). It goes to Telegram once, through its `crit:` alarm.
   There is no extra Olympus-app copy and no 10-minute app repeats (alerts_plus). A silent "Resolved" still goes to the app.
   Note (red team #51): that ONE ring has no repeat. Bot down / no stop are "dual" (two channels inside the bus: a failed Telegram
   falls through to ntfy / the app), but if the owner misses the single ring, nothing rings again until the problem clears and
   comes back. "one_message": false brings the 10-minute app repeats back.
   Without Telegram, the app + ntfy behave as before.
4. **Setup steps** are off by default and go to the daily digest only (`notify_settings.json` `setup_progress: false`).

`"one_message": false` in `notify_settings.json` brings back the old two-channel copies and repeats.

## Not changed (still old words), next steps

- Raw ntfy posts outside the alert paths, all rare:
  - self_heal "needs you";
  - zeus_learn and learn_loop;
  - weekly_money_report, second_backup, kalshi_pc_link, me_hub.
- The legacy chat path, `engine/alerts.send`: only with `LE_ALERTS_CHAT=1`, and it uses the old tg_pretty-short text.
- The EXTRA notices are restyled when they do go out, but their duplicates are not merged: ops_checks `ops:eod`,
  eval_life / funded_life against lifecycle. They stay off by default.
