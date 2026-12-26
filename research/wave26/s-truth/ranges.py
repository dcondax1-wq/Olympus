"""Tests 5, 7, 8: bootstrap ranges, slippage, years / halves / members / sides, concentration. -> ranges.json (T.json, T_true.json)"""
import collections, json, math, os
import numpy as np, pandas as pd
import lib as L

TMP = os.environ["ATL_TMP"]
W = L.world()
SESS = [s for s in W.sessions if L.SINCE <= s <= L.END]
PERS = {**L.PER, "2026 Jul-Dec": ("2026-07-01", L.END), "all": (L.SINCE, L.END)}
HALF = [("2021 Oct-2022 Jun", "2021-10-18", "2022-06-30")] + [(f"{y} {'Jan-Jun' if h else 'Jul-Dec'}", f"{y}-{'01-01' if h else '07-01'}", f"{y}-{'06-30' if h else '12-31'}")
        for y in range(2022, 2026) for h in (1, 0) if not (y == 2022 and h)] + [("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Oct16", "2026-07-01", "2026-10-16"), ("UNSEEN", "2026-10-17", L.END)]


def daily(B, a, z, c):
    d = collections.Counter()
    for u in L.sel(B, a, z):
        d[u["day"]] += L.usd(u, c)
    days = sorted({s for s in SESS if a <= s <= z} | set(d))
    return np.array([d.get(s, 0.0) for s in days])


def boot(x, n, block, rng, N=10000):
    k = math.ceil(n / block)
    i = (rng.integers(0, len(x), (N, k))[..., None] + np.arange(block)).reshape(N, -1)[:, :n] % len(x)
    return x[i].sum(1)


