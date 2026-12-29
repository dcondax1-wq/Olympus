"""Which contract is the outside file on? Our own bars change on Monday 18:00 of expiry week. The file changed, up to 2021, on the Thursday evening before (00:00 UTC, 8 days before expiry), and in
2017-19 it flips back and forth for some hours. Found by the check of PREREG.md on 12-29, before any old result was read. Prices only; no strategy is looked at here.
How the date is known: a free search over all minutes of 12 days picked that same evening in all 14 quarters from Sep 2016 to Dec 2019, and our own bars show it for Dec 2021. In 2020-21 the
gap is a few points only (rates near zero), so a wrong date there would cost a few points on two days a quarter.
    python -X utf8 contracts.py FILE.parquet"""
import os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "night1228", "oldyears"))
import numpy as np, pandas as pd
import clean
C, FLIPS = ["open", "high", "low", "close"], 8.0      # under 8 points a flip cannot be told from a price move, and does no harm


def expiries(a, b): return [f for y in range(a, b + 1) for m in (3, 6, 9, 12) for f in [pd.Timestamp(y, m, 1) + pd.Timedelta(days=(4 - pd.Timestamp(y, m, 1).dayofweek) % 7 + 14)]]
def et(day, h): return int((day + pd.Timedelta(hours=h)).tz_localize(clean.NYT).timestamp())
def file_change(day): return int((day - pd.Timedelta(days=7)).tz_localize("UTC").timestamp())      # Friday 00:00 UTC = Thursday evening in New York
def monday(day): return et(day - pd.Timedelta(days=4), 18)


def change_days(years=(2016, 2021)): return {str((day - pd.Timedelta(days=x)).date()) for day in expiries(*years) for x in (7, 4)}      # Friday and Monday, when the file already holds the next contract


def same_contract(root):
    """the bar check of the sealed plan (same limits), on the days both sides hold the same contract"""
    D = os.path.join(clean.REPO, "data"); a, b = clean.unadjust(f"{D}/NQ_5m.csv", f"{D}/NQ_rolls.json"), clean.unadjust(f"{root}/data/NQ_5m.csv", f"{root}/data/NQ_rolls.json"); a, b = (x[(x.time >= clean.OWN_FIRST) & (x.time < et(pd.Timestamp(2021, 12, 31), 17))] for x in (a, b))
    m = a.merge(b, on="time", how="outer", suffixes=("", "_d"), indicator=True); e = pd.to_datetime(m.time, unit="s", utc=True).dt.tz_convert(clean.NYT); mod = e.dt.hour * 60 + e.dt.minute; day = e.dt.strftime("%Y-%m-%d"); m = m[(mod >= 570) & (mod < 960) & ~day.isin(change_days())]; y = m[m._merge == "both"]
    J = dict(in_both_pct=round(100 * len(y) / len(m), 2), within_1_tick_pct={c: round(100 * float(((y[c] - y[c + "_d"]).abs() <= .25).mean()), 2) for c in C}, volume=round(float((y.volume_d / y.volume.clip(lower=1)).median()), 3)); J["ok"] = bool(J["in_both_pct"] >= 99.5 and min(J["within_1_tick_pct"].values()) >= 97 and .95 <= J["volume"] <= 1.05); return J


def path(t, o, c, g, z):
    """cheapest old/new path from the old contract to the new one, when the new one trades g points higher and the change belongs at z -> (cost, True = new)"""
    j = np.r_[0.0, o[1:] - c[:-1]]; dt = np.r_[60, np.diff(t)]; a = np.abs(j); near = pd.Series(np.where(dt == 60, a, np.nan)).rolling(240, min_periods=20, center=True).mean().bfill().ffill().to_numpy()
    b = np.maximum(near, .2) * np.sqrt(np.minimum(dt / 60, 180)); sw = np.full(len(t), 9.0); sw[np.searchsorted(t, z)] = 0.0; st, up, dn = a / b, np.abs(j - g) / b + sw, np.abs(j + g) / b + sw; n = len(t); A, B = 0.0, 1e18; fa, fb = np.zeros(n, bool), np.zeros(n, bool)
    for i in range(1, n):
        x, y = A + st[i], B + dn[i]; u, v = B + st[i], A + up[i]; fa[i] = y < x; fb[i] = v < u; A, B = min(x, y), min(u, v)
    s = np.zeros(n, bool); k = True
    for i in range(n - 1, -1, -1):
        s[i] = k
        if k and fb[i]: k = False
        elif not k and fa[i]: k = True
    return B, s


