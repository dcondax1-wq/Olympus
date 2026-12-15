"""Ingestor: tails the exporter's journal (engine/chronos/journal.py), stamps Python receipt, logs the waterfall, wakes waiters.

One daemon thread, stdlib only. Each pass (every 20 ms): list le_feed/chronos/bars-*.csv, read the bytes each file grew by,
take complete lines only (a half-written line waits for its '\\n'), parse, check sequence + duplicates, stamp py_recv_ms (one
wall-clock reading per file read), and for a new live bar: log it, keep it as the newest of its (root, tf), wake every waiter.
A file that shrank (rewritten) is read again from its start; its repeated lines are caught as duplicates / old seq numbers.

Waterfall log (append-only JSON lines, one file per UTC day, logs/chronos/wf-YYYYMMDD.jsonl):
    {"k": "bar",  root, tf, bar_open, seq, run, src, tick_exch_ms, tick_recv_ms, detect_ms, write_ms, py_recv_ms, dup, rev, gap}
    {"k": "hist", root, tf, bar_open, run, src, write_ms, py_recv_ms, note}      a history rewrite (no per-bar lines for it)
    {"k": "gap",  run, src, missing: [seq ...], t_ms}                             lost journal lines (never silent)
    {"k": "stale", root, tf, want_close, t_ms, late_s}                            a bar not here 20 s after its close (market open)
    {"k": "silent", t_ms, last_hb_ms} / {"k": "silent_end", t_ms, gap_s}          the add-on's 15 s heartbeat stopped / came back
    {"k": "start", run, src, note, t_ms}                                          a writer (re)started
The poll rows (hook.py) go to the same file.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import threading
import time

from . import journal

NAME = re.compile(r"^bars-(\d{8})-(.+)-([0-9a-f]{8})\.csv$")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(ROOT, "logs", "chronos")


def default_journal_dir() -> str:
    from engine.ninjatrader import FEED_DIR, default_folder
    return os.path.join(default_folder(), FEED_DIR, "chronos")


def cme_open(t: float) -> bool:
    """CME equity index futures hours: Sunday 18:00 ET to Friday 17:00 ET, a 17:00-18:00 ET break every day, then the bot's own
    holiday / early-close calendar (engine.cme_calendar.halted) when it is importable."""
    from zoneinfo import ZoneInfo
    et = dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York"))
    mod, wd = et.hour * 60 + et.minute, et.weekday()       # Monday 0 .. Sunday 6
    if wd == 5 or (wd == 6 and mod < 18 * 60) or (wd == 4 and mod >= 17 * 60) or 17 * 60 <= mod < 18 * 60:
        return False
    try:
        from engine.cme_calendar import halted
        return not halted(int(t))
    except Exception:
        return True


class Ingestor:
    def __init__(self, folder: str | None = None, log_dir: str | None = LOG_DIR, clock=time.time, poll_s: float = 0.02,
                 stale_grace_s: float = 20.0, hb_max_s: float = 45.0, market_open=cme_open, keep_days: int = 1):
        self.folder = folder or default_journal_dir()
        self.log_dir = log_dir
        self.clock = clock
        self.poll_s = poll_s
        self.stale_grace_s = stale_grace_s
        self.hb_max_s = hb_max_s
        self.market_open = market_open
        self.keep_days = keep_days
        self.tracker = journal.Tracker()
        self.files: dict = {}                       # path -> {"off": int, "buf": bytes}
        self.latest: dict = {}                      # (root, tf) -> newest live bar event
        self.recent = collections.deque(maxlen=4000)  # (counter, ev) of live non-duplicate bars
        self.lat = collections.deque(maxlen=20000)  # write_ms -> py_recv_ms of every live line (bars and heartbeats)
        self.counter = 0
        self.cond = threading.Condition()
        self.stop_ev = threading.Event()
        self.thread = None
        self.first = True
        self.last_hb_ms = None
        self.silent = False
        self.stale_told: set = set()
        self.last_stale_check = 0.0
        self.errors = 0
        self.last_error = None
        self.n = collections.Counter()

    # ------------------------------------------------------------------ reading
    def _now_ms(self) -> int:
        return int(self.clock() * 1000)

    def scan(self) -> list:
        """One pass over the journal folder. Returns the parsed events of this pass (annotated). Never raises."""
        out = []
        try:
            names = os.listdir(self.folder)
        except OSError:
            return out
        backlog = self.first
        self.first = False
        today = dt.datetime.utcfromtimestamp(self.clock()).strftime("%Y%m%d")
        oldest = (dt.datetime.utcfromtimestamp(self.clock()) - dt.timedelta(days=self.keep_days)).strftime("%Y%m%d")
        for name in sorted(names):
            m = NAME.match(name)
            if not m or m.group(1) < oldest:
                continue
            path = os.path.join(self.folder, name)
            try:
                st = os.stat(path)
                f = self.files.get(path)
                if f is None:
                    f = self.files[path] = {"off": 0, "buf": b"", "src": m.group(2), "day": m.group(1)}
                if st.st_size < f["off"]:
                    f["off"], f["buf"] = 0, b""       # rewritten / replaced: read again (repeats are caught as old seq)
                    self.n["file_reset"] += 1
                if st.st_size == f["off"]:
                    continue
                with open(path, "rb") as fh:
                    fh.seek(f["off"])
                    chunk = fh.read(st.st_size - f["off"] + 65536)
                recv = self._now_ms()
                f["off"] += len(chunk)
                data = f["buf"] + chunk
                *lines, f["buf"] = data.split(b"\n")
                for raw in lines:
                    ev = journal.parse_line(raw.decode("utf-8", "replace"))
                    if ev is None:
                        if raw.strip() and not raw.startswith(b"#"):
                            self.n["malformed"] += 1
                        continue
                    ev["src"] = f["src"]
                    ev["py_recv_ms"] = recv
                    ev["backlog"] = backlog
                    self._take(ev)
                    out.append(ev)
            except OSError as e:
                self.errors += 1
                self.last_error = f"{name}: {e.__class__.__name__}"
        return out

    def _take(self, ev: dict):
        self.tracker.add(ev)
        live = not ev["backlog"]
        if ev["gap"]:
            self._log({"k": "gap", "run": ev["run"], "src": ev["src"], "missing": ev["gap"][:200], "n": len(ev["gap"]),
                       "t_ms": ev["py_recv_ms"], "backlog": ev["backlog"]})
        if live and ev.get("write_ms") and not ev.get("old") and not ev["dup"]:
            self.lat.append((ev["kind"], ev["py_recv_ms"] - ev["write_ms"]))   # first delivery only (a re-read is not latency)
        k = ev["kind"]
        self.n[k] += 1
        if k == "hb":
            if self.silent and live:
                self._log({"k": "silent_end", "t_ms": ev["py_recv_ms"], "gap_s": round((ev["py_recv_ms"] - (self.last_hb_ms or 0)) / 1000, 1)})
                self.silent = False
            self.last_hb_ms = ev["py_recv_ms"] if live else (ev.get("write_ms") or self.last_hb_ms)
            return
        if k in ("start", "hist"):
            if live:
                self._log({"k": k, "root": ev.get("root"), "tf": ev.get("tf"), "bar_open": ev.get("bar_open"), "run": ev["run"],
                           "src": ev["src"], "write_ms": ev.get("write_ms"), "py_recv_ms": ev["py_recv_ms"], "note": ev.get("note")})
            if k == "hist" and ev.get("bar_open"):
                key = (ev["root"], int(ev["tf"]))
                cur = self.latest.get(key)
                if cur is None or int(ev["bar_open"]) > int(cur["bar_open"]):
                    self.latest[key] = {**ev, "kind": "hist"}
            return
        if live:
            self._log({"k": "bar", **{f: ev.get(f) for f in ("root", "tf", "bar_open", "seq", "run", "src", "tick_exch_ms",
                                                              "tick_recv_ms", "detect_ms", "write_ms", "py_recv_ms", "dup", "rev")},
                       "gap": len(ev["gap"])})
        if ev["dup"]:
            return
        key = (ev["root"], int(ev["tf"]))
        cur = self.latest.get(key)
        if cur is None or int(ev["bar_open"]) >= int(cur["bar_open"]):
            self.latest[key] = ev
        if live:
            with self.cond:
                self.counter += 1
                self.recent.append((self.counter, ev))
                self.cond.notify_all()

    # ------------------------------------------------------------------ stale / silent
    def check_stale(self, now: float | None = None) -> list:
        """A bar not in the journal 20 s after its close (market open, the writer seen in the last 2 h) = one 'stale' row per
        missing bar; the add-on's heartbeat older than 45 s = one 'silent' row until it beats again. Returns the new rows."""
        now = self.clock() if now is None else now
        rows = []
        for (root, tf), ev in list(self.latest.items()):
            if ev.get("kind") != "bar" or ev.get("backlog"):
                continue
            want_close = int(ev["bar_open"]) + 2 * 60 * tf          # the next bar's close
            late = now - want_close
            if late < self.stale_grace_s or now - (ev["py_recv_ms"] / 1000) > 7200:
                continue
            if not (self.market_open(now) and self.market_open(want_close - 60 * tf)):
                continue
            k = (root, tf, want_close)
            if k in self.stale_told:
                continue
            self.stale_told.add(k)
            rows.append({"k": "stale", "root": root, "tf": tf, "want_close": want_close, "t_ms": int(now * 1000),
                         "late_s": round(late, 1)})
        if self.last_hb_ms and not self.silent and now * 1000 - self.last_hb_ms > self.hb_max_s * 1000 and self.market_open(now):
            self.silent = True
            rows.append({"k": "silent", "t_ms": int(now * 1000), "last_hb_ms": self.last_hb_ms})
        if len(self.stale_told) > 5000:
            self.stale_told = {k for k in self.stale_told if k[2] > now - 86400}
        for r in rows:
            self._log(r)
        self.n["stale"] += sum(r["k"] == "stale" for r in rows)
        return rows

    # ------------------------------------------------------------------ waiting
    def wait_new(self, since: int, timeout: float, pred=None):
        """The first live, non-duplicate bar event after counter `since` that pred(ev) accepts, waiting up to timeout s;
        None on timeout. Never raises."""
        end = time.monotonic() + max(0.0, timeout)
        with self.cond:
            while True:
                for c, ev in self.recent:
                    if c > since and (pred is None or pred(ev)):
                        return ev
                left = end - time.monotonic()
                if left <= 0 or self.stop_ev.is_set():
                    return None
                self.cond.wait(min(left, 0.5))

    def healthy(self, now: float | None = None, max_age_s: float = 180.0) -> bool:
        """The thread runs and a live bar or heartbeat arrived in the last max_age_s: the journal can be trusted to wake."""
        now = self.clock() if now is None else now
        last = max([ev["py_recv_ms"] for ev in self.latest.values() if not ev.get("backlog")] + [self.last_hb_ms or 0])
        return bool(self.thread and self.thread.is_alive() and last and now * 1000 - last <= max_age_s * 1000)

    # ------------------------------------------------------------------ thread
    def _run(self):
        while not self.stop_ev.is_set():
            try:
                self.scan()
                t = self.clock()
                if t - self.last_stale_check >= 1.0:
                    self.last_stale_check = t
                    self.check_stale(t)
            except Exception as e:             # the reader never dies
                self.errors += 1
                self.last_error = f"{e.__class__.__name__}: {e}"[:200]
            self.stop_ev.wait(self.poll_s)

    def start(self):
        if self.thread is None or not self.thread.is_alive():
            self.stop_ev.clear()
            self.thread = threading.Thread(target=self._run, name="chronos-ingest", daemon=True)
            self.thread.start()
        return self

    def stop(self):
        self.stop_ev.set()
        with self.cond:
            self.cond.notify_all()
        if self.thread is not None:
            self.thread.join(timeout=2)

    # ------------------------------------------------------------------ log + status
    def _log(self, row: dict):
        if not self.log_dir:
            return
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            t = (row.get("py_recv_ms") or row.get("t_ms") or self._now_ms()) / 1000
            p = os.path.join(self.log_dir, "wf-" + dt.datetime.utcfromtimestamp(t).strftime("%Y%m%d") + ".jsonl")
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
        except Exception as e:
            self.errors += 1
            self.last_error = f"log: {e.__class__.__name__}"

    def status(self) -> dict:
        """Small dict for health: counts, lost lines, duplicates, stale bars, delivery p50 / p95 / max (exporter write ->
        Python receipt, ms) over the kept live lines."""
        lat = sorted(v for _, v in self.lat)
        return {"on": bool(self.thread and self.thread.is_alive()), "bars": self.tracker.n["bars"],
                "lost": self.tracker.n["lost"], "dups": self.tracker.n["dups"], "revs": self.tracker.n["revs"],
                "stale": self.n["stale"], "silent": self.silent, "errors": self.errors, "last_error": self.last_error,
                "deliver_ms": {"n": len(lat), "p50": pct(lat, 50), "p95": pct(lat, 95), "max": lat[-1] if lat else None}}


def pct(sorted_vals, p):
    if not sorted_vals:
        return None
    i = min(len(sorted_vals) - 1, max(0, int(round(p / 100 * (len(sorted_vals) - 1)))))
    return sorted_vals[i]
