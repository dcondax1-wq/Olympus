"""Every phone message the PC can send, rendered from made-up sample events through the REAL builders (fix wave 12-22, f-telegram).

  python -X utf8 -m engine.alert_samples            one block per message: id, what, route, Telegram text, phone text
  python -X utf8 -m engine.alert_samples --md       the same as markdown (research/fixwave-1222/telegram/BEFORE.md / AFTER.md)
  python -X utf8 -m engine.alert_samples --paused   the same with an entry pause on (keep-alive on), like 12-22 -> 01-05

Nothing is sent: Telegram's post / edit are swapped for a recorder, ntfy / the Olympus app are never called, and every state file
goes to a temp folder. Sample numbers and names only (the owner's account names, never an id). tests/test_alert_samples.py renders
every template and checks: short, no ids, no hidden paper bot, no code, pause-aware wording, one message per event.
"""
from __future__ import annotations

import contextlib
import json
import os
import sys
import tempfile
import time

PAUSE_UNTIL = 1799125200.0   # Tue 2027-01-05 00:00 ET, the owner's pause of 12-22
T0 = 1798650000.0            # a Tue at ~10:20 ET (made-up time; only the clock words depend on it)

# (id, what it is, who builds it, how it reaches the bus, the payload). "via": trade (engine/push.pc_notify -> alert_bus.from_trade),
# problem (engine/notify.instant_problem -> alert_bus.from_problem), report (tools/pc_report / pc_guard -> alert_bus.from_report),
# bus (an event straight to alert_bus.send / send_critical).
SAMPLES = (
    ("lit_entry", "LIT entry, one account", "engine/live via push.pc_notify", "trade",
     {"kind": "fill", "key": "fill:1798649900", "t": 1798649900, "account": "MFFUEVBLDR1234567", "nm": "Zlarior 50K", "side": "LONG",
      "qty": 4, "contract": "MNQ", "entry": 25034.25, "stop": 25012.0, "target": 25090.5}),
    ("lit_entry_2", "LIT entry, the second account of the same signal", "engine/live via push.pc_notify", "trade",
     {"kind": "fill", "key": "fill:1798649903:x2", "t": 1798649903, "account": "MFFUEVBLDR00001234", "nm": "Zlarior 25K #2",
      "side": "LONG", "qty": 2, "contract": "MNQ", "entry": 25034.25, "stop": 25012.0, "target": 25090.5}),
    ("lit_exit", "LIT exit (target), one account", "engine/live via push.pc_notify", "trade",
     {"kind": "outcome", "key": "out:1798649900", "t": 1798651500, "account": "MFFUEVBLDR1234567", "nm": "Zlarior 50K", "side": "LONG",
      "exit": "TARGET", "usd": 450.0, "R": 2.5, "qty": 4, "entry": 25034.25, "exit_px": 25090.5, "day_usd": 450.0, "balance": 51688.0,
      "to_pass": 1312.0}),
    ("lit_exit_2", "LIT exit (target), the second account", "engine/live via push.pc_notify", "trade",
     {"kind": "outcome", "key": "out:1798649903:x2", "t": 1798651502, "account": "MFFUEVBLDR00001234", "nm": "Zlarior 25K #2",
      "side": "LONG", "exit": "TARGET", "usd": 225.0, "R": 2.5, "qty": 2, "entry": 25034.25, "exit_px": 25090.5}),
    ("atlas_entry", "ATLAS entry on the funded 25K", "engine/account_b via push.pc_notify", "trade",
     {"kind": "fill", "key": "fill:1798640000:acctb", "t": 1798640000, "account": "FFN12345678", "nm": "ATLAS 25K funded",
      "side": "SHORT", "qty": 1, "contract": "MNQ", "entry": 25127.0, "stop": 25167.0, "target": 24809.0}),
    ("atlas_exit_stop", "ATLAS exit (stop)", "engine/account_b via push.pc_notify", "trade",
     {"kind": "outcome", "key": "out:1798640000:acctb", "t": 1798641000, "account": "FFN12345678", "nm": "ATLAS 25K funded",
      "side": "SHORT", "exit": "STOP", "usd": -80.0, "R": -1.0, "qty": 1, "entry": 25127.0, "exit_px": 25167.0, "balance": 349.0}),
    ("hand_close", "A trade closed by hand", "engine/live via push.pc_notify", "trade",
     {"kind": "outcome", "key": "out:1798630000:x3", "t": 1798631000, "account": "MFFUEVRPD00001111", "nm": "Rapid", "side": "LONG",
      "exit": "HAND CLOSE", "usd": 62.0, "qty": 1, "entry": 25000.0, "exit_px": 25031.0}),
    ("ka_entry", "7-day keep-alive opened (1 MNQ)", "engine/keepalive", "problem",
     {"key": "ka:entry:rapid2:1798649000", "code": "keepalive", "soft": True, "tags": "repeat", "bot": "lit",
      "title": "Keep-alive on Rapid #2: LONG 1 MNQ @ 25,040.00",
      "body": "MFFU's 7-day rule: no trade for 5 days (MFFU's limit 2027-01-04). Stop 25,030.00, target 25,050.00 (10 points, "
              "$20). The bot closes it in about 2 min: about -$3, at most -$25."}),
    ("ka_result_trade", "7-day keep-alive closed (the trade route)", "engine/keepalive via push.pc_notify", "trade",
     {"kind": "outcome", "key": "out:1798649000:x4", "t": 1798649130, "account": "MFFUEVRPD00002222", "nm": "Rapid #2",
      "who": "Keep-alive on Rapid #2", "side": "LONG", "exit": "KEEP-ALIVE", "usd": -3.0, "qty": 1,
      "title": "Keep-alive on Rapid #2: LONG closed", "body": "-$3 (expected about -$3, at most -$25). MFFU's 7-day clock restarts today."}),
    ("ka_result_problem", "7-day keep-alive closed (the ntfy copy)", "engine/keepalive", "problem",
     {"key": "ka:result:rapid2:1798649000", "code": "keepalive", "soft": True, "dup_of": "out:1798649000:x4", "tags": "white_check_mark",
      "bot": "lit", "title": "Keep-alive on Rapid #2: closed LONG about -$3",
      "body": "1 MNQ, keep-alive (expected about -$3, at most -$25). MFFU's 7-day clock restarts from 2026-12-29: the next trade is "
              "due by 2027-01-05."}),
    ("ka_headsup", "7-day keep-alive due today (heads-up)", "engine/keepalive", "problem",
     {"key": "ka:headsup:rapid2:2026-12-29", "code": "keepalive", "soft": True, "title": "Keep-alive today on Rapid #2",
      "body": "No trade for 5 days (MFFU can close an account after 7 days; its limit 2027-01-04). If nothing trades by then, the "
              "bot buys 1 MNQ at 13:00 ET (or sells, the side an open account holds) and closes it about 2 min later: about -$3, "
              "at most -$25. Skip today: python -X utf8 -m engine.keepalive --skip rapid2"}),
    ("ka_refused", "7-day keep-alive did not go through: trade by hand", "engine/keepalive", "problem",
     {"key": "ka:refused:rapid2:2026-12-29", "code": "keepalive",
      "title": "Keep-alive on Rapid #2 did not go through",
      "body": "NinjaTrader is not connected. Place 1 MNQ by hand on this account before 16:05 ET (in and out, about -$3). The bot "
              "sees the fill in NinjaTrader's log by itself within a few minutes (at the PC you can also send: python -X utf8 -m "
              "engine.keepalive --traded rapid2)."}),
    ("ka_today", "7-day: TODAY is the last safe day", "engine/keepalive", "problem",
     {"key": "ka:today:rapid2:2026-12-29", "code": "keepalive", "title": "Rapid #2: TODAY is the last safe day to trade",
      "body": "No trade for 6 days. MFFU can close the account after 7 days without a trade. Place 1 MNQ by hand before 16:05 ET "
              "(in and out, about -$3). The bot sees the fill in NinjaTrader's log by itself within a few minutes."}),
    ("not_armed", "An account is not armed after START", "engine/readiness", "bus",
     {"kind": "problem", "key": "ready:no:atlas:2026-12-29", "notify_type": "problems",
      "title": "ATLAS 25K funded is not armed", "body": "START BOT armed the others but not this one. Press START BOT again."}),
    ("feed_stale", "Feed stale in entry hours", "engine/fast_alarm", "problem",
     {"key": "fast:feed_stale:1798649000", "code": "feed_stale", "cond": "feed_stale",
      "title": "FEED STALE: no new bar for 4 min", "body": "NinjaTrader's bar feed stopped (LE_BarFeed). Check NinjaTrader is connected."}),
    ("bot_down", "Bot stopped in trading hours", "engine/fast_alarm", "problem",
     {"key": "fast:bot_down:1798649000", "code": "bot_down", "cond": "bot_down",
      "title": "Bot stopped", "body": "The bot is not running (heartbeat 6 min old). Open the PC and press START BOT."}),
    ("bot_down_open", "Bot down WITH a trade open", "engine/hang_guard", "problem",
     {"key": "hang:bot_down:1798649000", "code": "bot_down", "title": "Bot down with a trade open",
      "body": "Zlarior 50K is in a trade and the bot is not managing it. Open NinjaTrader and check the stop is there."}),
    ("back_normal", "Back to normal", "engine/fast_alarm", "problem",
     {"key": "fast:back:bot_down:1798649400", "code": "bot_down", "cond": "bot_down", "back": True,
      "title": "Back to normal", "body": "The bot is running again."}),
    ("missed", "Missed trade (the model entered, the bot did not)", "engine/fill_audit", "problem",
     {"key": "missed:1798649000", "code": "missed", "title": "MISSED TRADE: LIT LONG 25,034",
      "body": "The model took a LONG at 25,034.25 the bot did not route (guards: clock)."}),
    ("dll_near", "Daily loss limit 70% used", "tools/pc_guard", "report",
     {"key": "guard:dll:zlarior50:2026-12-29", "kind": "room_low", "title": "Zlarior 50K: daily loss limit near (72%)",
      "body": "$720 lost today of the $1,000 daily loss limit. The bot sizes down; no hand trades today."}),
    ("dd_near", "Max drawdown 75% used", "tools/pc_guard", "report",
     {"key": "guard:dd:rapid:75", "kind": "room_low", "title": "Rapid: 75% of max drawdown used",
      "body": "$250 left of $1,000. One more bad day can end this account: trade small or not at all."}),
    ("quiet", "No trade for 5 days (7-day rule)", "tools/pc_guard", "report",
     {"key": "guard:quiet:rapid2:2026-12-29", "kind": "account_status", "title": "Rapid #2: no trade for 5 days",
      "body": "MFFU closes an account with no trade for 7 days. The keep-alive trades it on day 5-6 if nothing else does."}),
    ("payout_ready", "Payout can be requested", "engine/payout_autopilot", "bus",
     {"kind": "report", "key": "payout:atlas:2027-01-12", "notify_type": "account_status",
      "title": "REQUEST PAYOUT TODAY: ATLAS 25K funded $250",
      "body": "Balance $1,352 (MFFU shows profit as the balance). Open MFFU > Payouts > Request $250."}),
    ("goal_100", "Eval profit target reached", "tools/pc_guard", "report",
     {"key": "guard:goal:zlarior50:100", "kind": "account_status", "title": "Zlarior 50K: profit target reached ($3,000)",
      "body": "PASSED: MFFU checks the rules and moves it to funded."}),
    ("daily", "Daily recap at the close", "tools/pc_guard day_summary", "report",
     {"key": "guard:day:2026-12-29", "kind": "daily_summary", "title": "Day Tue Dec 29: +$672",
      "body": "Zlarior 50K +$450 · Zlarior 25K #2 +$225 · Rapid #2 -$3",
      "card": {"type": "day", "rows": [{"name": "Zlarior 50K", "today": 450.0, "trades": 1},
                                       {"name": "Zlarior 25K #2", "today": 225.0, "trades": 1},
                                       {"name": "Rapid #2", "today": -3.0, "trades": 1}], "total": 672.0, "trades": 3}}),
    ("daily_none", "Daily recap, no trade today", "tools/pc_guard day_summary", "report",
     {"key": "guard:day:2026-12-30", "kind": "daily_summary", "title": "Day Wed Dec 30: no trades",
      "body": "No trade today.", "card": {"type": "day", "rows": [], "total": 0.0, "trades": 0}}),
    ("weekly", "Friday week result", "tools/pc_guard weekly_report", "report",
     {"key": "guard:week:2026-12-28", "kind": "weekly_report", "title": "Week Dec 28-Jan 01: +$669",
      "body": "2 won, 1 lost.", "card": {"type": "week", "title": "WEEK DEC 28 - JAN 01", "total": 669.0, "wins": 2, "losses": 1,
                                          "rows": [{"name": "Zlarior 50K", "week": 450.0}, {"name": "Zlarior 25K #2", "week": 225.0},
                                                   {"name": "Rapid #2", "week": -3.0}]}}),
    ("update_failed", "Update rolled back", "engine/autoupdate", "bus",
     {"kind": "problem", "key": "auto:update:rollback:abc1234", "notify_type": "problems", "title": "Update rolled back",
      "body": "The new code crashed 3 times at start (engine/live.py ImportError); the PC is back on the old code. Nothing to do."}),
    ("post_update", "After an update: the checks", "engine/post_update_check", "post_update", None),
    ("tp_call", "Your call: take profit now?", "engine/tp_alert", "tp", None),
    ("setup_armed", "LIT setup armed (entry soon)", "engine/alerts_plus", "armed", None),
    ("setup_progress", "LIT setup getting closer (8/10)", "engine/setup_progress", "bus",
     {"kind": "setup", "key": "setup:lit:8:1798649000", "notify_type": "setup_progress", "title": "LIT 8/10: entry soon",
      "body": "LONG setup at 25,034: the bot is armed and enters by itself if price comes back."}),
    ("pc_silent", "PC silent (from the cloud)", "tools/pc_silent_check", "bus",
     {"kind": "pc_silent", "key": "pc_silent:1798649000", "since": 1798647800, "minutes": 20}),
    ("halt_open", "A trade open before a half-day halt", "engine/halfday_guard", "bus",
     {"kind": "problem", "key": "cond:halt_open:outside:2026-12-31:zlarior50", "notify_type": "problems", "dual": True,
      "title": "Zlarior 50K: trade still open 10 min before the 13:15 halt",
      "body": "Close it in NinjaTrader now (Flatten) or it is held through the halt."}),
    ("remote_reply", "Answer to the owner's own phone command", "engine/remote_ctl", "bus",
     {"kind": "remote", "key": "remote:pause:abc", "report": True, "title": "Pause set",
      "body": "No new entries until Tue 05 Jan 00:00 ET. The 7-day keep-alive still trades."}),
)

