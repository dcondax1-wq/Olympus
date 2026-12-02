"""research-ofsignals 2026-12-02: 3 order-flow entry filters + 4 order-flow exits on LIT and ATLAS (DESIGN.md, frozen first).
Paper research only. Needs `python tools/of_backfill.py --restore-only` first (data/pc_days/<day>/of/)."""
import datetime as dt, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OF = os.path.join(REPO, "data", "pc_days")
TICK = 0.25
A0, A1, B0, B1 = "2026-09-27", "2026-10-26", "2026-10-27", "2026-11-26"
USD = {"LIT": 500.0, "ATLAS": 250.0}
COST_PTS, XSLIP = 1.45, 0.25
J = lambda p: json.load(open(os.path.join(REPO, p)))

DAYS = sorted(d for d in os.listdir(OF) if d[:2] == "20" and os.path.exists(f"{OF}/{d}/of/NQ_bars5m.csv.gz"))
B, FP = [], {}
for d in DAYS:
    b = pd.read_csv(f"{OF}/{d}/of/NQ_bars5m.csv.gz"); b["day"] = d; b["row"] = np.arange(len(b)); B.append(b)
    FP[d] = pd.read_csv(f"{OF}/{d}/of/NQ_fp5m.csv.gz")
B = pd.concat(B, ignore_index=True).sort_values("t").drop_duplicates("t").reset_index(drop=True)
B["delta"] = B["buy"] - B["sell"]
TS = B.t.values
SESS = [d for d in DAYS if dt.date.fromisoformat(d).weekday() < 5]


def fp_of(row):
    f = FP[row["day"]]; g = f[f["bar"] == row["row"]]
    return {round(row["l"] + k * TICK, 2): (int(bb), int(aa)) for k, bb, aa in zip(g["k"], g["b"], g["a"])}


def load():
    T, seen = [], set()
    def add(z):
        k = (z["s"], z["t"])
        if k not in seen and A0 <= z["day"] <= B1:
            seen.add(k); T.append(z)
    for t in J("research/lab/backtest_live.json")["trades"] + J("research/strats_refresh/lit.json")["trades"]:
        d = 1 if t["side"] == "LONG" else -1
        add(dict(s="LIT", day=t["day"], t=int(t["entry_t"]), xt=int(t["exit_t"]), dir=d, r=float(t["r"]), risk=float(t["risk_pts"]),
                 entry=float(t["entry"]), ext=float(t["sweep_ext"])))
    a = J("research/anatomy/trades_atlas.json"); c = a["cols"]
    for row in a["rows"]:
        x = dict(zip(c, row)); e = int(x["entry_t"])
        k = int(np.searchsorted(TS, e, side="right") - 1)
        if k < 0: continue
        ent = float(B.o.values[k]) if TS[k] == e else float(B.c.values[k])
        stop = ent - x["dir"] * x["risk_pts"]
        add(dict(s="ATLAS", day=x["day"], t=e, xt=int(x["exit_t"]), dir=int(x["dir"]), r=float(x["r"]), risk=float(x["risk_pts"]),
                 entry=ent, ext=stop + x["dir"] * TICK))
    for x in J("research/strats_refresh/atlas.json")["trades"]:
        add(dict(s="ATLAS", day=x["day"], t=int(x["entry_t"]), xt=int(x["exit_t"]), dir=int(x["dir"]), r=float(x["r"]),
                 risk=abs(x["entry"] - x["stop"]), entry=float(x["entry"]), ext=float(x["stop"]) + x["dir"] * TICK))
    return sorted(T, key=lambda z: z["t"])


def sweep_bar(z, done):
    d, ext = z["dir"], z["ext"]
    m = done[done.l <= ext + 2 * TICK] if d == 1 else done[done.h >= ext - 2 * TICK]
    if len(m): return m.iloc[-1]
    w = done.iloc[-36:]
    return w.loc[w.l.idxmin()] if d == 1 else w.loc[w.h.idxmax()]


