"""s-days facts: one row per session, one true/false column per sit-out cell, each with the clock it is known at (PREREG.md).
No trade result is read here. Research only."""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

SINCE, END = "2021-10-18", "2026-12-22"
CONT_P = ["vix", "vix_chg", "vxn_vix", "vix9d_vix", "vix_vix3m", "gex", "prev_range", "prev_loc", "eff5", "prev_body"]
CONT_A = ["asia_range", "asia_move"]
CONT_O = ["on_range", "gap_abs", "gap", "on_trend", "on_place", "pre_move"]


def prior(name, days, cols, lag=0):
    """Last row dated strictly before each session date (lag = that many rows older)."""
    d = pd.read_csv(os.path.join(ROOT, "data", f"{name}_1d.csv"))
    dt = pd.to_datetime(d["date"]).to_numpy()
    k = np.searchsorted(dt, days.to_numpy(), side="left") - 1 - lag
    age = (days.to_numpy() - dt[np.maximum(k, 0)]) / np.timedelta64(1, "D")
    ok = (k >= 0) & (age <= 6 + lag)
    out = {}
    for c in cols:
        v = pd.to_numeric(d[c], errors="coerce").to_numpy(float)
        out[c] = np.where(ok, v[np.maximum(k, 0)], np.nan)
        out[c + "_1"] = np.where(ok & (k >= 1), v[np.maximum(k - 1, 0)], np.nan)
    return pd.DataFrame(out, index=days)


