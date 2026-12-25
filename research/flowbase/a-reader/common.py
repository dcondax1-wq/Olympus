"""a-reader shared pieces: day objects (5m bars + footprint + 1m path), the anonymous case text, features, the outcome."""
from __future__ import annotations
import io, json, os, urllib.request, zipfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
URL = "https://data.binance.vision/data/futures/um/daily"
NBAR, NFP = 24, 4                     # bars shown, footprints shown
ATRN, RMULT = 12, 2.0                 # one risk = 2 x mean true range of the last 12 bars
NQ_COST_USD, NQ_USD_PT = 1.90 + 2 * 0.50, 2.0     # 1 MNQ: $1.90 + 1 tick each fill
CR_TAKER = 0.0005                     # crypto taker fee per side (context only)


# ---------- crypto: one day of trades -> day object ----------
def _get(url):
    for k in range(4):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception:
            if k == 3:
                raise


def crypto_day(sym, day, out):
    """Download, reduce, save. Raw trades never touch the repo and are not kept."""
    fn = os.path.join(out, f"{sym}_{day}.npz")
    if os.path.exists(fn):
        return fn
    z = zipfile.ZipFile(io.BytesIO(_get(f"{URL}/aggTrades/{sym}/{sym}-aggTrades-{day}.zip")))
    raw = z.read(z.namelist()[0])
    head = 0 if raw[:3] == b"agg" else None
    d = pd.read_csv(io.BytesIO(raw), header=head, usecols=[1, 2, 5, 6], names=None if head == 0 else list("apqflmsx"[:7]))
    d.columns = ["p", "q", "ms", "maker"]
    sell = d["maker"].astype(str).str.lower().eq("true").to_numpy()
    p, q = d["p"].to_numpy(float), d["q"].to_numpy(float)
    d0 = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)
    ms = d["ms"].to_numpy(np.int64) - d0
    ok = (ms >= 0) & (ms < 86400000)
    p, q, sell, ms = p[ok], q[ok], sell[ok], ms[ok]
    o = np.argsort(ms, kind="stable"); p, q, sell, ms = p[o], q[o], sell[o], ms[o]
    th = np.quantile(q[ms < 4 * 3600000], .995)            # big = top 0.5% of the first 4 hours (known before any decision)
    m1 = ms // 60000
    g = pd.DataFrame(dict(m=m1, p=p)).groupby("m")["p"].agg(["first", "max", "min", "last"]).reindex(range(1440))
    c = g["last"].ffill()
    for a in ("first", "max", "min"):
        g[a] = g[a].fillna(c)
    b5 = ms // 300000
    sg = np.where(sell, -q, q)
    F = pd.DataFrame(dict(b=b5, v=q, buy=np.where(sell, 0, q), sell=np.where(sell, q, 0), big=np.where(q >= th, sg, 0)))
    V = F.groupby("b").sum().reindex(range(288)).fillna(0)
    tick = float(p[0]) * 1e-4
    k = np.floor(p / tick).astype(np.int64)
    f = pd.DataFrame(dict(b=b5, k=k, s=np.where(sell, q, 0), a=np.where(sell, 0, q))).groupby(["b", "k"]).sum().reset_index()
    kl = zipfile.ZipFile(io.BytesIO(_get(f"{URL}/klines/{sym}/1d/{sym}-1d-{pd.Timestamp(day) - pd.Timedelta(days=1):%Y-%m-%d}.zip")))
    pr = pd.read_csv(io.BytesIO(kl.read(kl.namelist()[0])), header=None).iloc[-1]
    np.savez_compressed(fn, m1=g.to_numpy(float), v=V.to_numpy(float), f=f.to_numpy(float), tick=tick,
                        prev=np.array([float(pr[2]), float(pr[3]), float(pr[4])]))
    return fn


def load_crypto(fn):
    z = np.load(fn)
    m = z["m1"].reshape(288, 5, 4)
    B = pd.DataFrame(dict(o=m[:, 0, 0], h=m[:, :, 1].max(1), l=m[:, :, 2].min(1), c=m[:, 4, 3]))
    B[["vol", "buy", "sell", "big"]] = z["v"]
    f = z["f"]
    return dict(B=B, fp={int(b): g[:, 1:] for b, g in _groups(f)}, tick=float(z["tick"]), prev=z["prev"], s0=0, end=288,
                m1=z["m1"], cost=None)


