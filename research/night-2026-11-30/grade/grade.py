"""Lane grade (DESIGN.md): 4-fact A+/B/C score fitted on 2026 H1, two size maps, LIT + ATLAS. PAPER RESEARCH ONLY.
Reads the repo's stored trade books + NQ 5m / VIX futures data; writes only into this folder."""
import json, math, os, pickle, sys, datetime as dt
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd

ROOT = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
HERE = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")
J = lambda p: json.load(open(os.path.join(ROOT, p)))
SPAN = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-11-27"), "NEW": ("2026-10-17", "2026-11-27"),
        "REF": ("2021-11-01", "2025-12-31")}
MAPS = {"M1": {"A+": 1.5, "B": 1.0, "C": 0.5}, "M2": {"A+": 1.5, "B": 1.0, "C": 0.0}}
CANDS = {"LIT": ["tod", "vix", "trend_d", "atr_reg", "bias_on", "depth", "idm", "disp"],
         "ATLAS": ["tod", "vix", "trend_d", "atr_reg", "bias_on", "stop_atr"]}
BINARY = {"trend_d", "bias_on"}
NSHUF = 2000


# ------------------------------------------------------------------ trades
def load_trades():
    L = []
    for src in (J("research/lab/backtest_live.json")["trades"], J("research/strats_refresh/lit.json")["trades"]):
        for t in src:
            q = t.get("qty_total") or t["qty"]
            L.append(dict(s="LIT", day=t["day"], et=int(t["entry_t"]), d=1 if t["side"] == "LONG" else -1, R=float(t["r"]),
                          usd=float(t["pnl"]), q=int(q), risk=float(t["risk_pts"]), depth=t.get("depth_atr"),
                          idm=t.get("idm_n"), disp=t.get("disp")))
    a = J("research/anatomy/trades_atlas.json")
    for r in a["rows"]:
        x = dict(zip(a["cols"], r))
        L.append(dict(s="ATLAS", day=x["day"], et=int(x["entry_t"]), d=int(x["dir"]), R=float(x["r"]), usd=float(x["usd"]),
                      q=250.0 / (float(x["risk_pts"]) * 2.0), risk=float(x["risk_pts"]), member=x["member"]))
    for x in J("research/strats_refresh/atlas.json")["trades"]:
        rp = abs(x["entry"] - x["stop"])
        L.append(dict(s="ATLAS", day=x["day"], et=int(x["entry_t"]), d=int(x["dir"]), R=float(x["r"]), usd=float(x["usd"]),
                      q=250.0 / (rp * 2.0), risk=rp, member=x["member"]))
    # de-dup (refresh books start after the stored ends, but be safe)
    seen, out = set(), []
    for t in sorted(L, key=lambda t: (t["s"], t["et"])):
        k = (t["s"], t["et"])
        if k not in seen:
            seen.add(k); out.append(t)
    return out


# ------------------------------------------------------------------ facts (bars strictly before the entry bar)
def add_facts(T):
    d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    t = d["time"].to_numpy(); o, h, l, c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    idx = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    date = np.array([x.date().isoformat() for x in idx]); mod = idx.hour.to_numpy() * 60 + idx.minute.to_numpy()
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    trm = pd.Series(tr).rolling(5520, min_periods=2000).mean().to_numpy()
    rth = (mod >= 570) & (mod < 960)
    dfr = pd.DataFrame({"date": date[rth], "c": c[rth]})
    rc = dfr.groupby("date")["c"].last()
    rdays = list(rc.index); rcl = rc.to_numpy()
    vx = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))
    vcol = [x for x in vx.columns if x.lower() in ("date", "time")][0]
    vdates = vx[vcol].astype(str).str[:10].to_numpy(); vclose = vx["close"].to_numpy(float)
    for x in T:
        k = int(np.searchsorted(t, x["et"], side="right") - 1)
        kb = k - 1
        x["tod"] = int(mod[k]) if t[k] == x["et"] else int(pd.Timestamp(x["et"], unit="s", tz="UTC").tz_convert(ET).hour * 60
                                                            + pd.Timestamp(x["et"], unit="s", tz="UTC").tz_convert(ET).minute)
        vi = int(np.searchsorted(vdates, x["day"], side="left") - 1)
        x["vix"] = float(vclose[vi]) if vi >= 0 else None
        p = int(np.searchsorted(np.array(rdays), x["day"], side="left") - 1)      # last RTH day before the trade day
        if p >= 20:
            x["trend_d"] = 1 if (rcl[p] - rcl[p - 19:p + 1].mean()) * x["d"] > 0 else -1
        else:
            x["trend_d"] = None
        x["atr_reg"] = float(atr[kb] / trm[kb]) if trm[kb] == trm[kb] and trm[kb] > 0 else None
        # 18:00 ET open of the evening before the trade day
        dd = dt.date.fromisoformat(x["day"])
        p18 = dt.datetime.combine(dd - dt.timedelta(days=1), dt.time(18, 0), tzinfo=ET)
        if dd.weekday() == 0:
            p18 = dt.datetime.combine(dd - dt.timedelta(days=3), dt.time(18, 0), tzinfo=ET)
        j0 = int(np.searchsorted(t, int(p18.timestamp())))
        x["bias_on"] = int(np.sign(c[kb] - o[j0]) * x["d"]) if kb > j0 else 0
        x["stop_atr"] = float(x["risk"] / atr[kb]) if atr[kb] > 0 else None
    return T


