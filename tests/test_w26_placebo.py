"""The shared luck test moves a trade to a LATER day only (wave 12-26): the days before a signal hold the move that made it."""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.quant import harness as H  # noqa: E402

rng = np.random.default_rng(1)
a, b = H._other_day(rng, 5000), H._other_day(rng, 5000, "both")
assert a.min() == 1 and a.max() == 20, "later days only"
assert b.min() == -20 and b.max() == 20, "the old test can still be reproduced"

# rising 5 days in a row, then long at 10:00: no skill in it, only a move that is already over
d = H.load_bars("NQ", "5m")
r = d[(d["mod"] == 600)]
up = r[(r["close"] > r["close"].shift(5) + 300)]
sig = pd.DataFrame({"time": up["t"].to_numpy(), "side": 1, "stop_pts": 60.0, "target_pts": 120.0})
seen = []
real = H.simulate
H.simulate = lambda s, *k, **w: (seen.append(s["time"].to_numpy()), real(s, *k, **w))[1]
try:
    new, old = (H.placebo(sig, "NQ", n=8, mode="time", days=x) for x in ("after", "both"))
finally:
    H.simulate = real
t = np.sort(up["t"].to_numpy())
moved = [np.asarray(x, float) - up["t"].to_numpy() for x in seen if len(x) == len(t)]
assert len(moved) >= 18 and all((m >= 0).all() for m in moved[1:9]), "no trade moved to an earlier day"
assert any((m < 0).any() for m in moved[10:]), "the old test did move some earlier"
assert new["actual"] == old["actual"] and 0 < new["p"] <= 1
print("OK", new, old)
