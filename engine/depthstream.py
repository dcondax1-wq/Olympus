"""NQ order-book stream over the PRIVATE PC link (READ-ONLY; day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.5 POSEIDON lab).

What: the top-10 book snapshots NinjaTrader's recorders write (one row at most every 250 ms when the book moved, plus big-change rows):
    LE_DepthRec (day-wsbrain)  Documents\\NinjaTrader 8\\le_depth\\NQ_<ET day>.csv
    LE_TickRec  (day-ofmax)    Documents\\NinjaTrader 8\\le_ticks\\depth\\NQ_<ET day>.csv     (only when LE_DepthRec is not running)
    columns  t_ms,bp,bd1..bd10,bs1..bs10,ad1..ad10,as1..as10[,ba,br,aa,ar,ne,k]
             bp = best bid; bdN / adN = ticks below / above bp of bid / ask level N (-1 = none); bsN / asN = size (0 = none);
             ba / br / aa / ar = contracts added / removed in the top 10 since the previous row (LE_DepthRec only; a removal is a
             cancel OR a fill), ne = depth events, k = row kind (0 250 ms, 1 big change, 2 timer)
are tailed here (the newest part of today's file only) and served to the owner's own phone, plus any RECORDED day from the PC's
stores (data/depth/NQ_<day>.parquet|.csv.gz + data/ticks/<day>.parquet|.csv.gz, else the raw recorder files):

  GET /api/next/depth/status                         on / off, the file, the contract, the last row's age, the recorder's status line
  GET /api/next/depth/history?n=                     the last n snapshots [seq, t_ms, bp, [[bid px, size] x <=10], [[ask px, size]
                                                     x <=10], [ba, br, aa, ar, ne, k] | null] + epoch + seq
  GET /api/next/depth/since?epoch=&seq=              the snapshots after seq ({"reset": why} = start again from history)
  GET /api/next/depth/days                           the ET days the PC has stored (ticks and / or depth)
  GET /api/next/depth/day?day=&start=HH:MM&mins=     one recorded window (<= 120 min): trades [t_ms, px, size, bid, ask, side] and
                                                     depth snapshots (sampled to <= 4,800 rows), each with its source

Licensing (docs/NQ_PRICE_TRUTH.md "Licensing"): real-time CME depth goes ONLY to the owner's own devices over his private Tailscale
link (engine/live_site: GET only, tailnet only). This module never posts anywhere and never writes a file.

SAFETY (red-teamed in tests/test_depthstream.py), the same pattern as engine/tickstream.py:
  - read-only: opens files for reading only; imports nothing that trades (no engine.live / lit / ninjatrader / second / account_*);
  - OFF switch: LE_DEPTHSTREAM=0, or data/depthstream.json {"enabled": false};
  - lazy: the tail thread runs only while a phone asked in the last 2 minutes, then stops by itself; a recorded day is read only
    when asked (one at a time, 3 answers cached);
  - bounded: <= 512 KB read per 250 ms poll, a fresh file is entered at its last 384 KB (not read from the start), a 7,200-row ring,
    <= 2,400 rows per answer, a day window <= 120 minutes / 60,000 trades / 4,800 snapshots, a raw file > 400 MB is not opened;
  - never raises into the server: every public function catches and answers {"ok": false, ...}.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import itertools
import json
import math
import os
import re
import threading
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_PATH = os.path.join(ROOT, "data", "depthstream.json")
DEPTH_STORE = os.path.join(ROOT, "data", "depth")
TICK_STORE = os.path.join(ROOT, "data", "ticks")
ENV = "LE_DEPTHSTREAM"
ET = ZoneInfo("America/New_York")
SYM_ROOT = "NQ"
TICK = 0.25
LEVELS = 10

POLL_S = 0.25
CHUNK = 512 * 1024              # bytes read per poll at most
START_BYTES = 384 * 1024        # a file seen for the first time is entered this far from its end (~6 minutes of rows)
PARTIAL_MAX = 4096
RING_N = 7200
ANSWER_MAX = 2400
IDLE_S = 120.0
FUTURE_S = 600
DAY_MINS_MAX = 120
DAY_TICKS_MAX = 60000
DAY_DEPTH_MAX = 4800
RAW_MAX_BYTES = 400 * 1024 * 1024
CACHE_N = 3
_EPOCHS = itertools.count(1)
DAY_RE = re.compile(r"^\d{4}-\d\d-\d\d$")
HM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def enabled() -> bool:
    """On unless LE_DEPTHSTREAM=0 or data/depthstream.json says {"enabled": false}."""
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
    """Documents\\NinjaTrader 8 (OLYMPUS_NT_DIR overrides; = engine/tickstream.nt_dir)."""
    o = os.environ.get("OLYMPUS_NT_DIR")
    if o:
        return o
    home = os.path.expanduser("~")
    for p in (os.path.join(home, "Documents", "NinjaTrader 8"), os.path.join(home, "OneDrive", "Documents", "NinjaTrader 8")):
        if os.path.isdir(p):
            return p
    return None


def front_name(root: str, day: dt.date) -> str:
    """The front quarterly contract (the bot's roll rule, = engine/tickstream.front_name; Dec 2026 -> Mar 2027 on Thu Dec 10)."""
    y, m = day.year, day.month
    for _ in range(5):
        if m % 3 == 0:
            first = dt.date(y, m, 1)
            fri3 = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
            if day < fri3 - dt.timedelta(days=8):
                break
        m, y = (1, y + 1) if m == 12 else (m + 1, y)
    return "%s %02d-%02d" % (root, m, y % 100)


def _on_grid(px: float) -> bool:
    return abs(px / TICK - round(px / TICK)) < 1e-6


def parse_row(line: str, now_s: float | None = None):
    """One recorder line -> (t_ms, bp, bids [[px, sz]], asks [[px, sz]], flow [ba, br, aa, ar, ne, k] | None), or None for a header,
    junk, a crossed book, a price off the 0.25 grid or a time far in the future."""
    p = line.strip().split(",")
    if len(p) < 2 + 4 * LEVELS:
        return None
    try:
        t_ms = int(float(p[0]))
        bp = float(p[1])
        v = [int(float(x)) if x.strip() else (-1 if i % 20 < 10 else 0) for i, x in enumerate(p[2:2 + 4 * LEVELS])]
        fl = [int(float(x)) for x in p[2 + 4 * LEVELS:2 + 4 * LEVELS + 6]] if len(p) >= 2 + 4 * LEVELS + 6 else None
    except ValueError:
        return None
    if not math.isfinite(bp) or bp <= 0 or not _on_grid(bp) or t_ms <= 0:
        return None
    if now_s is not None and t_ms / 1000.0 > now_s + FUTURE_S:
        return None
    bd, bs, ad, asz = v[0:LEVELS], v[LEVELS:2 * LEVELS], v[2 * LEVELS:3 * LEVELS], v[3 * LEVELS:4 * LEVELS]
    bids = [[bp - o * TICK, s] for o, s in zip(bd, bs) if o >= 0 and s > 0]
    asks = [[bp + o * TICK, s] for o, s in zip(ad, asz) if o >= 0 and s > 0]
    if not bids and not asks:
        return None
    if bids and asks and asks[0][0] <= bids[0][0]:
        return None                                       # crossed / locked: a torn or junk row
    if fl is not None and any(x < 0 for x in fl[:5]):
        fl = None
    return t_ms, bp, bids, asks, fl


class DepthTailer:
    """The one reader of today's NQ depth file. poll_once() is one synchronous step (tests drive it); touch() runs it on a daemon
    thread while phones are watching."""

    def __init__(self, folder: str | None = None, root: str = SYM_ROOT, clock=time.time):
        self.folder, self.root, self.clock = folder, root, clock
        self.lock = threading.Lock()
        self.thread = None
        self.last_touch = 0.0
        self._reset("start")

    def _reset(self, why: str):
        self.epoch = "%x-%x-%dd" % (int(self.clock() * 1000), id(self) & 0xFFFF, next(_EPOCHS))
        self.seq = 0
        self.ring = collections.deque(maxlen=RING_N)
        self.path, self.off, self.partial, self.src = None, 0, b"", ""
        self.bad, self.dropped_partial, self.reads, self.catching_up = 0, 0, 0, False
        self.last_row_ms, self.err, self.reset_why = None, "", why

    def _today(self) -> dt.date:
        return dt.datetime.fromtimestamp(self.clock(), ET).date()

    def files_for(self, ds: str) -> list:
        """(path, source) candidates for one ET day, the dedicated recorder first."""
        nd = self.folder if self.folder is not None else nt_dir()
        if not nd:
            return []
        return [(os.path.join(nd, "le_depth", f"{self.root}_{ds}.csv"), "LE_DepthRec"),
                (os.path.join(nd, "le_ticks", "depth", f"{self.root}_{ds}.csv"), "LE_TickRec depth")]

    def recorder_line(self) -> dict:
        nd = self.folder if self.folder is not None else nt_dir()
        if not nd:
            return {}
        try:
            with open(os.path.join(nd, "le_depth", "le_depthrec_status.txt"), encoding="utf-8") as fh:
                line = fh.read(512).strip()
        except OSError:
            return {}
        out = {"t": line.split(",")[0][:32]}
        for part in line.split(",")[1:12]:
            if "=" in part:
                k, v = part.split("=", 1)
                out[k[:16]] = v[:40]
        return out

    def _read(self, budget: int) -> int:
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return 0
        if size < self.off:                                # rewritten: start again near its end
            why = "the depth file was rewritten"
            path, src = self.path, self.src
            self._reset(why)
            self.path, self.src = path, src
            self.off = max(0, size - START_BYTES)
            self.partial = b"" if self.off == 0 else None
            return 0
        if size == self.off:
            self.catching_up = False
            return 0
        n = min(budget, size - self.off)
        with open(self.path, "rb") as fh:
            fh.seek(self.off)
            data = fh.read(n)
        self.off += len(data)
        self.reads += 1
        self.catching_up = self.off < size
        if self.partial is None:                          # entered mid-file: the first piece up to a newline is half a row
            cut = data.find(b"\n")
            if cut < 0:
                return len(data)
            data, self.partial = data[cut + 1:], b""
        buf = self.partial + data
        lines = buf.split(b"\n")
        self.partial = lines.pop()
        if len(self.partial) > PARTIAL_MAX:
            self.partial, self.dropped_partial = b"", self.dropped_partial + 1
        now_s = self.clock()
        for ln in lines:
            if not ln.strip() or ln.startswith(b"t_ms"):
                continue
            r = parse_row(ln.decode("ascii", "replace"), now_s)
            if r is None:
                self.bad += 1
                continue
            self.seq += 1
            self.ring.append((self.seq,) + r)
            if self.last_row_ms is None or r[0] > self.last_row_ms:
                self.last_row_ms = r[0]
        return len(data)

    def poll_once(self) -> dict:
        """One step: today's depth file (the first candidate that exists), at most CHUNK bytes. Never raises."""
        try:
            with self.lock:
                ds = f"{self._today():%Y-%m-%d}"
                cands = self.files_for(ds)
                if not cands:
                    self.err = "no NinjaTrader 8 folder on this computer"
                    return {"ok": False, "why": self.err}
                want, src = next(((p, s) for p, s in cands if os.path.exists(p)), (None, ""))
                if want is None:
                    self.err = "no depth file today yet (LE_DepthRec off, depth not recorded, or NinjaTrader closed)"
                    return {"ok": True, "seq": self.seq}
                if want != self.path:
                    if self.path:                          # a new day / the other recorder: a new epoch, the phone starts again
                        self._reset("a new depth file: " + os.path.basename(want))
                    self.path, self.src = want, src
                    try:
                        size = os.path.getsize(want)
                    except OSError:
                        size = 0
                    self.off = max(0, size - START_BYTES)
                    self.partial = b"" if self.off == 0 else None
                self._read(CHUNK)
                self.err = ""
                return {"ok": True, "seq": self.seq}
        except Exception as e:  # noqa: BLE001
            self.err = f"{e.__class__.__name__}: {str(e)[:120]}"
            return {"ok": False, "why": self.err}

    def touch(self):
        self.last_touch = self.clock()
        if not enabled():
            return
        t = self.thread
        if t is None or not t.is_alive():
            self.thread = threading.Thread(target=self._run, name="depthstream", daemon=True)
            self.thread.start()

    def _run(self):
        while enabled() and time.time() - self.last_touch < IDLE_S:
            t0 = time.time()
            self.poll_once()
            time.sleep(max(0.05, POLL_S - (time.time() - t0)))

    @staticmethod
    def _row(r) -> list:
        seq, t_ms, bp, bids, asks, fl = r
        return [seq, t_ms, bp, bids, asks, fl]

    def head(self) -> dict:
        return {"ok": True, "epoch": self.epoch, "seq": self.seq, "sym": front_name(self.root, self._today()), "sym_src": "roll rule",
                "src": self.src, "file": os.path.basename(self.path) if self.path else None, "server_ms": int(self.clock() * 1000),
                "last_row_ms": self.last_row_ms, "catching_up": self.catching_up}

    def history(self, n: int = 1200) -> dict:
        try:
            self.touch()
            with self.lock:
                n = max(1, min(int(n), ANSWER_MAX))
                out = self.head()
                out["rows"] = [self._row(r) for r in list(self.ring)[-n:]]
                return out
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}

    def since(self, epoch: str, seq: int) -> dict:
        try:
            self.touch()
            with self.lock:
                if epoch != self.epoch:
                    return {"ok": True, "reset": self.reset_why if self.reset_why != "start" else "the PC's depth stream restarted", "epoch": self.epoch}
                seq = int(seq)
                if seq > self.seq:
                    return {"ok": True, "reset": "ahead of the PC", "epoch": self.epoch}
                if not self.ring or seq >= self.seq:
                    return {"ok": True, "rows": [], "seq": self.seq, "server_ms": int(self.clock() * 1000), "last_row_ms": self.last_row_ms}
                oldest = self.ring[0][0]
                if seq + 1 < oldest or self.seq - seq > ANSWER_MAX:
                    return {"ok": True, "reset": "too far behind", "epoch": self.epoch}
                rows = [self._row(r) for r in list(self.ring)[seq + 1 - oldest:]]
                return {"ok": True, "rows": rows, "seq": self.seq, "server_ms": int(self.clock() * 1000), "last_row_ms": self.last_row_ms}
        except Exception as e:  # noqa: BLE001
            return {"ok": True, "reset": f"{e.__class__.__name__}", "epoch": getattr(self, "epoch", "")}

    def status(self) -> dict:
        try:
            now = self.clock()
            with self.lock:
                out = self.head()
                out.update({"enabled": enabled(), "running": bool(self.thread and self.thread.is_alive()), "ring": len(self.ring),
                            "offset": self.off, "bad_rows": self.bad, "dropped_partial": self.dropped_partial, "err": self.err,
                            "last_row_age_s": None if self.last_row_ms is None else round(now - self.last_row_ms / 1000, 1)})
            out["recorder"] = self.recorder_line()
            return out
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}

    # ---------------------------------------------------------------- recorded days (asked one at a time; cached)
    def days(self, limit: int = 60) -> dict:
        try:
            have: dict = {}
            for p in glob.glob(os.path.join(DEPTH_STORE, f"{self.root}_????-??-??.*")):
                d = os.path.basename(p)[len(self.root) + 1:len(self.root) + 11]
                if DAY_RE.match(d):
                    have.setdefault(d, {"day": d, "ticks": False, "depth": False})["depth"] = True
            for p in glob.glob(os.path.join(TICK_STORE, "????-??-??.*")):
                d = os.path.basename(p)[:10]
                if DAY_RE.match(d):
                    have.setdefault(d, {"day": d, "ticks": False, "depth": False})["ticks"] = True
            nd = self.folder if self.folder is not None else nt_dir()
            if nd:
                for sub, key in (("le_ticks", "ticks"), ("le_depth", "depth"), (os.path.join("le_ticks", "depth"), "depth")):
                    for p in glob.glob(os.path.join(nd, sub, f"{self.root}_????-??-??.csv")):
                        d = os.path.basename(p)[len(self.root) + 1:len(self.root) + 11]
                        if DAY_RE.match(d):
                            have.setdefault(d, {"day": d, "ticks": False, "depth": False})[key] = True
            rows = sorted(have.values(), key=lambda r: r["day"], reverse=True)[:max(1, min(int(limit), 400))]
            return {"ok": True, "days": rows}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}", "days": []}


