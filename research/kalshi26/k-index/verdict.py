"""The gate: T, V, F, luck of all variants, placebo, the same settle value twice (family C) and the file of bets.
    python research/kalshi26/k-index/verdict.py [--fresh] [--sims 1000]"""
import collections, json, math, os, random, sys
import numpy as np
import model as M, study as S
SIMS = int(sys.argv[sys.argv.index("--sims") + 1]) if "--sims" in sys.argv else 1000


def twice(H, Dy, ks=(60, 30, 10)):
    """bucket [a, b) against the strikes at a and b, all asks at the same minute, fees on every leg. Two sides: YES bucket + YES >= b + NO >= a pays 1; the opposite pays 2"""
    lad = {(M.SYM[r["s"]], r["ct"], float(r["fs"])): r for r in H if r["st"] == "greater_or_equal" and r["m"]}; out = []
    for r in Dy:
        if r["st"] != "between" or not r["m"]: continue
        sym = M.SYM[r["s"]]; a, b = lad.get((sym, r["ct"], round(float(r["fs"]), 2))), lad.get((sym, r["ct"], float(math.ceil(float(r["cs"])))))
        if not a or not b: continue
        for k in ks:
            q = [S.last(x["m"], k, 1) for x in (r, a, b)]
            if any(x is None for x in q): continue
            (rb, ra), (ab, aa), (bb, ba) = q; L1, L2 = [ra, ba, 1 - ab], [1 - rb, 1 - bb, aa]
            pay = {1: int(r["res"] == "yes") + int(b["res"] == "yes") + int(a["res"] == "no"), 2: int(r["res"] == "no") + int(b["res"] == "no") + int(a["res"] == "yes")}
            out.append(dict(s=r["s"], t=r["t"], ct=r["ct"], d=S.day(r["ct"]), k=k, net1=1 - sum(L1) - sum(S.fee(p) for p in L1), net2=2 - sum(L2) - sum(S.fee(p) for p in L2), gap=(rb + ra) / 2 - ((ab + aa) - (bb + ba)) / 2, ok=pay == {1: 1, 2: 2}))
    return out


def luck(V, A, B, sims, seed=26):
    """best t of all variants when every result is drawn from the market's own middle price: one draw a settle, shared by every strike and hour of it"""
    mids = collections.defaultdict(dict); keep = {k: b for k, b in V.items() if len(b) >= 40 and len({x["d"] for x in b}) >= 20}; lo = {}
    for k, b in keep.items():
        for x in b: lo.setdefault(x["t"], None)
    bk = collections.defaultdict(list)
    for x in B: bk[(x["s"], x["ct"], x["k"])].append(x)
    cum = {}
    for key, v in bk.items():
        v = list({x["t"]: x for x in v}.values()); v.sort(key=lambda x: float(x["t"].split("-")[-1][1:])); c = 0; tot = max(1, sum((x["bid"] + x["ask"]) / 2 for x in v))
        for x in v: m = (x["bid"] + x["ask"]) / 2 / tot; cum[(x["t"], x["at"])] = (c, c + m); c += m
    prep = []
    for k, b in keep.items():
        ev = sorted({(M.SYM[x["s"]], x["t"].split("-")[1]) for x in b}); prep.append((b, ev))
    allev = sorted({e for _, ev in prep for e in ev}); ei = {e: i for i, e in enumerate(allev)}; arr = []
    for b, _ in prep:
        e = np.array([ei[(M.SYM[x["s"]], x["t"].split("-")[1])] for x in b]); iv = np.array([cum.get((x["t"], x["at"]), (0, x["mid"])) for x in b]); no = np.array([x["side"] == "NO" for x in b])
        u, ix = np.unique([x["d"] for x in b], return_inverse=True); arr.append((e, iv, no, np.array([x["price"] + x["fee"] for x in b]), ix, len(u)))
    g = np.random.default_rng(seed); best = []
    for _ in range(sims):
        U = g.random(len(allev)); m = -9
        for e, iv, no, cost, ix, n in arr:
            y = (U[e] >= iv[:, 0]) & (U[e] < iv[:, 1]); pnl = np.where(no, ~y, y) - cost; a = np.bincount(ix, pnl); c = np.bincount(ix, cost); r = a.sum() / c.sum(); se = math.sqrt(((a - r * c) ** 2).sum()) / c.sum()
            if se > 0 and len(cost) and (np.where(no, ~y, y).mean() < 1): m = max(m, r / se)
        best.append(m)
    return float(np.percentile(best, 97.5)), len(keep)


