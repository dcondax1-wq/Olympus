"""Original F7 (real VIX1D/VIX) with an expanding percentile on 2022-05-13..2023-05-12 (PREREG_vix1d_2022.md). Research only.
Reuses study1221/f7_overnight.main(): it gets only the rows that have a real ratio, so its 250-row window is expanding
(checked below); the 60-earlier-values rule is then applied to its signals."""
from __future__ import annotations

import contextlib
import io
import os
import tempfile

import numpy as np
import pandas as pd

import run as R

OUT = os.path.dirname(os.path.abspath(__file__))
END = pd.Timestamp("2023-05-12")


def main():
    d = R.daily()
    d = d[d["vix1d_vix"].notna() & (d.index <= END)].copy()
    x = d["vix1d_vix"].to_numpy()
    q = pd.Series([np.mean(x[:i] < x[i]) if i >= 60 else np.nan for i in range(len(x))], index=d.index)
    got = {}
    real = R.H.verdict

    def capture(sig, *a, **k):
        got["sig"] = sig
        return real(sig, *a, **k)
    old = R.F7.daily, R.F7.HERE, R.H.verdict
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        R.F7.daily, R.F7.HERE, R.H.verdict = (lambda: d), tmp, capture
        try:
            R.F7.main()
        finally:
            R.F7.daily, R.F7.HERE, R.H.verdict = old
    sig = got["sig"]
    day = (pd.to_datetime(sig["time"], unit="s", utc=True).dt.tz_convert(R.H.ET) + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    sig = sig[day.isin(q.index[q >= 2 / 3]).to_numpy()]
    # check: main()'s signals are exactly the expanding rule's nights (ATR / bars permitting)
    missing = set(q.index[q >= 2 / 3]) - set(day)
    tr = R.H.simulate(sig, "NQ")
    first = q.first_valid_index()
    print(f"history rows {len(d)} ({d.index[0].date()}..{d.index[-1].date()}), first allowed {first.date()}, "
          f"top-third nights without a signal: {sorted(str(m.date()) for m in missing)}")
    for name, a, z in [("2022-08..12", first, pd.Timestamp("2022-12-31")), ("2023-01..05-12", pd.Timestamp("2023-01-01"), END),
                       ("Together", first, END)]:
        months = ((z - a).days + 1) / 30.44
        r = R.row(tr, a, z, months)
        r["p_side"], r["p_night"] = R.placebos(sig, a, z)
        print(name, r, round(months, 1))
    saved = pd.read_csv(os.path.join(OUT, "..", "study1221", "trades_F7.csv"), parse_dates=["day"])
    s = saved[saved["day"] <= END]
    new = set(pd.to_datetime(tr["day"]))
    print("original trades in the window", len(s), "of which also here", len(set(s["day"]) & new), "new trades here in 2023",
          len({n for n in new if n.year == 2023}))


if __name__ == "__main__":
    main()