def _groups(f):
    o = np.argsort(f[:, 0], kind="stable"); f = f[o]
    cut = np.nonzero(np.diff(f[:, 0]))[0] + 1
    return [(x[0, 0], x) for x in np.split(f, cut) if len(x)]


# ---------- NQ: day files -> session objects ----------
def load_nq(pcdays):
    """session date -> day object (18:00 ET the evening before .. 15:55 bar). Needs the prior trading day's full RTH."""
    B, P = [], {}
    for d in sorted(os.listdir(pcdays)):
        x = pd.read_csv(os.path.join(pcdays, d, "of", "NQ_bars5m.csv.gz"))
        f = pd.read_csv(os.path.join(pcdays, d, "of", "NQ_fp5m.csv.gz")).to_numpy(float)
        for b, g in _groups(f):
            r = x.iloc[int(b)]
            P[int(r.t)] = np.column_stack([np.round(r.l / .25) + g[:, 1], g[:, 2], g[:, 3]])   # price tick, sold at bid, bought at ask
        B.append(x)
    B = pd.concat(B).sort_values("t").drop_duplicates("t").reset_index(drop=True)
    t = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["mod"] = t.dt.hour * 60 + t.dt.minute
    B["sess"] = (t.dt.tz_localize(None).dt.normalize() + pd.to_timedelta((B["mod"] >= 1080).astype(int), unit="D")).dt.strftime("%Y-%m-%d")
    B["big"] = B["bth"].fillna(0)
    m = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"), usecols=["time", "open", "high", "low", "close"]).set_index("time")
    out, prev = {}, None
    for s, g in B.groupby("sess", sort=True):
        r = g[(g["mod"] >= 570) & (g["mod"] < 960)]
        full = len(r) == 78
        if full and prev is not None and (g["mod"] >= 1080).sum() >= 70 and (pd.Timestamp(s) - pd.Timestamp(prev[0])).days <= 4:
            x = g[(g["mod"] >= 1080) | (g["mod"] < 960)].reset_index(drop=True)
            gap = abs(x.o.iloc[0] - prev[1])
            out[s] = dict(B=x, fp={i: P[int(tt)] for i, tt in enumerate(x.t) if int(tt) in P}, tick=.25, prev=prev[2], s0=0, end=len(x),
                          m1=m, gap=gap, cost=NQ_COST_USD)
        if full:
            prev = (s, g[g["mod"] < 1020].c.iloc[-1], np.array([r.h.max(), r.l.min(), r.c.iloc[-1]]))
    return out


# ---------- one case ----------
def risk(D, i):
    """Risk in price for a decision after bar i-1 closed (bars 0..i-1 visible)."""
    b = D["B"].iloc[i - ATRN - 1:i]
    pc = b.c.shift(1)
    tr = np.maximum(b.h, pc) - np.minimum(b.l, pc)
    return RMULT * float(tr.iloc[1:].mean())


def outcome(D, i, R):
    """From the next bar's open: which of +R / -R is touched first. Same 5m bar -> 1m path; same minute -> None (case not used)."""
    B = D["B"]; e = float(B.o.iloc[i]); up, dn = e + R, e - R
    for j in range(i, D["end"]):
        h, l = B.h.iloc[j], B.l.iloc[j]
        if h >= up and l <= dn:
            if isinstance(D["m1"], pd.DataFrame):
                t0 = int(B.t.iloc[j]); q = D["m1"].reindex(range(t0, t0 + 300, 60)).dropna().to_numpy()
                if len(q) < 5:
                    return None
                q = q + (B.c.iloc[j] - q[-1, 3])
            else:
                q = D["m1"][j * 5:j * 5 + 5]
            for r in q:
                if r[1] >= up and r[2] <= dn:
                    return None
                if r[1] >= up or r[2] <= dn:
                    return dict(y=int(r[1] >= up), g=1.0 if r[1] >= up else -1.0, bars=j - i + 1, timeout=0)
            return None
        if h >= up or l <= dn:
            return dict(y=int(h >= up), g=1.0 if h >= up else -1.0, bars=j - i + 1, timeout=0)
    g = (float(B.c.iloc[D["end"] - 1]) - e) / R
    return None if g == 0 else dict(y=int(g > 0), g=g, bars=D["end"] - i, timeout=1)