# the paper scalper's name never appears in a sample; the test checks the real output against this list too
HIDDEN = ("blitz",)


def _paused_file(d: str, on: bool) -> str:
    p = os.path.join(d, "entry_pause.json")
    if on:
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"until": PAUSE_UNTIL, "label": "Tue 05 Jan 00:00 ET", "set_t": T0 - 3600, "src": "phone",
                       "keepalive": True}, fh)
    return p


@contextlib.contextmanager
def _sandbox(paused: bool = False):
    """Temp state files, a recorder in place of Telegram, no network, the pause file (or none). Yields (tmp dir, sent list)."""
    from . import alert_bus as AB, notify as N, tg_simple as TS
    try:
        from . import entry_pause as EP
    except Exception:
        EP = None
    d = tempfile.mkdtemp(prefix="alert_samples_")
    sent = []
    saved = {"AB.STATE_PATH": AB.STATE_PATH, "TS.post": TS.post, "TS.edit": TS.edit, "TS._SLEEP": TS._SLEEP,
             "TS._arm_timer": TS._arm_timer, "TS.group_png": TS.group_png, "TS.summary_png": TS.summary_png,
             "N.INSTANT_PATH": getattr(N, "INSTANT_PATH", None), "N.LIVE_SNAP": N.LIVE_SNAP,
             "EP.PATH": getattr(EP, "PATH", None)}
    env = {k: os.environ.get(k) for k in ("LE_TG_SIMPLE", "LE_TG_PRETTY")}

    def post(cfg, text, png, silent):
        sent.append({"op": "send", "text": text})
        return f"telegram:{len(sent)}", "ok", False

    def edit(cfg, mid, text, png, is_photo):
        sent.append({"op": "edit", "text": text})
        return True

    try:
        AB.STATE_PATH = os.path.join(d, "alert_bus.json")
        TS.post, TS.edit, TS._SLEEP = post, edit, (lambda s: None)
        TS._arm_timer = lambda cfg, gid: None
        TS.group_png = lambda *a, **k: None
        TS.summary_png = lambda *a, **k: None
        N.INSTANT_PATH = os.path.join(d, "instant.json")
        N.LIVE_SNAP = os.path.join(d, "no_live.json")
        if EP is not None:
            EP.PATH = _paused_file(d, paused)
        os.environ["LE_TG_SIMPLE"] = "1"
        os.environ["LE_TG_PRETTY"] = "1"
        yield d, sent
    finally:
        AB.STATE_PATH = saved["AB.STATE_PATH"]
        TS.post, TS.edit, TS._SLEEP = saved["TS.post"], saved["TS.edit"], saved["TS._SLEEP"]
        TS._arm_timer, TS.group_png, TS.summary_png = saved["TS._arm_timer"], saved["TS.group_png"], saved["TS.summary_png"]
        if saved["N.INSTANT_PATH"] is not None:
            N.INSTANT_PATH = saved["N.INSTANT_PATH"]
        N.LIVE_SNAP = saved["N.LIVE_SNAP"]
        if EP is not None and saved["EP.PATH"] is not None:
            EP.PATH = saved["EP.PATH"]
        for k, v in env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def _event(via: str, p):
    """The bus event the real code makes of this sample (None = this route never reaches the bus)."""
    from . import alert_bus as AB, notify as N
    if via == "trade":
        return AB.from_trade(dict(p), "entry" if p.get("kind") == "fill" else "exit")
    if via == "problem":
        msg = N.problem_message(dict(p), now=T0)
        return AB.from_problem(dict(p), msg)
    if via == "report":
        return AB.from_report(dict(p))
    if via == "bus":
        return dict(p)
    return None


