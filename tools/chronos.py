r"""CHRONOS (night-chronos 2026-12-10, Doc 2 "PROJECT ATLAS DATA INTELLIGENCE"): the PC's own recordings -> a permanent, verified
archive, and the research bar files rebuilt from it (the end of the manual TradingView exports). docs/CHRONOS.md (plain words).

READ-ONLY towards trading: it imports no trading module, never places / changes an order, never restarts or touches NinjaTrader
(it only READS NinjaTrader's le_feed / le_ticks / le_depth folders and writes ONE request file, le_chronos\guard_requests.txt, for
the optional History Guard add-on, tools/ninjascript/LE_HistoryGuard.cs). It never deletes a recorder file or a store file
(engine/tickrec + engine/tick_retention own those). The only files it deletes are its OWN bronze raw copies after their keep window.

Layers (one folder, data/chronos/ by default; data/chronos.json {"dir": "D:\\chronos"} or CHRONOS_DIR moves it):
  bronze/<kind>/<ROOT>/<CONTRACT>/<YYYY-MM-DD>/<source>[.rN].csv.gz
         the recorder's lines EXACTLY as written (header + every line whose time falls in the CME session), gzip; never rewritten
         (a changed recording becomes .r2, .r3 ...). kind = bars_1m | bars_5m | ticks | depth.
  silver/<kind>/<ROOT>/<CONTRACT>/<YYYY-MM-DD>.parquet (zstd)   or .csv.gz when pyarrow is missing (the PC may not have it)
         validated, de-duplicated, typed: UTC timestamps, prices in INTEGER TICKS, bar open AND close times + a completion flag,
         a source + revision per bar, a local seq per tick / book row (the order the recorder wrote it; NEVER an exchange seq).
         Written to a temp file, read back and checked, then renamed into place (atomic): a half-written day never looks finished.
  manifest/<YYYY-MM-DD>.json   one per CME trading date: every file with sha256, rows, bytes, first / last ts, contract, gaps,
         source, schema version, created, validation status; plus what is missing and why.
  coverage.json                every archived date in one table (the coverage page reads it), + data/chronos_tiny.json (<= 200 B)
                               for the PC's status post (tools/pc_report.py "cv").
  export/<SYM>_<tf>.csv        NQ / ES 1m 5m 15m 1h 1d bars in the SAME CSV format as data/NQ_*.csv (time = bar OPEN, unix s UTC),
                               UNADJUSTED front-contract prices (+ <SYM>_contracts.json: which contract / root each day is); the
                               cloud importer (data/import_futures.py) applies NQ_rolls.json, as it does for the PC's chart bars.
  quarantine/<YYYY-MM-DD>/     rows two sources disagree on (kept, never published as truth).
A CME trading date D = 18:00 ET on the evening before -> 17:00 ET on D (or the early close, engine/cme_calendar), DST-aware.

Sources it reads (Documents\NinjaTrader 8 = OLYMPUS_NT_DIR in tests):
  le_feed\<ROOT>_1m.csv / _5m.csv + <ROOT>_instrument.txt   LE_Feed / LE_BarFeed closed bars (time = bar OPEN unix s), rolling files
  le_ticks\<ROOT>_<ET day>.csv  (+ bf_<ROOT>_<day>.csv)       LE_TickRec trades t_ms,price,size,bid,ask (raw kept 7 days by tickrec)
  le_depth\<ROOT>_<ET day>.csv, le_ticks\depth\<ROOT>_<day>.csv   LE_DepthRec / LE_TickRec top-10 book rows
  data\ticks\<ET day>.parquet|.csv.gz, data\depth\<ROOT>_<day>.*   engine/tickrec's stores (used when the raw file is gone; no bronze then)
  le_chronos\guard\<ROOT>_<MM-YY>_<D>_1m.csv                  LE_HistoryGuard: missing 1m bars from NinjaTrader's history server
                                                              (source "nt_barsrequest"). Depth is NEVER rebuilt from bars.

Disk (the PC had 1.5 GB free on 2026-12-01): ticks / depth are archived only while the archive drive has at least min_free_gb
(15 GB, above LE_TickRec's 10 GB and the Wall Street pack's 12 GB guards, so the archive can never push a recorder into its guard)
and the archive is under cap_gb (40 GB). Below that, BARS ONLY (~0.1 MB a day, the research export keeps working) down to
bars_min_free_gb (1 GB, so the 1.5 GB PC of 2026-12-01 still gets its bars); below that nothing. Bronze tick / depth payloads
are deleted bronze_raw_keep_days (14) after their date (their sha256, rows and bytes stay in the manifest); bars bronze, every
silver file and every manifest are kept forever. Silver is never deleted automatically: a full disk only PAUSES the archive. `prune --silver-before` exists for a human decision.

    python -X utf8 tools/chronos.py run [--day YYYY-MM-DD] [--days N] [--no-export] [--budget-s 1800]
    python -X utf8 tools/chronos.py status | coverage | storage | estimate | export | verify [--day D] | guard
    python -X utf8 tools/chronos.py prune [--apply] [--silver-before YYYY-MM-DD]
The PC runs it by itself once a night (engine/chronos_hook.maybe_run from the 5-minute ops task, after 17:20 ET, never in
01:30-16:10 ET on a weekday). Off: LE_CHRONOS=0. Tests: python -X utf8 -m tests.test_chronos.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sys
import time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
VERSION = "chronos-1"
SCHEMA = {"bars": 1, "ticks": 1, "depth": 1}
TICK_SIZE = {"NQ": 0.25, "MNQ": 0.25, "ES": 0.25, "MES": 0.25}
BAR_ROOTS = ("NQ", "MNQ", "ES", "MES")
TFS_ARCHIVED = (("1m", 60), ("5m", 300))
EXPORT_TFS = (("1m", 60), ("5m", 300), ("15m", 900), ("1h", 3600))
EXPORT_PREFER = {"NQ": ("NQ", "MNQ"), "ES": ("ES", "MES")}            # = tools/data_pull PREFER (an NQ chart, else MNQ: same points)
MONTH_CODE = {3: "H", 6: "M", 9: "U", 12: "Z"}
DEPTH_LEVELS = 10
DEPTH_FLOW = ("ba", "br", "aa", "ar", "ne", "k")                     # LE_DepthRec's extra columns (absent in LE_TickRec's depth)
DEFAULTS = {
    "min_free_gb": 15.0,            # never write below this (LE_TickRec stops at 10 GB, the Wall Street pack at 12 GB)
    "cap_gb": 40.0,                 # the archive stops growing above this (never deletes silver by itself)
    "bars_min_free_gb": 1.0,        # under min_free_gb / over cap: bars only (~0.1 MB a day) down to this; below it nothing
    "min_free_mem_gb": 1.5,         # red team 2026-12-10: ticks / depth only with this much FREE memory (a book day peaks ~0.6 GB in
                                    # this process; the 4 GB Surface runs NinjaTrader + the bot): else bars only that night
    "bronze_raw_keep_days": 14,     # tick / depth raw copies; bars bronze is kept forever (~25 KB a day)
    "tick_roots": ["NQ", "ES"],
    "depth_roots": ["NQ"],
    "lookback_days": 30,            # how far back a run looks for dates not archived yet (store-only days included)
    "guard_days": 30,               # how far back the History Guard is asked for missing 1m bars
    "guard_min_missing": 3,         # a date with at least this many missing 1m bars (beyond quiet single minutes) is requested
    "guard_roots": ["NQ", "ES"],    # MNQ is archived when recorded; the research files use NQ (else MNQ) and ES
    "settle_nights": 3,             # bars of a date are re-checked against the rolling le_feed file this many nights, then settled
    "format": "auto",               # auto = parquet when pyarrow imports, else csv.gz; "csv" forces csv.gz
}
TICK_GAP_RTH_S = 60                 # no trade for 60 s in 09:30-16:00 ET = a recorder hole (NQ trades many times a second)
TICK_GAP_ETH_S = 900                # overnight
DEPTH_GAP_RTH_S = 60
BAR_QUIET_MAX = 2                   # up to 2 missing minutes in a row = quiet minutes (NinjaTrader makes no bar without a trade)
JUMP_TICKS = 200                    # one trade 200 ticks (50 NQ points) away from the previous = flag (a contract mix, a bad print)
Q_OFFGRID, Q_NOQUOTE, Q_CROSSED, Q_BACKWARDS, Q_JUMP = 1, 2, 4, 8, 16


# ------------------------------------------------------------------------------------------------------------------ paths / config
def nt_dir() -> str | None:
    """Documents\\NinjaTrader 8 (None when there is none: the cloud). OLYMPUS_NT_DIR overrides (tests), as engine/tickrec.nt_dir."""
    o = os.environ.get("OLYMPUS_NT_DIR")
    if o:
        return o
    home = os.path.expanduser("~")
    for p in (os.path.join(home, "Documents", "NinjaTrader 8"), os.path.join(home, "OneDrive", "Documents", "NinjaTrader 8")):
        if os.path.isdir(p):
            return p
    return None


def data_dir() -> str:
    return os.environ.get("CHRONOS_DATA_DIR") or os.path.join(ROOT, "data")


def cfg() -> dict:
    c = dict(DEFAULTS)
    try:
        with open(os.path.join(data_dir(), "chronos.json"), encoding="utf-8") as fh:
            u = json.load(fh)
        if isinstance(u, dict):
            c.update({k: v for k, v in u.items() if k in DEFAULTS or k == "dir"})
    except Exception:  # noqa: BLE001
        pass
    if os.environ.get("CHRONOS_FORMAT"):
        c["format"] = os.environ["CHRONOS_FORMAT"]
    return c


def archive_dir(c: dict | None = None) -> str:
    c = c or cfg()
    return os.environ.get("CHRONOS_DIR") or c.get("dir") or os.path.join(data_dir(), "chronos")


def tiny_path() -> str:
    return os.path.join(data_dir(), "chronos_tiny.json")


def _has_pyarrow() -> bool:
    try:
        import pyarrow  # noqa: F401
        import pyarrow.parquet  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def silver_ext(c: dict | None = None) -> str:
    c = c or cfg()
    return ".parquet" if (str(c.get("format")) != "csv" and _has_pyarrow()) else ".csv.gz"


def _replace(src: str, dst: str) -> None:
    try:
        from engine import fsutil
        fsutil.replace(src, dst)
    except ImportError:
        os.replace(src, dst)


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _file_sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _read_json(path: str, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _drop_tmp(tmp: str) -> None:
    """red team 2026-12-10: a write that failed (disk full, a locked file) leaves no .tmp behind."""
    try:
        if os.path.exists(tmp):
            os.remove(tmp)
    except OSError:
        pass


def _write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=1, sort_keys=False, default=str)
        _replace(tmp, path)
    except BaseException:
        _drop_tmp(tmp)
        raise


def free_mem_gb() -> float | None:
    """Free physical memory in GB (Windows GlobalMemoryStatusEx, else /proc/meminfo MemAvailable); None when unknown."""
    try:
        if os.name == "nt":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = _MS()
            m.dwLength = ctypes.sizeof(_MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return m.ullAvailPhys / 1024 ** 3
            return None
        with open("/proc/meminfo", encoding="ascii") as fh:
            for ln in fh:
                if ln.startswith("MemAvailable:"):
                    return int(ln.split()[1]) / 1024 ** 2
    except Exception:  # noqa: BLE001
        return None
    return None


def free_gb(path: str) -> float | None:
    p = path
    while p and not os.path.exists(p):
        p = os.path.dirname(p)
    try:
        return shutil.disk_usage(p or ".").free / 1024 ** 3
    except OSError:
        return None


def dir_bytes(path: str) -> int:
    n = 0
    for d, _ds, fs in os.walk(path):
        for f in fs:
            try:
                n += os.path.getsize(os.path.join(d, f))
            except OSError:
                pass
    return n


# ------------------------------------------------------------------------------------------------------------------ calendar
def _cal():
    try:
        from engine import cme_calendar
        return cme_calendar
    except Exception:  # noqa: BLE001
        return None


def trading_date(ts: float) -> dt.date:
    """The CME trading date of unix time ts: 18:00 ET opens the next date (engine/cme_calendar.trading_date)."""
    return (dt.datetime.fromtimestamp(int(ts), ET) + dt.timedelta(hours=6)).date()


def is_trading_date(day: dt.date) -> bool:
    if day.weekday() >= 5:
        return False
    c = _cal()
    try:
        return not (c and c.full_closure(day))
    except Exception:  # noqa: BLE001
        return True


def session(day: dt.date) -> tuple[int, int]:
    """(start, end) unix seconds of trading date `day`: 18:00 ET the evening before -> 17:00 ET, or the early close."""
    prev = day - dt.timedelta(days=1)
    start = dt.datetime(prev.year, prev.month, prev.day, 18, 0, tzinfo=ET)
    end_min = 17 * 60
    c = _cal()
    try:
        e = c.early_close(day) if c else None
        if e:
            end_min = int(e)
    except Exception:  # noqa: BLE001
        pass
    end = dt.datetime(day.year, day.month, day.day, end_min // 60, end_min % 60, tzinfo=ET)
    return int(start.timestamp()), int(end.timestamp())


def trading_dates(last: dt.date, n: int) -> list[dt.date]:
    out, d = [], last
    while len(out) < n and (last - d).days < n * 2 + 10:
        if is_trading_date(d):
            out.append(d)
        d -= dt.timedelta(days=1)
    return out


def last_complete_date(now: float) -> dt.date | None:
    """The newest trading date whose session ended at least 15 minutes ago."""
    d = (dt.datetime.fromtimestamp(now, ET) + dt.timedelta(hours=6)).date()
    for _ in range(10):
        if is_trading_date(d) and session(d)[1] + 900 <= now:
            return d
        d -= dt.timedelta(days=1)
    return None


def front_contract(root: str, day: dt.date) -> str:
    """NinjaTrader name of the front quarterly contract ("NQ 12-26"): rolls ON the day 8 days before the 3rd Friday, the same rule
    as the bot's orders and the recorders (engine/tickrec.front_names, LE_TickRec.FrontName)."""
    y, m = day.year, day.month
    for _ in range(5):
        if m % 3 == 0:
            first = dt.date(y, m, 1)
            fri3 = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
            if day < fri3 - dt.timedelta(days=8):
                break
        m, y = (1, y + 1) if m == 12 else (m + 1, y)
    return "%s %02d-%02d" % (root, m, y % 100)


