"""NQ tick stream over the PRIVATE PC link (READ-ONLY; day-ascend-chart 2026-12-09, docs/NQ_PRICE_TRUTH.md).

What: every NQ trade LE_TickRec (ninjatrader/LE_TickRec.cs) appends to Documents\\NinjaTrader 8\\le_ticks\\NQ_<ET day>.csv
(t_ms,price,size,bid,ask; flushed once a second) is tailed here and served to the owner's own phone over the Tailscale link
(engine/live_site: GET only, tailnet only, never Funnel) as Server-Sent Events, plus the candles to start the chart with:

  GET /api/next/ticks/status                      what the stream sees: on / off, the file, the contract, the last trade's age
  GET /api/next/ticks/history?base=tick|1s|1m&n=  the start of a chart: bars [[t, o, h, l, c, v]] (t = bar open, unix s) or the
                                                  last ticks; with the stream's epoch + the seq they include (no gap, no double)
  GET /api/next/ticks/stream?epoch=&since=        SSE: hello, t (ticks after `since`, batched every 250 ms), hb (every 5 s),
                                                  reset (start again from history: the PC restarted, the file was rewritten, the
                                                  phone fell too far behind, or the contract ROLLED: a new epoch), bye (15 min cap)

Licensing (docs/NQ_PRICE_TRUTH.md "Licensing"): real-time CME data goes ONLY to the owner's own devices over his private link. This
module never posts anywhere, never writes a file, and the public site cannot reach it (Tailscale, same-origin only).

SAFETY (non-negotiable, red-teamed in tests/test_tickstream.py):
  - read-only: opens files for reading only; imports nothing that trades (no engine.live / lit / ninjatrader / second / account_*);
  - OFF switch: LE_TICKSTREAM=0, or data/tickstream.json {"enabled": false};
  - lazy: the tail thread runs only while a phone asked in the last 2 minutes, then stops by itself;
  - bounded: <= 1 MB read per 250 ms poll, a 60,000-tick ring, <= 90,000 1-second bars, <= 30 days of 1-minute bars, <= 4 streams,
    each stream ends after 15 minutes (the phone reconnects from its last seq), a partial line > 4 KB is dropped;
  - never raises into the server: every public function catches and answers {"ok": false, ...}.
"""
from __future__ import annotations

import asyncio
import bisect
import collections
import itertools
import datetime as dt
import json
import math
import os
import threading
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_PATH = os.path.join(ROOT, "data", "tickstream.json")
TICK_DIR = os.path.join(ROOT, "data", "ticks")
ENV = "LE_TICKSTREAM"
ET = ZoneInfo("America/New_York")
SYM_ROOT = "NQ"
TICK = 0.25

POLL_S = 0.25
CHUNK = 1 << 20                 # bytes read per poll at most (catch-up of a big day file spreads over polls)
PARTIAL_MAX = 4096
RING_N = 60000
SEC_N = 90000
MIN_DAYS = 30
IDLE_S = 120.0                  # no phone asked for this long: the thread stops
SYM_EVERY_S = 30.0
MAX_STREAMS = 4
STREAM_LIFE_S = 15 * 60
HB_S = 5.0
BATCH_MAX = 2000                # ticks per SSE event
REPLAY_MAX = 20000              # ticks a reconnect may replay; older = reset
FUTURE_S = 600                  # a tick stamped > 10 min ahead of the PC clock is junk
PAST_S = 4 * 86400
_EPOCHS = itertools.count(1)       # an epoch is unique even when two resets share a millisecond (red team: a rewrite + a fixed clock)


def enabled() -> bool:
    """On unless LE_TICKSTREAM=0 or data/tickstream.json says {"enabled": false}."""
    try:
        if os.environ.get(ENV, "").strip() == "0":
            return False
        if os.path.exists(CFG_PATH):
            with open(CFG_PATH, encoding="utf-8") as fh:
                c = json.load(fh)
            if isinstance(c, dict) and c.get("enabled") is False:
                return False
    except Exception:  # noqa: BLE001
        return True
    return True


def nt_dir() -> str | None:
    """Documents\\NinjaTrader 8 (OLYMPUS_NT_DIR overrides, as engine/tickrec.nt_dir)."""
    o = os.environ.get("OLYMPUS_NT_DIR")
    if o:
        return o
    home = os.path.expanduser("~")
    for p in (os.path.join(home, "Documents", "NinjaTrader 8"), os.path.join(home, "OneDrive", "Documents", "NinjaTrader 8")):
        if os.path.isdir(p):
            return p
    return None


