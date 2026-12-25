"""Grade the readers. Usage: python grade.py <secret_dir> [answers.json] ; python grade.py selftest
answers.json: {"r01/c01": {"side","type","entry","stop","target","conf","why"}, ...}. Writes results.json + graded.csv."""
import json, os, sys
import numpy as np
import pandas as pd
from common import *

NB = 10000


def stats(x):
    r = np.array([t["R"] for t in x]); u = np.array([t["usd"] for t in x])
    if not len(r):
        return dict(n=0)
    w = u[u > 0].sum(); l = -u[u <= 0].sum()
    return dict(n=len(r), win=round(float((u > 0).mean()), 4), R=round(float(r.mean()), 4), seR=round(float(r.std(ddof=1) / len(r) ** .5), 4) if len(r) > 1 else None,
                usd=round(float(u.mean()), 2), usd_total=round(float(u.sum()), 2), pf=round(float(w / l), 3) if l else None)


def run(D, p, flip=1):
    """Plan p on day D. flip = -1 reflects entry, stop and target around the last seen price (the coin-flip twin)."""
    s = (1 if p["side"] == "long" else -1) * flip
    q = lambda v: D["last"] + flip * (v - D["last"])
    e = D["last"] if p["type"] == "market" else p["entry"]
    return sim(D["B"], s, p["type"], q(e), q(p["stop"]), q(p["target"]), D["tick"], D["adr"])


def grade(days, ans, seed=1225):
    rng = np.random.default_rng(seed)
    names = sorted(days); rows, trades, plans = [], [], []
    bad = 0
    for n in names:
        D, p = days[n], ans.get(n)
        row = dict(chart=n, day=D["day"], mirrored=int(D["m"] < 0), side="skip", status="skip")
        if p and p["side"] != "skip":
            if not valid(p, D["last"]):
                bad += 1; row["status"] = "invalid"
            else:
                t = run(D, p); plans.append((n, p)); row.update(side=p["side"], type=p["type"], conf=p.get("conf"), status="no fill")
                D["dirok"] = (1 if p["side"] == "long" else -1) * (D["B"][-1][3] - D["B"][0][0]) > 0
                if t:
                    trades.append(t); row.update(status=t["why"], R=round(t["R"], 4), usd=round(t["usd"], 2), risk_pts=round(t["risk_pts"], 2))
        rows.append(row)
    G = pd.DataFrame(rows)
    obs = stats(trades)
    res = dict(charts=len(names), invalid=bad, plans=len(plans), reader=obs)
    if not trades:
        return res, G
    # A. coin-flip side, same day, same geometry (PRIMARY p)
    a = [run(days[n], p) for n, p in plans]; b = [run(days[n], p, -1) for n, p in plans]
    M = lambda ts, k: np.array([np.nan if t is None else t[k] for t in ts])
    pick = rng.random((NB, len(plans))) < .5
    X = np.where(pick, M(a, "R"), M(b, "R")); null = np.nanmean(X, 1)
    XU = np.where(pick, M(a, "usd"), M(b, "usd"))
    res["random_side"] = dict(R=round(float(null.mean()), 4), usd=round(float(np.nanmean(XU, 1).mean()), 2), win=round(float((XU > 0).sum() / np.isfinite(XU).sum()), 4),
                              n=round(float(np.isfinite(X).sum(1).mean()), 1), p=round(float((1 + (null >= np.mean([t["R"] for t in trades]) - 1e-12).sum()) / (NB + 1)), 4),
                              p95=round(float(np.quantile(null, .95)), 4))
    # B. the same plans dealt to the wrong charts (secondary)
    pn = [n for n, _ in plans]; W = np.full((len(plans), len(pn)), np.nan)
    for i, (n, p) in enumerate(plans):
        off = days[n]["last"]
        for j, m in enumerate(pn):
            sh = {**p, **{k: p[k] - off + days[m]["last"] for k in ("entry", "stop", "target") if isinstance(p.get(k), (int, float))}}
            t = run(days[m], sh); W[i, j] = t["R"] if t else np.nan
    nb = np.array([np.nanmean(W[np.arange(len(pn)), rng.permutation(len(pn))]) for _ in range(NB)])
    res["wrong_chart"] = dict(R=round(float(nb.mean()), 4), p=round(float((1 + (nb >= np.mean([t["R"] for t in trades]) - 1e-12).sum()) / (NB + 1)), 4))
    r = np.array([t["R"] for t in trades])
    bs = r[rng.integers(0, len(r), (NB, len(r)))].mean(1)
    res["reader"]["ci95"] = [round(float(v), 4) for v in np.quantile(bs, [.025, .975])]
    u = np.array([t["usd"] for t in trades]); bu = u[rng.integers(0, len(u), (NB, len(u)))].mean(1)
    res["reader"]["usd_ci95"] = [round(float(v), 2) for v in np.quantile(bu, [.025, .975])]
    k = sum(days[n]["dirok"] for n, _ in plans)
    res["direction_right"] = dict(k=int(k), n=len(plans), pct=round(k / len(plans), 4), z=round((k - len(plans) / 2) / (len(plans) ** .5 / 2), 2))
    # C. opening range: all charts, and only the charts the reader planned on
    o = {n: orb(days[n]["B"], days[n]["orh"], days[n]["orl"], days[n]["tick"], days[n]["adr"]) for n in names}
    res["orb_all"] = stats([t for t in o.values() if t]); res["orb_same_days"] = stats([o[n] for n in pn if o[n]])
    f = G[G.R.notna()] if "R" in G else G.iloc[:0]
    cut = lambda q: dict(n=len(q), R=round(float(q.R.mean()), 4), usd=round(float(q.usd.mean()), 2)) if len(q) else dict(n=0)
    res["splits"] = {"normal": cut(f[f.mirrored == 0]), "mirrored": cut(f[f.mirrored == 1]), "2021-24": cut(f[f.day < "2025"]), "2025-26": cut(f[f.day >= "2025"]),
                     "long": cut(f[f.side == "long"]), "short": cut(f[f.side == "short"]), **{"conf " + str(c): cut(q) for c, q in f.groupby("conf")},
                     **{c: cut(q) for c, q in f.groupby("type")}, **{c: cut(q) for c, q in f.groupby(f.chart.str[:3])}}
    s = res["splits"]
    res["checks"] = {"1 at least 60 trades": obs["n"] >= 60, "2 mean R and mean $ above 0": obs["R"] > 0 and obs["usd"] > 0, "3 p < 0.05 vs coin-flip side": res["random_side"]["p"] < .05,
                     "4 beats the opening range on the same days": obs["R"] > (res["orb_same_days"].get("R") or 0), "5 normal and mirrored both above 0": s["normal"].get("R", -1) > 0 and s["mirrored"].get("R", -1) > 0}
    return res, G


