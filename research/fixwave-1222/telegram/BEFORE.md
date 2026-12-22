# BEFORE (pc code at the start of the 12-22 fix wave)

Rendered by `python -X utf8 -m engine.alert_samples --md --paused` on the original code: the REAL builders, made-up sample numbers, the owner's 12-22 pause on (until Tue Jan 5, keep-alive on). Nothing was sent. Two columns: Telegram (when it is set up; it is not yet, STATE.md 'Waiting on the owner') and the phone today without Telegram (ntfy + the Olympus app).

Problems seen: $ buried after prices on Telegram trades; the strategy code (LIT) instead of the account; a one-account result said its $ twice; 'Keep-alive on' doubled; the keep-alive close came TWICE on the phone without Telegram and read 'Keep-alive lost'; the bot-down alarm had two 🚨; recaps did not say trading is paused; 'setup armed' / 'possible trade forming, the bot enters by itself' could still go while paused; the keep-alive failure dropped its reason.


### lit_entry: LIT entry, one account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `🟢 LIT LONG NQ 25,034.25 · stop 25,012 · target 25,090.5 ⏎ Zlarior 50K 4 MNQ  −$178 / +$450`
- Phone without Telegram (ntfy + Olympus app): `🟢 Long 4 MNQ @ 25,034.25 on Zlarior 50K: +$450 if it wins, -$178 if it loses.`

### lit_entry_2: LIT entry, the second account of the same signal
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `(edits the entry) 🟢 LIT LONG NQ 25,034.25 · stop 25,012 · target 25,090.5 ⏎ Zlarior 50K 4 MNQ  −$178 / +$450 ⏎ Zlarior 25K #2 2 MNQ  −$89 / +$225 ⏎ Total −$267 / +$675`
- Phone without Telegram (ntfy + Olympus app): `🟢 Long 2 MNQ @ 25,034.25 on Zlarior 25K #2: +$225 if it wins, -$89 if it loses.`

### lit_exit: LIT exit (target), one account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ LIT LONG +$450 (target) ⏎ Zlarior 50K +$450 ⏎ Zlarior 25K #2 still open`
- Phone without Telegram (ntfy + Olympus app): `✅ Won +$450 on Zlarior 50K (Long 4 MNQ 25,034.25 → 25,090.50).`

### lit_exit_2: LIT exit (target), the second account
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ LIT Zlarior 25K #2 +$225 (target)`
- Phone without Telegram (ntfy + Olympus app): `✅ Won +$225 on Zlarior 25K #2 (Long 2 MNQ 25,034.25 → 25,090.50).`

### atlas_entry: ATLAS entry on the funded 25K
*built by* `engine/account_b via push.pc_notify` · *route* chat
- Telegram (when set up): `🔴 ATLAS SHORT NQ 25,127 · stop 25,167 · target 24,809 ⏎ ATLAS 25K funded 1 MNQ  −$80 / +$636`
- Phone without Telegram (ntfy + Olympus app): `🟢 Short 1 MNQ @ 25,127 on ATLAS 25K funded: +$636 if it wins, -$80 if it loses.`

### atlas_exit_stop: ATLAS exit (stop)
*built by* `engine/account_b via push.pc_notify` · *route* chat
- Telegram (when set up): `❌ ATLAS SHORT −$80 (stop) ⏎ ATLAS 25K funded −$80`
- Phone without Telegram (ntfy + Olympus app): `🛑 Lost -$80 on ATLAS 25K funded (Short 1 MNQ 25,127 → 25,167).`

### hand_close: A trade closed by hand
*built by* `engine/live via push.pc_notify` · *route* chat
- Telegram (when set up): `✅ LIT LONG +$62 (closed by hand) ⏎ Rapid +$62 (closed by hand)`
- Phone without Telegram (ntfy + Olympus app): `✋ You closed Long 1 MNQ on Rapid: about +$62.`

### ka_entry: 7-day keep-alive opened (1 MNQ)
*built by* `engine/keepalive` · *route* chat
- Telegram (when set up): `⚠️ Keep-alive on Rapid #2: LONG 1 MNQ @ 25,040.00; the bot closes it in about 2 min, about -$3, at most -$25.`
- Phone without Telegram (ntfy + Olympus app): `⚠️ Keep-alive on Rapid #2: LONG 1 MNQ @ 25,040.00; the bot closes it in about 2 min, about -$3, at most -$25.`

### ka_result_trade: 7-day keep-alive closed (the trade route)
*built by* `engine/keepalive via push.pc_notify` · *route* chat
- Telegram (when set up): `❌ KEEP-ALIVE LONG −$3 (keep-alive) ⏎ Keep-alive on Rapid #2 −$3`
- Phone without Telegram (ntfy + Olympus app): `🛑 Keep-alive lost -$3 on Rapid #2 (Long 1 MNQ).`

### ka_result_problem: 7-day keep-alive closed (the ntfy copy)
*built by* `engine/keepalive` · *route* chat
- Phone without Telegram (ntfy + Olympus app): `⚠️ Keep-alive on Rapid #2: closed LONG about -$3; 1 MNQ, keep-alive (expected about -$3, at most -$25).`

### ka_headsup: 7-day keep-alive due today (heads-up)
*built by* `engine/keepalive` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Keep-alive today on Rapid #2: no trade for 5 days.`

### ka_refused: 7-day keep-alive did not go through: trade by hand
*built by* `engine/keepalive` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Keep-alive on Rapid #2 did not go through: place 1 MNQ by hand on this account before 16:05 ET.`

### ka_today: 7-day: TODAY is the last safe day
*built by* `engine/keepalive` · *route* phone
- Telegram (when set up): not on Telegram (phone apps instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ Rapid #2: today is the last safe day to trade; place 1 MNQ by hand before 16:05 ET (in and out, about -$3).`

### not_armed: An account is not armed after START
*built by* `engine/readiness` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `⚠️ ATLAS 25K funded is not armed: START BOT armed the others but not this one.`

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
- Telegram (when set up): `🚨 🚨 Bot down with a trade open: open NinjaTrader and check the stop is there.`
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
- Telegram (when set up): `📊 Today: +$672 · 3 trades ⏎ Zlarior 50K +$450 ⏎ Zlarior 25K #2 +$225 ⏎ Rapid #2 −$3`
- Phone without Telegram (ntfy + Olympus app): `📊 Today +$672: 3 trades (Zlarior 50K +$450, Zlarior 25K #2 +$225, Rapid #2 -$3).`

### daily_none: Daily recap, no trade today
*built by* `tools/pc_guard day_summary` · *route* chat
- Telegram (when set up): `📊 Day Wed Dec 30: no trades`
- Phone without Telegram (ntfy + Olympus app): `📊 Day Wed Dec 30: no trades.`

### weekly: Friday week result
*built by* `tools/pc_guard weekly_report` · *route* chat
- Telegram (when set up): `📅 Week Dec 28 - Jan 01: +$669 · 2 won / 1 lost ⏎ Zlarior 50K +$450 ⏎ Zlarior 25K #2 +$225 ⏎ Rapid #2 −$3`
- Phone without Telegram (ntfy + Olympus app): `🗓️ This week +$669 (Zlarior 50K +$450, Zlarior 25K #2 +$225, Rapid #2 -$3).`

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
*built by* `engine/setup_progress` · *route* updates
- Telegram (when set up): not on Telegram (dashboard Updates instead)
- Phone without Telegram (ntfy + Olympus app): `👀 Possible trade forming (8 of 10 steps), the bot enters by itself.`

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

