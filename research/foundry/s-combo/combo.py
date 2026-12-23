"""s-combo (PREREG a3f5f577): judge the rule-M book (pick.py) on 2026 H1, Jul-Oct, fresh + full gauntlet + MFFU payouts.
PAPER RESEARCH ONLY: never touches engine/, server.py, live_model*.json, sizing or arming.

    python -X utf8 research/foundry/s-combo/combo.py            # -> results.json, book_trades.csv, printed tables
    python -X utf8 research/foundry/s-combo/combo.py --quick    # 20 placebo draws, 400 MFFU paths (plumbing check)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import members as MB  # noqa: E402
import pick as PK  # noqa: E402

H = MB.H
QUICK = "--quick" in sys.argv
NPLAC = 20 if QUICK else 200
PATHS = 400 if QUICK else 4000
N_VARIANTS = 5   # A, B, A-, A+, B- (A- + ATLAS: the MFFU-fit book + ATLAS)
RISK = 250.0


# ------------------------------------------------------------------------------------------ period table
def ptable(t):
    out = []
    for name, a, z in H.PERIODS:
        w = t[(t["day"] >= a) & (t["day"] <= z)]
        dl = PK.daily(t, a, z)
        eq = dl.cumsum()
        weeks = max(1e-9, len(dl) / 5.0)
        months = max(1e-9, len(dl) / 21.0)
        x = w["usd"].to_numpy(float)
        out.append({"name": name, "trades": int(len(w)), "per_week": round(len(w) / weeks, 2),
                    "pf": round(PK.pf(w["usd"]), 3) if len(w) else None, "net": round(float(x.sum()), 0),
                    "usd_month": round(float(x.sum()) / months, 0), "max_dd": round(float((eq.cummax() - eq).max()), 0),
                    "win_pct": round(100 * float((x > 0).mean()), 1) if len(x) else None})
    return out


def max_open(t):
    ev = sorted([(a, 1) for a in t["entry_t"]] + [(b, -1) for b in t["exit_t"]], key=lambda e: (e[0], e[1]))
    n = m = 0
    for _, d in ev:
        n += d
        m = max(m, n)
    return m


# ------------------------------------------------------------------------------------------ trade-replay placebo
def replay_sig(t):
    """member trades -> harness signal (same entry time, stop distance, target distance, planned exit)."""
    t = t.copy()
    kw = {}
    rs = set(t["reason"].astype(str))
    sig = pd.DataFrame({"time": t["entry_t"].to_numpy(np.int64), "side": t["side"].astype(int).to_numpy(),
                        "stop_pts": t["risk_pts"].to_numpy(float)})
    if t["target_pts"].notna().any():
        sig["target_pts"] = t["target_pts"].to_numpy(float)
    if "TIME" in rs:                                   # time-exit member: planned exit known on TIME rows, median hold elsewhere
        hold = (t["exit_t"] - t["entry_t"])[t["reason"].isin(["TIME", "ROLL"])].median()
        sig["exit_time"] = np.where(t["reason"].isin(["TIME", "ROLL"]), t["exit_t"], t["entry_t"] + hold).astype(np.int64)
    else:                                              # EOD member: flat at its own EOD minute
        eod = t[t["reason"] == "EOD"]
        if len(eod):
            x = pd.to_datetime(eod["exit_t"] - 300, unit="s", utc=True).dt.tz_convert(H.ET)
            kw["eod_mod"] = int(np.median(x.dt.hour * 60 + x.dt.minute)) + 5
    return sig, kw


def eq_usd(tr, sym="NQ"):
    if len(tr) == 0:
        return 0.0
    tr = tr[pd.to_datetime(tr["day"]) <= pd.Timestamp(H.END)]
    return float((tr["usd"] / (tr["risk_pts"] * H.pv_of(sym) * tr["qty"]) * RISK).sum())


LANE_SIG = {"WVB": ("s-volbreak/run.py", lambda R: R.wvb("NQ"), {"one_at_a_time": True})}


def sig_for(lane, mid):
    """PREREG replay signal; WVB's planned exit (first profitable open) is not a fixed time, so its exact signal comes from
    its lane's own code (s-volbreak wvb(), same simulator flags) -- see RESULT.md 'deviations'."""
    if mid in LANE_SIG:
        rel, fn, kw = LANE_SIG[mid]
        return fn(MB._load("scombo_" + mid, rel)), dict(kw)
    return replay_sig(MB.member(lane, mid, "NQ"))


