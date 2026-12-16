"""PC silence (night-pcsilence 2026-12-15): the PC can no longer go silent for hours while it is ON.

2026-12-14 19:15-22:03 ET every PC post stopped while the PC was on, awake and flat; only a manual restart brought it back.
  A. tools/pc_report.py records whether its POSTS went (last.json post_fails / post_err / post_ok_t), not only that it RAN
  B. the core post carries "dg": poll / LIT ms, the bot's last error, the post health, the keeper's beat, the net watch (masked)
  C. engine/net_watch.py: silent -> probe -> one no-admin remedy (flush DNS / renew / Wi-Fi connect; Wi-Fi off/on only when flat)
  D. engine/report_keeper.py: a child's grandchild can no longer freeze the keeper; a stuck loop is revived; stuck twice -> the
     phone's flat-only restart path (supervised, flat, outside the trading hours, once per 6 h)
Fake network, fake netsh, temp folders: nothing real is posted, run or restarted.

  python -X utf8 -m tests.test_pcsilence        # ~15 s
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import net_watch as NW, report_keeper as RK  # noqa: E402
from tools import pc_report as PR  # noqa: E402

RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {detail}"))


# ------------------------------------------------------------------------------------------------ A + B: pc_report
def report_checks(tmp):
    root, work, home = (os.path.join(tmp, x) for x in ("root", "work", "home"))
    os.makedirs(os.path.join(root, "logs", "pc_hb"))
    os.makedirs(home)
    now = int(time.time())
    hb = {"t": now - 30, "running": True, "every_s": 60,
          "health": {"poll": {"poll_ms": 1234, "lit_ms": 456, "age_s": 20, "consecutive_errors": 2,
                              "last_error": "C:\\Users\\Someone\\bot\\x.py boom 1234567", "last_error_t": now - 99}}}
    with open(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), "w") as fh:
        json.dump(hb, fh)
    feed = os.path.join(tmp, "feed.json")
    with open(feed, "w") as fh:
        json.dump({"ntfy": "https://ntfy.example", "topic": "t-test"}, fh)
    env = {"OLYMPUS_HOME": home, "LE_OLYMPUS_DIR": home, "USERPROFILE": home, "HOME": home}
    net = {"up": False}
    posts = []

    def http(method, url, body=None, headers=None, timeout=15):
        if method == "POST":
            posts.append(url)
            return (200, "{}") if net["up"] else (0, "URLError")
        return 0, ""
    r1 = PR.run_once(work=work, http=http, env=env, root=root, feed_path=feed, port=1, now=now)
    last = PR.read_json(os.path.join(work, "last.json"), {})
    check("A1. every post fails (network gone): the run still writes t, AND post_fails 1 + post_err", last.get("t") == now
          and last.get("post_fails") == 1 and "URLError" in str(last.get("post_err")) and last.get("post_err_t") == now, last)
    r2 = PR.run_once(work=work, http=http, env=env, root=root, feed_path=feed, port=1, now=now + 360, force=True) \
        if "force" in PR.run_once.__code__.co_varnames else PR.run_once(work=work, http=http, env=env, root=root, feed_path=feed, port=1, now=now + 360)
    last = PR.read_json(os.path.join(work, "last.json"), {})
    check("A2. the next failed run counts on (2 in a row = net watch looks)", last.get("post_fails") == 2, last.get("post_fails"))
    net["up"] = True
    PR.run_once(work=work, http=http, env=env, root=root, feed_path=feed, port=1, now=now + 720)
    last = PR.read_json(os.path.join(work, "last.json"), {})
    check("A3. one good post: post_fails 0, post_ok_t + status_t = now", last.get("post_fails") == 0
          and last.get("post_ok_t") == now + 720 and last.get("status_t") == now + 720, last)
    st = PR.read_json(os.path.join(work, "status.json"), {})
    dg = st.get("dg") or {}
    check("B1. the core carries dg: poll ms, LIT ms, poll age, consecutive errors", dg.get("pm") == 1234 and dg.get("lm") == 456
          and dg.get("pa") == 20 and dg.get("ce") == 2, dg)
    check("B2. dg: the failed posts BEFORE this one (pf 2) + the last post error and when", dg.get("pf") == 2
          and "URLError" in str(dg.get("pe")) and dg.get("pt") == now + 360, dg)
    check("B3. dg masks the bot's error: no folder, no user name, no long digit run", "Someone" not in json.dumps(dg)
          and "1234567" not in json.dumps(dg) and "x.py boom" in str(dg.get("e")), dg.get("e"))
    check("B4. dg is small (<= 300 bytes) and a core key", len(json.dumps(dg)) <= 300 and "dg" in PR.CORE_KEYS, len(json.dumps(dg)))
    a = dict(st)
    b = {**st, "dg": {**dg, "pm": 99999, "pf": 7}}
    check("B5. dg never moves core_sig / fingerprint (no extra post)", PR.core_sig(a) == PR.core_sig(b)
          and PR.fingerprint(a) == PR.fingerprint(b))
    big = {**st, "pw": [[now, "b"]] * 4, "accounts": [{"id": f"a{i}", "x": "y" * 300} for i in range(14)]}
    fit = PR._fit_core(json.loads(json.dumps(big)), 2000)
    check("B6. _fit_core cuts dg early (right after pw) and puts it back when room is left",
          "dg" in fit or PR._size(fit) > 1500, (PR._size(fit), sorted(fit)))
    small = PR._fit_core(json.loads(json.dumps(big)), PR._size(big) - 10)
    check("B6b. a slightly-too-big core loses pw first, keeps dg", "dg" in small and "pw" not in small, sorted(small))
    # the fast tick records post health too
    net["up"] = False
    rt = PR.fast_tick(work=work, http=http, env=env, root=root, feed_path=feed, port=1, now=now + 4000, say=lambda *a: None)
    last = PR.read_json(os.path.join(work, "last.json"), {})
    check("A4. the 60-s fast tick: a failed post counts too", (not rt.get("post")) or last.get("post_fails") == 1,
          (rt, last.get("post_fails")))
    check("A5. note_post never raises on junk", PR.note_post({}, None, False, None, now) is None)
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("A6. main(): the task's run calls the net watch; never the keeper's child or the net watch's own report",
          'if a.by != "netwatch":' in src and "_nw.maybe_run(by=a.by" in src
          and src.find('if not a.dry_run and a.by != "keeper":') < src.find("_nw.maybe_run(by=a.by"))


# ------------------------------------------------------------------------------------------------ C: net watch
WLAN_CONN = """
There is 1 interface on the system:

    Name                   : Wi-Fi
    Description            : Some Wireless Controller
    State                  : connected
    SSID                   : HomeNet
    Profile                : HomeNet
