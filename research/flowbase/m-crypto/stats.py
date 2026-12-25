"""Statistics of the long lab (PREREG.md). python -X utf8 stats.py [--draws 5000]  reads $MC/tr/*.pkl, writes results.json + tables.md"""
import glob, json, os, sys
import numpy as np, pandas as pd
import lab
MC = lab.MC; HERE = lab.HERE
PROXY = {"S07": "S07P", "S08": "S08P", "S09": "S09P"}
NAMES = {k: v[0] for k, v in {**lab.L.STRATS, **lab.F.STRATS}.items()}


def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / l) if l > 0 else float("nan")


def side_p(x, draws, rng):
    """one coin flip per cluster (date + session), shared by both coins"""
    m = x.g_mir.fillna(0.0).to_numpy(); g = x.g.to_numpy()
    _, c = np.unique((x.day + x.sess).to_numpy(), return_inverse=True)
    dg = np.bincount(c, m - g); n = len(g); act = g.mean()
    fl = rng.integers(0, 2, (draws, len(dg))); nul = (g.sum() + fl @ dg) / n
    return {"p": (1 + (nul >= act - 1e-12).sum()) / (draws + 1), "p_low": (1 + (nul <= act + 1e-12).sum()) / (draws + 1),
            "z": float((act - nul.mean()) / nul.std()), "null": float(nul.mean())}


def time_p(x, draws, rng):
    A = x[[f"a{q}" for q in range(40)]].to_numpy(float).copy(); ok = np.isfinite(A).any(1); x, A = x[ok], A[ok]
    if not len(x):
        return {"p": 1.0, "null": None}
    for _ in range(40):                                   # a missing day takes the next available one
        b = ~np.isfinite(A)
        if not b.any():
            break
        A[b] = np.roll(A, -1, 1)[b]
    _, c = np.unique((x.day + x.sess).to_numpy(), return_inverse=True); S = np.zeros((c.max() + 1, 40)); np.add.at(S, c, A)
    k = rng.integers(0, 40, (draws, len(S))); nul = S[np.arange(len(S)), k].sum(1) / len(A); act = x.r.mean()
    return {"p": float((1 + (nul >= act).sum()) / (draws + 1)), "null": float(nul.mean())}


def cl_se(v, day):
    v = np.asarray(v, float); u, c = np.unique(np.asarray(day), return_inverse=True)
    return float(np.sqrt((np.bincount(c, v - v.mean()) ** 2).sum()) / len(v)) if len(v) > 2 else float("nan")


def bas(x):
    if not len(x):
        return {"n": 0}
    r = lambda a, k=3: round(float(a), k)
    return {"n": int(len(x)), "win": r((x.r > 0).mean() * 100, 1), "g": r(x.g.mean()), "net": r(x.r.mean()), "pf_g": r(pf(x.g), 2), "pf": r(pf(x.r), 2)}


def bh(ps, q=0.10):
    ps = np.asarray(ps); o = np.argsort(ps); k = np.flatnonzero(ps[o] <= q * np.arange(1, len(ps) + 1) / len(ps)); keep = np.zeros(len(ps), bool)
    if len(k): keep[o[:k.max() + 1]] = True
    return keep


def load():
    fs = sorted(glob.glob(f"{MC}/tr/*.pkl")); ch = [pd.read_pickle(p) for p in fs]
    T = pd.concat([c["tr"] for c in ch], ignore_index=True)
    assert not T.duplicated(["sid", "var", "coin", "sess", "day"]).any()
    return T, [c for c, p in zip(ch, fs) if "-book" not in p]                  # '-book' chunks hold extra rules of days already counted


