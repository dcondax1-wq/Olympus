"""Databento CSV (GLBX.MDP3, ohlcv-1d / ohlcv-1m): raw, never adjusted prices, many symbols in one file -> our own rolls and adjustment.
Symbols: continuous 'GC.n.0' + 'GC.n.1' (the second one gives the price of the next contract on the day before a roll) or single contracts
'GCZ6' (rolled the day after a later contract trades more, never back). Spreads are skipped. Days are Databento's UTC days (00:00 UTC = 19:00
or 20:00 New York); Sunday evening is joined to Monday. The gap at each roll = new minus old close of the same day, added to all older prices."""
import re

import numpy as np
import pandas as pd

from specs import ALIAS

MONTHS = "FGHJKMNQUVXZ"
OHLC = ["open", "high", "low", "close"]


def is_db(columns):
    return {"ts_event", *OHLC} <= set(columns)


def table(f):
    """Any Databento bar table -> time (naive UTC), root, rank / order, id, prices, volume. Prices as decimals or as integers x 1e-9."""
    x = pd.to_numeric(f["ts_event"], errors="coerce")
    t = pd.to_datetime(x, unit="ns") if x.notna().mean() > .9 else pd.to_datetime(f["ts_event"].astype(str), utc=True, format="ISO8601", errors="coerce").dt.tz_localize(None)
    o = pd.DataFrame({"time": t.astype("datetime64[ns]"), "sym": f["symbol"].astype(str).str.strip().str.upper() if "symbol" in f else ""})
    for c in OHLC: o[c] = pd.to_numeric(f[c], errors="coerce")
    o["volume"] = pd.to_numeric(f["volume"], errors="coerce").fillna(0) if "volume" in f else 0.
    o = o[(o["close"].abs() < 9e18)].dropna(subset=["time", "close"])                  # 2^63-1 = 'no price'
    if len(o) and o["close"].abs().median() > 1e5: o[OHLC] /= 1e9
    if "instrument_id" in f: o["iid"] = f["instrument_id"].reindex(o.index).astype(str)
    key, keep = {}, "|".join(sorted(ALIAS, key=len, reverse=True))
    for s in o["sym"].unique():
        m = re.fullmatch(rf"({keep})\.([CNV])\.(\d+)", s)
        if m: key[s] = (ALIAS[m[1]], "cont", int(m[3])); continue
        m = re.fullmatch(rf"({keep})([{MONTHS}])(\d{{1,2}})", s)
        if m: key[s] = (ALIAS[m[1]], "raw", (MONTHS.index(m[2]) + 1, m[3]))
    skipped = sorted(set(o["sym"].unique()) - set(key)); o = o[o["sym"].isin(key)].copy()
    o = o.reset_index(drop=True); order = np.zeros(len(o), "int64"); sym = o["sym"].to_numpy(); year, mon = o["time"].dt.year.to_numpy(), o["time"].dt.month.to_numpy()
    o["root"] = [key[s][0] for s in sym]; o["kind"] = [key[s][1] for s in sym]
    for s, i in o.groupby("sym").indices.items():
        if key[s][1] == "cont": order[i] = key[s][2]; continue
        mo, y = key[s][2]
        if len(y) == 2: order[i] = (2000 + int(y)) * 12 + mo - 1; continue
        full = year[i] + (int(y) - year[i]) % 10                                         # one year digit: the first such year not before the bar
        order[i] = (full + 10 * (full * 12 + mo - 1 < year[i] * 12 + mon[i] - 1)) * 12 + mo - 1
    o["order"] = order
    if "iid" not in o: o["iid"] = ""
    o["id"] = np.where(o["kind"] == "raw", o["order"].astype(str), o["iid"])
    return o, skipped


def days(o):
    d = o["time"].dt.normalize(); return d + pd.to_timedelta(np.where(d.dt.dayofweek == 6, 1, np.where(d.dt.dayofweek == 5, 2, 0)), unit="D")


def front(o):
    """Which contract is held on each day: rank 0 of a continuous file, else the volume roll. o has 'date'."""
    if (o["kind"] == "cont").any():
        z = o[(o["kind"] == "cont") & (o["order"] == 0)]; return z.sort_values("time").groupby("date")["id"].last()
    v = o.groupby(["date", "order"])["volume"].sum().unstack().sort_index(); held, nxt, out = None, None, {}
    for d, r in v.iterrows():
        r = r.dropna()
        if held is None: held = r.idxmax()
        elif nxt is not None: held, nxt = nxt, None
        if held not in r.index: later = r[r.index > held]; held = later.idxmax() if len(later) else held
        out[d] = str(int(held)); later = r[r.index > held]
        if len(later) and later.max() > r.get(held, 0): nxt = later.idxmax()
    return pd.Series(out)


def gaps(o, f):
    """{first day on the new contract: (gap, exact?)}: new - old close on the last day before it that both have (at most a week back)."""
    c = o.sort_values("time").groupby(["date", "id"])["close"].last().unstack(); g = {}; prev = f.shift(1)
    first = o.sort_values("time").groupby(["date", "id"])["open"].first()
    for d in f.index[(f != prev) & prev.notna()]:
        a, b = prev[d], f[d]; z = c.loc[(c.index < d) & (c.index >= d - pd.Timedelta(days=7)), [a, b]].dropna()
        if len(z): g[d] = (float(z[b].iloc[-1] - z[a].iloc[-1]), True)
        else:
            old = c.loc[c.index < d, a].dropna(); g[d] = (float(first[(d, b)] - old.iloc[-1]) if len(old) and (d, b) in first.index else 0., False)
    return g


def shift(index_dates, g):
    s = np.zeros(len(index_dates))
    for d, (x, _) in g.items(): s[index_dates < d] += x
    return s


def daily(o):
    """-> (adjusted frame, raw close by date, rolls, rolls without an exact gap)"""
    o = o.assign(date=days(o)); f = front(o); g = gaps(o, f); x = o[o["id"].to_numpy() == f.reindex(o["date"]).to_numpy()]
    if (x["kind"] == "cont").any(): x = x[x["order"] == 0]
    x = x.sort_values("time").groupby("date"); out = pd.DataFrame({"open": x["open"].first(), "high": x["high"].max(), "low": x["low"].min(), "close": x["close"].last(), "volume": x["volume"].sum()}).astype(float)
    raw = out["close"].copy(); out[OHLC] = out[OHLC].add(shift(out.index.to_numpy(), g), axis=0).round(9); return out, raw, g, sum(not e for _, e in g.values())


def minute(o, dayrows=None):
    """1-minute rows (+ day rows of the same market, for exact gaps) -> 5-minute frame for the day test."""
    o = o.assign(date=days(o)); f = front(o); every = o if dayrows is None or not len(dayrows) else pd.concat([dayrows.assign(date=days(dayrows)), o])
    g = gaps(every, f); x = o[o["id"].to_numpy() == f.reindex(o["date"]).to_numpy()]
    if (x["kind"] == "cont").any(): x = x[x["order"] == 0]
    x = x.sort_values("time").drop_duplicates("time", keep="last"); x = x.assign(**{c: x[c] + s for s in [shift(x["date"].to_numpy(), g)] for c in OHLC})
    sec = (x["time"] - pd.Timestamp("1970-01-01")) // pd.Timedelta(seconds=1); b = x.assign(b=sec // 300 * 300).groupby("b")
    return pd.DataFrame({"time": b["b"].first(), "open": b["open"].first(), "high": b["high"].max(), "low": b["low"].min(), "close": b["close"].last(), "volume": b["volume"].sum()}).reset_index(drop=True), g, sum(not e for _, e in g.values())