FEATS = ["d1", "d6", "d24", "r6", "r24", "big6", "vwap"]


def view(D, i, m):
    """All numbers a reader may see, in units (100 = the risk, last price = 0, m=-1 mirrors price and swaps buy and sell)."""
    R = risk(D, i); B = D["B"]; b = B.iloc[i - NBAR:i]; last = float(b.c.iloc[-1])
    u = lambda p: m * (np.asarray(p, float) - last) * 100 / R
    s = B.iloc[D["s0"]:i]
    vol = b.vol.to_numpy(float); dl = m * (b.buy - b.sell).to_numpy(float); big = m * b.big.to_numpy(float)
    typ = (s.h + s.l + s.c) / 3
    vw = float((typ * s.vol).sum() / max(s.vol.sum(), 1e-9))
    prof = {}
    for j in range(D["s0"], i):                                    # volume at price since the session start, 10-unit buckets
        q = D["fp"].get(j)
        if q is not None:
            for kk, v in zip(np.round(u((q[:, 0] + .5) * D["tick"]) / 10).astype(int), q[:, 1] + q[:, 2]):
                prof[kk] = prof.get(kk, 0) + v
    hi, lo = u(b.h), u(b.l)
    if m < 0:
        hi, lo = lo, hi
    sh, sl = u(s.h.max()), u(s.l.min())
    ph, pl, pc = u(D["prev"][0]), u(D["prev"][1]), u(D["prev"][2])
    if m < 0:
        sh, sl, ph, pl = sl, sh, pl, ph
    fps = []
    for j in range(i - NFP, i):
        q = D["fp"].get(j); g = {}
        if q is not None:
            kk = np.round(u((q[:, 0] + .5) * D["tick"]) / 10).astype(int)
            se, bu = (q[:, 1], q[:, 2]) if m > 0 else (q[:, 2], q[:, 1])
            for a, x, y in zip(kk, se, bu):
                w = g.setdefault(int(a), [0, 0]); w[0] += x; w[1] += y
        fps.append(g)
    T = lambda n: vol[-n:].sum() or 1
    c = u(b.c); o = u(b.o)
    ft = dict(d1=dl[-1] / T(1), d6=dl[-6:].sum() / T(6), d24=dl.sum() / T(24), r6=(c[-1] - c[-7]) / 100, r24=(c[-1] - o[0]) / 100,
              big6=big[-6:].sum() / T(6), vwap=-float(u(vw)) / 100)
    return dict(R=R, o=o, h=hi, l=lo, c=c, vol=vol / vol.mean() * 100, d=100 * dl / np.maximum(vol, 1e-9), big=100 * big / np.maximum(vol, 1e-9),
                cum=100 * np.cumsum(dl) / vol.mean(), fps=fps, vmean=vol.mean(), feats={k: float(v) for k, v in ft.items()},
                lv=dict(PDH=ph, PDL=pl, PDC=pc, HIGH=sh, LOW=sl, VWAP=u(vw), BUSY=10 * max(prof, key=prof.get)))


def text(name, V, flow=True):
    L = [f"=== CASE {name} ===", "levels: " + "  ".join(f"{k} {float(v):+.0f}" for k, v in V["lv"].items()),
         "bar open high low close vol" + (" delta% cum big%" if flow else "")]
    for j in range(NBAR):
        r = f"{j - NBAR + 1:d} {V['o'][j]:.0f} {V['h'][j]:.0f} {V['l'][j]:.0f} {V['c'][j]:.0f} {V['vol'][j]:.0f}"
        L.append(r + (f" {V['d'][j]:+.0f} {V['cum'][j]:+.0f} {V['big'][j]:+.0f}" if flow else ""))
    if flow:
        ks = sorted({k for g in V["fps"] for k in g}, reverse=True)
        L.append("footprint, sold x bought at each price (1000 = one average bar):  price | bar -3 | bar -2 | bar -1 | bar 0")
        n = lambda x: f"{1000 * x / V['vmean']:.0f}"
        for k in ks:
            L.append(f"{10 * k:+d} | " + " | ".join(f"{n(g[k][0])}x{n(g[k][1])}" if k in g else "-" for g in V["fps"]))
    return "\n".join(L).replace(" -0 ", " 0 ").replace("+0 ", "0 ") + "\n"
