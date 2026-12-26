"""s-cap's own checker (wave 12-26, paper research only). It shares NO code with tools/quant/harness.py or a lane, on purpose:
a bug there must not be able to hide here. Input = a trade list, output = what is left after honest checks.

    python -X utf8 research/wave26/s-cap/audit.py atlas          # the live ATLAS ledger, the base every lane compares with

resim(): entry at the open of the first 5m bar at / after the signal time, 1 tick worse; stop before target inside one bar; a gap
through the stop fills at the open; $1.90 a micro round trip; flat by 15:55 ET; never across a contract roll.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PV = {"NQ": 2.0, "ES": 5.0}
PERIODS = [("2021-25", "2021-10-01", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-31")]


def bars(sym="NQ"):
    d = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv")).drop_duplicates("time").sort_values("time")
    et = pd.to_datetime(d["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    rolls = sorted(int(r["switch_t"]) for r in json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"])
    t = d["time"].to_numpy(np.int64)
    return {"t": t, "o": d["open"].to_numpy(float), "h": d["high"].to_numpy(float), "l": d["low"].to_numpy(float), "c": d["close"].to_numpy(float),
            "mod": (et.dt.hour * 60 + et.dt.minute).to_numpy(), "seg": np.searchsorted(rolls, t, side="right"),
            "day": (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize().to_numpy()}


def _ends(B, flat):
    """Last bar index each entry bar may be held to: same trading day, same contract, before the flat time."""
    key = "end%d" % flat
    if key not in B:
        n = len(B["t"])
        brk = np.ones(n, bool)                                           # brk[j]: bar j is the last one a trade may live in
        brk[:-1] = (B["seg"][1:] != B["seg"][:-1]) | (B["day"][1:] != B["day"][:-1]) | ((B["mod"][1:] >= flat) & (B["mod"][1:] < 1080))
        idx = np.flatnonzero(brk)
        B[key] = idx[np.searchsorted(idx, np.arange(n))]
    return B[key]


def resim(B, sig, sym="NQ", slip_ticks=1, comm=1.90, flat=955):
    """sig: dicts with t, side, stop_d (points) or stop (price), target_d / target or None. Use DISTANCES for any ledger saved
    before the newest contract roll: the back-adjusted price level moves at every roll, the distances do not."""
    out, n, E = [], len(B["t"]), _ends(B, flat)
    for s in sig:
        i = int(np.searchsorted(B["t"], s["t"]))
        if i >= n - 1 or B["t"][i] - s["t"] > 3600:
            continue
        d, ref, sl, z = s["side"], B["o"][i], slip_ticks * 0.25, E[i] + 1
        stop = s["stop"] if s.get("stop") is not None else ref - d * s["stop_d"]
        tgt = s["target"] if s.get("target") is not None else (ref + d * s["target_d"] if s.get("target_d") else None)
        if (ref - stop) * d <= 0:
            continue
        hs = (B["l"][i:z] <= stop) if d > 0 else (B["h"][i:z] >= stop)
        ks = int(hs.argmax()) if hs.any() else 10 ** 9
        kt = 10 ** 9
        if tgt is not None:
            ht = (B["h"][i:z] >= tgt) if d > 0 else (B["l"][i:z] <= tgt)
            kt = int(ht.argmax()) if ht.any() else 10 ** 9
        if ks <= kt and ks < 10 ** 9:
            o = B["o"][i + ks]
            px = stop if ks == 0 else (min(stop, o) if d > 0 else max(stop, o))
        else:
            px = tgt if kt < 10 ** 9 else B["c"][z - 1]
        pts = (px - ref) * d - 2 * sl
        out.append({"day": pd.Timestamp(B["day"][i]), "t": int(B["t"][i]), "usd": pts * PV[sym] - comm, "r": pts / abs(ref - stop)})
    return pd.DataFrame(out)


def pf(x):
    loss = -x[x < 0].sum()
    return float(x[x > 0].sum() / loss) if loss > 0 else float("nan")


def maxdd(x):
    e = np.r_[0.0, np.cumsum(x)]
    return float((np.maximum.accumulate(e) - e).max())


def periods(tr, col="usd"):
    rows = []
    for name, a, z in PERIODS:
        x = tr.loc[(tr["day"] >= a) & (tr["day"] <= z)].sort_values("t")
        if len(x):
            months = max(1.0, (min(pd.Timestamp(z), tr["day"].max()) - max(pd.Timestamp(a), tr["day"].min())).days / 30.44)
            v = x[col].to_numpy(float)
            rows.append({"period": name, "n": len(v), "pf": round(pf(v), 2), "net": round(v.sum()), "usd_month": round(v.sum() / months), "max_dd": round(maxdd(v))})
    return rows


def boot_month(tr, col="usd", n=4000, block=10, seed=26):
    """Range of $ a month: whole blocks of 10 trading days drawn again and again (keeps losing streaks together)."""
    days = pd.bdate_range(tr["day"].min(), tr["day"].max())
    x = tr.groupby("day")[col].sum().reindex(days, fill_value=0.0).to_numpy(float)
    rng, k = np.random.default_rng(seed), math.ceil(len(x) / block)
    st = rng.integers(0, len(x), (n, k))
    m = np.array([x[(s[:, None] + np.arange(block)).ravel() % len(x)][:len(x)].mean() for s in st]) * 21
    return {"mean": round(float(x.mean() * 21)), "low5": round(float(np.percentile(m, 5))), "high95": round(float(np.percentile(m, 95))),
            "p_not_positive": round(float((m <= 0).mean()), 4)}


def flip_p(r, n=20000, seed=26):
    """Chance that coin-flip signs on the same trade sizes do this well: a rough test, only for near-symmetric trades."""
    r = np.asarray(r, float)
    rng = np.random.default_rng(seed)
    s = np.array([(rng.choice([-1, 1], len(r)) * np.abs(r)).sum() for _ in range(n)])
    return round(float((1 + (s >= r.sum()).sum()) / (n + 1)), 4)


def random_entry_p(B, sig, sym="NQ", n=300, seed=26, later_only=True):
    """Same time of day, same side, same stop and goal distance, on another day: is the PICK worth anything?
    Only LATER days (1 to 20) by default: the days before a signal hold the move that made it, so they are not a fair coin (s-book found this)."""
    rng = np.random.default_rng(seed)
    rel = []
    for s in sig:
        i = int(np.searchsorted(B["t"], s["t"]))
        if i < len(B["t"]):
            ref = B["o"][i]
            sd = s["stop_d"] if s.get("stop") is None else abs(ref - s["stop"])
            td = s.get("target_d") if s.get("target") is None else abs(s["target"] - ref)
            rel.append({"t": s["t"], "side": s["side"], "stop_d": sd, "target_d": td})
    act = resim(B, sig, sym)["usd"].sum()
    null = []
    for _ in range(n):
        z = [dict(q, t=q["t"] + int((1 if later_only else rng.choice([-1, 1])) * rng.integers(1, 21)) * 86400) for q in rel]
        v = resim(B, z, sym)["usd"]
        null.append(v.mean() * len(sig) if len(v) else 0.0)            # weekend draws drop out: compare per trade
    null = np.array(null)
    return {"actual": round(float(act)), "random_mean": round(float(null.mean())), "random_95": round(float(np.percentile(null, 95))),
            "p": round(float((1 + (null >= act).sum()) / (n + 1)), 4)}


def sharpe_after_tries(daily, tries):
    """Bailey / Lopez de Prado: chance the daily Sharpe is above what the best of `tries` worthless ideas would show."""
    from statistics import NormalDist
    N, x = NormalDist(), np.asarray(daily, float)
    T, sr = len(x), x.mean() / x.std(ddof=1)
    z = (x - x.mean()) / x.std()
    g = 0.5772156649
    best = 0.0 if tries <= 1 else math.sqrt(1 / T) * ((1 - g) * N.inv_cdf(1 - 1 / tries) + g * N.inv_cdf(1 - 1 / (tries * math.e)))
    return round(N.cdf((sr - best) * math.sqrt(T - 1) / math.sqrt(1 - (z ** 3).mean() * sr + ((z ** 4).mean() - 1) / 4 * sr ** 2)), 4)


def atlas():
    L = pd.read_csv(os.path.join(ROOT, "research", "handoff", "2026-10-25", "ATLAS_TRADE_LEDGER.csv"))
    L = L[L["book"] == "ALONE_USD500"].copy()
    L["day"], L["t"] = pd.to_datetime(L["day"]), L["entry_t"].astype(np.int64)
    L["usd1"] = L["pnl"] / L["qty"]                                   # $ per 1 micro
    L = L.sort_values("t").reset_index(drop=True)
    B = bars()
    has = L["entry_px"].notna() & L["stop_px"].notna()
    sig = [{"t": int(r.t), "side": int(r.dir), "stop_d": abs(r.entry_px - r.stop_px), "target_d": abs(r.target_px - r.entry_px) if pd.notna(r.target_px) else None} for r in L[has].itertuples()]
    days = pd.bdate_range(L["day"].min(), L["day"].max())
    out = {"trades": len(L), "with_prices": int(has.sum()), "first": str(L["day"].min().date()), "last": str(L["day"].max().date()),
           "ledger_1_micro": periods(L.assign(usd=L["usd1"])), "ledger_usd500": periods(L.assign(usd=L["pnl"])),
           "month_usd500": boot_month(L.assign(usd=L["pnl"])),
           "by_member": {k: periods(g.assign(usd=g["usd1"])) for k, g in L.groupby("setup_id")},
           "plain_resim_1_micro (no breakeven, no 15-minute check)": periods(resim(B, sig)),
           "random_entries": random_entry_p(B, sig),
           "chance_real_after_tries": {str(k): sharpe_after_tries(L.groupby("day")["usd1"].sum().reindex(days, fill_value=0.0), k) for k in (1, 100, 1405)}}
    json.dump(out, open(os.path.join(HERE, "atlas_base.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["atlas"]:
        atlas()
    else:
        print(__doc__)
