"""POST-HOC check (written after run.py's first result): how much does the 5-minute fill bar distort test A?
Same trades on 1-minute bars (2026), and bounds on 5-minute bars for all years.   python -X utf8 check_1m.py"""
import json, os
import numpy as np
import run as K
from bars import load

def walk(bars, i, e, s, t, d, fill):
    """fill: 'stop' = PREREG rule, 'close' = the fill bar stops only if it CLOSES beyond the stop, 'skip' = the fill bar is ignored."""
    lo = lambda b: b[2] if d > 0 else b[1]
    hi = lambda b: b[1] if d > 0 else b[2]
    b = bars[i]
    if (fill == "stop" and d*(lo(b) - s) <= 0) or (fill == "close" and d*(b[3] - s) <= 0): return s
    for b in bars[i+1:-1]:
        if d*(b[0] - s) <= 0: return b[0]
        if d*(lo(b) - s) <= 0: return s
        if d*(hi(b) - t) >= 0: return t
    return bars[-2][3]

def go(S, bars_of, last, sgn, fill):
    out = []
    for day, b5, adr, lv, side in S:
        b = bars_of(day, b5)
        if b is None: continue
        hit = np.nonzero((b[:last, 1] >= lv) if side > 0 else (b[:last, 2] <= lv))[0]
        if not len(hit): continue
        d = side*sgn; e = lv + d*K.TICK; s = lv - d*K.STOP*adr; t = lv + d*K.TGT*adr
        x = walk(b, int(hit[0]), e, s, t, d, fill); u = d*(x - e)*K.USD - K.COST; out.append((u, u/(abs(e - s)*K.USD + K.COST), x == t))
    return K.stats(out)

S = K.setups(K.sessions()); m = load("NQ", "1m"); m = m[(m.mins >= 570) & (m.mins < 960)]
one = {d: g[["open", "high", "low", "close"]].to_numpy(float) for d, g in m.groupby("day") if len(g) >= 388}
S26 = [x for x in S if x[0] in one]; res = {"days_1m": len(one)}
for nm, sgn in (("A1 fade", -1), ("A2 break", 1)):
    res[nm] = {"5m all years, " + f: go(S, lambda d, b: b, 30, sgn, f) for f in ("stop", "close", "skip")}
    res[nm] |= {"5m 2026, stop": go(S26, lambda d, b: b, 30, sgn, "stop"), "5m 2026, close": go(S26, lambda d, b: b, 30, sgn, "close")}
    res[nm] |= {"1m 2026, " + f: go(S26, lambda d, b: one[d], 150, sgn, f) for f in ("stop", "close")}
json.dump(res, open(os.path.join(K.HERE, "check_1m.json"), "w"), indent=1)
for k, v in res.items():
    print(k) if isinstance(v, dict) else print(k, v)
    if isinstance(v, dict): [print("  ", a, b) for a, b in v.items()]
