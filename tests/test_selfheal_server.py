"""SELF-HEAL's "bot server down" alarm is trustworthy (night-1215-selfheal; engine/self_heal.fix_server / server_check).

    python -X utf8 -m tests.test_selfheal_server       (temp folders, fake probes, one tiny local HTTP server; no network)

2026-12-14 16:32 ET the board said "Self-heal could not fix: the bot server does not answer while it should run" while the
report's own posts at 16:20 and 16:35 ET both showed the server up (a busy sync /api/health/ping missed self-heal's 4 s probe).

 a. the 12-14 replay: the probe misses, the report run seconds before saw the server answer -> NO alarm, no board event.
 b. a busy moment with no report record: the first probes miss, a retry answers within the window -> nothing.
 c. the server's own fresh heartbeat while the report's probe has failed only briefly -> no alarm; failing 10+ min = hung -> alarm.
 d. an update restart / supervisor start a moment ago: given the start window; answers -> nothing; still silent -> "starting" info
    (no alarm); a crash loop (repeated exits) is never "starting" -> alarm.
 e. TRULY dead (no answer, the report saw it down, stale heartbeat, no start): the alarm fires in the SAME run, within the 30 s
    retry window, one board event, no phone push (the report pushes "bot down") - as before.
 f. a stale report record (20 min old) never vouches; stopped on purpose (no autostart.json) stays silent.
 g. the real probe: /api/health/alive answers -> up; a closed port -> down quickly; the supervisor's own port is probed too.
"""
from __future__ import annotations

import datetime as dt
import http.server
import json
import os
import shutil
import socket
import tempfile
import threading
import time
from zoneinfo import ZoneInfo

from engine import self_heal as SH

ET = ZoneInfo("America/New_York")
RES = []
T1214 = dt.datetime(2026, 12, 14, 16, 32, 10, tzinfo=ET).timestamp()     # the false alarm's run


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  ({str(info)[:400]})"))


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def sup_log(root, lines):
    """logs/server-*.log with supervisor lines [(t, text)] (the supervisor writes the PC's local time)."""
    os.makedirs(os.path.join(root, "logs"), exist_ok=True)
    with open(os.path.join(root, "logs", "server-20261214.log"), "w", encoding="utf-8") as fh:
        for t, x in lines:
            fh.write(f"[supervisor] {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t))} {x}\n")


class Probe:
    """A fake server probe: answers from the n-th call on (None = never); counts calls and waits."""

    def __init__(self, answer_from=None):
        self.n, self.answer_from, self.waited = 0, answer_from, 0.0

    def ping(self):
        self.n += 1
        return self.answer_from is not None and self.n >= self.answer_from

    def wait(self, s):
        self.waited += s


def fresh_root(tmp, name, autostart=True):
    root = os.path.join(tmp, name)
    os.makedirs(os.path.join(root, "data"), exist_ok=True)
    if autostart:
        wj(os.path.join(root, "data", "autostart.json"), {"mode": "live"})
    return root


def ctx(root, now, probe, apply=False):
    return SH.Ctx(root=root, now=now, apply=apply, ping=probe.ping, wait=probe.wait, procs=[(1, "explorer.exe")], nt=None,
                  temp="", pkgs={}, env={})


def st(items):
    return [i["status"] for i in items if i["fault"] == "server"]


# ------------------------------------------------------------------------------------------------ a. the 12-14 replay
def test_replay_1214(tmp):
    root = fresh_root(tmp, "a")
    # this run's report (the 16:35 post was built from it) and the 16:20 run both saw the server answer; the bot beat at 16:31
    wj(os.path.join(root, "data", "pc_report", "last.json"), {"t": int(T1214 - 95), "server": True, "ok": True})
    wj(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {"t": int(T1214 - 70), "running": True, "every_s": 60})
    p = Probe(None)                                       # self-heal's own probe misses every time (the busy sync route)
    r = SH.fix_server(ctx(root, T1214, p))
    check("a. 12-14 16:32 replay: no 'need' (the report saw it answer 95 s before)", st(r) == ["info"] and "report" in r[0]["text"], r)
    check("a. ... and no retry wait spent (the vouch is read first)", p.waited == 0, p.waited)
    seen = []
    res = SH.heal(ctx(root, T1214, p, apply=True), board=lambda *a: seen.append(a) or True, push=lambda m: True, disk_free=40.0)
    check("a. heal() on the 12-14 replay: no board event 'Self-heal could not fix'",
          not any("server" in str(a) for a in seen) and not any(i["fault"] == "server" for i in res["need"]), (seen, res["need"]))