def contract_code(name: str) -> str:
    """'NQ 12-26' -> 'NQZ26' (CME code; the folder name). Anything else -> a safe folder name."""
    m = re.match(r"^\s*([A-Z0-9]+)\s+(\d{2})-(\d{2})\s*$", str(name or "").upper())
    if m and int(m.group(2)) in MONTH_CODE:
        return f"{m.group(1)}{MONTH_CODE[int(m.group(2))]}{m.group(3)}"
    return re.sub(r"[^A-Za-z0-9]+", "_", str(name or "UNKNOWN")).strip("_") or "UNKNOWN"


def near_roll(root: str, day: dt.date) -> bool:
    """Within a day of the recorders' roll switch: one raw file may hold two contracts (the rows carry no contract)."""
    return any(front_contract(root, day + dt.timedelta(days=k)) != front_contract(root, day) for k in (-1, 1))


def _et_str(ts: float) -> str:
    return dt.datetime.fromtimestamp(int(ts), ET).strftime("%Y-%m-%d %H:%M")


def _rth(ts) -> "object":
    """Boolean array: inside 09:30-16:00 ET."""
    import pandas as pd
    import numpy as np
    t = pd.DatetimeIndex(pd.to_datetime(np.asarray(ts), unit="s", utc=True)).tz_convert(ET)
    m = np.asarray(t.hour) * 60 + np.asarray(t.minute)
    return (m >= 570) & (m < 960)


# ------------------------------------------------------------------------------------------------------------------ raw slicing (bronze)
def _lead_int(line: bytes) -> int | None:
    i = line.find(b",")
    if i <= 0:
        return None
    try:
        return int(line[:i])
    except ValueError:
        return None


def slice_lines(paths: list[str], lo: int, hi: int, unit: int) -> tuple[bytes, list[dict]]:
    """The header + every line of the given recorder files whose first field (time: unit=1 seconds, 1000 = ms) is in [lo, hi),
    byte for byte, in file order. A torn last line (being written) is kept only if it parses; it is then validated in silver.
    -> (bronze bytes, [{file, bytes, mtime, sha256, lines_in}])."""
    out, header, srcs = [], None, []
    for p in paths:
        try:
            with open(p, "rb") as fh:
                raw = fh.read()
            st = os.stat(p)
        except OSError:
            continue
        lines = raw.split(b"\n")
        n_in, inside = 0, False
        last = len(lines) - 1 if raw.endswith(b"\n") else len(lines) - 2       # the index of the last COMPLETE line
        for k, ln in enumerate(lines):
            if not ln:
                continue
            if k == 0 and not ln[:1].isdigit():
                header = header or ln.rstrip(b"\r")
                continue
            t = _lead_int(ln)
            if t is None:
                # an unreadable line sitting between two session lines is part of what was recorded: kept (silver counts it as
                # malformed); a torn line at the very end (still being written) is not
                if inside and k <= last:
                    out.append(ln.rstrip(b"\r"))
                    n_in += 1
                continue
            inside = lo * unit <= t < hi * unit
            if inside:
                out.append(ln.rstrip(b"\r"))
                n_in += 1
        srcs.append({"file": os.path.basename(p), "bytes": st.st_size, "mtime": int(st.st_mtime), "sha256": _sha(raw), "lines_in": n_in})
    if not out:
        return b"", srcs
    body = b"\n".join(([header] if header else []) + out) + b"\n"
    return body, srcs


def _bronze_store(base: str, source: str, body: bytes) -> tuple[str, bool]:
    """Write body as <base>/<source>.csv.gz unless the SAME content is already there (any revision); a different content becomes the
    next revision (.r2, .r3 ...). Never overwrites. -> (path, new?)."""
    os.makedirs(base, exist_ok=True)
    want = _sha(body)
    revs = sorted(glob.glob(os.path.join(base, glob.escape(source) + "*.csv.gz")))
    for p in revs:
        try:
            with gzip.open(p, "rb") as fh:
                if _sha(fh.read()) == want:
                    return p, False
        except OSError:
            continue
    n = len(revs) + 1
    path = os.path.join(base, source + ("" if n == 1 else f".r{n}") + ".csv.gz")
    tmp = path + ".tmp"
    try:
        with open(tmp, "wb") as fh:
            fh.write(gzip.compress(body, compresslevel=6, mtime=0))
        with gzip.open(tmp, "rb") as fh:
            if _sha(fh.read()) != want:
                raise IOError("bronze read-back mismatch")
        _replace(tmp, path)
    except BaseException:
        _drop_tmp(tmp)
        raise
    return path, True


def bronze_revisions(base: str, source: str) -> list[str]:
    return sorted(glob.glob(os.path.join(base, glob.escape(source) + "*.csv.gz")), key=lambda p: (len(p), p))


# ------------------------------------------------------------------------------------------------------------------ silver writer
def write_silver(df, path: str, c: dict | None = None) -> dict:
    """temp-write -> read back -> check rows / columns / dtypes -> atomic rename. -> {path, sha256, rows, bytes, format}. Raises (and
    leaves nothing behind) when the read-back does not match: a half-written or unreadable day never looks finished."""
    import pandas as pd
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    try:
        if path.endswith(".parquet"):
            df.to_parquet(tmp, index=False, compression="zstd")
            back = pd.read_parquet(tmp)
        else:
            with open(tmp, "wb") as fh:
                fh.write(gzip.compress(df.to_csv(index=False).encode("utf-8"), compresslevel=6, mtime=0))
            back = pd.read_csv(tmp, compression="gzip", keep_default_na=False)
        if len(back) != len(df) or list(back.columns) != list(df.columns):
            raise IOError(f"read-back mismatch: {len(back)} rows / {list(back.columns)[:4]}")
        for col in df.columns:
            if df[col].dtype.kind in "iu" and len(df) and int(back[col].astype("int64").sum()) != int(df[col].astype("int64").sum()):
                raise IOError(f"read-back mismatch in column {col}")
        sha = _file_sha(tmp)
        size = os.path.getsize(tmp)
        _replace(tmp, path)
        return {"path": path, "sha256": sha, "rows": int(len(df)), "bytes": size,
                "format": "parquet+zstd" if path.endswith(".parquet") else "csv.gz"}
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def read_silver(path: str):
    import pandas as pd
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path, compression="gzip", keep_default_na=False)


def silver_path(arc: str, kind: str, root: str, contract: str, day: dt.date, ext: str) -> str:
    return os.path.join(arc, "silver", kind, root, contract_code(contract), day.isoformat() + ext)


def find_silver(arc: str, kind: str, root: str, contract: str, day: dt.date) -> str | None:
    for ext in (".parquet", ".csv.gz"):
        p = silver_path(arc, kind, root, contract, day, ext)
        if os.path.exists(p) and (ext != ".parquet" or _has_pyarrow()):
            return p
    return None


# ------------------------------------------------------------------------------------------------------------------ bars
BAR_COLS = ["ts_open", "ts_close", "o", "h", "l", "c", "volume", "complete", "src", "rev"]


def _read_body(body: bytes):
    """Recorder lines -> a frame with pandas' own number parsing. red team 2026-12-10: dtype=str made one Python string per cell
    (a 23 h book day = 16 M cells, ~600 MB on top, on a 4 GB Surface); numbers now parse straight to int64 / float64, and only a
    column holding an unreadable token stays text (_numeric turns that token into NaN, counted as malformed as before)."""
    import pandas as pd
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                  # DtypeWarning (a mixed column) is expected for a torn / garbage line
        return pd.read_csv(io.BytesIO(body), on_bad_lines="skip")


def _numeric(x):
    """Every text column -> numbers (unreadable = NaN); numeric columns are left as they are (no copy of a 16 M cell frame)."""
    import pandas as pd
    for col in x.columns:
        if x[col].dtype.kind not in "iufb":
            x[col] = pd.to_numeric(x[col], errors="coerce")
    return x


