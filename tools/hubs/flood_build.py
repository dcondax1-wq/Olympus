"""Data hub `flood` (wave 12-26, lane d-leverage): the money supply and the Nasdaq since 1971.

  M2 (cash, bank deposits, small savings and retail money funds; FRED M2SL, monthly, seasonally adjusted, today's revised numbers) and the Nasdaq
  Composite at month end (FRED NASDAQCOM), both as a multiple of February 1971, the index's first month. No closing prices are stored.
  years      one row a year: both multiples at its last month, how fast money grew, what the Nasdaq did that year and the next.
  followed   the Nasdaq over the next 12 months by how fast money had grown over the last 12, starting two months later (M2 comes out in the
             fourth week of the next month); luck as in margin_build.py.

    python -X utf8 tools/hubs/flood_build.py [--offline]  -> tools/web_public/nq/hubs/flood.json
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import margin_build as M  # noqa: E402

OUT = os.path.join(M.ROOT, "tools", "web_public", "nq", "hubs", "flood.json")


def make(comp: pd.Series, m2: pd.Series, cpi: pd.Series) -> dict:
    nd = M.month_end(comp)
    m = m2.copy()
    m.index = m.index.to_period("M")
    c = cpi.copy()
    c.index = c.index.to_period("M")
    a = nd.index[0]
    yo = (m / m.shift(12) - 1) * 100
    x = pd.concat([m.rename("m"), nd.rename("n")], axis=1).dropna()
    mx, nx = x.m / m[a], x.n / nd[a]
    ratio = nx / mx
    ye = [max(p for p in x.index if p.year == y) for y in range(a.year, x.index[-1].year + 1)]
    yr = []
    for i, p in enumerate(ye):
        q = ye[i - 1] if i else a
        yr.append({"y": p.year, "at": str(p), "m2": round(float(mx[p]), 2), "nq": round(float(nx[p]), 2), "g": round(float(yo[p]), 1), "r": round(100 * float(nx[p] / nx[q] - 1))})
    under = ratio < 1
    last_under = max(p for p in ratio.index if ratio[p] < 1)
    neg = yo[a:][yo[a:] < 0]
    cuts = [4, 7, 10]
    b = lambda s: str(s)
    pre = ratio["1999":"2000"]
    return {
        "id": "flood", "asof_et": str(x.index[-1].end_time.date()), "from": b(a),
        "source": "Money supply M2 (Federal Reserve, FRED M2SL), Nasdaq Composite (FRED NASDAQCOM), consumer prices (FRED CPIAUCSL)",
        "years": yr, "m2": [round(float(v), 2) for v in mx], "nq": [round(float(v), 2) for v in nx], "g": [round(float(yo[p]), 1) for p in x.index],
        "now": {"m": b(x.index[-1]), "trillion": round(float(m[x.index[-1]]) / 1000, 1), "m2": round(float(mx.iloc[-1]), 1), "nq": round(float(nx.iloc[-1])), "g": round(float(yo[x.index[-1]]), 1), "ratio": round(float(ratio.iloc[-1]), 2)},
        "prices": round(float(c.iloc[-1] / c[a]), 1), "prices_m": b(c.index[-1]),
        "ratio_max": {"m": b(ratio.idxmax()), "v": round(float(ratio.max()), 2)}, "ratio_2000": {"m": b(pre.idxmax()), "v": round(float(pre.max()), 2)},
        "ratio_low": {"m": b(ratio.idxmin()), "v": round(float(ratio.min()), 2)},
        "under": {"pct": round(100 * float(under.mean())), "last": b(last_under)},
        "shrank": {"n": int(len(neg)), "from": b(neg.index[0]), "to": b(neg.index[-1]), "low": round(float(neg.min()), 1), "nasdaq": round(100 * float(nd[neg.index[-1]] / nd[neg.index[0] - 1] - 1))} if len(neg) else None,
        "fastest": {"m": b(yo[a:].idxmax()), "g": round(float(yo[a:].max()), 1)},
        "followed": M.followed(yo[a:], nd, 2, cuts), "bucket": int(np.digitize(yo[x.index[-1]], cuts)),
        "fast": sorted(M.runs(yo[a:], 10), key=lambda r: -r[2])[:4],
        "same_year": round(float(pd.concat([yo, nd.pct_change(12)], axis=1).dropna().corr().iloc[0, 1]), 2),
    }


if __name__ == "__main__":
    sys.exit(M.run("flood", OUT, lambda: make(M.fred("NASDAQCOM"), M.fred("M2SL"), M.fred("CPIAUCSL"))))