def stack_against(fp, d):
    run = best = 0
    for p in sorted(fp):
        b, a = fp[p]
        if d == 1:                               # sellers stacking against a long
            imb = b >= 5 and b >= 3 * fp.get(round(p + TICK, 2), (0, 0))[1]
        else:
            imb = a >= 5 and a >= 3 * fp.get(round(p - TICK, 2), (0, 0))[0]
        run = run + 1 if imb else 0; best = max(best, run)
    return best


def features(z):
    d, e = z["dir"], z["t"]
    done = B[(B.t + 300 <= e) & (B.t >= e - 6 * 3600)]
    if len(done) < 13:
        return None
    w12 = done.iloc[-12:]
    s12, v12 = float(w12.delta.sum()), float(w12.vol.sum())
    lb = done.iloc[-1]
    sb = sweep_bar(z, done); fp = fp_of(sb)
    px = sb.l if d == 1 else sb.h
    bb, aa = fp.get(round(px, 2), (0, 0))
    G1 = s12 * d < 0 and abs(s12) >= 0.10 * v12
    G2 = lb.delta * d < 0 and abs(lb.delta) >= 0.20 * lb.vol
    G3 = bb >= 5 and aa >= 5
    G1b = s12 * d < 0 and abs(s12) >= 0.035 * v12              # addendum: 75th-percentile twins
    G2b = lb.delta * d < 0 and abs(lb.delta) >= 0.106 * lb.vol
    # in-trade path: bars that OPEN at/after entry and CLOSE before the real exit
    P = B[(B.t >= e) & (B.t + 300 <= z["xt"])]
    path = []
    cd = cv = 0.0; best = z["entry"]
    for i, (_, r) in enumerate(P.iterrows()):
        cd += r.delta; cv += r.vol
        openR = (r.c - z["entry"]) * d / z["risk"]
        newbest = (r.h > best) if d == 1 else (r.l < best)
        best = max(best, r.h) if d == 1 else min(best, r.l)
        x = []
        if i + 1 >= 3 and cd * d <= -0.15 * cv and openR < 0: x.append("X1")
        if (r.c - r.o) * d < 0 and stack_against(fp_of(r), d) >= 3: x.append("X2")
        if openR >= 2 and r.delta * d <= -0.25 * r.vol: x.append("X3")
        if i + 1 >= 3 and cd * d <= -0.035 * cv and openR < 0: x.append("X1b")
        if openR >= 2 and r.delta * d <= -0.106 * r.vol: x.append("X3b")
        if newbest and r.delta * d < 0 and openR >= 1: x.append("X4")
        exitR = openR - (COST_PTS + XSLIP) / z["risk"]
        path.append((x, exitR))
    return dict(G1=G1, G2=G2, G3=G3, G1b=G1b, G2b=G2b, path=path)


FEAT = ["G1", "G2", "G3", "X1", "X2", "X3", "X4", "G1b", "G2b", "X1b", "X3b"]


def new_r(z, f):
    """Per test: the trade's R under that rule (None = skipped)."""
    out = {}
    for g in ("G1", "G2", "G3", "G1b", "G2b"):
        out[g] = None if (f and f[g]) else z["r"]
    for xk in ("X1", "X2", "X3", "X4", "X1b", "X3b"):
        r = z["r"]
        if f:
            for x, er in f["path"]:
                if xk in x:  # exact code match (X1 != X1b)
                    r = er; break
        out[xk] = r
    return out


def stats(rs, T, a, b, s):
    p = np.array([rs[i] * USD[s] for i, z in enumerate(T) if z["s"] == s and a <= z["day"] <= b and rs[i] is not None], float)
    ss = [d for d in SESS if a <= d <= b]
    gl = -p[p < 0].sum()
    eq = np.cumsum(p) if len(p) else np.zeros(1)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min()) if len(p) else 0.0
    return dict(n=int(len(p)), pf=round(float(p[p > 0].sum() / gl), 2) if gl else None, net=round(float(p.sum())),
                per_month=round(float(p.sum()) / max(1, len(ss) / 21)), dd=round(dd))