def front_name(root: str, day: dt.date) -> str:
    """The front quarterly contract on `day` (NinjaTrader name), the bot's roll rule: next contract from 8 days before the
    3rd-Friday expiry (= engine/tickrec.front_names, engine/ninjatrader.nt_instrument; Dec 2026 -> Mar 2027 on Thu Dec 10)."""
    y, m = day.year, day.month
    for _ in range(5):
        if m % 3 == 0:
            first = dt.date(y, m, 1)
            fri3 = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
            if day < fri3 - dt.timedelta(days=8):
                break
        m, y = (1, y + 1) if m == 12 else (m + 1, y)
    return "%s %02d-%02d" % (root, m, y % 100)


def on_grid(px: float) -> bool:
    return abs(px / TICK - round(px / TICK)) < 1e-6


def parse_line(line: str, now_s: float):
    """'t_ms,price,size,bid,ask' -> (t_ms, px, size, bid, ask) or None (header, junk, off the 0.25 grid, a time far off)."""
    p = line.strip().split(",")
    if len(p) < 3:
        return None
    try:
        t_ms, px, sz = int(float(p[0])), float(p[1]), float(p[2])
        bid = float(p[3]) if len(p) > 3 and p[3] else 0.0
        ask = float(p[4]) if len(p) > 4 and p[4] else 0.0
    except ValueError:
        return None
    if not (math.isfinite(px) and math.isfinite(sz) and math.isfinite(bid) and math.isfinite(ask)):
        return None
    if px <= 0 or sz <= 0 or not on_grid(px):
        return None
    if t_ms / 1000.0 > now_s + FUTURE_S or t_ms / 1000.0 < now_s - PAST_S:
        return None
    if bid <= 0 or ask <= 0 or ask < bid or not on_grid(bid) or not on_grid(ask):
        bid, ask = 0.0, 0.0                       # no usable quote: the tick rule decides the side
    return t_ms, px, int(sz), bid, ask