def _special(sid: str, via: str):
    """Messages that do not ride the bus's event shape: the post-update check, the LIT 'setup armed' app notice."""
    if via == "post_update":
        from . import post_update_check as PU
        rows = [PU.row("modules", PU.OK, "all import"), PU.row("tasks", PU.FIX, "the 15-minute report task is off", "ALERTS_SETUP.bat")]
        t, b = PU.phone_text(PU.summarize(rows, 4.0), sha="abc1234")
        return {"title": t, "body": b}
    if via == "tp":
        from . import tp_alert as TP
        return {"title": TP.message("Zlarior 50K", 1, 2.6, 330.0, 25090.5), "body": "", "ev": {"kind": "tp_alert", "key": "tpa:x"}}
    if via == "armed":
        from . import alerts_plus as AP
        s = {"arm_t": int(T0) - 60, "dir": 1, "limit": 25034.25, "stop": 25012.0, "target": 25090.5, "valid": int(T0) + 1500}
        try:
            from . import alert_bus as AB
            if hasattr(AB, "pause_rec") and AB.pause_rec(T0):
                return {"title": "", "body": "", "dropped": True}      # engine/alerts_plus.pc_setup_tick: track only while paused
        except Exception:
            pass
        p = AP.armed_payload("PC", s, "limit", T0, (4, 178.0))
        p = AP.apply_level(p, {}) if hasattr(AP, "apply_level") else p
        if p is None:
            return {"title": "", "body": "", "dropped": True}
        try:
            from . import push
            if hasattr(push, "app_payload") and not push.pc_app_ok(p):
                return {"title": p.get("title"), "body": p.get("body"), "dropped": True}
        except Exception:
            pass
        return {"title": p.get("title"), "body": p.get("body")}
    return None


