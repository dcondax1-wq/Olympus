"""Shared: minute grid, volatility shaped by the clock, fair price of 'average of the last 60 seconds above K', one table row per rule."""
import gzip, json, math, os, sys
import numpy as np
sys.path.insert(0, "/home/user/kshare")
HERE = os.path.dirname(os.path.abspath(__file__)); DAT = os.path.join(HERE, "data"); REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
Phi = lambda z: .5 * math.erfc(-z / math.sqrt(2))
def fee(p): return math.ceil(.07 * p * (1 - p) * 1e4 - 1e-9) / 1e4
def gz(p): return json.load(gzip.open(p))


class Spot:
    """minute m = start of the candle; everything asked 'at time t' uses candles that had closed by t"""
    def __init__(s, sym):
        r = gz(os.path.join(DAT, "spot1m_%s.json.gz" % sym)); s.t0 = r[0][0]; n = (r[-1][0] - s.t0) // 60 + 1
        a = np.full((n, 4), np.nan)
        for x in r: a[(x[0] - s.t0) // 60] = x[1:]
        c = a[:, 3]; ok = ~np.isnan(c); ix = np.maximum.accumulate(np.where(ok, np.arange(n), 0)); s.c = c[ix]; s.o4 = np.where(ok, a.mean(1), s.c)
        s.v = np.zeros(n); s.v[1:] = np.log(s.c[1:] / s.c[:-1]) ** 2; s.n = n; s.cum = np.concatenate([[0], np.cumsum(s.v)])
    def i(s, t): return int((t - s.t0) // 60) - 1                 # last closed candle at t
    def px(s, t): return s.c[s.i(t)]
    def rv(s, t0, t1): return s.cum[s.i(t1) + 1] - s.cum[s.i(t0) + 1]
    def shape(s, t, a, b, days, step=86400):
        """usual variance per minute of the clock window [t+a, t+b] over the past `days` (whole days or weeks back)"""
        z = [s.rv(t + a - step * k, t + b - step * k) / ((b - a) / 60) for k in range(1, days + 1) if s.i(t + a - step * k) > 1]
        return np.mean(z) if len(z) >= max(2, days // 2) else None
    def var15(s, t, left):
        """variance per minute expected over the coming `left` seconds: last hour, scaled by the usual clock shape (30-minute smoothing)"""
        mid = left / 2; fut = s.shape(t, mid - 900, mid + 900, 14); past = s.shape(t, -3600, 0, 14)
        if not fut or not past: return None
        return s.rv(t - 3600, t) / 60 * min(4, max(.25, fut / past))


def p_above(S, K, var_min, left_s, extra=0.0):
    m = left_s / 60; v = var_min * max(.02, m - 1 + 1 / 3) + extra
    return Phi(math.log(S / K) / math.sqrt(v))


def row(b, split, name):
    """b = list of dict(p, fee, win, day, ct). cents a contract, $ per $ with whole days redrawn"""
    import kx
    def one(x):
        if not x: return dict(n=0)
        c = np.array([y["p"] + y["fee"] for y in x]); w = np.array([y["win"] for y in x], float); d = [y["day"] for y in x]
        e, lo, hi, q = kx.boot(w - c, c, d, B=4000)
        k = worst = 0
        for y in sorted(x, key=lambda y: y["ct"]): k = 0 if y["win"] else k + 1; worst = max(worst, k)
        return dict(n=len(x), days=len(set(d)), won=round(w.mean(), 4), paid=round(float(c.mean()), 4), cents=round(100 * float((w - c).mean()), 2), roi=round(e, 4), lo=round(lo, 4), hi=round(hi, 4), p_le0=round(q, 4), worst_streak=worst)
    r = dict(name=name, disc=one([y for y in b if y["ct"] < split]), check=one([y for y in b if y["ct"] >= split]), all=one(b)); a = r
    f = lambda o: "n0" if not o["n"] else "n%5d d%3d win %.3f paid %.3f %+6.2fc roi %+.3f [%+.3f %+.3f]" % (o["n"], o["days"], o["won"], o["paid"], o["cents"], o["roi"], o["lo"], o["hi"])
    print("%-34s D %s | C %s" % (name, f(a["disc"]), f(a["check"])), flush=True); return r