class Bars:
    """[t, o, h, l, c, v] bars of `tf` seconds, kept sorted by t; a late tick lands in its own bar (h / l / v only: the close is
    the price of the newest trade in time). Bounded to `cap` bars (the oldest drop)."""

    def __init__(self, tf: int, cap: int):
        self.tf, self.cap, self.rows, self.ts, self.last_t = tf, cap, [], [], {}

    def add(self, t_s: float, px: float, sz: int):
        k = int(t_s // self.tf * self.tf)
        if self.ts and k == self.ts[-1]:
            r = self.rows[-1]
            r[2], r[3], r[5] = max(r[2], px), min(r[3], px), r[5] + sz
            if t_s >= self.last_t.get(k, 0):
                r[4], self.last_t[k] = px, t_s
            return
        if not self.ts or k > self.ts[-1]:
            self.ts.append(k)
            self.rows.append([k, px, px, px, px, sz])
            self.last_t[k] = t_s
            if len(self.ts) > self.cap:
                drop = len(self.ts) - self.cap
                for old in self.ts[:drop]:
                    self.last_t.pop(old, None)
                del self.ts[:drop], self.rows[:drop]
            return
        i = bisect.bisect_left(self.ts, k)               # a late tick
        if i < len(self.ts) and self.ts[i] == k:
            r = self.rows[i]
            r[2], r[3], r[5] = max(r[2], px), min(r[3], px), r[5] + sz
        elif i > 0 or len(self.ts) < self.cap:           # a bar that did not exist yet, inside the window
            self.ts.insert(i, k)
            self.rows.insert(i, [k, px, px, px, px, sz])
            self.last_t[k] = t_s

    def tail(self, n: int) -> list:
        return [list(r) for r in self.rows[-max(1, int(n)):]]


class Tailer:
    """The one reader of today's NQ tick file. poll_once() is one synchronous step (tests drive it); start()/touch() run it on a
    daemon thread while phones are watching."""

    def __init__(self, folder: str | None = None, root: str = SYM_ROOT, clock=time.time, tick_dir: str | None = None):
        self.folder, self.root, self.clock = folder, root, clock
        self.tick_dir = tick_dir if tick_dir is not None else TICK_DIR
        self.lock = threading.Lock()
        self.thread = None
        self.last_touch = 0.0
        self._reset_all("start")

    # ---------------------------------------------------------------- state
    def _reset_all(self, why: str):
        self.epoch = "%x-%x-%d" % (int(self.clock() * 1000), id(self) & 0xFFFF, next(_EPOCHS))
        self.seq = 0
        self.ring = collections.deque(maxlen=RING_N)
        self.sec = Bars(1, SEC_N)
        self.mins = Bars(60, 1440 * 2)
        self.path, self.off, self.partial = None, 0, b""
        self.last_px, self.last_side = None, 0
        self.sym, self.sym_src, self.sym_at = None, "", 0.0
        self.bad, self.dropped_partial, self.reads, self.catching_up = 0, 0, 0, False
        self.last_tick_ms, self.last_read_at, self.err = None, None, ""
        self.hist = {}                                     # day -> (key, [[t, o, h, l, c, v] 1m]) prior days, same contract
        self.reset_why = why

    def rec_dir(self) -> str | None:
        nd = self.folder if self.folder is not None else nt_dir()
        return os.path.join(nd, "le_ticks") if nd else None

    def _today(self) -> dt.date:
        return dt.datetime.fromtimestamp(self.clock(), ET).date()

    def _read_sym(self):
        """The contract LE_TickRec records: le_ticks\\instruments.txt (engine/tickrec.refresh_instruments), else the roll rule."""
        now = self.clock()
        if self.sym and now - self.sym_at < SYM_EVERY_S:
            return
        self.sym_at = now
        sym, src = None, ""
        rd = self.rec_dir()
        try:
            if rd and os.path.exists(os.path.join(rd, "instruments.txt")):
                with open(os.path.join(rd, "instruments.txt"), encoding="utf-8") as fh:
                    for ln in fh.read(4096).splitlines():
                        if ln.strip().upper().startswith(self.root + " "):
                            sym, src = ln.strip()[:24], "recorder"
                            break
        except OSError:
            sym = None
        if not sym:
            sym, src = front_name(self.root, self._today()), "roll rule"
        if self.sym and sym != self.sym:
            # the roll: a NEW epoch, so every phone starts again from history on the new contract (never one candle mixing two
            # contracts, ~300 pts apart); the seq numbers keep counting
            old = self.sym
            self.sec, self.mins, self.hist = Bars(1, SEC_N), Bars(60, 1440 * 2), {}
            self.ring.clear()
            self.last_px, self.last_side = None, 0
            self.epoch = "%x-%x-%dr" % (int(now * 1000), id(self) & 0xFFFF, next(_EPOCHS))
            self.reset_why = f"contract roll: {old} -> {sym}"
        self.sym, self.sym_src = sym, src

    def _side(self, px, bid, ask) -> int:
        if bid > 0 and ask > 0:
            if px >= ask:
                return 1
            if px <= bid:
                return -1
        if self.last_px is None:
            return 0
        return 1 if px > self.last_px else -1 if px < self.last_px else self.last_side

    def _take(self, rows):
        for t_ms, px, sz, bid, ask in rows:
            side = self._side(px, bid, ask)
            self.last_px, self.last_side = px, side
            self.seq += 1
            self.ring.append((self.seq, t_ms, px, sz, bid, ask, side))
            self.sec.add(t_ms / 1000.0, px, sz)
            self.mins.add(t_ms / 1000.0, px, sz)
            if self.last_tick_ms is None or t_ms > self.last_tick_ms:
                self.last_tick_ms = t_ms

    def _read(self, path: str, budget: int) -> int:
        """Read new bytes of path (<= budget); returns bytes read. A shrunk file (rewritten) = reset."""
        try:
            size = os.path.getsize(path)
        except OSError:
            return 0
        if size < self.off:
            self._reset_all("the tick file was rewritten")
            self.path = path
            return 0
        if size == self.off:
            self.catching_up = False
            return 0
        n = min(budget, size - self.off)
        with open(path, "rb") as fh:
            fh.seek(self.off)
            data = fh.read(n)
        self.off += len(data)
        self.reads += 1
        self.catching_up = self.off < size
        buf = self.partial + data
        lines = buf.split(b"\n")
        self.partial = lines.pop()
        if len(self.partial) > PARTIAL_MAX:
            self.partial, self.dropped_partial = b"", self.dropped_partial + 1
        now_s, rows = self.clock(), []
        for ln in lines:
            if not ln.strip() or ln.startswith(b"t_ms"):
                continue
            r = parse_line(ln.decode("ascii", "replace"), now_s)
            if r is None:
                self.bad += 1
            else:
                rows.append(r)
        self._take(rows)
        self.last_read_at = now_s
        return len(data)

    def poll_once(self) -> dict:
        """One step: the contract, the day's file (finishing yesterday's first at midnight ET), at most CHUNK bytes. Never raises."""
        try:
            with self.lock:
                self._read_sym()
                rd = self.rec_dir()
                if not rd:
                    self.err = "no NinjaTrader 8 folder on this computer"
                    return {"ok": False, "why": self.err}
                want = os.path.join(rd, f"{self.root}_{self._today():%Y-%m-%d}.csv")
                budget = CHUNK
                if self.path and self.path != want:
                    budget -= self._read(self.path, budget)          # the old day's last lines first
                    if budget > 0 and not self.catching_up:
                        self.path, self.off, self.partial = want, 0, b""
                if not self.path:
                    self.path, self.off, self.partial = want, 0, b""
                if budget > 0:
                    self._read(self.path, budget)
                self.err = "" if os.path.exists(self.path) else "no tick file today yet (LE_TickRec off, or NinjaTrader closed)"
                return {"ok": True, "seq": self.seq}
        except Exception as e:  # noqa: BLE001
            self.err = f"{e.__class__.__name__}: {str(e)[:120]}"
            return {"ok": False, "why": self.err}

    # ---------------------------------------------------------------- the thread
    def touch(self):
        self.last_touch = self.clock()
        if not enabled():
            return
        t = self.thread
        if t is None or not t.is_alive():
            self.thread = threading.Thread(target=self._run, name="tickstream", daemon=True)
            self.thread.start()

    def _run(self):
        while enabled() and time.time() - self.last_touch < IDLE_S:
            t0 = time.time()
            self.poll_once()
            time.sleep(max(0.05, POLL_S - (time.time() - t0)))

    # ---------------------------------------------------------------- prior days (1-minute bars of the SAME contract)
    def _prior_days(self, want_days: int) -> list:
        """1-minute bars of up to want_days earlier ET days recorded on the current contract (data/ticks/<day>.parquet|.csv.gz, the
        ingested days; else the raw le_ticks CSV). A day on another contract (before the roll) is never mixed in. One new day at most
        per call (bounded work); cached."""
        out, built = [], 0
        today, sym = self._today(), self.sym
        for back in range(1, MIN_DAYS + 7):
            if len(out) >= want_days:
                break
            day = today - dt.timedelta(days=back)
            if day.weekday() == 5:                        # Saturday: CME closed
                continue
            if front_name(self.root, day) != sym:
                break                                     # older days are the previous contract: stop (one contract only)
            ds = f"{day:%Y-%m-%d}"
            if ds in self.hist:
                if self.hist[ds][1]:
                    out.append(self.hist[ds][1])
                continue
            if built >= 1:
                break
            built += 1
            self.hist[ds] = (ds, self._load_day(ds))
            if self.hist[ds][1]:
                out.append(self.hist[ds][1])
        rows = [r for d in reversed(out) for r in d]
        return rows

    def _load_day(self, ds: str) -> list:
        try:
            import pandas as pd
            x = None
            for ext in (".parquet", ".csv.gz"):
                p = os.path.join(self.tick_dir, ds + ext)
                if os.path.exists(p):
                    x = pd.read_parquet(p, columns=["t_ns", "root", "price", "size"]) if ext == ".parquet" else pd.read_csv(p, usecols=["t_ns", "root", "price", "size"])
                    x = x[x["root"] == self.root]
                    t = x["t_ns"].astype("int64") // 1_000_000_000
                    break
            if x is None:
                rd = self.rec_dir()
                p = os.path.join(rd, f"{self.root}_{ds}.csv") if rd else ""
                if not p or not os.path.exists(p):
                    return []
                x = pd.read_csv(p, on_bad_lines="skip").apply(pd.to_numeric, errors="coerce").dropna()
                t = x["t_ms"].astype("int64") // 1000
            if not len(x):
                return []
            g = pd.DataFrame({"k": t // 60 * 60, "p": x["price"].astype(float).values, "s": x["size"].astype("int64").values})
            g = g[(g["p"] > 0) & (g["s"] > 0)]
            a = g.groupby("k").agg(o=("p", "first"), h=("p", "max"), l=("p", "min"), c=("p", "last"), v=("s", "sum")).reset_index()
            return [[int(r.k), float(r.o), float(r.h), float(r.l), float(r.c), int(r.v)] for r in a.itertuples(index=False)][-1440:]
        except Exception:  # noqa: BLE001
            return []

    # ---------------------------------------------------------------- answers
    def tfs(self) -> list:
        """The timeframes the data supports (the phone offers only these)."""
        out = []
        if self.ring:
            out += ["tick", "1s", "5s", "15s", "30s"]
        if self.ring or any(v[1] for v in self.hist.values()):
            out += ["1m", "2m", "3m", "5m", "15m", "30m", "1h", "4h"]
        days = 1 + sum(1 for v in self.hist.values() if v[1])
        if days >= 5:
            out.append("D")
        if days >= 15:
            out.append("W")
        return out

    def history(self, base: str = "1m", n: int = 1500, days: int = 10) -> dict:
        try:
            self.touch()
            with self.lock:
                n = max(1, min(int(n), 20000))
                head = {"ok": True, "epoch": self.epoch, "seq": self.seq, "sym": self.sym, "sym_src": self.sym_src, "base": base,
                        "server_ms": int(self.clock() * 1000), "last_tick_ms": self.last_tick_ms, "catching_up": self.catching_up}
                if base == "tick":
                    head["ticks"] = [list(r) for r in list(self.ring)[-n:]]
                elif base == "1s":
                    head["bars"] = self.sec.tail(n)
                else:
                    prior = self._prior_days(max(0, min(int(days), MIN_DAYS)))
                    first = self.mins.ts[0] if self.mins.ts else None
                    rows = [r for r in prior if first is None or r[0] < first] + (self.mins.tail(len(self.mins.rows)) if self.mins.rows else [])
                    head["bars"] = [list(r) for r in rows[-n:]]
                    head["base"] = "1m"
                head["tfs"] = self.tfs()
                return head
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}

    def since(self, epoch: str, seq: int, limit: int = REPLAY_MAX) -> dict:
        """The ticks after seq of this epoch; {'reset': why} when the phone must start again from history."""
        try:
            with self.lock:
                if epoch != self.epoch:
                    return {"reset": self.reset_why if self.reset_why.startswith("contract roll") else "the PC's stream restarted", "epoch": self.epoch}
                seq = int(seq)
                if seq > self.seq:
                    return {"reset": "ahead of the PC", "epoch": self.epoch}
                if not self.ring or seq >= self.seq:
                    return {"ticks": [], "first": seq + 1}
                oldest = self.ring[0][0]
                if seq + 1 < oldest or self.seq - seq > limit:
                    return {"reset": "too far behind to replay", "epoch": self.epoch}
                i = seq + 1 - oldest
                rows = [list(r[1:]) for r in list(self.ring)[i:]]
                return {"ticks": rows, "first": seq + 1}
        except Exception as e:  # noqa: BLE001
            return {"reset": f"{e.__class__.__name__}", "epoch": getattr(self, "epoch", "")}

    def status(self) -> dict:
        try:
            now = self.clock()
            with self.lock:
                return {"ok": True, "enabled": enabled(), "running": bool(self.thread and self.thread.is_alive()), "epoch": self.epoch,
                        "seq": self.seq, "ring": len(self.ring), "file": os.path.basename(self.path) if self.path else None, "offset": self.off,
                        "catching_up": self.catching_up, "sym": self.sym, "sym_src": self.sym_src, "front": front_name(self.root, self._today()),
                        "last_tick_ms": self.last_tick_ms, "last_tick_age_s": None if self.last_tick_ms is None else round(now - self.last_tick_ms / 1000, 1),
                        "bad_lines": self.bad, "dropped_partial": self.dropped_partial, "streams": STREAMS["n"], "err": self.err,
                        "tfs": self.tfs(), "server_ms": int(now * 1000)}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}


TAILER = Tailer()
STREAMS = {"n": 0}
_SLOT = threading.Lock()


def sse(kind: str, data) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"


async def stream_gen(T: Tailer, epoch: str, since: int, disconnected=None, life_s: float = STREAM_LIFE_S, poll_s: float = POLL_S):
    """The SSE body for one phone. Never raises; ends after life_s (the phone reconnects with its last seq)."""
    start, last_hb = time.time(), 0.0
    try:
        yield "retry: 3000\n\n"
        T.touch()
        with T.lock:
            cur_epoch, cur_seq, sym = T.epoch, T.seq, T.sym
        if not epoch or epoch != cur_epoch:
            yield sse("reset", {"why": "start from history", "epoch": cur_epoch, "seq": cur_seq})
            since = None
        yield sse("hello", {"epoch": cur_epoch, "seq": cur_seq if since is None else since, "sym": sym, "server_ms": int(time.time() * 1000)})
        if since is None:
            return
        while time.time() - start < life_s:
            if disconnected is not None:
                try:
                    if await disconnected():
                        return
                except Exception:  # noqa: BLE001
                    return
            T.touch()
            r = T.since(epoch, since)
            if "reset" in r:
                yield sse("reset", {"why": r["reset"], "epoch": r.get("epoch")})
                return
            ticks = r.get("ticks") or []
            first = r.get("first", since + 1)
            for i in range(0, len(ticks), BATCH_MAX):
                part = ticks[i:i + BATCH_MAX]
                yield sse("t", {"s": first + i, "a": part})
            if ticks:
                since = first + len(ticks) - 1
            now = time.time()
            if now - last_hb >= HB_S:
                last_hb = now
                st = T.status()
                yield sse("hb", {"seq": since, "server_ms": int(now * 1000), "last_tick_ms": st.get("last_tick_ms"), "sym": st.get("sym"),
                                 "file": st.get("file"), "catching_up": st.get("catching_up"), "err": st.get("err")})
            await asyncio.sleep(poll_s)
        yield sse("bye", {"seq": since, "why": "15 minutes: reconnect"})
    except Exception as e:  # noqa: BLE001
        try:
            yield sse("reset", {"why": f"stream error {e.__class__.__name__}"})
        except Exception:  # noqa: BLE001
            return


# -------------------------------------------------------------------- the router (server.py mounts it in a try: a failure never stops the server)
try:
    from fastapi import APIRouter, Request
    from fastapi.responses import JSONResponse, StreamingResponse

    router = APIRouter()

    def _j(o, code=200):
        return JSONResponse(o, status_code=code, headers={"Cache-Control": "no-store"})

    @router.get("/api/next/ticks/status")
    def ticks_status():
        if not enabled():
            return _j({"ok": False, "enabled": False, "why": "the tick stream is off (LE_TICKSTREAM=0 or data/tickstream.json)"})
        TAILER.touch()
        return _j(TAILER.status())

    @router.get("/api/next/ticks/history")
    def ticks_history(base: str = "1m", n: int = 1500, days: int = 10):
        if not enabled():
            return _j({"ok": False, "enabled": False, "why": "the tick stream is off"})
        if base not in ("tick", "1s", "1m"):
            base = "1m"
        if TAILER.seq == 0:
            for _ in range(8):                      # a first ask: let the reader take the start of today's file (<= ~2 s)
                TAILER.poll_once()
                if not TAILER.catching_up:
                    break
        return _j(TAILER.history(base, n, days))

    @router.get("/api/next/ticks/stream")
    async def ticks_stream(request: Request, epoch: str = "", since: int = -1):
        if not enabled():
            return _j({"ok": False, "enabled": False, "why": "the tick stream is off"}, 503)
        with _SLOT:
            if STREAMS["n"] >= MAX_STREAMS:
                return _j({"ok": False, "why": f"{MAX_STREAMS} streams already open"}, 503)
            STREAMS["n"] += 1

        async def body():
            try:
                async for chunk in stream_gen(TAILER, epoch, since if since >= 0 else None, request.is_disconnected):
                    yield chunk
            finally:
                with _SLOT:
                    STREAMS["n"] = max(0, STREAMS["n"] - 1)

        return StreamingResponse(body(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no", "Connection": "keep-alive"})
except Exception:  # noqa: BLE001  (no fastapi: the module still works for tests and the CLI)
    router = None


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="NQ tick stream (read-only): status / a one-off read")
    ap.add_argument("cmd", nargs="?", default="status", choices=["status", "selftest"])
    a = ap.parse_args(argv)
    if a.cmd == "status":
        for _ in range(40):
            TAILER.poll_once()
            if not TAILER.catching_up:
                break
        print(json.dumps(TAILER.status(), indent=1))
        return 0
    from tests import test_tickstream
    return test_tickstream.main()


if __name__ == "__main__":
    raise SystemExit(main())
