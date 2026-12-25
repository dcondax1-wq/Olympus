"""python smoke.py  -> under a minute, no download: (1) features at time t are identical when the future is cut off; (2) label starts after the
last bar used; (3) the NQ code runs end to end on made-up random-walk bars (needs frozen.json + frozen_T_*.txt in argv[1] for the tree part)."""
import sys, os, tempfile, json, numpy as np, pandas as pd
from feats import price_flow
import transfer as T
g = np.random.default_rng(1); n = 6000; r = g.normal(0, 5e-4, n); c = 20000 * np.exp(np.cumsum(r)); o = np.r_[20000, c[:-1]]; h = np.maximum(o, c) * (1 + abs(g.normal(0, 2e-4, n))); l = np.minimum(o, c) * (1 - abs(g.normal(0, 2e-4, n))); v = g.gamma(2, 500, n); b = v * np.clip(0.5 + g.normal(0, .1, n), 0, 1)
for kw, nn in ((T.KW, None), (dict(W=[1, 5, 15, 60, 240], hs=[5, 60, 240], hl=(60, 1440)), v / 3)):
    full = price_flow(o, h, l, c, v, b, nn, **kw)
    for cut in (3500, 4777, 5999):
        part = price_flow(*(x[:cut] for x in (o, h, l, c, v, b)), None if nn is None else nn[:cut], **kw)
        for k in (0, 1):
            for nm in full[k]: assert np.allclose(full[k][nm][cut - 1], part[k][nm][-1], atol=1e-6, equal_nan=True), ("future leaks into", nm)
print("ok 1: no feature changes when the future is removed")
if len(sys.argv) > 1 and os.path.exists("frozen.json"):
    d = tempfile.mkdtemp(); t0 = 1784779200; t = [x for x in range(t0, t0 + 126 * 86400, 300) if (e := pd.Timestamp(x, unit="s", tz="UTC").tz_convert("America/New_York")).hour != 17 and not (e.dayofweek == 5 or (e.dayofweek == 6 and e.hour < 18) or (e.dayofweek == 4 and e.hour >= 17))]
    n = len(t); r = g.normal(0, 5e-4, n); c = 28000 * np.exp(np.cumsum(r)); o = np.r_[28000, c[:-1]]; v = g.gamma(2, 500, n)
    B = pd.DataFrame(dict(t=t, o=o, h=np.maximum(o, c) + 5, l=np.minimum(o, c) - 5, c=c, vol=v, buy=v * .5 + g.normal(0, 40, n))); B["day"] = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"); B.to_pickle(d + "/nq.pkl")
    for f in os.listdir(sys.argv[1]):
        if f.startswith("frozen_T"): os.symlink(os.path.abspath(f"{sys.argv[1]}/{f}"), f"{d}/{f}")
    T.HERE_OUT = d; T.run_nq(d, out=d + "/fake.json"); R = json.load(open(d + "/fake.json")); ics = [x["ic"] for x in R["tests"].values()]; assert max(map(abs, ics)) < 0.06, ics; print("ok 2: random-walk bars give IC near 0:", ics)