TAILER = DepthTailer()
_DAY_LOCK = threading.Lock()
_DAY_CACHE: "collections.OrderedDict[tuple, dict]" = collections.OrderedDict()


def _side_rule(px, bid, ask, last_px, last_side) -> int:
    if bid > 0 and ask > 0 and ask >= bid:
        if px >= ask:
            return 1
        if px <= bid:
            return -1
    if last_px is None:
        return 0
    return 1 if px > last_px else -1 if px < last_px else last_side


def _window(day: str, start: str, mins: int) -> tuple:
    d = dt.date.fromisoformat(day)
    h, m = (int(x) for x in start.split(":"))
    a = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=ET)
    return int(a.timestamp() * 1000), int((a + dt.timedelta(minutes=mins)).timestamp() * 1000)


def _day_ticks(T: DepthTailer, day: str, a_ms: int, b_ms: int) -> tuple:
    """(rows [t_ms, px, size, bid, ask, side], source, cut) for one window; [] when nothing is stored."""
    import pandas as pd
    for ext in (".parquet", ".csv.gz"):
        p = os.path.join(TICK_STORE, day + ext)
        if os.path.exists(p):
            cols = ["t_ns", "root", "price", "size", "bid", "ask", "side"]
            x = pd.read_parquet(p, columns=cols) if ext == ".parquet" else pd.read_csv(p, usecols=cols)
            x = x[x["root"] == T.root]
            t = x["t_ns"].astype("int64") // 1_000_000
            x = x.assign(t_ms=t.values)
            x = x[(x["t_ms"] >= a_ms) & (x["t_ms"] < b_ms)].sort_values("t_ms", kind="stable")
            cut = len(x) > DAY_TICKS_MAX
            x = x.iloc[-DAY_TICKS_MAX:]
            rows = [[int(r.t_ms), float(r.price), int(r.size), float(r.bid or 0), float(r.ask or 0), int(r.side)] for r in x.itertuples(index=False)]
            return rows, f"data/ticks/{day}{ext} (stored)", cut
    nd = T.folder if T.folder is not None else nt_dir()
    p = os.path.join(nd, "le_ticks", f"{T.root}_{day}.csv") if nd else ""
    if p and os.path.exists(p) and os.path.getsize(p) <= RAW_MAX_BYTES:
        x = pd.read_csv(p, on_bad_lines="skip").apply(pd.to_numeric, errors="coerce").dropna(subset=["t_ms", "price", "size"])
        x = x[(x["t_ms"] >= a_ms) & (x["t_ms"] < b_ms) & (x["price"] > 0) & (x["size"] > 0)].sort_values("t_ms", kind="stable")
        cut = len(x) > DAY_TICKS_MAX
        x = x.iloc[-DAY_TICKS_MAX:]
        rows, lp, ls = [], None, 0
        for r in x.itertuples(index=False):
            bid = float(getattr(r, "bid", 0) or 0) if "bid" in x.columns else 0.0
            ask = float(getattr(r, "ask", 0) or 0) if "ask" in x.columns else 0.0
            s = _side_rule(float(r.price), bid, ask, lp, ls)
            lp, ls = float(r.price), s
            rows.append([int(r.t_ms), float(r.price), int(r.size), bid, ask, s])
        return rows, f"le_ticks/{T.root}_{day}.csv (raw recorder file)", cut
    return [], "", False