def main(draws=5000):
    T, ch = load(); rng = np.random.default_rng(1225); out = {}
    main_ = T[T["var"] == "main"]
    for sid in lab.S_IDS + lab.D_IDS:
        x = main_[main_.sid == sid]; rev = None
        if sid == "D12":
            rev = bas(x[(x.coin == "BTCUSDT") & (x.sess == "US")]); x = x[x.coin == "ETHUSDT"]
        P, Q = x[x.sess == "US"], x[x.sess != "US"]
        if not len(P) or not len(Q):
            continue
        R = {"id": PROXY.get(sid, sid), "name": NAMES[sid], "primary": bas(P), "replication": bas(Q)}
        R["side"], R["side_q"], R["time"] = side_p(P, draws, rng), side_p(Q, draws, rng), time_p(P, draws, rng)
        R["coins"] = {c[:3]: bas(P[P.coin == c]) for c in lab.COINS if (P.coin == c).any()}
        R["sess"] = {s: bas(Q[Q.sess == s]) for s in ("EU", "ASIA")}
        R["years"] = {int(y): bas(g) for y, g in P.groupby("year")}
        for y, g in P.groupby("year"):
            R["years"][int(y)]["p_side"] = round(side_p(g, 2000, rng)["p"], 4)
        R["se"] = round(cl_se(P.g, P.day), 4); R["mde"] = round(2.8 * R["se"], 3)
        R["drift_pts"] = {h: {"pts": round(float(P[h].mean()), 2), "t": round(float(P[h].mean() / cl_se(P[h], P.day)), 2),
                              "pts_q": round(float(Q[h].mean()), 2), "t_q": round(float(Q[h].mean() / cl_se(Q[h], Q.day + Q.sess)), 2)} for h in ("d5", "d15", "d60")}
        R["fee_R_binance"] = round(float((0.001 * P.px / P.stop_d).mean()), 2)
        R["risk_pts"] = round(float(P.risk_pts.median()), 1); R["per_day"] = round(len(P) / max(1, sum(c["days"] for c in ch if c["tr"].sess.iloc[0] == "US")), 2)
        n = T[(T.sid == sid) & (T.sess == "US")]
        if sid == "D12": n = n[n.coin == "ETHUSDT"]
        R["neighbours"] = {v: bas(n[n["var"] == v]) for v in ("nb0", "nb1", "v2") if (n["var"] == v).any()}
        if rev: R["reverse_ETH_leads_BTC"] = rev
        out[sid] = R
    ids = list(out); up = bh([out[i]["side"]["p"] for i in ids]); dn = bh([out[i]["side"]["p_low"] for i in ids])
    for i, u, d in zip(ids, up, dn):
        R = out[i]; s = 1 if R["primary"]["g"] > R["side"]["null"] else -1
        def pos(b): return b.get("n", 0) > 0 and b["g"] * s > 0
        if i in ("S06", "S08", "S09"):
            P = main_[(main_.sid == i) & (main_.sess == "US")]; mid = P.day.sort_values().iloc[len(P) // 2]
            yrs = all(P[k].g.mean() * s > 0 for k in (P.day < mid, P.day >= mid)); R["years_ok"] = "both halves" if yrs else "halves disagree"
        else:
            c = sum(pos(b) for b in R["years"].values()); need = min(5, len(R["years"])); yrs = c >= need; R["years_ok"] = f"{c}/{len(R['years'])}"
        if i == "S07":
            P = main_[(main_.sid == i) & (main_.sess == "US")]; mid = P.day.sort_values().iloc[len(P) // 2]
            yrs = all(P[k].g.mean() * s > 0 for k in (P.day < mid, P.day >= mid))
        pq = R["side_q"]["p" if s > 0 else "p_low"]; pp = R["side"]["p" if s > 0 else "p_low"]
        rep = pos(R["replication"]) and pq < 0.05; sig = u if s > 0 else d
        ok = sig and pos(R["primary"]) and all(pos(b) for b in R["coins"].values()) and yrs and rep
        pay = ok and s > 0 and R["primary"]["net"] > 0 and R["primary"]["pf"] >= 1.15 and R["time"]["p"] < .05 and all(R["neighbours"][k]["net"] > 0 for k in ("nb0", "nb1") if k in R["neighbours"])
        R["class"] = "REAL and PAYS" if pay else ("REAL" if ok and s > 0 else "WRONG WAY" if ok else
                     ("WEAK +" if s > 0 else "WEAK -") if sig or (pp < .05 and rep) else "NOISE")
        if R["primary"]["n"] < 200: R["class"] += " (too few)"
        R["bh"] = bool(sig); R["z"] = round((R["side"]["z"] + R["side_q"]["z"]) / 2 ** .5, 2)
    order = ["REAL and PAYS", "REAL", "WEAK +", "NOISE", "WEAK -", "WRONG WAY"]
    rk = sorted(ids, key=lambda i: (order.index(out[i]["class"].replace(" (too few)", "")), -out[i]["z"]))
    for q, i in enumerate(rk): out[i]["rank"] = q + 1
    cov = {}
    for c in ch:
        k = f"{c['tr'].coin.iloc[0][:3]} {c['tr'].sess.iloc[0]}"; cov.setdefault(k, {})[int(c["tr"].year.iloc[0])] = c["days"]
    res = {"lane": "m-crypto", "what": "METHOD ONLY, crypto perpetuals, not an NQ result", "chunks": len(ch), "days": cov, "judged": len(ids), "rules": [out[i] for i in rk]}
    res = json.loads(json.dumps(res, default=float).replace("NaN", "null")); json.dump(res, open(f"{HERE}/results.json", "w"), indent=1)
    f = lambda v, k=3: "-" if v is None else f"{v:.{k}f}"
    W = ["| rank | rule | trades | mean R before | mean R after | PF before | PF after | side p | time p | replication R before / p | years right sign | smallest R we could see | class |", "|" + "---|" * 13]
    for R in res["rules"]:
        p, q = R["primary"], R["replication"]
        W.append(f"| {R['rank']} | {R['id']} {R['name']} | {p['n']} | {p['g']:+.3f} | {p['net']:+.3f} | {p['pf_g']} | {p['pf']} | {R['side']['p']:.4f} | {R['time']['p']:.4f} | {q['g']:+.3f} / {R['side_q']['p']:.4f} | {R['years_ok']} | {f(R['mde'])} | {R['class']} |")
    ys = range(2020, 2027); W += ["", "Per year, US session, both coins: PF after costs / mean R before / mean R after / side p (n)", "", "| rule | " + " | ".join(map(str, ys)) + " |", "|" + "---|" * 8]
    for R in res["rules"]:
        c = [R["years"].get(str(y)) for y in ys]
        W.append(f"| {R['id']} | " + " | ".join("-" if not b else f"{f(b['pf'], 2)} / {b['g']:+.2f} / {b['net']:+.2f} / {b['p_side']:.2f} ({b['n']})" for b in c) + " |")
    W += ["", "Drift after the signal in NQ-scaled points (t by day), US | EU + ASIA. One round trip costs 1.45 points.", "", "| rule | 5 min | 15 min | 60 min | median risk, points | coins BTC / ETH R before | neighbours R after |", "|" + "---|" * 7]
    for R in res["rules"]:
        d = R["drift_pts"]
        W.append(f"| {R['id']} | " + " | ".join(f"{f(d[h]['pts'], 1)} ({f(d[h]['t'], 1)}) , {f(d[h]['pts_q'], 1)} ({f(d[h]['t_q'], 1)})" for h in ("d5", "d15", "d60")) +
                 f" | {R['risk_pts']} | " + " / ".join(f"{b['g']:+.3f}" for b in R["coins"].values()) + " | " + ", ".join(f"{k} {b['net']:+.3f}" for k, b in R["neighbours"].items()) + " |")
    open(f"{HERE}/tables.md", "w").write("\n".join(W) + "\n"); print("\n".join(W))


if __name__ == "__main__":
    main(int(sys.argv[2]) if len(sys.argv) > 2 else 5000)
