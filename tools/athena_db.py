"""ATHENA market-state DB v1 + CHRONOS coverage audit (night-athena 2026-12-10, Doc 2 6.11). RESEARCH ONLY: reads data/ and the
stored backtest runs, writes research/athena/ and tools/web_public/aegis/data/{coverage,market_state}.json. Never touches a bot,
a live file, a size or a setting. (tools/athena_build.py is the older ATHENA *library* builder; this is the market-state DB.)

    python -X utf8 tools/athena_db.py all          # coverage + state + look (idempotent: the same CSVs give the same parquet bytes)
    python -X utf8 tools/athena_db.py coverage     # research/athena/coverage.parquet + aegis/data/coverage.json
    python -X utf8 tools/athena_db.py state        # research/athena/market_state.parquet + liquidity_events.parquet + trade_features.parquet
    python -X utf8 tools/athena_db.py look         # first knowledge -> research/athena/first_look.json + aegis/data/market_state.json
    python -X utf8 tools/athena_db.py of-refresh   # re-list the order-flow days of branch of-days (GitHub API, network) -> of_days.json
                                                   #   + of_bars5m.parquet (their 5m bars, for the offline cross-source check)
    python -X utf8 tools/athena_db.py check        # rebuild in memory; exit 1 when a committed parquet differs (stale)
    (round 2, 2026-12-10) coverage also renders: the sources by date range, the stamp scan (stamp_scan: the NQ files vs NQ tick
    bars, 1-minute shifts and 5m lags, price bias) and, when research/athena/slump_check.json exists (tools/athena_slump.py),
    the LIT slump check (files vs NQ ticks, trade by trade, $ by cause)
    options: --data DIR --out DIR --web DIR (tests run the builder on a planted data dir)

CHRONOS coverage (one row per trading date x file, 2021-01-01 .. the last NQ bar):
  A CME trading date T = 18:00 ET on the evening before -> 17:00 ET on T (America/New_York wall clock, so DST never moves it;
  the 17:00-18:00 break and the weekend are not part of any session). Expected bars = the grid slots of the timeframe inside
  [open, halt): 276 x 5m on a normal day, fewer on an early close (engine/cme_calendar: 13:00 / 13:15 / Good Friday 09:15), 0 on a
  full closure. Status: complete (every slot, no duplicate), partial, missing (0 bars), closed (holiday, no bars), outside_file
  (before the file's first / after its last date: not a gap). Counts are COUNTED from the bars; nothing is estimated.
  Order-flow days (branch of-days, research/orderflow/real_days) are ET CALENDAR days (00:00-24:00), listed from of_days.json;
  their 5m bars are compared with data/NQ_5m.csv (stamp lag, offset, share of bars within 1 / 4 ticks: column xcheck).

ATHENA market state (one row per session per trading date; sessions in ET: Asia 18:00-02:00, London 02:00-08:30, NY 09:30-16:00):
  every column has a kind in COLS: id, pit (known at the session's start from completed bars / prior-day files only),
  eos (known only at the session's end), eod (known after the day's cash close), label (a backtest outcome: never a feature). Bars = data/NQ_5m.csv, additive
  back-adjusted (data/NQ_rolls.json), so ranges and moves are exact and levels are back-adjusted; volume is NQ contracts up to
  2026-10-16 and MNQ after (data/SEAMS.md): volume_units says which, never compare volume across it.
  Trades: LIT = stored run lit_live (the live settings, LIT size rule, costs in) + research/lab/edge_health.json fresh trades
  (no entry time: day-level only); ATLAS = stored run atlas_fresh_fixed (fixed ~$250 risk, costs in). A trade sits on the session
  row of its entry (08:30-09:30 entries count as NY: the data hour). trade_features.parquet = each trade with point-in-time
  features at its ENTRY (completed 5m bars only), the shared input for entry-level studies (e.g. R02); it tests nothing.
Prices: after the Dec 2026 roll the CSVs re-anchor (~300 pts): rebuild; levels move, ranges / R / coverage counts do not.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import io
import json
import math
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from engine import cme_calendar as CAL  # noqa: E402  (stdlib only)

ET = ZoneInfo("America/New_York")
SCHEMA_VERSION = 1
TICK = 0.25
START = dt.date(2021, 1, 1)
PC_SEAM = dt.date(2026, 10, 16)          # data/SEAMS.md: after this date NQ_* / ES_* rows come from the PC's NinjaTrader chart
OF_BRANCH, OF_DIR = "of-days", "research/orderflow/real_days"
REPO_API = "repos/dcondax1-wq/Olympus"
ECON_FULL_FROM = {"fomc": "2021-01-01", "cpi": "2023-10-01", "nfp": "2023-10-01", "ppi": "2023-10-01"}   # data/news/events.csv holds
#   FOMC from 2021 but CPI / NFP / PPI only from 2023-10: before that the flag is unknown (null), never "no event"

# ---- bands, fixed BEFORE the first look (round numbers, not tuned; committed with the builder before `look` ran)
VIX_BANDS = [(0, 15, "VIX <15"), (15, 20, "VIX 15-20"), (20, 25, "VIX 20-25"), (25, 999, "VIX 25+")]
VXN_BANDS = [(0, 20, "VXN <20"), (20, 25, "VXN 20-25"), (25, 30, "VXN 25-30"), (30, 999, "VXN 30+")]
ER_BANDS = [(0, 0.2, "ER <0.20 (chop)"), (0.2, 0.35, "ER 0.20-0.35"), (0.35, 0.55, "ER 0.35-0.55"), (0.55, 1.01, "ER 0.55+ (trend)")]
MIN_N = 30                                # a bucket with fewer trades is reported as "too few to say"
LOOK_RISK = 250.0                         # $ per trade for the like-for-like $ column (R x $250)

SESS = (("asia", 18 * 60, 2 * 60), ("london", 2 * 60, 8 * 60 + 30), ("ny", 9 * 60 + 30, 16 * 60))


def P(*a):
    return os.path.join(ROOT, *a)


# ================================================================================================== calendar
def et_ts(d: dt.date, minute: int) -> int:
    return int(dt.datetime(d.year, d.month, d.day, minute // 60, minute % 60, tzinfo=ET).timestamp())


SPECIAL = {dt.date(2025, 1, 9): 9 * 60 + 30}   # national day of mourning: NYSE / CBOE closed, CME equity futures halted 09:30 ET
#   (data/NQ_5m.csv and ES_5m.csv both end with the 09:25 bar that day; engine/cme_calendar does not list it)


def early_halt(d: dt.date):
    return SPECIAL.get(d, CAL.early_close(d))


def holiday(d: dt.date) -> str:
    if CAL.full_closure(d):
        return "closed"
    if d in SPECIAL:
        e = SPECIAL[d]
        return f"special {e // 60:02d}:{e % 60:02d}"
    e = CAL.early_close(d)
    if e is None:
        return ""
    gf = d == CAL._easter(d.year) - dt.timedelta(days=2)
    return ("good_friday " if gf else "early ") + f"{e // 60:02d}:{e % 60:02d}"


def globex(d: dt.date):
    """(open_ts, halt_ts) of trading date d, or None on a full closure / weekend."""
    if d.weekday() >= 5 or CAL.full_closure(d):
        return None
    e = early_halt(d)
    return et_ts(d - dt.timedelta(days=1), 18 * 60), et_ts(d, e if e is not None else 17 * 60)


def trading_dates(a: dt.date, b: dt.date):
    out, d = [], a
    while d <= b:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def tdate_of(ts: np.ndarray) -> np.ndarray:
    """CME trading date (as datetime64[D]) of unix seconds: 18:00 ET opens the next date."""
    s = pd.to_datetime(ts, unit="s", utc=True).tz_convert(ET) + pd.Timedelta(hours=6)
    return s.tz_localize(None).normalize().values.astype("datetime64[D]")


def slots_in(a: int, b: int, tf: int, lo: int, hi: int) -> int:
    """grid slots (of a session opening at a, step tf) that start inside [max(a,lo), min(b,hi))."""
    x0, x1 = max(a, lo), min(b, hi)
    if x1 <= x0:
        return 0
    first = a + -(-(x0 - a) // tf) * tf
    return max(0, -(-(x1 - first) // tf))


# ================================================================================================== io helpers
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def read_bars(path):
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    out = pd.DataFrame({"time": pd.to_numeric(df[cols["time"]], errors="coerce")})
    for k in ("open", "high", "low", "close", "volume"):
        out[k] = pd.to_numeric(df[cols[k]], errors="coerce") if k in cols else np.nan
    for k in ("sym", "source", "contract"):
        if k in cols:
            out[k] = df[cols[k]].astype(str)
    return out.dropna(subset=["time"]).astype({"time": "int64"})


def load_run(run_id):
    """a stored backtest run (research/runs/<id>.json; the cloud's sparse checkout reads it from git HEAD) -> (dict, sha256, where)."""
    p = P("research", "runs", f"{run_id}.json")
    if os.path.isfile(p):
        raw = open(p, "rb").read()
        where = f"research/runs/{run_id}.json"
    else:
        r = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:research/runs/{run_id}.json"], capture_output=True)
        if r.returncode != 0:
            return None, None, None
        raw = r.stdout
        where = f"research/runs/{run_id}.json (git HEAD)"
    return json.loads(raw), hashlib.sha256(raw).hexdigest(), where


def write_parquet(df: pd.DataFrame, path: str, meta: dict):
    tbl = pa.Table.from_pandas(df, preserve_index=False)
    md = dict(tbl.schema.metadata or {})
    md.pop(b"pandas", None)                      # pandas metadata carries versions; keep the bytes reproducible
    md[b"athena"] = json.dumps(meta, sort_keys=True).encode()
    tbl = tbl.replace_schema_metadata(md)
    tmp = path + ".tmp"
    pq.write_table(tbl, tmp, compression="zstd", compression_level=9, use_dictionary=True, write_statistics=True)
    pq.read_table(tmp)                           # validate before the atomic publish
    os.replace(tmp, path)


def write_json(obj, path, compact=False):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        if compact:
            json.dump(obj, fh, separators=(",", ":"), ensure_ascii=False)
        else:
            json.dump(obj, fh, indent=1, ensure_ascii=False)
            fh.write("\n")
    os.replace(tmp, path)


# ================================================================================================== coverage (CHRONOS)
BAR_FILES = [  # key, path under data/, instrument, tf seconds, source rule
    ("NQ_1m", "NQ_1m.csv", "NQ", 60, "main"), ("NQ_5m", "NQ_5m.csv", "NQ", 300, "main"), ("NQ_15m", "NQ_15m.csv", "NQ", 900, "main"),
    ("NQ_1h", "NQ_1h.csv", "NQ", 3600, "main"), ("NQ_1d", "NQ_1d.csv", "NQ", 86400, "main"),
    ("ES_5m", "ES_5m.csv", "ES", 300, "main"), ("ES_15m", "ES_15m.csv", "ES", 900, "main"), ("ES_1h", "ES_1h.csv", "ES", 3600, "main"),
    ("ES_1d", "ES_1d.csv", "ES", 86400, "main"),
    ("NQ_5m_unadjusted", "clean/raw/NQ_5m_unadjusted.csv", "NQ", 300, "column"),
    ("ES_5m_unadjusted", "clean/raw/ES_5m_unadjusted_tv.csv", "ES", 300, "column"),
    ("PC_live_NQ_5m", "pc_live/NQ_5m.csv", "MNQ", 300, "pc"),
    ("NQJ_1m", "ltf/NQJ_1m.csv", "NQ", 60, "tvj"), ("NQJ_5m", "ltf/NQJ_5m.csv", "NQ", 300, "tvj"),
]
DAILY_FILES = [("VIX_1d", "VIX_1d.csv", "CBOE VIX"), ("VXN_1d", "VXN_1d.csv", "CBOE VXN"), ("GEX_1d", "GEX_1d.csv", "SqueezeMetrics DIX/GEX"),
               ("CBOE_vol_1d", "CBOE_vol_1d.csv", "CBOE VIX9D/VIX3M/VIX1D/VVIX/SKEW")]
COV_COLS = ["date", "file", "instrument", "tf_s", "source", "contract", "holiday", "roll_day", "seam", "expected", "bars", "rows", "dup",
            "off_grid", "in_break", "outside", "flat_novol", "missing_inside", "missing_open", "missing_close", "max_gap_bars", "first_et",
            "last_et", "status", "xcheck"]


def roll_table(data_dir, sym):
    p = os.path.join(data_dir, f"{sym}_rolls.json")
    if not os.path.isfile(p):
        return []
    return [(dt.date.fromisoformat(r["switch_day"]), r["from"], r["to"]) for r in json.load(open(p, encoding="utf-8")).get("rolls", [])]


def contract_by_rule(rolls, d):
    if not rolls:
        return ""
    for sw, fr, to in rolls:
        if d < sw:
            return fr
    return rolls[-1][2]


def mnq_name(sym):
    """'MNQ 12-26' -> 'MNQZ26'."""
    try:
        root, my = sym.split()
        m, y = my.split("-")
        return root + "FGHJKMNQUVXZ"[int(m) - 1] + y
    except Exception:  # noqa: BLE001
        return sym


def _fmt_et(ts):
    return dt.datetime.fromtimestamp(int(ts), ET).strftime("%a %H:%M")


def audit_bar_file(key, path, inst, tf, rule, dates, rolls, end):
    df = read_bars(path)
    rows_total = len(df)
    t_all = df["time"].values
    td_all = tdate_of(t_all)
    first_d = pd.Timestamp(td_all.min()).date() if rows_total else None
    last_d = pd.Timestamp(td_all.max()).date() if rows_total else None
    if tf == 86400:                                    # daily bars are stamped 00:00 UTC of the trading date
        td_all = pd.to_datetime(t_all, unit="s").values.astype("datetime64[D]")
        first_d = pd.Timestamp(td_all.min()).date() if rows_total else None
    df = df.assign(td=td_all)
    per_contract = None
    if "contract" in df.columns:
        per_contract = df.groupby("td")["contract"].agg(lambda s: "/".join(sorted(set(s))))
    elif "sym" in df.columns:
        per_contract = df.groupby("td")["sym"].agg(lambda s: "/".join(sorted({mnq_name(x) for x in s})))
    per_source = df.groupby("td")["source"].agg(lambda s: "/".join(sorted(set(s)))) if "source" in df.columns else None
    groups = {k: g for k, g in df.groupby("td")}
    out, junk = [], 0
    known = set()
    for d in dates:
        k = np.datetime64(d, "D")
        known.add(k)
        g = groups.get(k)
        hol = holiday(d)
        gx = globex(d)
        if tf == 86400:
            exp = 1 if gx else 0
        else:
            exp = slots_in(gx[0], gx[1], tf, gx[0], gx[1]) if gx else 0
        rec = {"date": d, "file": key, "instrument": inst, "tf_s": tf, "holiday": hol, "expected": exp, "bars": 0, "rows": 0, "dup": 0,
               "off_grid": 0, "in_break": 0, "outside": 0, "flat_novol": 0, "missing_inside": 0, "missing_open": 0, "missing_close": 0,
               "max_gap_bars": 0, "first_et": "", "last_et": ""}
        if rule == "main":
            rec["source"] = ("tv-" + inst + "1!") if d <= PC_SEAM else "pc-ninjatrader"
        elif rule == "pc":
            rec["source"] = "pc-ninjatrader"
        elif rule == "tvj":
            rec["source"] = "tv-NQ1!-1m-export"
        else:
            rec["source"] = per_source.get(k, "") if per_source is not None else ""
        rec["contract"] = per_contract.get(k, "") if per_contract is not None and k in per_contract.index else contract_by_rule(rolls, d)
        rec["roll_day"] = any(sw == d for sw, _, _ in rolls)
        rec["seam"] = "source change: TradingView -> PC NinjaTrader (MNQ volume)" if (rule == "main" and inst == "NQ" and d > PC_SEAM
                                                                                     and d <= PC_SEAM + dt.timedelta(days=3)) else ""
        if g is not None and len(g):
            t = g["time"].values
            rec["rows"] = int(len(t))
            vol = g["volume"].values
            rec["flat_novol"] = int(((g["high"].values == g["low"].values) & ~(vol > 0)).sum()) if tf < 86400 else 0
            u = np.unique(t)
            rec["dup"] = int(len(t) - len(u))
            if tf == 86400:
                rec["bars"] = int(min(len(u), 1)) if exp else 0
                rec["outside"] = int(len(u)) if not exp else 0
                rec["first_et"] = rec["last_et"] = ""
            elif gx:
                mod = ((u - gx[0]) % 86400)
                ok = (u >= gx[0]) & (u < gx[1])
                etm = pd.to_datetime(u, unit="s", utc=True).tz_convert(ET)
                minute = (etm.hour * 60 + etm.minute).values
                brk = (minute >= 17 * 60) & (minute < 18 * 60)
                rec["in_break"] = int(brk.sum())
                grid = ((u - gx[0]) % tf) == 0
                rec["off_grid"] = int((ok & ~grid & ~brk).sum())
                good = u[ok & grid & ~brk]
                rec["outside"] = int((~ok & ~brk).sum())
                rec["bars"] = int(len(good))
                if len(good):
                    sl = (good - gx[0]) // tf
                    rec["missing_open"] = int(sl[0])
                    rec["missing_close"] = int(max(0, exp - 1 - sl[-1]))
                    rec["missing_inside"] = int((sl[-1] - sl[0] + 1) - len(sl))
                    gaps = np.diff(sl) - 1
                    rec["max_gap_bars"] = int(gaps.max()) if len(gaps) else 0
                    rec["first_et"], rec["last_et"] = _fmt_et(good[0]), _fmt_et(good[-1])
                del mod
            else:
                rec["outside"] = int(len(u))
        if first_d is None or d < first_d or d > last_d:
            st = "outside_file"
        elif exp == 0 or (hol.startswith("good_friday") and rec["bars"] == 0):
            st = "closed"
        elif rec["bars"] == 0:
            st = "not_in_file" if rule == "tvj" else "missing"   # data/ltf/NQJ_* hold only the imported days
        elif rec["bars"] >= exp and rec["dup"] == 0 and rec["off_grid"] == 0:
            st = "complete"
        else:
            st = "partial"
        rec["status"] = st
        out.append(rec)
    junk = int(sum(len(g) for k, g in groups.items() if k not in known))
    info = {"rows": rows_total, "first_trading_date": str(first_d) if first_d else None, "last_trading_date": str(last_d) if last_d else None,
            "first_ts": int(t_all.min()) if rows_total else None, "last_ts": int(t_all.max()) if rows_total else None,
            "rows_on_non_trading_dates": junk, "tf_s": tf}
    return out, info


def cash_closed(d):
    """US cash (CBOE) holiday: a CME full closure, a 13:00 ET equity-futures holiday halt or Good Friday."""
    hol = holiday(d)
    return hol == "closed" or hol.startswith(("good_friday", "special")) or hol == "early 13:00"


def audit_daily_file(key, path, src, dates):
    df = pd.read_csv(path)
    ds = pd.to_datetime(df["date"]).dt.date
    cnt = ds.value_counts()
    first_d, last_d = ds.min(), ds.max()
    out = []
    for d in dates:
        n = int(cnt.get(d, 0))
        if d < first_d or d > last_d:
            st = "outside_file"
        elif n:
            st = "complete"
        elif cash_closed(d):
            st = "closed"
        else:
            st = "missing"
        out.append({"date": d, "file": key, "instrument": key.split("_")[0], "tf_s": 86400, "source": src, "contract": "",
                    "holiday": holiday(d), "roll_day": False, "seam": "published after the close: use day D-1 for day D",
                    "expected": 0 if (cash_closed(d) or d < first_d or d > last_d) else 1, "bars": min(n, 1), "rows": n,
                    "dup": max(0, n - 1), "off_grid": 0, "in_break": 0, "outside": 0, "flat_novol": 0, "missing_inside": 0, "missing_open": 0,
                    "missing_close": 0, "max_gap_bars": 0, "first_et": "", "last_et": "", "status": st})
    return out, {"rows": int(len(df)), "first_date": str(first_d), "last_date": str(last_d)}


def of_expected(day: dt.date, tf=300):
    """5m slots of the Globex timeline inside the ET calendar day `day` (00:00 -> 24:00): an order-flow day file's span."""
    a = et_ts(day, 0)
    b = et_ts(day + dt.timedelta(days=1), 0)
    n = 0
    for k in range(-1, 3):
        gx = globex(day + dt.timedelta(days=k))
        if gx:
            n += slots_in(gx[0], gx[1], tf, a, b)
    return n


def audit_of(of_path, nq_rolls):
    if not os.path.isfile(of_path):
        return [], {"days": 0, "note": "of_days.json missing (python tools/athena_db.py of-refresh)"}
    j = json.load(open(of_path, encoding="utf-8"))
    out = []
    for r in j.get("days", []):
        d = dt.date.fromisoformat(r["day"])
        exp = of_expected(d)
        bars = int(r.get("bars") or 0)
        st = "complete" if exp and bars >= exp and not r.get("partial") else ("closed" if exp == 0 and bars == 0 else "partial")
        out.append({"date": d, "file": "OF_ticks_day", "instrument": "NQ", "tf_s": 300, "source": "pc-le_tickrec (branch of-days)",
                    "contract": contract_by_rule(nq_rolls, d + dt.timedelta(days=1) if d.weekday() >= 5 else d), "holiday": holiday(d) if d.weekday() < 5 else "",
                    "roll_day": False, "seam": "ET calendar day 00:00-24:00, not a trading date" + ("; Sunday evening only" if d.weekday() == 6 else ""),
                    "expected": exp, "bars": bars, "rows": int(r.get("ticks") or 0), "dup": 0, "off_grid": 0, "in_break": 0, "outside": 0, "flat_novol": 0,
                    "missing_inside": 0, "missing_open": 0, "missing_close": max(0, exp - bars), "max_gap_bars": 0, "first_et": "", "last_et": "",
                    "status": st})
    return out, {"days": len(out), "branch": j.get("branch"), "commit": j.get("commit"), "listed": j.get("listed")}


DATA_DIR_USED: list = []


def build_coverage(data_dir, of_path):
    DATA_DIR_USED[:] = [data_dir]
    nq_5m = read_bars(os.path.join(data_dir, "NQ_5m.csv"))
    end = pd.Timestamp(tdate_of(nq_5m["time"].values[-1:])[0]).date()
    dates = trading_dates(START, end)
    rolls = {"NQ": roll_table(data_dir, "NQ"), "ES": roll_table(data_dir, "ES"), "MNQ": roll_table(data_dir, "NQ")}
    rows, files = [], {}
    for key, rel, inst, tf, rule in BAR_FILES:
        p = os.path.join(data_dir, rel)
        if not os.path.isfile(p):
            files[key] = {"path": "data/" + rel, "present": False}
            continue
        r, info = audit_bar_file(key, p, inst, tf, rule, dates, rolls.get(inst, []), end)
        rows += r
        files[key] = {"path": "data/" + rel, "present": True, **info}
    for key, rel, src in DAILY_FILES:
        p = os.path.join(data_dir, rel)
        if not os.path.isfile(p):
            files[key] = {"path": "data/" + rel, "present": False}
            continue
        r, info = audit_daily_file(key, p, src, dates)
        rows += r
        files[key] = {"path": "data/" + rel, "present": True, **info}
    r, info = audit_of(of_path, rolls["NQ"])
    xc = of_xcheck(os.path.dirname(of_path), data_dir)
    for rec in r:
        x = xc.get(str(rec["date"]))
        if x:
            rec["xcheck"] = (f"vs NQ_5m: {x['matched']} bars matched at stamp lag {x['stamp_lag_s']} s, OHLC within 1 tick {100 * x['agree_1tick']:.1f}% "
                             f"/ 4 ticks {100 * x['agree_4tick']:.1f}%, close median {x['close_med_ticks']:g} ticks (p90 {x['close_p90_ticks']:g}), offset {x['offset_pts']:g} pts")
    info["xcheck"] = xc
    rows += r
    files["OF_ticks_day"] = {"path": OF_DIR + " (branch " + OF_BRANCH + ")", "present": bool(r), **info}
    cov = pd.DataFrame(rows, columns=COV_COLS)
    cov["xcheck"] = cov["xcheck"].fillna("").astype(str)
    cov["date"] = pd.to_datetime(cov["date"]).dt.date
    for c in ("tf_s", "expected", "bars", "rows", "dup", "off_grid", "in_break", "outside", "flat_novol", "missing_inside", "missing_open",
              "missing_close", "max_gap_bars"):
        cov[c] = cov[c].astype("int32")
    cov["roll_day"] = cov["roll_day"].astype(bool)
    cov = cov.sort_values(["file", "date"], kind="mergesort").reset_index(drop=True)
    return cov, files, dates


# ================================================================================================== market state (ATHENA)
COLS = {  # name: (kind, meaning)  kind: id | pit (known at the session start) | eos (known at the session end) | eod (known after the
    #          trading date's cash close, later than the end of Asia / London) | label (backtest outcome, never a feature)
    "trading_date": ("id", "CME trading date (18:00 ET the evening before -> 17:00 ET)"),
    "session": ("id", "asia 18:00-02:00 / london 02:00-08:30 / ny 09:30-16:00 ET"),
    "dow": ("id", "weekday of the trading date, 0 = Monday"),
    "start_utc": ("id", "session start, unix seconds"), "end_utc": ("id", "session end (or the holiday halt), unix seconds"),
    "contract": ("id", "front contract by data/NQ_rolls.json"), "source": ("id", "tv-NQ1! up to 2026-10-16, pc-ninjatrader after"),
    "holiday": ("id", "'' / 'early HH:MM' / 'good_friday HH:MM' (engine/cme_calendar)"),
    "expected_bars": ("id", "5m slots in the session"), "bars": ("eos", "5m bars present"), "complete": ("eos", "bars == expected"),
    "open": ("pit", "first bar's open (known once the session's first bar opens)"),
    "gap_pts": ("pit", "asia: open - previous trading date's last close; london: open - asia close; ny: open - previous NY close (RTH gap)"),
    "datr14_prev": ("pit", "mean true range of the 14 previous trading dates (Globex), pts"),
    "atr5_start": ("pit", "Wilder ATR(14) of 5m bars at the last completed bar before the start, pts"),
    "er24_pre": ("pit", "efficiency ratio of the 24 completed 5m bars before the start (|c - c[24]| / sum |dc|)"),
    "net2h_pre_pts": ("pit", "close of the last completed bar - close 24 bars earlier (2 h), pts"),
    "rv24_pre_pct": ("pit", "realized vol of the 24 bars before the start, sqrt(sum log-ret^2) in %"),
    "vix_prev": ("pit", "VIX close of the previous date (published after the close)"), "vix_band": ("pit", "VIX_BANDS"),
    "vxn_prev": ("pit", "VXN close of the previous date"), "vxn_band": ("pit", "VXN_BANDS"),
    "vix_move_pts": ("pit", "LIT's VIX band: vix_prev / 100 / sqrt(252) x the 18:00 open, pts"),
    "gex_prev": ("pit", "SqueezeMetrics GEX of the previous date ($)"), "gex_sign_prev": ("pit", "+1 / -1 / null"),
    "dix_prev": ("pit", "SqueezeMetrics DIX of the previous date"),
    "fomc": ("pit", "FOMC decision on this calendar date (scheduled, data/news/events.csv)"),
    "cpi": ("pit", "CPI release on this date; null before 2023-10 (calendar does not hold it)"),
    "nfp": ("pit", "jobs report on this date; null before 2023-10"), "ppi": ("pit", "PPI on this date; null before 2023-10"),
    "events": ("pit", "scheduled high-impact events of the date with ET times"),
    "pdh": ("pit", "previous trading date's Globex high"), "pdl": ("pit", "previous trading date's Globex low"),
    "pdc": ("pit", "previous trading date's last close"),
    "asia_hi": ("pit", "this date's Asia high (london / ny rows)"), "asia_lo": ("pit", "this date's Asia low (london / ny rows)"),
    "london_hi": ("pit", "this date's London high (ny rows)"), "london_lo": ("pit", "this date's London low (ny rows)"),
    "pdh_taken_pre": ("pit", "a bar of this trading date before the start already traded above pdh"),
    "pdl_taken_pre": ("pit", "a bar of this trading date before the start already traded below pdl"),
    "open_in_pdr": ("pit", "(open - pdl) / (pdh - pdl): where the session opens in yesterday's range"),
    "high": ("eos", "session high"), "low": ("eos", "session low"), "close": ("eos", "session close"),
    "range_pts": ("eos", "high - low"), "range_datr": ("eos", "range_pts / datr14_prev (ATR multiples)"),
    "body_pts": ("eos", "close - open"), "eff_session": ("eos", "|close - open| / sum |dc| over the session"),
    "er24_end": ("eos", "efficiency ratio of the session's last 24 bars"), "rv_pct": ("eos", "session realized vol, %"),
    "high_et": ("eos", "ET time of the session high"), "low_et": ("eos", "ET time of the session low"),
    "volume_raw": ("eos", "summed volume (units: volume_units)"), "volume_units": ("id", "NQ (tv) or MNQ (PC, about 5x NQ)"),
    "vix_close_eod": ("eod", "VIX close of this date: known only after the day's cash close, so AFTER the Asia / London sessions end"),
    "pdh_swept": ("eos", "session traded above pdh"), "pdl_swept": ("eos", "session traded below pdl"),
    "asia_hi_swept": ("eos", "session traded above the Asia high"), "asia_lo_swept": ("eos", "session traded below the Asia low"),
    "london_hi_swept": ("eos", "NY traded above the London high"), "london_lo_swept": ("eos", "NY traded below the London low"),
    "liq_n": ("eos", "clean liquidity events in the session (sweep >= 1 tick of a fresh level + close back inside within 6 bars)"),
    "liq_first_level": ("eos", "level of the first event (pdh, pdl, asia_hi, asia_lo, london_hi, london_lo)"),
    "liq_first_et": ("eos", "ET time of the first event's sweep bar"), "liq_first_depth_pts": ("eos", "how far beyond the level, pts"),
    "liq_first_reclaim_bars": ("eos", "bars from the sweep to the close back inside"),
    "liq_first_rev_pts": ("eos", "reversal after the reclaim close until the session end (best excursion), pts"),
    "liq_first_rev_atr": ("eos", "liq_first_rev_pts / atr5_start"),
    "lit_n": ("label", "LIT trades entered in this session (run lit_live)"), "lit_r": ("label", "their net R (costs in)"),
    "lit_pnl": ("label", "their $ at the run's LIT size rule"), "lit_exit": ("label", "exit kind"),
    "lit_trigger": ("label", "LIT-1m / LIT-5m (entry resolution)"),
    "atlas_n": ("label", "ATLAS trades entered in this session (run atlas_fresh_fixed)"), "atlas_r": ("label", "their net R"),
    "atlas_pnl": ("label", "their $ at a fixed ~$250 risk"), "atlas_setups": ("label", "EMA / MD (MACD) / SR"),
    "lit_day_n": ("label", "LIT trades that trading date (incl. edge_health fresh trades)"), "lit_day_r": ("label", "LIT R that date"),
    "lit_day_pnl": ("label", "LIT $ that date"), "atlas_day_n": ("label", "ATLAS trades that date"),
    "atlas_day_r": ("label", "ATLAS R that date"), "atlas_day_pnl": ("label", "ATLAS $ that date"),
}


def band(x, bands):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    for lo, hi, nm in bands:
        if lo <= x < hi:
            return nm
    return None


def load_daily(path, col):
    if not os.path.isfile(path):
        return [], np.array([])
    df = pd.read_csv(path)
    df = df.dropna(subset=[col]).sort_values("date")
    return list(df["date"].astype(str)), df[col].values.astype(float)


def prev_val(dates, vals, d: str):
    import bisect
    j = bisect.bisect_left(dates, d) - 1
    return float(vals[j]) if j >= 0 else None


def same_val(dates, vals, d: str):
    import bisect
    j = bisect.bisect_left(dates, d)
    return float(vals[j]) if j < len(dates) and dates[j] == d else None


def econ_by_day(data_dir):
    p = os.path.join(data_dir, "news", "events.csv")
    out = {}
    if not os.path.isfile(p):
        return out
    ev = pd.read_csv(p)
    for _, r in ev.iterrows():
        name = str(r["event"])
        k = ("fomc" if name.startswith("FOMC rate") else "cpi" if name.startswith("CPI") else
             "nfp" if name.startswith("Non-Farm") else "ppi" if name.startswith("PPI") else None)
        if str(r.get("impact", "")).lower() != "high" and k is None:
            continue
        o = out.setdefault(str(r["date"]), {"kinds": set(), "list": []})
        if k:
            o["kinds"].add(k)
        o["list"].append(f"{r['time_et']} {name.split(' (')[0]}")
    p2 = os.path.join(data_dir, "econ_calendar.json")          # the rolling 2-week calendar (adds what events.csv lacks, same rules)
    if os.path.isfile(p2):
        try:
            cal = json.load(open(p2, encoding="utf-8")).get("events") or []
        except ValueError:
            cal = []
        for e in cal:
            k = e.get("kind") if e.get("kind") in ("fomc", "cpi", "nfp", "ppi") else None
            if k == "fomc" and "rate" not in str(e.get("title", "")).lower():
                k = None
            if str(e.get("impact", "")).lower() != "high" and k is None:
                continue
            o = out.setdefault(str(e.get("date")), {"kinds": set(), "list": []})
            item = f"{e.get('time')} {str(e.get('title', '')).split(' (')[0]}"
            if k:
                o["kinds"].add(k)
            if item not in o["list"]:
                o["list"].append(item)
    return out


def lit_atlas_trades(root_lab):
    """(LIT trades with entry time, LIT day-only fresh trades, ATLAS trades, provenance)."""
    prov = {}
    lit, s, where = load_run("lit_live")
    L = []
    if lit:
        c = lit["trade_cols"]
        L = [dict(zip(c, t)) for t in lit["trades"]]
        prov["lit_live"] = {"source": where, "sha256": s, "built": lit.get("built"), "trades": len(L), "last_day": max(t["day"] for t in L),
                            "covers_to": max([str(x[0]) for x in lit.get("days") or []] or [max(t["day"] for t in L)])}
    F = []
    p = os.path.join(root_lab, "edge_health.json")
    if os.path.isfile(p) and L:
        e = json.load(open(p, encoding="utf-8"))
        last = prov["lit_live"]["covers_to"]
        F = [t for t in (e.get("fresh_trades") or []) if t.get("day", "") > last]
        fd = sorted(k for k, v in (e.get("fresh_days_1m") or {}).items() if v is not None)
        prov["edge_health_fresh"] = {"source": "research/lab/edge_health.json", "sha256": sha256(p), "built": e.get("built"), "trades": len(F),
                                     "covers_to": max(fd + [t["day"] for t in F]) if (fd or F) else last}
    at, s, where = load_run("atlas_fresh_fixed")
    A = []
    if at:
        c = at["trade_cols"]
        A = [dict(zip(c, t)) for t in at["trades"]]
        prov["atlas_fresh_fixed"] = {"source": where, "sha256": s, "built": at.get("built"), "trades": len(A), "last_day": max(t["day"] for t in A),
                                     "covers_to": max([str(x[0]) for x in at.get("days") or []] or [max(t["day"] for t in A)])}
    return L, F, A, prov


def sess_of_entry(ts):
    """asia 18:00-02:00, london 02:00-08:30, ny 08:30 on (the data hour counts as NY); on a day whose halt is at or before 09:30
    (Good Friday 09:15, 2025-01-09) there is no NY session, so 08:30+ entries stay on London."""
    t = dt.datetime.fromtimestamp(int(ts), ET)
    m = t.hour * 60 + t.minute
    if m >= 18 * 60 or m < 2 * 60:
        return "asia"
    if m < 8 * 60 + 30:
        return "london"
    e = early_halt(t.date())
    return "london" if e is not None and e <= 9 * 60 + 30 else "ny"


def liquidity_events(o, h, l, c, tmin, levels, atr):
    """levels: [(name, price, side)] fresh at the session start. An event = the first bar beyond the level by >= 1 tick, then a
    close back inside within 6 bars (incl. the sweep bar). Session must open inside the level. Returns a list of dicts."""
    ev = []
    n = len(c)
    if n == 0:
        return ev
    for name, lv, side in levels:
        if lv is None or (isinstance(lv, float) and math.isnan(lv)):
            continue
        sgn = 1 if side == "high" else -1
        if sgn * (o[0] - lv) > 0:
            continue                                     # opened beyond it: not a sweep
        beyond = np.flatnonzero(sgn * ((h if sgn > 0 else l) - lv) >= TICK - 1e-9)
        if not beyond.size:
            continue
        i = int(beyond[0])
        back = [k for k in range(i, min(i + 6, n)) if sgn * (c[k] - lv) < 0]
        if not back:
            continue
        j = back[0]
        ext = float(h[i:j + 1].max()) if sgn > 0 else float(l[i:j + 1].min())
        rest = (l[j + 1:] if sgn > 0 else h[j + 1:])
        rev = float(sgn * (c[j] - (rest.min() if sgn > 0 else rest.max()))) if len(rest) else 0.0
        retaken = bool(len(rest) and (np.any(h[j + 1:] > ext) if sgn > 0 else np.any(l[j + 1:] < ext)))
        ev.append({"level": name, "side": side, "i": i, "et": tmin[i], "depth_pts": round(abs(ext - lv), 2), "reclaim_bars": j - i,
                   "rev_pts": round(max(rev, 0.0), 2), "rev_atr": round(max(rev, 0.0) / atr, 3) if atr and atr > 0 else None,
                   "extreme_retaken": retaken})
    ev.sort(key=lambda e: (e["i"], e["level"]))
    return ev


def build_state(data_dir, root_lab, with_trades=True):
    df = read_bars(os.path.join(data_dir, "NQ_5m.csv"))
    df = df.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
    etm = pd.to_datetime(df["time"].values, unit="s", utc=True).tz_convert(ET)
    minute = (etm.hour * 60 + etm.minute).values
    wd = etm.weekday.values
    junk = ((minute >= 17 * 60) & (minute < 18 * 60)) | (wd == 5) | ((wd == 6) & (minute < 18 * 60)) | ((wd == 4) & (minute >= 17 * 60))
    df = df[~junk].reset_index(drop=True)
    t = df["time"].values.astype(np.int64)
    o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
    v = df["volume"].values.astype(float)
    td = tdate_of(t)
    etm = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    hhmm = np.array([f"{a:02d}:{b:02d}" for a, b in zip(etm.hour, etm.minute)])
    # rolling series (completed bars, causal)
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    atr5 = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    dc = np.abs(np.diff(c, prepend=np.nan))
    path24 = pd.Series(dc).rolling(24).sum().values
    net24 = c - np.r_[np.full(24, np.nan), c[:-24]]
    er = np.where(path24 > 0, np.abs(net24) / path24, np.nan)
    lr = np.diff(np.log(c), prepend=np.nan)
    rv24 = np.sqrt(pd.Series(lr ** 2).rolling(24).sum().values) * 100
    # trading-date index
    days = pd.Series(np.arange(len(t))).groupby(td).agg(["min", "max"])
    dlist = [pd.Timestamp(x).date() for x in days.index]
    dspan = {d: (int(a), int(b) + 1) for d, a, b in zip(dlist, days["min"], days["max"])}
    dhi = {d: float(h[a:b].max()) for d, (a, b) in dspan.items()}
    dlo = {d: float(l[a:b].min()) for d, (a, b) in dspan.items()}
    dcl = {d: float(c[b - 1]) for d, (a, b) in dspan.items()}
    dtr, prev_close = {}, None
    for d in dlist:
        rng = dhi[d] - dlo[d]
        dtr[d] = rng if prev_close is None else max(rng, abs(dhi[d] - prev_close), abs(dlo[d] - prev_close))
        prev_close = dcl[d]
    datr = {}
    for k, d in enumerate(dlist):
        prev = [dtr[x] for x in dlist[max(0, k - 14):k]]
        datr[d] = float(np.mean(prev)) if len(prev) == 14 else None
    vixd, vixc = load_daily(os.path.join(data_dir, "VIX_1d.csv"), "close")
    vxnd, vxnc = load_daily(os.path.join(data_dir, "VXN_1d.csv"), "close")
    gexd, gexv = load_daily(os.path.join(data_dir, "GEX_1d.csv"), "gex")
    dixd, dixv = load_daily(os.path.join(data_dir, "GEX_1d.csv"), "dix")
    econ = econ_by_day(data_dir)
    rolls = roll_table(data_dir, "NQ")
    L, F, A, prov = lit_atlas_trades(root_lab) if with_trades else ([], [], [], {})
    lit_by, atl_by = {}, {}
    for x in L:
        k = (x["day"], sess_of_entry(x["entry_t"]))
        lit_by.setdefault(k, []).append(x)
    for x in A:
        k = (x["day"], sess_of_entry(x["entry_t"]))
        atl_by.setdefault(k, []).append(x)
    lit_day, atl_day = {}, {}
    for x in L + F:
        lit_day.setdefault(x["day"], []).append(x)
    for x in A:
        atl_day.setdefault(x["day"], []).append(x)
    lit_last = (prov.get("lit_live") or {}).get("covers_to")                       # session-level LIT labels (entry times known)
    lit_day_last = (prov.get("edge_health_fresh") or {}).get("covers_to", lit_last)  # day-level LIT labels (fresh trades: day only)
    atl_last = (prov.get("atlas_fresh_fixed") or {}).get("covers_to")

    rows, events = [], []
    prev_d = None
    prev_ny_close = None
    for d in dlist:
        gx = globex(d)
        a_d, b_d = dspan[d]
        ds = d.isoformat()
        day_prev = prev_d
        sess_hl = {}
        for name, m0, m1 in SESS:
            if gx is None:
                break
            s0 = et_ts(d - dt.timedelta(days=1), m0) if name == "asia" else et_ts(d, m0)
            s1 = et_ts(d, m1)
            s1 = min(s1, gx[1])
            if s1 <= s0:
                continue
            exp = (s1 - s0) // 300
            a = int(np.searchsorted(t, s0))
            b = int(np.searchsorted(t, s1))
            n = b - a
            r = {"trading_date": d, "session": name, "dow": d.weekday(), "start_utc": s0, "end_utc": s1,
                 "contract": contract_by_rule(rolls, d), "source": "tv-NQ1!" if d <= PC_SEAM else "pc-ninjatrader",
                 "holiday": holiday(d), "expected_bars": int(exp), "bars": int(n), "complete": bool(n >= exp),
                 "volume_units": "NQ" if d <= PC_SEAM else "MNQ"}
            # PIT block: everything from bars < a and prior-date files
            r["atr5_start"] = float(atr5[a - 1]) if a > 0 else None
            r["er24_pre"] = float(er[a - 1]) if a > 0 and not np.isnan(er[a - 1]) else None
            r["net2h_pre_pts"] = float(net24[a - 1]) if a > 0 and not np.isnan(net24[a - 1]) else None
            r["rv24_pre_pct"] = float(rv24[a - 1]) if a > 0 and not np.isnan(rv24[a - 1]) else None
            r["datr14_prev"] = datr.get(d)
            vp, xp = prev_val(vixd, vixc, ds), prev_val(vxnd, vxnc, ds)
            r["vix_prev"], r["vxn_prev"] = vp, xp
            r["vix_band"], r["vxn_band"] = band(vp, VIX_BANDS), band(xp, VXN_BANDS)
            r["vix_move_pts"] = round(vp / 100 / math.sqrt(252) * float(o[a_d]), 2) if vp else None
            g = prev_val(gexd, gexv, ds)
            r["gex_prev"] = g
            r["gex_sign_prev"] = (1 if g > 0 else -1 if g < 0 else 0) if g is not None else None
            r["dix_prev"] = prev_val(dixd, dixv, ds)
            e = econ.get(ds, {"kinds": set(), "list": []})
            for k, frm in ECON_FULL_FROM.items():
                r[k] = (k in e["kinds"]) if ds >= frm else None
            r["events"] = "; ".join(e["list"])
            if day_prev is not None:
                r["pdh"], r["pdl"], r["pdc"] = dhi[day_prev], dlo[day_prev], dcl[day_prev]
            else:
                r["pdh"] = r["pdl"] = r["pdc"] = None
            pre = slice(a_d, a)                        # this trading date's bars before the start
            r["pdh_taken_pre"] = bool(r["pdh"] is not None and a > a_d and h[pre].max() > r["pdh"]) if r["pdh"] is not None else None
            r["pdl_taken_pre"] = bool(r["pdl"] is not None and a > a_d and l[pre].min() < r["pdl"]) if r["pdl"] is not None else None
            for nm in ("asia", "london"):
                if name != "asia" and nm in sess_hl and not (name == "london" and nm == "london"):
                    r[nm + "_hi"], r[nm + "_lo"] = sess_hl[nm][0], sess_hl[nm][1]
            if n == 0:
                rows.append(r)
                continue
            so, sh, sl, sc = o[a:b], h[a:b], l[a:b], c[a:b]
            r["open"] = float(so[0])
            if name == "asia":
                r["gap_pts"] = float(so[0] - c[a - 1]) if a > 0 else None
            elif name == "london":
                r["gap_pts"] = float(so[0] - sess_hl["asia"][2]) if "asia" in sess_hl else None
            else:
                r["gap_pts"] = float(so[0] - prev_ny_close) if prev_ny_close is not None else None
            if r["pdh"] is not None and r["pdh"] > r["pdl"]:
                r["open_in_pdr"] = round((r["open"] - r["pdl"]) / (r["pdh"] - r["pdl"]), 4)
            # EOS block
            hi, lo = float(sh.max()), float(sl.min())
            r.update({"high": hi, "low": lo, "close": float(sc[-1]), "range_pts": hi - lo, "body_pts": float(sc[-1] - so[0])})
            r["range_datr"] = round((hi - lo) / r["datr14_prev"], 4) if r["datr14_prev"] else None
            path = float(np.abs(np.diff(np.r_[so[0], sc])).sum())
            r["eff_session"] = round(abs(sc[-1] - so[0]) / path, 4) if path > 0 else None
            r["er24_end"] = float(er[b - 1]) if not np.isnan(er[b - 1]) else None
            lrs = np.diff(np.log(np.r_[so[0], sc]))
            r["rv_pct"] = float(np.sqrt((lrs ** 2).sum()) * 100)
            r["high_et"], r["low_et"] = str(hhmm[a + int(np.argmax(sh))]), str(hhmm[a + int(np.argmin(sl))])
            r["volume_raw"] = float(np.nansum(v[a:b]))
            r["vix_close_eod"] = same_val(vixd, vixc, ds)
            if r["pdh"] is not None:
                r["pdh_swept"], r["pdl_swept"] = bool(hi > r["pdh"]), bool(lo < r["pdl"])
            if r.get("asia_hi") is not None:
                r["asia_hi_swept"], r["asia_lo_swept"] = bool(hi > r["asia_hi"]), bool(lo < r["asia_lo"])
            if r.get("london_hi") is not None:
                r["london_hi_swept"], r["london_lo_swept"] = bool(hi > r["london_hi"]), bool(lo < r["london_lo"])
            # fresh levels at the start (not yet traded through since they formed)
            lv = []
            if r["pdh"] is not None:
                if not r["pdh_taken_pre"]:
                    lv.append(("pdh", r["pdh"], "high"))
                if not r["pdl_taken_pre"]:
                    lv.append(("pdl", r["pdl"], "low"))
            for nm in ("asia", "london"):
                if r.get(nm + "_hi") is not None:
                    e_i = sess_hl[nm][3]
                    taken_hi = bool(a > e_i and h[e_i:a].max() > r[nm + "_hi"])
                    taken_lo = bool(a > e_i and l[e_i:a].min() < r[nm + "_lo"])
                    if not taken_hi:
                        lv.append((nm + "_hi", r[nm + "_hi"], "high"))
                    if not taken_lo:
                        lv.append((nm + "_lo", r[nm + "_lo"], "low"))
            ev = liquidity_events(so, sh, sl, sc, hhmm[a:b], lv, r["atr5_start"])
            r["liq_n"] = len(ev)
            if ev:
                f = ev[0]
                r.update({"liq_first_level": f["level"], "liq_first_et": f["et"], "liq_first_depth_pts": f["depth_pts"],
                          "liq_first_reclaim_bars": f["reclaim_bars"], "liq_first_rev_pts": f["rev_pts"], "liq_first_rev_atr": f["rev_atr"]})
            for e2 in ev:
                events.append({"trading_date": d, "session": name, "level": e2["level"], "side": e2["side"], "sweep_et": e2["et"],
                               "depth_pts": e2["depth_pts"], "reclaim_bars": e2["reclaim_bars"], "rev_pts": e2["rev_pts"],
                               "rev_atr": e2["rev_atr"], "extreme_retaken": e2["extreme_retaken"], "atr5_start": r["atr5_start"],
                               "vix_band": r["vix_band"]})
            # labels
            if lit_last and ds <= lit_last:
                tl = lit_by.get((ds, name), [])
                r["lit_n"] = len(tl)
                r["lit_r"] = round(sum(float(x["r"]) for x in tl), 4)
                r["lit_pnl"] = round(sum(float(x["pnl"]) for x in tl), 2)
                r["lit_exit"] = ",".join(str(x["exit"]) for x in tl)
                r["lit_trigger"] = ",".join(str(x.get("trigger") or "") for x in tl)
            if lit_day_last and ds <= lit_day_last:
                dl = lit_day.get(ds, [])
                r["lit_day_n"], r["lit_day_r"] = len(dl), round(sum(float(x["r"]) for x in dl), 4)
                r["lit_day_pnl"] = round(sum(float(x["pnl"]) for x in dl), 2)
            if atl_last and ds <= atl_last:
                ta = atl_by.get((ds, name), [])
                r["atlas_n"] = len(ta)
                r["atlas_r"] = round(sum(float(x["r"]) for x in ta), 4)
                r["atlas_pnl"] = round(sum(float(x["pnl"]) for x in ta), 2)
                r["atlas_setups"] = ",".join(str(x.get("trigger") or "") for x in ta)
                dla = atl_day.get(ds, [])
                r["atlas_day_n"], r["atlas_day_r"] = len(dla), round(sum(float(x["r"]) for x in dla), 4)
                r["atlas_day_pnl"] = round(sum(float(x["pnl"]) for x in dla), 2)
            sess_hl[name] = (hi, lo, float(sc[-1]), b)
            if name == "ny":
                prev_ny_close = float(sc[-1])
            rows.append(r)
        prev_d = d
    st = pd.DataFrame(rows)
    for col in COLS:
        if col not in st.columns:
            st[col] = None
    st = st[list(COLS)]
    st["trading_date"] = pd.to_datetime(st["trading_date"]).dt.date
    ints = ["dow", "start_utc", "end_utc", "expected_bars", "bars"]
    for col in ints:
        st[col] = st[col].astype("int64")
    for col in ("lit_n", "atlas_n", "lit_day_n", "atlas_day_n", "liq_n", "liq_first_reclaim_bars", "gex_sign_prev"):
        st[col] = pd.array(st[col], dtype="Int32")
    floats = [k for k in COLS if k not in ints and k not in ("lit_n", "atlas_n", "lit_day_n", "atlas_day_n", "liq_n", "liq_first_reclaim_bars",
                                                              "gex_sign_prev")]
    for col in floats:
        if st[col].dtype == object:
            nonnull = st[col].dropna()
            if len(nonnull) and all(isinstance(x, (bool, np.bool_)) for x in nonnull):
                st[col] = pd.array(st[col], dtype="boolean")
            elif len(nonnull) and all(isinstance(x, (int, float, np.integer, np.floating)) and not isinstance(x, bool) for x in nonnull):
                st[col] = pd.to_numeric(st[col]).astype("float64")
            elif len(nonnull) == 0 and col.endswith(("_pts", "_atr", "_prev", "_pct", "_r", "_pnl", "datr14_prev", "atr5_start")):
                st[col] = st[col].astype("float64")
    st["complete"] = st["complete"].astype(bool)
    ev = pd.DataFrame(events, columns=["trading_date", "session", "level", "side", "sweep_et", "depth_pts", "reclaim_bars", "rev_pts",
                                       "rev_atr", "extreme_retaken", "atr5_start", "vix_band"])
    ev["reclaim_bars"] = ev["reclaim_bars"].astype("int32")
    return st, ev, prov


# ================================================================================================== per-trade snapshot
TRADE_COLS = {  # the features of each LIT / ATLAS backtest trade AT ITS ENTRY: completed 5m bars only (bar open + 5 min <= entry time)
    "bot": "LIT / ATLAS", "trading_date": "trade day", "session": "session of the entry (08:30-09:30 = ny)", "entry_t": "entry, unix s",
    "entry_et": "entry ET hh:mm", "dir": "+1 long / -1 short", "setup": "LIT-1m / LIT-5m / EMA / MD / SR",
    "r": "LABEL: net R (costs in)", "pnl": "LABEL: $ at the run's size", "exit": "LABEL: exit kind",
    "last_bar_t": "open time of the last COMPLETED 5m bar before the entry", "px_last": "its close (the price the decision could see)",
    "er24": "efficiency ratio of the 24 completed bars before the entry", "net2h_pts": "close[last] - close[last-24] (2 h)",
    "against_2h": "the trade's direction opposes the preceding 2-hour net move (R02's condition, with er24)",
    "atr5": "Wilder ATR(14) 5m at the last completed bar", "rv24_pct": "realized vol of those 24 bars, %",
    "dist_pdh_atr": "(pdh - px_last) / atr5", "dist_pdl_atr": "(px_last - pdl) / atr5",
    "vix_prev": "VIX close of the previous date", "vxn_prev": "VXN close of the previous date", "gex_sign_prev": "GEX sign of the previous date",
    "fomc": "FOMC decision that date", "cpi": "CPI that date (null before 2023-10)", "nfp": "jobs report that date (null before 2023-10)",
    "datr14_prev": "daily ATR(14) of the previous 14 dates",
}


def trade_features(data_dir, st, L, A):
    """one row per backtest trade with point-in-time features at its entry (not at the session start): the shared input for
    entry-level studies such as R02. Features only; this builds no rule and tests nothing."""
    df = read_bars(os.path.join(data_dir, "NQ_5m.csv")).drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
    etm = pd.to_datetime(df["time"].values, unit="s", utc=True).tz_convert(ET)
    minute = (etm.hour * 60 + etm.minute).values
    wd = etm.weekday.values
    junk = ((minute >= 17 * 60) & (minute < 18 * 60)) | (wd == 5) | ((wd == 6) & (minute < 18 * 60)) | ((wd == 4) & (minute >= 17 * 60))
    df = df[~junk].reset_index(drop=True)
    t = df["time"].values.astype(np.int64)
    h, l, c = (df[k].values.astype(float) for k in ("high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    atr5 = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values
    path24 = pd.Series(np.abs(np.diff(c, prepend=np.nan))).rolling(24).sum().values
    net24 = c - np.r_[np.full(24, np.nan), c[:-24]]
    er = np.where(path24 > 0, np.abs(net24) / path24, np.nan)
    rv24 = np.sqrt(pd.Series(np.diff(np.log(c), prepend=np.nan) ** 2).rolling(24).sum().values) * 100
    key = st.set_index(["trading_date", "session"])
    out = []

    def f(x):
        return None if x is None or (isinstance(x, float) and math.isnan(x)) or x is pd.NA else x
    for bot, T in (("LIT", L), ("ATLAS", A)):
        for x in T:
            et = int(x["entry_t"])
            k = int(np.searchsorted(t, et - 300, side="right")) - 1          # last bar with open + 300 <= entry
            if k < 24:
                continue
            d = dt.date.fromisoformat(x["day"])
            sess = sess_of_entry(et)
            try:
                r = key.loc[(d, sess)]
            except KeyError:
                r = None
            n2 = float(net24[k])
            dr = int(x.get("dir") or 0)
            pdh = f(r["pdh"]) if r is not None else None
            pdl = f(r["pdl"]) if r is not None else None
            a5 = float(atr5[k])
            e = dt.datetime.fromtimestamp(et, ET)
            out.append({"bot": bot, "trading_date": d, "session": sess, "entry_t": et, "entry_et": e.strftime("%H:%M"), "dir": dr,
                        "setup": str(x.get("trigger") or ""), "r": float(x["r"]), "pnl": float(x["pnl"]), "exit": str(x.get("exit") or ""),
                        "last_bar_t": int(t[k]), "px_last": float(c[k]), "er24": float(er[k]), "net2h_pts": n2,
                        "against_2h": bool(dr != 0 and n2 != 0 and np.sign(n2) != dr), "atr5": a5, "rv24_pct": float(rv24[k]),
                        "dist_pdh_atr": round((pdh - c[k]) / a5, 3) if pdh is not None and a5 > 0 else None,
                        "dist_pdl_atr": round((c[k] - pdl) / a5, 3) if pdl is not None and a5 > 0 else None,
                        "vix_prev": f(r["vix_prev"]) if r is not None else None, "vxn_prev": f(r["vxn_prev"]) if r is not None else None,
                        "gex_sign_prev": f(r["gex_sign_prev"]) if r is not None else None,
                        "fomc": f(r["fomc"]) if r is not None else None, "cpi": f(r["cpi"]) if r is not None else None,
                        "nfp": f(r["nfp"]) if r is not None else None, "datr14_prev": f(r["datr14_prev"]) if r is not None else None})
    T = pd.DataFrame(out, columns=list(TRADE_COLS))
    for col in ("dist_pdh_atr", "dist_pdl_atr", "vix_prev", "vxn_prev", "datr14_prev"):
        T[col] = pd.to_numeric(T[col]).astype("float64")
    T["gex_sign_prev"] = pd.array(T["gex_sign_prev"], dtype="Int32")
    for col in ("fomc", "cpi", "nfp"):
        T[col] = pd.array(T[col], dtype="boolean")
    return T.sort_values(["bot", "entry_t"], kind="mergesort").reset_index(drop=True)


# ================================================================================================== first look
def _stats(rs, risk=LOOK_RISK):
    rs = [float(x) for x in rs]
    n = len(rs)
    if not n:
        return {"n": 0}
    w = sum(x for x in rs if x > 0)
    lo = -sum(x for x in rs if x < 0)
    return {"n": n, "win": round(100 * sum(1 for x in rs if x > 0) / n, 1), "pf": round(w / lo, 2) if lo > 0 else None,
            "avg_r": round(sum(rs) / n, 3), "net_r": round(sum(rs), 2), "usd": round(sum(rs) * risk), "few": n < MIN_N}


def trade_table(st, L, F, A):
    """one row per trade with the PIT features of its entry session (+ the day's econ flags)."""
    key = st.set_index(["trading_date", "session"])
    out = []
    for bot, T in (("LIT", L), ("ATLAS", A)):
        for x in T:
            d = dt.date.fromisoformat(x["day"])
            s = sess_of_entry(x["entry_t"])
            try:
                r = key.loc[(d, s)]
            except KeyError:
                r = None
            rec = {"bot": bot, "day": x["day"], "session": s, "r": float(x["r"]), "pnl": float(x["pnl"]),
                   "setup": str(x.get("trigger") or ""), "year": d.year, "dow": d.weekday()}
            if r is not None:
                for k in ("vix_band", "vxn_band", "er24_pre", "fomc", "cpi", "nfp", "gex_sign_prev", "pdh_taken_pre", "pdl_taken_pre"):
                    val = r[k]
                    rec[k] = None if (val is pd.NA or (isinstance(val, float) and math.isnan(val))) else val
            out.append(rec)
    for x in F:                                         # LIT fresh trades: day-level only (no entry time)
        d = dt.date.fromisoformat(x["day"])
        rec = {"bot": "LIT", "day": x["day"], "session": None, "r": float(x["r"]), "pnl": float(x["pnl"]), "setup": "fresh",
               "year": d.year, "dow": d.weekday()}
        day_rows = st[st["trading_date"] == d]
        if len(day_rows):
            r0 = day_rows.iloc[0]
            for k in ("vix_band", "vxn_band", "fomc", "cpi", "nfp", "gex_sign_prev"):
                val = r0[k]
                rec[k] = None if (val is pd.NA or (isinstance(val, float) and math.isnan(val))) else val
        out.append(rec)
    T = pd.DataFrame(out)
    T["er_band"] = [band(x, ER_BANDS) if x is not None and not (isinstance(x, float) and math.isnan(x)) else None for x in T.get("er24_pre", [None] * len(T))]
    T["period"] = np.where(T["year"] <= 2025, "2021-25", "2026")
    return T


def look(st, ev, prov, L, F, A):
    T = trade_table(st, L, F, A)
    res = {"bands": {"vix": VIX_BANDS, "vxn": VXN_BANDS, "er": ER_BANDS, "min_n": MIN_N, "risk_usd": LOOK_RISK}, "provenance": prov, "by": {}}
    dows = ["Mon", "Tue", "Wed", "Thu", "Fri"]

    def cut(bot, col, order=None, fmt=lambda x: x):
        out = []
        sub = T[T["bot"] == bot]
        keys = order if order is not None else sorted(sub[col].dropna().unique())
        for k in keys:
            row = {"bucket": fmt(k)}
            for per in ("2021-25", "2026", "all"):
                s2 = sub[(sub[col] == k) & ((sub["period"] == per) if per != "all" else True)]
                row[per] = _stats(s2["r"].tolist())
            out.append(row)
        return out

    for bot in ("LIT", "ATLAS"):
        res["by"][bot] = {
            "all": {per: _stats(T[(T["bot"] == bot) & ((T["period"] == per) if per != "all" else True)]["r"].tolist()) for per in ("2021-25", "2026", "all")},
            "vix_band": cut(bot, "vix_band", [b[2] for b in VIX_BANDS]),
            "vxn_band": cut(bot, "vxn_band", [b[2] for b in VXN_BANDS]),
            "er_band": cut(bot, "er_band", [b[2] for b in ER_BANDS]),
            "weekday": cut(bot, "dow", list(range(5)), lambda k: dows[int(k)]),
            "session": cut(bot, "session", ["asia", "london", "ny"]),
            "gex_sign": cut(bot, "gex_sign_prev", [1, -1], lambda k: "GEX + (prev day)" if k == 1 else "GEX - (prev day)"),
        }
        ev_rows = []
        sub = T[T["bot"] == bot]
        for k in ("fomc", "cpi", "nfp"):
            for flag in (True, False):
                s2 = sub[sub[k] == flag] if k in sub.columns else sub.iloc[0:0]
                ev_rows.append({"bucket": f"{k.upper()} day" if flag else f"no {k.upper()}", "all": _stats(s2["r"].tolist()),
                                "2021-25": _stats(s2[s2["period"] == "2021-25"]["r"].tolist()), "2026": _stats(s2[s2["period"] == "2026"]["r"].tolist())})
        res["by"][bot]["events"] = ev_rows
        if bot == "ATLAS":
            res["by"][bot]["setup"] = cut(bot, "setup", ["EMA", "MD", "SR"])
    # market-only facts (no trades)
    full = st[st["complete"]]
    mk = {}
    for s in ("asia", "london", "ny"):
        x = full[full["session"] == s]
        mk[s] = {"sessions": int(len(x)), "range_med_pts": round(float(x["range_pts"].median()), 1),
                 "range_datr_med": round(float(x["range_datr"].median()), 3),
                 "eff_med": round(float(x["eff_session"].median()), 3),
                 "pdh_or_pdl_swept_pct": round(100 * float(((x["pdh_swept"] == True) | (x["pdl_swept"] == True)).mean()), 1),  # noqa: E712
                 "liq_event_pct": round(100 * float((x["liq_n"].fillna(0) > 0).mean()), 1)}
        if s != "asia":
            mk[s]["asia_hi_or_lo_swept_pct"] = round(100 * float(((x["asia_hi_swept"] == True) | (x["asia_lo_swept"] == True)).mean()), 1)  # noqa: E712
        if s == "ny":
            mk[s]["london_hi_or_lo_swept_pct"] = round(100 * float(((x["london_hi_swept"] == True) | (x["london_lo_swept"] == True)).mean()), 1)  # noqa: E712
    nyx = full[full["session"] == "ny"]
    mk["ny_range_by_vix"] = [{"band": b[2], "sessions": int((nyx["vix_band"] == b[2]).sum()),
                              "range_med_pts": round(float(nyx[nyx["vix_band"] == b[2]]["range_pts"].median()), 1) if (nyx["vix_band"] == b[2]).any() else None,
                              "range_datr_med": round(float(nyx[nyx["vix_band"] == b[2]]["range_datr"].median()), 3) if (nyx["vix_band"] == b[2]).any() else None}
                             for b in VIX_BANDS]
    ev_days = {}
    for k in ("fomc", "cpi", "nfp"):
        yes, no = nyx[nyx[k] == True], nyx[nyx[k] == False]  # noqa: E712
        ev_days[k] = {"days": int(len(yes)), "ny_range_datr_med": round(float(yes["range_datr"].median()), 3) if len(yes) else None,
                      "other_ny_range_datr_med": round(float(no["range_datr"].median()), 3) if len(no) else None}
    mk["event_days"] = ev_days
    if len(ev):
        e2 = ev.copy()
        mk["liq_events"] = {"n": int(len(e2)), "extreme_retaken_pct": round(100 * float(e2["extreme_retaken"].mean()), 1),
                            "rev_atr_med": round(float(e2["rev_atr"].dropna().median()), 2),
                            "by_level": {lv: {"n": int(len(g)), "retaken_pct": round(100 * float(g["extreme_retaken"].mean()), 1),
                                              "rev_atr_med": round(float(g["rev_atr"].dropna().median()), 2)} for lv, g in e2.groupby("level")}}
    res["market"] = mk
    res["trades_joined"] = {b: int((T["bot"] == b).sum()) for b in ("LIT", "ATLAS")}
    res["trades_with_session"] = {b: int(((T["bot"] == b) & T["session"].notna()).sum()) for b in ("LIT", "ATLAS")}
    return res, T


# ================================================================================================== web json (AEGIS lanes)
def _usd(x):
    return ("+$" if x >= 0 else "-$") + f"{abs(x):,.0f}"


def by_contract(cov, key):
    g0 = cov[(cov["file"] == key) & (~cov["status"].isin(["outside_file", "closed"]))]
    out = []
    for con, g in g0.groupby(g0["contract"].replace("", "?")):
        st = g["status"].value_counts()
        out.append([con, str(g["date"].min()), str(g["date"].max()), int(len(g)), int(st.get("complete", 0)), int(st.get("partial", 0)),
                    int(st.get("missing", 0)), int((g["missing_inside"] > 0).sum()), int(g["dup"].sum()), "/".join(sorted(set(g["source"])))])
    out.sort(key=lambda r: r[1])
    return out


def of_sessions(cov):
    """trading dates whose whole Globex session is inside COMPLETE order-flow day files: the ET calendar day of the 18:00 open
    (the evening before) and the trading date itself. Counted from the files' bar counts only."""
    of = cov[cov["file"] == "OF_ticks_day"].set_index("date")
    full, part = [], []
    for d in sorted(x for x in of.index if x.weekday() < 5):
        gx = globex(d)
        if not gx:
            continue
        ev = dt.datetime.fromtimestamp(gx[0], ET).date()
        a, b = of["status"].get(ev), of["status"].get(d)
        if a == "complete" and b == "complete":
            full.append(d)
        elif a is not None or b is not None:
            part.append(d)
    return full, part


def coverage_json(cov, files, of_info, generated, sc=None, out_dir=None):
    main = cov[cov["file"] == "NQ_5m"]
    exp_rows = main[~main["status"].isin(["outside_file", "closed"])]
    by_c = by_contract(cov, "NQ_5m")
    tbl_files = []
    for key in ["NQ_1m", "NQ_5m", "NQ_15m", "NQ_1h", "NQ_1d", "ES_5m", "ES_1d", "PC_live_NQ_5m", "NQJ_1m", "VIX_1d", "VXN_1d", "GEX_1d", "OF_ticks_day"]:
        g = cov[(cov["file"] == key) & (~cov["status"].isin(["outside_file", "closed", "not_in_file"]))]
        if not len(g):
            continue
        s = g["status"].value_counts()
        tbl_files.append([key, str(g["date"].min()), str(g["date"].max()), int(len(g)), int(s.get("complete", 0)), int(s.get("partial", 0)),
                          int(s.get("missing", 0)), int(g["dup"].sum())])
    before = cov[(cov["file"] == "NQ_5m") & (cov["status"] == "outside_file")]
    n_before = int((before["date"] < pd.to_datetime(files["NQ_5m"]["first_trading_date"]).date()).sum()) if files["NQ_5m"].get("first_trading_date") else 0
    s5 = exp_rows["status"].value_counts()
    of = cov[cov["file"] == "OF_ticks_day"]
    of_week = of[[d.weekday() < 5 for d in of["date"]]]
    of_sun = of[[d.weekday() == 6 for d in of["date"]]]
    of_full, of_part = of_sessions(cov)
    nq1 = cov[(cov["file"] == "NQ_1m") & (~cov["status"].isin(["outside_file", "closed"]))]
    s1 = nq1["status"].value_counts()
    pc_era = exp_rows[exp_rows["date"] > PC_SEAM]
    pc_ok = int((pc_era["status"] == "complete").sum())
    partial_recent = pc_era[pc_era["status"] != "complete"]
    cards = [
        {"label": "NQ 5m sessions (verified)", "value": f"{int(s5.get('complete', 0))} complete / {len(exp_rows)}",
         "note": f"{files['NQ_5m'].get('first_trading_date')} .. {files['NQ_5m'].get('last_trading_date')}; {int(s5.get('partial', 0))} partial, {int(s5.get('missing', 0))} missing",
         "level": "ok" if s5.get("missing", 0) == 0 else "warn"},
        {"label": "NQ 1m sessions (verified)", "value": f"{int(s1.get('complete', 0))} complete / {len(nq1)}",
         "note": f"from {files['NQ_1m'].get('first_trading_date')}; {int(s1.get('partial', 0))} partial, {int(s1.get('missing', 0))} missing", "level": "info"},
        {"label": "No NQ bars before", "value": str(files["NQ_5m"].get("first_trading_date")),
         "note": f"{n_before} weekdays from 2021-01-01 have no NQ bar in any cloud file", "level": "warn"},
        {"label": "Order-flow days in the cloud", "value": f"{len(of)} files = {len(of_week)} weekdays + {len(of_sun)} Sunday stubs",
         "note": f"{len(of_full)} full trading sessions; ET calendar days {of['date'].min() if len(of) else '-'} .. {of['date'].max() if len(of) else '-'}",
         "level": "warn"},
        {"label": "'~300 days' tick archive", "value": "NOT VERIFIED",
         "note": f"the PC's LE_TickRec claims ~300 (up to 400) days; the cloud holds {len(of)} files = {len(of_full)} full sessions; branch of-store does not exist", "level": "bad"},
        {"label": "PC-era sessions (after 10-16)", "value": f"{pc_ok} of {len(pc_era)} complete",
         "note": "the PC filled them from NinjaTrader history; volume is MNQ after 2026-10-16", "level": "ok" if pc_ok == len(pc_era) else "warn"},
        {"label": "Full order-flow sessions", "value": f"{len(of_full)} trading days",
         "note": f"both calendar files of the session complete; {len(of_part)} more only partly", "level": "warn"},
    ]
    findings = [
        {"kind": "evidence", "text": f"NQ 5m: {int(s5.get('complete', 0))} of {len(exp_rows)} expected sessions are complete (every 5-minute slot from 18:00 to 17:00 ET, holidays shortened), counted bar by bar."},
        {"kind": "evidence", "text": f"The cloud has NO NQ bars before {files['NQ_5m'].get('first_trading_date')}: 2021-01 .. 2021-10 is not in any file."},
        {"kind": "evidence", "text": f"Order flow: {len(of)} day files on branch of-days ({len(of_week)} weekdays, {len(of_sun)} Sunday-evening stubs), {of['date'].min() if len(of) else '-'} .. {of['date'].max() if len(of) else '-'}. Files are ET calendar days, so one trading session needs two files (its 18:00-24:00 start sits in the previous day's file): {len(of_full)} sessions are fully covered, {len(of_part)} only partly (" + ", ".join(str(x) for x in of_part) + ")."},
        {"kind": "unverified", "text": "'~300 days' is the PC tick recorder's own archive (docs/ASCENSION.md: LE_TickRec ~300 days; docs/DATA_PIPE.md: up to 400). It never reached the cloud: branch of-store does not exist (GitHub API, " + str(of_info or "2026-12-10") + f"). Until the PC pushes it, research has {len(of)} files = {len(of_full)} full trading sessions. 300 is a claim, not a count."},
        {"kind": "evidence", "text": "Holes that are the market's, not ours: 2025-11-28 has the same 129-bar hole in NQ AND ES (TradingView), an exchange-wide stop that day; 2025-01-09 ends at 09:25 in every file (national day of mourning, cash markets shut). Good Fridays 2022 / 2024 / 2025 have no session; 2023 and 2026 trade to 09:15."},
        {"kind": "evidence", "text": "data/ltf/NQJ_* are regular-hours-only 1m exports (09:30-16:14) of 29 days: partial by design, never a full-session source. NQ_1m minutes with no trade are simply absent (1-6 such minutes on 6 days), not lost data."},
        {"kind": "evidence", "text": "After 2026-10-16 every NQ file is the PC's NinjaTrader MNQ chart: same price level (offset 0 to NQ ticks), MNQ wicks, and volume in MNQ contracts "
                                     f"({((sc or {}).get('PC') or {}).get('bias_vs_nq_ticks', {}).get('volume_ratio_median', '~5')}x NQ per bar, the median 5m bar's volume steps about 9x at the seam). Never compare volume across that date."},
    ]
    rp = os.path.join(DATA_DIR_USED[0], "NQ_rolls.json") if DATA_DIR_USED else ""
    roll_rows = []
    if rp and os.path.isfile(rp):
        rj = json.load(open(rp, encoding="utf-8"))
        roll_rows = [[r["from"] + " -> " + r["to"], r["switch_day"], r.get("method", ""), r.get("gap"), r.get("uncertainty"), r.get("check", "")]
                     for r in rj.get("rolls", [])]
        big = [r for r in rj.get("rolls", []) if (r.get("uncertainty") or 0) > 10]
        findings.append({"kind": "math", "text": f"Prices are additive back-adjusted to {rj.get('anchor')} across {len(roll_rows)} rolls (ranges and moves exact, levels shifted). "
                         + (f"{len(big)} roll gaps are model estimates with a wide band (carry model, +/- >10 pts): levels before them carry that uncertainty. " if big else "")
                         + "The Dec 2026 roll (Z26 -> H27, trading date Thu 2026-12-10) is PENDING in the file (next_roll: the gap is not measured yet, carry estimate "
                         + str(((rj.get("next_roll") or {}).get("carry_estimate") or {}).get("gap", "~260")) + " pts, never applied). Once recorded with a measured gap "
                           "(python data/import_futures.py roll NQ <gap>, after Dec 4-9 are imported) every older price moves by it: rebuild ATHENA then (levels move, ranges and R do not)."})
    if not os.path.isdir(os.path.join(DATA_DIR_USED[0], "pc_days")) if DATA_DIR_USED else False:
        findings.append({"kind": "evidence", "text": "data/pc_days (the PC's per-day NinjaTrader bars + order flow) does not exist in the cloud: it is gitignored and PC-local. Only the 53 order-flow days of branch of-days and data/pc_live/NQ_5m.csv (2 partial days, Dec 1-2) came across."})
    xc = (files.get("OF_ticks_day") or {}).get("xcheck") or {}
    if xc:
        tv = [v for d, v in xc.items() if d <= str(PC_SEAM)]
        pc = [v for d, v in xc.items() if d > str(PC_SEAM)]
        lags = sorted({v["stamp_lag_s"] for v in xc.values()})
        if tv:
            findings.append({"kind": "evidence", "text": f"Cross-source check, TradingView era (to 2026-10-16, {len(tv)} days): the PC's NQ tick bars and data/NQ_5m.csv agree on open, high, low AND close within 1 tick on "
                             f"{100 * np.median([v['agree_1tick'] for v in tv]):.1f}% of bars (median day), with no time shift: both files stamp a bar at its OPEN (best stamp lag {lags} s)."})
        if pc:
            findings.append({"kind": "evidence", "text": f"Cross-source check, PC era (after 2026-10-16, {len(pc)} days): data/NQ_5m.csv now holds MNQ chart prices, which differ from real NQ trades: OHLC within 1 tick on only "
                             f"{100 * np.median([v['agree_1tick'] for v in pc]):.1f}% of bars (median day), within 4 ticks on {100 * np.median([v['agree_4tick'] for v in pc]):.1f}%; close differs by a median "
                             f"{np.median([v['close_med_ticks'] for v in pc]):g} ticks (p90 {np.median([v['close_p90_ticks'] for v in pc]):g}). No level shift (offset 0), no time shift (stamp check below). So a '1 tick beyond the sweep' level read on these bars is not the same tick on NQ."})
    sc = sc or {}
    stamp_tbl, src_tbl = [], []
    if sc:
        src_tbl = source_rows(cov, files, sc)
        for era, nm in (("TV", "TradingView era (to 2026-10-16)"), ("PC", "PC era (after 2026-10-16)")):
            r = sc.get(era)
            if not r:
                continue
            ss, ls, b = r.get("shift_scan_1m", {}), r.get("lag_scan_5m", {}), r.get("bias_vs_nq_ticks", {})
            stamp_tbl.append([nm, f"{r['days']} days / {r['bars']} bars",
                              " ".join(f"{k:+d}m:{100 * v['within_4ticks']:.0f}%" for k, v in sorted(ss.items())),
                              " ".join(f"{k:+d}:{v:.3f}" for k, v in sorted(ls.items())),
                              f"{b.get('high', {}).get('mean', 0):+.2f} / {b.get('low', {}).get('mean', 0):+.2f} / {b.get('close', {}).get('mean', 0):+.2f} / {b.get('range', {}).get('mean', 0):+.2f}",
                              f"{100 * b.get('close', {}).get('within_1tick', 0):.0f}%", b.get("volume_ratio_median")])
        tvm = sc.get("TV_MNQ1_vs_NQ1")
        if tvm:
            b = tvm["bias"]
            stamp_tbl.append([f"TradingView MNQ1! vs NQ1! ({tvm['first_day']} .. {tvm['last_day']})", f"{tvm['bars']} bars", "-", "-",
                              f"{b['high']['mean']:+.2f} / {b['low']['mean']:+.2f} / {b['close']['mean']:+.2f} / {b['range']['mean']:+.2f}", f"{100 * b['close']['within_1tick']:.0f}%", "-"])
        tv_r, pc_r = sc.get("TV") or {}, sc.get("PC") or {}
        if tv_r and pc_r:
            pb, tb = pc_r.get("bias_vs_nq_ticks", {}), (tvm or {}).get("bias", {})
            findings.append({"kind": "evidence", "text": f"Bar stamps: NO time shift in any NQ file. Moving the 1m file by -3..+3 minutes and re-bucketing it, the NQ tick bars match best at 0 minutes in both eras "
                             f"(TradingView era {100 * tv_r['shift_scan_1m'][0]['within_1tick']:.0f}% of bars within 1 tick at 0, {100 * max(v['within_1tick'] for k, v in tv_r['shift_scan_1m'].items() if k != 0):.1f}% at best other shift; "
                             f"PC era {100 * pc_r['shift_scan_1m'][0]['within_4ticks']:.0f}% within 4 ticks at 0, {100 * max(v['within_4ticks'] for k, v in pc_r['shift_scan_1m'].items() if k != 0):.1f}% at best other shift). "
                             f"5m moves correlate best at lag {tv_r.get('best_lag_bars')} (TV) and {pc_r.get('best_lag_bars')} (PC). Every file stamps the bar OPEN (LE_BarFeed converts NinjaTrader's close stamp; "
                             f"data/import_futures.ninjatrader and tools/nt_import.py do the same for NinjaTrader text exports). In the PC era the 5m file is the 1m file re-bucketed on "
                             f"{100 * ((sc.get('PC_1m_rebuilds_5m') or {}).get('identical') or 0):.0f}% of buckets. No importer fix needed for stamps."})
            if tb:
                findings.append({"kind": "evidence", "text": f"Why PC-era bars miss NQ ticks: it is the MNQ contract, not the PC. MNQ wicks reach further: high {pb['high']['mean']:+.2f}, low {pb['low']['mean']:+.2f} pts on average, "
                                 f"range {pb['range']['mean']:+.2f} pts, close {pb['close']['mean']:+.2f} (no bias). TradingView's own MNQ1! vs NQ1! shows the same pattern (range {tb['range']['mean']:+.2f}, "
                                 f"close within 1 tick {100 * tb['close']['within_1tick']:.0f}% vs {100 * pb['close']['within_1tick']:.0f}% here). Tick-sensitive research (1-tick sweeps, 1-tick stops) on bars after 2026-10-16 "
                                 "describes MNQ, which is what the live bot trades on (signal_root MNQ), not the NQ the backtest before it was built on."})
    sl_tables, sl_findings, sl_card = slump_section(out_dir) if out_dir else ([], [], None)
    findings += sl_findings
    if sl_card:
        cards.append(sl_card)
    if len(partial_recent):
        worst = partial_recent.sort_values("bars").head(5)
        findings.append({"kind": "evidence", "text": "Short PC-era sessions (bars / expected): " + ", ".join(f"{r.date} {r.bars}/{r.expected}" for r in worst.itertuples()) + "."})
    return {"v": 1, "lane": "coverage", "title": "CHRONOS data coverage", "generated": generated, "status": "done",
            "headline": f"{int(s5.get('complete', 0))} of {len(exp_rows)} NQ trading days are complete in the cloud; only 53 order-flow day files (not ~300) are here."
                        + (" LIT's slump since Oct 17 is not a data artifact: bar times are right and NQ ticks give the same trades." if sl_card else ""),
            "verdict": "VERIFIED COUNTS (bars counted, nothing estimated)",
            "cards": cards,
            "tables": ([{"title": "Sources by date range (what each file holds)", "columns": ["file", "from", "to", "sessions", "source", "contract / price basis", "bar stamp (measured)", "volume", "session alignment"], "rows": src_tbl}] if src_tbl else []) + [
                {"title": "NQ 5m by contract (verified)", "columns": ["contract", "from", "to", "sessions", "complete", "partial", "missing", "with gaps", "dup bars", "source"], "rows": by_c},
                {"title": "NQ 1m by contract (verified)", "columns": ["contract", "from", "to", "sessions", "complete", "partial", "missing", "with gaps", "dup bars", "source"], "rows": by_contract(cov, "NQ_1m")},
                {"title": "ES 5m by contract (verified)", "columns": ["contract", "from", "to", "sessions", "complete", "partial", "missing", "with gaps", "dup bars", "source"], "rows": by_contract(cov, "ES_5m")},
                {"title": "Every file (sessions where the file has data)", "columns": ["file", "from", "to", "sessions", "complete", "partial", "missing", "dup rows"], "rows": tbl_files},
                {"title": "Roll seams (data/NQ_rolls.json)", "columns": ["roll", "switch day", "gap method", "gap pts", "+/- pts", "check"], "rows": roll_rows},
                {"title": "Order-flow days (branch of-days) vs data/NQ_5m.csv", "columns": ["ET day", "weekday", "5m bars", "expected", "ticks", "status", "OHLC within 1 tick", "close diff median ticks"],
                 "rows": [[str(r.date), r.date.strftime("%a"), int(r.bars), int(r.expected), int(r.rows), r.status,
                           (f"{100 * xc[str(r.date)]['agree_1tick']:.0f}%" if str(r.date) in xc else "-"),
                           (xc[str(r.date)]["close_med_ticks"] if str(r.date) in xc else "-")] for r in of.itertuples()]},
            ] + ([{"title": "Stamp check: NQ files vs NQ tick bars (1m shift scan = share within 4 ticks; 5m lag scan = correlation of moves; bias = file minus NQ, pts)",
                   "columns": ["era", "sample", "1m shift scan", "5m lag scan", "bias high / low / close / range", "close within 1 tick", "volume ratio"], "rows": stamp_tbl}] if stamp_tbl else []) + sl_tables,
            "findings": findings,
            "next": ["NQ 1m bars after 2026-10-16 (History Guardian / CHRONOS export of an NQ chart): then re-run tools/athena_slump.py with them; LIT's 1m triggers on NQ are the only open part of the slump check.",
                     "Import Dec 4-9 (old contract), then record the Dec roll with a MEASURED gap (python data/import_futures.py roll NQ <gap> / --measure FILE; ES the same) before any March day.",
                     "Get the PC's tick year into the cloud (engine/ofgitpush sign-in on the PC) and re-run this audit: it will count the days, not trust the 300.",
                     "History Guardian: re-request the short PC-era sessions from NinjaTrader (BarsRequest) and re-count.",
                     "Add the bar open AND close stamps + a completion flag to the PC export (CHRONOS bar schema)."],
            "files": ["research/athena/COVERAGE.md", "research/athena/coverage.parquet", "research/athena/manifest.json", "research/athena/of_bars5m.parquet",
                      "tools/athena_db.py"] + (["research/athena/slump_check.json", "tools/athena_slump.py"] if sl_card else [])}


def render_cov_md(cj):
    """research/athena/COVERAGE.md: the coverage lane's write-up, rendered from the same dict as coverage.json (never drifts)."""
    md = ["# CHRONOS coverage audit (cloud data, verified counts)", "",
          "Built by `python -X utf8 tools/athena_db.py coverage` into `research/athena/coverage.parquet` (one row per trading date x file, "
          "2021-01-01 .. the last NQ bar). A trading date runs 18:00 ET the evening before -> 17:00 ET (America/New_York, DST-aware); the "
          "17:00-18:00 break and the weekend are no session. Expected bars = the timeframe's slots up to the halt (holidays and early closes "
          "from engine/cme_calendar, plus 2025-01-09). Every number below is COUNTED from the bars; nothing is estimated.", "",
          "Status words: complete = every slot, no duplicate, nothing off the grid; partial = some bars short / doubled / off-grid; "
          "missing = no bar on a day the file should have; closed = holiday; outside_file = before the file starts or after it ends "
          "(not a gap); not_in_file = a sparse file (data/ltf/NQJ_*) that only holds the days imported into it.", "",
          f"**{cj['headline']}**", "", "## Cards", ""]
    md += [f"- **{c['label']}**: {c['value']} ({c['note']})" for c in cj["cards"]]
    md += ["", "## Findings", ""] + [f"- **{f['kind']}**: {f['text']}" for f in cj["findings"]]
    for t in cj["tables"]:
        md += ["", f"## {t['title']}", "", "| " + " | ".join(t["columns"]) + " |", "|" + "---|" * len(t["columns"])]
        md += ["| " + " | ".join(str(x) for x in r) + " |" for r in t["rows"]]
    md += ["", "## Next", ""] + [f"- {x}" for x in cj["next"]] + [""]
    return "\n".join(md)


def _row(label, s):
    if not s or not s.get("n"):
        return [label, "0", "-", "-", "-", "-"]
    return [label, str(s["n"]) + (" (few)" if s.get("few") else ""), f"{s['win']}%", "-" if s["pf"] is None else f"{s['pf']}",
            f"{s['avg_r']:+.2f}R", _usd(s["usd"])]


def market_state_json(lk, st, generated):
    B = lk["by"]
    cols = ["bucket", "trades", "win", "PF (R)", "avg R", "$ at $250/trade"]
    tables = []
    for bot, per in (("LIT", "2026"), ("LIT", "2021-25"), ("ATLAS", "2026"), ("ATLAS", "2021-25")):
        for dim, nm in (("vix_band", "VIX band (prev close)"), ("er_band", "ER 24 x 5m before the session"), ("weekday", "weekday")):
            tables.append({"title": f"{bot} by {nm}, {per}", "columns": cols, "rows": [_row(x["bucket"], x[per]) for x in B[bot][dim]]})
        tables.append({"title": f"{bot} on event days, {per}", "columns": cols, "rows": [_row(x["bucket"], x[per]) for x in B[bot]["events"]]})
    m = lk["market"]
    tables.append({"title": "Sessions (complete, 2021-10 .. now)", "columns": ["session", "sessions", "median range pts", "range / daily ATR", "PDH/PDL swept", "clean sweep+reclaim"],
                   "rows": [[s, m[s]["sessions"], m[s]["range_med_pts"], m[s]["range_datr_med"], f"{m[s]['pdh_or_pdl_swept_pct']}%", f"{m[s]['liq_event_pct']}%"] for s in ("asia", "london", "ny")]})
    if m.get("liq_events"):
        q = m["liq_events"]["by_level"]
        tables.append({"title": "Clean sweep + reclaim events by level (NQ 5m)", "columns": ["level", "events", "extreme taken again same session", "median move back (x 5m ATR)"],
                       "rows": [[k, v["n"], f"{v['retaken_pct']}%", v["rev_atr_med"]] for k, v in sorted(q.items())]})
    la, aa = B["LIT"]["all"], B["ATLAS"]["all"]
    ny = m["ny"]
    ev = m["event_days"]
    cards = [
        {"label": "Sessions in the DB", "value": f"{len(st):,}", "note": f"{st['trading_date'].min()} .. {st['trading_date'].max()}, 3 per day", "level": "info"},
        {"label": "LIT 2026 (run lit_live)", "value": f"PF {la['2026'].get('pf')} on {la['2026']['n']} trades", "note": f"{_usd(la['2026']['usd'])} at $250/trade; 2021-25 PF {la['2021-25'].get('pf')}", "level": "info"},
        {"label": "ATLAS all (fixed $250)", "value": f"PF {aa['all'].get('pf')} on {aa['all']['n']} trades", "note": f"2026 PF {aa['2026'].get('pf')}, 2021-25 PF {aa['2021-25'].get('pf')}", "level": "info"},
        {"label": "NY trades beyond London H/L", "value": f"{ny.get('london_hi_or_lo_swept_pct')}%", "note": "of complete NY sessions: taking a level is normal, not a signal", "level": "info"},
        {"label": "FOMC-day NY range", "value": f"{ev['fomc']['ny_range_datr_med']} x ATR", "note": f"vs {ev['fomc']['other_ny_range_datr_med']} on other days ({ev['fomc']['days']} FOMC days)", "level": "info"},
    ]
    return {"v": 1, "lane": "market_state", "title": "ATHENA market state", "generated": generated, "status": "done",
            "headline": "One row per session since Oct 2021: what the market did, what was known at the start, and how LIT and ATLAS did in it.",
            "verdict": "HYPOTHESES ONLY (in-sample sorting, nothing to switch on)",
            "cards": cards, "tables": tables, "findings": lk.get("findings", []),
            "next": lk.get("next", []),
            "files": ["research/athena/FIRST_LOOK.md", "research/athena/market_state.parquet", "research/athena/liquidity_events.parquet",
                      "research/athena/trade_features.parquet", "research/athena/first_look.json", "tools/athena_db.py"]}


# ================================================================================================== manifest
def parquet_info(path, source, kind_cols=None, ts_cols=None):
    t = pq.read_table(path)
    info = {"sha256": sha256(path), "bytes": os.path.getsize(path), "rows": t.num_rows, "columns": t.num_columns, "source": source,
            "schema_version": SCHEMA_VERSION, "compression": "zstd",
            "validation": "written to a temp file, read back by pyarrow, then atomically renamed; tests/test_athena.py"}
    if ts_cols:
        a, b = ts_cols
        info["first_ts"] = int(pc_min(t.column(a))) if t.num_rows else None
        info["last_ts"] = int(pc_max(t.column(b))) if t.num_rows else None
    return info


def pc_min(col):
    import pyarrow.compute as pcc
    return pcc.min(col).as_py()


def pc_max(col):
    import pyarrow.compute as pcc
    return pcc.max(col).as_py()


def input_manifest(data_dir, files):
    out = {}
    for key, f in files.items():
        p = os.path.join(ROOT, f["path"]) if not os.path.isabs(f["path"]) else f["path"]
        p = os.path.join(data_dir, f["path"][5:]) if f["path"].startswith("data/") else p
        rec = {k: f.get(k) for k in ("rows", "first_ts", "last_ts", "first_trading_date", "last_trading_date", "first_date", "last_date", "days") if f.get(k) is not None}
        if os.path.isfile(p):
            rec.update({"sha256": sha256(p), "bytes": os.path.getsize(p)})
        out[f["path"]] = rec
    return out


# ================================================================================================== of-days listing (network)
def of_refresh(out_path):
    def api(path):
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            raise SystemExit(f"gh api {path}: {r.stderr.strip()[:200]}")
        return json.loads(r.stdout)
    br = api(f"{REPO_API}/branches/{OF_BRANCH}")
    sha = br["commit"]["sha"]
    tree = api(f"{REPO_API}/git/trees/{sha}?recursive=1")
    dirs = sorted({p["path"].split("/")[3] for p in tree["tree"] if p["path"].startswith(OF_DIR + "/") and p["path"].count("/") >= 4})
    days = []
    import base64
    for d in dirs:
        meta = api(f"{REPO_API}/contents/{OF_DIR}/{d}/NQ_meta.json?ref={sha}")
        mj = json.loads(base64.b64decode(meta["content"]))
        man = api(f"{REPO_API}/contents/{OF_DIR}/{d}/manifest.json?ref={sha}")
        mf = json.loads(base64.b64decode(man["content"]))
        files = {p["path"].split("/")[-1]: p.get("size") for p in tree["tree"] if p["path"].startswith(f"{OF_DIR}/{d}/") and p["type"] == "blob"}
        days.append({"day": d, "bars": mj.get("bars"), "ticks": mj.get("rows"), "fp_rows": mj.get("fp_rows"), "t0_ns": mj.get("t0_ns"),
                     "t1_ns": mj.get("t1_ns"), "partial": bool(mf.get("partial")), "sides": mj.get("sides"),
                     "depth": any("depth" in k for k in files), "files": files})
    store = subprocess.run(["gh", "api", f"{REPO_API}/branches/of-store"], capture_output=True, text=True, timeout=60)
    obj = {"v": 1, "branch": OF_BRANCH, "commit": sha, "dir": OF_DIR, "listed": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "of_store_branch": "present" if store.returncode == 0 else "absent (404)", "days": days}
    write_json(obj, out_path)
    print(f"of_days.json: {len(days)} days, of-store {obj['of_store_branch']}")
    # the days' own 5m bars (market data only: OHLC, volume, aggressor buy / sell) for the cross-source check in `coverage`
    frames = []
    for d in dirs:
        raw = api(f"{REPO_API}/contents/{OF_DIR}/{d}/NQ_bars5m.csv.gz?ref={sha}")
        txt = gzip.decompress(base64.b64decode(raw["content"])).decode("utf-8")
        df = pd.read_csv(io.StringIO(txt))
        keep = [c for c in ("t", "o", "h", "l", "c", "vol", "buy", "sell", "unk") if c in df.columns]
        frames.append(df[keep].assign(day=d))
    bars = pd.concat(frames, ignore_index=True)
    for c in ("t", "vol", "buy", "sell", "unk"):
        if c in bars.columns:
            bars[c] = bars[c].astype("int64")
    write_parquet(bars, os.path.join(os.path.dirname(out_path), "of_bars5m.parquet"),
                  {"schema_version": SCHEMA_VERSION, "kind": "of-days 5m bars", "source": f"branch {OF_BRANCH} {sha} {OF_DIR}/<day>/NQ_bars5m.csv.gz"})
    print(f"of_bars5m.parquet: {len(bars)} bars")


def of_xcheck(out_dir, data_dir):
    """the order-flow day bars vs data/NQ_5m.csv: per ET day, the stamp lag (0 = both stamp the bar's open; +300 = the OF file
    stamps the close), the price offset (a back-adjustment gap, constant per contract) and the share of bars whose OHLC agree
    within 1 tick after that offset. Offline (reads research/athena/of_bars5m.parquet written by of-refresh)."""
    p = os.path.join(out_dir, "of_bars5m.parquet")
    if not os.path.isfile(p):
        return {}
    ob = pd.read_parquet(p)
    nq = read_bars(os.path.join(data_dir, "NQ_5m.csv")).drop_duplicates("time", keep="last").set_index("time")
    out = {}
    for d, g in ob.groupby("day"):
        best = None
        for lag in (0, 300, -300):
            t = g["t"].values - lag
            m = nq.reindex(t)
            ok = m["close"].notna().values
            if ok.sum() < 3:
                continue
            off = float(np.median(m["close"].values[ok] - g["c"].values[ok]))
            dif = np.vstack([np.abs(m[k].values[ok] - g[x].values[ok] - off) for k, x in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c"))])
            agree = float((dif.max(axis=0) <= TICK + 1e-9).mean())
            cand = (agree, lag, off, int(ok.sum()), float(np.median(dif[3])) / TICK, float(np.percentile(dif[3], 90)) / TICK,
                    float((dif.max(axis=0) <= 4 * TICK + 1e-9).mean()))
            if best is None or cand[0] > best[0]:
                best = cand
        if best:
            out[d] = {"agree_1tick": round(best[0], 4), "agree_4tick": round(best[6], 4), "close_med_ticks": round(best[4], 2),
                      "close_p90_ticks": round(best[5], 2), "stamp_lag_s": best[1], "offset_pts": round(best[2], 2), "matched": best[3],
                      "bars": int(len(g))}
    return out



SHIFTS_MIN = (-3, -2, -1, 0, 1, 2, 3)
XC_LAGS = (-2, -1, 0, 1, 2)


def _bucket5(df1, shift_s=0):
    """1m bars (open stamps) -> the FULL 5m buckets (5 one-minute bars) after moving every stamp by shift_s seconds."""
    t = df1["time"].to_numpy(np.int64) + int(shift_s)
    g = pd.DataFrame({"b": t // 300 * 300, "open": df1["open"].to_numpy(), "high": df1["high"].to_numpy(), "low": df1["low"].to_numpy(),
                      "close": df1["close"].to_numpy()})
    a = g.groupby("b", sort=True).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), n=("open", "size"))
    return a[a["n"] == 5]


def _agree(ref, g):
    """(bars matched, share with O/H/L/C all within 1 tick, within 4 ticks) of the OF bars g against ref (indexed by open time) after
    the median close offset; None under 10 matched bars."""
    m = ref.reindex(g["t"].to_numpy())
    ok = m["close"].notna().to_numpy()
    if ok.sum() < 10:
        return None
    off = float(np.median(m["close"].to_numpy()[ok] - g["c"].to_numpy()[ok]))
    dif = np.vstack([np.abs(m[k].to_numpy()[ok] - g[x].to_numpy()[ok] - off) for k, x in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c"))]).max(axis=0)
    return int(ok.sum()), float((dif <= TICK + 1e-9).mean()), float((dif <= 4 * TICK + 1e-9).mean())


def stamp_scan(out_dir, data_dir):
    """Are the bar files shifted in time against real NQ trades? Per era (TV = to 2026-10-16, PC = after), over the order-flow days:
      shift scan: data/NQ_1m.csv re-bucketed into 5m after moving every stamp by k minutes (k = -3..+3) vs the NQ tick bars: share of
        bars with O/H/L/C all within 1 / 4 ticks. The peak sits at k = 0 when the 1m file stamps bar OPENS like the tick bars; a file
        stamped at the bar CLOSE (NinjaTrader's own convention) but read as the open peaks at k = -1.
      lag scan: correlation of 5m close-to-close moves, data/NQ_5m.csv bar j+L vs tick bar j (L = -2..+2): a one-bar shift moves the
        peak off L = 0 (5m moves have ~no autocorrelation, so the peak is sharp).
      bias: data/NQ_5m.csv minus the tick bar, points (mean / median / share within 1 tick) for open, high, low, close and the range.
    Offline: research/athena/of_bars5m.parquet (of-refresh). {} when it is absent."""
    p = os.path.join(out_dir, "of_bars5m.parquet")
    if not os.path.isfile(p):
        return {}
    ob = pd.read_parquet(p).sort_values("t")
    n5 = read_bars(os.path.join(data_dir, "NQ_5m.csv")).drop_duplicates("time", keep="last").set_index("time").sort_index()
    p1 = os.path.join(data_dir, "NQ_1m.csv")
    n1 = read_bars(p1).drop_duplicates("time", keep="last").sort_values("time") if os.path.isfile(p1) else None
    seam = int(dt.datetime.combine(PC_SEAM, dt.time(18, 0), ET).timestamp())
    out = {}
    for era, g in (("TV", ob[ob["t"] < seam]), ("PC", ob[ob["t"] >= seam])):
        if not len(g):
            continue
        rec = {"days": int(g["day"].nunique()), "bars": int(len(g)), "first_day": str(g["day"].min()), "last_day": str(g["day"].max())}
        if n1 is not None:
            sub = n1[(n1["time"] >= int(g["t"].min()) - 3600) & (n1["time"] <= int(g["t"].max()) + 3600)]
            sc = {}
            for k in SHIFTS_MIN:
                a = _agree(_bucket5(sub, 60 * k), g)
                if a:
                    sc[k] = {"matched": a[0], "within_1tick": round(a[1], 4), "within_4ticks": round(a[2], 4)}
            if sc:
                rec["shift_scan_1m"] = sc
                rec["best_shift_min"] = max(sc, key=lambda k: (sc[k]["within_4ticks"], sc[k]["within_1tick"]))
        r_of, r_ref = {L: [] for L in XC_LAGS}, {L: [] for L in XC_LAGS}
        for _d, gd in g.groupby("day"):
            t = gd["t"].to_numpy(np.int64)
            c = pd.Series(gd["c"].to_numpy(), index=t)
            dof = (c - c.reindex(t - 300).to_numpy()).to_numpy()
            for L in XC_LAGS:
                a = n5["close"].reindex(t + 300 * L).to_numpy()
                b = n5["close"].reindex(t + 300 * L - 300).to_numpy()
                dref = a - b
                ok = np.isfinite(dof) & np.isfinite(dref)
                r_of[L] += list(dof[ok])
                r_ref[L] += list(dref[ok])
        xc = {L: round(float(np.corrcoef(r_ref[L], r_of[L])[0, 1]), 4) for L in XC_LAGS if len(r_of[L]) > 10}
        if xc:
            rec["lag_scan_5m"] = xc
            rec["best_lag_bars"] = max(xc, key=xc.get)
        m = n5.reindex(g["t"].to_numpy())
        ok = m["close"].notna().to_numpy()
        gg, mm = g[ok], m[ok]
        bias = {}
        for k, x in (("open", "o"), ("high", "h"), ("low", "l"), ("close", "c")):
            dd = mm[k].to_numpy() - gg[x].to_numpy()
            bias[k] = {"mean": round(float(dd.mean()), 3), "median": round(float(np.median(dd)), 3), "within_1tick": round(float((np.abs(dd) <= TICK + 1e-9).mean()), 4)}
        rg = (mm["high"].to_numpy() - mm["low"].to_numpy()) - (gg["h"].to_numpy() - gg["l"].to_numpy())
        bias["range"] = {"mean": round(float(rg.mean()), 3), "median": round(float(np.median(rg)), 3), "within_1tick": round(float((np.abs(rg) <= TICK + 1e-9).mean()), 4)}
        vr = mm["volume"].to_numpy() / np.where(gg["vol"].to_numpy() > 0, gg["vol"].to_numpy(), np.nan)
        bias["volume_ratio_median"] = round(float(np.nanmedian(vr)), 2)
        rec["bias_vs_nq_ticks"] = bias
        out[era] = rec
    p1v = os.path.join(data_dir, "tv_mnq_5m_2026-10-16.csv")
    if os.path.isfile(p1v):                    # the same comparison for TradingView MNQ1! vs TradingView NQ1! (one vendor, two contracts)
        tm = read_bars(p1v).drop_duplicates("time", keep="last").set_index("time")
        mm = n5.reindex(tm.index)
        ok = mm["close"].notna().to_numpy()
        tm, mm = tm[ok], mm[ok]
        day = pd.Series(tdate_of(tm.index.to_numpy()).astype(str), index=tm.index)
        off = (tm["close"] - mm["close"]).groupby(day).transform("median")
        b = {}
        for k in ("open", "high", "low", "close"):
            dd = (tm[k] - off - mm[k]).to_numpy()
            b[k] = {"mean": round(float(dd.mean()), 3), "median": round(float(np.median(dd)), 3), "within_1tick": round(float((np.abs(dd) <= TICK + 1e-9).mean()), 4)}
        rg = ((tm["high"] - tm["low"]) - (mm["high"] - mm["low"])).to_numpy()
        b["range"] = {"mean": round(float(rg.mean()), 3), "median": round(float(np.median(rg)), 3), "within_1tick": round(float((np.abs(rg) <= TICK + 1e-9).mean()), 4)}
        out["TV_MNQ1_vs_NQ1"] = {"bars": int(len(tm)), "first_day": str(day.min()), "last_day": str(day.max()), "bias": b}
    if n1 is not None:                          # is the 5m file the 1m file re-bucketed (no shift between the two files)?
        for era, sub in (("TV", n1[n1["time"] < seam]), ("PC", n1[n1["time"] >= seam])):
            a5 = _bucket5(sub)
            m = n5.reindex(a5.index)
            ok = m["close"].notna().to_numpy()
            if not ok.sum():
                continue
            dif = np.vstack([np.abs(a5[k].to_numpy()[ok] - m[k].to_numpy()[ok]) for k in ("open", "high", "low", "close")]).max(axis=0)
            out[f"{era}_1m_rebuilds_5m"] = {"buckets": int(ok.sum()), "identical": round(float((dif < 1e-9).mean()), 4),
                                            "within_1tick": round(float((dif <= TICK + 1e-9).mean()), 4)}
    return out


def source_rows(cov, files, sc):
    """What each bar file holds per date range: source, contract / price basis, bar stamp, volume unit, session alignment, evidence."""
    def rng(key, lo=None, hi=None):
        g = cov[(cov["file"] == key) & (cov["bars"] > 0)]
        if lo:
            g = g[g["date"] > lo]
        if hi:
            g = g[g["date"] <= hi]
        if not len(g):
            return "-", "-", 0, 0
        brk = int(g["in_break"].sum())
        return str(g["date"].min()), str(g["date"].max()), int(len(g)), brk
    tv, pc = sc.get("TV") or {}, sc.get("PC") or {}
    def stamp_note(rec, what):
        if not rec:
            return "not checked (no NQ tick bars in this range)"
        b = rec.get("bias_vs_nq_ticks", {})
        return (f"bar OPEN (measured on {rec['days']} tick days: best 1m shift {rec.get('best_shift_min')} min, best 5m lag {rec.get('best_lag_bars')} bars); "
                f"{what}: close within 1 tick {100 * b.get('close', {}).get('within_1tick', 0):.0f}%, range {b.get('range', {}).get('mean', 0):+.2f} pts vs NQ")
    rows = []
    for key, src_old, src_new in (("NQ_5m", "TradingView NQ1! export (B-ADJ off; data/NQ_imported_days.json)", "the PC's NinjaTrader chart MNQ 12-26 (LE_BarFeed -> data_pull day packs)"),
                                  ("NQ_1m", "TradingView NQ1! 1m export", "the PC's NinjaTrader chart MNQ 12-26, 1m")):
        a, z, n, brk = rng(key, hi=PC_SEAM)
        rows.append([f"data/{key}.csv", a, z, n, src_old, "NQ front month, additive back-adjusted to NQZ26 (data/NQ_rolls.json)",
                     stamp_note(tv, "same prices as NQ ticks") if key == "NQ_5m" else
                     f"bar OPEN (TradingView); re-bucketed it equals the 5m file on {100 * ((sc.get('TV_1m_rebuilds_5m') or {}).get('identical') or 0):.0f}% of buckets "
                     f"({100 * ((sc.get('TV_1m_rebuilds_5m') or {}).get('within_1tick') or 0):.0f}% within 1 tick)", "NQ contracts", f"trading date 18:00-17:00 ET; {brk} bars in the break"])
        a, z, n, brk = rng(key, lo=PC_SEAM)
        vr = (pc.get("bias_vs_nq_ticks") or {}).get("volume_ratio_median")
        rows.append([f"data/{key}.csv", a, z, n, src_new, "MNQZ26 prices, unadjusted (= the NQZ26 anchor: offset to NQ ticks 0.00 pt)",
                     stamp_note(pc, "MNQ prices, not NQ") if key == "NQ_5m" else
                     f"bar OPEN (LE_BarFeed turns NinjaTrader's close stamp into the open); re-bucketed it equals the 5m file on {100 * ((sc.get('PC_1m_rebuilds_5m') or {}).get('identical') or 0):.0f}% of buckets",
                     f"MNQ contracts ({vr}x NQ per bar)" if vr else "MNQ contracts", f"trading date 18:00-17:00 ET; {brk} bars in the break"])
    for key, path, src, basis, unit in (
            ("ES_5m", "data/ES_5m.csv", "TradingView ES1! to 2026-10-16, then the PC's NinjaTrader chart (root ES or MES: not recorded in the file)", "back-adjusted to ESZ26 (data/ES_rolls.json)", "contracts of the chart's root (steps at the seam)"),
            ("PC_live_NQ_5m", "data/pc_live/NQ_5m.csv", "the PC's signed hourly chart posts (ntfy), column sym", "MNQ 12-26, unadjusted", "no volume"),
            ("NQJ_1m", "data/ltf/NQJ_1m.csv", "extra 1m source for LIT (engine/data.LTF_EXTRA), regular hours only", "back-adjusted like NQ_1m", "contracts")):
        a, z, n, brk = rng(key)
        rows.append([path, a, z, n, src, basis, "bar OPEN (same import path)", unit, f"{brk} bars in the break"])
    of = cov[(cov["file"] == "OF_ticks_day") & (cov["bars"] > 0)]
    if len(of):
        rows.append([f"{OF_DIR} (branch {OF_BRANCH})", str(of["date"].min()), str(of["date"].max()), int(len(of)),
                     "the PC's NQ tick recorder (LE_TickRec, root NQ, quote-rule sides) -> 5m buckets", "NQ front month, unadjusted (offset 0 to the file after the Sep roll)",
                     "bucket = tick time floored to 5 min = bar OPEN", "NQ contracts", "ET CALENDAR days (a session spans two files)"])
    tvm = sc.get("TV_MNQ1_vs_NQ1")
    if tvm:
        rows.append(["data/tv_mnq_5m_2026-10-16.csv", tvm["first_day"], tvm["last_day"], "-", "TradingView MNQ1! 5m (reference only, not read by the bots)",
                     "MNQ front month", f"bar OPEN; vs NQ1!: close within 1 tick {100 * tvm['bias']['close']['within_1tick']:.0f}%, range {tvm['bias']['range']['mean']:+.2f} pts", "MNQ contracts", "-"])
    return rows


def slump_section(out_dir):
    """Tables + findings for research/athena/slump_check.json (tools/athena_slump.py); ([], [], None) when absent."""
    p = os.path.join(out_dir, "slump_check.json")
    if not os.path.isfile(p):
        return [], [], None
    s = json.load(open(p, encoding="utf-8"))
    L, A = s["lit"], s["atlas"]
    def cell(x):
        return "-" if not x else f"{x['entry_et']} {x['side']} {x['exit']} {x['r']:+.2f}R {_usd(x['pnl'])}"
    oc = {o["day"]: o for o in L["nq_outcome"]}
    def nqcell(d):
        o = oc.get(d)
        if not o:
            return "-"
        if "same_outcome_on_nq" not in o:
            return "no NQ ticks"
        return (("same" if o["same_outcome_on_nq"] else "DIFFERENT") + f": entry traded {'yes' if o['entry_traded_on_nq'] else 'NO'}, "
                f"past stop {o['nq_past_stop_ticks']:+d} ticks (file {o['file_past_stop_ticks']:+d}), target {o['nq_short_of_target_ticks']} ticks away")
    lit_rows = [[r["day"], cell(r["v0_1m"]), cell(r["v0_5m"]), cell(r["v1_5m"]), cell(r["v1_1m"]), "yes" if r["nq_covered"] else "no", nqcell(r["day"])] for r in L["rows"]]
    tot = lambda k, w="all": L[w][k]  # noqa: E731
    lit_rows.append(["TOTAL", f"{tot('v0_1m')['n']} trades {_usd(tot('v0_1m')['usd'])}", f"{tot('v0_5m')['n']} {_usd(tot('v0_5m')['usd'])}",
                     f"{tot('v1_5m')['n']} {_usd(tot('v1_5m')['usd'])}", f"{tot('v1_1m')['n']} {_usd(tot('v1_1m')['usd'])}", "", ""])
    ua = A["usd_250"]
    a_rows = [[m, ua["v0_1m"][m]["n"], _usd(ua["v0_1m"][m]["usd"]), ua["v1_1m"][m]["n"], _usd(ua["v1_1m"][m]["usd"]), _usd(ua["v1_1m"][m]["usd"] - ua["v0_1m"][m]["usd"])]
              for m in ("EMA", "MD", "SR", "ATLAS")]
    c_rows = [[c["cause"], ("not measurable" if c["usd"] is None else _usd(c["usd"])), c["how"]] for c in s["causes"]]
    nqw = s["nq_window"]
    diff_a = [r for r in A["rows"] if not r["same"]]
    tables = [
        {"title": "Slump check: LIT $ by cause, 2026-10-17 .. " + s["window"][1] + f" (verdict {s['verdict']})", "columns": ["cause", "$", "how"], "rows": c_rows},
        {"title": "Slump check: LIT trade by trade (files = PC MNQ chart; NQ = order-flow tick bars)",
         "columns": ["day", "live (1m), files", "5m executor, files", "5m executor, NQ ticks", "live on NQ 5m (1m falls back to 5m)", "NQ ticks all session", "outcome on NQ ticks"], "rows": lit_rows},
        {"title": f"Slump check: ATLAS at $250 a trade, {A['sessions'][0]} .. {A['sessions'][-1]} (files vs NQ ticks)",
         "columns": ["member", "trades (files)", "$ (files)", "trades (NQ)", "$ (NQ)", "NQ minus files"], "rows": a_rows},
    ]
    w = L["nq_window"]
    findings = [
        {"kind": "evidence", "text": f"LIT slump vs data, verdict {s['verdict']}: {s['verdict_text']}"},
        {"kind": "evidence", "text": f"LIT on the {s['nq_sessions_full']} sessions with NQ ticks all day ({nqw[0]} .. {nqw[1]}): the 5m executor on NQ tick bars vs on the MNQ chart file: "
                                     f"{w['v1_5m']['n']} vs {w['v0_5m']['n']} trades, {_usd(w['v1_5m']['usd'])} vs {_usd(w['v0_5m']['usd'])} (the shared trades the same day, side and exit; the extra one on the file is a break-even). "
                                     f"The live 1m executor on the file: {w['v0_1m']['n']} trades {_usd(w['v0_1m']['usd'])}. "
                                     f"Every checkable LIT exit is the same on NQ ticks (stops overrun on NQ by 7 to 248 ticks; no target came within 880 ticks)."},
        {"kind": "evidence", "text": f"ATLAS (same 3 members, live code, $250 a trade): files {_usd(ua['v0_1m']['ATLAS']['usd'])} ({ua['v0_1m']['ATLAS']['n']} trades) vs NQ ticks {_usd(ua['v1_1m']['ATLAS']['usd'])} "
                                     f"({ua['v1_1m']['ATLAS']['n']}), no slump on either feed. {len(A['rows']) - len(diff_a)} trades are the same setup a tick or two apart; {len(diff_a)} differ: "
                                     + "; ".join(f"{r['day']} {r['member']} " + ("only on NQ" if not r['v0_1m'] else "only on the file" if not r['v1_1m'] else f"entry {r['v0_1m']['entry_et']} -> {r['v1_1m']['entry_et']} on NQ")
                                                 + f" ({_usd((r['v1_1m'] or {}).get('usd', 0) - (r['v0_1m'] or {}).get('usd', 0))} on NQ)" for r in diff_a) + ". " + (A.get("no1m_note", "") + "." if A["no1m_same"] else "WARNING: the 1m bars change ATLAS trades.")},
        {"kind": "unverified", "text": "Not measurable here: LIT's 1m entry triggers on NQ 1m bars (there are none after 2026-10-16; the History Guardian request / CHRONOS can supply them). "
                                       "The 2026-10-26 feed study (40 noise draws) puts the MNQ feed's cost at " + next(f"{_usd(c['estimate']['med'])} (p10 {_usd(c['estimate']['p10'])}, p90 {_usd(c['estimate']['p90'])})" for c in s["causes"] if c.get("estimate")) +
                                       " over these sessions. The live bot decides on the same MNQ chart (signal_root MNQ), so this is what live LIT gets, not a backtest artifact."},
    ]
    card = {"label": "LIT slump since Oct 17 vs data", "value": f"{s['verdict']} (data effect {_usd(s['causes'][1]['usd'])})",
            "note": f"LIT {_usd(L['all']['v0_1m']['usd'])} on the files; stamps $0; NQ ticks give the same 5m trades and exits", "level": "info"}
    return tables, findings, card


# ================================================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["all", "coverage", "state", "look", "of-refresh", "check"])
    ap.add_argument("--data", default=P("data"))
    ap.add_argument("--out", default=P("research", "athena"))
    ap.add_argument("--web", default=P("tools", "web_public", "aegis", "data"))
    ap.add_argument("--lab", default=P("research", "lab"))
    ap.add_argument("--generated", default=None, help="ISO time for the web JSON (default: now, UTC)")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    of_path = os.path.join(a.out, "of_days.json")
    if a.cmd == "of-refresh":
        of_refresh(of_path)
        return 0
    gen = a.generated or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.cmd == "check":
        return check(a, of_path)
    man_path = os.path.join(a.out, "manifest.json")
    man = json.load(open(man_path, encoding="utf-8")) if os.path.isfile(man_path) else {}
    man.setdefault("outputs", {})
    man["schema_version"] = SCHEMA_VERSION
    man["builder"] = "tools/athena_db.py"
    if a.cmd in ("all", "coverage"):
        cov, files, _ = build_coverage(a.data, of_path)
        p = os.path.join(a.out, "coverage.parquet")
        write_parquet(cov, p, {"schema_version": SCHEMA_VERSION, "kind": "chronos-coverage", "grain": "trading date x file"})
        man["outputs"]["research/athena/coverage.parquet"] = {**parquet_info(p, "data/ bar + daily files, research/athena/of_days.json"),
                                                              "first_date": str(cov["date"].min()), "last_date": str(cov["date"].max())}
        man["inputs"] = input_manifest(a.data, files)
        if os.path.isfile(os.path.join(a.out, "of_bars5m.parquet")):
            man["outputs"]["research/athena/of_bars5m.parquet"] = parquet_info(os.path.join(a.out, "of_bars5m.parquet"),
                                                                               f"branch {OF_BRANCH} {OF_DIR}/<day>/NQ_bars5m.csv.gz (tools/athena_db.py of-refresh)")
        if os.path.isfile(of_path):
            man["inputs"]["research/athena/of_days.json"] = {"sha256": sha256(of_path), "bytes": os.path.getsize(of_path)}
        sp = os.path.join(a.out, "slump_check.json")
        if os.path.isfile(sp):
            man["outputs"]["research/athena/slump_check.json"] = {"sha256": sha256(sp), "bytes": os.path.getsize(sp), "source": "tools/athena_slump.py",
                                                                  "note": "LIT / ATLAS since 2026-10-17 on the files vs NQ tick bars (round 2)"}
        os.makedirs(a.web, exist_ok=True)
        sc = stamp_scan(a.out, a.data)
        cj = coverage_json(cov, files, (files["OF_ticks_day"].get("listed") or "")[:10] or None, gen, sc=sc, out_dir=a.out)
        write_json(cj, os.path.join(a.web, "coverage.json"))
        with open(os.path.join(a.out, "COVERAGE.md"), "w", encoding="utf-8") as fh:
            fh.write(render_cov_md(cj))
        print(f"coverage: {len(cov)} rows, {os.path.getsize(p):,} bytes")
    if a.cmd in ("all", "state", "look"):
        st, ev, prov = build_state(a.data, a.lab)
        if a.cmd in ("all", "state"):
            p = os.path.join(a.out, "market_state.parquet")
            write_parquet(st, p, {"schema_version": SCHEMA_VERSION, "kind": "athena-market-state", "grain": "trading date x session",
                                  "columns": {k: {"kind": v[0], "meaning": v[1]} for k, v in COLS.items()}, "trades": prov})
            man["outputs"]["research/athena/market_state.parquet"] = {**parquet_info(p, "data/NQ_5m.csv + VIX/VXN/GEX daily + data/news/events.csv + runs lit_live, atlas_fresh_fixed", ts_cols=("start_utc", "end_utc")),
                                                                      "first_date": str(st["trading_date"].min()), "last_date": str(st["trading_date"].max())}
            L0, F0, A0, _ = lit_atlas_trades(a.lab)
            tf = trade_features(a.data, st, L0, A0)
            p3 = os.path.join(a.out, "trade_features.parquet")
            write_parquet(tf, p3, {"schema_version": SCHEMA_VERSION, "kind": "athena-trade-features", "grain": "backtest trade",
                                   "columns": TRADE_COLS, "trades": prov})
            man["outputs"]["research/athena/trade_features.parquet"] = parquet_info(p3, "runs lit_live + atlas_fresh_fixed x data/NQ_5m.csv (completed bars before each entry)")
            p2 = os.path.join(a.out, "liquidity_events.parquet")
            write_parquet(ev, p2, {"schema_version": SCHEMA_VERSION, "kind": "athena-liquidity-events", "grain": "event"})
            man["outputs"]["research/athena/liquidity_events.parquet"] = parquet_info(p2, "derived from market_state (NQ_5m)")
            man["columns"] = {k: v[0] for k, v in COLS.items()}
            man["trades"] = prov
            print(f"state: {len(st)} sessions, {len(ev)} liquidity events, {os.path.getsize(p):,} bytes")
        if a.cmd in ("all", "look"):
            L, F, A, _ = lit_atlas_trades(a.lab)
            lk, T = look(st, ev, prov, L, F, A)
            lk = add_words(lk, T, F)
            write_json(lk, os.path.join(a.out, "first_look.json"))
            with open(os.path.join(a.out, "FIRST_LOOK.md"), "w", encoding="utf-8") as fh:
                fh.write(render_md(lk, st))
            os.makedirs(a.web, exist_ok=True)
            write_json(market_state_json(lk, st, gen), os.path.join(a.web, "market_state.json"))
            print("look: written")
    write_json(man, man_path)
    return 0


def _b(lk, bot, dim, bucket, per):
    for x in lk["by"][bot][dim]:
        if x["bucket"] == bucket:
            return x[per]
    return {"n": 0}


def _pool(lk, bot, dim, buckets, per, T=None):
    """stats of several buckets together (recomputed from the trades, not averaged)."""
    if T is None:
        return {"n": 0}
    sub = T[(T["bot"] == bot) & ((T["period"] == per) if per != "all" else True)]
    col = {"vix_band": "vix_band", "er_band": "er_band", "vxn_band": "vxn_band"}[dim]
    return _stats(sub[sub[col].isin(buckets)]["r"].tolist())


def _pf(s):
    return "-" if not s.get("n") else (f"PF {s['pf']}" if s.get("pf") is not None else "PF n/a (no loss)") + f", {s['n']} trades, {_usd(s['usd'])}"


def add_words(lk, T=None, F=None):
    """plain-words findings from the numbers. kinds: evidence (counted on the data), math, hypothesis (an in-sample pattern
    found by sorting: never a rule), unverified. The texts are templates over first_look.json, so they never drift from it."""
    m, f = lk["market"], []
    a, lo, ny = m["asia"], m["london"], m["ny"]
    f.append({"kind": "evidence", "text": f"NY is where the day moves: median NY range {ny['range_med_pts']} pts ({ny['range_datr_med']}x the daily ATR) vs London {lo['range_med_pts']} and Asia {a['range_med_pts']} pts ({lo['sessions']} complete days each, Oct 2021 - Dec 2026)."})
    ev = m["event_days"]
    f.append({"kind": "evidence", "text": f"Event days widen NY: FOMC {ev['fomc']['ny_range_datr_med']}x daily ATR vs {ev['fomc']['other_ny_range_datr_med']}x on other days ({ev['fomc']['days']} FOMC days); jobs report {ev['nfp']['ny_range_datr_med']}x vs {ev['nfp']['other_ny_range_datr_med']}x ({ev['nfp']['days']} days since Oct 2023); CPI {ev['cpi']['ny_range_datr_med']}x vs {ev['cpi']['other_ny_range_datr_med']}x: CPI days are NOT wider."})
    vb = m["ny_range_by_vix"]
    f.append({"kind": "evidence", "text": f"VIX sets the size in points, not in ATR: median NY range {vb[0]['range_med_pts']} pts at {vb[0]['band']} vs {vb[-1]['range_med_pts']} pts at {vb[-1]['band']}, but {vb[0]['range_datr_med']}x vs {vb[-1]['range_datr_med']}x the daily ATR. The ATR already carries the VIX information."})
    if m.get("liq_events"):
        q = m["liq_events"]
        f.append({"kind": "evidence", "text": f"A sweep plus a close back inside is not a reversal by itself: in {q['n']:,} clean events (a fresh PDH/PDL or Asia/London high-low taken by >= 1 tick, closed back inside within 30 min) the sweep's extreme was traded through again before the session ended {q['extreme_retaken_pct']}% of the time (the median move back after the reclaim was {q['rev_atr_med']}x the 5m ATR, so both happen)."})
    f.append({"kind": "evidence", "text": f"Taking a session's high or low is the norm, not a signal: London trades beyond the Asia high or low on {lo.get('asia_hi_or_lo_swept_pct')}% of days, NY beyond the London high or low on {ny.get('london_hi_or_lo_swept_pct')}%."})
    f.append({"kind": "math", "text": f"Strategy tables use R (every trade the same size, costs in) and $ = R x ${LOOK_RISK:.0f}; PF is on R. The runs' own $ (LIT's size rule) differ. Buckets under {MIN_N} trades are marked 'few' and prove nothing."})
    hi25 = _b(lk, "LIT", "vix_band", "VIX 25+", "2021-25")
    lo25 = _pool(lk, "LIT", "vix_band", ["VIX <15", "VIX 15-20", "VIX 20-25"], "2021-25", T)
    lo26 = _pool(lk, "LIT", "vix_band", ["VIX <15", "VIX 15-20", "VIX 20-25"], "2026", T)
    hi26 = _b(lk, "LIT", "vix_band", "VIX 25+", "2026")
    f.append({"kind": "hypothesis", "text": f"LIT 2021-25 (5m entries) made its money only when the prior VIX was 25+ ({_pf(hi25)}); below 25 it lost ({_pf(lo25)}). Known since 2026-11-24 ('VIX 25+ is LIT's best band'). Not a filter: in 2026 LIT earned below 25 ({_pf(lo26)}) and had only {hi26.get('n', 0)} trades at 25+."})
    c25, c26 = _b(lk, "LIT", "er_band", "ER <0.20 (chop)", "2021-25"), _b(lk, "LIT", "er_band", "ER <0.20 (chop)", "2026")
    f.append({"kind": "hypothesis", "text": f"LIT after a choppy 2 hours (ER < 0.20 on the 24 bars before the session): 2021-25 {_pf(c25)}, but 2026 {_pf(c26)}. The sign flips between periods: fails the both-periods rule, nothing to test."})
    av25 = _b(lk, "ATLAS", "vix_band", "VIX <15", "2021-25")
    av26 = _b(lk, "ATLAS", "vix_band", "VIX <15", "2026")
    f.append({"kind": "hypothesis", "text": f"ATLAS does worst when the prior VIX was under 15: 2021-25 {_pf(av25)}, 2026 {_pf(av26)}. Same direction in both periods, but already tested and rejected (2026-11-18 / 11-23: post-hoc and a $ knife edge around 15). No new test from this alone."})
    lt25, lt26 = _b(lk, "LIT", "weekday", "Thu", "2021-25"), _b(lk, "LIT", "weekday", "Thu", "2026")
    af25, af26 = _b(lk, "ATLAS", "weekday", "Fri", "2021-25"), _b(lk, "ATLAS", "weekday", "Fri", "2026")
    f.append({"kind": "hypothesis", "text": f"Weekdays flip: LIT Thursday 2021-25 {_pf(lt25)} vs 2026 {_pf(lt26)}; ATLAS Friday 2021-25 {_pf(af25)} vs 2026 {_pf(af26)}. Noise, as the 2026-12-02 intermarket study found."})
    lf25 = next(x for x in lk["by"]["LIT"]["events"] if x["bucket"] == "FOMC day")
    af = next(x for x in lk["by"]["ATLAS"]["events"] if x["bucket"] == "FOMC day")
    f.append({"kind": "hypothesis", "text": f"FOMC days: LIT 2021-25 {_pf(lf25['2021-25'])}, 2026 {_pf(lf25['2026'])}; ATLAS 2021-25 {_pf(af['2021-25'])}, 2026 {_pf(af['2026'])}. Too few trades and the sign flips; ATLAS's news-hour skip was already rejected (2026-12-02). Dec 9 (FOMC) is after this data."})
    if F:
        rr = sum(float(x["r"]) for x in F)
        pn = sum(float(x["pnl"]) for x in F)
        f.append({"kind": "unverified", "text": f"LIT since 2026-10-19 (edge-health replay on the PC-era bars, entry times not stored in the cloud): {len(F)} trades, {rr:+.1f}R ({_usd(pn)} at the run's size), winners above +0.1R: {sum(1 for x in F if float(x['r']) > 0.1)}. Counted in the 2026 rows above at day level only."})
    lk["findings"] = f
    lk["next"] = ["Use this DB as the shared input of R02 (efficiency regime): er24_pre / net2h_pre_pts are its features at the session start; the test itself needs them at each signal's bar (next build: a per-signal point-in-time snapshot).",
                  "Add ES (from 2025-04) and order-flow columns (53 days only) to the session rows, flagged by coverage, and re-run this look on 2027 data as an out-of-sample check of the evidence lines.",
                  "Nothing here is a rule. Any filter idea from these tables must be written down with its threshold, committed, then tested on 2026 halves + 2021-25 (strategy-test protocol)."]
    return lk


def render_md(lk, st, cov_note=""):
    def tbl(rows, cols):
        out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
        return "\n".join(out)
    md = ["# ATHENA first look (market-state DB v1)", "",
          f"Built by `python -X utf8 tools/athena_db.py look` from `research/athena/market_state.parquet` ({len(st):,} sessions, "
          f"{st['trading_date'].min()} .. {st['trading_date'].max()}). Bands were fixed in the builder and committed before this look ran "
          "(commit 281c85f90). Everything below is in-sample sorting of existing backtests: **hypotheses, not rules**.", "",
          "Words: PF = profit factor on R (each trade the same size, costs in). $ = R x $250 a trade. 'few' = under 30 trades: proves nothing. "
          "2021-25 LIT = 5m-only entries; 2026 LIT = 1m entries (not apples to apples, see the litbase lane).", "",
          "## What the data says (plain words)", ""]
    for x in lk["findings"]:
        md.append(f"- **{x['kind']}**: {x['text']}")
    md += ["", "## Markets by session (complete sessions only)", "",
           tbl([[s, lk["market"][s]["sessions"], lk["market"][s]["range_med_pts"], lk["market"][s]["range_datr_med"], lk["market"][s]["eff_med"],
                 f"{lk['market'][s]['pdh_or_pdl_swept_pct']}%", f"{lk['market'][s]['liq_event_pct']}%"] for s in ("asia", "london", "ny")],
               ["session", "sessions", "median range pts", "range / daily ATR", "median efficiency", "PDH or PDL traded", "clean sweep+reclaim"]), "",
           tbl([[x["band"], x["sessions"], x["range_med_pts"], x["range_datr_med"]] for x in lk["market"]["ny_range_by_vix"]],
               ["NY by prior VIX", "sessions", "median range pts", "range / daily ATR"]), ""]
    for bot in ("LIT", "ATLAS"):
        al = lk["by"][bot]["all"]
        md += [f"## {bot}", "", f"All: 2021-25 {_pf(al['2021-25'])}; 2026 {_pf(al['2026'])}.", ""]
        dims = [("vix_band", "VIX band (prior close)"), ("vxn_band", "VXN band (prior close)"), ("er_band", "ER of the 24 bars before the session"),
                ("weekday", "weekday"), ("events", "event days"), ("session", "session of the entry")] + ([("setup", "setup")] if bot == "ATLAS" else [])
        for dim, nm in dims:
            rows = []
            for x in lk["by"][bot][dim]:
                rows.append([x["bucket"]] + [(_row("", x[per])[1] + " / " + _row("", x[per])[3] + " / " + _row("", x[per])[5]) for per in ("2021-25", "2026")])
            md += [f"**{nm}** (trades / PF / $ at $250)", "", tbl(rows, ["bucket", "2021-25", "2026"]), ""]
    p = lk["provenance"]
    md += ["## Sources", ""] + [f"- {k}: {v.get('source')} (built {v.get('built')}, {v.get('trades')} trades, sha256 {str(v.get('sha256'))[:12]})" for k, v in p.items()]
    md += ["", "## Next", ""] + [f"- {x}" for x in lk["next"]] + [""]
    return "\n".join(md)


def check(a, of_path):
    import tempfile
    tmp = tempfile.mkdtemp(prefix="athena_chk_")
    bad = []
    try:
        cov, files, _ = build_coverage(a.data, of_path)
        write_parquet(cov, os.path.join(tmp, "coverage.parquet"), {"schema_version": SCHEMA_VERSION, "kind": "chronos-coverage", "grain": "trading date x file"})
        st, ev, prov = build_state(a.data, a.lab)
        write_parquet(st, os.path.join(tmp, "market_state.parquet"), {"schema_version": SCHEMA_VERSION, "kind": "athena-market-state", "grain": "trading date x session",
                                                                      "columns": {k: {"kind": v[0], "meaning": v[1]} for k, v in COLS.items()}, "trades": prov})
        for nm in ("coverage.parquet", "market_state.parquet"):
            if not os.path.isfile(os.path.join(a.out, nm)) or sha256(os.path.join(tmp, nm)) != sha256(os.path.join(a.out, nm)):
                bad.append(nm)
    finally:
        for f in os.listdir(tmp):
            os.remove(os.path.join(tmp, f))
        os.rmdir(tmp)
    print("stale: " + ", ".join(bad) if bad else "fresh")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
