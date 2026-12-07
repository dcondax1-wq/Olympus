"""Wall Street pack (day-wsbrain 2026-12-07): the futures desks watch next to NQ, recorded FREE by the tick recorder we already run.

Owner: "I want it like an AI from Wall Street where it knows everything, especially futures and the market." We have NQ / ES ticks and
daily VIX / VXN / COT / GEX. We have never had bonds, the dollar, oil, gold, small caps or the Dow intraday. NinjaTrader streams them
on the same connection the bot already uses (if the prop-firm data feed carries CBOT / NYMEX / COMEX / CFE; an instrument it does not
carry simply records nothing, nothing breaks, nothing is bought).

Pack "wallstreet": ZN (10-year note), 6E (euro = the dollar, inverted), CL (crude oil), GC (gold), RTY (Russell 2000), YM (Dow),
VX (VIX futures, CFE: only if NinjaTrader serves it).

How it records: `python -m engine.tickrec instruments --add-pack wallstreet` adds the pack's FRONT contracts to
le_ticks\\instruments.txt (the list ninjatrader/LE_TickRec.cs subscribes); LE_TickRec writes <ROOT>_<day>.csv like NQ's. The
backfill (365 days of history ticks) stays NQ / ES only (LE_TickRec BackfillRoots): the pack is forward only, so its disk stays small.
Ingest (engine.tickrec.ingest, nightly / autopilot) turns each pack root's raw CSV into 1-minute bars with buy / sell volume:
    data/xmkt/<ROOT>/<YYYY-MM-DD>.csv.gz     t (UTC s, bar open), o, h, l, c, v, buy, sell      (~10-40 KB a root a day)
and deletes the raw CSV RAW_KEEP_DAYS after its day. The pack's ticks never go into data/ticks (the order-flow store stays NQ only).
History for research: NinjaTrader > Tools > Historical Data > Download (free, minute bars), Export tab -> `python -m engine.xmkt
import-bars <file.txt> --root ZN` (same daily files).

Rolls: each root has its own cycle and roll day (an approximation of when volume moves; NinjaTrader's own rollover date can differ
by 1-3 days, which only shifts one or two days of a brief):
    NQ ES RTY YM (MNQ MES)  quarterly H M U Z, the day 8 days before the 3rd Friday (= the bot's own roll, engine.tickrec.front_names)
    ZN                      quarterly, 7 days before the last day of the month before the contract month (first notice day)
    6E                      quarterly, 9 days before the 3rd Wednesday of the contract month
    CL                      monthly, 6 days before the last trading day (3 business days before the 25th of the month before)
    GC                      Feb Apr Jun Aug Oct Dec, 6 days before the last day of the month before the contract month
    VX                      monthly, 7 days before the Wednesday 30 days before the 3rd Friday of the month after
The live list is rewritten by engine.tickrec.refresh_instruments every ingest, so the pack rolls by itself.

DISK CAP: the pack is subscribed only while the le_ticks drive has more than PACK_MIN_FREE_GB free (LE_TickRec itself stops ALL
recording under 10 GB: the pack must never push NQ into that guard). Raw pack CSVs: ~50 MB a day for all 7 (estimate, measured by
`status` once files exist), kept RAW_KEEP_DAYS; bars ~0.2 MB a day.

SAFETY: data only. Imports nothing that trades (no engine.live / engine.ninjatrader / engine.tradovate); nothing in the bot imports
it; it never writes to NinjaTrader's incoming\\ folder. A display brief (engine/wsbrain.py) reads the bars; no strategy does.

  python -m engine.xmkt status                       pack on/off, front names, raw MB per day per root, bar days
  python -m engine.xmkt names [--date YYYY-MM-DD]    the front contract of every root on a date
  python -m engine.xmkt import-bars FILE --root ZN   NinjaTrader minute export -> data/xmkt/ZN/<day>.csv.gz
  python -m engine.xmkt selftest
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import shutil
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from engine import fsutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XDIR = os.path.join(ROOT, "data", "xmkt")
ET = ZoneInfo("America/New_York")

PACKS = {"wallstreet": ("ZN", "6E", "CL", "GC", "RTY", "YM", "VX")}
NAMES = {"ZN": "10-year bonds", "6E": "euro (dollar inverted)", "CL": "crude oil", "GC": "gold", "RTY": "Russell 2000",
         "YM": "Dow", "VX": "VIX futures"}
EQUITY = ("NQ", "ES", "MNQ", "MES", "RTY", "YM", "M2K", "MYM")
CORE_ROOTS = ("NQ", "ES", "MNQ", "MES")             # the order-flow store (data/ticks) + the LE_TickRec backfill
PACK_MIN_FREE_GB = 12.0                             # LE_TickRec stops everything under 10 GB: the pack goes first
RAW_KEEP_DAYS = 2
BAR_KEEP_DAYS = 800                                 # ~0.2 MB a day: years fit; older days go (cap)
# trade prints a full Globex day (rough public averages, 2025-26) -> the raw CSV estimate before real files exist
EST_PRINTS = {"ZN": 120_000, "6E": 150_000, "CL": 400_000, "GC": 200_000, "RTY": 120_000, "YM": 100_000, "VX": 15_000}
BYTES_PER_ROW = 45
BAR_BYTES_DAY = 30_000


# ------------------------------------------------------------------------------------------------------------ rolls
def _bday_back(d: dt.date, n: int) -> dt.date:
    """n weekdays before d (holidays ignored: a roll day off by one is harmless here)."""
    while n > 0:
        d -= dt.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def _nth_weekday(y: int, m: int, wd: int, n: int) -> dt.date:
    first = dt.date(y, m, 1)
    return first + dt.timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))


def _last_day(y: int, m: int) -> dt.date:
    return (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))


def _prev_month(y: int, m: int) -> tuple:
    return (y - 1, 12) if m == 1 else (y, m - 1)


def _next_month(y: int, m: int) -> tuple:
    return (y + 1, 1) if m == 12 else (y, m + 1)


def months(root: str) -> tuple:
    r = root.upper()
    if r in ("CL", "VX"):
        return tuple(range(1, 13))
    if r == "GC":
        return (2, 4, 6, 8, 10, 12)
    return (3, 6, 9, 12)


def roll_day(root: str, y: int, m: int) -> dt.date:
    """The first day the NEXT contract is the front one, for the contract expiring in month m of year y."""
    r = root.upper()
    if r in EQUITY:
        return _nth_weekday(y, m, 4, 3) - dt.timedelta(days=8)
    if r == "ZN":
        py, pm = _prev_month(y, m)
        return _last_day(py, pm) - dt.timedelta(days=7)
    if r == "6E":
        return _nth_weekday(y, m, 2, 3) - dt.timedelta(days=9)
    if r == "CL":
        py, pm = _prev_month(y, m)
        d25 = dt.date(py, pm, 25)
        start = d25 if d25.weekday() < 5 else _bday_back(d25, 1)
        return _bday_back(start, 3) - dt.timedelta(days=6)
    if r == "GC":
        py, pm = _prev_month(y, m)
        return _last_day(py, pm) - dt.timedelta(days=6)
    if r == "VX":
        ny, nm = _next_month(y, m)
        settle = _nth_weekday(ny, nm, 4, 3) - dt.timedelta(days=30)
        return settle - dt.timedelta(days=7)
    raise ValueError("unknown root " + root)


def front_name(root: str, d: dt.date | None = None) -> str:
    """NinjaTrader name of the front contract of `root` on ET date d ('ZN 03-27')."""
    d = d or dt.datetime.now(ET).date()
    r = root.upper()
    y, m = d.year, d.month
    for _ in range(30):
        if m in months(r) and d < roll_day(r, y, m):
            return "%s %02d-%02d" % (r, m, y % 100)
        y, m = _next_month(y, m)
    raise RuntimeError("no front month for " + root)


# ------------------------------------------------------------------------------------------------------------ pack config
def _cfg_path() -> str:
    from engine import tickrec
    return tickrec.CFG_PATH


def packs_on() -> list:
    try:
        with open(_cfg_path(), encoding="utf-8") as f:
            return [p for p in (json.load(f).get("pack") or []) if p in PACKS]
    except Exception:  # noqa: BLE001
        return []


def pack_roots(packs=None) -> list:
    out = []
    for p in (packs if packs is not None else packs_on()):
        for r in PACKS.get(p, ()):
            if r not in out:
                out.append(r)
    return out


def free_gb(path: str | None) -> float | None:
    try:
        return shutil.disk_usage(path).free / 1024 ** 3 if path and os.path.exists(path) else None
    except OSError:
        return None


def disk_ok(nd: str | None) -> bool:
    """True when the pack may record: the NinjaTrader drive (or, unknown, this repo's drive) has more than PACK_MIN_FREE_GB free.
    OLYMPUS_XMKT_FREE_GB overrides the measured value (tests)."""
    o = os.environ.get("OLYMPUS_XMKT_FREE_GB")
    if o:
        try:
            return float(o) > PACK_MIN_FREE_GB
        except ValueError:
            pass
    g = free_gb(nd) if nd else None
    g = g if g is not None else free_gb(ROOT)
    return g is None or g > PACK_MIN_FREE_GB


def set_pack(name: str, on: bool) -> dict:
    """Add / remove a pack in data/tickrec.json ("pack": [...]) and rewrite le_ticks\\instruments.txt at once when the recorder runs."""
    from engine import tickrec
    if name not in PACKS:
        raise SystemExit("unknown pack %r (known: %s)" % (name, ", ".join(PACKS)))
    cfg = tickrec._cfg()
    have = [p for p in (cfg.get("pack") or []) if p in PACKS]
    if on and name not in have:
        have.append(name)
    if not on:
        have = [p for p in have if p != name]
    cfg["pack"] = have
    cfg.setdefault("enabled", False)
    cfg.setdefault("roots", ["NQ", "ES"])
    os.makedirs(os.path.dirname(tickrec.CFG_PATH), exist_ok=True)
    with open(tickrec.CFG_PATH + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
    tickrec._fsutil_replace(tickrec.CFG_PATH + ".tmp", tickrec.CFG_PATH)
    rolled = tickrec.refresh_instruments()
    nd = tickrec.nt_dir()
    out = {"pack": have, "roots": pack_roots(have), "recorder_on": tickrec.is_enabled(), "instruments_rewritten": rolled,
           "disk_ok": disk_ok(nd), "names": [front_name(r) for r in pack_roots(have)]}
    if not tickrec.is_enabled():
        out["note"] = "the tick recorder is OFF: the pack records once it is on (python -m engine.tickrec enable)"
    elif not out["disk_ok"]:
        out["note"] = "less than %g GB free on the NinjaTrader drive: the pack waits (NQ keeps recording)" % PACK_MIN_FREE_GB
    return out


# ------------------------------------------------------------------------------------------------------------ bars
def bars_1m(df: pd.DataFrame) -> pd.DataFrame:
    """tickrec.frame rows (t_ns, price, size, side) -> 1-minute bars: t (UTC s, bar open), o h l c v buy sell."""
    if df is None or not len(df):
        return pd.DataFrame(columns=["t", "o", "h", "l", "c", "v", "buy", "sell"])
    t = (df.t_ns.values // 60_000_000_000) * 60
    x = pd.DataFrame({"t": t, "p": df.price.values, "s": df["size"].values.astype(np.int64), "sd": df.side.values})
    x["buy"] = np.where(x.sd > 0, x.s, 0)
    x["sell"] = np.where(x.sd < 0, x.s, 0)
    g = x.groupby("t", sort=True)
    out = pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "v": g.s.sum(),
                        "buy": g.buy.sum(), "sell": g.sell.sum()}).reset_index()
    return out


def _bar_path(root: str, day: str) -> str:
    return os.path.join(XDIR, root.upper(), day + ".csv.gz")


def write_bars(root: str, bars: pd.DataFrame) -> list:
    """Merge bars into one file per ET day (a later copy of the same minute wins). Returns the days written."""
    if bars is None or not len(bars):
        return []
    os.makedirs(os.path.join(XDIR, root.upper()), exist_ok=True)
    day = pd.to_datetime(bars.t, unit="s", utc=True).dt.tz_convert(ET).dt.strftime("%Y-%m-%d").values
    out = []
    for d, part in bars.groupby(day):
        p = _bar_path(root, d)
        old = read_bars(root, d)
        both = pd.concat([x for x in (old, part) if x is not None and len(x)], ignore_index=True)
        both = both.drop_duplicates("t", keep="last").sort_values("t")
        both.to_csv(p + ".tmp", index=False, compression="gzip")
        fsutil.replace(p + ".tmp", p)
        out.append(d)
    return out


def read_bars(root: str, day: str) -> pd.DataFrame | None:
    p = _bar_path(root, day)
    if not os.path.exists(p):
        return None
    try:
        return pd.read_csv(p)
    except Exception:  # noqa: BLE001
        return None


def load_bars(root: str, start: str, end: str) -> pd.DataFrame:
    parts = [read_bars(root, d.strftime("%Y-%m-%d")) for d in pd.date_range(start, end, freq="D")]
    parts = [p for p in parts if p is not None and len(p)]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["t", "o", "h", "l", "c", "v", "buy", "sell"])


def bar_days(root: str) -> list:
    return sorted(os.path.basename(f)[:10] for f in glob.glob(os.path.join(XDIR, root.upper(), "????-??-??.csv.gz")))


def is_pack_file(name: str) -> bool:
    """A le_ticks raw file of a pack root ('ZN_2026-12-07.csv'), not NQ / ES."""
    b = os.path.basename(name)
    if b.lower().startswith("bf_"):
        b = b[3:]
    root = b.split("_")[0].upper()
    return any(root in v for v in PACKS.values()) and root not in CORE_ROOTS


def ingest_pack(nd: str | None = None, today: str | None = None) -> dict:
    """le_ticks\\<PACKROOT>_<day>.csv -> data/xmkt/<ROOT>/<day>.csv.gz (re-read only when the raw file changed); a raw file older than
    RAW_KEEP_DAYS whose last version is in is deleted; bar days older than BAR_KEEP_DAYS go. Never raises."""
    from engine import tickrec
    try:
        nd = nd or tickrec.nt_dir()
        if not nd:
            return {"ok": False, "why": "no NinjaTrader folder"}
        rd = os.path.join(nd, tickrec.REC_DIR)
        fs = sorted(f for f in glob.glob(os.path.join(rd, "*_????-??-??.csv")) if is_pack_file(f))
        man_p = os.path.join(os.path.dirname(tickrec.CFG_PATH), "xmkt_ingested.json")
        try:
            man = json.load(open(man_p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            man = {}
        today = today or tickrec._et_today()
        n, removed, days = 0, [], set()
        for f in fs:
            b = os.path.basename(f)
            if b.lower().startswith("bf_"):
                try:
                    os.remove(f)                          # a pack backfill file (an old add-on build): never stored, never kept
                    removed.append(b)
                except OSError:
                    pass
                continue
            try:
                sig = "%d:%d" % (os.path.getsize(f), int(os.path.getmtime(f)))
            except OSError:
                continue
            if man.get(b) != sig:
                try:
                    df = tickrec.read_rec_csv(f)
                    days.update(write_bars(df.root.iloc[0] if len(df) else b.split("_")[0], bars_1m(df)))
                    man[b] = sig
                    n += 1
                except Exception as e:  # noqa: BLE001
                    print("xmkt: skip", b, e)
                    continue
            try:
                if man.get(b) == sig and (dt.date.fromisoformat(today) - dt.date.fromisoformat(b[-14:-4])).days > RAW_KEEP_DAYS:
                    os.remove(f)
                    man.pop(b, None)
                    removed.append(b)
            except (OSError, ValueError):
                pass
        cut = (dt.date.fromisoformat(today) - dt.timedelta(days=BAR_KEEP_DAYS)).isoformat()
        for f in glob.glob(os.path.join(XDIR, "*", "????-??-??.csv.gz")):
            if os.path.basename(f)[:10] < cut:
                try:
                    os.remove(f)
                except OSError:
                    pass
        os.makedirs(os.path.dirname(man_p), exist_ok=True)
        with open(man_p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(man, fh)
        fsutil.replace(man_p + ".tmp", man_p)
        return {"ok": True, "files": n, "days": sorted(days), "removed_raw": removed}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "why": f"{e.__class__.__name__}: {str(e)[:80]}"}


def last_price(root: str, nd: str | None = None, day: str | None = None, tail_bytes: int = 65536) -> tuple | None:
    """(UTC ms, price) of the newest trade in today's raw pack file, reading only its last tail_bytes (cheap during trading hours)."""
    from engine import tickrec
    try:
        nd = nd or tickrec.nt_dir()
        day = day or tickrec._et_today()
        p = os.path.join(nd, tickrec.REC_DIR, "%s_%s.csv" % (root.upper(), day))
        with open(p, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - tail_bytes))
            lines = fh.read().decode("utf-8", "replace").splitlines()
        for ln in reversed(lines):
            parts = ln.split(",")
            if len(parts) >= 3:
                try:
                    t, px = int(parts[0]), float(parts[1])
                    if px > 0:
                        return t, px
                except ValueError:
                    continue
    except Exception:  # noqa: BLE001
        return None
    return None


