"""Features of m-learn (see PREREG.md). python feats.py <scratch dir> [--rich]  -> <scratch>/F_<coin>.pkl (5-minute rows) + <scratch>/S_<coin>.npz (1m channels)"""
import sys, glob, os, zipfile, calendar
import numpy as np, pandas as pd

def ewm(x, hl): return pd.Series(x).ewm(halflife=hl, min_periods=hl // 2, ignore_na=True).mean().to_numpy()
def rsum(x, n):
    c = np.cumsum(np.insert(np.nan_to_num(x), 0, 0.0)); r = np.full(len(x), np.nan); r[n - 1:] = c[n:] - c[:-n]; return r
def rmax(x, n): return pd.Series(x).rolling(n, min_periods=n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n, min_periods=n).min().to_numpy()
def lag(x, n): r = np.full(len(x), np.nan); r[n:] = x[:-n]; return r
def rms(x, hl): return np.sqrt(ewm(x * x, hl))
def div(a, b): 
    with np.errstate(all="ignore"): r = a / b
    r[~np.isfinite(r)] = np.nan; return r

def klines(S, coin):
    fr = []
    for f in sorted(glob.glob(f"{S}/k/{coin}-1m-*.zip")):
        z = zipfile.ZipFile(f); raw = z.open(z.namelist()[0]); d = pd.read_csv(raw, header=None, low_memory=False)
        if not str(d.iloc[0, 0]).isdigit(): d = d.iloc[1:]
        fr.append(d.iloc[:, [0, 1, 2, 3, 4, 7, 8, 10]].astype(float))
    d = pd.concat(fr); d.columns = ["t", "o", "h", "l", "c", "usd", "n", "buy"]; d["t"] = (d.t // 60000).astype("int64")
    d = d.drop_duplicates("t").set_index("t").sort_index(); full = np.arange(d.index[0], d.index[-1] + 1); d = d.reindex(full)
    miss = d.c.isna().to_numpy(); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    d[["usd", "n", "buy"]] = d[["usd", "n", "buy"]].fillna(0.0); return d, miss

def rich(S, coin, t):
    A = np.full((len(t), 20), np.nan, "f4")
    for f in sorted(glob.glob(f"{S}/a/{coin}-*.f32")):
        y, m = map(int, f[-11:-4].split("-")); t0 = calendar.timegm((y, m, 1, 0, 0, 0)) // 60 - t[0]
        a = np.fromfile(f, "f4").reshape(-1, 20); e = min(len(t), t0 + len(a)); A[t0:e] = a[:e - t0]
    return A

def price_flow(o, h, l, c, vol, buy, n, W, hs, hl):
    """W = return / flow windows in bars, hs = range windows, hl = (fast, slow) half-lives in bars; everything known at the close"""
    lc = np.log(c); r1 = lc - lag(lc, 1); sg = np.sqrt(ewm(r1 * r1, hl[1])); sf = np.sqrt(ewm(r1 * r1, hl[0])); im = 2 * buy - vol
    P, F = {}, {}
    for w in W: P[f"ret{w}"] = div(lc - lag(lc, w), sg * np.sqrt(w))
    for w in hs: hi, lo = rmax(h, w), rmin(l, w); P[f"clv{w}"] = div(2 * c - hi - lo, hi - lo); P[f"rng{w}"] = div(np.log(hi / lo), sg * np.sqrt(w))
    P["volratio"] = np.log(sf / sg); P["relvol"] = np.log(div(rsum(vol, W[1]) / W[1] + 1e-9, ewm(vol, hl[1]) + 1e-9))
    for w in W:
        x = div(rsum(im, w), rsum(vol, w)); F[f"imb{w}"] = div(x, rms(x, hl[1]))
    F["imb_lag"] = lag(F[f"imb{W[1]}"], W[1])
    for w in W[1:4]: F[f"absorb{w}"] = F[f"imb{w}"] - P[f"ret{w}"]
    if n is not None: F["reln"] = np.log(div(rsum(n, W[1]) / W[1] + 1e-9, ewm(n, hl[1]) + 1e-9))
    return P, F, r1, sg

def build(S, coin, want_rich=True):
    d, miss = klines(S, coin); t = d.index.to_numpy(); o, h, l, c, usd, n, buy = (d[k].to_numpy() for k in ["o", "h", "l", "c", "usd", "n", "buy"])
    P, F, r1, sg = price_flow(o, h, l, c, usd, buy, n, [1, 5, 15, 60, 240], [5, 60, 240], (60, 1440))
    hr = (t % 1440) / 1440 * 2 * np.pi; P["hsin"], P["hcos"] = np.sin(hr), np.cos(hr); P["wkend"] = (((t // 1440 + 3) % 7) >= 5).astype(float)
    R = {}; A = None
    if want_rich:
        A = rich(S, coin, t); tot = A[:, :8].sum(1).astype(float)
        wrong = np.abs(tot - usd) > 0.01 * usd + 1; A[wrong] = np.nan; tot[wrong] = np.nan      # Binance's monthly trade files miss or repeat whole days
        for w in (5, 60):
            T = rsum(tot, w)
            for k, nm in enumerate(["s", "m", "l", "xl"]): R[f"net_{nm}{w}"] = div(rsum(A[:, k] - A[:, 4 + k], w), T)
            R[f"ordimb{w}"] = div(rsum(A[:, 8] - A[:, 9], w), rsum(A[:, 8] + A[:, 9], w)); R[f"sweep{w}"] = div(rsum(A[:, 10] - A[:, 11], w), rsum(A[:, 10] + A[:, 11], w))
        R["last10"] = div(A[:, 12] - A[:, 13], A[:, 12] + A[:, 13]); R["big"] = div(np.where(A[:, 14] > A[:, 15], A[:, 14], -A[:, 15]), rsum(tot, 5))
        for w in (5, 60):
            hole = rsum(wrong.astype(float), w) > 0
            for k_ in R:
                if k_.endswith(str(w)) and not k_.startswith("big"): R[k_][hole] = np.nan
        R["big"][rsum(wrong.astype(float), 5) > 0] = np.nan
        chk = np.isfinite(tot) & ~miss; print(coin, "agg vs klines: buy r", np.corrcoef(A[chk, :4].sum(1), buy[chk])[0, 1].round(6), "sum ratio", (tot[chk].sum() / usd[chk].sum()).round(6), "minutes", chk.sum(), "wrong share", round(float(wrong.mean()), 4))
    bad = rsum(miss.astype(float), 240) > 0
    keep = np.where(((t + 1) % 5 == 0) & ~bad & (np.arange(len(t)) > 3000) & (np.arange(len(t)) < len(t) - 65))[0]
    X = pd.DataFrame({**{f"P_{k}": v[keep] for k, v in P.items()}, **{f"F_{k}": v[keep] for k, v in F.items()}, **{f"R_{k}": v[keep] for k, v in R.items()}}).astype("f4")
    X.insert(0, "t", t[keep] + 1)                                      # the decision minute (first minute not yet known)
    for H in (1, 5, 15, 60): X[f"y{H}"] = np.log(o[keep + 1 + H] / o[keep + 1]) * 1e4        # bp, open to open
    for H in (1, 5, 15, 60): X[f"z{H}"] = np.log(o[keep + 2 + H] / o[keep + 2]) * 1e4        # one minute late, same holding time
    if A is not None:
        for nm, j in (("s1", 16), ("s5", 17)):
            q = np.where(A[:, j] > 0, A[:, j], np.nan)
            for H in (1, 5, 15, 60): X[f"{nm}_{H}"] = (np.log(o[keep + 1 + H].astype(float) / q[keep + 1]) * 1e4)
    X["sg"] = sg[keep] * 1e4
    r5 = pd.Series(np.log(c)).diff(5); X["s30"] = np.sqrt((r5 ** 2).ewm(halflife=43200 // 2, min_periods=3000).mean()).to_numpy()[keep] * 1e4   # ~30-day 5m sd, bp
    X["i"] = keep; X["coin"] = coin[:3]; X.to_pickle(f"{S}/F_{coin}.pkl")
    ch = np.stack([np.clip(r1 / sg, -8, 8), np.clip(np.log(h / l) / sg, 0, 12), np.clip(np.log((usd + 1) / (ewm(usd, 1440) + 1)), -6, 6), np.nan_to_num(div(2 * buy - usd, usd)),
                   np.clip(np.log((n + 1) / (ewm(n, 1440) + 1)), -6, 6)], 1).astype("f4")
    np.savez(f"{S}/S_{coin}.npz", ch=np.nan_to_num(ch)); print(coin, X.shape, "nan share", float(X.isna().mean().mean()))

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex: list(ex.map(build, [sys.argv[1]] * 2, ["BTCUSDT", "ETHUSDT"], ["--rich" in sys.argv] * 2))