def span_of(day, sp):
    a, b = SPAN[sp]
    return a <= day <= b


# ------------------------------------------------------------------ the score
def welch_t(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if len(a) < 3 or len(b) < 3:
        return 0.0
    return float((a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b) + 1e-12))


def fit(bot, T):
    H = [x for x in T if x["s"] == bot and span_of(x["day"], "H1")]
    rules = []
    for f in CANDS[bot]:
        v = [(x[f], x["R"]) for x in H if x.get(f) is not None]
        if f in BINARY:
            thr = 0.0
        else:
            thr = float(np.median([a for a, _ in v]))
        hi = [r for a, r in v if a > thr]; lo = [r for a, r in v if a <= thr]
        tt = welch_t(hi, lo)
        rules.append({"f": f, "thr": thr, "good": "above" if tt > 0 else "at_or_below", "t": round(tt, 3),
                      "n_above": len(hi), "n_below": len(lo),
                      "mR_above": round(float(np.mean(hi)), 3) if hi else None, "mR_below": round(float(np.mean(lo)), 3) if lo else None})
    rules.sort(key=lambda r: -abs(r["t"]))
    return rules[:4], rules


def score(x, rules):
    s = 0
    for r in rules:
        v = x.get(r["f"])
        if v is None:
            continue
        above = v > r["thr"]
        s += int(above == (r["good"] == "above"))
    return s


def grade(s):
    return "A+" if s >= 3 else ("B" if s == 2 else "C")


# ------------------------------------------------------------------ money
def trade_usd(x, m, tick=0):
    if m <= 0:
        return 0.0, 0
    if x["s"] == "LIT":
        q = x["q"]; q2 = max(1, int(math.floor(q * m + 0.5)))
        return x["usd"] / q * q2 - tick * 1.0 * q2, q2
    return x["usd"] * m - tick * 1.0 * x["q"] * m, x["q"] * m


def months(sp):
    a, b = (dt.date.fromisoformat(z) for z in SPAN[sp])
    if sp == "REF":
        a = dt.date(2021, 11, 1)
    return ((b - a).days + 1) / 30.44


def weeks(sp):
    return months(sp) * 30.44 / 7


def stats(rows, sp):
    """rows = [(day, usd)] with usd possibly 0 for skipped (counted only if traded)."""
    traded = [(d, u) for d, u, n in rows if n]
    net = sum(u for _, u in traded)
    w = sum(u for _, u in traded if u > 0); ls = -sum(u for _, u in traded if u < 0)
    daily = {}
    for d, u in traded:
        daily[d] = daily.get(d, 0) + u
    eq = np.cumsum([daily[k] for k in sorted(daily)]) if daily else np.array([0.0])
    e0 = np.r_[0.0, eq]
    dd = float((e0 - np.maximum.accumulate(e0)).min())
    return {"n": len(traded), "tr_wk": round(len(traded) / weeks(sp), 2), "pf": round(w / ls, 2) if ls > 0 else None,
            "net": round(net), "per_mo": round(net / months(sp)), "max_dd": round(dd)}


