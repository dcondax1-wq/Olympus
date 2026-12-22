# AFTER (branch day-1222-f-telegram)

Same samples, same command, the new code. Test: `python -X utf8 -m tests.test_alert_samples` renders every template (trading on AND paused) and checks length, no ids, no hidden paper-bot name, no code, the $ first, pause-aware words, the keep-alive close once.


### lit_entry: LIT entry, one account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `🟢 +$450 if it wins, −$178 if it loses: LONG on Zlarior 50K ⏎ NQ 25,034.25 · stop 25,012 · target 25,090.5`
- Phone without Telegram (ntfy + Olympus app): `🟢 Long 4 MNQ @ 25,034.25 on Zlarior 50K: +$450 if it wins, -$178 if it loses.`

### lit_entry_2: LIT entry, the second account of the same signal
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `(edits the entry) 🟢 +$675 if it wins, −$267 if it loses: LONG on Zlarior 50K + Zlarior 25K #2 ⏎ Zlarior 50K +$450 / −$178 (4 MNQ) ⏎ Zlarior 25K #2 +$225 / −$89 (2 MNQ) ⏎ NQ 25,034.25 · stop 25,012 · target 25,090.5`
- Phone without Telegram (ntfy + Olympus app): `🟢 Long 2 MNQ @ 25,034.25 on Zlarior 25K #2: +$225 if it wins, -$89 if it loses.`

### lit_exit: LIT exit (target), one account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ +$450 so far (target), LONG ⏎ Zlarior 50K +$450 · Zlarior 25K #2 still open`
- Phone without Telegram (ntfy + Olympus app): `✅ Won +$450 on Zlarior 50K (Long 4 MNQ 25,034.25 → 25,090.50).`

### lit_exit_2: LIT exit (target), the second account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ +$225 (target): Zlarior 25K #2, closed after the others`
- Phone without Telegram (ntfy + Olympus app): `✅ Won +$225 on Zlarior 25K #2 (Long 2 MNQ 25,034.25 → 25,090.50).`

### atlas_entry: ATLAS entry on the funded 25K
*built by* `engine/account_b via push.pc_notify` · *route* chat
- Telegram (when set up): `🔴 +$636 if it wins, −$80 if it loses: SHORT on ATLAS 25K funded ⏎ NQ 25,127 · stop 25,167 · target 24,809`
- Phone without Telegram (ntfy + Olympus app): `🟢 Short 1 MNQ @ 25,127 on ATLAS 25K funded: +$636 if it wins, -$80 if it loses.`

### atlas_exit_stop: ATLAS exit (stop)
*built by* `engine/account_b via push.pc_notify` · *route* chat
- Telegram (when set up): `❌ −$80 lost (stop): ATLAS 25K funded, SHORT`
- Phone without Telegram (ntfy + Olympus app): `🛑 Lost -$80 on ATLAS 25K funded (Short 1 MNQ 25,127 → 25,167).`

### hand_close: A trade closed by hand
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ +$62 won (closed by hand): Rapid, LONG`
- Phone without Telegram (ntfy + Olympus app): `✋ You closed Long 1 MNQ on Rapid: about +$62.`

### ka_entry: 7-day keep-alive opened (1 MNQ)
*built by* `engine/keepalive` · *route* chat
- Telegram (when set up): `🔄 About -$3 (at most -$25): keep-alive on Rapid #2, 1 MNQ LONG, the bot closes it in about 2 min.`
- Phone without Telegram (ntfy + Olympus app): `🔄 About -$3 (at most -$25): keep-alive on Rapid #2, 1 MNQ LONG, the bot closes it in about 2 min.`

### ka_result_trade: 7-day keep-alive closed (the trade route)
*built by* `engine/keepalive via push.pc_notify` · *route* chat
- Telegram (when set up): `🔄 −$3: keep-alive done on Rapid #2, MFFU's 7-day clock starts again`
- Phone without Telegram (ntfy + Olympus app): `🔄 -$3: keep-alive done on Rapid #2, MFFU's 7-day clock starts again.`

### ka_result_problem: 7-day keep-alive closed (the ntfy copy)
*built by* `engine/keepalive` · *route* chat
- **not sent**
- Phone without Telegram (ntfy + Olympus app): `(held: its trade alert carries it, one message)`

### ka_headsup: 7-day keep-alive due today (heads-up)
*built by* `engine/keepalive` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Keep-alive today on Rapid #2: no trade for 5 days.`

### ka_refused: 7-day keep-alive did not go through: trade by hand
*built by* `engine/keepalive` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `🚨 Keep-alive on Rapid #2 did not go through: place 1 MNQ by hand before 16:05 ET.`

### ka_today: 7-day: TODAY is the last safe day
*built by* `engine/keepalive` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Rapid #2: today is the last safe day to trade; place 1 MNQ by hand before 16:05 ET (in and out, about -$3).`

### not_armed: An account is not armed after START
*built by* `engine/readiness` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ ATLAS 25K funded is not armed (only matters for its 7-day keep-alive): START BOT armed the others but not this one.`

### feed_stale: Feed stale in entry hours
*built by* `engine/fast_alarm` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Feed stale: no new bar for 4 min; check NinjaTrader is connected.`

