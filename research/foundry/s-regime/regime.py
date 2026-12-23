"""s-regime (PREREG.md 17e7c779): pre-session day classifier (gamma / compression / slope / vol stretch, thresholds = 2021-25
percentiles of the inputs) routing the foundry's TREND members to trend days and REVERSION members to range days.
Members are re-run from their lane code (orb / auction / ict via the s-book runners) or read from the lane's committed trade file.
PAPER RESEARCH ONLY: never touches engine/, server.py, live_model*.json, sizing or arming.

    python -X utf8 research/foundry/s-regime/regime.py            # everything -> results.json, days.csv, member_trades.csv
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
for p in (ROOT, os.path.join(ROOT, "tools", "quant")):
    if p not in sys.path:
        sys.path.insert(0, p)
import harness as H  # noqa: E402

RISK = 250.0
N_VARIANTS = 9
NNULL = 2000
P1 = ("2021-10-01", "2025-12-31")


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FOUNDRY, rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


B = _load("sregime_book", "s-book/book.py")            # s-book runners (lane code), eq_risk, stats, eval odds

# ============================================================================================ members (PREREG rule F)
FAMILY = {
    "TREND": ["ACDA", "DUAL", "ZBA5", "auction-OD", "auction-OTD", "auction-IBN", "WVB", "NR4S", "NR7S", "C6s", "C7s", "C8s",
              "N4", "N5", "s-volume-W5"],
    "REVERSION": ["S4-5m", "S10-5m", "S8-5m", "ACDC", "auction-POC", "auction-IBW", "auction-SPF", "auction-ONI", "auction-ORR",
                  "s-volume-W1", "D4"],
}
FILES = {  # lane's committed trade files (written by that lane's code): (folder, NQ file, ES file or None)
    "WVB": ("s-volbreak", "trades_WVB_NQ.csv", "trades_WVB_ES.csv"),
    "NR4S": ("s-volbreak", "trades_NR4S_NQ.csv", "trades_NR4S_ES.csv"),
    "NR7S": ("s-volbreak", "trades_NR7S_NQ.csv", "trades_NR7S_ES.csv"),
    "C6s": ("s-trend", "trades_C6s_NQ.csv", "trades_C6s_ES.csv"),
    "C7s": ("s-trend", "trades_C7s_NQ.csv", "trades_C7s_ES.csv"),
    "C8s": ("s-trend", "trades_C8s_NQ.csv", "trades_C8s_ES.csv"),
    "N4": ("trend", "trades_N4_NQ.csv", "trades_N4_ES.csv"),
    "N5": ("trend", "trades_N5_NQ.csv", "trades_N5_ES.csv"),
    "s-volume-W5": ("s-volume", "trades_W5_NQ.csv", None),
    "s-volume-W1": ("s-volume", "trades_W1_NQ.csv", None),
    "D4": ("s-dailyrev", "trades_D4_main.csv", "trades_D4_es.csv"),
}


def nb_net(n):
    if not isinstance(n, dict):
        return "unreadable"
    if n.get("net_2021_25") is not None:
        return float(n["net_2021_25"])
    per = n.get("periods") or []
    return float(per[0]["net"]) if per else None


def pick():
    d = json.load(open(os.path.join(FOUNDRY, "leaderboard.json")))
    by = {x["id"]: x for x in d["misses"]}
    fam_of = {i: f for f, ids in FAMILY.items() for i in ids}
    ok, why = {}, {}
    for mid, fam in fam_of.items():
        x = by.get(mid)
        if x is None:
            why[mid] = "not in leaderboard misses"; continue
        p = next((q for q in (x.get("periods") or []) if q["name"] == "2021-10..2025-12"), None)
        if not p or p["trades"] < 50 or not p["net"] > 0:
            why[mid] = f"2021-25 row {p and (p['trades'], p['net'])}"; continue
        nbs = [nb_net(n) for n in (x.get("neighbours") or [])]
        bad = [v for v in nbs if isinstance(v, float) and v <= 0]
        if bad:
            why[mid] = f"neighbour 2021-25 net {nbs}"; continue
        if any(v == "unreadable" for v in nbs):
            nbs = lane_neighbours(mid)
            if any(v is None or v <= 0 for v in nbs):
                why[mid] = f"neighbour 2021-25 net from the lane files {nbs}"; continue
        ok[mid] = {"family": fam, "name": x["name"], "lane": x["lane"], "source": x.get("source"), "params": x.get("params"),
                   "p1": p, "nb_2021_25": nbs}
    return ok, why


def lane_neighbours(mid):
    """leaderboard row with unreadable neighbours (D4): read the lane's own neighbour trade files."""
    if mid == "D4":
        out = []
        for f in ("trades_D4_down.csv", "trades_D4_up.csv"):
            t = pd.read_csv(os.path.join(FOUNDRY, "s-dailyrev", f))
            dd = pd.to_datetime(t["day"])
            out.append(round(float(t.loc[(dd >= P1[0]) & (dd <= P1[1]), "usd"].sum()), 0))
        return out
    return [None]


