"""s-prop: judge strategies by MFFU payouts (PREREG.md). Research only.
Run: python -X utf8 research/foundry/s-prop/run.py [--paths 4000]"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import mffu_sim as M  # noqa: E402

ET = ZoneInfo("America/New_York")
SEED, BLOCK, EVAL_DAYS, FUND_DAYS = 7, 5, 60, 126
MAE_DEFAULT = -0.5


def et_min(t):
    d = datetime.fromtimestamp(int(t), tz=timezone.utc).astimezone(ET)
    return d.hour * 60 + d.minute


# ---------------------------------------------------------------- trade lists -> rows {day, entry_t, r, mae_r, pts, exit_m}
def rows_anatomy(name):
    R = json.load(open(os.path.join(ROOT, "research", "anatomy", f"trades_{name}.json")))
    out = []
    for x in (dict(zip(R["cols"], r)) for r in R["rows"]):
        mae = x.get("mae_r")
        out.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]),
                    "mae_r": None if mae is None else min(float(mae), 0.0),
                    "pts": float(x["risk_pts"]) if x.get("risk_pts") else None, "exit_m": et_min(x["exit_t"])})
    return out


def load_atlas():
    rows = rows_anatomy("atlas")
    last = max(r["day"] for r in rows)
    F = json.load(open(os.path.join(ROOT, "research", "foundry", "s-book", "atlas_refresh", "atlas.json")))
    for x in F["trades"]:
        if x["day"] > last:
            rows.append({"day": x["day"], "entry_t": x["entry_t"], "r": float(x["r"]), "mae_r": None,
                         "pts": abs(float(x["entry"]) - float(x["stop"])), "exit_m": et_min(x["exit_t"])})
    return rows, F["data_to"]


def load_book():
    b = pd.read_csv(os.path.join(ROOT, "research", "foundry", "s-book", "book_trades.csv"))
    out = {}
    for m, g in b.groupby("member"):
        out[m] = [{"day": r.day, "entry_t": r.entry_t, "r": float(r.r), "mae_r": None, "pts": None,
                   "exit_m": et_min(r.exit_t)} for r in g.itertuples()]
    out["BOOK"] = sorted([x for v in out.values() for x in v], key=lambda x: x["entry_t"])
    return out


def load_atlasx(k):
    b = pd.read_csv(os.path.join(ROOT, "research", "foundry", "s-atlasx", f"trades_{k}.csv"))
    return [{"day": r.day, "entry_t": r.entry_t, "r": float(r.usd_micro) / (2 * float(r.risk_pts)),
             "mae_r": min(float(r.worst) / float(r.risk_pts), 0.0), "pts": float(r.risk_pts), "exit_m": et_min(r.exit_t)}
            for r in b.itertuples()]


def strategies():
    S = {}
    at, at_to = load_atlas()
    S["ATLAS"] = {"rows": at, "name": "ATLAS live (EMA + MACD + S/R)", "to": at_to}
    lit = rows_anatomy("lit")
    S["LIT"] = {"rows": lit, "name": "LIT live (Zlarior)", "to": max(r["day"] for r in lit)}
    bk = load_book()
    names = {"BOOK": "s-book near-miss book (8 members)", "S4-5m": "Power of Three", "ACDA": "Fisher ACD A",
             "ACDC": "Fisher ACD C", "DUAL": "Dual Thrust", "C1": "macro-day premium", "auction-POC": "POC magnet",
             "auction-OD": "Open-Drive", "auction-OTD": "Open-Test-Drive"}
    for k, v in bk.items():
        S[k] = {"rows": v, "name": names.get(k, k), "to": "2026-12-17"}
    for k, n in [("X1", "s-atlasx EMA Asia"), ("X2", "s-atlasx MACD Asia"), ("X3", "s-atlasx EMA NY AM")]:
        S[k] = {"rows": load_atlasx(k), "name": n, "to": "2026-12-17"}
    return S


# holiday half-days with trades but no full RTH session in harness.day_table: the old calendar dropped them, and every trade on
# them with it (d-pm audit item 6: ATLAS -$287, A- -$267, LIT -$422). Same 3 days d-pm/streams.calendar adds (s-fills 12-23).
HALF_DAYS = ("2023-04-07", "2025-01-09", "2026-04-03")


def calendar():
    import harness as H
    days = {d.strftime("%Y-%m-%d") for d in pd.to_datetime(H.day_table("NQ").index)}
    return sorted(days | set(HALF_DAYS))


def day_lists(rows, cal, risk, cap, mae_default, start=None, half=False):
    """per calendar day: list of (pnl, mae) in entry order at this risk / cap"""
    by = {}
    for x in sorted(rows, key=lambda r: r["entry_t"]):
        by.setdefault(x["day"], []).append(x)
    last = max(by) if by else cal[-1]
    days = [d for d in cal if d <= last and (start is None or d >= start)]
    out = []
    for d in days:
        L = []
        for x in by.get(d, []):
            if x["pts"]:
                q = max(1, min(cap, math.floor(risk / (x["pts"] * 2.0))))
                u = q * x["pts"] * 2.0
            else:
                u = risk
            mae = x["mae_r"] if x["mae_r"] is not None else min(x["r"], mae_default)
            L.append((x["r"] * u, min(mae, 0.0) * u, x["exit_m"]))
        out.append(L)
    return days, out


def strip(L, half=False):
    return [(p, m) for p, m, e in L if not half or e <= 13 * 60]


def boot_idx(n, length, rng):
    i = rng.integers(n)
    for _ in range(length):
        yield i
        i = rng.integers(n) if rng.random() < 1.0 / BLOCK else (i + 1) % n


def sim_cell(args):
    """one strategy x pool: every account. Returns dict of rows."""
    key, rows, cal, start, paths, mae_default = args
    res = {}
    for acc, (ev, fu, risk) in list(M.CHAINS.items()) + [("F25", (None, M.B25_FUND, 250.0))]:
        cap = (ev or fu).micros
        _, D = day_lists(rows, cal, risk, cap, mae_default, start)
        D = [strip(L) for L in D]
        rng = np.random.default_rng(SEED)
        outs = []
        for _ in range(paths):
            it = (D[i] for i in boot_idx(len(D), EVAL_DAYS + FUND_DAYS + 2, rng))
            outs.append(M.run_chain(it, ev, fu, EVAL_DAYS, FUND_DAYS))
        fp = [o["first_pay_day"] for o in outs if o["first_pay_day"] is not None]
        pd_ = [o["pass_day"] for o in outs if o["passed"] and o["pass_day"]]
        own = np.array([o["owner_usd"] for o in outs])
        price = ev.price if ev else 0.0
        res[acc] = {"p_pass": round(float(np.mean([o["passed"] for o in outs])), 3),
                    "pass_days_med": float(np.median(pd_)) if pd_ else None,
                    "p_first_payout": round(len(fp) / paths, 3),
                    "days_to_first_payout_med": float(np.median(fp)) if fp else None,
                    "p_blown_first": round(float(np.mean([o["blown_first"] for o in outs])), 3),
                    "owner_usd_6mo_mean": round(float(own.mean()), 0),
                    "owner_usd_month": round(float(own.mean()) / 6.0, 0),
                    "payouts_mean": round(float(np.mean([o["payouts"] for o in outs])), 2),
                    "ev_per_eval": round(float(own.mean()) - price, 0)}
    return key, res


# ---------------------------------------------------------------- December 23-31 (6 sessions, Dec 24 half day)
DEC_N, DEC_HALF = 6, 1


def december(key, rows, cal, paths):
    out = {}
    # (a) ATLAS's real funded state, this strategy's days
    _, D = day_lists(rows, cal, 250.0, 20, MAE_DEFAULT)
    rng = np.random.default_rng(SEED)
    req, own, blown = 0, [], 0
    for _ in range(paths):
        a = M.Acct(M.B25_FUND, bal=1946.0)
        a.started, a.days, a.traded_days, a.cycle_traded, a.best_day, a.cycle_start = True, 30, 20, 20, 1434.0, 0.0
        got = 0.0
        for j, i in enumerate(boot_idx(len(D), DEC_N, rng)):
            a.day(strip(D[i], half=(j == DEC_HALF)))
            got += a.payout()
            if a.blown:
                blown += 1
                break
        req += got > 0
        own.append(got * 0.8)
    out["atlas_state"] = {"p_request_by_dec31": round(req / paths, 3), "owner_usd_mean": round(float(np.mean(own)), 0),
                          "p_blown": round(blown / paths, 3)}
    # same from the 2026-only pool (RECENT)
    _, DR = day_lists(rows, cal, 250.0, 20, MAE_DEFAULT, "2026-01-01")
    rng = np.random.default_rng(SEED)
    req, own, blown = 0, [], 0
    for _ in range(paths):
        a = M.Acct(M.B25_FUND, bal=1946.0)
        a.started, a.days, a.traded_days, a.cycle_traded, a.best_day, a.cycle_start = True, 30, 20, 20, 1434.0, 0.0
        got = 0.0
        for j, i in enumerate(boot_idx(len(DR), DEC_N, rng)):
            a.day(strip(DR[i], half=(j == DEC_HALF)))
            got += a.payout()
            if a.blown:
                blown += 1
                break
        req += got > 0
        own.append(got * 0.8)
    out["atlas_state_recent"] = {"p_request_by_dec31": round(req / paths, 3), "owner_usd_mean": round(float(np.mean(own)), 0),
                                 "p_blown": round(blown / paths, 3)}
    # same, if the best-day rule were not binding (best day reset to 0)
    rng = np.random.default_rng(SEED)
    req = 0
    for _ in range(paths):
        a = M.Acct(M.B25_FUND, bal=1946.0)
        a.started, a.days, a.traded_days, a.cycle_traded, a.best_day = True, 30, 20, 20, 0.0
        got = 0.0
        for j, i in enumerate(boot_idx(len(D), DEC_N, rng)):
            a.day(strip(D[i], half=(j == DEC_HALF)))
            got += a.payout()
            if a.blown:
                break
        req += got > 0
    out["atlas_state_no_bestday"] = {"p_request_by_dec31": round(req / paths, 3)}
    # (b) fresh evals: pass inside the 6 sessions
    for acc, (ev, fu, risk) in M.CHAINS.items():
        _, D2 = day_lists(rows, cal, risk, ev.micros, MAE_DEFAULT)
        rng = np.random.default_rng(SEED)
        ps = 0
        for _ in range(paths):
            a = M.Acct(ev)
            for j, i in enumerate(boot_idx(len(D2), DEC_N, rng)):
                a.day(strip(D2[i], half=(j == DEC_HALF)))
                if a.blown:
                    break
                if a.passed():
                    ps += 1
                    break
        out["p_pass_" + acc] = round(ps / paths, 3)
    # (c) the real Dec 23-31 of 2021-2025 at $250 a trade (25K sizing)
    days, D = day_lists(rows, cal, 250.0, 20, MAE_DEFAULT)
    real = {}
    for y in range(2021, 2026):
        tot = 0.0
        for d, L in zip(days, D):
            if f"{y}-12-23" <= d <= f"{y}-12-31":
                tot += sum(p for p, m, e in L if not (d.endswith("12-24") and e > 13 * 60))
        real[str(y)] = round(tot, 0)
    out["real_dec23_31"] = real
    return out


def pf_net(rows, lo, hi):
    r = [x["r"] for x in rows if lo <= x["day"] <= hi]
    g, l = sum(v for v in r if v > 0), -sum(v for v in r if v < 0)
    return {"trades": len(r), "net_250": round(250 * sum(r), 0), "pf": round(g / l, 2) if l else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=4000)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    S = strategies()
    if a.only:
        S = {k: v for k, v in S.items() if k in a.only.split(",")}
    cal = calendar()
    jobs = []
    for k, s in S.items():
        jobs.append(((k, "MAIN"), s["rows"], cal, None, a.paths, MAE_DEFAULT))
        jobs.append(((k, "RECENT"), s["rows"], cal, "2026-01-01", a.paths, MAE_DEFAULT))
        jobs.append(((k, "MAE-1"), s["rows"], cal, None, a.paths, -1.0))
    with ProcessPoolExecutor(4) as ex:
        sims = dict(ex.map(sim_cell, jobs))
        decs = dict(zip(S, ex.map(december, list(S), [s["rows"] for s in S.values()], [cal] * len(S), [a.paths] * len(S))))
    out = []
    for k, s in S.items():
        main_, rec = sims[(k, "MAIN")], sims[(k, "RECENT")]
        pays = lambda r: any(v["p_first_payout"] >= 0.5 and (v["ev_per_eval"] > 0) for acc, v in r.items() if acc != "F25")
        label = "PAYS" if pays(main_) else ("MAYBE" if pays(rec) else "NO")
        out.append({"id": k, "name": s["name"], "data_to": s["to"], "trades": len(s["rows"]),
                    "hist": {"2021-25": pf_net(s["rows"], "2021-01-01", "2025-12-31"),
                             "2026": pf_net(s["rows"], "2026-01-01", "2026-12-31")},
                    "main": main_, "recent": rec, "mae_minus1": sims[(k, "MAE-1")], "december": decs[k], "label": label})
    n_var = len(jobs)
    json.dump({"built": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "paths": a.paths, "variants": n_var,
               "rows": out}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print("variants", n_var)
    for r in out:
        m, rc = r["main"], r["recent"]
        print(f"{r['id']:12s} {r['label']:5s} " + " | ".join(
            f"{acc} pay {m[acc]['p_first_payout']:.0%}/{rc[acc]['p_first_payout']:.0%} d{m[acc]['days_to_first_payout_med']} "
            f"blow {m[acc]['p_blown_first']:.0%} ${m[acc]['owner_usd_month']:.0f}/mo EV {m[acc]['ev_per_eval']:.0f}"
            for acc in ("B50", "B25", "R25", "F25")))
        print("    dec:", r["december"])


if __name__ == "__main__":
    main()
