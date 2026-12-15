# PC silence: night-1215-pcsilence (2026-12-15)

**In one line:** the PC can still lose its network, but it now notices within ~20 min, tries the fixes a normal (non-admin) user
can run, says when it is back and what fixed it, and every post now carries the numbers that explain the next silence.

## What happened on 12-14 (from the archived posts)

| Time (ET) | What the PC's own log shows |
|---|---|
| 19:15 | last post: bot ON, 5/5 armed, flat, charger plugged in |
| 19:15-22:01 | **no sleep event, no crash**: the PC was awake. No posts from the 15-min task OR the server |
| 22:01-22:03 | the owner's clean restart (Start menu), boot 22:02:54, posts back 22:03:55 |

Both posting paths (the 15-min Windows task and the server's keeper) went quiet together, and a restart fixed it. That fits the
**network dropping out under a running PC** (the audit's all-day "nic" warning: Windows may power off the adapter). No entry
window was open that evening (LIT opens 02:00), so **$0 was lost this time**. The same silence at 02:00-11:00 would cost trades.

## Why nothing noticed (the code gaps found)

1. **"Late" meant "didn't run", not "didn't post".** The report writes `last.json "t"` on every run, even when every post fails.
   The keeper saw a fresh run every 15 min and did nothing. Nothing at all looked at whether posts actually went out.
2. **Nothing tried to fix the network.** The hang guard and dead-man only restart the bot server, which was fine.
3. **The keeper could freeze for good.** It ran the report with `capture_output` + a timeout. If the report opened a program that
   outlives it (self-heal can open NinjaTrader from that run), Python keeps reading the pipe. On Windows that can mean forever.
   Tested here: the old code waits the full timeout (20 s) on a leftover grandchild; the new code returns at once.
4. **A keeper thread that died or hung was never restarted**, and nothing outside could see it.
5. **The posts could not explain a silence.** They had no poll ms, LIT ms, last bot error or last post error.

## What changed (branch night-1215-pcsilence)

| What | File | Effect |
|---|---|---|
| Post health | `tools/pc_report.py` | every run and every 60-s tick records `post_fails`, `post_err` (masked), `post_ok_t` |
| **Net watch** (new) | `engine/net_watch.py` | no good post for 20 min (or 2 failed posts in a row) -> probes 3 IPs + ntfy.sh -> one fix |
| Net watch callers | `pc_report.main` (15-min task, works with the server dead) + report keeper (every 5 min) | they share one state file, so at most one check every 4 min |
| Keeper never hangs | `engine/report_keeper.py` | child output goes to a temp file (no pipe); on a timeout only the child is killed (never NinjaTrader or a server it started) |
| Keeper never dies | same | a tick that raises can't end the loop; heartbeat file `data/pc_report/keeper.json`; a guard starts a fresh loop after 15 min stuck |
| Safe restart | same | stuck again after a restart of the loop -> the same checks as the phone's "restart" (supervised, every account flat, never 01:50-16:00 ET on a weekday while the bot runs, at most once per 6 h) -> exit 75 -> run_bot.ps1 starts it again; arming stays the owner's own auto-resume opt-in |
| Diagnosis in every post | core block `dg` (~150-250 bytes, cut right after `pw` when space is short) | `pm` poll ms, `lm` LIT ms, `pa` poll age, `ce` errors in a row, `e` last bot error, `pf`/`pe` failed posts + last post error, `ka`/`kr` keeper age / revives, `nw` the outage now or the last one in the past 24 h (from, back, cause, how many fixes, last fix) |

What the net watch does, by cause (all without admin rights):

| Probe says | Fix |
|---|---|
| internet + ntfy fine, report not running | runs the report now |
| internet + ntfy fine, posts refused (e.g. rate limit) | nothing; the reason rides the next post |
| internet fine, ntfy.sh down | nothing can be done on the PC; recorded |
| names fail, IPs work | `ipconfig /flushdns` |
| offline, Wi-Fi "disconnected" | `netsh wlan connect` to the profile it last used (stored only on the PC, never posted) |
| offline, Wi-Fi "connected" (1st check) | flushdns + `ipconfig /renew` |
| offline, Wi-Fi "connected" (2nd check) | Wi-Fi off/on **only when every account is flat**; with a trade open, renew only (the stop and target are at the broker) |

Limits: one network fix per 9 min, at most 8 Wi-Fi steps a day. When posts come back: **one** phone line and one Board event,
e.g. "PC posts were silent 19:15-19:52 ET (37 min, offline): Wi-Fi off/on after 2 tries". It never places an order, never
arms, never starts or stops the bot, never asks for admin, never disables the adapter. Off switch: `LE_NET_WATCH=0`.

## Tests

| Suite | Before | After |
|---|---|---|
| `tests.test_pcsilence` (new, in run_area pc) | - | **55/55** |
| `tests.test_report_keeper` | 19/19 | 19/19 |
| `tests/smoke.py` | 10/11 (atlas_deep d: already red on pc, see STATE) | 10/11 (same) |
| `run_area.py pc` (win_scripts skipped as always) | see below | see below |

PC_AREA_LINE

## Risks / for the red team

- **Wi-Fi off/on** is the only new action that touches anything outside the bot. It needs: offline on 2 checks in a row (IPs, DNS
  and ntfy all failing), every account flat (`deadman.flat_reason`: bot files + NinjaTrader's own position files), Windows, and the
  8-a-day cap. If the probe is wrong (e.g. a firewall blocks all 3 IPs AND ntfy), the worst case is a 4-second Wi-Fi blip while flat.
- `netsh wlan` output is parsed by its English labels. On another Windows language the Wi-Fi steps are skipped (flushdns/renew still run).
- `ipconfig /renew` may need admin on some PCs. It's tried, the exit code is logged, and nothing else depends on it.
- **Keeper safe restart:** only fires after the keeper's loop has been stuck twice. It's the same gate the phone's restart already uses.
- No change to `engine/live.py`, the strategy, sizing, `live_model*.json`, `server.py` or anything in `tools/web_public/`.
- Not proven: that the network really was the cause on 12-14. The PC's log rules out sleep and a crash. The next silence will say
  for sure: `dg.nw` + `logs/net_watch.log` record each probe (IPs / DNS / ntfy) and each fix tried.

## Owner (hands only, optional, 1 minute, needs admin)

Device Manager > Network adapters > the Wi-Fi adapter > Power Management > untick "Allow the computer to turn off this
device to save power" > OK. This removes the likeliest cause. The code above covers the rest.