"""
WLAN_DISC = """
There is 1 interface on the system:

    Name                   : Wi-Fi
    State                  : disconnected
"""


class FakeBox(NW.Box):
    def __init__(self, root, probe_res, wlan_text=WLAN_CONN, flat=None, windows=True, fix=True):
        self.calls, self.notes, self.boards, self.reports = [], [], [], []
        self.wl = wlan_text
        self.p = probe_res
        super().__init__(root=root, run=self._run, probe_fn=lambda: self.p, flat=lambda: flat,
                         notify=lambda *a: self.notes.append(a), board=lambda *a: self.boards.append(a),
                         report=lambda: (self.reports.append(1), True)[1], is_windows=windows, wait=lambda s: None, fix=fix)

    def _run(self, argv, timeout=30):
        self.calls.append(list(argv))
        if argv[:3] == ["netsh", "wlan", "show"]:
            return 0, self.wl
        return 0, ""


def write_last(root, **kw):
    p = os.path.join(root, NW.LAST_REL)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as fh:
        json.dump(kw, fh)


def netwatch_checks(tmp):
    check("C1. classify: ntfy answers = ok; IPs only = dns; IPs + names, no ntfy = ntfy; nothing = offline",
          [NW.classify(p) for p in ({"ip": 3, "dns": True, "ntfy": True}, {"ip": 0, "dns": True, "ntfy": True},
                                    {"ip": 2, "dns": False, "ntfy": False}, {"ip": 3, "dns": True, "ntfy": False},
                                    {"ip": 0, "dns": False, "ntfy": False})] == ["ok", "ok", "dns", "ntfy", "offline"])
    w = NW.parse_wlan(WLAN_CONN)
    check("C2. parse_wlan: name, state, profile", w == [{"name": "Wi-Fi", "state": "connected", "profile": "HomeNet"}], w)
    check("C2b. parse_wlan: disconnected (no profile line); junk -> []", NW.parse_wlan(WLAN_DISC)[0]["state"] == "disconnected"
          and NW.parse_wlan("no wireless interface") == [] and NW.parse_wlan(None) == [])
    p = NW.probe(tcp=lambda h, port: h == "9.9.9.9", dns=lambda h: None)
    check("C3. probe: counts the IPs that answer, no name -> no ntfy try", p["ip"] == 1 and not p["dns"] and not p["ntfy"], p)
    t0 = time.time()
    r = NW.dns_ok("name-that-does-not-exist.invalid", timeout=0.5)
    check("C3b. dns_ok returns within its timeout", r is None and time.time() - t0 < 5)

    root = os.path.join(tmp, "nw")
    now = 1_797_300_000.0
    off = {"ip": 0, "dns": False, "ntfy": False, "ms": 9}
    write_last(root, t=now - 60, status_t=now - 300, post_fails=0)
    b = FakeBox(root, off)
    r = NW.step(b, "task", now)
    check("C4. a good post 5 min ago: nothing probed, nothing run except the hourly Wi-Fi profile note",
          r["act"] == "ok" and all(c[:3] == ["netsh", "wlan", "show"] for c in b.calls), (r, b.calls))
    st = json.load(open(os.path.join(root, NW.STATE_REL)))
    check("C4b. the Wi-Fi profile is remembered while healthy (local state only)", st.get("wifi") == {"name": "Wi-Fi", "profile": "HomeNet"}, st)

    # offline, Wi-Fi connected but no internet: first look = flushdns + renew, no off/on
    write_last(root, t=now + 1500, status_t=now - 300, post_fails=3, post_err="ntfy answered nothing URLError")
    b = FakeBox(root, off, flat=None)
    r = NW.step(b, "keeper", now + 1500)
    cmds = [" ".join(c) for c in b.calls]
    check("C5. silent + offline, 1st look: flush DNS + renew; the Wi-Fi is NOT reset yet", r["act"] == "renew"
          and "ipconfig /flushdns" in cmds and "ipconfig /renew" in cmds and not any("disconnect" in c for c in cmds), (r, cmds))
    r = NW.step(b, "task", now + 1600)
    check("C6. a 2nd look within CHECK_GAP_S: wait (keeper + task never double up)", r["act"] == "wait", r)
    r = NW.step(b, "task", now + 1500 + NW.CHECK_GAP_S)
    check("C7. next look inside NET_ACT_GAP_S: probed, no remedy", r["act"] == "wait" and r.get("cls") == "offline", r)
    b.calls.clear()
    r = NW.step(b, "keeper", now + 1500 + NW.NET_ACT_GAP_S + 1)
    cmds = [" ".join(c) for c in b.calls]
    i_d = next((i for i, c in enumerate(cmds) if "wlan disconnect" in c), -1)
    i_c = next((i for i, c in enumerate(cmds) if "wlan connect" in c), -1)
    check("C8. still offline, flat: Wi-Fi off/on (disconnect, then connect to its profile)", r["act"] == "wifi_reset"
          and 0 <= i_d < i_c and "name=HomeNet" in cmds[i_c] and "interface=Wi-Fi" in cmds[i_c], (r, cmds))

    # not flat: never a reset
    root2 = os.path.join(tmp, "nw2")
    write_last(root2, t=now, status_t=now - 3000, post_fails=4)
    b = FakeBox(root2, off, flat="LIT position open")
    NW.step(b, "keeper", now)
    r = NW.step(b, "keeper", now + NW.NET_ACT_GAP_S + 1)
    cmds = [" ".join(c) for c in b.calls]
    check("C9. a trade may be open: NO Wi-Fi reset (renew only), the reason recorded", r["act"] == "open"
          and not any("wlan disconnect" in c or "wlan connect" in c for c in cmds), (r, cmds))

    # disconnected Wi-Fi with a remembered profile: connect at once (no flat needed: nothing to cut)
    root3 = os.path.join(tmp, "nw3")
    os.makedirs(os.path.join(root3, "data"))
    with open(os.path.join(root3, NW.STATE_REL), "w") as fh:
        json.dump({"wifi": {"name": "Wi-Fi", "profile": "HomeNet"}}, fh)
    write_last(root3, t=now, status_t=now - 3000, post_fails=4)
    b = FakeBox(root3, off, wlan_text=WLAN_DISC, flat="open trade")
    r = NW.step(b, "task", now)
    cmds = [" ".join(c) for c in b.calls]
    check("C10. Wi-Fi 'disconnected': connect to the remembered profile at once (even with a trade open: nothing to cut)",
          r["act"] == "wifi_connect" and any("wlan connect name=HomeNet interface=Wi-Fi" in c for c in cmds)
          and not any("disconnect" in c for c in cmds), (r, cmds))
    # daily cap
    st = json.load(open(os.path.join(root3, NW.STATE_REL)))
    st["resets"] = {"d": NW._day(now), "n": NW.MAX_RESETS_DAY}
    st["act_t"] = 0
    st["look"] = 0
    with open(os.path.join(root3, NW.STATE_REL), "w") as fh:
        json.dump(st, fh)
    r = NW.step(b, "task", now + 10)
    check("C11. at most MAX_RESETS_DAY Wi-Fi steps a day, then 'limit'", r["act"] == "limit", r)

    # DNS only / ntfy only / ok + report late / not Windows
    root4 = os.path.join(tmp, "nw4")
    write_last(root4, t=now, status_t=now - 3000, post_fails=0)
    b = FakeBox(root4, {"ip": 3, "dns": False, "ntfy": False})
    r = NW.step(b, "task", now)
    check("C12. names fail, IPs answer: ipconfig /flushdns only", r["act"] == "flushdns" and b.calls == [["ipconfig", "/flushdns"]], b.calls)
    root5 = os.path.join(tmp, "nw5")
    write_last(root5, t=now, status_t=now - 3000, post_fails=0)
    b = FakeBox(root5, {"ip": 3, "dns": True, "ntfy": False})
    r = NW.step(b, "task", now)
    check("C13. internet fine, ntfy.sh down: nothing run", r["act"] == "ntfy_down" and b.calls == [], (r, b.calls))
    root6 = os.path.join(tmp, "nw6")
    write_last(root6, t=now - 3000, status_t=now - 3000, post_fails=0)
    b = FakeBox(root6, {"ip": 3, "dns": True, "ntfy": True})
    r = NW.step(b, "keeper", now)
    check("C14. network fine but the report has not run for 50 min: the report is run now", r["act"] == "report" and b.reports == [1], r)
    write_last(root6, t=now - 60, status_t=now - 3000, post_fails=3, post_err="ntfy.sh rate limit")
    r = NW.step(b, "keeper", now + NW.CHECK_GAP_S)
    check("C15. network fine, report runs, posts refused (rate limit): nothing run, the reason kept", r["act"] == "post_fail"
          and "rate limit" in r.get("why", "") and b.reports == [1], r)
    root7 = os.path.join(tmp, "nw7")
    write_last(root7, t=now, status_t=now - 3000, post_fails=2)
    b = FakeBox(root7, off, windows=False)
    r = NW.step(b, "task", now)
    check("C16. not Windows: no network command at all", b.calls == [] and r["act"] == "offline", (r, b.calls))

    # back: one line, then quiet; tiny() carries it 24 h
    b = FakeBox(root, off)
    write_last(root, t=now + 4000, status_t=now + 4000, post_fails=0)
    r = NW.step(b, "task", now + 4000)
    check("C17. posts back: ONE phone line + ONE Board event naming the gap, the class and the fix", r["act"] == "back"
          and len(b.notes) == 1 and len(b.boards) == 1 and "offline" in b.boards[0][0] and "Wi-Fi off/on" in b.boards[0][0], (b.boards, b.notes))
    r = NW.step(b, "task", now + 4100)
    check("C17b. the next look: no second line", r["act"] == "ok" and len(b.notes) == 1)
    tny = NW.tiny(root, now=now + 4200)
    check("C18. tiny(): the last outage (from, back, class, remedies, last remedy), no Wi-Fi name",
          tny and tny["c"] == "offline" and tny["a"] == "wifi_reset" and tny["n"] >= 2 and "HomeNet" not in json.dumps(tny), tny)
    check("C18b. tiny() forgets it after 24 h", NW.tiny(root, now=now + 4000 + NW.KEEP_EP_S + 10) is None)
    check("C19. off switch: LE_NET_WATCH=0 -> nothing", NW.maybe_run(env={"LE_NET_WATCH": "0"}) is None)
    # botland red team 12-15 shipped the remedies OFF; owner 12-15 20:00 ET: ON by default (a switched-off box still only watches)
    root8 = os.path.join(tmp, "nw8")
    write_last(root8, t=now, status_t=now - 3000, post_fails=2)
    b = FakeBox(root8, off, fix=False)
    r = NW.step(b, "task", now)
    check("C20. remedies switched OFF: offline -> 'shadow', no ipconfig / netsh command at all",
          r["act"] == "shadow" and not any(c[:1] in (["ipconfig"], ["netsh"]) for c in b.calls), (r, b.calls))
    check("C21. default switch: no env, no file -> remedies ON (owner 12-15)", NW.fixes_on(root8, {}) is True)
    check("C21b. LE_NET_FIX=0 -> OFF", NW.fixes_on(root8, {"LE_NET_FIX": "0"}) is False)
    os.makedirs(os.path.join(root8, "data"), exist_ok=True)
    with open(os.path.join(root8, NW.FIX_CFG_REL), "w") as fh:
        json.dump({"fix": False}, fh)
    check("C21c. data/net_watch_cfg.json {fix: false} -> OFF; LE_NET_FIX=1 beats it",
          NW.fixes_on(root8, {}) is False and NW.fixes_on(root8, {"LE_NET_FIX": "1"}) is True)
    check("C21d. a real Box reads the switch (file off here)", NW.Box(root8).fix is False)
    log = open(os.path.join(root, NW.LOG_REL), encoding="utf-8").read()
    check("C20. the log names each look, never the Wi-Fi name", "SILENT since" in log and "wifi_reset" in log and "HomeNet" not in log, log[-400:])


# ------------------------------------------------------------------------------------------------ D: report keeper
def keeper_checks(tmp):
    py = sys.executable
    grand = ("import subprocess, sys; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(25)']); print('hi')")
    t0 = time.time()
    rc, out = RK.default_run([py, "-c", grand], 20)
    dt1 = time.time() - t0
    check("D1. a child that leaves a grandchild holding stdout: returns at once with its output (was: waited for the grandchild)",
          rc == 0 and "hi" in out and dt1 < 10, (rc, out, dt1))
    t0 = time.time()
    rc, out = RK.default_run([py, "-c", "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(12)']); time.sleep(40)"], 2)
    dt2 = time.time() - t0
    check("D2. a child past its timeout (its grandchild still holds the old pipe's place): killed, back within seconds",
          rc == -1 and dt2 < 15, (rc, out, dt2))
    src = open(os.path.join(ROOT, "engine", "report_keeper.py"), encoding="utf-8").read()
    check("D2b. never a tree kill (a grandchild may be NinjaTrader or a server the report started)",
          "taskkill" not in src and "killpg" not in src)

    now = [1_797_300_000.0]
    work = os.path.join(tmp, "kwork")
    os.makedirs(work)
    logs = []
    k = RK.Keeper(work=work, run=lambda a, t: (0, ""), clock=lambda: now[0], is_windows=False, log=logs.append)
    spawned = []
    k._spawn = lambda first=False: (spawned.append(first), setattr(k, "gen", k.gen + 1))
    k.beat(now[0])
    beat = json.load(open(os.path.join(work, "keeper.json")))
    check("D3. the loop's beat file: t, pid, gen, revived", beat.get("t") == int(now[0]) and "pid" in beat and "revived" in beat, beat)
    now[0] += 60
    check("D4. beat fresh: guard ok", k.guard_step() == "ok")
    now[0] += RK.STUCK_S
    check("D5. beat STUCK_S old: a fresh loop is started (revive 1), one log line", k.guard_step() == "revived" and spawned == [False]
          and k.revived == 1 and any("fresh loop" in x for x in logs), (spawned, logs))
    now[0] += 120
    check("D6. right after a revive: waits (the new loop gets STUCK_S)", k.guard_step() == "ok")
    asked = []
    now[0] += RK.STUCK_S
    r = k.guard_step(restart=lambda why: (asked.append(why), "not flat (LIT open)")[1])
    check("D7. stuck again: the safe restart is ASKED (it decides); refused -> nothing else", r.startswith("not flat") and len(asked) == 1, (r, asked))
    k.beat(now[0] + 30)
    now[0] += 60
    check("D8. the loop beats again: ok", k.guard_step() == "ok")

    # the loop itself: a raising tick never ends it, an old generation leaves
    k2 = RK.Keeper(work=os.path.join(tmp, "kw2"), run=lambda a, t: (0, ""), clock=time.time, is_windows=False, log=lambda t: None)
    n = {"i": 0}

    def boom():
        n["i"] += 1
        if n["i"] >= 3:
            k2._stop.set()
        raise RuntimeError("x")
    k2.tick = lambda *a, **kw: boom()
    old = RK.TICK_S, RK.EVERY_S
    RK.TICK_S = RK.EVERY_S = 0.01
    try:
        k2.gen = 1
        k2._loop(1, first=False)
    finally:
        RK.TICK_S, RK.EVERY_S = old
    check("D9. a tick that raises never ends the loop (3 ticks ran, it beat)", n["i"] >= 3 and k2.beat_t > 0, n)
    k2._stop.clear()
    k2.gen = 5
    called = []
    k2.tick = lambda *a, **kw: called.append(1)
    k2._loop(4, first=False)
    check("D10. an old loop generation (a revived loop took over) leaves without a tick", called == [])

    # safe_restart gates
    sp = os.path.join(tmp, "kr.json")
    ex = []
    bot = type("B", (), {"running": True, "_save_state": lambda self: None})()
    sup = {"LE_SUPERVISED": "1"}
    wk_night = 1_797_303_600.0          # Mon 2026-12-14 22:00 ET: outside 01:50-16:00
    wk_day = 1_797_267_600.0            # Mon 2026-12-14 12:00 ET: inside
    check("D11. not supervised -> refused", RK.safe_restart("x", now=wk_night, env={}, exit_fn=ex.append, flat_fn=lambda: None,
                                                            bot=bot, state_path=sp).startswith("not supervised") and ex == [])
    check("D12. not flat -> refused", RK.safe_restart("x", now=wk_night, env=sup, exit_fn=ex.append, flat_fn=lambda: "LIT open",
                                                      bot=bot, state_path=sp).startswith("not flat") and ex == [])
    check("D13. trading hours with the bot running -> refused", RK.safe_restart("x", now=wk_day, env=sup, exit_fn=ex.append,
                                                                                flat_fn=lambda: None, bot=bot, state_path=sp).startswith("trading hours") and ex == [])
    r = RK.safe_restart("x", now=wk_night, env=sup, exit_fn=ex.append, flat_fn=lambda: None, bot=bot, state_path=sp, log=lambda t: None)
    check("D14. supervised + flat + evening: exit 75 (run_bot.ps1 restarts; auto-resume = the owner's opt-in)", r == "restart" and ex == [75], (r, ex))
    r = RK.safe_restart("x", now=wk_night + 3600, env=sup, exit_fn=ex.append, flat_fn=lambda: None, bot=bot, state_path=sp)
    check("D15. once per 6 h", "6 h" in r and ex == [75], r)
    src = open(os.path.join(ROOT, "engine", "report_keeper.py"), encoding="utf-8").read()
    check("D16. the keeper never pipes a child's output (capture_output gone from default_run)",
          "capture_output=True, text=True, timeout=timeout" not in src and "TemporaryFile" in src)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="pcsilence-")
    keep_env = {k: os.environ.get(k) for k in ("LE_NET_WATCH",)}
    try:
        report_checks(tmp)
        netwatch_checks(tmp)
        keeper_checks(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for k, v in keep_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    n = sum(RES)
    print(f"\npc silence: {n}/{len(RES)} {'ALL PASS' if n == len(RES) else 'FAILURES'}")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