def from_file(mid, sym):
    lane, fnq, fes = FILES[mid]
    f = fnq if sym == "NQ" else fes
    if f is None:
        return None
    t = pd.read_csv(os.path.join(FOUNDRY, lane, f))
    if "r" not in t or t["r"].isna().all():
        raise ValueError("no stop in the lane's trades (no R): cannot size at $250 risk")
    if "entry_t" not in t:
        t["entry_t"] = pd.to_datetime(t["entry_et"], utc=True).astype("int64") // 10**9
        t["exit_t"] = pd.to_datetime(t["exit_et"], utc=True).astype("int64") // 10**9
    t = t[t["r"].notna()]
    o = pd.DataFrame({"day": pd.to_datetime(t["day"]), "entry_t": t["entry_t"].astype(np.int64),
                      "exit_t": t["exit_t"].astype(np.int64), "r": t["r"].astype(float)})
    o["usd"] = o["r"] * RISK
    o["usd_native"] = t["usd1"].astype(float).to_numpy() if "usd1" in t else t["usd"].astype(float).to_numpy()
    o["member"] = mid
    return o[o["day"] <= pd.Timestamp(H.END)].reset_index(drop=True)


def from_code(mid, sym):
    if mid in ("ZBA5",):
        O = B.lane("orb")
        m = B._CACHE.setdefault(("orb_m", sym), O.Mkt(sym, "5m"))
        O.PV_CUR = m.pv
        st = O.STRATS[mid]
        tr = O.frame(st[3](m, st[4]), m)
    elif mid == "S10-5m":
        R = B.lane("ict")
        sig = pd.DataFrame(R.I.s10_nyam(R.bars(sym), n=2))
        tr = H.simulate(sig, sym, eod_mod=R.I.EOD)
    elif mid == "S8-5m":
        R = B.lane("ict")
        sig = pd.DataFrame(R.I.s8_turtle(R.bars(sym), look=20))
        tr = H.simulate(sig, sym, eod_mod=R.I.EOD)
    else:
        tr = B.gen(mid, sym)[2]
    return B.eq_risk(tr, sym, mid)


def member_trades(mid, sym):
    t = from_file(mid, sym) if mid in FILES else from_code(mid, sym)
    if t is None:
        return None
    return t[["day", "entry_t", "exit_t", "usd", "r", "member"]]


# ============================================================================================ day classifier (PREREG)
def ctx_before(name, col, days):
    c = H.context_1d(name)[col].astype(float).dropna().sort_index()
    idx = np.searchsorted(c.index.values, days.values.astype("datetime64[ns]"), side="left") - 1   # last row dated < D
    v = np.where(idx >= 0, c.values[np.clip(idx, 0, None)], np.nan)
    # 10-day mean of the closes dated < D (for the vol stretch)
    m10 = c.rolling(10).mean().values
    s10 = np.where(idx >= 0, m10[np.clip(idx, 0, None)], np.nan)
    return v, s10


def features(sym):
    g = H.day_table(sym)
    g = g[g["c"].notna()].copy()
    rng = (g["h"] - g["l"]).astype(float)
    atr20 = rng.rolling(20).mean().shift(1)
    x = np.arange(20, dtype=float)
    xc = x - x.mean()
    slope = g["c"].astype(float).rolling(20).apply(lambda y: float(np.dot(xc, y - y.mean()) / np.dot(xc, xc)), raw=True).shift(1)
    f = pd.DataFrame(index=g.index)
    f["NR"] = rng.shift(1) / atr20
    f["ASLOPE"] = slope.abs() / atr20
    vname = "VXN" if sym == "NQ" else "VIX"
    v, m10 = ctx_before(vname, "close", f.index.to_series())
    f["V"] = v
    f["STRETCH"] = v / m10 - 1
    gex, _ = ctx_before("GEX", "gex", f.index.to_series())
    f["GEX"] = gex
    return f


