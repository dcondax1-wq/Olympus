"""s-bars addendum G: ATLAS split over several candle starts (2026). Reads the phase cache (run.py phase), writes split.json. Research only.
    python -X utf8 research/wave26/s-bars/split.py          # about 30 s"""
import json
import os
import pickle

import numpy as np
import pandas as pd

import rules as R
import run as Q
import score as S
H = R.H
A, Z = "2026-01-01", H.END


def size(t, risk):
    q = np.clip(np.floor(risk / (t.risk_pts * 2.0)), 1, 20)
    return t.assign(qty=q, usd=t.usd1 * q)


def split(books, risk):
    rows = pd.concat([size(b, risk).assign(k=i) for i, b in enumerate(books)]).sort_values(["entry_t", "k"])
    held, out = [], []
    for r in rows.to_dict("records"):
        held = [h for h in held if h["exit_t"] > r["entry_t"]]
        if any(h["side"] != r["side"] for h in held):
            continue
        held.append(r); out.append(r)
    return pd.DataFrame(out).sort_values("exit_t").reset_index(drop=True)


def odds(t, goal, days, harsh):
    """score.account, with the option to add all of one day's worst dips together before anything is banked."""
    if not harsh:
        return S.account(t, goal, A, Z, days)
    keep = S.low_water
    g = pd.DataFrame({"day": t.day.to_numpy(), "usd": t.usd.to_numpy(), "low": keep(t)}).groupby("day", as_index=False).sum()
    S.low_water = lambda x: np.minimum(x.low.to_numpy(), x.usd.to_numpy())
    try:
        return S.account(g, goal, A, Z, days)
    finally:
        S.low_water = keep


def line(t, days):
    t = S.cut(t, A, Z)
    r = (t.risk_pts * 2 * t.qty).groupby(t.day).sum()
    d = {"n": len(t), "net": round(t.usd.sum()), "max_dd": round(H._dd(t.sort_values("exit_t").usd.to_numpy())), "risk_a_trading_day": round(r.mean()), "trading_days": len(r)}
    for nm, g in (("eval", 1500), ("payout", 1350)):
        for h in (False, True):
            q = odds(t, g, days, h)
            d[f"{nm} {'harsh' if h else 'kind'}"] = [q["yes_pct"], q["blown_pct"]]
    return d


def main():
    ph = pickle.load(open(os.path.join(Q.CACHE, "phase.pkl"), "rb"))
    B = [ph[("shift", k)]["BOOK"] for k in range(5)]
    days = pd.Index(sorted(H.load_bars("NQ", "5m")["day"].unique()))
    out = {f"one clock :0{k}": line(B[k], days) for k in range(5)}
    four = [out[f"one clock :0{k}"] for k in range(1, 5)]
    out["average of :01-:04"] = {c: (np.mean([f[c] for f in four], axis=0).round(1).tolist()) for c in four[0]}
    out["split :01-:04, $62.50 each"] = line(split(B[1:], 62.5), days)
    out["split all five, $50 each"] = line(split(B, 50.0), days)
    a, s = out["average of :01-:04"], out["split :01-:04, $62.50 each"]
    out["marks"] = {"net >= 80% of average": s["net"] >= 0.8 * a["net"], "smaller drawdown": s["max_dd"] < a["max_dd"], "better eval odds, harsh": s["eval harsh"][0] > a["eval harsh"][0]}
    json.dump(out, open(os.path.join(Q.HERE, "split.json"), "w"), indent=1, default=float)
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    main()
