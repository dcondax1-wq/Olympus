"""F7 with VIX9D standing in for VIX1D (PREREG.md). Paper research only. Writes numbers to stdout and out.json here.
Reuses study1221/f7_overnight.main() unchanged: only its input column is swapped and its outputs go to a temp folder."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile

import pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(OUT, "..", "study1221"))
import f7_overnight as F7  # noqa: E402
from common import H, daily  # noqa: E402

PERIODS = [("P0 2021-10..2022-12", "2021-10-17", "2022-12-31", None), ("2023-2025", "2023-01-01", "2025-12-31", 36),
           ("2026 Jan-Jun", "2026-01-01", "2026-06-30", 6), ("2026 Jul1-Oct16", "2026-07-01", "2026-10-16", 3.5),
           ("Fresh Oct17-Dec17", "2026-10-17", "2026-12-17", 2)]


def run_f7(col):
    d = daily().copy()
    d["vix1d_vix"] = d[col]
    got = {}
    real = H.verdict

    def capture(sig, *a, **k):
        v = real(sig, *a, **k)
        got.update(sig=sig, tr=v["trades"])
        return v
    old = F7.daily, F7.HERE, H.verdict
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        F7.daily, F7.HERE, H.verdict = (lambda: d), tmp, capture
        try:
            F7.main()
        finally:
            F7.daily, F7.HERE, H.verdict = old
    q = d[col].rolling(250, min_periods=60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True)
    return got["sig"], got["tr"], q


def row(tr, a, z, months):
    """stats with the harness's own functions; a = start used for trades/week."""
    day = pd.to_datetime(tr["day"])
    t = tr[(day >= a) & (day <= z)]
    x = t["usd"].to_numpy(float)
    weeks = ((pd.Timestamp(z) - pd.Timestamp(a)).days + 1) / 7
    return {"trades": len(t), "tr_wk": round(len(t) / weeks, 2), "PF": round(H._pf(x), 2) if len(x) else None,
            "net": round(float(x.sum())), "per_mo_250": round(float(t["r"].sum()) * 250 / months),
            "maxDD": round(H._dd(x)), "win": round(100 * float((x > 0).mean()), 1) if len(x) else None}


def placebos(sig, a, z):
    day = (pd.to_datetime(sig["time"], unit="s", utc=True).dt.tz_convert(H.ET) + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
    s = sig[(day >= a) & (day <= z)]
    if not len(s):
        return None, None
    return tuple(H.placebo(s, "NQ", n=200, mode=m)["p"] for m in ("direction", "time"))


def main():
    res = {}
    for name, col in (("vix9d", "vix9d_vix"), ("vix1d", "vix1d_vix")):
        sig, tr, q = run_f7(col)
        first = q.first_valid_index()
        r = {"first_eligible": str(first.date()), "first_trade": str(pd.Timestamp(tr["day"].min()).date()), "periods": {}, "years": {}}
        for p, a, z, months in PERIODS:
            if months is None:                      # P0: covered time only, from the first eligible day
                a = max(first, pd.Timestamp(a))
                months = ((pd.Timestamp(z) - a).days + 1) / 30.44
            r["periods"][p] = row(tr, a, z, months) | {"months": round(months, 1)}
            r["periods"][p]["p_side"], r["periods"][p]["p_night"] = placebos(sig, a, z)
        for y in range(2022, 2027):
            a = first if y == first.year else pd.Timestamp(f"{y}-01-01")
            z = min(pd.Timestamp(f"{y}-12-31"), pd.Timestamp(H.END))
            months = ((z - a).days + 1) / 30.44
            r["years"][y] = row(tr, a, z, months)
            r["years"][y]["p_side"], r["years"][y]["p_night"] = placebos(sig, a, z)
        r["all_p_side"], r["all_p_night"] = placebos(sig, "2021-10-01", H.END)
        res[name] = r
        res[name + "_tr"] = tr
    a9, a1 = res.pop("vix9d_tr"), res.pop("vix1d_tr")
    # check: the unchanged code still reproduces the study's saved VIX1D trades
    saved = pd.read_csv(os.path.join(OUT, "..", "study1221", "trades_F7.csv"))
    res["reproduces_study"] = bool(list(saved["entry_t"]) == list(a1["entry_t"]) and abs(saved["usd"].sum() - a1["usd"].sum()) < 0.01)
    ov = {}
    for p, a, z, _ in PERIODS[1:] + [("All 2023-26", "2023-01-01", "2026-12-17", 0)]:
        s9, s1 = ({x for x in pd.to_datetime(t["day"]) if pd.Timestamp(a) <= x <= pd.Timestamp(z)} for t in (a9, a1))
        both = s9 & s1
        u = lambda days: round(float(a9[pd.to_datetime(a9["day"]).isin(days)]["usd"].sum()))
        ov[p] = {"vix9d": len(s9), "vix1d": len(s1), "both": len(both),
                 "pct_of_vix1d": round(100 * len(both) / len(s1)), "pct_of_vix9d": round(100 * len(both) / len(s9)),
                 "net_both": u(both), "net_only9": u(s9 - s1),
                 "net_only1": round(float(a1[pd.to_datetime(a1["day"]).isin(s1 - s9)]["usd"].sum()))}
    res["overlap"] = ov
    a9.to_csv(os.path.join(OUT, "trades_vix9d.csv"), index=False)
    json.dump(res, open(os.path.join(OUT, "out.json"), "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
