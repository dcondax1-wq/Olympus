"""ROUGH LOOK (PREREG.md part E): rule A on free official data. Never a verdict: not TradingView / NinjaTrader futures files.
Crude, gas: EIA daily NYMEX futures contracts 1-4 (public domain, end 2024-04-05). Euro, yen, pound: Fed H.10 + overnight rate difference. 10-year note: Treasury yield -> bond.
    python -X utf8 research/markets1229/rough.py [folder for the downloads]      -> results/rough.json   (needs: pip install xlrd)"""
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import trend as T  # noqa: E402

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
SRC = {**{x + ".csv": FRED + x for x in ("DEXUSEU", "DEXJPUS", "DEXUSUK", "DGS10", "DGS7", "DTB3", "IRSTCI01USM156N", "IRSTCI01EZM156N", "IRSTCI01JPM156N", "IRSTCI01GBM156N")},
       **{f"RCLC{i}.xls": f"https://www.eia.gov/dnav/pet/hist_xls/RCLC{i}d.xls" for i in (1, 2, 3)}, **{f"RNGC{i}.xls": f"https://www.eia.gov/dnav/ng/hist_xls/RNGC{i}d.xls" for i in (1, 2, 3)}}


def get(d):
    os.makedirs(d, exist_ok=True)
    for f, u in SRC.items():
        p = os.path.join(d, f)
        if not os.path.exists(p):
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-script"}), timeout=60) as r: open(p, "wb").write(r.read())


def fred(d, x):
    f = pd.read_csv(os.path.join(d, x + ".csv")); s = pd.to_numeric(f.iloc[:, 1], errors="coerce"); s.index = pd.to_datetime(f.iloc[:, 0]); return s.dropna()


def expiry(root, y, m):
    """Last trading day of the contract that expires in calendar month y-m (weekdays; US holidays from pandas)."""
    from pandas.tseries.holiday import USFederalHolidayCalendar
    from pandas.tseries.offsets import CustomBusinessDay
    global _B
    if "_B" not in globals(): _B = CustomBusinessDay(holidays=[h for h in USFederalHolidayCalendar().holidays("1982", "2028") if h.month not in (10, 11) or h.day > 20])
    if root == "CL": return pd.Timestamp(y, m, 25) - 3 * _B if _B.is_on_offset(pd.Timestamp(y, m, 25)) else pd.Timestamp(y, m, 25) - 4 * _B
    return pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1) - 3 * _B


def eia(d, root):
    import xlrd
    c = {}
    for i in (1, 2, 3):
        s = xlrd.open_workbook(os.path.join(d, f"R{root}C{i}.xls")).sheet_by_name("Data 1")
        r = [(xlrd.xldate_as_datetime(s.cell_value(k, 0), 0), s.cell_value(k, 1)) for k in range(3, s.nrows) if s.cell_value(k, 1) != ""]
        c[i] = pd.Series([v for _, v in r], index=pd.DatetimeIndex([t for t, _ in r]))
    f = pd.DataFrame(c).dropna(subset=[1, 2]).sort_index(); f = f[~f.index.duplicated()]
    ex = {expiry(root, y, m) for y in range(1983, 2025) for m in range(1, 13)}; days = f.index
    after = np.zeros(len(f), bool)
    for e in ex:                                       # first day after the front contract stopped trading: contract 2 became contract 1
        i = days.searchsorted(e, side="right")
        if 0 < i < len(f) and (days[i] - e).days < 8: after[i] = True
    dp = np.where(after, f[1] - f[2].shift(1), f[2].diff()); naive = f[2].diff()
    x = pd.Series(np.nan_to_num(dp), index=days)
    chk = dict(rolls=int(after.sum()), typical_day=round(float(np.abs(x[~after]).median()), 4), typical_roll_day_ours=round(float(np.abs(x[after]).median()), 4),
               typical_roll_day_if_ignored=round(float(np.abs(naive[after]).median()), 4))
    return x, chk


def load(d):
    out, chk = {}, {}
    for r in ("CL", "NG"): out[r], chk[r] = eia(d, r)
    us = fred(d, "IRSTCI01USM156N"); tb = fred(d, "DTB3")
    for k, x, r, inv in (("6E", "DEXUSEU", "IRSTCI01EZM156N", 0), ("6J", "DEXJPUS", "IRSTCI01JPM156N", 1), ("6B", "DEXUSUK", "IRSTCI01GBM156N", 0)):
        s = fred(d, x); s = 1 / s if inv else s; s = s[s.index >= "1973-03-01"]      # floating rates only
        rf = fred(d, r).reindex(s.index, method="ffill"); ru = us.reindex(s.index, method="ffill"); gap = pd.Series(s.index, index=s.index).diff().dt.days
        carry = ((rf - ru) / 100).shift(1).fillna(0) * s.shift(1) * gap / 365
        out[k] = (s.diff() + carry).fillna(0.)
    y = fred(d, "DGS10") / 100; n = 20; c = y.shift(1); v = 1 + y / 2      # yesterday's par 10-year repriced at today's yield, coupon in, bill out
    price = c / 2 * (1 - v ** -n) / (y / 2) + v ** -n; gap = pd.Series(y.index, index=y.index).diff().dt.days
    out["ZN"] = (100 * (price - 1 + (c - tb.reindex(y.index, method="ffill").shift(1) / 100) * gap / 365)).fillna(0.)
    return {k: pd.DataFrame({"open": s.cumsum(), "close": s.cumsum()}, index=s.index) for k, s in out.items()}, chk


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "official"); get(d); data, chk = load(d)
    P = T.Panel(data, close_fill=True, pv={"ZN": 100.}); R = dict(label="ROUGH LOOK on official data, never a verdict", roll_check=chk, spans={k: [str(f.index[0].date()), str(f.index[-1].date())] for k, f in data.items()})
    R["A1"] = T.judge(P); R["A2"] = T.judge(P, "A2"); R["A1"]["verdict"] = "ROUGH LOOK (no verdict)"
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True); json.dump(R, open(os.path.join(HERE, "results", "rough.json"), "w"), indent=1)
    print(json.dumps(R, indent=1))
