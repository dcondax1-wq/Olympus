"""Score every pre-registered variant on real asks. T = Jan-Jun 2026, V = Jul-Nov 9, F = Nov 14-Dec 24 (fresh, only with --fresh).
    python research/kalshi26/k-index/study.py [--fresh]"""
import collections, gzip, json, math, os, sys, datetime as dt
import numpy as np
import model as M
HERE, REPO = M.HERE, M.REPO; FRESH = "--fresh" in sys.argv
fee = lambda p: math.ceil(.07 * p * (1 - p) * 1e4 - 1e-9) / 1e4      # one contract, whole-order rounding ignored in our favour by at most 1c an order
SIGN = {"greater": 1, "greater_or_equal": 1}
day = lambda t: dt.datetime.fromtimestamp(t, M.ET).date().isoformat()
block = lambda d: "T" if d < "2026-07-01" else "V" if d < "2026-11-12" else "F"


def lohi(r):
    if r["st"] in SIGN: return float(r["fs"]) - (.01 if r["st"] == "greater_or_equal" else 0), None
    if r["st"] == "less": return None, float(r["cs"])
    return float(r["fs"]), float(r["cs"]) + .005


def last(c, k, back):
    for j in range(k, k + back + 1):
        q = c.get(str(j))
        if q and q[0] is not None and q[1] is not None and 0 <= q[0] < q[1] <= 100 and not (q[0] == 0 and q[1] == 100): return q[0] / 100, q[1] / 100
    return None


def load():
    """hourly rows and daily rows in one shape: s, t, ct, st, fs, cs, res, m (minute quotes), h (hour quotes)"""
    H, Dy = [], []; K1, C = (os.path.join(REPO, "research", x, "data") for x in ("kalshi_edge_K1", "kalshi_edge_C"))
    for s in ("KXINXU", "KXNASDAQ100U"):
        for l in gzip.open(f"{K1}/idx_{s}.jsonl.gz", "rt"): r = json.loads(l); H.append(dict(r, s=s, m=r["c"], h={}))
    for s in ("KXINX", "KXNASDAQ100"):
        for l in gzip.open(f"{C}/snap_{s}.jsonl.gz", "rt"):
            r = json.loads(l)
            if r["q"]: Dy.append(dict(r, s=s, m={}, h={k: v for k, v in r["q"].items() if v[3] == 0}))
    p = os.path.join(HERE, "data", "fresh.jsonl.gz")
    if FRESH and os.path.exists(p):
        for l in gzip.open(p, "rt"): r = json.loads(l); (H if r["s"].endswith("U") else Dy).append(r)
    ok = lambda r: M.slot(r["ct"])[1] in range(120, 193, 12) and r["fs" if r["st"] != "less" else "cs"] is not None
    return [r for r in H if ok(r)], [r for r in Dy if M.slot(r["ct"])[1] == 192]


def rowset(rows, marks, daily, other=None):
    """every (market, decision) with a live quote and model odds"""
    out = []
    for r in rows:
        sym = M.SYM[r["s"]]; lo, hi = lohi(r); d = day(r["ct"])
        for k in marks:
            t = r["ct"] - k * (3600 if daily else 60); q = last(r["h"], k, 0) if daily else last(r["m"], k, 2)
            if q is None: continue
            o = M.odds(sym, t, r["ct"], lo, hi, other and other.get((sym, d)))
            if o is None: continue
            p, lv, sg = o; c = (lo + hi) / 2 if lo and hi else (lo or hi)
            if daily and d < "2026-09-01" and abs(c / lv - 1) > .005: continue       # the old daily file kept strikes near the CLOSE: only strikes near the level are safe
            out.append(dict(s=r["s"], t=r["t"], ct=r["ct"], at=t, k=k, d=d, bl=block(d), y=int(r["res"] == "yes"), bid=q[0], ask=q[1], p=p, z=abs(c - lv) / sg, lv=lv, sg=sg))
    return out


def bet(x, p, thr, zone="all"):
    """(side, price, fee, won) or None"""
    if x["ask"] - x["bid"] > .10 + 1e-9 or (zone == "middle" and x["z"] > .75) or (zone == "tail" and x["z"] <= .75): return None
    a, n = x["ask"], round(1 - x["bid"], 4); ey = p - a - fee(a) if .02 <= a <= .98 else -9; en = 1 - p - n - fee(n) if .02 <= n <= .98 else -9
    if max(ey, en) < thr: return None
    return ("YES", a, fee(a), x["y"]) if ey >= en else ("NO", n, fee(n), 1 - x["y"])


