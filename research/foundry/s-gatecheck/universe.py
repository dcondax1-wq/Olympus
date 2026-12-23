"""Gate check, step 0: an exact outcome table on real bars (research only).

Every 15-minute slot 09:45..15:00 ET of every trading day, NQ (2021-10 -> 2026-12-17) and ES (2025-04-14 -> 2026-12-17),
is simulated ONCE with tools/quant/harness.simulate (the foundry's own simulator: $1.90 a micro round trip + 1 tick slippage
every fill, stop before target, gaps, roll seams, flat 16:55 ET), long AND short, at three stop sizes:
  stop = k x ATR(14, 5m, known before the bar), k = 1.2 / 1.5 / 1.8 (1.5 = the strategy, 1.2 / 1.8 = its two neighbours),
  one target at 2R, else flat at the end of the day.
Any strategy that trades on these slots is then a lookup, and so are both placebos (random side = the other side's outcome;
random time = the same slot on another day within +-20 calendar days, same side), exactly as harness.placebo does them.

    python -X utf8 research/foundry/s-gatecheck/universe.py      -> universe_NQ.csv.gz, universe_ES.csv.gz (~1 min)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

KS = (1.2, 1.5, 1.8)
SLOTS = list(range(9 * 60 + 45, 15 * 60 + 1, 15))


def build(sym: str) -> pd.DataFrame:
    b = H.load_bars(sym, "5m")
    tr = np.maximum(b["high"] - b["low"], np.maximum((b["high"] - b["close"].shift()).abs(), (b["low"] - b["close"].shift()).abs()))
    atr = tr.rolling(14).mean().shift(1)                       # known before the bar opens
    g = b[b["mod"].isin(SLOTS) & b["rth"] & atr.notna()].copy()
    g = g[(g["day"] >= pd.Timestamp("2021-10-18")) & (g["day"] <= pd.Timestamp(H.END))]
    g["atr"] = atr.loc[g.index]
    out = pd.DataFrame({"t": g["t"].to_numpy(np.int64), "day": g["day"].to_numpy(), "mod": g["mod"].to_numpy(int)})
    for k in KS:
        sp = np.round(np.clip(k * g["atr"].to_numpy(), 4, 200) * 4) / 4
        for side, nm in ((1, "L"), (-1, "S")):
            sig = pd.DataFrame({"time": out["t"], "side": side, "stop_pts": sp, "target_pts": 2 * sp})
            res = H.simulate(sig, sym)
            m = dict(zip(res["entry_t"].to_numpy(np.int64), res["usd"].to_numpy(float)))
            out[f"u{nm}{k}"] = [m.get(int(t), np.nan) for t in out["t"]]
        out[f"risk{k}"] = sp * H.pv_of(sym)                     # $ risk per micro (before costs)
    out = out.dropna().reset_index(drop=True)
    return out


if __name__ == "__main__":
    for s in ("NQ", "ES"):
        u = build(s)
        u.to_csv(os.path.join(HERE, f"universe_{s}.csv.gz"), index=False)
        print(s, len(u), "slots", u["day"].min(), "->", u["day"].max(),
              "mean $ long/short (k1.5):", round(u["uL1.5"].mean(), 2), round(u["uS1.5"].mean(), 2))
