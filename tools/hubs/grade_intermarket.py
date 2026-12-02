"""Grade one past session's `intermarket` forecast against what happened (for the nightly accuracy job).

    python -X utf8 tools/hubs/grade_intermarket.py [YYYY-MM-DD]     (default: the last session in the data)
    importable: grade(day) -> dict

The forecast is rebuilt exactly as it would have been made the evening before (data through the prior session only),
so grading needs no stored history and cannot peek. Result keys: regime_hit, range_in_band, range_err / avg20_err
(points; lower is better), range_beat_avg20, dir_hit (None when the call was a coin flip).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_intermarket as B  # noqa: E402


def grade(day=None, d=None):
    if d is None:
        d = B.daily(dt.date.fromisoformat(day) if isinstance(day, str) else day)
    if day is None:
        day = d.index[-1]
    if isinstance(day, str):
        day = dt.date.fromisoformat(day)
    if day not in d.index:
        return {"day": day.isoformat(), "error": "no session in the data"}
    i = list(d.index).index(day)
    if i < B.MIN_TRAIN:
        return {"day": day.isoformat(), "error": "not enough history"}
    F = B.forecast(d=d.iloc[:i])                       # made with data through the prior session only
    row = d.iloc[i]
    rng = float(row["rng"])
    avg20 = float(d["atr20"].iloc[i - 1])
    up = bool(row["chg"] > 0)
    call = None if abs(F["pup"] - 0.5) < 0.04 else F["pup"] > 0.5
    return {"day": day.isoformat(), "made_asof": F["asof"], "forecast_for": F["for"],
            "regime_call": F["regime"], "regime_p": F["p"], "regime_actual": row["regime"],
            "regime_hit": F["regime"] == row["regime"],
            "range_fc": F["range"], "range_band": [F["range_lo"], F["range_hi"]], "range_actual": round(rng, 2),
            "range_in_band": F["range_lo"] <= rng <= F["range_hi"],
            "range_err": round(abs(F["range"] - rng), 1), "avg20_err": round(abs(avg20 - rng), 1),
            "range_beat_avg20": abs(F["range"] - rng) < abs(avg20 - rng),
            "pup": F["pup"], "up": up, "dir_hit": None if call is None else call == up}


if __name__ == "__main__":
    print(json.dumps(grade(sys.argv[1] if len(sys.argv) > 1 else None), indent=1, default=B._json_default))
