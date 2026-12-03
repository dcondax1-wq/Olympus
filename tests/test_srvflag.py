"""f1-srvflag (2026-12-02 22:00 ET): the phone said "Bot server is down: double-click tools/bat/BOTS_BACK.bat" while the bot ran (pc.running,
heartbeat 0 s old, TRADING, every account armed). Why: a 60-s tick during the 21:56 restart posted the ext with ck.srv 0; the next
run's core (server answering) went WITHOUT the ext (off-hours the ext's news waits 60 min), so the stale "need: server" stayed up.
  a. server_up: a slow / refused ping is retried and the bare /api/health/alive counts; a really dead server is still down
  b. the heartbeat's truth: probe failed but the bot's own fresh heartbeat says running -> ck.srv 1, sp 0, need "probe" (soft words),
     no "bot_down"; a stale heartbeat + a dead probe is still "Bot server is down"
  c. a change of the checklist's need / srv sends the ext at once with the next core (no 60-min stale "need: server")
    python -X utf8 -m tests.test_srvflag      # fakes only: no network, no bot
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import pc_checklist as CK  # noqa: E402
from tools import pc_feed  # noqa: E402
from tools import pc_report as R  # noqa: E402

RES = []
ET = ZoneInfo("America/New_York")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   -> {info!r}"[:600]))


class Fake:
    """ntfy + the bot's local pages. up: 'all' | 'none' | 'alive' (ping fails, alive answers) | 'second' (the 1st ping fails)."""

    def __init__(self, up="all", ping_status=0):
        self.up, self.ping_status, self.calls = up, ping_status, []

    def __call__(self, method, url, body=None, headers=None, timeout=15):
        self.calls.append((method, url, body))
        if url.startswith("http://127.0.0.1"):
            pings = sum(1 for c in self.calls if c[1].endswith("/api/health/ping"))
            if url.endswith("/api/health/ping"):
                if self.up == "all" or (self.up == "second" and pings >= 2):
                    return 200, '{"ok": true}'
                return self.ping_status, "timeout"
            if url.endswith("/api/health/alive"):
                return (200, '{"ok": true}') if self.up in ("all", "alive") else (0, "URLError")
            return (200, "{}") if self.up == "all" else (0, "URLError")
        if url.endswith("/v1/account"):
            return 200, json.dumps({"stats": {"messages": 10, "messages_remaining": 240}, "limits": {"messages": 250}})
        return 200, "{}"

    def posts(self):
        return [json.loads(c[2]) for c in self.calls if c[0] == "POST"]


def probe_tests():
    R.SERVER_RETRY_SLEEP_S = 0
    check("a. a server that answers is up", R.server_up(8766, Fake("all")))
    check("a. the first ping timed out (busy), the retry answers: up", R.server_up(8766, Fake("second")))
    check("a. ping refused (401 after an update) but /api/health/alive answers: up", R.server_up(8766, Fake("alive", 401)))
    check("a. ping timed out but /api/health/alive answers: up", R.server_up(8766, Fake("alive", 0)))
    check("a. nothing answers: down", not R.server_up(8766, Fake("none")))


def et(y, mo, d, h, mi) -> int:
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def _env(tmp):
    return {"OLYMPUS_HOME": os.path.join(tmp, "home"), "LE_PR_T_NT": "1", "LE_PR_T_MARKET": "1", "LE_STATUS_SIGN": "0"}


def _beat(root, hb):
    with open(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), "w") as fh:
        json.dump(hb, fh)