def null_job(args):
    mid, lane, mode, seed, n = args
    sig, kw = sig_for(lane, mid)
    rng = np.random.default_rng(seed)
    T, O, *_ = H.arrays("NQ")
    rth = H.load_bars("NQ", "5m")["rth"].to_numpy()
    times = np.array([H._ts(x) for x in sig["time"]], np.int64)
    ii = np.clip(np.searchsorted(T, times), 0, len(T) - 1)
    if "stop" in sig and sig["stop"].notna().any():          # H.placebo: stops become distances from the entry bar open
        sig = sig.copy()
        sig["stop_pts"] = np.abs(O[ii] - sig["stop"].to_numpy(float))
        sig = sig.drop(columns=["stop"])
    hold = (np.array([H._ts(x) for x in sig["exit_time"]]) - times) if "exit_time" in sig else None
    out = []
    for _ in range(n):
        p = sig.copy()
        if mode == "direction":
            p["side"] = rng.choice([-1, 1], len(p))
        else:
            j = ii.copy()
            todo = np.ones(len(p), bool)
            for _try in range(12):
                k = rng.integers(1, 21, todo.sum()) * rng.choice([-1, 1], todo.sum())
                cand = np.clip(np.searchsorted(T, times[todo] + k * 86400), 0, len(T) - 2)
                ok = (np.abs(T[cand] - (times[todo] + k * 86400)) <= 600) & (rth[cand] == rth[ii[todo]])
                idx = np.flatnonzero(todo)
                j[idx[ok]] = cand[ok]
                todo[idx[ok]] = False
                if not todo.any():
                    break
            p["time"] = T[j]
            if hold is not None:
                p["exit_time"] = T[j] + hold
        out.append(eq_usd(H.simulate(p, "NQ", **kw)))
    return mid, mode, out


def fidelity(lane, mid):
    t = MB.member(lane, mid, "NQ")
    sig, kw = sig_for(lane, mid)
    rb = H.simulate(sig, "NQ", **kw)
    w = lambda x, c: x[(pd.to_datetime(x["day"]) >= PK.A) & (pd.to_datetime(x["day"]) <= PK.Z)]
    stored = float(w(t, 0)["usd"].sum())
    rbw = w(rb, 0)
    reb = eq_usd(rbw)
    return {"stored_2125": round(stored, 0), "rebuilt_2125": round(reb, 0), "rebuilt_full": round(eq_usd(rb), 0),
            "trades_stored": int(len(w(t, 0))), "trades_rebuilt": int(len(rbw))}


# ------------------------------------------------------------------------------------------ ATLAS + MFFU
def atlas_frame():
    sys.path.insert(0, os.path.join(FOUNDRY, "s-prop"))
    import run as SP  # noqa
    rows, to = SP.load_atlas()
    t = pd.DataFrame(rows)
    t["day"] = pd.to_datetime(t["day"])
    t["usd"] = t["r"] * RISK
    t["member"] = "ATLAS"
    t["exit_t"] = t["entry_t"]
    return t, to


def prop_rows(t):
    et = lambda x: (pd.to_datetime(x, unit="s", utc=True).tz_convert(H.ET))
    out = []
    for r in t.itertuples():
        x = et(int(r.exit_t))
        out.append({"day": r.day.strftime("%Y-%m-%d"), "entry_t": int(r.entry_t), "r": float(r.usd) / RISK, "mae_r": None,
                    "pts": None, "exit_m": x.hour * 60 + x.minute})
    return out


def mffu(key, t):
    sys.path.insert(0, os.path.join(FOUNDRY, "s-prop"))
    import run as SP  # noqa
    cal = SP.calendar()
    rows = prop_rows(t)
    res = {}
    for pool, start in (("MAIN", None), ("RECENT", "2026-01-01")):
        _, r = SP.sim_cell(((key, pool), rows, cal, start, PATHS, SP.MAE_DEFAULT))
        res[pool] = r
    return key, res


# ------------------------------------------------------------------------------------------ main
def book_of(mem):
    return pd.concat([MB.member(m["lane"], m["id"], "NQ") for m in mem], ignore_index=True).sort_values("entry_t")


