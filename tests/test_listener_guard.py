"""night-pcfix (2026-12-10): the web port never dies silently (engine/listener_guard.py, engine/hang_guard.py, engine/deadman.py).

    python -X utf8 -m tests.test_listener_guard          (~5 s: one real uvicorn server on a free local port, fakes otherwise)

a. loop_choice: Windows + uvicorn with loop factories -> the selector loop; Linux / LE_SELECTOR_LOOP=0 / an old uvicorn -> "auto"
   (never a custom string an old uvicorn would refuse at start); the installed uvicorn resolves the string to SelectorEventLoop.
b. The Dec 9 fault replayed on a REAL uvicorn server run with that loop string: the listening socket's accept raises
   OSError(WinError 64) once -> the port keeps answering (the proactor closed it), and logs/listener_fault.json names it.
c. The proactor's own "Accept failed on a socket" context -> recorded as closed=True; the previous handler still runs; anything
   that is not an accept failure is not recorded.
d. hang_guard: a closed port (refused) + the record -> the restart line says "Cause: web port closed: Accept failed (... WinError
   64 ...)" (was: no cause at all); refused without a record -> "web port closed while the server process runs"; a real stack
   still says "Stuck at"; a trade open -> still NOT restarted. port_refused() on a real closed / open port.
e. deadman.why_down names it while fresh (< 1 h), not after; server.py runs uvicorn with the chosen loop + installs the recorder.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import listener_guard as LG  # noqa: E402
from engine import hang_guard as HG  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


WIN64 = OSError(64, "The specified network name is no longer available")


class FlakySock(socket.socket):
    """A listening socket whose accept() fails like Dec 9 22:28 a set number of times, then works."""
    fails = 1

    def accept(self):
        if FlakySock.fails > 0:
            FlakySock.fails -= 1
            raise OSError(64, "The specified network name is no longer available")
        return super().accept()


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def get(port, path="/", timeout=5.0):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout) as r:
            return r.status
    except Exception as e:  # noqa: BLE001
        return e.__class__.__name__


def test_choice():
    import uvicorn

    class Old:              # uvicorn < 0.36: setup_event_loop, no get_loop_factory (a custom loop string = KeyError at start)
        pass

    check("a1 Linux keeps uvicorn's own loop", LG.loop_choice("linux", {})[0] == "auto")
    check("a2 Windows + uvicorn with loop factories -> selector loop", LG.loop_choice("win32", {}, uvicorn.Config)[0] == LG.SELECTOR)
    check("a3 Windows + an old uvicorn -> 'auto' (never a string it would refuse)", LG.loop_choice("win32", {}, Old)[0] == "auto")
    check("a4 LE_SELECTOR_LOOP=0 = the rollback (uvicorn's own loop)",
          LG.loop_choice("win32", {"LE_SELECTOR_LOOP": "0"}, uvicorn.Config)[0] == "auto")
    fac = uvicorn.Config(app=lambda *a: None, loop=LG.SELECTOR).get_loop_factory()
    lp = fac()
    try:
        check("a5 the installed uvicorn resolves the string to asyncio.SelectorEventLoop", fac is asyncio.SelectorEventLoop
              and isinstance(lp, asyncio.SelectorEventLoop), fac)
    finally:
        lp.close()


def test_real_server(tmp):
    import uvicorn

    async def app(scope, receive, send):
        if scope["type"] != "http":
            return
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
        await send({"type": "http.response.body", "body": b"ok"})

    port = free_port()
    sock = FlakySock(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("127.0.0.1", port))
    sock.listen(16)
    sock.setblocking(False)
    FlakySock.fails = 1
    import logging
    alog = logging.getLogger("asyncio")
    keep_lvl = alog.level
    alog.setLevel(logging.CRITICAL)        # the expected traceback of the injected accept failure stays out of the test output
    cfg = uvicorn.Config(app, loop=LG.SELECTOR, log_level="critical", lifespan="off")
    srv = uvicorn.Server(cfg)

    async def started():               # the server.py startup hook's job: the recorder on the running loop
        LG.install(asyncio.get_running_loop(), root=tmp)
        await srv.serve(sockets=[sock])

    th = threading.Thread(target=lambda: asyncio.run(started(), loop_factory=cfg.get_loop_factory())
                          if sys.version_info >= (3, 12) else asyncio.run(started()), daemon=True)
    th.start()
    try:
        for _ in range(100):
            if srv.started:
                break
            time.sleep(0.05)
        first = get(port, timeout=3.0)          # this connection meets the failing accept (it may still be served by the retry)
        second = get(port)
        third = get(port)
        rec = LG.last(tmp)
        check("b1 a failed accept (WinError 64) on the selector loop: the port keeps answering", second == 200 and third == 200,
              (first, second, third))
        check("b2 logs/listener_fault.json names it (accept error, port kept)", bool(rec) and "64" in str(rec.get("exc"))
              and rec.get("closed") is False and "SelectorEventLoop" in str(rec.get("loop")), rec)
    finally:
        srv.should_exit = True
        th.join(timeout=10)
        alog.setLevel(keep_lvl)
        try:
            sock.close()
        except OSError:
            pass


def test_proactor_context(tmp):
    d = os.path.join(tmp, "pc")
    lp = asyncio.new_event_loop()
    seen = []
    try:
        lp.set_exception_handler(lambda l, c: seen.append(c.get("message")))
        LG.install(lp, root=d)
        lp.call_exception_handler({"message": "Accept failed on a socket", "exception": WIN64, "socket": None})
        rec = LG.last(d)
        check("c1 the proactor's 'Accept failed on a socket' -> recorded as closed", bool(rec) and rec.get("closed") is True
              and "64" in rec.get("exc", ""), rec)
        check("c2 the previous handler still runs (the log line stays as before)", seen == ["Accept failed on a socket"], seen)
        os.remove(os.path.join(d, LG.FAULT_REL))
        lp.call_exception_handler({"message": "Task exception was never retrieved", "exception": ValueError("x")})
        lp.call_exception_handler({"message": "Exception in callback foo()", "exception": OSError(5, "io")})
        check("c3 other errors are not recorded", LG.last(d) is None and len(seen) == 3, seen)
        check("c4 describe() is one line naming the cause", LG.describe(d) == "")
        LG.record({"message": "Accept failed on a socket", "exception": WIN64}, "ProactorEventLoop", d)
        check("c5 describe(): 'web port closed: Accept failed (OSError: ...)'",
              LG.describe(d).startswith("web port closed: Accept failed (OSError: [Errno 64]"), LG.describe(d))
        check("c6 an old record (> 6 h) is not a cause now", LG.last(d, now=time.time() + 7 * 3600) is None)
        t0 = time.time()                       # red team: an accept-error storm writes the file at most once a minute
        ds = os.path.join(tmp, "storm")

        class _H:                              # the selector loop's context: the failing callback's handle
            def __repr__(self):
                return "<Handle BaseSelectorEventLoop._accept_connection(...)>"
        sel = {"message": "Exception in callback BaseSelectorEventLoop._accept_connection(...)", "exception": WIN64, "handle": _H()}
        n = [LG.record(sel, "SelectorEventLoop", ds, now=t0 + i) for i in range(20)]
        check("c7 20 identical accept errors in 20 s = ONE file write", sum(1 for r in n if r) == 1, n)
        r2 = LG.record({"message": "Accept failed on a socket", "exception": WIN64}, "ProactorEventLoop", ds, now=t0 + 21)
        r3 = LG.record(sel, "SelectorEventLoop", ds, now=t0 + 90)
        check("c8 a different fault (the port closed) is written at once; the same one again after a minute", bool(r2) and bool(r3)
              and r2.get("closed") is True, (r2, r3))
    finally:
        lp.close()


def et(y, m, d, hh, mm=0) -> float:
    return dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp()


class World:
    def __init__(self, tmp, t0, refused=False, flat=None, stacks=None):
        self.t = [t0]
        self.up, self.kills, self.sent, self.refused, self.flat = True, [], [], refused, flat
        self.g = HG.Guard(4242, 8766, root=tmp, clock=lambda: self.t[0], ping_fn=lambda: self.up, alive_fn=lambda: True,
                          kill_fn=lambda: self.kills.append(self.t[0]) or True, flat_fn=lambda: self.flat,
                          notify=lambda ti, b, k: self.sent.append((ti, b, k)), state_path=os.path.join(tmp, "hg.json"),
                          stacks=stacks or os.path.join(tmp, "no_stacks.txt"), refused_fn=lambda: self.refused)

    def run(self, seconds):
        out = []
        end = self.t[0] + seconds
        while self.t[0] < end and not self.g.done:
            out.append(self.g.step())
            self.t[0] += HG.CHECK_S
        return out


def test_hang_guard(tmp):
    import engine.board_events as BE
    keep = BE.emit
    boards = []
    BE.emit = lambda *a, **k: boards.append(a)
    try:
        d = os.path.join(tmp, "hg1")
        os.makedirs(d)
        t0 = et(2026, 12, 9, 21, 0)
        w = World(d, t0, refused=True)
        w.run(600)
        w.up = False
        w.t[0] = et(2026, 12, 9, 22, 28)
        LG.record({"message": "Accept failed on a socket", "exception": WIN64}, "ProactorEventLoop", d, now=w.t[0] - 5)
        out = w.run(400)
        body = w.sent[-1][1] if w.sent else ""
        st = json.load(open(os.path.join(d, "hg.json")))
        check("d1 Dec 9 replay: port closed + flat -> restarted, the line names the cause", out[-1] == "restarted"
              and "Cause: web port closed: Accept failed" in body and "64" in body, (out[-3:], body))
        check("d2 hang_guard.json keeps the cause (where) for Claude", "Accept failed" in str(st["last"]["where"]), st)
        check("d3 the board line says 'cause:'", any("cause: web port closed" in str(a[2]) for a in boards), boards)

        d = os.path.join(tmp, "hg2")
        os.makedirs(d)
        w = World(d, t0, refused=True)
        w.run(600)
        w.up = False
        out = w.run(400)
        check("d4 refused, no record -> 'web port closed while the server process runs'", out[-1] == "restarted"
              and "Cause: web port closed while the server process runs" in w.sent[-1][1], w.sent)

        d = os.path.join(tmp, "hg3")
        os.makedirs(d)
        w = World(d, t0, refused=False)
        w.run(600)
        w.up = False
        out = w.run(400)
        check("d5 a timeout (frozen loop), no stack, no record -> no invented cause", out[-1] == "restarted"
              and "Cause:" not in w.sent[-1][1] and "Stuck at" not in w.sent[-1][1], w.sent)

        d = os.path.join(tmp, "hg4")
        os.makedirs(d)
        stacks = os.path.join(d, "stacks.txt")
        w = World(d, t0, refused=True, stacks=stacks)
        w.run(600)
        w.up = False
        w.t[0] += 60
        with open(stacks, "w") as fh:
            fh.write('Thread 0x1 (most recent call first):\n  File "C:\\bot\\engine\\live.py", line 42 in poll\n')
        out = w.run(400)
        check("d6 a real stack still says 'Stuck at' (the stack wins)", out[-1] == "restarted" and "Stuck at" in w.sent[-1][1]
              and "Cause:" not in w.sent[-1][1], w.sent)

        d = os.path.join(tmp, "hg5")
        os.makedirs(d)
        w = World(d, t0, refused=True, flat="LIT has a trade open")
        w.run(600)
        w.up = False
        LG.record({"message": "Accept failed on a socket", "exception": WIN64}, "ProactorEventLoop", d, now=w.t[0])
        out = w.run(600)
        check("d7 a trade may be open: still NOT restarted, one line with the cause", "restarted" not in out and not w.kills
              and len(w.sent) == 1 and "Cause: web port closed" in w.sent[0][1], (out[-2:], w.sent))
    finally:
        BE.emit = keep
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(1)
    p = s.getsockname()[1]
    check("d8 port_refused: a listening port is not refused", HG.port_refused(p) is False)
    s.close()
    check("d9 port_refused: a closed port is refused", HG.port_refused(p) is True)


def test_deadman_why(tmp):
    from engine import deadman as DM
    d = os.path.join(tmp, "dm")
    os.makedirs(os.path.join(d, "logs"))
    now = time.time()
    LG.record({"message": "Accept failed on a socket", "exception": WIN64}, "ProactorEventLoop", d, now=now - 120)
    why = DM.why_down(d, now)
    check("e1 the dead-man's why names the closed port first", why.startswith("port closed ") and "64" in why, why)
    check("e2 ... and not after an hour", "port closed" not in DM.why_down(d, now + 3700), DM.why_down(d, now + 3700))
    src = open(os.path.join(ROOT, "server.py"), encoding="utf-8").read()
    check("e3 server.py runs uvicorn with listener_guard's loop choice", "_lg.loop_choice()" in src
          and 'log_level="warning", loop=_loop)' in src)
    i_start, i_watch = src.find("def _autostart_startup"), src.find("_listener_watch()  ")
    check("e4 server.py installs the recorder at startup (after the crash-loop net)", i_start > 0 and i_watch > i_start
          and src.find("crash_start()", i_start) < i_watch, (i_start, i_watch))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_listener_")
    try:
        test_choice()
        test_real_server(tmp)
        test_proactor_context(tmp)
        test_hang_guard(tmp)
        test_deadman_why(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n_ok = sum(RES)
    print(f"\n{n_ok}/{len(RES)} passed")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