def run_map(P, mult, sp, tick=0):
    rows = []
    for x, m in zip(P, mult):
        u, n = trade_usd(x, m, tick)
        rows.append((x["day"], u, n))
    return stats(rows, sp)


def spearman(a, b):
    a, b = pd.Series(a).rank().to_numpy(), pd.Series(b).rank().to_numpy()
    if a.std() == 0 or b.std() == 0:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def holm(ps):
    n = len(ps); order = sorted(range(n), key=lambda i: ps[i]); adj = [0.0] * n; run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (n - r) * ps[i])); adj[i] = run
    return adj


def main():
    T = add_facts(load_trades())
    rng = np.random.default_rng(20261201)
    out = {"design": "DESIGN.md", "bots": {}}
    mult_store = {}
    pvals = []
    for bot in ("LIT", "ATLAS"):
        rules, allr = fit(bot, T)
        B = {"rules": rules, "all_candidates_H1": allr, "periods": {}}
        for x in T:
            if x["s"] == bot:
                x["score"] = score(x, rules); x["grade"] = grade(x["score"])
        for sp in ("H1", "H2", "NEW", "REF"):
            P = [x for x in T if x["s"] == bot and span_of(x["day"], sp)]
            if not P:
                continue
            R = np.array([x["R"] for x in P]); G = [x["grade"] for x in P]
            g = {k: {"n": sum(1 for z in G if z == k), "mean_R": round(float(np.mean([x["R"] for x in P if x["grade"] == k])), 3)
                     if any(z == k for z in G) else None} for k in ("A+", "B", "C")}
            res = {"n": len(P), "spearman": spearman([x["score"] for x in P], R), "grades": g,
                   "live": run_map(P, [1.0] * len(P), sp), "live_tick": run_map(P, [1.0] * len(P), sp, 1)}
            for mk, M in MAPS.items():
                mult = [M[z] for z in G]
                mbar = float(np.mean(mult))
                real = run_map(P, mult, sp); flat = run_map(P, [mbar] * len(P), sp)
                res[mk] = {"map": real, "flat_ctrl": flat, "mean_mult": round(mbar, 3), "tick": run_map(P, mult, sp, 1)}
                if sp in ("H2", "REF", "H1"):
                    edge = real["net"] - flat["net"]; cnt = 0
                    for _ in range(NSHUF):
                        sh = rng.permutation(mult)
                        if run_map(P, list(sh), sp)["net"] - flat["net"] >= edge:
                            cnt += 1
                    res[mk]["p_vs_shuffle"] = round((cnt + 1) / (NSHUF + 1), 4)
                    if sp == "H2":
                        pvals.append((bot, mk, res[mk]["p_vs_shuffle"]))
            B["periods"][sp] = res
            print(bot, sp, json.dumps({k: res[k] for k in ("n", "spearman", "grades", "live")}), flush=True)
            for mk in MAPS:
                print("   ", mk, res[mk]["map"], "flat", res[mk]["flat_ctrl"]["net"], "p", res[mk].get("p_vs_shuffle"), flush=True)
        out["bots"][bot] = B
        for mk, M in MAPS.items():
            mult_store.setdefault(f"{bot}_{mk}", {})
            for x in T:
                if x["s"] == bot:
                    mult_store[f"{bot}_{mk}"][(x["day"], x["et"])] = M[x["grade"]]
    adj = holm([p for _, _, p in pvals])
    out["holm_H2"] = [{"bot": b, "map": m, "p": p, "holm": round(a, 4)} for (b, m, p), a in zip(pvals, adj)]
    json.dump(out, open(os.path.join(HERE, "results_raw.json"), "w"), indent=1, default=float)
    pickle.dump({"mult": mult_store, "facts": [{k: x.get(k) for k in ("s", "day", "et", "d", "R", "score", "grade")} for x in T]},
                open(os.path.join(HERE, "mult.pkl"), "wb"))
    print("holm", out["holm_H2"])


if __name__ == "__main__":
    main()