def _day_depth(T: DepthTailer, day: str, a_ms: int, b_ms: int) -> tuple:
    """(rows like the live ring, without seq; source; step) sampled to <= DAY_DEPTH_MAX."""
    import pandas as pd
    lv = range(1, LEVELS + 1)
    x, src = None, ""
    for ext in (".parquet", ".csv.gz"):
        p = os.path.join(DEPTH_STORE, f"{T.root}_{day}{ext}")
        if os.path.exists(p):
            x = pd.read_parquet(p) if ext == ".parquet" else pd.read_csv(p)
            src = f"data/depth/{T.root}_{day}{ext} (stored)"
            break
    if x is None:
        for p, s in T.files_for(day):
            if os.path.exists(p) and os.path.getsize(p) <= RAW_MAX_BYTES:
                x = pd.read_csv(p, on_bad_lines="skip")
                src = f"{os.path.basename(os.path.dirname(p))}/{os.path.basename(p)} (raw, {s})"
                break
    if x is None or "t_ms" not in x.columns or "bp" not in x.columns:
        return [], "", 1
    x = x.apply(pd.to_numeric, errors="coerce").dropna(subset=["t_ms", "bp"])
    x = x[(x["t_ms"] >= a_ms) & (x["t_ms"] < b_ms)].sort_values("t_ms", kind="stable")
    step = max(1, math.ceil(len(x) / DAY_DEPTH_MAX))
    flow = all(c in x.columns for c in ("ba", "br", "aa", "ar"))
    if step > 1 and flow:                                    # sampled: the flow of the skipped rows is summed into the kept row
        g = (pd.RangeIndex(len(x)) // step)
        sums = x[["ba", "br", "aa", "ar"] + (["ne"] if "ne" in x.columns else [])].fillna(0).groupby(g.values).sum()
        x = x.iloc[step - 1::step] if len(x) >= step else x.iloc[-1:]
        sums = sums.iloc[:len(x)]
        for c in sums.columns:
            x = x.assign(**{c: sums[c].values[:len(x)]})
    elif step > 1:
        x = x.iloc[step - 1::step]
    rows = []
    for r in x.to_dict("records"):
        bp = float(r["bp"])
        bids = [[bp - int(r.get(f"bd{k}", -1)) * TICK, int(r.get(f"bs{k}", 0) or 0)] for k in lv
                if r.get(f"bd{k}") is not None and r.get(f"bd{k}") == r.get(f"bd{k}") and int(r.get(f"bd{k}")) >= 0 and (r.get(f"bs{k}") or 0) > 0]
        asks = [[bp + int(r.get(f"ad{k}", -1)) * TICK, int(r.get(f"as{k}", 0) or 0)] for k in lv
                if r.get(f"ad{k}") is not None and r.get(f"ad{k}") == r.get(f"ad{k}") and int(r.get(f"ad{k}")) >= 0 and (r.get(f"as{k}") or 0) > 0]
        if bids and asks and asks[0][0] <= bids[0][0]:
            continue
        fl = [int(r.get(c, 0) or 0) for c in ("ba", "br", "aa", "ar", "ne", "k")] if flow else None
        rows.append([int(r["t_ms"]), bp, bids, asks, fl])
    return rows, src, step


def day_window(day: str, start: str = "09:30", mins: int = 60, T: DepthTailer | None = None) -> dict:
    """One recorded window of the PC's stores. Never raises; one at a time (a second ask while one loads answers 'busy')."""
    T = T or TAILER
    try:
        if not isinstance(day, str) or not DAY_RE.match(day):
            return {"ok": False, "why": "day must be YYYY-MM-DD"}
        if not isinstance(start, str) or not HM_RE.match(start):
            return {"ok": False, "why": "start must be HH:MM (ET)"}
        mins = max(1, min(int(mins), DAY_MINS_MAX))
        key = (day, start, mins, T.root)
        if key in _DAY_CACHE:
            _DAY_CACHE.move_to_end(key)
            return _DAY_CACHE[key]
        if not _DAY_LOCK.acquire(blocking=False):
            return {"ok": False, "why": "busy: another recorded day is loading, try again in a few seconds"}
        try:
            a_ms, b_ms = _window(day, start, mins)
            ticks, tsrc, cut = _day_ticks(T, day, a_ms, b_ms)
            depth, dsrc, step = _day_depth(T, day, a_ms, b_ms)
            out = {"ok": True, "day": day, "start": start, "mins": mins, "from_ms": a_ms, "to_ms": b_ms,
                   "sym": front_name(T.root, dt.date.fromisoformat(day)), "sym_src": "roll rule",
                   "ticks": ticks, "ticks_src": tsrc, "ticks_cut": cut, "depth": depth, "depth_src": dsrc, "depth_step": step,
                   "note": "recorded day: depth rows are the recorder's snapshots" + (f", every {step}th kept (flow summed)" if step > 1 else "")}
            _DAY_CACHE[key] = out
            while len(_DAY_CACHE) > CACHE_N:
                _DAY_CACHE.popitem(last=False)
            return out
        finally:
            _DAY_LOCK.release()
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}


