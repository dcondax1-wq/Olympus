"""engine/livetape (night-1221-quantview): the newest NQ prints + the top-10 book for the Quant Terminal, PC private link only.

  a. parse     trade lines -> [t_ms, px, size, side] (quote rule, then the tick rule; header / torn lines skipped); depth lines -> bids / asks
               at bp - bdN ticks / bp + adN ticks (-1 / 0 = no level); one book per 5 s for the heatmap; ?since keeps only newer prints
  b. cheap     reads only the tail of today's files (never the whole day); a second call within 1 s is served from the cache; importing it
               loads neither pandas nor numpy
  c. private   serve(): the home WiFi / a Funnel -> 403; the PC itself and the Tailscale link -> 200; market data only (no account keys)
  d. read only nothing that can trade is imported; it writes no file
  e. server.py GET /api/live/tape wired through engine/livetape.serve, never a 500
    python -X utf8 -m tests.test_livetape
"""
from __future__ import annotations

import datetime as dt
import os
import re
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import livetape as L  # noqa: E402

ET = ZoneInfo("America/New_York")
NOW = dt.datetime(2026, 12, 21, 10, 7, tzinfo=ET).timestamp()
DAY = L.et_day(NOW)
T0 = int(dt.datetime(2026, 12, 21, 10, 0, tzinfo=ET).timestamp() * 1000)
FAILS = []


def check(name, ok, info=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(info)[:300]))
    if not ok:
        FAILS.append(name)


def write(td, n=200, depth=40, torn=False):
    os.makedirs(os.path.join(td, "le_ticks", "depth"), exist_ok=True)
    with open(os.path.join(td, "le_ticks", f"NQ_{DAY}.csv"), "w") as fh:
        fh.write("t_ms,price,size,bid,ask\n")
        for i in range(n):
            p = 21000 + (i % 7) * 0.25
            fh.write(f"{T0 + i * 500},{p},{1 + i % 4},{p - 0.25 if i % 2 else p},{p if i % 2 else p + 0.25}\n")
        if torn:
            fh.write(f"{T0 + n * 500},21000.")
    with open(os.path.join(td, "le_ticks", "depth", f"NQ_{DAY}.csv"), "w") as fh:
        fh.write("t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + "\n")
        for i in range(depth):
            bd = [str(k) for k in range(9)] + ["-1"]
            bs = [str(10 + k) for k in range(9)] + ["0"]
            ad = [str(1 + k) for k in range(10)]
            as_ = [str(20 + k) for k in range(10)]
            fh.write(f"{T0 + i * 1000},21000.25," + ",".join(bd + bs + ad + as_) + "\n")


def test_parse():
    with tempfile.TemporaryDirectory() as td:
        write(td, torn=True)
        b = L.snapshot(td, DAY, 0)
        pr = b["prints"]
        check("a. 200 prints parsed, the torn last line and the header skipped", len(pr) == 200, len(pr))
        check("a. sides: at the bid = sell, at the ask = buy", pr[0][3] == -1 and pr[1][3] == 1, pr[:2])
        check("a. book: best bid 21000.25 x 10, 9 bid levels (the -1 level dropped), best ask 21000.50 x 20",
              b["book"]["bids"][0] == [21000.25, 10] and len(b["book"]["bids"]) == 9 and b["book"]["asks"][0] == [21000.5, 20], b["book"])
        check("a. heatmap: one book per 5 s (40 s of books -> 8)", len(b["books"]) == 8, len(b["books"]))
        b2 = L.snapshot(td, DAY, T0 + 98_900)
        check("a. ?since keeps only newer prints", len(b2["prints"]) == 2 and all(r[0] > T0 + 98_900 for r in b2["prints"]), len(b2["prints"]))
        check("a. no files -> empty answer, no error", L.snapshot(td, "2026-01-01", 0)["prints"] == [] and L.snapshot(None, DAY, 0)["book"] is None)


def test_cheap():
    with tempfile.TemporaryDirectory() as td:
        write(td, n=20000)
        size = os.path.getsize(os.path.join(td, "le_ticks", f"NQ_{DAY}.csv"))
        lines = L.tail_lines(os.path.join(td, "le_ticks", f"NQ_{DAY}.csv"), L.TAIL_TRADES)
        check("b. only the tail is read (a big day file, a few thousand lines back)", size > L.TAIL_TRADES and len(lines) < 20000, (size, len(lines)))
        ts = {"host": "localhost:8766"}
        L._CACHE.clear()
        s1, b1 = L.serve("127.0.0.1", ts, 0, NOW, td)
        s2, b2 = L.serve("127.0.0.1", ts, 0, NOW + 0.5, td)
        check("b. a second call within 1 s is the cached answer", s1 == s2 == 200 and b1 is b2)
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", "import sys; sys.path.insert(0, %r); import engine.livetape; print('pandas' in sys.modules, 'numpy' in sys.modules)" % ROOT],
                       capture_output=True, text=True, timeout=60)
    check("b. importing engine.livetape loads neither pandas nor numpy", r.stdout.strip() == "False False", (r.stdout, r.stderr[-200:]))


def test_private():
    with tempfile.TemporaryDirectory() as td:
        write(td)
        wifi = {"host": "192.168.1.20:8766"}
        ts = {"host": "pc.tail1234.ts.net", "x-forwarded-for": "100.101.102.103", "tailscale-user-login": "owner@example.com"}
        cases = [("the home WiFi", "192.168.1.50", wifi, 403), ("a Funnel request", "127.0.0.1", {**ts, "tailscale-funnel-request": "?1"}, 403),
                 ("the PC itself", "127.0.0.1", {"host": "localhost:8766"}, 200), ("the Tailscale link", "127.0.0.1", ts, 200)]
        got = []
        for name, c, h, want in cases:
            L._CACHE.clear()
            st, body = L.serve(c, h, 0, NOW, td)
            got.append((name, st, want))
        check("c. private only: WiFi / Funnel -> 403; the PC and the Tailscale link -> 200", all(g[1] == g[2] for g in got), got)
        L._CACHE.clear()
        st, body = L.serve("127.0.0.1", {"host": "localhost:8766"}, 0, NOW, td)
        keys = set(body) | set(body.get("book") or {})
        check("c. market data only: no account / order / position keys", not (keys & {"account", "acct", "orders", "position", "pnl", "balance"}), keys)


def test_readonly():
    src = open(os.path.join(ROOT, "engine", "livetape.py"), encoding="utf-8").read()
    check("d. read only: imports nothing that can trade, opens files only to read",
          not any(re.search(r"^\s*(?:from|import)\s+[\w.]*(?:ninjatrader|tradovate|engine\.live\b|engine import live\b)", ln) for ln in src.splitlines())
          and "incoming" not in src.replace("never touches NinjaTrader's incoming folder", "") and not re.search(r'open\([^)]*"(?:w|a|wb|ab)"', src.split("def selftest")[0]))


def test_server():
    src = open(os.path.join(ROOT, "server.py"), encoding="utf-8").read()
    check("e. server.py: GET /api/live/tape through engine/livetape.serve, never a 500",
          '@app.get("/api/live/tape")' in src and "_lt.serve(" in src and 'return J({"prints": [], "book": None' in src)


if __name__ == "__main__":
    test_parse()
    test_cheap()
    test_private()
    test_readonly()
    test_server()
    print("livetape: %d failed" % len(FAILS) if FAILS else "livetape: all passed")
    sys.exit(1 if FAILS else 0)