# ------------------------------------------------------------------------------------------------------------ history import
def parse_nt_bars(path: str, tz: str = "UTC") -> pd.DataFrame:
    """NinjaTrader 8 minute export ('yyyyMMdd HHmmss;open;high;low;close;volume', time = bar END) -> bars (t = bar open, UTC s).
    No buy / sell split in a minute export: buy / sell = -1 (unknown)."""
    x = pd.read_csv(path, sep=";", header=None, names=["ts", "o", "h", "l", "c", "v"], on_bad_lines="skip", dtype={"ts": str})
    x = x.dropna()
    ts = pd.to_datetime(x.ts.str.strip(), format="%Y%m%d %H%M%S", errors="coerce")
    x = x[ts.notna()].copy()
    ts = ts[ts.notna()].dt.tz_localize(tz, nonexistent="shift_forward", ambiguous="NaT").dt.tz_convert("UTC")
    x["t"] = ((ts - pd.Timestamp(0, tz="UTC")).dt.total_seconds().astype(np.int64) - 60).values   # unit-safe (pandas 2 may keep us)
    for c in ("o", "h", "l", "c", "v"):
        x[c] = pd.to_numeric(x[c], errors="coerce")
    x = x.dropna(subset=["o", "h", "l", "c"])
    x["buy"] = -1
    x["sell"] = -1
    return x[["t", "o", "h", "l", "c", "v", "buy", "sell"]].astype({"t": np.int64, "v": np.int64})