# ------------------------------------------------------------------------------------------------ b. a busy moment
def test_busy(tmp):
    root = fresh_root(tmp, "b")
    p = Probe(3)
    r = SH.fix_server(ctx(root, T1214, p))
    check("b. misses twice, answers on the 3rd probe: nothing", r == [], r)
    check("b. ... after 10 s of the retry window", p.waited == 2 * SH.SERVER_RETRY_EVERY_S, p.waited)


# ------------------------------------------------------------------------------------------------ c. the heartbeat vouch
def test_hb(tmp):
    root = fresh_root(tmp, "c")
    wj(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {"t": int(T1214 - 40), "running": True, "every_s": 60})
    wj(os.path.join(root, "data", "pc_report", "probe.json"), {"fail_since": int(T1214 - 60)})
    r = SH.fix_server(ctx(root, T1214, Probe(None)))
    check("c. own heartbeat 40 s old, the probe failing 60 s: no alarm (info)", st(r) == ["info"] and "heartbeat" in r[0]["text"], r)
    wj(os.path.join(root, "data", "pc_report", "probe.json"), {"fail_since": int(T1214 - 700)})
    r = SH.fix_server(ctx(root, T1214, Probe(None)))
    check("c. the probe failing 700 s with a beating thread (hung loop): alarm", st(r) == ["need"], r)
    wj(os.path.join(root, "data", "pc_report", "probe.json"), {"fail_since": None})
    wj(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {"t": int(T1214 - 40), "running": False, "every_s": 60})
    r = SH.fix_server(ctx(root, T1214, Probe(None)))
    check("c. a heartbeat that says not running never vouches: alarm", st(r) == ["need"], r)


# ------------------------------------------------------------------------------------------------ d. starting up
def test_starting(tmp):
    root = fresh_root(tmp, "d")
    sup_log(root, [(T1214 - 7200, "supervisor pid 4242 starting; port 8766; python py; env"),
                   (T1214 - 7190, "starting server.py (attempt after 0 consecutive short runs)"),
                   (T1214 - 40, "server updated itself (code 75); starting the new version now")])
    check("d. starting_up sees the update restart 40 s ago", "update restart" in (SH.starting_up(root, T1214) or ""),
          SH.starting_up(root, T1214))
    p = Probe(12)                                         # opens its port ~60 s later: past the plain 30 s window
    r = SH.fix_server(ctx(root, T1214, p))
    check("d. update restart, answers after 60 s: nothing (the start window)", r == [] and p.waited > SH.SERVER_RETRY_S, (r, p.waited))
    p = Probe(None)
    r = SH.fix_server(ctx(root, T1214, p))
    check("d. update restart, still silent after the start window: 'starting' info, no alarm",
          st(r) == ["info"] and "starting" in r[0]["text"] and p.waited <= SH.SERVER_START_WAIT_S + SH.SERVER_RETRY_EVERY_S, (r, p.waited))
    sup_log(root, [(T1214 - 500, "server exited with code 1 after 4 s; restarting in 5 s"),
                   (T1214 - 300, "server exited with code 1 after 4 s; restarting in 5 s"),
                   (T1214 - 100, "server exited with code 1 after 4 s; restarting in 5 s"),
                   (T1214 - 90, "starting server.py (attempt after 3 consecutive short runs)")])
    r = SH.fix_server(ctx(root, T1214, Probe(None)))
    check("d. a crash loop (3 exits in 10 min) is never 'starting': alarm", st(r) == ["need"], r)
    sup_log(root, [(T1214 - 900, "supervisor pid 4242 starting; port 8766; python py; env")])
    check("d. a supervisor start 15 min ago is not 'starting'", SH.starting_up(root, T1214) is None)


