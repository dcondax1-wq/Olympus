"""The random-day luck test moves a trade to a LATER day only (wave 12-26): the days before a signal hold the move that made it.
The old test stays byte for byte, because the frozen paper logs are sealed on it (tests/test_foundry_forward.py)."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.quant import harness as H  # noqa: E402


def moves(fn, sim, when):
    """Calendar shift of every trade in every random draw (the first simulator call is the real trades)."""
    seen, real = [], getattr(H, sim)
    setattr(H, sim, lambda s, *k, **w: (seen.append(s["time"].to_numpy(float)), real(s, *k, **w))[1])
    try:
        r = fn()
    finally:
        setattr(H, sim, real)
    m = [x - when for x in seen if len(x) == len(when)][1:]
    assert len(m) >= 8, "the draws were seen"
    return r, np.concatenate(m)


for tf, sim, one in (("5m", "simulate", False), ("1m", "simulate_1m", True)):
    d = H.load_bars("NQ", "5m")
    r = d[d["mod"] == 600]
    if one:
        r = r[r["t"] >= H.HIST_END_T + 90 * 86400]
    up = r[r["close"] > r["close"].shift(5) + (300 if not one else 100)].iloc[:-30]          # five days up in a row, then long: no skill in it
    t = up["t"].to_numpy(float)
    sig = pd.DataFrame({"time": up["t"].to_numpy(), "side": 1, "stop_pts": 60.0, "target_pts": 120.0})
    new, a = moves(lambda: H.placebo_later(sig, "NQ", n=8, one_min=one), sim, t)
    old, b = moves(lambda: (H.placebo_1m if one else H.placebo)(sig, "NQ", n=8, mode="time"), sim, t)
    assert (a >= 0).all() and (a > 0).mean() > 0.9, "every trade goes to a later day"
    assert (b < 0).any() and (b > 0).any(), "the old test uses both sides"
    assert new["actual"] == old["actual"] and 0 < new["p"] <= 1
    print("ok", tf, len(t), "trades, later days only: p", new["p"], "old:", old["p"])
print("OK")