def stat(B):
    """B: rows (day, price, fee, won)"""
    if not B: return dict(n=0)
    d, p, f, w = (np.array(v) for v in zip(*[(b["d"], b["price"], b["fee"], b["won"]) for b in B])); pnl, cost = w - p - f, p + f; u, ix = np.unique(d, return_inverse=True)
    a = np.bincount(ix, pnl); c = np.bincount(ix, cost); e = a.sum() / c.sum(); res = a - e * c; se = math.sqrt((res ** 2).sum()) / c.sum() if len(u) > 1 else 9
    return dict(n=len(d), days=len(u), won=round(float(w.mean()), 3), price=round(float(p.mean()), 3), cents=round(100 * float(pnl.mean()), 2), roi=round(float(e), 4), t=round(float(e / se), 2) if se else 0)


def mk(x, b): return dict(s=x["s"], t=x["t"], side=b[0], at=x["at"], price=b[1], fee=b[2], won=b[3], d=x["d"], bl=x["bl"], mid=(x["bid"] + x["ask"]) / 2)


def slow(H, series=("KXINXU", "KXNASDAQ100U")):
    """slow quotes, paid one minute later. ES has 5-minute bars only: its decisions are on 5-minute marks and the move is the last 5 minutes"""
    Fv = collections.defaultdict(list)
    for r in H:
        if r["s"] not in series: continue
        sym = M.SYM[r["s"]]; lo, hi = lohi(r); d = day(r["ct"]); seen = set()
        for k in range(60, 4, -1 if sym == "NQ" else -5):
            t = r["ct"] - k * 60; q = r["m"].get(str(k)); q1 = r["m"].get(str(k - 1)); a, b = M.price(sym, t), M.price(sym, t - (120 if sym == "NQ" else 300))
            if not q or not q1 or a is None or b is None or q[0] is None or q1[1] is None or q[1] is None or q1[0] is None: continue
            mv = 100 * (a / b - 1)
            if abs(mv) < .05: continue
            o = M.odds(sym, t, r["ct"], lo, hi)
            if o is None: continue
            x = dict(s=r["s"], t=r["t"], at=t + 60, k=k, d=d, bl=block(d), y=int(r["res"] == "yes"), bid=q[0] / 100, ask=q[1] / 100, z=0)
            for th in (.04, .08):
                bb = bet(x, o[0], th)
                if not bb or (bb[0] == "YES") != (mv > 0): continue                    # only with the move
                a1 = q1[1] / 100 if bb[0] == "YES" else round(1 - q1[0] / 100, 4)
                if not .02 <= a1 <= .98 or q1[1] - q1[0] > 10: continue
                for m in (.05, .10):
                    if abs(mv) >= m and (m, th) not in seen: seen.add((m, th)); Fv[f"F {r['s']} {m}% {int(th * 100)}c"].append(mk(x, (bb[0], a1, fee(a1), bb[3])))
    return Fv