# ------------------------------------------------------------------------------------------------ e. truly dead
def test_dead(tmp):
    root = fresh_root(tmp, "e")
    wj(os.path.join(root, "data", "pc_report", "last.json"), {"t": int(T1214 - 60), "server": False, "ok": True})
    wj(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), {"t": int(T1214 - 1500), "running": True, "every_s": 60})
    sup_log(root, [(T1214 - 9000, "supervisor pid 4242 starting; port 8766; python py; env")])
    p = Probe(None)
    r = SH.fix_server(ctx(root, T1214, p))
    check("e. truly dead: 'need' with the BOTS_BACK step in the same run", st(r) == ["need"] and "BOTS_BACK" in r[0]["step"], r)
    check("e. ... decided within the 30 s retry window", SH.SERVER_RETRY_S <= p.waited <= SH.SERVER_RETRY_S + SH.SERVER_RETRY_EVERY_S, p.waited)
    seen, pushed = [], []
    res = SH.heal(ctx(root, T1214, Probe(None), apply=True), board=lambda *a: seen.append(a) or True,
                  push=lambda m: pushed.append(m) or True, disk_free=40.0)
    srv = [a for a in seen if (a[3] or {}).get("fault") == "server"]
    check("e. heal(): ONE board event 'Self-heal could not fix: the bot server does not answer', no phone push for it",
          len(srv) == 1 and "could not fix: the bot server does not answer" in srv[0][2]
          and not any("server" in str(m.get("key")) for m in pushed), (seen, pushed))
    seen.clear()
    SH.heal(ctx(root, T1214 + 3600, Probe(None), apply=True), board=lambda *a: seen.append(a) or True, push=lambda m: True, disk_free=40.0)
    check("e. still dead an hour later: no second event the same day", not any((a[3] or {}).get("fault") == "server" for a in seen), seen)


# ------------------------------------------------------------------------------------------------ f. stale record / stopped
def test_stale(tmp):
    root = fresh_root(tmp, "f")
    wj(os.path.join(root, "data", "pc_report", "last.json"), {"t": int(T1214 - 1200), "server": True})
    r = SH.fix_server(ctx(root, T1214, Probe(None)))
    check("f. a 20-min-old report 'up' never vouches: alarm", st(r) == ["need"], r)
    root2 = fresh_root(tmp, "f2", autostart=False)
    p = Probe(None)
    check("f. stopped on purpose (no autostart.json): nothing, no probe", SH.fix_server(ctx(root2, T1214, p)) == [] and p.n == 0)


# ------------------------------------------------------------------------------------------------ g. the real probe
class _H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        code = 200 if self.path == "/api/health/alive" else 404
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *a):
        pass


def _free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def test_probe(tmp):
    srv = http.server.HTTPServer(("127.0.0.1", 0), _H)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        check("g. /api/health/alive answers (ping would 404): up", SH.ping_server(port, tries=1) is True)
        dead = _free_port()
        t0 = time.monotonic()
        check("g. a closed port: down", SH.ping_server(dead, tries=1) is False)
        check("g. ... quickly (no long timeout on a refused port)", time.monotonic() - t0 < 3, time.monotonic() - t0)
        root = fresh_root(tmp, "g")
        sup_log(root, [(time.time() - 60, f"supervisor pid 4242 starting; port {port}; python py; env")])
        check("g. server_ports: the supervisor's port first, then PORT", SH.server_ports(root, dead) == [port, dead], SH.server_ports(root, dead))
        c = SH.Ctx(root=root, now=time.time(), env={}, nt=None, temp="", pkgs={}, procs=[(1, "x")])
        check("g. the default probe finds the server on the supervisor's port", c.ping() is True)
    finally:
        srv.shutdown()


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="leshs_")
    try:
        for fn in (test_replay_1214, test_busy, test_hb, test_starting, test_dead, test_stale, test_probe):
            try:
                fn(tmp)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                check(f"{fn.__name__} ran without a crash", False, f"{e.__class__.__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = all(RES)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if ok else "  FAILURES"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
