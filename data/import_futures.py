"""Import REAL CME futures history (NQ / ES) from a data vendor or your platform, then build 1m/5m/15m/1h files.

Sources supported
  databento   python import_futures.py databento NQ 2024-01-01 2026-08-01
              needs env var DATABENTO_API_KEY (your key; never hard-code it). Pulls GLBX.MDP3 ohlcv-1m for the
              continuous front month (NQ.v.0 = highest-volume contract) as CSV.
  ninjatrader python import_futures.py ninjatrader NQ path/to/export.txt [tz]
              NinjaTrader 8 "Historical Data > Export" minute file: "yyyyMMdd HHmmss;open;high;low;close;volume".
              NT stamps bars at their CLOSE in the PC's time zone (default tz America/New_York).
  csv         python import_futures.py csv NQ path/to/file.csv [tz]
              any CSV with columns time|datetime|timestamp, open, high, low, close, volume (bar OPEN time).
              TradingView "Export chart data" files work here too (export with B-ADJ OFF, see research/DATA_AUDIT.md).

  roll        python import_futures.py roll NQ <gap pts> [--method open_jump|settle_spread|pc_merge_basis|manual] [--unc pts] [--dry]
              python import_futures.py roll NQ --measure path/to/new_contract_bars.csv [--dry]
              records the quarterly roll in <SYM>_rolls.json (its "next_roll" entry: contracts, switch time) AND moves every bar
              before the switch onto the new contract (+gap, backup first) in one step. The gap is never guessed: give the measured
              one, or a CSV (time,open,high,low,close, bar OPEN stamps) of the NEW contract's bars that overlap bars on file.
              Run it after the old contract's last day is imported and before the first new-contract day (the importers refuse a
              chart on a contract other than the anchor, and every bar on file must be older than the switch).

Rules (see research/DATA_AUDIT.md)
  * The source bar interval is detected from the median timestamp spacing. A source only writes its own interval and
    coarser ones: a 5m export writes 5m/15m/1h, never 1m (that is how NQ_1m.csv got 5-minute rows on 2026-10-16).
  * If <SYM>_rolls.json exists next to the target files, the files are back-adjusted (additive, anchored to the current
    front month). Incoming raw front-month bars are shifted by the same roll gaps before merging, so they land in the
    same price space.
  * If the incoming bars disagree with the bars already on file by more than a few points over a whole session (e.g. a
    back-adjusted export merged onto unadjusted history), the import is refused instead of silently mixing price spaces.

Imported bars are merged with existing files (imported data wins on overlap).
"""
from __future__ import annotations

import base64
import io
import json
import os
import sys
import urllib.parse
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
TFS = (("1m", 60), ("5m", 300), ("15m", 900), ("1h", 3600))
MAX_SESSION_MEDIAN_DIFF = 5.0   # points; median |new - old| close over one session above this = different price space


def detect_interval(times) -> int:
    """Source bar interval in seconds from the median spacing of consecutive timestamps (gaps barely move a median)."""
    t = pd.Series(sorted(set(int(x) for x in times)))
    if len(t) < 3:
        raise ValueError("need at least 3 bars to detect the bar interval")
    med = float(t.diff().dropna().median())
    secs = min((s for _, s in TFS), key=lambda s: abs(s - med))
    if abs(secs - med) > 0.2 * secs:
        raise ValueError(f"median bar spacing {med:.0f}s is not a supported interval (1m/5m/15m/1h)")
    return secs