def parse_bars(body: bytes, tick: float, secs: int, src: str, rev: int, made_at: float | None = None):
    """Bronze bar lines (time,open,high,low,close,volume; time = bar OPEN unix s) -> silver frame + problems.
    Integer ticks; ts_close = open + period; complete = the bar had closed when the recorder wrote the file (made_at)."""
    import numpy as np
    import pandas as pd
    probs = {"malformed": 0, "offgrid": 0, "ohlc_bad": 0, "off_period": 0, "dupes": 0}
    if not body:
        return pd.DataFrame(columns=BAR_COLS), probs
    x = _read_body(body)
    n0 = body.count(b"\n") - 1
    x.columns = [str(cname).strip().lower() for cname in x.columns]
    need = ["time", "open", "high", "low", "close", "volume"]
    if any(k not in x.columns for k in need):
        probs["malformed"] = max(n0, 0)
        return pd.DataFrame(columns=BAR_COLS), probs
    x = x[need].apply(pd.to_numeric, errors="coerce")
    bad = x.isna().any(axis=1)
    probs["malformed"] = int(bad.sum()) + max(0, n0 - len(x))
    x = x[~bad]
    if not len(x):
        return pd.DataFrame(columns=BAR_COLS), probs
    off = (x["time"] % secs) != 0
    probs["off_period"] = int(off.sum())
    x = x[~off]
    pt = x[["open", "high", "low", "close"]] / tick
    grid = (pt - pt.round()).abs().max(axis=1) > 1e-6
    probs["offgrid"] = int(grid.sum())
    t = pt.round().astype("int64")
    ohlc_bad = (t["low"] > t[["open", "close"]].min(axis=1)) | (t["high"] < t[["open", "close"]].max(axis=1)) | (t["low"] > t["high"]) \
        | (x["volume"] < 0)
    probs["ohlc_bad"] = int(ohlc_bad.sum())
    keep = ~(grid | ohlc_bad)
    df = pd.DataFrame({"ts_open": x["time"].astype("int64"), "o": t["open"], "h": t["high"], "l": t["low"], "c": t["close"],
                       "volume": x["volume"].round().astype("int64")})[keep.to_numpy()]
    n1 = len(df)
    df = df.drop_duplicates("ts_open", keep="last")                      # a rewritten history line wins over the older copy
    probs["dupes"] = n1 - len(df)
    df["ts_close"] = df["ts_open"] + secs
    made = made_at if made_at is not None else time.time()
    df["complete"] = (df["ts_close"] <= made + 1).astype("int8")
    df["src"] = src
    df["rev"] = np.int16(rev)
    return df[BAR_COLS].sort_values("ts_open").reset_index(drop=True), probs


def bar_gaps(ts_open, day: dt.date, secs: int) -> tuple[list, int, int]:
    """Missing bars of the session: ([[start ET, end ET, n]] runs longer than BAR_QUIET_MAX bars, quiet single misses, expected)."""
    lo, hi = session(day)
    exp = list(range(lo, hi, secs))
    have = set(int(t) for t in ts_open)
    miss = [t for t in exp if t not in have]
    runs, quiet, i = [], 0, 0
    while i < len(miss):
        j = i
        while j + 1 < len(miss) and miss[j + 1] == miss[j] + secs:
            j += 1
        n = j - i + 1
        if n > BAR_QUIET_MAX:
            runs.append([_et_str(miss[i]), _et_str(miss[j] + secs), n])
        else:
            quiet += n
        i = j + 1
    return runs, quiet, len(exp)


def merge_bars(frames: list, tick_tol: int = 1):
    """Union by ts_open; the first frame wins (le_feed > nt_barsrequest > older silver); a later frame only fills missing bars.
    A bar two sources disagree on by more than tick_tol ticks in any of OHLC is a contradiction: the winner stays, the loser is
    returned for quarantine. -> (merged, contradictions)."""
    import pandas as pd
    out, bad = None, []
    for f in frames:
        if f is None or not len(f):
            continue
        if out is None:
            out = f.copy()
            continue
        m = f.merge(out[["ts_open", "o", "h", "l", "c"]], on="ts_open", how="left", suffixes=("", "_w"))
        both = m["o_w"].notna()
        diff = pd.concat([(m[k] - m[k + "_w"]).abs() for k in "ohlc"], axis=1).max(axis=1)
        clash = both & (diff > tick_tol)
        if clash.any():
            bad.append(f[clash.to_numpy()])
        out = pd.concat([out, f[(~both).to_numpy()]], ignore_index=True)
    if out is None:
        return None, None
    out = out.sort_values("ts_open").reset_index(drop=True)
    return out, (pd.concat(bad, ignore_index=True) if bad else None)


def le_feed_files(nd: str) -> list[dict]:
    """The bar files the recorders keep now: [{root, tf, secs, path, contract, contract_src, ok}] (le_feed\\, never the shadow\\)."""
    out = []
    fd = os.path.join(nd, "le_feed")
    for root in BAR_ROOTS:
        ip = os.path.join(fd, f"{root}_instrument.txt")
        try:
            contract = open(ip, encoding="utf-8").read().strip().splitlines()[0].strip()
            csrc, imt = "instrument.txt", os.path.getmtime(ip)
        except (OSError, IndexError):
            contract, csrc, imt = None, None, None
        for tf, secs in TFS_ARCHIVED:
            p = os.path.join(fd, f"{root}_{tf}.csv")
            if not os.path.exists(p):
                continue
            ok = True
            # the add-on writes the instrument file, then re-requests the bars: a newer instrument file than the bar file = the
            # contract of the rows is not known for sure yet (a roll in progress) -> not archived this run
            if imt is not None and imt > os.path.getmtime(p) + 120:
                ok = False
            out.append({"root": root, "tf": tf, "secs": secs, "path": p, "contract": contract, "contract_src": csrc, "ok": ok})
    return out


GUARD_RX = re.compile(r"^(?P<root>[A-Z]+)_(?P<mm>\d{2})-(?P<yy>\d{2})_(?P<day>\d{4}-\d{2}-\d{2})_1m\.csv$")


def guard_files(nd: str, day: dt.date) -> list[dict]:
    out = []
    for p in glob.glob(os.path.join(nd, "le_chronos", "guard", f"*_{day.isoformat()}_1m.csv")):
        m = GUARD_RX.match(os.path.basename(p))
        if m:
            out.append({"root": m["root"], "contract": f"{m['root']} {m['mm']}-{m['yy']}", "path": p})
    return out


def code_to_name(code: str) -> str:
    """'NQZ26' -> 'NQ 12-26' (the inverse of contract_code)."""
    m = re.match(r"^([A-Z0-9]+?)([HMUZ])(\d{2})$", str(code or ""))
    if not m:
        return code
    mm = {v: k for k, v in MONTH_CODE.items()}[m.group(2)]
    return f"{m.group(1)} {mm:02d}-{m.group(3)}"


def archive_bars(arc: str, nd: str | None, day: dt.date, c: dict, now: float, man: dict, ext: str, prev_files: list) -> None:
    """Bronze + silver 1m / 5m bars of one trading date, every root and contract seen. Step 1: today's slice of every live source
    (le_feed rolling files, History Guard answers) becomes bronze when its content is new (a changed slice = the next revision).
    Step 2: every stream that has bronze for the date (also one the rolling le_feed file has since trimmed away) is rebuilt from ALL
    its bronze revisions: le_feed newest first, older revisions and the guard's bars only fill missing minutes; a bar two of them
    disagree on (> 1 tick) goes to quarantine."""
    lo, hi = session(day)
    prev_by_path = {e.get("path"): e for e in prev_files}
    new_srcs: dict = {}                                  # bronze path -> the live files it was sliced from (this run)
    if nd:
        for f in le_feed_files(nd):
            if not f["contract"]:
                man["missing"].append({"kind": "bars_" + f["tf"], "root": f["root"], "why": "no <ROOT>_instrument.txt: contract unknown"})
                continue
            if not f["ok"]:
                man["missing"].append({"kind": "bars_" + f["tf"], "root": f["root"],
                                       "why": "instrument file newer than the bars (roll in progress): retried next run"})
                continue
            body, srcs = slice_lines([f["path"]], lo, hi, 1)
            if body:
                bdir = os.path.join(arc, "bronze", "bars_" + f["tf"], f["root"], contract_code(f["contract"]), day.isoformat())
                bp, new = _bronze_store(bdir, "le_feed", body)
                new_srcs[bp] = (srcs, new, _sha(body), body.count(b"\n") - 1)
        for g in guard_files(nd, day):
            body, srcs = slice_lines([g["path"]], lo, hi, 1)
            if body:
                bdir = os.path.join(arc, "bronze", "bars_1m", g["root"], contract_code(g["contract"]), day.isoformat())
                bp, new = _bronze_store(bdir, "nt_barsrequest", body)
                new_srcs[bp] = (srcs, new, _sha(body), body.count(b"\n") - 1)
    for kind, secs in (("bars_1m", 60), ("bars_5m", 300)):
        for bdir in sorted(glob.glob(os.path.join(arc, "bronze", kind, "*", "*", day.isoformat()))):
            parts = bdir.split(os.sep)
            root, code = parts[-3], parts[-2]
            contract = code_to_name(code)
            tick = TICK_SIZE.get(root, 0.25)
            frames, problems, entries = [], {}, []
            for source in ("le_feed", "nt_barsrequest"):
                revs = bronze_revisions(bdir, source)
                for k, bp in enumerate(reversed(revs)):
                    rel = os.path.relpath(bp, arc).replace(os.sep, "/")
                    with gzip.open(bp, "rb") as fh:
                        body = fh.read()
                    if bp in new_srcs:
                        srcs, new, raw_sha, nrows = new_srcs[bp]
                        e = prev_by_path.get(rel) if not new else None
                        e = e or _entry("bronze", kind, root, contract, day, bp, arc, source=source, rows=nrows, raw_sha256=raw_sha,
                                        source_files=srcs, schema=0, new=new)
                    else:
                        e = prev_by_path.get(rel) or _entry("bronze", kind, root, contract, day, bp, arc, source=source,
                                                            rows=body.count(b"\n") - 1, raw_sha256=_sha(body), schema=0)
                    entries.append(e)
                    df, pr = parse_bars(body, tick, secs, source, len(revs) - k, made_at=os.path.getmtime(bp))
                    frames.append(df[(df["ts_open"] >= lo) & (df["ts_open"] < hi)])
                    for kk, v in pr.items():
                        problems[kk] = problems.get(kk, 0) + v
            man["files"].extend(entries)
            merged, clash = merge_bars(frames)
            if merged is None or not len(merged):
                man["missing"].append({"kind": kind, "root": root, "contract": contract, "why": "no valid bar in the session",
                                       "problems": problems})
                continue
            if clash is not None and len(clash):
                qp = os.path.join(arc, "quarantine", day.isoformat(), f"{kind}_{root}_{code}.csv")
                os.makedirs(os.path.dirname(qp), exist_ok=True)
                clash.to_csv(qp, index=False)
                problems["contradictions"] = int(len(clash))
            rec = _publish(arc, kind, root, contract, day, merged, ext, c, ["ts_open", "o", "h", "l", "c", "volume", "src"])
            runs, quiet, expected = bar_gaps(merged["ts_open"], day, secs)
            st = "warn" if (runs or problems.get("contradictions") or problems.get("ohlc_bad") or problems.get("offgrid")) else "ok"
            cov = round(100.0 * (expected - sum(r[2] for r in runs) - quiet) / expected, 2) if expected else 0.0
            e = _entry("silver", kind, root, contract, day, rec["path"], arc, source="+".join(sorted(set(merged["src"]))),
                       rows=rec["rows"], sha256=rec["sha256"], nbytes=rec["bytes"], fmt=rec["format"],
                       first=int(merged["ts_open"].iloc[0]), last=int(merged["ts_close"].iloc[-1]), schema=SCHEMA["bars"])
            e.update({"gaps": runs, "quiet_missing": quiet, "expected": expected, "coverage_pct": cov, "problems": problems,
                      "front": contract == front_contract(root, day), "validation": st,
                      "revisions": {s: len(bronze_revisions(bdir, s)) for s in ("le_feed", "nt_barsrequest") if bronze_revisions(bdir, s)}})
            man["files"].append(e)


