"""Run a suite's independent replays side by side (q-tests 2026-12-26). The same checks on the same bars; only the waiting is shared.

    fork_map(fn, items)      [fn(x) for x in items], each on a forked copy of this process (closures and loaded bars are inherited, nothing
                             is reloaded). Order kept, the first exception is raised here, what a copy printed is printed here in order.
    spawn(fn) -> .result()   one such copy started now and collected later (the parent works on meanwhile)
    run_parts(parts, res)    check() suites: each part on its own copy; what it appended to the suite's result list comes back, in order

Results must pickle (plain dicts and lists). LE_TEST_PROCS=1, or a system without fork (Windows), runs everything in this process, in order.
"""
from __future__ import annotations

import contextlib
import io
import multiprocessing as mp
import os
import sys
import traceback

PROCS = max(1, int(os.environ.get("LE_TEST_PROCS") or min(4, os.cpu_count() or 1)))
CAN = "fork" in mp.get_all_start_methods()


def _child(fn, args, conn):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            val = fn(*args)
        msg = (True, val, buf.getvalue())
    except BaseException:                       # noqa: BLE001 - handed to the parent, which raises it
        msg = (False, traceback.format_exc(), buf.getvalue())
    try:
        conn.send(msg)
    except Exception as e:                      # a result that does not pickle: say so instead of hanging
        conn.send((False, f"the result could not be sent back: {e!r}", buf.getvalue()))
    conn.close()


class Job:
    def __init__(self, fn, *args):
        self.done = None
        if not CAN or PROCS < 2:
            self.p = None
            self.fn, self.args = fn, args
            return
        sys.stdout.flush()
        ctx = mp.get_context("fork")
        self.r, w = ctx.Pipe(duplex=False)
        self.p = ctx.Process(target=_child, args=(fn, args, w), daemon=True)
        self.p.start()
        w.close()

    def result(self):
        if self.p is None:
            if self.done is None:
                self.done = (self.fn(*self.args),)
            return self.done[0]
        if self.done is None:
            try:
                self.done = self.r.recv()
            except EOFError:
                self.p.join()
                self.done = (False, f"the copy ended without a result (exit code {self.p.exitcode})", "")
            self.p.join()
            if self.done[2]:
                print(self.done[2], end="", flush=True)
        ok, val, _ = self.done
        if not ok:
            raise RuntimeError("in a forked copy:\n" + val)
        return val


def spawn(fn, *args) -> Job:
    return Job(fn, *args)


def fork_map(fn, items, procs=None):
    items, n = list(items), max(1, procs or PROCS)
    if not CAN or n < 2 or len(items) < 2:
        return [fn(x) for x in items]
    out, live, nxt = [None] * len(items), {}, 0
    from multiprocessing.connection import wait
    jobs = [None] * len(items)
    while nxt < len(items) or live:
        while nxt < len(items) and len(live) < n:
            jobs[nxt] = Job(fn, items[nxt])
            live[jobs[nxt].r] = nxt
            nxt += 1
        for r in wait(list(live)):
            i = live.pop(r)
            j = jobs[i]
            try:
                j.done = r.recv()
            except EOFError:
                j.p.join()
                j.done = (False, f"the copy ended without a result (exit code {j.p.exitcode})", "")
            j.p.join()
    for i, j in enumerate(jobs):                # printed and raised in the items' order
        if j.done[2]:
            print(j.done[2], end="", flush=True)
        if not j.done[0]:
            raise RuntimeError("in a forked copy:\n" + j.done[1])
        out[i] = j.done[1]
    return out


def chunks(items, n):
    """items cut into at most n runs of neighbours (days in a row share the engine's market cache)."""
    items = list(items)
    n = max(1, min(n, len(items)))
    k, m = divmod(len(items), n)
    out, a = [], 0
    for i in range(n):
        b = a + k + (i < m)
        out.append(items[a:b])
        a = b
    return out


def run_parts(parts, res):
    """parts: functions that call the suite's check(). Each one's new entries of `res` (the suite's result list) are added here in order."""
    def one(fn):
        a = len(res)
        fn()
        return res[a:]
    if not CAN or PROCS < 2:
        for fn in parts:
            fn()
        return
    for got in fork_map(one, parts):
        res.extend(got)
