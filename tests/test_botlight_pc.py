"""night-botlight 2026-12-13 (owner: "I need a way to see at all times whether it's on"): the PC side of the phone's bot light.
tools/pc_report.py "bot light" section + engine/state_pulse.Pulse.stopping + server.py's two hooks.
  a. next_post_s     the next scheduled post from the cadence (RTH 10 min, else 15 min; the 16:10 edge; 15 min when the tick is down)
  b. light_sig       what the light shows of a core post (running, server, NinjaTrader open / connected, bars stale in the session, armed)
  c. light_plan      a light change posts once it held 2 ticks, at most 1 per 2 min (light / event / pulse posts count), LIGHT_DAY_MAX a
                     day inside the shared EVENT_DAY_MAX pool, never past the PC's day room; the same state never twice (dedupe)
  d. gasp_plan       the stopping post: 1 per 2 min, 2 a day, at most 2 past the shared pool
  e. budget          the weekday worst case + the stopping posts <= FAST_DAY_CAP, + the trade-alert reserve <= ntfy's 250
  f. fast_tick       end to end on a fake ntfy: nx on every post, a stale feed -> a light post after its confirm (counted in the pool),
                     the same state again -> nothing, back to fresh -> waits for the 2-minute gap, then posts; a 429 is logged + skipped
  g. pulse_once      --stopping: the core carries "stop" + nx 900; a 2nd within 2 min is held
  h. Pulse.stopping  a fresh beat, the detached report child (--pulse --stopping --why), once on shutdown, off in a dev / test server
  i. full / server   reporter.nc from the PC's checklist, "stop" cleaned; server.py: the Stop route + the shutdown hook call it after the stop
    python -X utf8 -m tests.test_botlight_pc        # ~3 s, fakes only: no network, no bot, nothing armed or traded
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

from engine import state_pulse as SP  # noqa: E402
from tools import pc_report as R  # noqa: E402

RESULTS = []
ET = ZoneInfo("America/New_York")


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:600]))


def et(y, mo, d, h, mi) -> int:
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def core(**x) -> dict:
    c = {"kind": "le-live", "t": 1, "pc": {"running": True}, "reporter": {"t": 1, "server": True, "nt": True, "nc": 1, "market_open": True, "problems": []},
         "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1]}}
    for k, v in x.items():
        if isinstance(v, dict) and isinstance(c.get(k), dict):
            c[k] = {**c[k], **v}
        else:
            c[k] = v
    return c


def next_tests():
    check("a. RTH (Tue 10:00 ET): the next post in 10 min", R.next_post_s(et(2026, 12, 1, 10, 0)) == 600)
    check("a. off hours (Sun 21:40 ET): 15 min", R.next_post_s(et(2026, 12, 13, 21, 40)) == 900)
    check("a. 16:05 ET (the RTH cadence ends 16:10): the next is 16:20, not 16:15", R.next_post_s(et(2026, 12, 1, 16, 5)) == 900)
    check("a. 09:20 ET (RTH starts 09:25): the next is 09:30", R.next_post_s(et(2026, 12, 1, 9, 20)) == 600)
    check("a. the bot server (its 60-s tick) is down: the 15-minute task's 900 s", R.next_post_s(et(2026, 12, 1, 10, 0), tick_alive=False) == 900)


def sig_tests():
    s = R.light_sig(core())
    check("b. light_sig of a healthy post", s == {"run": True, "srv": True, "nt": True, "nc": 1, "stale": False,
                                                   "ar": {"atlas": [1, 1], "lit": [1, 1], "rapid": [1, 1]}}, s)
    st = R.light_sig(core(reporter={"problems": ["feed_stale"]}))
    cl = R.light_sig(core(reporter={"problems": ["feed_stale"], "market_open": False}))
    check("b. bars stale only counts in the session (market open)", st["stale"] is True and cl["stale"] is False, (st, cl))
    check("b. times, prices and $ never move it", R.light_sig(core(t=999, price=1.0, day_pnl=5, reporter={"t": 77})) == s)
    old = R.light_sig({"kind": "le-live", "t": 1, "pc": {"running": True}, "reporter": {"server": True, "nt": True}})
    check("b. an old post (no nc, no ar) still gives a signature", old["nc"] is None and old["ar"] == {} and old["run"] is True, old)
    w = R.light_words(s, R.light_sig(core(reporter={"nc": 0}, ar={"lit": [1, 0], "atlas": [1, 1], "rapid": [1, 1]})))
    check("b. light_words: plain words of the change", w == "NinjaTrader disconnected; armed 2/3", w)


def plan_tests():
    t = 1_800_000_000
    a, b = R.light_sig(core()), R.light_sig(core(reporter={"nc": 0}))
    p0 = R.light_plan({}, a, t)
    check("c. no state on record yet: nothing posted (the next post records it)", not p0["post"] and p0["pend"] is None, p0)
    p1 = R.light_plan({"lsig": a}, a, t)
    check("c. the phone already has this state: nothing (dedupe)", not p1["post"] and p1["pend"] is None, p1)
    p2 = R.light_plan({"lsig": a}, b, t)
    check("c. a new state: not yet, it must hold (pend = [state, first seen])", not p2["post"] and p2["pend"] == [b, t], p2)
    p3 = R.light_plan({"lsig": a, "lsig_p": b, "lsig_pt": t}, b, t + 30)
    check("c. 30 s later: still waiting for the confirm", not p3["post"] and "confirm" in p3["why"] and p3["pend"] == [b, t], p3)
    p4 = R.light_plan({"lsig": a, "lsig_p": b, "lsig_pt": t}, b, t + 60)
    check("c. held 2 ticks: post, in plain words", p4["post"] and p4["why"] == "light: NinjaTrader disconnected" and p4["pend"] is None, p4)
    p5 = R.light_plan({"lsig": a, "lsig_p": b, "lsig_pt": t}, a, t + 60)
    check("c. it flapped back to what the phone has: nothing, the waiting state is dropped", not p5["post"] and p5["pend"] is None, p5)
    c = R.light_sig(core(reporter={"nt": False}))
    p6 = R.light_plan({"lsig": a, "lsig_p": b, "lsig_pt": t}, c, t + 60)
    check("c. a DIFFERENT new state restarts the confirm", not p6["post"] and p6["pend"] == [c, t + 60], p6)
    base = {"lsig": a, "lsig_p": b, "lsig_pt": t}
    for key in ("light_t", "ev_t"):
        q = R.light_plan({**base, key: t}, b, t + 60)
        check(f"c. at most one post per 2 min ({key} 60 s ago)", not q["post"] and "2 min" in q["why"], q)
    q = R.light_plan(base, b, t + 60, pulse_t=t + 10)
    check("c. ... a state pulse 50 s ago counts too", not q["post"] and "2 min" in q["why"], q)
    q = R.light_plan({**base, "light_t": t - 200}, b, t + 60)
    check("c. ... 2 min after the last one: goes", q["post"], q)
    q = R.light_plan({**base, "light_d": [R._utc_day(t + 60), R.LIGHT_DAY_MAX]}, b, t + 60)
    check(f"c. {R.LIGHT_DAY_MAX} light posts today: held (the cadence carries it)", not q["post"] and "light posts today" in q["why"], q)
    q = R.light_plan({**base, "light_d": ["2000-01-01", 99]}, b, t + 60)
    check("c. yesterday's light count does not hold today", q["post"], q)
    q = R.light_plan(base, b, t + 60, n_today=R.EVENT_DAY_MAX)
    check("c. the shared event + pulse pool spent: held", not q["post"] and "event posts today" in q["why"], q)
    q = R.light_plan(base, b, t + 60, used=R.FAST_DAY_CAP - R.TRADE_ALERT_RESERVE)
    check("c. the PC's day room spent: held (the trade alerts keep theirs)", not q["post"] and "kept" in q["why"], q)


def gasp_tests():
    t = 1_800_000_000
    g0 = R.gasp_plan({}, t)
    check("d. a stopping post may go", g0["post"] and g0["n"] == 1, g0)
    g1 = R.gasp_plan({"gasp_t": t - 60}, t)
    check("d. one went 60 s ago: held (1 per 2 min)", not g1["post"], g1)
    g2 = R.gasp_plan({"gasp_t": t - 600, "gasp_d": [R._utc_day(t), R.GASP_DAY_MAX]}, t)
    check(f"d. {R.GASP_DAY_MAX} today already: held", not g2["post"], g2)
    full_pool = {"days": {R._utc_day(t): SP.DAY_MAX}}
    g3 = R.gasp_plan(full_pool, t)
    check("d. the event pool spent: a stopping post may still go (up to 2 past it)", g3["post"], g3)
    g4 = R.gasp_plan({"days": {R._utc_day(t): SP.DAY_MAX + R.GASP_DAY_MAX}}, t)
    check("d. ... never past pool + 2", not g4["post"], g4)


def budget_tests():
    wk = R.day_budget("2026-12-01")
    worst = wk["total"] + 1 + R.GASP_DAY_MAX            # test_fastpost: + 1 when the rotating part's count carries over midnight
    check(f"e. budget: weekday worst case {wk['total'] + 1} + {R.GASP_DAY_MAX} stopping posts = {worst} <= FAST_DAY_CAP {R.FAST_DAY_CAP}; "
          f"+ {R.TRADE_ALERT_RESERVE} for trade alerts = {worst + R.TRADE_ALERT_RESERVE} <= {R.NTFY_DAY_CAP}",
          worst <= R.FAST_DAY_CAP and worst + R.TRADE_ALERT_RESERVE <= R.NTFY_DAY_CAP, wk)
    check("e. light posts live INSIDE the shared event pool (no new worst case)", R.LIGHT_DAY_MAX < R.EVENT_DAY_MAX == SP.DAY_MAX)


class FakeHTTP:
    def __init__(self, remaining=200, status=200):
        self.calls, self.remaining, self.status = [], remaining, status

    def __call__(self, method, url, body=None, headers=None, timeout=15):
        self.calls.append((method, url, body))
        if url.startswith("http://127.0.0.1"):
            return 200, '{"ok": true}'
        if url.endswith("/v1/account"):
            return 200, json.dumps({"stats": {"messages": 250 - self.remaining, "messages_remaining": self.remaining}, "limits": {"messages": 250}})
        return (self.status, "{}") if self.status != 429 else (429, '{"code":42901,"error":"limit reached"}')

    def posts(self):
        return [json.loads(c[2]) for c in self.calls if c[0] == "POST"]


def e2e_tests():
    tmp = tempfile.mkdtemp(prefix="botlight_pc_")
    env = {"OLYMPUS_HOME": os.path.join(tmp, "home"), "LE_PR_T_NT": "1", "LE_PR_T_MARKET": "1", "LE_STATUS_SIGN": "0"}
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        root, work = os.path.join(tmp, "root"), os.path.join(tmp, "work")
        os.makedirs(os.path.join(root, "logs", "pc_hb"))
        now = et(2026, 12, 1, 10, 0)                # Tuesday 10:00 ET: RTH
        hb = {"t": now - 20, "running": True, "adapter": "ninjatrader", "every_s": 60,
              "health": {"feed": {"age_1m_s": 20}, "account": {"name": "Sim101", "adapter": "ninjatrader", "armed": True, "enabled": True, "label": "SIM"}}}

        def beat(feed_age=None, **kw):
            hb.update(kw)
            if feed_age is not None:
                hb["health"]["feed"]["age_1m_s"] = feed_age
            with open(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), "w") as fh:
                json.dump(hb, fh)

        def tick(t, h):
            return R.fast_tick(work=work, http=h, root=root, now=t, feed_problem=lambda: None, say=lambda *_: None)

        def last():
            return R.read_json(os.path.join(work, "last.json"), {}) or {}

        beat()
        h = FakeHTTP()
        r = tick(now, h)
        cp = [p for p in h.posts() if p.get("kind") == "le-live"]
        check("f. the first tick (a cadence post) carries nx = 600 (RTH) and records the light state", r["why"] == "cadence" and cp and cp[-1].get("nx") == 600
              and isinstance(last().get("lsig"), dict) and last()["lsig"]["stale"] is False, (r, cp[-1:] and cp[-1].get("nx"), last().get("lsig")))
        beat(t=now + 40, feed_age=400)              # the 1-minute bar is 400 s old: FEED STALE in the session (not a money change)
        h = FakeHTTP()
        r = tick(now + 60, h)
        check("f. bars go stale: no post on the first look (it must hold), the waiting state kept", not h.posts() and not r["posted"]
              and last().get("lsig_p", {}).get("stale") is True and last().get("lsig_pt") == now + 60, (r, last().get("lsig_p")))
        beat(t=now + 100)
        h = FakeHTTP()
        r = tick(now + 120, h)
        p = h.posts()
        check("f. ... still stale a tick later: ONE light post (core only, FEED STALE in it, nx 600)", r["why"] == "light" and len(p) == 1
              and p[0]["kind"] == "le-live" and "feed_stale" in p[0]["reporter"]["problems"] and p[0].get("nx") == 600, (r, [x.get("kind") for x in p]))
        st, bars, dz = SP.read_state(work), R.read_json(os.path.join(work, R.BARS_STATE), {}), R._utc_day(now)
        lt = last()
        check("f. the light post counts in the shared event + pulse pool and in the PC's day; the phone's state recorded",
              SP.day_count(st, now) == 1 and bars["days"][dz].get("light") == 1 and lt.get("light_t") == now + 120 and lt.get("light_d") == [dz, 1]
              and lt["lsig"]["stale"] is True and "lsig_p" not in lt, (st, bars, lt))
        h = FakeHTTP()
        r = tick(now + 125, h)
        check("f. the same state again: nothing (dedupe)", not h.posts() and "the phone has this state" in str(r.get("light")), r)
        beat(t=now + 130, feed_age=10)              # fresh again
        h = FakeHTTP()
        r1 = tick(now + 140, h)
        h2 = FakeHTTP()
        r2 = tick(now + 200, h2)
        check("f. fresh again: waits for the confirm, then for the 2-minute gap after the last light post", not h.posts() and not h2.posts()
              and "hold" in str(r1.get("light")) and "2 min" in str(r2.get("light")), (r1, r2))
        h3 = FakeHTTP(status=429)
        r3 = tick(now + 245, h3)
        check("f. ntfy says 429 (day cap): logged and skipped, nothing marked as sent (the next tick tries again)", r3["held"] and "rate limit" in str(r3["held"])
              and last()["lsig"]["stale"] is True, (r3, last().get("lsig")))
        h4 = FakeHTTP()
        r4 = tick(now + 260, h4)
        check("f. ... the next tick: the fresh state goes", r4["why"] == "light" and h4.posts() and "feed_stale" not in h4.posts()[-1]["reporter"]["problems"]
              and last()["lsig"]["stale"] is False, (r4, last().get("lsig")))
        # the 15-minute run keeps the light's record and adds nx (900 when the bot server does not answer)
        h5 = FakeHTTP()
        rec = R.run_once(work=work, http=h5, root=root, now=now + 1200, feed_problem=lambda: None, say=lambda *_: None, app_push=R._NO_BUS)
        cp = [p for p in h5.posts() if p.get("kind") == "le-live"]
        check("f. the 15-minute run: its core carries nx and the light's record stays in last.json", cp and cp[-1].get("nx") in (600, 900)
              and isinstance(last().get("lsig"), dict) and last().get("light_d") == [dz, 2], (rec.get("errors"), cp[-1:] and cp[-1].get("nx"), last().get("light_d")))
        # the stopping post
        beat(t=now + 1300, running=False)
        h6 = FakeHTTP()
        g = R.pulse_once(work=work, why="stopped on the PC (Stop or STOP_BOT)", http=h6, root=root, now=now + 1310, feed_problem=lambda: None,
                         say=lambda *_: None, stopping=True)
        p = h6.posts()
        check("g. --pulse --stopping: one core with stop [t, why], running false, nx 900 (the 15-minute task is next)", g["posted"] and len(p) == 1
              and p[0].get("stop") == [now + 1310, "stopped on the PC (Stop or STOP_BOT)"] and p[0]["pc"]["running"] is False and p[0].get("nx") == 900,
              (g, p and {k: p[0].get(k) for k in ("stop", "nx")}, p and p[0]["pc"].get("running")))
        h7 = FakeHTTP()
        g2 = R.pulse_once(work=work, why="again", http=h7, root=root, now=now + 1360, feed_problem=lambda: None, say=lambda *_: None, stopping=True)
        st = SP.read_state(work)
        check("g. a 2nd stopping post within 2 min: held; the first is counted (gasp_t, gasp_d, the pool)", not g2["posted"] and not h7.posts()
              and st.get("gasp_t") == now + 1310 and st.get("gasp_d") == [dz, 1], (g2, st))
        h8 = FakeHTTP()
        g3 = R.pulse_once(work=work, why="state", http=h8, root=root, now=now + 1400, feed_problem=lambda: None, say=lambda *_: None)
        check("g. a normal pulse carries no stop field", g3["posted"] and "stop" not in h8.posts()[0], h8.posts())
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


class FakeBot:
    running = False
    cfg = {"armed": True}
    state = {}
    health = {}
    adapter = None
    ledger = []


def pulse_tests():
    saved = {k: os.environ.pop(k, None) for k in ("LE_STATE_PULSE", "LE_NO_AUTOSTART", "LE_SELFTEST_CHILD")}
    try:
        beats, spawned = [], []

        class HB:
            def beat(self):
                beats.append(1)

        clock = [1000.0]
        p = SP.Pulse(FakeBot(), heartbeat=HB(), clock=lambda: clock[0], work=tempfile.mkdtemp(prefix="botlight_sp_"), log=lambda *_: None)
        ok = p.stopping("stopped on the PC (Stop or STOP_BOT)", spawn=lambda argv: spawned.append(argv) or True)
        a = spawned[-1] if spawned else []
        check("h. Pulse.stopping: a fresh beat first, then ONE detached report child: pc_report.py --pulse --stopping --quiet --why <why>",
              ok and beats == [1] and a[-5:] == ["--pulse", "--stopping", "--quiet", "--why", "stopped on the PC (Stop or STOP_BOT)"]
              and a[-6].endswith(os.path.join("tools", "pc_report.py")), a)
        check("h. ... the thread's posted state = the bot now (no second post of the same stop)", p.posted_sig == SP.signature(FakeBot(), 1000) and p.pending is None)
        clock[0] += 60
        ok2 = p.stopping("the bot server is shutting down", once=True, spawn=lambda argv: spawned.append(argv) or True)
        check("h. the shutdown path right after a Stop's post: not again", not ok2 and len(spawned) == 1)
        clock[0] += 600
        ok3 = p.stopping("the bot server is shutting down", once=True, spawn=lambda argv: spawned.append(argv) or True)
        ok4 = p.stopping("the bot server is shutting down", once=True, spawn=lambda argv: spawned.append(argv) or True)
        check("h. the shutdown path: once per server life", ok3 and not ok4 and len(spawned) == 2)
        os.environ["LE_NO_AUTOSTART"] = "1"
        q = SP.Pulse(FakeBot(), heartbeat=HB(), work=tempfile.mkdtemp(prefix="botlight_sp2_"), log=lambda *_: None)
        check("h. a dev / test server (LE_NO_AUTOSTART=1): no stopping post", not q.stopping("x", spawn=lambda argv: spawned.append(argv) or True) and len(spawned) == 2)
    finally:
        os.environ.pop("LE_NO_AUTOSTART", None)
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v


def static_tests():
    out = R.full({"t": 5, "hb": None, "ck_local": {"nt_conn": False}, "stop": [5, "stopped <b>on</b> the PC; rm -rf"], "server": True})
    check("i. full(): reporter.nc = NinjaTrader connected 0 / 1 from the PC's checklist; stop = [t, plain words <= 60]",
          out["reporter"].get("nc") == 0 and out["stop"][0] == 5 and "<" not in out["stop"][1] and ";" not in out["stop"][1], (out["reporter"], out.get("stop")))
    out2 = R.full({"t": 5, "hb": None, "ck_local": {"nt_conn": None}})
    check("i. NinjaTrader connection unknown: no nc (never a guess); no stop field on a normal post", "nc" not in out2["reporter"] and "stop" not in out2)
    check("i. nx + stop ride the CORE (CORE_KEYS)", "nx" in R.CORE_KEYS and "stop" in R.CORE_KEYS)
    with open(os.path.join(ROOT, "server.py"), encoding="utf-8") as fh:
        srv = fh.read()
    i = srv.find('@app.post("/api/live/stop")')
    body = srv[i:srv.find("\n\n\n", i)]
    check("i. server.py: the Stop route posts the stopping word AFTER BOT.stop() (the stop itself unchanged)",
          body.find("res = BOT.stop()") < body.find("_pulse_stopping(") and "return J(res)" in body, body)
    check("i. server.py: the shutdown event posts it once", 'add_event_handler("shutdown", lambda: _pulse_stopping(' in srv and "once=True" in srv)
    from tools import pc_feed as PF
    old = {"id": "a", "time": 100, "event": "message", "message": json.dumps({"kind": "le-live", "t": 90, "pc": {"running": True}, "reporter": {"t": 95}})}
    new = {"id": "b", "time": 200, "event": "message", "message": json.dumps({"kind": "le-live", "t": 190, "nx": 900, "stop": [190, "x"],
                                                                              "pc": {"running": False}, "reporter": {"t": 195, "nc": 0}})}
    a = PF.pick([old])
    b = PF.pick([old, new])
    check("i. the cloud's reader (tools/pc_feed.py): an old post without nx parses; a new one keeps nx / stop / nc",
          a and a.get("t") == 90 and b and b.get("nx") == 900 and b.get("stop") == [190, "x"] and b["reporter"].get("nc") == 0, (a, b))


def cloud_tests():
    """the cloud's twin of the phone's light (tools/pc_feed.light) and its line in python tools/board.py read"""
    from tools import pc_feed as PF
    now = 1_000_000
    ar = {"lit": [1, 1], "b25k_2": [1, 1], "atlas": [1, 1], "blitz": [1, 0]}
    on = PF.light({"t": now - 180, "reporter": {"t": now - 180, "nc": 1, "nt": True, "server": True}, "pc": {"running": True}, "ar": ar, "nx": 600}, now)
    check("j. light: a fresh post with every account armed = ok 'Bot ON | 3/3 armed | heard 3 min ago' (BLITZ never counts)",
          on["lvl"] == "ok" and on["text"] == "Bot ON | 3/3 armed | heard 3 min ago" and on["nx"] == 600, on)
    old = PF.light({"t": now - 600, "reporter": {"t": now - 600}, "pc": {"running": True}}, now)
    check("j. light: an old post without nx / nc / ar still reads (nx 900, ok)", old["lvl"] == "ok" and old["nx"] == 900, old)
    late = PF.light({"t": now - 1260, "reporter": {"t": now - 1260}, "pc": {"running": True}, "nx": 900}, now)
    check("j. light: 21 min since a 15-min check-in = late", late["lvl"] == "late" and "21 min ago" in late["text"], late)
    sil = PF.light({"t": now - 2500, "reporter": {"t": now - 2500}, "pc": {"running": True}}, now)
    check("j. light: 41 min = bad 'Not heard'", sil["lvl"] == "bad" and sil["text"].startswith("Not heard for 41 min"), sil)
    stp = PF.light({"t": now - 60, "reporter": {"t": now - 60}, "pc": {"running": False}, "stop": [now - 60, "stopped on the PC"], "ar": ar}, now)
    check("j. light: a stopping post = bad 'Bot OFF: stopped (...)'", stp["lvl"] == "bad" and stp["text"].startswith("Bot OFF: stopped (stopped on the PC)"), stp)
    nc0 = PF.light({"t": now - 60, "reporter": {"t": now - 60, "nt": True, "nc": 0}, "pc": {"running": True}, "ar": ar}, now)
    ncf = PF.light({"t": now - 60, "reporter": {"t": now - 60, "nt": True, "nc": False}, "pc": {"running": True}, "ar": ar}, now)
    check("j. light: NinjaTrader open but disconnected (nc 0) = bad; a non-number nc is ignored",
          nc0["lvl"] == "bad" and "NinjaTrader disconnected" in nc0["why"] and ncf["lvl"] == "ok", (nc0, ncf))
    part = PF.light({"t": now - 60, "reporter": {"t": now - 60, "market_open": True, "problems": ["feed_stale"]}, "pc": {"running": True},
                     "ar": {"lit": [1, 1], "atlas": [1, 0]}}, now)
    none = PF.light({"t": now - 60, "reporter": {"t": now - 60}, "pc": {"running": True}, "ar": {"lit": [1, 0], "atlas": [1, 0]}}, now)
    check("j. light: some armed + stale bars = warn; none armed = bad",
          part["lvl"] == "warn" and part["why"] == ["1/2 armed", "bars stale"] and none["lvl"] == "bad" and "0/2 armed" in none["why"], (part, none))
    check("j. light: no post = wait", PF.light(None, now)["lvl"] == "wait" and PF.light({}, now)["lvl"] == "wait")
    # finder 12-19: NinjaTrader's own account list (the post's nt rows) without two armed Rapids = warn naming them; the 50K's 'lit' = its
    # 'mffu50k_eval' row; every armed account listed = ok; no nt rows = no word (ok)
    ar5 = {"lit": [1, 1], "b25k_2": [1, 1], "atlas": [1, 1], "rapid": [1, 1], "rapid2": [1, 1]}
    nt3 = {"t": now, "a": [["6016", "mffu50k_eval", "F"], ["6019", "b25k_2", "F"], ["6018", "atlas", "F"]]}
    rp1 = {"t": now - 60, "nt": True, "nc": 1, "server": True}
    lost = PF.light({"t": now - 60, "reporter": rp1, "pc": {"running": True}, "ar": ar5, "nt": nt3}, now)
    full = PF.light({"t": now - 60, "reporter": rp1, "pc": {"running": True}, "ar": ar5,
                     "nt": {"t": now, "a": nt3["a"] + [["6020", "rapid", "F"], ["6021", "rapid2", "F"]]}}, now)
    nont = PF.light({"t": now - 60, "reporter": rp1, "pc": {"running": True}, "ar": ar5}, now)
    check("j. light: armed but not in NinjaTrader's own list = warn '2 not in NinjaTrader (rapid, rapid2)'; all listed / no rows = ok '5/5 armed'",
          lost["lvl"] == "warn" and lost["why"] == ["2 not in NinjaTrader (rapid, rapid2)"] and full["lvl"] == "ok" and full["text"].startswith("Bot ON | 5/5 armed")
          and nont["lvl"] == "ok", (lost, full, nont))
    from tools import board as BD
    b = BD.gather(offline=False, hb={"present": False, "reason": "test"}, now=now,
                  lite={"kind": "le-live", "t": now - 60, "reporter": {"t": now - 60}, "pc": {"running": False}, "stop": [now - 60, "STOP_BOT"], "ar": ar})
    ls = BD.lines(b, now=now)
    check("j. board read: line 2 is the bot light", len(ls) > 1 and ls[1].startswith("BOT LIGHT [bad] Bot OFF: stopped (STOP_BOT)"), ls[:3])
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        pth = BD.publish(b, os.path.join(d, "board.json"))
        pub = json.load(open(pth, encoding="utf-8"))
    check("j. board publish: the light stays out of the published board.json (it is 'now' only)", "light" not in pub and "accounts" in pub)
    b0 = BD.gather(offline=True, now=now)
    b1 = BD.gather(offline=False, hb={"present": False, "reason": "test"}, now=now, lite={})
    check("j. board read offline: no light line (the head says PC SILENT); an empty post reads 'wait', nothing breaks",
          not any(x.startswith("BOT LIGHT") for x in BD.lines(b0, now=now)) and "BOT LIGHT [wait] no PC post" in BD.lines(b1, now=now),
          BD.lines(b1, now=now)[:2])


def main() -> int:
    next_tests()
    sig_tests()
    plan_tests()
    gasp_tests()
    budget_tests()
    e2e_tests()
    pulse_tests()
    static_tests()
    cloud_tests()
    n = len(RESULTS)
    ok = sum(RESULTS)
    print(f"\nbot light (PC): {ok}/{n} {'ALL PASS' if ok == n else 'FAILURES'}")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