def _publish(arc, kind, root, contract, day, df, ext, c, cols) -> dict:
    """Silver for one stream: kept as it is when the stored file already holds the same rows (no rewrite, same sha256), else the
    atomic write; the same date in the other format (pyarrow came / went) is removed after the new file is in place."""
    sp = silver_path(arc, kind, root, contract, day, ext)
    old = find_silver(arc, kind, root, contract, day)
    if old:
        try:
            prev = read_silver(old)
            same = len(prev) == len(df) and all(
                (prev[k].astype(str).to_numpy() == df[k].astype(str).to_numpy()).all() for k in cols)
            if same:
                return {"path": old, "sha256": _file_sha(old), "rows": int(len(prev)), "bytes": os.path.getsize(old),
                        "format": "parquet+zstd" if old.endswith(".parquet") else "csv.gz", "unchanged": True}
        except Exception:  # noqa: BLE001
            pass
    rec = write_silver(df, sp, c)
    for e2 in (".parquet", ".csv.gz"):
        o = silver_path(arc, kind, root, contract, day, e2)
        if o != sp and os.path.exists(o):
            os.remove(o)
    return rec


# ------------------------------------------------------------------------------------------------------------------ ticks
TICK_COLS = ["ts_ns", "seq", "px", "size", "bid", "ask", "side", "side_m", "q"]


def classify(px, bid, ask):
    """Aggressor side: quote rule (price >= ask -> +1 buyer lifted the ask, <= bid -> -1), inside / no quote -> tick rule (up +1,
    down -1, same -> previous). -> (side int8, method int8: 1 quote, 2 tick rule, 0 none). Same rules as engine/tickrec.classify."""
    import numpy as np
    n = len(px)
    side = np.zeros(n, dtype=np.int8)
    meth = np.zeros(n, dtype=np.int8)
    q = (bid > 0) & (ask > 0) & (ask > bid)
    up = q & (px >= ask)
    dn = q & (px <= bid)
    side[up], meth[up] = 1, 1
    side[dn], meth[dn] = -1, 1
    d = np.diff(px, prepend=px[0] if n else 0)
    tr = np.where(d > 0, 1, np.where(d < 0, -1, 0)).astype(np.int8)
    last = 0
    for i in np.flatnonzero(meth == 0):                  # usually a small share; a plain loop keeps "same price -> previous side"
        s = tr[i] if tr[i] != 0 else (side[i - 1] if i else last)
        side[i] = s
        meth[i] = 2 if s != 0 else 0
    return side, meth


def parse_ticks(body: bytes, tick: float):
    """Bronze tick lines (t_ms,price,size,bid,ask) -> silver frame (recorded order kept, seq = line order) + problems."""
    import pandas as pd
    probs = {"malformed": 0, "nonpositive": 0, "offgrid": 0, "noquote": 0, "crossed": 0, "backwards": 0, "jumps": 0}
    if not body:
        return pd.DataFrame(columns=TICK_COLS), probs
    x = _read_body(body)
    n0 = body.count(b"\n") - 1
    x.columns = [str(cname).strip().lower() for cname in x.columns]
    if any(k not in x.columns for k in ("t_ms", "price", "size")):
        probs["malformed"] = n0
        return pd.DataFrame(columns=TICK_COLS), probs
    for k in ("bid", "ask"):
        if k not in x.columns:
            x[k] = "0"
    x = _numeric(x[["t_ms", "price", "size", "bid", "ask"]].copy())
    probs["malformed"] = max(0, n0 - len(x))
    return ticks_frame(x, tick, probs)


def ticks_frame(x, tick: float, probs: dict | None = None):
    """Columns t_ms, price, size, bid, ask (floats, NaN allowed) -> the silver tick frame. Also used for engine/tickrec's store."""
    import numpy as np
    import pandas as pd
    probs = probs if probs is not None else {"malformed": 0, "nonpositive": 0, "offgrid": 0, "noquote": 0, "crossed": 0,
                                             "backwards": 0, "jumps": 0}
    seq = np.arange(len(x), dtype=np.int64)
    bad = x[["t_ms", "price", "size"]].isna().any(axis=1).to_numpy()
    probs["malformed"] = probs.get("malformed", 0) + int(bad.sum())
    x, seq = x[~bad], seq[~bad]
    nonpos = ((x["price"] <= 0) | (x["size"] <= 0)).to_numpy()
    probs["nonpositive"] = int(nonpos.sum())
    x, seq = x[~nonpos], seq[~nonpos]
    x = x.fillna({"bid": 0, "ask": 0})
    p = x["price"].to_numpy(dtype=np.float64) / tick
    b = x["bid"].clip(lower=0).to_numpy(dtype=np.float64) / tick
    a = x["ask"].clip(lower=0).to_numpy(dtype=np.float64) / tick
    pt, bt, at = np.round(p).astype(np.int64), np.round(b).astype(np.int64), np.round(a).astype(np.int64)
    qf = np.zeros(len(x), dtype=np.int16)
    off = np.abs(p - pt) > 1e-6
    qf[off] |= Q_OFFGRID
    noq = (bt <= 0) | (at <= 0)
    qf[noq] |= Q_NOQUOTE
    crossed = ~noq & (bt >= at)
    qf[crossed] |= Q_CROSSED
    t = x["t_ms"].to_numpy(dtype=np.float64).astype(np.int64)
    back = np.zeros(len(t), dtype=bool)
    if len(t) > 1:
        back[1:] = t[1:] < np.maximum.accumulate(t)[:-1]
    qf[back] |= Q_BACKWARDS
    jump = np.zeros(len(pt), dtype=bool)
    if len(pt) > 1:
        jump[1:] = np.abs(np.diff(pt)) > JUMP_TICKS
    qf[jump] |= Q_JUMP
    side, meth = classify(pt.astype(np.float64), bt.astype(np.float64), at.astype(np.float64))
    probs.update({"offgrid": int(off.sum()), "noquote": int(noq.sum()), "crossed": int(crossed.sum()), "backwards": int(back.sum()),
                  "jumps": int(jump.sum())})
    df = pd.DataFrame({"ts_ns": t * 1_000_000, "seq": seq.astype(np.int32), "px": pt.astype(np.int32),
                       "size": np.round(x["size"].to_numpy(dtype=np.float64)).astype(np.int32), "bid": bt.astype(np.int32),
                       "ask": at.astype(np.int32), "side": side, "side_m": meth, "q": qf})
    return df.reset_index(drop=True), probs


def time_gaps(ts_s, lo: int, hi: int, rth_s: int, eth_s: int, early_ok: bool = True) -> list:
    """Holes in a stream of event times (seconds): [[start ET, end ET, seconds]] longer than rth_s in RTH / eth_s outside, including
    the session edges (a stream that starts late or stops early). Never the 17:00-18:00 break (outside the session)."""
    import numpy as np
    t = np.sort(np.asarray(ts_s, dtype=np.float64))
    pts = np.concatenate([[lo], t, [hi]])
    d = np.diff(pts)
    mid = pts[:-1] + d / 2
    rth = _rth(mid.astype(np.int64))
    lim = np.where(rth, rth_s, eth_s)
    out = []
    for i in np.flatnonzero(d > lim):
        out.append([_et_str(pts[i]), _et_str(pts[i + 1]), int(d[i])])
    return out


def _store_frame(path: str):
    """engine/tickrec's store file. red team 2026-12-10: read in ONE go and closed before parsing, so the file is held open for a
    blink, not the seconds pandas takes: tickrec's ingest replaces these files every 15 minutes after 16:05 ET and a reader
    holding one open on Windows makes its rename fail."""
    import pandas as pd
    if path.endswith(".parquet") and not _has_pyarrow():
        return None
    with open(path, "rb") as fh:
        raw = fh.read()
    if path.endswith(".parquet"):
        return pd.read_parquet(io.BytesIO(raw))
    return pd.read_csv(io.BytesIO(raw), compression="gzip" if path.endswith(".gz") else None)


def tick_candidates(nd: str | None, dd: str, root: str, day: dt.date, lo: int, hi: int) -> list[dict]:
    """The sources of one root's trades for the session, each with its rows in the window: raw live, raw backfill, the store."""
    prev = day - dt.timedelta(days=1)
    out = []
    if nd:
        for source, pat in (("le_ticks", "{r}_{d}.csv"), ("le_ticks_bf", "bf_{r}_{d}.csv")):
            paths = [os.path.join(nd, "le_ticks", pat.format(r=root, d=x.isoformat())) for x in (prev, day)]
            paths = [p for p in paths if os.path.exists(p)]
            if paths:
                body, srcs = slice_lines(paths, lo, hi, 1000)
                if body:
                    out.append({"source": source, "body": body, "srcs": srcs, "rows": body.count(b"\n") - 1})
    frames, srcs = [], []
    for x in (prev, day):
        for ext in (".parquet", ".csv.gz"):
            p = os.path.join(dd, "ticks", x.isoformat() + ext)
            if os.path.exists(p):
                try:
                    f = _store_frame(p)
                except Exception:  # noqa: BLE001
                    f = None
                if f is not None and len(f):
                    f = f[(f["root"] == root) & (f["t_ns"] >= lo * 1_000_000_000) & (f["t_ns"] < hi * 1_000_000_000)]
                    if len(f):
                        frames.append(f)
                        srcs.append({"file": "data/ticks/" + os.path.basename(p), "bytes": os.path.getsize(p),
                                     "mtime": int(os.path.getmtime(p)), "sha256": _file_sha(p), "lines_in": int(len(f))})
                break
    if frames:
        import pandas as pd
        f = pd.concat(frames, ignore_index=True)
        out.append({"source": "tickrec_store", "frame": f, "srcs": srcs, "rows": int(len(f))})
    return out