def main():
    mem, cand, passing = PK.pick()
    memm, _, _ = PK.pick(cap=0.20)
    memp, _, _ = PK.pick(cap=0.40)
    A = book_of(mem)
    Am, Ap = book_of(memm), book_of(memp)
    AT, at_to = atlas_frame()
    B = pd.concat([A, AT[A.columns.intersection(AT.columns)]], ignore_index=True).sort_values("entry_t")
    Bm = pd.concat([Am, AT[Am.columns.intersection(AT.columns)]], ignore_index=True).sort_values("entry_t")
    res = {"prereg": "a3f5f577", "members": [{k: m[k] for k in ("lane", "id", "name", "trades", "net", "pf", "sharpe", "years")}
                                             for m in mem],
           "candidates": [{k: c.get(k) for k in ("lane", "id", "trades", "net", "pf", "sharpe", "years", "m1", "m2", "taken", "corr_in")}
                          for c in sorted(cand, key=lambda c: -c["sharpe"])]}
    res["A"] = {"periods": ptable(A), "max_open": max_open(A)}
    res["A-"] = {"ids": [m["id"] for m in memm], "periods": ptable(Am)}
    res["A+"] = {"ids": [m["id"] for m in memp], "periods": ptable(Ap)}
    res["B"] = {"periods": ptable(B), "atlas_to": at_to}
    res["B-"] = {"periods": ptable(Bm)}
    res["ATLAS"] = {"periods": ptable(AT)}
    res["member_periods"] = {m["id"]: ptable(MB.member(m["lane"], m["id"], "NQ")) for m in mem}
    # ES
    es = {}
    for m in mem:
        e = MB.member(m["lane"], m["id"], "ES")
        if e is None or len(e) == 0:
            es[m["id"]] = None
            continue
        w = e[(e["day"] >= PK.A) & (e["day"] <= PK.Z)]
        es[m["id"]] = {"trades": int(len(w)), "net": round(float(w["usd"].sum()), 0), "pf": round(PK.pf(w["usd"]), 2) if len(w) else None,
                       "from": str(e["day"].min().date())}
    tot = [v for v in es.values() if v]
    res["es"] = {"members": es, "book_net_2125": round(sum(v["net"] for v in tot), 0), "trades": sum(v["trades"] for v in tot)}
    # fidelity + placebo
    res["fidelity"] = {m["id"]: fidelity(m["lane"], m["id"]) for m in mem}
    jobs = [(m["id"], m["lane"], mode, 7 + i, NPLAC) for i, m in enumerate(mem) for mode in ("direction", "time")]
    with Pool(3) as p:
        nulls = p.map(null_job, jobs)
    act = sum(v["rebuilt_full"] for v in res["fidelity"].values())
    for mode in ("direction", "time"):
        mat = np.array([o for mid, md, o in nulls if md == mode]).sum(axis=0)
        res[f"placebo_{mode}"] = {"actual_rebuilt": round(act, 0), "null_mean": round(float(mat.mean()), 0),
                                  "null_p95": round(float(np.percentile(mat, 95)), 0),
                                  "p": round(float((1 + (mat >= act).sum()) / (len(mat) + 1)), 4), "n": NPLAC}
        for mid in [m["id"] for m in mem]:
            one = np.array([o for m_, md, o in nulls if md == mode and m_ == mid][0])
            a1 = res["fidelity"][mid]["rebuilt_full"]
            res.setdefault("member_placebo", {}).setdefault(mid, {})[mode] = round(float((1 + (one >= a1).sum()) / (len(one) + 1)), 4)
    dl = PK.daily(A, "2021-10-18", H.END)
    res["dsr"] = H.deflated_sharpe(dl, N_VARIANTS)
    dl26 = PK.daily(A, "2026-01-01", H.END)
    res["dsr_2026_only"] = H.deflated_sharpe(dl26, N_VARIANTS)
    res["corr_live"] = H.corr_with_current(dl)
    res["corr_atlas_daily_full"] = round(float(dl.corr(PK.daily(AT, "2021-10-18", H.END))), 3)
    mon = A.groupby(A["day"].dt.to_period("M"))["usd"].sum()
    res["month_share_max"] = round(float(mon.max() / A["usd"].sum()), 3) if A["usd"].sum() > 0 else None
    # MFFU payouts
    with Pool(3) as p:
        pr = dict(p.starmap(mffu, [("A", A), ("A-", Am), ("B", B), ("B-", Bm), ("ATLAS", AT)]))
    res["mffu"] = pr
    # verdict
    P = res["A"]["periods"]
    allpos = all(p["net"] > 0 for p in P)
    strong = allpos and all((p["pf"] or 0) >= 1.15 for p in P) and res["placebo_direction"]["p"] < 0.05 and \
        res["placebo_time"]["p"] < 0.05 and (res["dsr"].get("dsr") or 0) >= 0.95 and res["es"]["book_net_2125"] > 0 and \
        res["A-"]["periods"][0]["net"] > 0 and res["A+"]["periods"][0]["net"] > 0 and (res["month_share_max"] or 1) <= 0.40
    w26 = A[(A["day"] >= "2026-01-01") & (A["day"] <= H.END)]["usd"]
    watch = allpos and P[0]["pf"] >= 1.10 and PK.pf(w26) >= 1.10 and \
        min(res["placebo_direction"]["p"], res["placebo_time"]["p"]) < 0.10 and res["A-"]["periods"][0]["net"] > 0 and \
        res["A+"]["periods"][0]["net"] > 0
    res["pf_2026"] = round(PK.pf(w26), 3)
    res["verdict"] = "STRONG" if strong else ("WATCH" if watch else "FAIL")
    res["variants"] = N_VARIANTS
    res["built"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    json.dump(res, open(os.path.join(HERE, "results_full.json" if not QUICK else "results_quick.json"), "w"), indent=1, default=str)
    A[["day", "entry_t", "exit_t", "side", "risk_pts", "reason", "r", "usd", "member"]].to_csv(os.path.join(HERE, "book_trades.csv"), index=False)
    print(json.dumps({k: res[k] for k in ("A", "A-", "A+", "B", "B-", "ATLAS", "es", "fidelity", "placebo_direction", "placebo_time",
                                          "member_placebo", "dsr", "corr_live", "month_share_max", "pf_2026", "verdict")},
                     indent=0, default=str))
    for k, v in pr.items():
        for pool, r in v.items():
            print(k, pool, {acc: (x["p_first_payout"], x["days_to_first_payout_med"], x["p_blown_first"], x["owner_usd_month"],
                                  x["ev_per_eval"], x["p_pass"], x["pass_days_med"]) for acc, x in r.items()})


if __name__ == "__main__":
    main()
