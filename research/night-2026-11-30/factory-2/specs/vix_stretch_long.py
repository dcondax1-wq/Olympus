"""Factory spec (lane factory-2, idea 7): Connors/Alvarez VIX stretch -> next-day intraday OR-break long. PAPER RESEARCH ONLY."""
import bisect
import os

import numpy as np

DESIGN = {
    "name": "vix_stretch_long",
    "hypothesis": "After a VIX panic (3 closes >= 5% over its 10-day SMA, or a +15% day) index futures mean-revert up; buying the "
                  "first close above the 09:30-10:00 range waits for buyers and keeps the stop below the day's low.",
    "new_angle": "VIX was only tested as a LIT/ATLAS size or filter; a stand-alone VIX-panic day-2 long day trade was never tested "
                 "(Connors & Alvarez 2008, VIX Stretch).",
    "symbol": "NQ", "tf": "5m", "risk_usd": 500, "entry_slip_ticks": 1, "flat_by": "15:55",
    "variants": [{"sig": "stretch3", "exit": "eod"}, {"sig": "stretch3", "exit": "2r"},
                 {"sig": "jump15", "exit": "eod"}, {"sig": "jump15", "exit": "2r"}],
    "expect_trades_week": 0.5,
}
TICK = 0.25
_ROOT = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"


def _load():
    import pandas as pd
    df = pd.read_csv(os.path.join(_ROOT, "data", "VIX_1d.csv"))
    d = list(df["date"].astype(str).str[:10])
    c = df["close"].astype(float).to_numpy()
    sma = pd.Series(c).rolling(10).mean().to_numpy()
    st = c >= 1.05 * sma                       # NaN SMA -> False
    stretch3 = {d[j]: bool(st[j] and st[j - 1] and st[j - 2]) for j in range(2, len(d))}
    jump15 = {d[j]: bool(c[j] / c[j - 1] - 1 >= 0.15) for j in range(1, len(d))}
    return d, {"stretch3": stretch3, "jump15": jump15}


_VD, _FLAGS = _load()


def signals(day_bars, context, params):
    j = bisect.bisect_left(_VD, context["date"]) - 1       # last VIX close strictly before the session date
    if j < 0 or not _FLAGS[params["sig"]].get(_VD[j], False):
        return []
    m, h, l, c = day_bars["mod"], day_bars["h"], day_bars["l"], day_bars["c"]
    orb = np.flatnonzero((m >= 570) & (m < 600))
    if len(orb) < 4:
        return []
    orh = h[orb].max()
    for i in np.flatnonzero((m >= 600) & (m <= 745)):
        if c[i] > orh:
            lo = l[orb[0]:i + 1].min()
            stop = lo - TICK
            risk = c[i] - stop
            tgt = None if params["exit"] == "eod" else float(c[i] + 2 * risk)
            return [{"i": int(i), "dir": 1, "stop": float(stop), "target": tgt, "tag": f"vix_{params['sig']}"}]
    return []
