"""s-range: how good is the range forecast (PREREG.md). -> forecast.json. Research only.  python -X utf8 research/wave26/s-range/score.py"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
from tools import range_forecast as RF  # noqa: E402

PER = {"2022-25": ("2021-10-18", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-22"), "all": ("2021-10-18", "2026-12-22")}


def boot_p(d, n=2000, L=10, seed=5):
    """One-sided: share of block draws where the average error gap is not better than zero."""
    d = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    k = int(np.ceil(len(d) / L))
    s = rng.integers(0, len(d), (n, k))
    ix = ((s[:, :, None] + np.arange(L)) % len(d)).reshape(n, -1)[:, :len(d)]
    return round(float((d[ix].mean(1) <= 0).mean()), 4)


def table(f, preds, t, lohi=None):
    out = {}
    y, b = f[t], f[t + "_a20"]
    o = pd.concat(preds, axis=1).dropna().index.intersection(y.dropna().index)
    for k, (a, z) in PER.items():
        i = o[(o >= a) & (o <= z)]
        e0 = (b[i] - y[i]).abs()
        row = {"days": len(i), "real_mean": round(float(y[i].mean())), "miss_20day": round(float(e0.mean()), 1), "models": {}}
        for nm, p in preds.items():
            e = (p[i] - y[i]).abs()
            r = {"miss": round(float(e.mean()), 1), "better_pct": round(100 * (1 - float(e.mean() / e0.mean())), 1), "closer_days_pct": round(100 * float((e < e0).mean())),
                 "p": boot_p(e0 - e), "corr": round(float(np.corrcoef(np.log(p[i] / b[i]), np.log(y[i] / b[i]))[0, 1]), 2) if nm != "20-day" else None}
            if lohi and nm in lohi:
                w = lohi[nm]
                r["band80_holds_pct"] = round(100 * float(((y[i] >= w.lo[i]) & (y[i] <= w.hi[i])).mean()))
            row["models"][nm] = r
        out[k] = row
    return out


def main():
    f = RF.frame(False)
    res = {"prereg": "28e16e8f"}
    for t in RF.TARGETS:
        W = {m: RF.walk(f, t, m) for m in RF.MODELS if not (t == "rth" and m == "M4")}
        P = {m: w.pred for m, w in W.items()}
        P["yesterday"] = f[t].shift(1)
        q = (f[t] / f.vxn_move).shift(1).expanding(120).median()
        P["VXN move"] = f.vxn_move * q
        if t == "full":
            from tools.hubs import build_intermarket as IM
            H = IM.walk_forward(IM.daily())
            P["hub model"] = pd.Series((np.exp(H.lr) * H.atr20).to_numpy(), index=pd.to_datetime(H.sess.astype(str)))
            P["hub model"] = P["hub model"][~P["hub model"].index.duplicated()].reindex(f.index)
        res[t] = table(f, P, t, W)
    y, w = f.full, RF.walk(f, "full", "M3")
    k = w.pred.notna() & y.notna() & (f.index <= "2026-12-22")
    g = pd.DataFrame({"r": w.pred / f.full_a20, "real": y / f.full_a20, "pts": y})[k]
    res["fifths"] = [{"forecast_vs_usual": round(float(x.r.mean()), 2), "real_vs_usual": round(float(x.real.mean()), 2), "big_day_pct": round(100 * float((x.real >= 1.3).mean())), "days": len(x)}
                     for _, x in g.groupby(pd.qcut(g.r, 5))]
    X = f.loc[k, RF._cols("full", "M3")].to_numpy(float)
    P = RF.fit(X, f.loc[k, "full_y"].to_numpy(float))
    res["weights_pct_per_sd"] = {c: round(100 * float(v), 1) for c, v in zip(RF._cols("full", "M3"), P[2][1:])}
    res["yes_no_effect_pct"] = {c: round(100 * float(np.expm1(P[2][1 + i] / P[1][i]))) for i, c in enumerate(RF._cols("full", "M3")) if c in RF.CAL}
    json.dump(res, open(os.path.join(HERE, "forecast.json"), "w"), indent=1)
    return res


if __name__ == "__main__":
    r = main()
    for t in RF.TARGETS:
        for k, v in r[t].items():
            print(t, k, v["days"], "real", v["real_mean"], "20-day miss", v["miss_20day"], {m: (x["miss"], x["better_pct"], x["closer_days_pct"], x["p"], x.get("band80_holds_pct")) for m, x in v["models"].items()})
    print(r["fifths"], r["weights_pct_per_sd"], r["yes_no_effect_pct"])