def thresholds(fnq, vix_q90=None):
    w = fnq[(fnq.index >= P1[0]) & (fnq.index <= P1[1])]
    th = {"NR_q33": float(w["NR"].quantile(1 / 3)), "NR_q67": float(w["NR"].quantile(2 / 3)),
          "ASLOPE_q33": float(w["ASLOPE"].quantile(1 / 3)), "ASLOPE_q67": float(w["ASLOPE"].quantile(2 / 3)),
          "VXN_q90": float(w["V"].quantile(0.9))}
    v = H.context_1d("VIX")["close"].astype(float)
    v = v[(v.index >= P1[0]) & (v.index <= P1[1])]
    th["VIX_q90"] = float(v.quantile(0.9))
    return th


def votes(f, th, sym):
    out = pd.DataFrame(index=f.index)
    out["gamma"] = np.where(f["GEX"].isna(), np.nan, np.where(f["GEX"] < 0, 1, -1))
    out["compress"] = np.where(f["NR"].isna(), np.nan, np.where(f["NR"] < th["NR_q33"], 1, np.where(f["NR"] > th["NR_q67"], -1, 0)))
    out["slope"] = np.where(f["ASLOPE"].isna(), np.nan,
                            np.where(f["ASLOPE"] > th["ASLOPE_q67"], 1, np.where(f["ASLOPE"] < th["ASLOPE_q33"], -1, 0)))
    out["stretch"] = np.where(f["STRETCH"].isna(), np.nan,
                              np.where(f["STRETCH"] >= 0.05, -1, np.where(f["STRETCH"] <= -0.05, 1, 0)))
    vq = th["VXN_q90"] if sym == "NQ" else th["VIX_q90"]
    out["hivol"] = f["V"] > vq
    out["missing"] = out[["gamma", "compress", "slope", "stretch"]].isna().any(axis=1) | f["V"].isna()
    out["S"] = out[["gamma", "compress", "slope", "stretch"]].sum(axis=1, min_count=4)
    return out


def classify(vt, rule):
    """-> Series of 'T' / 'R' / 'A' (stand aside)."""
    if rule.startswith("score"):
        k = int(rule[-1])
        s = vt["S"]
        c = np.where(s >= k, "T", np.where(s <= -k, "R", "A"))
    else:
        s = vt[rule]
        c = np.where(s > 0, "T", np.where(s < 0, "R", "A"))
    c = np.where(vt["missing"] | vt["hivol"], "A", c)
    return pd.Series(c, index=vt.index)


VARIANTS = [("MAIN", "score2", False), ("NB_S1", "score1", False), ("NB_S3", "score3", False),
            ("GAMMA_ONLY", "gamma", False), ("COMPRESS_ONLY", "compress", False), ("SLOPE_ONLY", "slope", False),
            ("STRETCH_ONLY", "stretch", False), ("SWAPPED", "score2", True), ("UNGATED", None, False)]


def route(trades, fam, cls, swapped=False):
    """trades: all member trades (one frame); fam: member -> TREND/REVERSION; cls: day -> T/R/A."""
    if cls is None:
        return trades.copy()
    want = trades["member"].map(fam).map({"TREND": "R" if swapped else "T", "REVERSION": "T" if swapped else "R"})
    c = trades["day"].map(cls).fillna("A")
    return trades[(c == want).to_numpy()].reset_index(drop=True)


# ============================================================================================ nulls
def nulls(trades, fam, cls, seed=11):
    span = trades[(trades["day"] >= pd.Timestamp("2021-10-01")) & (trades["day"] <= pd.Timestamp(H.END))]
    days = pd.Index(sorted(cls.index))
    di = {d: i for i, d in enumerate(days)}
    span = span[span["day"].isin(di.keys())]
    mem = sorted(span["member"].unique())
    mi = {m: i for i, m in enumerate(mem)}
    M = np.zeros((len(mem), len(days)))
    np.add.at(M, (span["member"].map(mi).to_numpy(), span["day"].map(di).to_numpy()), span["usd"].to_numpy())
    isT = np.array([fam[m] == "TREND" for m in mem])
    lab = cls.reindex(days).fillna("A").to_numpy()

    def net(isT_, lab_):
        return float(M[isT_][:, lab_ == "T"].sum() + M[~isT_][:, lab_ == "R"].sum())

    actual = net(isT, lab)
    rng = np.random.default_rng(seed)
    nt = np.array([net(isT, rng.permutation(lab)) for _ in range(NNULL)])
    ns = np.array([net(rng.permutation(isT), lab) for _ in range(NNULL)])
    return {"actual": round(actual, 0), "p_time": round(float((1 + (nt >= actual).sum()) / (NNULL + 1)), 4),
            "p_side": round(float((1 + (ns >= actual).sum()) / (NNULL + 1)), 4),
            "null_time_mean": round(float(nt.mean()), 0), "null_side_mean": round(float(ns.mean()), 0), "draws": NNULL}


