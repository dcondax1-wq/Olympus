"""d-itch-07 'QQQ moves before the stocks': a made-up market where NOBODY leads. One common price, 15 stocks and QQQ quoted in 1-cent steps; a quote moves only when
the true price leaves it. 0.1 s steps.  python -X utf8 check_d_itch_first.py"""
import numpy as np
W = dict(NVDA=.0823, AAPL=.1037, MSFT=.0888, AVGO=.0556, AMZN=.0611, GOOGL=.0649, TSLA=.0488, META=.0362, PLTR=.0433, NFLX=.0211, AMD=.0341, COST=.0343, CSCO=.0553, MU=.0109)   # lane's weights (stats.json)
PX = dict(NVDA=183, AAPL=278, MSFT=480, AVGO=400, AMZN=228, GOOGL=315, TSLA=445, META=650, PLTR=185, NFLX=95, AMD=218, COST=885, CSCO=78, MU=250)              # rough December 2025 prices
w = np.array(list(W.values())); w = w/w.sum(); tick = np.array([100/PX[k] for k in W]); rng = np.random.default_rng(0)
def quote(x, tk, sp):                       # mid of a quote sp ticks wide that only moves when the true price x leaves it
    b = np.floor(x[0]/tk); out = np.empty(x.shape)
    for t in range(len(x)): p = x[t]/tk; b = np.where(p > b+sp, np.ceil(p-sp), np.where(p < b, np.floor(p), b)); out[t] = (b+sp/2)*tk
    return out
for vol in (.36, .6, 1.0):
    for name, s in (("all quotes 1 cent wide", np.ones(len(w))), ("dear stocks 3-8 cents wide", np.array([1, 1, 3, 4, 1, 2, 3, 6, 1, 1, 2, 8, 1, 3]))):
        n = 150000; c = rng.normal(0, vol/10**.5, n); idio = rng.normal(0, vol/10**.5*(.1/(w**2).sum())**.5, (n, len(w))); S = np.cumsum(c[:, None]+idio, 0)
        q = np.diff(quote(np.cumsum(c)[:, None], np.array([100/620]), np.array([1]))[:, 0]); b = np.diff(quote(S, tick, s)@w); r = lambda a, d: np.corrcoef(a, d)[0, 1]
        print(f"QQQ 1-s vol {vol} bp, {name}: QQQ first {r(q[:-1], b[1:]):+.3f}, stocks first {r(b[:-1], q[1:]):+.3f}, same step {r(q, b):+.3f}")
print("lane, 9 real days: QQQ first +0.172, stocks first +0.024, same step +0.765")
