"""The bar-ready gate: an event-driven, CONTENT-checked replacement for the fixed +2 s poll wait (OFF; nothing calls it unless
the lead wires it into engine/fast_entry or the poll loop).

Why the +2 s exists (research/night-1215/hermes/WHY_THE_WAIT.md): it is not an order-safety wait. It is a guess that by then
NinjaTrader has written (1) the closed 1m bar (appended to <ROOT>_1m.csv on the minute's first trade), (2) the new minute's
open (<ROOT>_1m_open.csv, which sizes a LIT entry like the backtest) and, at a 5m close, (3) the closed 5m bar. Polling before
they are there changes decisions (no signal this poll; or micros sized from the CISD close instead of the open: 27 of 120
2026 trades).

engine/fast_entry checks the files' mtimes. This gate checks what is IN them: the last COMPLETE line of the 1m file is the
minute that just closed, the open file names the new minute, at a 5m boundary the last complete 5m line is the 5m bar that
just closed, and (optional) partner roots (ES) with a fresh file show their closed 1m bar too. It reads ~256 bytes per file
per check, every 10 ms, and falls back to the usual +2 s at the latest: never later than today.
"""
from __future__ import annotations

import os
import time

FRESH_S = 600


def last_complete_time(path: str) -> int | None:
    """Bar open time (unix s) of the last line that ends with a newline (a half-appended line is ignored)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 512))
            tail = fh.read()
    except OSError:
        return None
    cut = tail.rfind(b"\n")
    if cut < 0:
        return None
    for ln in reversed(tail[:cut].split(b"\n")):
        f = ln.strip().split(b",")
        if len(f) >= 6:
            try:
                return int(float(f[0]))
            except ValueError:
                return None
    return None


def open_time(path: str) -> int | None:
    try:
        with open(path, encoding="utf-8") as fh:
            ln = [x for x in fh.read().splitlines() if x.strip()][-1]
        t, px = ln.split(",")[:2]
        return int(float(t)) if float(px) > 0 else None
    except (OSError, ValueError, IndexError):
        return None


def missing(feed_dir: str, root: str, boundary: int, partners=(), now=None) -> list:
    """[] = everything the poll at `boundary` needs is in the files; else what is missing."""
    b = int(boundary)
    out = []
    if last_complete_time(os.path.join(feed_dir, f"{root}_1m.csv")) != b - 60:
        out.append(f"{root} 1m bar {b - 60}")
    if open_time(os.path.join(feed_dir, f"{root}_1m_open.csv")) != b:
        out.append(f"{root} open {b}")
    if b % 300 == 0 and last_complete_time(os.path.join(feed_dir, f"{root}_5m.csv")) != b - 300:
        out.append(f"{root} 5m bar {b - 300}")
    t = time.time() if now is None else now
    for p in partners:
        path = os.path.join(feed_dir, f"{p}_1m.csv")
        try:
            fresh = t - os.path.getmtime(path) < FRESH_S
        except OSError:
            fresh = False
        if fresh and last_complete_time(path) != b - 60:
            out.append(f"{p} 1m bar {b - 60}")
    return out


def wait_ready(feed_dir: str, root: str, boundary: int, limit: float = 2.0, partners=(), clock=time.time, sleep=time.sleep,
               step: float = 0.01) -> dict:
    """Block until missing() is empty or boundary + limit. {"ready", "waited", "missing"}. Never raises."""
    t0 = float(clock())
    end = float(boundary) + float(limit)
    miss = ["?"]
    while True:
        try:
            miss = missing(feed_dir, root, boundary, partners)
        except Exception as e:  # noqa: BLE001
            miss = [f"error {e}"]
        if not miss or float(clock()) >= end:
            return {"ready": not miss, "waited": round(float(clock()) - t0, 3), "missing": miss}
        if sleep(step):
            return {"ready": False, "waited": round(float(clock()) - t0, 3), "missing": miss, "stopped": True}