def repair(d, years=(2016, 2021)):
    """the file's prices as if it had changed on Monday 18:00 of expiry week -> (frame, [(expiry, gap, flips, minutes moved)])"""
    d = d.copy(); t = d.time.to_numpy(); o, c = d.open.to_numpy(float), d.close.to_numpy(float); P = d[C].to_numpy(float).copy(); L = []
    for day in expiries(*years):
        z, m = file_change(day), monday(day); i, k = np.searchsorted(t, [z - 4 * 86400, et(day - pd.Timedelta(days=1), 17)])
        if i == 0 or t[-1] < m: continue
        q = np.searchsorted(t, z); g = float(np.round((o[q] - c[q - 1]) / .25) * .25); w = slice(i, k); s = t[w] >= z
        if abs(g) >= FLIPS: g, s = min(((*path(t[w], o[w], c[w], x, z), x) for x in g + np.arange(-3, 3.25, .25)), key=lambda r: r[0])[:0:-1]
        r = np.arange(i, k); new = t[r] >= m; P[r[s & ~new]] -= g; P[r[~s & new]] += g; L.append((day, float(g), int(np.abs(np.diff(s.astype(int))).sum()), int((s != new).sum())))
    d[C] = P; return d, L


if __name__ == "__main__":
    q = pd.read_parquet(sys.argv[1], columns=["ts"] + C); d = pd.DataFrame({"time": pd.to_datetime(q.ts, utc=True).astype("datetime64[s, UTC]").astype("int64"), **{x: q[x].astype(float) for x in C}}).sort_values("time").drop_duplicates("time").reset_index(drop=True); d = d[d.time < et(pd.Timestamp(2022, 1, 1), 0)]; r, L = repair(d)
    def odd(x, a, b): y = x[(x.time >= a) & (x.time < b)]; j = np.abs(y.open.to_numpy()[1:] - y.close.to_numpy()[:-1])[np.diff(y.time) == 60]; near = pd.Series(j).rolling(240, min_periods=20, center=True).mean().bfill().ffill(); return int((j > np.maximum(20 * near, 5)).sum())
    print("expiry      gap     flips  minutes moved   minute-to-minute jumps over 20x normal, before -> after")
    for day, g, f, n in L: a, b = file_change(day) - 86400, monday(day) + 3 * 86400; print(day.date(), f"{g:7.2f}  {f:4d}  {n:6d}     {odd(d, a, b):4d} -> {odd(r, a, b)}")
    D = os.path.join(HERE, "..", "..", "data"); own = pd.read_csv(f"{D}/NQ_1m.csv"); print("our own minutes start", pd.Timestamp(int(own.time.min()), unit="s"))
    own = clean.unadjust(f"{D}/NQ_5m.csv", f"{D}/NQ_rolls.json"); z = monday(pd.Timestamp(2021, 12, 17)); own = own[(own.time >= z - 5 * 86400) & (own.time < z)]
    for n, x in (("before", d), ("after", r)): f = x.assign(time=x.time // 300 * 300).groupby("time").close.last().rename("f"); m = own.merge(f, left_on="time", right_index=True); print("Dec 2021, the five days before our change, same close as ours within 1 tick,", n, f"{100 * float((np.abs(m.close - m.f) <= .25).mean()):.1f}%")
