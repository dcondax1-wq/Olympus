"""d-pm: every candidate's trade list in one shape (research only, read only).

    rows = load("IBX")   -> list of dicts {day 'YYYY-MM-DD', entry_t, exit_t, r (net R per micro, costs in), pts (stop pts), mae_r}
    usd_daily(rows, cal, risk=250) -> pd.Series of daily $ at `risk` a trade (zeros on no-trade days)
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FOUNDRY = os.path.join(ROOT, "research", "foundry")
START, END = "2021-10-18", "2026-12-17"
NAMES = ["ATLAS", "IBX", "A-", "RG", "PBIB", "PBOD"]
REF = ["LIT"]
PB = {"PBIB": {"setup": "IB_EXT", "context": "tod", "bin": "1200-1400"},
      "PBOD": {"setup": "OPEN_DRIVE_A", "context": "vixchg", "bin": "flat"}}
MAE_DEFAULT = -0.5          # s-prop / s-funded default open loss (R) when a stream stores none


def _mod(name, path, extra=None):
    if extra and extra not in sys.path:
        sys.path.insert(0, extra)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def funded():
    """s-funded's corrected MFFU sim module (funded.py, with its sprop/ helpers)."""
    if "pm_funded" not in sys.modules:
        F = _mod("pm_funded", os.path.join(FOUNDRY, "s-funded", "funded.py"), os.path.join(FOUNDRY, "s-funded", "sprop"))
        sys.modules["pm_funded"] = F
    return sys.modules["pm_funded"]


def _ts_day(t):
    et = pd.to_datetime(pd.Series(t), unit="s", utc=True).dt.tz_convert("America/New_York")
    return (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").tolist()


def load(name: str) -> list:
    if name == "ATLAS":
        F = funded()
        R = json.load(open(os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")))
        ex = {int(r[R["cols"].index("entry_t")]): int(r[R["cols"].index("exit_t")]) for r in R["rows"]}
        A = json.load(open(os.path.join(FOUNDRY, "s-book", "atlas_refresh", "atlas.json")))
        ex.update({int(x["entry_t"]): int(x["exit_t"]) for x in A["trades"]})
        rows, seen = [], set()
        for x in F.atlas_rows(True):
            # research/anatomy/trades_atlas.json lists 16 entries twice (EMA and MACD firing on the same bar, same outcome);
            # live ATLAS holds ONE position, so the second copy is dropped (d-pm audit item 11)
            if int(x["entry_t"]) in seen:
                continue
            seen.add(int(x["entry_t"]))
            rows.append(dict(x, exit_t=ex.get(int(x["entry_t"]), int(x["entry_t"]) + 3600)))
    elif name == "IBX":
        t = pd.read_csv(os.path.join(FOUNDRY, "s-ibext", "trades_main.csv"))
        rows = [{"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": float(u) / (float(q) * float(rp) * 2.0),
                 "pts": float(rp), "mae_r": min(float(m) / float(rp), 0.0)}
                for d, e, x, u, q, rp, m in zip(t.day, t.entry_t, t.exit_t, t.usd, t.qty, t.risk_pts, t.mae)]
    elif name == "A-":
        t = pd.read_csv(os.path.join(FOUNDRY, "s-combo", "book_trades.csv"))
        t = t[t.member.isin(["O5", "S4-5m", "ACDC"])]
        rows = [{"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": float(r), "pts": float(rp), "mae_r": None}
                for d, e, x, r, rp in zip(t.day, t.entry_t, t.exit_t, t.r, t.risk_pts)]
    elif name == "RG":
        t = pd.read_csv(os.path.join(FOUNDRY, "s-regime-fwd", "main_trades_fixed.csv"))
        rows = [{"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": float(r), "pts": float(p), "mae_r": None}
                for d, e, x, r, p in zip(t.day, t.entry_t, t.exit_t, t.r, t.pts)]
    elif name in PB:
        p = PB[name]
        t = pd.read_csv(os.path.join(ROOT, "research", "discretion", "d-playbook", "trades.csv.gz"))
        t = t[(t.setup == p["setup"]) & (t[p["context"]].astype(str) == p["bin"])]
        rows = [{"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": float(u) / (float(q) * float(rp) * 2.0),
                 "pts": float(rp), "mae_r": None}
                for d, e, x, u, q, rp in zip(t.day, t.entry_t, t.exit_t, t.usd, t.qty, t.risk_pts)]
    elif name == "LIT":
        t = pd.read_csv(os.path.join(ROOT, "research", "discretion", "d-risk", "trades.csv.gz"))
        t = t[t.bot == "lit"]
        rows = [{"day": str(d)[:10], "entry_t": int(e), "exit_t": int(x), "r": float(u) / (float(rp) * 2.0), "pts": float(rp),
                 "mae_r": None} for d, e, x, u, rp in zip(t.day, t.entry_t, t.exit_t, t.usd, t.risk_pts)]
    else:
        raise KeyError(name)
    rows = [r for r in rows if START <= r["day"] <= END and r["pts"] and r["pts"] > 0 and math.isfinite(r["r"])]
    return sorted(rows, key=lambda r: r["entry_t"])


def calendar() -> list:
    """every NQ trading day START..END (s-prop calendar: days with 5m bars)"""
    F = funded()
    days = set(d for d in F.SP.calendar() if START <= d <= END)
    # s-prop's calendar = days with an RTH session; holiday half-days (2023-04-07, 2025-01-09, 2026-04-03) are missing and the
    # trades on them were silently dropped by every MFFU sim (ATLAS -$287, A- -$267, LIT -$422): add every stream's trade days
    for n in NAMES + REF:
        days |= {r["day"] for r in load(n)}
    return sorted(days)


def qty(pts, risk, cap=20):
    return max(1, min(cap, math.floor(risk / (pts * 2.0))))


def trade_usd(rows, risk=250.0, cap=20):
    return np.array([r["r"] * qty(r["pts"], risk, cap) * r["pts"] * 2.0 for r in rows])


def usd_daily(rows, cal, risk=250.0, cap=20) -> pd.Series:
    by = {}
    for r, u in zip(rows, trade_usd(rows, risk, cap)):
        by[r["day"]] = by.get(r["day"], 0.0) + u
    return pd.Series([by.get(d, 0.0) for d in cal], index=pd.Index(cal, name="day"))


if __name__ == "__main__":
    cal = calendar()
    print(len(cal), cal[0], cal[-1])
    for n in NAMES + REF:
        rows = load(n)
        s = usd_daily(rows, cal)
        print(f"{n:6s} trades {len(rows):5d}  {rows[0]['day']}..{rows[-1]['day']}  net ${s.sum():,.0f}  "
              f"2021-25 ${s[:'2025-12-31'].sum():,.0f}  2026 ${s['2026-01-01':].sum():,.0f}")
