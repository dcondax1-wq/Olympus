"""Lane s-phase: ATLAS members on rebuilt NQ candles. python -X utf8 research/wave26/s-phase/build.py big <10|15> <offset> out.json | true 0 <0-4> out.json | fill <seed or saved fill> <0-4> out.json"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "s-es"))
import gen
CSV = lambda f: pd.read_csv(os.path.join(gen.ROOT, "data", f)); AGG = dict(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), volume=("volume", "sum"))


def stamp(t, off, s):
    """Grid stamp of a candle that starts off minutes late; what trades right after 18:00 ET joins the session's first candle."""
    lab = (t - off * 60) // s * s; et = pd.to_datetime(t, unit="s", utc=True).dt.tz_convert("America/New_York"); mod = et.dt.hour * 60 + et.dt.minute
    return lab.where(~((mod >= 1080) & (mod < 1080 + off)), t // s * s)
def big(minutes, off):
    d = CSV("NQ_5m.csv"); return d.assign(time=stamp(d.time, off, minutes * 60)).groupby("time", as_index=False).agg(**AGG)
def true_minutes():
    """Normal 5m candles before 2026, true 1-minute bars after (the gate's benchmark)."""
    d, m = CSV("NQ_5m.csv"), CSV("NQ_1m.csv"); a = 1767567600; return d[d.time < a], m[m.time >= a]


def fill(seed, neighbours=40):
    """1-minute rows for every 5m candle: a donor candle's inner path, stretched so open, high, low and close are exact."""
    d, m = CSV("NQ_5m.csv"), CSV("NQ_1m.csv"); rng = np.random.default_rng(seed); px = ["open", "high", "low", "close"]
    m = m.assign(b=m.time // 300 * 300, k=m.time % 300 // 60); full = m.groupby("b").k.transform("size") == 5; m = m[full].sort_values("time"); P = m[px].to_numpy(float).reshape(-1, 5, 4); bt = m.b.to_numpy()[::5]
    lo, hi = P[:, :, 2].min(1), P[:, :, 1].max(1); w = hi - lo; ok = w > 0; P, bt, lo, w = P[ok], bt[ok], lo[ok], w[ok]; P = (P - lo[:, None, None]) / w[:, None, None]
    mon = pd.to_datetime(bt, unit="s").strftime("%Y%m").to_numpy(); o, h, l, c = (d[k].to_numpy(float) for k in px); W = np.where(h > l, h - l, 1.); uo, uc = (o - l) / W, (c - l) / W; dm = pd.to_datetime(d.time, unit="s").dt.strftime("%Y%m").to_numpy()
    G = 25; cell = lambda a, b: np.clip((a * G).astype(int), 0, G - 1) * G + np.clip((b * G).astype(int), 0, G - 1); dc, tc = cell(P[:, 0, 0], P[:, 4, 3]), cell(uo, uc); pick = np.full(len(d), -1)
    pools = {}
    for month in set(mon) | {"other"}:                                   # donors of any month but the candle's own
        free = np.flatnonzero(mon != month); pools[month] = {q: free[dc[free] == q] for q in range(G * G)}
    cen = np.stack([P[:, 0, 0], P[:, 4, 3]], 1); key = np.where(np.isin(dm, list(set(mon))), dm, "other")
    for month in set(key):
        for q in np.unique(tc[key == month]):
            t = np.flatnonzero((key == month) & (tc == q)); a = pools[month][q]
            if len(a) < 5: y = np.array([(q // G + .5) / G, (q % G + .5) / G]); free = np.flatnonzero(mon != month); a = free[np.argsort(((cen[free] - y) ** 2).sum(1))[:neighbours]]
            pick[t] = rng.choice(a, len(t))
    D = P[pick].copy(); do, dcl = D[:, 0, 0].copy(), D[:, 4, 3].copy()   # shift the inner path so its ends land exactly on this candle's open and close
    x = np.arange(5) / 5; tilt = lambda f: (uo - do)[:, None] * (1 - f) + (uc - dcl)[:, None] * f
    D[:, :, 0] += tilt(x); D[:, :, 3] += tilt(x + .2); D[:, :, 1:3] += tilt(x + .1)[:, :, None]; D[:, 1:, 0] = np.clip(D[:, 1:, 0], 0, 1); D = np.clip(D, 0, 1); D[:, 0, 0], D[:, 4, 3] = uo, uc
    D[:, :, 1] = np.maximum(D[:, :, 1], np.maximum(D[:, :, 0], D[:, :, 3])); D[:, :, 2] = np.minimum(D[:, :, 2], np.minimum(D[:, :, 0], D[:, :, 3])); r = np.arange(len(d))
    D[r, D[:, :, 1].argmax(1), 1] = 1.; D[r, D[:, :, 2].argmin(1), 2] = 0.; D = np.round((l[:, None, None] + D * W[:, None, None]) * 4) / 4
    return pd.DataFrame({"time": (d.time.to_numpy()[:, None] + np.arange(5) * 60).ravel(), **{k: D[:, :, i].ravel() for i, k in enumerate(px)}, "volume": np.repeat(d.volume.to_numpy() / 5, 5)})


def shift(m, off): return m.assign(time=stamp(m.time, off, 300)).groupby("time", as_index=False).agg(**AGG)
def frame(kind, a, b):
    if kind == "big": return big(int(a), int(b))
    if kind == "true": old, m = true_minutes(); return pd.concat([old, shift(m, int(b))], ignore_index=True)
    return shift(pd.read_pickle(a) if os.path.exists(a) else fill(int(a)), int(b))


if __name__ == "__main__":
    kind, a, b, out = sys.argv[1:5]; frame(kind, a, b).to_csv(out + ".csv", index=False); real = pd.read_csv
    pd.read_csv = lambda f, *x, **k: real(out + ".csv" if str(f).replace(os.sep, "/").endswith("data/NQ_5m.csv") else f, *x, **k)
    from tools import second_md as SM
    ctx = SM.Ctx; SM.Ctx = lambda M, b1=None: ctx(M, "none")             # 5m fills everywhere; the generator's extra 1-minute MACD pass is not used (it fails on 10 / 15 minute candles)
    gen.atlas("NQ", 1.0, out)
