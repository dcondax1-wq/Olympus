"""NT HIST 1m: NinjaTrader NQ 1-minute history -> data/ltf/NQNT_1m.csv, the 5 checks and the verdict (research only).

The converter of research/aegis/litbase/DATA_REQUEST.md section 3. It never trades, never touches engine/ or server.py, and
writes only the research file, the check report and (with `all`) the validation runs of tools/aegis_litbase.py.

    python -X utf8 tools/nt_hist_1m.py build      # files in data/nt_hist/ (or NinjaTrader's export folder) -> NQNT_1m.csv + checks
    python -X utf8 tools/nt_hist_1m.py verdict    # the fixed verdict rule (DATA_REQUEST section 5) on the validation runs
    python -X utf8 tools/nt_hist_1m.py all        # build, both validation runs (exact + --tol 1.0), verdict
    options: --src DIR  --tz auto|<IANA zone>  --out FILE  --check FILE  --rolls FILE  --ref5 FILE  --ref1 FILE

Input: one file per contract (NQ 12-21 ... NQ 03-26), the contract in the file name (`NQ 12-21.Last.txt`, `NQ_12-21_1m.csv`,
`NQZ21_1m.csv`). Two layouts are read:
  - the bot's bar layout (BarsRequest / LE_BarFeed): header `time,open,high,low,close,volume`, time = bar OPEN, unix s, UTC;
  - NinjaTrader's Historical Data export: `yyyyMMdd HHmmss;open;high;low;close;volume`, stamp = bar CLOSE in the PC's display
    time zone (unverified which; `--tz auto` tries common zones and keeps the one whose minutes rebuild data/NQ_5m.csv best).
Method: open-stamp UTC -> data_audit.sanitize(.., 60) -> per minute the contract data/NQ_rolls.json says NQ1! showed -> additive
back-adjust (stitch_tv_chunks.back_adjust: bars before each switch get +gap, cumulative) -> research file ends before
2025-12-28 18:00 ET (the first TradingView 1m bar), so the 2026 results cannot change.
Checks (nt_check.json): 1 overlap vs TradingView 1m, 2 every 5m window rebuilt vs data/NQ_5m.csv (exact / 1 tick / 1 pt, per
month), 3 sessions LIT can trade on 1m (lit.bars_1m cover rule 97%, exact and the live 1-pt tolerance), 4 each roll (open jump and
the two contracts' spread vs NQ_rolls.json), 5 missing minutes per session and input hygiene. Tests: tests/test_nt_hist_1m.py.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import data_audit as da  # noqa: E402

ET = ZoneInfo("America/New_York")
SRC = os.path.join(ROOT, "data", "nt_hist")
NT_EXPORT = os.path.join(os.path.expanduser("~"), "Documents", "NinjaTrader 8", "export")   # unverified default folder
OUT = os.path.join(ROOT, "data", "ltf", "NQNT_1m.csv")
CHECK = os.path.join(ROOT, "research", "aegis", "litbase", "nt_check.json")
ROLLS = os.path.join(ROOT, "data", "NQ_rolls.json")
REF5 = os.path.join(ROOT, "data", "NQ_5m.csv")
REF1 = os.path.join(ROOT, "data", "NQ_1m.csv")
RUNS = os.path.join(ROOT, "research", "aegis", "litbase")
START_T = 1634508000             # 2021-10-17 18:00 ET: the first bar of data/NQ_5m.csv
END_T = 1766962800               # 2025-12-28 18:00 ET: the first bar of data/NQ_1m.csv (research file stops before it)
OVERLAP_TO = 1768000800          # 2026-01-09 18:00 ET: end of the overlap check with TradingView 1m
LIT_FROM, LIT_TO = "2021-11-08", "2025-12-26"   # the LIT sessions of 2021-25 in tools/aegis_litbase.py
COVER = 0.97                     # engine/lit.py bars_1m: a day trades on 1m when >= 97% of its 5m minutes are kept
LIVE_TOL = 1.0                   # engine/lit_live.py LIVE_TOL_1M
GATE_COVER = 0.80                # DATA_REQUEST section 5: >= 80% of 2021-25 sessions on 1m, else the --tol run, else insufficient
TZ_CANDIDATES = ["America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles", "UTC", "Europe/London",
                 "Europe/Berlin", "Europe/Athens", "Asia/Tokyo", "Australia/Sydney"]
MON = {3: "H", 6: "M", 9: "U", 12: "Z"}
COLS = ["time", "open", "high", "low", "close", "volume"]


# ------------------------------------------------------------------------------------------------------------ reading
def contract_of(name: str) -> str | None:
    """'NQ 12-21.Last.txt' / 'NQ_12-21_1m.csv' / 'NQZ21_1m.csv' -> 'NQZ21'."""
    b = os.path.basename(name)
    m = re.search(r"NQ[ _\-]?(03|06|09|12)-(\d{2})(?!\d)", b, re.I)
    if m:
        return "NQ" + MON[int(m.group(1))] + m.group(2)
    m = re.search(r"NQ([HMUZ])(\d{2})(?!\d)", b, re.I)
    return ("NQ" + m.group(1).upper() + m.group(2)) if m else None


def read_file(path: str) -> dict:
    """{'kind': 'open_utc' | 'close_local', 'df': frame}. close_local frames carry a naive 'local' column instead of 'time'."""
    with open(path, encoding="utf-8-sig") as fh:
        first = next((ln for ln in fh if ln.strip()), "")
    if first.lower().startswith("time"):
        df = pd.read_csv(path)
        df.columns = [c.strip().lower() for c in df.columns]
        if "volume" not in df.columns:
            df["volume"] = 0
        df = df[COLS].dropna(subset=COLS[:5])
        df["time"] = df["time"].astype("int64")
        return {"kind": "open_utc", "df": df}
    df = pd.read_csv(path, sep=";", header=None, names=["stamp"] + COLS[1:], dtype={"stamp": str})
    df = df.dropna(subset=["stamp", "open", "high", "low", "close"])
    df["local"] = pd.to_datetime(df["stamp"].str.strip(), format="%Y%m%d %H%M%S")
    return {"kind": "close_local", "df": df.drop(columns="stamp")}


def to_open_utc(raw: dict, tz: str | None, shift: int = 60) -> pd.DataFrame:
    """Bot layout as is; an export: local close stamp in `tz` -> UTC, minus `shift` s (60 = close-stamped minute bars).
    Stamps that do not exist / are ambiguous in `tz` (DST change hours; CME is closed then) are dropped."""
    df = raw["df"]
    if raw["kind"] == "open_utc":
        return df[COLS].copy()
    loc = pd.DatetimeIndex(df["local"]).tz_localize(tz, ambiguous="NaT", nonexistent="NaT")
    ok = ~loc.isna()
    out = df.loc[ok, COLS[1:]].copy()
    secs = (loc[ok] - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)   # unit-safe (pandas may parse to us)
    out.insert(0, "time", np.asarray(secs, dtype="int64") - shift)
    return out


def load_src(src_dirs) -> tuple[dict, list]:
    """{contract: raw} from every readable file; later files of the same contract are appended (de-duplicated later)."""
    raws, notes = {}, []
    for d in src_dirs:
        for p in sorted(glob.glob(os.path.join(d, "*"))):
            if not os.path.isfile(p) or not p.lower().endswith((".txt", ".csv")):
                continue
            c = contract_of(p)
            if not c:
                notes.append(f"skipped (no NQ contract in the name): {os.path.basename(p)}")
                continue
            r = read_file(p)
            if c in raws and raws[c]["kind"] == r["kind"]:
                raws[c]["df"] = pd.concat([raws[c]["df"], r["df"]], ignore_index=True)
            elif c in raws:
                notes.append(f"{c}: mixed layouts, kept {raws[c]['kind']}, skipped {os.path.basename(p)}")
            else:
                raws[c] = r
    return raws, notes


# ------------------------------------------------------------------------------------------------------------ rolls
def segments(rolls: dict, start_t: int | None = None, end_t: int | None = None) -> list:
    """[(contract, use_from, use_to)]: the contract NQ1! showed per minute (data/NQ_rolls.json switch times)."""
    start_t = START_T if start_t is None else start_t
    end_t = OVERLAP_TO if end_t is None else end_t
    R = rolls["rolls"]
    out, prev = [], start_t
    for r in R:
        if r["switch_t"] > start_t:
            out.append((r["from"], prev, r["switch_t"]))
            prev = r["switch_t"]
    out.append((R[-1]["to"], prev, 2**40))
    return [(c, a, min(z, end_t)) for c, a, z in out if a < end_t and min(z, end_t) > a]


def stitch(frames: dict, segs: list) -> tuple[pd.DataFrame, list]:
    parts, missing = [], []
    for c, a, z in segs:
        f = frames.get(c)
        if f is None or f.empty:
            missing.append(c)
            continue
        p = f[(f["time"] >= a) & (f["time"] < z)].copy()
        p["contract"] = c
        parts.append(p)
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLS + ["contract"])
    return df.sort_values("time").reset_index(drop=True), missing


def back_adjust(df: pd.DataFrame, rolls: dict) -> pd.DataFrame:
    """Additive, anchored to the newest contract: a bar before a switch gets that roll's gap (cumulative)."""
    out = df.copy()
    adj = np.zeros(len(out))
    t = out["time"].values
    for r in rolls["rolls"]:
        adj += np.where(t < r["switch_t"], r["gap"], 0.0)
    for c in ("open", "high", "low", "close"):
        out[c] = out[c].astype(float) + adj
    return out