def hb_tests():
    R.SERVER_RETRY_SLEEP_S = 0
    tmp = tempfile.mkdtemp(prefix="srvflag_")
    env = _env(tmp)
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        root = os.path.join(tmp, "root")
        os.makedirs(os.path.join(root, "logs", "pc_hb"))
        now = et(2026, 12, 2, 22, 0)
        hb = {"t": now - 2, "running": True, "adapter": "ninjatrader", "every_s": 60,
              "health": {"account": {"name": "Sim101", "adapter": "ninjatrader", "armed": True, "enabled": True, "label": "SIM"}}}
        _beat(root, hb)
        snap = R.gather(now, root=root, http=Fake("none"), feed_problem=lambda: None)
        out = R.full(snap)
        ck = out.get("ck") or {}
        check("b. probe failed, fresh heartbeat says running: ck.srv 1 (the bot is not reported down)", ck.get("srv") == 1, ck)
        check("b. ... ck.sp 0 says the local page did not answer", ck.get("sp") == 0, ck)
        nd = ck.get("need") or {}
        check("b. ... the need line is the soft one: 'the bot itself is running', never BOTS_BACK",
              nd.get("k") != "server" and "BOTS_BACK" not in str(nd.get("t")) and
              (nd.get("k") != "probe" or "the bot itself is running" in str(nd.get("t"))), nd)
        check("b. ... no bot_down condition, the verdict is not DOWN", "bot_down" not in R.conditions(snap)
              and (out.get("pc_verdict") or {}).get("code") != "DOWN", (R.conditions(snap), out.get("pc_verdict")))
        nd2 = CK.need({"srv": 1, "sp": 0, "nt": [1, 1, 1], "acc": [["Zlarior 50K", 1, 1, 1]], "pl": [["LIT", "run", ""]]})
        check("b. need(): srv 1 + sp 0 and nothing else open -> 'probe', in plain words", nd2 and nd2["k"] == "probe"
              and "the bot itself is running" in nd2["t"], nd2)
        nd3 = CK.need({"srv": 1, "sp": 0, "nt": [0, None, None], "acc": [], "pl": []})
        check("b. need(): a real problem (NinjaTrader closed) still wins over the probe note", nd3 and nd3["k"] == "nt", nd3)
        # really down: the heartbeat is 20 minutes old and nothing answers
        _beat(root, {**hb, "t": now - 1200})
        snap = R.gather(now, root=root, http=Fake("none"), feed_problem=lambda: None)
        out = R.full(snap)
        ck = out.get("ck") or {}
        check("b. a really dead server (stale heartbeat, no answer): srv 0 + 'Bot server is down'",
              ck.get("srv") == 0 and (ck.get("need") or {}).get("k") == "server" and "bot_down" in R.conditions(snap), ck)
        # bot stopped (running false) + dead probe: the heartbeat does not vouch for the server
        _beat(root, {**hb, "running": False})
        snap = R.gather(now, root=root, http=Fake("none"), feed_problem=lambda: None)
        check("b. a heartbeat with running false never vouches for a dead probe", not snap.get("server_hb")
              and (R.full(snap).get("ck") or {}).get("srv") == 0, snap.get("server_hb"))
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(tmp, ignore_errors=True)


def stale_ext_tests():
    """The 22:00 replay: a tick during the restart posts core + ext with srv 0; 56 s later the full run sees the server back."""
    R.SERVER_RETRY_SLEEP_S = 0
    tmp = tempfile.mkdtemp(prefix="srvflag2_")
    env = _env(tmp)
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        root, work = os.path.join(tmp, "root"), os.path.join(tmp, "work")
        os.makedirs(os.path.join(root, "logs", "pc_hb"))
        now = et(2026, 12, 2, 22, 0)             # Wednesday 22:00 ET: "off" hours (ext news waits 60 min)
        hb = {"t": now - 1000, "running": True, "adapter": "ninjatrader", "every_s": 60,
              "health": {"account": {"name": "Sim101", "adapter": "ninjatrader", "armed": True, "enabled": True, "label": "SIM"}}}
        _beat(root, hb)                          # the restart: the heartbeat is old and nothing answers
        h1 = Fake("none")
        R.run_once(work=work, http=h1, root=root, now=now, feed_problem=lambda: None, say=lambda *_: None, app_push=R._NO_BUS)
        _beat(root, {**hb, "t": now + 55})       # 56 s later the server is back
        h2 = Fake("all")
        R.run_once(work=work, http=h2, root=root, now=now + 56, feed_problem=lambda: None, say=lambda *_: None, app_push=R._NO_BUS)
        msgs = [{"message": json.dumps(p), "time": now + i} for i, p in enumerate(h1.posts() + h2.posts())]
        lite = pc_feed.pick(msgs) or {}
        ck = lite.get("ck") or {}
        check("c. the first run posted ck.srv 0 (the restart moment)",
              any((((p.get("x") or {}).get("ck") or {}).get("srv") == 0) for p in h1.posts()), [p.get("kind") for p in h1.posts()])
        check("c. 56 s later the server answers: the merged status no longer says 'Bot server is down'",
              (ck.get("need") or {}).get("k") != "server" and ck.get("srv") == 1, (ck, [p.get("kind") for p in h2.posts()]))
        check("c. ext_due: a changed checklist need goes at once (not 60 min later)",
              R.ext_due({"ext_t": now - 56, "ext_h": "a", "ck_s": "0|server"}, "b", now, "1|"), "")
        check("c. ext_due: same need, news 1 min old: still waits (budget kept)",
              not R.ext_due({"ext_t": now - 56, "ext_h": "a", "ck_s": "1|"}, "b", now, "1|"), "")
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(tmp, ignore_errors=True)