def archive_stream(arc: str, kind: str, root: str, day: dt.date, cands: list, c: dict, man: dict, ext: str, prev_files: list) -> None:
    """Ticks or depth of one root and date. The candidate with the most rows in the session wins (a raw recording first on a tie:
    it has bronze); the others' row counts are recorded. A silver already built is NEVER replaced by a source with the same or
    fewer rows (the raw file deleted after 7 days leaves the store copy: same rows, so the raw-backed silver stays); a source with
    MORE rows (the history server's whole day) replaces it, and the earlier bronze stays listed."""
    lo, hi = session(day)
    contract = front_contract(root, day)
    prev = next((e for e in prev_files if e.get("layer") == "silver" and e.get("kind") == kind and e.get("root") == root
                 and e.get("contract") == contract), None)
    prev_ok = bool(prev) and not prev.get("pruned") and os.path.exists(os.path.join(arc, prev["path"]))
    if not cands and not prev_ok:
        man["missing"].append({"kind": kind, "root": root, "why": "nothing recorded for this session (raw files and store)"})
        return
    cands = sorted(cands, key=lambda k: (-k["rows"], 0 if "body" in k else 1))
    if prev_ok and (not cands or cands[0]["rows"] <= int(prev.get("in_rows") or prev.get("rows") or 0)):
        keep = [e for e in prev_files if e.get("kind") == kind and e.get("root") == root and e.get("layer") == "silver"
                and e.get("contract") == contract]
        man["files"].extend(keep)                       # nothing better: the stored silver stays as it is (bronze carried later)
        return
    win = cands[0]
    alts = [{"source": k["source"], "rows": k["rows"]} for k in cands[1:]]
    tick = TICK_SIZE.get(root, 0.25)
    if "body" in win:
        bdir = os.path.join(arc, "bronze", kind, root, contract_code(contract), day.isoformat())
        bp, new = _bronze_store(bdir, win["source"], win["body"])
        rel = os.path.relpath(bp, arc).replace(os.sep, "/")
        if not any(e.get("path") == rel for e in prev_files):
            man["files"].append(_entry("bronze", kind, root, contract, day, bp, arc, source=win["source"], rows=win["rows"],
                                       raw_sha256=_sha(win["body"]), source_files=win["srcs"], schema=0, new=new))
    if kind == "ticks":
        if "body" in win:
            df, probs = parse_ticks(win["body"], tick)
        else:
            f = win["frame"]
            x = f.assign(t_ms=f["t_ns"].astype("int64") // 1_000_000)[["t_ms", "price", "size", "bid", "ask"]].astype("float64")
            df, probs = ticks_frame(x.reset_index(drop=True), tick)
        gaps = time_gaps(df["ts_ns"].to_numpy() // 1_000_000_000, lo, hi, TICK_GAP_RTH_S, TICK_GAP_ETH_S)
    else:
        df, probs = parse_depth(win["body"], tick) if "body" in win else frame_depth(win["frame"].reset_index(drop=True), tick)
        gaps = time_gaps(df["ts_ns"].to_numpy() // 1_000_000_000, lo, hi, DEPTH_GAP_RTH_S, TICK_GAP_ETH_S) if len(df) else []
    if not len(df):
        man["missing"].append({"kind": kind, "root": root, "why": f"{win['source']}: no valid row", "problems": probs})
        return
    rec = _publish(arc, kind, root, contract, day, df, ext, c, ["ts_ns", "seq"])
    bad = probs.get("malformed", 0) + probs.get("nonpositive", 0)
    st, notes = "ok", []
    if gaps or probs.get("crossed") or probs.get("backwards") or probs.get("jumps") or probs.get("offgrid"):
        st = "warn"
    if bad > 0.01 * max(1, len(df)):
        st = "bad"
        notes.append("over 1% malformed rows")
    if near_roll(root, day):
        st = "warn" if st == "ok" else st
        notes.append("roll window: the recorder rows carry no contract; a file switched mid-day may hold two contracts (see jumps)")
    if "body" not in win:
        notes.append("raw recorder file already deleted (engine/tickrec keeps it 7 days): silver built from the store, no bronze")
    e = _entry("silver", kind, root, contract, day, rec["path"], arc, source=win["source"], rows=rec["rows"], sha256=rec["sha256"],
               nbytes=rec["bytes"], fmt=rec["format"], first=int(df["ts_ns"].min() // 1_000_000_000),
               last=int(df["ts_ns"].max() // 1_000_000_000), schema=SCHEMA[kind])
    e.update({"in_rows": int(win["rows"]), "gaps": gaps, "problems": probs, "alternates": alts, "validation": st, "notes": notes,
              "contract_src": "front rule (the recorder rows carry no contract)"})
    if kind == "ticks":
        e["sides"] = {"quote": int((df["side_m"] == 1).sum()), "tick_rule": int((df["side_m"] == 2).sum()),
                      "none": int((df["side_m"] == 0).sum())}
    man["files"].append(e)


# ------------------------------------------------------------------------------------------------------------------ depth
def depth_cols(flow: bool = False) -> list:
    base = ["bp"] + [f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, DEPTH_LEVELS + 1)]
    return base + (list(DEPTH_FLOW) if flow else [])


def parse_depth(body: bytes, tick: float):
    """Bronze book lines (t_ms,bp,bd1..10,bs1..10,ad1..10,as1..10[,ba,br,aa,ar,ne,k]) -> silver (bp in integer ticks, offsets in
    ticks, -1 = no level; sizes, 0 = no level; LE_DepthRec's flow columns when present, else absent). Exact duplicate rows (same
    time and the same book) are dropped (two writers / a re-flush), counted."""
    import pandas as pd
    probs = {"malformed": 0, "offgrid": 0, "dupes": 0, "backwards": 0}
    if not body:
        return pd.DataFrame(), probs
    x = _read_body(body)
    n0 = body.count(b"\n") - 1
    x.columns = [str(cname).strip().lower() for cname in x.columns]
    if "t_ms" not in x.columns or "bp" not in x.columns:
        probs["malformed"] = n0
        return pd.DataFrame(), probs
    probs["malformed"] = max(0, n0 - len(x))
    x = _numeric(x)
    bad = x[["t_ms", "bp"]].isna().any(axis=1)
    probs["malformed"] += int(bad.sum())
    x = x[~bad]
    return frame_depth(x, tick, probs)


def frame_depth(x, tick: float, probs: dict | None = None):
    import numpy as np
    import pandas as pd
    probs = probs if probs is not None else {"malformed": 0, "offgrid": 0, "dupes": 0, "backwards": 0}
    if "t_ns" not in x.columns and "t_ms" in x.columns:
        x = x.assign(t_ns=x["t_ms"].astype("int64") * 1_000_000)
    flow = all(k in x.columns for k in DEPTH_FLOW)
    seq = np.arange(len(x), dtype=np.int32)
    bp = x["bp"].astype(float).to_numpy() / tick
    bpt = np.round(bp).astype(np.int64)
    probs["offgrid"] = int((np.abs(bp - bpt) > 1e-6).sum())
    out = {"ts_ns": x["t_ns"].astype("int64").to_numpy(), "seq": seq, "bp": bpt.astype(np.int32)}
    for col in depth_cols(False)[1:] + (list(DEPTH_FLOW) if flow else []):
        if col in x.columns:
            fill = -1 if col[:2] in ("bd", "ad") else 0
            out[col] = x[col].astype(float).fillna(fill).round().astype(np.int32).to_numpy()
        else:
            out[col] = np.full(len(x), -1 if col[:2] in ("bd", "ad") else 0, dtype=np.int32)
    df = pd.DataFrame(out)
    n1 = len(df)
    df = df.drop_duplicates(subset=[k for k in df.columns if k != "seq"], keep="first")
    probs["dupes"] = probs.get("dupes", 0) + n1 - len(df)
    t = df["ts_ns"].to_numpy()
    if len(t) > 1:
        probs["backwards"] = int((t[1:] < np.maximum.accumulate(t)[:-1]).sum())
    # level-1 ask 0 ticks above the best bid = a locked book row (a crossed one would be negative, which the recorder's -1 = "no
    # level" cannot tell apart: a known limit of the format, docs/CHRONOS.md)
    probs["locked"] = int(((df["ad1"] == 0) & (df["as1"] > 0)).sum())
    return df.reset_index(drop=True), probs


def depth_candidates(nd: str | None, dd: str, root: str, day: dt.date, lo: int, hi: int) -> list[dict]:
    prev = day - dt.timedelta(days=1)
    out = []
    if nd:
        for source, sub in (("le_depth", ("le_depth",)), ("le_ticks_depth", ("le_ticks", "depth"))):
            paths = [os.path.join(nd, *sub, f"{root}_{x.isoformat()}.csv") for x in (prev, day)]
            paths = [p for p in paths if os.path.exists(p)]
            if paths:
                body, srcs = slice_lines(paths, lo, hi, 1000)
                if body:
                    out.append({"source": source, "body": body, "srcs": srcs, "rows": body.count(b"\n") - 1})
    frames, srcs = [], []
    for x in (prev, day):
        for ext in (".parquet", ".csv.gz"):
            p = os.path.join(dd, "depth", f"{root}_{x.isoformat()}{ext}")
            if os.path.exists(p):
                try:
                    f = _store_frame(p)
                except Exception:  # noqa: BLE001
                    f = None
                if f is not None and len(f) and "t_ms" in f.columns:
                    f = f[(f["t_ms"] >= lo * 1000) & (f["t_ms"] < hi * 1000)]
                    if len(f):
                        frames.append(f)
                        srcs.append({"file": f"data/depth/{os.path.basename(p)}", "bytes": os.path.getsize(p),
                                     "mtime": int(os.path.getmtime(p)), "sha256": _file_sha(p), "lines_in": int(len(f))})
                break
    if frames:
        import pandas as pd
        f = pd.concat(frames, ignore_index=True)
        out.append({"source": "depth_store", "frame": f, "srcs": srcs, "rows": int(len(f))})
    return out


# ------------------------------------------------------------------------------------------------------------------ manifest
def _entry(layer, kind, root, contract, day, path, arc, source, rows, sha256=None, nbytes=None, fmt=None, first=None, last=None,
           raw_sha256=None, source_files=None, schema=None, new=None) -> dict:
    e = {"layer": layer, "kind": kind, "root": root, "contract": contract, "trading_date": day.isoformat(),
         "path": os.path.relpath(path, arc).replace(os.sep, "/"), "source": source, "rows": int(rows),
         "sha256": sha256 or _file_sha(path), "bytes": int(nbytes if nbytes is not None else os.path.getsize(path)),
         "schema": schema, "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    if fmt:
        e["format"] = fmt
    if layer == "bronze":
        e["format"] = "csv.gz (verbatim recorder lines)"
        e["raw_sha256"] = raw_sha256
        e["source_files"] = source_files or []
        e["validation"] = "as recorded"
    if first is not None:
        e["first_ts"], e["last_ts"] = int(first), int(last)
        e["first_et"], e["last_et"] = _et_str(first), _et_str(last)
    if new is not None:
        e["new"] = bool(new)
    return e


def manifest_path(arc: str, day: dt.date) -> str:
    return os.path.join(arc, "manifest", day.isoformat() + ".json")


def day_status(man: dict) -> str:
    sil = [e for e in man["files"] if e.get("layer") == "silver"]
    if not sil:
        return "missing"
    vs = [e.get("validation") for e in sil]
    if "bad" in vs:
        return "bad"
    kinds = {e["kind"] for e in sil}
    if "bars_1m" not in kinds:
        return "partial"
    return "warn" if "warn" in vs or man["missing"] else "ok"


def archive_day(day: dt.date, now: float | None = None, c: dict | None = None, nd: str | None = "auto",
                kinds=("bars", "ticks", "depth")) -> dict:
    """Every stream of one CME trading date -> bronze / silver + manifest/<day>.json. Idempotent: an unchanged source writes
    nothing new (bronze is matched by content, silver by its rows), and nothing already archived is ever dropped from the manifest."""
    c = c or cfg()
    now = time.time() if now is None else now
    nd = nt_dir() if nd == "auto" else nd
    arc = archive_dir(c)
    dd = data_dir()
    ext = silver_ext(c)
    old = _read_json(manifest_path(arc, day), {}) or {}
    prev_files = old.get("files") or []
    s0, s1 = session(day)
    man = {"v": 1, "chronos": VERSION, "trading_date": day.isoformat(), "session_et": [_et_str(s0), _et_str(s1)],
           "created": old.get("created") or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "files": [], "missing": [],
           "runs": int(old.get("runs") or 0) + 1}
    if "bars" in kinds:
        archive_bars(arc, nd, day, c, now, man, ext, prev_files)
    if "ticks" in kinds:
        for root in c.get("tick_roots") or []:
            archive_stream(arc, "ticks", root, day, tick_candidates(nd, dd, root, day, s0, s1), c, man, ext, prev_files)
    if "depth" in kinds:
        for root in c.get("depth_roots") or []:
            archive_stream(arc, "depth", root, day, depth_candidates(nd, dd, root, day, s0, s1), c, man, ext, prev_files)
    # nothing archived before is dropped: a bronze file (also one whose payload was pruned: its sha256 / rows / bytes are the
    # permanent record) or a silver stream this run did not touch stays listed as it was
    have = {e["path"] for e in man["files"]}
    for e in prev_files:
        if e.get("path") in have:
            continue
        if e.get("pruned") or os.path.exists(os.path.join(arc, e["path"])):
            man["files"].append(e)
            have.add(e["path"])
    seen = {(e.get("kind"), e.get("root")) for e in man["files"] if e.get("layer") == "silver"}
    man["missing"] = [m for m in man["missing"] if (m.get("kind"), m.get("root")) not in seen or m.get("contract")]
    man["status"] = day_status(man)
    man["silver_format"] = "parquet+zstd" if ext == ".parquet" else "csv.gz (pyarrow not installed)"
    _write_json(manifest_path(arc, day), man)
    return man


def verify_day(day: dt.date, c: dict | None = None) -> dict:
    """Re-hash every file the manifest lists: ok / changed / missing (a pruned bronze payload is 'pruned', not missing)."""
    arc = archive_dir(c)
    man = _read_json(manifest_path(arc, day), None)
    if not man:
        return {"day": day.isoformat(), "ok": False, "why": "no manifest"}
    res = {"day": day.isoformat(), "ok": True, "checked": 0, "changed": [], "missing": [], "pruned": 0}
    for e in man.get("files") or []:
        p = os.path.join(arc, e["path"])
        if e.get("pruned"):
            res["pruned"] += 1
            continue
        if not os.path.exists(p):
            res["missing"].append(e["path"])
            res["ok"] = False
            continue
        res["checked"] += 1
        if _file_sha(p) != e.get("sha256"):
            res["changed"].append(e["path"])
            res["ok"] = False
    return res


# ------------------------------------------------------------------------------------------------------------------ retention
def prune(c: dict | None = None, now: float | None = None, apply: bool = False, silver_before: str | None = None) -> dict:
    """Bronze tick / depth payloads older than bronze_raw_keep_days go (manifest keeps sha256 / rows / bytes, marked pruned).
    Bars bronze and silver stay. silver_before (a human's explicit decision only) also lists / deletes silver of older dates."""
    c = c or cfg()
    arc = archive_dir(c)
    now = time.time() if now is None else now
    today = dt.datetime.fromtimestamp(now, ET).date()
    keep = int(c.get("bronze_raw_keep_days", 14))
    res = {"apply": apply, "bronze": [], "silver": [], "bytes": 0}
    for mp in sorted(glob.glob(os.path.join(arc, "manifest", "*.json"))):
        man = _read_json(mp, None)
        if not man:
            continue
        day = dt.date.fromisoformat(man["trading_date"])
        changed = False
        for e in man.get("files") or []:
            p = os.path.join(arc, e["path"])
            old_bronze = e.get("layer") == "bronze" and e.get("kind") in ("ticks", "depth") and (today - day).days > keep
            old_silver = bool(silver_before) and e.get("layer") == "silver" and day.isoformat() < silver_before
            if (old_bronze or old_silver) and not e.get("pruned") and os.path.exists(p):
                res["bronze" if old_bronze else "silver"].append(e["path"])
                res["bytes"] += os.path.getsize(p)
                if apply:
                    os.remove(p)
                    e["pruned"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
                    changed = True
        if changed:
            _write_json(mp, man)
    return res


def disk_mode(c: dict) -> tuple[str | None, str]:
    """"full" (bars + ticks + depth), "bars" (bars only: ~0.1 MB a day, keeps the research export alive on a tight disk) or None
    (nothing written). Never deletes anything to make room."""
    arc = archive_dir(c)
    f = free_gb(arc)
    if f is not None and f < float(c.get("bars_min_free_gb", 1)):
        return None, f"only {f:.1f} GB free on the archive drive (bars need {c.get('bars_min_free_gb', 1)} GB): archive paused, nothing deleted"
    if f is not None and f < float(c.get("min_free_gb", 15)):
        return "bars", f"only {f:.1f} GB free (ticks / depth need {c.get('min_free_gb')} GB): bars only, nothing deleted"
    used = dir_bytes(arc) / 1024 ** 3 if os.path.isdir(arc) else 0.0
    if used > float(c.get("cap_gb", 40)):
        return "bars", f"archive is {used:.1f} GB (cap {c.get('cap_gb')} GB): bars only; silver is never deleted by itself"
    m = free_mem_gb()
    if m is not None and m < float(c.get("min_free_mem_gb", 1.5)):
        return "bars", (f"only {m:.1f} GB of free memory (ticks / depth need {c.get('min_free_mem_gb', 1.5)} GB; NinjaTrader and the bot "
                        f"come first): bars only")
    return "full", ""


def disk_check(c: dict) -> tuple[bool, str]:
    mode, why = disk_mode(c)
    return mode == "full", why


# ------------------------------------------------------------------------------------------------------------------ export (TV replacement)
def export(c: dict | None = None, out_dir: str | None = None, syms=("NQ", "ES"), now: float | None = None) -> dict:
    """export/<SYM>_<tf>.csv (1m 5m 15m 1h 1d) from silver bars: per date the preferred root (NQ, else MNQ) on its FRONT contract
    (else the contract with the most bars, flagged), UNADJUSTED prices, the exact columns / number style of data/NQ_*.csv.
    1m from 1m silver; 5m / 15m / 1h from 1m (5m silver on a date with no 1m); 1d = 18:00 -> 17:00 ET stamped 00:00 UTC of the date
    (data/import_futures.build_daily). Only complete dates (session over, 1m coverage >= 95%) go into 1d. Rewritten whole each run."""
    import pandas as pd
    c = c or cfg()
    arc = archive_dir(c)
    out_dir = out_dir or os.path.join(arc, "export")
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for sym in syms:
        days: dict = {}
        for mp in sorted(glob.glob(os.path.join(arc, "manifest", "*.json"))):
            man = _read_json(mp, None) or {}
            sil = [e for e in man.get("files") or [] if e.get("layer") == "silver" and e.get("kind") in ("bars_1m", "bars_5m")
                   and e.get("root") in EXPORT_PREFER[sym] and not e.get("pruned")]
            if not sil:
                continue
            day = man["trading_date"]

            def rank(e):
                return (EXPORT_PREFER[sym].index(e["root"]), 0 if e.get("front") else 1, 0 if e["kind"] == "bars_1m" else 1, -e["rows"])
            pick = sorted(sil, key=rank)[0]
            one = [e for e in sil if e["root"] == pick["root"] and e["contract"] == pick["contract"] and e["kind"] == "bars_1m"]
            five = [e for e in sil if e["root"] == pick["root"] and e["contract"] == pick["contract"] and e["kind"] == "bars_5m"]
            days[day] = {"root": pick["root"], "contract": pick["contract"], "front": bool(pick.get("front")),
                         "m1": one[0] if one else None, "m5": five[0] if five else None}
        frames1, frames5, meta = [], [], {}
        for day, d in sorted(days.items()):
            for key, sink in (("m1", frames1), ("m5", frames5)):
                e = d[key]
                if not e:
                    continue
                p = os.path.join(arc, e["path"])
                if not os.path.exists(p):
                    continue
                f = read_silver(p)
                f = f[f["complete"].astype(int) == 1]
                tick = TICK_SIZE.get(d["root"], 0.25)
                sink.append(pd.DataFrame({"time": f["ts_open"].astype("int64"), "open": f["o"] * tick, "high": f["h"] * tick,
                                          "low": f["l"] * tick, "close": f["c"] * tick, "volume": f["volume"].astype("int64"),
                                          "day": day}))
            cov = (d["m1"] or {}).get("coverage_pct")
            meta[day] = {"root": d["root"], "contract": d["contract"], "front": d["front"], "src_1m": bool(d["m1"]),
                         "coverage_1m": cov}
        one = pd.concat(frames1, ignore_index=True) if frames1 else pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume", "day"])
        five = pd.concat(frames5, ignore_index=True) if frames5 else pd.DataFrame(columns=one.columns)
        five = five[~five["day"].isin(set(one["day"]))]          # 5m silver only on dates with no 1m
        written = {}
        for tf, secs in EXPORT_TFS:
            if secs == 60:
                out = one.drop(columns="day")
            else:
                parts = []
                for src, ssecs in ((one, 60), (five, 300)):
                    if not len(src) or secs < ssecs:
                        continue
                    g = src.assign(b=src["time"] // secs * secs).sort_values("time").groupby("b")
                    parts.append(pd.DataFrame({"time": g["b"].first(), "open": g["open"].first(), "high": g["high"].max(),
                                               "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()}))
                out = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["time", "open", "high", "low", "close", "volume"])
            out = out.sort_values("time").drop_duplicates("time", keep="last")
            written[tf] = _write_bars_csv(out, os.path.join(out_dir, f"{sym}_{tf}.csv"))
        # 1d: 18:00 -> 17:00 ET, stamped 00:00 UTC of the trading date, complete dates only
        src = pd.concat([x for x in (one, five) if len(x)], ignore_index=True) if (len(one) or len(five)) else one
        rows = []
        for day, g in (src.groupby("day") if len(src) else []):
            m = meta.get(day) or {}
            if m.get("src_1m") and (m.get("coverage_1m") or 0) < 95.0:
                continue
            if session(dt.date.fromisoformat(day))[1] > (now or time.time()):
                continue
            g = g.sort_values("time")
            rows.append({"time": int(dt.datetime.fromisoformat(day).replace(tzinfo=dt.timezone.utc).timestamp()),
                         "open": g["open"].iloc[0], "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].iloc[-1],
                         "volume": int(g["volume"].sum())})
        written["1d"] = _write_bars_csv(pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"]),
                                        os.path.join(out_dir, f"{sym}_1d.csv"))
        _write_json(os.path.join(out_dir, f"{sym}_contracts.json"),
                    {"sym": sym, "prices": "UNADJUSTED (each date on its own contract); data/import_futures applies <SYM>_rolls.json",
                     "volume": "the root's own volume (MNQ volume is about 5x NQ's on the same bars: data/SEAMS.md)",
                     "days": meta})
        res[sym] = {"days": len(meta), "rows": written}
    return res


def _write_bars_csv(df, path: str) -> int:
    """time,open,high,low,close,volume with pandas' float style (26662.5, 26656.0) and integer volume: data/NQ_*.csv's format."""
    df = df.copy()
    df["time"] = df["time"].astype("int64")
    for k in ("open", "high", "low", "close"):
        df[k] = df[k].astype(float)
    df["volume"] = df["volume"].astype("int64")
    tmp = path + ".tmp"
    try:
        df[["time", "open", "high", "low", "close", "volume"]].to_csv(tmp, index=False)
        _replace(tmp, path)
    except BaseException:
        _drop_tmp(tmp)
        raise
    return int(len(df))


# ------------------------------------------------------------------------------------------------------------------ guard requests
def guard_requests(c: dict | None = None, nd: str | None = "auto", now: float | None = None, write: bool = True) -> list[str]:
    r"""le_chronos\guard_requests.txt for tools/ninjascript/LE_HistoryGuard.cs: one line per (contract, trading date) whose 1m bars
    are missing in the archive (no silver, or gap runs totalling >= guard_min_missing bars), NQ / MNQ / ES, the last guard_days
    trading dates. Format (v1):   v1 <request id>
                                  NQ 12-26,2026-12-08
    A date the add-on answered (guard\<ROOT>_<MM-YY>_<day>_1m.csv or .none) is asked again only when the archive still misses bars
    and the answer is older than 3 days. Depth is never requested (NinjaTrader keeps no depth history)."""
    c = c or cfg()
    nd = nt_dir() if nd == "auto" else nd
    now = time.time() if now is None else now
    arc = archive_dir(c)
    last = last_complete_date(now)
    if not last:
        return []
    lines = []
    for day in trading_dates(last, int(c.get("guard_days", 30))):
        man = _read_json(manifest_path(arc, day), {}) or {}
        for root in c.get("guard_roots") or ["NQ", "ES"]:
            contract = front_contract(root, day)
            e = next((x for x in man.get("files") or [] if x.get("layer") == "silver" and x.get("kind") == "bars_1m"
                      and x.get("root") == root and x.get("contract") == contract), None)
            missing = None if e else len(range(*session(day), 60))
            if e:
                missing = sum(r[2] for r in e.get("gaps") or [])
            if not missing or missing < int(c.get("guard_min_missing", 3)):
                continue
            if nd:
                base = os.path.join(nd, "le_chronos", "guard", f"{root}_{contract.split(' ')[1]}_{day.isoformat()}_1m")
                ans = [p for p in (base + ".csv", base + ".none") if os.path.exists(p)]
                if ans and now - max(os.path.getmtime(p) for p in ans) < 3 * 86400:
                    continue
            lines.append(f"{contract},{day.isoformat()}")
    if write and nd:
        p = os.path.join(nd, "le_chronos", "guard_requests.txt")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        body = f"v1 {int(now)}\n" + "".join(x + "\n" for x in lines)
        try:
            cur = open(p, encoding="utf-8").read()
        except OSError:
            cur = None
        if cur is None or cur.split("\n", 1)[-1] != body.split("\n", 1)[-1]:
            with open(p + ".tmp", "w", encoding="utf-8") as fh:
                fh.write(body)
            _replace(p + ".tmp", p)
    return lines


# ------------------------------------------------------------------------------------------------------------------ coverage
def coverage(c: dict | None = None, now: float | None = None) -> dict:
    """Every manifest in one table + the totals; also writes coverage.json and data/chronos_tiny.json (the status post's "cv")."""
    c = c or cfg()
    arc = archive_dir(c)
    now = time.time() if now is None else now
    rows = []
    for mp in sorted(glob.glob(os.path.join(arc, "manifest", "*.json"))):
        man = _read_json(mp, None)
        if not man:
            continue
        kinds = {}
        for e in man.get("files") or []:
            if e.get("layer") != "silver":
                continue
            k = e["kind"] if e["kind"] in ("ticks", "depth") else e["kind"]
            cur = kinds.get(f"{k}:{e['root']}")
            if cur is None or (e.get("front") and not cur.get("front")):
                kinds[f"{k}:{e['root']}"] = {"rows": e["rows"], "v": e.get("validation"), "gaps": len(e.get("gaps") or []),
                                             "cov": e.get("coverage_pct"), "src": e.get("source"), "front": e.get("front", True),
                                             "contract": e.get("contract")}
        rows.append({"day": man["trading_date"], "status": man.get("status"), "streams": kinds,
                     "missing": [f"{m.get('kind')}:{m.get('root')}" for m in man.get("missing") or []]})
    last = last_complete_date(now)
    window = [d.isoformat() for d in trading_dates(last, 30)] if last else []
    by_day = {r["day"]: r for r in rows}
    w = [by_day.get(d) for d in window]
    ok = sum(1 for r in w if r and r["status"] == "ok")
    warn = sum(1 for r in w if r and r["status"] in ("warn", "partial"))
    miss = [d for d, r in zip(window, w) if not r or r["status"] in ("missing", "bad")]
    gap_days = sum(1 for r in w if r and any(v.get("gaps") for v in r["streams"].values()))
    used = dir_bytes(arc) if os.path.isdir(arc) else 0
    f = free_gb(arc)
    st = _read_json(os.path.join(arc, "state.json"), {}) or {}
    out = {"v": 1, "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "archive_days": len(rows),
           "first_day": rows[0]["day"] if rows else None, "last_day": rows[-1]["day"] if rows else None,
           "window_30": {"trading_dates": len(window), "ok": ok, "warn_or_partial": warn, "missing_or_bad": miss, "with_gaps": gap_days},
           "archive_gb": round(used / 1024 ** 3, 3), "free_gb": round(f, 1) if f is not None else None,
           "paused": st.get("paused"), "days": rows,
           "legend": "ok = every stream validated, no hole; warn = data kept, with holes / flags (see the manifest); partial = no 1m "
                     "bars; missing = nothing recorded; bad = failed validation. Estimated numbers are never shown as verified."}
    _write_json(os.path.join(arc, "coverage.json"), out)
    tiny = {"v": 1, "t": int(now), "n": len(rows), "l": out["last_day"], "ok": ok, "w": warn, "x": len(miss), "g": gap_days,
            "gb": out["archive_gb"]}
    if st.get("paused"):
        tiny["p"] = 2 if st.get("mode") == "bars" else 1          # 2 = bars only (disk under min_free_gb), 1 = nothing written
    if st.get("last_error"):
        tiny["e"] = str(st["last_error"])[:40]
    _write_json(tiny_path(), tiny)
    return out


def read_tiny(path: str | None = None, now: float | None = None, max_age_s: int = 3 * 86400) -> dict | None:
    """The status post's "cv" block (<= ~120 B): None when missing or older than 3 days."""
    t = _read_json(path or tiny_path(), None)
    if not isinstance(t, dict) or not t.get("t"):
        return None
    if (time.time() if now is None else now) - float(t["t"]) > max_age_s:
        return None
    return {k: t[k] for k in ("n", "l", "ok", "w", "x", "g", "gb", "p", "e", "t") if k in t}


# ------------------------------------------------------------------------------------------------------------------ storage estimate
def storage(c: dict | None = None) -> dict:
    """MEASURED bytes from the archive's own manifests (raw recorder bytes / row, stored bytes / row per kind), a year at 252 dates,
    and the drive's free space. Says 'no data yet' instead of guessing when nothing was archived."""
    c = c or cfg()
    arc = archive_dir(c)
    acc: dict = {}
    for mp in glob.glob(os.path.join(arc, "manifest", "*.json")):
        man = _read_json(mp, None) or {}
        for e in man.get("files") or []:
            a = acc.setdefault((e["kind"], e["layer"]), {"days": set(), "rows": 0, "bytes": 0, "raw_bytes": 0})
            a["days"].add(man["trading_date"])
            a["rows"] += int(e.get("rows") or 0)
            a["bytes"] += int(e.get("bytes") or 0)
            a["raw_bytes"] += sum(int(s.get("bytes") or 0) for s in e.get("source_files") or [])
    out = {"measured": {}, "free_gb": free_gb(arc), "policy": {k: c[k] for k in ("min_free_gb", "cap_gb", "bronze_raw_keep_days")}}
    for (kind, layer), a in sorted(acc.items()):
        n = max(1, len(a["days"]))
        out["measured"][f"{kind}/{layer}"] = {"days": len(a["days"]), "rows_per_day": round(a["rows"] / n),
                                              "stored_mb_per_day": round(a["bytes"] / n / 1e6, 3),
                                              "stored_bytes_per_row": round(a["bytes"] / max(1, a["rows"]), 2),
                                              "year_gb_252": round(a["bytes"] / n * 252 / 1e9, 2)}
    if not acc:
        out["note"] = "no archived day yet: run `python -X utf8 tools/chronos.py run` first (nothing estimated here)"
    return out


# real NQ counts (the 53 recorded tick days, research/orderflow/real_days/*/NQ_meta.json on branch of-days, measured 2026-12-10):
# weekday trades median 663,616 (p90 919,195, max 1,208,225); trade size 1 = 97.0%, <= 9 = 99.9%
REAL_NQ_TRADES_MEDIAN = 663_616
REAL_NQ_TRADES_P90 = 919_195
REAL_SIZE_SHARE = ((1, 0.970), (2, 0.016), (3, 0.005), (4, 0.003), (5, 0.002), (6, 0.001), (8, 0.0015), (12, 0.001), (25, 0.0005))
DEPTH_ROWS_MAX = 4 * 23 * 3600      # LE_DepthRec: at most one 250 ms row a second x4 over the 23 h session (+ big-change rows)


def estimate(trades: int = REAL_NQ_TRADES_MEDIAN, depth_rows: int = DEPTH_ROWS_MAX, seed: int = 7, keep_dir: str | None = None) -> dict:
    """ESTIMATE (labelled so): one synthetic CME day written in the recorders' EXACT line formats (LE_TickRec t_ms,price,size,bid,ask
    with "0.########" prices; LE_DepthRec's 48 columns; le_feed 1m bars) at the REAL NQ trade count, then pushed through this
    archive's own bronze (gzip) and silver writers (parquet+zstd if pyarrow, and csv.gz). Bytes per row of the raw format are
    exact for the format; compression of synthetic prices is only an estimate: `storage` reports the measured numbers once the PC
    has archived real days. Nothing is kept (a temp folder)."""
    import tempfile
    import numpy as np
    import pandas as pd
    rng = np.random.default_rng(seed)
    tmp = keep_dir or tempfile.mkdtemp(prefix="chronos_est_")
    out: dict = {"label": "ESTIMATE: synthetic rows in the exact recorder formats at real NQ counts; measured numbers come from "
                          "`python -X utf8 tools/chronos.py storage` after the first archived nights", "rows": {}, "bytes_per_row": {}}
    try:
        day = dt.date(2026, 12, 8)
        s0, s1 = session(day)
        # ticks: RTH (09:30-16:00 ET) holds ~70% of the trades; ms stamps, a 1-tick random walk, sizes from the real shares
        n_rth = int(trades * 0.7)
        r0 = int(dt.datetime(2026, 12, 8, 9, 30, tzinfo=ET).timestamp())
        t = np.concatenate([rng.integers(s0 * 1000, s1 * 1000, trades - n_rth), rng.integers(r0 * 1000, (r0 + 23400) * 1000, n_rth)])
        t.sort()
        px = 110_400 + np.cumsum(rng.choice([-1, 0, 1], size=trades, p=[0.3, 0.4, 0.3]))
        sz_v, sz_p = zip(*REAL_SIZE_SHARE)
        sz = rng.choice(sz_v, size=trades, p=np.array(sz_p) / sum(sz_p))
        at_ask = rng.random(trades) < 0.5
        bid = np.where(at_ask, px - 1, px)
        ask = np.where(at_ask, px, px + 1)

        def f(v):
            return np.char.mod("%.8g", v * 0.25)
        lines = np.char.add(np.char.add(np.char.add(np.char.add(np.char.add(t.astype(str), ","), f(px)), ","), sz.astype(str)), ",")
        lines = np.char.add(np.char.add(np.char.add(lines, f(bid)), ","), f(ask))
        raw_t = ("t_ms,price,size,bid,ask\n" + "\n".join(lines.tolist()) + "\n").encode()
        # depth: a book that moves a little each row (a few of the 20 sizes change, the best bid walks)
        hdr = "t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + ",ba,br,aa,ar,ne,k"
        td = np.sort(rng.integers(s0 * 1000, s1 * 1000, depth_rows))
        bp = 110_400 + np.cumsum(rng.choice([-1, 0, 1], size=depth_rows, p=[0.05, 0.9, 0.05]))
        sizes = np.maximum(1, np.cumsum(rng.integers(-2, 3, size=(depth_rows, 20)) * (rng.random((depth_rows, 20)) < 0.15), axis=0) % 60 + 1)
        cols = [td.astype(str), f(bp)] + [np.full(depth_rows, str(k - 1)) for k in range(1, 11)] + [sizes[:, k].astype(str) for k in range(10)] \
            + [np.full(depth_rows, str(k)) for k in range(1, 11)] + [sizes[:, 10 + k].astype(str) for k in range(10)] \
            + [rng.integers(0, 40, depth_rows).astype(str) for _ in range(4)] + [rng.integers(1, 30, depth_rows).astype(str), np.full(depth_rows, "0")]
        dl = cols[0]
        for cc in cols[1:]:
            dl = np.char.add(np.char.add(dl, ","), cc)
        raw_d = (hdr + "\n" + "\n".join(dl.tolist()) + "\n").encode()
        # 1m bars of the session in le_feed's format
        bt = np.arange(s0, s1, 60)
        o = 110_400 + np.cumsum(rng.integers(-8, 9, len(bt)))
        bl = [f"{a},{x * 0.25:.8g},{(x + 6) * 0.25:.8g},{(x - 5) * 0.25:.8g},{(x + 2) * 0.25:.8g},{int(v)}" for a, x, v in zip(bt, o, rng.integers(50, 4000, len(bt)))]
        raw_b = ("time,open,high,low,close,volume\n" + "\n".join(bl) + "\n").encode()
        exts = [".csv.gz"] + ([".parquet"] if _has_pyarrow() else [])
        for kind, raw, parse in (("ticks", raw_t, lambda b: parse_ticks(b, 0.25)[0]), ("depth", raw_d, lambda b: parse_depth(b, 0.25)[0]),
                                 ("bars_1m", raw_b, lambda b: parse_bars(b, 0.25, 60, "le_feed", 1)[0])):
            n = raw.count(b"\n") - 1
            df = parse(raw)
            r = {"raw_csv": round(len(raw) / n, 2), "bronze_gz": round(len(gzip.compress(raw, compresslevel=6, mtime=0)) / n, 2)}
            for ext in exts:
                w = write_silver(df, os.path.join(tmp, kind + ext))
                r["silver_" + ("parquet_zstd" if ext == ".parquet" else "csv_gz")] = round(w["bytes"] / n, 2)
            out["rows"][kind] = n
            out["bytes_per_row"][kind] = r
        # a year at 252 trading dates under the default policy (NQ + ES ticks, NQ depth, 4 bar streams; bronze ticks / depth 14 days)
        sil = "silver_parquet_zstd" if _has_pyarrow() else "silver_csv_gz"
        bpr = out["bytes_per_row"]
        day_mb = {"ticks_NQ": trades * bpr["ticks"][sil] / 1e6, "ticks_ES (assumed = NQ count, not measured)": trades * bpr["ticks"][sil] / 1e6,
                  "depth_NQ (max rate)": depth_rows * bpr["depth"][sil] / 1e6,
                  "bars 1m+5m x NQ/MNQ/ES (silver+bronze)": 3 * 1.2 * 1380 * (bpr["bars_1m"][sil] + bpr["bars_1m"]["bronze_gz"]) / 1e6}
        bronze_window_mb = 14 * (2 * trades * bpr["ticks"]["bronze_gz"] + depth_rows * bpr["depth"]["bronze_gz"]) / 1e6
        out["per_day_mb"] = {k: round(v, 1) for k, v in day_mb.items()}
        out["year_gb_252_silver"] = round(sum(day_mb.values()) * 252 / 1e3, 1)
        out["bronze_window_gb_14d"] = round(bronze_window_mb / 1e3, 2)
        out["silver_format"] = sil
    finally:
        if not keep_dir:
            shutil.rmtree(tmp, ignore_errors=True)
    return out


# ------------------------------------------------------------------------------------------------------------------ run
def in_trading_window(t: float | None = None) -> bool:
    """01:30-16:10 ET on a weekday: the bot trades (LIT / ATLAS from 01:50): no archive work starts then."""
    et = dt.datetime.fromtimestamp(time.time() if t is None else t, ET)
    return et.weekday() < 5 and 90 <= et.hour * 60 + et.minute < 970


def run(now: float | None = None, days: int | None = None, only: dt.date | None = None, budget_s: float = 1800,
        do_export: bool = True, nd: str | None = "auto", quiet: bool = False, respect_window: bool = True) -> dict:
    """The nightly job: archive every complete trading date of the lookback not settled yet (newest first, the dates whose store
    copy is about to be deleted by engine/tick_retention first), prune bronze, export, guard requests, coverage. Stops early on the
    time budget and never starts a date inside 01:30-16:10 ET on a weekday (the bot trades). Never raises."""
    c = cfg()
    now = time.time() if now is None else now
    t0 = time.time()
    arc = archive_dir(c)
    os.makedirs(arc, exist_ok=True)
    st = _read_json(os.path.join(arc, "state.json"), {}) or {}
    res = {"ok": True, "days": [], "skipped": [], "paused": None}
    try:
        mode, why = disk_mode(c)
        st["mode"] = mode or "paused"
        if mode is None:
            st["paused"] = why
            res.update({"ok": False, "paused": why})
        else:
            st.pop("paused", None)
            if mode == "bars":
                st["paused"] = why                         # partial pause: the tiny line says p=2
                res["paused"] = why
            last = last_complete_date(now)
            todo = [only] if only else (trading_dates(last, int(days or c.get("lookback_days", 30))) if last else [])
            settled = set(st.get("settled") or [])
            ndr = nt_dir() if nd == "auto" else nd
            if ndr:                                        # a History Guard answer newer than the date's manifest re-opens the date
                for g in glob.glob(os.path.join(ndr, "le_chronos", "guard", "*_1m.csv")):
                    m = GUARD_RX.match(os.path.basename(g))
                    mp = manifest_path(arc, dt.date.fromisoformat(m["day"])) if m else None
                    if m and m["day"] in settled and (not os.path.exists(mp) or os.path.getmtime(g) > os.path.getmtime(mp)):
                        settled.discard(m["day"])

            def urgent(d):                                 # the store copies engine/tick_retention removes soonest go first
                age = (dt.datetime.fromtimestamp(now, ET).date() - d).days
                return 0 if age >= 45 else 1
            todo = sorted(todo, key=lambda d: (urgent(d), -d.toordinal()))
            for d in todo:
                if not only and d.isoformat() in settled:
                    continue
                if time.time() - t0 > budget_s:
                    res["skipped"].append(d.isoformat())
                    continue
                if respect_window and in_trading_window():
                    res["skipped"].append(d.isoformat())
                    continue
                mode, why = disk_mode(c)
                st["mode"] = mode or "paused"
                if mode is None:
                    st["paused"] = why
                    res["paused"] = why
                    break
                if mode == "bars":
                    st["paused"] = res["paused"] = why
                    man = archive_day(d, now=now, c=c, nd=nd, kinds=("bars",))
                    res["days"].append({"day": d.isoformat(), "status": man["status"], "mode": "bars"})
                    continue                               # a bars-only night does not count toward settling the date
                man = archive_day(d, now=now, c=c, nd=nd)
                res["days"].append({"day": d.isoformat(), "status": man["status"]})
                nights = (st.setdefault("nights", {}))
                nights[d.isoformat()] = int(nights.get(d.isoformat(), 0)) + 1
                if nights[d.isoformat()] >= int(c.get("settle_nights", 3)):
                    settled.add(d.isoformat())          # re-opened by a new History Guard answer (above) or `run --day`
            st["settled"] = sorted(settled)[-400:]
            st["nights"] = {k: v for k, v in (st.get("nights") or {}).items() if k not in settled}
        res["prune"] = {k: (len(v) if isinstance(v, list) else v) for k, v in prune(c, now=now, apply=True).items()}
        if do_export and st.get("mode") != "paused":       # red team 2026-12-10: under bars_min_free_gb NOTHING is written (the
            res["export"] = export(c, now=now)              # export rewrites every <SYM>_<tf>.csv: MBs on a nearly full disk)
        try:                                               # red team 2026-12-10: the OPTIONAL add-on's request file (in NinjaTrader's
            res["guard"] = len(guard_requests(c, nd=nd, now=now))   # Documents folder: Controlled Folder Access / OneDrive can refuse
        except Exception as e:  # noqa: BLE001                      # it) never fails the night's archive (was: 3 retries every night)
            res["guard_error"] = f"{e.__class__.__name__}: {str(e)[:80]}"
        st["last_error"] = None
    except Exception as e:  # noqa: BLE001
        res.update({"ok": False, "error": f"{e.__class__.__name__}: {str(e)[:160]}"})
        st["last_error"] = res["error"]
    st["last_run"] = int(now)
    st["last_result"] = {"ok": res["ok"], "days": len(res["days"]), "skipped": len(res["skipped"])}
    try:                                                   # red team 2026-12-10: a full disk / locked file here never crashes the run
        _write_json(os.path.join(arc, "state.json"), st)
    except Exception as e:  # noqa: BLE001
        res.update({"ok": False, "error": res.get("error") or f"state write: {e.__class__.__name__}"})
    try:
        cov = coverage(c, now=now)
        res["coverage"] = {k: cov[k] for k in ("archive_days", "last_day", "window_30", "archive_gb", "free_gb")}
    except Exception as e:  # noqa: BLE001
        res["coverage_error"] = f"{e.__class__.__name__}: {e}"
    if not quiet:
        print(json.dumps({k: v for k, v in res.items() if k != "export"}, indent=1, default=str))
    return res


def status() -> dict:
    c = cfg()
    arc = archive_dir(c)
    st = _read_json(os.path.join(arc, "state.json"), {}) or {}
    return {"archive": arc, "nt_dir": nt_dir(), "pyarrow": _has_pyarrow(), "silver_format": silver_ext(c), "config": c,
            "state": {k: st.get(k) for k in ("last_run", "last_result", "mode", "paused", "last_error")},
            "tiny": read_tiny(), "free_gb": free_gb(arc)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -X utf8 tools/chronos.py", description="CHRONOS: the PC's recordings -> verified archive")
    ap.add_argument("cmd", nargs="?", default="status",
                    choices=("run", "status", "coverage", "storage", "estimate", "export", "verify", "guard", "prune"))
    ap.add_argument("--day")
    ap.add_argument("--days", type=int)
    ap.add_argument("--budget-s", type=float, default=1800)
    ap.add_argument("--no-export", action="store_true")
    ap.add_argument("--from-hook", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--silver-before")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        r = run(days=a.days, only=dt.date.fromisoformat(a.day) if a.day else None, budget_s=a.budget_s,
                do_export=not a.no_export, quiet=a.quiet)
        if a.from_hook:
            try:
                from engine import chronos_hook
                chronos_hook.finished(r)
            except Exception:  # noqa: BLE001
                pass
        return 0 if r.get("ok") or r.get("paused") else 1
    if a.cmd == "verify":
        c = cfg()
        days = [dt.date.fromisoformat(a.day)] if a.day else [dt.date.fromisoformat(os.path.basename(p)[:10])
                                                              for p in sorted(glob.glob(os.path.join(archive_dir(c), "manifest", "*.json")))]
        res = [verify_day(d, c) for d in days]
        print(json.dumps({"ok": all(r["ok"] for r in res), "days": res}, indent=1))
        return 0 if all(r["ok"] for r in res) else 1
    out = {"status": status, "coverage": lambda: {k: v for k, v in coverage().items() if k != "days"}, "storage": storage,
           "estimate": estimate,
           "export": export, "guard": lambda: guard_requests(),
           "prune": lambda: prune(apply=a.apply, silver_before=a.silver_before)}[a.cmd]()
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