# ------------------------------------------------------------------------------------------------------------ status / disk
def raw_mb_per_day(nd: str | None = None) -> dict:
    """{root: MB a day} measured from the pack's raw files of finished days (the newest 5), else the estimate (tag 'est')."""
    from engine import tickrec
    nd = nd or tickrec.nt_dir()
    out = {}
    today = tickrec._et_today()
    for r in PACKS["wallstreet"]:
        fs = sorted(f for f in glob.glob(os.path.join(nd or "", tickrec.REC_DIR, "%s_????-??-??.csv" % r)) if f[-14:-4] < today)[-5:]
        if fs:
            out[r] = {"mb": round(sum(os.path.getsize(f) for f in fs) / len(fs) / 1e6, 1), "src": "measured"}
        else:
            out[r] = {"mb": round(EST_PRINTS[r] * BYTES_PER_ROW / 1e6, 1), "src": "est"}
    return out


def disk_estimate(nd: str | None = None) -> dict:
    per = raw_mb_per_day(nd)
    raw_day = sum(v["mb"] for v in per.values())
    return {"raw_mb_day": round(raw_day, 1), "raw_peak_mb": round(raw_day * (RAW_KEEP_DAYS + 1), 1),
            "bars_mb_day": round(len(per) * BAR_BYTES_DAY / 1e6, 2), "bars_mb_year": round(len(per) * BAR_BYTES_DAY * 252 / 1e6, 1),
            "per_root": per, "min_free_gb": PACK_MIN_FREE_GB}