def main():
    H, Dy = load(); print("hourly markets", len(H), "daily", len(Dy), flush=True); V = {}
    A = rowset(H, (55, 30, 10), False); B = rowset(Dy, (1, 2, 4, 6), True); print("rows A", collections.Counter((x["s"], x["bl"]) for x in A), "B", collections.Counter((x["s"], x["bl"]) for x in B), flush=True)
    for fam, R in (("A", A), ("B", B)):
        for s in sorted({x["s"] for x in R}):
            for k in sorted({x["k"] for x in R}):
                for thr in (.03, .06, .10):
                    for z in ("all", "middle", "tail"): V[f"{fam} {s} {k} {int(thr * 100)}c {z}"] = [mk(x, b) for x in R if x["s"] == s and x["k"] == k and (b := bet(x, x["p"], thr, z))]
    # D: does the model add to the price?
    lg = lambda p: np.log(np.clip(p, .01, .99) / (1 - np.clip(p, .01, .99))); skill = {}
    for fam, R in (("A", A), ("B", B)):
        for s in sorted({x["s"] for x in R}):
            L = [x for x in R if x["s"] == s and x["ask"] - x["bid"] <= .10 + 1e-9 and .03 <= (x["ask"] + x["bid"]) / 2 <= .97]
            f = lambda q: np.c_[np.ones(len(q)), lg(np.array([(x["ask"] + x["bid"]) / 2 for x in q])), lg(np.array([x["p"] for x in q]))]
            tr = [x for x in L if x["bl"] == "T"]; X, y = f(tr), np.array([x["y"] for x in tr]); w = np.array([0, 1., 0])
            for _ in range(30):
                p = 1 / (1 + np.exp(-X @ w)); G = X.T @ (y - p); I = (X * (p * (1 - p))[:, None]).T @ X; w = w + np.linalg.solve(I + 1e-6 * np.eye(3), G)
            ix = {d: i for i, d in enumerate(sorted({x["d"] for x in tr}))}; S = np.zeros((len(ix), 3)); np.add.at(S, [ix[x["d"]] for x in tr], X * (y - p)[:, None]); Ii = np.linalg.inv(I); se = np.sqrt(np.diag(Ii @ S.T @ S @ Ii))
            o = dict(w=[round(float(v), 3) for v in w], se=[round(float(v), 3) for v in se])
            for bl in "TVF":
                q = [x for x in L if x["bl"] == bl]
                if q:
                    y1, pm, pb, md = np.array([x["y"] for x in q]), np.array([x["p"] for x in q]), 1 / (1 + np.exp(-f(q) @ w)), np.array([(x["ask"] + x["bid"]) / 2 for x in q])
                    o[bl] = dict(n=len(q), brier_mid=round(float(((md - y1) ** 2).mean()), 5), brier_model=round(float(((pm - y1) ** 2).mean()), 5), brier_blend=round(float(((pb - y1) ** 2).mean()), 5))
            skill[f"{fam} {s}"] = o; Q = [x for x in R if x["s"] == s]; pb = 1 / (1 + np.exp(-f(Q) @ w))
            for thr in (.02, .04): V[f"D {fam} {s} {int(thr * 100)}c"] = [mk(x, b) for x, p in zip(Q, pb) if (b := bet(x, p, thr))]
    # E: price only
    for R, ks in ((A, (30,)), (B, (2, 6))):
        for s in sorted({x["s"] for x in R}):
            for k in ks:
                q = [x for x in R if x["s"] == s and x["k"] == k and x["ask"] - x["bid"] <= .10 + 1e-9]
                V[f"E {s} {k} fade 3-10c"] = [mk(x, ("NO", round(1 - x["bid"], 4), fee(1 - x["bid"]), 1 - x["y"])) for x in q if .03 <= x["bid"] <= .10]
                V[f"E {s} {k} buy 90-97c"] = [mk(x, ("YES", x["ask"], fee(x["ask"]), x["y"])) for x in q if .90 <= x["ask"] <= .97]
    # G (added after seeing T and V): the favourite bucket of the daily range
    G = rowset(Dy, (2, 3, 4), True)
    for s in sorted({x["s"] for x in G}):
        for k in (2, 3, 4):
            q = [x for x in G if x["s"] == s and x["k"] == k and x["ask"] - x["bid"] <= .10 + 1e-9 and .45 <= x["ask"] <= .80]
            V[f"G {s} {k} favourite"] = [mk(x, ("YES", x["ask"], fee(x["ask"]), x["y"])) for x in q]; V[f"G {s} {k} favourite, model agrees"] = [mk(x, ("YES", x["ask"], fee(x["ask"]), x["y"])) for x in q if x["p"] >= x["ask"]]
    Fv = slow(H)
    for s in ("KXINXU", "KXNASDAQ100U"):
        for m in (.05, .1):
            for th in (4, 8): V[f"F {s} {m}% {th}c"] = Fv.get(f"F {s} {m}% {th}c", [])
    tab = {k: dict(all=stat(b), **{bl: stat([x for x in b if x["bl"] == bl]) for bl in "TVF"}) for k, b in V.items()}
    good = {k: v for k, v in tab.items() if v["T"]["n"] >= 40 and v["T"]["days"] >= 20 and v["T"]["roi"] > 0}
    print("variants", len(tab), "pass T", len(good), "pass T and V", sum(v["V"]["n"] > 0 and v["V"]["roi"] > 0 for v in good.values()))
    for k, v in sorted(good.items(), key=lambda kv: -kv[1]["all"]["t"]): print(k, *[f"{bl}: n{v[bl]['n']} {v[bl].get('roi', 0):+.3f} t{v[bl].get('t', 0)}" for bl in ("T", "V", "F", "all")])
    print("best by all"); [print(k, v["all"], "T", v["T"].get("roi"), "V", v["V"].get("roi")) for k, v in sorted(tab.items(), key=lambda kv: -kv[1]["all"].get("t", -9))[:8]]
    for k, v in skill.items(): print(k, v)
    json.dump(dict(variants=tab, skill=skill), open(os.path.join(HERE, "results.json"), "w"), indent=0); return V, tab, A, B + G, H, Dy


if __name__ == "__main__": main()
