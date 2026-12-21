"""Run the pre-registered ICT lane (PREREG.md 7bd18bf6): 5m NQ 2021-26 + ES, 1m NQ 2026 (+ 1m 2021-25 when it exists).

    python -X utf8 research/foundry/ict/run.py            # everything -> results.json, runs_*.json
    python -X utf8 research/foundry/ict/run.py --only1m   # only the 1m versions (after: python -X utf8 tools/nt_hist_1m.py build)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ict as I  # noqa: E402
from ict import H  # noqa: E402

NPLAC = 200
OUT = os.path.join(HERE, "results.json")
SESS_PRICE = {"50k": 91.80, "25k": 63.0}


# ============================================================================================ data
_B = {}


def bars(key):
    if key in _B:
        return _B[key]
    if key in ("NQ", "ES"):
        df = H.load_bars(key, "5m")
        _B[key] = I.Bars(df, 300)
    elif key == "NQ1M":
        df = H.load_bars("NQ", "1m").copy()
        if os.path.exists(I.NT1M):
            old = pd.read_csv(I.NT1M)
            old = old[old["time"] < int(df["t"].iloc[0])]
            idx = pd.to_datetime(old["time"].astype(np.int64), unit="s", utc=True).dt.tz_convert(H.ET)
            o = old[["open", "high", "low", "close", "volume"]].set_index(pd.DatetimeIndex(idx))
            o["t"] = old["time"].astype(np.int64).to_numpy()
            mod = o.index.hour * 60 + o.index.minute
            o["mod"] = mod
            o["day"] = (o.index + pd.Timedelta(hours=6)).tz_localize(None).normalize()
            o["rth"] = (mod >= 570) & (mod < 960)
            o["session"] = np.where(o["rth"], "RTH", "ETH")
            o["seg"] = np.searchsorted(H._rolls("NQ"), o["t"].to_numpy(), side="right")
            df = pd.concat([o, df]).sort_index()
            df = df[~df.index.duplicated()]
        _B[key] = I.Bars(df, 60)
        b = _B[key]
        H._ARR["NQ1M"] = (b.T, b.O, b.H, b.L, b.C, b.SEG, b.MOD, b.DAY)
    return _B[key]


def sim(sig_rows, key):
    if not sig_rows:
        return pd.DataFrame()
    sym = "NQ1M" if key == "NQ1M" else key
    if key == "NQ1M":
        bars(key)
    sig = pd.DataFrame(sig_rows)
    tr = H.simulate(sig.drop(columns=["stop_entry"], errors="ignore"), sym, eod_mod=I.EOD)
    if "stop_entry" in sig and len(tr):
        # S8 buy/sell-stop entry: the sim entered at the open of the touch bar; the real fill is the stop price
        m = sig.set_index(sig["time"].astype(np.int64))["stop_entry"]
        pv = H.pv_of(sym)
        slip = I.TICK
        for k in tr.index:
            ref = m.get(int(tr.at[k, "entry_t"]))
            if ref is None or np.isnan(ref):
                continue
            d = tr.at[k, "side"]
            new_fill = ref + d * slip
            pts = (tr.at[k, "exit"] - new_fill) * d
            tr.at[k, "entry"] = new_fill
            tr.at[k, "pts"] = pts
            tr.at[k, "usd"] = (pts * pv - H.COMM) * tr.at[k, "qty"]
            risk = abs(ref - tr.at[k, "stop"])
            tr.at[k, "risk_pts"] = risk
            tr.at[k, "r"] = pts / risk if risk > 0 else np.nan
    return tr


def daily_of(tr, key, start=None):
    b = bars(key)
    days = pd.Index(sorted(set(pd.to_datetime(b.DAY.astype("datetime64[D]")))))
    a = pd.Timestamp(start or "2021-10-18")
    days = days[(days >= a) & (days <= pd.Timestamp(H.END))]
    s = tr.groupby("day")["usd"].sum() if len(tr) else pd.Series(dtype=float)
    return s.reindex(days, fill_value=0.0)


# ============================================================================================ placebo (harness logic, any bars)
def placebo(sig_rows, key, mode, n=NPLAC, seed=7):
    rng_ = np.random.default_rng(seed)
    b = bars(key)
    T, O = b.T, b.O
    rth = (b.MOD >= 570) & (b.MOD < 960)
    base = sim(sig_rows, key)
    act = float(base["usd"].sum()) if len(base) else 0.0
    s = pd.DataFrame(sig_rows).copy()
    times = s["time"].astype(np.int64).to_numpy()
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    ref = O[ii]
    s["stop_pts"] = np.abs(ref - s["stop"].to_numpy(float))
    s["target_pts"] = np.abs(s["target"].to_numpy(float) - ref)
    s = s.drop(columns=[c for c in ("stop", "target", "limit", "limit_until", "stop_entry") if c in s])
    null = []
    for _ in range(n):
        p = s.copy()
        if mode == "direction":
            p["side"] = rng_.choice([-1, 1], len(p))
        else:
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _t in range(12):
                k = rng_.integers(1, 21, todo.sum()) * rng_.choice([-1, 1], todo.sum())
                cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
                ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
                if not todo.any():
                    break
            p["time"] = T[j]
        tr = H.simulate(p, "NQ1M" if key == "NQ1M" else key, eod_mod=I.EOD)
        null.append(float(tr["usd"].sum()) if len(tr) else 0.0)
    null = np.array(null)
    return round(float((1 + (null >= act).sum()) / (n + 1)), 4)


# ============================================================================================ eval (Builder, $250 fixed risk)
def eval_mc(tr, key, start, target, trail, horizon=60):
    dly = daily_of(tr, key, start)
    x = dly.to_numpy()
    st0 = 0.0
    res = []
    for k0 in range(len(x)):
        if len(x) - k0 < 10:
            break
        bal, peak, floor = st0, st0, st0 - trail
        out, used = "open", None
        for k in range(k0, min(k0 + horizon, len(x))):
            bal += x[k]
            if bal <= floor:
                out, used = "fail", k - k0 + 1
                break
            if bal >= target:
                out, used = "pass", k - k0 + 1
                break
            peak = max(peak, bal)
            floor = min(max(floor, peak - trail), st0 + 100)
        res.append((out, used))
    if not res:
        return None, None
    p = sum(1 for o, _ in res if o == "pass") / len(res)
    days = [u for o, u in res if o == "pass"]
    return round(100 * p, 1), (int(np.median(days)) if days else None)


# ============================================================================================ one variant
def run_variant(args):
    sid, key, val, main, es_too, start = args
    name, fn, pname, pmain, neigh, src = I.STRATS[sid]
    t0 = time.time()
    B = bars(key)
    E = bars("ES") if sid == "S6" and key == "NQ" else None
    if sid == "S6" and key == "ES":
        E = bars("NQ")
    if sid == "S6" and key == "NQ1M":
        return {"id": sid, "key": key, "val": val, "skipped": "no ES 1m data"}
    sig = fn(B, **{pname: val}, E=E)
    if start:
        sig = [s for s in sig if s["time"] >= pd.Timestamp(start, tz=H.ET).timestamp()]
    tr = sim(sig, key)
    out = {"id": sid, "key": key, "val": val, "main": main, "signals": len(sig), "fills": int(len(tr))}
    if len(tr) == 0:
        out["periods"] = []
        return out
    st = H.stats(tr, sym=("ES" if key == "ES" else None))
    out["periods"] = [{"name": p, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": float(r["PF"]) if pd.notna(r["PF"]) else None,
                       "net": float(r["net$"]), "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                       "win_pct": float(r["win%"]) if pd.notna(r["win%"]) else None} for p, r in st.iterrows()]
    out["by_year"] = {int(k): v for k, v in st.attrs["by_year"].items()}
    if main and key != "ES":
        mon = tr.groupby(pd.to_datetime(tr["day"]).dt.to_period("M"))["usd"].sum()
        tot = float(tr["usd"].sum())
        out["month_share_max"] = round(min(1.0, float(mon.max() / tot)), 3) if tot > 0 else None   # >1 (one month > all profit) clipped to 1
        out["placebo_p_side"] = placebo(sig, key, "direction")
        out["placebo_p_time"] = placebo(sig, key, "time")
        dly = daily_of(tr, key, start)
        out["dsr_detail"] = H.deflated_sharpe(dly, I.N_VARIANTS)
        out["dsr"] = out["dsr_detail"].get("dsr")
        out["corr_live"] = H.corr_with_current(dly)
        p50, d50 = eval_mc(tr, key, start, 3000, 2000)
        p25, d25 = eval_mc(tr, key, start, 1500, 1000)
        out["eval"] = {"p50k": p50, "days50k": d50, "p25k": p25, "days25k": d25,
                       "usd_per_pass_50k": round(SESS_PRICE["50k"] / (p50 / 100), 0) if p50 else None,
                       "usd_per_pass_25k": round(SESS_PRICE["25k"] / (p25 / 100), 0) if p25 else None}
        out["trades"] = [{"day": str(r.day)[:10], "side": int(r.side), "entry": r.entry, "exit": r.exit, "reason": r.reason,
                          "usd": round(r.usd, 2), "r": round(r.r, 3)} for r in tr.itertuples()]
    out["secs"] = round(time.time() - t0, 1)
    return out


def jobs(only1m=False):
    js = []
    have_old_1m = os.path.exists(I.NT1M)
    for sid, (name, fn, pname, pmain, neigh, src) in I.STRATS.items():
        for val, main in [(pmain, True), (neigh[0], False), (neigh[1], False)]:
            if not only1m:
                js.append((sid, "NQ", val, main, False, None))
            js.append((sid, "NQ1M", val, main, False, None if have_old_1m else "2026-01-01"))
        if not only1m:
            js.append((sid, "ES", pmain, True, False, None))
    return js


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only1m", action="store_true")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--ids", default="")
    a = ap.parse_args()
    js = jobs(a.only1m)
    if a.ids:
        js = [j for j in js if j[0] in a.ids.split(",")]
    with Pool(a.jobs) as p:
        res = p.map(run_variant, js, chunksize=1)
    tag = "1m" if a.only1m else ("sel" if a.ids else "all")
    path = os.path.join(HERE, f"runs_{tag}.json")
    json.dump(res, open(path, "w"), indent=1, default=float)
    print("wrote", path, len(res))


if __name__ == "__main__":
    main()