# -------------------------------------------------------------------- the router (server.py mounts it in a try: a failure never stops the server)
try:
    from fastapi import APIRouter
    from fastapi.responses import JSONResponse

    router = APIRouter()

    def _j(o, code=200):
        return JSONResponse(o, status_code=code, headers={"Cache-Control": "no-store"})

    _OFF = {"ok": False, "enabled": False, "why": "the depth stream is off (LE_DEPTHSTREAM=0 or data/depthstream.json)"}

    @router.get("/api/next/depth/status")
    def depth_status():
        if not enabled():
            return _j(_OFF)
        TAILER.touch()
        return _j(TAILER.status())

    @router.get("/api/next/depth/history")
    def depth_history(n: int = 1200):
        if not enabled():
            return _j(_OFF)
        if TAILER.seq == 0:
            for _ in range(4):                          # a first ask: take the end of today's file now (<= ~1 s)
                TAILER.poll_once()
                if not TAILER.catching_up:
                    break
        return _j(TAILER.history(n))

    @router.get("/api/next/depth/since")
    def depth_since(epoch: str = "", seq: int = 0):
        if not enabled():
            return _j(_OFF)
        return _j(TAILER.since(epoch, seq))

    @router.get("/api/next/depth/days")
    def depth_days():
        if not enabled():
            return _j(_OFF)
        return _j(TAILER.days())

    @router.get("/api/next/depth/day")
    def depth_day(day: str = "", start: str = "09:30", mins: int = 60):
        if not enabled():
            return _j(_OFF)
        return _j(day_window(day, start, mins))
except Exception:  # noqa: BLE001  (no fastapi: the module still works for tests and the CLI)
    router = None


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="NQ depth stream (read-only): status / days")
    ap.add_argument("cmd", nargs="?", default="status", choices=["status", "days"])
    a = ap.parse_args(argv)
    if a.cmd == "status":
        for _ in range(8):
            TAILER.poll_once()
            if not TAILER.catching_up:
                break
        print(json.dumps(TAILER.status(), indent=1))
    else:
        print(json.dumps(TAILER.days(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
