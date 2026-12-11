"""WAVE 1211 freq-c: score the streams and stacks of DESIGN.md -> results.json. PAPER RESEARCH ONLY.
    FC_CACHE=<dir with L0/L1/L2/A0/A1 .pkl> python -X utf8 research/wave1211/freq-c/freqc.py [of_days_dir]
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pickle
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
FC = os.environ.get("FC_CACHE", "/tmp/fc")
OUT = os.path.join(HERE, "results.json")
ET = ZoneInfo("America/New_York")
SPANS = {"2021-25": ("2021-11-01", "2025-12-31"), "Jan-Jun 2026": ("2026-01-01", "2026-06-30"),
         "Jul-Oct16 2026": ("2026-07-01", "2026-10-16"), "Oct17-Dec3 2026": ("2026-10-17", "2026-12-03")}
EVALS = {"Builder 25K": {"target": 1500, "mll": 1000, "lock": 100, "dll": 600, "x": 0.5},
         "Builder 50K": {"target": 3000, "mll": 2000, "lock": 100, "dll": 1000, "x": 1.0}}
PRIO = {"LIT": 0, "ATLAS": 1, "BLITZ": 2, "OF": 3}
ATLAS_MEAS = 4.9 * 0.25 * 2.0     # measured extra slippage: 4.9 ticks a entry, $ per micro


# ------------------------------------------------------------------------------------------------ streams
def lit_stream(name):
    T = pickle.load(open(os.path.join(FC, f"{name}.pkl"), "rb"))
    out = [dict(src="LIT", m=name, day=t["day"], et=int(t["entry_t"]), xt=int(t["exit_t"]), usd=float(t["pnl"]),
                usd_m=float(t["pnl"]), worst=min(0.0, float(t.get("low", min(0.0, t["pnl"])))), R=float(t["r"]))
           for t in T["trades"]]
    return out, T["sessions"]


def atlas_stream(name):
    A = pickle.load(open(os.path.join(FC, f"{name}.pkl"), "rb"))
    out = []
    for k, L in A.items():
        for t in L:
            u = float(t["usd"]); q = float(t.get("qty") or 0)
            worst = -abs(float(t.get("risk_usd") or 0)) if t.get("exit_kind") == "STOP" else min(0.0, u)
            out.append(dict(src="ATLAS", m=k, day=t["day"], et=int(t["entry_t"]), xt=int(t["exit_t"]), usd=u,
                            usd_m=u - ATLAS_MEAS * q, worst=min(worst, u - ATLAS_MEAS * q), R=float(t.get("r") or 0)))
    return one_pos(out)


def blitz_stream():
    d = json.load(open(os.path.join(ROOT, "research", "runs", "blitz_2026_backtest.json"), encoding="utf-8"))
    c = d["trade_cols"]; ix = {k: c.index(k) for k in c}
    out = []
    for r in d["trades"]:
        u = float(r[ix["pnl"]]); q = float(r[ix["qty"]] or 1)
        mae = r[ix["mae"]]
        worst = -float(r[ix["risk_usd"]]) if r[ix["exit"]] == "stop" else (min(0.0, u, -float(mae) * 2.0 * q) if mae is not None else min(0.0, u))
        out.append(dict(src="BLITZ", m="blitz", day=r[ix["day"]], et=int(r[ix["entry_t"]]), xt=int(r[ix["exit_t"]]), usd=u, usd_m=u,
                        worst=worst, R=float(r[ix["r"]] or 0)))
    return out


def of_stream(days_dir):
    """HC + DF (engine/of_candidates rules) on the cloud tick days, 2 micros on the 50K (x1), per DESIGN: flag only."""
    if not days_dir or not os.path.isdir(days_dir):
        return []
    from engine import of_candidates as C
    S = C.sessions(C.load_bars(days_dir))
    out = []
    for s in S:
        for nm in ("HC", "DF"):
            tr = C.signal(nm, s)
            if not tr:
                continue
            # locate entry / exit bars for the one-position stack (same walk as of_candidates.trade)
            e, d, stop, risk = tr["entry"], tr["dir"], tr["stop"], tr["risk_pts"]
            j = next(i for i in range(len(s["o"])) if s["o"][i] == e and i > 0)
            tgt, xi = e + d * 2 * risk, len(s["o"]) - 1
            for i in range(j, len(s["o"])):
                if ((s["l"][i] <= stop) if d > 0 else (s["h"][i] >= stop)) or ((s["h"][i] >= tgt) if d > 0 else (s["l"][i] <= tgt)):
                    xi = i; break
            day = dt.datetime.strptime(s["date"], "%Y-%m-%d")
            hm0, hm1 = int(s["hm"][j]), int(s["hm"][xi])
            ts = lambda hm: int(dt.datetime(day.year, day.month, day.day, hm // 100, hm % 100, tzinfo=ET).timestamp())  # noqa
            q = 2.0
            out.append(dict(src="OF", m=nm, day=s["date"], et=ts(hm0), xt=ts(hm1) + 300,
                            usd=tr["usd"] * q, usd_m=tr["usd"] * q, worst=min(0.0, tr["usd"] * q, -risk * 2.0 * q if tr["exit"] == "stop" else 0.0),
                            R=tr["R"]))
    return out


def one_pos(T):
    out, busy = [], 0
    for t in sorted(T, key=lambda t: (t["et"], PRIO[t["src"]])):
        if t["et"] >= busy:
            out.append(t); busy = t["xt"]
    return out


# ------------------------------------------------------------------------------------------------ scoring
def daily(T, key="usd"):
    dl = collections.defaultdict(lambda: [0.0, 0.0]); n = collections.Counter()
    for t in sorted(T, key=lambda t: t["et"]):
        v = dl[t["day"]]
        w = t["worst"] if key == "usd" else min(t["worst"], t["usd_m"])
        v[1] = min(v[1], v[0] + w); v[0] += t[key]; n[t["day"]] += 1
    return dl, n


def evals(p, lo, A, horizon=30):
    p, lo = np.asarray(p) * A["x"], np.asarray(lo) * A["x"]
    n = len(p); res = []
    for i in range(n):
        bal = peak = 0.0; floor = -A["mll"]; out, k_end = "OPEN", None
        for k in range(i, min(n, i + horizon)):
            dp, dl = p[k], lo[k]
            if dl <= -A["dll"]:
                dp, dl = -A["dll"], -A["dll"]
            if bal + dl <= floor:
                out, k_end = "FAIL", k - i + 1; break
            bal += dp; peak = max(peak, bal); floor = min(max(floor, peak - A["mll"]), A["lock"])
            if bal >= A["target"]:
                out, k_end = "PASS", k - i + 1; break
        if n - i >= horizon or out != "OPEN":
            res.append((out, k_end))
    if not res:
        return None
    N = len(res)
    pd_ = [k for o, k in res if o == "PASS"]
    allc = sorted([k if o == "PASS" else horizon + 1 for o, k in res])
    return {"starts": N, "pass10": round(100 * sum(o == "PASS" and k <= 10 for o, k in res) / N, 1),
            "fail10": round(100 * sum(o == "FAIL" and k <= 10 for o, k in res) / N, 1),
            "pass30": round(100 * sum(o == "PASS" for o, k in res) / N, 1),
            "fail30": round(100 * sum(o == "FAIL" for o, k in res) / N, 1),
            "med_days_pass": float(np.median(pd_)) if pd_ else None,
            "med_days_all": (allc[N // 2] if allc[N // 2] <= horizon else ">30")}


def score(T, sessions, key="usd", spans=SPANS):
    dl, n = daily(T, key)
    out = {}
    for nm, (a, z) in spans.items():
        ds = [d for d in sessions if a <= d <= z]
        if not ds:
            continue
        p = np.array([dl[d][0] if d in dl else 0.0 for d in ds]); lo = np.array([min(dl[d][1], 0) if d in dl else 0.0 for d in ds])
        tr = [t for t in T if a <= t["day"] <= z]
        g = sum(t[key] for t in tr if t[key] > 0); l = -sum(t[key] for t in tr if t[key] < 0)
        eq = np.cumsum(p); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()) if len(p) else 0.0
        out[nm] = {"sessions": len(ds), "trades": len(tr), "tpw": round(len(tr) / (len(ds) / 5), 2),
                   "win": round(100 * sum(t[key] > 0 for t in tr) / len(tr), 1) if tr else None,
                   "pf": round(g / l, 2) if l else None, "net": round(float(p.sum())), "per_month": round(float(p.sum()) / (len(ds) / 21)),
                   "max_dd": round(dd), "evals": {k: evals(p, lo, A) for k, A in EVALS.items()}}
    return out


def corr(streams, sessions):
    out = {}
    for nm, (a, z) in {"2021-25": SPANS["2021-25"], "2026 to Dec 3": ("2026-01-01", "2026-12-03")}.items():
        ds = [d for d in sessions if a <= d <= z]
        M = {}
        for k, T in streams.items():
            dl, _ = daily(T)
            v = np.array([dl[d][0] if d in dl else 0.0 for d in ds])
            if v.std() > 0:
                M[k] = v
        ks = list(M)
        out[nm] = {f"{x}~{y}": round(float(np.corrcoef(M[x], M[y])[0, 1]), 3) for i, x in enumerate(ks) for y in ks[i + 1:]}
    return out


def added_p(var, base, draws=20000, seed=11):
    """Trades in var but not in base, outside Jan-Jun 2026: mean $ and bootstrap p(mean <= 0)."""
    bk = {(t["src"], t["et"]) for t in base}
    add = [t["usd"] for t in var if (t["src"], t["et"]) not in bk and not ("2026-01-01" <= t["day"] <= "2026-06-30")]
    lost = [t["usd"] for t in base if (t["src"], t["et"]) not in {(u["src"], u["et"]) for u in var}
            and not ("2026-01-01" <= t["day"] <= "2026-06-30")]
    if len(add) < 3:
        return {"added": len(add), "dropped": len(lost), "mean_added": None, "p": None}
    a = np.array(add); rng = np.random.default_rng(seed)
    bm = rng.choice(a, size=(draws, len(a)), replace=True).mean(1)
    return {"added": len(add), "added_net": round(float(a.sum())), "mean_added": round(float(a.mean()), 1),
            "dropped": len(lost), "dropped_net": round(float(sum(lost))), "p": round(float((bm <= 0).mean()), 4)}


def judge(rv, rb, ap, lit):
    why = []
    S = ["2021-25", "Jan-Jun 2026", "Jul-Oct16 2026", "Oct17-Dec3 2026"]
    if not all(rv[s]["tpw"] > rb[s]["tpw"] for s in S):
        why.append("not more trades/week in every span")
    for s in ("Jan-Jun 2026", "Jul-Oct16 2026"):
        if rv[s]["net"] < rb[s]["net"]:
            why.append(f"net lower in {s} (${rv[s]['net']:,} vs ${rb[s]['net']:,})")
    s = "2021-25"
    if lit:
        if rv[s]["per_month"] < rb[s]["per_month"] - 50:
            why.append(f"2021-25 $/month lower by > $50 ({rv[s]['per_month']} vs {rb[s]['per_month']})")
    elif rv[s]["net"] < rb[s]["net"]:
        why.append(f"net lower in 2021-25 (${rv[s]['net']:,} vs ${rb[s]['net']:,})")
    s = "Oct17-Dec3 2026"
    if rv[s]["net"] < rb[s]["net"] - 500:
        why.append(f"Oct17-Dec3 lower by > $500 (${rv[s]['net']:,} vs ${rb[s]['net']:,})")
    for s in ("Jan-Jun 2026", "Jul-Oct16 2026"):
        ev, eb = rv[s]["evals"]["Builder 25K"], rb[s]["evals"]["Builder 25K"]
        if ev and eb and (ev["fail30"] > eb["fail30"] + 3 or ev["pass30"] < eb["pass30"]):
            why.append(f"25K eval worse in {s} (pass/fail {ev['pass30']}/{ev['fail30']} vs {eb['pass30']}/{eb['fail30']})")
    if ap["p"] is None or ap["mean_added"] is None or ap["mean_added"] <= 0 or ap["p"] >= 0.05 / 6:
        why.append(f"added trades not proven (n {ap['added']}, mean ${ap['mean_added']}, p {ap['p']} vs 0.0083)")
    return ("PASS", []) if not why else ("REJECT", why)


def main():
    of_dir = sys.argv[1] if len(sys.argv) > 1 else None
    L0, sess = lit_stream("L0"); L1, _ = lit_stream("L1"); L2, _ = lit_stream("L2")
    A0, A1 = atlas_stream("A0"), atlas_stream("A1")
    B0 = blitz_stream(); OF = of_stream(of_dir)
    st = {"L0": L0, "L1": L1, "L2": L2, "A0": A0, "A1": A1, "B0": B0, "OF": OF}
    stacks = {"S0": one_pos(L0 + A0), "S1": one_pos(L0 + A0 + B0), "S2": one_pos(L1 + A1 + B0), "S3": one_pos(L2 + A0 + B0),
              "S4": one_pos(L0 + A0 + B0 + OF)}
    res = {"made": "2026-12-11", "design": "research/wave1211/freq-c/DESIGN.md", "data_end": sess[-1],
           "note": "BLITZ store ends 2026-10-16 (no BLITZ trades Oct17-Dec3); OF only 2026-09-28..11-26 (53 in-sample days)",
           "streams": {}, "stacks": {}, "atlas_measured_cost": {}, "corr": {}, "judged": {}}
    for k, T in st.items():
        if T:
            res["streams"][k] = score(T, sess)
    for k, T in stacks.items():
        res["stacks"][k] = score(T, sess)
        res["stacks"][k]["_mix"] = dict(collections.Counter(t["src"] for t in T))
    for k in ("A0", "A1", "S0", "S1", "S2", "S3"):
        T = st.get(k) or stacks[k]
        res["atlas_measured_cost"][k] = score(T, sess, key="usd_m")
    res["corr"] = corr({"LIT": L0, "ATLAS-EMA": [t for t in A0 if t["m"] == "ema_lon_vix"],
                        "ATLAS-MACD": [t for t in A0 if t["m"] == "macd_sweep"], "ATLAS-SR": [t for t in A0 if t["m"] == "sr_nyreclaim"],
                        "ATLAS": A0, "BLITZ": B0}, sess)
    if OF:
        ofs = [d for d in sess if "2026-09-28" <= d <= "2026-11-26"]
        res["of_window"] = {k: score(T, ofs, spans={"OF days Sep28-Nov26": ("2026-09-28", "2026-11-26")})
                            for k, T in {"OF": OF, "S1": stacks["S1"], "S4": stacks["S4"]}.items()}
        res["corr"]["OF days"] = corr({"LIT": L0, "ATLAS": A0, "BLITZ": B0, "OF": OF}, ofs).get("2026 to Dec 3")
    for v, b, lit in (("L1", "L0", True), ("L2", "L0", True), ("A1", "A0", False), ("S1", "S0", False), ("S2", "S0", False),
                      ("S3", "S0", False)):
        Tv, Tb = (st.get(v) or stacks[v]), (st.get(b) or stacks[b])
        rv, rb = (res["streams"].get(v) or res["stacks"][v]), (res["streams"].get(b) or res["stacks"][b])
        ap = added_p(Tv, Tb)
        verdict, why = judge(rv, rb, ap, lit)
        res["judged"][v] = {"base": b, "verdict": verdict, "why": why, "added": ap}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=float)
    S = list(SPANS)
    for grp in ("streams", "stacks"):
        for k, r in res[grp].items():
            print(f"{k:3s} " + " | ".join(
                f"{s[:7]} {r[s]['tpw']}/wk w{r[s]['win']} PF {r[s]['pf']} ${r[s]['net']:,} (${r[s]['per_month']:,}/mo) DD {r[s]['max_dd']:,} "
                f"25K {r[s]['evals']['Builder 25K']['pass30']}/{r[s]['evals']['Builder 25K']['fail30']} d{r[s]['evals']['Builder 25K']['med_days_pass']}"
                for s in S if s in r))
    for k, j in res["judged"].items():
        print(k, j["verdict"], j["added"], "; ".join(j["why"]))
    print(json.dumps(res["corr"], indent=0)[:1500])


if __name__ == "__main__":
    main()