# ============================================================================================ main
def nets(t):
    out = []
    for _, a, b in H.PERIODS:
        x = t[(t["day"] >= pd.Timestamp(a)) & (t["day"] <= pd.Timestamp(b))]["usd"] if len(t) else pd.Series(dtype=float)
        out.append(round(float(x.sum()), 0))
    return out


def class_counts(cls, a, b):
    c = cls[(cls.index >= pd.Timestamp(a)) & (cls.index <= pd.Timestamp(b))]
    return {k: int((c == k).sum()) for k in ("T", "R", "A")}


def main():
    t0 = time.time()
    mem, why_out = pick()
    print("members:", {k: v["family"] for k, v in mem.items()}, "\nout by rule F:", why_out, flush=True)
    NQ, ES, dropped = {}, {}, {}
    for mid in list(mem):
        try:
            NQ[mid] = member_trades(mid, "NQ")
            try:
                e = member_trades(mid, "ES")
            except Exception as ex:                                 # ES run failing does not drop the NQ member
                e, mem[mid]["es_note"] = None, repr(ex)
            if e is not None:
                ES[mid] = e
            p = B.periods(NQ[mid])
            print(f"{mid:12s} {mem[mid]['family'][:5]} n {len(NQ[mid]):4d} | "
                  + " | ".join(f"{x['name'][:7]} ${x['net']:,.0f}" for x in p) + f"  ({time.time() - t0:.0f}s)", flush=True)
        except Exception as ex:                                     # rule F.5: cannot produce -> dropped, named
            dropped[mid] = repr(ex)
            mem.pop(mid)
            print("DROPPED", mid, ex, flush=True)
    fam = {m: v["family"] for m, v in mem.items()}
    ALL = pd.concat([NQ[m] for m in mem], ignore_index=True).sort_values("entry_t").reset_index(drop=True)
    ALL_ES = pd.concat([ES[m] for m in mem if m in ES], ignore_index=True).sort_values("entry_t").reset_index(drop=True)

    fnq = features("NQ")
    th = thresholds(fnq)
    vnq = votes(fnq, th, "NQ")
    fes = features("ES")
    ves = votes(fes, th, "ES")
    days_out = fnq.join(vnq)
    days_out["class_MAIN"] = classify(vnq, "score2")
    days_out.to_csv(os.path.join(HERE, "days.csv"), float_format="%.4f")
    print("thresholds", th, flush=True)

    res = {"thresholds_2021_25": th, "members": mem, "out_by_rule_F": why_out, "dropped": dropped, "variants": {}}
    for name, rule, sw in VARIANTS:
        cls = classify(vnq, rule) if rule else None
        tr = route(ALL, fam, cls, sw)
        s = B.summary(tr, N_VARIANTS)
        cls_es = classify(ves, rule) if rule else None
        te = route(ALL_ES, fam, cls_es, sw)
        es_p = B.periods(te, sym="ES") if len(te) else []
        s["es"] = {"net_2021_25": round(float(te[te["day"] <= pd.Timestamp(P1[1])]["usd"].sum()), 0) if len(te) else 0.0,
                   "trades_2021_25": int((te["day"] <= pd.Timestamp(P1[1])).sum()) if len(te) else 0,
                   "periods": es_p, "members_with_es": sorted(set(te["member"])) if len(te) else []}
        if cls is not None and not sw:
            s["nulls"] = nulls(ALL, fam, cls)
            s["class_days"] = {nm: class_counts(cls, a, b) for nm, a, b in H.PERIODS}
        s["by_family"] = {f: {"net_by_period": nets(tr[tr["member"].map(fam) == f])} for f in ("TREND", "REVERSION")}
        s["by_member"] = {m: nets(tr[tr["member"] == m]) for m in mem}
        res["variants"][name] = s
        pp = s["periods"]
        print(f"{name:14s} " + " | ".join(f"{x['name'][:7]} n{x['trades']} PF {x['pf']} ${x['net']:,.0f}" for x in pp)
              + f" | ES ${s['es']['net_2021_25']:,.0f} | DSR {s['dsr']} | nulls {s.get('nulls')}  ({time.time() - t0:.0f}s)",
              flush=True)
    # member-level: does the gate help each member? (MAIN routing vs ungated, 2026 combined)
    ALL.assign(day=ALL["day"].dt.date).to_csv(os.path.join(HERE, "member_trades.csv"), index=False)
    json.dump(res, open(os.path.join(HERE, "raw_results.json"), "w"), indent=1, default=str)
    print(f"done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
