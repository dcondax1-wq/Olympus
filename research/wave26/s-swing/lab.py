"""s-swing: hold-for-days rules against simply holding. numpy + pandas only. See PREREG.md for every rule, cost and pass bar.

Convention: w[i] = share of the money invested from close i-1 to close i, so the day's growth is 1 + w[i]*r[i] + (1-w[i])*rf[i] - costs.
A state known at close i is traded at close i+1 (lag=1, the main case), so it earns from w[i+2]; lag=0 is the same-close sensitivity.
Calendar windows are known in advance: w[i] is simply "session i is in the window".
"""
from __future__ import annotations

import io
import json
import os
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CACHE = os.environ.get("SWING_CACHE") or os.path.join(HERE, "_cache")      # bulk downloads: git-ignored
SERIES = ("NASDAQCOM", "NASDAQXCMP", "NASDAQ100", "NASDAQXNDX", "SP500", "NIKKEI225", "DTB3")
COST, BORROW = 0.0005, 0.01
START = "1972-06-01"                                                        # every rule has its look-back by then


# ------------------------------------------------------------------------------------------------ data
def fred(sid):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, sid + ".csv")
    if not os.path.exists(p):
        rq = urllib.request.Request("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + sid, headers={"User-Agent": "research/1.0"})
        raw = urllib.request.urlopen(rq, timeout=90).read()
        pd.read_csv(io.BytesIO(raw))
        open(p, "wb").write(raw)
    d = pd.read_csv(p)
    d.columns = ["date", "v"]
    s = pd.Series(pd.to_numeric(d.v, errors="coerce").to_numpy(), index=pd.to_datetime(d.date)).dropna()
    return s[s > 0] if sid != "DTB3" else s


def frame(sid, tr=None, rf=True, since=None, div_before=0.0):
    """c = close used for signals, r = total return of the day (dividends where the official index has them), rf = T-bill for the days held."""
    c = fred(sid)
    if since:
        c = c[c.index >= since]
    d = pd.DataFrame({"c": c})
    d["r"] = d.c.pct_change().fillna(0.0)
    days = np.r_[0, np.diff(d.index.to_numpy()).astype("timedelta64[D]").astype(int)]
    has_tr = np.zeros(len(d), bool)
    if tr:
        t = fred(tr).reindex(d.index)
        x = (t / t.shift(1) - 1).to_numpy()
        has_tr = np.isfinite(x) & (np.abs(x - d.r.to_numpy()) < 0.005) & (d.index >= "2005-01-01")
        d.loc[has_tr, "r"] = x[has_tr]
    d.loc[~has_tr, "r"] += div_before * days[~has_tr] / 365
    if rf:
        b = fred("DTB3")
        d["rf"] = b.reindex(b.index.union(d.index)).ffill().reindex(d.index).shift(1).fillna(0).to_numpy() / 100 * days / 365
    else:
        d["rf"] = 0.0
    return d


# ------------------------------------------------------------------------------------------------ rules
def sma(x, n):
    return pd.Series(x).rolling(n).mean().to_numpy()


def rsi(c, n=2):
    ch = np.diff(c, prepend=c[0])
    up, dn = np.maximum(ch, 0), np.maximum(-ch, 0)
    au = pd.Series(up).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    ad = pd.Series(dn).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    return np.where(ad == 0, 100.0, 100 - 100 / (1 + au / np.where(ad == 0, 1, ad)))


def latch(enter, leave):
    """1 from an enter day until a leave day (enter wins only when flat)."""
    out, on = np.zeros(len(enter)), False
    for i in range(len(enter)):
        on = (not leave[i]) if on else bool(enter[i])
        out[i] = on
    return out


def month_marks(ix):
    """(rank from the start, rank from the end) of each session in its month; the unfinished first / last month never fakes an edge."""
    ym = ix.year * 12 + ix.month
    s = pd.Series(np.arange(len(ix)), index=ym)
    first, size = s.groupby(level=0).transform("min").to_numpy(), s.groupby(level=0).transform("size").to_numpy()
    a = np.arange(len(ix)) - first
    b = size - 1 - a
    head = ym == ym[0]
    a = np.where(head, a + len(pd.bdate_range(ix[0].replace(day=1), ix[0])) - 1, a)
    if len(pd.bdate_range(ix[-1], ix[-1] + pd.offsets.MonthEnd(0))) > 1:
        tail = ym == ym[-1]
        b = np.where(tail, b + len(pd.bdate_range(ix[-1], ix[-1] + pd.offsets.MonthEnd(0))) - 1, b)
    return a, b


def me_state(ix, cond):
    """Month-end decisions carried through the next month (state known at that close)."""
    _, b = month_marks(ix)
    x = np.where(b == 0, cond.astype(float), np.nan)
    return pd.Series(x).ffill().fillna(0).to_numpy()


def monthly_close(ix, c):
    _, b = month_marks(ix)
    return np.flatnonzero(b == 0)


def state(rule, p, d):
    """State known at each close."""
    c, ix = d.c.to_numpy(), d.index
    if rule in ("T1", "L1"):
        n, k = (p, 1.0) if rule == "T1" else (200, p)
        return np.where(c > np.nan_to_num(sma(c, n), nan=np.inf), k, 0.0)
    if rule in ("T2", "T3"):
        m = monthly_close(ix, c)
        mc, ok = c[m], np.zeros(len(c), bool)
        if rule == "T2":
            ok[m] = mc > np.nan_to_num(sma(mc, p), nan=np.inf)
        else:
            cash = np.cumsum(np.log1p(d.rf.to_numpy()))[m]
            for j in range(p, len(m)):
                ok[m[j]] = np.log(mc[j] / mc[j - p]) > cash[j] - cash[j - p]
        return me_state(ix, ok)
    if rule == "T4":
        a, b = sma(c, p[0]), sma(c, p[1])
        return (np.nan_to_num(a, nan=-1) > np.nan_to_num(b, nan=np.inf)).astype(float)
    if rule == "T5":
        s = pd.Series(c)
        return latch((s >= s.rolling(p[0]).max()).to_numpy(), (s <= s.rolling(p[1]).min()).to_numpy())
    if rule == "V1":
        v = pd.Series(np.log(c)).diff().rolling(20).std().to_numpy() * np.sqrt(252)
        return np.minimum(1.0, np.nan_to_num(p / v, nan=0.0))
    if rule in ("D1", "D2"):
        up = c > np.nan_to_num(sma(c, 200), nan=np.inf)
        if rule == "D1":
            ent = up & (rsi(c) < p)
        else:
            dn = np.r_[False, np.diff(c) < 0]
            ent = up & (pd.Series(dn.astype(int)).rolling(p).sum().to_numpy() == p)
        return latch(ent, c > np.nan_to_num(sma(c, 5), nan=np.inf))
    if rule in ("D3", "D4"):
        if rule == "D3":
            ent, n = c <= pd.Series(c).rolling(252).max().to_numpy() * (1 - p), 252
        else:
            ent, n = np.r_[0, c[1:] / c[:-1] - 1] <= -p, 5
        out, left = np.zeros(len(c)), 0
        for i in range(len(c)):
            if ent[i] and (left == 0 or rule == "D4"):       # D4: a new crash day restarts the 5 sessions; D3 re-checks when its year is up
                left = n + 1
            if left:
                left -= 1
            out[i] = left > 0
        return out
    raise KeyError(rule)


def window(rule, p, ix):
    """Calendar rules: is session i held."""
    m, y4 = ix.month.to_numpy(), ix.year.to_numpy() % 4
    if rule in ("M1", "M3"):
        a, b = month_marks(ix)
        return ((b == 0) | (a < p)).astype(float)
    if rule == "M2":
        return np.isin(m, p).astype(float)
    if rule == "M4":
        return (~np.isin(ix.weekday.to_numpy(), p)).astype(float)
    if rule == "M5":
        return (~np.isin(m, p)).astype(float)
    if rule == "M6":
        return np.isin(y4, p).astype(float)
    raise KeyError(rule)


RULES = {   # id: (name, year published, [main, lower, upper])
    "T1": ("Hold only above the 200-day average", 1992, [200, 150, 250]),
    "T2": ("Hold only above the 10-month average, checked monthly", 2007, [10, 8, 12]),
    "T3": ("Hold only when the last 12 months beat T-bills", 2012, [12, 9, 15]),
    "T4": ("Golden cross: 50-day above 200-day", 1992, [(50, 200), (40, 160), (60, 240)]),
    "T5": ("Buy 55-day highs, sell 20-day lows", 2007, [(55, 20), (40, 15), (70, 25)]),
    "V1": ("Hold less when it gets wild (15% volatility)", 2017, [0.15, 0.12, 0.20]),
    "L1": ("Double size above the 200-day average, else out", 2016, [2.0, 1.5, 3.0]),
    "D1": ("Buy sharp 2-day dips in an uptrend", 2008, [10, 5, 15]),
    "D2": ("Buy 3 red days in an uptrend", 2008, [3, 2, 4]),
    "D3": ("Wait for a 10% drop, then hold a year", 1998, [0.10, 0.05, 0.20]),
    "D4": ("Buy after a -3% day, hold 5 days", 1998, [0.03, 0.02, 0.04]),
    "M1": ("Turn of the month only (4 days)", 1988, [3, 2, 4]),
    "M2": ("November to April only", 2002, [(11, 12, 1, 2, 3, 4), (10, 11, 12, 1, 2, 3, 4), (11, 12, 1, 2, 3, 4, 5)]),
    "M3": ("First half of the month only", 1987, [9, 7, 11]),
    "M4": ("Out on Mondays", 1980, [(0,), (0, 1), (1,)]),
    "M5": ("Out in September", 1998, [(9,), (8, 9), (9, 10)]),
    "M6": ("Only years 3 and 4 of a president's term", 1967, [(3, 0), (3,), (3, 0, 1)]),
    "C1": ("Winter always, summer only above the 200-day", 1998, [200, 150, 250]),
}
CAL = ("M1", "M2", "M3", "M4", "M5", "M6")
VARIANTS = [(r, j) for r in RULES for j in range(3)]


def weights(rule, j, d, lag=1):
    p = RULES[rule][2][j]
    if rule in CAL:
        return window(rule, p, d.index)
    if rule == "C1":
        return np.maximum(window("M2", RULES["M2"][2][0], d.index), weights_raw("T1", p, d, lag))
    return weights_raw(rule, p, d, lag)


def weights_raw(rule, p, d, lag):
    s = state(rule, p, d)
    return np.r_[np.zeros(1 + lag), s[:-(1 + lag)]]


# ------------------------------------------------------------------------------------------------ money
def growth(w, r, rf, cost=COST):
    turn = np.abs(np.diff(w, prepend=w[..., :1])) if w.ndim == 1 else np.abs(w - np.roll(w, 1, axis=-1))
    over = np.maximum(w - 1, 0)
    return w * r + (1 - w) * rf - over * BORROW / 252 - cost * (turn + w * over * np.abs(r))


def curve_stats(g, rf, ix):
    yrs = (ix[-1] - ix[0]).days / 365.25
    eq = np.cumprod(1 + g)
    pk = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    dd = eq / pk - 1
    ex = g - rf
    under = np.zeros(len(eq), int)
    for i in range(len(eq)):
        under[i] = under[i - 1] + 1 if i and dd[i] < -1e-12 else 0
    return {"cagr": float(eq[-1] ** (1 / yrs) - 1), "x": float(eq[-1]), "dd": float(dd.min()),
            "sharpe": float(ex.mean() / ex.std() * np.sqrt(252)) if ex.std() > 0 else 0.0,
            "vol": float(g.std() * np.sqrt(252)), "under_years": float(under.max() / 252)}


def futures(sym, cash, rule=None, j=0, lag=1, slip_ticks=1):
    """Daily $ of 1 micro. The decision is made on the cash index close; the fill is the next futures session's open (18:00).
    lag=1 there means exactly that: known at 16:00, filled at 18:00. rule None = holding."""
    b = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_1d.csv"))
    ix = pd.DatetimeIndex(pd.to_datetime(b.time, unit="s").dt.normalize())
    pv = {"NQ": 2.0, "ES": 5.0}[sym]
    side = 0.95 + slip_ticks * 0.25 * pv
    if rule is None:
        w = np.ones(len(ix))
    elif rule in CAL:
        w = window(rule, RULES[rule][2][j], ix)
    else:
        def held(ru, p):
            s = pd.Series(state(ru, p, cash), index=cash.index)
            k = np.searchsorted(cash.index.to_numpy(), ix.to_numpy(), side="left") - 1      # last cash close strictly before this session
            return s.to_numpy()[k]
        w = np.maximum(window("M2", RULES["M2"][2][0], ix), held("T1", RULES[rule][2][j])) if rule == "C1" else held(rule, RULES[rule][2][j])
    o, c = b.open.to_numpy(float), b.close.to_numpy(float)
    prev_w, prev_c = np.r_[0, w[:-1]], np.r_[o[0], c[:-1]]
    pnl = pv * (prev_w * (o - prev_c) + w * (c - o)) - side * np.abs(w - prev_w)
    rolls = [pd.Timestamp(x["switch_day"]) for x in json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]]
    k = np.isin(ix.to_numpy(), np.array(rolls, dtype="datetime64[ns]"))
    pnl -= np.where(k, 2 * side * np.minimum(w, prev_w), 0)
    pnl[-1] -= side * w[-1]
    return pd.Series(pnl, index=ix), pd.Series(w, index=ix)


def fut_stats(p, w=None):
    eq = p.cumsum().to_numpy()
    mon = p.groupby([p.index.year, p.index.month]).sum()
    return {"net": round(float(p.sum())), "month": round(float(p.sum() / ((p.index[-1] - p.index[0]).days / 30.4375))),
            "dd": round(float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())), "red_months": round(float((mon < 0).mean()), 3),
            "sharpe": round(float(p.mean() / p.std() * np.sqrt(252)), 2) if p.std() > 0 else 0.0,
            "in": None if w is None else round(float((w > 0).mean()), 3)}
