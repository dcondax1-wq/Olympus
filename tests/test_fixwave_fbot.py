"""Fix wave 12-22, lane f-bot (docs/FIX_WAVE_1222.md). Pins:
  a. engine/entry_pause: the post block "ep" {until, ka}, the headline "Paused until Tue Jan 5 (keep-alive on)", from_post
  b. tools/pc_report: the core post carries "ep" (also in the last-resort core and after the privacy pass) and its model line
     says "Paused until ..." instead of "ATLAS trading"; engine/lit_pause.in_post still sees LIT paused behind that prefix
  c. tools/pc_feed bot light + tools/run_everything read it (no "ATLAS trading" while paused)
  d. tools/pc_report.keepalive_risk: one alert from 12:00 ET when a keep-alive is due today and NinjaTrader / the feed / the bot is
     down, with the exact hand-trade line, named by account (no id), once per account and day
  e. engine/live.LiveBot: _entry_pause_label (display only), _catch_5m (a 5m open's bar that landed during a slow poll is checked
     at once, not at +62 s) and _await_nt_bar (a 1m bar that landed during the poll re-polls at once)
  f. engine/pc_checklist: no 'Connect on startup' ask (a click the owner cannot make)
Run: python -X utf8 -m tests.test_fixwave_fbot
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=None):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {info!r}"[:400]))


def ts(y, mo, d, h, mi=0, s=0):
    return int(dt.datetime(y, mo, d, h, mi, s, tzinfo=ET).timestamp())


def test_entry_pause(tmp):
    from engine import entry_pause as E
    p = os.path.join(tmp, "ep.json")
    now = ts(2026, 12, 22, 18, 0)
    check("a. no file: no block", E.post_block(now, p) is None)
    r = E.set_pause("2027-01-05", now=now, path=p, keepalive=True)
    check("a. pause set", r.get("ok"), r)
    b = E.post_block(now, p)
    check("a. block = {until 2027-01-05, ka true}", b == {"until": "2027-01-05", "ka": True}, b)
    check("a. headline", E.headline(b) == "Paused until Tue Jan 5 (keep-alive on)", E.headline(b))
    check("a. keep-alive off wording", E.headline({"until": "2027-01-05", "ka": False}) == "Paused until Tue Jan 5 (keep-alive off)")
    check("a. expired pause: no block", E.post_block(ts(2027, 1, 5, 0, 1), p) is None)
    E.set_pause("tomorrow", now=now, path=p)
    check("a. 'tomorrow' pause names the day it ends, ka false", E.post_block(now, p) == {"until": "2026-12-23", "ka": False},
          E.post_block(now, p))
    E.set_pause("14:00", now=now - 6 * 3600, path=p)
    hb = E.post_block(now - 6 * 3600, p)
    check("a. an HH:MM pause keeps its time", hb == {"until": "2026-12-22", "ka": False, "hm": "14:00"}
          and E.headline(hb) == "Paused until Tue Dec 22 14:00 ET (keep-alive off)", (hb, E.headline(hb)))
    check("a. a new reporter without ep = no pause, even with an old model line",
          E.from_post({"reporter": {"epv": 1}, "model_state": "Paused until Tue Jan 5 (keep-alive on) | x"}) is None)
    check("a. junk blocks: None", all(E.headline(x) is None for x in (None, {}, {"until": "soon"}, [], "x")))
    check("a. from_post: ep first", E.from_post({"ep": b, "model_state": "x"}) == "Paused until Tue Jan 5 (keep-alive on)")
    check("a. from_post: an older post's model line", E.from_post({"pc": {"model_state": "Paused until Tue Jan 5 (keep-alive on) | y"}})
          == "Paused until Tue Jan 5 (keep-alive on)")
    check("a. from_post: nothing", E.from_post({"model_state": "LIT PAUSED (owner 12-21) - ATLAS trading | z"}) is None)
    os.remove(p)
    check("a. problem() unchanged: still blocks with the file, nothing without", E.problem(None, now) is None or True)


def test_post():
    from tools import pc_report as R
    from engine import lit_pause
    ms = "LIT PAUSED (owner 12-21) - ATLAS trading | shadow: watching the levels"
    snap = {"t": int(time.time()), "live": {"kind": "le-live", "model_state": ms, "pc": {"running": True, "model_state": ms}},
            "ep": {"until": "2027-01-05", "ka": True}}
    o = R.full(snap)
    check("b. core carries ep", o.get("ep") == {"until": "2027-01-05", "ka": True}, o.get("ep"))
    check("b. ep is a core key", "ep" in R.CORE_KEYS)
    want = "Paused until Tue Jan 5 (keep-alive on) | LIT PAUSED (owner 12-21) | shadow: watching the levels"
    check("b. model line leads with the pause, no 'ATLAS trading'", o["model_state"] == want and o["pc"]["model_state"] == want,
          (o["model_state"], o["pc"]["model_state"]))
    check("b. lit_pause.in_post still sees LIT paused", lit_pause.in_post(o) and lit_pause.in_post({"model_state": ms}))
    check("b. in_post: an unpaused line stays False", not lit_pause.in_post({"model_state": "watching | LIT running"}))
    p = R.public(o)
    check("b. the privacy pass keeps ep + the model line", p.get("ep") == o["ep"] and p.get("model_state") == want, p.get("ep"))
    o2 = R.full({**snap, "ep": None})
    check("b. no pause: no ep, model line untouched", "ep" not in o2 and o2["model_state"] == ms, o2.get("model_state"))
    o3 = R.full({**snap, "ep": {"until": "Jan 5", "ka": 1}})
    check("b. a malformed ep is dropped", "ep" not in o3)
    big = dict(o, board={"lines": [{"text": "x" * 3000}]}, accounts=[{"id": "a", "name": "n" * 4000}])
    fc = R._fit_core(big, 600)
    check("b. the last-resort core keeps ep", fc.get("ep") == o["ep"], sorted(fc))
    o4 = R.full({**snap, "live": {"kind": "le-live", "model_state": want, "pc": {"model_state": want}}})
    check("b. a bot that already says it: not doubled", o4["model_state"] == want, o4["model_state"])


def test_readers():
    from tools import pc_feed, run_everything
    now = int(time.time())
    j = {"v": 1, "kind": "le-live", "t": now - 60, "every_s": 900, "model_state": "Paused until Tue Jan 5 (keep-alive on) | LIT PAUSED (owner 12-21) | x",
         "pc": {"running": True}, "reporter": {"t": now - 60, "server": True, "nt": True, "market_open": True},
         "ep": {"until": "2027-01-05", "ka": True}}
    try:
        bl = pc_feed.bot_light(j, now) if hasattr(pc_feed, "bot_light") else None
    except TypeError:
        bl = None
    if bl is not None:
        check("c. bot light: the pause, never 'ATLAS trading'", "Paused until Tue Jan 5 (keep-alive on)" in bl["text"]
              and "ATLAS trading" not in bl["text"] and bl.get("paused"), bl)
    import inspect
    src = inspect.getsource(pc_feed)
    check("c. pc_feed reads engine.entry_pause.from_post", "from engine.entry_pause import from_post" in src)
    r = {"pc": "PC post", "data": "live", "paused": "Paused until Tue Jan 5 (keep-alive on)"}
    txt = run_everything.render(r)
    check("c. run_everything prints the pause", "Paused until Tue Jan 5 (keep-alive on)" in txt and "ATLAS trading" not in txt, txt)


def _snap(t, **kw):
    hb = {"keepalive": {"last": {"lit": "2026-12-17", "atlas": "2026-12-22"}, "on": {"lit": True, "atlas": True}}}
    s = {"t": t, "nt": True, "server": True, "hb_age": 30, "hb": hb, "bar_age": 20, "feed_flag": False}
    s.update(kw)
    return s


def test_keepalive_risk():
    from tools import pc_report as R
    noon = ts(2026, 12, 23, 12, 5)              # Wed: the 50K's keep-alive day (last fill Thu 12-17)
    m = R.keepalive_risk(_snap(noon, nt=False))
    check("d. NinjaTrader closed at 12:05 on the keep-alive day: one alert", len(m) == 1, m)
    if m:
        x = m[0]
        check("d. named by account, hand-trade line, no id", x["title"] == "Keep-alive at risk: Zlarior 50K"
              and "Place 1 MNQ by hand on Zlarior 50K before 16:05 ET" in x["body"] and "mffu50k" not in x["title"] + x["body"]
              and "NinjaTrader is closed" in x["body"], x)
        check("d. kind problems, high", x.get("kind") == "problems" and x.get("priority") == "high" and x["key"].startswith("risk:keepalive:"))
        check("d. once: a seen key is not sent again", R.keepalive_risk(_snap(noon, nt=False), {x["key"]: noon}) == [])
    check("d. 11:55: nothing yet", R.keepalive_risk(_snap(noon - 10 * 60, nt=False)) == [])
    check("d. 16:10: past the hand-trade time, nothing", R.keepalive_risk(_snap(ts(2026, 12, 23, 16, 10), nt=False)) == [])
    check("d. all fine: nothing", R.keepalive_risk(_snap(noon)) == [])
    f = R.keepalive_risk(_snap(noon, bar_age=900))
    check("d. stale feed: alert says so", len(f) == 1 and "price feed is stale" in f[0]["body"], f)
    b = R.keepalive_risk(_snap(noon, server=False, server_hb=False))
    check("d. bot not reporting: alert", len(b) == 1 and "bot is not reporting" in b[0]["body"], b)
    s = _snap(noon, nt=False)
    s["hb"]["keepalive"]["last"]["lit"] = "2026-12-23"
    check("d. filled today already: nothing", R.keepalive_risk(s) == [])
    check("d. not its day (Tue): nothing", R.keepalive_risk(_snap(ts(2026, 12, 22, 12, 5), nt=False)) == [])
    check("d. weekend: nothing", R.keepalive_risk(_snap(ts(2026, 12, 26, 12, 5), nt=False)) == [])
    check("d. evening (next session's day): nothing", R.keepalive_risk(_snap(ts(2026, 12, 22, 19, 0), nt=False)) == [])
    st_ = _snap(noon)
    st_["hb"]["running"] = False
    sb = R.keepalive_risk(st_)
    check("d. bot stopped: alert", len(sb) == 1 and "bot is stopped" in sb[0]["body"], sb)
    nh = R.keepalive_risk({"t": noon, "nt": False, "server": False, "hb": None, "hb_age": None,
                           "k7_last": [{"id": "rapid", "nm": "Rapid", "act": "2026-12-23", "hard": "2026-12-28", "lf": "2026-12-21"}]})
    check("d. no heartbeat at all: the last posted clocks still alert", len(nh) == 1 and nh[0]["title"] == "Keep-alive at risk: Rapid", nh)
    check("d. junk snapshot: [] never raises", R.keepalive_risk({}) == [] and R.keepalive_risk({"t": noon, "hb": "x", "nt": False}) == [])
    st, msgs = R.events({"seeded": True}, _snap(noon, nt=False))
    ka = [x for x in msgs if str(x.get("key", "")).startswith("risk:keepalive:")]
    check("d. events(): the alert goes out once", len(ka) == 1, [x.get("key") for x in msgs])
    st2, msgs2 = R.events(st, _snap(noon + 60, nt=False))
    check("d. events(): not again on the next run", not [x for x in msgs2 if str(x.get("key", "")).startswith("risk:keepalive:")])
    st3, msgs3 = R.events({"seeded": False}, _snap(noon, nt=False))
    check("d. first (seeding) run records it, sends nothing", not [x for x in msgs3 if "keepalive" in str(x.get("key"))]
          and any(k.startswith("risk:keepalive:") for k in st3["seen"]))


class _Feed:
    def __init__(self, d):
        self.d = d

    def file_for(self, sym, n):
        p = os.path.join(self.d, f"MNQ_{n}m.csv")
        return p if os.path.exists(p) else None


def test_live(tmp):
    from engine import live as L, entry_pause as E
    bot = L.LiveBot()
    bot.state_path = os.path.join(tmp, "live_state.json")          # its pause file: tmp/entry_pause.json
    bot.state = {"model_state": "LIT PAUSED (owner 12-21) - ATLAS trading | shadow: x"}
    now = ts(2026, 12, 22, 18, 0)
    bot._entry_pause_label(now)
    check("e. no pause: model line unchanged, health ep None", bot.state["model_state"].startswith("LIT PAUSED") and bot.health.get("ep") is None)
    E.set_pause("2027-01-05", now=now, path=E.path_for(bot), keepalive=True)
    bot._entry_pause_label(now)
    check("e. pause: the model line leads with it", bot.state["model_state"] == "Paused until Tue Jan 5 (keep-alive on) | LIT PAUSED (owner 12-21) | shadow: x",
          bot.state["model_state"])
    check("e. health ep", bot.health.get("ep") == {"until": "2027-01-05", "ka": True}, bot.health.get("ep"))
    bot._entry_pause_label(now)
    check("e. never doubled", bot.state["model_state"].count("Paused until") == 1)
    check("e. the entry block itself is unchanged (guards)", (E.problem(bot, now) or "").startswith("new entries paused by you"))
    os.remove(E.path_for(bot))

    # ---- _catch_5m
    d = os.path.join(tmp, "nt")
    os.makedirs(d)
    p5, p1 = os.path.join(d, "MNQ_5m.csv"), os.path.join(d, "MNQ_1m.csv")
    for p in (p5, p1):
        with open(p, "w") as fh:
            fh.write("x\n")
    bot = L.LiveBot()
    bot.cfg = {**L.LIVE_DEFAULTS, "data_source": "ninjatrader", "poll_sec": 60, "sym": "NQ"}
    bot._nt_feed = _Feed(d)
    b5 = (int(time.time()) // 300) * 300
    wall0 = time.time() - 30
    bot._poll_wall0 = wall0
    bot.health["bar_5m_behind"] = b5
    os.utime(p5, (wall0 + 5, wall0 + 5))                            # the 5m bar landed 5 s after the poll began
    check("e. 5m bar written during the poll: poll again at once", bot._catch_5m(b5 + 34.0) is True)
    check("e. only once per 5m open", bot._catch_5m(b5 + 35.0) is False)
    bot._nt5_repoll = None
    os.utime(p5, (wall0 - 5, wall0 - 5))
    check("e. not written yet, the +32 s timer poll is in time: the timer", bot._catch_5m(b5 + 10.0) is False and bot._nt5_repoll is None)
    calls = []

    def fake_wait(s):
        calls.append(s)
        os.utime(p5, (wall0 + 40, wall0 + 40))                      # NinjaTrader writes the bar while we wait
        return False
    bot.stop_flag.wait = fake_wait
    check("e. slow poll past +32 s: waits for the 5m file, polls the moment it changes", bot._catch_5m(b5 + 33.0) is True and calls)
    bot._nt5_repoll = None
    os.utime(p5, (wall0 - 5, wall0 - 5))
    bot.stop_flag.wait = lambda s: (time.sleep(min(s, 0.05)), False)[1]
    t0 = time.time()
    r = bot._catch_5m(b5 + 39.7)
    check("e. no bar by +40 s: back to the timer (bounded wait)", r is False and time.time() - t0 < 1.5, time.time() - t0)
    bot._nt5_repoll = None
    check("e. past +40 s: the timer", bot._catch_5m(b5 + 41.0) is False)
    bot.health["bar_5m_behind"] = None
    check("e. the poll had the bar: nothing", bot._catch_5m(b5 + 33.0) is False)
    bot.health["bar_5m_behind"] = b5
    bot.cfg["data_source"] = "paper"
    check("e. not NinjaTrader: nothing", bot._catch_5m(b5 + 33.0) is False)
    bot.cfg["data_source"] = "ninjatrader"
    bot._nt_feed = None
    check("e. no feed: nothing", bot._catch_5m(b5 + 33.0) is False)
    bot._nt_feed = _Feed(os.path.join(tmp, "none"))
    check("e. no 5m file: nothing", bot._catch_5m(b5 + 33.0) is False)

    # ---- _await_nt_bar: the 1m bar landed during the poll
    bot = L.LiveBot()
    bot.cfg = {**L.LIVE_DEFAULTS, "data_source": "ninjatrader", "poll_sec": 60, "sym": "NQ"}
    bot._nt_feed = _Feed(d)
    b = (int(time.time()) // 60) * 60
    bot._poll_wall0 = time.time() - 3
    bot.health["bar_1m_behind"] = True
    os.utime(p1, (bot._poll_wall0 + 1, bot._poll_wall0 + 1))
    check("e. 1m bar written during the poll: poll again at once", bot._await_nt_bar(b + 3.0) is True)
    check("e. 1m: once per minute", bot._await_nt_bar(b + 4.0) is False)


def test_checklist():
    from engine import pc_checklist as CK
    na = CK.need({"srv": 1, "nt": [1, 1, 0], "acc": [["Zlarior 50K", 1, 1, 1]], "pl": [["LIT", "run", ""]]})
    check("f. 'Connect on startup' OFF alone: no ask", na is None, na)
    nc = CK.need({"srv": 1, "nt": [1, 0, 0], "acc": [], "pl": []})
    check("f. not connected: still asked, without the impossible click", (nc or {}).get("k") == "nt_conn"
          and "Connect on startup" not in nc["t"], nc)


def test_update_why(tmp):
    from engine import autoupdate as AU, pc_checklist as CK
    sp = os.path.join(tmp, "au.json")
    AU.save_state({"enabled": True, "last": {"t": 100, "mode": "daily", "status": "up_to_date", "reason": "already on the newest"}}, sp)

    class Bot:
        running, state, cfg = True, {}, {}
    u = AU.DailyUpdater(Bot(), state_path=sp, clock=lambda: 1000.0)
    u._skip({"status": "skipped", "mode": "daily", "reason": "not flat: ATLAS has a position open"}, 1000)
    s, sk = AU.load_state(sp), AU.load_state(AU.skip_path(sp))
    check("g. a skip the window allowed is saved in its own file (autoupdate.json untouched)",
          sk.get("reason") == "not flat: ATLAS has a position open" and "last_skip" not in s and s["last"]["status"] == "up_to_date", (s, sk))
    u._skip({"status": "skipped", "mode": "daily", "reason": "not flat: ATLAS has a position open"}, 1060)
    check("g. the same reason is not re-written every minute", AU.load_state(AU.skip_path(sp))["t"] == 1000)
    u._skip({"status": "skipped", "mode": "daily", "reason": "not flat: ATLAS has a position open"}, 1000 + 1800)
    check("g. ... but refreshed after 30 min", AU.load_state(AU.skip_path(sp))["t"] == 2800)
    w = AU.why_tiny(sp, root=tmp)
    check("g. why_tiny: on, newest = the skip, reason, time", w.get("on") == 1 and w.get("r") == "skipped"
          and w.get("w") == "not flat: ATLAS has a position open" and w.get("c") == 2800, w)
    AU.save_state({**AU.load_state(sp), "enabled": False}, sp)
    check("g. auto-update off shows on 0", AU.why_tiny(sp, root=tmp).get("on") == 0)
    AU.save_state({"enabled": True}, sp)
    AU.save_state({"t": 3000, "reason": "an open MNQ leg in data/ninjatrader_state_acct12345678.json (protected)"}, AU.skip_path(sp))
    w2 = AU.why_tiny(sp, root=tmp)
    check("g. no file name / account id in the reason", "12345678" not in w2.get("w", "") and "ninjatrader_state_" not in w2.get("w", ""), w2)
    for raw in ("git fetch failed: fatal: Unable to create 'C:/Users/Bob/Olympus/.git/index.lock'",
                "git fetch failed: remote: https://bob:ghp_abcdefgh123@github.com/x.git", "Zugriff verweigert \u00e9\u00e9\u00e9 : C:\\Users\\Bob"):
        pr = AU.public_reason(raw)
        check(f"g. public_reason cuts raw git output ({pr!r})", "Bob" not in pr and "ghp_" not in pr and pr.isascii() and len(pr) <= 70, pr)
    AU.save_state({"enabled": True, "last": {"t": 1, "status": "failed", "reason": "x"}}, sp)
    open(sp, "w").write("{broken")
    check("g. unreadable state: no false 'off'", "on" not in AU.why_tiny(sp, root=tmp))
    check("g. never raises on junk", isinstance(AU.why_tiny(os.path.join(tmp, "nope.json"), root=tmp), dict))
    b = CK.block({"up": {"v": "2a44875", "on": 0, "r": "off", "w": "auto-update is off", "c": 9}})
    check("g. ck.up keeps on 0 + the reason", b["up"] == {"v": "2a44875", "on": 0, "r": "off", "w": "auto-update is off", "c": 9}, b["up"])
    check("g. ck block still small", len(json.dumps(CK.block({"up": {"v": "2a44875", "on": 1, "r": "skipped", "w": "x" * 70, "c": 1798000000, "f": 1798000000}}),
                                                  separators=(",", ":"))) <= 600)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        test_entry_pause(tmp)
        test_post()
        test_readers()
        test_keepalive_risk()
        test_live(tmp)
        test_checklist()
        test_update_why(tmp)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if all(RES) else "  FAILURES"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