def rt_tests():
    """red team D1 (lead 2026-12-03): (1) a loop-only hang keeps the heartbeat thread beating running=True: the heartbeat may
    vouch only for a short run of failed probes (PROBE_VOUCH_MAX_S, > hang_guard's 150 s); (2) a srv / need flip-flop must not
    post core + ext every 60 s: only a srv 0 <-> 1 change forces the ext, at most every CK_MIN_GAP_S."""
    R.SERVER_RETRY_SLEEP_S = 0
    tmp = tempfile.mkdtemp(prefix="srvflag3_")
    env = _env(tmp)
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        root, work = os.path.join(tmp, "root"), os.path.join(tmp, "work")
        os.makedirs(os.path.join(root, "logs", "pc_hb"))
        os.makedirs(work)
        now = et(2026, 12, 2, 22, 0)
        hb = {"t": now - 2, "running": True, "adapter": "ninjatrader", "every_s": 60,
              "health": {"account": {"name": "Sim101", "adapter": "ninjatrader", "armed": True, "enabled": True, "label": "SIM"}}}
        seen = []
        for dt_s in (0, 60, 120, 240, 299, 301, 600):
            _beat(root, {**hb, "t": now + dt_s - 2})           # the heartbeat thread keeps beating (a hung event loop)
            snap = R.gather(now + dt_s, root=root, http=Fake("none"), feed_problem=lambda: None)
            R.probe_window(snap, work)
            seen.append((dt_s, bool(snap.get("server_hb")), "bot_down" in R.conditions(snap)))
        check("rt1. a hung loop: the heartbeat vouches for the first ~5 min of failed probes only",
              all(v and not d for t, v, d in seen if t < R.PROBE_VOUCH_MAX_S)
              and all((not v) and d for t, v, d in seen if t > R.PROBE_VOUCH_MAX_S) and R.PROBE_VOUCH_MAX_S > 150, seen)
        snap = R.gather(now + 700, root=root, http=Fake("all"), feed_problem=lambda: None)
        R.probe_window(snap, work)
        _beat(root, {**hb, "t": now + 760})
        snap = R.gather(now + 762, root=root, http=Fake("none"), feed_problem=lambda: None)
        R.probe_window(snap, work)
        check("rt1. a probe that answers again resets the window (the next failure is vouched again)", snap.get("server_hb"), snap.get("server_hb"))
        t = now
        last = {"ext_t": t - 120, "ext_h": "a", "ck_s": "1|", "ck_t": t - 3000, "status_t": t - 120, "fp": "f", "core_sig": "c"}
        check("rt2. srv 1 -> 0 forces the ext", R.ext_due(last, "a", t, "0|server"))
        check("rt2. a need-only change (srv stays 1: probe note) waits for the normal cadence", not R.ext_due(last, "a", t, "1|probe"))
        check("rt2. a srv flip within CK_MIN_GAP_S of the last forced ext waits",
              not R.ext_due({**last, "ck_t": t - 300}, "a", t, "0|server") and R.CK_MIN_GAP_S >= 900)
        p = R.fast_plan({**last, "ck_t": t - 300}, "f", "a", t, {}, 0, True, "0|server")
        check("rt2. fast_plan: a flip inside the gap is no post (nothing new)", not p["post"], p)
        p = R.fast_plan(last, "f", "a", t, {}, 0, True, "1|probe")
        check("rt2. fast_plan: a probe-only need change is no post", not p["post"], p)
        p = R.fast_plan(last, "f", "a", t, {}, 0, True, "0|server")
        check("rt2. fast_plan: a real srv flip past the gap posts core + ext", p["post"] and p["ext"], p)
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    for fn in (probe_tests, hb_tests, stale_ext_tests, rt_tests):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            check(f"{fn.__name__} raised", False, f"{e.__class__.__name__}: {e}")
    n, ok = len(RES), sum(RES)
    print(f"\nsrvflag: {ok}/{n} {'ALL PASS' if ok == n else 'FAILED'}")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