def load_rolls(sym: str, out_dir: str = HERE) -> list:
    path = os.path.join(out_dir, f"{sym}_rolls.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("rolls", [])


def apply_rolls(df: pd.DataFrame, rolls: list) -> pd.DataFrame:
    """Additive back-adjustment: every bar strictly before a roll's switch time gets that roll's gap added."""
    df = df.copy()
    for r in rolls:
        pre = df["time"] < int(r["switch_t"])
        for c in ("open", "high", "low", "close"):
            df.loc[pre, c] = df.loc[pre, c] + float(r["gap"])
    return df


def _check_price_space(sym, tf, old: pd.DataFrame, new: pd.DataFrame):
    m = old.merge(new, on="time", suffixes=("_o", "_n"))
    if len(m) < 50:
        return
    et = pd.to_datetime(m["time"], unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)
    d = (m["close_n"] - m["close_o"]).groupby(et.dt.strftime("%Y-%m-%d"))
    med = d.median()[d.size() >= 20]
    bad = med[med.abs() > MAX_SESSION_MEDIAN_DIFF]
    if len(bad):
        raise ValueError(f"{sym}_{tf}: incoming bars differ from the bars on file by a median of "
                         f"{bad.iloc[0]:+.2f} pts on {bad.index[0]} ({len(bad)} sessions). Different price space "
                         f"(back-adjusted export? wrong contract? unrecorded roll?). In TradingView turn B-ADJ off and "
                         f"export again, or record the roll in {sym}_rolls.json. Nothing was written.")


def _finish(sym: str, df: pd.DataFrame, out_dir: str = HERE, check: bool = True) -> int:
    """Clean, (back-adjust per <SYM>_rolls.json), and merge into <SYM>_<tf>.csv for the source interval and coarser.
    Returns the detected source interval in seconds."""
    df = df.dropna().copy()
    df["time"] = df["time"].astype("int64")
    df = df.sort_values("time").drop_duplicates("time", keep="last")
    df = df[(df["high"] >= df["low"]) & (df["volume"] >= 0)]
    src = detect_interval(df["time"])
    off = df["time"] % src != 0
    if off.any():
        print(f"  dropping {int(off.sum())} off-grid rows (time not a multiple of {src}s)")
        df = df[~off]
    df = apply_rolls(df, load_rolls(sym, out_dir))
    print(f"{sym}: {len(df)} source bars @ {src}s  {pd.to_datetime(df.time.min(), unit='s')} -> "
          f"{pd.to_datetime(df.time.max(), unit='s')} UTC")
    outs = {}
    for tf, secs in TFS:
        if secs < src or secs % src:
            continue   # never write a finer timeframe than the source (no fake 1m rows from 5m data)
        g = df.assign(b=df["time"] // secs * secs).groupby("b")
        out = pd.DataFrame({"time": g["b"].first(), "open": g["open"].first(), "high": g["high"].max(),
                            "low": g["low"].min(), "close": g["close"].last(), "volume": g["volume"].sum()})
        path = os.path.join(out_dir, f"{sym}_{tf}.csv")
        if os.path.exists(path):
            old = pd.read_csv(path)
            if secs > src and df["time"].min() % secs and int(out["time"].iloc[0]) in set(old["time"]):
                out = out.iloc[1:]   # first coarse bucket is only partly covered by the import: keep the full old bar
            if check:
                _check_price_space(sym, tf, old, out)
            out = pd.concat([old[~old["time"].isin(out["time"])], out]).sort_values("time")
        outs[tf] = (path, out)
    for tf, (path, out) in outs.items():   # write only after every price-space check passed
        out.to_csv(path, index=False)
        print(f"  wrote {sym}_{tf}.csv ({len(out)} bars)")
    return src


def build_daily(sym: str, out_dir: str = HERE) -> int:
    """<SYM>_1d.csv from <SYM>_1h.csv for the CME days newer than its last bar (night-cleanup 2026-11-22: the PC's bars only
    ever rebuilt 1m / 5m / 15m / 1h, so NQ_1d / ES_1d stopped at the Oct 16 TradingView export). A day = 18:00 ET the evening
    before -> 17:00 ET, stamped that day 00:00 UTC (TradingView's own daily stamp; checked equal to the export on its last 60
    days, OHLC and volume). Only finished days: one with its 16:00 ET hour or a later day on file. Append-only. -> days added."""
    h_path, d_path = os.path.join(out_dir, f"{sym}_1h.csv"), os.path.join(out_dir, f"{sym}_1d.csv")
    if not (os.path.exists(h_path) and os.path.exists(d_path)):
        return 0
    d = pd.read_csv(d_path)
    last = int(d["time"].max()) if len(d) else 0
    h = pd.read_csv(h_path)
    et = pd.to_datetime(h["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    h = h.assign(day=(et + pd.Timedelta(hours=6)).dt.normalize().dt.tz_localize(None), hr=et.dt.hour)
    h = h[h["day"] > pd.Timestamp(last, unit="s")]
    if not len(h):
        return 0
    days = sorted(h["day"].unique())
    # a day is finished when a later day is on file, or its 16:00 ET hour is, or it is a holiday early close (its LAST bar is 12 or 13 ET:
    # Thanksgiving / the day after close 13:00-13:15, so a 16:00 hour never comes) and 17:00 ET of that day has passed
    # (team-datatruth 2026-11-28: NQ_1d / ES_1d sat a day short after the Nov 27 half day until Monday's bars arrived).
    now = pd.Timestamp.now(tz="UTC")

    def finished(x):
        sub = h[h["day"] == x]
        if (sub["hr"] == 16).any():
            return True
        return int(sub.sort_values("time")["hr"].iloc[-1]) in (12, 13) and now > pd.Timestamp(x).tz_localize("America/New_York") + pd.Timedelta(hours=17)
    done = [x for i, x in enumerate(days) if i < len(days) - 1 or finished(x)]
    h = h[h["day"].isin(done)]
    if not len(h):
        return 0
    g = h.sort_values("time").groupby("day")
    out = pd.DataFrame({"time": ((g["day"].first() - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1)).astype("int64"),
                        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last(),
                        "volume": g["volume"].sum()})
    if (out["volume"].round() == out["volume"]).all():
        out["volume"] = out["volume"].round().astype("int64")
    pd.concat([d, out], ignore_index=True).to_csv(d_path, index=False)
    return len(out)


# ------------------------------------------------------------------------------------------------ the quarterly roll (night-athena 2026-12-10)
ROLL_TFS = ("1m", "5m", "15m", "1h", "1d")
NEXT_MONTH = {"H": ("M", 0), "M": ("U", 0), "U": ("Z", 0), "Z": ("H", 1)}


def next_code(code: str) -> str | None:
    """'NQZ26' -> 'NQH27' (the quarterly contract after it)."""
    try:
        m, dy = NEXT_MONTH[code[-3]]
        return f"{code[:-3]}{m}{(int(code[-2:]) + dy) % 100:02d}"
    except (KeyError, ValueError, IndexError):
        return None


def measure_gap(sym: str, path: str, out_dir: str = HERE, min_shared: int = 20, steady_pts: float = 2.0) -> dict:
    """The roll gap from NEW-contract bars that overlap bars on file: median of new - old close over the shared bar times (the
    interval found from the file). Refuses fewer than min_shared shared bars or a p90 scatter above steady_pts (not one constant
    offset: another market, or another vendor's noise). -> {"gap", "uncertainty", "shared", "tf"}."""
    new = _frame_from_table(pd.read_csv(path))
    src = detect_interval(new["time"])
    tf = next(k for k, v in TFS if v == src)
    old = pd.read_csv(os.path.join(out_dir, f"{sym}_{tf}.csv"))
    m = old.merge(new[["time", "close"]], on="time", suffixes=("_o", "_n"))
    if len(m) < min_shared:
        raise ValueError(f"{sym}: only {len(m)} bars of {os.path.basename(path)} overlap {sym}_{tf}.csv (need {min_shared}): no gap measured")
    d = m["close_n"] - m["close_o"]
    gap = float(d.median())
    unc = float((d - gap).abs().quantile(0.9))
    if unc > steady_pts:
        raise ValueError(f"{sym}: the offset is not steady (median {gap:+.2f}, p90 scatter {unc:.2f} pts > {steady_pts}): no gap measured")
    return {"gap": round(gap * 4) / 4, "uncertainty": round(unc, 2), "shared": int(len(m)), "tf": tf}


def record_roll(sym: str, gap, out_dir: str = HERE, method: str = "manual", uncertainty=None, note: str = "", dry: bool = False,
                stamp: str | None = None) -> dict:
    """Record <SYM>_rolls.json's "next_roll" with a MEASURED gap and move the files onto the new contract, in one step (what
    tools/import_tv.py --roll and tools/data_pull.roll_from_pc do for their sources): every <SYM>_{1m,5m,15m,1h,1d}.csv bar before
    the switch gets +gap (a backup of each file first, in data/_import_backup/<stamp>/), the roll is appended, the anchor moves.
    Refused (nothing written): no next_roll entry or it does not follow the anchor; a gap that is not a number or above 5% of the
    price; the roll already recorded; a bar on file at or after the switch (import the old contract up to the switch first)."""
    import datetime as _dt
    import math
    import shutil
    rp = os.path.join(out_dir, f"{sym}_rolls.json")
    with open(rp, encoding="utf-8") as fh:
        doc = json.load(fh)
    nr = doc.get("next_roll") or {}
    anchor = doc.get("anchor")
    if not nr or nr.get("from") != anchor or nr.get("to") != next_code(anchor or ""):
        raise ValueError(f"{sym}: no next_roll entry that follows the anchor {anchor} in {sym}_rolls.json: nothing recorded")
    if any(r.get("to") == nr["to"] for r in doc.get("rolls", [])):
        raise ValueError(f"{sym}: the roll to {nr['to']} is already recorded: nothing changed")
    try:
        gap = float(gap)
    except (TypeError, ValueError):
        gap = float("nan")
    t0 = int(nr["switch_t"])
    paths = {tf: os.path.join(out_dir, f"{sym}_{tf}.csv") for tf in ROLL_TFS if os.path.exists(os.path.join(out_dir, f"{sym}_{tf}.csv"))}
    frames = {tf: pd.read_csv(p) for tf, p in paths.items()}
    last_px = float(frames["5m"]["close"].iloc[-1]) if "5m" in frames and len(frames["5m"]) else None
    if not math.isfinite(gap) or (last_px and abs(gap) > 0.05 * last_px):
        raise ValueError(f"{sym}: gap {gap!r} is not a measured roll gap (a number under 5% of the price): nothing recorded")
    for tf, df in frames.items():
        late = df[df["time"] >= t0]                     # (a daily bar is stamped 00:00 UTC of its day: the switch day's is after t0)
        if len(late):
            raise ValueError(f"{sym}_{tf}.csv already has {len(late)} bar(s) at or after the switch ({nr.get('switch_et')}): on which contract? "
                             f"Import only the old contract up to the switch, record the roll, then the new contract's days. Nothing recorded")
    roll = {k: nr[k] for k in ("from", "to", "ltd", "switch_day", "switch_t", "switch_et", "weekend_switch") if k in nr}
    roll.update({"source_at_switch": nr.get("source_at_switch", "pc-ninjatrader"), "check": "ok", "method": method, "gap": gap,
                 "uncertainty": None if uncertainty is None else float(uncertainty), "price_before": last_px,
                 "recorded_by": "data/import_futures.py roll" + (f" ({note})" if note else "")})
    out = {"sym": sym, "roll": roll, "files": {tf: int((df["time"] < t0).sum()) for tf, df in frames.items()}}
    if dry:
        return {**out, "dry": True}
    bdir = os.path.join(out_dir, "_import_backup", stamp or _dt.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(bdir, exist_ok=True)
    shutil.copy2(rp, os.path.join(bdir, os.path.basename(rp)))
    for tf, p in paths.items():
        shutil.copy2(p, os.path.join(bdir, os.path.basename(p)))
    for tf, p in paths.items():
        df = frames[tf]
        pre = df["time"] < t0
        for c in ("open", "high", "low", "close"):
            df.loc[pre, c] = df.loc[pre, c] + gap
        tmp = p + ".tmp"
        df.to_csv(tmp, index=False)
        os.replace(tmp, p)
    doc["rolls"] = list(doc.get("rolls", [])) + [roll]
    doc["anchor"] = nr["to"]
    doc.pop("next_roll", None)
    tmp = rp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    os.replace(tmp, rp)
    return {**out, "backup": bdir}


def roll_cli(sym: str, args: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog=f"import_futures.py roll {sym}")
    ap.add_argument("gap", nargs="?", default=None)
    ap.add_argument("--measure", default=None, help="CSV of NEW-contract bars overlapping the file: the gap is measured from it")
    ap.add_argument("--method", default=None)
    ap.add_argument("--unc", type=float, default=None)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(args)
    unc, method, note = a.unc, a.method or "manual", ""
    if a.measure:
        m = measure_gap(sym, a.measure)
        gap, unc, method = m["gap"], m["uncertainty"], a.method or "overlap_median"
        note = f"{m['shared']} shared {m['tf']} bars of {os.path.basename(a.measure)}"
    elif a.gap is None:
        sys.exit("give the measured gap in points, or --measure FILE")
    else:
        gap = a.gap
    r = record_roll(sym, gap, method=method, uncertainty=unc, note=note, dry=a.dry)
    print(("would record " if a.dry else "recorded ") + f"{r['roll']['from']} -> {r['roll']['to']} gap {float(r['roll']['gap']):+.2f} pts "
          f"({r['roll']['method']}), switch {r['roll'].get('switch_et')}; bars moved: {r['files']}" + (f"; backup {r['backup']}" if r.get("backup") else ""))
    return 0


def _epoch(series):
    return (series - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)


def databento(sym, start, end):
    key = os.environ.get("DATABENTO_API_KEY")
    if not key:
        sys.exit("Set DATABENTO_API_KEY in your environment first.")
    q = urllib.parse.urlencode({"dataset": "GLBX.MDP3", "symbols": f"{sym}.v.0", "stype_in": "continuous",
                                "schema": "ohlcv-1m", "start": start, "end": end, "encoding": "csv",
                                "pretty_px": "true", "pretty_ts": "true", "map_symbols": "true"})
    req = urllib.request.Request("https://hist.databento.com/v0/timeseries.get_range?" + q,
                                 headers={"Authorization": "Basic " + base64.b64encode(f"{key}:".encode()).decode()})
    with urllib.request.urlopen(req, timeout=600) as r:
        raw = r.read().decode()
    df = pd.read_csv(io.StringIO(raw))
    ts = pd.to_datetime(df["ts_event"], utc=True)
    out = pd.DataFrame({"time": _epoch(ts).astype("int64"), "open": df["open"], "high": df["high"], "low": df["low"],
                        "close": df["close"], "volume": df["volume"]})
    _finish(sym, out)


def ninjatrader(sym, path, tz="America/New_York"):
    df = pd.read_csv(path, sep=";", header=None, names=["dt", "open", "high", "low", "close", "volume"])
    ts = pd.to_datetime(df["dt"], format="%Y%m%d %H%M%S").dt.tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
    out = pd.DataFrame({"time": _epoch(ts.dt.tz_convert("UTC")), "open": df["open"], "high": df["high"],
                        "low": df["low"], "close": df["close"], "volume": df["volume"]}).dropna()
    out["time"] = out["time"] - detect_interval(out["time"])   # close-stamp -> open-stamp (by the file's own interval)
    _finish(sym, out)


def _frame_from_table(df: pd.DataFrame, tz="UTC") -> pd.DataFrame:
    df.columns = [c.strip().lower() for c in df.columns]
    col = next((c for c in ("time", "datetime", "timestamp", "date") if c in df.columns), None)
    if col is None or not {"open", "high", "low", "close"} <= set(df.columns):
        raise ValueError("need columns time, open, high, low, close (TradingView: Export chart data)")
    if pd.api.types.is_numeric_dtype(df[col]):
        t = df[col].astype("int64")
        t = t // 1000 if t.max() > 10**11 else t
    else:
        ts = pd.to_datetime(df[col], utc=False)
        if getattr(ts.dt, "tz", None) is None:
            ts = ts.dt.tz_localize(tz)
        t = _epoch(ts.dt.tz_convert("UTC"))
    vol = df["volume"] if "volume" in df.columns else 0
    return pd.DataFrame({"time": t.astype("int64"), "open": df["open"], "high": df["high"], "low": df["low"],
                         "close": df["close"], "volume": vol}).dropna()


def generic(sym, path, tz="UTC"):
    _finish(sym, _frame_from_table(pd.read_csv(path), tz))


def tradingview_text(sym, text, out_dir: str = HERE):
    """TradingView 'Export chart data' CSV as text: time (ISO with offset, or unix seconds), open, high, low, close, Volume.
    Bars are stamped at their OPEN. Returns a summary dict; also records which sessions came from TradingView."""
    out = _frame_from_table(pd.read_csv(io.StringIO(text)))
    if out.empty:
        raise ValueError("no rows")
    src = _finish(sym, out, out_dir)
    # remember which ET sessions are real TradingView futures data (shown in the dashboard)
    et = pd.to_datetime(out["time"], unit="s", utc=True).dt.tz_convert("America/New_York") + pd.Timedelta(hours=6)
    days = sorted(set(et.dt.strftime("%Y-%m-%d")))
    path = os.path.join(out_dir, f"{sym}_imported_days.json")
    old = json.load(open(path)) if os.path.exists(path) else []
    json.dump(sorted(set(old) | set(days)), open(path, "w"))
    five = pd.read_csv(os.path.join(out_dir, f"{sym}_5m.csv"))
    return {"rows": int(len(out)), "from": days[0], "to": days[-1], "days": len(days), "bars_5m": int(len(five)),
            "source_interval_s": int(src)}


if __name__ == "__main__":
    if len(sys.argv) < 4 and not (len(sys.argv) == 3 and sys.argv[1] == "roll"):
        sys.exit(__doc__)
    kind, sym = sys.argv[1], sys.argv[2].upper()
    if kind == "roll":
        sys.exit(roll_cli(sym, sys.argv[3:]))
    if kind == "databento":
        databento(sym, sys.argv[3], sys.argv[4])
    elif kind == "ninjatrader":
        ninjatrader(sym, sys.argv[3], *(sys.argv[4:5]))
    else:
        generic(sym, sys.argv[3], *(sys.argv[4:5]))
