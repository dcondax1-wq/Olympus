"""Self-test on made-up days, no download, no key: python smoke.py (a few seconds)."""
import numpy as np, pandas as pd
from common import *
r = np.random.default_rng(7); n = 0
for t in range(40):
    p = 20000 * np.exp(np.cumsum(r.normal(0, 2e-4, 1440))); m = np.column_stack([p, p * 1.0002, p * .9998, np.roll(p, -1)]); m[-1, 3] = p[-1]
    m[:, 1] = m.max(1); m[:, 2] = m.min(1); q = m.reshape(288, 5, 4)
    B = pd.DataFrame(dict(o=q[:, 0, 0], h=q[:, :, 1].max(1), l=q[:, :, 2].min(1), c=q[:, 4, 3])); B["buy"] = r.integers(50, 500, 288); B["sell"] = r.integers(50, 500, 288)
    B["vol"] = B.buy + B.sell; B["big"] = r.integers(-40, 40, 288)
    fp = {i: np.array([[np.floor(B.c[i] / 2), B.sell[i], B.buy[i]]], float) for i in range(288)}
    D = dict(B=B, fp=fp, tick=2.0, prev=np.array([20100., 19900., 20000.]), s0=0, end=288, m1=m, cost=None); i = int(r.integers(60, 240))
    a = text("x", view(D, i, 1)); X = dict(D, B=B.copy(), fp={k: v for k, v in fp.items() if k < i}); X["B"].loc[i:, :] = 1
    assert text("x", view(X, i, 1)) == a, "the case shows something from the future"
    v, w = view(D, i, 1), view(D, i, -1); assert all(abs(v["feats"][k] + w["feats"][k]) < 1e-9 for k in FEATS) and np.allclose(v["h"], -w["l"]), "the mirror is not exact"
    R = risk(D, i); o = outcome(D, i, R); M = dict(D, B=B.assign(o=-B.o, h=-B.l, l=-B.h, c=-B.c), m1=np.column_stack([-m[:, 0], -m[:, 2], -m[:, 1], -m[:, 3]]))
    f = outcome(M, i, R); assert (o is None) == (f is None) and (o is None or (o["y"] == 1 - f["y"] and abs(o["g"] + f["g"]) < 1e-9)), "the flipped outcome is wrong"
    n += o is not None
print("ok: no look-ahead, exact mirror, flipped outcome on", n, "of 40 made-up days")
