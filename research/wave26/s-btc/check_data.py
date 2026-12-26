import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import *
import json, urllib.request
for c, k in (("BTC", "XBTUSD"), ("ETH", "ETHUSD")):
    h = load(c); d = bars(h, 24).close; g = np.diff(h.time); print(c, len(h), "gaps over 3h", [(str(h.index[i]), int(g[i] // 3600)) for i in np.flatnonzero(g > 10800)])
    q = d.pct_change(); print("  biggest days", q.abs().nlargest(5).index.date.astype(str).tolist(), [round(q[t], 3) for t in q.abs().nlargest(5).index]); hb = h.high / h.low - 1; print("  widest hours", [(str(t), round(v, 2)) for t, v in hb.nlargest(4).items()])
    f = pd.read_csv(os.path.join(C, f"CB{c}USD.csv")); f = pd.Series(pd.to_numeric(f.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(f.iloc[:, 0])).dropna()
    for lag in (-1, 0, 1):
        e = (d / f.shift(lag).reindex(d.index) - 1).dropna(); print("  FRED shift", lag, "n", len(e), "median gap", round(e.abs().median(), 5), "days over 1%", int((e.abs() > .01).sum()))
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.kraken.com/0/public/OHLC?pair={k}&interval=1440", headers={"User-Agent": "research/1.0"}), timeout=30))["result"]
    x = [v for a, v in r.items() if a != "last"][0]; x = pd.Series([float(a[4]) for a in x], index=pd.to_datetime([a[0] + 86400 for a in x], unit="s")); e = (d / x.reindex(d.index) - 1).dropna(); print("  Kraken", len(e), "median gap", round(e.abs().median(), 5), "max", round(e.abs().max(), 4))
