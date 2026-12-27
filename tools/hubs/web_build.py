"""Data hub `web` (d-web, wave 12-26): how tightly NQ is tied to 12 other markets, and how those ties change.

    python -X utf8 tools/hubs/web_build.py [--out tools/web_public/nq/hubs/web.json] [--offline]

NQ comes from data/NQ_5m.csv only (futures; the 4 PM ET price of each session). The 12 markets are official daily values from FRED
(fredgraph.csv, no key): S&P 500, Dow, chip stocks, VIX, 10-year and 2-year yields, inflation priced in, junk-bond spread, dollar, yen,
oil, bitcoin. A thread = the correlation of the daily moves over the last 60 sessions; one picture a week since the end of 2021.
With 60 days, anything inside about +/-0.25 can be plain chance: the page calls that thread "slack".
Known limits, said on the page: the dollar and the yen are noon prices, oil is an afternoon price, bitcoin's day ends in the evening;
the junk-bond series starts Dec 2023. A thread says two markets moved together, never why, and not what comes next.
One question asked of it, fixed before the run: does a TIGHT web (average tie in the top third of everything seen until then, at least
250 sessions) come before a bigger or worse month for NQ than a LOOSE one (bottom third)? Scored on the next 20 sessions, every 20th
session only so no day counts twice: share of months NQ rose, and the average 9:30-4 range against the 60 sessions before. Two checks,
p by shuffling 5,000 times, both counted; the ties are taken one week late because the dollar, the yen and oil are published weekly.
--offline (or a failed fetch) keeps the last good file. Only derived numbers are written, never the source series.
tools/hubs/mood_build.py imports the loaders below."""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import sys
import tempfile
import time
import urllib.request

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "web.json")
ET = "America/New_York"
WIN, MIN_OK, SLACK = 60, 45, 0.25
START = "2021-10-18"
URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=%s"
# round the web in this order, neighbours that belong together side by side. kind: pct = percent change, bp = change in basis points
# risk: +1 = it usually rises when people reach for risk (used by the mood hub's fixed-sign check only)
MARKETS = [
    dict(k="spx", id="SP500", n="S&P 500", s="S&P", kind="pct", g="stocks", risk=1, up="the S&P 500 rises"),
    dict(k="sox", id="NASDAQSOX", n="Chip stocks", s="Chips", kind="pct", g="stocks", risk=1, up="chip stocks rise"),
    dict(k="btc", id="CBBTCUSD", n="Bitcoin", s="Bitcoin", kind="pct", g="money", risk=1, up="bitcoin rises"),
    dict(k="oil", id="DCOILWTICO", n="Oil", s="Oil", kind="pct", g="goods", risk=1, up="oil rises"),
    dict(k="infl", id="T10YIE", n="Inflation priced in", s="Inflation", kind="bp", g="rates", risk=1, up="priced-in inflation rises"),
    dict(k="y10", id="DGS10", n="10-year yield", s="10-year", kind="bp", g="rates", risk=1, up="the 10-year yield rises"),
    dict(k="y2", id="DGS2", n="2-year yield", s="2-year", kind="bp", g="rates", risk=1, up="the 2-year yield rises"),
    dict(k="yen", id="DEXJPUS", n="Dollar in yen", s="Yen", kind="pct", g="money", risk=1, up="the dollar buys more yen"),
    dict(k="usd", id="DTWEXBGS", n="Dollar", s="Dollar", kind="pct", g="money", risk=-1, up="the dollar rises"),
    dict(k="hy", id="BAMLH0A0HYM2", n="Junk-bond spread", s="Junk bonds", kind="bp", g="fear", risk=-1, up="junk-bond stress rises"),
    dict(k="vix", id="VIXCLS", n="VIX", s="VIX", kind="pct", g="fear", risk=-1, up="the VIX rises"),
    dict(k="dow", id="DJIA", n="Dow", s="Dow", kind="pct", g="stocks", risk=1, up="the Dow rises"),
]


PLAIN = {"hy": "junk-bond stress", "usd": "the dollar", "btc": "bitcoin", "oil": "oil", "infl": "priced-in inflation", "yen": "the dollar in yen"}      # headline words