def main():
    rng = np.random.default_rng(5)
    out = {"sessions": len(SESS)}
    for tag, f in (("live", "T.json"), ("true", "T_true.json")):
        T = json.load(open(os.path.join(TMP, f)))
        B = L.book(T, W)
        S = {**{m: T[m] for m in L.MEM}, "BOOK": B}
        o = out[tag] = {}
        o["costs"] = {k: {p: {c: L.st(U, *z, c) for c in L.COSTS} for p, z in PERS.items()} for k, U in S.items()}
        o["years"] = {k: {y: {c: L.st(U, f"{y}-01-01", f"{y}-12-31", c) for c in ("C1", "CM")} for y in range(2021, 2027)} for k, U in S.items()}
        o["halves"] = {n: {c: L.st(B, a, z, c) for c in ("C1", "CM")} for n, a, z in HALF}
        o["sides"] = {k: {p: {s: L.st([u for u in U if u["dir"] == d], *z) for s, d in (("buy", 1), ("sell", -1))} for p, z in PERS.items()} for k, U in S.items()}
        be = {}
        for k, U in S.items():
            for p, z in PERS.items():
                Q = L.sel(U, *z)
                w = sum(L.micros(u["risk"]) * L.TICK * L.PV * (1 + (u["ex"] != "TARGET")) for u in Q)
                be[f"{k} {p}"] = round(1 + sum(L.usd(u) for u in Q) / w, 1)
        o["break_even_ticks_a_side"] = be
        o["boot"] = {}
        for p, z in PERS.items():
            for c in ("C1", "C3", "CM", "CH"):
                x = daily(B, *z, c)
                for b in (5, 20):
                    g = boot(x, len(x), b, rng) / len(x) * 21
                    o["boot"][f"{p} {c} b{b}"] = {"mean_mo": round(float(x.mean() * 21)), "p5_50_95": [round(float(q)) for q in np.percentile(g, [5, 50, 95])], "above0": round(100 * float((g > 0).mean()), 1)}
        con = {}
        for p, z in PERS.items():
            v = np.sort([L.usd(u) for u in L.sel(B, *z)])[::-1]
            q = pd.Series([L.usd(u) for u in L.sel(B, *z)], index=[u["day"][:7] for u in L.sel(B, *z)]).groupby(level=0).sum()
            lose, best = 0, 0
            for u in L.sel(B, *z):
                lose = lose + 1 if L.usd(u) < 0 else 0
                best = max(best, lose)
            con[p] = {"net": round(float(v.sum())), "best5": round(float(v[:5].sum())), "best10": round(float(v[:10].sum())), "months": len(q), "losing_months": int((q < 0).sum()), "longest_losing_run": best}
        o["concentration"] = con
        o["gross_and_cost_R"] = {y: {"n": len(Q), "gross_R": round(float(np.mean([(u["pts"] + L.TICK * (1 + (u["ex"] != "TARGET"))) / u["risk"] for u in Q])), 3),
                                     "cost_R_C1": round(float(np.mean([(u["pts"] + L.TICK * (1 + (u["ex"] != "TARGET"))) / u["risk"] - L.rr(u) for u in Q])), 3),
                                     "cost_R_CM": round(float(np.mean([(u["pts"] + L.TICK * (1 + (u["ex"] != "TARGET"))) / u["risk"] - L.rr(u, "CM") for u in Q])), 3),
                                     "stop_pts": round(float(np.median([u["risk"] for u in Q])), 1)} for y in range(2021, 2027) for Q in [L.sel(B, f"{y}-01-01", f"{y}-12-31")]}
        # ---- the honest number (PREREG formula): random effects over half-years, 2026 Jan-Jun left out
        o["honest"] = {}
        for c in ("C1", "CM", "CH"):
            X = {n: daily(B, a, z, c) for n, a, z in HALF}
            use = [n for n in X if n != "2026 Jan-Jun"]
            m = np.array([X[n].mean() * 21 for n in use])
            s2 = np.array([boot(X[n], len(X[n]), 5, rng, 4000).var() / len(X[n]) ** 2 * 441 for n in use])
            w = 1 / s2
            mu0 = (w * m).sum() / w.sum()
            Q = (w * (m - mu0) ** 2).sum()
            tau2 = max(0.0, (Q - (len(m) - 1)) / (w.sum() - (w ** 2).sum() / w.sum()))
            w = 1 / (s2 + tau2)
            mu, se = float((w * m).sum() / w.sum()), float(math.sqrt(1 / w.sum()))
            N = 20000
            lr = rng.normal(mu, se, N)
            th = lr + rng.normal(0, math.sqrt(tau2), N)
            pick = rng.integers(0, len(use), N)
            cen = [X[n] - X[n].mean() for n in use]
            def fut(n):
                e = np.empty(N)
                for j in range(len(use)):
                    q = np.flatnonzero(pick == j)
                    e[q] = boot(cen[j], n, 5, rng, len(q))
                return th * n / 21 + e
            one, six = fut(21), fut(126)
            pc = lambda x: [round(float(q)) for q in np.percentile(x, [5, 25, 50, 75, 95])]
            o["honest"][c] = {"blocks": {n: [round(float(a)), round(float(math.sqrt(b)))] for n, a, b in zip(use, m, s2)}, "tau_mo": round(math.sqrt(tau2)), "Q": round(float(Q), 1),
                              "mean_mo": round(mu), "se": round(se), "long_run_5_95": [round(mu - 1.645 * se), round(mu + 1.645 * se)], "one_month": pc(one), "six_months_total": pc(six),
                              "one_month_loses": round(100 * float((one < 0).mean()), 1), "six_months_lose": round(100 * float((six < 0).mean()), 1)}
    json.dump(out, open(os.path.join(L.HERE, "ranges.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    o = main()
    for tag in ("live", "true"):
        q = o[tag]
        for k in ("BOOK", *L.MEM):
            for p in PERS:
                print(tag, k, p, {c: (x.get("n"), x.get("mo"), x.get("pf"), x.get("dd")) for c, x in q["costs"][k][p].items()}, "BE", q["break_even_ticks_a_side"][f"{k} {p}"])
        print({k: v for k, v in q["boot"].items() if "b20" in k}); print(q["concentration"]); print(q["gross_and_cost_R"]); print(json.dumps(q["honest"]))
        print({y: (x["C1"].get("mo"), x["CM"].get("mo")) for y, x in q["years"]["BOOK"].items()})