def build(key):
    S = load(); out = {}
    for n, k in key.items():
        g = S[k["day"]]; v = units(g[(g["mod"] >= 570) & (g["mod"] < CUT)], k)
        out[n] = dict(B=after(g, k), last=round(float(v.close.iloc[-1])), orh=v.high.max(), orl=v.low.min(), tick=250.0 / k["adr"], adr=k["adr"], day=k["day"], m=k["m"])
    return out


def selftest():
    B = np.array([[100, 110, 90, 105], [105, 130, 104, 128], [128, 129, 60, 70]] + [[70, 71, 69, 70]] * 69, float)
    f = lambda *a: sim(B, *a, 1.0, 1000.0)
    t = f(1, "market", None or 0, 80, 125); assert t["why"] == "target" and abs(t["pts"] - 25) < 1e-9 and abs(t["usd"] - 47.1) < 1e-9
    t = f(1, "market", 0, 80, 130); assert t["why"] == "stop" and t["pts"] == -20            # target needs 1 tick through
    t = f(1, "limit", 91, 80, 109); assert t["bar"] == 1                                    # own fill bar cannot pay
    assert f(1, "limit", 59.5, 40, 90) is None                                               # needs 1 tick through
    t = f(1, "stop", 120, 100, 129); assert t["why"] == "target" and t["bar"] == 1
    t = f(-1, "market", 0, 140, 65); assert t["why"] == "target" and t["pts"] == 35
    t = f(-1, "market", 0, 105, 65); assert t["why"] == "stop" and t["pts"] == -5
    M = 200 - B[:, [0, 2, 1, 3]]                                                            # mirror symmetry
    for a in ((1, "market", 0, 80, 125), (1, "limit", 91, 80, 109), (1, "stop", 120, 100, 129)):
        x = f(*a); y = sim(M, -1, a[1], 200 - a[2], 200 - a[3], 200 - a[4], 1.0, 1000.0); assert abs(x["R"] - y["R"]) < 1e-9
    assert orb(B, 112, 88, 1.0, 1000.0)["pts"] == -24
    # power + false alarms on synthetic readers, on random real days (seed 'dry', not the sample)
    S = load(); T = table(S); ok = eligible(T); rng = np.random.default_rng(5); key = {}
    for n, i in enumerate(rng.choice(ok, 240, replace=False)):
        g = S[T.sess[i]]; key[f"r{n // 20 + 1:02d}/c{n % 20 + 1:02d}"] = dict(day=T.sess[i], m=int(rng.choice([-1, 1])), adr=float(T.adr[i]), ref=float(g[g["mod"] < CUT]["close"].iloc[-1]), base=9000.0)
    days = build(key)
    for acc in (.5, .5, .5, .6, .7):
        ans = {}
        for n, D in days.items():
            up = D["B"][-1][3] > D["B"][0][0]; s = 1 if (up == (rng.random() < acc)) else -1
            ans[n] = dict(side="long" if s > 0 else "short", type="market", entry=None, stop=D["last"] - s * 300, target=D["last"] + s * 600)
        res, _ = grade(days, ans); print("reader right", acc, "->", res["reader"], "p", res["random_side"]["p"], "wrong-chart p", res["wrong_chart"]["p"])
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest(); sys.exit()
    key = json.load(open(os.path.join(sys.argv[1], "key.json")))
    ans = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "answers.json")))
    res, G = grade(build(key), ans)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda v: v.item()); G.to_csv(os.path.join(HERE, "graded.csv"), index=False)
    print(json.dumps(res, indent=1, default=lambda v: v.item()))