def fetch(sid: str, start: str = "2016-01-01") -> pd.Series:
    """One FRED series as a date-indexed Series. Cached 6 hours in the temp folder so the two hubs share one download."""
    p = os.path.join(tempfile.gettempdir(), f"olympus_fred_{sid}_{start}.csv")
    if not (os.path.exists(p) and time.time() - os.path.getmtime(p) < 6 * 3600):
        for go in range(5):
            try:
                req = urllib.request.Request(URL % (sid, start), headers={"User-Agent": "Mozilla/5.0 (data page builder)", "Accept": "text/csv,*/*"})
                txt = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
                if not txt.startswith("observation_date") or txt.count("\n") < 50:
                    raise ValueError(f"{sid}: not a data file")
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(txt)
                break
            except Exception:  # noqa: BLE001
                if go == 4:
                    raise
                time.sleep(3 * (go + 1))
        time.sleep(0.4)
    with open(p, encoding="utf-8") as fh:
        d = pd.read_csv(io.StringIO(fh.read()))
    s = pd.to_numeric(d.iloc[:, 1], errors="coerce")
    s.index = pd.to_datetime(d.iloc[:, 0]).dt.strftime("%Y-%m-%d")
    return s.dropna()


def nq_days(path: str | None = None) -> pd.DataFrame:
    """One row per regular session from NQ 5-minute bars: 9:30 open, high, low, and the 4 PM price (short days left out)."""
    d = pd.read_csv(path or os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert(ET)
    m = t.dt.hour * 60 + t.dt.minute
    r = d[(m >= 570) & (m < 960)].assign(day=t.dt.strftime("%Y-%m-%d"), m=m)
    g = r.groupby("day")
    x = pd.DataFrame({"o": g["open"].first(), "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].last(), "last": g["m"].max()})
    return x[x["last"] == 955].drop(columns="last")


def moves(days, series: dict) -> pd.DataFrame:
    """Each market's move from session to session on NQ's own days (percent, or basis points). A day with no value gives no move."""
    out = {}
    for m in MARKETS:
        s = series[m["k"]].reindex(days)
        out[m["k"]] = (s / s.shift(1) - 1) * 100 if m["kind"] == "pct" else (s - s.shift(1)) * 100
    return pd.DataFrame(out, index=days).replace([np.inf, -np.inf], np.nan)


def rcorr(a: pd.Series, b: pd.Series, win: int = WIN) -> pd.Series:
    return a.rolling(win, min_periods=MIN_OK).corr(b)


def load(offline_series: dict | None = None):
    ser = offline_series or {m["k"]: fetch(m["id"]) for m in MARKETS}
    return ser


def _i(v):
    return None if v is None or not np.isfinite(v) else int(round(v * 100))


def build(nq: pd.DataFrame, ser: dict, now: str | None = None) -> dict:
    # the last day most markets have reported: the slow ones (the dollar and the yen come weekly) use the days they have
    last = sorted(ser[m["k"]].index[-1] for m in MARKETS)[len(MARKETS) // 2]
    nq = nq[(nq.index >= START) & (nq.index <= last)]
    days = list(nq.index)
    mv = moves(days, ser)
    r = (nq["c"] / nq["c"].shift(1) - 1) * 100
    ks = [m["k"] for m in MARKETS]
    C = pd.DataFrame({k: rcorr(mv[k], r) for k in ks})
    ring = pd.DataFrame({k: rcorr(mv[k], mv[ks[(i + 1) % len(ks)]]) for i, k in enumerate(ks)})
    idx = [i for i in range(len(days) - 1, WIN, -5)][::-1]
    frames = [[days[i], [_i(C[k].iloc[i]) for k in ks], [_i(ring[k].iloc[i]) for k in ks]] for i in idx]
    # the average tie leaves junk bonds out: that series starts later and its strong tie would lift the average on the day it joins
    # (found after the first run; the month question was run once with it and once without: no difference between months either way)
    all_yrs = C.drop(columns="hy").abs()
    avg = all_yrs.mean(axis=1).where(all_yrs.notna().sum(axis=1) >= 8)
    pull = [_i(avg.iloc[i]) for i in idx]
    sd_nq = r.iloc[-WIN:].std()
    px = float(nq["c"].iloc[-1])
    month = tight_month(avg, nq)
    rows = []
    for m in MARKETS:
        k, c = m["k"], C[m["k"]]
        v, h = float(c.iloc[-1]), c.dropna()
        flips = int((np.sign(h[h.abs() >= SLACK]).diff().abs() > 0).sum())
        q = float(c.iloc[-64]) if len(c) > 64 and np.isfinite(c.iloc[-64]) else None
        rows.append(dict(k=k, n=m["n"], s=m["s"], g=m["g"], up=m["up"], unit="%" if m["kind"] == "pct" else "bp", r=_i(v), was=_i(q) if q is not None else None,
                         lo=_i(h.min()), hi=_i(h.max()), avg=_i(h.mean()), tighter=int(round((h.abs() <= abs(v)).mean() * 100)),
                         slack=int(round((h.abs() < SLACK).mean() * 100)), flips=flips, since=h.index[0], n_days=int(len(h)),
                         typ=round(float(mv[k].iloc[-WIN:].std()), 2), nq_pts=int(round(v * sd_nq / 100 * px)), to=ser[k].index[-1],
                         last=None if not np.isfinite(mv[k].dropna().iloc[-1]) else round(float(mv[k].dropna().iloc[-1]), 2)))
    # does a tie hold? the tie now against the tie over the NEXT 60 sessions (the two windows share no day)
    hold = {}
    for k in ks:
        a, b = C[k].iloc[:-WIN].values, C[k].shift(-WIN).iloc[:-WIN].values
        ok = np.isfinite(a) & np.isfinite(b) & (np.abs(a) >= SLACK)
        hold[k] = [int(round(100 * np.mean((np.sign(a[ok]) == np.sign(b[ok])) & (np.abs(b[ok]) >= SLACK)))) if ok.sum() >= 60 else None, int(ok.sum())]
    for w in rows:
        w["hold"], w["hold_n"] = hold[w["k"]]
    out = [w for w in rows if w["g"] != "stocks" and w["k"] != "vix"]        # the interesting threads: not the ones that are stocks themselves
    tight = max(out, key=lambda w: abs(w["r"]))
    odd = max(out, key=lambda w: abs(w["r"] - w["avg"]))
    side = "the same way as" if tight["r"] > 0 else "against"
    one = (f"Outside stocks, NQ is tied most to {PLAIN.get(tight['k']) or 'the ' + _low(tight['n'])}: when it rises by a normal day's move, NQ has "
           f"{'gained' if tight['r'] > 0 else 'lost'} about {abs(tight['nq_pts']):,} points.") if abs(tight["r"]) >= SLACK * 100 else \
        "Right now nothing outside stocks is really tied to NQ: every one of those threads is slack."
    return dict(id="web", asof=days[-1], built=now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), headline=one, win=WIN, slack=int(SLACK * 100),
                source="FRED daily values (St. Louis Fed); NQ futures 5-minute bars, 4 PM price", first=frames[0][0], sessions=len(days),
                pull=pull, tight=tight["k"], odd=odd["k"], side=side, month=month, markets=rows, frames=frames)


def tight_month(pull: pd.Series, nq: pd.DataFrame, step: int = 20) -> dict:
    """The question in the docstring: the month after a tight web against the month after a loose one."""
    pull, c = pull.shift(5), nq["c"].values
    rng = ((nq["h"] - nq["l"]) / nq["c"]).values
    P, hi, lo = pull.values, pull.expanding(250).quantile(2 / 3).values, pull.expanding(250).quantile(1 / 3).values
    T, L = [], []
    for i in range(int(np.argmax(np.isfinite(hi))) if np.isfinite(hi).any() else len(c), len(c) - step, step):
        row = (c[i + step] > c[i], rng[i + 1:i + 1 + step].mean() / rng[i - 59:i + 1].mean())
        if P[i] >= hi[i]:
            T.append(row)
        elif P[i] <= lo[i]:
            L.append(row)
    out = dict(tight=dict(n=len(T), up=int(sum(x[0] for x in T))), loose=dict(n=len(L), up=int(sum(x[0] for x in L))))
    if min(len(T), len(L)) >= 5:
        gen, a, k = np.random.default_rng(1226), np.array(T + L, float), len(T)
        gap = lambda q: q[:k].mean(axis=0) - q[k:].mean(axis=0)  # noqa: E731
        g = gap(a)
        far = np.mean([np.abs(gap(gen.permutation(a))) >= np.abs(g) - 1e-12 for _ in range(5000)], axis=0)
        out["tight"]["rng"], out["loose"]["rng"] = round(float(a[:k, 1].mean()), 3), round(float(a[k:, 1].mean()), 3)
        out["p_up"], out["p_rng"] = round(min(1, float(far[0]) * 2), 3), round(min(1, float(far[1]) * 2), 3)
    return out


def _low(n):
    return n if n[:3] in ("S&P", "VIX", "Dow") else n[0].lower() + n[1:]


def save(doc: dict, path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        fh.write("\n")


def run(name, make, out, offline) -> int:
    """Build and write; offline or on any failure the last good file stays and that is said."""
    if offline:
        print(f"{name}: offline, kept {out}" if os.path.exists(out) else f"{name}: offline and no file yet")
        return 0 if os.path.exists(out) else 1
    try:
        doc = make()
    except Exception as e:  # noqa: BLE001
        print(f"{name}: kept the last good file ({e.__class__.__name__}: {e})")
        return 0 if os.path.exists(out) else 1
    save(doc, out)
    print(f"{name}: {out} to {doc['asof']}, {os.path.getsize(out) // 1024} KB. {doc['headline']}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="NQ and 12 markets: the ties")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    return run("web", lambda: build(nq_days(), load()), a.out, a.offline)


if __name__ == "__main__":
    sys.exit(main())
