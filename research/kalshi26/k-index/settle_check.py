"""Is every published settle value fresh? Same value twice in a row, or far from the futures-implied level.   python research/kalshi26/k-index/settle_check.py"""
import datetime as dt, json, os
import numpy as np
import model as M
out = {}
for sym, far in (("ES", 4), ("NQ", 4)):
    T, B, E = map(np.array, zip(*M.prints(sym))); H = np.array([dt.datetime.fromtimestamp(t, M.ET).hour for t in T]); r = []
    for i in range(7, len(T)):
        j = [k for k in range(max(0, i - 21), i) if H[k] != 16 and T[i] - T[k] < 6 * 86400][-7:]
        gap = B[i] - np.median(B[j]) if len(j) >= 3 else np.nan; same = [k for k in range(max(0, i - 14), i) if E[k] == E[i]]
        if same or abs(gap) / E[i] > .0025:
            r.append(dict(settle=dt.datetime.fromtimestamp(int(T[i]), M.ET).strftime("%Y-%m-%d %H:%M"), value=float(E[i]), same_as=[dt.datetime.fromtimestamp(int(T[k]), M.ET).strftime("%Y-%m-%d %H:%M") for k in same], off_futures_pct=None if np.isnan(gap) else round(100 * float(-gap / E[i]), 2)))
    out[sym] = dict(checked=len(T), odd=r); print(sym, len(T)); [print(" ", x) for x in r]
json.dump(out, open(os.path.join(M.HERE, "settle_check.json"), "w"), indent=0)