def status() -> dict:
    from engine import tickrec
    nd = tickrec.nt_dir()
    on = packs_on()
    return {"packs": on, "roots": pack_roots(on), "front": {r: front_name(r) for r in PACKS["wallstreet"]},
            "recorder_on": tickrec.is_enabled(), "disk_ok": disk_ok(nd), "free_gb": free_gb(nd) if nd else None,
            "bar_days": {r: len(bar_days(r)) for r in PACKS["wallstreet"]}, "disk": disk_estimate(nd)}


def selftest() -> bool:
    assert front_name("NQ", dt.date(2026, 12, 9)) == "NQ 12-26" and front_name("NQ", dt.date(2026, 12, 10)) == "NQ 03-27"
    assert front_name("ZN", dt.date(2026, 12, 7)) == "ZN 03-27"
    assert front_name("CL", dt.date(2026, 12, 7)) == "CL 01-27"
    assert front_name("GC", dt.date(2026, 12, 7)) == "GC 02-27"
    assert front_name("6E", dt.date(2026, 12, 6)) == "6E 12-26" and front_name("6E", dt.date(2026, 12, 7)) == "6E 03-27"
    print("xmkt selftest OK")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m engine.xmkt", description="Wall Street pack (data only)")
    ap.add_argument("cmd", choices=["status", "names", "import-bars", "ingest", "selftest"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--root")
    ap.add_argument("--date")
    ap.add_argument("--tz", default="UTC")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        print(json.dumps(status(), indent=1, default=str))
    elif a.cmd == "names":
        d = dt.date.fromisoformat(a.date) if a.date else None
        print(json.dumps({r: front_name(r, d) for r in ("NQ", "ES") + PACKS["wallstreet"]}, indent=1))
    elif a.cmd == "ingest":
        print(json.dumps(ingest_pack(), indent=1))
    elif a.cmd == "import-bars":
        if not a.file or not a.root:
            ap.error("import-bars FILE --root ZN")
        b = parse_nt_bars(a.file, a.tz)
        print(json.dumps({"root": a.root.upper(), "bars": len(b), "days": len(write_bars(a.root, b))}))
    elif a.cmd == "selftest":
        return 0 if selftest() else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