# ------------------------------------------------------------------------------------------------------------ checks
def rebuild(m1: pd.DataFrame, ref5: pd.DataFrame) -> pd.DataFrame:
    """One row per 5m window of m1 with all five minutes and a reference 5m bar: the four price differences (1m rebuild minus
    the 5m bar), 'same' = all four equal (a constant shift, lit.bars_1m's exact rule), 'tick' / 'pt' = within 0.25 / 1.0 of
    that constant, 'tol' = lit.bars_1m with tol 1.0 (same, or every |difference| <= 1 pt)."""
    if m1.empty:
        return pd.DataFrame(columns=["n", "off", "spread", "same", "tick", "pt", "tol"])
    m = m1.sort_values("time")
    g = m.assign(b=m["time"] // 300 * 300).groupby("b")
    a = pd.DataFrame({"n": g["time"].size(), "o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last()})
    j = a.join(ref5.set_index("time")[["open", "high", "low", "close"]], how="inner")
    j = j[j["n"] == 5]
    dd = np.stack([j["o"] - j["open"], j["c"] - j["close"], j["h"] - j["high"], j["l"] - j["low"]]).astype(float)
    spread = np.abs(dd - dd[0]).max(axis=0) if len(j) else np.array([])
    out = pd.DataFrame(index=j.index)
    out["n"] = j["n"]
    out["off"] = dd[0] if len(j) else []
    out["spread"] = spread
    out["same"] = spread < 0.01
    out["tick"] = spread <= 0.25 + 1e-9
    out["pt"] = spread <= 1.0 + 1e-9
    out["tol"] = out["same"] | (np.abs(dd).max(axis=0) <= LIVE_TOL + 1e-9 if len(j) else False)
    return out


def detect_tz(raws: dict, ref5: pd.DataFrame, rolls: dict, sample_rows: int = 30000) -> tuple:
    """Keep the (zone, stamp shift) whose minutes rebuild data/NQ_5m.csv exactly most often, on a sample of each export file."""
    exports = {c: r for c, r in raws.items() if r["kind"] == "close_local"}
    if not exports:
        return None, 0, []
    rows = []
    for tz in TZ_CANDIDATES:
        for shift in (60, 0):
            same = tot = 0
            for c, r in exports.items():
                f = to_open_utc({"kind": r["kind"], "df": r["df"].head(sample_rows)}, tz, shift)
                rb = rebuild(f, ref5)
                same += int(rb["same"].sum())
                tot += len(rb)
            rows.append({"tz": tz, "shift_s": shift, "windows": tot, "exact": round(same / tot, 4) if tot else 0.0})
    rows.sort(key=lambda x: (-x["exact"], -x["windows"]))
    return rows[0]["tz"], rows[0]["shift_s"], rows[:6]


def overlap_check(adj: pd.DataFrame, ref1: pd.DataFrame | None) -> dict:
    if ref1 is None or adj.empty:
        return {"minutes": 0, "note": "no TradingView 1m reference or no NT bars in the overlap"}
    a = adj[(adj["time"] >= END_T) & (adj["time"] < OVERLAP_TO)]
    m = a.merge(ref1[(ref1["time"] >= END_T) & (ref1["time"] < OVERLAP_TO)], on="time", suffixes=("", "_tv"))
    if m.empty:
        return {"minutes": 0, "note": "NQ 03-26 does not reach 2025-12-28 .. 2026-01-09"}
    d = np.stack([m[c] - m[c + "_tv"] for c in ("open", "high", "low", "close")]).astype(float)
    off = float(np.median(d[3]))
    dev = np.abs(d - off).max(axis=0)
    return {"minutes": int(len(m)), "nt_minutes": int(len(a)), "tv_minutes": int(((ref1["time"] >= END_T) & (ref1["time"] < OVERLAP_TO)).sum()),
            "offset_pts": round(off, 2), "all4_equal": round(float((dev < 0.01).mean()), 4),
            "within_1_tick": round(float((dev <= 0.25 + 1e-9).mean()), 4), "within_1_pt": round(float((dev <= 1.0 + 1e-9).mean()), 4)}


def coverage(rb: pd.DataFrame, ref5: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Per trading day: reference 5m bars, kept windows (exact / tol); full when kept >= 97% of the 5m bars (lit.bars_1m)."""
    lit_from, lit_to = LIT_FROM, LIT_TO
    r5 = ref5[(ref5["time"] >= START_T) & (ref5["time"] < END_T)]
    days5 = pd.Series(da.tday_of(r5["time"].values), index=r5["time"].values)
    n5 = days5.value_counts()
    kept = {}
    for col in ("same", "tol"):
        ix = rb.index[rb[col].values] if len(rb) else []
        kept[col] = days5.reindex(ix).value_counts() if len(ix) else pd.Series(dtype=float)
    tab = pd.DataFrame({"bars5": n5, "kept_exact": kept["same"], "kept_tol": kept["tol"]}).fillna(0).sort_index()
    tab["full_exact"] = tab["kept_exact"] >= COVER * tab["bars5"]
    tab["full_tol"] = tab["kept_tol"] >= COVER * tab["bars5"]
    lit = tab[(tab.index >= lit_from) & (tab.index <= lit_to) & (tab["bars5"] >= 12)]
    out = {"sessions": int(len(lit)), "full_exact": int(lit["full_exact"].sum()), "full_tol": int(lit["full_tol"].sum()),
           "share_exact": round(float(lit["full_exact"].mean()), 4) if len(lit) else 0.0,
           "share_tol": round(float(lit["full_tol"].mean()), 4) if len(lit) else 0.0,
           "by_year": {y: {"sessions": int(len(g)), "share_exact": round(float(g["full_exact"].mean()), 3),
                           "share_tol": round(float(g["full_tol"].mean()), 3)}
                       for y, g in lit.groupby(lit.index.str[:4])}}
    return out, tab


def roll_checks(frames: dict, rolls: dict) -> list:
    start_t, end_t = START_T, END_T
    out = []
    for r in rolls["rolls"]:
        if not (start_t < r["switch_t"] <= end_t):
            continue
        a, b = frames.get(r["from"]), frames.get(r["to"])
        row = {"from": r["from"], "to": r["to"], "switch_et": r.get("switch_et"), "gap_json": r["gap"], "method": r.get("method"),
               "open_jump_json": r.get("open_jump")}
        if a is None or b is None or a.empty or b.empty:
            row["status"] = "missing contract"
            out.append(row)
            continue
        old = a[a["time"] < r["switch_t"]]
        new = b[b["time"] >= r["switch_t"]]
        if len(old) and len(new):
            row["open_jump_nt"] = round(float(new["open"].iloc[0] - old["close"].iloc[-1]), 2)
        w = a[(a["time"] >= r["switch_t"] - 3 * 86400) & (a["time"] < r["switch_t"])][["time", "close"]].merge(
            b[["time", "close"]], on="time", suffixes=("_from", "_to"))
        if len(w):
            row["spread_nt"] = round(float(np.median(w["close_to"] - w["close_from"])), 2)
            row["spread_minutes"] = int(len(w))
        unc = max(4.0, float(r.get("uncertainty") or 0))
        bad = ("spread_nt" in row and abs(row["spread_nt"] - r["gap"]) > unc)
        row["status"] = "check" if bad else ("ok" if "spread_nt" in row else "no common minutes")
        out.append(row)
    return out


def missing_minutes(m1: pd.DataFrame, ref5: pd.DataFrame) -> dict:
    """Minutes expected = 5 per reference 5m bar (2021-10-17 .. 2025-12-28); present = NT minutes inside those windows."""
    r5 = ref5[(ref5["time"] >= START_T) & (ref5["time"] < END_T)]
    exp = pd.Series(5, index=r5["time"].values)
    have = (m1[(m1["time"] >= START_T) & (m1["time"] < END_T)]["time"] // 300 * 300).value_counts()
    have = have.reindex(exp.index).fillna(0).clip(upper=5)
    days = pd.Series(da.tday_of(exp.index.values), index=exp.index)
    per = pd.DataFrame({"exp": exp, "have": have, "day": days}).groupby("day").sum()
    per["missing"] = per["exp"] - per["have"]
    per["share"] = per["missing"] / per["exp"]
    worst = per.sort_values("missing", ascending=False).head(10)
    return {"expected": int(per["exp"].sum()), "missing": int(per["missing"].sum()),
            "missing_share": round(float(per["missing"].sum() / per["exp"].sum()), 4) if len(per) else 1.0,
            "sessions_over_1pct": int((per["share"] > 0.01).sum()), "sessions": int(len(per)),
            "worst": [[d, int(x.missing), round(float(x.share), 3)] for d, x in worst.iterrows() if x.missing > 0]}


# ------------------------------------------------------------------------------------------------------------ build
def build(src_dirs, tz="auto", out=OUT, check=CHECK, rolls_path=ROLLS, ref5_path=REF5, ref1_path=REF1, write=True) -> dict:
    rolls = json.load(open(rolls_path, encoding="utf-8"))
    ref5 = da.read_bars(ref5_path)
    ref1 = da.read_bars(ref1_path) if ref1_path and os.path.exists(ref1_path) else None
    raws, notes = load_src(src_dirs)
    if not raws:
        return {"status": "NO DATA", "say": f"no NQ contract files in {', '.join(src_dirs)}", "notes": notes}
    shift = 60
    tz_rows = []
    if any(r["kind"] == "close_local" for r in raws.values()):
        if tz == "auto":
            tz, shift, tz_rows = detect_tz(raws, ref5, rolls)
    hyg = {"rows_in": 0, "duplicates": 0, "off_grid": 0, "dropped_by_sanitize": 0}
    frames = {}
    for c, r in raws.items():
        f = to_open_utc(r, tz, shift)
        hyg["rows_in"] += len(r["df"])
        hyg["duplicates"] += int(f["time"].duplicated().sum())
        hyg["off_grid"] += int((f["time"] % 60 != 0).sum())
        n0 = len(f.drop_duplicates("time"))
        f = da.sanitize(f.sort_values("time"), 60)
        hyg["dropped_by_sanitize"] += n0 - len(f)
        frames[c] = f.sort_values("time").reset_index(drop=True)
    segs = segments(rolls)
    raw_all, missing = stitch(frames, segs)
    adj = back_adjust(raw_all, rolls)
    research = adj[adj["time"] < END_T]
    rb = rebuild(research, ref5)
    cov, _tab = coverage(rb, ref5)
    rbm = rb.assign(month=pd.to_datetime(rb.index, unit="s", utc=True).tz_convert(ET).strftime("%Y-%m")) if len(rb) else rb
    by_month = {m: [int(len(g)), round(float(g["same"].mean()), 3), round(float(g["tick"].mean()), 3), round(float(g["pt"].mean()), 3)]
                for m, g in rbm.groupby("month")} if len(rb) else {}
    ref_windows = int(((ref5["time"] >= START_T) & (ref5["time"] < END_T)).sum())
    res = {
        "v": 1, "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {"contracts": sorted(raws), "kinds": sorted({r["kind"] for r in raws.values()}), "tz": tz, "stamp_shift_s": shift,
                   "tz_candidates": tz_rows, "missing_contracts": missing, "notes": notes},
        "research_file": {"path": os.path.relpath(out, ROOT), "rows": int(len(research)),
                          "first_utc": int(research["time"].min()) if len(research) else None,
                          "last_utc": int(research["time"].max()) if len(research) else None, "ends_before_utc": END_T},
        "check1_overlap_tv_1m": overlap_check(adj, ref1),
        "check2_rebuild_5m": {"ref_windows": ref_windows, "full_windows": int(len(rb)),
                              "exact": round(float(rb["same"].mean()), 4) if len(rb) else 0.0,
                              "within_1_tick": round(float(rb["tick"].mean()), 4) if len(rb) else 0.0,
                              "within_1_pt": round(float(rb["pt"].mean()), 4) if len(rb) else 0.0,
                              "by_month [windows, exact, tick, pt]": by_month},
        "check3_lit_sessions_on_1m": cov,
        "check4_rolls": roll_checks(frames, rolls),
        "check5_missing_minutes": {**missing_minutes(research, ref5), **hyg},
    }
    res["gate"] = gate(res)
    if write:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        w = research[COLS].copy()
        for c in ("open", "high", "low", "close"):
            w[c] = w[c].round(2)
        w["volume"] = w["volume"].fillna(0).round().astype("int64")
        w.to_csv(out, index=False)
        os.makedirs(os.path.dirname(check), exist_ok=True)
        json.dump(res, open(check, "w", encoding="utf-8"), indent=1)
    return res


def gate(res: dict) -> dict:
    """Which validation run is primary (DATA_REQUEST section 5), before any LIT number is seen."""
    cov = res["check3_lit_sessions_on_1m"]
    if cov["share_exact"] >= GATE_COVER:
        g = {"status": "READY", "primary": "exact", "say": f"{cov['share_exact']:.0%} of 2021-25 sessions trade on 1m (exact rule)"}
    elif cov["share_tol"] >= GATE_COVER:
        g = {"status": "READY", "primary": "tol", "say": f"exact rule only {cov['share_exact']:.0%}; with the live 1-pt tolerance "
                                                          f"{cov['share_tol']:.0%}: the --tol 1.0 run is primary"}
    else:
        g = {"status": "DATA INSUFFICIENT", "primary": None,
             "say": f"only {cov['share_exact']:.0%} (exact) / {cov['share_tol']:.0%} (1-pt) of 2021-25 sessions on 1m; need {GATE_COVER:.0%}"}
    ov = res["check1_overlap_tv_1m"]
    if ov.get("minutes") and ov.get("all4_equal", 1) < 0.9:
        g["warn"] = f"NinjaTrader 1m equals TradingView 1m on only {ov['all4_equal']:.0%} of overlap minutes"
    return g


# ------------------------------------------------------------------------------------------------------------ verdict
def verdict(check: dict | None, exact: dict | None, tol: dict | None) -> dict:
    """DATA_REQUEST.md section 5, fixed before any 2021-25 1m data existed."""
    if not check:
        return {"verdict": "NO DATA", "say": "run build first"}
    g = check.get("gate") or gate(check)
    res = {"exact": exact, "tol": tol}.get(g.get("primary"))
    if g["status"] != "READY":
        return {"verdict": "DATA INSUFFICIENT", "say": g.get("say", "")}
    if res is None:
        return {"verdict": "NO RUN", "say": f"the primary validation run ({g['primary']}) is missing: run `all`"}
    V = res["variants"]
    L1, L5 = V["L1"], V["L5"]
    a, b = L1["2021-25"], L5["2021-25"]
    pr = res["paired"]["resolution_L1_minus_L5"].get("2021-25") or {}
    beats = [y for y in ("2022", "2023", "2024", "2025") if L1[y]["net"] > L5[y]["net"]]
    lo = (pr.get("ci90_per_month") or [None, None])[0]
    if a["pf"] >= 1.3 and lo is not None and lo > 0 and len(beats) >= 3:
        v = "VALIDATED"
    elif a["pf"] < 1.1 or (pr.get("per_month_diff") is not None and pr["per_month_diff"] <= 0):
        v = "REJECTED"
    else:
        v = "MIXED"
    out = {"verdict": v, "primary_run": g["primary"],
           "say": (f"L1 2021-25: {a['trades']} trades, PF {a['pf']}, {a['net']:+,} $ ({a['per_month']:+,}/mo); 5m only PF {b['pf']}, "
                   f"{b['net']:+,} $; 1m minus 5m {pr.get('per_month_diff')}/mo (90% {pr.get('ci90_per_month')}); 1m beats 5m in "
                   f"{len(beats)} of 2022-25 ({', '.join(beats) or 'none'})"),
           "rule": "VALIDATED: PF >= 1.3 and paired 90% low > 0 and beats 5m in >= 3 of 2022-25; REJECTED: PF < 1.1 or paired <= 0; else MIXED"}
    c26 = L1.get("2026 all", {})
    if (c26.get("trades"), c26.get("net")) != (130, 42120):
        out["warn"] = f"2026 changed ({c26.get('trades')} trades, {c26.get('net')} $; baseline 130, +42,120): check the file's end"
    return out


def _load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["build", "verdict", "all"])
    ap.add_argument("--src", action="append")
    ap.add_argument("--tz", default="auto")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--check", default=CHECK)
    ap.add_argument("--rolls", default=ROLLS)
    ap.add_argument("--ref5", default=REF5)
    ap.add_argument("--ref1", default=REF1)
    a = ap.parse_args(argv)
    srcs = a.src or [d for d in (SRC, NT_EXPORT) if os.path.isdir(d)] or [SRC]
    if a.cmd in ("build", "all"):
        r = build(srcs, a.tz, a.out, a.check, a.rolls, a.ref5, a.ref1)
        if r.get("status") == "NO DATA":
            print("NO DATA:", r["say"])
            return 2
        c2, c3 = r["check2_rebuild_5m"], r["check3_lit_sessions_on_1m"]
        print(f"contracts {len(r['inputs']['contracts'])} (missing {r['inputs']['missing_contracts'] or 'none'}), tz {r['inputs']['tz']}, "
              f"rows {r['research_file']['rows']:,}")
        print(f"1 overlap vs TradingView 1m: {r['check1_overlap_tv_1m']}")
        print(f"2 5m rebuilt: exact {c2['exact']:.1%}, 1 tick {c2['within_1_tick']:.1%}, 1 pt {c2['within_1_pt']:.1%} "
              f"({c2['full_windows']:,} of {c2['ref_windows']:,} windows)")
        print(f"3 LIT sessions on 1m: exact {c3['share_exact']:.1%}, 1-pt {c3['share_tol']:.1%} of {c3['sessions']}")
        print(f"4 rolls: {sum(x['status'] == 'ok' for x in r['check4_rolls'])} ok of {len(r['check4_rolls'])}")
        print(f"5 missing minutes: {r['check5_missing_minutes']['missing_share']:.2%}")
        print("GATE:", r["gate"])
        if a.cmd == "build":
            return 0 if r["gate"]["status"] == "READY" else 1
        for extra in ([], ["--tol", "1.0"]):
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "aegis_litbase.py"), "--ltf", "NQNT"] + extra,
                           check=True, cwd=ROOT)
    v = verdict(_load(a.check), _load(os.path.join(RUNS, "nt_NQNT", "results.json")), _load(os.path.join(RUNS, "nt_NQNT_tol1", "results.json")))
    print("VERDICT:", json.dumps(v, indent=1))
    json.dump(v, open(os.path.join(RUNS, "nt_verdict.json"), "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
