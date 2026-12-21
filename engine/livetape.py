"""LIVE TAPE + BOOK (night-1221-quantview): the newest NQ prints and the top-10 book for the Quant Terminal (nq/terminal.html) on the
PC's PRIVATE link only. Market data only: no account, no order, no position, no secret in it.

Where it comes from: ninjatrader/LE_TickRec.cs (the read-only tick recorder) appends every NQ trade with the bid / ask in force to
  Documents\\NinjaTrader 8\\le_ticks\\<ROOT>_<YYYY-MM-DD>.csv          (t_ms,price,size,bid,ask)
and, with depth on, the top 10 levels each side on change (at most 4 a second) to
  Documents\\NinjaTrader 8\\le_ticks\\depth\\<ROOT>_<YYYY-MM-DD>.csv   (t_ms,bp,bd1..10,bs1..10,ad1..10,as1..10; bp = best bid,
                                                                     bdN / adN = ticks below / above bp, bsN / asN = sizes)
Cheap (red team worry: CPU / IO on the trading PC): each answer reads only the LAST TAIL_TRADES / TAIL_DEPTH bytes of today's two
files (never the whole day), plain Python (no pandas), and is cached for CACHE_S per (file size, mtime), so several open pages
cost one read a second. Nothing runs unless someone is looking.
Private: serve() answers only the PC itself or the owner's Tailscale link (engine/live_site.private_why), anything else 403.
Read only: it never writes anywhere, never touches NinjaTrader's incoming folder, and imports nothing that can trade.

Answer: {v, day, prints [[t_ms, px, size, side +1 buy / -1 sell]] newer than ?since (at most MAX_PRINTS), book {t, bids [[px, size]],
asks [[px, size]]} or null, books [{t, l [[px, size]...]}] one snapshot per HEAT_STEP_MS (the heatmap) or [], asof}.

    python -X utf8 -m engine.livetape selftest
Tests: tests/test_livetape.py.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
TICK = 0.25
ROOTS = ("NQ", "MNQ")
TAIL_TRADES = 160_000        # bytes from the end of today's trade file (~4k prints)
TAIL_DEPTH = 320_000         # bytes from the end of today's depth file (~2k snapshots, a few minutes)
MAX_PRINTS = 600
HEAT_STEP_MS = 5000
MAX_BOOKS = 240              # 20 minutes at one snapshot per 5 s
CACHE_S = 1.0
VERSION = 1
_CACHE: dict = {}


def et_day(t: float) -> str:
    return dt.datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d")


def nt_dir() -> str | None:
    """Documents\\NinjaTrader 8 (engine/livefp.nt_dir's rule; OLYMPUS_NT_DIR overrides for tests)."""
    o = os.environ.get("OLYMPUS_NT_DIR")
    if o:
        return o
    home = os.path.expanduser("~")
    for p in (os.path.join(home, "Documents", "NinjaTrader 8"), os.path.join(home, "OneDrive", "Documents", "NinjaTrader 8")):
        if os.path.isdir(p):
            return p
    return None


def _file(nd: str | None, day: str, sub: str = "") -> str | None:
    if not nd:
        return None
    for r in ROOTS:
        p = os.path.join(nd, "le_ticks", sub, f"{r}_{day}.csv") if sub else os.path.join(nd, "le_ticks", f"{r}_{day}.csv")
        if os.path.isfile(p):
            return p
    return None


def tail_lines(path: str, nbytes: int) -> list:
    """The complete lines in the last nbytes of a file (the first, possibly cut, line dropped unless the read started at 0)."""
    size = os.path.getsize(path)
    start = max(0, size - nbytes)
    with open(path, "rb") as fh:
        fh.seek(start)
        raw = fh.read(nbytes)
    lines = raw.decode("utf-8", "replace").split("\n")
    if start > 0 and lines:
        lines = lines[1:]
    if lines and not raw.endswith(b"\n"):
        lines = lines[:-1]                             # a line still being written
    return [ln.strip() for ln in lines if ln.strip()]


def parse_prints(lines: list) -> list:
    """[[t_ms, px, size, side]]: quote rule (px >= ask buy, px <= bid sell), inside the spread / no quote the tick rule."""
    out, last_px, last_side = [], None, 0
    for ln in lines:
        p = ln.split(",")
        if len(p) < 3:
            continue
        try:
            t, px, sz = int(float(p[0])), float(p[1]), int(float(p[2]))
            bid = float(p[3]) if len(p) > 3 and p[3] else 0.0
            ask = float(p[4]) if len(p) > 4 and p[4] else 0.0
        except ValueError:
            continue                                   # the header, a torn line
        if px <= 0 or sz <= 0:
            continue
        if ask > 0 and px >= ask:
            side = 1
        elif bid > 0 and px <= bid:
            side = -1
        elif last_px is not None and px > last_px:
            side = 1
        elif last_px is not None and px < last_px:
            side = -1
        else:
            side = last_side or 1
        out.append([t, px, sz, side])
        last_px, last_side = px, side
    return out


def parse_book(line: str, levels: int = 10):
    """(t_ms, bids [[px, size]], asks [[px, size]]) from one depth line, or None."""
    p = line.split(",")
    if len(p) < 2 + 4 * levels:
        return None
    try:
        t, bp = int(float(p[0])), float(p[1])
        g = [[int(float(v)) if v not in ("", "-1") else -1 for v in p[2 + k * levels: 2 + (k + 1) * levels]] for k in range(4)]
    except ValueError:
        return None
    bd, bs, ad, as_ = g
    bids = [[round(bp - bd[i] * TICK, 2), bs[i]] for i in range(levels) if bd[i] >= 0 and bs[i] > 0]
    asks = [[round(bp + ad[i] * TICK, 2), as_[i]] for i in range(levels) if ad[i] >= 0 and as_[i] > 0]
    return t, bids, asks


def snapshot(nd: str | None, day: str, since_ms: int = 0) -> dict:
    out = {"v": VERSION, "day": day, "prints": [], "book": None, "books": [], "asof": None}
    tf = _file(nd, day)
    if tf:
        pr = parse_prints(tail_lines(tf, TAIL_TRADES))
        if pr:
            out["asof"] = pr[-1][0]
        out["prints"] = [r for r in pr if r[0] > since_ms][-MAX_PRINTS:]
    df = _file(nd, day, "depth")
    if df:
        books, last_bucket, newest = [], None, None
        for ln in tail_lines(df, TAIL_DEPTH):
            b = parse_book(ln)
            if not b:
                continue
            newest = b
            k = b[0] // HEAT_STEP_MS
            if k != last_bucket:
                books.append({"t": b[0], "l": b[1] + b[2]})
                last_bucket = k
        if newest:
            out["book"] = {"t": newest[0], "bids": newest[1], "asks": newest[2]}
        out["books"] = books[-MAX_BOOKS:]
    return out


def serve(client, headers, since_ms=0, now: float | None = None, nd: str | None = None) -> tuple:
    """(status, body) for GET /api/live/tape. Private only; cached CACHE_S per (files, sizes, mtimes, since)."""
    from engine import live_site
    why = live_site.private_why(client, headers)
    if why:
        return 403, {"ok": False, "error": why}
    now = time.time() if now is None else now
    nd = nd if nd is not None else nt_dir()
    day = et_day(now)
    try:
        since = max(0, int(since_ms or 0))
    except (TypeError, ValueError):
        since = 0
    sig = []
    for sub in ("", "depth"):
        f = _file(nd, day, sub)
        try:
            st = os.stat(f) if f else None
        except OSError:
            st = None
        sig.append((f, st.st_size if st else 0, st.st_mtime if st else 0))
    key = (tuple(sig), since)
    hit = _CACHE.get("k")
    if hit and hit[0] == key and now - hit[1] < CACHE_S:
        return 200, hit[2]
    body = snapshot(nd, day, since)
    _CACHE["k"] = (key, now, body)
    return 200, body


def selftest() -> bool:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        now = dt.datetime(2026, 12, 21, 10, 7, tzinfo=ET).timestamp()
        day = et_day(now)
        os.makedirs(os.path.join(td, "le_ticks", "depth"))
        t0 = int(dt.datetime(2026, 12, 21, 10, 0, tzinfo=ET).timestamp() * 1000)
        with open(os.path.join(td, "le_ticks", f"NQ_{day}.csv"), "w") as fh:
            fh.write("t_ms,price,size,bid,ask\n")
            for i in range(50):
                p = 21000 + (i % 5) * 0.25
                fh.write(f"{t0 + i * 1000},{p},{1 + i % 3},{p - 0.25 if i % 2 else p},{p if i % 2 else p + 0.25}\n")
        with open(os.path.join(td, "le_ticks", "depth", f"NQ_{day}.csv"), "w") as fh:
            fh.write("t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + "\n")
            for i in range(30):
                fh.write(f"{t0 + i * 2000},21000," + ",".join(str(k) for k in range(10)) + "," + ",".join(str(5 + k) for k in range(10))
                         + "," + ",".join(str(1 + k) for k in range(10)) + "," + ",".join(str(7 + k) for k in range(10)) + "\n")
        b = snapshot(td, day, 0)
        ok = (len(b["prints"]) == 50 and b["book"]["bids"][0] == [21000.0, 5] and b["book"]["asks"][0] == [21000.25, 7]
              and len(b["books"]) == 12 and all(r[3] in (1, -1) for r in b["prints"]))
        b2 = snapshot(td, day, t0 + 45_000)
        ok = ok and len(b2["prints"]) == 4
        print("livetape selftest:", "ok" if ok else "FAIL", len(b["prints"]), len(b["books"]))
        return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        sys.exit(0 if selftest() else 1)
    print("usage: python -X utf8 -m engine.livetape selftest")
    sys.exit(2)