def facts(gex_lag=0):
    b = H.load_bars("NQ", "5m")
    b = b[b["day"].dt.dayofweek < 5]
    g = b[b.rth].groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("open", "size"),
                                    ih=("high", "idxmax"), il=("low", "idxmin"))
    g = g[g.n >= 30]                                                   # a real cash session (half days stay)
    alld = b.groupby("day").size().index
    days = pd.DatetimeIndex([d for d in alld if d in g.index or d > g.index[-1]])
    g = g.reindex(days)
    rng = g.h - g.l
    adr = rng.shift(1).rolling(20, min_periods=20).mean()
    f = pd.DataFrame(index=days)
    v = prior("VIX", days, ["close"])
    vn = prior("VXN", days, ["close"])
    cb = prior("CBOE_vol", days, ["vix9d", "vix3m"])
    gx = prior("GEX", days, ["gex"], gex_lag)
    f["vix"], f["vix_chg"] = v.close, v.close / v.close_1 - 1
    f["vxn_vix"], f["vix9d_vix"], f["vix_vix3m"] = vn.close / v.close, cb.vix9d / v.close, v.close / cb.vix3m
    f["gex"] = gx.gex
    adr_y = adr.shift(1)                                               # yesterday measured against ITS prior 20 days
    f["prev_range"] = rng.shift(1) / adr_y
    loc = (g.c - g.l) / rng
    f["prev_loc"] = loc.shift(1)
    dc = g.c.diff()
    f["eff5"] = ((g.c - g.c.shift(5)).abs() / dc.abs().rolling(5).sum()).shift(1)
    f["prev_body"] = (g.c - g.o).shift(1) / adr_y
    B = {}
    B["gamma_neg"] = np.where(gx.gex.notna(), gx.gex < 0, False)
    B["gamma_flip"] = gx.gex.notna() & gx.gex_1.notna() & ((gx.gex < 0) != (gx.gex_1 < 0))
    for i, nm in enumerate(("mon", "tue", "wed", "thu", "fri")):
        B[nm] = days.dayofweek == i
    ym = days.to_period("M")                                           # trading days counted from the exchange calendar (weekdays - holidays)
    bd = pd.bdate_range(days[0] - pd.Timedelta(days=40), days[-1] + pd.Timedelta(days=40))
    from pandas.tseries.holiday import AbstractHolidayCalendar, GoodFriday, Holiday, USLaborDay, USMartinLutherKingJr, USMemorialDay, USPresidentsDay, USThanksgivingDay, nearest_workday

    class NYSE(AbstractHolidayCalendar):
        rules = [Holiday("NY", month=1, day=1, observance=lambda d: d + pd.Timedelta(days=1) if d.weekday() == 6 else d), USMartinLutherKingJr,
                 USPresidentsDay, GoodFriday, USMemorialDay, Holiday("Juneteenth", month=6, day=19, start_date="2022-01-01", observance=nearest_workday),
                 Holiday("July4", month=7, day=4, observance=nearest_workday), USLaborDay, USThanksgivingDay,
                 Holiday("Xmas", month=12, day=25, observance=nearest_workday)]
    hol = NYSE().holidays(bd[0], bd[-1])
    td = bd[~bd.isin(hol)]
    s = pd.Series(td, index=td)
    p = td.to_period("M")
    first = pd.Series(s.groupby(p).cumcount().to_numpy() + 1, index=td).reindex(days)
    last = pd.Series(s[::-1].groupby(p[::-1]).cumcount().to_numpy()[::-1] + 1, index=td).reindex(days)
    B["month_first3"], B["month_last3"] = first <= 3, last <= 3
    m1 = pd.DatetimeIndex(ym.to_timestamp())
    third_fri = m1 + pd.to_timedelta((4 - m1.dayofweek) % 7 + 14, unit="D")
    diff = (third_fri - days).days
    B["opex_week"] = (diff >= 0) & (diff <= 4)
    B["after_opex"] = (diff <= -3) & (diff >= -7)
    nxt, prv = days + pd.offsets.BDay(1), days - pd.offsets.BDay(1)
    B["pre_holiday"], B["post_holiday"] = nxt.isin(hol), prv.isin(hol)
    # prior-day type = research/dayclass/DESIGN.md labels without the news class
    ratr = rng.shift(1).rolling(14, min_periods=14).mean()
    big = (rng >= 0.8 * ratr) & ((g.c - g.o).abs() >= 0.5 * rng)
    up, dn = big & (loc >= 0.75) & (g.c > g.o), big & (loc <= 0.25) & (g.c < g.o)
    hi_first = g.ih < g.il
    rev = ~(up | dn) & ((hi_first & (g.h - g.o >= 0.4 * ratr) & (g.c - g.o <= -0.25 * ratr)) |
                        (~hi_first & (g.o - g.l >= 0.4 * ratr) & (g.c - g.o >= 0.25 * ratr)))
    ok = ratr.notna() & rng.notna()
    for nm, x in (("prev_trend_up", up), ("prev_trend_down", dn), ("prev_reversal", rev), ("prev_rotation", ok & ~(up | dn | rev)),
                  ("prev_inside", (g.h < g.h.shift(1)) & (g.l > g.l.shift(1))), ("prev_outside", (g.h > g.h.shift(1)) & (g.l < g.l.shift(1))),
                  ("prev_nr7", rng <= rng.rolling(7).min()), ("three_same", (np.sign(dc).rolling(3).sum().abs() == 3))):
        B[nm] = x.astype(float).shift(1).fillna(0).to_numpy() > 0
    P_keys = list(B)

    pc, ph, pl = g.c.shift(1), g.h.shift(1), g.l.shift(1)
    mm = b["mod"]

    def win(mask):
        w = b[mask].groupby("day").agg(o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last"))
        return w.reindex(days)
    a = win((mm >= 1080) | (mm < 120))
    f["asia_range"], f["asia_move"] = (a.h - a.l) / adr, (a.c - a.o) / adr
    n = win((mm >= 1080) | (mm < 570))
    f["on_range"], f["gap"] = (n.h - n.l) / adr, (n.c - pc) / adr
    f["gap_abs"] = f.gap.abs()
    f["on_trend"], f["on_place"] = (n.c - n.o).abs() / (n.h - n.l), (n.c - n.l) / (n.h - n.l)
    q = win((mm >= 480) & (mm < 570))
    f["pre_move"] = (q.c - q.o).abs() / adr
    B["open_above"], B["open_below"] = n.c > ph, n.c < pl
    B["open_inside"] = (n.c <= ph) & (n.c >= pl)
    B["on_took_both"], B["on_took_none"] = (n.h > ph) & (n.l < pl), (n.h <= ph) & (n.l >= pl)
    return f, {k: np.asarray(v, bool) for k, v in B.items()}, P_keys


def cells(gex_lag=0, q=1 / 3):
    """(frame sessions x cells of bool, clock per cell)."""
    f, B, pk = facts(gex_lag)
    out, clock = {}, {}
    for grp, ck in ((CONT_P, "P"), (CONT_A, "A"), (CONT_O, "O")):
        for c in grp:
            x = f[c]
            r = x.shift(1).rolling(250, min_periods=120)
            out[c + "_low"], out[c + "_high"] = (x < r.quantile(q)), (x > r.quantile(1 - q))
            clock[c + "_low"] = clock[c + "_high"] = ck
    for k, v in B.items():
        out[k], clock[k] = v, "P" if k in pk else "O"
    X = pd.DataFrame(out, index=f.index).astype(bool)
    k = (X.index >= SINCE) & (X.index <= END)
    return X[k], clock


if __name__ == "__main__":
    X, ck = cells()
    print("cells", X.shape[1], "sessions", len(X), {c: sum(v == c for v in ck.values()) for c in "PAO"})
    print((100 * X.mean()).round(1).to_string())