### bot_down: Bot stopped in trading hours
*built by* `engine/fast_alarm` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `🚨 Bot stopped: open the PC and press START BOT.`

### bot_down_open: Bot down WITH a trade open
*built by* `engine/hang_guard` · *route* chat
- Telegram (when set up): `🚨 Bot down with a trade open: open NinjaTrader and check the stop is there.`
- Phone without Telegram (ntfy + Olympus app): `🚨 Bot down with a trade open: open NinjaTrader and check the stop is there.`

### back_normal: Back to normal
*built by* `engine/fast_alarm` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `💚 Back to normal: the bot is running again.`

### missed: Missed trade (the model entered, the bot did not)
*built by* `engine/fill_audit` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Missed trade: Zlarior LONG 25,034; the model took a LONG at 25,034.25 the bot did not place (PC clock off).`

### dll_near: Daily loss limit 70% used
*built by* `tools/pc_guard` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Zlarior 50K: daily loss limit near (72%); $720 lost today of the $1,000 daily loss limit.`

### dd_near: Max drawdown 75% used
*built by* `tools/pc_guard` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Rapid: 75% of max drawdown used; one more bad day can end this account, trade small or not at all.`

### quiet: No trade for 5 days (7-day rule)
*built by* `tools/pc_guard` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `📅 Rapid #2: no trade for 5 days (MFFU's limit is 7 days).`

### payout_ready: Payout can be requested
*built by* `engine/payout_autopilot` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `💰 Request payout today: ATLAS 25K funded $250; balance $1,352 (MFFU shows profit as the balance).`

### goal_100: Eval profit target reached
*built by* `tools/pc_guard` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `🏆 Zlarior 50K: profit target reached ($3,000); passed, MFFU checks the rules and moves it to funded.`

### daily: Daily recap at the close
*built by* `tools/pc_guard day_summary` · *route* chat
- Telegram (when set up): `📊 +$672 today, 3 trades ⏎ Zlarior 50K +$450 · Zlarior 25K #2 +$225 · Rapid #2 −$3 ⏎ Trading paused until Tue Jan 5, keep-alive on`
- Phone without Telegram (ntfy + Olympus app): `📊 Today +$672: 3 trades (Zlarior 50K +$450, Zlarior 25K #2 +$225, Rapid #2 -$3). ⏎ Trading paused until Tue Jan 5, keep-alive on.`

### daily_none: Daily recap, no trade today
*built by* `tools/pc_guard day_summary` · *route* chat
- Telegram (when set up): `📊 $0 on Wed Dec 30: no trades (trading paused until Tue Jan 5, keep-alive on)`
- Phone without Telegram (ntfy + Olympus app): `📊 Day Wed Dec 30: no trades. ⏎ Trading paused until Tue Jan 5, keep-alive on.`

### weekly: Friday week result
*built by* `tools/pc_guard weekly_report` · *route* chat
- Telegram (when set up): `📅 +$669 this week (Dec 28 - Jan 01), 2 won / 1 lost ⏎ Zlarior 50K +$450 · Zlarior 25K #2 +$225 · Rapid #2 −$3 ⏎ Trading paused until Tue Jan 5, keep-alive on`
- Phone without Telegram (ntfy + Olympus app): `🗓️ This week +$669 (Zlarior 50K +$450, Zlarior 25K #2 +$225, Rapid #2 -$3). ⏎ Trading paused until Tue Jan 5, keep-alive on.`

### update_failed: Update rolled back
*built by* `engine/autoupdate` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `🔄 Update rolled back.`

### post_update: After an update: the checks
*built by* `engine/post_update_check` · *route* app / ntfy
- Phone without Telegram (ntfy + Olympus app): `⚠️ Update: tasks needs you -> Alerts Setup.`

### tp_call: Your call: take profit now?
*built by* `engine/tp_alert` · *route* app / ntfy
- Phone without Telegram (ntfy + Olympus app): `📣 Zlarior 50K long is +2.6R (+$330) and turning: your call, target 25,090.50.`

### setup_armed: LIT setup armed (entry soon)
*built by* `engine/alerts_plus` · *route* not sent
- **not sent**

### setup_progress: LIT setup getting closer (8/10)
*built by* `engine/setup_progress` · *route* dropped (trading paused)
- **not sent**

### pc_silent: PC silent (from the cloud)
*built by* `tools/pc_silent_check` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `🚨 Your PC has not reported for 20 min: press STOP BOT, then START BOT.`

### halt_open: A trade open before a half-day halt
*built by* `engine/halfday_guard` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `🚨 Zlarior 50K: trade still open 10 min before the 13:15 halt.`

### remote_reply: Answer to the owner's own phone command
*built by* `engine/remote_ctl` · *route* chat
- Telegram (when set up): `ℹ️ Pause set: no new entries until Tue 05 Jan 00:00 ET.`
- Phone without Telegram (ntfy + Olympus app): `ℹ️ Pause set: no new entries until Tue 05 Jan 00:00 ET.`