def main():
    V, tab, A, B, H, Dy = S.main(); C = twice(H, Dy); fam = {}
    for s in sorted({x["s"] for x in C}):
        for k in (60, 30, 10):
            q = [x for x in C if x["s"] == s and x["k"] == k]; w = [max(x["net1"], x["net2"]) for x in q]
            if q: fam[f"C {s} {k}"] = dict(sets=len(q), days=len({x["d"] for x in q}), locked=sum(v > 0 for v in w), locked_1c=sum(v >= .01 for v in w), best_c=round(100 * max(w), 2), median_c=round(100 * float(np.median(w)), 2), gap_c=round(100 * float(np.mean(np.abs([x["gap"] for x in q]))), 2), pays_as_said=all(x["ok"] for x in q))
    p95, used = luck(V, A, B, SIMS); print("luck: best t of", used, "variants, 97.5%% point %.2f" % p95); [print(k, v) for k, v in fam.items()]
    sys.path.insert(0, os.environ.get("KX", "/home/user/kshare")); import kx
    out = []
    for k, b in V.items():
        v = tab[k]
        if v["T"]["n"] >= 40 and v["T"]["days"] >= 20 and v["T"]["roi"] > 0 and v["V"]["n"] and v["V"]["roi"] > 0:
            f = v["F"]; o = kx.boot([x["won"] - x["price"] - x["fee"] for x in b], [x["price"] + x["fee"] for x in b], [x["d"] for x in b]); out.append(dict(rule=k, T=v["T"], V=v["V"], F=f, all=v["all"], boot=[round(x, 4) for x in o], beats_luck=v["all"]["t"] > p95, pass_=bool(f["n"] >= 20 and f["roi"] > 0 and o[1] > 0 and v["all"]["t"] > p95)))
    for o in out: print(o)
    # placebo: the same 3c rule with another day's width, level kept. And everything the model bets on, pooled
    g = random.Random(5); pool = {}
    for name, R, ks, dy in (("hourly", H, (55, 30, 10), False), ("daily", Dy, (1, 2, 4, 6), True)):
        other = {}
        for sym in ("ES", "NQ"): ds = [d for d in M.grid(sym)[0] if d >= "2026"]; sh = ds[:]; g.shuffle(sh); other.update({(sym, a): b for a, b in zip(ds, sh)})
        real = [S.mk(x, b) for x in S.rowset(R, ks, dy) if (b := S.bet(x, x["p"], .03))]; fake = [S.mk(x, b) for x in S.rowset(R, ks, dy, other) if (b := S.bet(x, x["p"], .03))]
        pool[name] = dict(model=S.stat(real), other_days_width=S.stat(fake), fresh_only=S.stat([x for x in real if x["bl"] == "F"])); print("pooled", name, pool[name])
    if S.FRESH:
        iso = lambda t: S.dt.datetime.fromtimestamp(t, S.dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); rows, seen = [], set()
        order = ["F KXINXU 0.05% 8c"] + [k for s in ("KXNASDAQ100", "KXINX") for k in (f"E {s} 2 fade 3-10c",)] + [o["rule"] for o in out] + [k for k in V if k.endswith(" 3c all")] + [k for k in V if k[0] in "GF"]
        for k in dict.fromkeys(order):
            for x in sorted(V[k], key=lambda x: -x["at"]):
                key = (x["t"], x["side"], x["at"])
                if key not in seen and len(rows) < 1500: seen.add(key); rows.append(dict(rule=k, ticker=x["t"], side=x["side"], decided_utc=iso(x["at"]), price=round(x["price"], 4), fee=x["fee"], won=int(x["won"]), pnl=round(x["won"] - x["price"] - x["fee"], 4), day=x["d"], block=x["bl"]))
        json.dump(rows, open(os.path.join(M.HERE, "bets.json"), "w"), separators=(",", ":"), default=float); print("bets file", len(rows))
    json.dump(dict(pooled_3c=pool, variants=len(tab) + len(fam), luck_t975=round(p95, 2), survivors=out, same_value_twice=fam, fresh=S.FRESH), open(os.path.join(M.HERE, "verdict.json"), "w"), indent=1, default=float)
    return V, tab, A, B, H, Dy


if __name__ == "__main__": main()