def render(paused: bool = False) -> list:
    """[{id, what, by, route, telegram: [texts], phone: text, dropped}] for every sample. Never sends anything."""
    from . import alert_bus as AB, tg_simple as TS
    out = []
    with _sandbox(paused) as (d, sent):
        cfg = {"telegram": {"token": "0:sample", "chat": "1"}}
        for sid, what, by, via, p in SAMPLES:
            row = {"id": sid, "what": what, "by": by, "route": "", "telegram": [], "phone": "", "dropped": False}
            sp = _special(sid, via)
            if sp is not None:
                row.update(route="app / ntfy" if not sp.get("dropped") else "not sent",
                           phone="" if sp.get("dropped") else _phone(sp.get("ev") or {}, sp.get("title", ""), sp.get("body", "")),
                           dropped=bool(sp.get("dropped")))
                out.append(row)
                continue
            ev = _event(via, p)
            try:
                gate = AB.pause_gate(ev) if hasattr(AB, "pause_gate") else None
            except Exception:
                gate = None
            if gate == "drop":
                row.update(route="dropped (trading paused)", dropped=True)
                out.append(row)
                continue
            way = AB.route(ev)
            row["route"] = way
            title, body = AB.text(ev)
            ph = _phone(ev, title, body)
            if hasattr(AB, "finish"):
                t2, _e, b2 = ph.partition("\n")
                t2, b2 = AB.finish(ev, t2, b2, T0)
                ph = f"{t2}\n{b2}".strip() if b2 else t2
            held = via == "problem" and p.get("dup_of")
            n0 = len(sent)
            if way == "chat" and not held:          # with Telegram set up, the bus already kept a dup_of copy off (notify.instant_problem)
                k = TS.kind(ev)
                try:
                    TS.telegram(k, cfg, ev, ph, "", True)
                except Exception as e:  # noqa: BLE001
                    sent.append({"op": "error", "text": f"(error {e.__class__.__name__})"})
                if k == "exit":
                    with contextlib.suppress(Exception):
                        TS.flush_overdue(cfg, now=time.time() + 10 ** 6)
            row["telegram"] = [("(edits the entry) " if s["op"] == "edit" else "") + s["text"] for s in sent[n0:]]
            if way != "chat":
                row["telegram"] = []
                row["tg_note"] = "not on Telegram (" + ("phone apps" if way == "phone" else "dashboard Updates") + " instead)"
            # without Telegram (the owner's phone today): ntfy + the Olympus app get it (engine/notify instant_* / send_critical)
            if via == "trade":
                from . import notify as N
                m = N.entry_message(dict(p), now=T0) if p.get("kind") == "fill" else N.exit_message(dict(p), now=T0, ctx={})
                row["phone"] = f"{m['title']}\n{m['body']}".strip() if m.get("body") else m["title"]
            elif held:
                from . import notify as N
                row["phone"] = "(held: its trade alert carries it, one message)" if hasattr(N, "_dup_later") else ph
                row["dropped"] = hasattr(N, "_dup_later")
            else:
                row["phone"] = ph
            out.append(row)
    return out