def placebo(T, F, s, g, obs, rng, draws=20000):
    idx = [i for i, z in enumerate(T) if z["s"] == s]
    base = np.array([T[i]["r"] for i in idx]) * USD[s]
    if g.startswith("G"):
        k = sum(1 for i in idx if F[i] and F[i][g])
        if k == 0: return 1.0
        cnt = 0
        for _ in range(draws):
            sk = rng.choice(len(idx), k, replace=False)
            cnt += (-base[sk].sum()) >= obs - 1e-9
        return round((cnt + 1) / (draws + 1), 4)
    k = sum(1 for i in idx if F[i] and any(g in x for x, _ in F[i]["path"]))  # list membership = exact codes
    cand = [j for j, i in enumerate(idx) if F[i] and F[i]["path"]]
    if k == 0 or len(cand) < k: return 1.0
    cnt = 0
    for _ in range(draws):
        sk = rng.choice(cand, k, replace=False); dlt = 0.0
        for j in sk:
            pth = F[idx[j]]["path"]; er = pth[rng.integers(len(pth))][1]
            dlt += (er - T[idx[j]]["r"]) * USD[s]
        cnt += dlt >= obs - 1e-9
    return round((cnt + 1) / (draws + 1), 4)


def main():
    T = load()
    F = [features(z) for z in T]
    R = {g: [] for g in FEAT}
    for z, f in zip(T, F):
        nr = new_r(z, f)
        for g in FEAT: R[g].append(nr[g])
    base = [z["r"] for z in T]
    rng = np.random.default_rng(7)
    res = {"days": [DAYS[0], DAYS[-1], len(DAYS)], "sessions": len(SESS), "trades": {}, "tests": []}
    for s in ("LIT", "ATLAS"):
        res["trades"][s] = {"n": sum(z["s"] == s for z in T), "with_of": sum(1 for z, f in zip(T, F) if z["s"] == s and f)}
        res.setdefault("base", {})[s] = {k: stats(base, T, a, b, s) for k, (a, b) in {"A": (A0, A1), "B": (B0, B1), "all": (A0, B1)}.items()}
        for g in FEAT:
            st = {k: stats(R[g], T, a, b, s) for k, (a, b) in {"A": (A0, A1), "B": (B0, B1), "all": (A0, B1)}.items()}
            bs = res["base"][s]
            dA, dB = st["A"]["net"] - bs["A"]["net"], st["B"]["net"] - bs["B"]["net"]
            changed = sum(1 for i, z in enumerate(T) if z["s"] == s and R[g][i] != base[i])
            # +1 tick sensitivity: every CHANGED exit pays another tick
            sens = sum(((R[g][i] - 0.25 / z["risk"]) - base[i]) * USD[s] for i, z in enumerate(T)
                       if z["s"] == s and R[g][i] is not None and R[g][i] != base[i]) if g.startswith("X") else None
            obs = dA + dB
            res["tests"].append(dict(s=s, g=g, changed=changed, dA=dA, dB=dB, d_all=obs,
                                     d_all_plus1tick=None if sens is None else round(sens), stats=st,
                                     p=placebo(T, F, s, g, obs, rng)))
    m = len(res["tests"]); order = sorted(range(m), key=lambda i: res["tests"][i]["p"]); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, res["tests"][i]["p"] * (m - rank))); res["tests"][i]["holm"] = round(run, 4)
    for t in res["tests"]:
        kept = t["stats"]["all"]["n"] / max(1, res["trades"][t["s"]]["n"])
        t["pass"] = bool(t["dA"] > 0 and t["dB"] > 0 and t["holm"] < 0.10 and (kept >= 0.5))
    json.dump(res, open(os.path.join(HERE, "result.json"), "w"), indent=1)
    print(json.dumps(res["trades"]), json.dumps(res["base"]))
    for t in res["tests"]:
        print(f"{t['s']:5s} {t['g']} changed {t['changed']:2d} dA {t['dA']:+6d} dB {t['dB']:+6d} all {t['d_all']:+6d} "
              f"+1t {t['d_all_plus1tick']} p {t['p']} holm {t['holm']} pass {t['pass']}")


if __name__ == "__main__":
    main()