def _phone(ev, title, body) -> str:
    """The one sentence ntfy / the Olympus app show (engine/msg_style, what alert_bus.deliver sends)."""
    try:
        from . import msg_style
        t, b = msg_style.lines(ev or {"kind": "problem"}, title, body)
        return f"{t}\n{b}".strip() if b else str(t)
    except Exception:
        return f"{title}\n{body}".strip()


def markdown(rows: list, head: str) -> str:
    out = [head, ""]
    for r in rows:
        out.append(f"### {r['id']}: {r['what']}")
        out.append(f"*built by* `{r['by']}` · *route* {r['route'] or '-'}")
        if r.get("dropped"):
            out.append("- **not sent**")
        for t in r["telegram"]:
            out.append("- Telegram (when set up): `" + t.replace("\n", " ⏎ ") + "`")
        if r.get("tg_note"):
            out.append(f"- Telegram (when set up): {r['tg_note']}")
        if r["phone"]:
            out.append("- Phone without Telegram (ntfy + Olympus app): `" + r["phone"].replace("\n", " ⏎ ") + "`")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    paused = "--paused" in a
    rows = render(paused)
    if "--md" in a:
        print(markdown(rows, f"# Phone messages ({'trading paused, keep-alive on' if paused else 'trading on'})"))
    else:
        for r in rows:
            print(f"[{r['id']}] {r['route']}" + (" NOT SENT" if r.get("dropped") else ""))
            for t in r["telegram"]:
                print("  TG   ", t.replace("\n", " | "))
            if r.get("tg_note"):
                print("  TG    -", r["tg_note"])
            if r["phone"]:
                print("  PHONE", r["phone"].replace("\n", " | "))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
